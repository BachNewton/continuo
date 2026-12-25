"""The way out of the dream that 21c has, in Kyle's piece. Kyle: "a violin line and a dream sequence with completely new
chords moving into a grandparent section that also sounds new. In 21C ... I don't want to lose that because there's some
heartbreaking beauty in it. I have no idea how to get it into my piece."

What he hears is 21c's bars 9 to 20: the dream sinks through Cmaj9, G#m11 and Bb13sus under a violin that sings D E B, D#
B, Bb, and his own first tune wakes up in E flat, a major third below home, over a bass that falls by half steps.

It fits between his dream and his Coming home. His dream ends on D9sus, which steps down to Cmaj9 as easily as it goes
home; and 21c's E flat reaches Am7b5, which is already on the way to G: his own bar 8 (D7b9) finishes it. That also
brings his first tune back, which his piece never does.

    route 1    his bars 33 to 36, 21c's 9 to 20, his bar 8, his Coming home (39 to 42)
    route 2    shorter: 21c's 11 to 14 and only the first four bars of the tune, then its bars 19 and 20

"Lovely beautiful", and "both the short and long work". 21c gives the violins' line to the harp as well, in unison, and beside
its plucks their bows were heard to speak late. So every section is moved until it speaks on the beat, and the harp's notes
go to the piano (way-home-piano) or, an octave lower, to the solo viola he chose for the dream (way-home-viola).

    .venv\\Scripts\\python projects\\27-howto-music\\way_home.py
"""
import sys
from dataclasses import replace

import numpy as np

import audition
import cradle_orbit as co
import dream_first as d
import full_15a as f
import real_kick
import taking_turns as tt
from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import RENDERS, plate_shares
from continuo.space import delay
from cradle_orbit import LEVEL, STRINGS, Loop
from sketches import OUT
from tremolo_pizz import BEAT

# (whose, first bar, last bar)
ROUTES = {"1": [("his", 33, 36), ("21c", 9, 20), ("his", 8, 8), ("his", 39, 42)],
          "2": [("his", 33, 36), ("21c", 11, 18), ("21c", 20, 20), ("his", 8, 8), ("his", 39, 42)]}


def taken(p, first, last, to, beat):
    """Bars `first` to `last` of `p`, whose beat is `beat` seconds, from beat `to` at our tempo."""
    a, b, out = (first - 1) * 4, last * 4, []
    for n in p.notes:
        s, e = max(n.onset, a), min(n.onset + n.dur, b)
        if n.staff == "kick" or s >= e or (n.staff not in STRINGS and n.onset < a):
            continue
        rings = None if n.staff in STRINGS else n.secs * BEAT / beat
        out.append((n, replace(n, onset=s - a + to, dur=e - s, at=None if rings is None else Loop.LEAD + float(s - a + to) * BEAT, secs=rings)))
    return out


def spoken(x, notes, what):
    """`x` moved so that its notes speak on the beat, by no more than a quarter of a second."""
    notes = [replace(n, at=Loop.LEAD + float(n.onset) * BEAT) for n in notes]
    late = float(np.median(audition.spoken(x, notes, 0)))
    k = round(np.clip(late, -.25, .25) * SR)
    print(f"  {what} spoke {late * 1000:.0f} ms after the beat, moved {-k / SR * 1000:.0f}", flush=True)
    return x[k:] if k > 0 else np.pad(x, ((-k, 0), (0, 0)))


if __name__ == "__main__":
    _, his = f.compose()
    theirs = d.compose()
    asleep = {id(n) for hand in his.hands.values() for n in hand}
    for name, route in (("piano", ROUTES["1"]), ("viola", ROUTES["1"])):
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        parts, hits, to, marks, edges = {}, [], 0, [], []
        for whose, first, last in route:
            p, beat = (his, 60 / his.bpm) if whose == "his" else (theirs, d.BEAT)
            for old, n in taken(p, first, last, to, beat):
                bar = int(old.onset // 4) + 1
                dream = id(old) in asleep if whose == "his" else bar <= 14 and n.staff in ("rh", "lh")
                k = {"rh": "threes", "lh": "fives"}[n.staff] if dream else n.staff
                parts.setdefault(k, []).append(n)
            if whose == "his":
                hits += [(at - (first - 1) * 4 + to, force, second) for at, force, second in his.hits if (first - 1) * 4 <= at < last * 4]
            else:  # the dream's rhythm has stopped: one heartbeat a bar
                hits += [(to + 4 * b + q, 1 - .2 * bool(q), bool(q)) for b in range(last - first + 1) for q in (0, .5)]
            marks.append(f"{whose} {first}-{last} from {to * BEAT:.0f} s")
            edges.append(to)
            to += (last - first + 1) * 4
        # where two excerpts meet, a string that keeps its note keeps its bow
        for st in STRINGS:
            joined = []
            for n in sorted(parts.get(st, []), key=lambda n: n.onset):
                same = next((m for m in joined if m.name == n.name and m.onset + m.dur == n.onset and n.onset in edges), None)
                if same:
                    joined[joined.index(same)] = replace(same, dur=same.dur + n.dur)
                else:
                    joined.append(n)
            parts[st] = joined
        size = round((to * BEAT + 3) * SR)
        fit = lambda x: pad_to(np.asarray(x, float), size)[:size]
        t = np.arange(size) / SR
        x = {}
        for k in ("rh", "lh", "threes", "fives"):
            y = fit(tt.soft_piano(parts[k], 64))
            x[k] = fit(delay(y, 1.5 * BEAT / 4, feedback=0.45, mix=0.22)) if k in ("threes", "fives") else y
        x["song"] = fit(f.keys(parts["song"], 64, "Upright Piano"))
        x["harp"] = fit(tt.soft_piano(parts["harp"], 64) if name == "piano" else spoken(audition.MANY["viola-octave-lower"](parts["harp"], 64), audition.down(parts["harp"]), "viola"))
        for st in STRINGS:
            flat = parts[st]
            bow = fit(spoken(muse.ride(muse.play(flat, 64, "4/4", st), flat, 64), flat, st))
            syn = fit(np.pad(hybrid.voice(flat, 64, 0.5, width=0 if st == "cb" else 0.6), ((round(Loop.LEAD * SR), 0), (0, 0))))
            syn = syn * 10 ** ((lufs(bow) - lufs(syn)) / 20)
            half = np.clip(np.interp(t / (4 * BEAT), [0, 8, 10], [.5, .5, .15]), 0, 1)[:, None]
            x[st] = bow * np.sqrt(1 - half) + syn * np.sqrt(half)
        level = lufs(x["rh"] + x["lh"])
        for k, under in dict(threes=-6, fives=-4, song=1, harp=-1, **{st: LEVEL[st] + (4 if st == "vn" else 0) for st in STRINGS}).items():
            x[k] = x[k] * 10 ** ((level + under - lufs(x[k])) / 20)
        x["rh"] = x["rh"] * 10 ** (f.RIGHT / 20)
        wet = plate_shares(x, decay_s=2.6, predelay_ms=30, hp_hz=200)
        x = {k: y + 0.26 * wet[k][:size] for k, y in x.items()}
        music = sum(x.values())
        kick = real_kick.played("pedal", [(Loop.LEAD + float(at) * BEAT, force, second) for at, force, second in hits], size)
        kick = kick * 10 ** ((real_kick.felt(music) - 2 - real_kick.felt(kick)) / 20)
        fade = (np.minimum(1, np.arange(size)[::-1] / (2 * SR)) * np.minimum(1, np.arange(size) / (0.02 * SR)))[:, None]
        y = match_lufs((music + kick) * fade, -20)
        y = y * min(1, 10 ** (-1 / 20) / abs(y).max())
        write_wav(RENDERS / OUT / f"way-home-{name}.wav", y, norm=False)
        by = lambda z: [float(round(10 * np.log10(np.mean(z[round(b * 4 * BEAT * SR):round((b + 1) * 4 * BEAT * SR)] ** 2) + 1e-12))) for b in range(to // 4)]
        print(f"way-home-{name}: {size / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}; {'; '.join(marks)}\n  music by bar {by(music)}\n  violins {by(x['vn'])}", flush=True)
