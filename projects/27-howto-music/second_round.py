"""The dream led by the viola, an octave below where he wrote the tune ("I think this works"), and what goes with it. From his
notes on the first round:

    viola-horn      the horn "can't lead, maybe it can accompany": a slow line under the viola that leans and falls, D C# B C
    viola-flute     the flute "should accompany lower": two notes a bar, down by step or third, in its low register
    viola-synth-five, viola-synth-three    the warm synth lead "playing one of the dream's arpeggios": the fives, or the threes
    guitar-chords   the nylon guitar leading "with chords not notes": his tune on top of a rolled chord on every beat

    .venv\\Scripts\\python projects\\27-howto-music\\second_round.py [names]
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np

import audition as au
import cradle_orbit as co
import full_15a as f
from continuo import SR, hybrid, muse, muse_guitar
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS
from cradle_orbit import around, closed, hall
from phrase import read
from sketches import OUT

FIRST, LAST = 24, 34  # bars, from 0
# from bar 27, a bar for each |
HORN = "d4:4 | e4:2 d4:2 | d4:2 c#4:2 | c#4:4 | d4:2 b3:2 | b3:4 | d4:2 c4:2 | c4:4"
FLUTE = "b4:2 a4:2 | b4:2 a4:2 | a4:2 f#4:2 | a4:2 f#4:2 | b4:2 g4:2 | b4:2 g4:2 | a4:2 g4:2 | g4:2 e4:2"
# under his tune, by the bar they start in: bass, then what the fingers hold
HOLD = {27: "g2 g3 b3 f#4", 29: "f#2 a3 d4 e4", 31: "e2 g3 b3 d4", 33: "a2 g3 c4 d4"}
ROLL = 0.02  # seconds from string to string


def line(text, staff):
    model = next(n for n in p.notes if n.staff == "va")
    return around([replace(model, onset=F(104) + at, name=k, dur=n, hold=n, staff=staff, vel=62, at=None, secs=float(n) * 60 / bpm)
                   for at, ks, n, _ in read(text.replace("|", "\n")) for k in ks], bpm)


def led(name):
    x, k, left = au.on_beat(np.asarray(au.MANY[name](song, bpm), float), song, 1)
    print(f"  {name}: moved {-k / SR * 1000:.0f} ms, now {np.percentile(left, 10) * 1000:.0f} to {np.percentile(left, 90) * 1000:.0f} ms from the beat")
    return x


def guitar():
    """His tune an octave down, and under each of its notes the chord, rolled up from the bass on the first beat of a chord."""
    strings = [[] for _ in range(5)]
    for n in au.down([n for n in p.notes if n.staff == "song" and n.onset < LAST * 4]):
        now = int(n.onset // 4) + 1
        bass, *inner = HOLD[max(b for b in HOLD if b <= now)].split()
        strings[4].append(replace(n, at=None, secs=None, vel=66))
        if n.onset % 1:
            continue
        for i, k in enumerate(inner):
            if midi(k) < midi(n.name) - 1:
                strings[1 + i].append(replace(n, at=None, secs=None, name=k, vel=50))
        if n.onset % 8 == 0:
            strings[0].append(replace(n, at=None, secs=None, name=bass, vel=58, dur=F(4), hold=F(4)))
    out = np.zeros((round((s.bars + 12) * bar), 2))
    for i, ns in enumerate(strings):
        x = pad_to(muse_guitar.play([replace(n, at=None) for n in around(ns, bpm)], bpm, sound="Acoustic Nylon"), len(out))[:len(out)]
        a = round(i * ROLL * SR)
        out[a:] += x[:len(out) - a]
    return au.on_beat(out, song, 1)[0]


def breaths(notes):
    """The recorded flute, one note at a time: each has faded out when the next one starts. (In the first round it had the
    pedal's lengths, and "another note would start before the first note would end".)"""
    out = 0
    for i, n in enumerate(notes):
        x = np.asarray(au.vsco([n], bpm, "fl"), float)
        end = round((n.at + float(n.dur) * 60 / bpm) * SR)
        x = pad_to(x, max(len(x), end))
        x[end - round(.07 * SR):end] *= np.linspace(1, 0, round(.07 * SR))[:, None] ** 2
        x[end:] = 0
        size = max(len(x), len(out) if i else 0)
        out = pad_to(x, size) + (pad_to(out, size) if i else 0)
    return out


def finished(x):
    """In the loop's room, as long as the rest, with the dream's extra level."""
    return pad_to(hall({"song": closed(x, bpm)})["song"][:size], size)


if __name__ == "__main__":
    s, p = f.compose()
    bpm, bar = p.bpm, 240 / p.bpm * SR
    co.BARS = s.bars + f.SPARE
    wet = f.perform(s, p, singer="upright")
    size, kick = len(wet["kick"]), wet["kick"]
    a, b = (round((p.LEAD + q * 4 * 60 / bpm) * SR) for q in (FIRST, LAST))
    song = around([n for n in p.notes if n.staff == "song"], bpm)
    first = round((p.LEAD + 26 * 4 * 60 / bpm) * SR)
    top = lambda x: np.percentile(co.loudness(x[first:b], 0.4), 90)
    # halfway between equal peaks and equal averages
    like = lambda x, ref, up=0: x * 10 ** ((((top(ref) - top(x)) + (lufs(ref[first:b]) - lufs(x[first:b]))) / 2 + up) / 20)
    rest = sum(x for k, x in wet.items() if k != "song")
    viola = like(finished(led("viola-octave-lower")), wet["song"])

    def horn():
        muse.BAND.setdefault("horn", ("Horn in F", "treble", "Muse Brass/French Horn"))
        ns = line(HORN, "horn")
        flat = [replace(n, at=None, secs=None) for n in ns]
        x, k, _ = au.on_beat(muse.ride(muse.play(flat, bpm, "4/4", "horn"), flat, bpm), ns, 0)
        print(f"  horn moved {-k / SR * 1000:.0f} ms")
        return rest + viola + like(finished(x), viola, -4)

    def flute():
        return rest + viola + like(finished(breaths(line(FLUTE, "fl"))), viola, -4)

    def synth(hand):
        notes = [replace(n, at=None, secs=None) for n in around(p.hands[hand], bpm)]
        x = finished(hybrid.voice(notes, bpm, 0.35, width=0.3))
        now = co.loudness(x[first:b], 0.02)
        print(f"  synth {hand}: rises and falls {np.ptp(np.percentile(now, [10, 90])):.1f} dB", flush=True)
        return rest - wet[hand] + viola + like(x, wet[hand], 3)

    MAKE = {"viola-horn": horn, "viola-flute": flute, "viola-synth-five": lambda: synth("five"), "viola-synth-three": lambda: synth("three"),
            "guitar-chords": lambda: rest + like(finished(guitar()), wet["song"], 1)}
    for name, make in MAKE.items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        y = match_lufs(make()[a:b + SR], -20)
        y *= (np.minimum(1, np.arange(len(y)) / (0.05 * SR)) * np.minimum(1, np.arange(len(y))[::-1] / SR))[:, None]
        y *= min(1, 10 ** (-1 / 20) / abs(y).max())
        write_wav(RENDERS / OUT / f"dream-{name}.wav", y, norm=False)
        print(f"{name}: {len(y) / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}", flush=True)
