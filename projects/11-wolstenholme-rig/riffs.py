"""More original Muse-style riffs, each with a drum part that answers the bass instead of
just backing it: the drums fill the gaps the bass leaves, push against its accents, and
change texture with it. Calm wide rig (render.py round 5's base, "14").

Standard tuning; riff string letters D A d g are E A D G here.

    .venv\\Scripts\\python projects\\11-wolstenholme-rig\\riffs.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.drums import bars  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.riff import parse_riff  # noqa: E402
from continuo.wolstenholme import wolstenholme_rig  # noqa: E402
from render import CALM, OUT  # noqa: E402

E = ". " * 16

RIFFS = {
    # Broken chords in relentless sixteenths, i-VI-VII-V in E minor (Em C D B): the
    # Bach/Romantic Muse. Drums: kick on the bass's chord changes and the "a" of 2,
    # snare backbeat with ghosts weaving between the arpeggio notes, ride bell on the
    # off-beats instead of hats, and a tom answer in the last bar where the bass breaks.
    "arpeggio-drive": (126, " ".join([
        "0 A7 d9 A7 0 A7 d9 A7 0 A7 d9 A7 0 A7 d9 A7",
        "A3 d5 g5 d5 A3 d5 g5 d5 A3 d5 g5 d5 A3 d5 g5 d5",
        "A5 d7 g7 d7 A5 d7 g7 d7 A5 d7 g7 d7 A5 d7 g7 d7",
        ">A2 d4 g4 d4 A2 d4 g4 d4 >A2 - >d4 - >0 - - -"]),
        {"kick": bars(*["X . . . . . . x . . X . . . . ."] * 3, "X . . . . . . x . . . . . . . ."),
         "snare": bars(*[". . g . X . . . . g . . X . . g"] * 3, ". . g . X . . . X . . . . . . ."),
         "ride": bars(*[". . x . . . x . . . x . . . x ."] * 4),
         "tom1": bars(E, E, E, ". . . . . . . . . . . . x x . ."),
         "tom3": bars(E, E, E, ". . . . . . . . . . . . . . x x"),
         "crash": bars("X . . . . . . . . . . . . . . .", E, E, E)}),
    # Call and response: the bass plays a short phrase and stops; the drums answer in the
    # gap (toms, then a snare roll), and only lock together with the bass on the last bar.
    "call-response": (112, " ".join([
        ">0 0 12 0 >10 - 7 - . . . . . . . .",
        ">0 0 12 0 >10 - 12 - . . . . . . . .",
        ">0 0 12 0 >10 - 7 - . . . . . . . .",
        ">0 0 12 0 >10 0 12 0 >A7 0 A5 0 >3 2 0 ."]),
        {"kick": bars(*["X . . . X . . . . . . . . . . ."] * 3, "X . . . X . . . X . . . X . X ."),
         "snare": bars(". . . . . . . . . . . . X g X X", ". . . . . . . . . . X . . . X .",
                       ". . . . . . . . . . . . X X X X", ". . . . X . . . . . . . X . . ."),
         "tom1": bars(". . . . . . . . X . X . . . . .", E, ". . . . . . . . X X . . . . . .", E),
         "tom3": bars(". . . . . . . . . . . X . . . .", ". . . . . . . . X . . . X . . .",
                      ". . . . . . . . . . X X . . . .", E),
         "hat": bars(*["x . x . x . x . . . . . . . . ."] * 3, "x . x . x . x . x . x . x . x ."),
         "crash": bars("X . . . . . . . . . . . . . . .", E, E, "X . . . . . . . . . . . . . . .")}),
    # Half-time swagger with a chromatic slide down the octave. Drums: snare only on 3,
    # kick pushes the off-beats the bass skips, busy sixteenth hats with open lifts.
    "chromatic-swagger": (100, " ".join([
        ">0 0 12 0 >11 - 0 >10 - 0 >9 - 7 - 5 -",
        ">0 0 12 0 >11 - 0 >10 - 0 >9 - 7 - 3 -",
        ">0 0 12 0 >11 - 0 >10 - 0 >9 - 7 - 5 -",
        ">0 . 0 . >A7 - - - >A5 - - - >3 - 2 -"]),
        {"kick": bars(*["X . . . . x . . x . . . . x . ."] * 3, "X . X . X . . . X . . . X . X ."),
         "snare": bars(*[". . . . . . . . X . . g . . g ."] * 3, ". . . . . . . . X . . . X . X X"),
         "hat": bars(*["x x x x x x x x x x x x x x . x"] * 3, "x . x . x . x . x . x . . . . ."),
         "open": bars(*[". . . . . . . . . . . . . . x ."] * 3, E),
         "crash": bars("X . . . . . . . . . . . . . . .", E, "X . . . . . . . . . . . . . . .", E)}),
}

if __name__ == "__main__":
    for name, (bpm, riff, drum) in RIFFS.items():
        _, steps = parse_riff(riff)
        assert all(len(v.split()) == steps for v in drum.values()), name
        drums = render_pattern(drum, bpm)
        drums *= 0.1 / np.sqrt(np.mean(drums**2))
        rig = wolstenholme_rig(riff, bpm, **CALM)
        rig = rig * 0.1 / np.sqrt(np.mean(rig**2))
        n = max(len(rig), len(drums))
        mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.9 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
        report(write_wav(OUT / "riffs" / f"{name}.wav", mix))
