"""Two things the ear objects to and Claude can't hear, as numbers. Both come from
Composer (Novelty-World), where they agreed with what Kyle said.

    clarity({"vn": x, "piano": y})  -> {"vn": 0.62, "piano": 0.41}
        Can each line be picked out? Kyle called a mix "a wall" when its average here
        was about half and its tune about a tenth.
    whine(x)                        -> Whine(peak_db, share_db, centroid_hz)
        Is there a thin, held, high tone? is_whiny() applies the limit.

Compare a mix with another version of itself: the numbers are for A against B, not
marks out of ten. When they disagree with Kyle's ear, the ear wins.
"""
from typing import NamedTuple

import numpy as np
from scipy import signal

from . import SR
from .mix import stereo

EDGES = 60 * 2 ** (np.arange(0, 22) / 3)  # third-octave bands, 60 Hz to 7.7 kHz


def _bands(x, sr):
    """Power in each third-octave band, every 85 ms: (bands, frames)."""
    f, _, z = signal.stft(stereo(x).mean(axis=1).astype(np.float32), sr, nperseg=8192, noverlap=4096)
    p = np.abs(z) ** 2
    return np.stack([p[(f >= lo) & (f < hi)].sum(axis=0) for lo, hi in zip(EDGES, EDGES[1:])])


def clarity(stems, start=0.0, end=None, gate_db=-35.0, sr=SR):
    """Per stem, 0 to 1: how much of it stands clear of all the others together.

    Each moment and pitch band of a line counts by how much of the line is there, and is
    clear when the line is louder than everything else in it. Every moment the line
    sounds counts the same, so a loud climax doesn't hide a buried verse. Score every
    line, not just the tune. Give it the seated, dry stems (mix_band's return_parts).
    Limits: mono, no hall, and two parts in unison count as each other's competition."""
    a, b = int(start * sr), None if end is None else int(end * sr)
    cut = {k: stereo(x)[a:b] for k, x in stems.items()}
    n = max(len(x) for x in cut.values())
    power = {k: _bands(np.pad(x, ((0, n - len(x)), (0, 0))), sr) for k, x in cut.items()}
    total = sum(power.values())
    out = {}
    for k, p in power.items():
        level = p.sum(axis=0)
        on = level > level.max() * 10 ** (gate_db / 10)
        if not level.max():
            continue  # silent here
        share = p[:, on] / level[on]
        out[k] = float((share * (p[:, on] > (total - p)[:, on])).sum(axis=0).mean())
    return out


class Whine(NamedTuple):
    peak_db: float      # strongest narrow band over 2 kHz, against the note's loudest moment
    share_db: float     # the same band against the held part's own energy: how alone it is
    centroid_hz: float  # where the held part's weight sits


def whine(x, held_from=0.5, sr=SR):
    """Measure one held note, from `held_from` seconds in. Composer's old flute read
    -0.2 dB, its glass pad -4, and the worst sound it kept -14."""
    m = stereo(x).mean(axis=1)
    size = 8192
    i = int(held_from * sr)
    seg = np.pad(m[i:i + size], (0, max(0, size - len(m[i:i + size]))))
    win = np.hanning(size)
    p = np.abs(np.fft.rfft(seg * win)) ** 2
    f = np.fft.rfftfreq(size, 1 / sr)
    p *= 2 / (size * np.sum(win**2))  # one-sided: the bins now sum to mean power
    k = 2048
    blocks = m[:max(len(m) // k, 1) * k]
    loudest = max(np.mean(blocks[j:j + k] ** 2) for j in range(0, max(len(blocks), 1), k))
    width = max(1, round(110 / f[1]))  # about a tone wide at 2 kHz
    strongest = np.convolve(p[f >= 2000], np.ones(width)).max()
    total = max(p.sum(), 1e-30)
    db = lambda r: float(10 * np.log10(max(r, 1e-12)))
    return Whine(db(strongest / max(loudest, 1e-30)), db(strongest / total), float((p * f).sum() / total))


def is_whiny(w):
    """Composer's limit: a narrow high band within 12 dB of the note's loudest moment, or
    within 18 dB when the whole sound sits above 2 kHz."""
    return w.peak_db > -12 or (w.centroid_hz > 2000 and w.peak_db > -18)
