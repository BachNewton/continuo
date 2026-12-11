"""CREPE over the whole isolated vocal, once, cached to renders/19-study-cherry-waves/crepe.npz.

    .venv\\Scripts\\python projects\\19-study-cherry-waves\\vocal_track.py

On this file any audible sound is Chino's voice (it is an isolated vocal), so frames are
gated on loudness, not on CREPE's periodicity (see projects/07-voice/cherry_waves.py).
Periodicity is kept anyway: low periodicity at high level is a cue for breath or grit.
"""
from pathlib import Path

import librosa
import numpy as np

from continuo.pitch import HOP_S, track

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "references" / "Deftones Cherry Waves Vocals Only.mp3"
OUT = ROOT / "renders" / "19-study-cherry-waves"
CACHE = OUT / "crepe.npz"
SR = 22050


def load_mono(sr=SR):
    x, _ = librosa.load(SRC, sr=sr, mono=True)
    return x


def cached():
    if not CACHE.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        x = load_mono()
        t, f0, per, level = track(x, SR, fmin=70.0, fmax=1000.0)
        np.savez(CACHE, t=t, f0=f0, per=per, level=level)
    d = np.load(CACHE)
    return d["t"], d["f0"], d["per"], d["level"]


if __name__ == "__main__":
    t, f0, per, level = cached()
    print(f"{len(t)} frames, hop {HOP_S}s, {t[-1]:.1f}s")
