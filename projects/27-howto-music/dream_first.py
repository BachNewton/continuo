"""21c: the dream comes first. A memory of Kyle's tune, in the wrong keys until it is whole.

The piece begins asleep: five against three on the Soft Piano over chords that never land, a
heartbeat, and a few notes of his melody surfacing. The grandparents wake in E flat, the
grandchildren in A. The dream returns, then the grandchildren answer in D flat and the
grandparents in G minor, where the heart slows down and stops. Then the tune, whole, in its own
key, without a heartbeat at first. The dream closes over its last bars and the loop begins.

- **One tempo:** a quarter is 66 throughout, and the dream's even notes are its sixteenths.
- **One door:** a diminished chord the strings hold while the bass moves under it leads from
  E flat to A (Bb7b9, E7b9) and from D flat to G minor (Ab7b9, D7b9).
- **Every tune is his:** the melody is from scores/15a-the-long-way-round-kyle.mscz, transposed, slowed,
  quickened or left out in part, under new chords. The comments in RH and HARP give his bars. The
  rest is accompaniment: chords, broken chords, the dream's patterns, the strings' waves.
- **Three of his ideas come back**, half remembered before the tune shows where they belong:
  the open rocking (his bar 14), the long notes that are tune and bass at once (his bars 20 to
  23: E C C# F#, the bass of the deeper dream), and hold, neighbour, fall (his bars 9 and 10).
- **The strings hold when bowed and move when synth**, as in 17c: one part flows in eighths,
  handed between violins and violas a bar at a time, and then the cellos flow while those hold.

Text notation, and Python for the dream's patterns.

    .venv\\Scripts\\python projects\\27-howto-music\\dream_first.py [notes | <section> ...]

`notes` checks the writing without playing anything; section names play those pianos alone, and
leave them in muse.py's cache.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

import cradle_orbit as co
from cradle_orbit import STRINGS, Loop, bars, from_quiet, hall, level, lines, moving_strings, rest, rock
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, Part, by_staff, save_solos
from continuo.space import delay
from heartbeat import kick, low
from phrase import read
from sketches import OUT, clashes
from taking_turns import soft_piano

NAME, BPM, BARS = "21c-the-dream-first", 66, 100
BEAT, BAR = 60 / BPM, 240 / BPM
SIZE = round(BARS * BAR * SR)
co.BARS = BARS  # its loop helpers read their length from here

SECTIONS = {"dream": (1, 14), "old": (15, 30), "young": (31, 42), "deeper": (43, 54), "answer": (55, 64),
            "last": (65, 74), "whole": (75, 90), "closing": (91, 94), "asleep": (95, 100)}
WORDS = {1: "The dream", 15: "A: the grandparents", 31: "B: the grandchildren", 43: "The dream, deeper",
         55: "B: the grandchildren answer", 65: "A: the grandparents, and the heart stops", 75: "The memory, whole",
         91: "The dream closes over it"}
KEYS = [(1, 1), (15, -3), (31, 3), (43, 1), (49, -5), (65, -2), (75, 1)]

CHORDS = """
    Em9 - Bm11 - Gmaj9 - A13sus - Cmaj9 - G#m11 - Bb13sus -
    Eb Gm/D Cm7 Abm6/Cb Eb/Bb Am7b5 Abmaj9 Bb7b9 Cm7 Eb/G|Eb+/G Fm9 Bbm9 Abmaj9 Bb/Ab Gm7 Bb7b9|E7b9
    Aadd9 C#m7/G# F#m9 Dadd9 E/D C#m7 F#m7 B7/D# Dm6 A/C# Bm9 E9sus
    Em9 - Cmaj9 - A69/C# - Gb69 - Ebm11 - Ab13sus -
    Db Fm7/C Bbm9 Gbm6/A Db/Ab Ebm9 Gb69 Bbm9 Ebm9 Ab7b9|D7b9
    Ebmaj7 F/Eb Dm7 Gm7 Eb C7/E Am7 D7 G5 G
    G G+ Em/G Cm/G Em7 Am9 D9sus D7b9 G G|G+ Em/G C/G|G7 Cmaj9 D/C Bm7 Em11
    Em9 Am9 D9sus D7b9 Cmaj9 - A69/C# - Dadd9/F# -""".split()

# first bar: the fives, the threes. Two bars each, but one each as the tune ends (91 to 94).
DREAM = {
    1: ("e2 b2 g3 d4 b3", None), 3: ("b2 f#3 a3 d4 f#3", "e4 a4 f#4"), 5: ("g2 d3 a3 d4 f#3", "f#4 a4 d4"),
    7: ("a2 e3 g3 d4 e3", "e4 b4 d4"), 9: ("c3 g3 b3 e4 g3", "d4 g4 b4"), 11: ("g#2 d#3 b3 c#4 d#3", "f#4 b4 d#4"),
    13: ("bb2 f3 ab3 eb4 f3", "c4 g4 f4"),
    43: ("e2 b2 g3 d4 b3", "g4 d5 b4"), 45: ("c2 g2 e3 d4 g3", "e4 b4 d5"), 47: ("c#3 a3 b3 e4 a3", "f#4 b4 e5"),
    49: ("db4 ab4 eb4 bb4 ab4", "gb2 db3 bb3"), 51: ("f4 ab4 bb4 db5 ab4", "eb2 bb2 gb3"), 53: ("eb4 f4 bb4 ab4 bb4", "ab2 eb3 gb3"),
    91: ("e2 b2 g3 d4 b2", None), 92: ("a2 e3 g3 c4 e3", None), 93: ("d2 a2 g3 c4 a3", None), 94: ("d2 a2 c3 f#3 a2", None),
    95: ("c2 g2 e3 d4 g3", "d4 g4 b4"), 97: ("c#3 a3 b3 e4 a3", "f#4 b4 e4"), 99: ("f#2 d3 a3 e4 d3", "f#4 a4 e4"),
}
SWAPPED = (49, 51, 53)  # the right hand has the fives

# his bars 11 and 15, G F# D E B, wherever it goes
SHAPE = {"Eb": "eb5:1 d5:1/2 bb4:1/2 c5:1/2 g4:3/2", "G": "g5:1 f#5:1/2 d5:1/2 e5:1/2 b4:3/2",
         "Db": "db5:1 c5:1/2 ab4:1/2 bb4:1/2 f4:3/2"}

RH = lines(
    rest(14),
    # his bars 1 to 15, a major third lower, over a bass that sinks by half steps
    "g4:4", "g4:4", "g4:2 eb4:2", "ab4:2 f4:2", "g4:3 f4:1", "eb4:4", "c4:2 f4:1 g4:1", "f4:2 ab4:1 cb5:1",
    "bb4:2 c5:1 g4:1", "bb4:2 b4:1 g4:1", SHAPE["Eb"], "ab4:1 c5:1 db5:1 eb5:1", "c5:2 bb4:2", "bb3:1 f4:1 bb4:1 f4:1",
    SHAPE["Eb"], "r:2 d4:1/3 f4:1/3 g#4:1/3 b4:1/3 d5:1/3 g#5:1/3",  # the chord, broken
    # his phrases as games, many at twice the speed, each moved to the chord: bars 11, 19, 11, 14, 25, 26,
    "a5:1 g#5:1/2 e5:1/2 f#5:1/2 c#5:3/2", "r:2 e5:1/2 g#5:1/2 e5:1/2 b4:1/4 g#4:1/4",
    "a5:1/2 g#5:1/4 e5:1/4 f#5:1/4 c#5:3/4 r:2", "d4:1/2 a4:1/2 d5:1/2 a4:1/2 r:2",
    "r:2 b4:1/3 g#4:1/3 e4:1/3 b4:1", "r:2 c#5:1/3 g#4:1/3 e4:1/3 c#5:1",
    # 27, 28, 17, 19, 15, 13
    "r:2 f#5:1/3 c#5:1/3 a4:1/3 f#5:1", "r:2 d#5:1 b4:1", "d5:3 a4:1/2 f4:1/2", "a4:1 c#5:1 a4:1 e4:1/2 c#4:1/2",
    "a5:1 g#5:1/2 e5:1/2 f#5:1/2 c#5:3/2", "e5:2 d5:2",
    rest(12),
    # bars 3, 17, 11, 27, 14, 19, 9, 12, and 7 and 8 together, which open the door
    "f4:2 db4:2", "f5:1 r:2 c5:1/2 ab4:1/2", "db5:1/2 c5:1/4 ab4:1/4 bb4:1/4 f4:3/4 r:2", "r:2 gb5:1/3 db5:1/3 a4:1/3 gb5:1",
    "db4:1/2 ab4:1/2 db5:1/2 ab4:1/2 r:2", "gb4:1 bb4:1 gb4:1 db4:1/2 bb3:1/2", "db5:2 eb5:1 bb4:1", "ab4:1 c5:1 db5:1 eb5:1",
    "eb4:2 ab4:1 bb4:1", "a4:2 c5:1 eb5:1",
    # his bars 17 to 23, a minor third up; from 20 the tune is also the bass
    "g5:1 r:2 d5:1/2 bb4:1/2", "c5:1 r:2 d5:1/2 bb4:1/2", "f5:1 a5:1 f5:1 c5:1/2 a4:1/2", "g4:4", "eb4:4", "e4:4", "a4:2 r:2", "r:4",
    "g3:2 d4:2", "g4:2 d4:2",  # the rocking at half speed, once the heart has stopped
    # his bars 1 to 15 as he wrote them
    "b4:4", "b4:4", "b4:2 g4:2", "c5:2 a4:2", "b4:3 a4:1", "g4:4", "e4:2 a4:1 b4:1", "a4:2 c5:1 eb5:1",
    "d5:2 e5:1 b4:1", "d5:2 d#5:1 b4:1", SHAPE["G"], "c5:1 e5:1 f5:1 g5:1", "e5:2 d5:2", "d4:1 a4:1 d5:1 a4:1", SHAPE["G"],
    rest(11))

HARP = lines(
    # fragments: his bars 1 and 2, 14, the start of 11, 9, the changed note of 10, and 11 in E flat
    rest(3), "b4:4", "b4:4", "d4:1 a4:1 d5:1 a4:1", "g5:1 f#5:3", "r:4", "d5:2 e5:1 b4:1", "r:4", "d#5:3 b4:1", rest(2), SHAPE["Eb"],
    rest(31), "d5:2 e5:1 b4:1", "r:4", "e5:2 f#5:1 c#5:1", "r:4", "db4:1 ab4:1 db5:1 ab4:1", "r:4", "ab4:2 bb4:1 f4:1", "r:4", SHAPE["Db"],
    rest(35),
    # his bars 16 and 29 to 32: the harp takes the tune over, as in his score
    "r:2 b3:1/3 d4:1/3 g4:1/3 a4:1/3 b4:1/3 d5:1/3", "a4:2 b4:1 g4:1", "e4:1 b4:1 a4:3/2 c5:1/2", "d5:1 d4:1 d5:2", "eb5:2 b4:2",
    "b4:4", rest(3), "d4:1 a4:1 d5:1 a4:1", "r:4")

LH = lines(
    rest(14),
    "eb2:1 bb2:1 g3:1 bb2:1", "d2:1 bb2:1 g3:1 d3:1", "c2:1 g2:1 eb3:1 bb2:1", "cb2:1 ab2:1 eb3:1 f3:1", "bb1:1 g2:1 eb3:1 g3:1",
    "a1:1 eb2:1 c3:2", "ab1:1 eb2:1 c3:1 eb3:1", "bb1:1 f2:1 d3:1 ab3:1", "c2:1 g2:1 eb3:1 bb3:1", "g1:1 eb2:1 b2:2",
    "f2:1 c3:1 ab3:1 c3:1", "bb1:1 f2:1 db3:1 ab3:1", "ab1:1 eb2:1 c3:1 g3:1", "ab1:1 f2:1 d3:1 bb2:1", "g1:1 d2:1 bb2:1 f3:1",
    "bb1:1 ab2:1 e2:1 g#2:1",
    "a1+e2:3/2 c#3:3/2 e3:1", "g#1+e2:3/2 b2:3/2 e3:1", "f#2+c#3:3/2 a3:3/2 e3:1", "d2+a2:3/2 f#3:3/2 a3:1",
    "d2+b2:3/2 g#3:3/2 e3:1", "c#2+g#2:3/2 e3:3/2 b3:1", "f#2+c#3:2 a3:2", "d#2+b2:3/2 f#3:3/2 a3:1",
    "d2+a2:3/2 f3:3/2 b3:1", "c#2+a2:3/2 e3:3/2 a3:1", "b1+f#2:3/2 d3:3/2 a3:1", "e2+b2:2 d3:1 a3:1",
    rest(12),
    "db2+ab2:3/2 f3:3/2 ab3:1", "c2+ab2:3/2 f3:3/2 eb3:1", "bb1+f2:3/2 db3:3/2 ab3:1", "a1+gb2:3/2 db3:3/2 eb3:1",
    "ab1+f2:2 db3:2", "eb2+bb2:3/2 gb3:3/2 db4:1", "gb2+db3:3/2 bb3:3/2 ab3:1", "bb1+f2:3/2 db3:3/2 ab3:1",
    "eb2+bb2:2 gb3:2", "ab1+gb2:2 d2+a2:2",
    "eb2+bb2:2 g3:2", "eb2+c3:2 f3:2", "d2+a2:2 f3:2", "g1+d2:2 bb2:1 d3:1", "eb2:1 bb2:1 g3:2", "e2:1 c3:1 g3:2",
    "a1:1 e2:1 c3:1 g3:1", "d2:1 a2:1 c3:1 a3:1", "g1+d2:4", "r:4",
    # 15a's left hand, except where a half step rubbed against his tune (bars 84 and 86)
    rock("g1 d2 b2 d3 g3"), rock("g1 d#2 b2 d#3 g3"), rock("g1 e2 b2 e3 g3"), rock("g1 eb2 c3 eb3 g3"),
    rock("e2 b2 d3 g3 b3"), rock("a1 e2 c3 g3 b3"), rock("d2 a2 c3 e3 g3"), rock("d2 a2 c3 f#3 a3"),
    "g1+d2:1 b2:1 d3:1 g3:1", "g1+d2:1 b2:1 d#3:1 g3:1", "g1+e2:1 b2:1 e3:1 g3:1", "g1+c2:1 g2:1 f3:1 b2:1",
    "c2:1/2 g2:1/2 e3:1/2 b3:1/2 d4:2", "c2:1/2 a2:1/2 f#3:1/2 a3:1/2 d4:2", "b1:1/2 f#2:1/2 d3:1/2 a3:1/2 d4:2",
    "e2:1/2 b2:1/2 g3:1/2 b3:1/2 d4:2",
    rest(10))

# a bar for each |. In the dream the violins hold what the harp lets go, and the violas sing the bass.
VN = [lines(rest(3), "b4:4", "-:4", "-:4", "r:1 f#5:3", "-:4", "d5:2 e5:1 b4:1", "-:4", "d#5:3 b4:1", "-:4", "bb4:4", "-:4", bars(
      """r|r|r|r|r|r|r|r|eb4|-|-|f4|eb4|f4|-|d4|
         r|r|r|r|r|r|r|r|r|r|r|r|  r|r|r|r|r|r|r|r|r|r|r|r|  r|r|r|r|r|r|r|r|r|r|
         r|r|r|g4|eb4|e4|-|f#4|r|b4|
         r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|  r|r|r|r|b4|-|-|-|r|r""")),
      bars("""r|r|r|r|r|r|r|r|r|r|r|r|r|ab3|
         bb3|-|-|cb4|bb3|c4|-|cb4|bb3|bb3 b3|c4|db4|c4|d4|bb3|b3|
         c#4 e4 a4 e4 c#4 e4 f#4 e4|e4|e4 c#4 a3 c#4 e4 g#4 f#4 e4|f#4|e4 g#4 b4 g#4 e4 d4 b3 d4|e4|
         c#4|b3|d4|c#4|d4|-|
         r|r|r|r|r|r|r|r|r|r|db4|-|
         db4|c4|db4|-|-|-|eb4 db4 bb3 db4 eb4 ab4 eb4 db4|db4|gb4 eb4 db4 bb3 db4 eb4 f4 db4|c4|
         eb4|c4|-|d4|r|r|r|r|g4|-|
         b3|-|-|c4|b3|-|c4|-|
         d4 g4 d4 b3 g3 b3 d4 b3|b3|e4 b3 g3 b3 e4 g4 e4 b3|c4 b3|e4|d4|-|-|
         d4|c4|-|c4 b3|e4|-|-|-|r|r""")]
VA = [bars("""e4|-|r|r|r|r|r|r|r|r|r|r|f3|-|
         g3|-|-|ab3|g3|-|-|ab3|g3|-|ab3|-|g3|bb3|g3|ab3|
         a3|b3 g#3 e3 g#3 b3 c#4 b3 g#3|a3|f#3 a3 d4 a3 f#3 a3 b3 a3|b3|g#3 b3 e4 b3 g#3 e3 g#3 b3|
         a3|-|-|-|-|-|
         e4|-|c4|-|c#4|-|gb4|-|eb4|-|-|-|
         ab3|-|-|a3|ab3|bb3 db4 f4 db4 bb3 gb3 bb3 db4|bb3|ab3 db4 f4 db4 ab3 f3 ab3 db4|bb3|a3|
         bb3|a3|-|bb3|-|-|c4|-|d4|-|
         g3|-|-|-|-|-|-|f#3|
         g3|d4 b3 g3 b3 d#4 b3 g3 b3|g3|c4 g3 c4 g3 b3 g3 b3 d4|b3|a3|-|b3|
         b3|g3|-|a3|c4|-|c#4|-|f#4|-""")]
VC = [bars("""r|r|r|r|r|r|r|r|r|r|r|r|r|eb3|
         eb3|d3|eb3|-|-|-|-|d3|eb3|-|f3|-|eb3|f3|-|-|
         e3|-|c#3|f#3|e3|-|
         f#3 c#3 a2 c#3 f#3 e3 c#3 e3|b2 d#3 f#3 a3 f#3 d#3 b2 d#3|d3 f3 a3 b3 a3 f3 d3 f3|c#3 e3 a3 e3 c#3 e3 f#3 e3|
         b2 d3 f#3 a3 f#3 d3 b2 d3|b2 d3 e3 a3 f#3 e3 d3 b2|
         r|r|r|r|r|r|bb3|-|eb3 gb3 bb3 db4 bb3 gb3 ab3 bb3|db4 bb3 gb3 eb3 bb2 eb3 gb3 bb3|
         eb3 gb3 bb3 db4 bb3 gb3 eb3 gb3|ab3 gb3 eb3 bb2 eb3 gb3 ab3 eb3|
         db3 f3 ab3 db4 ab3 f3 eb3 f3|ab3 f3 eb3 c3 eb3 f3 ab3 f3|db3 f3 ab3 bb3 ab3 f3 db3 f3|db3 eb3 gb3 a3 gb3 eb3 db3 eb3|
         f3 ab3 db4 ab3 f3 db3 f3 ab3|gb3|db3|f3|gb3|-|
         g3|f3|-|-|g3|-|-|a3|g3|-|
         d3|d#3|e3|eb3|d3|c3|d3|-|
         d3|d3 d#3|e3|f3|c3 e3 g3 b3 g3 e3 d3 e3|d3 f#3 a3 d4 a3 f#3 d3 f#3|b2 d3 f#3 a3 f#3 d3 b2 d3|e3 g3 b3 d4 b3 g3 e3 g3|
         g3|e3|d3|f#3|g3|-|a3|-|-|-""")]
CB = [bars("""e2|-|b1|-|g1|-|a1|-|c2|-|g#1|-|bb1|-|
         eb2|d2|c2|cb2|bb1|a1|ab1|bb1|c2|g1|f2|bb1|ab1|-|g1|bb1 e2|
         a1|g#1|f#1|d2|-|c#2|f#2|d#2|d2|c#2|b1|e2|
         e2|-|c2|-|c#2|-|gb2|-|eb2|-|ab1|-|
         db2|c2|bb1|a1|ab1|eb2|gb2|bb1|eb2|ab1 d2|
         eb2|-|d2|g1|eb2|e2|a1|d2|g2|-|
         g1|-|-|-|e2|a1|d2|-|  g1|-|-|-|c2|-|b1|e2|
         e2|a1|d2|-|c2|-|c#2|-|f#2|-""")]

# How far each half of the strings is into the synth, by bar. A half that holds under the other's
# movement stays mostly bowed; nothing is synth where nothing moves.
FUTURE = dict(
    high=[(1, 0), (30, 0), (31.3, .95), (36.5, .95), (38.5, .3), (42, .3), (43.5, 0), (51, 0), (52, .3), (59, .3), (60.2, .95),
          (63.7, .95), (64.8, 0), (82.5, 0), (83.3, .95), (86.7, .95), (88, .3), (90.5, .3), (91.5, 0), (101, 0)],
    low=[(1, 0), (30, 0), (31.5, .3), (36, .3), (37.2, .95), (42.7, .95), (43.7, 0), (50.3, 0), (51.3, .95), (59.7, .95), (61, .3),
         (63.5, .3), (64.8, 0), (82.5, 0), (84, .3), (86, .3), (87.2, .95), (90.7, .95), (91.7, 0), (101, 0)])

# The heartbeat is always a pair, thump-thump: how far apart the two are, then the beats where a
# pair begins (d: softer; +: on the fifth, or on what PITCH has after a +), bar after bar.
CALM, NEAR = F(1, 2), F(1, 4)
HEART = {  # first and last bar
    (1, 2): (CALM, ["0"]), (3, 14): (CALM, ["0 2"]), (15, 28): (CALM, ["0", "0 +2"]), (29, 30): (NEAR, ["0 2"]),
    (31, 42): (NEAR, ["0 +2"]), (43, 48): (CALM, ["0"]), (49, 54): (CALM, ["0 3", "2"]), (55, 63): (NEAR, ["0 +2", "0 +3"]),
    (64, 64): (CALM, ["0 2"]), (65, 69): (CALM, ["0"]), (71, 71): (CALM, ["d0"]),  # it slows, and stops
    (83, 83): (CALM, ["d0"]), (84, 86): (CALM, ["0"]), (87, 98): (CALM, ["0 2"]), (99, 100): (CALM, ["0"])}
PITCH = """
    e2 - b1 - g1 - a1 - c2 - g#1 - bb1 -  eb2 g1 c2 ab1 bb1 a1+eb2 ab1 bb1 c2 g1+eb2 f1 bb1 ab1 bb1 g1 bb1|e2
    a1 g#1+c#2 f#1 d2 b1+e2 c#2 f#1 b1 d2 a1 b1 e2  e2 - c2 - c#2 - gb1 - eb2 - ab1 -
    db2 c2+f1 bb1 gb1 ab1 eb2 gb1 bb1 eb2 ab1|d2  eb2 f1 d2 g1 eb2 c2 a1 d2 g1 -
    g1 - - - e2 a1 d2 - g1 - - - c2 d2 b1 e2  e2 a1 d2 -  c2 - c#2 - f#1 -""".split()

# where each part sits, in dB: its loudest 0.4 s within 4 s, section by section
LEVELS = dict(
    #         dream old young deeper answer last whole closing asleep
    rh=      [-4,   0,  0,    -3,    0,     -1,  0,    0,      -4],
    lh=      [-1,   -1, -1.5, -1,    -1.5,  -2,  0,    -1.5,   -1],
    harp=    [-1,   0,  0,    -1,    0,     0,   0,    0,      -1],
    strings= [-4,   -2, -1.5, -3.5,  -1.5,  -1.5, -1.5, -2,    -4])

OVER = 11  # dB: the kick's peak above the 95th percentile of all the rest, both under 150 Hz (Kyle could not hear it at 3)

INSTRUMENTS["kick"] = Part("Heartbeat", "bass8vb", {"sus": kick}, group="perc", extend=False, short="Hb.")


def section_of(beat):
    bar = int(beat // 4) + 1
    return next(name for name, (a, b) in SECTIONS.items() if a <= bar <= b)


def half(names, at):
    """What a row of names, one a bar, says at a beat: `-` repeats, | splits the bar."""
    bar = int(at // 4)
    while names[bar] == "-":
        bar -= 1
    now = names[bar].split("|")
    return now[int(at % 4 >= 2) if len(now) > 1 else 0]


def fifth(key):
    """The note a fifth above `key`, spelled as its chord spells it, in the kick's range."""
    letters, sign = "fcgdaeb", key[1:-1]
    i = letters.index(key[0]) + 1
    alter = sign.count("#") - sign.count("b") + (i == 7)
    name = letters[i % 7] + ("#" * alter if alter > 0 else "b" * -alter)
    return next(name + o for o in "12" if 28 <= midi(name + o) <= 39)


def compose():
    assert len(CHORDS) == len(PITCH) == BARS, (len(CHORDS), len(PITCH))
    p = Loop("The dream first", bpm=BPM, key_sharps=KEYS[0][1])
    p.voices = True
    for bar, sharps in KEYS[1:]:
        p.key((bar - 1) * 4, sharps)
    for bar, text in WORDS.items():
        p.tempo((bar - 1) * 4, None, text)
    changes = []
    for i, names in enumerate(CHORDS):
        for j, name in enumerate(names.split("|")):
            if name != "-":
                p.chord(i * 4 + 2 * j, name)
                changes.append(i * 4 + 2 * j)
    changes.append(BARS * 4)
    for staff, parts in dict(vn=VN, va=VA, vc=VC, cb=CB).items():
        for part in parts:
            assert len(part.splitlines()) == BARS, (staff, len(part.splitlines()))
            for at, keys, n, _ in read(part):
                p.add(at, keys, 58 if n >= 2 else 62, n, staff=staff, at=p.when(at), secs=float(n) * BEAT)
    p.tune = []
    for staff, text, vel in (("rh", RH, 47), ("harp", HARP, 46), ("lh", LH, 44)):
        assert len(text.splitlines()) == BARS, (staff, len(text.splitlines()))
        before, notes = len(p.notes), read(text)
        for i, (at, keys, n, _) in enumerate(notes):
            touch, until = vel - (0 if at % 4 == 0 else 3), at + n + F(1, 8)
            if staff == "lh":  # the pedal holds it until the chord changes
                until = max(at + n, min(c for c in changes if c > at))
            else:  # higher notes a little fuller; the last before a rest let go
                touch += 0.4 * (midi(keys[0]) - 71) - (4 if i + 1 < len(notes) and notes[i + 1][0] > at + n else 0)
            p.play(at, keys, touch, n, until=until, staff=staff)
        if staff != "lh":
            p.tune += p.notes[before:]
    for bar, (fives, threes) in DREAM.items():
        beats = 4 if 91 <= bar <= 94 else 8
        t = F((bar - 1) * 4)
        after = DREAM.get(bar + beats // 4) or (DREAM[1] if bar == 99 else None)
        coming = {midi(k) % 12 for cell in after if cell for k in cell.split()} if after else None
        for cell, touch, hand in ((fives, 46, "rh" if bar in SWAPPED else "lh"), (threes, 41, "lh" if bar in SWAPPED else "rh")):
            keys, count = (cell or "").split(), beats * 4
            for k in range(count if keys else 0):
                key = keys[k % len(keys)]
                again = next((j for j in range(k + 1, count) if keys[j % len(keys)] == key), None)
                rings = coming is not None and midi(key) <= 52 and not {(midi(key) + 1) % 12, (midi(key) - 1) % 12} & coming  # a beat into the next chord
                p.play(t + F(k, 4), key, touch + (3 if k % 16 == 0 else 0), F(1, 4), staff=hand,
                       until=t + (F(again, 4) if again else beats + rings))
    for (first, last), (apart, rhythms) in HEART.items():
        for bar in range(first, last + 1):
            for pair in rhythms[(bar - first) % len(rhythms)].split():
                at = (bar - 1) * 4 + F(pair.strip("d+"))
                root, _, other = half(PITCH, at).partition("+")
                key, vel = (other or fifth(root)) if "+" in pair else root, 36 if "d" in pair else 60
                for t, v in ((at, vel), (at + apart, 0.8 * vel)):
                    p.add(t, key, round(v), apart, staff="kick", at=p.when(t), secs=0.45)
    return p


def show(p):
    print("the tune against what sounds with it, a half step or major seventh in any octave, on notes that are long or on a strong beat:")
    tune = {id(n) for n in p.tune}
    others = [n for n in p.notes if n.staff != "kick" and id(n) not in tune]
    where = lambda n: f"bar {int(n.onset // 4) + 1} beat {float(n.onset % 4) + 1:g} {n.name}"
    for n in p.tune:
        if n.dur >= 1 or n.onset % 2 == 0:
            rubs = {(o.staff, o.name, (midi(n.name) - midi(o.name)) % 12) for o in others if (midi(n.name) - midi(o.name)) % 12 in (1, 11)
                    and min(o.at + o.secs, n.at + float(n.dur) * BEAT) - max(o.at, n.at) > 0.4}
            if rubs:
                print(" ", where(n), half(CHORDS, n.onset) + ":", *(f"{a}-{b}({'b9' if c == 1 else 'M7'})" for a, b, c in sorted(rubs)))
    q = Loop("", bpm=BPM)
    q.notes = [n for n in p.notes if n.staff != "kick"]
    print("half steps and minor ninths held together:", *(f"{int(b)}:{x}/{y}" for b, x, y in clashes(q)))
    print("the kick against the low notes under it:")
    for k in (n for n in p.notes if n.staff == "kick"):
        rub = {n.name for n in others if n.at <= k.at + 0.3 and n.at + n.secs > k.at + 0.1 and midi(n.name) < 60
               and (midi(n.name) - midi(k.name)) % 12 in (1, 11, 6)}
        if rub:
            print(" ", where(k), half(CHORDS, k.onset) + ":", *rub)
    for st, lo, hi in (("rh", "g3", "c6"), ("harp", "b3", "c6"), ("vn", "g3", "a5"), ("va", "c3", "e5"), ("vc", "c2", "a4"),
                       ("cb", "e1", "c3"), ("kick", "e1", "f2")):
        out = {n.name for n in p.notes if n.staff == st and not midi(lo) <= midi(n.name) <= midi(hi)}
        if out:
            print("out of range", st, out)
    flows = {b: [st for st in STRINGS if sum(n.staff == st and n.onset // 4 == b - 1 for n in p.notes) >= 8] for b in range(1, BARS + 1)}
    print("moving in eighths:", *(f"{b}:{'+'.join(v)}" for b, v in flows.items() if v))
    print("no kick in bars", *(b + 1 for b in range(BARS) if not any(n.staff == "kick" and n.onset // 4 == b for n in p.notes)))


# ------------------------------------------------------------ sound
def turned(x, start):
    """`x`, beginning at sample `start`, laid round one turn of the loop."""
    out = np.zeros((SIZE, 2), np.float32)
    start %= SIZE
    while len(x):
        n = min(len(x), SIZE - start)
        out[start:start + n] += x[:n]
        x, start = x[n:], 0
    return out


def placed(p, name, staff):
    """One hand, or the harp, in one section: a loop with only that in it."""
    t0 = (SECTIONS[name][0] - 1) * BAR
    notes = [replace(n, at=n.at - t0 + 0.5) for n in p.notes if n.staff == staff and section_of(n.onset) == name]
    if not notes:
        return None
    if staff == "harp":
        q = Loop("", bpm=BPM)
        q.notes = notes
        x = by_staff(q.stems())["harp"]
        p.played["harp"] = q.played["harp"]
    else:
        x = soft_piano(notes, BPM)
        if name in ("dream", "deeper", "asleep"):  # 18's echo
            x = delay(x, 0.75 * BEAT / 2, feedback=0.45, mix=0.22)
    return turned(np.asarray(x, np.float32), round((t0 - 0.5) * SR))


def span(x, name):
    a, b = SECTIONS[name]
    return x[round((a - 1) * BAR * SR):round(b * BAR * SR)]


def near(x, name):
    """How loud a part's notes are in a section, where it plays."""
    top = maximum_filter1d(co.loudness(span(x, name), 0.4)[::480], 400)
    return float(np.median(top[top > top.max() - 14]))


def perform(p):
    p.played = {"piano": ["Muse Soft Piano"], "kick": ["low sine"]} | {st: ["Muse Strings", "synth"] for st in STRINGS}
    stems = {}
    for i, name in enumerate(SECTIONS):  # one at a time: each already runs four copies of MuseScore
        for staff in ("lh", "rh", "harp"):
            x = placed(p, name, staff)
            if x is not None:
                stems[staff] = stems.get(staff, 0) + x * np.float32(10 ** ((LEVELS[staff][i] - near(x, name)) / 20))
        print("played", name, flush=True)

    def one(st):
        points = FUTURE["high" if st in ("vn", "va") else "low"]
        return st, sum(moving_strings(co.around([n for n in p.notes if n.staff == st], BPM), BPM, st, points))

    with ThreadPoolExecutor(2) as pool:
        parts = {st: x * 10 ** ((co.LEVEL[st] - lufs(x)) / 20) for st, x in pool.map(one, STRINGS)}
    total, slope = sum(parts.values()), np.zeros(SIZE)
    for want, name in zip(LEVELS["strings"], SECTIONS):
        span(slope, name)[:] = want - near(total, name)
    gain = 10 ** (uniform_filter1d(slope, int(2.5 * SR), mode="wrap") / 20)[:, None]
    stems |= {st: (x * gain).astype(np.float32) for st, x in parts.items()}

    # as loud against the rest in every section
    hits, beats = [(round(n.at * SR), kick(n.name) * n.vel / 60) for n in p.notes if n.staff == "kick"], np.zeros(SIZE)
    for k, hit in hits:
        np.add.at(beats, np.arange(k, k + len(hit)) % SIZE, hit)
    now, rest_, gain = low(beats), low(sum(stems.values()).mean(axis=1)), np.zeros(SIZE)
    for name in SECTIONS:
        span(gain, name)[:] = OVER + 20 * np.log10(np.percentile(span(rest_, name), 95) / span(now, name).max())
    beats *= 10 ** (uniform_filter1d(gain, int(2.5 * SR), mode="wrap") / 20)
    stems["kick"] = np.repeat(beats[:, None], 2, axis=1)
    return stems


def report(x, dry):
    print(f"{NAME}: {len(x) / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dBFS")
    for label, y in (("everything", x), ("without the kick", sum(v for k, v in dry.items() if k != "kick"))):
        now = np.array([level(np.take(y, range(i, i + SR), axis=0, mode="wrap")) for i in range(0, SIZE, SR // 2)])
        rises = np.roll(now, -2) - now
        print("biggest rises from one second to the next,", label + ":", *(f"{rises[i]:.1f} dB at bar {i / 2 / BAR + 1:.1f}" for i in np.argsort(-rises)[:5]))
    print(f"join: step {np.abs(x[0] - x[-1]).max():.5f}, 99th percentile inside {np.percentile(np.abs(np.diff(x, axis=0)), 99):.5f}; "
          f"last second {level(x[-SR:]):.1f}, first {level(x[:SR]):.1f} dB")
    print(f"{'':38}", *(f"{n:>7}" for n in SECTIONS))
    row = lambda label, f: print(f"{label:38}", *(f"{v:7.1f}" if v > -60 else "      ." for v in map(f, SECTIONS)))
    row("LUFS", lambda n: lufs(span(x, n)))
    for k in ("lh", "rh", "harp", *STRINGS):
        row(k, lambda n: near(dry[k], n))
    row("strings together", lambda n: near(sum(dry[s] for s in STRINGS), n))
    db = lambda v: 20 * np.log10(v + 1e-9)
    beats = low(dry["kick"].mean(axis=1))
    rest_ = low(sum(x for k, x in dry.items() if k != "kick").mean(axis=1))
    row("kick over the rest's 95th pc., <150 Hz", lambda n: db(span(beats, n).max()) - db(np.percentile(span(rest_, n), 95)))


if __name__ == "__main__":
    p = compose()
    if sys.argv[1:] == ["notes"]:
        show(p)
    elif sys.argv[1:]:
        p.played = {}
        for name in sys.argv[1:]:
            for staff in ("lh", "rh"):
                x = placed(p, name, staff)
                print(name, staff, "rests" if x is None else round(near(x, name), 1), flush=True)
    else:
        dry = perform(p)
        alone = from_quiet(hall(dry))
        x = match_lufs(sum(alone.values()), -20)
        write_wav(RENDERS / OUT / f"{NAME}.wav", x, norm=False)
        k = 10 * SR
        write_wav(RENDERS / OUT / f"{NAME}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
        alone["piano"] = alone.pop("lh") + alone.pop("rh")
        save_solos(f"{OUT}/{NAME}", alone)
        p.save_score(f"{OUT}/{NAME}")
        report(x, dry)
