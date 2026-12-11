"""Drum-stem energy per 16th position in four bands, folded to one bar per section, to
tell kick (sub), toms/snare body, snare crack and cymbals apart. Values are dB relative
to the loudest position in that band. Also prints, per bar, which 16ths carry a kick
or a snare, to find the fills.

    .venv\\Scripts\\python projects\\18-study-sextape\\drumgrid.py [bars]
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal as sg

sys.path.insert(0, str(Path(__file__).parent))
from analyze import STEMS, beat_grid  # noqa: E402

BANDS = {"sub<90": (None, 90), "body 100-250": (100, 250), "crack 2-5k": (2000, 5000), "cym>8k": (8000, None)}
# (first bar, last bar) inclusive; bar numbers as printed by bars.py
SECTIONS = {
    "intro": (1, 8), "verse 1": (9, 16), "drums in (F)": (17, 20), "verse 2": (21, 28),
    "pre-chorus": (29, 36), "chorus a": (37, 44), "chorus b": (45, 52), "break": (53, 56),
    "verse 3": (57, 64), "bridge (F)": (65, 72), "chorus 2a": (73, 80), "chorus 2b": (81, 88),
}


def env(x, sr, lo, hi):
    if lo and hi:
        sos = sg.butter(4, (lo, hi), btype="band", fs=sr, output="sos")
    elif lo:
        sos = sg.butter(4, lo, btype="high", fs=sr, output="sos")
    else:
        sos = sg.butter(4, hi, btype="low", fs=sr, output="sos")
    return np.abs(sg.sosfiltfilt(sos, x))


def sixteenths(bt):
    return np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(bt[:-1], bt[1:])])


if __name__ == "__main__":
    x, sr = sf.read(STEMS / "drums.wav")
    x = x.mean(axis=1)
    _, bt = beat_grid()
    six = sixteenths(bt)
    w = int(0.04 * sr)
    envs = {k: env(x, sr, *v) for k, v in BANDS.items()}
    peak = {k: np.array([e[int(t * sr):int(t * sr) + w].max() for t in six]) for k, e in envs.items()}
    if "bars" in sys.argv:
        # per bar: K = kick (sub within 6 dB of the section's loudest), S = snare crack, T = tom body
        for b in range(17, 90):
            i = (b - 1) * 16
            if i + 16 > len(six):
                break
            ref = {k: np.percentile(v, 98) for k, v in peak.items()}
            row = []
            for j in range(16):
                k = 20 * np.log10(peak["sub<90"][i + j] / ref["sub<90"] + 1e-9) > -8
                s = 20 * np.log10(peak["crack 2-5k"][i + j] / ref["crack 2-5k"] + 1e-9) > -8
                t = 20 * np.log10(peak["body 100-250"][i + j] / ref["body 100-250"] + 1e-9) > -6
                row.append("B" if k and s else "K" if k else "S" if s else "t" if t else ".")
            print(f"bar {b:3d} {six[i]:6.1f}s  " + " ".join("".join(row[q:q + 4]) for q in range(0, 16, 4)))
        sys.exit()
    for name, (b0, b1) in SECTIONS.items():
        print(f"\n{name} (bars {b0}-{b1}, {six[(b0 - 1) * 16]:.1f}s)   positions 1 e + a 2 e + a 3 e + a 4 e + a")
        for b, pk in peak.items():
            seg = pk[(b0 - 1) * 16:b1 * 16].reshape(-1, 16)
            v = 20 * np.log10(seg.mean(axis=0) + 1e-9)
            v -= v.max()
            print(f"  {b:13s}" + "".join(f"{d:4.0f}" for d in v))
