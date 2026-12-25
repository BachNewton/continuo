"""Make the file to upload to YouTube from a finished WAV, and check it.

    .venv\\Scripts\\python projects\\30-youtube\\master.py piece.wav [picture.png | film.mp4] [-o upload.mov]

Writes a MOV: the picture as H.264 and the sound as 24-bit, 48 kHz PCM, which is lossless. The level
goes up as far as it can with one change for the whole piece: to a true peak of -1 dBTP, or to
-14 LUFS if that comes first. Nothing is compressed or limited, so the dynamics are the mix's own.
Then it reads the file back, plays it through YouTube's codecs, and says whether each check passed.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

sys.path.insert(0, str(Path(__file__).parent))
from codec_test import OUT, SERVED, SR, ff, through, true_peak  # noqa: E402

CEILING = -1.0   # dBTP: encoding moved the peak by 0.3 dB at most (README)
TARGET = -14.0   # LUFS: YouTube turns down anything louder, so there is nothing to gain above it


def loudness(path):
    said = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a", "-af", "ebur128=framelog=quiet",
                           "-f", "null", "-"], capture_output=True, text=True, encoding="utf8").stderr
    return tuple(float(re.findall(rf"\b{k}:\s+(-?[\d.]+) LU", said)[-1]) for k in ("I", "LRA"))


def probe(path):
    said = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return {s["codec_type"]: s for s in json.loads(said.stdout)["streams"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav", type=Path)
    ap.add_argument("picture", type=Path, nargs="?")
    ap.add_argument("-o", "--out", type=Path)
    a = ap.parse_args()
    out = (a.out or OUT / f"{a.wav.stem} - for YouTube.mov").with_suffix(".mov")
    out.parent.mkdir(parents=True, exist_ok=True)

    x, sr = sf.read(a.wav, dtype="float32", always_2d=True)
    if x.shape[1] != 2:
        raise SystemExit("It isn't stereo.")
    if sr != SR:
        x = soxr.resample(x, sr, SR, "VHQ")
    before, (lufs, spread) = true_peak(x), loudness(a.wav)
    gain = min(CEILING - before, TARGET - lufs)
    if abs(gain) < .05:
        gain = 0.0
    x = x * np.float32(10 ** (gain / 20))
    want = np.round(x.astype(np.float64) * 2 ** 23).clip(-2 ** 23, 2 ** 23 - 1).astype(np.int32)
    seconds = len(x) / SR

    moving = a.picture and a.picture.suffix.lower() in (".mp4", ".mov", ".mkv")
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "sound.wav"
        sf.write(wav, want * 256, SR, subtype="PCM_24")
        if moving:
            see = ["-i", a.picture]
            how = ["-c:v", "copy"]
        else:
            see = ["-loop", "1", "-framerate", "30", "-i", a.picture] if a.picture else ["-f", "lavfi", "-i", "color=0x16213d:s=1920x1080:r=30"]
            how = ["-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:-1:-1,format=yuv420p", "-c:v", "libx264",
                   "-preset", "veryfast", "-tune", "stillimage", "-crf", "16", "-g", "15", "-bf", "2",
                   "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-frames:v", str(int(np.ceil(seconds * 30)))]
        ff(*see, "-i", wav, "-map", "0:v", "-map", "1:a", *how, "-c:a", "pcm_s24le", "-movflags", "+faststart", out)
        back = Path(d) / "back.wav"
        ff("-i", out, "-map", "0:a", "-c:a", "pcm_s24le", back)
        got = sf.read(back, dtype="int32", always_2d=True)[0] // 256

    with ThreadPoolExecutor(3) as pool:
        heard = {n: pool.submit(lambda n=n: true_peak(through(x, SERVED[n])[0])) for n in ("Opus 128", "AAC 128")}
        now = pool.submit(loudness, out)
        heard, (now, _) = {n: f.result() for n, f in heard.items()}, now.result()
    s = probe(out)
    sound, sight = s["audio"], s["video"]
    apart = abs(float(sight["duration"]) - seconds)
    mono = 10 * np.log10(np.mean((x[:, 0] + x[:, 1]) ** 2) / 2 / np.mean((x ** 2).sum(1)))
    head = out.open("rb").read(1 << 16)

    checks = [
        ("The sound in the file is the mix, sample for sample", got.shape == want.shape and np.array_equal(got, want), ""),
        ("24-bit PCM, 48 kHz, stereo", (sound["codec_name"], sound["sample_rate"], sound["channels"]) == ("pcm_s24le", "48000", 2), ""),
        ("H.264, 4:2:0", (sight["codec_name"], sight["pix_fmt"]) == ("h264", "yuv420p"), f"{sight['width']}x{sight['height']}"),
        ("Picture and sound are the same length", apart < .1, f"{apart:.2f} s apart"),
        ("Index at the front, as YouTube asks", b"moov" in head, ""),
        ("The mix wasn't clipped to begin with", before <= 0, f"{before:.2f} dBTP"),
        ("No clipping after YouTube's encoding", max(heard.values()) < 0, ", ".join(f"{n} {v:.2f} dBTP" for n, v in heard.items())),
        ("Nothing cancels on a mono speaker", mono > -4, f"{mono:+.1f} dB"),
    ]
    print(f"\n{out}\n{out.stat().st_size / 1e6:.0f} MB, {int(seconds // 60)}:{seconds % 60:04.1f}, level changed by {gain:+.1f} dB")
    print(f"Loudness {now:.1f} LUFS, range {spread:.1f} LU. YouTube will " +
          (f"play it as it is, {TARGET - now:.1f} dB under its reference." if now < TARGET - .05 else "turn it down %.1f dB." % (now - TARGET) if now > TARGET + .05 else "play it at its reference."))
    for what, ok, detail in checks:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""))
    raise SystemExit(0 if all(ok for _, ok, _ in checks) else 1)


if __name__ == "__main__":
    main()
