"""The heartbeat on real drums. Kyle: "Why can't we just use a actual drum sample? Kick pedal. The
pitching up an octave did not work." Three recordings, played softly as a thump-thump, under the
first 30 seconds of his own 15a. Nothing is pitched or filtered.

`whole`: "This one or the first one. Even louder." The pedal and the concert drum through all of
15a, LOUDER dB up from there.

    pedal    a rock kit's kick pedal, its softest strokes (Naked Drums, Wilkinson Audio, CC-BY 4.0: credit it)
    concert  an orchestral bass drum, soft and short (VSCO 2, CC0)
    muted    an orchestral bass drum with a hand on the skin (VSCO 2, CC0)

    .venv\\Scripts\\python projects\\27-howto-music\\real_kick.py [whole]
"""
import sys
from functools import lru_cache

import numpy as np
import soundfile as sf

from continuo import SR
from continuo.audio_io import write_wav
from continuo.kit import PIECES, _gain, _layer, _matches, _sample
from continuo.mix import _k_weight, lufs, match_lufs
from continuo.sampler import ROOT
from continuo.score import RENDERS
from heartbeat import kick, low
from sketches import OUT

VSCO = next((ROOT / "references/samples/vsco2").glob("VSCO-2-CE*"))
CONCERT = {"concert": [[f"Percussion/BDrumNewhit_v3_rr{i}_Sum.wav" for i in (1, 2)], [f"Percussion/BDrumNewhit_v2_rr{i}_Sum.wav" for i in (1, 2)]],
           "muted": [[f"VSCO 1 Percussion/drums/bass/bdrum_muted_mp_{i}.wav" for i in (1, 2)]] * 2}
MICS = {"direct": 1.0, "overhead": 0.5, "room": 0.6}
KINDS = ("pedal", "concert", "muted")


def _ready(x):
    """From 3 ms before the hit, at full scale for its loudest 10 ms."""
    e = np.sqrt(np.convolve((x ** 2).mean(axis=1), np.ones(480) / 480, "same"))
    start = max(0, int(np.argmax(e > e.max() * 0.1)) - 144)
    return x[start:] / e.max()


@lru_cache(maxsize=None)
def hit(kind, take, dub=False):
    """One stroke. `dub`: the second thump, played a little softer where the recordings allow."""
    if kind == "pedal":
        key, layers = PIECES["kick"]
        vel, found = (26 if dub else 36), []
        for mic, names in layers.items():
            for name in names:
                for r in _layer(name):
                    if _matches(r, key, vel, take) and r["_path"] is not None:
                        found.append(_sample(r["_path"]) * _gain(r, vel) * MICS[mic])
        x = np.zeros((max(map(len, found)), 2))
        for y in found:
            x[:len(y)] += y
        return _ready(x)
    files = CONCERT[kind][dub]
    return _ready(_sample(VSCO / files[take % len(files)]).astype(float))


def played(kind, thumps, size):
    """`thumps`: (seconds, force, is it the second of its pair)."""
    out = np.zeros((size, 2))
    for i, (at, force, dub) in enumerate(thumps):
        x, k = hit(kind, i // 2, dub) * force, round(at * SR) - 144
        a = max(k, 0)
        x = x[a - k:][:size - a]
        out[a:a + len(x)] += x
    return out


LOUDER = 6
SLOW = ((0, 1, False), (.5, .8, True), (2, .9, False), (2.5, .7, True))
QUICK = ((0, 1, False), (.25, .8, True), (2, .9, False), (2.25, .7, True))
ONCE, NONE = SLOW[:2], ()
# bar by bar: slow pairs, quicker ones as the strings turn to synth, one a bar under the long notes
# of 20 to 22, silence in the tune's empty bar 24, and slowly back
BARS15 = [SLOW] * 12 + [QUICK] * 7 + [ONCE] * 4 + [NONE] + [ONCE] * 4 + [SLOW] * 4


def whole():
    beat = 60 / 64
    music = sf.read(RENDERS / OUT / "15a-the-long-way-round-kyle.wav")[0]
    size = len(music)
    thumps = [(0.06 + (b * 4 + x) * beat, f, dub) for b, bar in enumerate(BARS15) for x, f, dub in bar]
    level = felt(sine_like(music[:30 * SR])) + LOUDER
    for kind in ("concert", "pedal"):
        d = played(kind, thumps, size + 4 * SR)
        d[:4 * SR] += d[size:]  # the last strokes ring into the beginning
        d = d[:size] * 10 ** ((level - felt(d[:30 * SR])) / 20)
        x = match_lufs(music + d, -21.8)  # room for the pedal's peaks, and the same for both
        top = abs(x).max()
        x *= min(1, 10 ** (-1 / 20) / top)
        write_wav(RENDERS / OUT / f"15a-kyle-kick-{kind}.wav", x, norm=False)
        s = np.array([10 * np.log10(np.mean(x[i:i + SR] ** 2)) for i in range(0, size - SR, SR // 2)])
        print(f"{kind:8} {size / SR:.2f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB (was {20 * np.log10(top):.1f}); drum {felt(d) - felt(music):+.1f} dB against the music's loudest tenth of a second; "
              f"biggest rise {np.diff(s).max():.1f} dB, join {abs(x[0] - x[-1]).max():.4f}")


def sine_like(music):
    """The synthetic heartbeat at the level Kyle called better, to measure the drums by."""
    size, beat = len(music), 60 / 64
    sine = np.zeros((size, 2))
    for b in range(0, 32, 4):
        for x, force, _ in SLOW:
            one, k = kick("g1") * force, round((0.06 + (b + x) * beat) * SR)
            sine[k:k + len(one)] += one[:size - k, None]
    return sine * np.percentile(low(music.mean(axis=1)), 95) * 10 ** (11 / 20) / low(sine.mean(axis=1)).max()


def felt(x):
    """Loudness, as the ear weighs it, of the loudest tenth of a second."""
    p = (_k_weight(x, SR) ** 2).mean(axis=1)
    return 10 * np.log10(np.convolve(p, np.ones(4800) / 4800, "same").max())


if __name__ == "__main__" and "whole" in sys.argv:
    whole()
elif __name__ == "__main__":
    size, beat = 30 * SR, 60 / 64
    music = sf.read(RENDERS / OUT / "15a-the-long-way-round-kyle.wav", frames=size)[0]
    thumps = [(0.06 + (b + x) * beat, f, dub) for b in range(0, 32, 4) for x, f, dub in SLOW]
    sine = sine_like(music)
    fade = np.minimum(1, np.arange(size)[::-1] / SR)[:, None]
    for kind in KINDS:
        d = played(kind, thumps, size)
        d *= 10 ** ((felt(sine) - felt(d)) / 20)
        x = match_lufs(music + d, -20)
        write_wav(RENDERS / OUT / f"kick-{kind}-in-15a.wav", x * fade, norm=False)
        s, f = np.abs(np.fft.rfft(d.mean(axis=1))) ** 2, np.fft.rfftfreq(size, 1 / SR)
        share = lambda a, b: 10 * np.log10(s[(f >= a) & (f < b)].sum() / s.sum())
        print(f"{kind:8} drum peak {20 * np.log10(abs(d).max()):.1f} dB, music's {20 * np.log10(abs(music).max()):.1f}, mix {20 * np.log10(abs(x).max()):.1f}; {lufs(x):.1f} LUFS;",
              f"strongest {f[s.argmax()]:.0f} Hz; under 70 Hz {share(0, 70):.0f}, 70-200 {share(70, 200):.0f}, 200-2000 {share(200, 2000):.0f}, over 2000 {share(2000, 20000):.0f} dB")
