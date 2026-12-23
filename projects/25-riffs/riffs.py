"""Four riffs written as hooks, each with drums that lock to it, on the instruments Kyle
has approved: the Kerr bass rig (projects/08), the recorded kit, the top-66 guitar
(continuo.muse_rig) with its sub.

    .venv\\Scripts\\python projects\\25-riffs\\riffs.py [a b c d]

Each is an AAAB phrase (an idea three times, then an answer that turns it round),
played twice: the second time the drums open up. Lessons it builds on: project 24's
riffs were technique demonstrations, not hooks; project 10's songs were "too simple"
one-idea loops.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "projects" / "08-kerr-rig"))
sys.path.insert(0, str(ROOT / "projects" / "10-songs"))

from continuo import SR  # noqa: E402
from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.muse_rig import render_riff  # noqa: E402
from simple import RESONANT, resonate  # noqa: E402
from songs import finish, level  # noqa: E402

OUT = ROOT / "renders" / "25-riffs"
DROP_C_BASS = (24, 31, 36, 41)
HAT8 = "x . x . x . x . x . x . x . x ."
SN24 = ". . . . X . . . . . . . X . . ."
REST = ". " * 15 + "."
ONE = "X" + " ." * 15


def phrase(a, b):
    """AAAB twice."""
    return [a, a, a, b, a, a, a, b]


def j(*bars):
    return " ".join(bars)


def kit(bpm, **voices):
    return render_pattern({v: j(*bars) for v, bars in voices.items()}, bpm, seed=7)


# --- A: two voices ----------------------------------------------------------------------
def riff_a():
    """D minor, 112 bpm. Kerr bass: a low figure (D, D, F) then silence. Top-66 guitar:
    answers in the gap, climbing each bar (A C D / C D F / D F G A). Bar 4: the lines
    cross in contrary motion, the bass climbing D F G Ab A C# while the guitar falls
    A G F E D C#, meeting on the leading tone."""
    bpm = 112
    low = "0 - . 0 - . 3 - . . . . . . . ."
    low_b = "0 - . 0 - . 3 - 5 - 6 - 7 - 11 -"
    ans = [". . . . . . . . A3 - C4 - D4 - - -",
           ". . . . . . . . C4 - D4 - F4 - - -",
           ". . . . . . . . D4 - F4 - G4 - A4 -",
           "A4 - - - G4 - F4 - E4 - D4 - C#4 - E4 -"]
    bass = j(*phrase(low, low_b), ">0" + " -" * 15)
    gtr = j(*(ans * 2), "D4" + " -" * 15)
    k1, kb = "X . . X . . X . . . . . . . . .", "X . . X . . X . X . X . X . X ."
    sb = ". . . . X . . . . . . . X . X X"
    drums = kit(bpm,
                kick=phrase(k1, kb) + [ONE],
                snare=[SN24, SN24, SN24, sb] * 2 + [REST],
                hat=[HAT8] * 4 + [REST] * 4 + [REST],
                china=[REST] * 4 + [". . x . . . x . . . x . . . x ."] * 3 + [REST] + [REST],
                crash=[ONE] + [REST] * 3 + [ONE] + [REST] * 3 + [ONE])
    b = resonate(kerr_rig(bass, bpm, **RESONANT))
    g = render_riff(gtr, bpm, bass=False)
    return "a-two-voices", [level(b), level(g) * 0.8, level(drums) * 0.85], 9, 240 / bpm


# --- B: the drone on top ------------------------------------------------------------------
def hits(chord, n):
    return " ".join([chord, "-"] * n)


def riff_b():
    """D minor, 96 bpm, top-66 guitar + sub. Power chords D Bb | G A in driving 8ths,
    each change landing early (on the and of 2), with A3 ringing on top of every chord:
    over Bb it is a major 7th, over G an added 9th. The answer lifts the top to C# over
    the A (the leading tone) and the phrase resolves to D with D on top."""
    bpm = 96
    top = "A3"
    bar1 = j(hits(f"D2+A2+{top}", 3), hits(f"A#1+F2+{top}", 5))
    bar2 = j(hits(f"G1+D2+{top}", 3), hits(f"A1+E2+{top}", 5))
    bar2b = j(hits(f"G1+D2+{top}", 3), hits("A1+E2+C#4", 5))
    gtr = j(bar1, bar2, bar1, bar2, bar1, bar2, bar1, bar2b, "D2+A2+D4" + " -" * 15)
    k = "X . . . . . X . X . . . . . . ."
    fill = ". . . . X . . . . . . . X X X X"
    drums = kit(bpm,
                kick=[k] * 8 + [ONE],
                snare=[SN24] * 7 + [fill] + [REST],
                hat=[HAT8] * 4 + [REST] * 4 + [REST],
                ride=[REST] * 4 + ["X . x . X . x . X . x . X . x ."] * 4 + [REST],
                crash=[ONE] + [REST] * 3 + [ONE] + [REST] * 3 + [ONE])
    g = render_riff(gtr, bpm)
    return "b-drone-on-top", [level(g), level(drums) * 0.8], 9, 240 / bpm


# --- C: the hiccup hook -------------------------------------------------------------------
def riff_c():
    """C minor, 124 bpm, Kerr rig in drop C. A unison line you can hum: C, a hiccup rest,
    C C, then G held and a chromatic fall G F# F Eb to C. The answer leaps: C C C, Bb,
    then up to the octave C, Eb, C."""
    bpm = 124
    a = "0 . 0 0 . . 7 - - . 6 5 3 . 0 ."
    b = "0 . 0 0 . . 10 - - . 12 - 15 - 12 -"
    bass = j(*phrase(a, b), ">0" + " -" * 15)
    ka = "X . X X . . X . . . . . . . X ."
    kb = "X . X X . . X . . . X . X . X ."
    drums = kit(bpm,
                kick=phrase(ka, kb) + [ONE],
                snare=[SN24, SN24, SN24, ". . . . X . . . . . . . X . X X"] * 2 + [REST],
                hat=[HAT8] * 4 + [REST] * 4 + [REST],
                open=[REST] * 4 + [". . x . . . x . . . x . . . x ."] * 4 + [REST],
                crash=[ONE] + [REST] * 3 + [ONE] + [REST] * 3 + [ONE])
    b_ = resonate(kerr_rig(bass, bpm, **dict(RESONANT, tuning=DROP_C_BASS)))
    return "c-hiccup-hook", [level(b_), level(drums) * 0.85], 9, 240 / bpm


# --- D: seven -----------------------------------------------------------------------------
def riff_d():
    """E minor in 7/8 (2+2+3 eighths), 132 bpm, top-66 guitar + sub. Palm-muted chugs on
    the low E with a stab at the start of each group: E5, G5, then A5 and Bb5 (the
    tritone). The answer's long group falls chromatically: C5 B5 Bb5."""
    bpm = 132
    a = ">E2:5 mE2 mE2 mE2 >G2:5 mE2 mE2 mE2 >A2:5 - mE2 mE2 >A#2:5 -"
    b = ">E2:5 mE2 mE2 mE2 >G2:5 mE2 mE2 mE2 >C3:5 - >B2:5 - >A#2:5 -"
    end = ">E2:8" + " -" * 13
    gtr = j(*phrase(a, b), end)
    rest7 = ". " * 13 + "."
    one7 = "X" + " ." * 13
    ka = "X . . . . . . . X . . X . ."
    kb = "X . . . . . . . X . X . X ."
    s7 = ". . . . X . . . . . . . X ."
    hat7 = "x . x . x . x . x . x . x ."
    drums = kit(bpm,
                kick=phrase(ka, kb) + [one7],
                snare=[s7, s7, s7, ". . . . X . . . . . . . X X"] * 2 + [rest7],
                hat=[hat7] * 4 + [rest7] * 4 + [rest7],
                china=[rest7] * 4 + [". . X . . . X . . . X . . ."] * 4 + [rest7],
                crash=[one7] + [rest7] * 3 + [one7] + [rest7] * 3 + [one7])
    g = render_riff(gtr, bpm)
    return "d-seven", [level(g), level(drums) * 0.8], 9, 14 * 60 / bpm / 4


RIFFS = {"a": riff_a, "b": riff_b, "c": riff_c, "d": riff_d}

if __name__ == "__main__":
    import time
    for key in [a for a in sys.argv[1:] if a in RIFFS] or list(RIFFS):
        t0 = time.time()
        name, stems, bars, bar_s = RIFFS[key]()
        path = write_wav(OUT / f"{name}.wav", finish(stems, bars, bar_s, 3.0))
        report(path)
        print(f"  {time.time() - t0:.0f}s")
