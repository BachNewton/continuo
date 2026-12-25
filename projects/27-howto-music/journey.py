r"""The whole piece, as one journey. Kyle: "I've given a lot of feedback for clips ... but we still don't know how this is all
going to be put together", and: "If this ends up being 8 minutes ... and it takes the listener on a journey, with themes
coming back, getting redeveloped, respoken with new instrumentation, I'm okay with all that."

Every tune and chord is Kyle's (his file) or 21c's. FORM says whose bars are played when, and the numbers in LAYERS which
instruments have them. The dream comes three times: it gathers, it is dry, and it is everything at once.

    .venv\Scripts\python projects\27-howto-music\journey.py [notes | score]     notes: the plan only; score: only the sheet music
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F

import numpy as np

import audition as au
import climb
import cradle_orbit as co
import dream_first as d
import dry_dream as dry
import full_15a as f
import low_guitar
import pulse
import real_kick
import taking_turns as tt
import viola_dream as vd
import warble
from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import INSTRUMENTS, RENDERS, Part, by_staff, plate_shares, save_solos
from continuo.space import delay, room
from cradle_orbit import LEVEL, STRINGS, Loop
from phrase import read
from sketches import OUT
from tremolo_pizz import BEAT
from way_home import spoken, taken

# (name, whose, first bar, last bar, how the dream is dressed)
FORM = [("The past", "his", 1, 8, ""), ("Opening up", "his", 9, 16, ""), ("The future", "his", 17, 24, ""),
        ("The rhythm alone", "his", 25, 26, "bare"), ("The dream gathers", "his", 25, 26, "one"), ("", "his", 27, 34, "one"),
        ("The dream on guitar", "his", 27, 34, "two"), ("", "his", 35, 36, "leave"),
        ("21c's passage", "21c", 9, 14, "21c"), ("The first tune, far from home", "21c", 15, 20, ""), ("", "his", 8, 8, ""),
        ("The climb again", "his", 9, 16, "climb"),
        ("The dream dry: piano", "his", 27, 30, "dry piano"), ("cellos and marimba", "his", 31, 34, "dry plucks"), ("sequencer", "his", 27, 34, "dry sequencer"),
        ("The dream, everything", "his", 27, 34, "all"), ("", "his", 35, 38, "leave"),
        ("Coming home", "his", 39, 46, ""), ("Ending", "his", 47, 48, "")]
# dB against the soft piano, over the bars where each plays
LEVELS = dict(rh=0, lh=0, answer=0, harp=LEVEL["harp"] + f.HARP + 5, fives=-3, threes=-4, synth=-1, viola=3, guitar=3, low=1, horn=1.5, warble=-1, pulse=-3,
              lead=-2, roll=0, dry5=0, dry3=-2, drybass=-4, drytune=3, **{st: LEVEL[st] for st in STRINGS})
# how loud each section is to be, dB against the first; the mix is ridden toward it, no more than RIDE
ARC = {"": None, "The past": 0, "Opening up": 1, "The future": 1, "The rhythm alone": -2, "The dream gathers": 0, "The dream on guitar": 2, "21c's passage": 0,
       "The first tune, far from home": 0, "The climb again": 2.5, "The dream dry: piano": 0, "cellos and marimba": .5, "sequencer": 1.5,
       "The dream, everything": 6, "Coming home": 1, "Ending": -1}
RIDE = 7
SHOWN = "Short scores for Kyle/00 - The journey, draft 1"
MODERN = {"The future": .95, "one": .5, "bare": .5, "two": .5, "leave": .5, "all": .6, "21c": .4, "climb": .15}  # how much of the strings is synth


def plan():
    out, bar = [], 0
    for name, whose, a, b, how in FORM:
        out.append((name, whose, a, b, how, bar))
        bar += b - a + 1
    return out, bar


def clock(bar):
    secs = round(bar * 4 * BEAT)
    return f"{secs // 60}:{secs % 60:02d}"


def gathered():
    """{layer: notes on the piece's own beats}, his bar for each guitar note, and the kicks."""
    _, his = f.compose()
    theirs = d.compose()
    asleep = {id(n): k for k, hand in his.hands.items() for n in hand}
    parts, tunes, hits, starts = {}, [], [], []
    put = lambda k, n: parts.setdefault(k, []).append(n)
    for name, whose, first, last, how, bar in plan()[0]:
        p, beat, to = (his, 60 / his.bpm, bar * 4) if whose == "his" else (theirs, d.BEAT, bar * 4)
        starts.append(to)
        isdry = how.startswith("dry")
        for old, n in taken(p, first, last, to, beat):
            old_bar = int(old.onset // 4) + 1
            hand = asleep.get(id(old)) if whose == "his" else {"rh": "three", "lh": "five"}.get(n.staff) if how == "21c" else None
            at = n.onset - to
            if n.staff in STRINGS:
                if not isdry:
                    put(n.staff, n)
            elif hand:
                if how == "bare":
                    continue
                if isdry:
                    put({"dry piano": "piano", "dry plucks": "plucks", "dry sequencer": "sequencer"}[how] + ("5" if hand == "five" else "3"), n)
                    continue
                if hand == "three" and how == "one" and first == 27 and at < 16:
                    continue  # the right hand waits for the tune's second half
                put("fives" if hand == "five" else "threes", n)
                if how in ("two", "all") or how == "leave" and last == 38 and at < 8:
                    put("synth5" if hand == "five" else "synth3", n)
            elif n.staff == "song":
                if how in ("one", "leave", "all"):
                    put("viola", n)
                if how in ("two", "all"):
                    tunes.append((au.down([n])[0], old_bar))
                if isdry:
                    put({"dry piano": "uprighttune", "dry plucks": "marimbatune", "dry sequencer": "marimbatune"}[how], n)
            elif n.staff == "harp":
                put("answer" if whose == "21c" else "harp", n)
            elif isdry:
                put("drybass", n)
            else:
                put(n.staff, n)
        if whose == "his":
            hits += [(at - (first - 1) * 4 + to, force, second) for at, force, second in p.hits if (first - 1) * 4 <= at < last * 4]
        else:
            hits += [(to + 4 * b + q, 1 - .2 * bool(q), bool(q)) for b in range(last - first + 1) for q in (0, .5)]
    for st in STRINGS:  # a note held over a join keeps its bow
        joined = []
        for n in sorted(parts[st], key=lambda n: n.onset):
            same = next((m for m in joined if m.name == n.name and m.onset + m.dur == n.onset and n.onset in starts), None)
            if same:
                joined[joined.index(same)] = replace(same, dur=same.dur + n.dur)
            else:
                joined.append(n)
        parts[st] = joined
    return parts, tunes, hits, his


def each(work, named):
    """`work` done on every part, eight at a time."""
    with ThreadPoolExecutor(8) as pool:
        return dict(zip(named, pool.map(work, named.values())))


def begins(how, first=None):
    return [bar for _, _, a, _, h, bar in plan()[0] if h == how and (first is None or a == first)]


def steps(size, points):
    """A gain in dB that moves between (bar, dB) points."""
    t = (np.arange(size) / SR - Loop.LEAD) / (4 * BEAT)
    return 10 ** (np.interp(t, [q for q, _ in points], [g for _, g in points]) / 20)[:, None]


def perform():
    parts, tunes, hits, his = gathered()
    bars = plan()[1]
    size = round((bars * 4 * BEAT + 4) * SR)
    fit = lambda x: pad_to(np.asarray(x, float), size)[:size]
    from0 = lambda x: fit(np.pad(x, ((round(Loop.LEAD * SR), 0), (0, 0))))
    flat = lambda ns: [replace(n, at=None, secs=None) for n in ns]
    model = next(n for n in parts["va"])
    written = lambda text, bar, staff: [replace(model, onset=F(bar * 4) + at, name=k, dur=n, hold=n, staff=staff, vel=62, art="sus", at=Loop.LEAD + float(bar * 4 + at) * BEAT, secs=float(n) * BEAT)
                                        for at, ks, n, _ in read(text.replace("|", "\n")) for k in ks]
    kept = lambda name, notes, make: fit(f.kept("journey-" + name, notes, size, lambda: fit(make())))
    soft = lambda ns: tt.soft_piano(ns, 64)
    warm = lambda ns: hybrid.voice(flat(ns), 64, 0.35, width=0.3)
    (up,), (two,), (every,) = begins("climb"), begins("two"), begins("all")
    x = {}
    for k in ("rh", "lh", "answer"):
        x[k] = kept(k, parts[k], lambda: soft(parts[k]))
    for k in ("fives", "threes"):
        x[k] = kept(k, parts[k], lambda: delay(soft(parts[k]), 1.5 * BEAT / 4, feedback=0.45, mix=0.22))
    print("pianos", flush=True)
    five, three = (kept(k, parts[k], lambda: from0(warm(parts[k]))) for k in ("synth5", "synth3"))
    three = three * 10 ** ((lufs(five) - lufs(three)) / 20)
    # which hand the synth has: four bars each on the guitar's dream, two each when everything plays
    right = [(two + 3.5, 0), (two + 4.5, 1), (every - 1, 1), (every, 0), (every + 1.5, 0), (every + 2.5, 1), (every + 3.5, 1), (every + 4.5, 0), (every + 5.5, 0), (every + 6.5, 1), (every + 9, 1)]
    r = np.interp((np.arange(size) / SR - Loop.LEAD) / (4 * BEAT), *zip(*right))[:, None]
    x["synth"] = five * np.sqrt(1 - r) + three * np.sqrt(r)
    x["viola"] = kept("viola", parts["viola"], lambda: au.on_beat(np.asarray(au.MANY["viola-octave-lower"](parts["viola"], 64), float), parts["viola"], 1)[0])
    top = [replace(n, at=Loop.LEAD + float(n.onset) * BEAT) for n, _ in tunes]
    x["guitar"] = kept("guitar", top, lambda: au.on_beat(vd.strummed(vd.fingered(tunes), 64, size), top, 0)[0])
    x["low"] = kept("low", parts["lh"][:60], lambda: low_guitar.guitar("Acoustic Nylon"))
    muse.BAND.setdefault("horn", ("Horn in F", "treble", "Muse Brass/French Horn"))
    horn = written(vd.HORN, every, "horn")
    x["horn"] = kept("horn", horn, lambda: au.on_beat(muse.ride(muse.play(flat(horn), 64, "4/4", "horn"), flat(horn), 64), horn, 0)[0])
    print("guitars, viola, horn", flush=True)

    hp = Loop("", bpm=64)
    hp.notes = parts["harp"]
    x["harp"] = kept("harp", parts["harp"], lambda: by_staff(hp.stems())["harp"])
    roll = Loop("", bpm=64)
    for a, ks, n, _ in read(climb.UP):
        roll.play((up + 3) * 4 + a, ks, 40 + int((a - 2) * 8), n, until=(up + 4) * 4, staff="harp")
    for b, row in enumerate(climb.ROLL):
        for i, k in enumerate(row.split()):
            roll.play((up + 4 + b) * 4 + F(i, 2), [k], 46 if i == 0 else 40, F(1, 2), until=(up + 5 + b) * 4, staff="harp")
    x["roll"] = kept("roll", roll.notes, lambda: by_staff(roll.stems())["harp"])
    lead = written(climb.HIGH, up + 4, "vn")
    x["lead"] = kept("lead", lead, lambda: from0(warm(lead))) * steps(size, [(up + 4, 0), (up + 5.5, 2), (up + 8, -2)])

    # strings: what they play, half bowed and half synth where the dream or the future is
    share = [(b, MODERN.get(name, MODERN.get(how, 0))) for name, _, _, _, how, b in plan()[0]]
    points = [q for (b, s), after in zip(share, share[1:] + [(bars, 0)]) for q in ((b + .5, s), (after[0] - .5, s))]
    mix = np.interp((np.arange(size) / SR - Loop.LEAD) / (4 * BEAT), *zip(*points))[:, None]
    more = {"va": written("d#4:4 | e4:4 | f4:4 | e4:4", up + 1, "va")}
    for st in STRINGS:
        ns = sorted(parts[st] + more.get(st, []), key=lambda n: n.onset)
        bow = kept(st + "-bow", ns, lambda: spoken(muse.ride(muse.play(flat(ns), 64, "4/4", st), flat(ns), 64), ns, st))
        syn = kept(st + "-synth", ns, lambda: from0(hybrid.voice(flat(ns), 64, 0.5, width=0 if st == "cb" else 0.6)))
        syn = syn * 10 ** ((lufs(bow) - lufs(syn)) / 20)
        x[st] = (bow * np.sqrt(1 - mix) + syn * np.sqrt(mix)) * steps(size, [(up - .5, 0), (up, -5), (up + 3.7, 1), (up + 6, 1), (up + 8, -1), (every, -1), (every + .5, -3), (every + 8, -1)])
    print("strings", flush=True)

    # the kick's rhythm on two synths. The pulse waits until the warble is known
    dreams = [(bar, a) for _, _, a, _, how, bar in plan()[0] if how in ("bare", "one", "two", "leave", "all")]
    beats = sorted(h for h in hits if any(b * 4 <= h[0] < (b + e) * 4 for (b, a), e in zip(dreams, (2, 2, 8, 8, 2, 8, 4))))
    chords = [replace(model, onset=F((bar + b - a) * 4), name=k, dur=F(8), at=None, secs=None) for (bar, a), n in zip(dreams, (2, 2, 8, 8, 2, 8, 4)) for b in range(a, a + n, 2)
              for k in pulse.NOTES[max(q for q in pulse.NOTES if q <= b)].split()]
    chords += [replace(n, at=None, secs=None) for n in parts["vc"] if any(b * 4 <= n.onset < b * 4 + 32 for b, _ in dreams)]
    near = warble.struck(np.arange(size) / SR - Loop.LEAD, [(float(q) * BEAT, .85 if dub else 1) for q, _, dub in beats])
    padded = kept("warble-pad", chords, lambda: warble.pad(chords, size, 0.7))
    x["warble"], far = warble.moved(padded, near)
    first = begins("bare")[0]

    class Hits:
        when = staticmethod(lambda at: at)
    out = np.zeros((size, 2))
    for (bar, a), n in zip(dreams, (2, 2, 8, 8, 2, 8, 4)):
        if bar >= two + 4 or bar == two:
            Hits.hits = [(F(q) - bar * 4 + (a - 1) * 4, force, dub) for q, force, dub in beats if bar * 4 <= q < (bar + n) * 4 and (bar > two or q >= (two + 4) * 4) and a + n <= 38]
            shift = (bar - a + 1) * 4
            Hits.when = staticmethod(lambda at, shift=shift: Loop.LEAD + float(at + shift) * BEAT)
            out += pulse.pulse(Hits, size)
    x["pulse"] = out

    # the dream dry
    dry.SIZE = size
    grand = lambda ns, secs: f.keys(dry.short(ns, secs), 64, "Piano")
    group = lambda ns, n: [replace(m, vel=54 if i % n == 0 else 44) for i, m in enumerate(sorted(ns, key=lambda m: m.onset))]
    beat = lambda x, ns: dry.on_the_beat(fit(x), ns)[0]
    same = lambda ys: sum(y * 10 ** ((-30 - lufs(y)) / 20) for y in ys)
    hand = {}
    for side, n in (("5", 5), ("3", 3)):
        p1, p2, p3 = (group(parts[k + side], n) for k in ("piano", "plucks", "sequencer"))
        hand[side] = same([kept("dry1" + side, p1, lambda: beat(grand(p1, .09), p1)), kept("dry2" + side, p2, lambda: beat(dry.plucks(p2) if side == "5" else dry.marimba(p2), p2)),
                           kept("dry3" + side, p3, lambda: beat(dry.sequencer(p3, 1500 if side == "5" else 2600), p3))])
    x["dry5"], x["dry3"] = hand["5"] * [1, .75], hand["3"] * [.75, 1]
    t1, t2, low = parts["uprighttune"], au.down(parts["marimbatune"]), parts["drybass"]
    t1 = [replace(n, at=Loop.LEAD + float(n.onset) * BEAT, secs=min(float(n.dur) * BEAT * .9, 1.2)) for n in t1]
    x["drytune"] = same([kept("dry-tune1", t1, lambda: beat(f.keys(t1, 64, "Upright Piano"), t1)), kept("dry-tune2", t2, lambda: beat(au.vsco(dry.short(t2, 1.0), 64, "mar"), t2))])
    x["drybass"] = kept("dry-bass", low, lambda: beat(grand(low, .5), low))
    print("dry", flush=True)

    level = lufs(x["rh"] + x["lh"])
    raw = each(lufs, x)
    x = {k: y * 10 ** ((level + LEVELS[k] - raw[k]) / 20) for k, y in x.items()}
    far = far * 10 ** ((level + LEVELS["warble"] - raw["warble"]) / 20)
    # who steps forward when
    x["rh"] = x["rh"] * steps(size, [(0, f.RIGHT), (up - .5, f.RIGHT), (up, f.RIGHT + 3), (up + 7.5, f.RIGHT + 3), (up + 8, f.RIGHT)])
    x["low"] = x["low"] * steps(size, [(2, -60), (2.5, 0), (5, 0)])
    x["warble"] = x["warble"] * steps(size, [(first, -60), (first + .9, -60), (first + 2, 0), (two, 0), (two + 1, -3), (two + 8, 0), (two + 10, 0), (two + 10.5, -60), (every - .5, -60), (every, -2), (every + 8, 0), (every + 12, -20)])
    for k in ("fives", "threes"):
        x[k] = x[k] * steps(size, [(two - .5, 0), (two + .5, -4), (two + 7.5, -4), (two + 8.5, 0), (every - .5, 0), (every, -3), (every + 8, -1)])
    wet = plate_shares({k: y for k, y in x.items() if not k.startswith("dry")} | {"far": far}, decay_s=2.6, predelay_ms=30, hp_hz=200)
    x = {k: y + 0.26 * wet[k][:size] for k, y in x.items() if not k.startswith("dry")} | each(lambda y: room(y, mix=0.1, rt60=0.5)[:size], {k: y for k, y in x.items() if k.startswith("dry")})
    x["warble"] = x["warble"] + .5 * wet["far"][:size]
    kick = real_kick.played("pedal", [(Loop.LEAD + float(q) * BEAT, force, dub) for q, force, dub in hits], size)
    head = slice(0, 30 * SR)
    kick = kick * 10 ** ((real_kick.felt(real_kick.sine_like(sum(x.values())[head])) + real_kick.LOUDER - real_kick.felt(kick[head])) / 20)
    busy = [(first, 0), (first + .1, -3), (first + 2, -3), (first + 3, -7), (two + 10, -7), (two + 11, -4), (up, -2), (up + 8, -2), (up + 8.1, -7), (every - .1, -7), (every, -3), (every + 8, -3), (every + 12, -7), (every + 13, 0)]
    x["kick"] = kick * steps(size, busy)
    return x, size, bars


def ridden(x, size):
    """The whole mix moved toward ARC, a bar to change; the kick is left out of the measuring."""
    music = sum(y for k, y in x.items() if k != "kick")
    named, spans = [], plan()[0]
    for i, (name, *_, bar) in enumerate(spans):
        if name:
            end = next((b[5] for b in spans[i + 1:] if b[0]), plan()[1])
            named.append((name, bar, end))
    now = {n: lufs(music[round(a * 4 * BEAT * SR):round(b * 4 * BEAT * SR)]) for n, a, b in named}
    base = now["The past"]
    move = {n: float(np.clip(base + ARC[n] - now[n], -RIDE, RIDE)) for n in now}
    points = [q for n, a, b in named for q in ((a + .25, move[n]), (b - .25, move[n]))]
    print("section, before, moved by:", *(f"\n  {clock(a):>5} {n:32} {now[n] - base:+5.1f} {move[n]:+5.1f}" for n, a, _ in named))
    g = steps(size, points)
    return {k: y if k == "kick" else y * g for k, y in x.items()}, named  # the kick is his to set, and stays


# the staves the piece adds to the score, above the harp
WRITTEN = {"solo viola": Part("Solo viola", "alto", {}, short="S. vla."), "synth high": Part("Warm synth", "treble", {}, short="Syn."),
           "synth low": Part("Warm synth, low", "bass", {}, short="Syn. l."), "beat": Part("Pulse synth", "treble", {}, short="Pulse")}


def score():
    """What is played, on paper: the Score window follows it, and each staff can be heard alone."""
    old = dict(INSTRUMENTS)
    INSTRUMENTS.clear()
    INSTRUMENTS.update({k: v for k, v in old.items() if k in ("hn", "mar")} | WRITTEN | {k: v for k, v in old.items() if k not in ("hn", "mar", *WRITTEN)})
    parts, tunes, hits, his = gathered()
    theirs = d.compose()
    p = Loop("The long way round: the journey, draft 1", bpm=64, key_sharps=1)
    p.voices = True

    def put(staff, notes, up=0):
        for n in notes:
            name = n.name[:-1] + str(int(n.name[-1]) + up)
            p.notes.append(replace(n, staff=staff, name=name, at=p.when(n.onset), secs=n.secs or float(n.dur) * BEAT, art="sus" if n.art not in ("pizz",) else n.art, key=None))
    for k in ("rh", "lh", "harp", *STRINGS):
        put(k, parts[k])
    for k in ("threes", "answer", "piano3"):
        put("rh", parts[k])
    for k in ("fives", "piano5", "drybass"):
        put("lh", parts[k])
    put("rh", parts["uprighttune"])
    put("solo viola", au.down(parts["viola"]))
    put("vc", [replace(n, art="pizz") for n in parts["plucks5"]])
    put("mar", parts["plucks3"] + au.down(parts["marimbatune"]))
    # the synth's hand, only where it is the one heard
    (up,), (two,), (every,) = begins("climb"), begins("two"), begins("all")
    on_left = lambda b: two <= b < two + 4 or every <= b < every + 2 or every + 4 <= b < every + 6
    put("synth low", [n for n in parts["synth5"] if on_left(float(n.onset) / 4)] + parts["sequencer5"])
    put("synth high", [n for n in parts["synth3"] if not on_left(float(n.onset) / 4)] + parts["sequencer3"])
    model = parts["va"][0]
    written = lambda text, bar: [replace(model, onset=F(bar * 4) + at, name=k, dur=n, hold=n, art="sus", secs=float(n) * BEAT) for at, ks, n, _ in read(text.replace("|", "\n")) for k in ks]
    put("synth high", written(climb.HIGH, up + 4))
    put("va", written("d#4:4 | e4:4 | f4:4 | e4:4", up + 1))
    put("hn", written(vd.HORN, every))
    put("harp", [replace(n, onset=n.onset + (up + 3) * 4) for n in written(climb.UP, 0)] +
        [replace(model, onset=F((up + 4 + b) * 4) + F(i, 2), name=k, dur=F(1, 2), hold=F(1, 2), secs=BEAT / 2) for b, row in enumerate(climb.ROLL) for i, k in enumerate(row.split())])
    rows = low_guitar.his_left_hand()
    put("gtr", [replace(model, onset=F(b * 4) + at, name=k, dur=F(1, 3), hold=F(1, 3), secs=BEAT / 3) for b in (2, 3, 4) for at, k in rows[b]])
    put("gtr", [n for string in vd.fingered(tunes) for n in string])
    dreams = [q for q in plan()[0] if q[4] in ("bare", "one", "two", "leave", "all")]
    onsets = sorted({(F(q).limit_denominator(16), dub) for q, _, dub in hits})
    for i, (q, dub) in enumerate(onsets):
        p.add(q, "c2", 60, min(F(1, 4), (onsets[i + 1][0] - q) if i + 1 < len(onsets) else F(1, 4)), staff="kick", at=p.when(q), secs=.2)
        for _, _, a, b, how, bar in dreams:
            if bar * 4 <= q < (bar + b - a + 1) * 4 and not (how == "bare" and q < (bar + 1) * 4):
                for k in pulse.NOTES[max(m for m in pulse.NOTES if m <= a + int(q // 4) - bar)].split():
                    p.add(q, k, 50, min(F(1, 4), (onsets[i + 1][0] - q) if i + 1 < len(onsets) else F(1, 4)), staff="beat", at=p.when(q), secs=.3)
    for name, whose, a, b, how, bar in plan()[0]:
        src = his if whose == "his" else theirs
        for at, symbol, _ in src.labels:
            if (a - 1) * 4 <= at < b * 4:
                p.chord(at - (a - 1) * 4 + bar * 4, symbol)
        if name:
            p.tempo(F(bar * 4), None, name, 'rh')
        if whose == "21c" and a == 15:
            p.key(F(bar * 4), -3)
        if whose == "his" and a == b == 8:
            p.key(F(bar * 4), 1)
    p.played = {"piano": ["Muse Soft Piano"], "gtr": ["Muse nylon"], "vc": ["Muse Strings", "synth"], "vn": ["Muse Strings", "synth"], "va": ["Muse Strings", "synth"], "cb": ["Muse Strings", "synth"]}
    return p.save_score(SHOWN)


def alone(x, size):
    """{staff: its sound}, for the window's solo."""
    spans = plan()[0]
    t = (np.arange(size) / SR - Loop.LEAD) / (4 * BEAT)
    where = lambda how: sum(((t >= bar) & (t < bar + b - a + 1)) for _, _, a, b, h, bar in spans if h == how)[:, None]
    piano, plucks, seq = (where("dry " + k) for k in ("piano", "plucks", "sequencer"))
    dry5, dry3, tune = x["dry5"], x["dry3"], x["drytune"]
    (up,), (every,) = begins("climb"), begins("all")
    out = {"piano": x["rh"] + x["lh"] + x["answer"] + x["fives"] + x["threes"] + x["drybass"] + (dry5 + dry3 + tune) * piano,
           "mar": dry3 * plucks + tune * (plucks + seq), "solo viola": x["viola"], "hn": x["horn"], "gtr": x["guitar"] + x["low"], "harp": x["harp"] + x["roll"],
           "synth high": x["lead"] + x["synth"] * .5 + dry3 * seq, "synth low": x["synth"] * .5 + dry5 * seq, "beat": x["warble"] + x["pulse"], "kick": x["kick"],
           **{st: x[st] for st in STRINGS}}
    out["vc"] = out["vc"] + dry5 * plucks
    return out


if __name__ == "__main__":
    spans, bars = plan()
    for name, whose, a, b, how, bar in spans:
        print(f"{clock(bar):>5}  {name or '   ...':32} {whose} {a}-{b}  {how}")
    print(clock(bars), bars, "bars")
    if "notes" in sys.argv:
        parts, tunes, hits, _ = gathered()
        print({k: len(v) for k, v in parts.items()}, len(tunes), len(hits))
        sys.exit()
    file = score()
    print(file.name, flush=True)
    if "score" in sys.argv:
        sys.exit()
    x, size, bars = perform()
    x, named = ridden(x, size)
    fade = (np.minimum(1, np.arange(size)[::-1] / (3 * SR)) * np.minimum(1, np.arange(size) / 96))[:, None]
    mix = sum(x.values()) * fade
    y = match_lufs(mix, -20)
    y = y * min(1, 10 ** (-1 / 20) / abs(y).max())
    write_wav(RENDERS / f"{SHOWN}.wav", y, norm=False)
    save_solos(SHOWN, {k: z * fade for k, z in alone(x, size).items()})
    print(f"{size / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}")
    print(f"{'loudest 0.4 s (90th pct)':28}", *(f"{n[:9]:>9}" for n, _, _ in named))
    loud = each(lambda z: co.loudness(z, 0.4), x | {"ALL": mix})
    for k, z in loud.items():
        print(f"{k:28}", *(f"{q:9.1f}" if q > -75 else "        ." for q in (np.percentile(z[round(a * 4 * BEAT * SR):round(b * 4 * BEAT * SR)], 90) for _, a, b in named)))
