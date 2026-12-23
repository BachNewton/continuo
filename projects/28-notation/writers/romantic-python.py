"""romantic-1 and romantic-2: piano and cellos.

romantic-1  One idea: A sinks to G#, then falls a long way. It starts as the ninth of the
            dominant and comes back over kinder chords, each time with less behind it. At
            the end the same A and G# are nearly nothing, and the fall never comes.
romantic-2  One idea: up a step, up a fourth, F G C. Every wave reaches further (C, Db, Eb,
            Gb, Ab) while the bass climbs G Ab Bb B C, until F G C itself breaks an octave
            up. Then it runs backwards, and the cellos start the next one.
"""
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from briefs import start

S, E, Q, DQ, H, DH, W = F(1, 4), F(1, 2), F(1), F(3, 2), F(2), F(3), F(4)
LAP = F(1, 16)  # how far a sung note overlaps the next, so lines join


def line(p, t, staff, *notes):
    """A sung line from beat `t`: (names or None for a rest, length, velocity)."""
    for names, dur, vel in notes:
        if names:
            p.add(t, names, vel, dur, hold=dur + LAP, staff=staff)
        t += dur
    return t


def left(p, t, names, vel, step=E, until=None, to=None):
    """The left hand's line, one note per `step`, pedalled to beat `until`. The first note
    is the bass and speaks a little more; `to` slides the loudness towards that velocity."""
    names = names.split()
    end = until if until is not None else t + step * len(names)
    for i, n in enumerate(names):
        v = vel if to is None else vel + (to - vel) * i / len(names)
        at = t + i * step
        p.add(at, n, round(v) + (8 if i == 0 else 0), step, hold=max(end - at, step), staff="lh")


def romantic_1():
    p = start("romantic-1")
    bar = [F(4 * i) for i in range(8)]

    for t, symbol, roman in [
        (0, "G#7b9", "V7b9"), (4, "C#m", "i"), (6, "C#7", "V7/iv"), (8, "F#m", "iv"),
        (10, "B7", "V7/III"), (12, "E", "III"), (14, "G#7", "V7"), (16, "C#m", "i"),
        (18, "G#m/B", "v6"), (20, "D/A", "bII64"), (22, "G#7", "V7"), (24, "A", "VI"),
        (28, "C#m", "i"),
    ]:
        p.chord(t, symbol, roman)

    # Right hand: said aloud, climbs back to the same A, sinks, answers the cellos, stops.
    p.add(0, ["b#4", "d#5", "f#5"], 104, DQ, hold=H, staff="rh")
    line(p, bar[0], "rh", ("a5", DQ, 122), ("g#5", E, 104), ("b#4", Q, 108),
         ("c#5", E, 92), ("d#5", E, 97))
    line(p, bar[1], "rh", (["g#4", "e5"], DQ, 102), ("f#5", E, 98), (["b4", "g#5"], DQ, 106),
         ("c#5", E, 92))
    p.add(bar[2], "c#5", 96, DH, hold=H, staff="rh")  # gone when the A turns into a seventh
    line(p, bar[2], "rh", ("a5", DH, 112), ("f#5", E, 88), ("d#5", E, 82))
    line(p, bar[3], "rh", ("g#5", DQ, 90), ("e5", E, 76), ("b#4", H, 72))
    line(p, bar[4], "rh", ("c#5", H, 54), (None, Q, 0), ("b4", E, 52), ("c#5", E, 56))
    line(p, bar[5], "rh", ("d5", DQ, 66), ("c#5", E, 56), ("f#4", H, 54))
    line(p, bar[6], "rh", ("e4", H, 46), (["e4", "a4"], H, 48))
    p.add(bar[7], ["e4", "g#4"], 38, W, hold=5, staff="rh")

    # Cellos: a tenor under the piano, then the voice that takes the idea over.
    line(p, bar[0], "vc", ("f#3", W, 100), ("e3", H, 88), ("e#3", H, 94), ("f#3", H, 96),
         ("d#3", H, 86), ("e3", H, 76), ("f#3", H, 66))
    line(p, bar[4], "vc", ("e4", H, 84), ("d#4", Q, 78), ("g#3", Q, 70), ("a3", H, 60),
         ("g#3", H, 54), ("e3", DH + E, 48), ("d#3", E, 42))
    p.add(bar[7], "c#3", 40, W, hold=5, staff="vc")

    # Left hand.
    p.add(0, ["g#1", "g#2"], 116, Q, hold=W, staff="lh")
    left(p, bar[0] + 1, "d#3 f#3 a3 f#3 d#3 b#2", 88, until=bar[1], to=82)
    p.add(bar[1], "c#2", 98, E, hold=W, staff="lh")
    left(p, bar[1] + E, "g#2 e3 g#3", 80, until=bar[1] + 2)
    left(p, bar[1] + 2, "b3 g#3 c#3 g#2", 82, until=bar[2])
    left(p, bar[2], "f#2 c#3 a3 f#3", 88, until=bar[2] + 2)
    left(p, bar[2] + 2, "b1 f#2 b2 f#3", 82, until=bar[3], to=74)
    left(p, bar[3], "e2 b2 g#3 e3", 70, until=bar[3] + 2, to=60)
    left(p, bar[3] + 2, "g#2 d#3", 58, step=Q, until=bar[4])
    left(p, bar[4], "c#2 g#2 e3 g#2", 54, until=bar[4] + 2)
    left(p, bar[4] + 2, "b1 d#3", 52, step=Q, until=bar[5])
    left(p, bar[5], "a1 a2 d3 f#3", 52, until=bar[5] + 2)
    left(p, bar[5] + 2, "g#1 d#2", 46, until=bar[6])
    p.add(bar[5] + 3, "b#2", 46, Q, staff="lh")
    left(p, bar[6], "a1 e2 c#3", 42, step=Q, until=bar[7])
    left(p, bar[7], "c#2 g#2 e3", 34, until=bar[7] + 5)
    return p


def romantic_2():
    p = start("romantic-2")
    bar = [F(3 * i) for i in range(10)]

    for t, symbol, roman in [
        (0, "Fm", "i"), (3, "Db", "VI"), (6, "Bbm", "iv"), (9, "Eb7/G", "V65/III"),
        (12, "Ab", "III"), (15, "Gb/Bb", "bII6"), (18, "Bdim7", "vii°7/V"),
        (21, "Fm/C", "i64"), (23, "C7", "V7"), (24, "Fm", "i"),
    ]:
        p.chord(t, symbol, roman)

    # Right hand: the waves.
    line(p, bar[0], "rh", ("f4", E, 50), ("g4", E, 54), ("c5", H, 64))
    line(p, bar[1], "rh", ("ab4", H, 54), ("f4", E, 52), ("g4", E, 57))
    line(p, bar[2], "rh", ("db5", DQ, 70), ("c5", E, 60), ("f4", Q, 54))
    line(p, bar[3], "rh", ("eb4", H, 52), ("ab4", E, 60), ("bb4", E, 67))
    line(p, bar[4], "rh", ("eb5", DQ, 80), ("ab4", E, 66), ("c5", E, 74), ("db5", E, 80))
    line(p, bar[5], "rh", (["bb4", "gb5"], H, 92), ("db5", E, 84), ("eb5", E, 90))
    line(p, bar[6], "rh", (["d5", "ab5"], Q, 104), ("b4", Q, 92), ("f5", E, 104),
         ("g5", E, 112))
    line(p, bar[7], "rh", (["f5", "ab5", "c6"], H, 124), ("bb5", E, 106), ("g5", E, 98))
    line(p, bar[8], "rh", ("ab5", Q, 90), ("c5", DQ, 70), ("g4", E, 54))
    p.add(bar[9], "f4", 48, DH, hold=4, staff="rh")

    # Cellos: the undertow, moving where the piano holds; at the end, the next wave.
    line(p, bar[0], "vc", ("f2", DH, 50))
    line(p, bar[1], "vc", ("db3", DQ, 56), ("eb3", E, 54), ("f3", Q, 60))
    line(p, bar[2], "vc", ("f3", H, 62), ("db3", Q, 58))
    line(p, bar[3], "vc", ("db3", DH, 58))
    line(p, bar[4], "vc", ("c3", DQ, 68), ("eb3", E, 72), ("ab3", Q, 78))
    line(p, bar[5], "vc", ("gb3", Q, 82), ("bb3", Q, 88), ("db4", Q, 94))
    line(p, bar[6], "vc", ("d4", DH, 102))
    line(p, bar[7], "vc", ("f4", H, 114), ("e4", Q, 102))
    line(p, bar[8], "vc", ("f4", Q, 86), ("ab3", H, 64))
    line(p, bar[9], "vc", ("f2", E, 52), ("g2", E, 54))
    p.add(bar[9] + 1, "c3", 56, H, hold=3, staff="vc")

    # Left hand: water, each bar's line its own, the bass sinking to G and climbing to C.
    left(p, bar[0], "f1 c3 ab3 f3 c3 ab2", 44)
    left(p, bar[1], "db2 ab2 db3 f3 db3 ab2", 46)
    left(p, bar[2], "bb1 f2 db3 bb3 f3 bb2", 50, to=46)
    left(p, bar[3], "g1 g2 bb2 eb3 bb3 g3", 46, to=58)
    left(p, bar[4], "ab1 eb2 c3 eb3 ab3 eb3", 60, to=70)
    left(p, bar[5], "bb1 db3 gb3 db4 bb3 gb3", 74, to=84)
    left(p, bar[6], "b1 f2 b2 d3 f3 ab3 b3 ab3 f3 d3 b2 f2", 86, step=S, to=98)
    p.add(bar[7], ["c1", "c2"], 116, S, hold=H, staff="lh")
    left(p, bar[7] + S, "c3 f3 ab3 c4 ab3 f3 c3", 90, step=S, until=bar[7] + 2)
    left(p, bar[7] + 2, "c2 g2 bb2 e3", 90, step=S, to=80)
    left(p, bar[8], "f1 f2 c3 ab3 f3 c3", 72, to=46)
    p.add(bar[9], "f1", 44, Q, hold=4, staff="lh")
    p.add(bar[9] + 1, "ab3", 36, H, hold=3, staff="lh")
    return p


PIECES = {"romantic-1": romantic_1, "romantic-2": romantic_2}
