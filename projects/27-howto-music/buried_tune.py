"""Bars 86 to 94 of draft 2, the sequencer dry again, with the rhythm that is hidden in it. Kyle: "sometimes things will line up at
just the right beat, and the ear will hear it ring out ... You hear it syncopated ... we pull out that syncopated rhythm buried in
the polyrhythm, and we give it to something like maybe the warm synth".

The low voice goes round every five sixteenths and the high one every three, both starting again with each chord (32 sixteenths).

    1-where-they-meet    both start their rounds together (0, 15, 30), the low one starts as the high one tops its own (5, 20), or
                         both top at once (8, 23): gaps of 5 3 7 5 3 7 2. Each note is the one that rings out there
    2-the-leaps          every leap of the low voice, from its bottom to its top: 3 + 2 all the way through

    .venv\\Scripts\\python projects\\27-howto-music\\buried_tune.py [backing]
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import cello_heart as h  # points choices at draft 2's stems, and evens out the ringing A
import choices as ch
import dry_dream as dry
import full_15a as f
import journey_2 as q
import opening_guitar as og
import pulse
from continuo import hybrid
from continuo.sampler import midi

A, B = 86, 94
dream = lambda k: sorted(q.L["dry"]["sequencer" + k], key=lambda n: n.onset)


def tune(way):
    """[(sixteenth, name, sixteenths held)] from bar 87."""
    low, high = dream("5"), dream("3")
    up = lambda n: q.octave([n], 1)[0].name
    out = []
    for g in range(4):
        five, three = low[g * 32:g * 32 + 5], high[g * 32:g * 32 + 3]
        if way == "meet":
            at = {0: up(five[0]), 5: three[2].name, 8: up(five[3]), 15: up(five[0]), 20: three[2].name, 23: up(five[3]), 30: up(five[0])}
        else:
            at = {i: up(five[i % 5]) for i in range(32) if i % 5 in (0, 3)}
        spots = sorted(at)
        out += [(g * 32 + i, at[i], (nxt - i) if way == "meet" else 1.5) for i, nxt in zip(spots, [*spots[1:], 32])]
    return out


def main():
    c = ch.Cut(A, B)
    dry.SIZE = c.size
    s, model = c.stems, dream("5")[0]
    was = s["Warm synth"] + s["Warm synth, low"]
    here = lambda k: c.fit(f.kept(f"journey2-dry sequencer{k}", q.notes_of(f"dry sequencer{k}"), q.c.size, None)[round((A - 1) * ch.BAR * ch.SR):][:c.size])
    five, three = (here(k) * pan for k, pan in (("5", [1, .75]), ("3", [.75, 1])))
    three = c.like(three, five, 87, 94, -2)
    seq = c.like(ch.wet(five + three, .1), was, 87, 94, -1)
    on_a = c.gain((92.97, -80), (92.99, 0))
    piano = s["Piano"] * (1 - on_a) + ch.eq_stereo(s["Piano"], *h.EVEN) * on_a
    less = c.gain((86.98, 0), (87, -3))  # the heartbeat and the piano on it were as loud as the sequencer
    parts = {k: x for k, x in s.items() if k not in ("Warm synth", "Warm synth, low", "Piano", "Heartbeat")} | {"seq": seq, "piano": piano * less, "heart": s["Heartbeat"] * less}
    def sung(way, bright):
        ns = [c.on(replace(model, name=k, vel=54, art="sus", secs=None, hold=None, dur=F(held) / 4 * F(9, 10)), F(4) + F(at, 4)) for at, k, held in tune(way)]
        x = dry.on_the_beat(c.fit(hybrid.voice(q.flat(ns), 64, bright, width=.3)), ns)[0]
        return c.like(ch.wet(x, .22), seq, 87, 94, 1)

    if "backing" not in sys.argv:
        for i, (way, name, bright) in enumerate((("meet", "where-they-meet", .3), ("leaps", "the-leaps", .4)), 1):
            c.save(f"buried-tune-{i}-{name}", parts | {"tune": sung(way, bright)})
        return
    # "I don't think I want to hear the piano again here", but "something back the 16th note rhythm": the heartbeat's
    hits = [(at, force, dub) for at, force, dub in q.HITS if (87 - 1) * 4 <= at < B * 4]
    lows = {int(n.onset // 4) + 1: n.name for n in q.L["on the kick"]}

    class Hits:
        """The first dream's pulse on this section's chords: his bars 27 to 34."""
    Hits.hits = [(F(at) - 86 * 4 + 26 * 4, force, dub) for at, force, dub in hits]
    Hits.when = staticmethod(lambda at: ch.Loop.LEAD + float(at - 26 * 4 + 4) * ch.BEAT)
    og.A = A
    low = lambda k: k if midi(k) >= 40 else k[:-1] + str(int(k[-1]) + 1)
    muted = og.guitar(c, [(int(at // 4) + 1, float(at % 4), low(lows[int(at // 4) + 1]), .22, .7 if dub else 1) for at, force, dub in hits])
    muted = ch.eq_stereo(muted, ("highshelf", 1400, .7, -10), ("lowshelf", 220, .7, 3))
    gone = {k: x for k, x in parts.items() if k != "piano"} | {"piano": s["Piano"] * c.gain((86.95, 0), (87.02, -80)), "tune": sung("meet", .3)}
    for i, (name, x) in enumerate((("pulse-synth", pulse.pulse(Hits, c.size)), ("muted-guitar", muted)), 1):
        c.save(f"heart-backing-{i}-{name}", gone | {"backing": c.like(ch.wet(c.fit(x), .1), seq, 87, 94, -1)})


if __name__ == "__main__":
    main()
