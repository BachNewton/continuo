"""The short score of 21a, the long visit: the riff boiled down to melody, chords, bass and heartbeat.

    .venv\\Scripts\\python projects\\27-howto-music\\short_21a.py    writes scores/21a-short-score-4.mscz, never over an old one

Taken from long_visit.py. The melody's staff holds Kyle's tune, wherever 21a gives it
(piano or harp, at his speed, twice as fast or half); the right hand holds what is Claude's: the
grandchildren's tune in the first B, the answers, the threes of the dream. The left hand
is 21a's piano part, and in the dream the fives. The strings are 21a's, all of them: bowed and holding in A,
handing flowing eighths to one another in B, a cello and basses in the dream.

Bars 39 and 40 are Dadd9 and D7/C, in place of the F#m11 and D9 that Kyle heard as a mess.
"""
from fractions import Fraction as F

import from_musescore
import long_visit as v
from continuo import short_score
from cradle_orbit import bars
from kyles_tune import FILE
from phrase import read
from short_15a import HERE, LEFT, figure, lines, row, swapped

SECTIONS = {1: "A: the grandparents (your bars 1-16)", 17: "B: the grandchildren (tune by Claude)", 25: "your triplets, answered",
            33: "A: the story goes on (your 17-32)", 49: "B: your 1-16, twice as fast", 61: "C: the dream, five against three",
            81: "A: together (your 1-8)", 89: "your 9-12", 93: "your 29-32"}


def tunes():
    his = from_musescore.parts(FILE)
    mine, yours = [], []
    move = lambda line, staff, first, last, to: line.extend((at + (to - first) * 4, k, n) for at, k, n in his[staff] if first * 4 - 4 <= at < last * 4)
    text = lambda line, first, t: line.extend((at + first * 4 - 4, k, n) for at, keys, n, _ in read(t) for k in keys)
    move(yours, "rh", 1, 15, 1), move(yours, "harp", 16, 16, 16)
    text(mine, 17, v.B1), text(yours, 17, v.B1_HARP)
    move(yours, "harp", 17, 32, 33), text(mine, 40, v.ANSWER)
    text(yours, 49, v.B2), text(mine, 49, v.B2_HARP)
    text(yours, 61, v.DREAM_TUNE)
    move(yours, "rh", 1, 8, 81), text(mine, 81, v.A3_CHILD)
    move(yours, "rh", 9, 12, 89), move(yours, "harp", 29, 32, 93)
    for i, (_, three) in enumerate(v.DREAM):
        keys = three.split() if three else []
        mine.extend((240 + i * 8 + F(k, 4), keys[k % 3], F(1, 4)) for k in range(32 if keys else 0))
    return sorted(yours), sorted(mine)


def strings():
    notes = lambda staves: [(F(at), k, F(n)) for text in staves for at, keys, n, _ in read(bars(text)) for k in keys]
    return swapped(dict(violins=notes(v.VN), violas=notes(v.VA), cellos=notes(v.VC), basses=notes(v.CB)), 152)


def bass():
    notes = [(at, keys, n) for at, keys, n, _ in read(bars(v.CB[0]))]
    out = []
    for bar in range(v.BARS):
        here = [(max(at, bar * 4), keys[0], min(at + n, bar * 4 + 4) - max(at, bar * 4)) for at, keys, n in notes if at < bar * 4 + 4 and at + n > bar * 4]
        out.append({38: "d2:4", 39: "c2:4"}.get(bar) or " ".join(f"{k}:{F(n)}" for _, k, n in here))
    return "\n".join(out)


def drum():
    out = []
    for note, beats in zip(v.KICK, v.BEATS):
        near = F(1, 4) if beats[1][0] == .25 else F(1, 2)
        out.append(row([(F(b), "x", near) for b, _ in beats] if note != "." else [], 0))
    return "\n".join(out)


def ours():
    yours, mine = tunes()
    low, own, moves = bass().split("\n"), v.LH.splitlines(), []
    own[38], own[39] = LEFT[23], LEFT[24]
    for bar in range(v.BARS):
        if 60 <= bar < 80:
            keys = v.DREAM[(bar - 60) // 2][0].split()
            moves.append(" ".join(f"{keys[((bar % 2) * 16 + k) % 5]}:1/4" for k in range(16)))
        else:
            moves.append(figure(own[bar], low[bar].split(":")[0]))
    names = list(v.CHORDS)
    names[38], names[39] = "Dadd9", "D7/C"
    text = lambda line: "\n".join(row(line, bar) for bar in range(v.BARS))
    flowing = set(range(1, v.BARS + 1))
    return dict(melody=text(yours), added=text(mine), chords="\n".join(moves), bass=bass(), **lines(strings(), v.BARS), drum=drum(), symbols=" ".join(names), sections=SECTIONS, pedal=flowing)


def file(n=4):
    return HERE / f"21a-short-score-{n}.mscz"


if __name__ == "__main__":
    short_score.write(file(), "The long visit (short score)", v.BPM, {1: 1, 61: 2, 81: 1}, **ours())
