"""15a to 15c again with a tune: a grandmother singing a soft lullaby.

- **One singer in each:** a low clarinet (17a), the piano's right hand on its own (17b), a
  low flute (17c). Everything else makes room.
- **Bowed strings hold, synth strings move.** The strings' notes follow the same curve as their
  sound: still while they are bowed, singing up and down as the synth takes over.
- **The mix is held phrase by phrase:** each part is measured where it plays and kept at its
  distance behind the tune (BEHIND). When the singer breathes, the others come up a little.

The forms, keys and sound of the strings are those of cradle_orbit.py.

    .venv\\Scripts\\python projects\\27-howto-music\\lullaby.py [17a 17b 17c] [notes]
    .venv\\Scripts\\python projects\\27-howto-music\\lullaby.py before [15a 15b 15c]    their old balance
    .venv\\Scripts\\python projects\\27-howto-music\\lullaby.py solos    clarinet and flute, a few bars
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

import cradle_orbit as co
from cradle_orbit import (BARS, BEFORE, STRINGS, Loop, around, bars, climb, closed, from_quiet, hall, level, lines,
                          loudness, moving_strings, rest, rock)
from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS, by_staff, save_solos
from phrase import read
from sketches import OUT, clashes

hybrid.GLIDE_S = 0.09  # moving notes slide into each other a little more than in the held version

# dB behind the tune, measured where each part's notes sound
BEHIND = dict(lh=8, harp=10, gtr=10, vn=14, va=13, vc=13, cb=17)
BREATH = 5  # dB the others come up while the singer rests
SPEAKS = dict(cl=0.0, fl=0.02)  # seconds each sounds late: joined notes are in time, first ones a little behind

A = co.A | dict(
    title="Lullaby, the long way round", singer="cl",
    tune="""
b4:2 a4:2/3 b4:1/3 g4:1
f#4:2 g4:2
b4:2 a4:2/3 b4:1/3 d5:1
d5:1 c5:2 r:1
b4:2 a4:2/3 g4:1/3 e4:1
g4:2 f#4:1 e4:1
g4:1 a4:1 e4:2
eb4:1 d4:2 r:1
b4:2 a4:2/3 b4:1/3 g4:1
f#4:2 g4:1 b4:1
d5:2 b4:1 a4:1
b4:1 e5:2 d5:1
d5:1 b4:2 r:1
r:4
r:4
r:4
e4:3 g4:1
a4:2 b4:2
a4:3 f#4:1
g4:3 r:1
e4:3 g4:1
a4:2 c#5:1 e5:1
e5:2 c5:1 b4:1
a4:1 g4:1 f#4:1 r:1
b4:2 a4:2/3 b4:1/3 g4:1
b4:2 d5:2
eb5:2 d5:1 c5:1
b4:3 r:1
g4:1 a4:1 f#4:2
g4:1 f#4:1 e4:2
a4:1 g4:1 e4:2
eb4:1 d4:2 r:1""",
    vn=["""b3|-|-|c4|b3|-|c4|-|   b3|-|-|d4|e4 d4|a4 f#4 d4 f#4|a4 b4 a4 f#4|g4 e4 d4 b3|
           b3 d4|a3 d4 f#4 d4 a3 b3 d4 b3|d4 f#4|e4 b3|b3 c4 d4 c4 b3 g3 b3 c4|c#4 e4|e4 c4|c4 -|
           b3 d4 e4 d4|e4 d4|eb4 c4|b3|-|c#4|c4|-"""],
    va=["""g3|-|-|-|-|-|-|f#3|    g3|-|-|g3 b3|g3 b3|a3 f#3|f#3 a3 b3 d4|b3 g3|
           g3 b3 d4 b3 g3 a3 b3 d4|f#3 a3|a3 b3|g3 b3 e4 d4 b3 g3 b3 d4|e3 g3|g3 a3|f3 a3 c4 e4 c4 b3 a3 c4|a3 f#3|
           g3 b3|g3 c4 b3 g3|c4 a3|g3|-|-|-|f#3"""],
    vc=["""d3|d#3|e3|eb3|d3|c3|d3|-|  -|d#3|e3|f3|e3 g3|f#3 d3 f#3 a3|f#3 d3|e3 g3 b3 g3|
           e3 g3|a3 f#3|b2 f#3 a3 d4 a3 f#3 d3 f#3|g3 e3|e3 g3|a2 e3 g3 a3 c#4 a3 g3 e3|a3 f3|d3 g3 c4 g3 f#3 a3 c4 a3|
           d3 g3|e3 g3|g3 eb3|d3|-|e3|d3|-"""],
    cb=["""g1|-|-|-|e1|a1|d2|-|   g1|-|-|-|c2|c2 d2|b1 f#1|e2 b1|
           c2 g1|c2 d2|b1 f#1|e2 b1|c2 e2|c#2 a1|f2 c2|d2 a1|  b1 d2|c2 g1|c2|d2|e2|a1|d2|-"""],
    lh=lines(rock("g1 d2 b2 d3 g3"), rock("g1 d#2 b2 d#3 g3"), rock("g1 e2 b2 e3 g3"), rock("g1 eb2 c3 eb3 g3"),
             rock("e2 b2 d3 g3 b3"), rock("a1 e2 c3 g3 b3"), rock("d2 a2 c3 e3 g3"), rock("d2 a2 c3 f#3 a3"),
             "g1+d2:1 b2:1 d3:1 g3:1", "g1+d#2:1 b2:1 d#3:1 g3:1", "g1+e2:1 b2:1 e3:1 g3:1", "g1+d2:1 b2:1 f3:1 g3:1",
             "c2+g2:2 e3:2", climb("c2 a2 f#3 a3 d4"), climb("b1 f#2 d3 a3 d4"), climb("e2 b2 g3 b3 e4"),
             "c2+g2:4", climb("c2 a2 f#3 a3 d4"), "b1+f#2:4", climb("e2 b2 g3 b3 e4"),
             "c2+g2:4", "c#2+a2:4", climb("f2 c3 e3 a3 e3"), "d2+a2:4",
             "b1+g2:4", "c2+g2:4", "c2+g2:4", "d2+b2:4",
             "e2:1 b2:1 g3:1 d3:1", "a1:1/2 e2:1/2 g2:1/2 c#3:1/2 e3:1/2 c#3:1/2 g2:1/2 e2:1/2",
             rock("d2 a2 c3 e3 g3"), rock("d2 a2 c3 f#3 a3")),
    # it answers only when the clarinet breathes
    harp=lines(rest(13), "r:2 a4:1/2 d5:1/2 f#5:1", "r:2 b4:1/2 f#5:1/2 e5:1", "r:2 d5:1 b4:1",
               rest(3), "r:3 b4:1/2 d5:1/2", rest(7), "r:3 d5:1/3 b4:1/3 g4:1/3", rest(4)),
)
A.pop("rh")

B = co.B | dict(
    title="Lullaby, two rooms", singer="rh",
    tune="""
r:1 ab4:1 f4:1 eb4:1
f4:2 eb4:1 f4:1
r:1 bb4:1 db5:1 c5:1
a4:2 gb4:1 r:1
r:1 ab4:1 f4:1 eb4:1
f4:2 gb4:1 bb4:1
bb4:2 ab4:1 gb4:1
eb4:3 r:1
d4:4
r:2 e4:1 g4:1
a4:3 f#4:1
a4:2 d5:2
b4:1 a4:1 f#4:2
r:1 e4:1 a4:1 c#5:1
c5:2 b4:2
a4:2 gb4:1 eb4:1
r:1 ab4:1 f4:1 eb4:1
f4:1 db5:2 c5:1
bb4:2 ab4:1 bb4:1
db5:2 c5:1 a4:1
b4:2 d5:1 b4:1
g4:3 r:1
r:1 a4:1 c5:1 e5:1
d5:1 b4:1 a4:1 gb4:1
ab4:2 f4:1 eb4:1
g4:2 e4:1 d4:1
r:1 f4:1 ab4:1 c5:1
b4:2 g4:1 e4:1
r:1 f4:1 ab4:1 bb4:1
a4:2 g4:1 e4:1
f4:2 gb4:1 f4:1
eb4:2 c4:1 r:1""",
    # held in the D flat bars, moving in the others
    vn=["""db4|-|-|-|-|-|-|c4|      b3 d4|e4 d4 b3 d4|f#4 d4|d4 a3|g3 b3 d4 e4 d4 b3 g3 b3|e4 c#4|e4 c4|c4 eb4|
           db4|-|-|- c4|             b3 d4 g4 d4|e4 b3|a3 c4 e4 f4 e4 c4 b3 c4|e4 eb4|
           c4|b3 d4 e4 d4 b3 g3 b3 d4|db4|e4 c4|db4|c4 e4|db4|c4"""],
    va=["""ab3|a3|bb3|a3|ab3|bb3|-|a3|   a3 b3|b3 g3|a3 f#3|f#3 b3 d4 f#4 d4 b3 a3 b3|b3 g3|g3 a3|a3 c4 e4 c4 b3 a3 f3 a3|a3 c4|
           ab3|a3|bb3|a3|                g3 b3|g3 e3|c4 a3|c4 g3 a3 c4|
           ab3|g3 b3|ab3|a3 c4 e4 c4 b3 a3 g3 a3|bb3|a3 g3|bb3|a3"""],
    vc=["""f3|-|-|gb3|f3|gb3|-|-|        g3|e3 g3|c3 f#3 a3 d4 a3 f#3 d3 f#3|f#3 d3|e3 b2|a2 e3 g3 a3 c#4 a3 g3 e3|f3 a3|g3 f#3|
           f3|-|-|gb3|                   d3 g3|c3 g3 b3 d4 e4 d4 b3 g3|f3 a3|g3 f#3|
           f3|e3 c3|f3|e3 g3|f3|c3 f3 a3 c4 a3 g3 e3 g3|gb3|-"""],
    cb=["""db2|-|-|-|bb1|eb2|ab1|- d2|   g1|c2 g1|c2 d2|b1 f#1|e2 b1|c#2 a1|f2 c2|d2 ab1|
           db2|-|-|- d2|                 b1 d2|c2 g1|f2 c2|d2 ab1|
           db2|c2 g1|bb1|a1 e2|gb1|f1 c2|eb1|ab1"""],
    lh=lines("db2:4", "db2:4", "db2:4", "db2:4", "bb1:4", "eb2:4", "ab1:4", "ab1:2 d2:2",
             "g1+d2:4", "c2+g2:4", "c2+a2:4", "b1+f#2:4", "e2+b2:4", "c#2+a2:4", "f2+c3:4", "d2+a2:2 ab1+eb2:2",
             "db2:1 ab2:1 f3:2", "db2:1 a2:1 f3:2", "db2:1 bb2:1 f3:2", "db2:1 a2:1 d2:1 c3:1",
             "b1+g2:4", "c2+g2:4", "f1+c3:4", "d2+a2:2 ab1+eb2:2",
             "db2+ab2:4", "c2+g2:4", "bb1+f2:4", "a1+e2:4", "gb1+db2:4", "f1+c2:4", "eb2:4", "ab1:4"),
    # cradle's rocking and orbit's climb, on the harp now that the piano sings
    harp=lines(rock("db2 ab2 f3 ab3 db4"), rock("db2 a2 f3 a3 db4"), rock("db2 bb2 f3 bb3 db4"), rock("db2 a2 gb3 a3 db4"),
               rock("bb1 f2 db3 ab3 db4"), rock("eb2 bb2 db3 gb3 bb3"), rock("ab1 eb2 gb3 bb3 db4"),
               rock("ab1 eb2 gb3 a3 c4", 6) + " " + rock("d2 a2 f#3 a3 c4", 6),
               climb("g1 d2 b2 d3 a3"), climb("c2 g2 e3 b3 d4"), "r:4", climb("b1 f#2 d3 a3 d4"),
               "r:4", climb("c#2 a2 e3 g3 a3"), "r:4", "d2:1/2 a2:1/2 c3:1/2 g3:1/2 f#3:2",
               rest(4), climb("b1 g2 d3 g3 b3"), "r:4", climb("f2 c3 e3 a3 c4"), "r:4",
               "db3:1 ab3:1 eb4:2", "r:4", "bb2:1 f3:1 db4:2", "r:4", "gb2:1 db3:1 bb3:2", "f2:1 c3:1 a3:2",
               rock("eb2 bb2 db3 f3 bb3"), rock("ab1 eb2 gb3 a3 c4")),
)
B.pop("rh")

C = co.C | dict(
    title="Lullaby, the note that stays", singer="fl",
    tune="""
a4:2 b4:2/3 a4:1/3 f#4:1
e4:1 f#4:2 r:1
b4:2 c#5:2/3 b4:1/3 a4:1
a4:1 g4:2 r:1
f#4:1 a4:1 d5:2
c#5:1 b4:1 g4:2
b4:2 a4:1 g4:1
bb4:1 g4:1 e4:1 r:1
a4:2 b4:2/3 a4:1/3 f#4:1
e4:1 f#4:1 a#4:2
b4:2 c#5:2/3 b4:1/3 d5:1
e5:1 d5:1 c5:1 r:1
b4:2 a4:1 f#4:1
bb4:2 a4:1 g4:1
f#4:3 r:1
r:4
r:4
r:2 a4:1 f#4:1
e4:1 f#4:1 a4:2
g4:2 f#4:1 r:1
e4:1 g4:1 b4:2
c#5:2 b4:1 a4:1
e5:2 d5:1 c5:1
c5:1 b4:1 a4:1 r:1
b4:2 d5:1 b4:1
bb4:2 d5:1 bb4:1
a4:2 b4:2/3 a4:1/3 f#4:1
a#4:2 d5:1 c#5:1
b4:2 a4:1 f#4:1
g4:2 f#4:1 e4:1
e4:1 g4:1 b4:1 a4:1
g4:2 e4:1 r:1""",
    # the D comes back in every bar while the high strings move, and stays once they are bowed
    vn=["""f#4 d4|d4 f#4 d4 a#3 d4 a#3 d4 f#4|f#4 d4|d4 bb3 g3 bb3 d4 g4 d4 bb3|d4 f#4|g3 b3 d4 e4 d4 b3 g3 b3|d4 e4|c#4 bb3 g3 bb3 c#4 e4 c#4 bb3|
           d4 f#4|d4 f#4 d4 a#3|d4|-|-|-|-|-|   -|-|-|-|-|c#4|d4|-|
           -|-|-|d4 c#4|d4 b3 d4 e4|e4 d4|d4 b3 g3 b3 d4 e4 d4 b3|bb3 c#4"""],
    va=["""d4 a3 f#3 a3 d4 a3 b3 a3|f#3 a#3|d4 b3 f#3 b3 d4 c#4 b3 f#3|g3 bb3|f#3 a3 d4 e4 d4 a3 f#3 a3|g3 f#3|g3 b3 d4 b3 g3 e3 g3 b3|g3 e3|
           d4 a3 f#3 a3|f#3 a#3|d4 b3 f#3 b3|c4 a3|b3|bb3|a3|-|   b3|a3|-|b3|-|a3|-|g3 f#3|
           b3|bb3|a3 f#3|f#3 a#3 e4 a#3|f#3 b3|g3 b3 d4 b3 g3 f#3 g3 b3|g3 e3|e3 g3 c#4 bb3 g3 e3 g3 c#4"""],
    vc=["""a2|a#2|b2|bb2|a2|g2|-|-|  f#2|-|-|f#2 a2|g2 b2 d3 b2|g2 bb2 e3 bb2|a2 d3 f#3 d3|b2 d3 f#3 a3 f#3 d3 b2 d3|
           c3 g3 b3 d4 b3 g3 e3 g3|d3 f#3 a3 d4 a3 f#3 e3 f#3|b2 f#3 a3 d4 c#4 a3 f#3 d3|e3 g3 b3 d4 b3 g3 f#3 g3|
           c3 e3 g3 b3 d4 b3 g3 e3|a2 e3 g3 c#4 a3 g3 e3 g3|f3 a3 c4 e4 c4 a3 f3 a3|c3 g3 c4 g3 f#3 a3 c4 a3|
           b2 d3 g3 d3|bb2 d3 g3 d3|a2 d3|f#2|-|g2|-|-"""],
    cb=["""d2|-|-|-|b1|e2|a1|-|      f#1|-|-|-|g1|g1 d2|a1 d2|b1 f#1|
           c2 g1|c2 d2|b1 f#2|e2 b1|c2 g1|c#2 a1|f1 c2|d2 a1|   g1 d2|g1 d2|a1|f#1|b1|e2|a1|-"""],
    lh=lines("d2:4", "d2:4", "d2:4", "d2:4", "b1+f#2:4", "e2+b2:4", "a1+e2:4", "a1+e2:4",
             climb("f#1 d2 a2 d3 f#3"), climb("f#1 d2 a#2 d3 f#3"), climb("f#1 d2 b2 d3 f#3"), climb("f#1 d2 c3 d3 f#3"),
             climb("g1 d2 b2 d3 f#3"), climb("g1 d2 bb2 d3 e3"), climb("a1 d2 a2 d3 f#3"), "b1+f#2:4",
             "c2+g2:4", "c2+a2:4", "b1+f#2:4", "e2+b2:4", "c2+g2:4", "c#2+a2:4", "f1+c3:4", "d2+a2:4",
             "g1+d2:2 b2+g3:2", "g1+d2:2 bb2+g3:2", "a1+d2:2 a2+f#3:2", "f#1+e2:2 a#2+e3:2",
             "b1+f#2:4", "e2+b2:4", "a1+e2:4", "a1+e2:4"),
    harp=lines(rest(15), "r:1/2 " + climb("d4 f#4 a4 d5"), "r:1/2 " + climb("g3 e4 b4 d5"), "r:4",
               rest(1), "r:3 b4:1/2 d5:1/2", rest(12)),
)
C.pop("rh")

VERSIONS = {"17a-lullaby-the-long-way-round": A, "17b-lullaby-two-rooms": B, "17c-lullaby-the-note-that-stays": C}


def sung(text):
    """The tune with its phrasing: higher notes a little fuller, the last before a breath let go."""
    notes = read(text)
    for i, (at, keys, n, _) in enumerate(notes):
        after = notes[(i + 1) % len(notes)][0]
        vel = 58 + 0.5 * (midi(keys[0]) - 69) + (2 if n >= 2 else 0)
        breath = after != at + n
        yield at, keys, n, round(vel - (6 if breath else 0)), breath


def compose(v):
    p = co.compose(v)
    p.notes = [n if n.staff not in STRINGS or n.dur < 4 else _softer(n) for n in p.notes]
    beat = 60 / p.bpm
    for at, keys, n, vel, breath in sung(v["tune"]):
        until = float(at + n) * beat + p.LEAD - p.when(at) + (0.12 if v["singer"] == "rh" and not breath else 0)
        p.add(at, keys, vel, n, staff=v["singer"], at=p.when(at), secs=until)
    return p


def _softer(n):  # what holds sits a little under what moves
    n.vel = 58
    return n


def singer(p, staff):
    notes = [n for n in p.notes if n.staff == staff]
    if staff == "rh":
        q = Loop(p.title, bpm=p.bpm)
        q.notes = around(notes, p.bpm)
        x, titles = by_staff(q.stems())["piano"], q
        p.played["piano"] = q.played["piano"]
        return closed(x, p.bpm)
    flat = around(notes, p.bpm)
    for n in flat:
        n.at = n.secs = None
    x = muse.ride(muse.play(flat, p.bpm, "4/4", staff), flat, p.bpm)[int(SPEAKS[staff] * SR):]
    p.played[staff] = ["Muse " + muse.BAND[staff][0]]
    return closed(x, p.bpm)


def wrapped(filtered, x):
    n = len(x)
    return filtered(np.concatenate([x] * 3))[n:2 * n]


def presence(x):
    """How loud a part's notes are around each moment, in dB: its loudest 0.4 s within 4 s, so a
    plucked part is heard by its plucks and a sparse one only where it plays."""
    now = loudness(np.concatenate([x[-SR * 5:], x, x[:SR * 5]]), 0.4)[SR * 5:-SR * 5]
    slow = now[::480]
    return wrapped(lambda y: maximum_filter1d(y, 400), slow), slow


def ridden(x, target):
    """`x` with its notes kept at `target` dB (a curve every 480 samples), changing slowly."""
    near, _ = presence(x)
    top = np.percentile(near, 90)
    plays = near > top - 12
    gain = np.where(plays, target - near, np.nan)
    middle = np.median(gain[plays])
    gain = np.interp(np.arange(len(gain)), np.flatnonzero(plays), gain[plays], period=len(gain))
    gain = wrapped(lambda y: uniform_filter1d(y, 300), np.clip(gain, middle - 9, middle + 9))
    return x * 10 ** (np.interp(np.arange(len(x)), np.arange(len(gain)) * 480, gain) / 20)[:, None]


def perform(p, v):
    bpm, beat = p.bpm, 60 / p.bpm
    future = v["future"] if isinstance(v["future"], dict) else dict(high=v["future"], low=v["future"])
    p.played = {}

    def section(st):
        points = future["high" if st in ("vn", "va") else "low"]
        return st, moving_strings(around([n for n in p.notes if n.staff == st], bpm), bpm, st, points)

    with ThreadPoolExecutor(5) as pool:
        tune = pool.submit(singer, p, v["singer"])
        sections = dict(pool.map(section, STRINGS))
        tune = tune.result()
    struck = Loop(p.title, bpm=bpm, key_sharps=p.key_sharps)
    struck.notes = around([n for n in p.notes if n.staff not in (*STRINGS, v["singer"])], bpm)
    turns = [[t - p.LEAD + (BEFORE + turn * BARS * 4) * beat for t in span] for turn in (-1, 0, 1) for span in p.pedals]
    struck.pedals, struck.resonance = [(a, b) for a, b in turns if a >= 0], 0.7
    stems = {("lh" if k == "piano" else k): closed(x, bpm) for k, x in by_staff(struck.stems()).items()}
    p.played |= struck.played | {st: ["Muse Strings", "synth"] for st in STRINGS}

    near, now = presence(tune)
    top = np.median(near)
    singing = wrapped(lambda y: uniform_filter1d(y, 300), (maximum_filter1d(now, 100) > top - 15).astype(float))
    tune = ridden(tune, np.zeros(len(near)))
    stems = {k: ridden(x, -BEHIND[k] + BREATH * (1 - singing)) for k, x in stems.items()}
    split = {}
    for st, (a, b) in sections.items():
        whole = a + b
        gain = np.sqrt((ridden(whole, -BEHIND[st] + BREATH * (1 - singing)) ** 2).sum(axis=1) / np.maximum((whole ** 2).sum(axis=1), 1e-20))
        split[st] = (a * gain[:, None], b * gain[:, None])
    return {v["singer"]: tune} | stems, split


BANDS = {"under 200": (30, 200), "200-800": (200, 800), "800-3000": (800, 3000)}


def balance(parts, front):
    """Each part against `front`, in dB, by four-bar phrase: how loud its notes are where it plays."""
    marks = {}
    whole = {k: x for k, x in parts.items() if k not in STRINGS} | {"strings": sum(parts[s] for s in STRINGS)}
    for k, x in (parts | {"strings": whole["strings"]}).items():
        near, _ = presence(x)
        size = len(near) / 8
        marks[k] = [np.median(near[int(i * size):int((i + 1) * size)]) for i in range(8)]
    # a phrase where `front` is silent is measured against its level elsewhere
    usual = np.median(marks[front])
    zero = [m if m > usual - 12 else usual for m in marks[front]]
    for k, m in marks.items():
        print(f"    {k:7}", *(f"{a - b:+5.0f}" if a > usual - 40 else "    ." for a, b in zip(m, zero)))
    for name, (lo, hi) in BANDS.items():
        print(f"    {name} Hz, by phrase:")
        power = {k: [] for k in whole}
        for k, x in whole.items():
            for part in np.array_split(x.mean(axis=1), 8):
                spec, f = np.abs(np.fft.rfft(part)) ** 2, np.fft.rfftfreq(len(part), 1 / SR)
                power[k].append(10 * np.log10(spec[(f >= lo) & (f < hi)].sum() + 1e-9))
        most = [max(q) for q in zip(*power.values())]
        for k, q in power.items():
            print(f"      {k:7}", *(f"{a - b:4.0f}" if a > b - 40 else "   ." for a, b in zip(q, most)))


def show(name, p, v):
    print(name, "clashes:", clashes(p))
    tune = [n for n in p.notes if n.staff == v["singer"]]
    print("  tune", min(tune, key=lambda n: midi(n.name)).name, "to", max(tune, key=lambda n: midi(n.name)).name)
    for st in STRINGS:
        print("  moves in", st, [sum(n.staff == st and n.onset // 4 == b for n in p.notes) for b in range(BARS)])


def solos():
    """Each new singer for four bars over quiet piano chords."""
    for letter, v in (("a", A), ("c", C)):
        p = compose(v)
        p.notes = [n for n in p.notes if n.onset < 16 and n.staff in ("lh", v["singer"])]
        for n in p.notes:
            n.at = n.at - p.LEAD + 0.1
        flat = [co.replace(n, at=None, secs=None) for n in p.notes if n.staff == v["singer"]]
        x = muse.ride(muse.play(flat, p.bpm, "4/4", v["singer"]), flat, p.bpm)
        x = np.pad(x, ((int((0.1 - SPEAKS[v["singer"]]) * SR), 0), (0, 0)))
        q = Loop(p.title, bpm=p.bpm)
        q.notes = [n for n in p.notes if n.staff == "lh"]
        y = by_staff(q.stems())["piano"]
        n = int(17.5 * SR)
        parts = {"tune": pad_to(x, n)[:n], "piano": pad_to(y, n)[:n]}
        parts["piano"] = parts["piano"] * 10 ** ((lufs(parts["tune"]) - 9 - lufs(parts["piano"])) / 20)
        wet = co.plate_shares(parts, decay_s=2.6, predelay_ms=30, hp_hz=200)
        out = sum(x + 0.26 * wet[k][:n] for k, x in parts.items())
        out[-SR:] *= np.linspace(1, 0, SR)[:, None] ** 2
        name = f"17{letter}-singer-solo"
        write_wav(RENDERS / OUT / f"{name}.wav", match_lufs(out, -20), norm=False)
        print(name, f"{n / SR:.1f} s, piano 9 LU under the {muse.BAND[v['singer']][0]}")


if __name__ == "__main__":
    args = sys.argv[1:]
    wanted = [a for a in args if a[0] == "1"]
    if "solos" in args:
        solos()
    for name, v in (co.VERSIONS if "before" in args else {} if "solos" in args else VERSIONS).items():
        if wanted and name[:3] not in wanted:
            continue
        if "before" in args:
            stems, sections = co.perform(co.compose(v), v)
            print(name, "against the piano")
            balance(stems | {st: a + b for st, (a, b) in sections.items()}, "piano")
            continue
        p = compose(v)
        show(name, p, v)
        if "notes" in args:
            continue
        stems, sections = perform(p, v)
        dry = stems | {st: a + b for st, (a, b) in sections.items()}
        alone = from_quiet(hall(dry))
        x = match_lufs(sum(alone.values()), -20)
        write_wav(RENDERS / OUT / f"{name}.wav", x, norm=False)
        k = 10 * SR
        write_wav(RENDERS / OUT / f"{name}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
        both = {("piano" if k in ("lh", "rh") else k): 0 for k in alone}
        for k, y in alone.items():
            k = "piano" if k in ("lh", "rh") else k
            both[k] = both[k] + y
        save_solos(f"{OUT}/{name}", both)
        p.save_score(f"{OUT}/{name}")
        co.report(name, x, stems | {"piano": stems["lh"]}, sections, p)
        print("  against the tune, by phrase of four bars")
        balance(dry, v["singer"])
