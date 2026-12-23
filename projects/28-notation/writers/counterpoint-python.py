"""Two pieces of counterpoint for piano.

counterpoint-1, a chase: the idea squeezes between the half steps either side of a note
(D Eb C# D) and then bolts (up a sixth). Each time it returns the leap is wider: a sixth,
a seventh, a ninth. At the top it slows down into the melody (Eb, C#, D in long notes), and
at the end the two voices close in from both sides, Eb over C#, and meet on one D.

counterpoint-2, a polite disagreement: both voices say the same five notes, D C B E D. The
right hand says them slowly, in major; the left hand dryly, in minor, and nods on repeated
notes. Bar 7 is the one moment both thirds sound together. Afterwards each takes the
other's side, and the last bar leaves the third out.
"""
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from briefs import start

S, E, Q, H = F(1, 4), F(1, 2), F(1), F(2)


def line(p, staff, t, notes, vel, to=None, touch=1.0):
    """One voice from beat `t`: (name or names, length) pairs, None for a rest. The
    velocity moves from `vel` to `to`; `touch` is how much of its length a note longer
    than a sixteenth sounds. Returns where the line ends."""
    to = vel if to is None else to
    for i, (name, dur) in enumerate(notes):
        v = round(vel + (to - vel) * i / max(len(notes) - 1, 1))
        if name:
            p.add(t, name, v, dur, hold=dur if dur <= S else dur * F(touch), staff=staff)
        t += dur
    return t


def squeeze(below, note, above):
    """The idea's first half: the note, its upper and lower half steps, the note."""
    return [(note, S), (above, S), (below, S), (note, S)]


def bolt(top, *after):
    """Its second half: the leap lands on an eighth, two sixteenths fall away from it."""
    return [(top, E)] + [(n, S) for n in after]


def turn(a, b, c):
    """What the other voice does under a bolt: two sixteenths in its gap, then an eighth."""
    return [(a, S), (b, S), (c, E)]


def eighths(*names):
    return [(n, E) for n in names]


def sixteenths(*names):
    return [(n, S) for n in names]


def chase():
    p = start("counterpoint-1")
    dry = F(4, 5)
    for beat, symbol, roman in [
        (0, "Dm", "i"), (1, "Gm", "iv"), (2, "A7", "V7"), (3, "Dm", "i"),
        (4, "Am", "v"), (6, "E7b9", "V7/v"), (7, "Am", "v"),
        (8, "Gm", "iv"), (9, "G7", "V7/bVII"), (10, "C7", "V7/III"), (F(23, 2), "F", "III"),
        (12, "Dm", "i"), (13, "A7b9", "V7b9"), (14, "D7b9", "V7b9/iv"),
        (16, "Gm", "iv"), (17, "A7", "V7"), (18, "Bb", "VI"), (19, "Gm", "iv"),
        (20, "Eb", "bII"), (22, "A7", "V7"),
        (24, "Dm/A", "i64"), (25, "A7", "V7"), (26, "Gm", "iv"), (27, "Dm", "i"), (28, "D", "i"),
    ]:
        p.chord(beat, symbol, roman)

    # bar 1: the right hand runs, the left fills each gap it leaves
    line(p, "rh", 0, squeeze("c#5", "d5", "eb5") + bolt("bb5", "a5", "f5")
         + bolt("g5", "e5", "c#5") + [("d5", E), ("f5", E + E)], 104, 92, dry + F(1, 5))
    p.add(0, ["d2", "d3"], 108, E, staff="lh")
    line(p, "lh", 1, turn("g3", "e3", "f3") + turn("e3", "g3", "a2") + turn("d3", "f3", "b3"), 84, 90, dry)

    # bar 2: the left hand has it, a fourth below; the right hand fills
    line(p, "lh", 4, squeeze("g#3", "a3", "bb3") + bolt("f4", "e4", "c4")
         + bolt("d4", "b3", "g#3") + eighths("a3", "c3"), 100, 88, dry)
    line(p, "rh", F(9, 2), [("e5", E)] + turn("a5", "b5", "c6") + turn("b5", "g#5", "f5")
         + sixteenths("e5", "c5", "a4", "f#4"), 88, 78, dry)

    # bar 3: drops low, half a bar each, the leap now a seventh
    line(p, "rh", 8, squeeze("f#4", "g4", "ab4") + bolt("f5", "eb5", "c5")
         + eighths("e5", "g5") + turn("e5", "c5", "f5"), 80, 88, dry)
    line(p, "lh", 8, eighths("bb2", "d3") + turn("b2", "d3", "eb3")
         + squeeze("b2", "c3", "db3") + bolt("bb3", "a3", "f3"), 74, 90, dry)

    # bar 4: a step higher, the leap now a ninth, and the left hand hangs on to its top note
    line(p, "rh", 12, squeeze("g#4", "a4", "bb4") + bolt("bb5", "a5", "f5")
         + eighths("f#5", "a5") + sixteenths("c6", "a5", "f#5", "a5"), 88, 98, dry)
    line(p, "lh", 12, eighths("d3", "e3") + turn("c#3", "e3", "f3")
         + squeeze("c#3", "d3", "eb3") + [("eb4", E + S), ("d4", S)], 82, 100)

    # bar 5: on each other's heels, a squeeze every beat, climbing G A Bb D
    line(p, "lh", 16, squeeze("f#3", "g3", "ab3") + eighths("c#3", "e3")
         + squeeze("a3", "bb3", "cb4") + eighths("g3", "bb3"), 94, 106, dry)
    line(p, "rh", 16, eighths("d5", "bb5") + squeeze("g#5", "a5", "bb5")
         + eighths("f5", "d6") + squeeze("c#6", "d6", "eb6"), 96, 112, dry)

    # bar 6: the squeeze in long notes on top; under it, squeezes linked downhill
    line(p, "rh", 20, [("eb6", H), ("c#6", H)], 120, 114)
    line(p, "rh", 20, [("g5", H), ("g5", H)], 92, 88)
    p.add(20, "eb3", 104, S, staff="lh")
    line(p, "lh", 20, sixteenths("eb4", "bb3", "cb4", "a3", "bb3", "g3", "ab3", "f#3",
                                 "g3", "e3", "f3", "d#3", "e3", "a2", "bb2", "g#2"), 104, 98)

    # bar 7: closing in from both sides
    p.add(24, "f5", 88, E, staff="rh")
    p.add(24, "a1", 100, S, staff="lh")
    line(p, "rh", 24, bolt("d6", "a5", "f5") + bolt("g5", "e5", "c#5") + bolt("d5", "bb4", "g4")
         + [("a4", S), ("f4", S), ("eb4", E)], 114, 108)
    line(p, "lh", 24, turn("a2", "d3", "f3") + turn("e3", "g3", "a3") + turn("bb3", "a3", "g3")
         + [("f3", S), ("a3", S), ("c#4", E)], 96, 110)

    # bar 8: both arrive on one key, then run as one line in octaves
    p.add(28, "d4", 122, Q + E, staff="rh")
    for staff, octave in (("rh", 3), ("lh", 2)):
        line(p, staff, 30, squeeze(f"c#{octave}", f"d{octave}", f"eb{octave}"), 92, 108)
    p.add(31, ["d1", "d2"], 118, Q, staff="lh")
    p.add(31, "d3", 112, Q, staff="rh")
    return p


def disagreement():
    p = start("counterpoint-2")
    for beat, symbol, roman in [
        (0, "G", "I"), (3, "C", "IV"), (6, "Gm", "i"), (7, "Cm", "iv"), (8, "D7", "V7"),
        (9, "G", "I"), (12, "C", "IV"), (13, "F", "bVII"), (15, "Eb", "bVI"), (17, "D7", "V7"),
        (18, "G / Gm", "I / i"), (21, "Gm", "i"), (22, "Cm", "iv"), (24, "G", "I"),
        (25, "C", "IV"), (26, "D7", "V7"), (27, "G5", ""),
    ]:
        p.chord(beat, symbol, roman)
    smooth, dry = F(21, 20), F(1, 2)

    # bars 1-3, the right hand's opinion; bars 4-7, more of it, and louder
    line(p, "rh", 0, [("d5", Q + E), ("c5", E), ("b4", Q), ("e5", H), ("d5", H),
                      ("c5", Q + E), ("a4", E)], 90, 72, smooth)
    line(p, "rh", 9, eighths("b4", "d5") + [("g5", Q + E), ("f5", E), ("e5", Q), ("a5", Q),
                     ("g5", H), ("f5", Q), ("f#5", E), ("a5", E)], 76, 104, smooth)

    # the left hand nods, then says the same thing in minor
    line(p, "lh", 1, [("g3", Q), ("g3", Q), ("c4", Q)], 66, 70, F(2, 5))
    line(p, "lh", 5, eighths("d4", "c4", "bb3", None, "eb4", "eb4", "d4", "f#3"), 84, 76, F(7, 10))
    line(p, "lh", 9, [("g3", Q), ("e3", Q), ("d3", Q), ("c3", Q)], 68, 74, dry)
    line(p, "lh", 13, eighths("f3", "f3", "g3", "f3", "eb3", None, "ab3", "ab3", "a3", "c4"),
         76, 102, F(7, 10))

    # bar 7: both at once, then nobody speaks
    p.add(18, "b5", 112, Q, hold=F(4, 5), staff="rh")
    p.add(18, "d5", 92, Q, hold=F(4, 5), staff="rh")
    p.add(18, "bb3", 110, Q, hold=F(4, 5), staff="lh")
    p.add(18, "g3", 92, Q, hold=F(4, 5), staff="lh")

    # the right hand comes round to minor, the left hand to major
    line(p, "rh", 20, eighths("d5", "c5") + [("bb4", Q), ("eb5", Q), ("d5", H), ("c5", H)], 62, 66, smooth)
    line(p, "lh", 21, eighths("g3", None, "c4", "c4", "d4", "c4", "b3", None, "e4", "e4", "d4", "f#3"),
         54, 66, F(7, 10))

    # bar 10: the first bar again, with the third left unsaid
    p.add(27, "d5", 64, 3, hold=4, staff="rh")
    p.add(28, "g3", 52, Q, hold=F(2, 5), staff="lh")
    p.add(29, ["g2", "g3"], 48, Q, hold=2, staff="lh")
    return p


PIECES = {"counterpoint-1": chase, "counterpoint-2": disagreement}
