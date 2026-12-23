"""Two mischief pieces: a thief who is bad at it, and a clock shop after closing."""
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from briefs import start

E = F(1, 2)  # an eighth
S = F(1, 4)  # a sixteenth


def line(p, staff, events, vel, to=None, art="sus"):
    """A line of (onset, note or notes, dur[, art]); velocity moves from `vel` to `to`."""
    to = vel if to is None else to
    first, last = events[0][0], events[-1][0]
    for onset, keys, dur, *own in events:
        along = float((onset - first) / (last - first)) if last > first else 0
        p.add(onset, keys, round(vel + (to - vel) * along), dur, staff=staff, art=own[0] if own else art)


def run(t, step, names):
    """Even notes from beat `t`."""
    return [(t + i * step, n, step) for i, n in enumerate(names)]


def harmony(p, chords):
    for onset, symbol, roman in chords:
        p.chord(onset, symbol, roman)


def thief():
    """The idea: three tiptoes up F major, a slip to G#, and a grab at the wrong note (B).
    The first two grabs get talked back down. The third climbs an octave on the slip itself
    (A G# B, C B D, ...), arrives at the same wrong B, and everything falls off the shelf."""
    p = start("mischief-1")
    harmony(p, [(0, "F", "I"), (4, "Db7", "Ger6"), (6, "C7", "V7"), (8, "D7", "V7/ii"),
                (12, "B7", "subV/IV"), (14, "Bb", "IV"), (15, "C7", "V7"), (16, "Fm", "i"),
                (20, "E", "VII"), (24, "G7", "V7/V"), (26, "F7/Eb", ""), (28, "Dm", "vi"),
                (F(61, 2), "Db7", "Ger6"), (33, "Bdim7", ""), (36, "F", "I"),
                (F(77, 2), "Db7", "Ger6"), (F(79, 2), "F", "I")])

    # clarinet: the thief
    line(p, "cl", [(F(0), "c4", E), (F(1), "f4", E), (F(2), "a4", E), (2 + E, "g#4", E),
                   (3 + E, "b4", 2 + E, "sus"),
                   (F(6), "c5", E), (F(7), "bb4", E), (7 + E, "g4", E)], 92, 88, "stac")
    line(p, "cl", [(F(8), "a4", F(3, 4), "sus"), (F(9), "f#4", E), (F(10), "a4", E), (10 + E, "c5", E),
                   (11 + E, "eb5", 2 + E, "sus"),
                   (F(14), "d5", E), (14 + E, "bb4", E), (F(15), "g4", E)], 92, 84, "stac")
    line(p, "cl", [(F(16), "ab4", F(6))], 56)                       # frozen while someone walks by
    line(p, "cl", [(F(22), "a4", E), (22 + E, "g#4", E), (23 + E, "b4", F(1), "sus"),
                   *run(24 + E, E, ["c5", "b4", "d5", "eb5", "d5", "f5", "gb5", "f5", "ab5", "a5", "g#5"])],
         62, 112, "stac")
    line(p, "cl", [(30 + E, "b5", 2 + E)], 120)
    line(p, "cl", [(F(37), "a4", E), (37 + E, "g#4", E), (38 + E, "b4", F(1), "sus"),
                   (39 + E, "c5", E)], 66, 74, "stac")

    # marimba: the creaks that answer him, then the night watchman, then the shelf
    line(p, "mar", [(F(3), "f5", E), (4 + E, "ab5", E), (F(5), "f5", E), (F(6), "e5", F(1))], 80, 72)
    line(p, "mar", [(8 + E, "d5", E), (9 + E, "c5", E), (F(11), "f#5", E), (12 + E, "a5", E),
                    (F(13), "f#5", E), (F(14), "f5", F(1)), (15 + E, "e5", E)], 78, 70)
    line(p, "mar", [(F(16), "c3", F(1)), (F(17), "f3", F(1)), (F(18), "ab3", E), (18 + E, "g3", E),
                    (19 + E, "b3", 1 + E), (F(21), "g#3", F(1)), (F(22), "e3", F(1)), (F(23), "b2", F(1))],
         104, 74)
    line(p, "mar", [(24 + E, "f4", E), (F(26), "a4", E), (27 + E, "c5", E), (F(29), "d5", E),
                    (30 + E, ["f4", "f5"], F(2))], 74, 116)
    line(p, "mar", run(F(33), S, ["b5", "c6", "a5", "ab5", "a5", "gb5", "f5", "gb5", "eb5", "d5", "eb5", "c5"]),
         112, 90)
    line(p, "mar", [(F(36), "f3", F(1))], 104)
    line(p, "mar", [(F(38), "f5", E), (39 + E, "a4", E)], 58, 70)

    # basses and cellos: his left and right foot, one walking line between them
    def steps(t, notes, vel):
        for i, n in enumerate(notes):
            if n:
                p.add(t + i, n, vel, 1, staff="vc" if i % 2 else "cb", art="pizz")

    steps(0, ["f2", "c3", "a2", None, "db2", "ab2", "c2", "g2"], 88)
    steps(8, ["d2", "a2", "f#2", None, "b1", "f#2", "bb1", "c3"], 86)

    def together(events, vel, to=None):
        """Both sections in octaves; the name is the cello's."""
        line(p, "vc", events, vel, to, "pizz")
        line(p, "cb", [(t, f"{n[:-1]}{int(n[-1]) - 1}", d) for t, n, d in events], vel, to, "pizz")

    together([(F(16), "f2", F(1)), (F(18), "c3", F(1)), (F(20), "e2", F(1)), (F(22), "b2", F(1))], 96, 72)
    together(run(F(24), F(1), ["g3", "f3", "eb3", "a2", "d3", "f3"]), 78, 106)
    p.add(30 + E, "db2", 118, 2, staff="cb", art="pizz")
    p.add(30 + E, ["db3", "ab3"], 114, 2, staff="vc", art="pizz")
    together([(F(36), "f2", F(1))], 108)
    p.add(38 + E, "db3", 66, 1, staff="vc", art="pizz")
    p.add(39 + E, "f2", 78, E, staff="cb", art="pizz")
    p.add(39 + E, "c3", 72, E, staff="vc", art="pizz")
    return p


def clocks():
    """The idea: B C B, a drop to F, and home to E. The marimba ticks in twos, the basses
    swing in threes and the cellos in fours; the grandfather clock tells the tune in the
    wrong key; everyone strikes together, and the last E comes late."""
    p = start("mischief-2")
    harmony(p, [(0, "Em", "i"), (3, "B7b5", "V7b5"), (6, "Em", "i"), (9, "F#7/C#", "V7/V"),
                (12, "G/D", "III"), (15, "D7b5/C", "V7b5/III"), (18, "G/B", "III"), (21, "B7/A", "V7"),
                (24, "Gm/D", ""), (27, "D7b5/Ab", ""), (30, "Gm", ""), (33, "C#dim7", ""),
                (36, "Em", "i"), (39, "B7b5", "V7b5"), (47, "Em", "i")])

    # clarinet: the tune, then a cuckoo every four beats, then the tune at the top
    line(p, "cl", [(F(0), "b4", F(2)), (F(2), "c5", F(1)), (F(3), "b4", F(1)), (F(4), "f4", F(2)),
                   (F(6), "e4", F(2)), (F(8), "g4", F(1)), (F(9), "a#4", F(1)), (F(10), "c#5", F(2))], 88, 84)
    line(p, "cl", [(F(12), "d5", F(2)), (F(14), "eb5", F(1)), (F(15), "d5", F(1)), (F(16), "ab5", F(2)),
                   (F(18), "g5", F(2)), (F(20), "e5", F(1)), (F(21), "f#5", F(1)), (F(22), "d#5", F(2))], 86, 82)
    line(p, "cl", [(F(25), "d5", F(1)), (F(26), "bb4", F(1)), (F(29), "f#5", F(1)), (F(30), "d5", F(1)),
                   (F(33), "bb5", F(1)), (F(34), "g5", F(1)), (F(35), "a#5", F(1))], 74, 108, "stac")
    line(p, "cl", [(F(36), "b5", F(2)), (F(38), "c6", F(1)), (F(39), "b5", F(1)), (F(40), "f5", F(2))], 116, 112)
    line(p, "cl", [(F(47), "e4", F(1))], 62, art="stac")

    # marimba: tick and tock are two lines, taking turns
    def ticktock(t, step, tick, tock, vel, to):
        names = [n for pair in zip(tick, tock) for n in pair]
        line(p, "mar", run(F(t), F(step), names), vel, to)

    ticktock(0, 1,
             ["e6", "e6", "d#6", "e6", "e6", "e6", "d6", "b5", "c6", "b5", "b5", "a5"],
             ["g5", "a5", "a5", "g5", "f#5", "f#5", "g5", "f#5", "f#5", "d5", "b4", "b4"], 74, 66)
    ticktock(24, F(3, 2), ["g5", "f#5", "g5"], ["bb5", "c6", "d6"], 66, 80)
    line(p, "mar", [(F(33), "e5", F(1)), *run(F(34), E, ["bb4", "c#5", "e5", "g5"])], 82, 104)
    for t, pair in enumerate([["g5", "e6"], ["g5", "e6"], ["g5", "e6"], ["a5", "d#6"], ["a5", "d#6"]]):
        p.add(36 + t, pair, 110 if t in (0, 3, 4) else 96, 1, staff="mar")
    line(p, "mar", run(F(42), F(1), ["b5", "f5", "b5"]), 70, 48)
    line(p, "mar", [(F(47), "e5", F(1))], 64)

    # basses: one swing a bar
    for bar, n in enumerate(["e2", "b1", "e2", "c#2", "d2", "c2", "b1", "a1"]):
        p.add(3 * bar, n, 86, 2, staff="cb", art="pizz")
    # cellos: one swing every four beats, creeping upward
    for i, n in enumerate(["b3", "a3", "a#3", "b3", "d4", "d#4"]):
        p.add(1 + 4 * i, n, 80 + 2 * i, 1, staff="vc", art="pizz")
    # the grandfather clock: cellos and basses in octaves
    tune = [(24, "d", 3, 2), (26, "eb", 3, 1), (27, "d", 3, 1), (28, "ab", 2, 2),
            (30, "g", 2, 2), (32, "bb", 2, 1), (33, "c#", 3, 1), (34, "e", 3, 2)]
    for t, letter, octave, dur in tune:
        p.add(t, f"{letter}{octave}", 108, dur, staff="vc", art="pizz")
        p.add(t, f"{letter}{octave - 1}", 96, dur, staff="cb", art="pizz")
    # the strike, and the one that is late
    for t, low, pair, dur in [(36, "e1", ["e2", "b2"], 2), (39, "b1", ["a2", "d#3"], 1), (40, "b1", ["a2", "d#3"], 2)]:
        p.add(t, low, 116, dur, staff="cb", art="pizz")
        p.add(t, pair, 110, dur, staff="vc", art="pizz")
    p.add(47, "e2", 76, 1, staff="cb", art="pizz")
    p.add(47, "e3", 70, 1, staff="vc", art="pizz")
    return p


PIECES = {"mischief-1": thief, "mischief-2": clocks}
