"""Drum-stem energy per 16th position in four bands, folded to one bar per section, to
tell kick (sub), toms/snare body, snare crack and cymbals apart. Values are dB relative
to the loudest position in that band.

    .venv\\Scripts\\python projects\\12-survival-study\\drumgrid.py
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal as sg

sys.path.insert(0, str(Path(__file__).parent))
from analyze import STEMS, beat_grid  # noqa: E402

BANDS = {"sub<90": (None, 90), "body 100-250": (100, 250), "crack 2-5k": (2000, 5000), "cym>8k": (8000, None)}
SECTIONS = {"intro b": (16, 31.5), "verse": (35, 90), "pre 96-108": (96, 108), "108-120": (108, 120),
            "120-134": (120, 134), "134-176": (134, 176), "176-232": (176, 232), "232-250": (232, 250)}


def env(x, sr, lo, hi):
    if lo and hi:
        sos = sg.butter(4, (lo, hi), btype="band", fs=sr, output="sos")
    elif lo:
        sos = sg.butter(4, lo, btype="high", fs=sr, output="sos")
    else:
        sos = sg.butter(4, hi, btype="low", fs=sr, output="sos")
    return np.abs(sg.sosfiltfilt(sos, x))


if __name__ == "__main__":
    x, sr = sf.read(STEMS / "drums.wav")
    x = x.mean(axis=1)
    _, bt = beat_grid()
    phase = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    six = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(bt[:-1], bt[1:])])
    w = int(0.04 * sr)
    envs = {k: env(x, sr, *v) for k, v in BANDS.items()}
    for name, (s0, s1) in SECTIONS.items():
        print(f"\n{name} ({s0}-{s1}s)   positions 1 e + a 2 e + a 3 e + a 4 e + a")
        for b, e in envs.items():
            acc = np.zeros(16)
            n = np.zeros(16)
            for k, t in enumerate(six):
                if s0 <= t < s1:
                    i = int(t * sr)
                    acc[(k - phase * 4) % 16] += e[i:i + w].max()
                    n[(k - phase * 4) % 16] += 1
            v = 20 * np.log10(acc / np.maximum(n, 1) + 1e-9)
            v -= v.max()
            print(f"  {b:13s}" + "".join(f"{d:4.0f}" for d in v))
