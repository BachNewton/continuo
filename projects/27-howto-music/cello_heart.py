"""Bars 70 to 78 of draft 2 with the plucked cellos on the heartbeat, and without the piano's tune ("at this point, I think the
melody has gone on too long. We might just want a bit of the texture"), or with a horn far away ("or maybe just the horn"). Kyle: "Measure 71, let's double the heartbeat rhythm with
pizzicato cello". They have the bar's bass note, where a cello can play it, until the cellos' own figure starts at 75.

    .venv\\Scripts\\python projects\\27-howto-music\\cello_heart.py
"""
from dataclasses import replace

import numpy as np

import choices as ch
import dry_dream as dry
import journey_2 as q
from continuo.sampler import midi
from continuo.score import RENDERS

ch.DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 2.parts"


def on_the_heart(c, first, last):
    lows = {int(n.onset // 4) + 1: n for n in q.L["dry bass"]}
    out = []
    for at, force, dub in q.HITS:
        m = int(at // 4) + 1
        if first <= m <= last:
            n = c.on(lows[m], at - (c.a - 1) * 4, vel=round((44 if dub else 52)))
            while midi(n.name) < 36:
                n = q.octave([n], 1)[0]
            out.append(n)
    return out


# "the second higher note is in a different register, and it has a weird ringing sound": the A2 recording's third partial, 330 Hz,
# stands 16 dB over its second, and the note is half as bright again as the E2 before it
EVEN = (("peak", 330, 4, -11), ("peak", 220, 3, 5), ("highshelf", 600, .7, -5))


def ring(x, m):
    s = x[round((.06 + (m - 70) * ch.BAR) * ch.SR):][:round(.18 * ch.SR)].mean(axis=1)
    spec, hz = abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 19)), np.fft.rfftfreq(1 << 19, 1 / ch.SR)
    top = [20 * np.log10(spec[(hz > 110 * h * .97) & (hz < 110 * h * 1.03)].max()) for h in range(1, 7)]
    print("partials of the A", [round(p - max(top)) for p in top], "brightness", round((spec * hz)[hz < 6000].sum() / spec[hz < 6000].sum()), "Hz")


def main():
    c = ch.Cut(70, 78)
    dry.SIZE = c.size
    s = c.stems
    ns = on_the_heart(c, 71, 74)
    pizz = ch.wet(c.like(dry.on_the_beat(c.fit(dry.plucks(ns)), ns)[0], s["Heartbeat"], 71, 74, -3), .1)
    here = lambda name, m=70: c.fit(q.played(name)[round((m - 1) * ch.BAR * ch.SR):][:c.size])
    # the piano again without its tune, at the levels it has in draft 2's mix
    off = c.level(s["Marimba"], 75, 78) + 38
    put = lambda y, loud, a, b: y * 10 ** ((loud + off - c.level(y, a, b)) / 20)
    low, high = here("kick low"), here("kick high")
    on_a = c.gain((76.97, -80), (76.99, 0))
    high = high * (1 - on_a) + ch.eq_stereo(high, *EVEN) * on_a
    ring(high, 77)
    piano = put(here("dry piano5") * [1, .75], -36.6, 71, 74) + put(here("dry piano3") * [.75, 1], -38.6, 71, 74) + put(here("dry bass"), -38, 71, 74)
    piano += put((low * 10 ** ((ch.lufs(high) - 5 - ch.lufs(low)) / 20) + high) * c.gain((74.95, -80), (74.99, 0)), -31.5, 75, 78)
    base = {k: x for k, x in s.items() if k not in ("Piano", "Horns")} | {"rest": s["Piano"] * c.gain((70.9, 0), (70.97, -80)), "piano": ch.wet(piano, .1), "pizz": pizz}
    c.save("dry-dream-1-texture-only", base)
    # the horn's own bars 33 and 34 from the first dream, two bars into the texture; the second time further away
    horn = here("horn", 30) * c.gain((72.97, -80), (72.995, 0), (73.97, 0), (74, -5), (74.98, -5), (75.02, -80))
    horn = ch.eq_stereo(horn, ("highshelf", 1500, .7, -6))
    far = .35 * horn + .9 * c.fit(ch.plate(horn, decay_s=3.4, predelay_ms=60, hp_hz=200))
    c.save("dry-dream-2-distant-horn", base | {"horn": c.like(far, s["Heartbeat"], 73, 74, -1)})


if __name__ == "__main__":
    main()
