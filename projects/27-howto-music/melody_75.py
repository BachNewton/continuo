"""Bars 69 to 81 of draft 4: the plucked cellos on the pulse, with and without a tune. Kyle, of draft 3: "I don't think the piano works
here. Marimba has to be quieter. Cello has to be louder. Maybe the pulse can go here ... It's been some time since we've heard a melody
at that point. So maybe we want to bring something in." And of the marimba, which plays nowhere else: "We might just want to drop it."

These are the dream's chords, so the tune is the dream's own, his bars 31 to 34.

    1-pulse-only
    2-horn-far-away    the horn's bars from the first dream, from a distance; at 79 it is close, with The future's tune
    3-warm-synth

    .venv\\Scripts\\python projects\\27-howto-music\\melody_75.py
"""
from dataclasses import replace

import numpy as np

import choices as ch
import journey_4 as q
import spans
from continuo import SR, hybrid
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, plate

FIRST, LAST, NAME = 69, 81, "melody-75"
AT = lambda m: round((m - 1) * ch.BAR * SR)


def save(name, sounds):
    a, b = AT(FIRST), AT(LAST + 1) + SR
    y = sum((s.cut(a, b) for s in sounds), np.zeros((b - a, 2)))
    y = match_lufs(y * np.minimum(1, np.minimum(np.arange(b - a) / 960, np.arange(b - a)[::-1] / SR))[:, None], -20)
    write_wav(q.RENDERS / "27-howto-music" / f"choice-{NAME}-{name}.wav", y * min(1, 10 ** (-1 / 20) / abs(y).max()), norm=False)
    print(f"  {name}: {len(y) / SR:.0f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}")


if __name__ == "__main__":
    x = q.mixed()
    print({k: round(q.level(s, 75, 78), 1) for k, s in x.items() if q.level(s, 75, 78) > -60})
    save("1-pulse-only", x.values())
    his = [n for n in q.L["horn"] if q.beat0(q.SUNG + 4) <= n.onset < q.beat0(q.SUNG + 8)]
    print([(round(float(n.onset) / 4 + 1 + 40, 2), n.name) for n in his])
    moved = AT(q.PLUCKS) - AT(q.SUNG + 4)
    horn = q.loaded("horn").cut(AT(q.SUNG + 4), AT(q.SUNG + 8) + SR // 4)
    horn = ch.eq_stereo(horn * np.minimum(1, np.arange(len(horn))[::-1] / (SR // 4))[:, None], ("highshelf", 1500, .7, -6))
    tail = plate(np.pad(horn, ((0, 3 * SR), (0, 0))), decay_s=3.4, predelay_ms=60, hp_hz=200)[:len(horn) + 3 * SR]
    far = spans.Sound(AT(q.SUNG + 4) + moved, .4 * np.pad(horn, ((0, 3 * SR), (0, 0))) + .8 * tail)
    flat = [replace(n, onset=n.onset - q.beat0(q.SUNG + 4), at=None, secs=None) for n in his]
    y = np.asarray(hybrid.voice(flat, 64, .35, width=.3), float)
    synth = spans.Sound(AT(q.PLUCKS) + round(ch.Loop.LEAD * SR), ch.wet(np.pad(y, ((0, 2 * SR), (0, 0)))))
    for name, tune, loud in (("2-horn-far-away", far, -29), ("3-warm-synth", synth, -28.5)):
        save(name, [*x.values(), tune * 10 ** ((loud - q.level(tune, 75, 78)) / 20)])
