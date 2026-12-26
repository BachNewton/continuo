"""Bars 85 to 98 of draft 4: the sequencer with the pulse on the heartbeat only. Kyle, of draft 3: "The pulse synth does not have to
play the hidden rhythm. You can drop that ... it does seem like it kind of has a crescendo. I think that's okay, but it gets too loud
... Maybe a little horn? Not sure. A lot's going on here."

    1-no-horn
    2-a-little-horn    three long notes far behind, one for each of the last chords
    3-strings          "maybe that part could have some strings, some of the favorite string parts that I liked": the shape of the
                       violins' line at 51 (a long note, a third down, a step down and held), twice, on these chords

    .venv\\Scripts\\python projects\\27-howto-music\\horn_87.py [strings]
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np

import choices as ch
import journey_4 as q
import melody_75 as m
import spans
from continuo.mix import plate

if __name__ == "__main__":
    m.FIRST, m.LAST, m.NAME = 85, 98, "sequencer-87"
    x = q.mixed()
    print("LUFS by bar from 86:", {k: [round(q.level(s, b, b), 1) for b in range(86, 98)] for k, s in x.items() if k in ("dry pulse", "dry sequencer5", "kick")})
    if "strings" in sys.argv:
        c, here = ch.Cut(89, 98), round(88 * ch.BAR * ch.SR)
        lines = {"vn": ((89, 0, "a5", 3), (89, 3, "f#5", 5), (91, 0, "e5", 8), (93, 0, "g5", 3), (93, 3, "e5", 5), (95, 0, "d5", 8)), "va": ((89, 0, "d4", 8), (91, 0, "b3", 8), (93, 0, "c4", 8), (95, 0, "b3", 4))}
        both = 0
        for st, notes in lines.items():
            ns = [replace(q.note(bar, at, k, d, 50, st), hold=None, secs=None) for bar, at, k, d in notes]
            y = ch.bowed(c, [c.on(n, n.onset - 88 * 4) for n in ns], st)
            both = both + y * 10 ** (((-30 if st == "vn" else -35) - c.level(y, 89, 94)) / 20)
        s = spans.Sound(here, ch.wet(both, .4)) * q.gain((89, -10), (90, 0), (95, 0), (96, -4), (97, -14))
        s = s * 10 ** ((-33 - q.level(s, 90, 94)) / 20)
        print("strings by bar", [round(q.level(s, b, b), 1) for b in range(89, 98)])
        m.save("3-strings", [*x.values(), s])
        sys.exit()
    m.save("1-no-horn", x.values())
    ns = [replace(q.note(bar, 0, k, 8, v), dur=F(15, 2), hold=None, secs=None) for bar, k, v in ((89, "a3", 46), (91, "b3", 48), (93, "c4", 46))]
    a = round(88 * ch.BAR * ch.SR)
    c = ch.Cut(89, 95)
    y = ch.bowed(c, [c.on(n, n.onset - 88 * 4) for n in ns], "horn")
    y = ch.eq_stereo(y, ("highshelf", 1500, .7, -6))
    far = spans.Sound(a, .4 * y + .8 * plate(y, decay_s=3.4, predelay_ms=60, hp_hz=200)[:len(y)])
    m.save("2-a-little-horn", [*x.values(), far * 10 ** ((-34 - q.level(far, 89, 94)) / 20)])
