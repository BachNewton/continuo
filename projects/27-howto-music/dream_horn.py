"""Bars 107 to 121 of draft 2, the big dream, with its tune on the horn. Kyle: "let's give that to the horn instead of the viola, or
I'd be willing to consider doubling them again". At 115 the rest falls away and whoever has the tune is left with its last held
notes, as in last_horn.py.

    1-horn-and-viola    the viola behind the horn, as in the first dream
    2-horn-alone

    .venv\\Scripts\\python projects\\27-howto-music\\dream_horn.py
"""
from dataclasses import replace

import numpy as np

import choices as ch
import journey_2 as q
import last_horn as lh  # points choices at draft 2's stems
import cradle_orbit as co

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
    c.save("dream-horn-1-horn-and-viola", base | {"horn": horn, "viola": viola})
    c.save("dream-horn-2-horn-alone", base | {"horn": horn * 10 ** (1 / 20)})


if __name__ == "__main__":
    main()
