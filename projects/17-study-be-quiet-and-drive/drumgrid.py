"""Drum energy per 16th position in four bands, folded to one bar per section: kick (sub),
toms/snare body, snare crack and cymbals. Values are dB relative to the loudest
position in that band. Read from the cleanest drums we have: the "drums and vocals
only" file, separated with htdemucs_ft (no_vocals = the drums alone), mapped onto the
mix's bar grid. The album outro (after the edit's fade, 3:24) exists only in that file;
its beats are tracked there.

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\drumgrid.py [bars]

With `bars`, prints every bar's cymbal and snare-crack onsets as a 16-step string
instead (X loud, x medium, . quiet), to find fills and the cymbal changes.
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal as sg

sys.path.insert(0, str(Path(__file__).parent))
from analyze import DV_STEMS, HOP, SR, beat_grid, dv_time  # noqa: E402

BANDS = {"sub<90": (None, 90), "body 100-250": (100, 250), "crack 2-5k": (2000, 5000), "cym>8k": (8000, None)}
# section: (first bar, last bar + 1) on the mix's bar grid (analyze.downbeats)
SECTIONS = {"riff (band in)": (5, 13), "verse 1": (13, 21), "interlude 2": (21, 25), "verse 2": (25, 33),
            "chorus 1": (33, 41), "interlude 3": (41, 45), "verse 3": (45, 53), "chorus 2": (53, 61),
            "post-chorus": (61, 69), "breakdown": (69, 76)}


def env(x, sr, lo, hi):
    if lo and hi:
        sos = sg.butter(4, (lo, hi), btype="band", fs=sr, output="sos")
    elif lo:
        sos = sg.butter(4, lo, btype="high", fs=sr, output="sos")
    else:
        sos = sg.butter(4, hi, btype="low", fs=sr, output="sos")
    return np.abs(sg.sosfiltfilt(sos, x))


def dv_grid():
    """16th-note times in the drums file: the mix's beats mapped across, then (past the
    edit's end) the drums file's own beat tracking for the album outro."""
    x, sr = sf.read(DV_STEMS / "no_vocals.wav")
    x = x.mean(axis=1)
    bt = dv_time(beat_grid())
    bt = bt[bt > 0]
    y = librosa.resample(x[int(bt[-1] * sr):], orig_sr=sr, target_sr=SR)
    o = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP)
    _, b = librosa.beat.beat_track(onset_envelope=o, sr=SR, hop_length=HOP, start_bpm=92, tightness=200)
    tail = librosa.frames_to_time(b, sr=SR, hop_length=HOP) + bt[-1]
    tail = tail[tail > bt[-1] + 0.3]
    beats = np.concatenate([bt, tail])
    six = np.concatenate([np.linspace(a, c, 5)[:-1] for a, c in zip(beats[:-1], beats[1:])])
    return x, sr, beats, six


if __name__ == "__main__":
    x, sr, beats, six = dv_grid()
    w = int(0.04 * sr)
    envs = {k: env(x, sr, *v) for k, v in BANDS.items()}
    # bar k on the mix grid starts at mix beat 4k; the mapped grid dropped the beats before 0
    first = int(np.sum(dv_time(beat_grid()) <= 0))
    def bar_of(k):          # index into `six` of mix bar k's first 16th
        return (4 * k - first) * 4

    if len(sys.argv) > 1 and sys.argv[1] == "bars":
        n_bars = (len(six) // 4 + first) // 4
        for k in range(5, n_bars):
            i0 = bar_of(k)
            if i0 < 0 or i0 + 16 > len(six):
                continue
            row = []
            for band in ("sub<90", "body 100-250", "crack 2-5k", "cym>8k"):
                e = envs[band]
                v = np.array([e[int(t * sr):int(t * sr) + w].max() for t in six[i0:i0 + 16]])
                ref = np.percentile(e[::50], 99.5)
                row.append("".join("X" if a > 0.6 * ref else "x" if a > 0.3 * ref else "." for a in v))
            t = six[i0]
            print(f"bar {k:3d} dv {t:6.1f}s   kick {row[0]}  body {row[1]}  crack {row[2]}  cym {row[3]}")
        sys.exit()

    secs = dict(SECTIONS)
    n_bars = (len(six) // 4 + first) // 4
    secs["album outro (drums file only)"] = (77, n_bars - 1)
    for name, (b0, b1) in secs.items():
        print(f"\n{name} (bars {b0}-{b1 - 1})   positions 1 e + a 2 e + a 3 e + a 4 e + a")
        for b, e in envs.items():
            acc, n = np.zeros(16), np.zeros(16)
            for k in range(b0, b1):
                i0 = bar_of(k)
                if i0 < 0 or i0 + 16 > len(six):
                    continue
                for p in range(16):
                    i = int(six[i0 + p] * sr)
                    acc[p] += e[i:i + w].max()
                    n[p] += 1
            v = 20 * np.log10(acc / np.maximum(n, 1) + 1e-9)
            v -= v.max()
            print(f"  {b:13s}" + "".join(f"{d:4.0f}" for d in v))
