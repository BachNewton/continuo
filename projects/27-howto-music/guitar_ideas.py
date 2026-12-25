"""Three guitar ideas, each built on what makes a famous opening work, with our own notes.

    12-three-ringing-notes   Sextape: a slow four-note climb; the same three notes ring through
                             every chord, a whole step rubs at the top, and a dotted-eighth echo
                             fills the gaps
    13-the-lean              Rosemary: two neighbours a half step apart ring together, then a leap;
                             a fall to one low note, a slow climb, and space
    14-five-against-three    Weird Fishes: two guitars in even eighths, one going round in fives,
                             the other in threes, so they keep meeting in new places

    12b, 12c                 the first again, with the Crafter kept at A3 and below, where it is warm,
                             and the high notes on the harp or on Muse Strings with the synth

    .venv\\Scripts\\python projects\\27-howto-music\\guitar_ideas.py [nylon] [crafter] [harp] [strings]
"""
import sys
from fractions import Fraction as F

import numpy as np

from continuo import muse, muse_guitar
from continuo.mix import lufs
from continuo.score import by_staff
from continuo.sampler import Timeline, midi, steel
from continuo.space import delay, room, stereo

from build import save
from phrase import read
from sketches import Quiet

RINGING = """
g2:1 d3:1 a3:1 e4:1
f#4:3/2 g4:1/2 f#4:2
e2:1 b2:1 a3:1 e4:1
f#4:2 e4:1 a3:1
d3:1 a3:1 e4:1 f#4:1
a4:1 f#4:1 e4:2
b2:1 f#3:1 a3:1 e4:1
f#4:2 d4:1 a3:1
g2:1 d3:1 a3:1 e4:1
b4:3/2 a4:1/2 f#4:2
a2:1 e3:1 a3:1 e4:1
f#4:1 e4:1 b3:1 a3:1
d3+a3+e4+f#4:4
"""
LOW = """
g2:1 d3:1 a3:2
b2:1 d3:1 g2:2
e2:1 b2:1 g3:2
b2:1 e3:1 a3:2
d3:1 a2:1 f#3:2
a2:1 d3:1 a3:2
b2:1 f#3:1 a3:2
f#3:1 d3:1 b2:2
g2:1 d3:1 a3:2
b2:1 d3:1 g3:2
a2:1 e3:1 a3:2
f#3:1 e3:1 c#3:2
a2+d3+f#3:4
"""
TOP = """
r:3 e4:1
f#4:3/2 g4:1/2 f#4:2
r:3 e4:1
f#4:2 e4:2
r:2 e4:1 f#4:1
a4:1 f#4:1 e4:2
r:3 e4:1
f#4:2 d4:2
r:3 e4:1
b4:3/2 a4:1/2 f#4:2
r:3 e4:1
f#4:1 e4:1 c#4:2
e4:4
"""
LEAN = """
f#3:1/2 g3:1/2 d4:3
f#3:1/2 g3:1/2 e4:3
d4:1 b3:1/2 e2:5/2
g3:1 b3:1/2 d4:1/2 f#4:2
g4:3/2 f#4:1/2 d4:2
f#3:1/2 g3:1/2 d4:3
f#3:1/2 g3:1/2 a4:3
f#4:1 d4:1/2 c3:5/2
e3:1 g3:1/2 b3:1/2 d4:2
e4:3/2 f#4:1/2 g4:2
a2:1 e3:1/2 c4:1/2 b3:2
d3:1 a3:1/2 c4:1/2 e4:1 f#4:1
g2+d3+b3+f#4:4
"""
ROUNDS = [  # chord, the five, the three; four bars each
    ("Dmaj9", "d3 a3 c#4 e4 a3", None), ("Bm11", "b2 f#3 a3 d4 f#3", "e4 a4 d5"),
    ("Gmaj9", "g2 d3 b3 d4 a3", "f#4 a4 b4"), ("A13sus", "a2 e3 g3 d4 e3", "f#4 b4 e5")]


def rounds():
    low, high = [], []
    for i, (_, five, three) in enumerate(ROUNDS):
        for part, cell in ((low, five), (high, three)):
            keys = cell.split() if cell else []
            part += [(F(i * 32 + k, 2), [keys[k % len(keys)]], F(1, 2)) for k in range(32) if keys]
    low.append((F(64), ["d3", "a3", "e4"], F(4)))
    high.append((F(64), ["f#4", "c#5"], F(4)))
    return [low, high]


IDEAS = {  # bpm, sharps, [(bar, chord)], the players' lines
    "12-three-ringing-notes": (88, 2, [(0, "G69"), (2, "Em11"), (4, "Dadd9"), (6, "Bm11"), (8, "Gmaj9"),
                                       (10, "A6"), (12, "Dadd9")], lambda: [[n[:3] for n in read(RINGING)]]),
    "13-the-lean": (72, 1, [(0, "Em9"), (5, "Gmaj7"), (7, "Cmaj7"), (10, "Am9"), (11, "D9"), (12, "Gmaj7")],
                    lambda: [[n[:3] for n in read(LEAN)]]),
    "14-five-against-three": (138, 2, [(4 * i, r[0]) for i, r in enumerate(ROUNDS)] + [(16, "Dmaj9")], rounds),
}


def sound(notes, p, guitar):
    if guitar == "nylon":
        return muse_guitar.play(notes, p.bpm, sound="Acoustic Nylon")
    g, out = steel("crafter").even(slope=-0.15), Timeline()
    for n in notes:
        out.add(float(n.onset) * 60 / p.bpm, g.note(midi(n.name), n.vel, n.secs))
    return out.render(tail=3.0)


def idea(name, guitar):
    bpm, sharps, chords, lines = IDEAS[name]
    p = Quiet(f"{name[3:].replace('-', ' ').capitalize()} ({guitar})", bpm=bpm, key_sharps=sharps)
    for bar, chord in chords:
        p.chord(bar * 4, chord)
    changes = [bar * 4 for bar, _ in chords[1:]]
    players = []
    for i, line in enumerate(lines()):
        before = len(p.notes)
        for at, keys, n in line:
            until = min((c for c in changes if c > at), default=at + 6)  # it rings to the chord change
            for k in keys:
                # the string is plucked again, or (up high) moves to the fret beside it
                again = min((a for a, ks, _ in line if a > at and any(
                    j == k or midi(k) >= 60 and abs(midi(j) - midi(k)) == 1 for j in ks)), default=until)
                p.play(at, k, 46 if at % 4 == 0 or i == 0 else 41, n, until=min(until, again), staff="gtr", art="crafter")
        x = sound(p.notes[before:], p, guitar)
        players.append(stereo(x).mean(axis=1))
    size = max(map(len, players))
    pans = [(0, 0)] if len(players) == 1 else [(.9, .35), (.35, .9)]
    x = sum(np.pad(y, (0, size - len(y)))[:, None] * (np.array(pan) if any(pan) else np.ones(2))
            for y, pan in zip(players, pans))
    p.mixed = {"gtr": room(delay(x, 0.75 * 60 / bpm, feedback=0.45, mix=0.3), mix=0.3, rt60=2.5)}
    p.played["gtr"] = ["Muse nylon" if guitar == "nylon" else "Crafter Steel"]
    return p


def low_guitar(top):
    """`top`: "harp" or "vn"."""
    bpm, sharps, chords, _ = IDEAS["12-three-ringing-notes"]
    Quiet.EARLY = {("vn", "sus"): 0.08}
    p = Quiet(f"Three ringing notes (low guitar, {'harp' if top == 'harp' else 'strings'})", bpm=bpm, key_sharps=sharps)
    changes = [bar * 4 for bar, _ in chords[1:]] + [54]
    for bar, chord in chords:
        p.chord(bar * 4, chord)
    low = read(LOW)
    for at, keys, n, _ in low:
        until = min(c for c in changes if c > at)
        for k in keys:
            p.play(at, k, 46, n, until=min([until] + [a for a, ks, *_ in low if a > at and k in ks]), staff="gtr", art="crafter")
    guitar = sound(p.notes, p, "crafter")
    line = read(TOP)
    for (at, keys, n, _), (_, after, *_) in zip(line, line[1:] + [(0, ["c0"])]):
        rings = top == "harp" and abs(midi(keys[0]) - midi(after[0])) > 1  # not into the half step beside it
        p.play(at, keys, 44, n, until=at + n + (2 if rings else 0), staff=top)
    if top == "vn":
        muse.use(p, {"vn": "half"})
    p.mixed = by_staff(p.stems())
    if top == "vn":
        del p.stems
    p.mixed["gtr"] = room(delay(guitar, 0.75 * 60 / bpm, feedback=0.45, mix=0.3), mix=0.3, rt60=2.5)
    p.mixed[top] = p.mixed[top] * 10 ** ((lufs(p.mixed["gtr"]) - 6 - lufs(p.mixed[top])) / 20)
    return p


if __name__ == "__main__":
    for guitar in sys.argv[1:] or ("nylon", "crafter", "harp", "strings"):
        if guitar in ("harp", "strings"):
            save(low_guitar("harp" if guitar == "harp" else "vn"),
                 f"12{'b' if guitar == 'harp' else 'c'}-low-guitar-{guitar}")
            continue
        for name in IDEAS:
            save(idea(name, guitar), f"{name}-{guitar}")
