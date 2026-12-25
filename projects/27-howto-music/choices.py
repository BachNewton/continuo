r"""The choices Kyle left open after draft 1, each cut from the draft with only the parts in question replaced. Measures are
draft 1's.

    viola       28-36: the solo viola softened and phrased, a viola section, or a horn
    piano       35-47: the guitar's dream with and without the piano. Both have the low strings louder, built up from 35, the
                synth and pulse up, and the tune's ending on the guitar, landing on D over C
    cello       75-83: the dream tune on plucked cellos, alone or with a quiet harp two octaves up; the deep piano has its own rhythm
    driving     83-91: the nylon guitar plays the kick's rhythm in chords, one player for each job
    pedal       75-83: the sequencer with a sustain pedal going down and up: "a real fading in and out effect, like a bit of a wobble"

    .venv\Scripts\python projects\27-howto-music\choices.py [names]
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
import soundfile as sf

import audition as au
import dry_dream as dry
import full_15a as f
import journey as j
import viola_dream as vd
from continuo import SR, hybrid, muse, muse_guitar
from continuo.audio_io import write_wav
from continuo.mix import eq_stereo, lufs, match_lufs, pad_to, plate
from continuo.sampler import midi
from continuo.score import RENDERS, by_staff
from cradle_orbit import Loop
from sketches import OUT
from tremolo_pizz import BEAT

DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 1.parts"
BAR = 4 * BEAT
muse.BAND.setdefault("horn", ("Horn in F", "treble", "Muse Brass/French Horn"))
PARTS, TUNES, HITS, _ = j.gathered()


class Cut:
    """Measures `a` to `b` of the draft, its first beat at Loop.LEAD, with a bar for the tail."""
    def __init__(self, a, b):
        self.a, self.b, self.size = a, b, round(((b - a + 1) * BAR + 2) * SR)
        self.stems = {}
        for p in DRAFT.glob("*.flac"):
            x, _ = sf.read(p, start=round((a - 1) * BAR * SR), frames=self.size, always_2d=True)
            self.stems[p.stem] = pad_to(x, self.size) * self.gain((b + .96, 0), (b + .985, -80))  # nothing of the next measure

    def notes(self, ns, first=None, last=None):
        """The piece's notes in measures `first` to `last`, on this clip's beats."""
        lo, hi = ((first or self.a) - 1) * 4, (last or self.b) * 4
        return [self.on(n, n.onset - (self.a - 1) * 4) for n in sorted(ns, key=lambda n: n.onset) if lo <= n.onset < hi]

    def on(self, n, onset, **more):
        return replace(n, onset=F(onset), at=Loop.LEAD + float(onset) * BEAT, **more)

    def fit(self, x):
        return pad_to(np.asarray(x, float), self.size)[:self.size]

    def gain(self, *points):
        """dB between (measure, dB) points; 37.5 is halfway through 37."""
        t = (np.arange(self.size) / SR - Loop.LEAD) / BAR + self.a
        return 10 ** (np.interp(t, [q for q, _ in points], [g for _, g in points]) / 20)[:, None]

    def level(self, x, first, last):
        return lufs(x[round((first - self.a) * BAR * SR):round((last + 1 - self.a) * BAR * SR)])

    def like(self, x, was, first, last, db=0):
        """`x` as loud as the draft's `was` over those measures, `db` more."""
        return x * 10 ** ((self.level(was, first, last) + db - self.level(x, first, last)) / 20)

    def save(self, name, parts):
        fade = np.minimum(np.minimum(1, np.arange(self.size) / 960), np.minimum(1, np.arange(self.size)[::-1] / (1.8 * SR)))[:, None]
        y = match_lufs(sum(parts.values()) * fade, -20)
        y = y * min(1, 10 ** (-1 / 20) / abs(y).max())
        write_wav(RENDERS / OUT / f"choice-{name}.wav", y, norm=False)
        print(f"  {name}: {len(y) / SR:.0f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}", flush=True)


def wet(x, much=.26):
    return x + much * plate(x, decay_s=2.6, predelay_ms=30, hp_hz=200)[:len(x)]


def phrased(notes, low=50, high=57):
    """One marking (p is 47 to 60) for the whole tune, a swell to the middle of each two bars, and a breath after them. A note
    before its own repeat is let go a little early, so it is bowed again and not run together."""
    out, start = [], notes[0].onset
    for i, n in enumerate(notes):
        where = float((n.onset - start) % 8) / 8
        vel = round(low + (high - low) * np.sin(np.pi * min(max(where, .02), .98)))
        after = notes[i + 1] if i + 1 < len(notes) else None
        breath = after is not None and (after.onset - start) // 8 != (n.onset - start) // 8 and n.dur >= 1
        out.append(replace(n, vel=vel, dur=n.dur - F(1, 4) if breath else n.dur, secs=None))
    return out


def bowed(cut, notes, staff):
    flat = [replace(n, at=None, secs=None) for n in notes]
    x = muse.ride(muse.play(flat, 64, "4/4", staff), flat, 64)
    return cut.fit(au.on_beat(np.asarray(x, float), notes, 0)[0])


def gentle(x):
    """Less bow: the scrape over 2.5 kHz comes down, and it stands further back."""
    return wet(eq_stereo(x, ("highshelf", 2500, 0.7, -7), ("peak", 1100, 1.0, -2)), .45)


def viola():
    c = Cut(28, 36)
    was, back = c.stems["Solo viola"], {k: x for k, x in c.stems.items() if k != "Solo viola"}
    tune = au.down(c.notes(PARTS["viola"], 29, 36))
    line = phrased(tune)
    print("  markings were", [n.vel for n in tune][:12], "now", [n.vel for n in line][:12])
    for name, x, db in (("viola-1-softened", gentle(bowed(c, line, "solo")), -1), ("viola-2-section", wet(bowed(c, line, "va")), 0), ("viola-3-horn", wet(bowed(c, line, "horn")), 0)):
        c.save(name, back | {"tune": c.like(x, was, 30, 36, db)})


HOLDS = vd.HOLD | {35: "a2 d3 a3 c4"}
LANDING = "c3 e3 g3 d4"


def strum(cut, strings, roll):
    """Each string its own line; the lowest two apart from the others, which have the tune."""
    out = [np.zeros((cut.size, 2)), np.zeros((cut.size, 2))]
    for i, ns in enumerate(strings):
        if ns:
            x = cut.fit(muse_guitar.play([replace(n, at=None, secs=None) for n in ns], 64, sound="Acoustic Nylon"))
            a = round(i * roll * SR)
            out[i > 1][a:] += x[:cut.size - a]
    return out


def on_guitar(c):
    """(low strings, tune strings) from 35 to 47."""
    vd.HOLD = HOLDS
    first = (37 - c.a) * 4
    tune = [(n, bar) for n, bar in zip(c.notes([n for n, _ in TUNES], 37, 44), [b for n, b in sorted(TUNES, key=lambda q: q[0].onset) if 144 <= n.onset < 176])]
    tune += [(n, 35 + int((n.onset - first - 32) // 4)) for n in au.down(c.notes(PARTS["viola"], 45, 46))]
    strings = vd.fingered(tune)
    model = tune[0][0]
    pluck = lambda at, k, dur: c.on(model, at, name=k, dur=F(dur), hold=F(dur))
    lead = [[pluck(first - 8, "a2", 4), pluck(first - 4, "a2", 4)], [pluck(first - 2, "e3", 2), pluck(first - 1, "g3", 1)], [], [], []]
    end = first + 40
    land = [[pluck(end, k, 4)] for k in LANDING.split()]
    land = [land[0], land[1], land[2], [], land[3]]
    opening = [[n for n in s if n.onset < first + 1] for s in strings]
    rest = [[n for n in s if n.onset >= first + 1] for s in strings]
    layers = [strum(c, opening, .05), strum(c, rest, .02), strum(c, land, .05), strum(c, lead, .02)]
    asked = [n for n, _ in tune]
    _, k, left = au.on_beat(layers[0][1] + layers[1][1], asked, 0)
    print(f"  guitar moved {-k / SR * 1000:.0f} ms; now within {np.abs(left).max() * 1000:.0f} ms, half within {np.median(np.abs(left)) * 1000:.0f}")
    moved = lambda x: c.fit(x[k:] if k > 0 else np.pad(x, ((-k, 0), (0, 0))))
    return moved(sum(q[0] for q in layers)), moved(sum(q[1] for q in layers))


def piano():
    c = Cut(35, 47)
    s, was = c.stems, c.stems["Guitar"]
    low, top = on_guitar(c)
    print(f"  the low strings were {c.level(low, 38, 44) - c.level(top, 38, 44):+.1f} LU against the tune's")
    top = c.like(top, was, 38, 44) * c.gain((37, -3), (38, 0), (45, 0), (47, -4))
    low = c.like(low, was, 38, 44, 3) * c.gain((35, -14), (36, -10), (37, -4), (38, 0), (45, 0), (47, -5))
    synth = s.pop("Warm synth") + s.pop("Warm synth, low")
    held = {k: x for k, x in s.items() if k not in ("Guitar", "Solo viola", "Piano", "Pulse synth")}
    held |= {"guitar low": wet(low), "guitar": wet(top), "Pulse synth": s["Pulse synth"] * 10 ** (1.5 / 20),
             "Solo viola": s["Solo viola"] * c.gain((36.9, 0), (37.1, -80))}
    c.save("piano-1-with", held | {"Piano": s["Piano"], "synth": synth * 10 ** (3 / 20)})
    hands = []
    for k, bright, pan in (("fives", .22, (1, .7)), ("threes", .5, (.7, 1))):
        ns = [replace(n, at=None, secs=None) for n in c.notes(PARTS[k], 37, 46)]
        x = hybrid.voice(ns, 64, bright, width=.3)
        x = c.fit(np.pad(x, ((round(Loop.LEAD * SR), 0), (0, 0)))) * pan
        hands.append(c.like(x, synth, 38, 44))
    hands = [hands[0] * c.gain((40.5, 0), (41.5, -4)), hands[1] * c.gain((40.5, -4), (41.5, 0))]
    both = c.like(wet(sum(hands)), synth, 38, 44, 4) * c.gain((36.9, 0), (45, 0), (47, -8))
    c.save("piano-2-without", held | {"Piano": s["Piano"] * c.gain((36.85, 0), (37.05, -80), (46.95, -80), (47, 0)), "synth": both})


def deep_piano(c, first, last):
    """The bass note in short octaves, the upper one louder, on 1, 2 and a half, and 4; from the middle on, the kick's hits too."""
    lows, half = {int(n.onset // 4) + 1: n for n in PARTS["drybass"]}, (first + last + 1) // 2
    own, kick = [], []
    for m in range(first, last + 1):
        at = (m - c.a) * 4
        own += [c.on(lows[m], at + q, vel=52 if q == 0 else 46) for q in (0, F(3, 2), 3)]
        if m >= half:
            kick += [c.on(lows[m], F(at) + F(q - (m - 1) * 4), vel=38) for q, _, _ in HITS if (m - 1) * 4 <= q < m * 4 and q % 4 not in (0, 1.5, 3)]
    ns = sorted(own + kick, key=lambda n: n.onset)
    up = [replace(n, name=n.name[:-1] + str(int(n.name[-1]) + 1)) for n in ns]
    parts = [dry.on_the_beat(c.fit(f.keys(dry.short(q, .28), 64, "Piano")), q)[0] for q in (ns, up)]
    return parts[0] * 10 ** ((lufs(parts[1]) - 5 - lufs(parts[0])) / 20) + parts[1]


def cello():
    c = Cut(75, 83)
    dry.SIZE = c.size
    s = c.stems
    was = s["Marimba"]
    out = c.gain((75.95, 0), (76, -80))
    tune = c.notes(PARTS["marimbatune"], 76, 83)
    low = au.down(au.down(tune))
    plucked = dry.on_the_beat(c.fit(dry.plucks([replace(n, vel=54 if n.onset % 4 == 0 else 50) for n in low])), low)[0]
    hp = Loop("", bpm=64)
    hp.notes = [replace(n, staff="harp", vel=40, secs=min(float(n.dur) * BEAT, .9), art="sus") for n in tune]
    harp = dry.on_the_beat(c.fit(by_staff(hp.stems())["harp"]), tune)[0]
    deep = deep_piano(c, 76, 83)
    base = {k: x for k, x in s.items() if k not in ("Marimba", "Piano", "Warm synth, low")}
    base["Cellos"] = s["Cellos"] * c.gain((75.97, 0), (75.998, -80))  # the parts switch over in one sample there
    base["Warm synth"] = s["Warm synth"] * c.gain((76, -80), (76.003, 0))
    base |= {"before": was * out, "piano": s["Piano"] * out + wet(c.like(deep, s["Piano"], 76, 83, 3), .08), "fives": s["Warm synth, low"] * c.gain((76, -80), (76.003, -3)),
             "cello": wet(c.like(plucked, was, 76, 83, 0), .12)}
    c.save("cello-1-alone", base)
    c.save("cello-2-with-harp", base | {"harp": wet(c.like(harp, was, 76, 83, -8), .2)})


# under his chords, by the bar they start in: lowest string first
GRIPS = {27: "g2 d3 g3 b3", 29: "f#2 d3 a3 d4", 31: "e2 b2 g3 d4", 33: "a2 e3 g3 c4"}


def driving():
    c = Cut(83, 91)
    dry.SIZE = c.size
    s = c.stems
    hits = [(F(q) - (c.a - 1) * 4, dub) for q, _, dub in HITS if 83 * 4 <= q < 91 * 4]
    model = PARTS["viola"][0]
    full, light = [[] for _ in range(4)], [[] for _ in range(4)]
    for i, (at, dub) in enumerate(hits):
        his = 27 + int(at // 4) - 1
        grip = GRIPS[max(b for b in GRIPS if b <= his)].split()
        length = min(hits[i + 1][0] - at, F(1)) if i + 1 < len(hits) else F(1)
        for string, k in enumerate(grip if not dub else grip[:2]):
            (light if dub else full)[string].append(c.on(model, at, name=k, dur=length, hold=length, secs=None))
    beats = lambda strings: [n for n in strings[0]]
    layers = []
    for strings in (full, light):
        x = np.zeros((c.size, 2))
        for i, ns in enumerate(strings):
            if ns:
                y = c.fit(muse_guitar.play([replace(n, at=None) for n in ns], 64, sound="Acoustic Nylon"))
                x[round(i * .008 * SR):] += y[:c.size - round(i * .008 * SR)]
        y, ms = dry.on_the_beat(x, beats(strings))[:2]
        print("  guitar layer moved by", ms)
        layers.append(y)
    guitar = layers[0] + layers[1] * 10 ** ((lufs(layers[0]) - 5 - lufs(layers[1])) / 20)
    line = phrased(au.down(c.notes(PARTS["viola"], 84, 91)))
    tune = gentle(bowed(c, line, "solo"))
    was = s["Solo viola"]
    here = c.gain((83.95, 0), (84, -80))
    down = c.gain((83.9, 0), (84.1, -4.4))  # what the draft had turned the section up by
    parts = {k: s[k] * down for k in ("Piano", "Cellos", "Basses")} | {"Heartbeat": s["Heartbeat"]}
    parts |= {k: s[k] * here for k in ("Marimba", "Warm synth", "Warm synth, low", "Pulse synth")}
    parts |= {"viola": c.like(tune, was, 84, 91, -4.4), "guitar": wet(c.like(guitar, was, 84, 91, -4.4 - 1), .15)}
    c.save("driving-guitar", parts)


def pedalled(c, notes, bright, held):
    """The sequencer's note, dry, or ringing for as long as the pedal is down. `held(beat)`: until which beat a note struck then
    is held (its own beat if the pedal is up)."""
    out = np.zeros((c.size + 4 * SR, 2))
    for n in notes:
        hz = 440 * 2 ** ((midi(n.name) - 69) / 12)
        until = held(float(n.onset))
        rings = max((until - float(n.onset)) * BEAT, 0)
        t = np.arange(round((max(rings, .27) + .12) * SR)) / SR
        cut = 250 + bright * np.exp(-t / .045) + (450 * np.exp(-t / .5) if rings else 0)
        y = sum(np.sin(2 * np.pi * hz * m * t) / m / np.sqrt(1 + (hz * m / cut) ** 4) for m in range(1, int(8000 / hz) + 1))
        tail = np.exp(-t / .09)
        if rings > .1:
            tail = np.where(t < rings, .35 * tail + .65 * np.exp(-t / .9), 0) + np.where(t >= rings, (.35 * np.exp(-rings / .09) + .65 * np.exp(-rings / .9)) * np.exp(-(t - rings) / .03), 0)
        y *= np.minimum(1, t / .002) * tail * np.clip((t[-1] - t) / .03, 0, 1) * (n.vel / 50) ** 2
        a = round((Loop.LEAD + float(n.onset) * BEAT) * SR)
        out[a:a + len(t)] += y[:, None]
    return out[:c.size]


def pedal():
    """No tune on top: "if we do this it needs to be the focus, another melody on top is too much"."""
    c = Cut(75, 83)
    dry.SIZE = c.size
    s = c.stems
    start = 4
    group = lambda ns, n: [replace(m, vel=54 if i % n == 0 else 44) for i, m in enumerate(ns)]
    fives, threes = group(c.notes(PARTS["sequencer5"]), 5), group(c.notes(PARTS["sequencer3"]), 3)
    lows = {int(n.onset // 4) + 1: n for n in PARTS["drybass"]}
    ns = [c.on(lows[int(q // 4) + 1], F(q) - (c.a - 1) * 4, vel=44 if dub else 52) for q, _, dub in HITS if 75 * 4 <= q < 83 * 4]
    up = [replace(n, name=n.name[:-1] + str(int(n.name[-1]) + 1)) for n in ns]
    low, high = (dry.on_the_beat(c.fit(f.keys(dry.short(q, .2), 64, "Piano")), q)[0] for q in (ns, up))
    piano = low * 10 ** ((lufs(high) - 5 - lufs(low)) / 20) + high
    gone, here = c.gain((75.95, 0), (76, -80)), c.gain((76, -80), (76.003, 0))
    base = {k: x for k, x in s.items() if k not in ("Marimba", "Piano", "Warm synth", "Warm synth, low", "Cellos")}
    base |= {"before": s["Marimba"] * gone + s["Piano"] * gone, "Cellos": s["Cellos"] * c.gain((75.97, 0), (75.998, -80)),
             "piano": wet(c.like(piano, s["Piano"], 76, 83, 3), .08)}
    was = s["Warm synth"] + s["Warm synth, low"]
    every = lambda length, down: (lambda b: (b // length) * length + down if (b % length) < down - 1e-6 else b)
    for name, held in (("1-quarter-on-quarter-off", every(2, 1)), ("2-every-quarter", every(1, .5))):
        x = pedalled(c, fives, 1500, held) * [1, .75] + pedalled(c, threes, 2600, held) * [.75, 1]
        c.save("pedal-alone-" + name, base | {"sequencer": wet(c.like(x * here, was, 76, 83, 4), .1)})
    # no steps: dry and ringing side by side, and a slow wave between them, two beats long
    short, long = ((pedalled(c, fives, 1500, h) * [1, .75] + pedalled(c, threes, 2600, h) * [.75, 1]) * here for h in (lambda b: b, lambda b: b + 1))
    wave = .5 - .5 * np.cos(2 * np.pi * (np.arange(c.size) / SR - Loop.LEAD) / (2 * BEAT))[:, None]
    long = c.like(long, short, 76, 83, 1)
    c.save("pedal-alone-3-smooth-wave", base | {"sequencer": wet(c.like(short * np.sqrt(1 - wave) + long * np.sqrt(wave), was, 76, 83, 4), .1)})


if __name__ == "__main__":
    for name in sys.argv[1:] or ("viola", "piano", "cello", "driving"):
        print(name, flush=True)
        globals()[name]()
