"""Chords per half bar of "Sextape": bar lines from analyze.beat_grid (beat index 0 is a
downbeat), triad / 7th / add9 / sus templates matched on the chroma of the 6-stem
guitar + piano + other (all the harmony instruments), bass note from the bass stem's
chroma. Prints the four strongest pitch classes too, so a label can be checked by eye.

    .venv\\Scripts\\python projects\\18-study-sextape\\bars.py [start_s] [end_s]
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyze import HOP, NAMES, SR, beat_grid, load  # noqa: E402

QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "5": (0, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10),
        "7": (0, 4, 7, 10), "add9": (0, 2, 4, 7), "madd9": (0, 2, 3, 7), "sus2": (0, 2, 7),
        "sus4": (0, 5, 7), "6": (0, 4, 7, 9), "m11": (0, 3, 5, 7, 10)}
PRIOR = {"": 1.0, "m": 1.0, "5": 0.93, "maj7": 0.95, "m7": 0.95, "7": 0.9, "add9": 0.94,
         "madd9": 0.94, "sus2": 0.93, "sus4": 0.9, "6": 0.9, "m11": 0.9}


def templates():
    T, lab = [], []
    for r in range(12):
        for q, iv in QUAL.items():
            v = np.zeros(12)
            v[[(r + i) % 12 for i in iv]] = 1
            T.append(PRIOR[q] * v / np.linalg.norm(v))
            lab.append(NAMES[r] + q)
    return np.array(T), lab


if __name__ == "__main__":
    s0, s1 = (float(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 245)
    _, bt = beat_grid()
    harm = load("guitar", six=True) + load("piano", six=True) + load("other", six=True)
    bass = load("bass")
    ch = librosa.feature.chroma_cqt(y=harm, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C2"), n_octaves=6)
    bch = librosa.feature.chroma_cqt(y=bass, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C1"), n_octaves=3)
    T, lab = templates()
    for k in range(0, len(bt) - 4, 4):
        d = bt[k]
        if not (s0 <= d < s1):
            continue
        cells = []
        for half in (0, 1):
            a, b = bt[k + 2 * half], bt[k + 2 * half + 2]
            fa, fb = librosa.time_to_frames([a, b], sr=SR, hop_length=HOP)
            c = np.median(ch[:, fa:fb], axis=1)
            bb = np.mean(bch[:, fa:fb], axis=1)
            name = lab[int(np.argmax(T @ (c / (np.linalg.norm(c) + 1e-9))))]
            top = "".join(NAMES[i].ljust(3) for i in np.argsort(-c)[:4])
            cells.append(f"{name:7s}/{NAMES[int(np.argmax(bb))]:3s} [{top}]")
        print(f"bar {k // 4 + 1:3d} {int(d // 60)}:{d % 60:05.2f}  " + "   ".join(cells))
