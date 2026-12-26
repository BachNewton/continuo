"""A synth that doubles the kick's rhythm in the dream, so that small speakers have it. Kyle: "This would be risky ... some
kind of synth instrument to double the rhythm of the 16th rhythm of the kick pedal in the dream sequence. I'm just thinking
on most speakers, that's not even going to be heard. And it's a really powerful rhythm."

The pedal is strongest at 74 Hz, which a phone or a laptop hardly plays. The pulse is his rhythm exactly, on two notes of
each chord between D4 and B4 (290 to 500 Hz): rounded, soft at the front, ringing into the next one: "hold out the notes
longer and louder". Through a phone-like filter it is what carries the rhythm; the pedal alone nearly disappears.

    pulse-longer    bars 25 to 34 with the pulse

    .venv\\Scripts\\python projects\\27-howto-music\\pulse.py
"""
import numpy as np
from scipy.signal import butter, sosfilt

import cradle_orbit as co
import full_15a as f
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import midi
from continuo.score import RENDERS
from sketches import OUT

NOTES = {25: "b4 f#4", 27: "g4 d4", 29: "a4 d4", 31: "b4 e4", 33: "a4 e4", 35: "a4 d4"}  # from this bar
UNDER = -2  # dB against the tune, their loudest moments


def ring(notes, size):
    """`notes`: (seconds, name, force)."""
    out = np.zeros((size + 2 * SR, 2))
    t = np.arange(int(1.1 * SR)) / SR
    env = np.minimum(1, t / 0.006) * np.exp(-t / 0.2) * np.clip((1.1 - t) / 0.1, 0, 1)
    for at, k, force in notes:
        hz = 440 * 2 ** ((midi(k) - 69) / 12)
        for side, cents in enumerate((-4, 4)):  # a little apart, left and right
            w = 2 * np.pi * hz * 2 ** (cents / 1200) * t
            a = round(at * SR)
            out[a:a + len(t), side] += (np.sin(w) + 0.35 * np.sin(2 * w) + 0.15 * np.sin(3 * w)) * env * force
    return out[:size]


def pulse(p, size):
    notes = []
    for at, force, second in p.hits:
        bar = int(at // 4) + 1
        if 25 <= bar <= 36:
            notes += [(p.when(at), k, force * (0.7 if i else 1)) for i, k in enumerate(NOTES[max(b for b in NOTES if b <= bar)].split())]
    return ring(notes, size)


if __name__ == "__main__":
    s, p = f.compose()
    wet = f.perform(s, p, singer="grand")
    size, bar = len(wet["kick"]), 240 / p.bpm * SR
    a, b = round(24 * bar), round(34 * bar)
    y = pulse(p, size)
    top = lambda x: np.percentile(co.loudness(x[a:b], 0.05), 98)
    y *= 10 ** ((top(wet["song"]) + UNDER - top(y)) / 20)
    music = sum(wet.values())
    small = lambda x: sosfilt(butter(4, [300, 9000], "bandpass", fs=SR, output="sos"), x, axis=0)
    cut = lambda x: x[a:b + SR] * (np.minimum(1, np.arange(b - a + SR) / 2400) * np.minimum(1, np.arange(b - a + SR)[::-1] / SR))[:, None]
    grid = [round((p.when(q / 4) - 24 * 4 * 60 / p.bpm) * SR) for q in range(24 * 16, 34 * 16)]
    hit = {float(at) for at, *_ in p.hits}
    on = np.array([q / 4 in hit for q in range(24 * 16, 34 * 16)])
    for name, x in (("longer", music + y), (None, small(music + y)), (None, small(music))):
        x = match_lufs(cut(x), -20)
        x *= min(1, 10 ** (-1 / 20) / abs(x).max())
        if name:
            write_wav(RENDERS / OUT / f"pulse-{name}.wav", x, norm=False)
        n = np.array([10 * np.log10((x[max(g, 0):max(g, 0) + 2400] ** 2).mean() + 1e-12) for g in grid])
        print(f"{name or 'small speaker'}: {len(x) / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}; his sixteenths over the silent ones {n[on].mean() - n[~on].mean():+.1f} dB", flush=True)
