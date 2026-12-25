"""What YouTube's audio codecs do to a WAV, measured offline.

    .venv\\Scripts\\python projects\\30-youtube\\codec_test.py [wav]

Encodes the WAV the way YouTube serves it, decodes it, lines it up with the original to the sample,
and prints what changed. Writes a plot and the numbers to renders/30-youtube/.
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "renders" / "30-youtube"
DRAFT = ROOT / "renders" / "Short scores for Kyle" / "00 - The journey, draft 1.wav"
SR = 48000

# What a listener gets (bitrates from the README's sources). YouTube's AAC is 44.1 kHz.
SERVED = {
    "Opus 128": (["-c:a", "libopus", "-b:a", "128k"], "webm"),
    "AAC 128": (["-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-cutoff", "16000"], "m4a"),
    "Opus 70": (["-c:a", "libopus", "-b:a", "70k"], "webm"),
    "Opus 256": (["-c:a", "libopus", "-b:a", "256k"], "webm"),
}
UPLOAD = {"AAC 384 upload": (["-c:a", "aac", "-b:a", "384k"], "m4a"),
          "AAC 192 upload": (["-c:a", "aac", "-b:a", "192k"], "m4a")}
BANDS = [(30, 60), (60, 90), (90, 250), (250, 1000), (1000, 4000), (4000, 8000),
         (8000, 12000), (12000, 16000), (16000, 20000)]


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def through(x, codec, gain=1.0):
    """x encoded with codec and decoded again, aligned to x to the sample."""
    args, ext = codec
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        sf.write(d / "in.wav", x * gain, SR, subtype="FLOAT")
        ff("-i", d / "in.wav", *args, d / f"c.{ext}")
        kbps = (d / f"c.{ext}").stat().st_size * 8 / (len(x) / SR) / 1000
        ff("-i", d / f"c.{ext}", "-ar", SR, "-c:a", "pcm_f32le", d / "out.wav")
        y, _ = sf.read(d / "out.wav", dtype="float32")
    return align(x * gain, y), kbps


def align(x, y):
    """y shifted and trimmed to x's length, by cross-correlating 20 s from the loudest part."""
    y = np.vstack([y, np.zeros((max(0, len(x) - len(y)), 2))])
    n, pad = min(20 * SR, len(x) // 2), 4800
    k = SR
    e = np.array([np.sum(x[i:i + n] ** 2) for i in range(0, len(x) - n + 1, k)])
    a = int(np.argmax(e)) * k
    a = min(max(a, pad), len(x) - n - pad)
    ref, win = x[a:a + n, 0], y[a - pad:a + n + pad, 0]
    lag = int(np.argmax(signal.correlate(win, ref, "valid", "fft"))) - pad
    y = np.roll(y, -lag, axis=0)[:len(x)]
    return y


def true_peak(x):
    """dBTP, four times oversampled."""
    return max(20 * np.log10(np.abs(signal.resample_poly(x[:, c], 4, 1)).max() + 1e-12) for c in (0, 1))


def spectra(x):
    """Power spectra of left + right power, the middle and the sides."""
    f, p = signal.welch(np.column_stack([x, x[:, 0] + x[:, 1], x[:, 0] - x[:, 1]]), SR, nperseg=8192, noverlap=0, axis=0)
    return f, p[:, 0] + p[:, 1], p[:, 2], p[:, 3]


def db(r):
    return float(10 * np.log10(r + 1e-20))


def compare(x, y, sx=None):
    """How y differs from x: level change and error per band, and the width per band."""
    sx = sx or spectra(x)
    f, sy, se, out = sx[0], spectra(y), spectra(y - x), {}
    for a, b in BANDS:
        k = (f >= a) & (f < b)
        out[f"{a}-{b}"] = {"level": db(sy[1][k].sum() / sx[1][k].sum()), "error": db(se[1][k].sum() / sx[1][k].sum()),
                           "side_before": db(sx[3][k].sum() / sx[2][k].sum()), "side_after": db(sy[3][k].sum() / sy[2][k].sum()),
                           "of_total": db(sx[1][k].sum() / sx[1][f >= 20].sum())}
    return out


def places(x, win=10):
    """Start and end samples of the quietest and loudest 10 s, and of the last 6 s before silence."""
    n = win * SR
    e = np.array([np.mean(x[i:i + n] ** 2) for i in range(0, len(x) - n, SR)])
    live = np.flatnonzero(np.abs(x).max(axis=1) > 10 ** (-75 / 20))
    end = live[-1]
    ok = np.arange(len(e)) * SR + n < end - 6 * SR
    q = int(np.argmin(np.where(ok, e, np.inf))) * SR
    l = int(np.argmax(e)) * SR
    return {"quietest 10 s": (q, q + n), "loudest 10 s": (l, l + n), "last 6 s (tail)": (end - 6 * SR, end)}


def main(path):
    OUT.mkdir(parents=True, exist_ok=True)
    x, sr = sf.read(path, dtype="float32")
    assert sr == SR, f"{sr} Hz"
    tp = true_peak(x)
    spots = places(x)
    print(f"{Path(path).name}: true peak {tp:.2f} dBTP")
    report, decoded, sx = {"true_peak": tp}, {}, spectra(x)

    def served(name):
        y, kbps = through(x, SERVED[name])
        return name, y, {"kbps": kbps, "peak_change": true_peak(y) - tp, "whole": compare(x, y, sx)}

    def uploaded(name):
        z, _ = through(x, UPLOAD[name])
        return name, compare(x, z, sx), compare(x, through(z, SERVED["Opus 128"])[0], sx)

    # The minute around the highest peak is enough to see what encoding does to peaks
    top = int(np.abs(x).max(axis=1).argmax())
    a = min(max(0, top - 30 * SR), max(0, len(x) - 60 * SR))
    minute = x[a:a + 60 * SR]

    def headroom(job):
        ceiling, name = job
        return job, true_peak(through(minute, SERVED[name], 10 ** ((ceiling - tp) / 20))[0])

    with ThreadPoolExecutor(4) as pool:
        first = pool.map(served, SERVED)
        second = pool.map(uploaded, UPLOAD)
        third = pool.map(headroom, [(c, n) for c in (0, -1, -2) for n in ("Opus 128", "AAC 128", "Opus 70")])
        first, second, third = list(first), list(second), dict(third)

    for name, y, r in first:
        decoded[name] = y
        for spot, (a, b) in spots.items():
            e = y[a:b] - x[a:b]
            r[spot] = {"at": a / SR, "rms": db(np.mean(x[a:b] ** 2)), "level": db(np.mean(y[a:b] ** 2) / np.mean(x[a:b] ** 2)),
                       "error": db(np.mean(e ** 2) / np.mean(x[a:b] ** 2)),
                       "error_dbfs": db(np.mean(e ** 2))}
        report[name] = r
        print(f"\n{name}: really {r['kbps']:.0f} kbps, true peak {r['peak_change']:+.2f} dB")
        print("  band Hz        share   level  error | side before  after")
        for b, v in r["whole"].items():
            print(f"  {b:12s} {v['of_total']:7.1f} {v['level']:7.2f} {v['error']:6.1f} | {v['side_before']:8.1f} {v['side_after']:8.1f}")
        for s in spots:
            v = r[s]
            print(f"  {s:16s} at {v['at']:5.0f} s, {v['rms']:.1f} dBFS: level {v['level']:+.2f}, error {v['error']:.1f} dB ({v['error_dbfs']:.0f} dBFS)")

    print("\nUploading lossy and then being re-encoded, against uploading lossless (error in dB):")
    for up, alone, twice in second:
        once = report["Opus 128"]["whole"]
        report[up] = {"alone": alone, "then Opus 128": twice}
        print(f"  {up}: " + ", ".join(f"{b} {once[b]['error']:.1f}->{twice[b]['error']:.1f}" for b in twice))

    print("\nTrue peak after encoding, by the peak going in (dBTP):")
    report["headroom"] = {}
    for ceiling in (0, -1, -2):
        row = {n: v for (c, n), v in third.items() if c == ceiling}
        report["headroom"][ceiling] = row
        print(f"  {ceiling:>3}: " + ", ".join(f"{n} {v:.2f}" for n, v in row.items()))

    (OUT / "codec-test.json").write_text(json.dumps(report, indent=1, default=float))
    plot(x, decoded, spots)


def plot(x, decoded, spots):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(17, 5))
    for ax, (spot, (a, b)) in zip(axes, [("whole piece", (0, len(x))), *list(spots.items())[::2]]):
        f, p = signal.welch(x[a:b], SR, nperseg=8192, axis=0)
        ax.semilogx(f, 10 * np.log10(p.sum(1) + 1e-20), "k", lw=1.6, label="original")
        for name in ("Opus 128", "AAC 128"):
            y = decoded[name][a:b]
            col = {"Opus 128": "tab:blue", "AAC 128": "tab:orange"}[name]
            for z, style, what in ((y, "-", ""), (y - x[a:b], ":", " error")):
                _, p = signal.welch(z, SR, nperseg=8192, axis=0)
                ax.semilogx(f, 10 * np.log10(p.sum(1) + 1e-20), style, color=col, lw=1, label=name + what)
        ax.set(xlim=(30, 24000), ylim=(-170, -30), title=spot, xlabel="Hz")
        ax.grid(alpha=.3)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "codec-test.png", dpi=90)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DRAFT)
