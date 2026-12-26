"""Bars 59 to 69 of draft 2, where the triplets meet the climb. Kyle: the triplets "really start to build into something ... but then
it's dropped"; then, of draft 2's bar of almost nothing at 62: "that drop does not work at all". So nothing is dropped: his triplets
go on under the climb, on its own chords, until its sixteenths take over at 66, and the heartbeat never stops.

    .venv\\Scripts\\python projects\\27-howto-music\\climb_join.py
"""
from dataclasses import replace
from fractions import Fraction as F

import opening_guitar as og  # points choices at draft 2's stems, and has the firmer right hand
import choices as ch
import journey_2 as q
import real_kick
import taking_turns as tt

A, B = 59, 69
ROWS = {62: "g1 d2 b2 d3 g3 d3 b2 d3 g3 d3 b2 d2", 63: "g1 d#2 b2 d#3 g3 d#3 b2 d#3 g3 d#3 b2 d#2",
        64: "g1 e2 b2 e3 g3 e3 b2 e3 g3 e3 b2 e2", 65: "g1 f2 b2 f3 g3 f3 b2 f3 g3 b3 d4 f4"}
# how hard the triplets are played at 62 and by 66 (61 ends at 53), and the strings, piano and heartbeat in dB from 61
WAYS = {"1-straight-through": ((52, 57), (3, 2.5, 3), (0, 1)), "2-a-small-breath": ((44, 56), (-.5, .5, 3), (-2.5, 1))}
WAS = (-5, -4, 1)  # the strings' levels at 62, 63 and 65.7 in draft 2


def main():
    c = ch.Cut(A, B)
    s = c.stems
    model = next(n for n in q.L["lh"] if n.onset == (A - 1) * 4)
    rh = c.fit(og.tune(c.notes(q.L["rh"])))
    mid = rh.mean(axis=1, keepdims=True)
    rh = c.like(mid + .4 * (rh - mid), s["Piano"], 63, 69, 1)
    kick = real_kick.played("pedal", sorted([(ch.Loop.LEAD + float(h[0] - (A - 1) * 4) * ch.BEAT, h[1], h[2]) for h in q.HITS if (A - 1) * 4 <= h[0] < B * 4]
                            + [(ch.Loop.LEAD + (12 + at) * ch.BEAT, force, dub) for at, force, dub in ((0, 1, False), (.5, .8, True), (2, 1, False), (2.5, .8, True))]), c.size)
    kick = c.like(kick, s["Heartbeat"], 59, 61)
    keep = {k: x for k, x in s.items() if k not in ("Piano", "Harp", "Heartbeat", *STRINGS)}
    for name, ((soft, loud), strings, (dip, end)) in WAYS.items():
        run = [replace(model, name=k, onset=F((m - A) * 4) + F(i, 3), dur=F(1, 3), secs=(4 - i / 3) * ch.BEAT if i == 0 else .9, at=ch.Loop.LEAD + float((m - A) * 4 + F(i, 3)) * ch.BEAT,
                       vel=round(soft + (loud - soft) * (m - 62 + i / 12) / 4) + (4 if i == 0 else 0)) for m, row in ROWS.items() for i, k in enumerate(row.split())]
        lh = c.notes([n for n in q.L["lh"] if not 61 * 4 <= n.onset < 65 * 4]) + run
        lh = c.like(c.fit(tt.soft_piano(sorted(lh, key=lambda n: n.onset), 64)), s["Piano"], 59, 61)
        there = c.gain((61.95, 0), (62, strings[0] - WAS[0]), (63, strings[1] - WAS[1]), (65.7, strings[2] - WAS[2]))
        parts = keep | {k: s[k] * there for k in STRINGS} | {"harp": s["Harp"] * 10 ** (-5 / 20), "rh": ch.wet(rh), "lh": ch.wet(lh) * c.gain((61.95, 0), (62, dip), (65.9, end)),
                                                          "kick": kick * c.gain((61.9, 0), (62, dip), (65.9, 0))}
        c.save("climb-join-" + name, parts)


STRINGS = ("Violins", "Violas", "Cellos", "Basses")

if __name__ == "__main__":
    main()
