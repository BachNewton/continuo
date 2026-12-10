"""Six original drum grooves on the Naked Drums kit: three in the spirit of Joey
Jordison (Slipknot), three in the spirit of David Silveria (Korn). Devices, not songs.

    .venv\\Scripts\\python projects\\05-drums\\grooves.py

Notation: one token per sixteenth, X accent, x normal, g ghost, . rest.
Count per bar:  1 e & a 2 e & a 3 e & a 4 e & a
"""
from pathlib import Path

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.drums import bars
from continuo.kit import render_pattern

OUT = Path(__file__).resolve().parents[2] / "renders" / "05-drums"
R = ". . . . . . . . . . . . . . . ."  # an empty bar


# --- Jordison ---------------------------------------------------------------------

CHUG = {
    "kick": bars("X x . x X x . x X x . x X . X .",
                 "X x . x X x . x X x . x . x X x",
                 "X x x x X x x x X x x x X x x x",
                 "X . . . X . . . X . . . X . X ."),
    "snare": bars(". . . . X . . . . . . . X . . .",
                  ". . . . X . . . . . . . X . . .",
                  ". . . . X . . . . . . . X . . g",
                  "X x x x . . . . . . . . . . . ."),
    "hat": bars("x . x . x . x . x . x . x . . .",
                "x . x . x . x . x . x . x . . .",
                R, R),
    "china": bars(". . . . . . . . . . . . . . X .",
                  ". . . . . . . . . . . . . . X .",
                  "X . . . X . . . X . . . X . . .",
                  ". . . . . . . . . . . . . . X ."),
    "crash": bars("X . . . . . . . . . . . . . . .", R, R, R),
    "tom1": bars(R, R, R, ". . . . X x x x . . . . . . . ."),
    "tom3": bars(R, R, R, ". . . . . . . . X x x x . . . ."),
    "tom5": bars(R, R, R, ". . . . . . . . . . . . X x . ."),
}

BLAST = {
    "kick": bars(*["X . x . x . x . x . x . x . x ."] * 2,
                 *["X x x x x x x x X x x x x x x x"] * 2,
                 "X . x . x . x . x . x . x . x .",
                 "X . . . X . . . X . . . X . X ."),
    "snare": bars(*[". x . x . x . x . x . x . x . x"] * 2,
                  *[". . . . . . . . X . . . . . . ."] * 2,
                  ". x . x . x . x . x . x . x . x",
                  "X x x x X x . . . . . . . . . ."),
    "ride": bars(*[". . x . x . x . x . x . x . x ."] * 2, R, R,
                 ". . x . x . x . x . x . x . x .", R),
    "crash": bars("X . . . . . . . . . . . . . . .", R, R, R,
                  "X . . . . . . . . . . . . . . .", R),
    "china": bars(R, R, *["X . . . X . . . X . . . X . . ."] * 2, R,
                  ". . . . . . . . . . . . . . X ."),
    "tom1": bars(R, R, R, R, R, ". . . . . . x x . . . . . . . ."),
    "tom2": bars(R, R, R, R, R, ". . . . . . . . x x . . . . . ."),
    "tom4": bars(R, R, R, R, R, ". . . . . . . . . . x x . . . ."),
    "tom5": bars(R, R, R, R, R, ". . . . . . . . . . . . X x . ."),
}

# A three-sixteenth kick cell run straight through bars 1-3 (48 = 16 x 3), so it
# realigns with the barline only at bar 4. China marks each cell start.
_cells = " ".join(["X x ."] * 16).split()
_china = " ".join(["X . ."] * 16).split()
THREES = {
    "kick": bars(" ".join(_cells[0:16]), " ".join(_cells[16:32]), " ".join(_cells[32:48]),
                 "X . . X . . X . . X . . X . X ."),
    "snare": bars(*[". . . . . . . . X . . . . . . ."] * 3,
                  ". . . . . . . . . . . . . . . ."),
    "china": bars(" ".join(_china[0:16]), " ".join(_china[16:32]), " ".join(_china[32:48]), R),
    "crash": bars("X . . . . . . . . . . . . . . .", R, R,
                  ". . . . . . . . . . . . . . X ."),
    "tom1": bars(R, R, R, "X x x . . . . . . . . . . . . ."),
    "tom2": bars(R, R, R, ". . . X x x . . . . . . . . . ."),
    "tom3": bars(R, R, R, ". . . . . . X x x . . . . . . ."),
    "tom4": bars(R, R, R, ". . . . . . . . . X x x . . . ."),
    "tom5": bars(R, R, R, ". . . . . . . . . . . . X x . ."),
}


# --- Silveria ---------------------------------------------------------------------

BOUNCE = {
    "kick": bars("X . . . . . . x . . X . . . . .",
                 "X . . x . . . x . . X . . . . x",
                 "X . . . . . . x . . X . . . . .",
                 "X . . x . . . . X . . x . . . ."),
    "snare": bars(". . g . X . . g . g . . X . . g",
                  ". . g . X . . g . g . . X . g .",
                  ". . g . X . . g . g . . X . . g",
                  ". . g . X . . g . g . . X g g x"),
    "hat": bars("X g x g X g x g X g x g X g x g",
                "X g x g X g . g X g x g X g . .",
                "X g x g X g x g X g x g X g x g",
                "X g x g X g x g X g x g X g . ."),
    "open": bars(R,
                 ". . . . . . x . . . . . . . X .",
                 R,
                 ". . . . . . . . . . . . . . X ."),
}

SLOUCH = {
    "kick": bars("X . . x . . x . . . . . . x . .",
                 "X . . x . . x . . . . x . . X .",
                 "X . . x . . x . . . . . . x . .",
                 "X . . x . . . . . . . . . . . x"),
    "snare": bars(". . . . . . g . X . . g . . g .",
                  ". . g . . . g . X . . g . g . .",
                  ". . . . . . g . X . . g . . g .",
                  ". . . . . . . . X . . . . . . ."),
    "hat": bars("x . x . x . x . x . x . x . . .",
                "x . x . x . . . x . x . x . . .",
                "x . x . x . x . x . x . x . . .",
                "x . x . x . x . . . . . . . . ."),
    "open": bars(". . . . . . . . . . . . . . X .",
                 ". . . . . . X . . . . . . . X .",
                 ". . . . . . . . . . . . . . X .",
                 R),
    "crash": bars("X . . . . . . . . . . . . . . .", R, R, R),
    "tom2": bars(R, R, R, ". . . . . . . . . . x x . . . ."),
    "tom4": bars(R, R, R, ". . . . . . . . . . . . x x . ."),
    "tom5": bars(R, R, R, ". . . . . . . . . . . . . . X ."),
}

STOP = {
    "kick": bars("X . x . . . . . . x X . . . . .",
                 "X . x . . . . x . . X . . x . .",
                 "X . . . . . . . . . X . . . . .",
                 "X . . x . . x . . x . . x . . ."),
    "snare": bars(". . . . X . . g . . g . X . . g",
                  ". g . . X . . g . . g . X . g .",
                  ". . . . X . . . . . . . X . . .",
                  ". . g g X . g . . g g . X x X X"),
    "hat": bars("x g X g x g X g x g X . x g X g",
                "x g X g x g X g x g X . x g X g",
                R,
                "x g X g x . . . . . . . . . . ."),
    "open": bars(". . . . . . . . . . . x . . . .",
                 ". . . . . . . . . . . x . . . .",
                 ". . . . . . . . . . . . . . X .",
                 R),
    "crash": bars("X . . . . . . . . . . . . . . .", R, R, R),
}


GROOVES = {
    "chug-lock": (150, CHUG,
                  "kick sixteenth cells voiced like guitar chugs under a 2-and-4 backbeat; "
                  "china on the and-of-4; bar 3 straight double-kick sixteenths with china "
                  "quarters; bar 4 descending snare-tom1-tom3-floor fill, kick on the beats"),
    "blast-halftime": (190, BLAST,
                       "traditional blast (kick/snare alternating sixteenths, ride on the "
                       "kick) flipping to a half-time double-kick section with china "
                       "quarters and snare on 3; bar 6 a fast snare-into-tom roll"),
    "threes": (140, THREES,
               "half-time breakdown, snare on 3, over a 3-sixteenth kick cell (X x .) "
               "with china on each cell start: a dotted-eighth polymeter that cycles "
               "through three bars and realigns in bar 4, a tom run grouped 3+3+3+3+4"),
    "ghost-bounce": (98, BOUNCE,
                     "swung sixteenth hats with quarter accents, ghosted snare around a "
                     "dragged 2-and-4, syncopated kick on the and-of-2 and and-of-3; "
                     "open-hat lifts on the and-of-2 and and-of-4"),
    "slouch": (84, SLOUCH,
               "half-time feel, snare only on 3 and laid back, kick syncopations on "
               "the a-of-1 and and-of-2, ghost notes between, eighth hats lifting to "
               "an open hat on the and-of-4; bar 4 thins out to a sparse tom answer"),
    "stop-time": (92, STOP,
                  "hip-hop break: swung sixteenth hats accented on the ands, open-hat "
                  "flick on the a-of-3, ghosted backbeat; bar 3 drops to kick and snare "
                  "only (space), bar 4 kick in dotted eighths under a ghost-note build"),
}

# Feel per groove: Silveria's grooves swing and sit behind the beat.
FEEL = {
    "ghost-bounce": dict(swing=0.2, drag_ms=14),
    "slouch": dict(swing=0.15, drag_ms=22),
    "stop-time": dict(swing=0.28, drag_ms=10),
}


def check(pattern):
    lengths = {v: len(line.split()) for v, line in pattern.items()}
    assert len(set(lengths.values())) == 1, lengths


if __name__ == "__main__":
    for n, (name, (bpm, pattern, _)) in enumerate(GROOVES.items(), 1):
        check(pattern)
        x = render_pattern(pattern, bpm, **FEEL.get(name, {}))
        report(write_wav(OUT / f"{n}-{name}.wav", x))
