"""The voice across Chino's range in one phrase: whisper -> dreamy note bent out of tune
and held against the harmony, then resolved -> belt -> scream with grit.

    .venv\\Scripts\\python projects\\07-voice\\range.py
"""
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.space import room
from continuo.vocal import Voice, sing

OUT = Path(__file__).resolve().parents[2] / "renders" / "07-voice"
BPM = 76
PHRASE = [
    (0, 3, 62, "u", {"intensity": 0.08}),                                   # whispered D4
    (3, 4, 64, "a", {"intensity": 0.45, "detune": -45, "resolve_at": 0.7}),  # E4 held flat, resolves
    (7.5, 2, 67, "a", {"intensity": 0.8, "scoop": 1.5, "scoop_ms": 200}),    # belted G4
    (9.5, 3, 69, "a", {"intensity": 1.0, "fall": 3, "fall_ms": 500}),        # screamed A4, falls off
]

if __name__ == "__main__":
    dry = sing(PHRASE, BPM, Voice(breath=0.15, tilt=1.0, vibrato_cents=7))
    report(write_wav(OUT / "range-whisper-to-scream.wav", room(np.stack([dry, dry], axis=1), mix=0.3, rt60=1.4)))
