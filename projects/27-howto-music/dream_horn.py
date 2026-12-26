"""Bars 107 to 121 of draft 2, the big dream, with its tune on the horn. Kyle: "let's give that to the horn instead of the viola, or
I'd be willing to consider doubling them again". At 115 the rest falls away and whoever has the tune is left with its last held
notes, as in last_horn.py.

    1-horn-and-viola    the viola behind the horn, as in the first dream
    2-horn-alone

    .venv\\Scripts\\python projects\\27-howto-music\\dream_horn.py [strings | fall]
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np

import choices as ch
import journey_2 as q
import last_horn as lh  # points choices at draft 2's stems
import cradle_orbit as co
import dry_dream as dry
from continuo import hybrid

A, B = 107, 121


def plucky(c):
    """The guitar that drives, more plucked: "it is carrying the rhythm ... Be careful not to overdo it, but you gotta hear it".
    Each strum's first 40 ms stand 5 dB over the rest of it, and it is damped by the time the next one comes, so the pluck is in the
    shape and not in more treble: he wants every guitar's bass up and its treble down."""
    n = round((A - 1) * ch.BAR * ch.SR)
    here = lambda k: c.fit(q.played(k)[n:][:c.size])
    main, after = here("drive"), here("drive light")
    peak = lambda y: np.percentile(co.loudness(y[:round(9 * ch.BAR * ch.SR)], .05), 97)
    x = main + after * 10 ** ((peak(main) - 1 - peak(after)) / 20)
    hits = [ch.Loop.LEAD + float(h[0] - (A - 1) * 4) * ch.BEAT for h in q.HITS if (A - 1) * 4 <= h[0] < 116 * 4]
    t = np.arange(c.size) / ch.SR
    since = t - np.array([-9, *hits])[np.searchsorted(hits, t + .012, side="right")]  # it speaks a few ms before the beat
    db = 5 * np.exp(-np.maximum(since, 0) / .04) - 14 * np.clip((since - .08) / .5, 0, 1)
    db = np.convolve(db, np.ones(144) / 144, "same")  # 3 ms, so no step is heard
    x = ch.eq_stereo(x * 10 ** (db / 20)[:, None], ("lowshelf", 220, .7, 3), ("highshelf", 2500, .7, -3))
    crest = lambda y: round(float(20 * np.log10(np.percentile(abs(y[:round(8 * ch.BAR * ch.SR)]).max(axis=1), 99.5) / np.sqrt((y[:round(8 * ch.BAR * ch.SR)] ** 2).mean()))), 1)
    print("guitar, peaks over its average:", crest(main + after), "dB before,", crest(x), "now")
    return ch.wet(x, .1)


# "drop the arpeggio and give more to the violins and viola section ... halfway between the strings and the synth ... and have a little
# bit of motion": the top violins hold above the tune and rise once, at 111; one or two inner voices move. bar: notes, equal lengths
TOP = {107: "f#5", 109: "f#5", 110: "e5", 111: "g5", 113: "b5", 114: "a5"}
SECOND = {107: "g4 a4", 108: "b4 a4", 109: "a4 b4", 110: "a4 f#4", 111: "g4 f#4", 112: "g4 b4", 113: "g4 a4", 114: "a4 c5"}
HOLD = {107: "d4", 109: "d4", 111: "d4", 113: "e4"}
CALM = {107: "b3", 108: "a3 b3", 109: "a3", 110: "c#4 a3", 111: "b3", 112: "g3 b3", 113: "g3", 114: "a3 c4"}
ROCKING = {107: "b3 d4 a3 d4", 108: "b3 d4 a3 b3", 109: "a3 d4 c#4 d4", 110: "a3 c#4 d4 a3", 111: "b3 d4 g3 d4", 112: "b3 d4 g3 b3", 113: "g3 c4 e4 c4", 114: "a3 c4 e4 c4"}


def section(c, voices, st):
    """Half bowed and half synth, each voice alone so that it is phrased by itself."""
    out = np.zeros((c.size, 2))
    model = q.L[st][0]
    for bars in voices:
        ns, spots = [], sorted(bars)
        for m, following in zip(spots, [*spots[1:], 115]):
            names = bars[m].split()
            for i, k in enumerate(names):
                d = F(4 * (following - m), len(names))
                ns.append(c.on(replace(model, name=k, dur=d, hold=None, vel=54, secs=None), (m - A) * 4 + i * d))
        bow = ch.bowed(c, ns, st)
        syn = dry.on_the_beat(c.fit(hybrid.voice(q.flat(ns), 64, .5, width=.6)), ns)[0]
        out += bow * 10 ** ((-30 - c.level(bow, A, 113)) / 20) + syn * 10 ** ((-30 - c.level(syn, A, 113)) / 20)
    return ch.wet(out, .35)


def main():
    c = ch.Cut(A, B)
    lh.A = A
    s = c.stems
    tune = ch.phrased([replace(n, staff="horn", art="sus", hold=None) for n in c.notes(q.L["viola"], A, 114)])
    end = lh.line(c, q.L["horn"][0], [(115, 0, "e4", 8, 54), (117, 0, "d5", 2, 56), (117, 2, "d4", 6, 52)])
    shape = c.gain((114.9, 0), (115.2, -1), (116, 1), (117, 0), (117.6, -1), (118.6, -4), (119.1, -40))
    horn, viola = ch.wet(ch.bowed(c, tune + end, "horn"), .35), ch.gentle(ch.bowed(c, tune + end, "solo"))
    horn = c.like(horn, s["Solo viola"], A, 113, 1.5) * shape
    viola = c.like(viola, horn, A, 113, -6) * shape
    away = c.gain((114.9, 0), (115.3, -14), (116, -30), (118.9, -30), (119, 0))
    base = {k: x for k, x in s.items() if k not in ("Solo viola", "Horns", "Guitar", "Piano", "Heartbeat")} | {
        "guitar": c.like(plucky(c), s["Guitar"], A, 113, 1.5) * c.gain((114.95, 0), (115.4, -16), (115.75, -80)), "piano": s["Piano"] * away, "heart": s["Heartbeat"] * c.gain((115, 0), (116, -6), (118.8, -6), (119, 0))}
    print("tune", [(round(float(n.onset) / 4 + A, 2), n.name, n.vel) for n in tune][:10])
    if "strings" in sys.argv:
        dry.SIZE = c.size
        base["piano"] = s["Piano"] * c.gain((118.96, -80), (118.99, 0))
        grow = c.gain((107, -3), (109, -1), (111, 0), (113, 1.5), (114.9, 1), (115.3, -8), (116, -30), (116.1, -80))
        vn = section(c, (TOP, SECOND), "vn")
        for name, inner in (("1-a-little-motion", CALM), ("2-rocking", ROCKING)):
            both = vn + section(c, (HOLD, inner), "va")
            both = c.like(both, horn, A, 113, -4) * grow
            print("horn over the strings, 107 to 114:", [round(c.level(horn, m, m) - c.level(both, m, m), 1) for m in range(A, 115)], "dB")
            c.save("dream-strings-" + name, base | {"horn": horn, "viola": viola, "section": both})
        return
    if "fall" in sys.argv:
        # of the viola's three Ds at 117, an octave lower each time: "can't really handle that. It just doesn't sound very natural"
        down = lh.line(c, q.L["horn"][0], [(115, 0, "e4", 8, 54), (117, 0, "d5", 2, 56), (117, 2, "d4", 2, 54), (118, 0, "d3", 4, 54)])
        still = lh.line(c, q.L["horn"][0], [(115, 0, "e4", 8, 50), (117, 0, "d4", 8, 46)])
        fall = c.gain((114.9, 0), (115.2, 4), (116.8, 4), (117, -1), (117.9, -1), (118.1, 1), (118.7, -2), (119.1, -40))
        horn = ch.wet(ch.bowed(c, tune + down, "horn"), .35)
        horn = c.like(horn, s["Solo viola"], A, 113, 1.5) * fall
        viola = ch.gentle(ch.bowed(c, tune + still, "solo"))
        viola = c.like(viola, horn, A, 113, -6) * c.gain((114.9, 0), (115.2, 1), (116.8, 1), (117.1, 8), (118, 10), (118.7, 7), (119.1, -40))
        print("horn over viola, 115 to 118:", [round(c.level(horn, m, m) - c.level(viola, m, m), 1) for m in range(115, 119)], "dB; horn itself", [round(c.level(horn, m, m), 1) for m in range(113, 119)])
        c.save("dream-fall", base | {"horn": horn, "viola": viola})
        return
    c.save("dream-horn-1-horn-and-viola", base | {"horn": horn, "viola": viola})
    c.save("dream-horn-2-horn-alone", base | {"horn": horn * 10 ** (1 / 20)})


if __name__ == "__main__":
    main()
