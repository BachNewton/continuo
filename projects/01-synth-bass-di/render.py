"""Render the synthesized bass DI variants and analyze them.

    .venv\\Scripts\\python projects\\01-synth-bass-di\\render.py

Writes WAVs and PNGs to renders/01-synth-bass-di/.
"""
from dataclasses import replace
from pathlib import Path

import numpy as np

from continuo import SR
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.bass import FINGER, INCH, PICK, Bass, note, pickup_filter, render_riff

OUT = Path(__file__).resolve().parents[2] / "renders" / "01-synth-bass-di"

# An original drop-D riff in D minor: motor-rhythm sixteenths with a chromatic turn.
BAR_A = ">0 . 0 0 . 0 3 - 0 . 5 - 6 - 5 3"
BAR_B = ">0 . 0 0 . 0 3 - 0 . 1 - 0 - . ."
BAR_C = ">0 . 0 0 . 0 3 - >A5 - - - A3 - 3 1"
RIFF = " ".join([BAR_A, BAR_B, BAR_A, BAR_C])
BPM = 112

NECK = Bass()
BRIDGE = replace(Bass(), pickup_from_bridge=1.75 * INCH, pickup_resonance_hz=3400.0)

VARIANTS = {
    "riff-finger-neck": (NECK, FINGER),
    "riff-finger-bridge": (BRIDGE, FINGER),
    "riff-pick-bridge": (BRIDGE, PICK),
}


def single_notes():
    """Three held notes across the range: open low D, E2 (A string fret 7), D3 (d string fret 12)."""
    parts = []
    for string, fret in [(0, 0), (1, 7), (2, 12)]:
        parts.append(note(NECK, FINGER, string, fret, 0.85, duration=2.5, tail=0.5, seed=fret))
    return pickup_filter(np.concatenate(parts), NECK)


def main():
    paths = [write_wav(OUT / "notes-finger-neck.wav", single_notes())]
    for name, (bass, pluck) in VARIANTS.items():
        paths.append(write_wav(OUT / f"{name}.wav", render_riff(RIFF, BPM, bass, pluck)))
    for p in paths:
        report(p)


if __name__ == "__main__":
    main()
