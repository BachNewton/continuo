"""Onset strength of a stem per 16th position, folded to one bar per section: which 16ths
a part articulates (the bass's anticipation on the 4+, the guitar's quarter-note
arpeggio vs the echo filling in the 16ths). Values: mean spectral-flux onset strength,
dB relative to the strongest position.

    .venv\\Scripts\\python projects\\18-study-sextape\\rhythm.py <stem> [htdemucs|htdemucs_6s]
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from analyze import HOP, SONG, SR, beat_grid  # noqa: E402
from drumgrid import SECTIONS, sixteenths  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    stem = sys.argv[1]
    model = sys.argv[2] if len(sys.argv) > 2 else "htdemucs"
    x, sr = sf.read(ROOT / "references" / "stems" / model / SONG / f"{stem}.wav")
    y = librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP, lag=1, max_size=3)
    tf = librosa.times_like(env, sr=SR, hop_length=HOP)
    _, bt = beat_grid()
    six = sixteenths(bt)
    print(f"{stem} ({model})          1 e + a 2 e + a 3 e + a 4 e + a")
    for name, (b0, b1) in SECTIONS.items():
        acc, n = np.zeros(16), np.zeros(16)
        for k in range((b0 - 1) * 16, min(b1 * 16, len(six))):
            m = (tf >= six[k] - 0.03) & (tf < six[k] + 0.03)
            acc[k % 16] += env[m].max()
            n[k % 16] += 1
        v = 20 * np.log10(acc / np.maximum(n, 1) + 1e-9)
        print(f"  {name:15s}" + "".join(f"{d - v.max():4.0f}" for d in v))
