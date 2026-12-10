"""Vocal experiments from scratch (no references yet): an original, Chino-flavoured line
on the formant voice in continuo/vocal.py.

The line: D minor, slow (76 bpm), long held vowels that hover and slide, small steps,
a lift to the fourth and a fall back. It starts low and croony, and climbs where the
falsetto variant takes it up an octave.

    .venv\\Scripts\\python projects\\07-voice\\render.py
"""
from dataclasses import replace
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.space import delay, room
from continuo.vocal import Voice, sing

OUT = Path(__file__).resolve().parents[2] / "renders" / "07-voice"
BPM = 76

# (start beat, length in beats, MIDI note, vowel). Touching notes are sung legato.
LINE = [
    (0, 3, 62, "u"),    # D4 "ooh", held
    (3, 1, 60, "u"),    # C4, slides down
    (4, 4, 65, "a"),    # F4 "aah", long, vibrato blooms
    (8, 1.5, 64, "o"),  # E4
    (9.5, 2.5, 62, "o"),  # D4
    (13, 3, 57, "m"),   # A3 hum, settling
]

CROON = Voice(breath=0.3, tilt=1.2)
FALSETTO = Voice(breath=0.6, tilt=2.2, vibrato_cents=20, scoop_semis=0.8, formant_shift=1.05)


def up_octave(line):
    return [(s, d, m + 12, v) for s, d, m, v in line]


def doubled(line, v):
    """Two takes, left and right: each wanders and breathes differently (not a copy)."""
    a = sing(line, BPM, v, seed=1)
    b = sing(line, BPM, replace(v, vibrato_hz=v.vibrato_hz * 1.06), seed=2)
    off = int(0.012 * 48000)  # the second singer is a hair late
    b = np.concatenate([np.zeros(off), b])[: len(a)]
    return np.stack([a, b], axis=1)


VARIANTS = {
    "1-croon": lambda: room(sing(LINE, BPM, CROON), mix=0.2, rt60=0.8),
    "2-falsetto": lambda: room(sing(up_octave(LINE), BPM, FALSETTO), mix=0.25, rt60=1.0),
    "3-doubled-wash": lambda: room(delay(doubled(LINE, CROON), 0.75 * 60 / BPM, feedback=0.35, mix=0.2),
                                   mix=0.45, rt60=3.0),
}

if __name__ == "__main__":
    for name, make in VARIANTS.items():
        report(write_wav(OUT / f"{name}.wav", make()))
