r"""The whole piece, draft 5: draft 4, which Kyle is happy with, polished by three outside reviews (README, "The reviews of draft 5").

    .venv\Scripts\python projects\27-howto-music\journey_5.py [plan | score | record NAMES | clip FIRST LAST NAME] [hold]

`record` plays only those layers and keeps them, so several can be played side by side.
`clip` mixes the piece and saves only those measures, for him to judge a change by.
`hold` lets the horn's last note last into Coming home, which is his to decide: the note is his.
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
import soundfile as sf

import choices as ch  # these read the earlier drafts' plans, so before it is changed below
import journey_2 as before
import opening_guitar as og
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
import spans
import taking_turns as tt
import viola_dream as vd
import warble
from continuo import SR, hybrid, markings, muse
from continuo.audio_io import write_wav
from continuo.mix import eq_stereo, limiter, lufs, match_lufs
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, by_staff, save_solos
from continuo.space import delay
from cradle_orbit import STRINGS, Loop
from phrase import read
from spans import heard
from tremolo_pizz import BEAT
from way_home import spoken

SHOWN = "Short scores for Kyle/00 - The journey, draft 5"
HOLD = "hold" in sys.argv
if HOLD:
    sys.argv.remove("hold")
OTHER = -9  # a stretch with no bars of anyone's: what plays there is written below
j.FORM = [("Before", "", OTHER, OTHER + 1, "before"), ("The past", "his", 1, 8, ""), ("Opening up", "his", 9, 16, ""), ("The future", "his", 17, 24, ""),
          ("The rhythm alone", "his", 25, 26, "bare"), ("The dream gathers", "his", 25, 26, "one"), ("", "his", 27, 34, "one"),
          ("The dream on guitar", "his", 27, 34, "two"), ("", "his", 35, 36, "leave"),
          ("21c's passage", "21c", 9, 14, "21c"), ("The first tune, far from home", "21c", 15, 20, ""), ("", "his", 8, 8, ""),
          ("The climb again", "his", 9, 16, "climb"), ("Rest", "", OTHER, OTHER, "rest"),
          ("The dream dry: piano", "his", 27, 30, "dry piano"), ("The plucked cellos", "his", 31, 34, "dry plucks"),
          ("The future, again", "his", 17, 24, "again"), ("The dream dry: sequencer", "his", 27, 34, "dry sequencer"),
          ("The sequencer finds its end", "", OTHER, OTHER + 1, "end"),
          ("The first tune, remembered", "21c", 15, 22, "memory"),  # "touchingly beautiful ... I don't think that ever comes back": now at home, in G
          ("The dream, everything", "his", 27, 34, "all"), ("", "his", 35, 38, "leave"),
          ("Coming home", "his", 39, 46, ""), ("Ending", "his", 47, 48, "")]
SPANS, BARS = j.plan()
at_name = {name: bar + 1 for name, *_, bar in SPANS if name}
PAST, OPEN, FUTURE, BARE, ONE, TWO, PASSAGE, FAR, CLIMB, REST, DRY, PLUCKS, AGAIN, SEQ, MEET, MEMORY, ALL, HOME, END = (
    at_name[k] for k in ("The past", "Opening up", "The future", "The rhythm alone", "The dream gathers", "The dream on guitar", "21c's passage", "The first tune, far from home",
                         "The climb again", "Rest", "The dream dry: piano", "The plucked cellos", "The future, again", "The dream dry: sequencer", "The sequencer finds its end", "The first tune, remembered", "The dream, everything", "Coming home", "Ending"))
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


def third_up(notes):
    names = "c c# d eb e f f# g g# a bb b".split()
    return [replace(n, name=names[(midi(n.name) + 4) % 12] + str((midi(n.name) + 4) // 12 - 1)) for n in notes]


def compose():
    """{layer: notes}, and the kicks."""
    parts, tunes, hits, his = j.gathered()
    during = lambda ns, a, b: [n for n in ns if beat0(a) <= n.onset < beat0(b)]
    without = lambda ns, a, b: [n for n in ns if not beat0(a) <= n.onset < beat0(b)]
    L = {k: list(parts[k]) for k in ("rh", "lh", "answer", "fives", "threes", *STRINGS)}
    # a note held on into the big dream is raised only as far as the dream: the cellos go from F#3 to his D3
    held = lambda k: [n for n in during(L[k], MEMORY, ALL) if n.onset + n.dur > beat0(ALL)]
    for k in STRINGS:
        for n in held(k):
            L[k][L[k].index(n)] = replace(n, dur=beat0(ALL) - n.onset)
            L[k].append(c.on(replace(n, dur=n.onset + n.dur - beat0(ALL)), beat0(ALL)))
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
    # played as the opening's guitar is, so that it is as warm: every note in tune, the low ones lifted
    L["guitar warm"] = [(int(n.onset // 4) + 1, float(n.onset % 4), n.name, n.secs / BEAT, n.vel / 60) for n in L["guitar again"]]
    L["rh"], L["lh"] = without(L["rh"], AGAIN, SEQ), without(L["lh"], AGAIN, SEQ)
    # before: the strings from nothing, his triplets
    for st in STRINGS:
        L[st] = [replace(n, onset=F(0), dur=n.dur + 8) if n.onset == 8 else n for n in L[st]]
        held = [n for n in L[st] if n.onset + n.dur == beat0(REST)]
        L[st] = [replace(n, dur=n.dur + 4) if n in held else n for n in L[st]]
    L["lh"] = [c.on(n, n.onset - 4) for n in during(L["lh"], PAST, PAST + 1)] + L["lh"]
    L["lh"] += [note(REST, 0, k, 4, 46) for k in ("e2", "b2")]
    L["rh"] += [note(REST, 0, k, 4, 42) for k in ("g3", "d4")]
    # his triplets start two bars sooner, grow, and go on under the climb until its eighths take over: nothing is dropped
    rows = {CLIMB - 3: "bb1 g2 bb2 eb3 g3 eb3 bb2 eb3 g3 eb3 bb2 g2", CLIMB - 2: "a1 g2 c3 eb3 g3 eb3 c3 eb3 g3 eb3 c3 g2", CLIMB - 1: "d2 a2 c3 f#3 a3 f#3 f#3 a3 c4 eb4 f#4 a4"}
    for m, row in rows.items():
        L["lh"] = without(L["lh"], m, m + 1) + [note(m, F(i, 3), k, F(1, 3), 40 + 4 * (m - CLIMB + 3) + i // 2 + (4 if i == 0 else 0), rings=4 - i / 3) for i, k in enumerate(row.split())]
    L["lh"] = without(L["lh"], CLIMB, CLIMB + 4) + [note(CLIMB + b, F(i, 3), k, F(1, 3), round(52 + 5 * (b + i / 12) / 4) + (4 if i == 0 else 0), rings=4 if i == 0 else 1)
                                                    for b, row in enumerate(climb_join.ROWS.values()) for i, k in enumerate(row.split())]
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
    L["takes over"] = [replace(n, secs=None, vel=56) for n in during(harp, FUTURE + 2, FUTURE + 4) + lead]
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
    down = [replace(n, vel=v) for m, at, k, dur, v in ((ALL + 8, 0, "e4", 8, 54), (ALL + 10, 0, "d5", 2, 56), (ALL + 10, 2, "d4", 2, 54), (ALL + 11, 0, "d3", 6 if HOLD else 4, 54)) for n in [note(m, at, k, dur)]]
    L["horn big"] = ch.phrased(big) + [replace(n, secs=None) for n in down]
    L["viola"] = ch.phrased(during(sung, SUNG, TWO))
    # the violins and violas grow under all of it ("I love when the strings come in ... Let's see if we can keep bringing them in earlier"), half bowed and half synth, inner voices moving; the violas stay off their low strings
    for i, (st, bars) in enumerate((("vn", dream_horn.TOP), ("vn", dream_horn.SECOND), ("va", dream_horn.HOLD), ("va", {107: "b3", 108: "d4 b3", 109: "e4", 111: "b3", 112: "d4 b3", 113: "c4", 114: "b3 c4"}))):
        spots = sorted(bars)
        L[f"section{i}"] = [replace(note(m - dream_horn.A + ALL, j * F(4 * (after - m), len(bars[m].split())), k, F(4 * (after - m), len(bars[m].split())), 54, st), secs=None)
                            for m, after in zip(spots, [*spots[1:], dream_horn.A + 8]) for j, k in enumerate(bars[m].split())]
    # "strings are best ... Should be something that we've liked before": the big dream's own strings, on the same chords at 87
    for i in range(4):
        L[f"early{i}"] = [c.on(n, n.onset - (ALL - SEQ) * 4) for n in L[f"section{i}"] if n.onset < beat0(ALL + 8)]
        # they come to rest on G, each a step away, and ring under the sequencer's last two bars until the held strings are there
        L[f"early{i}"].append(replace(note(MEET, 0, ("g5", "d5", "d4", "b3")[i], 8, 54, "vn" if i < 2 else "va"), secs=None))
    # their last chord (A, C, E) is inside the next one, D9sus, so it is held over the change and fades there
    for i in range(4):
        L[f"section{i}"] = [replace(n, dur=n.dur + 4) if n.onset + n.dur == beat0(ALL + 8) else n for n in L[f"section{i}"]]
    # and its rhythm, on each chord's low note: "Let's go with cellos"
    swell = lambda q: round(6 * np.sin(np.pi * float(q % 8) / 8)) - 3  # over two bars, 2 dB, as the horn's phrase does
    low = {27: "g2", 29: "f#2", 31: "e2", 33: "a2"}
    L["rhythm"] = [c.on(note(1, 0, low[max(b for b in low if b <= 27 + int(q // 4) + 1 - ALL)], F(1, 4)), q, vel=(44 if dub else 54) + swell(q)) for q, _, dub in hits if beat0(ALL) <= q < beat0(ALL + 8)]
    # the guitar has the chords, "but something else has to double the rhythm"
    L["drive"] = []
    for m in range(ALL, ALL + 8):
        shape = SHAPES[max(b for b in SHAPES if b <= 27 + m - ALL)].split()
        L["drive"] += [(m, i * .008 / BEAT, k, 4, 1 - .07 * i) for i, k in enumerate(shape)]
        L["drive"] += [(m, 2 + i * .008 / BEAT, k, 2, .7 - .05 * i) for i, k in enumerate(shape[-4:])]
    L["drive"] += [(ALL + 8, i * .012 / BEAT, k, 7, .75 - .05 * i) for i, k in enumerate(SHAPES[35].split())]
    # the dry dream
    L["dry"] = {k: parts[k] for k in ("piano5", "piano3", "plucks5", "sequencer5", "sequencer3")}
    L["dry bass"] = during(parts["drybass"], DRY, PLUCKS)
    # the heartbeat is not there before 9, in the rest, or in the memory until its last two bars; it goes on under the end of the sequencer
    CLOCK[:] = [h for h in hits if beat0(PAST) <= h[0] < beat0(OPEN)]
    silent = lambda q: q < beat0(9) or beat0(CLIMB) <= q < beat0(CLIMB + 1) or beat0(REST) <= q < beat0(DRY) or beat0(MEET) <= q < beat0(MEMORY + 6)
    hits = [(q, force, dub) for q, force, dub in hits if not silent(q)]
    hits += [(F(beat0(CLIMB)) + F(at), force, dub) for at, force, dub in ((0, 1, False), (.5, .8, True), (2, 1, False), (2.5, .8, True))]
    hits += [(q + (MEET - SEQ) * 4, force, dub) for q, force, dub in hits if beat0(SEQ) <= q < beat0(SEQ + 2)]
    hits.sort()
    L["pizz"] = []
    for q, _, dub in hits:
        if beat0(DRY) <= q < beat0(PLUCKS):
            n = c.on(next(n for n in L["dry bass"] if n.onset // 4 == q // 4), q, vel=44 if dub else 52, dur=F(1, 4))
            while midi(n.name) < 36:
                n = octave([n], 1)[0]
            L["pizz"].append(n)
    # the sequencer, and the pulse with its chords on the heartbeat; all of it "keeps going while we're fading the strings in"
    L["pulse"] = [note(int(q // 4) + 1, q % 4, k, F(1, 4), round(50 * (.8 if dub else 1) * (.7 if i else 1))) for q, _, dub in hits if beat0(SEQ) <= q < beat0(MEMORY)
                  for i, k in enumerate(pulse.NOTES[max(b for b in pulse.NOTES if b <= 27 + (int(q // 4) + 1 - SEQ) % 8)].split())]
    # "I don't think the piano works here ... Maybe the pulse can go here"
    L["pulse before"] = [note(int(q // 4) + 1, q % 4, k, F(1, 4), round(50 * (.8 if dub else 1) * (.7 if i else 1))) for q, _, dub in hits if beat0(PLUCKS) <= q < beat0(AGAIN)
                         for i, k in enumerate(pulse.NOTES[max(b for b in pulse.NOTES if b <= 31 + int(q // 4) + 1 - PLUCKS)].split())]
    low, high = (sorted(L["dry"]["sequencer" + k], key=lambda n: n.onset) for k in "53")
    for ns in (low, high):
        ns += [c.on(n, n.onset + (MEET - SEQ) * 4) for n in ns[:32]]
    L["dry"]["sequencer5"], L["dry"]["sequencer3"] = low, high
    # strings: at 11 they change one after another; and at a join they are already there, or stay
    for st, late in (("va", 1), ("vn", 2)):
        first = [n for n in L[st] if n.onset == beat0(OPEN)]
        L[st] = [replace(n, dur=n.dur + late) if n.onset + n.dur == beat0(OPEN) else replace(n, onset=n.onset + late, dur=n.dur - late) if n in first else n for n in L[st]]
    for st in STRINGS:
        if st != "cb":
            L[st] = [replace(n, onset=n.onset - 4, dur=n.dur + 4) if n.onset == beat0(AGAIN) else n for n in L[st]]
        L[st] = [replace(n, onset=n.onset - 8, dur=n.dur + 8) if n.onset == beat0(MEMORY) else n for n in L[st]]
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
        x = dry.plucks(ns)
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
    **{k: (lambda k=k: plucked(k)) for k in ("low", "strums", "drive", "guitar warm")},
    "opening": lambda: strummed(*L["guitar"]["opening"]), "tune": lambda: strummed(*L["guitar"]["tune"]), "land": lambda: strummed(*L["guitar"]["land"]),
    "horn": lambda: ch.bowed(c, L["horn"], "horn"), "viola": lambda: ch.bowed(c, L["viola"], "solo"), "horn big": lambda: ch.bowed(c, L["horn big"], "horn"),
    "horn again": lambda: ch.bowed(c, L["horn again"], "horn"),
    **{f"dry {k}{side}": (lambda k=k, side=side: dry_hand(side, k)) for k in ("piano", "plucks", "sequencer") for side in "53" if k + side in L["dry"]},
    "dry bass": lambda: on_dry_beat(f.keys(dry.short(L["dry bass"], .5), 64, "Piano"), L["dry bass"]),
    **{f"early{i}-bow": (lambda i=i: ch.bowed(c, L[f"early{i}"], "vn" if i < 2 else "va")) for i in range(4)},
    **{f"early{i}-synth": (lambda i=i: on_dry_beat(hybrid.voice(flat(L[f"early{i}"]), 64, .5, width=.6), L[f"early{i}"])) for i in range(4)},
    "rhythm": lambda: on_dry_beat(dry.plucks(L["rhythm"]), L["rhythm"]),
    "pizz": lambda: on_dry_beat(dry.plucks(L["pizz"]), L["pizz"]),
    **{f"section{i}-bow": (lambda i=i: ch.bowed(c, L[f"section{i}"], "vn" if i < 2 else "va")) for i in range(4)},
    **{f"section{i}-synth": (lambda i=i: on_dry_beat(hybrid.voice(flat(L[f"section{i}"]), 64, .5, width=.6), L[f"section{i}"])) for i in range(4)},
    **{st + "-bow": (lambda st=st: spoken(muse.ride(muse.play(flat(L[st]), 64, "4/4", st), flat(L[st]), 64), L[st], st)) for st in STRINGS},
    **{st + "-synth": (lambda st=st: from0(hybrid.voice(flat(L[st]), 64, .5, width=0 if st == "cb" else .6))) for st in STRINGS},
}


def notes_of(name):
    name = name.split("-")[0]
    if name in L["guitar"]:
        return [n for s in L["guitar"][name][0] for n in s]
    if name.startswith("dry ") and name[4:] in L["dry"]:
        return L["dry"][name[4:]]
    ns = L["rh" if name == "rh memory" else name]
    if ns and isinstance(ns[0], tuple):
        return [note(m, F(at).limit_denominator(1000), k, F(rings).limit_denominator(64), round(60 * g)) for m, at, k, rings, g in ns]
    return [n for s in ns for n in s] if ns and isinstance(ns[0], list) else ns


def played(name):
    dry.SIZE = c.size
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
def gain(*points):
    """dB between (measure, dB) points."""
    qs, gs = [q for q, _ in points], [g for _, g in points]
    return spans.Curve(lambda a, b: 10 ** (np.interp((np.arange(a, b) / SR - Loop.LEAD) / ch.BAR + 1, qs, gs) / 20)[:, None])


def level(s, first, last):
    """LUFS of a Sound over those measures."""
    return lufs(s.cut(round((first - 1) * ch.BAR * SR), round(last * ch.BAR * SR)))


def loaded(name):
    file = f.kept_in("journey3-" + name, notes_of(name), c.size)
    if not file.exists():
        played(name)
    return heard(np.load(file, mmap_mode="r"))


def mixed():
    """{part: its sound}, every level set once against the past's piano and the kick, as he heard them in draft 1. Parts that do not
    depend on each other are made at the same time."""
    db = lambda g: 10 ** (g / 20)
    x, jobs = {}, {}

    def job(work):
        jobs[work.__name__] = work

    def put(name, make, loud, a, b, *curves):
        """`make()` at `loud` LUFS over measures a to b, then moved by each of `curves`."""
        def work():
            y = make() if callable(make) else loaded(make)
            y = y * db(loud - level(y, a, b))
            for curve in curves:
                y = y * gain(*curve)
            x[name] = y
        jobs[name] = work

    # pianos: the left hand as it was in draft 2; the right firmer, and on top of it
    @job
    def right_hand_in_memory_and_left():
        was = [before.played(k)[:round(11 * ch.BAR * SR)] for k in ("rh", "lh")]
        mid = was[0].mean(axis=1, keepdims=True)
        g = db(PIANO - before.c.level((mid + .4 * (was[0] - mid)) * db(f.RIGHT) + was[1], PAST, OPEN - 1))
        x["rh memory"] = loaded("rh memory").narrowed(.4) * (db(f.RIGHT) * g * db(10))  # "right hand can be raised more"
        x["lh"] = loaded("lh") * g * gain((2, -6), (2.95, -3), (3, 0), (OPEN, 0), (OPEN + 1, 2), (FUTURE - 1, 2), (FUTURE, 0), (MEMORY - .1, 0), (MEMORY, 2), (ALL - .1, 2), (ALL, 0), (HOME + 4.9, 0), (HOME + 5, 2), (END - .1, 4), (END, 0))
    put("rh", "rh", PIANO, PAST, OPEN - 1, [(2, -3), (2.95, -3), (3, 0), (FUTURE - 1, 0), (FUTURE + 1, -1), (CLIMB - 3, -1), (CLIMB - 2, 1), (CLIMB + 1, 2), (REST - .5, 2), (REST, 0)])
    for k, under in (("fives", -3), ("threes", -4)):
        put(k, k, PIANO + under - 1, SUNG, TWO - 1, [(TWO - 2, 0), (TWO, -9)])  # makes way for the guitar
    put("answer", "answer", PIANO - 1, PASSAGE, FAR - 1)
    put("harp", "harp", PIANO - 3, FUTURE, FUTURE + 3, [(HOME + 3, 0), (HOME + 5, 3)])  # it has the tune alone there, over a left hand that was asked to be louder
    put("roll", "roll", PIANO - 3, CLIMB + 4, CLIMB + 7, [(CLIMB + 3, 0), (REST, 0), (REST + .9, -10)])
    put("takes over", "takes over", PIANO - 5, FUTURE + 4, FUTURE + 6, [(FUTURE + 2, -20), (FUTURE + 4, -4), (FUTURE + 5, 0)])
    put("lead", "lead", PIANO - 1, CLIMB + 4, CLIMB + 6, [(CLIMB + 4, 0), (CLIMB + 5.5, 2), (REST, -1), (REST + .8, -40)])

    # strings
    share = lambda a, b: 10 ** np.interp((np.arange(a, b) / SR - Loop.LEAD) / ch.BAR + 1, [m for m, _ in SYNTH], [np.log10(s) for _, s in SYNTH])[:, None]
    bowed, synth = spans.Curve(lambda a, b: np.sqrt(1 - share(a, b))), spans.Curve(lambda a, b: np.sqrt(share(a, b)))

    def section(st):
        bow, syn = loaded(st + "-bow"), loaded(st + "-synth")
        return bow * bowed + syn * db(bow.lufs() - syn.lufs()) * synth
    under = dict(vn=-5, va=-6, vc=-4, cb=-8)
    for st in STRINGS:
        put(st, lambda st=st: section(st), PIANO + under[st], PAST, OPEN - 1,
            [(1, -34), (1.3, -20), (2, -9), (3, 1), (4, 0), (CLIMB - 3, 0), (CLIMB - .05, 4), (CLIMB, -2), (CLIMB + 1, -1.5), (CLIMB + 3.7, 3), (CLIMB + 6, 2), (REST, 0), (REST + .85, -45), (REST + 1, -80),
            (AGAIN - 1.01, -80), (AGAIN - 1, -30), (AGAIN, -6), (AGAIN + 1, 0), (SEQ - .5, 0), (SEQ + .5, -10), (SEQ + 1.4, -36), (SEQ + 1.5, -80),
            (MEMORY - 2.01, -80), (MEMORY - 2, -10), (MEMORY - 1, -4), (MEMORY, -3), (MEMORY + 1, 0), (MEMORY + 6, 0), (ALL - .05, 5), (ALL + .3, 0), (ALL + 4, 0), (ALL + 5, 2), (ALL + 8, 1), (HOME, 0), (END + 1, 0), (END + 2, -14)],  # they thin out under the harp's last note
            *([[(4.5, 0), (5, -3), (OPEN - 1, -3), (OPEN + 1, -2), (FUTURE, 0)]] if st == "vn" else []))  # his tune was hardly heard under them

    # guitars
    warm = lambda s: s.eq(*guitar_eq.WARM["2-warmer"])  # "2. Warmer that's the one I want"
    put("low guitar", lambda: warm(loaded("low")), PIANO + 4, PAST + 2, OPEN - 1)
    put("strums", lambda: warm(loaded("strums")), -30, TWO - 1, TWO - 1)

    @job
    def guitars_dream():
        layers = {k: played(k) for k in ("opening", "tune", "land")}
        _, k, _ = au.on_beat((layers["opening"] + layers["tune"])[:, 2:], L["guitar tune"], 0)
        for name, side, loud, curve in (("guitar", slice(2, 4), -28.1, [(TWO, -3), (TWO + 1, 0), (PASSAGE - 2, 0), (PASSAGE, -4)]), ("guitar low", slice(0, 2), -27.5, [(TWO, -4), (TWO + 1, 0), (PASSAGE - 2, 0), (PASSAGE, -5)])):
            y = heard(sum(y[:, side] for y in layers.values()))
            y = warm(spans.Sound(y.start - k, y.y))
            x[name] = y * db(loud - level(y, TWO + 1, PASSAGE - 3)) * gain(*curve)
    # it plays nine semitones higher than the opening's, so the same tone takes more
    put("guitar again", lambda: warm(loaded("guitar warm")).eq(("lowshelf", 220, .7, 2), ("highshelf", 700, .7, -5)), PIANO + 1, AGAIN, SEQ - 1)
    put("driving guitar", lambda: warm(loaded("drive")), -29, ALL, ALL + 7, [(ALL + 8, 0), (ALL + 9.5, -9)])

    # the synth has both hands of the guitar's dream
    @job
    def synth_hands():
        fives, threes = loaded("synth5") * [1, .7], loaded("synth3") * [.7, 1]
        threes = threes * db(level(fives, TWO, TWO + 7) - level(threes, TWO, TWO + 7))
        both = fives * gain((TWO + 3.5, 0), (TWO + 4.5, -4)), threes * gain((TWO + 3.5, -4), (TWO + 4.5, 0))
        g = db(-28.7 - level(both[0] + both[1], TWO + 1, TWO + 7))
        for name, y in zip(("synth low", "synth high"), both):
            x[name] = y * g * gain((TWO, -7), (TWO + 1.5, 0), (PASSAGE - 3, 0), (PASSAGE, -15))

    # who sings
    put("horn", "horn", -29.9, SUNG + 1, TWO - 1)
    put("horn again", "horn again", PIANO + 1, AGAIN, SEQ - 2)
    put("horn big", "horn big", -27.1, ALL, ALL + 6, [(ALL + 7.9, 0), (ALL + 8.2, 4), (ALL + 9.8, 4), (ALL + 10, -1), (ALL + 10.9, -1), (ALL + 11.1, 1), (ALL + 11.7, -2), *([(HOME, -3), (HOME + .5, -16), (HOME + .7, -40)] if HOLD else [(HOME + .4, -40)])])
    def four(which, at):
        out = []
        for i in range(4):
            for y in (loaded(f"{which}{i}-bow"), loaded(f"{which}{i}-synth")):
                out.append(y * db(-30 - level(y, at + 4, at + 7)))
        return sum(out[1:], out[0])
    put("early strings", lambda: four("early", SEQ), -34, SEQ + 5, SEQ + 7, [(SEQ, -7), (SEQ + 2, -2), (SEQ + 4, 0), (MEET, 0), (MEMORY, -16)])
    put("section", lambda: four("section", ALL), -32.6, ALL + 5, ALL + 7, [(ALL, -10), (ALL + 2, -6), (ALL + 4, -2), (ALL + 6, 0), (ALL + 7.9, 1), (ALL + 9, -12), (ALL + 9.3, -40)])
    put("viola behind", lambda: loaded("viola").eq(("highshelf", 2500, .7, -7), ("peak", 1100, 1.0, -2)).eq(("highshelf", 1600, .7, -6)), -35.5, SUNG + 1, TWO - 1)

    # the kick's rhythm on synths, in the first two dreams
    inside = [(q, force, dub) for q, force, dub in HITS if beat0(BARE) <= q < beat0(PASSAGE)]
    his = lambda m: 25 + (m - BARE) % 2 if m < SUNG else 27 + (m - SUNG) % 8 if m < PASSAGE - 2 else 35 + m - (PASSAGE - 2)
    chords = [note(m, 0, k, 2 * 4) for m in range(BARE, PASSAGE, 2) for k in pulse.NOTES[max(q for q in pulse.NOTES if q <= his(m))].split()]
    chords += flat([n for n in L["vc"] if beat0(BARE) <= n.onset < beat0(PASSAGE)])

    @job
    def warbling():
        a, b = (round((m - 1) * ch.BAR * SR) for m in (BARE - 1, PASSAGE + 3))
        near = warble.struck(np.arange(a, b) / SR - Loop.LEAD, [(float(q) * BEAT, .85 if dub else 1) for q, _, dub in inside])
        pad = f.kept("journey3-warble", chords, c.size, lambda: c.fit(warble.pad(chords, c.size, .7)))[a:b]
        close, far = (spans.Sound(a, y) for y in warble.moved(np.asarray(pad, float), near))
        g = db(-31.2 - level(close, SUNG, TWO - 1))
        for name, y in (("warble", close), ("distant", far)):
            x[name] = y * g * gain((BARE - .01, -80), (BARE, -16), (SUNG, 0), (TWO, 0), (TWO + 1, -3), (PASSAGE - 3.5, -3), (PASSAGE, -22), (PASSAGE + .8, -50), (PASSAGE + .9, -80))

    class Hits:
        hits = [(F(his(int(q // 4) + 1) - 1) * 4 + F(q) % 4, force, dub) for q, force, dub in inside if q >= beat0(TWO + 4)]
        when = staticmethod(lambda at: Loop.LEAD + float(at - (his(TWO + 4) - 1) * 4 + beat0(TWO + 4)) * BEAT)
    put("pulse", lambda: heard(pulse.pulse(Hits, c.size)), -29.5, TWO + 5, TWO + 7, [(TWO + 4, -12), (TWO + 6, 0), (PASSAGE - 3, 0), (PASSAGE, -20)])
    rings = lambda ns: lambda: heard(pulse.ring([(Loop.LEAD + float(n.onset) * BEAT, n.name, n.vel / 50) for n in ns], c.size))
    put("dry pulse", rings(L["pulse"]), -31, SEQ + 1, SEQ + 3, [(SEQ, -11), (SEQ + 3, -8), (MEET - .5, -8), (MEET + 1, -17), (MEMORY, -34)])
    put("dry pulse before", rings(L["pulse before"]), -34, PLUCKS, AGAIN - 1, [(PLUCKS, -6), (PLUCKS + 1, 0), (AGAIN - .5, 0), (AGAIN, -8)])

    # the dry dream
    for k, five, three in (("piano", -36.6, -38.6), ("plucks", -32, None), ("sequencer", -31, -33)):
        a, b = {"piano": (DRY, PLUCKS - 1), "plucks": (PLUCKS, AGAIN - 1), "sequencer": (SEQ, MEMORY - 1)}[k]
        # the piano is under the plucked cellos; "the instruments are the correct volume relative to each other, but overall it needs to be louder"
        curve = {"piano": [(DRY, 0)], "plucks": [(PLUCKS, 0)], "sequencer": [(SEQ, -8), (SEQ + 3, -4), (MEET - .5, -4), (MEET + 1, -13), (MEMORY, -30)]}[k]
        put(f"dry {k}5", lambda k=k: loaded(f"dry {k}5") * [1, .75], five, a, b, curve)
        if three:
            put(f"dry {k}3", lambda k=k: loaded(f"dry {k}3") * [.75, 1], three, a, b, curve)
    put("dry rhythm", "rhythm", -25, ALL, ALL + 7, [(ALL, -3), (ALL + 1, 0)])  # 4 dB up from the clip: "cellos but needs to be louder"
    put("dry bass", "dry bass", -38, DRY, PLUCKS - 1)
    put("dry pizz", "pizz", -27, DRY, PLUCKS - 1)

    @job
    def heartbeat():
        beats = lambda hits: heard(real_kick.played("pedal", [(Loop.LEAD + float(q) * BEAT, force, dub) for q, force, dub in hits], c.size))
        x["kick"] = beats(HITS) * db(KICK - level(beats(CLOCK), PAST, OPEN - 1)) * gain(
            (9, -26), (11, -12), (13, -6), (FUTURE, 0), (BARE, 0), (BARE + 1, -3), (BARE + 2, -3), (BARE + 3, -7), (PASSAGE, -7), (PASSAGE + 1, -4), (CLIMB - 3, -4), (CLIMB, 0), (REST, -1), (DRY, -3),
            (AGAIN + 1, -3), (SEQ - 1, -3), (SEQ + 1, -10), (MEET - .5, -10), (MEMORY - .1, -36), (MEMORY + 2, -20), (MEMORY + 6, -13), (ALL - .1, -5), (ALL + 8, -5), (ALL + 9, -11), (HOME - .3, -11), (HOME + .5, 0))
    spans.together(jobs)

    # rooms
    kick, distant = x.pop("kick"), x.pop("distant")
    small = {k for k in x if k.startswith("dry")}
    wet = spans.plates({k: y for k, y in x.items() if k not in small} | {"distant": distant}, c.size, decay_s=2.6, predelay_ms=30, hp_hz=200)
    much = {"viola behind": .6, "driving guitar": .1, "horn big": .35, "section": .35, "early strings": .35}
    x = spans.together({k: (lambda k=k, y=y: spans.room(y, .1, .5) if k in small else y + wet[k] * much.get(k, .26)) for k, y in x.items()})
    x["warble"] = x["warble"] + wet["distant"] * .5
    x["kick"] = kick
    # the big dream is the top of the piece, not the climb: everything together, so no balance changes
    whole = gain((CLIMB + 1, 0), (CLIMB + 3, -1), (REST - 1, -1), (REST, 0), (ALL + 2, 0), (ALL + 6, 1), (ALL + 8, 1), (ALL + 9, 0))
    return {k: y * whole for k, y in x.items()}


WHOSE = {"piano": ("rh", "rh memory", "lh", "answer", "fives", "threes", "dry piano5", "dry piano3", "dry bass"), "hn": ("horn", "horn again", "horn big"), "solo viola": ("viola behind",),
         "gtr": ("low guitar", "strums", "guitar", "guitar low", "guitar again", "driving guitar"), "harp": ("harp", "roll"),
         "synth high": ("takes over", "lead", "synth high", "dry sequencer3"), "synth low": ("synth low", "dry sequencer5"), "beat": ("warble", "pulse", "dry pulse", "dry pulse before"),
         "kick": ("kick",), "vc": ("vc", "dry plucks5", "dry pizz", "dry rhythm"), "vn": ("vn", "section", "early strings"), "va": ("va",), "cb": ("cb",)}


# measure: what he asked for, and what was done; printed over the music so that he can listen for it
CHANGED = {
    59: "CHANGED: piano tune rises sooner", 64: "CHANGED: everything 1 dB down, so that 109 is the top", 89: "CHANGED: violas hold one note, no rub",
    95: "CHANGED: the strings settle on G and ring; more strings as the synth fades", 105: "CHANGED: cellos hold D, not F#. Plucked cellos swell with the horn. All grows to 111",
    113: "CHANGED: violins and violas melt away", 120: "CHANGED: harp louder, it has the tune", 126: "CHANGED: strings fade under the harp"}




def score():
    old = dict(INSTRUMENTS)
    INSTRUMENTS.clear()
    INSTRUMENTS.update({k: v for k, v in old.items() if k == "hn"} | j.WRITTEN | {k: v for k, v in old.items() if k not in ("hn", *j.WRITTEN)})
    p = Loop("The long way round: the journey, draft 5", bpm=64, key_sharps=1)
    p.voices = True

    def put(staff, ns, art="sus"):
        p.notes.extend(replace(n, staff=staff, at=p.when(n.onset), secs=n.secs or float(n.dur) * BEAT, art=art, key=None) for n in ns)
    dr = L["dry"]
    put("rh", L["rh"] + L["answer"] + L["threes"] + dr["piano3"])
    put("lh", L["lh"] + L["fives"] + dr["piano5"] + L["dry bass"])
    put("vc", L["pizz"] + L["rhythm"], "pizz")
    put("beat", L["pulse before"] + L["pulse"])
    for i in range(4):
        put("vn" if i < 2 else "va", L[f"section{i}"] + L[f"early{i}"])
    put("harp", L["harp"] + L["roll"])
    put("synth high", L["takes over"] + L["lead"] + L["synth3"] + dr["sequencer3"])
    put("synth low", L["synth5"] + dr["sequencer5"])
    put("hn", L["horn"] + L["horn again"] + L["horn big"])
    put("solo viola", L["viola"])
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
    xml = p.save_score(SHOWN)
    labels = {k: "Piano" if k == "piano" else INSTRUMENTS[k].label for k in WHOSE}
    levels = RENDERS / ".muse" / "full" / "journey5-levels.npz"
    if levels.exists():  # dynamics and hairpins, from how loud each part was the last time it was mixed
        z, half = np.load(levels), ch.BAR / 2
        whole = {k: 10 * np.log10(sum(10 ** (z[n] / 10) for n in ns if n in z.files) + 1e-12) for k, ns in WHOSE.items()}
        at = lambda h: int((h * half + Loop.LEAD) * 10)  # one level every 0.1 s
        markings.mark(xml, {labels[k]: [np.percentile(x[at(h):at(h + 1)], 80) for h in range(BARS * 2)] for k, x in whole.items()})
    return xml


if __name__ == "__main__" and "clip" in sys.argv:
    first, last, name = sys.argv[2:]
    a, b = round((int(first) - 1) * ch.BAR * SR), round((int(last) * ch.BAR + 1) * SR)
    x = mixed()
    for k in ("ALL", *x):
        print(f"{k:16}", *(f"{level(x[k], m, m):6.1f}" if k != "ALL" else f"{m:6}" for m in range(int(first), int(last) + 1)))
    y = sum((s.cut(a, b) for s in x.values()), np.zeros((b - a, 2)))
    y = match_lufs(y * np.minimum(1, np.minimum(np.arange(b - a) / 960, np.arange(b - a)[::-1] / SR))[:, None], -20)
    write_wav(RENDERS / "27-howto-music" / f"choice-{name}.wav", limiter(y), norm=False)
    sys.exit()
if __name__ == "__main__" and "plan" not in sys.argv:
    if "score" in sys.argv:
        print(score().name)
        sys.exit()
    x = mixed()
    fade = spans.Curve(lambda a, b: (np.minimum(1, np.arange(c.size - a, c.size - b, -1) / (3 * SR)).clip(0) * np.minimum(1, np.arange(a, b) / 96))[:, None])
    y = match_lufs(spans.total(x.values(), c.size) * fade.at(0, c.size), -20)
    y = limiter(y)  # only the heartbeat's strongest hits reach it, for about a tenth of a second each
    write_wav(RENDERS / f"{SHOWN}.wav", y, norm=False)
    print(f"{c.size / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}; unassigned: {set(x) - {k for ks in WHOSE.values() for k in ks}}", flush=True)

    def loudness(s):
        out = np.full(c.size // spans.BLOCK + 1, -100.)
        z = np.asarray(co.loudness(np.pad(s.y, ((0, SR // 2), (0, 0))), .4))[::spans.BLOCK]
        n = min(len(z), len(out) - s.start // spans.BLOCK)
        out[s.start // spans.BLOCK:][:n] = z[:n]
        return out
    jobs = {k: (lambda s=s: loudness(s)) for k, s in x.items()} | {"ALL": lambda: loudness(spans.Sound(0, y))}
    np.savez(RENDERS / ".muse" / "full" / "journey5-levels.npz", **spans.together(jobs))  # every 0.1 s
    print(score().name, flush=True)  # names the instruments, so before the solos
    save_solos(SHOWN, spans.together({st: (lambda ks=ks: spans.total([x[k] * fade for k in ks], c.size)) for st, ks in WHOSE.items()}))
