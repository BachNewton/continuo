"""The climb in bars 9 to 12, D D# E F, going somewhere. Kyle, on tremolo-3-climb-strings: "The tremolo is too spooky, like
eerie ... it needs to be softer. I do like the climb. It's a great opener, but it just gets lost. It's got to build to
something, even if that means we have to add something new."

Bars 9 to 16. Smooth bows are the sound; the tremolo is a shimmer about 10 dB under them, its top taken off, only in bars
11 and 12. The strings start low and swell, the violas join the cellos' climb an octave up from bar 10, and at Cmaj9:

    climb-warm-synth    the warm synth sings a high line over the wider chord, G, B, up to D, and down (it was violins: "Try
                        the warm synth"), and the harp runs up through G7 into the chord and keeps rolling, louder

He hears it "as a callback not an opening". The piano's tune stays on top (RH), with the violins under it and the harp well up.
His notes are all as he wrote them.

    .venv\\Scripts\\python projects\\27-howto-music\\climb.py
"""
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.signal import butter, sosfilt

import cradle_orbit as co
import full_15a as f
import real_kick
import taking_turns as tt
from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import RENDERS, by_staff, plate_shares
from cradle_orbit import LEVEL, STRINGS, Loop
from phrase import read
from sketches import OUT
from tremolo_pizz import BEAT, cut

FIRST, LAST = 9, 16
HIGH = "g5:2 b5:2 | d6:4 | a5:2 f#5:2 | g5:4"  # a | between bars
UP = "r:2 g3:1/4 b3:1/4 d4:1/4 f4:1/4 g4:1/4 b4:1/4 d5:1/4 f5:1/4"
ROLL = ["c3 g3 b3 e4 g4 e4 b3 g3", "c3 f#3 a3 d4 f#4 d4 a3 f#3", "b2 f#3 a3 d4 f#4 d4 a3 f#3", "e3 b3 d4 g4 a4 g4 d4 b3"]


def line(at, text, art="sus", staff="vn"):
    return [replace(MODEL, onset=F(at) + a, name=k, dur=n, staff=staff, art=art) for a, ks, n, _ in read(text.replace("|", "\n")) for k in ks]


if __name__ == "__main__":
    s, p = f.compose()
    notes = cut(p, FIRST, LAST)
    MODEL = next(n for n in notes if n.staff == "vn")
    bars = LAST - FIRST + 1
    size = round((bars * 4 * BEAT + 3) * SR)
    fit = lambda x: pad_to(x, size)[:size]
    t = np.arange(size) / SR - Loop.LEAD
    over = lambda *points: 10 ** (np.interp(t / (4 * BEAT), [q for q, _ in points], [g for _, g in points]) / 20)[:, None]
    bow = lambda ns, st: fit(muse.ride(muse.play(ns, 64, "4/4", st), ns, 64)[int(0.02 * SR):])
    of = lambda st: [n for n in notes if n.staff == st]
    piano = {st: fit(tt.soft_piano(of(st), 64)) for st in ("rh", "lh")}
    level = lufs(piano["rh"] + piano["lh"])
    piano["rh"] = piano["rh"] * 10 ** ((f.RIGHT + 4) / 20)
    base = dict(piano)
    at = lambda x, under: x * 10 ** ((level + under - lufs(x)) / 20)
    swell = over((0, -8), (2, -5), (3.7, 0), (4, 1), (6, 0), (8, -2))
    for st in STRINGS:
        base[st] = at(bow(of(st), st), LEVEL[st]) * swell
    base["join"] = at(bow(line(4, "d#4:4 | e4:4 | f4:4 | e4:4", staff="va"), "va"), LEVEL["va"]) * over((1, -5), (3.7, 2), (4, 2), (5, -2))
    shake = bow(line(8, "b3+g4:4 | b3+g4:4", "trem"), "vn") + bow(line(8, "e4:4 | f4:4", "trem", "va"), "va")
    shake = sosfilt(butter(2, 2200, fs=SR, output="sos"), shake, axis=0)
    base["shimmer"] = at(shake, LEVEL["vn"] - 1) * over((2, -14), (3.7, 2), (4.05, 0), (4.3, -60))
    lead = hybrid.voice([replace(n, at=None, secs=None) for n in line(16, HIGH)], 64, 0.35, width=0.3)
    high = at(fit(np.pad(lead, ((round(Loop.LEAD * SR), 0), (0, 0)))), LEVEL["vn"] - 2) * over((4, 0), (5.5, 2), (8, -2))
    hp = Loop("", bpm=64)
    for a, ks, n, _ in read(UP):
        hp.play(12 + a, ks, 40 + int((a - 2) * 8), n, until=16, staff="harp")
    for b, row in enumerate(ROLL):
        for i, k in enumerate(row.split()):
            hp.play(16 + b * 4 + F(i, 2), [k], 46 - (0 if i == 0 else 6), F(1, 2), until=20 + b * 4, staff="harp")
    harp = at(fit(by_staff(hp.stems())["harp"]), 5)
    hits = [(p.when(q) - (FIRST - 1) * 4 * BEAT, force, second) for q, force, second in p.hits if (FIRST - 1) * 4 <= q < LAST * 4]
    kick = real_kick.played("pedal", hits, size)
    for name, more in (("warm-synth", {"high": high, "harp": harp}),):
        parts = base | more
        wet = plate_shares(parts, decay_s=2.6, predelay_ms=30, hp_hz=200)
        parts = {k: x + 0.26 * wet[k][:size] for k, x in parts.items()}
        ref = parts["rh"] + parts["lh"]
        fade = (np.minimum(1, np.arange(size)[::-1] / (2 * SR)) * np.minimum(1, np.arange(size) / 96))[:, None]
        x = match_lufs((sum(parts.values()) + kick * 10 ** ((real_kick.felt(ref) + 1 - real_kick.felt(kick)) / 20)) * fade, -20)
        x = x * min(1, 10 ** (-1 / 20) / abs(x).max())
        write_wav(RENDERS / OUT / f"climb-{name}.wav", x, norm=False)
        by = lambda y: [float(round(10 * np.log10(np.mean(y[round(b * 4 * BEAT * SR):round((b + 1) * 4 * BEAT * SR)] ** 2) + 1e-12), 1)) for b in range(bars)]
        bows = sum(parts[st] for st in STRINGS)
        print(f"{name}: {size / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}\n  strings by bar {by(bows + parts['join'] + parts.get('high', 0))}\n"
              f"  shimmer {by(parts['shimmer'])}\n  all but the kick {by(sum(parts.values()))}", flush=True)
