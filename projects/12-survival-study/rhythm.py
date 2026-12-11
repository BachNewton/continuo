"""Onset strength of a stem per 16th position, folded to one bar per section: shows
which 16ths a part articulates (the bass and guitar gallop vs straight eighths).
Values: mean spectral-flux onset strength, dB relative to the strongest position.

    .venv\\Scripts\\python projects\\12-survival-study\\rhythm.py <stem> [htdemucs|htdemucs_6s]
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from analyze import HOP, SR, beat_grid  # noqa: E402
from drumgrid import SECTIONS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    stem = sys.argv[1]
    model = sys.argv[2] if len(sys.argv) > 2 else "htdemucs"
    x, sr = sf.read(ROOT / "references" / "stems" / model / "Survival - Muse" / f"{stem}.wav")
    y = librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP, lag=1, max_size=3)
    tf = librosa.times_like(env, sr=SR, hop_length=HOP)
    _, bt = beat_grid()
    six = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(bt[:-1], bt[1:])])
    print(f"{stem} ({model})        1 e + a 2 e + a 3 e + a 4 e + a")
    for name, (s0, s1) in SECTIONS.items():
        acc, n = np.zeros(16), np.zeros(16)
        for k, t in enumerate(six):
            if s0 <= t < s1:
                m = (tf >= t - 0.03) & (tf < t + 0.03)
                acc[(k - 12) % 16] += env[m].max()
                n[(k - 12) % 16] += 1
        v = 20 * np.log10(acc / np.maximum(n, 1) + 1e-9)
        print(f"  {name:13s}" + "".join(f"{d - v.max():4.0f}" for d in v))
