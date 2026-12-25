"""The Crafter's 12 recorded touches, softest to hardest: the same phrase on each, equally loud.

Low strings first, then up the neck, then a chord. A little room, nothing else.

    .venv\\Scripts\\python projects\\27-howto-music\\touches.py
"""
import re

import numpy as np

from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import match_lufs
from continuo.sampler import CRAFTER, Instrument, Timeline, midi
from continuo.space import room
from continuo.score import RENDERS

PHRASE = [(0, "e2"), (1, "b2"), (2, "e3"), (3, "g3"), (4, "a2"), (5, "e3"), (6, "a3"),  # half beats
          (8, "e4"), (9, "f#4"), (10, "a4"), (11, "b4"), (12, "g2"), (12, "d3"), (12, "g3"), (12, "b3")]
STEP, RING = 0.36, 8 * 0.36
OUT = RENDERS / "27-howto-music"


def touches():
    """[(lowest velocity, highest)] of each layer, softest first."""
    text = CRAFTER.read_text(encoding="utf8", errors="replace")
    return sorted({(int(a), int(b)) for a, b in re.findall(r'loVel="(\d+)"\s+hiVel="(\d+)"', text)})


def phrase(low, high):
    guitar = Instrument(CRAFTER, extend=False, tight=True, layer=(low + high) // 2, keyswitched=True)
    guitar.slope = -0.15
    guitar, out = guitar.even(), Timeline()
    for at, key in PHRASE:
        until = 8 if at < 8 else 12 if at < 12 else 20  # it rings until the hand moves
        out.add(0.05 + at * STEP, guitar.note(midi(key), 46, (until - at) * STEP))
    x = out.render(tail=0.6)
    return match_lufs(room(x, mix=0.12, rt60=0.9), -20)


if __name__ == "__main__":
    row = []
    for i, (low, high) in enumerate(touches(), 1):
        x = phrase(low, high)
        write_wav(OUT / f"touch-{i:02d}.wav", x, norm=False)
        print(f"touch {i:2d}  velocity {low}-{high}  {len(x) / SR:.1f} s  peak {20 * np.log10(np.abs(x).max()):.1f} dBFS")
        row += [x, np.zeros((SR // 2, 2))]
    write_wav(OUT / "touch-all-12-in-a-row.wav", np.concatenate(row), norm=False)
