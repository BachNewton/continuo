"""19: A B A B C. Grandparents and grandchildren take turns telling stories, then talk together.

- **A, the past:** a lullaby over bowed strings that hardly move. No piano.
- **B, the future:** the same first notes (D B A G) as a quick five-note game on the piano, over
  synth strings that move. One half of the strings moves while the other holds, as in 17c: two
  sections pass one unbroken line of eighths back and forth, a bar each, and the other two stay
  still. Then the halves swap.
- **C, both at once:** the two tunes are counterpoint over one progression. Then the child's tune
  slows, eighths to quarters to halves, until it is the lullaby's first two notes, and the loop
  begins again.

19a: the piano sings the lullaby too, an octave below the game, and cellos bloom behind each note at the
same pitch and hold it while the piano dies away. The piano is Muse's Soft Piano.
19b: a solo viola sings it alone.

    .venv\\Scripts\\python projects\\27-howto-music\\taking_turns.py [19a | 19b | notes | tunes]
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

import cradle_orbit as co
import lullaby as lu
from cradle_orbit import BARS, STRINGS, Loop, around, closed, from_quiet, hall, lines, loudness, moving_strings, rest
from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, save_solos
from more_of_14 import centred, unhissed
from phrase import read
from sketches import OUT, clashes

NAMES = {"19a-taking-turns": "rh", "19b-taking-turns-viola": "solo"}  # who sings the lullaby
FORM = {"A": (0, 8), "B": (8, 16), "A2": (16, 20), "B2": (20, 24), "C": (24, 31), "home": (31, 32)}  # bars

LULLABY = """
d4:1 b4:3
a4:2 g4:2
e4:1 b4:3
a4:2 g4:2
g4:1 d5:3
c5:2 b4:2
a4:2 g4:1 e4:1"""

GAME = """
d5:1/2 b5:1/2 a5:1/2 g5:1 e5:1/2 g5:1/2 d5:1/2
r:1/2 d5:1/2 f#5:1/2 a5:1/2 b5:1 g5:1/2 e5:1/2
e5:1/2 c6:1/2 b5:1/2 g5:1 e5:1/2 g5:1/2 d5:1/2
r:1/2 c5:1/2 eb5:1/2 c5:1/2 eb5:1 d5:1/2 c5:1/2
g5:1/2 b5:1/2 a5:1/2 f#5:1 g5:1/2 b5:1/2 f#5:1/2
r:1/2 e5:1/2 a5:1/2 e5:1/2 g5:1 d5:1
d5:1 b5:1 a5:1 g5:1
d4:2 b4:2"""

V = dict(
    title="Taking turns", bpm=64, keys=[(0, 1)],
    chords="G G+ Em/G Cm/G Em7 Am9 D9sus D7b9 "
           "Cmaj9 D/C Bm7 Em9 Cmaj9 A7/C# Am9 D9sus|D7 "
           "Em B+/D# G/D Cm|D7b9 "
           "Em9 A7/C# Cm6 D9sus|D7 "
           "Cmaj9 G/B Am9 Cm6/G Em9 Am9 D9sus D7b9",
    # high moves in B, low in B2; in C first high, then low
    future=dict(high=[(1, 0), (8.3, 0), (9.3, .95), (15.7, .95), (17, 0), (24.3, 0), (25.3, .95), (28.5, .95), (29.7, 0), (33, 0)],
                low=[(1, 0), (20.3, 0), (21.3, .95), (24, .95), (25.3, 0), (28.3, 0), (29.3, .95), (30.7, .95), (32, 0), (33, 0)]),
    tunes=dict(
        lullaby=lines(LULLABY.strip(), "f#4:3 r:1", rest(8),
                 # the second story: the child's five quick notes, slowed down and low
                 "d4:1 b4:3", "a4:2 g4:2", "d4:1/2 b4:1/2 a4:1/2 g4:3/2 a4:1", "g4:2 f#4:1 r:1",
                 rest(3), "r:3 c4:1", LULLABY.strip(), rest(1)),
        game=lines(rest(7), "r:3 a4:1/2 c5:1/2",
                 GAME.strip().splitlines()[0], "r:1/2 d5:1/2 f#5:1/2 a5:1/2 b5:1 a5:1/2 f#5:1/2",
                 # fives: b a f# d and a rest, over the strings' threes
                 "b5:1/2 a5:1/2 f#5:1/2 d5:1/2 r:1/2 b5:1/2 a5:1/2 f#5:1/2",
                 "e5:1/2 r:1/2 b5:1/2 a5:1/2 g5:1/2 e5:1/2 d5:1/2 r:1/2",
                 GAME.strip().splitlines()[2], "r:1/2 c#5:1/2 e5:1/2 g5:1/2 b5:1 a5:1/2 e5:1/2",
                 "c6:1/2 b5:1/2 a5:1/2 e5:1/2 r:1/2 b5:1/2 a5:1/2 e5:1/2", "d5:1 g5:1 f#5:1 r:1",
                 rest(3), "r:3 a4:1/2 c5:1/2",
                 # it answers with the lullaby's leap and fall before it runs off again
                 "d5:1 b5:2 a5:1/2 g5:1/2", "a5:1 g5:1 r:1/2 e5:1/2 b5:1/2 a5:1/2",
                 "c6:1/2 a5:1/2 g5:1/2 eb5:1/2 r:1/2 a5:1/2 g5:1/2 eb5:1/2", "a5:3/2 g5:1/2 f#5:1 r:1",
                 GAME.strip())),
    vn=["""b3|-|-|c4|b3|-|c4|-|
           e4 g4|d4 f#4 a4 f#4 d4 f#4 e4 d4|d4 f#4|b3 g4 e4 b3 g4 e4 b3 d4|
           g4 e4|e4 g4 e4 c#4 e4 g4 a4 g4|e4 c4|d4 g4 d4 c4 d4 f#4 d4 c4|
           b3|-|-|c4|  b3|c#4|c4|-|
           e4 g4|d4 g4 d4 b3 g3 b3 d4 g4|e4 g4|c4 eb4 g4 eb4 c4 a3 c4 eb4|b3|c4|-|-"""],
    va=["""g3|-|-|-|-|-|-|f#3|
           d4 b3 g3 b3 d4 e4 d4 b3|a3 f#3|d4 b3 f#3 d4 b3 f#3 d4 b3|g3 b3|
           b3 d4 e4 d4 b3 g3 b3 d4|g3 a3|a3 c4 e4 c4 b3 g3 a3 c4|g3 f#3|
           g3|-|-|g3 f#3|  g3|-|-|g3 f#3|
           d4 b3 g3 b3 d4 e4 d4 b3|g3 b3|b3 c4 e4 c4 b3 g3 b3 c4|a3 g3|g3|-|-|f#3"""],
    vc=["""d3|d#3|e3|eb3|d3|c3|d3|eb3|
           e3|f#3|d3|e3|-|-|-|d3|
           e3|d#3|d3|eb3|
           e3 g3 b3 d4 b3 g3 f#3 g3|e3 g3 a3 c#4 a3 g3 e3 g3|eb3 g3 a3 c4 a3 g3 eb3 g3|d3 g3 c4 g3 f#3 a3 c4 a3|
           e3|d3|c3|eb3|e3 g3 b3 d4 b3 g3 f#3 g3|e3 g3 c4 e4 c4 b3 g3 e3|d3 g3 c4 a3|eb3"""],
    cb=["""g1|-|-|-|e1|a1|d2|-|
           c2|-|b1|e2|c2|c#2|a1|d2|
           e2|d#2|d2|c2 d2|  e2 b1|c#2 a1|c2 g1|d2 a1|
           c2|b1|a1|g1|e2|a1|d2|-"""],
    lh=lines(rest(8), "c2+g2:4", "c2+a2:4", "b1+f#2:4", "e2+b2:4", "c2+g2:4", "c#2+a2:4", "a1+e2:4", "d2+a2:4", rest(4),
             "e2+b2:4", "c#2+a2:4", "c2+g2:4", "d2+a2:4",
             "c2+g2:4", "b1+g2:4", "a1+e2:4", "g1+g2:4", "e2+b2:4", "a1+e2:4", "d2+a2:4", "d2+a2:4"),
)

BLOOM = -5  # dB: the cellos behind the piano's lullaby, note against note
FILL = 3
# dB behind the tune, by section
BEHIND = dict(lh=dict(B=12, B2=12, C=13, home=9), bloom=dict.fromkeys(FORM, -BLOOM), game=dict(C=3, home=-1), lullaby=dict(C=1),
              vn=dict(A=8, B=7, A2=8, B2=8, C=9, home=7), va=dict(A=7, B=6, A2=7, B2=7, C=8, home=6),
              vc=dict(A=7, B=8, A2=7, B2=6, C=8, home=6), cb=dict(A=11, B=12, A2=11, B2=11, C=12, home=10))
LIFT = dict(rh=1, solo=0.5)  # a piano note dies away under the held strings; a viola does not

muse.BAND["solo"] = ("Viola", "alto", "Muse Strings/Viola Solo")
lu.SPEAKS["solo"] = 0.11  # measured: half its notes take longer than this to sound
muse.BAND["bloom"] = ("Violoncello", "bass", "Muse Strings/Cellos")
lu.SPEAKS["bloom"] = 0.1
INSTRUMENTS["bloom"] = replace(INSTRUMENTS["vc"], label="Cellos, tune", short="Vc. t.")
INSTRUMENTS["solo"] = replace(INSTRUMENTS["va"], label="Solo viola", short="Solo")


def compose(who):
    """`who`: the staff that sings the lullaby. The piano's right hand has the game."""
    p = co.compose(V)
    p.tunes = {}
    for tune, staff in (("lullaby", who), ("game", "rh")):
        before = len(p.notes)
        for at, keys, n, vel, breath in lu.sung(V["tunes"][tune]):
            piano = staff == "rh"  # touched softly, for its darker sound: the mix sets how loud it is
            p.add(at, keys, vel - 14 * piano, n, staff=staff, at=p.when(at),
                  secs=float(n) * 60 / p.bpm + (0.1 if piano and not breath else 0))
        p.tunes[tune] = p.notes[before:]
    if who == "rh":
        p.tunes["bloom"] = [replace(n, staff="bloom", vel=58, secs=float(n.dur) * 60 / p.bpm) for n in p.tunes["lullaby"]]
        p.notes += p.tunes["bloom"]
    return p


def soft_piano(notes, bpm):
    """Kyle's go-to, Muse's Soft Piano. more_of_14 points muse's cache at it, so put that back."""
    band, cache = muse.BAND["piano"], muse.CACHE
    muse.BAND["piano"], muse.CACHE = (*band[:2], "Muse Keys/Soft Piano"), RENDERS / ".muse" / "soft"
    try:
        return centred(unhissed(muse.piano(notes, bpm, touch="pp")))
    finally:
        muse.BAND["piano"], muse.CACHE = band, cache


def pianos(p):
    """The piano's parts, one loop each: the left hand, and whichever tunes it sings."""
    lh = sorted((n for n in p.notes if n.staff == "lh"), key=lambda n: n.onset)
    lows = {}
    for n in lh:
        lows[n.onset] = min(lows.get(n.onset, 999), midi(n.name))
    out = []
    for n in lh:  # each chord rings a beat into the next, unless the next bass is a half step away
        after = [t for t in lows if t > n.onset]
        near = after and abs(lows[min(after)] - lows[n.onset]) == 1
        out.append(replace(n, secs=n.secs + (0 if near else 60 / p.bpm)))
    parts = {"lh": out} | {k: notes for k, notes in p.tunes.items() if notes[0].staff == "rh"}
    p.played["piano"] = ["Muse Soft Piano"]
    return {k: closed(soft_piano(around(notes, p.bpm), p.bpm), p.bpm) for k, notes in parts.items()}


def target(k, size):
    """Where `k` should sit, in dB against the tune, every 480 samples, sliding over 3 s."""
    out = np.zeros(size)
    for name, (a, b) in FORM.items():
        out[round(a / BARS * size):round(b / BARS * size)] = -BEHIND[k].get(name, 0)
    return lu.wrapped(lambda y: uniform_filter1d(y, 300), out)


def perform(p, who, v=V):
    p.played = {}

    def section(st):
        points = v["future"]["high" if st in ("vn", "va") else "low"]
        return st, moving_strings(around([n for n in p.notes if n.staff == st], p.bpm), p.bpm, st, points)

    stems = pianos(p)  # first: it swaps muse's settings while it plays
    with ThreadPoolExecutor(6) as pool:
        bowed = pool.submit(lu.singer, p, "bloom" if who == "rh" else who)
        sections = dict(pool.map(section, STRINGS))
    tunes = {k: stems.pop(k) if k in stems else bowed.result() for k in ("lullaby", "game")}
    if who == "rh":
        tunes["bloom"] = bowed.result()
    p.played |= {st: ["Muse Strings", "synth"] for st in STRINGS}

    size = len(lu.presence(tunes["lullaby"])[0])
    ride = lambda k, x: lu.ridden(x, target(k, size))
    tunes = {k: ride(k, x) for k, x in tunes.items()}
    for k in tunes.keys() - {"game"}:
        tunes[k] = tunes[k] * 10 ** (LIFT[who] / 20)
    now = np.maximum.reduce([lu.presence(x)[1] for x in tunes.values()])
    quiet = maximum_filter1d(now, 60, mode="wrap") < np.median([lu.presence(x)[0].max() for x in tunes.values()]) - 9
    fill = FILL * uniform_filter1d(quiet.astype(float), 150, mode="wrap")  # the strings come up while a tune rests or dies away
    stems = {k: ride(k, x) for k, x in stems.items()}
    split = {}
    for st, (a, b) in sections.items():
        whole = a + b
        gain = np.sqrt((lu.ridden(whole, target(st, size) + fill) ** 2).sum(axis=1) / np.maximum((whole ** 2).sum(axis=1), 1e-20))[:, None]
        split[st] = (a * gain, b * gain)
    return tunes | stems, split


def balance(parts):
    """Each part against the tune that is singing, by section; then how loud the sections are."""
    span = lambda x, name: x[round(FORM[name][0] / BARS * len(x)):round(FORM[name][1] / BARS * len(x))]
    parts = parts | {"strings": sum(parts[s] for s in STRINGS), "all": sum(parts.values())}
    lead = np.maximum(*(lu.presence(parts[k])[0] for k in V["tunes"]))
    print("  dB against the tune   ", *(f"{n:>5}" for n in FORM))
    for k, x in parts.items():
        near = lu.presence(x)[0]
        by = [np.median(span(near, n)) - np.median(span(lead, n)) for n in FORM]
        print(f"    {k:18}", *(f"{q:+5.0f}" if q > -35 else "    ." for q in by))
    print("  each section, LUFS   ", *(f"{lufs(span(parts['all'], n)):5.1f}" for n in FORM))
    for name, (lo, hi) in lu.BANDS.items():
        print(f"  {name} Hz, dB against the loudest there")
        power = {}
        for k in ("lullaby", "game", *(["bloom"] if "bloom" in parts else []), "lh", "strings"):
            power[k] = []
            for n in FORM:
                part = span(parts[k], n).mean(axis=1)
                spec, f = np.abs(np.fft.rfft(part)) ** 2, np.fft.rfftfreq(len(part), 1 / SR)
                power[k].append(10 * np.log10(spec[(f >= lo) & (f < hi)].sum() + 1e-9))
        most = [max(q) for q in zip(*power.values())]
        for k, q in power.items():
            print(f"    {k:18}", *(f"{a - b:5.0f}" if a > b - 35 else "    ." for a, b in zip(q, most)))


def show(p):
    print("clashes:", clashes(p))
    print("the two tunes together, half steps between them wherever either moves (C):")
    at = lambda tune, t: next((midi(n.name) for n in p.tunes[tune] if n.onset <= t < n.onset + n.dur), None)
    starts = {tune: {n.onset for n in notes} for tune, notes in p.tunes.items()}
    for bar in range(24, 32):
        out = []
        for e in range(8):
            t = F(bar * 4) + F(e, 2)
            lo, hi = at("lullaby", t), at("game", t)
            if t in starts["lullaby"] | starts["game"]:
                out.append(f"{e / 2 + 1:g}:{hi - lo}" + ("*" if t in starts["lullaby"] else "") if lo and hi else f"{e / 2 + 1:g}:-")
        print(f"  {bar + 1}", " ".join(out))
    for st in STRINGS:
        print("  notes a bar,", st, " ".join(str(sum(n.staff == st and n.onset // 4 == b for n in p.notes)) for b in range(BARS)))
    for i, name in enumerate(V["chords"].split()):
        for h, half in enumerate(name.split("|")):
            t = i * 4 + 2 * h
            now = sorted((midi(n.name), n.name) for n in p.notes if n.staff in STRINGS and t <= n.onset + n.dur - F(1, 100) and n.onset < t + 2)
            print(f"  {i + 1:2} {half:9}", " ".join(dict.fromkeys(k for _, k in now)))


def tunes():
    """Two bars of the lullaby, the same two of the game, then four bars of both, over held chords."""
    q = Loop("The two tunes", bpm=V["bpm"])
    q.LEAD = 0.1
    chords = ["c2+g2+e3", "b1+g2+d3", "a1+e2+c3", "g1+g2+eb3"]
    singers = {"lullaby": [], "game": []}
    beat = 60 / q.bpm
    for start, source, who in ((0, 2, ("lullaby",)), (2, 2, ("game",)), (4, 4, ("lullaby", "game"))):
        for b in range(source):
            q.play((start + b) * 4, read(chords[b] + ":4")[0][1], 42, 4, until=(start + b) * 4 + 4, staff="lh")
        for st in who:
            text = lines(*(LULLABY if st == "lullaby" else GAME).strip().splitlines()[:source])
            for at, keys, n, vel, _ in lu.sung(text):
                singers[st].append((at + start * 4, keys, n, vel - 14))
    size = int((8 * 4 * beat + 2.2) * SR)
    voices, parts = {"lh": q.notes}, {}
    for k, notes in singers.items():
        r = Loop("", bpm=q.bpm)
        for at, keys, n, vel in notes:
            r.add(at, keys, vel, n, staff="rh", at=float(at) * beat + 0.1, secs=float(n) * beat + 0.1)
        voices[k] = r.notes
    for k, notes in voices.items():
        parts[k] = pad_to(soft_piano(notes, q.bpm), size)[:size]
    flat = [co.replace(n, at=None, secs=None, staff="bloom", vel=58) for n in voices["lullaby"]]
    x = muse.ride(muse.play(flat, q.bpm, "4/4", "bloom"), flat, q.bpm)
    parts["bloom"] = pad_to(x, size)[:size]  # 0.1 s ahead of the piano, as in the piece
    near = {k: np.percentile(loudness(x, 0.4), 95) for k, x in parts.items()}
    parts = {k: x * 10 ** (({"lullaby": 0, "bloom": BLOOM, "game": -1.5, "lh": -10}[k] - near[k]) / 20) for k, x in parts.items()}
    wet = co.plate_shares(parts, decay_s=2.6, predelay_ms=30, hp_hz=200)
    out = sum(x + 0.26 * wet[k][:size] for k, x in parts.items())
    out[-SR:] *= np.linspace(1, 0, SR)[:, None] ** 2
    write_wav(RENDERS / OUT / "19-tunes.wav", match_lufs(out, -20), norm=False)
    print(f"19-tunes: {size / SR:.1f} s")


def render(name, who):
    p = compose(who)
    show(p)
    stems, sections = perform(p, who)
    dry = stems | {st: a + b for st, (a, b) in sections.items()}
    alone = from_quiet(hall(dry))
    x = match_lufs(sum(alone.values()), -20)
    write_wav(RENDERS / OUT / f"{name}.wav", x, norm=False)
    k = 10 * SR
    write_wav(RENDERS / OUT / f"{name}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
    both = {}
    for k, y in alone.items():
        k = "piano" if k in ("lh", "game") or (k, who) == ("lullaby", "rh") else who if k == "lullaby" else k
        both[k] = both.get(k, 0) + y
    save_solos(f"{OUT}/{name}", both)
    p.save_score(f"{OUT}/{name}")
    co.report(name, x, stems | {"piano": both["piano"]}, sections, p)
    balance(dry)


if __name__ == "__main__":
    if "tunes" in sys.argv:
        tunes()
    elif "notes" in sys.argv:
        show(compose("rh"))
    else:
        for name, who in NAMES.items():
            if len(sys.argv) == 1 or name[:3] in sys.argv:
                render(name, who)
