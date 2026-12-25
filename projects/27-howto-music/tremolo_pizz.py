"""Clips of the full arrangement (full_15a.py) with other ways to play its strings. Kyle: "some tremolo, which I think
will build some of the rising tension, kind of moving from that G to G augment, but I don't know how the synthesizer
will handle it. I also want to try out some pizzicato at some point."

    tremolo-1-opening-strings   bars 1 to 4: Muse's recorded tremolo on G and G+, swelling, then the bow on Em/G
    tremolo-2-opening-synth     the same with the synth, whose tremolo is its loudness fluttering
    tremolo-3-climb-strings     bars 9 to 13: tremolo while the cellos climb D D# E F, let go on Cmaj9
    pizzicato-climb             bars 9 to 13: the VSCO cellos he liked pluck that climb, the bows hold softly under it

    .venv\\Scripts\\python projects\\27-howto-music\\tremolo_pizz.py
"""
from dataclasses import replace
from fractions import Fraction as F

import numpy as np

import cradle_orbit as co
import full_15a as f
import pizzicato as pz
import real_kick
import taking_turns as tt
from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import RENDERS, plate_shares
from cradle_orbit import LEVEL, STRINGS, Loop
from sketches import OUT

BEAT = 60 / 64
FLUTTER = 8.5  # a second: thirty-second notes here, about what a section's bows do
# the climb plucked: beat, note. The low note lands with the bar, its answer an octave up falls in the tune's gaps
PLUCKS = [(b * 4 + at, k, v) for b, (low, high) in enumerate((("d3", "d4"), ("d#3", "d#4"), ("e3", "e4"), ("f3", "f4")))
          for at, k, v in ((0, low, 1), (1.5, "b3", .6), (2.5, high, .8))] + [(16, "e3", 1)]


def cut(p, first, last, shift=True):
    """The notes sounding in bars `first` to `last`, cut to them, from beat 0."""
    a, b, out = (first - 1) * 4, last * 4, []
    for n in p.notes:
        s, e = max(n.onset, a), min(n.onset + n.dur, b)
        if s < e and (n.staff in STRINGS or n.onset >= a):
            at = None if n.staff in STRINGS else float(n.at) - a * BEAT
            out.append(replace(n, onset=s - a, dur=e - s, at=at, secs=None if n.staff in STRINGS else n.secs))
    return out


def split(notes, until, art):
    """`art` up to that beat, then the bow; a held note is two."""
    out = []
    for n in notes:
        if n.onset < until:
            out.append(replace(n, dur=min(n.dur, until - n.onset), art=art))
        if n.onset + n.dur > until:
            start = max(n.onset, until)
            out.append(replace(n, onset=start, dur=n.onset + n.dur - start))
    return sorted(out, key=lambda n: n.onset)


def clip(name, first, last, until=0, by="strings", plucked=False):
    s, p = f.compose()
    notes = cut(p, first, last)
    size = round(((last - first + 1) * 4 * BEAT + 3) * SR)
    fit = lambda x: pad_to(x, size)[:size]
    parts = {st: fit(tt.soft_piano([n for n in notes if n.staff == st], 64)) for st in ("rh", "lh")}
    piano = lufs(parts["rh"] + parts["lh"])
    parts["rh"] = parts["rh"] * 10 ** (f.RIGHT / 20)
    t = np.arange(size) / SR - Loop.LEAD
    for st in STRINGS:
        mine = [n for n in notes if n.staff == st]
        early = int(0.02 * SR)
        play = lambda ns: fit(np.pad(muse.ride(muse.play(ns, 64, "4/4", st), ns, 64), ((early, 0), (0, 0)))[int(0.04 * SR):])
        plain = play(mine)
        level = 10 ** ((piano + LEVEL[st] - lufs(plain)) / 20)
        x = plain * level
        if until and st != "cb":  # the basses hold: something must
            edge = until * BEAT
            swell = 10 ** (np.interp(t, [0, edge * 0.95, edge + 0.3], [-4, 4, 0]) / 20)[:, None]
            if by == "strings":
                y = play(split(mine, until, "trem"))
                shaking, still = y[:round(edge * SR)], x[:round(edge * SR)]
                y = y.copy()
                k = round((edge + Loop.LEAD) * SR)
                y[:k] *= 10 ** ((lufs(still) - lufs(shaking)) / 20)
                y[k:] *= level
                x = y * swell
            else:
                flat = split(mine, until, "sus")
                y = fit(np.pad(hybrid.voice(flat, 64, 0.5, width=0.6), ((round(Loop.LEAD * SR), 0), (0, 0))))
                y = y * 10 ** ((lufs(x) - lufs(y)) / 20)
                rate = FLUTTER * dict(vn=1.04, va=1, vc=.94)[st]  # sections never bow quite together
                rng = np.random.default_rng(len(st) + ord(st[1]))
                wander = np.interp(t, np.arange(0, size / SR + 1, 0.3), rng.normal(0, 0.5, len(np.arange(0, size / SR + 1, 0.3))))
                depth = np.interp(t, [0, edge * 0.9, edge], [0.45, 0.75, 0])
                x = y * (1 - depth * (0.5 + 0.5 * np.cos(2 * np.pi * rate * t + wander)))[:, None] * swell
        if plucked and st != "cb":
            x = x * 10 ** (-5 / 20)
        parts[st] = x
    if plucked:
        out = np.zeros((size + 4 * SR, 2))
        for i, (at, k, force) in enumerate(PLUCKS):
            key = pz.midi(k)
            near = sorted((q for q in pz.takes("CelloEnsPizz") if abs(q["key"] - key) <= 3), key=lambda q: abs(q["key"] - key) + q["spread"] / 5 + q["rise"] / .03)
            y, on = pz.pluck("CelloEnsPizz", near[0]["name"], key)
            a = max(round((Loop.LEAD + float(at) * BEAT + pz.SPEAKS) * SR) - on, 0)
            out[a:a + len(y)] += y * force
        loud = lambda x: np.percentile(co.loudness(x, 0.4), 90)
        x = out[:size]
        parts["pizz"] = x * 10 ** ((loud(parts["rh"] + parts["lh"]) - 2 - loud(x)) / 20)
    wet = plate_shares(parts, decay_s=2.6, predelay_ms=30, hp_hz=200)
    parts = {k: x + 0.26 * wet[k][:size] for k, x in parts.items()}
    music = sum(x for k, x in parts.items() if k in ("rh", "lh"))
    hits = [(p.when(at) - (first - 1) * 4 * BEAT, force, second) for at, force, second in p.hits if (first - 1) * 4 <= at < last * 4]
    kick = real_kick.played("pedal", hits, size)
    parts["kick"] = kick * 10 ** ((real_kick.felt(music) + 1 - real_kick.felt(kick)) / 20)
    fade = (np.minimum(1, np.arange(size)[::-1] / (2 * SR)) * np.minimum(1, np.arange(size) / 96))[:, None]
    x = match_lufs(sum(parts.values()) * fade, -20)
    x = x * min(1, 10 ** (-1 / 20) / abs(x).max())
    write_wav(RENDERS / OUT / f"{name}.wav", x, norm=False)
    str_ = sum(parts[st] for st in STRINGS)
    bar = [round(10 * np.log10(np.mean(str_[round(b * 4 * BEAT * SR):round((b + 1) * 4 * BEAT * SR)] ** 2) + 1e-12), 1) for b in range(last - first + 1)]
    m = co.loudness(parts["vc"], 0.02)[::240][: round((until or 8) * BEAT * 200)]
    spec = abs(np.fft.rfft(m - m.mean())) ** 2
    hz = np.fft.rfftfreq(len(m), 1 / 200)
    band = (hz > 4) & (hz < 20)
    print(f"{name}: {size / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}; strings by bar {bar}; cellos flutter {m.std():.1f} dB, strongest {hz[band][spec[band].argmax()]:.1f} Hz", flush=True)


if __name__ == "__main__":
    clip("tremolo-1-opening-strings", 1, 4, until=8)
    clip("tremolo-2-opening-synth", 1, 4, until=8, by="synth")
    clip("tremolo-3-climb-strings", 9, 13, until=16)
    clip("pizzicato-climb", 9, 13, plucked=True)
