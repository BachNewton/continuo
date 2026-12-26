"""Bars 91 to 100: from the sequencer to the gentle piano. Kyle, of draft 2: "Transition to measure 95 is so bad, it's as if something
broke". Everything stopped and everything else started on one bar line. Here the sequencer and the pulse go on over the new G chord
and fade out under it, the hidden rhythm lands on a held G, the heartbeat slows down and stops by 98, and the strings have been
coming in since 93, each a step above the note it moves to at 95.

    .venv\\Scripts\\python projects\\27-howto-music\\join_95.py
"""
from dataclasses import replace
from fractions import Fraction as F

import buried_tune as b  # points choices at draft 2's stems
import choices as ch
import dry_dream as dry
import full_15a as f
import journey_2 as q
import pulse
import real_kick
from continuo import hybrid

A, B = 91, 100
RIGHT, LEFT = 10, 2  # dB: "left hand can be raised too, right hand can be raised more"
ABOVE = {"vn": ["e4"], "va": ["c4"], "vc": ["a3"], "cb": ["a2"]}
NAMES = {"vn": "Violins", "va": "Violas", "vc": "Cellos", "cb": "Basses"}
SLOWING = [(95, 0, 1), (95, .5, .8), (95, 2, .9), (95, 2.5, .7), (96, 0, .8), (96, .5, .6), (97, 0, .6), (97, .5, .45)]


def main():
    c = ch.Cut(A, B)
    dry.SIZE = c.size
    s = c.stems
    at = lambda m, beat=0: F((m - A) * 4) + F(beat)
    was = s["Warm synth"] + s["Warm synth, low"]
    n = lambda bars: round(bars * ch.BAR * ch.SR)

    def here(k):
        """The dry sequencer to 94, then its first two bars again: they are on G, as 95 and 96 are."""
        x = f.kept(f"journey2-dry sequencer{k}", q.notes_of(f"dry sequencer{k}"), q.c.size, None)
        lead = round(ch.Loop.LEAD * ch.SR)
        soft = round(.006 * ch.SR)  # the two pieces cross just before the first note of 95
        first, again = x[n(A - 1):n(94) + lead].copy(), x[n(86) + lead - soft:n(88) + lead].copy()
        slope = ch.np.linspace(0, 1, soft)[:, None]
        first[-soft:] *= 1 - slope
        again[:soft] *= slope
        out = ch.np.zeros((c.size + n(3), 2))
        out[:len(first)] += first
        out[len(first) - soft:len(first) - soft + len(again)] += again
        return c.fit(out)
    five, three = here("5") * [1, .75], here("3") * [.75, 1]
    seq = ch.wet(five + c.like(three, five, 91, 94, -2), .1)
    seq = c.like(seq, was, 91, 94, -1) * c.gain((92.5, 0), (94, -4), (94.9, -9), (96, -17), (96.9, -34), (97, -80))

    class Hits:
        """The heartbeat's rhythm from 91, and the slowing beats after it."""
        hits = [(F(h[0]) - 86 * 4 + 26 * 4, h[1], h[2]) for h in q.HITS if (A - 1) * 4 <= h[0] < 94 * 4] + [(F(26 * 4) + F(beat), force, False) for m, beat, force in SLOWING if m == 95]
        when = staticmethod(lambda a: ch.Loop.LEAD + float(at(95) + a - 26 * 4 if a < 30 * 4 else a - 26 * 4 + 86 * 4 - (A - 1) * 4) * ch.BEAT)
    beat = ch.wet(c.fit(pulse.pulse(Hits, c.size)), .1)
    beat = c.like(beat, was, 91, 94, -2) * c.gain((93, 0), (94, -3), (94.9, -9), (96, -16))

    model = b.dream("5")[0]
    tune = [(at(87) + F(i, 4), k, F(d) / 4 * F(9, 10)) for i, k, d in b.tune("meet") if at(87) + F(i, 4) >= 0]
    ns = [c.on(replace(model, name=k, vel=54, art="sus", secs=None, hold=None, dur=d), a) for a, k, d in [*tune, (at(95), "g3", F(6))]]
    sings = dry.on_the_beat(c.fit(hybrid.voice(q.flat(ns), 64, .3, width=.3)), ns)[0]
    sings = c.like(ch.wet(sings, .22), was, 91, 94, 0) * c.gain((93, 0), (94, -2), (94.9, -7), (96.4, -16))

    strings = {}
    for st, first in ABOVE.items():
        his = c.notes(q.L[st], 95, B)
        held = [c.on(replace(his[0], name=k, dur=F(8), hold=None, vel=54), at(93)) for k in first]
        x = ch.wet(ch.bowed(c, held + his, st))
        strings[st] = c.like(x, s[NAMES[st]], 96, 99) * c.gain((93, -30), (94, -14), (95, -6), (97, -2))

    kick = real_kick.played("pedal", [(ch.Loop.LEAD + float(at(m, beat)) * ch.BEAT, force, beat % 2 > 0) for m, beat, force in SLOWING], c.size)
    old = c.like(real_kick.played("pedal", [(ch.Loop.LEAD + float(h[0] - (A - 1) * 4) * ch.BEAT, h[1], h[2]) for h in q.HITS if (A - 1) * 4 <= h[0] < 94 * 4], c.size), s["Heartbeat"], 91, 94, -3)
    loud = 20 * ch.np.log10(abs(old).max() / abs(kick).max())
    kick = kick * 10 ** (loud / 20) * c.gain((95, -4), (97.2, -9))
    keep = {k: x for k, x in s.items() if k not in ("Warm synth", "Warm synth, low", "Heartbeat", "Piano", "Harp", *NAMES.values())}
    # no harp: "this is the first quietness we've gotten in a while, so it might be nice just to have the piano and the strings",
    # and "bump the right-hand piano a little bit"
    hand = lambda k: c.fit(q.played(k)[n(A - 1):][:c.size]) * c.gain((94.96, -80), (94.99, 0))
    right, left = hand("rh") * 10 ** (f.RIGHT / 20), hand("lh")
    mid = right.mean(axis=1, keepdims=True)
    right = mid + .4 * (right - mid)
    as_was = 10 ** ((c.level(s["Piano"], 96, 99) - c.level(ch.wet(right + left), 96, 99)) / 20)
    print("right hand against left:", round(c.level(right, 95, 99) - c.level(left, 95, 99), 1), "dB, now", RIGHT - LEFT, "more")
    piano = ch.wet(right * 10 ** (RIGHT / 20) + left * 10 ** (LEFT / 20)) * as_was
    parts = (keep | strings | {"piano": piano, "seq": seq, "pulse": beat, "sings": sings,
                                        "kick": old + kick + s["Heartbeat"] * c.gain((95, -80), (95.01, 0))})
    c.save("join-95-piano-and-strings", parts)


if __name__ == "__main__":
    main()
