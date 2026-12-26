"""The guitar's dream (39 to 46 of draft 2) with a warmer guitar. Kyle: "for the EQ of the guitar, you gotta bump the bass and
drop the treble". The guitar is as loud in each, so only its colour changes.

    .venv\\Scripts\\python projects\\27-howto-music\\guitar_eq.py
"""
import numpy as np

import choices as ch
from continuo import SR
from continuo.mix import eq_stereo
from continuo.score import RENDERS

ch.DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 2.parts"
WARM = {"1-as-it-is": (), "2-warmer": (("lowshelf", 220, .7, 4), ("highshelf", 2000, .7, -5)), "3-much-warmer": (("lowshelf", 220, .7, 7), ("highshelf", 1600, .7, -10))}


def share(x):
    spec, hz = np.abs(np.fft.rfft(x.mean(axis=1))) ** 2, np.fft.rfftfreq(len(x), 1 / SR)
    return {k: round(10 * np.log10(spec[(hz >= a) & (hz < b)].sum() / spec.sum()), 1) for k, a, b in (("under 250", 0, 250), ("250 to 2k", 250, 2000), ("over 2k", 2000, 20000))}


if __name__ == "__main__":
    c = ch.Cut(39, 46)
    was = c.stems["Guitar"]
    for name, curve in WARM.items():
        g = c.like(eq_stereo(was, *curve), was, 39, 46) if curve else was
        print(name, share(g))
        c.save("guitar-eq-" + name, c.stems | {"Guitar": g})
