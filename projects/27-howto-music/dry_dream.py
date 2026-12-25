"""The dream again with no pedal. Kyle: "repeat the dream sequence somewhere, but this time the piano does not have the
pedal. Maybe it's with a different instrument that's more staccato. So the rhythm of it really sticks out. Same notes, but
a whole different sound."

Bars 27 to 34, his notes exactly: the left hand's groups of five, the right hand's groups of three, his tune and his kick.
No held strings, no echo, a small room. The first note of each group is a little stronger, so that the groups are heard.

    dream-dry-1-piano             the grand, every note let go at once
    dream-dry-2-cellos-marimba    fives plucked by the cellos, threes on the marimba
    dream-dry-3-synth-sequencer   short synth plucks, like a 1970s sequencer

Muse's bounced bows (spic) blur at this speed: each sixteenth falls only 1 dB before the next, so they are not here.

    .venv\\Scripts\\python projects\\27-howto-music\\dry_dream.py
"""
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.signal import correlate

import audition
import cradle_orbit as co
import full_15a as f
import pizzicato as pz
import real_kick
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS
from continuo.space import room
from cradle_orbit import Loop
from sketches import OUT
from tremolo_pizz import BEAT

FIRST, BARS = 27, 8
SIZE = round((BARS * 4 * BEAT + 2) * SR)
fit = lambda x: pad_to(np.asarray(x, float), SIZE)[:SIZE]


def on_the_beat(x, notes):
    """`x` moved so that its attacks, taken together, fall on its notes' beats; and by how many ms."""
    e = np.log(np.convolve((x ** 2).mean(axis=1), np.ones(240) / 240, "same")[::48] + 1e-7)
    rise = np.maximum(np.diff(e, prepend=e[0]), 0)
    grid = np.zeros(len(rise))
    for n in notes:
        grid[round((Loop.LEAD + float(n.onset) * BEAT) * 1000)] = 1
    c = correlate(rise, np.convolve(grid, np.ones(9), "same"), "full")
    mid = len(grid) - 1
    lag = int(np.argmax(c[mid - 110:mid + 111])) - 110
    k = round(lag * SR / 1000)
    return fit(x[k:] if k >= 0 else np.pad(x, ((-k, 0), (0, 0)))), lag


def short(notes, secs):
    return [replace(n, dur=F(1, 4), secs=secs, at=Loop.LEAD + float(n.onset) * BEAT) for n in notes]


def plucks(notes):
    out = np.zeros((SIZE + 4 * SR, 2))
    for n in notes:
        key = midi(n.name)
        q = min((q for q in pz.takes("CelloEnsPizz") if abs(q["key"] - key) <= 4), key=lambda q: abs(q["key"] - key) + q["spread"] / 5 + q["rise"] / .03)
        y, on = pz.pluck("CelloEnsPizz", q["name"], key)
        a = max(round((Loop.LEAD + float(n.onset) * BEAT) * SR) - on, 0)
        y = y[:round(0.45 * SR)] * np.clip(np.linspace(3, 0, round(0.45 * SR))[:len(y)], 0, 1)[:, None]
        out[a:a + len(y)] += y * (n.vel / 50) ** 2
    return out[:SIZE]


def sequencer(notes, bright):
    """A sawtooth through a low-pass that snaps shut, drawn as partials so that nothing aliases."""
    out, t = np.zeros((SIZE + SR, 2)), np.arange(round(0.3 * SR)) / SR
    for n in notes:
        hz = 440 * 2 ** ((midi(n.name) - 69) / 12)
        cut = 250 + bright * np.exp(-t / 0.045)
        y = sum(np.sin(2 * np.pi * hz * m * t) / m / np.sqrt(1 + (hz * m / cut) ** 4) for m in range(1, int(8000 / hz) + 1))
        y *= np.minimum(1, t / 0.002) * np.exp(-t / 0.09) * np.clip((0.3 - t) / 0.03, 0, 1) * (n.vel / 50) ** 2
        a = round((Loop.LEAD + float(n.onset) * BEAT) * SR)
        out[a:a + len(t)] += y[:, None]
    return out[:SIZE]


def marimba(notes):
    return audition.vsco(short(notes, 0.4), 64, "mar")


if __name__ == "__main__":
    s, p = f.compose()
    a = (FIRST - 1) * 4
    inside = lambda ns: [replace(n, onset=n.onset - a) for n in sorted(ns, key=lambda n: n.onset) if a <= n.onset < a + BARS * 4]
    lead = lambda ns, group: [replace(n, vel=54 if i % group == 0 else 44) for i, n in enumerate(ns)]
    five, three = inside(p.hands["five"]), inside(p.hands["three"])
    played = {id(n) for hand in p.hands.values() for n in hand}
    low = inside([n for n in p.notes if n.staff == "lh" and id(n) not in played])  # the bar's bass note
    five = lead(five, 5)
    three = lead(three, 3)
    song = inside([n for n in p.notes if n.staff == "song"])
    print(len(five), "in fives,", len(three), "in threes,", len(low), "bass,", len(song), "tune", flush=True)
    grand = lambda ns, secs: f.keys(short(ns, secs), 64, "Piano")
    tune = on_the_beat(f.keys([replace(n, at=Loop.LEAD + float(n.onset) * BEAT, secs=min(float(n.dur) * BEAT * .9, 1.2)) for n in song], 64, "Upright Piano"), song)[0]
    basses = on_the_beat(grand(low, 0.5), low)[0]
    hits = [(Loop.LEAD + float(at - a) * BEAT, force, second) for at, force, second in p.hits if a <= at < a + BARS * 4]
    kick = real_kick.played("pedal", hits, SIZE)
    top = lambda x: np.percentile(co.loudness(x, 0.4), 90)
    for name, hand5, hand3 in (("1-piano", lambda: grand(five, 0.09), lambda: grand(three, 0.09)),
                               ("2-cellos-marimba", lambda: plucks(five), lambda: marimba(three)),
                               ("3-synth-sequencer", lambda: sequencer(five, 1500), lambda: sequencer(three, 2600))):
        (x5, m5), (x3, m3) = on_the_beat(fit(hand5()), five), on_the_beat(fit(hand3()), three)
        side = lambda x, pan: x * np.array([1 - max(pan, 0), 1 + min(pan, 0)])
        parts = [tune, side(x5, -.25) * 10 ** ((top(tune) - 3 - top(x5)) / 20), side(x3, .25) * 10 ** ((top(tune) - 5 - top(x3)) / 20),
                 basses * 10 ** ((top(tune) - 6 - top(basses)) / 20)]
        music = room(sum(parts), mix=0.1, rt60=0.5)[:SIZE]
        x = music + kick * 10 ** ((real_kick.felt(music) - 1 - real_kick.felt(kick)) / 20)
        fade = (np.minimum(1, np.arange(SIZE)[::-1] / SR) * np.minimum(1, np.arange(SIZE) / 96))[:, None]
        x = match_lufs(x * fade, -20)
        x = x * min(1, 10 ** (-1 / 20) / abs(x).max())
        write_wav(RENDERS / OUT / f"dream-dry-{name}.wav", x, norm=False)
        deep = []
        for y in (x5, x3):  # how far each falls between its sixteenths
            e = co.loudness(y, 0.01)
            step = BEAT / 4 * SR
            at = lambda q: np.array([e[min(round(Loop.LEAD * SR + (i + q) * step), SIZE - 1)] for i in range(BARS * 16)])
            deep.append(round(float(np.median(at(.2) - at(.9))), 1))
        print(f"{name}: {SIZE / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}; moved {-m5} and {-m3} ms; each sixteenth falls {deep} dB before the next", flush=True)
