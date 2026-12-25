"""A deep, soft kick drum under any finished loop: the only drum, felt more than heard.

    -pulse   one soft beat, evenly, all the way through
    -heart   lub-dub, then a rest: a beat and its quieter echo

It is a low sine that sinks onto its note, with a rounded start and no click. The note is one the
piece's chords have in common, so it never argues with the bass.

    .venv\\Scripts\\python projects\\27-howto-music\\heartbeat.py [18a 18d 19a]
"""
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import match_lufs
from continuo.sampler import midi
from continuo.score import RENDERS

from sketches import OUT, for_a_voice

# file, beats a minute, beats between pulses, beats between lubs, lub to dub, the kick's note,
# seconds into the file of the first beat
LOOPS = {"18a": ("18a-same-chords-soft", 138, 2, 4, 1, "a1", 0.0), "18d": ("18d-never-lands-soft", 138, 2, 4, 1, "f#1", 0.0),
         "19a": ("19a-taking-turns", 64, 1, 2, 0.5, "g1", 0.06)}
OVER = 3  # dB the kick stands above the music's own low end (its 95th percentile): so deep, it still sounds softer


def kick(note, seconds=0.8):
    t = np.arange(int(seconds * SR)) / SR
    f = 440 * 2 ** ((midi(note) - 69) / 12) * (1 + 0.45 * np.exp(-t / 0.03))
    swell = np.sin(np.pi / 2 * np.minimum(t / 0.014, 1)) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * swell * np.exp(-t / 0.17)
    x += 0.12 * np.tanh(2 * x)  # a little of the overtones, so small speakers have something to play
    return x * np.minimum(1, (seconds - t) / 0.1)


def low(x):
    y = sosfiltfilt(butter(4, 150, "low", fs=SR, output="sos"), x)
    return np.sqrt(np.convolve(y ** 2, np.ones(4800) / 4800, "same"))


def beats(size, note, bpm, apart, first, second=None):
    """The loop's hits; one near the end rings over into the beginning."""
    out, one, beat = np.zeros(size), kick(note), 60 / bpm * SR
    for i in range(round(size / (apart * beat))):
        for at, force in ((0, 1.0), (second, 0.6)):
            if at is not None:
                k = round(first * SR + (i * apart + at) * beat)
                np.add.at(out, np.arange(k, k + len(one)) % size, force * one)
    return out


def under(which):
    name, bpm, even, pair, dub, note, first = LOOPS[which]
    x = sf.read(RENDERS / OUT / f"{name}.wav")[0]
    floor = np.percentile(low(x.mean(axis=1)), 95)
    for kind, args in (("pulse", (even, first)), ("heart", (pair, first, dub))):
        k = beats(len(x), note, bpm, *args)
        k *= floor * 10 ** (OVER / 20) / low(k).max()
        path = RENDERS / OUT / f"{name}-{kind}.wav"
        y = match_lufs(x + k[:, None], -20)
        write_wav(path, y, norm=False)
        print(name, kind, f"{len(x) / SR * bpm / 60 / args[0]:.2f} rounds in the loop; step at the join {abs(y[0] - y[-1]).max():.4f};",
              f"kick peak {20 * np.log10(abs(k).max()):.1f} dBFS, music's peak {20 * np.log10(abs(x).max()):.1f}")
        for_a_voice(path)


if __name__ == "__main__":
    for which in sys.argv[1:] or LOOPS:
        under(which)
