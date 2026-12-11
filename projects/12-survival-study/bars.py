"""Chords per half bar of "Survival": bar lines from the drum beat grid (downbeat on
beat index 3, where the bass changes and the snare backbeat agree), triad and 7th
templates matched on the "other" stem's chroma (guitars, piano, choir, strings), bass
note from the bass stem's chroma. Prints the three strongest pitch classes too, so a
label can be checked by eye.

    .venv\\Scripts\\python projects\\12-survival-study\\bars.py [start_s] [end_s]
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyze import HOP, NAMES, SR, beat_grid, load  # noqa: E402

QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "5": (0, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10),
        "maj7": (0, 4, 7, 11), "sus4": (0, 5, 7), "dim": (0, 3, 6), "aug": (0, 4, 8)}
PRIOR = {"": 1.0, "m": 1.0, "5": 0.93, "7": 0.95, "m7": 0.95, "maj7": 0.93, "sus4": 0.92, "dim": 0.9, "aug": 0.88}

if __name__ == "__main__":
    s0, s1 = (float(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 260)
    _, bt = beat_grid()
    other, bass = load("other"), load("bass")
    ch = librosa.feature.chroma_cqt(y=other, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C2"), n_octaves=6)
    bch = librosa.feature.chroma_cqt(y=bass, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C1"), n_octaves=3)
    T, lab = [], []
    for r in range(12):
        for q, iv in QUAL.items():
            v = np.zeros(12)
            v[[(r + i) % 12 for i in iv]] = 1
            T.append(PRIOR[q] * v / np.linalg.norm(v))
            lab.append(NAMES[r] + q)
    T = np.array(T)
    # bar lines: beat index 3 mod 4; extend grid backwards to cover the start
    step = np.median(np.diff(bt))
    downs = bt[3::4]
    downs = np.concatenate([np.arange(downs[0] - step * 4, 0, -step * 4)[::-1], downs])
    for k, d in enumerate(downs):
        if not (s0 <= d < s1):
            continue
        cells = []
        for half in (0, 1):
            a, b = d + half * 2 * step, d + (half + 1) * 2 * step
            fa, fb = librosa.time_to_frames([a, b], sr=SR, hop_length=HOP)
            c = np.median(ch[:, fa:fb], axis=1)
            bb = np.mean(bch[:, fa:fb], axis=1)
            name = lab[int(np.argmax(T @ (c / (np.linalg.norm(c) + 1e-9))))]
            top = "".join(NAMES[i].ljust(3) for i in np.argsort(-c)[:4])
            cells.append(f"{name:6s}/{NAMES[int(np.argmax(bb))]:3s} [{top}]")
        print(f"bar {k:3d} {int(d // 60)}:{d % 60:05.2f}  " + "   ".join(cells))
