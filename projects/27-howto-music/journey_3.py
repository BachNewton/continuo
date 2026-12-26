r"""The whole piece, draft 3: Kyle's notes on draft 2 (README, "Kyle's notes on draft 2") and his picks from the clips.

"Overall, my feedback for draft 2 is that the transitions are too abrupt": every join hands over. What leaves rings on or thins out,
what comes has started a bar or two before, and fades are even in dB.

    .venv\Scripts\python projects\27-howto-music\journey_3.py [plan | score | record NAMES]

`record` plays only those layers and keeps them, so several can be played side by side.
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
import soundfile as sf

import choices as ch  # these read the earlier drafts' plans, so before it is changed below
import journey_2 as before
import opening_guitar as og
import cello_heart
import climb_join
import dream_horn
import guitar_eq
import audition as au
import climb
import cradle_orbit as co
import dream_first as d
import dry_dream as dry
import full_15a as f
import journey as j
import low_guitar
import pulse
import real_kick
import taking_turns as tt
import viola_dream as vd
import warble
from continuo import SR, hybrid, muse, muse_guitar
from continuo.audio_io import write_wav
from continuo.mix import eq_stereo, lufs, match_lufs, plate_shares
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, by_staff, save_solos
from continuo.space import delay, room
from cradle_orbit import STRINGS, Loop
from phrase import read
from tremolo_pizz import BEAT
from way_home import spoken

SHOWN = "Short scores for Kyle/00 - The journey, draft 3"
OTHER = -9  # a stretch with no bars of anyone's: what plays there is written below
j.FORM = [("Before", "", OTHER, OTHER + 1, "before"), ("The past", "his", 1, 8, ""), ("Opening up", "his", 9, 16, ""), ("The future", "his", 17, 24, ""),
          ("The rhythm alone", "his", 25, 26, "bare"), ("The dream gathers", "his", 25, 26, "one"), ("", "his", 27, 34, "one"),
          ("The dream on guitar", "his", 27, 34, "two"), ("", "his", 35, 36, "leave"),
          ("21c's passage", "21c", 9, 14, "21c"), ("The first tune, far from home", "21c", 15, 20, ""), ("", "his", 8, 8, ""),
          ("The climb again", "his", 9, 16, "climb"), ("Rest", "", OTHER, OTHER, "rest"),
          ("The dream dry: piano", "his", 27, 30, "dry piano"), ("cellos and marimba", "his", 31, 34, "dry plucks"),
          ("The future, again", "his", 17, 24, "again"), ("The dream dry: sequencer", "his", 27, 34, "dry sequencer"),
          ("The sequencer finds its end", "", OTHER, OTHER + 1, "end"),
          ("The first tune, remembered", "21c", 15, 22, "memory"),  # "touchingly beautiful ... I don't think that ever comes back": now at home, in G
          ("The dream, everything", "his", 27, 34, "all"), ("", "his", 35, 38, "leave"),
          ("Coming home", "his", 39, 46, ""), ("Ending", "his", 47, 48, "")]
SPANS, BARS = j.plan()
at_name = {name: bar + 1 for name, *_, bar in SPANS if name}
PAST, OPEN, FUTURE, BARE, ONE, TWO, PASSAGE, FAR, CLIMB, REST, DRY, PLUCKS, AGAIN, SEQ, MEET, MEMORY, ALL, HOME, END = (
    at_name[k] for k in ("The past", "Opening up", "The future", "The rhythm alone", "The dream gathers", "The dream on guitar", "21c's passage", "The first tune, far from home",
                         "The climb again", "Rest", "The dream dry: piano", "cellos and marimba", "The future, again", "The dream dry: sequencer", "The sequencer finds its end", "The first tune, remembered", "The dream, everything", "Coming home", "Ending"))
SUNG = ONE + 2  # his 27, where the tune starts
# how much of the strings is synth, moved evenly in dB: "it says the synth strings creep in from here, but still the change is abrupt"
SYNTH = [(OPEN - 3, .0001), (FUTURE + 4, .9), (BARE, .95), (SUNG, .5), (PASSAGE - 1, .5), (PASSAGE + 5, .3), (CLIMB, .1), (REST, .0001),
         (HOME - 2, .0001), (HOME - 1, .0001)]
# loudness of draft 1's parts where he liked them, LUFS in its mix; the kick is his and everything stands against it
ch.DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 1.parts"
DRAFT = ch.Cut(1, 8)
PIANO, KICK = (DRAFT.level(DRAFT.stems[k], 1, 8) for k in ("Piano", "Heartbeat"))


class Whole(ch.Cut):
    def __init__(self):
        self.a, self.b, self.size, self.stems = 1, BARS, round((BARS * ch.BAR + 7) * SR), {}


c = Whole()
beat0 = lambda m: (m - 1) * 4
model = ch.PARTS["va"][0]


def note(m, beat, name, dur, vel=62, staff="", rings=None):
    return c.on(replace(model, name=name, dur=F(dur), hold=F(dur), vel=vel, staff=staff, art="sus", secs=float(rings or dur) * BEAT), beat0(m) + F(beat))


def line(text, m, staff=""):
    return [note(m, at, k, n, staff=staff) for at, ks, n, _ in read(text.replace("|", "\n")) for k in ks]


def octave(notes, by):
    return [replace(n, name=n.name[:-1] + str(int(n.name[-1]) + by)) for n in notes]


def gesture(m, top, mid, low, beat=2, vel=44, last=1):
    """Coming home's: three triplets falling, then back up to the first."""
    return [note(m, beat + F(i, 3), k, F(1, 3), vel - i, rings=2 - i / 3) for i, k in enumerate((top, mid, low))] + [note(m, beat + 1, top, last, vel, rings=last + 1)]


def third_up(notes):
    names = "c c# d eb e f f# g g# a bb b".split()
    return [replace(n, name=names[(midi(n.name) + 4) % 12] + str((midi(n.name) + 4) // 12 - 1)) for n in notes]


def compose():
    """{layer: notes}, and the kicks."""
    parts, tunes, hits, his = j.gathered()
    during = lambda ns, a, b: [n for n in ns if beat0(a) <= n.onset < beat0(b)]
    without = lambda ns, a, b: [n for n in ns if not beat0(a) <= n.onset < beat0(b)]
    L = {k: list(parts[k]) for k in ("rh", "lh", "answer", "fives", "threes", *STRINGS)}
    for k in ("rh", "lh", "answer", "fives", "threes", *STRINGS):
        L[k] = without(L[k], MEMORY, ALL) + third_up(during(L[k], MEMORY, ALL))
    for k in ("lh", "fives", "threes"):  # the guitar's dream has no piano
        L[k] = without(L[k], TWO, PASSAGE)
    for k in ("fives", "threes"):  # "I just don't think we need to keep hearing that same arpeggio at this point"
        L[k] = without(L[k], ALL, HOME)
    # the future comes back on other instruments: his tune on the horn, both piano hands on the guitar, and bowed strings only
    harp = parts["harp"]
    L["horn again"] = octave([replace(n, secs=None, vel=54, art="sus") for n in during(harp, AGAIN, SEQ)], -1)
    harp = without(harp, AGAIN, SEQ)
    up = lambda n: n if midi(n.name) >= 40 else octave([n], 1)[0]
    L["guitar again"] = [replace(up(n), secs=min(n.secs, 2.4)) for k in ("rh", "lh") for n in during(L[k], AGAIN, SEQ)]
    L["rh"], L["lh"] = without(L["rh"], AGAIN, SEQ), without(L["lh"], AGAIN, SEQ)
    # before: the strings from nothing, his triplets, the first hint
    for st in STRINGS:
        L[st] = [replace(n, onset=F(0), dur=n.dur + 8) if n.onset == 8 else n for n in L[st]]
        held = [n for n in L[st] if n.onset + n.dur == beat0(REST)]
        L[st] = [replace(n, dur=n.dur + 4) if n in held else n for n in L[st]]
    L["lh"] = [c.on(n, n.onset - 4) for n in during(L["lh"], PAST, PAST + 1)] + L["lh"]
    L["rh"] = gesture(2, "d5", "b4", "g4", vel=42) + L["rh"]
    L["lh"] += [note(REST, 0, k, 4, 46) for k in ("e2", "b2")]
    L["rh"] += [note(REST, 0, k, 4, 42) for k in ("g3", "d4")]
    # his triplets start two bars sooner, grow, and go on under the climb until its eighths take over: nothing is dropped
    rows = {CLIMB - 3: "bb1 g2 bb2 eb3 g3 eb3 bb2 eb3 g3 eb3 bb2 g2", CLIMB - 2: "a1 g2 c3 eb3 g3 eb3 c3 eb3 g3 eb3 c3 g2", CLIMB - 1: "d2 a2 c3 f#3 a3 f#3 f#3 a3 c4 eb4 f#4 a4"}
    for m, row in rows.items():
        L["lh"] = without(L["lh"], m, m + 1) + [note(m, F(i, 3), k, F(1, 3), 40 + 4 * (m - CLIMB + 3) + i // 2 + (4 if i == 0 else 0), rings=4 - i / 3) for i, k in enumerate(row.split())]
    L["lh"] = without(L["lh"], CLIMB, CLIMB + 4) + [note(CLIMB + b, F(i, 3), k, F(1, 3), round(52 + 5 * (b + i / 12) / 4) + (4 if i == 0 else 0), rings=4 if i == 0 else 1)
                                                    for b, row in enumerate(climb_join.ROWS.values()) for i, k in enumerate(row.split())]
    # his triplets thin out into the next section's quarters
    L["lh"] += [note(m, F(q, 3), k, F(1, 3), v, rings=1.5) for m, q, k, v in ((OPEN, 1, "d3", 42), (OPEN, 2, "g3", 42), (OPEN, 4, "d3", 41), (OPEN, 5, "g3", 41), (OPEN, 8, "b3", 40), (OPEN + 1, 2, "g3", 39), (OPEN + 1, 8, "b3", 38))]
    # harp: his tune to bar 20; the climb's roll an octave up, its run leading into it; the last note whole
    lead = during(harp, FUTURE + 4, FUTURE + 7)
    L["harp"] = [c.on(n, n.onset) for n in without(harp, FUTURE + 4, FUTURE + 7)]
    # the run up into the future belongs before the future, not before the rest
    L["harp"] = sorted([c.on(n, n.onset + (AGAIN - REST) * 4) if REST - 1 <= n.onset / 4 + 1 < REST else n for n in L["harp"]], key=lambda n: n.onset)
    last = max(L["harp"], key=lambda n: n.onset)
    L["harp"][L["harp"].index(last)] = replace(last, dur=F(4), secs=9.0)
    L["roll"] = [note(CLIMB + 3, at, k, n, 40 + int((at - 2) * 8), rings=2) for at, ks, n, _ in read(climb.UP) for k in ks]
    for b, row in enumerate(climb.ROLL):
        ks = octave([note(1, 0, k, 1) for k in row.split()], 1)
        L["roll"] += [note(CLIMB + 4 + b, F(i, 2), ks[(i + 3) % 8].name, F(1, 2), 46 if i in (0, 1) else 42, rings=2 if b < 3 else 4) for i in range(8)]
    # the warm synth: his bars 20 to 23 of the harp's tune, and the climb
    L["takes over"] = octave([replace(n, secs=None, vel=56) for n in during(harp, FUTURE + 2, FUTURE + 4) + lead], -1)
    L["lead"] = line(climb.HIGH, CLIMB + 4)
    L["lead"][-1] = replace(L["lead"][-1], dur=F(8))
    L["va"] = L["va"] + line("d#4:4 | e4:4 | f4:4 | e4:4", CLIMB + 1, "va")
    # the guitar's dream, five against three on the synth alone
    L["synth5"], L["synth3"] = (during(parts[k], TWO, PASSAGE) for k in ("fives", "threes"))
    vd.HOLD = ch.HOLDS
    ends = during(au.down(parts["viola"]), PASSAGE - 2, PASSAGE)
    tune = [(n, bar) for n, bar in tunes if beat0(TWO) <= n.onset < beat0(PASSAGE - 2)] + [(n, 35 + int(n.onset // 4) + 1 - (PASSAGE - 2)) for n in ends]
    strings = vd.fingered(tune)
    first = beat0(TWO) + 1
    land = [[note(PASSAGE, 0, k, 4)] for k in ch.LANDING.split()]
    L["guitar"] = {"opening": ([[n for n in s if n.onset < first] for s in strings], .05), "tune": ([[n for n in s if n.onset >= first] for s in strings], .02),
                   "land": ([*land[:3], [], land[3]], .05),
                   }
    L["guitar tune"] = [n for n, _ in tune]
    # his left hand as one chord a bar, until it is only heard now and then
    chords = og.CHORDS | {OPEN: og.LAND, OPEN + 2: "g2 b2 e3 g3", OPEN + 4: "g2 c3 e3 b3", OPEN + 6: "f#2 b2 d3 a3"}
    size = {OPEN: .85, OPEN + 2: .6, OPEN + 4: .45, OPEN + 6: .3}
    L["low"] = [(m, i * og.ROLL / BEAT, k, 4 if m < OPEN else 7, size.get(m, 1) * (1 if i == 0 else .8)) for m, grip in chords.items() for i, k in enumerate(grip.split())]
    # "maybe bring it in with some chords building up in dynamics up to the level of where it starts"
    L["strums"] = [(m, at + i * .012 / BEAT, k, rings, g) for m, at, rings, g in ((TWO - 2, 0, 4, .3), (TWO - 1, 0, 2, .5), (TWO - 1, 2, 2, .75)) for i, k in enumerate("a2 e3 g3 c4".split())]
    L["strums"] += [(TWO - 1, 3, "e3", 1, .8), (TWO - 1, 3.5, "g3", .5, .9)]
    # who sings the dream
    sung = au.down(parts["viola"])
    L["horn"] = ch.phrased(during(sung, SUNG, TWO))
    big = [n for n in during(sung, ALL, ALL + 8) if n.dur != F(1, 4)]
    # its last fall, three Ds, is the horn's: a solo viola "can't really handle that"
    down = [replace(n, vel=v) for m, at, k, dur, v in ((ALL + 8, 0, "e4", 8, 54), (ALL + 10, 0, "d5", 2, 56), (ALL + 10, 2, "d4", 2, 54), (ALL + 11, 0, "d3", 4, 54)) for n in [note(m, at, k, dur)]]
    L["horn big"] = ch.phrased(big) + [replace(n, secs=None) for n in down]
    L["viola"] = ch.phrased(during(sung, SUNG, TWO))
    # the violins and violas come in for its second half, half bowed and half synth, inner voices moving; the violas stay off their low strings
    for i, (st, bars) in enumerate((("vn", dream_horn.TOP), ("vn", dream_horn.SECOND), ("va", dream_horn.HOLD), ("va", {111: "b3", 112: "d4 b3", 113: "c4", 114: "b3 c4"}))):
        spots = [m for m in sorted(bars) if m >= dream_horn.A + 4]
        L[f"section{i}"] = [replace(note(m - dream_horn.A + ALL, j * F(4 * (after - m), len(bars[m].split())), k, F(4 * (after - m), len(bars[m].split())), 54, st), secs=None)
                            for m, after in zip(spots, [*spots[1:], dream_horn.A + 8]) for j, k in enumerate(bars[m].split())]
    # the guitar drives: chords on the kick's main hits, two strings on the ones that follow
    drive = [(F(q), dub) for q, _, dub in hits if beat0(ALL) <= q < beat0(ALL + 8)]
    # where his rhythm starts after the beat, "I don't like how it sounds": there it has two plain chords, and the heartbeat has the rhythm
    late = [m for m in range(ALL, ALL + 8) if beat0(m) not in {q for q, _ in drive}]
    drive = sorted([(q, dub) for q, dub in drive if int(q // 4) + 1 not in late] + [(F(beat0(m) + at), False) for m in late for at in (0, 2)])
    print("the guitar has plain chords in", late)
    L["drive"] = []
    for i, (q, dub) in enumerate(drive):
        m, at = int(q // 4) + 1, float(q % 4)
        shape = SHAPES[max(b for b in SHAPES if b <= 27 + m - ALL)].split()
        until = float(min(drive[i + 1][0] - q, F(2 if m in late else 1))) if i + 1 < len(drive) else 1
        if dub:  # the hand coming back up catches the top strings
            L["drive"] += [(m, at + s * .004 / BEAT, k, until, .72 - .06 * s) for s, k in enumerate(shape[:-4:-1])]
        else:  # a quick stroke, so that the top string, which is what is heard as the beat, is not late; the two low ones ring until the next
            down = min(float(next((p for p, d in drive[i + 1:] if not d), q + 1) - q), 2)
            L["drive"] += [(m, at + s * .005 / BEAT, k, down if s < 2 else until, 1 - .07 * s) for s, k in enumerate(shape)]
    L["drive"] += [(ALL + 8, i * .012 / BEAT, k, 7, .75 - .05 * i) for i, k in enumerate(SHAPES[35].split())]
    # the dry dream
    L["dry"] = {k: parts[k] for k in ("piano5", "piano3", "plucks5", "plucks3", "sequencer5", "sequencer3")}
    L["dry bass"] = during(parts["drybass"], DRY, PLUCKS)
    lows = {int(n.onset // 4) + 1: n for n in parts["drybass"]}
    # the heartbeat is not there before 9, in the rest, or in the memory until its last two bars; it slows down as the sequencer ends
    CLOCK[:] = [h for h in hits if beat0(PAST) <= h[0] < beat0(OPEN)]
    silent = lambda q: q < beat0(9) or beat0(CLIMB) <= q < beat0(CLIMB + 1) or beat0(REST) <= q < beat0(DRY) or beat0(MEET) <= q < beat0(MEMORY + 6)
    hits = [(q, force, dub) for q, force, dub in hits if not silent(q)]
    hits += [(F(beat0(CLIMB)) + F(at), force, dub) for at, force, dub in ((0, 1, False), (.5, .8, True), (2, 1, False), (2.5, .8, True))]
    hits += [(F(beat0(MEET)) + F(at), force, dub) for at, force, dub in ((0, 1, False), (.5, .8, True), (2, .9, False), (2.5, .7, True), (4, .8, False), (4.5, .6, True))]
    hits.sort()
    L["on the kick"] = [c.on(lows[int(q // 4) + 1], q, vel=44 if dub else 52) for q, _, dub in hits if beat0(PLUCKS) <= q < beat0(AGAIN)]
    L["pizz"] = []
    for q, _, dub in hits:
        if beat0(DRY) <= q < beat0(PLUCKS):
            n = c.on(next(n for n in L["dry bass"] if n.onset // 4 == q // 4), q, vel=44 if dub else 52)
            while midi(n.name) < 36:
                n = octave([n], 1)[0]
            L["pizz"].append(n)
    # the sequencer goes round in fives and in threes. The pulse has its chords on the heartbeat, then also the notes where the two
    # meet, which the ear had been hearing; and at the end the rest falls away until they are all that is left
    L["pulse"] = [note(int(q // 4) + 1, q % 4, k, F(1, 4), round(50 * (.8 if dub else 1) * (.7 if i else 1))) for q, _, dub in hits if beat0(SEQ) <= q < beat0(MEET)
                  for i, k in enumerate(pulse.NOTES[max(b for b in pulse.NOTES if b <= 27 + int(q // 4) + 1 - SEQ)].split())]
    low, high = (sorted(L["dry"]["sequencer" + k], key=lambda n: n.onset) for k in "53")
    met = []
    for g, m in ((2, SEQ + 4), (3, SEQ + 6), (0, MEET)):
        five, three = low[g * 32:g * 32 + 5], high[g * 32:g * 32 + 3]
        up = lambda n: octave([n], 1)[0].name
        spots = {0: up(five[0]), 5: three[2].name, 8: up(five[3]), 15: up(five[0]), 20: three[2].name, 23: up(five[3]), 30: up(five[0])}
        met += [note(m, F(i, 4), k, F(nxt - i, 4), 50) for (i, k), nxt in zip(spots.items(), [*list(spots)[1:], 32])]
    L["met"] = met + [note(MEMORY, 0, k, 4, 50) for k in ("g3", "d5")]
    for ns, stays in ((low, {0, 3, 5, 8, 10, 13, 15, 20, 23, 30}), (high, {0, 2, 3, 5, 6, 8, 9, 12, 15, 20, 23})):
        ns += [c.on(ns[i], beat0(MEET) + F(i, 4)) for i in sorted(stays)]
    L["dry"]["sequencer5"], L["dry"]["sequencer3"] = low, high
    # strings: at 11 they change one after another; and at a join they are already there, or stay
    for st, late in (("va", 1), ("vn", 2)):
        first = [n for n in L[st] if n.onset == beat0(OPEN)]
        L[st] = [replace(n, dur=n.dur + late) if n.onset + n.dur == beat0(OPEN) else replace(n, onset=n.onset + late, dur=n.dur - late) if n in first else n for n in L[st]]
    for st in STRINGS:
        if st != "cb":
            L[st] = [replace(n, onset=n.onset - 4, dur=n.dur + 4) if n.onset == beat0(AGAIN) else n for n in L[st]]
        L[st] = [replace(n, onset=n.onset - 4, dur=n.dur + 4) if n.onset == beat0(MEMORY) else n for n in L[st]]
        if st in ("vn", "va"):
            L[st] = [replace(n, dur=n.dur + 6) if n.onset + n.dur == beat0(SEQ) else n for n in L[st]]
    return {k: sorted(v, key=lambda n: n.onset) if v and isinstance(v, list) and not isinstance(v[0], (list, tuple)) else v for k, v in L.items()}, hits


# chords as a hand holds them on a guitar, open strings and all: "it's the voicing of the notes. It doesn't sound natural for guitar"
SHAPES = {27: "g2 d3 g3 b3 f#4", 29: "f#2 d3 a3 d4 e4", 31: "e2 b2 e3 g3 d4 e4", 33: "a2 e3 g3 c4 e4", 35: "a2 d3 a3 c4 g4"}  # 3x0002, 2x0230, 022030, x02010, x00213
CLOCK = []  # the heartbeat of the first bars, which nobody hears now: every level was set against it
L, HITS = compose()


# ------------------------------------------------------------------ playing
def flat(ns):
    return [replace(n, at=None, secs=None) for n in ns]


def from0(x):
    return c.fit(np.pad(x, ((round(Loop.LEAD * SR), 0), (0, 0))))


def on_dry_beat(x, ns):
    dry.SIZE = c.size
    return dry.on_the_beat(c.fit(x), ns)[0]


def strummed(strings, roll):
    x = ch.strum(c, strings, roll)
    return np.concatenate(x, axis=1)  # low strings, then the rest


def dry_hand(side, k):
    n = 5 if side == "5" else 3
    ns = [replace(m, vel=54 if i % n == 0 else 44) for i, m in enumerate(sorted(L["dry"][k + side], key=lambda m: m.onset))]
    dry.SIZE = c.size
    if k == "piano":
        x = f.keys(dry.short(ns, .09), 64, "Piano")
    elif k == "plucks":
        x = dry.plucks(ns) if side == "5" else dry.marimba(ns)
    else:
        x = dry.sequencer(dry.short(ns, .16), 1500 if side == "5" else 2600)
    return on_dry_beat(x, ns)


def harp(ns):
    p = Loop("", bpm=64)
    p.notes = [replace(n, staff="harp") for n in ns]
    return by_staff(p.stems())["harp"]


def plucked(k):
    """Every note on its own beat, by where its own recording speaks."""
    og.A = 1
    return og.guitar(c, L[k])


def his_right(ns):
    x = og.tune(ns)
    mid = x.mean(axis=1, keepdims=True)
    return mid + .4 * (x - mid)  # its two sides brought closer, which is where the A swirled


in_memory = lambda n: beat0(MEMORY) <= n.onset < beat0(ALL)
PLAYERS = {
    "rh": lambda: his_right([n for n in L["rh"] if not in_memory(n)]), "rh memory": lambda: tt.soft_piano([n for n in L["rh"] if in_memory(n)], 64), "lh": lambda: tt.soft_piano(L["lh"], 64), "answer": lambda: tt.soft_piano(L["answer"], 64),
    "fives": lambda: delay(tt.soft_piano(L["fives"], 64), 1.5 * BEAT / 4, feedback=.45, mix=.22), "threes": lambda: delay(tt.soft_piano(L["threes"], 64), 1.5 * BEAT / 4, feedback=.45, mix=.22),
    "harp": lambda: harp(L["harp"]), "roll": lambda: harp(L["roll"]),
    "takes over": lambda: from0(hybrid.voice(flat(L["takes over"]), 64, .3, width=.3)), "lead": lambda: from0(hybrid.voice(flat(L["lead"]), 64, .35, width=.3)),
    "synth5": lambda: from0(hybrid.voice(flat(L["synth5"]), 64, .22, width=.3)), "synth3": lambda: from0(hybrid.voice(flat(L["synth3"]), 64, .5, width=.3)),
    **{k: (lambda k=k: plucked(k)) for k in ("low", "strums", "drive")},
    "opening": lambda: strummed(*L["guitar"]["opening"]), "tune": lambda: strummed(*L["guitar"]["tune"]), "land": lambda: strummed(*L["guitar"]["land"]),
    "horn": lambda: ch.bowed(c, L["horn"], "horn"), "viola": lambda: ch.bowed(c, L["viola"], "solo"), "horn big": lambda: ch.bowed(c, L["horn big"], "horn"),
    "horn again": lambda: ch.bowed(c, L["horn again"], "horn"),
    "guitar again": lambda: on_dry_beat(muse_guitar.play([replace(n, at=None) for n in L["guitar again"]], 64, sound="Acoustic Nylon"), L["guitar again"]),
    **{f"dry {k}{side}": (lambda k=k, side=side: dry_hand(side, k)) for k in ("piano", "plucks", "sequencer") for side in "53"},
    "dry bass": lambda: on_dry_beat(f.keys(dry.short(L["dry bass"], .5), 64, "Piano"), L["dry bass"]),
    "kick low": lambda: on_dry_beat(f.keys(dry.short(L["on the kick"], .2), 64, "Piano"), L["on the kick"]),
    "kick high": lambda: on_dry_beat(f.keys(dry.short(octave(L["on the kick"], 1), .2), 64, "Piano"), L["on the kick"]),
    "pizz": lambda: on_dry_beat(dry.plucks(L["pizz"]), L["pizz"]),
    **{f"section{i}-bow": (lambda i=i: ch.bowed(c, L[f"section{i}"], "vn" if i < 2 else "va")) for i in range(4)},
    **{f"section{i}-synth": (lambda i=i: on_dry_beat(hybrid.voice(flat(L[f"section{i}"]), 64, .5, width=.6), L[f"section{i}"])) for i in range(4)},
    **{st + "-bow": (lambda st=st: spoken(muse.ride(muse.play(flat(L[st]), 64, "4/4", st), flat(L[st]), 64), L[st], st)) for st in STRINGS},
    **{st + "-synth": (lambda st=st: from0(hybrid.voice(flat(L[st]), 64, .5, width=0 if st == "cb" else .6))) for st in STRINGS},
}


def notes_of(name):
    name = name.split("-")[0]
    if name in ("kick low", "kick high"):
        return L["on the kick"]
    if name in L["guitar"]:
        return [n for s in L["guitar"][name][0] for n in s]
    if name.startswith("dry ") and name[4:] in L["dry"]:
        return L["dry"][name[4:]]
    ns = L["rh" if name == "rh memory" else name]
    if ns and isinstance(ns[0], tuple):
        return [note(m, F(at).limit_denominator(1000), k, F(rings).limit_denominator(64), round(60 * g)) for m, at, k, rings, g in ns]
    return [n for s in ns for n in s] if ns and isinstance(ns[0], list) else ns


def played(name):
    x = f.kept("journey3-" + name, notes_of(name), c.size, lambda: (lambda x: x if x.shape[1] == 4 else c.fit(x))(np.asarray(PLAYERS[name](), float)))
    return np.asarray(x, float)


if __name__ == "__main__" and "record" in sys.argv:
    for name in sys.argv[2:]:
        played(name)
        print(name, flush=True)
    sys.exit()
if __name__ == "__main__" and "plan" in sys.argv:
    for name, whose, a, b, how, bar in SPANS:
        print(f"{j.clock(bar):>5}  m{bar + 1:<4}{name or '   ...':32} {whose} {a}-{b}  {how}")
    print(j.clock(BARS), BARS, "bars;", {k: len(notes_of(k)) for k in PLAYERS})


# ------------------------------------------------------------------ the mix
def mixed():
    """{part: its sound}, every level set once against the past's piano and the kick, as he heard them in draft 1."""
    db = lambda g: 10 ** (g / 20)
    x = {}

    def put(name, y, loud, a, b, *curve):
        """`y` at `loud` LUFS over measures a to b, then moved by `curve`."""
        x[name] = y * db(loud - c.level(y, a, b)) * (c.gain(*curve) if curve else 1)

    # pianos: the left hand as it was in draft 2; the right firmer, and on top of it
    was = [before.played(k)[:round(11 * ch.BAR * SR)] for k in ("rh", "lh")]
    mid = was[0].mean(axis=1, keepdims=True)
    soft = lambda y, mid: mid + .4 * (y - mid)
    g = db(PIANO - before.c.level(soft(was[0], mid) * db(f.RIGHT) + was[1], PAST, OPEN - 1))
    put("rh", played("rh"), PIANO, PAST, OPEN - 1, (2, -3), (2.95, -3), (3, 0), (FUTURE - 1, 0), (FUTURE + 1, -1), (CLIMB - .5, -1), (CLIMB + 1, 2), (REST - .5, 2), (REST, 0))
    y = played("rh memory") * db(f.RIGHT)
    x["rh memory"] = soft(y, y.mean(axis=1, keepdims=True)) * g * db(10)  # "right hand can be raised more"
    x["lh"] = played("lh") * g * c.gain((2, -6), (2.95, -3), (3, 0), (OPEN, 0), (OPEN + 1, 2), (FUTURE - 1, 2), (FUTURE, 0), (MEMORY - .1, 0), (MEMORY, 2), (ALL - .1, 2), (ALL, 0), (HOME + 4.9, 0), (HOME + 5, 2), (END - .1, 4), (END, 0))
    level = PIANO
    for k, under in (("fives", -3), ("threes", -4)):
        put(k, played(k), level + under - 1, SUNG, TWO - 1)
        x[k] = x[k] * c.gain((TWO - 2, 0), (TWO, -9))  # makes way for the guitar
    put("answer", played("answer"), level - 1, PASSAGE, FAR - 1)
    put("harp", played("harp"), level - 3, FUTURE, FUTURE + 3)
    put("roll", played("roll"), level - 3, CLIMB + 4, CLIMB + 7, (CLIMB + 3, 0), (REST, 0), (REST + .9, -10))
    put("takes over", played("takes over"), level - 3, FUTURE + 4, FUTURE + 6, (FUTURE + 2, -26), (FUTURE + 4, -4), (FUTURE + 5, 0))
    put("lead", played("lead"), level - 1, CLIMB + 4, CLIMB + 6, (CLIMB + 4, 0), (CLIMB + 5.5, 2), (REST, -1), (REST + .8, -40))

    # strings
    mix = 10 ** np.interp((np.arange(c.size) / SR - Loop.LEAD) / ch.BAR + 1, [m for m, _ in SYNTH], [np.log10(s) for _, s in SYNTH])[:, None]
    under = dict(vn=-5, va=-6, vc=-4, cb=-8)
    for st in STRINGS:
        bow, syn = played(st + "-bow"), played(st + "-synth")
        syn = syn * db(lufs(bow) - lufs(syn))
        put(st, bow * np.sqrt(1 - mix) + syn * np.sqrt(mix), level + under[st], PAST, OPEN - 1,
            (1, -34), (1.3, -20), (2, -9), (3, 1), (4, 0), (CLIMB - 3, 0), (CLIMB - .05, 4), (CLIMB, -2), (CLIMB + 1, -1.5), (CLIMB + 3.7, 3), (CLIMB + 6, 2), (REST, 0), (REST + .85, -45), (REST + 1, -80),
            (AGAIN - 1.01, -80), (AGAIN - 1, -30), (AGAIN, -6), (AGAIN + 1, 0), (SEQ - .5, 0), (SEQ + .5, -10), (SEQ + 1.4, -36), (SEQ + 1.5, -80),
            (MEMORY - 1.01, -80), (MEMORY - 1, -32), (MEMORY, -9), (MEMORY + 1.5, 0), (MEMORY + 6, 0), (ALL - .05, 5), (ALL + .3, 0), (ALL + 4, 0), (ALL + 5, 2), (ALL + 8, 1), (HOME, 0))
    x["vn"] = x["vn"] * c.gain((4.5, 0), (5, -3), (OPEN - 1, -3), (OPEN + 1, -2), (FUTURE, 0))  # his tune was hardly heard under them

    # guitars
    warm = lambda y: eq_stereo(y, *guitar_eq.WARM["2-warmer"])  # "2. Warmer that's the one I want"
    put("low guitar", warm(played("low")), level - 1, PAST + 2, OPEN - 1)
    put("strums", warm(played("strums")), -30, TWO - 1, TWO - 1)
    layers = {k: played(k) for k in ("opening", "tune", "land")}
    _, k, _ = au.on_beat((layers["opening"] + layers["tune"])[:, 2:], L["guitar tune"], 0)
    move = lambda y: c.fit(y[k:] if k > 0 else np.pad(y, ((-k, 0), (0, 0))))
    put("guitar", warm(move(sum(y[:, 2:] for y in layers.values()))), -28.1, TWO + 1, PASSAGE - 3, (TWO, -3), (TWO + 1, 0), (PASSAGE - 2, 0), (PASSAGE, -4))
    put("guitar low", warm(move(sum(y[:, :2] for y in layers.values()))), -27.5, TWO + 1, PASSAGE - 3, (TWO, -4), (TWO + 1, 0), (PASSAGE - 2, 0), (PASSAGE, -5))
    put("guitar again", warm(played("guitar again")), level + 1, AGAIN, SEQ - 1)
    # the drive: "it is carrying the rhythm ... Be careful not to overdo it, but you gotta hear it". The pluck is in its shape, not in treble
    hits = [Loop.LEAD + (beat0(m) + at) * BEAT for m, at in sorted({(m, round(at * 4) / 4) for m, at, *_ in L["drive"]})]
    t = np.arange(c.size) / SR
    since = t - np.array([-9, *hits])[np.searchsorted(hits, t + .012, side="right")]
    shape = 5 * np.exp(-np.maximum(since, 0) / .04) - np.where(t < hits[-1] - .012, 9 * np.clip((since - .08) / .5, 0, 1), 0)
    shape = np.convolve(shape, np.ones(144) / 144, "same")
    put("driving guitar", eq_stereo(played("drive") * db(shape)[:, None], ("lowshelf", 220, .7, 3), ("highshelf", 2500, .7, -3)), -28.5, ALL, ALL + 7, (ALL + 8, 0), (ALL + 9.5, -9))

    # the synth has both hands of the guitar's dream
    fives, threes = played("synth5") * [1, .7], played("synth3") * [.7, 1]
    threes = threes * db(c.level(fives, TWO, TWO + 7) - c.level(threes, TWO, TWO + 7))
    both = fives * c.gain((TWO + 3.5, 0), (TWO + 4.5, -4)), threes * c.gain((TWO + 3.5, -4), (TWO + 4.5, 0))
    g = db(-28.7 - c.level(both[0] + both[1], TWO + 1, TWO + 7)) * c.gain((TWO, -7), (TWO + 1.5, 0), (PASSAGE - 3, 0), (PASSAGE, -15))
    x["synth low"], x["synth high"] = both[0] * g, both[1] * g

    # who sings
    put("horn", played("horn"), -29.9, SUNG + 1, TWO - 1)
    put("horn again", played("horn again"), level + 1, AGAIN, SEQ - 2)
    put("horn big", played("horn big"), -27.1, ALL, ALL + 6, (ALL + 7.9, 0), (ALL + 8.2, 4), (ALL + 9.8, 4), (ALL + 10, -1), (ALL + 10.9, -1), (ALL + 11.1, 1), (ALL + 11.7, -2), (HOME + .4, -40))
    four = []
    for i in range(4):
        bow, syn = played(f"section{i}-bow"), played(f"section{i}-synth")
        four += [bow * db(-30 - c.level(bow, ALL + 4, ALL + 7)), syn * db(-30 - c.level(syn, ALL + 4, ALL + 7))]
    put("section", sum(four), -32.6, ALL + 5, ALL + 7, (ALL + 4, -12), (ALL + 5, -2), (ALL + 6, 0), (ALL + 7.9, 1), (ALL + 8.4, -8), (ALL + 9.2, -40))
    viola = eq_stereo(played("viola"), ("highshelf", 2500, .7, -7), ("peak", 1100, 1.0, -2))
    far = eq_stereo(viola, ("highshelf", 1600, .7, -6))
    put("viola behind", far, -35.5, SUNG + 1, TWO - 1)

    # the kick's rhythm on synths, in the first two dreams
    inside = [(q, force, dub) for q, force, dub in HITS if beat0(BARE) <= q < beat0(PASSAGE)]
    his = lambda m: 25 + (m - BARE) % 2 if m < SUNG else 27 + (m - SUNG) % 8 if m < PASSAGE - 2 else 35 + m - (PASSAGE - 2)
    chords = [note(m, 0, k, 2 * 4) for m in range(BARE, PASSAGE, 2) for k in pulse.NOTES[max(q for q in pulse.NOTES if q <= his(m))].split()]
    chords += flat([n for n in L["vc"] if beat0(BARE) <= n.onset < beat0(PASSAGE)])
    near = warble.struck(np.arange(c.size) / SR - Loop.LEAD, [(float(q) * BEAT, .85 if dub else 1) for q, _, dub in inside])
    x["warble"], distant = warble.moved(np.asarray(f.kept("journey3-warble", chords, c.size, lambda: c.fit(warble.pad(chords, c.size, .7))), float), near)
    g = db(-31.2 - c.level(x["warble"], SUNG, TWO - 1)) * c.gain((BARE - .01, -80), (BARE, -30), (BARE + 6, 0), (TWO, 0), (TWO + 1, -3), (PASSAGE - 3.5, -3), (PASSAGE, -22), (PASSAGE + .8, -50), (PASSAGE + .9, -80))
    x["warble"], distant = x["warble"] * g, distant * g

    class Hits:
        hits = [(F(his(int(q // 4) + 1) - 1) * 4 + F(q) % 4, force, dub) for q, force, dub in inside if q >= beat0(TWO + 4)]
        when = staticmethod(lambda at: Loop.LEAD + float(at - (his(TWO + 4) - 1) * 4 + beat0(TWO + 4)) * BEAT)
    put("pulse", pulse.pulse(Hits, c.size), -29.5, TWO + 5, TWO + 7, (TWO + 4, -12), (TWO + 6, 0), (PASSAGE - 3, 0), (PASSAGE, -20))
    rings = lambda ns: pulse.ring([(Loop.LEAD + float(n.onset) * BEAT, n.name, n.vel / 50) for n in ns], c.size)
    put("dry pulse", rings(L["pulse"]), -31, SEQ + 1, SEQ + 3, (SEQ, -10), (SEQ + 1.5, 0), (SEQ + 3.5, 0), (SEQ + 4.5, -4), (MEET - 1, -4), (MEET, -12))
    put("dry met", rings(L["met"]), -31, SEQ + 5, SEQ + 7, (SEQ + 4, -8), (SEQ + 5, 0), (MEET + 1, 0), (MEMORY, -2))

    # the dry dream
    for k, five, three in (("piano", -36.6, -38.6), ("plucks", -36, -38), ("sequencer", -31, -33)):
        a, b = {"piano": (DRY, PLUCKS - 1), "plucks": (PLUCKS, AGAIN - 1), "sequencer": (SEQ, MEMORY - 1)}[k]
        # "the piano needs to be brought down and the cello brought up"
        curve = {"piano": [(DRY, -4)], "plucks": [(PLUCKS, 0)], "sequencer": [(SEQ, -9), (SEQ + 2, 0), (MEET, 0), (MEMORY, -4)]}[k]
        put(f"dry {k}5", played(f"dry {k}5") * [1, .75], five, a, b, *curve)
        put(f"dry {k}3", played(f"dry {k}3") * [.75, 1], three, a, b, *curve)
    put("dry bass", played("dry bass"), -42, DRY, PLUCKS - 1)
    low, high = played("kick low"), played("kick high")
    on_a = c.gain((AGAIN - 2.03, -80), (AGAIN - 2.01, 0))  # the A that rang strangely
    high = high * (1 - on_a) + eq_stereo(high, *cello_heart.EVEN) * on_a
    put("dry kick", low * db(lufs(high) - 5 - lufs(low)) + high, -34.5, PLUCKS, AGAIN - 1)
    put("dry pizz", played("pizz"), -31, DRY, PLUCKS - 1)

    # rooms
    small = {k for k in x if k.startswith("dry")}
    wet = plate_shares({k: y for k, y in x.items() if k not in small} | {"distant": distant}, decay_s=2.6, predelay_ms=30, hp_hz=200)
    much = {"viola behind": .6, "driving guitar": .1, "horn big": .35, "section": .35}
    x = {k: y + much.get(k, .26) * wet[k][:c.size] for k, y in x.items() if k not in small} | j.each(lambda y: room(y, mix=.1, rt60=.5)[:c.size], {k: x[k] for k in small})
    x["warble"] = x["warble"] + .5 * wet["distant"][:c.size]
    beats = lambda hits: real_kick.played("pedal", [(Loop.LEAD + float(q) * BEAT, force, dub) for q, force, dub in hits], c.size)
    x["kick"] = beats(HITS) * db(KICK - c.level(beats(CLOCK), PAST, OPEN - 1)) * c.gain(
        (9, -26), (11, -12), (13, -6), (FUTURE, 0), (BARE, 0), (BARE + 1, -3), (BARE + 2, -3), (BARE + 3, -7), (PASSAGE, -7), (PASSAGE + 1, -4), (CLIMB - 3, -4), (CLIMB, 0), (REST, -1), (DRY, -7),
        (AGAIN - 1, -7), (AGAIN + 1, -3), (SEQ - 1, -3), (SEQ + 1, -10), (MEET, -11), (MEMORY, -16), (MEMORY + 6, -13), (ALL - .1, -5), (ALL + 8, -5), (ALL + 9, -11), (HOME - .3, -11), (HOME + .5, 0))
    return x


WHOSE = {"piano": ("rh", "rh memory", "lh", "answer", "fives", "threes", "dry piano5", "dry piano3", "dry bass", "dry kick"), "hn": ("horn", "horn again", "horn big"), "solo viola": ("viola behind",),
         "mar": ("dry plucks3",), "gtr": ("low guitar", "strums", "guitar", "guitar low", "guitar again", "driving guitar"), "harp": ("harp", "roll"),
         "synth high": ("takes over", "lead", "synth high", "dry sequencer3"), "synth low": ("synth low", "dry sequencer5"), "beat": ("warble", "pulse", "dry pulse", "dry met"),
         "kick": ("kick",), "vc": ("vc", "dry plucks5", "dry pizz"), "vn": ("vn", "section"), "va": ("va",), "cb": ("cb",)}


# measure: what he asked for, and what was done; printed over the music so that he can listen for it
CHANGED = {
    5: "CHANGED: piano tune firmer, on top. Guitar plays one chord a bar", 9: "CHANGED: heartbeat starts here, very quietly, full by 19", 11: "CHANGED: triplets thin out, guitar rings on. Synth strings come in evenly until 23",
    21: "CHANGED: warm synth an octave lower, from nothing", 27: "CHANGED: pulse fades in over six bars", 37: "NEW: guitar strums build into 39", 39: "CHANGED: warmer guitar", 45: "CHANGED: synth and pulse leave gradually",
    50: "CHANGED: no hint here", 62: "CHANGED: no drop. The triplets go on", 66: "CHANGED: harp quieter, under the tune", 71: "NEW: plucked cellos on the heartbeat. No piano tune", 78: "NEW: harp run leads in, strings already there",
    87: "CHANGED: no pedal, no piano. Pulse synth on the heartbeat", 91: "NEW: pulse synth plays the hidden rhythm", 95: "NEW: the two patterns thin out until they meet", 97: "CHANGED: only piano and strings. Right hand louder",
    103: "CHANGED: the string build is gone. Straight home", 105: "CHANGED: horn alone has the tune. Pluckier guitar, on the beat. No arpeggio", 109: "NEW: violins and violas join, gently moving", 113: "CHANGED: all falls away. The horn has the last notes"}


def score():
    old = dict(INSTRUMENTS)
    INSTRUMENTS.clear()
    INSTRUMENTS.update({k: v for k, v in old.items() if k in ("hn", "mar")} | j.WRITTEN | {k: v for k, v in old.items() if k not in ("hn", "mar", *j.WRITTEN)})
    p = Loop("The long way round: the journey, draft 3", bpm=64, key_sharps=1)
    p.voices = True

    def put(staff, ns, art="sus"):
        p.notes.extend(replace(n, staff=staff, at=p.when(n.onset), secs=n.secs or float(n.dur) * BEAT, art=art, key=None) for n in ns)
    dr = L["dry"]
    put("rh", L["rh"] + L["answer"] + L["threes"] + dr["piano3"])
    put("lh", L["lh"] + L["fives"] + dr["piano5"] + L["dry bass"])
    put("vc", L["pizz"], "pizz")
    put("beat", L["pulse"] + L["met"])
    for i in range(4):
        put("vn" if i < 2 else "va", L[f"section{i}"])
    for n, nxt in zip(L["on the kick"], [*L["on the kick"][1:], None]):
        short = min(F(1, 4), nxt.onset - n.onset) if nxt else F(1, 4)
        put("lh", [replace(m, dur=short, secs=.2) for m in (n, *octave([n], 1))])
    put("harp", L["harp"] + L["roll"])
    put("synth high", L["takes over"] + L["lead"] + L["synth3"] + dr["sequencer3"])
    put("synth low", L["synth5"] + dr["sequencer5"])
    put("hn", L["horn"] + L["horn again"] + L["horn big"])
    put("solo viola", L["viola"])
    put("mar", dr["plucks3"])
    put("vc", dr["plucks5"], "pizz")
    for st in STRINGS:
        put(st, L[st])
    straight = lambda k: [replace(n, onset=F(round(n.onset * 4), 4), dur=max(F(round(n.dur * 4), 4), F(1, 4)), secs=None) for n in notes_of(k)]  # a strum is written as one chord
    put("gtr", straight("low") + straight("strums") + straight("drive") + L["guitar again"] + [n for k in L["guitar"] for n in notes_of(k)])
    onsets = sorted({F(q).limit_denominator(16) for q, _, _ in HITS})
    his = lambda m: 27 + (m - SUNG) % 8 if m < PASSAGE - 2 else 35 + m - (PASSAGE - 2)
    for q, nxt in zip(onsets, onsets[1:] + [onsets[-1] + 1]):
        p.add(q, "c2", 60, min(F(1, 4), nxt - q), staff="kick", at=p.when(q), secs=.2)
        m = int(q // 4) + 1
        if BARE + 1 <= m < PASSAGE:
            for k in pulse.NOTES[max(b for b in pulse.NOTES if b <= (25 if m < SUNG else his(m)))].split():
                p.add(q, k, 50, min(F(1, 4), nxt - q), staff="beat", at=p.when(q), secs=.3)
    # a staff that rests is not drawn, so words go to the piano if it plays in that measure, or else to the top staff that does
    playing = {}
    for n in p.notes:
        for m in range(int(n.onset // 4) + 1, int(-(-(n.onset + n.dur) // 4)) + 1):
            playing.setdefault(m, set()).add(n.staff)
    order = [*[k for k in INSTRUMENTS if k not in STRINGS and k != "kick"], *STRINGS, "kick"]
    seen = lambda m: "rh" if playing[m] & {"rh", "lh"} else next(k for k in order if k in playing[m])
    chord = lambda at, symbol: p.chord(at, symbol) if seen(int(at // 4) + 1) == "rh" else p.tempo(at, None, symbol, seen(int(at // 4) + 1))
    for m, text in CHANGED.items():
        if text:
            p.tempo(F(beat0(m)), None, text, seen(m))
    _, mine = f.compose()
    theirs = d.compose()
    for name, whose, a, b, how, bar in SPANS:
        for at, symbol, _ in () if MEMORY <= bar + 1 < ALL else (mine if whose == "his" else theirs).labels if whose else ():
            if (a - 1) * 4 <= at < b * 4:
                chord(at - (a - 1) * 4 + bar * 4, symbol)
        if name:
            p.tempo(F(bar * 4), None, name, seen(bar + 1))
    p.chord(F(0), "G")
    for i, symbol in enumerate("G Bm/F# Em7 Cm6/Eb G/D C#m7b5 Cmaj9 D7b9".split()):
        if symbol != "-":
            p.chord(F(beat0(MEMORY + i)), symbol)
    p.key(F(beat0(FAR)), -3)
    p.key(F(beat0(CLIMB - 1)), 1)
    p.played = {"piano": ["Muse Soft Piano"], "gtr": ["Muse nylon"], **{st: ["Muse Strings", "synth"] for st in STRINGS}}
    return p.save_score(SHOWN)


if __name__ == "__main__" and "plan" not in sys.argv:
    print(score().name, flush=True)
    if "score" in sys.argv:
        sys.exit()
    x = mixed()
    fade = (np.minimum(1, np.arange(c.size)[::-1] / (3 * SR)) * np.minimum(1, np.arange(c.size) / 96))[:, None]
    y = match_lufs(sum(x.values()) * fade, -20)
    y = y * min(1, 10 ** (-1 / 20) / abs(y).max())
    write_wav(RENDERS / f"{SHOWN}.wav", y, norm=False)
    save_solos(SHOWN, {st: sum(x[k] for k in ks) * fade for st, ks in WHOSE.items()})
    print(f"{c.size / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}; unassigned: {set(x) - {k for ks in WHOSE.values() for k in ks}}")
    loud = j.each(lambda z: np.asarray(co.loudness(z, .4))[::4800], x | {"ALL": y})
    np.savez(RENDERS / ".muse" / "full" / "journey3-levels.npz", **loud)  # every 0.1 s
