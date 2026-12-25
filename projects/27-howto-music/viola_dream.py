r"""The dream led by the viola, an octave below where he wrote the tune ("I think this works"), and what goes with it:

    viola-horn-louder    a slow line under the viola that leans and falls, D C# B C. "Can't hear it, string quieter, horn louder."
    viola-synth-fades    the warm synth plays the dream's arpeggios: "would it be crazy to fade between them which hand it gets?"
    guitar-chords-ring   the nylon guitar leads "with chords not notes": his tune on top of a rolled chord on every beat.
                         "We keep this. We need some lower strings to ring too": the two lowest ring through the bar.

A flute was tried beside the viola: "Don't like flute here."

    .venv\Scripts\python projects\27-howto-music\viola_dream.py [names]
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


def fingered(tune):
    """`tune`: [(note, his bar)], notes an octave below his. Five strings, lowest first. The lowest two ring through the bar;
    the bass is struck again halfway through its chord. The upper ones follow the tune, a beat at a time."""
    strings = [[] for _ in range(5)]
    for n, bar in tune:
        bass, *inner = HOLD[max(b for b in HOLD if b <= bar)].split()
        put = lambda i, k, vel, beats: strings[i].append(replace(n, at=None, secs=None, name=k, vel=vel, dur=F(beats), hold=F(beats)))
        strings[4].append(replace(n, at=None, secs=None, vel=66))
        if n.onset % 4 == 0:
            put(0, bass, 64, 4)
            put(1, inner[0], 58, 4)
        if n.onset % 1 == 0:
            for i, k in enumerate(inner[1:]):
                if midi(k) < midi(n.name) - 1:
                    put(2 + i, k, 50, n.dur)
    return strings


def strummed(strings, bpm, size):
    out = np.zeros((size, 2))
    for i, ns in enumerate(strings):
        x = pad_to(muse_guitar.play(ns, bpm, sound="Acoustic Nylon"), size)[:size]
        a = round(i * ROLL * SR)
        out[a:] += x[:size - a]
    return out


def guitar():
    tune = [(n, int(n.onset // 4) + 1) for n in au.down([n for n in p.notes if n.staff == "song" and n.onset < LAST * 4])]
    strings = [[replace(n, at=None) for n in around(ns, bpm)] for ns in fingered(tune)]
    return au.on_beat(strummed(strings, bpm, round((s.bars + 12) * bar)), song, 1)[0]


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
        softer = sum(wet[st] for st in ("vn", "va", "vc", "cb")) * (1 - 10 ** (-5 / 20))
        return rest - softer + viola * 10 ** (-2 / 20) + like(finished(x), viola, 1)

    def synth():
        """Four bars on the left hand's fives, four on the right hand's threes, a bar to cross. The piano keeps both, further back."""
        out = rest + viola
        t = (np.arange(size) / SR - p.LEAD) / (240 / bpm) - FIRST  # bars into the clip
        right = np.interp(t, [3.5, 4.5, 7.5, 8.5], [0, 1, 1, 0])[:, None]
        for hand, share in (("five", np.sqrt(1 - right)), ("three", np.sqrt(right))):
            x = like(finished(hybrid.voice([replace(n, at=None, secs=None) for n in around(p.hands[hand], bpm)], bpm, 0.35, width=0.3)), wet[hand], 4)
            out = out + x * share - wet[hand] * share * .5
        return out

    MAKE = {"viola-horn-louder": horn, "viola-synth-fades": synth, "guitar-chords-ring": lambda: rest + like(finished(guitar()), wet["song"], 1)}
    for name, make in MAKE.items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        y = match_lufs(make()[a:b + SR], -20)
        y *= (np.minimum(1, np.arange(len(y)) / (0.05 * SR)) * np.minimum(1, np.arange(len(y))[::-1] / SR))[:, None]
        y *= min(1, 10 ** (-1 / 20) / abs(y).max())
        write_wav(RENDERS / OUT / f"dream-{name}.wav", y, norm=False)
        print(f"{name}: {len(y) / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}", flush=True)
