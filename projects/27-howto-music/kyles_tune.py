"""15a with Kyle's melody, read from his own MuseScore file, played and mixed exactly as
15a is (cradle_orbit.perform): only the notes are his, and the harp is HARP dB louder.

The tune is the piano's right hand in bars 1 to 15 and the harp from bar 16. From bar 25 the
right hand is accompaniment. Left hand and strings are 15a's, except that bar 23 stands on F#, to
agree with his tune (F#m11, where 15a had Fmaj7#11); `edited` lists any bar where his
file has something else, so nothing he changes is missed.

    .venv\\Scripts\\python projects\\27-howto-music\\kyles_tune.py [notes]

`notes` compares his tune with Claude's (17a) over the same chords, without playing anything.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

import cradle_orbit as co
import from_musescore
import lullaby as lu
from cradle_orbit import BARS, STRINGS, from_quiet, hall
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import match_lufs
from continuo.sampler import midi
from continuo.score import RENDERS, save_solos
from phrase import read
from sketches import OUT, clashes

FILE = Path(__file__).parent / "scores" / "15a-the-long-way-round-kyle.mscz"
NAME = "15a-the-long-way-round-kyle"
HARP = 3  # "bump up the harp just a tad"
HANDOVER = 15 * 4  # the beat where the harp takes the tune


def compose():
    his, p = from_musescore.parts(FILE), co.compose(co.A)
    edited(his, p)
    p.title = "The long way round (Kyle's melody)"
    for n in p.notes:
        if 88 <= n.onset < 92 and n.staff in ("lh", "cb"):
            n.name = {"f2": "f#2", "c3": "c#3"}.get(n.name, n.name)
    p.labels = [(b, "F#m11" if b == 88 else name, *more) for b, name, *more in p.labels]
    ends = sorted({b for b, *_ in p.labels} | {BARS * 4})
    p.notes = [n for n in p.notes if n.staff not in ("rh", "harp")]
    p.tunes = {"rh": [], "harp": [], "back": []}
    for staff, vel in (("rh", 45), ("harp", 44)):  # 15a's touch, ringing until the chord changes
        for at, key, n in his[staff]:
            before = len(p.notes)
            p.play(at, key, vel - (0 if at % 4 == 0 else 4), n, until=max(at + n, min(e for e in ends if e > at)), staff=staff)
            p.tunes["back" if staff == "rh" and at >= HANDOVER else staff] += p.notes[before:]
    return p


def edited(his, p):
    for staff in ("lh", *STRINGS):
        ours = sorted((n.onset, n.name, n.dur) for n in p.notes if n.staff == staff)
        for bar in sorted({int(x[0] // 4) + 1 for x in set(ours) ^ set(his[staff])}):
            print(f"  not 15a's: {staff} bar {bar}")


def compare():
    p = compose()
    mine = [(at, keys[0], n) for at, keys, n, *_ in read(lu.A["tune"])]
    his = [(n.onset, n.name, n.dur) for k in ("rh", "harp") for n in p.tunes[k]]
    old = {(n.onset, n.name, n.dur) for n in co.compose(co.A).notes if n.staff in ("rh", "harp")}
    print("clashes", clashes(p))
    chords = [(b, label) for b, label, *_ in p.labels]
    strings = [n for n in p.notes if n.staff in (*STRINGS, "lh")]
    for who, t in (("Kyle, whole tune", his), ("Kyle, bars he touched", [x for x in his if any(y not in old and y[0] // 4 == x[0] // 4 for y in his)]), ("Claude, 17a", mine)):
        k = [midi(x[1]) for x in t]
        near = [(a, b) for a, b in zip(t, t[1:]) if b[0] - a[0] - a[2] < 2]
        iv = [midi(b[1]) - midi(a[1]) for a, b in near]
        pc = Counter(x[1][:-1] for x in t)
        size = lambda lo, hi: round(100 * sum(lo <= abs(i) <= hi for i in iv) / len(iv))
        top = lambda b: max((midi(x[1]) for x in t if x[0] // 4 == b), default=0)
        print(f"{who}: {len(t)} notes, range {min(t, key=lambda x: midi(x[1]))[1]} to {max(t, key=lambda x: midi(x[1]))[1]}; "
              f"repeat {size(0, 0)}%, step {size(1, 2)}%, third {size(3, 4)}%, 4th+ {size(5, 30)}%, up {sum(i > 0 for i in iv)} down {sum(i < 0 for i in iv)}")
        print("   lengths", dict(Counter(str(x[2]) for x in t)), "notes", dict(pc.most_common()))
        print("   last note of each bar", " ".join(max((x for x in t if x[0] // 4 == b), default=(0, "."))[1] for b in range(BARS)))
        print("   top of each bar", *(top(b) or "." for b in range(BARS)))
        out = []
        for at, key, n in t:
            if at % 4 == 0:
                bass = min((midi(m.name) for m in strings if m.onset <= at < m.onset + m.dur))
                out.append(f"{int(at // 4) + 1}:{(midi(key) - bass) % 12}")
        print("   downbeat, half steps above the bass", *out)
    print(chords)


if __name__ == "__main__":
    if "notes" in sys.argv:
        compare()
        sys.exit()
    p = compose()
    stems, sections = co.perform(p, co.A)
    stems["harp"] = stems["harp"] * 10 ** (HARP / 20)
    solos = from_quiet(hall(stems | {st: a + b for st, (a, b) in sections.items()}))
    x = match_lufs(sum(solos.values()), -20)
    write_wav(RENDERS / OUT / f"{NAME}.wav", x, norm=False)
    k = 10 * SR
    write_wav(RENDERS / OUT / f"{NAME}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
    save_solos(f"{OUT}/{NAME}", solos)
    p.save_score(f"{OUT}/{NAME}")
    co.report(NAME, x, stems, sections, p)
