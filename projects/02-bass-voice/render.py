"""Render the bass voice variants and analyze them.

    .venv\\Scripts\\python projects\\02-bass-voice\\render.py

Writes WAVs and PNGs to renders/02-bass-voice/.
"""
from dataclasses import replace
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.voice import BassVoice, finish, note, render_riff

OUT = Path(__file__).resolve().parents[2] / "renders" / "02-bass-voice"

# The same original drop-D riff as project 01, so the two can be compared.
BAR_A = ">0 . 0 0 . 0 3 - 0 . 5 - 6 - 5 3"
BAR_B = ">0 . 0 0 . 0 3 - 0 . 1 - 0 - . ."
BAR_C = ">0 . 0 0 . 0 3 - >A5 - - - A3 - 3 1"
RIFF = " ".join([BAR_A, BAR_B, BAR_A, BAR_C])
BPM = 112

ROUND = BassVoice(sub_level=0.8, body_level=1.0)
GROWL = BassVoice(
    sub_level=0.7, body_level=1.2, wave=0.3,
    cutoff_hz=650.0, env_hz=2600.0, env_decay=0.11, resonance=1.3,
    formant_hz=850.0, formant_q=2.0, formant_db=9.0,
    punch_semitones=0.6, drive=3.0, top_hz=5500.0,
)
GROWL_OCTAVE = replace(GROWL, octave_level=0.7)

VARIANTS = {"1-round": ROUND, "2-growl": GROWL, "3-growl-octave": GROWL_OCTAVE}


def held_notes(v):
    """Open D1, E2 and D3 held: how a single note behaves from attack to release."""
    parts = [note(v, m, 0.9, duration=1.6, tail=0.4) for m in (26, 40, 50)]
    return finish(np.concatenate(parts), v)


def main():
    paths = [write_wav(OUT / f"riff-{name}.wav", render_riff(RIFF, BPM, v))
             for name, v in VARIANTS.items()]
    paths.append(write_wav(OUT / "notes-2-growl.wav", held_notes(GROWL)))
    for p in paths:
        report(p)


if __name__ == "__main__":
    main()
