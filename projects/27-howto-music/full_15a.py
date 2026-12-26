"""15a with the dream, the full arrangement, from the short score Kyle finished: "it doesn't have to be a short
score anymore. I've written what I wanted to write. Now I can go back to the original arrangement."

Every note is the file's (scores/15a-dream-short-score-8.mscz, only read), but for HELD_ON. The instruments and levels are 15a's:

- his tune on the piano until the middle of bar 16, then on the harp, HARP dB up as he asked, but not in the dream;
- strings that cross from Muse Strings to the synth, are half of each through the dream, and cross back in the reprise;
- in the dream his tune is on another piano, SINGER ("a piano that's different than the Muse soft piano"), over the
  fives and threes on two Soft Pianos with 21a's echo;
- the kick pedal he chose, at the level he asked for (real_kick.LOUDER).

The piano is Muse's Soft Piano. It plays once through, with his ending.

    .venv\\Scripts\\python projects\\27-howto-music\\full_15a.py [singing] [notes] [pianos]

`singing`: the same with strings like 21c's, which he called "absolutely beautiful romantic string accompaniment":
one section flows while the others hold and the line is handed on (bars 17 to 24; the piano has it in 20 to 22),
and through the dream the violins sing one long phrase under his tune while the violas sink D C# B C. SINGING.
`pianos`: the same ten bars of the dream with each of SINGERS.
"""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import numpy as np

import cradle_orbit as co
import phrase
import long_visit  # noqa: F401  the score's name for the heartbeat
import real_kick
import taking_turns as tt
from continuo import SR, hybrid, muse
from continuo.audio_io import save_whole, write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import INSTRUMENTS, RENDERS, by_staff, save_solos
from continuo.short_score import read
from continuo.space import delay
from cradle_orbit import LEVEL, STRINGS, Loop, around, closed, hall, moving_strings
from kyles_tune import HARP
from more_of_14 import centred
from short_play import FOLDER
from sketches import OUT

FILE = Path(__file__).parent / "scores" / "15a-dream-short-score-8.mscz"
SHOWN = "0 - 15a with the dream, FULL ARRANGEMENT"
DREAM = (24, 38)  # bars, from 0
HANDOVER = 62     # the beat where the harp takes the tune
HELD_ON = {("violins", 0, "b3"): F(12)}  # his file rests in bars 2 and 3; "let's fill it": the B stays until it steps up to C
SPARE = 2         # silent bars, so that the ending's reverb never reaches the loop functions' beginning
FUTURE = [(1, 0), (8.5, 0), (18, .95), (23.5, .95), (25.5, .5), (37.5, .5), (45, 0), (51, 0)]  # 15a's crossings; the dream is "something like 50-50"
RIGHT = 2  # dB up from there, both pianos' right hands: "Right-hand piano needs to be a touch louder"
# who could sing it: "that is maybe the most important melody of the piece. And because it's so simple, it needs just
# the right instrument to carry it"
SINGERS = {"upright": "Upright Piano", "grand": "Piano", "dream": "Dream Piano", "rhodes": "Suitcase Piano", "celesta": "Celesta",
           "violin": "Violin Solo", "synth": None, "piano-and-viola": "Piano"}
SINGER = "upright"
FIVE, THREE = -4, -6  # dB against the tune in the dream, 21a's
# dB, in the dream only: 21a's dream has the tune well over the strings, and nine kicks a bar must not cover the tune
IN_DREAM = dict(song=5, five=5, three=5, vn=-1.5, va=-4, vc=-3, cb=-2, kick=-7)
SUNG = "0b - 15a with the dream, SINGING STRINGS"
# a bar for each |, from bar 17; they replace what the section had from there to the end of the dream
SINGING = dict(
    vn=["""b4|-|-|-|-|a4|-|-|  f#4|- a4|b4|- a4|a4|- f#4|g4|- b4|c5|- b4|a4|- g4|g4|a4""",
        """e4|d4 f#4 a4 f#4 d4 f#4 e4 d4|d4|-|e4|-|e4 f#4 a4 f#4 e4 d4 e4 f#4|d4|  r|r|r|r|r|r|r|r|r|r|r|r|r|r"""],
    va=["""b3 d4 e4 d4 b3 g3 b3 d4|a3|a3 d4 f#4 d4 b3 a3 b3 d4|b3|-|a3|-|a3 c4 d4 f#4 d4 c4 a3 c4|
           r|r|d4|-|c#4|-|b3|-|c4|-|-|-|-|-"""],
    vc=["""g3|f#3|-|g3 b3 d4 b3|g3 e3 g3 b3|a3 g3 e3 g3|f#3|-|  f#3|-|d3|-|-|-|e3|-|-|-|-|-|d3|-"""])
FLOWING = [(1, 0), (8.5, 0), (17, .95), (24, .95), (25.5, .5), (37.5, .5), (45, 0), (51, 0)]  # synth where they flow, both where they sing
SECTIONS = {"past": (0, 8), "opening": (8, 16), "future": (16, 24), "dream": DREAM, "home": (38, 46), "end": (46, 48)}

muse.BAND["soloist"] = ("Violin", "treble", "Muse Strings/Violin 1 Solo")
INSTRUMENTS["song"] = replace(INSTRUMENTS["harp"], label="Dream melody", short="Dr. mel.")


def compose(singing=False):
    s = read(FILE)
    p = Loop("The long way round, with the dream", bpm=s.bpm, key_sharps=1)
    p.voices = True
    beat, end = 60 / s.bpm, s.bars * 4
    for at, name in sorted(s.symbols.items()):
        p.chord(at, name)
    for at, _, text in s.words:
        p.tempo(at, None, text.split(":")[0])
    bass = sorted(s.bass)
    changes = sorted(set(s.symbols) | {b[0] for a, b in zip(bass, bass[1:]) if a[1] != b[1]} | {F(end)})
    after = lambda at: min(c for c in changes if c > at)
    in_dream = lambda at: DREAM[0] * 4 <= at < DREAM[1] * 4
    p.pedals = [(p.when(a), p.when(b) - 0.05) for a, b in zip(changes, changes[1:])]
    p.hands = {"five": [], "three": []}
    rows = [("melody", at, k, n) for at, k, n in s.melody] + [(part, at, k, n) for part in ("added", "chords", "bass") for at, k, n in getattr(s, part)]
    for part, at, k, n in sorted(rows, key=lambda r: r[1]):
        harp = part == "melody" and at >= HANDOVER  # or the dream's piano
        staff = "song" if harp and in_dream(at) else "harp" if harp else "rh" if part in ("melody", "added") else "lh"
        vel = {"harp": 44, "song": 50, "rh": 45, "lh": 42}[staff]
        until = max(after(at), at + n)
        same = [t for q, t, j, _ in rows if t > at and t < until and midi(j) == midi(k) and (q == "melody" and t >= HANDOVER) == harp]
        near = [t for t, j, _ in s.melody if at < t < until and abs(midi(j) - midi(k)) <= 1] if harp else []
        hand = {"added": "three", "chords": "five"}.get(part) if in_dream(at) else None
        if hand:
            vel = {"three": 41, "five": 46}[hand]
        before = len(p.notes)
        p.play(at, k, vel - (0 if at % 4 == 0 else 4), n, until=min([until, *same, *near]), staff=staff)
        if hand:
            p.hands[hand] += p.notes[before:]
    for part, staff in (("violins", "vn"), ("violas", "va"), ("cellos", "vc"), ("basses", "cb")):
        for at, k, n in getattr(s, part):
            n = HELD_ON.get((part, at, k), n)
            if not (singing and staff in SINGING and 64 <= at < DREAM[1] * 4):
                if singing and staff in SINGING and at < 64 < at + n:
                    n = 64 - at
                p.add(at, k, 62, n, staff=staff, at=p.when(at), secs=float(n) * beat)
    for staff, parts in SINGING.items() if singing else ():
        for text in parts:
            assert text.count("|") == 21, (staff, text.count("|") + 1)
            for at, keys, n, _ in phrase.read(co.bars(text)):
                p.add(at + 64, keys, 62, n, staff=staff, at=p.when(at + 64), secs=float(n) * beat)
    p.hits = []
    for at in sorted({at for at, _, _ in s.drum}):
        second = bool(p.hits and at - p.hits[-1][0] <= F(1, 2) and at % 1)
        p.hits.append((at, 0.8 if second else 1.0, second))
        p.add(at, "c2", 60 if not second else 48, F(1, 4), staff="kick", at=p.when(at), secs=0.2)
    return s, p


def kept_in(name, notes, more):
    what = repr((name, more, [(n.onset, n.name, n.vel, n.dur, n.art, n.at, n.secs) for n in notes]))
    return RENDERS / ".muse" / "full" / f"{name}-{hashlib.sha1(what.encode()).hexdigest()}.npy"


def kept(name, notes, more, make):
    """`make()`, or what it gave the last time these notes were played: only what changed is played again."""
    file = kept_in(name, notes, more)
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        save_whole(file, make().astype(np.float32))
    return np.load(file).astype(float)


def keys(notes, bpm, folder):
    """The tune on one of Muse's keyboards, struck a little more firmly than the Soft Piano, for a clear tone."""
    band, cache = muse.BAND["piano"], muse.CACHE
    muse.BAND["piano"], muse.CACHE = (*band[:2], f"Muse Keys/{folder}"), RENDERS / ".muse" / folder.replace(" ", "-").lower()
    try:
        return centred(muse.piano(notes, bpm, touch="p"))
    finally:
        muse.BAND["piano"], muse.CACHE = band, cache


def bowed(notes, bpm, staff):
    """One player, each note as long as it is written, on the beat."""
    flat = [replace(n, at=None, secs=None) for n in notes]
    return muse.ride(muse.play(flat, bpm, "4/4", staff), flat, bpm)[int(0.08 * SR):]


def sung(notes, bpm, which):
    if which == "violin":
        return bowed(notes, bpm, "soloist")
    if which == "synth":
        return hybrid.voice([replace(n, at=None, secs=None) for n in notes], bpm, 0.35, width=0.3)
    x = keys(notes, bpm, SINGERS[which])
    if which != "piano-and-viola":
        return x
    y = bowed([replace(n, name=n.name[:-1] + str(int(n.name[-1]) - 1)) for n in notes], bpm, "solo")  # an octave lower
    size = max(len(x), len(y))
    x, y = pad_to(x, size), pad_to(y, size)
    return x + y * 10 ** ((lufs(x) - 4 - lufs(y)) / 20)


def perform(s, p, future=FUTURE, singer=SINGER):
    co.BARS = s.bars + SPARE  # its loop functions read this when they run
    bpm, bar = p.bpm, 240 / p.bpm * SR
    dreaming = {id(n) for h in p.hands.values() for n in h}
    stems = {}
    for k, notes in ({st: [n for n in p.notes if n.staff == st and id(n) not in dreaming] for st in ("rh", "lh")} | p.hands).items():
        x = tt.soft_piano(around(notes, bpm), bpm)
        if k in p.hands:
            x = delay(x, 1.5 * 60 / bpm / 4, feedback=0.45, mix=0.22)
        stems[k] = closed(x, bpm)
        print("played", k, flush=True)
    harp = Loop("", bpm=bpm)
    harp.notes = around([n for n in p.notes if n.staff == "harp"], bpm)
    stems["harp"] = closed(by_staff(harp.stems())["harp"], bpm)
    song = around([n for n in p.notes if n.staff == "song"], bpm)
    stems["song"] = closed(sung(song, bpm, singer), bpm)

    def section(st):
        notes = around([n for n in p.notes if n.staff == st], bpm)
        return st, kept(st, notes, future, lambda: sum(moving_strings(notes, bpm, st, future)))

    with ThreadPoolExecutor(4) as pool:
        strings = dict(pool.map(section, STRINGS))
    p.played = {"piano": ["Muse Soft Piano"], "song": [singer], "kick": ["kick pedal"]} | harp.played | {st: ["Muse Strings", "synth"] for st in STRINGS}

    # 15a's levels, measured where 15a is playing: against the piano outside the dream
    a, b = (round(q * bar) for q in DREAM)
    waking = lambda x: np.concatenate([x[:a], x[b:round(46 * bar)]])
    piano = lufs(waking(stems["rh"] + stems["lh"]))
    for st, x in strings.items():
        stems[st] = x * 10 ** ((piano + LEVEL[st] - lufs(waking(x))) / 20)
    stems["harp"] = stems["harp"] * 10 ** ((piano + LEVEL["harp"] + HARP - lufs(waking(stems["harp"]))) / 20)
    top = lambda x: np.percentile(co.loudness(x, 0.4), 90)
    stems["song"] = stems["song"] * 10 ** ((top(waking(stems["harp"])) - top(stems["song"][a:b])) / 20)
    for k, under in (("five", FIVE), ("three", THREE)):
        stems[k] = stems[k] * 10 ** ((top(stems["song"][a:b]) + under - top(stems[k][a:b])) / 20)
    for k in ("rh", "three"):
        stems[k] = stems[k] * 10 ** (RIGHT / 20)

    wet = hall(stems)
    size, beat = round((s.bars * 4 * 60 / bpm + 4) * SR), 60 / bpm
    fade = np.minimum(1, np.arange(size)[::-1] / (2 * SR))[:, None] * np.minimum(1, np.arange(size) / 96)[:, None]
    wet = {k: x[:size] * fade for k, x in wet.items()}
    music = sum(wet.values())
    kick = real_kick.played("pedal", [(p.when(at), force, second) for at, force, second in p.hits], size)
    first = slice(0, 30 * SR)
    wet["kick"] = kick * 10 ** ((real_kick.felt(real_kick.sine_like(music[first])) + real_kick.LOUDER - real_kick.felt(kick[first])) / 20)
    # the change takes the first and the last bar of the dream
    turn = np.clip(np.interp(np.arange(size) / bar, [DREAM[0], DREAM[0] + 1, DREAM[1] - 1, DREAM[1]], [0, 1, 1, 0]), 0, 1)[:, None]
    return {k: x * 10 ** (IN_DREAM.get(k, 0) * turn / 20) for k, x in wet.items()}


def report(x, wet, bar):
    print(f"{len(x) / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB, first sample {abs(x[0]).max():.5f}, last {abs(x[-1]).max():.5f}")
    parts = wet | {"strings": sum(wet[k] for k in STRINGS), "all": sum(wet.values())}
    print("loudest 0.4 s (90th percentile), dB   ", *(f"{k:>8}" for k in SECTIONS))
    for k, y in parts.items():
        now = co.loudness(y, 0.4)
        print(f"   {k:34}", *(f"{q:8.1f}" if q > -70 else "       ." for q in (np.percentile(now[round(a * bar):round(b * bar)], 90) for a, b in SECTIONS.values())))


if __name__ == "__main__":
    singing = "singing" in sys.argv
    SHOWN = SUNG if singing else SHOWN
    s, p = compose(singing)
    print({st: sum(n.staff == st for n in p.notes) for st in ("rh", "lh", "harp", "song", *STRINGS, "kick")}, s.bars, "bars")
    if "notes" in sys.argv:
        sys.exit()
    if "pianos" in sys.argv:
        for i, which in enumerate(SINGERS, 1):
            if (only := sys.argv[sys.argv.index("pianos") + 1:]) and which not in only:
                continue
            x = sum(perform(s, p, FLOWING if singing else FUTURE, which).values())
            a, b = (round((p.LEAD + q * 4 * 60 / p.bpm) * SR) for q in (26, 34))
            x = match_lufs(x[a:b + SR], -20)
            x *= (np.minimum(1, np.arange(len(x)) / (0.05 * SR)) * np.minimum(1, np.arange(len(x))[::-1] / SR))[:, None]
            x *= min(1, 10 ** (-1 / 20) / abs(x).max())
            write_wav(RENDERS / OUT / f"dream-melody-{i}-{which}.wav", x, norm=False)
            print(which, f"{len(x) / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}", flush=True)
        sys.exit()
    wet = perform(s, p, FLOWING if singing else FUTURE)
    mix = sum(wet.values())
    x = match_lufs(mix, -20)
    x *= min(1, 10 ** (-1 / 20) / abs(x).max())
    gain = np.sum(x * mix) / np.sum(mix ** 2)
    write_wav(RENDERS / FOLDER / f"{SHOWN}.wav", x, norm=False)
    solos = {}
    for k, y in wet.items():
        k = "piano" if k in (*p.hands, "rh", "lh") else k
        solos[k] = solos.get(k, 0) + y * gain
    save_solos(f"{FOLDER}/{SHOWN}", solos)
    p.save_score(f"{FOLDER}/{SHOWN}")
    report(x, {k: y * gain for k, y in wet.items()}, 240 / p.bpm * SR)
