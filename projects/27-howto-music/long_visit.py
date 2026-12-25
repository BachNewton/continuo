"""21a: the long visit. Kyle's melody told by grandparents and grandchildren: A B A B C A, 96 bars, 6:00.

- **A, bowed strings that hold.** The first A is his bars 1 to 16, the second his 17 to 32.
- **B, synth strings that move** as in 17c: one part flows in eighths, the others hold.
  The first B plays with his liveliest bars over new chords; the second tells his first 16 bars at
  twice the speed.
- **C, the dream:** five against three in sixteenths, about as fast as 18a, with his bars 9 to 13 and 15,
  then 19 and 31, above it at half speed.
- **Dropped motifs that come back:** bars 9 and 10 (hold, neighbour, fall), 19, and the octave of 31.
- **The last A** shares the tune between harp and piano, and his climb B C D Eb leads to bar 1.

    .venv\\Scripts\\python projects\\27-howto-music\\long_visit.py [notes | A1 B1 A2 B2 C A3]

`notes` checks the writing; section names write excerpts to the folder in LONG_VISIT_OUT; nothing: the piece.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

import cradle_orbit as co
import from_musescore
import lullaby as lu
import taking_turns as tt
from cradle_orbit import STRINGS, Loop, around, bars, climb, closed, from_quiet, hall, level, lines, moving_strings, rest, rock
from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, by_staff, save_solos
from continuo.space import delay
from heartbeat import kick, low
from kyles_tune import FILE
from phrase import read
from sketches import OUT, clashes

BARS = 96
co.BARS = BARS  # its loop functions read this when they run
NAME, BPM = "21a-the-long-visit", 64
FORM = {"A1": (0, 16), "B1": (16, 32), "A2": (32, 48), "B2": (48, 60), "C": (60, 80), "A3": (80, 88), "both": (88, 92), "home": (92, 96)}
TITLES = {"A1": "A: the grandparents", "B1": "B: the grandchildren", "A2": "A: the story goes on", "B2": "B: told twice as fast",
          "C": "C: the dream", "A3": "A: together"}

CHORDS = """G G+ Em/G Cm/G Em7 Am9 D9sus D7b9  G G+ Em/G G7 Cmaj9 D/C Bm7 Em11
Em9 A7/C# Dadd9 D7/C Bm7 Em7 Am9 D9sus|D7  G/B Cmaj7 Cm6 G/D Ebmaj7 F69 Gadd9 Em11
Cmaj9 D13/C Bm7 Em7 Cadd9 A7/C# F#m11 D9  G/B Cmaj7 Cm6/Eb G/D Em9 A9 D9sus D7b9
Cmaj7 Am9 D9sus C6|Cm6 G/B|G+/B Em9|G7/D Cmaj9|D/C Bm7|Em7  Cmaj9 Gmaj7/B Em9 F#m11
Bm11 - Gmaj9 - Dmaj9/F# - Em9 - Cadd9 - Am7 - Bm7 - Gmaj9 - Em9 - D9sus -
G G+ Em/G Cm/G Em7 Am9 D9sus D7b9  G G+ Em/G G7  Em9 A9 D9sus D7b9""".split()

DREAM = [("b2 f#3 a3 d4 f#3", None), ("g2 d3 b3 d4 a3", "d4 f#4 a4"), ("f#2 d3 a3 e4 d3", "e4 f#4 a4"), ("e2 b2 g3 d4 b3", "d4 g4 b4"),
         ("c3 g3 d4 e4 g3", "d4 e4 g4"), ("a2 e3 c4 g3 e3", "e4 g4 a4"), ("b2 f#3 a3 d4 f#3", "b3 d4 f#4"), ("g2 d3 b3 d4 a3", "d4 a4 b4"),
         ("e2 b2 g3 d4 b3", "d4 f#4 b4"), ("d2 a2 e3 g3 c4", None)]  # two bars each: the fives, the threes

# His strings, 15a's, are in A; the rest is one flowing part against held ones.
VN = ["""d4|r|r|r|r|r|r|r|  g4|-|-|-|-|a4|-|-|
         b3 d4 g4 f#4 d4 b3 d4 e4|e4|f#4 a4 f#4 d4 a3 d4 e4 d4|d4|d4 f#4 a4 f#4 d4 b3 a3 b3|e4|c4 e4 g4 a4 g4 e4 c4 e4|e4 d4|
         d4|e4|eb4|d4|-|-|-|-|
         b4|-|-|-|-|a4|-|-|  b4|-|a4|g4|f#4|e4|-|eb4|
         e4|-|-|e4 eb4|d4 g4 d4 b3 d#4 g4 d#4 b3|e4 d4|e4 g4 b4 g4 f#4 a4 f#4 d4|d4 e4|d4 e4 g4 e4 b3 d4 e4 g4|d4|g4 e4 b3 e4|e4|
         r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|
         d4|r|r|r|r|r|r|r|  b3 d4 g4 d4 b3 g3 b3 d4|d#4|b3 e4 g4 e4 b3 g3 b3 e4|d4|  f#4|e4|-|eb4""",
      "b3|-|-|c4|b3|-|c4|-|  b3|-|-|-|-|d4|-|-|" + "r|" * 16 + "e4|d4|-|-|e4|-|-|-|  d4|e4|eb4|d4|-|c#4|c4|-|"
      + "r|" * 32 + "b3|-|-|c4|b3|-|c4|-|  r|r|r|r|  d4|c#4|c4|-"]
VA = ["""g3|-|-|-|-|-|-|f#3|  g3|-|-|-|-|a3|-|b3|
         g3|g3 a3 c#4 e4 c#4 a3 g3 a3|a3|a3 c4 d4 f#4 d4 c4 a3 f#3|f#3|b3 d4 e4 g4 e4 d4 b3 g3|g3|a3 c4 e4 g4 f#4 d4 c4 a3|
         b3|-|c4|b3|bb3|c4|b3|-|
         -|a3|-|b3|g3|a3|b3|c4|  b3|-|c4|b3|-|g3|-|f#3|
         b3|-|c4|-|g3 a3|b3 d4 g4 d4 b3 d4 f4 d4|g3 a3|d4 f#4 d4 b3 b3 e4 g4 e4|g3|b3 d4 f#4 d4 b3 g3 b3 d4|g3|a3 c#4|
         r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|r|
         g3|-|-|-|-|-|-|f#3|  g3|g3 b3 d#4 b3 g3 b3 d#4 g4|g3|g3 b3 d4 f4 d4 b3 g3 b3|  b3|g3|-|f#3"""]
VC = ["""d3|d#3|e3|eb3|d3|c3|d3|-|  -|d#3|e3|f3|e3|f#3|-|g3|
         e3|-|d3|f#3|d3|e3|-|d3|
         d3 g3 b3 d4 b3 g3 d3 g3|e3 g3 b3 e4 b3 g3 e3 g3|eb3 g3 a3 c4 eb4 c4 a3 g3|d3 b3 g3 d3 b2 d3 g3 b3|
         g3 bb3 d4 bb3 g3 eb3 g3 bb3|a3 c4 d4 c4 a3 f3 g3 a3|b3 d4 b3 g3 d3 g3 a3 b3|g3 b3 d4 e4 d4 b3 g3 b3|
         g3|f#3|-|g3|-|-|a3|f#3|  g3|-|-|-|-|e3|d3|-|
         e3 g3 b3 g3 e3 c3 e3 g3|c3 e3 g3 b3 g3 e3 c3 e3|d3 g3 a3 c4 a3 g3 e3 g3|e3 g3 a3 g3 eb3 g3 a3 c4|
         d3 d#3|e3 f3|e3 f#3|f#3 g3|e3|d3|e3|c#3|
         f#3|-|d3|-|-|-|e3|-|-|-|-|-|d3|-|-|-|e3|-|d3|-|
         -|d#3|e3|eb3|d3|c3|d3|-|  -|d#3|e3|f3|  g3|e3|d3|-"""]
CB = ["""g1|-|-|-|e1|a1|d2|-|  g1|-|-|-|c2|-|b1|e2|
         -|c#2|d2|c2|b1|e2|a1|d2|  b1|c2|-|d2|eb2|f2|g1|e2|
         c2|-|b1|e2|c2|c#2|f#2|d2|  b1|c2|eb2|d2|e2|a1|d2|-|
         c2|a1|d2|c2|b1|e2 d2|c2|b1 e2|c2|b1|e2|f#2|
         b1|-|g1|-|f#1|-|e1|-|c2|-|a1|-|b1|-|g1|-|e1|-|d2|-|
         g1|-|-|-|e1|a1|d2|-|  g1|-|-|-|  e2|a1|d2|-"""]
HIGH = [(1, 0), (15.8, 0), (17.2, .95), (24.5, .95), (26, 0), (52, 0), (53.2, .95), (59.5, .95), (61, 0), (87.6, 0), (89, .95), (92.3, .95), (94, 0), (97, 0)]
LOW = [(1, 0), (24, 0), (25.2, .95), (32, .95), (33.5, 0), (47.6, 0), (49, .95), (52.4, .95), (53.6, 0), (97, 0)]

# what is not Kyle's own notes, a line a bar
B1 = lines("g5:1 f#5:1/2 d5:1/2 e5:1/2 b4:1/2 d5:1",       # his bar 11 ...
           "g5:1 e5:1/2 c#5:1/2 e5:1/2 a4:3/2",            # ... with its notes bent to the new chord
           "f#5:1/2 a5:1/2 d5:1/2 f#5:1/2 a5:1 f#5:1/2 e5:1/2",
           "d5:1 a4:1/2 d5:1/2 a4:1 r:1",                  # his bar 14
           "r:1/2 b4:1/2 d5:1/2 f#5:1/2 a5:3/2 f#5:1/2",
           "g5:1/2 b5:1/2 g5:1/2 e5:1/2 b4:1 d5:1",
           "c5:1/2 e5:1/2 g5:1/2 b5:1/2 a5:3/2 g5:1/2",    # his bar 12
           "e5:1 d5:1/2 a4:1/2 c5:1/2 d5:1/2 f#5:1",
           "r:2 g4:1/3 b4:1/3 d5:1/3 g5:1",                # his falling triplets (harp) turned upside down
           "r:2 g4:1/3 b4:1/3 e5:1/3 g5:1",
           "r:2 g4:1/3 c5:1/3 eb5:1/3 a5:1",
           "g5:3/2 d5:1/2 b4:1 d5:1",
           "d5:2 eb5:1 bb4:1",                             # his bars 9 and 10 go on changing a note:
           "d5:2 f5:1 c5:1",                               # E, D# before; now E flat, F, G
           "d5:2 g5:1 d5:1",
           "r:4")
B1_HARP = lines(rest(8), "d5:1/3 b4:1/3 g4:1/3 d5:1 r:2", "e5:1/3 b4:1/3 g4:1/3 e5:1 r:2", "c5:1/3 g4:1/3 eb4:1/3 c5:1 r:2",
                rest(4), "r:2 b3:1/3 d4:1/3 g4:1/3 a4:1/3 b4:1/3 d5:1/3")
B2 = lines("b5:1 b4:1 b5:2", "b5:1 g5:1 c6:1 a5:1", "b5:3/2 a5:1/2 g5:2", "e5:1 a5:1/2 b5:1/2 a5:1 c6:1/2 eb6:1/2",  # his 1-8, begun with the octave of his bar 31
           "d5:1 e5:1/2 b4:1/2 d5:1 d#5:1/2 b4:1/2",                                                            # 9, 10
           "g5:1/2 f#5:1/4 d5:1/4 e5:1/4 b4:3/4 c5:1/2 e5:1/2 f5:1/2 g5:1/2",                                    # 11, 12
           "e5:1 d5:1 d5:1/2 a4:1/2 d5:1/2 a4:1/2",                                                              # 13, 14
           "g5:1/2 f#5:1/4 d5:1/4 e5:1/4 b4:3/4 b4:1/3 d5:1/3 g5:1/3 b5:1",                                      # 15, 16
           "e5:3 b4:1/2 g4:1/2", "d5:1 f#5:1 d5:1 a4:1/2 f#4:1/2", "b4:2 g4:2", "a4:4")                                    # sleepy; his bar 19 again
B2_HARP = lines("r:1 b4:1/2 g4:1/2 r:1 b4:1/2 g4:1/2", rest(1), "r:3 d5:1/2 a4:1/2", rest(9))
DREAM_TUNE = lines(rest(2), "d5:4", "e5:2 b4:2", "d5:4", "c#5:2 b4:2", "g5:2 f#5:1 d5:1", "e5:1 b4:3", "c5:2 e5:2", "g5:4",
                   "e5:4", "d5:4", rest(2), "g5:2 f#5:1 d5:1", "e5:1 b4:3",
                   "d5:2 f#5:2", "d5:2 a4:1 f#4:1", "d5:2 d4:2", "d5:4")  # his bars 19 and 31, half speed
A3_CHILD = lines("r:2 g4:1/3 b4:1/3 d5:1/3 g5:1", "r:2 b4:1 b5:1", "r:4", "r:4", "r:1 g5:1 f#5:1/2 d5:1/2 e5:1",
                 "r:2 c5:1 e5:1", "r:4", "r:4")
ANSWER = "d5:1 f#5:1 d5:1 a4:1/2 f#4:1/2"  # his bar 19, in his empty bar 24: the children give it back over D9

LH = lines(*co.A["lh"].splitlines()[:16],
           climb("e2 b2 g3 b3 d4"), climb("c#2 a2 e3 g3 a3"), "d2:1 a2:1 f#3:1 a3:1", climb("c2 a2 d3 f#3 a3"),
           climb("b1 f#2 d3 f#3 a3"), climb("e2 b2 d3 g3 b3"), climb("a1 e2 g2 c3 g3"), "d2:1 a2:1 c3+a3:1 c3+f#3:1",
           "b1+g2:2 d3:2", "c2+g2:2 e3:2", "c2+g2:2 eb3:2", "d2+b2:2 g3:2",
           climb("eb2 bb2 g3 bb3 d4"), climb("f2 c3 a3 c4 d4"), climb("g2 d3 a3 b3 d4"), climb("e2 b2 g3 a3 d4"),
           *co.A["lh"].splitlines()[16:20], climb("c2 g2 e3 g3 e4 g4 d5", 1), co.A["lh"].splitlines()[21],
           climb("f#2 c#3 e3 a3 b3"), "d2:1/2 a2:1/2 c3:1/2 e3:1/2 f#3:2", *co.A["lh"].splitlines()[24:26], "eb2+c3:4", *co.A["lh"].splitlines()[27:],
           "c2:1 g2:1 e3:1 b3:1", "a1:1 e2:1 c3:1 g3:1", "d2:1 a2:1 c3:1 g3:1", "c2:1 a2:1 eb3:1 g3:1",
           "b1+g2:4", "e2+b2:2 d2+b2:2", "c2:1/2 g2:1/2 e3:1 c2:1/2 a2:1/2 f#3:1", "b1:1/2 f#2:1/2 d3:1 e2:1/2 b2:1/2 g3:1",
           climb("c2 g2 e3 b3 d4"), climb("b1 g2 d3 g3 b3"), "e2+b2:2 g3:2", "f#2+c#3:4",
           rest(20),
           "g1+d2:1 b2:1 d3:1 g3:1", "g1+d#2:1 b2:1 d#3:1 g3:1", "g1+e2:1 b2:1 e3:1 g3:1", "g1+eb2:1 c3:1 eb3:1 g3:1",  # his bars 1 to 4 and
           climb("e2 b2 d3 g3 b3"), climb("a1 e2 g2 c3 g3"), climb("d2 a2 c3 e3 g3"), climb("d2 a2 c3 f#3 a3"),
           rock("g1 d2 b2 d3 g3"), rock("g1 d#2 b2 d#3 g3"), rock("g1 e2 b2 e3 g3"), rock("g1 d2 b2 f3 g3"),     # 9 to 12 trade figures
           *co.A["lh"].splitlines()[28:])

# The heartbeat: its note in each bar (. for silence), always in the chord, and (beat, force) in each section
KICK = """g1 g1 g1 g1 b1 a1 a1 a1  g1 g1 g1 g1 c2 a1 b1 .
b1 a1 a1 a1 b1 b1 a1 a1  b1 c2 c2 b1 bb1 c2 g1 .
c2 a1 b1 b1 c2 a1 a1 a1  g1 g1 g1 g1 b1 a1 a1 .
c2 a1 a1 c2 b1 b1 c2 b1  c2 b1 b1 .
b1 b1 g1 g1 a1 a1 b1 b1 g1 g1 a1 a1 b1 b1 g1 g1 b1 b1 a1 .
g1 g1 g1 g1 b1 a1 a1 a1  g1 g1 g1 g1  b1 a1 a1 .""".split()
# Always a thump-thump (Kyle: "I want a thump thump"): slow pairs in A, quick ones in B, one a bar in C
RESTING, LUBDUB = ((0, 1), (.5, .8), (2, .85), (2.5, .7)), ((0, 1), (.5, .8))
SKIP, STEPS = ((0, 1), (.25, .8), (2, .85), (2.25, .7)), ((0, 1), (.25, .8), (1.5, .7), (1.75, .55), (3, .8), (3.25, .65))
BEATS = [RESTING] * 16 + [SKIP] * 8 + [STEPS] * 8 + [RESTING] * 16 + [SKIP] * 10 + [RESTING] * 2 + [LUBDUB] * 20 + [RESTING] * 8 + [STEPS] * 4 + [RESTING] * 4

# dB behind the tune, section by section
BEHIND = dict(rh=dict(A2=5, C=0, A3=4, home=2), harp=dict(A1=1, B1=2, B2=5, C=1), halo=dict(A1=4, A2=4, B1=6, B2=6, C=3, A3=5, both=6, home=5),
              lh=dict(A1=0, B1=1, A2=1, B2=1, A3=1, both=1, home=1), five=dict(C=4), three=dict(C=6),
              vn=dict.fromkeys(FORM, 8), va=dict.fromkeys(FORM, 7), vc=dict.fromkeys(FORM, 7) | dict(C=10), cb=dict.fromkeys(FORM, 10) | dict(C=11))
KICK_UNDER = 1  # dB below the low strings of its section, both measured under 150 Hz

muse.BAND["halo"] = ("Violas", "alto", "Muse Strings/Violas")
lu.SPEAKS["halo"] = 0.1
INSTRUMENTS["halo"] = replace(INSTRUMENTS["va"], label="Violas, tune", short="Vla. t.")
INSTRUMENTS["kick"] = replace(INSTRUMENTS["vc"], label="Heartbeat", short="Hb.", group="")


def compose():
    his = from_musescore.parts(FILE)
    p = Loop("The long visit", bpm=BPM, key_sharps=1)
    p.voices = True
    p.key(240, 2)
    p.key(320, 1)
    changes = []
    for bar, names in enumerate(CHORDS):
        for i, name in enumerate(names.split("|")):
            if name != "-":
                p.chord(bar * 4 + 2 * i, name)
                changes.append(bar * 4 + 2 * i)
    assert len(CHORDS) == len(KICK) == len(BEATS) == BARS, (len(CHORDS), len(KICK), len(BEATS))
    ends = changes[1:] + [BARS * 4]
    p.pedals = [(p.when(a), p.when(b) - 0.05) for a, b in zip(changes, ends)]
    after = lambda at: min(e for e in ends if e > at)
    for name, words in TITLES.items():
        p.tempo(FORM[name][0] * 4, None, words)
    beat = 60 / BPM

    for staff, voices in zip(STRINGS, (VN, VA, VC, CB)):
        for part in voices:
            assert part.count("|") == BARS - 1, (staff, part.count("|") + 1)
            for at, keys, n, _ in read(bars(part)):
                p.add(at, keys, 62, n, staff=staff, at=p.when(at), secs=float(n) * beat)

    assert len(LH.splitlines()) == BARS, len(LH.splitlines())
    for at, keys, n, _ in read(LH):
        p.play(at, keys, 42 - (0 if at % 4 == 0 else 4), n, until=max(after(at), at + n), staff="lh")

    line = {"rh": [], "harp": []}
    def his_bars(staff, first, last, to, into=None):
        for at, k, n in his[staff]:
            if first * 4 - 4 <= at < last * 4:
                line[into or staff].append((at + (to - first) * 4, k, n))
    def ours(staff, first, text):
        line[staff] += [(at + first * 4 - 4, k, n) for at, keys, n, _ in read(text) for k in keys]
    his_bars("rh", 1, 15, 1)
    his_bars("harp", 16, 16, 16)
    ours("rh", 17, B1), ours("harp", 17, B1_HARP)
    his_bars("harp", 17, 32, 33), his_bars("rh", 25, 28, 57 - 16)
    ours("rh", 40, ANSWER)
    ours("rh", 49, B2), ours("harp", 49, B2_HARP)
    ours("harp", 61, DREAM_TUNE)
    his_bars("rh", 1, 8, 81, "harp"), ours("rh", 81, A3_CHILD)
    his_bars("rh", 9, 12, 89)
    his_bars("harp", 29, 32, 93), ours("rh", 95, "d4:1 d5:1 d5:2\neb5:2 b4:2")
    for staff, vel in (("rh", 45), ("harp", 44)):
        for at, k, n in line[staff]:
            # it rings until the chord changes, or until the tune moves a half step away
            until = max(at + n, after(at))
            until = min([until] + [t for t, q, _ in line[staff] if at < t < until and abs(midi(q) - midi(k)) in (0, 1)])
            p.play(at, k, vel - (0 if at % 4 == 0 else 4), n, until=until, staff=staff)
    # bowed violas hold what a struck note can't: the tune's long notes, wherever the grandparents or the dream have it
    for staff, spans in (("rh", ((1, 16), (89, 92))), ("harp", ((33, 48), (61, 88), (93, 96)))):
        for at, k, n in line[staff]:
            if any(a * 4 - 4 <= at < b * 4 for a, b in spans) and n >= (1 if 240 <= at < 320 else 2):
                p.add(at, k, 58, n, staff="halo", at=p.when(at), secs=float(n) * beat)

    p.hands = {"five": [], "three": []}
    for i, (five, three) in enumerate(DREAM):
        t = 240 + i * 8
        for hand, cell, staff, vel in (("five", five, "lh", 46), ("three", three, "rh", 41)):
            keys = cell.split() if cell else []
            for k in range(32 if keys else 0):
                again = next((j for j in range(k + 1, 32) if keys[j % len(keys)] == keys[k % len(keys)]), None)
                before = len(p.notes)
                key = midi(keys[k % len(keys)])
                low_one = key <= 48 and i < len(DREAM) - 1 and abs(key - midi(DREAM[i + 1][0].split()[0])) != 1
                p.play(t + F(k, 4), keys[k % len(keys)], vel - (0 if k % 16 == 0 else 4), F(1, 4),
                       until=t + F(again, 4) if again else t + 8 + F(low_one, 2), staff=staff)
                p.hands[hand] += p.notes[before:]
    for bar, note in enumerate(KICK):
        for b, force in BEATS[bar] if note != "." else ():
            p.add(bar * 4 + F(b), note, round(60 * force), F(1, 4), staff="kick", at=p.when(bar * 4 + b), secs=0.5)
    return p


def show(p):
    q = Loop("", bpm=BPM)
    q.notes = [n for n in p.notes if n.staff != "kick"]
    staves = lambda bar, k: "+".join(sorted({n.staff for n in q.notes if n.name == k and bar * 4 - 4 <= n.onset < bar * 4 + 4}))
    print("clashes over 0.35 s:")
    for bar, a, b in clashes(q):
        print(f"  {int(bar)} {a} ({staves(bar, a)}) {b} ({staves(bar, b)})")
    spans = [(b, name, e) for (b, name, *_), e in zip(p.labels, [x[0] for x in p.labels[1:]] + [BARS * 4])]
    for a, name, b in spans:
        here = [n for n in q.notes if n.onset < b and n.onset + n.dur > a]
        held = sorted({(midi(n.name), n.name) for n in here if n.staff in (*STRINGS, "lh")})
        thump = {n.name for n in p.notes if n.staff == "kick" and a <= n.onset < b}
        tones = {m % 12 for m, _ in held}
        off = [k for k in thump if midi(k) % 12 not in tones]
        loose = [f"{n.name}@{float(n.onset % 4) + 1:g}" for n in here if n.staff in ("rh", "harp") and n.dur >= 1 and n.onset >= a and midi(n.name) % 12 not in tones]
        print(f"  {int(a // 4) + 1:2} {name:9}", " ".join(k for _, k in held), "| kick", *thump, "NOT IN CHORD" if off else "", "| tune outside:" if loose else "", *loose)


def target(k, size):
    out = np.zeros(size)
    for name, (a, b) in FORM.items():
        out[round(a / BARS * size):round(b / BARS * size)] = -BEHIND[k].get(name, 0)
    return lu.wrapped(lambda y: uniform_filter1d(y, 200), out)


def heartbeat(p, bass):
    """The kick: its loudest beat in each section sits KICK_UNDER dB below the low strings there."""
    size, out = len(bass), np.zeros(len(bass))
    for n in p.notes:
        if n.staff == "kick":
            k, one = round(n.at * SR), kick(n.name)
            np.add.at(out, np.arange(k, k + len(one)) % size, n.vel / 60 * one)
    floor, mine = low(bass.mean(axis=1)), low(out)
    points = [((a + b) / 2, 20 * np.log10(np.percentile(floor[i:j], 90) / mine[i:j].max()) - KICK_UNDER)
              for a, b in FORM.values() for i, j in [(int(a / BARS * size), int(b / BARS * size))]]
    where, gain = zip(*points)
    return (out * 10 ** (np.interp(np.arange(size) / size * BARS, where, gain, period=BARS) / 20))[:, None] * [1.0, 1.0]


def perform(p):
    p.played = {}
    small = lambda x: x.astype(np.float32)
    dreaming = {id(n) for h in p.hands.values() for n in h}
    ring = {st: [n for n in p.notes if n.staff == st and id(n) not in dreaming] for st in ("rh", "lh")} | p.hands
    stems = {}
    for k, notes in ring.items():
        x = tt.soft_piano(around(notes, BPM), BPM)
        if k in p.hands:  # 18a's echo
            x = delay(x, 1.5 * 60 / BPM / 4, feedback=0.45, mix=0.22)
        stems[k] = small(closed(x, BPM))
        print("  played", k, flush=True)
    harp = Loop("", bpm=BPM)
    harp.notes = around([n for n in p.notes if n.staff == "harp"], BPM)
    stems["harp"] = small(closed(by_staff(harp.stems())["harp"], BPM))
    stems["halo"] = small(lu.singer(p, "halo"))

    def section(st):
        a, b = moving_strings(around([n for n in p.notes if n.staff == st], BPM), BPM, st, HIGH if st in ("vn", "va") else LOW)
        return st, (small(a), small(b))

    with ThreadPoolExecutor(2) as pool:
        sections = dict(pool.map(section, STRINGS))
    p.played |= {"piano": ["Muse Soft Piano"], "kick": ["a low sine"]} | harp.played | {st: ["Muse Strings", "synth"] for st in STRINGS}
    size = len(lu.presence(stems["rh"])[0])
    out = {k: small(lu.ridden(x, target(k, size))) for k, x in stems.items()}
    for st, (a, b) in sections.items():
        out[st] = small(lu.ridden(a + b, target(st, size)))
    out["kick"] = small(heartbeat(p, out["vc"] + out["cb"]))
    return out


def report(x, dry):
    size = len(x)
    span = lambda y, s: y[round(FORM[s][0] / BARS * size):round(FORM[s][1] / BARS * size)]
    secs = [level(np.take(x, range(i, i + SR), axis=0, mode="wrap")) for i in range(0, size, SR // 2)]
    rises = [secs[(i + 2) % len(secs)] - s for i, s in enumerate(secs)]
    top = int(np.argmax(rises))
    steps = np.abs(np.diff(x, axis=0)).max(axis=1)
    print(f"{size / SR:.2f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB; biggest rise from one second to the next {rises[top]:.1f} dB at {top / 2:.0f} s")
    print(f"join: step {abs(x[0] - x[-1]).max():.5f}, 99th percentile inside {np.percentile(steps, 99):.5f}; last second {level(x[-SR:]):.1f}, first {level(x[:SR]):.1f} dB")
    print("               ", *(f"{s:>5}" for s in FORM))
    print("LUFS           ", *(f"{lufs(span(x, s)):5.1f}" for s in FORM))
    parts = dry | {"strings": sum(dry[s] for s in STRINGS)}
    near = {k: lu.presence(y)[0] for k, y in parts.items()}
    lead = dict(A1="rh", B1="rh", A2="harp", B2="rh", C="harp", A3="harp", both="rh", home="harp")
    mid = lambda k, s: np.percentile(near[k][round(FORM[s][0] / BARS * len(near[k])):round(FORM[s][1] / BARS * len(near[k]))], 80)
    for k in parts:
        print(f"{k:8} v. tune", *(f"{mid(k, s) - mid(lead[s], s):+5.1f}" for s in FORM))
    bass, thump = low((dry["cb"] + dry["vc"]).mean(axis=1)), low(dry["kick"].mean(axis=1))
    print("kick v. low str.", *(f"{20 * np.log10(max(span(thump, s).max(), 1e-9) / np.percentile(span(bass, s), 90)):+5.1f}" for s in FORM))


if __name__ == "__main__":
    p = compose()
    if "notes" in sys.argv:
        show(p)
        sys.exit()
    dry = perform(p)
    alone = from_quiet(hall(dry))
    x = match_lufs(sum(alone.values()), -20)
    if excerpts := [a for a in sys.argv[1:] if a in FORM]:
        for s in excerpts:
            a, b = (round(q / BARS * len(x)) for q in FORM[s])
            write_wav(Path(os.environ["LONG_VISIT_OUT"]) / f"{s}.wav", x[a:b], norm=False)
    else:
        write_wav(RENDERS / OUT / f"{NAME}.wav", x, norm=False)
        k = 10 * SR
        write_wav(RENDERS / OUT / f"{NAME}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
        both = {}
        for k, y in alone.items():
            k = "piano" if k in ("rh", "lh", "five", "three") else k
            both[k] = both.get(k, 0) + y
        save_solos(f"{OUT}/{NAME}", both)
        p.save_score(f"{OUT}/{NAME}")
    report(x, dry)
