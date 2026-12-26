"""Bars 103 to 114 of draft 4: the big dream with the guitar in plain ringing chords, and the heartbeat's rhythm on something else.
Kyle, of draft 3: "The guitar can carry the chords, but something else has to double the rhythm. Not sure what."

    1-plucked-cellos    on each chord's low note
    2-pulse-synth       as in the first dream

    .venv\\Scripts\\python projects\\27-howto-music\\rhythm_105.py
"""
import dry_dream as dry
import journey_4 as q
import melody_75 as m
import pulse
import spans

if __name__ == "__main__":
    m.FIRST, m.LAST, m.NAME = 103, 114, "rhythm-105"
    x = q.mixed()
    mine = lambda bar: 27 + bar - q.ALL
    hits = [(at, force, dub) for at, force, dub in q.HITS if q.beat0(q.ALL) <= at < q.beat0(q.ALL + 8)]
    low = {27: "g2", 29: "f#2", 31: "e2", 33: "a2"}
    near = lambda table, at: table[max(b for b in table if b <= mine(int(at // 4) + 1))]
    ns = [q.c.on(q.note(1, 0, near(low, at), q.F(1, 4)), at, vel=44 if dub else 54) for at, _, dub in hits]
    dry.SIZE = q.c.size
    cellos = spans.room(spans.heard(q.on_dry_beat(dry.plucks(ns), ns)), .15, .5)
    synth = spans.heard(pulse.ring([(q.Loop.LEAD + float(at) * q.BEAT, k, (.8 if dub else 1) * (.7 if i else 1)) for at, _, dub in hits for i, k in enumerate(near(pulse.NOTES, at).split())], q.c.size))
    for name, y, loud in (("1-plucked-cellos", cellos, -29), ("2-pulse-synth", synth, -30)):
        y = y * 10 ** ((loud - q.level(y, q.ALL, q.ALL + 7)) / 20) * q.gain((q.ALL, -3), (q.ALL + 1, 0))
        rest = sum((s.cut(m.AT(105), m.AT(113)) for k, s in x.items()), 0 * y.cut(m.AT(105), m.AT(113)))
        print(name, "against all the rest", round(q.level(y, 105, 112) - q.lufs(rest), 1), "dB; the horn", round(q.level(x["horn big"], 105, 112) - q.lufs(rest), 1))
        m.save(name, [*x.values(), y])
