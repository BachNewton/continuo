"""More original riffs in Kerr's style (open strings + hammer-ons/pull-offs, syncopation,
high register, bends), each with a drum part that locks to it, on the t15 rig
(layered, deep, gritty top).

    .venv\\Scripts\\python projects\\08-kerr-rig\\riffs2.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.drums import bars  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.riff import parse_riff_ex  # noqa: E402
from technique import ROUND5  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "renders" / "08-kerr-rig" / "riffs"
RIG = ROUND5["t15-plus-top-grit"]
EMPTY = ". " * 16

RIFFS = {
    # Gallop on the open low D, answered by high notes and a bend.
    "gallop": (126,
        " ".join([">0 . 0 0 >d12 . 0 0 >g10 . 0 0 >bg12 - - -",
                  ">0 . 0 0 >d12 . 0 0 >g10 . hg12 pg10 >d12 - . .",
                  ">0 . 0 0 >d12 . 0 0 >g10 . 0 0 >bg12 - - -",
                  ">A0 . A0 A0 >A12 . A0 A0 >d10 . hd12 pd10 >0 - - -"]),
        {"kick": bars(*["X . x x X . x x X . x x X . . ."] * 3, "X . x x X . x x X . . . X . . ."),
         "snare": bars(*[". . . . X . . . . . . . X . . ."] * 4),
         "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
         "crash": bars("X . . . . . . . . . . . . . . .", EMPTY, "X . . . . . . . . . . . . . . .", EMPTY)}),
    # Half-time swagger: one big hit, space, a slow bend, a hammered tail.
    "swagger": (96,
        " ".join([">0 - - . . . >bd12 - - - d10 . >0 . . .",
                  ">0 - - . . . >bd14 - - - d12 hd14 pd12 . >A0 .",
                  ">0 - - . . . >bd12 - - - d10 . >0 . . .",
                  ">g12 hg14 pg12 d14 >g12 hg14 pg12 d14 >bg15 - - - >0 . . ."]),
        {"kick": bars(*["X . . . . . x . . . x . . . . ."] * 3, "X . . . X . . . X . . . X . . ."),
         "snare": bars(*[". . . . . . . . X . . . . . . ."] * 3, ". . . . . . . . X . . . X . X x"),
         "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
         "open": bars(*[". . . . . . . . . . . . . . x ."] * 3, EMPTY),
         "crash": bars("X . . . . . . . . . . . . . . .", EMPTY, "X . . . . . . . . . . . . . . .", EMPTY)}),
    # Open-string pedal with hammer-ons climbing off it, accents on the off-beats.
    "pedal-climb": (116,
        " ".join(["d0 >hd2 pd0 d0 >hd3 pd0 d0 >hd5 pd0 d0 >hd3 pd0 >0 . >0 .",
                  "d0 >hd2 pd0 d0 >hd3 pd0 d0 >hd5 pd0 d0 >hd7 pd0 >bd10 - - -",
                  "d0 >hd2 pd0 d0 >hd3 pd0 d0 >hd5 pd0 d0 >hd3 pd0 >0 . >0 .",
                  ">0 . >A0 . >d0 . >g0 . >bg12 - - - >g10 . >0 ."]),
        {"kick": bars(*["X . . X . . X . . X . . X . X ."] * 3, "X . X . X . X . X . . . X . X ."),
         "snare": bars(*[". . . . X . . . . . . . X . . ."] * 4),
         "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
         "crash": bars("X . . . . . . . . . . . . . . .", EMPTY, "X . . . . . . . . . . . . . . .", EMPTY)}),
}

if __name__ == "__main__":
    for name, (bpm, riff, drum) in RIFFS.items():
        _, steps = parse_riff_ex(riff)
        assert all(len(v.split()) == steps for v in drum.values()), name
        drums = render_pattern(drum, bpm)
        drums *= 0.1 / np.sqrt(np.mean(drums**2))
        rig = kerr_rig(riff, bpm, **RIG)
        rig *= 0.1 / np.sqrt(np.mean(rig**2))
        n = max(len(rig), len(drums))
        mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.85 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
        report(write_wav(OUT / f"{name}.wav", mix))
