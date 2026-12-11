"""Onset strength of a stem per 16th position, folded to one bar per section: which 16ths
a part articulates (guitar strums, bass hammer-ons) and how strongly. Values: mean
spectral-flux onset strength, dB relative to the strongest position. Sections come in
bar pairs (the riff is two bars long), so each row shows both bars of the cycle.

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\rhythm.py <stem> [4|6]
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyze import HOP, SR, beat_grid, stem  # noqa: E402
from drumgrid import SECTIONS  # noqa: E402

if __name__ == "__main__":
    name = sys.argv[1]
    model = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    y = stem(name, model)
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP, lag=1, max_size=3)
    tf = librosa.times_like(env, sr=SR, hop_length=HOP)
    bt = beat_grid()
    six = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(bt[:-1], bt[1:])])
    secs = {"intro": (0, 4), **SECTIONS}
    print(f"{name} (htdemucs{'_6s' if model == 6 else ''}), two bars: 1 e + a 2 e + a 3 e + a 4 e + a | 1 e + a ...")
    for sec, (b0, b1) in secs.items():
        acc, n = np.zeros(32), np.zeros(32)
        for k in range(b0, b1 - 1, 2):
            for p in range(32):
                i = 16 * k + p
                if i < len(six):
                    m = (tf >= six[i] - 0.03) & (tf < six[i] + 0.03)
                    acc[p] += env[m].max()
                    n[p] += 1
        v = 20 * np.log10(acc / np.maximum(n, 1) + 1e-9)
        v -= v.max()
        print(f"  {sec:15s}" + "".join(f"{d:4.0f}" for d in v[:16]) + "  |" + "".join(f"{d:4.0f}" for d in v[16:]))
