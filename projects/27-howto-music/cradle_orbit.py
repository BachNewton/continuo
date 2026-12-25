"""3-cradle and 4-orbit in one piece, three ways. Each is a two-minute loop of 32 bars.

The strings barely move and spell the harmony. Bowed alone they are the past; the synth
playing the same notes is the future; `future` says how far across they are, bar by bar.

    15a-the-long-way-round  One key, G. Cradle turns into orbit and comes home: one journey.
    15b-two-rooms-one-door  Cradle in D flat, orbit in G. The last chord of each is the same four
                            string notes, so the strings hold still while the bass changes rooms.
    15c-the-note-that-stays Cradle in D, where one D belongs to nearly every chord of both. Past
                            and future sound together, low against high, and change places.

    .venv\\Scripts\\python projects\\27-howto-music\\cradle_orbit.py [15a 15b 15c] [notes]

`notes` prints the string chords and checks the writing without playing anything.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.ndimage import uniform_filter1d

from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import _k_weight, lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS, by_staff, plate_shares, save_solos

from phrase import read
from sketches import OUT, Quiet, clashes

BARS = 32
STRINGS = ("vn", "va", "vc", "cb")
LEVEL = dict(vn=-4, va=-4, vc=-3, cb=-7, harp=-8, gtr=-6)  # LU against the piano


def lines(*rows):
    return "\n".join(rows)


def rest(bars):
    return lines(*["r:4"] * bars)


def bars(text):
    """A string part, a bar for each |: `d3` fills it, `-` holds on, `g3 f#3` is half and half."""
    out = []
    for bar in text.replace("\n", " ").split("|"):
        keys = bar.split()
        out.append(" ".join(f"{k}:{F(4, len(keys))}" for k in keys))
    return lines(*out)


def rock(tones, n=12):
    """Cradle's left hand: the chord, low to high, rocking in triplets for `n` of a bar's twelve."""
    k = tones.split()
    order = (0, 1, 2, 3, 4, 3, 2, 3, 4, 3, 2, 1) if len(k) == 5 else (0, 1, 2, 3, 2, 1, 2, 3, 2, 3, 2, 1)
    return " ".join(f"{k[i]}:1/3" for i in order[:n])


def climb(keys, last=2):
    """Orbit's climb: eighths, the last note held."""
    k = keys.split()
    return " ".join([f"{x}:1/2" for x in k[:-1]] + [f"{k[-1]}:{last}"])


A = dict(
    title="The long way round", bpm=64, keys=[(0, 1)],
    chords="""G G+ Em/G Cm/G Em7 Am9 D9sus D7b9   G G+ Em/G G7 Cmaj9 D/C Bm7 Em11
              Cmaj9 D13/C Bm7 Em7 Cmaj7 A7/C# Fmaj7#11 D9sus|D9   G/B Cmaj7 Cm6 G/D Em9 A9 D9sus D7b9""",
    # one crossing out, one crossing home
    future=[(1, 0), (8.5, 0), (18, .95), (23, .95), (31, 0), (33, 0)],
    vn=["""d4|r|r|r|r|r|r|r|      g4|-|-|-|-|a4|-|-|
           b4|-|-|-|-|a4|-|-|     b4|-|a4|g4|f#4|e4|-|eb4""",
        """b3|-|-|c4|b3|-|c4|-|   b3|-|-|-|-|d4|-|-|
           e4|d4|-|-|e4|-|-|-|    d4|e4|eb4|d4|-|c#4|c4|-"""],
    va=["""g3|-|-|-|-|-|-|f#3|    g3|-|-|-|-|a3|-|b3|
           -|a3|-|b3|-|a3|b3|c4|  b3|-|c4|b3|-|g3|-|f#3"""],
    vc=["""d3|d#3|e3|eb3|d3|c3|d3|-|  -|d#3|e3|f3|e3|f#3|-|g3|
           -|f#3|-|g3|-|-|a3|g3 f#3|  g3|-|-|-|-|e3|d3|-"""],
    cb=["""g1|-|-|-|e1|a1|d2|-|   g1|-|-|-|c2|-|b1|e2|
           c2|-|b1|e2|c2|c#2|f2|d2|  b1|c2|-|d2|e2|a1|d2|-"""],
    lh=lines(rock("g1 d2 b2 d3 g3"), rock("g1 d#2 b2 d#3 g3"), rock("g1 e2 b2 e3 g3"), rock("g1 eb2 c3 eb3 g3"),
             rock("e2 b2 d3 g3 b3"), rock("a1 e2 c3 g3 b3"), rock("d2 a2 c3 e3 g3"), rock("d2 a2 c3 f#3 a3"),
             "g1+d2:1 b2:1 d3:1 g3:1", "g1+d#2:1 b2:1 d#3:1 g3:1", "g1+e2:1 b2:1 e3:1 g3:1", "g1+d2:1 b2:1 f3:1 g3:1",
             climb("c2 g2 e3 b3 d4"), climb("c2 a2 f#3 a3 d4"), climb("b1 f#2 d3 a3 d4"), climb("e2 b2 g3 b3 d4"),
             climb("c2 g2 e3 b3 d4"), climb("c2 a2 f#3 a3 d4"), climb("b1 f#2 d3 a3 d4"), climb("e2 b2 g3 b3 e4"),
             climb("c2 g2 e3 b3 e4 g4 d5", 1), climb("c#2 a2 e3 g3 e4 g4 a4", 1), climb("f2 c3 e3 a3 b3"),
             "d2:1/2 a2:1/2 c3:1/2 g3:1/2 f#3:2",
             "b1+g2:4", "c2+g2:4", "c2+g2:4", "d2+b2:4",
             "e2:1 b2:1 g3:1 d3:1", "a1:1/2 e2:1/2 g2:1/2 c#3:1/2 e3:1/2 c#3:1/2 g2:1/2 e2:1/2",
             rock("d2 a2 c3 e3 g3"), rock("d2 a2 c3 f#3 a3")),
    rh=lines("b4:4", "b4:4", "b4:2 g4:2", "c5:4", "b4:3 a4:1", "g4:4", "e4:2 a4:2", "a4:2 c5:1 eb5:1",
             "r:2 d5:1 b4:1", "r:2 d#5:1 b4:1", "r:2 e5:1 b4:1", "r:2 f5:1 d5:1", "e5:2 d5:2", rest(11),
             "r:1 d4+g4:3", "r:1 e4+g4:3", "r:1 eb4+g4:3", "r:1 d4+g4:3", "r:4", "r:4", "r:2 e5:2", "eb5:2 c5:2"),
    harp=lines(rest(15), "r:2 b3:1/3 d4:1/3 g4:1/3 a4:1/3 b4:1/3 d5:1/3",
               "r:3 b4:1/2 g4:1/2", "r:4", "r:3 a4:1/2 f#4:1/2", rest(3), "r:3 e5:1/2 b4:1/2", "r:4",
               "r:2 d5:1/3 b4:1/3 g4:1/3 d5:1", "r:4", "r:2 c5:1/3 g4:1/3 eb4:1/3 c5:1", "r:2 b4:1 g4:1", rest(4)),
)

B = dict(
    title="Two rooms, one door", bpm=66, keys=[(0, -5), (32, 1), (64, -5), (80, 1), (96, -5)],
    chords="""Db Db+ Bbm/Db Gbm/Db Bbm7 Ebm9 Ab9sus Ab7b9|D7b9   Gadd9 Cmaj9 D/C Bm7 Em9 A7/C# Fmaj7#11 D9sus|Ab7b9
              Db Db+ Bbm/Db Gbm/Db|D7   Gmaj9/B Cmaj7 Fmaj7#11 D13sus|Ab7b9
              Dbmaj9 Cmaj9 Bbm9 Am9 Gbmaj9 Fmaj9 Ebm9 Ab7b9""",
    # they trade: eight bars each, four each, then bar by bar until they have met
    future=[(1, 0), (7.5, 0), (10.5, .95), (15.5, .95), (18, 0), (19.5, 0), (21.7, .95), (23.5, .95),
            (25.5, .25), (26.5, .8), (27.5, .25), (28.5, .75), (29.5, .25), (30.5, .65), (32.5, 0), (33, 0)],
    vn=["""r|r|r|r|r|r|r|eb4|       d4|e4|f#4|-|-|a4|-|-|
           ab4|a4|bb4|a4|           b4|-|-|- a4|
           ab4|g4|ab4|g4|ab4|g4|gb4|eb4""",
        """db4|-|-|-|-|-|-|c4|      b3|d4|-|-|-|e4|-|- eb4|
           f4|-|-|gb4|              -|e4|-|- eb4|
           -|d4|db4|c4|db4|c4|db4|c4"""],
    va=["""ab3|a3|bb3|a3|ab3|bb3|-|a3|   -|b3|a3|-|b3|a3|b3|c4|
           db4|-|-|- c4|                 b3|-|c4|-|
           -|b3|bb3|a3|bb3|a3|bb3|a3"""],
    vc=["""f3|-|-|gb3|f3|gb3|-|-|        g3|-|f#3|-|g3|-|a3|g3 f#3|
           f3|-|-|gb3|                   g3|-|a3|g3 f#3|
           f3|e3|f3|e3|f3|e3|f3|gb3"""],
    cb=["""db2|-|-|-|bb1|eb2|ab1|- d2|   g1|c2|-|b1|e2|c#2|f2|d2 ab1|
           db2|-|-|- d2|                 b1|c2|f2|d2 ab1|
           db2|c2|bb1|a1|gb1|f1|eb1|ab1"""],
    lh=lines(rock("db2 ab2 f3 ab3 db4"), rock("db2 a2 f3 a3 db4"), rock("db2 bb2 f3 bb3 db4"), rock("db2 a2 gb3 a3 db4"),
             rock("bb1 f2 db3 ab3 db4"), rock("eb2 bb2 db3 gb3 bb3"), rock("ab1 eb2 gb3 bb3 db4"),
             rock("ab1 eb2 gb3 a3 c4", 6) + " " + rock("d2 a2 f#3 a3 c4", 6),
             climb("g1 d2 b2 d3 a3"), climb("c2 g2 e3 b3 d4"), climb("c2 a2 f#3 a3 d4"), climb("b1 f#2 d3 a3 d4"),
             climb("e2 b2 g3 d4 f#4"), climb("c#2 a2 e3 g3 a3 e4 g4", 1), climb("f2 c3 e3 a3 b3"),
             "d2:1/2 a2:1/2 c3:1/2 g3:1/2 ab1+f#3:2",
             "db2:1 ab2:1 f3:2", "db2:1 a2:1 f3:2", "db2:1 bb2:1 f3:2", "db2:1 a2:1 d2:1 c3:1",
             "b1+g2:4", "c2+g2:4", "f1+c3:4", "d2+a2:2 ab1+eb2:2",
             "db2+ab2:4", "c2+g2:4", "bb1+f2:4", "a1+e2:4",
             "gb1:1 db2:1 bb2:1 f3:1", "f1:1/2 c2:1/2 a2:1/2 c3:1/2 e3:1/2 c3:1/2 a2:1/2 c2:1/2",
             rock("eb2 bb2 db3 f3 bb3"), rock("ab1 eb2 gb3 a3 c4")),
    rh=lines("f4:4", "f4:4", "f4:4", "gb4:4", "f4:3 ab4:1", "gb4:2 bb4:2", "eb4:4", "eb4:4", rest(16),
             "r:1 eb4+ab4:3", "r:1 d4+g4:3", "r:1 db4+ab4:3", "r:1 c4+g4:3", "r:4", "r:4", "gb4:4", "eb4:4"),
    harp=lines(rest(9), "r:3 b4:1/2 g4:1/2", "r:4", "r:3 a4:1/2 f#4:1/2", rest(2), "r:3 e5:1/2 b4:1/2", rest(5),
               "r:1/2 " + climb("d4 f#4 b4 d5"), "r:1/2 " + climb("e4 g4 b4 e5"), "r:1/2 " + climb("c4 e4 a4 b4"),
               "r:1/2 g3:1/2 c4:1/2 e4:1/2 eb4:2",
               "r:4", "r:2 b4:1 d5:1", "r:4", "r:2 g4:1 c5:1", "r:2 bb4:1 db5:1", "r:2 a4:1 c5:1", rest(2)),
)

C = dict(
    title="The note that stays", bpm=62, keys=[(0, 2)],
    chords="""D D+ Bm/D Gm/D Bm7 Em9 A9sus A7b9   D/F# D+/F# Bm/F# D7/F# Gmaj7 Gm6 D/A Bm7
              Cmaj9 D/C Bm7 Em9 Cmaj9 A7/C# Fmaj7 D9sus|D9   G6 Gm6 D/A F#7#5 Bm11 Em9 A9sus A7b9""",
    # the low strings are the past while the high ones are the future; in the middle it's the reverse
    future=dict(high=[(1, .95), (6, .95), (18, .05), (22, .05), (31.5, .95), (33, .95)],
                low=[(1, 0), (6, 0), (18, .95), (22, .95), (31.5, 0), (33, 0)]),
    vn=["""a4|r|r|r|r|r|b4|bb4|      a4|a#4|b4|c5|b4|bb4|a4|-|
           b4|a4|-|b4|-|a4|-|g4 f#4|  g4|-|a4|a#4|b4|-|-|bb4""",
        """f#4|-|-|g4|f#4|-|e4|-|    f#4|-|-|-|-|e4|f#4|-|
           e4|f#4|-|-|e4|-|-|-|       -|-|f#4|e4|-|f#4|e4|-"""],
    va=["""d4|-|-|-|-|-|-|c#4|       d4|-|-|-|-|-|-|-|
           -|-|-|-|-|c#4|d4|-|        -|-|-|-|-|-|-|c#4"""],
    vc=["""a2|a#2|b2|bb2|a2|g2|-|-|  f#2|-|-|-|g2|-|a2|-|
           g2|a2|-|g2|-|-|a2|c3|      b2|bb2|a2|f#2|-|g2|-|-"""],
    cb=["""d2|-|-|-|b1|e2|a1|-|      f#1|-|-|-|g1|-|a1|b1|
           c2|-|b1|e2|c2|c#2|f2|d2|   g1|-|a1|f#1|b1|e2|a1|-"""],
    lh=lines("d2:4", "d2:4", "d2:4", "d2:4", "b1+f#2:4", "e2+b2:4", "a1+e2:4", "a1+e2:4",
             climb("f#1 d2 a2 d3 f#3"), climb("f#1 d2 a#2 d3 f#3"), climb("f#1 d2 b2 d3 f#3"), climb("f#1 d2 c3 d3 f#3"),
             climb("g1 d2 b2 d3 f#3 d3 b2 d2", F(1, 2)), climb("g1 d2 bb2 d3 e3 d3 bb2 d2", F(1, 2)),
             climb("a1 d2 a2 d3 f#3 d3 a2 d2", F(1, 2)), climb("b1 f#2 a2 d3 f#3 a3", F(3, 2)),
             "c2+g2:4", "c2+a2:4", "b1+f#2:4", "e2+b2:4", "c2+g2:4", "c#2+a2:4", "f1+c3:4", "d2+a2:4",
             "g1+d2:4", "g1+d2:4", "a1+d2:4", "f#1+e2:4", "b1+f#2:4", "e2+b2:4", "a1+e2:4", "a1+e2:4"),
    rh=lines(rest(4), "r:1 a4:1 f#5:2", "r:1 b4:1 e5:2", "r:1 b4:1 e5:2", "r:1 bb4:1 c#5:2",
             "d5:4", rest(3), "r:2 b4:1 d5:1", "r:2 bb4:1 e5:1", "f#5:4", "r:4",
             "r:3 b4:1/2 g4:1/2", "r:4", "r:3 a4:1/2 f#4:1/2", rest(3), "r:3 e5:1/2 b4:1/2", "r:4",
             "r:1 b3+d4+g4:3", "r:1 bb3+d4+g4:3", "r:1 a3+d4+f#4:3", "r:1 a#3+d4+e4:3",
             "r:2 a4:2", "r:2 b4:2", "r:4", "r:4"),
    harp=lines(rest(16), "r:1/2 " + climb("g3 e4 b4 d5"), "r:1/2 " + climb("a3 f#4 a4 d5"), "r:1/2 " + climb("f#3 d4 a4 d5"),
               "r:1/2 " + climb("b3 e4 b4 d5"), "r:1/2 " + climb("g3 e4 b4 d5 e5 g5", 1),
               "r:1/2 " + climb("a3 e4 g4 a4 g4 e4", 1), "r:1/2 " + climb("c4 e4 a4 b4"),
               "r:1/2 a3:1/2 c4:1/2 g4:1/2 f#4:2", rest(8)),
    # the Crafter guitar, only its low strings (Kyle: warm there, plucky above A3)
    gtr=lines(rock("f#2 a2 d3 f#3"), rock("f#2 a#2 d3 f#3"), rock("f#2 b2 d3 f#3"), rock("g2 bb2 d3 g3"),
              rock("b2 d3 f#3 a3"), rock("e2 b2 d3 g3"), rock("a2 d3 e3 g3"), rock("a2 c#3 e3 g3"),
              rest(20), "b2:1 d3:1 f#3:1 a3:1", climb("e2 b2 d3 g3 b2 d3 g3 d3", F(1, 2)),
              rock("a2 d3 e3 g3"), rock("a2 c#3 e3 g3")),
)

VERSIONS = {"15a-the-long-way-round": A, "15b-two-rooms-one-door": B, "15c-the-note-that-stays": C}


class Loop(Quiet):
    LEAD = 0.06  # the file starts this long before the first beat
    EARLY = {}

    def when(self, beat):
        return self.LEAD + float(beat) * 60 / self.bpm


def compose(v):
    p = Loop(v["title"], bpm=v["bpm"], key_sharps=v["keys"][0][1])
    p.voices = True
    for at, sharps in v["keys"][1:]:
        p.key(at, sharps)
    changes = []
    chords = v["chords"].split()
    assert len(chords) == BARS, len(chords)
    for bar, names in enumerate(chords):
        for i, name in enumerate(names.split("|")):
            p.chord(bar * 4 + 2 * i, name)
            changes.append(bar * 4 + 2 * i)
    changes.append(BARS * 4)
    p.pedals = [(p.when(a), p.when(b) - 0.05) for a, b in zip(changes, changes[1:])]
    for staff in STRINGS:
        for part in v[staff]:
            assert part.count("|") == BARS - 1, (staff, part.count("|") + 1)
            for at, keys, n, _ in read(bars(part)):
                p.add(at, keys, 62, n, staff=staff, at=p.when(at), secs=float(n) * 60 / p.bpm)
    for staff, vel, art in (("lh", 42, "sus"), ("rh", 45, "sus"), ("harp", 44, "sus"), ("gtr", 42, "crafter")):
        if staff not in v:
            continue
        assert len(v[staff].splitlines()) == BARS, (staff, len(v[staff].splitlines()))
        for at, keys, n, _ in read(v[staff]):
            until = min(c for c in changes if c > at)  # it rings until the chord changes
            p.play(at, keys, vel - (0 if at % 4 == 0 else 4), n, until=max(until, at + n), staff=staff, art=art)
    return p


def curve(points, t, seconds):
    """How far into the future at each time `t` of a loop `seconds` long; eased at each point."""
    where = (t / seconds % 1) * BARS + 1
    xs, ys = np.array(points, float).T
    i = np.clip(np.searchsorted(xs, where, side="right") - 1, 0, len(xs) - 2)
    u = np.clip((where - xs[i]) / (xs[i + 1] - xs[i]), 0, 1)
    return ys[i] + (ys[i + 1] - ys[i]) * u * u * (3 - 2 * u)


def loudness(x, seconds):
    """K-weighted power, smoothed over `seconds`, in dB."""
    p = np.mean(_k_weight(x, SR) ** 2, axis=1)
    return 10 * np.log10(np.maximum(uniform_filter1d(p, int(seconds * SR), mode="nearest"), 1e-10))


BEFORE, AFTER = 12, 8  # beats of the loop played before it and after it, so that it joins itself


def around(notes, bpm):
    """The notes with the end of the loop ahead of them and its beginning after them."""
    size, beat, out = BARS * 4, 60 / bpm, []
    for turn in (-1, 0, 1):
        for n in notes:
            at = n.onset + turn * size
            if -BEFORE <= at < size + AFTER:
                out.append(replace(n, onset=at + BEFORE, at=float(at + BEFORE) * beat))
    return sorted(out, key=lambda n: n.onset)


def closed(x, bpm, power=False):
    """One turn of the loop cut out of `x`, its last 0.4 s faded into what led up to its start."""
    size, start = round(BARS * 240 / bpm * SR), round((BEFORE * 60 / bpm - Loop.LEAD) * SR)
    x = pad_to(x, start + size)
    out, k = x[start:start + size].astype(float), int(0.4 * SR)
    up = np.linspace(0, 1, k)[:, None]
    into, away = (np.sqrt(up), np.sqrt(1 - up)) if power else (up, 1 - up)
    out[-k:] = out[-k:] * away + x[start - k:start] * into
    return out


def moving_strings(notes, bpm, staff, points):
    """One section, crossing from Muse Strings to the synth and back. The synth plays the same
    notes, is kept as loud as the strings moment by moment, and brightens as it takes over."""
    flat = [replace(n, at=None, secs=None) for n in notes]
    real = muse.ride(muse.play(flat, bpm, "4/4", staff), flat, bpm)
    real = real[int(0.08 * SR):]  # a soft bow start, a little ahead of the beat
    size = round((BARS * 4 + BEFORE + AFTER) * 60 / bpm * SR)
    width = 0 if staff == "cb" else 0.6
    dark, bright = (pad_to(hybrid.voice(flat, bpm, b * (0.6 if staff == "cb" else 1), width=width), size)[:size]
                    for b in (0.3, 0.7))
    real = pad_to(real, size)[:size]
    f = curve(points, np.arange(size) / SR - BEFORE * 60 / bpm, BARS * 240 / bpm)[:, None]
    synth = dark * (1 - f) + bright * f
    here = loudness(real, 1.0)
    gain = np.clip(here - loudness(synth, 1.0), -40, 40)
    gain = uniform_filter1d(np.where(here > -60, gain, np.median(gain)), SR // 2, mode="nearest")
    synth = synth * 10 ** (gain[:, None] / 20)
    return closed(real * np.cos(f * np.pi / 2), bpm, True), closed(synth * np.sin(f * np.pi / 2), bpm, True)


def steady(parts):
    """All the strings together held to one loudness, by slow changes of level."""
    total = sum(a + b for a, b in parts.values())
    size = len(total)
    now = loudness(np.concatenate([total] * 3), 3.0)[size:2 * size]
    gain = np.clip(np.median(now) - now, -6, 6)
    gain = uniform_filter1d(np.concatenate([gain] * 3), 2 * SR)[size:2 * size][:, None]
    return {st: (a * 10 ** (gain / 20), b * 10 ** (gain / 20)) for st, (a, b) in parts.items()}


def perform(p, v):
    bpm = p.bpm
    future = v["future"] if isinstance(v["future"], dict) else dict(high=v["future"], low=v["future"])

    def section(st):
        points = future["high" if st in ("vn", "va") else "low"]
        return st, moving_strings(around([n for n in p.notes if n.staff == st], bpm), bpm, st, points)

    with ThreadPoolExecutor(4) as pool:
        sections = dict(pool.map(section, STRINGS))
    struck = Loop(p.title, bpm=bpm, key_sharps=p.key_sharps)
    struck.notes = around([n for n in p.notes if n.staff not in STRINGS], bpm)
    turns = [[t - p.LEAD + (BEFORE + turn * BARS * 4) * 60 / bpm for t in span] for turn in (-1, 0, 1) for span in p.pedals]
    struck.pedals, struck.resonance = [(a, b) for a, b in turns if a >= 0], 1.0
    stems = {k: closed(x, bpm) for k, x in by_staff(struck.stems()).items()}
    piano = lufs(stems["piano"])
    for part in ("harp", "gtr"):
        if part in stems:
            stems[part] = stems[part] * 10 ** ((piano + LEVEL[part] - lufs(stems[part])) / 20)
    sections = {st: tuple(y * 10 ** ((piano + LEVEL[st] - lufs(a + b)) / 20) for y in (a, b))
                for st, (a, b) in sections.items()}
    p.played = struck.played | {st: ["Muse Strings", "synth"] for st in STRINGS}
    return stems, steady(sections)


def hall(stems, verb=0.26):
    """The reverb of the loop's end already sounding when it starts."""
    k = 10 * SR
    long = {name: np.concatenate([x[-k:], x]) for name, x in stems.items()}
    wet = plate_shares(long, decay_s=2.6, predelay_ms=30, hp_hz=200)
    size = len(next(iter(stems.values())))
    return {name: x + verb * wet[name][k:k + size] for name, x in stems.items()}


def from_quiet(solos):
    """The loop turned by up to 0.04 s, to begin where the sound passes zero: no click the first
    time it is played either."""
    x, k = sum(solos.values()), int(0.04 * SR)
    first = int(np.argmin(np.abs(np.roll(x, k, axis=0)[:2 * k]).max(axis=1))) - k
    return {name: np.roll(y, -first, axis=0) for name, y in solos.items()}


def level(x):
    return 10 * np.log10(np.mean(x ** 2) + 1e-12)


def report(name, x, stems, sections, p):
    size, bar = len(x), len(x) / BARS
    by_bar = lambda y: [level(y[int(b * bar):int((b + 1) * bar)]) for b in range(BARS)]
    secs = [level(np.take(x, range(i, i + SR), axis=0, mode="wrap")) for i in range(0, size, SR // 2)]
    rise = max(b - a for a, b in zip(secs, secs[1:] + secs[:1]))
    print(f"{name}: {size / SR:.2f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB, "
          f"1 s levels span {max(secs) - min(secs):.1f} dB, biggest rise {rise:.1f} dB")
    steps = np.abs(np.diff(x, axis=0)).max(axis=1)
    print(f"  join: sample step {abs(x[0] - x[-1]).max():.5f} (99th percentile inside {np.percentile(steps, 99):.5f}); "
          f"last second {level(x[-SR:]):.1f}, across {level(np.concatenate([x[-SR // 2:], x[:SR // 2]])):.1f}, "
          f"first {level(x[:SR]):.1f} dB; first sample {abs(x[0]).max():.4f}")
    for group in (("vn", "va"), ("vc", "cb")):
        real, synth = (by_bar(sum(sections[st][i] for st in group)) for i in (0, 1))
        print("  synth over strings, dB,", "+".join(group), *(f"{b - a:+.0f}" for a, b in zip(real, synth)))
    strings = sum(a + b for a, b in sections.values())
    total = loudness(strings, 3.0)[2 * SR:-2 * SR:SR // 2]
    print(f"  strings altogether: {total.min() - np.median(total):+.1f} to {total.max() - np.median(total):+.1f} dB, "
          f"{lufs(strings) - lufs(stems['piano']):+.1f} LU against the piano")
    m = x.mean(axis=1)
    spec, f = np.abs(np.fft.rfft(m)) ** 2, np.fft.rfftfreq(len(m), 1 / SR)
    print(f"  1-4 kHz {10 * np.log10(spec[(f > 1000) & (f < 4000)].sum() / spec.sum()):.1f} dB; "
          f"each bar:", *(round(k) for k in by_bar(x)))
    print("  played by", p.played)


def show(name, p):
    print(name, "clashes:", clashes(p))
    for beat, label, *_ in p.labels:
        now = sorted((midi(n.name), n.name) for n in p.notes
                     if n.staff in STRINGS and n.onset <= beat < n.onset + n.dur)
        print(f"  {int(beat // 4) + 1:2} {label:10}", " ".join(k for _, k in now))


if __name__ == "__main__":
    wanted = [a for a in sys.argv[1:] if a != "notes"]
    for name, v in VERSIONS.items():
        if wanted and name[:3] not in wanted:
            continue
        p = compose(v)
        if "notes" in sys.argv:
            show(name, p)
            continue
        stems, sections = perform(p, v)
        solos = from_quiet(hall(stems | {st: a + b for st, (a, b) in sections.items()}))
        x = match_lufs(sum(solos.values()), -20)
        write_wav(RENDERS / OUT / f"{name}.wav", x, norm=False)
        k = 10 * SR
        write_wav(RENDERS / OUT / f"{name}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
        save_solos(f"{OUT}/{name}", solos)
        p.save_score(f"{OUT}/{name}")
        report(name, x, stems, sections, p)
