"""The notes (with octave) sounding in a stem, per eighth note, over a few bars: the
strongest constant-Q peaks, so voicings and register can be read, not just pitch class.

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\voicing.py <stem> <first_bar> [n_bars] [model 4|6] [per_beat]

Each cell lists the loudest notes in that eighth (dB below the cell's strongest; only
those within 15 dB), lowest first. Bars are numbered as in analyze.py (bar 0 = 0:00.6).
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyze import HOP, SR, downbeats, stem  # noqa: E402

if __name__ == "__main__":
    name, b0 = sys.argv[1], int(sys.argv[2])
    nb = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    model = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    per = int(sys.argv[5]) if len(sys.argv) > 5 else 8
    top = librosa.note_to_midi(sys.argv[6]) if len(sys.argv) > 6 else 107   # highest note to list
    db = downbeats()
    s0, s1 = db[b0] - 0.1, db[b0 + nb] + 0.1
    y = stem(name, model)[int(s0 * SR):int(s1 * SR)]
    fmin = librosa.note_to_hz("C1")
    C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=fmin, n_bins=84, bins_per_octave=12))
    C = librosa.amplitude_to_db(C, ref=np.max)
    tf = librosa.times_like(C, sr=SR, hop_length=HOP) + s0
    for b in range(b0, b0 + nb):
        edges = np.linspace(db[b], db[b + 1], per + 1)
        print(f"bar {b} ({db[b]:.2f}s)")
        for i, (a, e) in enumerate(zip(edges[:-1], edges[1:])):
            m = (tf >= a + 0.02) & (tf < e)
            v = C[:, m].mean(axis=1)
            # peaks only (a bin louder than both neighbours), within 15 dB of the best
            v = v[:top - 23]
            pk = [k for k in range(1, len(v) - 1) if v[k] > v[k - 1] and v[k] >= v[k + 1] and v[k] > v.max() - 15]
            cell = " ".join(f"{librosa.midi_to_note(24 + k, unicode=False)}({v[k] - v.max():.0f})" for k in pk)
            print(f"  {i + 1}/{per}  {cell}")
