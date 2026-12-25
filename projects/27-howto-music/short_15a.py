"""The short score of 15a: Kyle's melody, chords, bass and heartbeat, nothing else (text notation).

    .venv\\Scripts\\python projects\\27-howto-music\\short_15a.py    writes scores/15a-short-score-4.mscz (never overwritten)

short_play.py plays it and puts it in the Score window.

The left hand is 15a's own piano part, from Kyle's file, and so are the strings. A first
version left the piano out wherever the strings hold: "we've lost left hand piano because sometimes the
left hand piano is doing something different than the strings". Only bars 21 to 24 differ from his file, for the
chords in 22 to 24 and because the right hand moves above his low notes in 20 to 22.
"""
from fractions import Fraction as F
from pathlib import Path

import from_musescore
from continuo import short_score
from continuo.sampler import midi
from continuo.short_score import tokens
from kyles_tune import FILE

HERE = Path(__file__).parent / "scores"

SYMBOLS = """G G+ Em/G Cm/G Em7 Am9 D9sus D7b9   G G+ Em/G G7 Cmaj9 D/C Bm7 Em11
             Cmaj9 D13/C Bm7 Em7 Cmaj7 A7/C# Dadd9 D7/C   G/B Cmaj7 Cm6 G/D Em9 A9 D9sus D7b9"""
LEFT = {21: "c2:1/2 g2:1/2 e3:1/2 g3:1/2 e4:2", 22: "c#2:1/2 a2:1/2 e3:1/2 g3:1/2 a3:2",
        23: "d2:1/2 a2:1/2 e3:1/2 f#3:1/2 a3:2", 24: "c2:1/2 a2:1/2 d3:1/2 f#3:1/2 a3:2"}  # in place of his file's
ADDED = "\n".join(["r:4"] * 19 + [
    "g4:1/2 b4:1/2 d5:1/2 e5:1/2 d5:1/2 b4:1/2 g4:1/2 b4:1/2",
    "g4:1/2 b4:1/2 e5:1/2 b4:1/2 g4:1/2 e4:1/2 g4:1/2 b4:1/2",
    "e4:1/2 g4:1/2 a4:1/2 c#5:1/2 a4:1/2 g4:1/2 e4:1/2 g4:1/2",
    "r:4",
    "r:1 d4:1/2 f#4:1/2 a4:1/2 c5:3/2",
    "r:1 d4+g4:3", "r:1 e4+g4:3", "r:1 eb4+g4:3", "r:1 d4+g4:3"] + ["r:4"] * 4)
BASS = "\n".join(f"{k}:4" for k in """g1 g1 g1 g1 e2 a1 d2 d2   g1 g1 g1 g1 c2 c2 b1 e2
                                      c2 c2 b1 e2 c2 c#2 d2 c2   b1 c2 c2 d2 e2 a1 d2 d2""".split())
SLOW, QUICK = "x:1/2 x:1/2 r:1 x:1/2 x:1/2 r:1", "x:1/4 x:1/4 r:3/2 x:1/4 x:1/4 r:3/2"
ONCE = "x:1/2 x:1/2 r:3"
DRUM = "\n".join([SLOW] * 12 + [QUICK] * 7 + [ONCE] * 4 + ["r:4"] + [ONCE] * 4 + [SLOW] * 4)
SECTIONS = {1: "The past", 9: "Opening up", 17: "The future", 25: "Coming home"}


def row(notes, bar):
    """One bar of a line of single notes, [(beat, note, beats)], as text; each ends where the next begins."""
    at, out = F(bar * 4), []
    here = [x for x in notes if bar * 4 <= x[0] < bar * 4 + 4]
    for i, (t, key, n) in enumerate(here):
        n = min(F(n), (here[i + 1][0] if i + 1 < len(here) else bar * 4 + 4) - t)
        out += [f"r:{t - at}"] * (t > at) + [f"{key}:{n}"]
        at = t + n
    return " ".join(out + [f"r:{bar * 4 + 4 - at}"] * (at < bar * 4 + 4))


def figure(bar, bass):
    """A left hand's bar without the note its bass voice strikes, as the text of the other voice."""
    out = []
    for at, keys, n in tokens(bar)[0]:
        keys = [k for k in keys if at or midi(k) != midi(bass)]
        out.append(f"{'+'.join(keys) or 'r'}:{n}")
    return " ".join(out)


def left():
    his, out = from_musescore.parts(FILE)["lh"], []
    for bar, low in enumerate(BASS.split("\n")):
        here = {}
        for at, k, n in his:
            if bar * 4 <= at < bar * 4 + 4:
                here.setdefault(at, []).append((k, n))
        text = LEFT.get(bar + 1) or " ".join(f"{'+'.join(k for k, _ in here[at])}:{here[at][0][1]}" for at in sorted(here))
        out.append(figure(text, low.split(":")[0]))
    return "\n".join(out)


def lines(parts, bars):
    """{part: [(beat, note, beats)]} as text, with ties: what sounds together in one part is a chord."""
    def bar_of(notes, bar):
        a, b = bar * 4, bar * 4 + 4
        here = [(F(t), k, F(n)) for t, k, n in notes if t < b and t + n > a]
        edges = sorted({F(a), F(b)} | {x for t, _, n in here for x in (t, t + n) if a < x < b})
        out = []
        for x, y in zip(edges, edges[1:]):
            keys = sorted((midi(k), k + "~" * (t + n > y)) for t, k, n in here if t <= x < t + n)
            out.append(f"{'+'.join(k for _, k in keys) or 'r'}:{y - x}")
        return " ".join(out)
    return {part: "\n".join(bar_of(notes, bar) for bar in range(bars)) for part, notes in parts.items()}


# the strings under Dadd9 and D7/C, two bars, from their first beat
TWO = dict(violins=[(0, "a4", 8), (0, "e4", 4), (4, "d4", 4)], violas=[(0, "a3", 8)], cellos=[(0, "f#3", 8)], basses=[(0, "d2", 4), (4, "c2", 4)])


def swapped(parts, start):
    """The parts with TWO in place of what they had from beat `start`; a pitch that was already sounding goes on."""
    out = {}
    for part, notes in parts.items():
        kept = [(t, k, min(n, start - t) if t < start else n) for t, k, n in notes if not start <= t < start + 8]
        for t, k, n in TWO[part]:
            before = next((x for x in kept if x[1] == k and x[0] + x[2] == start + t), None)
            if before:
                kept.remove(before)
            kept.append((before[0], k, before[2] + n) if before else (start + t, k, n))
        out[part] = sorted(kept)
    return out


def strings():
    his = from_musescore.parts(FILE)
    return swapped({part: his[k] for part, k in (("violins", "vn"), ("violas", "va"), ("cellos", "vc"), ("basses", "cb"))}, 88)


def melody():
    his = from_musescore.parts(FILE)
    return "\n".join(row(his["rh" if bar < 15 else "harp"], bar) for bar in range(32))


def file(n=4):
    return HERE / f"15a-short-score-{n}.mscz"


def ours():
    return dict(melody=melody(), added=ADDED, chords=left(), bass=BASS, **lines(strings(), 32), drum=DRUM, symbols=SYMBOLS, sections=SECTIONS, pedal=set(range(1, 33)))


if __name__ == "__main__":
    short_score.write(file(), "The long way round (short score)", 64, 1, **ours())
