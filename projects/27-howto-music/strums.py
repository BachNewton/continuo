"""Full guitar chords on the first beat of each measure: the pluck is the percussion, the ring the harmony.

The Crafter, five or six strings struck together low string first (20 ms from first to last), and
left to ring until the next one. The top strings are softer, since its high notes turn harsh.

    20-strums-soft, 20-strums-firm             the guitar alone: two touches, 14 s each
    20-strums-soft-piano, 20-strums-firm-piano the same over 18a on the Soft Piano, a two-minute loop

    .venv\\Scripts\\python projects\\27-howto-music\\strums.py
"""
import numpy as np
import soundfile as sf

from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import CRAFTER, Instrument, midi
from continuo.score import RENDERS
from continuo.space import room

from sketches import OUT, for_a_voice

BEAT = 60 / 138
SHAPES = ["a2 d3 a3 c#4 f#4", "b2 f#3 a3 d4 e4", "g2 b2 d3 a3 b3 f#4", "a2 e3 g3 d4 f#4"]  # Dmaj7/A, Bm11, Gmaj9, A13sus
TOUCH = {"soft": 55, "firm": 95}  # the recordings: touch 5, the least plucky, and touch 9
BEHIND = 7  # dB the guitar sits behind the piano


def strums(guitar, bars, size, first=0.01):
    """`bars`: one shape a measure. What rings past the end sounds over the beginning."""
    out = np.zeros((size, 2))
    for i, shape in enumerate(bars):
        keys = shape.split()
        for j, key in enumerate(keys):
            x = guitar.note(midi(key), (50, 42, 46, 42)[i % 4], 4 * BEAT + 0.02, release=0.35)
            k = round((first + i * 4 * BEAT + 0.02 * j / (len(keys) - 1)) * SR)
            soft = 10 ** (-max(0, midi(key) - 57) * 0.5 / 20)  # from A3 up, half a dB a key
            np.add.at(out, np.arange(k, k + len(x)) % size, x * soft)
    return out


if __name__ == "__main__":
    piano = sf.read(RENDERS / OUT / "18a-same-chords-soft.wav")[0]
    for name, layer in TOUCH.items():
        guitar = Instrument(CRAFTER, extend=False, tight=True, layer=layer, keyswitched=True)
        guitar.slope = -0.15
        guitar = guitar.even()
        alone = strums(guitar, [s for s in SHAPES for _ in (0, 1)], round(8.8 * 4 * BEAT * SR))
        write_wav(RENDERS / OUT / f"20-strums-{name}.wav", match_lufs(room(alone, mix=0.18, rt60=1.6), -20), norm=False)
        x = strums(guitar, [s for _ in range(4) for s in SHAPES for _ in range(4)], len(piano))
        wet = room(np.concatenate([x[-3 * SR:], x]), mix=0.22, rt60=2.0)[3 * SR:3 * SR + len(x)]
        y = match_lufs(piano + match_lufs(wet, lufs(piano) - BEHIND), -20)
        path = RENDERS / OUT / f"20-strums-{name}-piano.wav"
        write_wav(path, y, norm=False)
        print(name, "join", round(float(abs(y[0] - y[-1]).max()), 4), "peak", round(20 * np.log10(abs(y).max()), 1))
        for_a_voice(path)
