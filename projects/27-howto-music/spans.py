"""A part of a long piece, kept only where it can be heard. In the whole journey most parts play for a fraction of the 8 minutes,
so levelling, filtering and reverb are done on that fraction, and several parts at a time (numpy and scipy let go of Python's lock).

Spans start on a tenth of a second, so that loudness is measured on the same blocks as over the whole piece.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import signal

from continuo import SR
from continuo.fx import eq
from continuo.mix import eq_stereo, lufs, plate_ir
from continuo.space import room_ir

BLOCK = SR // 10
FLOOR = 10 ** (-120 / 20)  # against the part's own peak


class Curve:
    """A gain over time: `at(a, b)` gives it for samples a to b, one column."""
    def __init__(self, at):
        self.at = at


class Sound:
    def __init__(self, start, y):
        self.start, self.y = start, y

    @property
    def end(self):
        return self.start + len(self.y)

    def __mul__(self, k):
        return Sound(self.start, self.y * (k.at(self.start, self.end) if isinstance(k, Curve) else k))

    def __add__(self, other):
        a, b = min(self.start, other.start), max(self.end, other.end)
        out = np.zeros((b - a, 2))
        for s in (self, other):
            out[s.start - a:s.end - a] += s.y
        return Sound(a, out)

    def eq(self, *bands):
        return Sound(self.start, eq_stereo(self.y, *bands))

    def narrowed(self, k):
        mid = self.y.mean(axis=1, keepdims=True)
        return Sound(self.start, mid + k * (self.y - mid))

    def cut(self, a, b):
        """Samples a to b, silent where there is nothing."""
        out = np.zeros((b - a, 2))
        lo, hi = max(a, self.start), min(b, self.end)
        if hi > lo:
            out[lo - a:hi - a] = self.y[lo - self.start:hi - self.start]
        return out

    def lufs(self):
        return lufs(self.y)


def heard(x):
    """An (n, 2) array, or a memory-mapped one, as a Sound: from where it starts to a quarter of a second after it ends."""
    n = len(x)
    top = np.array([np.abs(x[i:i + BLOCK * 100]).max() for i in range(0, n, BLOCK * 100)])
    limit, loud = top.max() * FLOOR, []
    for i, peak in enumerate(top):
        if peak > limit:
            part = np.abs(x[i * BLOCK * 100:(i + 1) * BLOCK * 100]).max(axis=1)
            loud += [i * 100 + j for j in np.flatnonzero(np.maximum.reduceat(part, np.arange(0, len(part), BLOCK)) > limit)]
    a, b = loud[0] * BLOCK, min((loud[-1] + 4) * BLOCK, n)
    return Sound(a, np.asarray(x[a:b], float))


def together(jobs, at_once=8):
    """Each of `jobs` ({name: function}) done, several at a time."""
    with ThreadPoolExecutor(at_once) as pool:
        return dict(zip(jobs, pool.map(lambda work: work(), jobs.values())))


def total(sounds, size):
    out = np.zeros((size, 2))
    for s in sounds:
        n = min(s.end, size) - s.start
        out[s.start:s.start + n] += s.y[:n]
    return out


def plates(sends, size, decay_s, predelay_ms, hp_hz):
    """continuo.mix.plate_shares, for Sounds."""
    ir = plate_ir(decay_s, predelay_ms, .5, seed=0, sr=SR)

    def tail(s):
        more = np.concatenate([s.y.mean(axis=1), np.zeros(SR // 2)])
        m = eq(more, ("highpass", hp_hz, .7), ("lowpass", 8000.0, .7), sr=SR)
        return Sound(s.start, signal.fftconvolve(m[:, None], ir, axes=0))
    wet = together({k: (lambda s=s: tail(s)) for k, s in sends.items()})
    rms = lambda sounds, n: np.sqrt(np.mean(total(sounds, n) ** 2))
    gain = rms(sends.values(), size) / rms(wet.values(), size + len(ir) - 1)
    return {k: s * gain for k, s in wet.items()}


def room(s, mix, rt60):
    """continuo.space.room, for a Sound."""
    y = np.concatenate([s.y, np.zeros((round(rt60 * 1.2 * SR), 2))])
    wet = np.stack([signal.fftconvolve(s.y[:, i], room_ir(rt60, seed=i, sr=SR)) for i in (0, 1)], axis=1)
    wet = np.pad(wet, ((0, max(len(y) - len(wet), 0)), (0, 0)))[:len(y)]
    return Sound(s.start, y + mix * wet * np.sqrt((y ** 2).sum(axis=0) / np.maximum((wet ** 2).sum(axis=0), 1e-24)))
