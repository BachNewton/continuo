"""Bars 111 to the end of draft 2, with one more moment for the horn. Kyle, of the horn at 84: "definitely don't touch, but it might
be add somewhere else", and of horn and viola together: "maybe we want to hear it just once more. Or maybe once it's just enough".

    1-with-the-viola    115 to 118: the big dream falls away and the two of them have its last held notes alone
    2-last-word         127: after the harp's last note, Coming home's own D B G D, low on the horn

    .venv\\Scripts\\python projects\\27-howto-music\\last_horn.py
"""
from dataclasses import replace
from fractions import Fraction as F

import choices as ch
import journey_2 as q
from continuo.score import RENDERS

ch.DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 2.parts"
A, B = 111, 129


def line(c, model, notes):
    return [replace(model, name=k, onset=F((m - A) * 4) + F(at), dur=F(d), hold=None, vel=v, secs=None, art="sus", at=ch.Loop.LEAD + float((m - A) * 4 + F(at)) * ch.BEAT) for m, at, k, d, v in notes]


def main():
    c = ch.Cut(A, B)
    s, model = c.stems, q.L["horn"][0]
    level = c.level(s["Violins"], 119, 122)
    # with the viola: her notes from draft 2, both of them on it, as in the first dream (she 5 or 6 dB behind)
    two = [(115, 0, "e4", 8, 54), (117, 0, "d5", 2, 56), (117, 2, "d4", 6, 52)]
    horn, viola = ch.bowed(c, line(c, model, two), "horn"), ch.bowed(c, line(c, model, two), "solo")
    swell = c.gain((115, -3), (116, 2), (117, 1), (117.6, 0), (118.6, -3), (119.1, -40))
    horn = ch.wet(horn, .35) * 10 ** ((level + 4 - c.level(horn, 115, 117)) / 20)
    viola = ch.gentle(viola) * 10 ** ((level - 1 - c.level(viola, 115, 117)) / 20)
    away = c.gain((114.9, 0), (115.3, -14), (116, -30), (118.9, -30), (119, 0))
    parts = {k: x for k, x in s.items() if k not in ("Solo viola", "Horns", "Guitar", "Piano", "Heartbeat")}
    c.save("last-horn-1-with-the-viola", parts | {"her": s["Solo viola"] * c.gain((114.9, 0), (115, -80)), "low": s["Horns"] * c.gain((114.95, 0), (115.2, -80)), "two": (horn + viola) * swell,
                                                 "guitar": s["Guitar"] * c.gain((114.95, 0), (115.4, -16), (115.75, -80)), "piano": s["Piano"] * away, "heart": s["Heartbeat"] * c.gain((115, 0), (116, -6), (118.8, -6), (119, 0))})
    # the last word
    end = [(127, 2, "d4", F(1, 3), 48), (127, F(7, 3), "b3", F(1, 3), 48), (127, F(8, 3), "g3", F(1, 3), 48), (127, 3, "d4", 5, 50)]
    last = ch.bowed(c, line(c, model, end), "horn") * c.gain((127, 0), (128, 0), (129.2, -10))
    c.save("last-horn-2-last-word", s | {"last": ch.wet(last, .4) * 10 ** ((level + 2 - c.level(last, 127, 128)) / 20)})


if __name__ == "__main__":
    main()
