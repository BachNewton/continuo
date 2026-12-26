"""Bars 98 to 102, then straight on to 107: the gentle piano into the big dream. Kyle, of the strings' build between them: 103 to 106
"just don't work. They either need to be reworked or dropped".

Bar 102 is D7b9, which leads home to the dream's G. The way there is made under the piano's last two bars: the strings swell, the
heartbeat comes up, the dream's fast figures start very quietly, the violins join his last climb (C, E flat) and fall to the
D that the dream's tune begins on, and the guitar has two soft strums before it starts to drive.

    .venv\\Scripts\\python projects\\27-howto-music\\into_dream.py
"""
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
import soundfile as sf

import opening_guitar as og  # points choices at draft 2's stems
import choices as ch
import full_15a as f
import journey_2 as q
import taking_turns as tt
from join_95 import LEFT, NAMES, RIGHT

A, B = 98, 108  # in the clip's own bars: 103 is the piece's 107
FIGURES = {101: ("c3 g3 b3 d4 g3", None), 102: ("d3 a3 c4 eb4 a3", "f#4 a4 c5")}


def main():
    c = ch.Cut(A, B)
    s, model = c.stems, q.L["lh"][0]
    at = lambda m, beat=0: F((m - A) * 4) + F(beat)
    soft = lambda ns: c.fit(tt.soft_piano(sorted(ns, key=lambda n: n.onset), 64))
    new = lambda m, beat, k, d, v, rings=None: replace(model, name=k, onset=at(m, beat), dur=F(d), hold=None, vel=v, secs=float(rings or d) * ch.BEAT, at=ch.Loop.LEAD + float(at(m, beat)) * ch.BEAT)

    right, left = soft(c.notes(q.L["rh"], A, 102)) * 10 ** (f.RIGHT / 20), soft(c.notes(q.L["lh"], A, 102))
    mid = right.mean(axis=1, keepdims=True)
    right = mid + .4 * (right - mid)
    as_was = 10 ** ((c.level(s["Piano"], 98, 101) - c.level(ch.wet(right + left), 98, 101)) / 20)
    parts = {"piano": ch.wet(right * 10 ** (RIGHT / 20) + left * 10 ** (LEFT / 20)) * as_was}

    runs = [new(m, F(i, 4), row.split()[i % len(row.split())], F(1, 4), 42 + (4 if i % len(row.split()) == 0 else 0), 1) for m, rows in FIGURES.items() for row in rows if row for i in range(16)]
    fast = ch.wet(soft(runs))
    parts["fast"] = fast * 10 ** ((c.level(s["Piano"], 98, 101) - c.level(fast, 102, 102)) / 20) * c.gain((101, -18), (102, -9), (103, -2))

    for st, name in NAMES.items():
        ns = [replace(n, dur=min(n.dur, at(103) - n.onset)) for n in c.notes(q.L[st], A, 102)]
        ns = [n for n in ns if n.onset < at(103)]
        early = [n for n in q.L[st] if n.onset < (A - 1) * 4 < n.onset + n.dur]  # what is already sounding when the clip starts
        ns += [c.on(replace(n, dur=n.onset + n.dur - (A - 1) * 4, hold=None), F(0)) for n in early]
        if st == "vn":
            ns += [replace(ns[0], name=k, onset=at(102, beat), at=ch.Loop.LEAD + float(at(102, beat)) * ch.BEAT, dur=F(1), hold=None, vel=50) for beat, k in ((2, "c5"), (3, "eb5"))]
            ns += [replace(ns[0], name="d5", onset=at(103), at=ch.Loop.LEAD + float(at(103)) * ch.BEAT, dur=F(4), hold=None, vel=50)]
        x = ch.wet(ch.bowed(c, sorted(ns, key=lambda n: n.onset), st))
        parts[st] = c.like(x, s[name], 98, 101) * c.gain((100, -2), (101, 0), (102.9, 5), (103.2, 1), (104, -12))

    parts["heart"] = s["Heartbeat"] * c.gain((101, -4), (102.9, 4), (102.97, 4), (102.99, -80))
    strums = og.CHORDS[10].replace("a2 ", "")
    og.A = A
    g = og.guitar(c, [(102, beat + i * og.ROLL / ch.BEAT, k, 1.6, gain) for beat, gain in ((2, .5), (3, .8)) for i, k in enumerate(strums.split())])
    parts["strums"] = ch.wet(g) * 10 ** ((c.level(s["Piano"], 98, 101) - 2 - c.level(g, 102, 102)) / 20)

    lead, soften = round(ch.Loop.LEAD * ch.SR), round(.005 * ch.SR)
    start, place = round(106 * ch.BAR * ch.SR) + lead - soften, round((103 - A) * ch.BAR * ch.SR) + lead - soften
    for p in ch.DRAFT.glob("*.flac"):
        x, _ = sf.read(p, start=start, frames=c.size - place, always_2d=True)
        x[:soften] *= np.linspace(0, 1, soften)[:, None]
        out = np.zeros((c.size, 2))
        out[place:place + len(x)] = x
        parts["dream " + p.stem] = out * c.gain((107.96, 0), (107.99, 0), (108.96, 0), (108.985, -80))
    c.save("into-dream", parts)


if __name__ == "__main__":
    main()
