r"""The whole piece, draft 2: Kyle's notes on draft 1 (README, "Kyle's notes on draft 1") and his picks from `choices.py`.

New: a quiet beginning, a bar of rest before the dry dream, and the first tune over 21c's chords before the big one, with the coming-home gesture
(three notes falling, a leap back up) in its gaps. That gesture is hinted at three times before its tune arrives whole.
No section is turned up: a part's level is set once, and the size of a moment is how many play.

    .venv\Scripts\python projects\27-howto-music\journey_2.py [plan | score | record NAMES]

`record` plays only those layers and keeps them, so several can be played side by side.
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
import soundfile as sf

import choices as ch  # reads draft 1's plan, so before it is changed below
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

SHOWN = "Short scores for Kyle/00 - The journey, draft 2"
OTHER = -9  # a stretch with no bars of anyone's: what plays there is written below
j.FORM = [("Before", "", OTHER, OTHER + 1, "before"), ("The past", "his", 1, 8, ""), ("Opening up", "his", 9, 16, ""), ("The future", "his", 17, 24, ""),
          ("The rhythm alone", "his", 25, 26, "bare"), ("The dream gathers", "his", 25, 26, "one"), ("", "his", 27, 34, "one"),
          ("The dream on guitar", "his", 27, 34, "two"), ("", "his", 35, 36, "leave"),
          ("21c's passage", "21c", 9, 14, "21c"), ("The first tune, far from home", "21c", 15, 20, ""), ("", "his", 8, 8, ""),
          ("The climb again", "his", 9, 16, "climb"), ("Rest", "", OTHER, OTHER, "rest"),
          ("The dream dry: piano", "his", 27, 30, "dry piano"), ("cellos and marimba", "his", 31, 34, "dry plucks"),
          ("The future, again", "his", 17, 24, "again"), ("The dream dry: sequencer", "his", 27, 34, "dry sequencer"),
          ("The first tune, remembered", "21c", 15, 22, "memory"),  # "touchingly beautiful ... I don't think that ever comes back": now at home, in G
          ("The strings build, again", "21c", 11, 14, "21c"),  # "absolutely beautiful, and I don't think we ever repeat it": a third higher, into G
          ("The dream, everything", "his", 27, 34, "all"), ("", "his", 35, 38, "leave"),
          ("Coming home", "his", 39, 46, ""), ("Ending", "his", 47, 48, "")]
SPANS, BARS = j.plan()
at_name = {name: bar + 1 for name, *_, bar in SPANS if name}
PAST, OPEN, FUTURE, BARE, ONE, TWO, PASSAGE, FAR, CLIMB, REST, DRY, PLUCKS, AGAIN, SEQ, MEMORY, BUILD, ALL, HOME, END = (
    at_name[k] for k in ("The past", "Opening up", "The future", "The rhythm alone", "The dream gathers", "The dream on guitar", "21c's passage", "The first tune, far from home",
                         "The climb again", "Rest", "The dream dry: piano", "cellos and marimba", "The future, again", "The dream dry: sequencer", "The first tune, remembered", "The strings build, again", "The dream, everything", "Coming home", "Ending"))
SUNG = ONE + 2  # his 27, where the tune starts
# how much of the strings is synth: nobody should notice it arrive
SYNTH = [(OPEN, 0), (OPEN + 4, .12), (FUTURE, .45), (FUTURE + 4, .95), (BARE, .95), (SUNG, .5), (PASSAGE - 1, .5), (PASSAGE + 5, .3), (CLIMB, .1), (REST, 0),
         (MEMORY + 8, 0), (ALL + 4, .3), (HOME - 2, .3), (HOME + 6, 0)]
# loudness of draft 1's parts where he liked them, LUFS in its mix; the kick is his and everything stands against it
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
    # "it really starts to build into something ... but then it's dropped": his triplets start two bars sooner, grow, run upward,
    # and then the climb begins with only a bass note under its tune
    for m, row in ((CLIMB - 3, "bb1 g2 bb2 eb3 g3 eb3 bb2 eb3 g3 eb3 bb2 g2"), (CLIMB - 2, "a1 g2 c3 eb3 g3 eb3 c3 eb3 g3 eb3 c3 g2"), (CLIMB - 1, "d2 a2 c3 f#3 a3 f#3 f#3 a3 c4 eb4 f#4 a4")):
        L["lh"] = without(L["lh"], m, m + 1) + [note(m, F(i, 3), k, F(1, 3), 40 + 4 * (m - CLIMB + 3) + i // 2 + (4 if i == 0 else 0), rings=4 - i / 3) for i, k in enumerate(row.split())]
    L["lh"] = [n for n in L["lh"] if not beat0(CLIMB) < n.onset < beat0(CLIMB + 1)]
    # harp: his tune to bar 20; two hints; three; the climb's roll an octave up, its run leading into it; the last note whole
    lead = during(harp, FUTURE + 4, FUTURE + 7)
    L["harp"] = [c.on(n, n.onset) for n in without(harp, FUTURE + 4, FUTURE + 7)]
    last = max(L["harp"], key=lambda n: n.onset)
    L["harp"][L["harp"].index(last)] = replace(last, dur=F(4), secs=9.0)
    L["hints"] = octave(gesture(PASSAGE + 1, "d5", "b4", "g4", 0) + gesture(PASSAGE + 1, "e5", "b4", "g4", 2)
                        + gesture(MEMORY, "d5", "b4", "g4") + gesture(MEMORY + 2, "e5", "b4", "g4") + gesture(MEMORY + 3, "c5", "g4", "eb4"), 1)
    L["roll"] = [note(CLIMB + 3, at, k, n, 40 + int((at - 2) * 8), rings=2) for at, ks, n, _ in read(climb.UP) for k in ks]
    for b, row in enumerate(climb.ROLL):
        ks = octave([note(1, 0, k, 1) for k in row.split()], 1)
        L["roll"] += [note(CLIMB + 4 + b, F(i, 2), ks[(i + 3) % 8].name, F(1, 2), 46 if i in (0, 1) else 42, rings=2 if b < 3 else 4) for i in range(8)]
    # the warm synth: his bars 20 to 23 of the harp's tune, and the climb
    L["takes over"] = [replace(n, dur=n.dur, secs=None, vel=56) for n in during(harp, FUTURE + 3, FUTURE + 4) + lead]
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
                   "into": ([[note(TWO - 2, 0, "a2", 4), note(TWO - 1, 0, "a2", 4)], [note(TWO - 1, 2, "e3", 2), note(TWO - 1, 3, "g3", 1)], [], [], []], .02)}
    L["guitar tune"] = [n for n, _ in tune]
    # the low guitar in the past: his left hand, and where it comes to rest
    low_guitar.BARS = 8
    L["low"] = [note(PAST + b, at, k, F(1, 3)) for b, row in enumerate(low_guitar.his_left_hand()) if b >= 2 for at, k in row]
    L["low land"] = [[note(OPEN, 0, k, 4)] for k in "g2 b2 d3 g3 b3".split()]
    # who sings the dream
    sung = au.down(parts["viola"])
    L["horn"] = ch.phrased(during(sung, SUNG, TWO))
    big = during(sung, ALL, HOME)
    quick = [n for n in big if n.dur == F(1, 4)]
    big = [n for n in big if n not in quick and n.onset != beat0(ALL + 9)]
    big = [replace(n, dur=F(8)) if n.onset == beat0(ALL + 8) else n for n in big]
    big[-1] = replace(big[-1], dur=F(6))
    line2 = ch.phrased(big)
    line2 = [replace(n, dur=F(8)) if n.onset == beat0(ALL + 8) else n for n in line2]
    L["viola"] = ch.phrased(during(sung, SUNG, TWO)) + line2
    L["horn low"] = [n for n in line(vd.HORN, ALL) if n.onset >= beat0(ALL + 4)]
    # the guitar drives: chords on the kick's main hits, two strings on the ones that follow
    grips = ch.GRIPS | {35: "a2 d3 g3 c4"}
    drive = [(F(q), dub) for q, _, dub in hits if beat0(ALL) <= q < beat0(ALL + 10)]
    full, light = [[] for _ in range(4)], [[] for _ in range(4)]
    for i, (q, dub) in enumerate(drive):
        bar = 27 + int(q // 4) + 1 - ALL
        grip = grips[max(b for b in grips if b <= bar)].split()
        length = min(drive[i + 1][0] - q, F(1)) if i + 1 < len(drive) else F(1)
        for s, k in enumerate(grip if not dub else grip[:3]):
            (light if dub else full)[s].append(replace(note(1, 0, k, length), onset=q, at=Loop.LEAD + float(q) * BEAT))
    for s, k in enumerate(grips[35].split()):
        full[s].append(note(ALL + 10, 0, k, 8))
    L["drive"], L["drive light"], L["quick"] = full, light, quick
    # the dry dream
    L["dry"] = {k: parts[k] for k in ("piano5", "piano3", "plucks5", "plucks3", "sequencer5", "sequencer3")}
    L["dry tune"] = parts["uprighttune"] + during(parts["marimbatune"], PLUCKS, AGAIN)
    L["dry bass"] = during(parts["drybass"], DRY, PLUCKS)
    lows = {int(n.onset // 4) + 1: n for n in parts["drybass"]}
    # no kick before, in the rest, or in the memory until its last two bars
    silent = lambda q: q < beat0(PAST) or beat0(CLIMB) <= q < beat0(CLIMB + 1) or beat0(REST) <= q < beat0(DRY) or beat0(MEMORY) <= q < beat0(MEMORY + 6)
    hits = sorted((q, force, dub) for q, force, dub in hits if not silent(q))
    L["on the kick"] = [c.on(lows[int(q // 4) + 1], q, vel=44 if dub else 52) for q, _, dub in hits if beat0(PLUCKS) <= q < beat0(AGAIN) or beat0(SEQ) <= q < beat0(MEMORY)]
    return {k: sorted(v, key=lambda n: n.onset) if v and isinstance(v, list) and not isinstance(v[0], list) else v for k, v in L.items()}, hits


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


# the sequencer's sustain pedal: until which beat a note struck on `b` is held. "If we do this it needs to be the focus,
# another melody on top is too much", so nothing else has a tune there
PEDALS = {"quarter on, quarter off": lambda b: b // 2 * 2 + 1 if b % 2 < 1 - 1e-6 else b, "every quarter": lambda b: b // 1 + .5 if b % 1 < .5 - 1e-6 else b}
PEDAL = "quarter on, quarter off"


def dry_hand(side, k):
    n = 5 if side == "5" else 3
    ns = [replace(m, vel=54 if i % n == 0 else 44) for i, m in enumerate(sorted(L["dry"][k + side], key=lambda m: m.onset))]
    dry.SIZE = c.size
    if k == "piano":
        x = f.keys(dry.short(ns, .09), 64, "Piano")
    elif k == "plucks":
        x = dry.plucks(ns) if side == "5" else dry.marimba(ns)
    else:
        return ch.pedalled(c, ns, 1500 if side == "5" else 2600, PEDALS[PEDAL])
    return on_dry_beat(x, ns)


def harp(ns):
    p = Loop("", bpm=64)
    p.notes = [replace(n, staff="harp") for n in ns]
    return by_staff(p.stems())["harp"]


def past_guitar():
    x = low_guitar.guitar("Acoustic Nylon")
    return c.fit(np.pad(x, ((round((PAST - 1) * ch.BAR * SR), 0), (0, 0))))


def drive(strings):
    x = ch.strum(c, strings, .008)
    return on_dry_beat(x[0] + x[1], strings[0])


PLAYERS = {
    "rh": lambda: tt.soft_piano(L["rh"], 64), "lh": lambda: tt.soft_piano(L["lh"], 64), "answer": lambda: tt.soft_piano(L["answer"], 64),
    "fives": lambda: delay(tt.soft_piano(L["fives"], 64), 1.5 * BEAT / 4, feedback=.45, mix=.22), "threes": lambda: delay(tt.soft_piano(L["threes"], 64), 1.5 * BEAT / 4, feedback=.45, mix=.22),
    "harp": lambda: harp(L["harp"]), "hints": lambda: harp(L["hints"]), "roll": lambda: harp(L["roll"]),
    "takes over": lambda: from0(hybrid.voice(flat(L["takes over"]), 64, .3, width=.3)), "lead": lambda: from0(hybrid.voice(flat(L["lead"]), 64, .35, width=.3)),
    "synth5": lambda: from0(hybrid.voice(flat(L["synth5"]), 64, .22, width=.3)), "synth3": lambda: from0(hybrid.voice(flat(L["synth3"]), 64, .5, width=.3)),
    "low": past_guitar, "low land": lambda: strummed(L["low land"], .05),
    "opening": lambda: strummed(*L["guitar"]["opening"]), "tune": lambda: strummed(*L["guitar"]["tune"]), "land": lambda: strummed(*L["guitar"]["land"]), "into": lambda: strummed(*L["guitar"]["into"]),
    "horn": lambda: ch.bowed(c, L["horn"], "horn"), "viola": lambda: ch.bowed(c, L["viola"], "solo"), "horn low": lambda: ch.bowed(c, L["horn low"], "horn"),
    "horn again": lambda: ch.bowed(c, L["horn again"], "horn"),
    "guitar again": lambda: on_dry_beat(muse_guitar.play([replace(n, at=None) for n in L["guitar again"]], 64, sound="Acoustic Nylon"), L["guitar again"]),
    "drive": lambda: drive(L["drive"]), "drive light": lambda: drive(L["drive light"]), "quick": lambda: drive([L["quick"], [], [], []]),
    **{f"dry {k}{side}": (lambda k=k, side=side: dry_hand(side, k)) for k in ("piano", "plucks", "sequencer") for side in "53"},
    "dry tune": lambda: on_dry_beat(f.keys([replace(n, secs=min(float(n.dur) * BEAT * .9, 1.2)) for n in L["dry tune"]], 64, "Upright Piano"), L["dry tune"]),
    "dry bass": lambda: on_dry_beat(f.keys(dry.short(L["dry bass"], .5), 64, "Piano"), L["dry bass"]),
    "kick low": lambda: on_dry_beat(f.keys(dry.short(L["on the kick"], .2), 64, "Piano"), L["on the kick"]),
    "kick high": lambda: on_dry_beat(f.keys(dry.short(octave(L["on the kick"], 1), .2), 64, "Piano"), L["on the kick"]),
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
    ns = L[name]
    return [n for s in ns for n in s] if ns and isinstance(ns[0], list) else ns


def played(name):
    x = f.kept("journey2-" + name + (" " + PEDAL if "sequencer" in name else ""), notes_of(name), c.size, lambda: (lambda x: x if x.shape[1] == 4 else c.fit(x))(np.asarray(PLAYERS[name](), float)))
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

    # pianos: one gain for both hands, his right hand a touch up; its two sides brought closer, which is where the A swirled
    rh, lh = played("rh") * db(f.RIGHT), played("lh")
    mid = rh.mean(axis=1, keepdims=True)
    rh = mid + .4 * (rh - mid)
    g = db(PIANO - c.level(rh + lh, PAST, OPEN - 1))
    x["rh"] = rh * g * c.gain((2, -3), (2.95, -3), (3, 0), (CLIMB - .5, 0), (CLIMB, 3), (REST - .5, 3), (REST, 0))
    x["lh"] = lh * g * c.gain((2, -6), (2.95, -3), (3, 0), (HOME + 4.9, 0), (HOME + 5, 2), (END - .1, 4), (END, 0))  # its last build: "just a tad too quiet here"
    level = PIANO
    for k, under in (("fives", -3), ("threes", -4)):
        put(k, played(k), level + under - 1, SUNG, TWO - 1)
        x[k] = x[k] * c.gain((BUILD - .1, 0), (BUILD, -10), (ALL, -2), (ALL + 1, 0))
    put("answer", played("answer"), level - 1, PASSAGE, FAR - 1)
    put("harp", played("harp"), level - 3, FUTURE, FUTURE + 3)
    put("hints", played("hints"), level - 4, MEMORY, MEMORY + 3)
    put("roll", played("roll"), level + 2, CLIMB + 4, CLIMB + 7, (CLIMB + 3, 0), (REST, 0), (REST + .9, -10))
    put("takes over", played("takes over"), level - 3, FUTURE + 4, FUTURE + 6, (FUTURE + 3, -14), (FUTURE + 4, -2), (FUTURE + 4.5, 0))
    put("lead", played("lead"), level - 1, CLIMB + 4, CLIMB + 6, (CLIMB + 4, 0), (CLIMB + 5.5, 2), (REST, -1), (REST + .8, -40))

    # strings
    mix = np.interp((np.arange(c.size) / SR - Loop.LEAD) / ch.BAR + 1, *zip(*SYNTH))[:, None]
    under = dict(vn=-5, va=-6, vc=-4, cb=-8)
    for st in STRINGS:
        bow, syn = played(st + "-bow"), played(st + "-synth")
        syn = syn * db(lufs(bow) - lufs(syn))
        put(st, bow * np.sqrt(1 - mix) + syn * np.sqrt(mix), level + under[st], PAST, OPEN - 1,
            (1, -34), (1.3, -20), (2, -9), (3, 1), (4, 0), (CLIMB - 3, 0), (CLIMB - .05, 4), (CLIMB, -5), (CLIMB + 1, -4), (CLIMB + 3.7, 1), (CLIMB + 6, 1), (REST, 0), (REST + .85, -45), (REST + 1, -80), (AGAIN - .05, -80), (AGAIN, 0), (SEQ - .1, 0), (SEQ + .4, -40), (SEQ + .5, -80),
            (MEMORY - .05, -80), (MEMORY, 0), (ALL, -1), (HOME - 1, -1), (HOME, 0))

    # guitars
    x["low guitar"] = played("low")
    put("low guitar", x["low guitar"], level + 1, PAST + 2, OPEN - 1, (PAST + 1.9, -80), (PAST + 2, -5), (PAST + 3, 0), (OPEN - .02, 0), (OPEN + .3, -80))
    lands = played("low land")
    put("low guitar lands", lands[:, :2] + lands[:, 2:], level + 1, OPEN, OPEN)
    layers = {k: played(k) for k in ("opening", "tune", "land", "into")}
    _, k, _ = au.on_beat((layers["opening"] + layers["tune"])[:, 2:], L["guitar tune"], 0)
    move = lambda y: c.fit(y[k:] if k > 0 else np.pad(y, ((-k, 0), (0, 0))))
    put("guitar", move(sum(y[:, 2:] for y in layers.values())), -28.1, TWO + 1, PASSAGE - 3, (TWO, -3), (TWO + 1, 0), (PASSAGE - 2, 0), (PASSAGE, -4))
    put("guitar low", move(sum(y[:, :2] for y in layers.values())), -27.5, TWO + 1, PASSAGE - 3, (TWO - 2, -14), (TWO - 1, -10), (TWO, -4), (TWO + 1, 0), (PASSAGE - 2, 0), (PASSAGE, -5))
    put("guitar again", played("guitar again"), level + 1, AGAIN, SEQ - 1)
    main, after, quick = played("drive"), played("drive light"), played("quick")
    peak = lambda y: np.percentile(co.loudness(y[round((ALL - 1) * ch.BAR * SR):round((ALL + 9) * ch.BAR * SR)], .05), 97)
    after = after * db(peak(main) - 1 - peak(after))  # "not loud enough, they're not heard"
    quick = quick * db(peak(main) + 1 - peak(quick))
    put("driving guitar", main + after + quick, -30, ALL, ALL + 7, (ALL, -3), (ALL + 2, 0), (ALL + 10, 0), (ALL + 10.2, -3))

    # the synth has both hands of the guitar's dream
    fives, threes = played("synth5") * [1, .7], played("synth3") * [.7, 1]
    threes = threes * db(c.level(fives, TWO, TWO + 7) - c.level(threes, TWO, TWO + 7))
    both = fives * c.gain((TWO + 3.5, 0), (TWO + 4.5, -4)), threes * c.gain((TWO + 3.5, -4), (TWO + 4.5, 0))
    g = db(-28.7 - c.level(both[0] + both[1], TWO + 1, TWO + 7)) * c.gain((PASSAGE - 2, 0), (PASSAGE, -8))
    x["synth low"], x["synth high"] = both[0] * g, both[1] * g

    # who sings
    put("horn", played("horn"), -29.9, SUNG + 1, TWO - 1)
    put("horn again", played("horn again"), level + 1, AGAIN, SEQ - 2)
    put("horn low", played("horn low"), -34, ALL + 4, ALL + 7)
    viola = eq_stereo(played("viola"), ("highshelf", 2500, .7, -7), ("peak", 1100, 1.0, -2))
    far = eq_stereo(viola, ("highshelf", 1600, .7, -6))
    here = c.gain((ALL - .5, -80), (ALL - .1, 0))
    put("viola", viola * here, -30.1, ALL, ALL + 7, (ALL + 8, 0), (ALL + 9, 2), (ALL + 9.9, -2), (ALL + 11.5, 0), (HOME, -4), (HOME + .5, -20))
    put("viola behind", far * c.gain((ALL - 1, 0), (ALL - .5, -80)), -35.5, SUNG + 1, TWO - 1)

    # the kick's rhythm on synths, in the first two dreams
    inside = [(q, force, dub) for q, force, dub in HITS if beat0(BARE) <= q < beat0(PASSAGE)]
    his = lambda m: 25 + (m - BARE) % 2 if m < SUNG else 27 + (m - SUNG) % 8 if m < PASSAGE - 2 else 35 + m - (PASSAGE - 2)
    chords = [note(m, 0, k, 2 * 4) for m in range(BARE, PASSAGE, 2) for k in pulse.NOTES[max(q for q in pulse.NOTES if q <= his(m))].split()]
    chords += flat([n for n in L["vc"] if beat0(BARE) <= n.onset < beat0(PASSAGE)])
    near = warble.struck(np.arange(c.size) / SR - Loop.LEAD, [(float(q) * BEAT, .85 if dub else 1) for q, _, dub in inside])
    x["warble"], distant = warble.moved(np.asarray(f.kept("journey2-warble", chords, c.size, lambda: c.fit(warble.pad(chords, c.size, .7))), float), near)
    g = db(-31.2 - c.level(x["warble"], SUNG, TWO - 1)) * c.gain((BARE, -80), (BARE + .9, -80), (BARE + 2, 0), (TWO, 0), (TWO + 1, -3), (PASSAGE - 2, -3), (PASSAGE, -14), (PASSAGE + .5, -80))
    x["warble"], distant = x["warble"] * g, distant * g

    class Hits:
        hits = [(F(his(int(q // 4) + 1) - 1) * 4 + F(q) % 4, force, dub) for q, force, dub in inside if q >= beat0(TWO + 4)]
        when = staticmethod(lambda at: Loop.LEAD + float(at - (his(TWO + 4) - 1) * 4 + beat0(TWO + 4)) * BEAT)
    put("pulse", pulse.pulse(Hits, c.size), -29.5, TWO + 4, TWO + 7)

    # the dry dream
    for k, five, three in (("piano", -36.6, -38.6), ("plucks", -36, -38), ("sequencer", -32, -34)):
        a, b = {"piano": (DRY, PLUCKS - 1), "plucks": (PLUCKS, AGAIN - 1), "sequencer": (SEQ, MEMORY - 1)}[k]
        put(f"dry {k}5", played(f"dry {k}5") * [1, .75], five, a, b)
        put(f"dry {k}3", played(f"dry {k}3") * [.75, 1], three, a, b)
    put("dry tune", played("dry tune"), -31, DRY, AGAIN - 1)
    put("dry bass", played("dry bass"), -38, DRY, PLUCKS - 1)
    low, high = played("kick low"), played("kick high")
    put("dry kick", low * db(lufs(high) - 5 - lufs(low)) + high, -31.5, PLUCKS, MEMORY - 1)

    # rooms
    small = {k for k in x if k.startswith("dry")}
    wet = plate_shares({k: y for k, y in x.items() if k not in small} | {"distant": distant}, decay_s=2.6, predelay_ms=30, hp_hz=200)
    much = {"viola": .45, "viola behind": .6, "driving guitar": .15}
    x = {k: y + much.get(k, .26) * wet[k][:c.size] for k, y in x.items() if k not in small} | j.each(lambda y: room(y, mix=.1, rt60=.5)[:c.size], {k: x[k] for k in small})
    x["warble"] = x["warble"] + .5 * wet["distant"][:c.size]
    kick = real_kick.played("pedal", [(Loop.LEAD + float(q) * BEAT, force, dub) for q, force, dub in HITS], c.size)
    x["kick"] = kick * db(KICK - c.level(kick, PAST, OPEN - 1)) * c.gain(
        (BARE, 0), (BARE + .1, -3), (BARE + 2, -3), (BARE + 3, -7), (PASSAGE, -7), (PASSAGE + 1, -4), (CLIMB - 3, -4), (CLIMB - .1, 0), (CLIMB + 1, -2), (REST, -2), (DRY, -7), (AGAIN - .1, -7), (AGAIN, -3), (SEQ - .1, -3), (SEQ, -7), (MEMORY, -7), (MEMORY + 6, -10), (ALL - .1, -7),
        (ALL, -5), (ALL + 8, -5), (HOME - .1, -7), (HOME, 0))
    return x


WHOSE = {"piano": ("rh", "lh", "answer", "fives", "threes", "dry piano5", "dry piano3", "dry tune", "dry bass", "dry kick"), "hn": ("horn", "horn again", "horn low"), "solo viola": ("viola", "viola behind"),
         "mar": ("dry plucks3",), "gtr": ("low guitar", "low guitar lands", "guitar", "guitar low", "guitar again", "driving guitar"), "harp": ("harp", "hints", "roll"),
         "synth high": ("takes over", "lead", "synth high", "dry sequencer3"), "synth low": ("synth low", "dry sequencer5"), "beat": ("warble", "pulse"),
         "kick": ("kick",), "vc": ("vc", "dry plucks5"), "vn": ("vn",), "va": ("va",), "cb": ("cb",)}


# measure: what he asked for, and what was done; printed over the music so that he can listen for it
CHANGED = {
    1: "NEW: quiet start, a hint of Coming home", 4: "NEW: violins climb D, D sharp, E", 5: "CHANGED: guitar louder, goes on to 11", 9: "CHANGED: piano's A less swirly",
    11: "NEW: guitar lands. Synth strings creep in from here", 23: "CHANGED: warm synth takes the tune, not harp", 31: "CHANGED: horn leads, softer viola behind",
    37: "NEW: low guitar strings build into 39", 39: "CHANGED: no piano, synth has both hands", 41: "CHANGED: low strings, synth and pulse louder", 47: "CHANGED: guitar keeps the tune, not viola", 49: "NEW: guitar resolves to D",
    50: "NEW: two hints of Coming home", 59: "CHANGED: triplets build for three bars", 62: "CHANGED: a real drop", 66: "CHANGED: harp up an octave, louder", 70: "NEW: a bar of rest",
    75: "CHANGED: piano has the tune, low notes on the kick", 79: "NEW: The future returns, horn and guitar", 87: "CHANGED: no tune. The sequencer leads, pedal down and up", 95: "NEW: the gentle piano returns, with three hints",
    103: "NEW: the string build returns", 107: "CHANGED: not turned up, one job each. Guitar drives", 111: "NEW: horn joins the viola", 115: "CHANGED: viola holds, guitar has the quick notes", 124: "CHANGED: left hand louder, building to the end", 128: "CHANGED: last harp note rings"}


def score():
    old = dict(INSTRUMENTS)
    INSTRUMENTS.clear()
    INSTRUMENTS.update({k: v for k, v in old.items() if k in ("hn", "mar")} | j.WRITTEN | {k: v for k, v in old.items() if k not in ("hn", "mar", *j.WRITTEN)})
    p = Loop("The long way round: the journey, draft 2", bpm=64, key_sharps=1)
    p.voices = True

    def put(staff, ns, art="sus"):
        p.notes.extend(replace(n, staff=staff, at=p.when(n.onset), secs=n.secs or float(n.dur) * BEAT, art=art, key=None) for n in ns)
    dr = L["dry"]
    put("rh", L["rh"] + L["answer"] + L["threes"] + dr["piano3"] + L["dry tune"])
    put("lh", L["lh"] + L["fives"] + dr["piano5"] + L["dry bass"])
    for n, nxt in zip(L["on the kick"], [*L["on the kick"][1:], None]):
        short = min(F(1, 4), nxt.onset - n.onset) if nxt else F(1, 4)
        put("lh", [replace(m, dur=short, secs=.2) for m in (n, *octave([n], 1))])
    put("harp", L["harp"] + L["hints"] + L["roll"])
    put("synth high", L["takes over"] + L["lead"] + L["synth3"] + dr["sequencer3"])
    put("synth low", L["synth5"] + dr["sequencer5"])
    put("hn", L["horn"] + L["horn again"] + L["horn low"])
    put("solo viola", L["viola"])
    put("mar", dr["plucks3"])
    put("vc", dr["plucks5"], "pizz")
    for st in STRINGS:
        put(st, L[st])
    put("gtr", L["low"] + L["guitar again"] + [n for s in L["low land"] + L["drive"] + L["drive light"] for n in s] + L["quick"] + [n for k in L["guitar"] for n in notes_of(k)])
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
    for i, symbol in enumerate("G Bm/F# Em7 Cm6/Eb G/D C#m7b5 Cmaj9 D7b9 Cm11 - D13sus".split()):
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
    np.savez(RENDERS / ".muse" / "full" / "journey2-levels.npz", **loud)  # every 0.1 s
