"""Kyle's favourite fall so far, `fall-gallop`, rewritten in beats so its sheet music
shows in the Score window. Same notes and rhythm as fall.py's gallop.

The climb: A falls to G# in octaves, short-long, three times, an octave higher and
louder each time. Then the fall, five notes to the beat (quintuplet sixteenths):
the long notes (two fifths of a beat) land on A and F#, the dissonances against the
G# dominant; the short runs between them spell G#7 (G# B# D# F#) on the way down,
4, 2, then 4 notes long, so the gallop stumbles. It stops on a low G# with A above:
still unresolved.

`add_gallop` writes it into any Piece, at any start, in any key (`up` = an interval
such as "m2"), so the next steps can build on it.

    .venv\\Scripts\\python projects\\22-romantic\\gallop.py
"""
from fractions import Fraction as F

from music21 import pitch

from continuo.score import Piece, music21_name

FIFTH = F(1, 5)
LENGTH = F(48, 5)  # 9.6 beats from the first sigh to the final low octave

FALL = [  # (shorts, long)
    ([], "a5"),
    (["g#5", "d#5", "b#4", "g#4"], "f#4"),
    (["d#4", "b#3"], "a3"),
    (["g#3", "d#3", "b#2", "g#2"], "f#2"),
]


def tr(name, up=None):
    """Transpose one of our note names ('g#3') by an interval ('m2'), keeping
    correct spelling (G# up a minor 2nd is A, A is Bb)."""
    if not up:
        return name
    q = pitch.Pitch(music21_name(name)).transpose(up)
    return q.name.lower().replace("-", "b") + str(q.octave)


def add_gallop(p, t0=F(0), up=None, label=True, end_hold=3):
    """The climb and the fall from beat `t0`. Returns the beat the final low octave
    lands on."""
    t = F(t0)
    for octave, vel in ((2, 108), (3, 116), (4, 124)):
        p.add(t, [tr(f"a{octave}", up), tr(f"a{octave + 1}", up)], vel, F(1, 2))
        p.add(t + F(1, 2), [tr(f"g#{octave}", up), tr(f"g#{octave + 1}", up)], vel - 10, F(3, 2))
        t += 2
    for g, (shorts, long_n) in enumerate(FALL):
        for n in shorts:
            p.add(t, tr(n, up), 104 + 4 * g, FIFTH, hold=FIFTH * F(13, 10))
            t += FIFTH
        p.add(t, tr(long_n, up), 122, 2 * FIFTH, hold=FIFTH * F(26, 10))
        t += 2 * FIFTH
    p.add(t, [tr("g#1", up), tr("g#2", up)], 118, end_hold)
    p.add(t, [tr("a3", up)], 116, end_hold, staff="rh")
    if label:
        p.chord(t0, "N.C.", "(V)")              # bare octaves: A sighing onto G#
        p.chord(t0 + 6, "G#7b9", "V7b9")
        p.chord(t, "G#(b9)", "V(b9)")           # A over G#: still the dominant, unresolved
    return t


def gallop():
    p = Piece("gallop", bpm=80)
    add_gallop(p)
    return p


if __name__ == "__main__":
    gallop().save("22-romantic/gallop")
