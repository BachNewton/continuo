"""Original riffs in contrasting styles, to hear each chain in context.

All in drop D, written one token per sixteenth (see continuo/riff.py).

    .venv\\Scripts\\python projects\\02-bass-voice\\riffs.py [riff-name ...]

Renders every riff through every round-3 chain into renders/02-bass-voice/riffs/.
"""
import sys

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.drums import bars, render_pattern
from continuo.fx import rms_normalize

from render import OUT
from round3 import VARIANTS

RIFFS = {
    # Baroque motor rhythm (thread 1 + 2): a D pedal alternating with a descending
    # line, D C Bb A (the lament bass), sequenced down each bar the way Vivaldi
    # spins out a figure. Ends on A, the dominant, to loop back.
    "pedal": (132, " ".join([
        ">0 A5 0 A3 0 A1 0 A0 0 A5 0 A3 0 A1 0 A0",
        ">0 A3 0 A1 0 A0 0 5 0 A3 0 A1 0 A0 0 5",
        ">0 A1 0 A0 0 5 0 3 0 A1 0 A0 0 5 0 3",
        ">0 A0 0 5 0 3 0 2 >A0 - - - >A0 - . .",
    ])),
    # Slow swagger: half-time, space between hits, notes left to ring. The tone gets
    # room to speak, so the sustain and the decay are on show.
    "stomp": (96, " ".join([
        ">0 - - . 0 . >3 - - . 0 . 5 - 3 -",
        ">0 - - . 0 . >3 - - . 0 . 6 - 5 3",
        ">0 - - . 0 . >3 - - . 0 . 5 - 3 -",
        ">A5 - - - A3 - - - >0 - - - - - . .",
    ])),
    # 7/8 (14 sixteenths a bar): stabs and rests that push against the beat, testing
    # how tight the tone is on short, choked notes.
    "seven": (120, " ".join([
        ">0 . 0 0 . 0 >3 . 0 0 . >5 - .",
        ">0 . 0 0 . 0 >3 . 0 0 . >6 - .",
        ">0 . 0 0 . 0 >3 . 0 0 . >5 - .",
        ">0 . 0 0 . 0 >A5 - - - A3 - A1 -",
    ])),
}

# Drum parts, one line per voice, same length as the riff. Kicks lock to the bass
# hits, the way nu-metal drummers lock with the bass.
DRUMS = {
    # Slipknot direction: double-kick sixteenths under the motor rhythm, backbeat snare.
    "pedal": {
        "kick": bars(*["X x x x X x x x X x x x X x x x"] * 3,
                     "X x x x X x x x X . . . X . . ."),
        "snare": bars(*[". . . . X . . . . . . . X . . ."] * 3,
                      ". . . . X . . . X . . . X . . ."),
        "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
        "crash": bars("X . . . . . . . . . . . . . . .",
                      ". . . . . . . . . . . . . . . .",
                      "X . . . . . . . . . . . . . . .",
                      ". . . . . . . . X . . . X . . ."),
    },
    # Korn / Silveria direction: half-time hip-hop groove. Snare on beat 3, ghost notes
    # in between, busy sixteenth hats with an open-hat lift, a fill in bar 4.
    "stomp": {
        "kick": bars(*["X . . . . . x . . . x . . . . ."] * 3,
                     "X . . . x . . . X . . . . . . ."),
        "snare": bars(*[". . g . . . . . X . . g . . g ."] * 3,
                      ". . . . . . . . X . . . x g X x"),
        "hat": bars(*["x g x g x g x g x g x g x g . g"] * 3,
                    "x . x . x . x . x . x . . . . ."),
        "open": bars(*[". . . . . . . . . . . . . . x ."] * 3,
                     ". . . . . . . . . . . . . . . ."),
        "crash": bars("X . . . . . . . . . . . . . . .", *[". " * 16] * 3),
    },
    # 7/8: kicks on the bass stabs, snare on the accents.
    "seven": {
        "kick": bars(*["X . x x . x . . x x . . . ."] * 3,
                     "X . x x . x . . . . x . x ."),
        "snare": bars(*[". . . . . . X . . . . X . ."] * 3,
                      ". . . . . . X . . . . . X ."),
        "hat": bars(*["x . x . x . x . x . x . x ."] * 4),
        "crash": bars("X . . . . . . . . . . . . .", *[". " * 14] * 3),
    },
}

CHAINS = ("r3-1-bite", "r3-3-deep-grit")  # bite + grit was too electronic


def with_drums(bass, riff_name, bpm, drum_level=0.9):
    drums = render_pattern(DRUMS[riff_name], bpm)
    n = max(len(bass), len(drums))
    bass = np.pad(rms_normalize(bass), (0, n - len(bass)))
    drums = np.pad(rms_normalize(drums, 0.1 * drum_level), (0, n - len(drums)))
    return bass + drums


if __name__ == "__main__":
    names = sys.argv[1:] or list(RIFFS)
    for riff_name in names:
        bpm, riff = RIFFS[riff_name]
        for chain_name in CHAINS:
            chain = chain_name.removeprefix("r3-")
            bass = VARIANTS[chain_name](riff=riff, bpm=bpm)
            report(write_wav(OUT / "riffs" / f"{riff_name}-{chain}.wav", bass))
            report(write_wav(OUT / "riffs" / f"{riff_name}-{chain}-drums.wav",
                             with_drums(bass, riff_name, bpm)))
        report(write_wav(OUT / "riffs" / f"{riff_name}-drums-only.wav",
                         render_pattern(DRUMS[riff_name], bpm)))
