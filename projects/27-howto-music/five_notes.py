"""21b: five notes handed down. Kyle's own cell, G F# D E B (bars 11 and 15 of his tune), is a family heirloom.

One clock for the whole piece, 68 to the minute; each generation says the cell in its own time.

- **A, the grandparents:** his rhythm four times as slow, so five notes fill four bars, in bowed
  cellos over strings that hold still.
- **B, the grandchildren:** the cell at his speed and quicker on the Soft Piano: upside down (B C E D
  G), from other notes (C B G A E), one note changed. Under it 17c's string movement on the synth
  strings: one part flows in eighths while the others hold.
- **C, the dream:** the cell in even sixteenths is the five; the left hand goes round in threes, and
  the chords change underneath. Both patterns start over with each chord, as in 18a. They meet on
  sixteenths 1, 16 and 31, and that is where the heartbeat falls: 31 and the next 1 make its lub-dub.
- **Home:** both generations at once. The cell slows down until it is bar 1.

Two motifs his tune states once come back between the cells. Both rise where the cell falls:

- **the climb** of his bar 12, C E F G: bar 12, quick in 28, twice as slow in 77-78, and 96
- **the leap** of his bar 30, E B A. C: bar 5, on the piano in 19, bar 41, twice as slow over the dream
  in 69-70, and 89

Where the synth strings flow: violas and violins hand the line over bar by bar (17-24, 49-54,
77-80), or the cellos have it and the high strings hold (25-32, 45-48, 85-92). Everywhere else the
strings are bowed and hold.

Written in the text notation. The piece is a loop.

    .venv\\Scripts\\python projects\\27-howto-music\\five_notes.py [notes]
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.ndimage import uniform_filter1d

import cradle_orbit as co
import lullaby as lu
import taking_turns as tt
from cradle_orbit import STRINGS, Loop, around, closed, from_quiet, hall, level, lines, rest, rock
from continuo import SR, muse, score
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, Part, by_staff, save_solos
from heartbeat import kick, low
from phrase import read
from sketches import OUT, clashes

NAME = "21b-five-notes-handed-down"
BPM, BARS = 68, 100
co.BARS = BARS  # around, closed, curve and moving_strings read it from there: here the loop is longer

# first bar of each section, for the mix; NAMES are printed on the score
FORM = dict(A1=1, B1=17, A2=33, B2=45, C1=57, C2=65, C3=73, C4=77, C5=81, home=85)
SPAN = {k: (a - 1, b - 1) for (k, a), b in zip(FORM.items(), [*FORM.values()][1:] + [BARS + 1])}
NAMES = {1: "A. The grandparents", 17: "B. The grandchildren", 33: "A. The grandparents, having listened",
         45: "B. Going round", 57: "C. The dream: five against three", 65: "The grandparents, over the dream",
         73: "The same shape in the dark", 77: "The climb, without the five", 81: "The five, where Kyle wrote it",
         85: "Home, together"}

CHORDS = """
Em Bm/D Cmaj7 G/B Am9 Em7 Cm6 D9sus|D7   Cmaj7 D/C A9/C# G7/D Am7 Bm7 Cmaj9 D9sus|D7
Gmaj7 Cmaj9 D/C Bm7 Em9 A9/C# Am9 D9sus|D7   G/B Cmaj9 Cm6 G7/D Em9 A9/C# Am9 D9sus|D7
Em Am/E G/D A7/C# Cmaj9 Cm6 G/B Em7 Am9 D9sus Bm7 D9sus|D7
Cmaj9 D/C Bm7 Em9 Em9 A13sus Cmaj9 Gmaj9 Am9 D9sus|D7 Cmaj9 D9sus
Em9 - Gmaj9 - A13sus - Cmaj9 -   Gmaj9 - A13sus - Bm11 - Cmaj9 -   Cm11 - Ebmaj9 -   Cmaj7 G7/B Am11 D9sus|D7   Gmaj9 - D13sus -
Em9 Bm7/D Cmaj9 G/B Am9 Em7 Cm6 D9sus|D7   G/B Cmaj9 A9/C# G7/D Em9 Am9 Bm7 Cm6|D7
""".split()

# the grandparents' voice: cellos
SONG = lines("g4:4", "f#4:2 d4:2", "e4:2 b3:2", "-:3 r:1",  # Kyle's rhythm, four times as slow
             "e4:1 b4:1 a4:3/2 c5:1/2", "d5:2 b4:1 g4:1", "a4:1 g4:1 eb4:2", "e4:2 f#4:1 r:1",  # his leap
             "g4:4", "f#4:2 d4:2", "e4:2 b4:2", "c4:1 e4:1 f4:1 g4:1",  # the last note goes up instead; his climb
             "e4:1 c5:2 a4:1", "d5:2 f#4:2", "e4:1 b4:2 g4:1", "a4:2 f#4:1 r:1",
             rest(16),
             "b3:4", "c4:2 e4:2", "d4:2 g4:2", "-:3 r:1",  # the children's upside-down version, slowly
             "e4:1 b4:3", "a4:2 g4:1 eb4:1", "d4:2 b4:2", "g4:3 r:1",
             "e4:1 b4:1 a4:3/2 c5:1/2", "d5:1 g4:3", "f#4:1 d5:3", "c5:1 a4:1 f#4:1 r:1",
             rest(40),
             "g4:4", "f#4:2 d4:2", "e4:2 b3:2", "-:3 r:1",
             "e4:1 b4:1 a4:3/2 c5:1/2", "d5:2 b4:1 g4:1", "a4:1 g4:1 eb4:2", "e4:2 f#4:1 r:1",
             "b4:4", "g4:3 a4:1", "b4:2 e4:2", "c4:1 e4:1 f4:1 g4:1",
             "b4:3 g4:1", "c5:3 g4:1", "d5:3 a4:1", "eb5:2 c5:2")  # his climb into the loop: B C D Eb

# over the dream, violins at Kyle's own pitch
ABOVE = lines(rest(64),
              "g5:4", "f#5:2 d5:2", "e5:2 b4:2", "-:3 r:1",
              "a4:2 e5:2", "d5:3 f#5:1", "e5:4", "d5:2 b4:1 r:1",
              rest(4),
              "c5:2 e5:2", "f5:2 g5:2", "e5:2 d5:2", "c5:2 a4:1 r:1",
              rest(20))


def goes_round(cells, unit, n=32):
    """`n` notes, a cell of five going round without a break; a cell for each bar."""
    a_bar = int(4 / unit)
    return lines(*(" ".join(f"{cells[b % len(cells)].split()[k % 5]}:{unit}" for k in range(b * a_bar, (b + 1) * a_bar))
                   for b in range(n // a_bar)))


CELL = "g5 f#5 d5 e5 b4"
LOW = "g4 f#4 d4 e4 b3"
ON_C = "g4 a4 d4 e4 b3"  # the F# steps aside: no sharp eleventh over C, and no F# under the violins' G
DARK = "g4 f4 d4 eb4 bb3"
E, S = F(1, 2), F(1, 4)

GAME = lines(rest(16),
             "g5:1 f#5:1/2 d5:1/2 e5:1/2 b4:3/2",  # Kyle's bar 11
             "r:1/2 b4:1/2 c5:1/2 e5:1/2 d5:1 g5:1",  # upside down
             "a4:1 e5:1 d5:3/2 f#5:1/2", "a5:3/2 f#5:1/2 d5:1 b4:1",  # the leap
             "g5:1/2 f#5:1/2 d5:1/2 e5:1/2 b4:1 d5:1", "c#5:1/2 e5:1/2 g5:1/2 b5:1 a5:1/2 e5:1",
             "c6:1 b5:1/2 g5:1/2 a5:1/2 e5:3/2",  # from C
             "r:1 d5:1/2 e5:1/2 f#5:1 a5:1",
             "b5:1 a5:1/2 f#5:1/2 g5:1/2 d5:3/2",  # from B
             "r:1/2 e5:1/2 g5:1/2 b5:1/2 d6:1 b5:1", "c6:1/2 a5:1/2 g5:1/2 eb5:1/2 c5:1 g5:1",
             "r:1 c5:1/2 e5:1/2 f5:1/2 g5:1/2 b5:1",  # the climb
             "g5:1/2 f#5:1/2 d5:1/2 e5:1/2 b4:1/2 g5:1/2 f#5:1/2 d5:1/2",  # it goes round once and a half
             "e5:1/2 b4:1/2 g5:1/2 e5:1/2 c#5:1/2 r:1/2 a4:1",
             "r:1/2 c5:1/2 e5:1/2 g5:1/2 b5:1 a5:1", "e5:1 g5:1 f#5:2",
             rest(12),
             "g4:1 e5:2 d5:1/2 b4:1/2", "a4:1/2 d5:1/2 f#5:1/2 a5:1/2 f#5:1 d5:1",
             "g5:1 f#5:1/2 d5:1/2 e5:1/2 b4:3/2",  # Kyle's bar 15, over his B minor 7
             "r:1/2 g5:1/2 b5:1/2 d6:1 b5:1/2 f#5:1",
             goes_round([CELL, CELL, "g5 a5 d5 e5 b4", CELL], E),  # the discovery, in eighths
             "c6:1 b5:1/2 g5:1/2 a5:1/2 e5:3/2", "d5:1 g5:1 f#5:1 a5:1", "b4:2 g5:2", "e5:2 r:2",
             *[goes_round([c], S) for c in (LOW, LOW, LOW, ON_C)],
             goes_round([ON_C, LOW], S), *[goes_round([c], S) for c in (LOW, LOW, ON_C, DARK, DARK)],
             rest(4), goes_round([CELL], S), goes_round([CELL], S),
             "r:1 b4:1/2 e5:1/2 d5:1/2 g5:3/2", "r:1 a5:1 f#5:1 b4:1", "g5:1 e5:1/2 d5:1/2 e5:1/2 b4:3/2", "r:1 b5:1 a5:1/2 g5:1/2 d5:1",
             "c6:1 b5:1/2 g5:1/2 a5:1/2 e5:3/2", "r:1 e5:1 d5:2", "r:2 g5:1 a5:1", "g5:1 e5:1 a5:2",
             "g5:1 f#5:1 d5:1 e5:1", "b4:3 r:1",  # in quarters: next it will be bar 1
             "r:2 e5:1 g5:1", "r:4", "r:4", "r:2 e5:1 g5:1", "r:4", "r:4")

HARP = lines(rest(35), "r:3/2 g5:1/2 f#5:1/2 c#5:1/2 e5:1/2 b4:1/2", rest(3), "r:3/2 g5:1/2 f#5:1/2 d5:1/2 e5:1/2 b4:1/2",
             rest(38), "r:3/2 c6:1/2 b5:1/2 g5:1/2 a5:1/2 e5:1/2",
             rest(17), "r:3/2 g5:1/2 f#5:1/2 d5:1/2 e5:1/2 b4:1/2", rest(3))

LH = lines("e2+b2:4", "d2+b2:4", "c2+g2:4", "b1+g2:4", "a1+e2:4", "e2+b2:2 g3:2", "c2+g2:2 eb3:2", "d2+a2:2 c3:2",
           "c2:1 g2:1 e3:2", "c2:1 a2:1 f#3:2", "c#2:1 a2:1 g3:2", "d2:1 g2:1 b2:2",
           "a1:1 e2:1 c3:1 g3:1", "b1:1 f#2:1 d3:1 a3:1", "c2:1 g2:1 e3:1 g3:1", "d2:1 a2:1 c3:1 f#3:1",
           "g1+d2:2 b2:2", "c2+g2:2 e3:2", "c2+a2:2 f#3:2", "b1+f#2:2 d3:2",  # it keeps out of the way of the flowing strings
           "e2+b2:2 g3:2", "c#2+a2:2 g3:2", "a1+e2:2 c3:2", "d2+a2:2 f#3:2",
           "b1+g2:4", "c2+g2:4", "c2+g2:4", "d2+g2:4",
           "e2:3/2 b2:3/2 g3:1", "c#2:3/2 a2:3/2 g3:1", "a1:3/2 e2:3/2 c3:1", "d2+a2:4",
           rock("e2 b2 e3 g3 b3"), rock("e2 a2 e3 a3 c4"), rock("d2 b2 d3 g3 b3"), rock("c#2 a2 e3 g3 a3"),
           "c2+g2:2 e3:2", "c2+g2:2 eb3:2", "b1+g2:2 d3:2", "e2+b2:4",
           rock("a1 e2 c3 e3 g3"), rock("d2 a2 c3 e3 g3"), rock("b1 f#2 d3 f#3 a3"), rock("d2 a2 c3 g3", 6) + " " + rock("d2 a2 c3 f#3", 6),
           "c2+g2:4", "c2+a2:4", "b1+f#2:4", "e2+b2:4",
           "e2:3/2 b2:3/2 g3:1", "a1:3/2 e2:3/2 d3:1", "c2:3/2 g2:3/2 e3:1", "g1:3/2 d2:3/2 b2:1",  # threes under the five
           "a1:3/2 e2:3/2 c3:1", "d2:3/2 a2:3/2 f#3:1", "c2+g2:2 e3:2", "d2+a2:4",
           rest(28),
           "e2+b2:2 g3:2", "d2+a2:2 f#3:2", "c2+g2:2 e3:2", "b1+g2:2 d3:2", "a1+e2:2 c3:2", "e2+b2:2 d3:2", "c2+g2:2 eb3:2", "d2+a2:2 c3:2",
           "b1:1 g2:1 d3:2", "c2:1 g2:1 e3:2", "c#2:1 a2:1 g3:2", "d2:1 g2:1 b2:2", "e2+b2:4", "a1+e2:4", "b1+f#2:4", "c2+g2:2 d2+a2:2")
# the dream's left hand from bar 57: a held bass and three notes going round, how fast, for how many bars
DREAM = [("e2", None, S, 2), ("g1", "d3 g3 a3", S, 2), ("a1", "a2 e3 g3", S, 2), ("c2", "g2 e3 g3", S, 2),
         ("g1", "b2 d3 a3", S, 2), ("a1", "e3 g3 d3", S, 2), ("b1", "b2 d3 a3", S, 2), ("c2", "c3 e3 g3", S, 2),
         ("c2", "c3 eb3 g3", S, 2), ("eb2", "bb2 eb3 g3", S, 2),
         ("c2", "c3 e3 g3", 1, 1), ("b1", "d3 f3 g3", 1, 1), ("a1", "a2 e3 g3", 1, 1), ("d2", "a2 d3 c3", 1, 1),
         ("g1", "a3 d4 b3", S, 2), ("d2", "a3 c4 e4", S, 2)]

# a bar between |: `-` holds on, notes share the bar evenly
VN = """b3|-|-|d4|c4|b3|c4|-|  b3|a3|-|d4|c4|d4|-|c4|
  d4|c4 e4 g4 b4 g4 e4 d4 b3|d4|d4 f#4 a4 f#4 d4 b3 a3 b3|d4|c#4 e4 g4 a4 g4 e4 c#4 b3|e4|d4 e4 g4 a4 f#4 d4 c4 a3|
  b3|-|c4|d4|b3|c#4|c4|-|
  e4|-|d4|c#4|d4|c4|b3|-|c4|-|d4|c4|
  b3|a3|-|b3|b3 e4 g4 f#4 e4 d4 b3 d4|d4|b3 e4 g4 b4 g4 e4 d4 b3|d4|c4 e4 g4 a4 g4 e4 c4 a3|c4|b3|c4|
  b3|-|-|-|-|-|-|-|  -|-|d4|-|-|-|-|-|  bb3|-|-|-|  e4|d4 f4 g4 b4 g4 f4 d4 b3|e4|g4 e4 d4 c4 d4 f#4 a4 f#4|  b3|-|c4|-|
  b3|-|-|d4|c4|b3|c4|-|  d4|-|c#4|d4|b3|c4|d4|c4"""
VA = """g3|f#3|g3|-|-|-|a3|g3 f#3|  g3|f#3|g3|-|-|a3|g3|g3 f#3|
  g3 b3 d4 f#4 d4 b3 a3 b3|g3|a3 d4 f#4 d4 a3 f#3 a3 c4|f#3|g3 b3 e4 f#4 e4 b3 g3 b3|g3|a3 c4 e4 g4 e4 c4 b3 g3|g3 f#3|
  g3|-|a3|g3|-|-|-|g3 f#3|
  g3|a3|b3|a3|g3|a3|g3|-|-|-|a3|g3 f#3|
  g3|f#3|-|g3|-|a3 d4 e4 g4 e4 d4 b3 g3|g3|g3 b3 d4 f#4 d4 b3 a3 b3|g3|g3 c4 e4 g4 f#4 d4 a3 f#3|g3|-|
  g3|-|a3|-|g3|-|-|-|  -|-|-|-|a3|-|g3|-|  -|-|-|-|  g3 c4 e4 g4 e4 c4 b3 g3|g3|a3 c4 e4 g4 e4 c4 a3 g3|g3 f#3|  a3|-|g3|-|
  g3|f#3|g3|-|-|-|a3|g3 f#3|  g3|-|-|-|-|-|a3|g3 f#3"""
VC = """e3|d3|e3|d3|e3|d3|eb3|e3 d3|  e3|d3|e3|f3|e3|f#3|e3|d3|
  d3|e3|d3|-|e3|-|-|d3|
  d3 g3 b3 g3 d3 b2 g2 b2|c3 e3 g3 b3 g3 e3 d3 e3|eb3 g3 a3 c4 a3 g3 eb3 c3|d3 f3 g3 b3 d4 b3 g3 f3|
  e3 g3 b3 d4 b3 g3 f#3 g3|a3 g3 e3 c#3 e3 g3 a3 b3|c4 a3 g3 e3 c3 e3 g3 a3|c4 g3 e3 d3 a2 d3 f#3 a3|
  b2|c3|g3|e3|-|eb3|d3|-|e3|d3|f#3|d3|
  c3 e3 g3 b3 d4 b3 g3 e3|d3 f#3 a3 d4 a3 f#3 d3 c3|b2 d3 f#3 a3 b3 a3 f#3 d3|e3 g3 b3 d4 b3 g3 e3 f#3|d3|e3|-|d3|e3|d3|e3|-|
  e3|-|d3|-|e3|-|-|-|  d3|-|e3|-|d3|-|e3|-|  eb3|-|-|-|  e3|d3|e3|d3|  d3|-|e3|-|
  e3 g3 b3 d4 b3 g3 e3 d3|d3 f#3 a3 b3 a3 f#3 d3 b2|c3 e3 g3 b3 g3 e3 d3 e3|g3 d3 b2 g2 b2 d3 g3 b3|
  c4 a3 g3 e3 c3 e3 g3 a3|b3 g3 e3 d3 b2 d3 e3 g3|a3 g3 eb3 c3 eb3 g3 a3 c4|g3 e3 d3 c3 a2 d3 f#3 a3|
  g3 d3 b2 d3|e3|-|f3|e3|-|f#3|eb3 c3"""
CB = """e2|d2|c2|b1|a1|e2|c2|d2|  c2|-|c#2|d2|a1|b1|c2|d2|
  g1|c2|-|b1|e2|c#2|a1|d2|  b1|c2|-|d2|e2|c#2|a1|d2|
  e2|-|d2|c#2|c2|-|b1|e2|a1|d2|b1|d2|
  c2|-|b1|e2|-|a1|c2|g1|a1|d2|c2|d2|
  e2|-|g1|-|a1|-|c2|-|  g1|-|a1|-|b1|-|c2|-|  c2|-|eb2|-|  c2|b1|a1|d2|  g1|-|d2|-|
  e2|d2|c2|b1|a1|e2|c2|d2|  b1|c2|c#2|d2|e2|a1|b1|c2 d2"""

# synth wherever a half moves, bowed wherever it holds
FUTURE = dict(high=[(1, 0), (16, 0), (17.3, .95), (24.7, .95), (26, 0), (48, 0), (49.3, .95), (54.7, .95), (56, 0),
                    (76, 0), (77.3, .95), (80.7, .95), (82, 0), (101, 0)],
              low=[(1, 0), (24, 0), (25.3, .95), (32.6, .95), (33.8, 0), (44, 0), (45.3, .95), (48.6, .95), (50, 0),
                   (84, 0), (85.3, .95), (92.6, .95), (94, 0), (101, 0)])

# dB behind whoever sings, by section
BEHIND = dict(
    above=dict(C2=0), rh=dict(C2=3, home=2), harp=dict(A2=5, C4=5, home=5),
    lh=dict(A1=1, B1=1, A2=1, B2=1, C1=2, C2=2, C3=2, C4=1, C5=3, home=1),
    vn=dict(A1=7, B1=6, A2=7, B2=6, C1=7, C2=8, C3=7, C4=6, C5=7, home=8), va=dict(A1=7, B1=6, A2=7, B2=6, C1=7, C2=8, C3=7, C4=6, C5=7, home=8),
    vc=dict(A1=6, B1=6, A2=6, B2=6, C1=6, C2=7, C3=6, C4=8, C5=6, home=6), cb=dict(A1=9, B1=10, A2=9, B2=10, C1=9, C2=9, C3=9, C4=10, C5=9, home=9))
WHOLE = {}  # dB on everything in a section
# dB: the kick's low end against everyone else's, so that it lies 2 dB or so under the low strings
KICK = dict(A1=-5, B1=-6.5, A2=-5, B2=-6.5, C1=-3.5, C2=-3, C3=-4, C4=-4, C5=-3, home=-5)

for staff, label, short, name, player in (("above", "Violins, tune", "Vln. t.", "Violin", "Violins 1"),
                                          ("song", "Cellos, tune", "Vc. t.", "Violoncello", "Cellos")):
    muse.BAND[staff] = (name, "treble", f"Muse Strings/{player}")
    lu.SPEAKS[staff] = 0.1
    INSTRUMENTS[staff] = replace(INSTRUMENTS["vn"], label=label, short=short, clef="treble")
INSTRUMENTS["kick"] = Part("Heartbeat", "bass8vb", {}, extend=False, short="Heart")
_kept = {k: INSTRUMENTS[k] for k in ("harp", "above", "song", *STRINGS, "kick")}  # the score's order
score.PIANO_AFTER = "harp"  # pieces.py moves it
INSTRUMENTS.clear()
INSTRUMENTS.update(_kept)


def bars(text):
    rows = text.replace("\n", " ").split("|")
    assert len(rows) == BARS, len(rows)
    return lines(*(" ".join(f"{k}:{F(4, len(r.split()))}" for k in r.split()) for r in rows))


def harmony():
    """[(beat, name)] of every chord."""
    assert len(CHORDS) == BARS, len(CHORDS)
    return [(F(b * 4 + 2 * i), name) for b, names in enumerate(CHORDS) for i, name in enumerate(names.split("|")) if name != "-"]


def deep(name):
    """A bass note where the kick speaks: E1 to D#2."""
    k = midi(name)
    while k > 39:
        k -= 12
    while k < 28:
        k += 12
    return name.rstrip("0123456789") + str(k // 12 - 1)


def hearts(p):
    """The heartbeat, in tune with the basses of the moment."""
    out = []
    # always a thump-thump (Kyle: "I want a thump thump"): the two close together where it is quick
    pair = lambda t, a=1.0: [(t, a), (t + E, 0.8 * a)]
    quick = lambda t, a=1.0: [(t, a), (t + S, 0.8 * a)]
    for b in range(1, BARS + 1):
        t = F((b - 1) * 4)
        if b in (8, 16, 32, 40, 44, 55, 56, 57, 58, 77, 78, 79, 80, 100):
            continue  # where the music breathes, and where the dream loses its five
        if b <= 16 or 33 <= b <= 44:
            out += pair(t) + (pair(t + 2, 0.7) if 9 <= b <= 16 or 41 <= b else [])
        elif 29 <= b <= 30:  # the first time the cell goes round: a beat each time it starts
            out += quick(t) + quick(t + F(5, 2), .75) if b == 29 else quick(t + 1, .8)
        elif b <= 32 or 45 <= b <= 48:
            out += quick(t) + quick(t + 2, 0.85)
        elif 49 <= b <= 52:  # every 15 eighths
            out += [hit for x, f in {49: [(0, 1)], 50: [(F(7, 2), .8)], 51: [], 52: [(3, .7)]}[b] for hit in quick(t + x, f)]
        elif b <= 54:
            out += pair(t)
        elif b <= 84:  # where five and three meet: 0, 15 and 30 sixteenths into each chord
            out += quick(t) + quick(t + F(15, 4), .75) if b % 2 else quick(t + F(7, 2), .7)
        elif b <= 92:
            out += pair(t) + pair(t + 2, 0.7)
        else:
            out += pair(t, 0.9)
    bass = [n for n in p.notes if n.staff == "cb"]
    for t, force in out:
        root = next(n.name for n in bass if n.onset <= t < n.onset + n.dur)
        root = "g1" if root == "eb2" else deep(root)  # E flat is out of its reach: the chord's G
        p.add(t, root, round(60 * force), S, staff="kick", at=p.when(t), secs=0.6)


def compose():
    p = Loop("Five notes, handed down", bpm=BPM, key_sharps=1)
    p.voices = True
    beat, chords = 60 / BPM, harmony()
    for at, name in chords:
        p.chord(at, name)
    changes = [at for at, _ in chords] + [F(BARS * 4)]
    ends = lambda at: min(c for c in changes if c > at)
    for bar, words in NAMES.items():
        p.tempo((bar - 1) * 4, None, words)
    for staff, text in zip(STRINGS, (VN, VA, VC, CB)):
        for at, keys, n, _ in read(bars(text)):
            p.add(at, keys, 58 if n >= 4 else 62, n, staff=staff, at=p.when(at), secs=float(n) * beat)
    for staff, text in (("song", SONG), ("above", ABOVE), ("rh", GAME), ("harp", HARP)):
        assert len(text.splitlines()) == BARS, (staff, len(text.splitlines()))
        sung = list(lu.sung(text))
        for (at, keys, n, vel, breath), (_, after, *_) in zip(sung, sung[1:] + sung[:1]):
            secs, bar = float(n) * beat, at // 4 + 1
            if staff == "harp":
                secs = secs if abs(midi(after[0]) - midi(keys[0])) == 1 else float(ends(at) - at) * beat
            elif staff == "rh" and 57 <= bar <= 84:  # the pedal: each note rings until it comes again
                k = (at - 224) % 8 * 4  # sixteenths into the chord
                vel = 46 + 4 * (k % 5 == 0)
                a, b = (2, 3) if 73 <= bar <= 76 else (0, 1)
                rings = {a: 1, b: 4}.get(k % 5, 5)  # but the cell's two neighbours, a half step apart, never ring together
                secs = float(min(F(rings, 4), ends(at) - at)) * beat
            elif staff == "rh":
                vel -= 12
                secs = float(ends(at) - at) * beat if breath else secs + 0.1
            p.add(at, keys, vel, n, staff=staff, at=p.when(at), secs=secs)
    assert len(LH.splitlines()) == BARS, len(LH.splitlines())
    # the pedal lifts with the chord; where a D9sus only becomes a D7, nothing but its G is let go
    bar_end = lambda at: (at // 4 + 1) * 4
    lifts = lambda at, keys: ends(at) if "g3" in keys or at // 4 == 99 else F(bar_end(at))
    hand = [(at, keys, n, 42 - (0 if at % 4 == 0 else 4), lifts(at, keys)) for at, keys, n, _ in read(LH)]
    t = F(224)
    for bass, three, unit, length in DREAM:
        end = t + length * 4
        hand.append((t, [bass], F(length * 4), 46, end))
        for k in range(int(length * 4 / unit) if three else 0):
            hand.append((t + k * unit, [three.split()[k % 3]], F(unit), 38 + 3 * (k % 3 == 0), min(end, t + (k + 3) * unit)))
        t = end
    for at, keys, n, vel, end in hand:
        p.add(at, keys, vel, n, staff="lh", at=p.when(at), secs=float(end - at) * beat)
    hearts(p)
    p.notes.sort(key=lambda n: n.onset)
    return p


PCS = {"": (0, 4, 7), "m": (0, 3, 7), "maj7": (0, 4, 7, 11), "maj9": (0, 4, 7, 11, 2), "m7": (0, 3, 7, 10), "m9": (0, 3, 7, 10, 2),
       "m11": (0, 3, 7, 10, 2, 5), "m6": (0, 3, 7, 9), "7": (0, 4, 7, 10), "9": (0, 4, 7, 10, 2), "9sus": (0, 5, 7, 10, 2), "13sus": (0, 5, 7, 10, 2, 9)}


def show(p):
    """What rubs, and every long, strong or accompanying note outside its chord."""
    print("clashes:", clashes(p))
    root = lambda s: midi(s.lower() + "4") % 12
    chords = harmony()
    for n in p.notes:
        name = [c for at, c in chords if at <= n.onset][-1]
        top, *under = name.split("/")
        k = 2 if top[1:2] in ("#", "b") else 1
        pcs = {(root(top[:k]) + q) % 12 for q in PCS[top[k:]]} | {root(b) for b in under}
        if midi(n.name) % 12 not in pcs and (n.dur >= 1 or n.onset % 2 == 0 or n.staff in (*STRINGS, "lh", "kick")):
            print(f"  outside {name}: bar {n.onset // 4 + 1} beat {float(n.onset % 4) + 1:g} {n.staff} {n.name}, {float(n.dur):g} beats")
    for st in [*_kept, "rh", "lh"]:
        ns = [n for n in p.notes if n.staff == st]
        print(f"  {st:6} {len(ns):4} notes, {min(ns, key=lambda n: midi(n.name)).name} to {max(ns, key=lambda n: midi(n.name)).name}")
    for b in range(BARS):  # 17c's rule: where the strings are synth exactly one flows and the others hold
        count = {st: sum(n.staff == st and n.onset // 4 == b for n in p.notes) for st in STRINGS}
        flows = [st for st, c in count.items() if c == 8]
        synth = max(float(co.curve(points, (b + .5) / BARS, 1)) for points in FUTURE.values()) > .5
        if synth != (len(flows) == 1):
            print("  synth and flow disagree in bar", b + 1, count)


def by_section(values, slow, smooth):
    out = np.zeros(slow)
    for name, (a, b) in SPAN.items():
        out[round(a / BARS * slow):round(b / BARS * slow)] = values.get(name, 0)
    return lu.wrapped(lambda y: uniform_filter1d(y, smooth), out)


def beats(p, size):
    out = np.zeros(size)
    for n in p.notes:
        if n.staff == "kick":
            one, k = kick(n.name), round(n.at * SR)
            np.add.at(out, np.arange(k, k + len(one)) % size, n.vel / 60 * one)
    return out


def rung(notes):
    """The left hand's low notes ring a beat into the next chord, unless its bass is a half step away."""
    lows, out = {}, []
    changes = {at for at, _ in harmony()} | {F(BARS * 4)}
    for n in notes:
        lows[n.onset] = min(lows.get(n.onset, 999), midi(n.name))
    for n in notes:
        end = n.onset + F(round(n.secs * BPM / 60 * 12), 12)
        on = midi(n.name) <= 52 and end in changes and end % (BARS * 4) in lows and abs(lows[end % (BARS * 4)] - midi(n.name)) != 1
        out.append(replace(n, secs=n.secs + (60 / BPM if on else 0)))
    return out


def perform(p):
    of = lambda staff: [n for n in p.notes if n.staff == staff]
    p.played = {"piano": ["Muse Soft Piano"]} | {st: ["Muse Strings", "synth"] for st in STRINGS}
    raw = {k: closed(tt.soft_piano(around(notes, BPM), BPM), BPM) for k, notes in (("lh", rung(of("lh"))), ("rh", of("rh")))}
    for k in ("song", "above"):
        flat = [replace(n, at=None, secs=None) for n in around(of(k), BPM)]
        raw[k] = closed(muse.ride(muse.play(flat, BPM, "4/4", k), flat, BPM)[int(lu.SPEAKS[k] * SR):], BPM)
        p.played[k] = ["Muse Strings"]
    q = Loop("", bpm=BPM)
    q.notes = around(of("harp"), BPM)
    raw["harp"] = closed(by_staff(q.stems())["harp"], BPM)
    p.played["harp"] = q.played["harp"]

    def section(st):
        a, b = co.moving_strings(around(of(st), BPM), BPM, st, FUTURE["high" if st in ("vn", "va") else "low"])
        return st, a + b

    with ThreadPoolExecutor(2) as pool:
        raw |= dict(pool.map(section, STRINGS))
    return {k: x.astype(np.float32) for k, x in raw.items()}


def mix(p, raw):
    size, slow = len(raw["lh"]), len(lu.presence(raw["lh"])[0])
    faded = lambda db: 10 ** (np.interp(np.arange(size), np.arange(slow) * 480, db) / 20)[:, None]
    whole = faded(by_section(WHOLE, slow, 200))
    behind = lambda k: -by_section(BEHIND.get(k, {}), slow, 300)
    stems = {k: (lu.ridden(x, behind(k)) * whole).astype(np.float32) for k, x in raw.items()}
    # the kick follows the low end of what is around it
    others = low(sum(stems.values()).mean(axis=1))
    k = beats(p, size)
    loud = 20 * np.log10(low(k).max())
    floor = {n: 20 * np.log10(np.percentile(span(others, n), 90)) + KICK[n] - loud for n in SPAN}
    stems["kick"] = (np.stack([k, k], axis=1) * faded(by_section(floor, slow, 400))).astype(np.float32)
    return stems


def span(x, name):
    a, b = SPAN[name]
    return x[round(a / BARS * len(x)):round(b / BARS * len(x))]


def measure(x, stems):
    lead = np.maximum.reduce([lu.presence(stems[k])[0] for k in ("song", "above", "rh")])
    groups = {k: v for k, v in stems.items() if k != "kick"} | {"strings": sum(stems[s] for s in STRINGS)}
    print("  dB against the tune ", *(f"{n:>5}" for n in FORM))
    for k, y in groups.items():
        near = lu.presence(y)[0]
        by = [np.median(span(near, n)) - np.median(span(lead, n)) for n in FORM]
        print(f"    {k:17}", *(f"{q:+5.1f}" if q > -30 else "    ." for q in by))
    print("  section LUFS        ", *(f"{lufs(span(x, n)):5.1f}" for n in FORM))
    a, b, c = (low(y.mean(axis=1)) for y in (stems["kick"], stems["vc"] + stems["cb"], stems["lh"]))
    db = lambda y, q: 20 * np.log10(np.percentile(y, q) + 1e-9)
    for who, y in (("low strings", b), ("left hand", c)):
        print(f"  kick against the {who}, loudest under 150 Hz",
              *(f"{db(span(a, n), 99.5) - db(span(y, n), 95):+.1f}" if db(span(a, n), 99.5) > -60 else "." for n in FORM))
    secs = [level(np.take(x, range(i, i + SR), axis=0, mode="wrap")) for i in range(0, len(x), SR // 2)]
    rise = [b - a for a, b in zip(secs, secs[1:] + secs[:1])]
    print(f"  {len(x) / SR:.2f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB, 1 s levels span {max(secs) - min(secs):.1f} dB; biggest rises",
          *(f"{rise[i]:.1f} at bar {i / 2 / 240 * BPM + 1:.1f}" for i in np.argsort(rise)[-4:][::-1]))
    steps = np.abs(np.diff(x, axis=0)).max(axis=1)
    print(f"  join: step {abs(x[0] - x[-1]).max():.5f} (99th percentile inside {np.percentile(steps, 99):.5f}), last second {level(x[-SR:]):.1f}, "
          f"across {level(np.concatenate([x[-SR // 2:], x[:SR // 2]])):.1f}, first {level(x[:SR]):.1f} dB")


if __name__ == "__main__":
    p = compose()
    show(p)
    if "notes" in sys.argv:
        sys.exit()
    stems = mix(p, perform(p))
    alone = from_quiet(hall(stems))
    x = match_lufs(sum(alone.values()), -20)
    path = RENDERS / OUT / f"{NAME}.wav"
    write_wav(path, x, norm=False)
    k = 10 * SR
    write_wav(path.with_name(f"{NAME}-join.wav"), np.concatenate([x[-k:], x[:k]]), norm=False)
    save_solos(f"{OUT}/{NAME}", {"piano": alone["lh"] + alone["rh"]} | {k: y for k, y in alone.items() if k not in ("lh", "rh")})
    p.save_score(f"{OUT}/{NAME}")
    measure(x, stems)
    print("  played by", p.played)
