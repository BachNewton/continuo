"""15a's short score with the dream put in: 54 bars, 3:22.

    .venv\\Scripts\\python projects\\27-howto-music\\short_15a_dream.py          writes scores/15a-dream-short-score-8.mscz (falling fifths) and -9 (through F), never over an old one
    .venv\\Scripts\\python projects\\27-howto-music\\short_15a_dream.py chords   bars 31 to 38 with each of PATHS (or the one named), as clips

The dream is 21a's five against three, 20 bars: Kyle's phrases at half speed over the threes, the fives
in the left hand. It begins after bar 24, where his tune rests and D7/C leans on G/B: the bass steps
down to B as expected, but under B minor. Its last chord, D9sus, then brings the G/B of his bar 25.

Kyle was "not sure" of the Cadd9 in bars 33 and 34, so PATHS has other chords for bars 33 to 36, all
under the same tune. Bars 53 and 54 are for the last time only: G, with the B that opens his tune.
"""
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import long_visit as v
import short_15a as s
from continuo import short_score
from phrase import read

AT, LONG = 24, 20
# one note at a time, 21a's cello: it stays while the chords change
THREAD = [("f#3", 2), ("d3", 4), ("e3", 6), ("d3", 4), ("e3", 2), ("d3", 2)]
HOME = dict(violins=("b3", "d4"), violas=("g3",), cellos=("d3",), basses=("g1",))  # the strings' last chord
# for bars 33-34 and 35-36: the chord, its bass, the fives, the threes
PATHS = {"falling-fifths": [("Am11", "a1", "a2 e3 c4 d4 g3", "e4 g4 a4"), ("D9sus", "d2", "a2 e3 g3 c4 e3", "d4 e4 a4")],
         "through-F": [("Fmaj9", "f1", "f2 c3 a3 e4 g3", "e4 g4 a4"), ("Am7", "a1", "a2 e3 c4 g3 e3", "e4 g4 a4")]}
ENDING = dict(melody="b4:4\nr:4", added="r:4\nr:4", chords="r:1/2 d3:1/2 g3:1/2 b3:1/2 d4:2\nr:4", bass="g1:4\ng1:4", drum=f"{s.ONCE}\nr:4")
TITLE = "The long way round, with the dream (short score)"


def ours(path="falling-fifths"):
    def put(old, new):
        old, new = old.strip().splitlines(), new.splitlines()
        assert len(old) == 32 and len(new) == LONG, (len(old), len(new))
        return "\n".join(old[:AT] + new + old[AT:])

    tune = [(at, k, n) for at, keys, n, _ in read(v.DREAM_TUNE) for k in keys]
    sixteenths = lambda cells: "\n".join(" ".join(f"{k}:1/4" for k in (c.split() * 16)[bar * 16:bar * 16 + 16]) if c else "r:4" for c in cells for bar in range(2))
    cells = [list(pair) for pair in v.DREAM]
    cells[-1][0] = "a2 d3 e3 g3 c4"  # the D is the bass's alone
    chords = v.CHORDS[60:80]
    low = v.CB[0].replace("\n", "").replace(" ", "").split("|")[60:80]
    for i, k in enumerate(low):
        low[i] = low[i - 1] if k == "-" else k
    for i, (name, bass, *cell) in enumerate(PATHS[path], 4):
        cells[i], chords[i * 2], low[i * 2:i * 2 + 2] = cell, name, [bass] * 2
    was = s.ours()
    names = was["symbols"].split()
    after = lambda bar: bar + LONG if bar > AT else bar
    parts = dict(melody=put(was["melody"], "\n".join(s.row(tune, bar) for bar in range(LONG))),
                 added=put(was["added"], sixteenths([three for _, three in cells])),
                 chords=put(was["chords"], sixteenths([five for five, _ in cells])),
                 bass=put(was["bass"], "\n".join(f"{k}:4" for k in low)),
                 drum=put(was["drum"], "\n".join([s.ONCE] * (LONG - 1) + ["r:4"])),
                 symbols=" ".join(names[:AT] + chords + names[AT:] + ["G", "-"]),
                 sections={after(b): t for b, t in was["sections"].items()} | {AT + 1: "The dream: five against three, your phrases at half speed", 53: "Ending: the last time only"},
                 pedal={after(b) for b in was["pedal"]} | set(range(AT + 1, AT + LONG + 1)) | {53})
    for part, bars in ENDING.items():
        parts[part] += "\n" + bars
    return parts | s.lines(strings(low), 54)


def strings(low):
    """15a's, around the dream's cello and basses; `low`: the dream's bass, bar by bar."""
    start, on = AT * 4, LONG * 4
    out = {part: [(t + on if t >= start else t, k, n) for t, k, n in notes] for part, notes in s.strings().items()}
    at = start
    for k, bars in THREAD:
        out["cellos"].append((at, k, bars * 4))
        at += bars * 4
    out["basses"] += [(start + i * 4, low[i], 8) for i in range(0, LONG, 2)]
    for part, keys in HOME.items():
        out[part] += [(208, k, 8) for k in keys]
    return out


NUMBER = {"falling-fifths": 8, "through-F": 9}


def file(path="falling-fifths"):
    return s.HERE / f"15a-dream-short-score-{NUMBER[path]}.mscz"


def clip(path, first=31, last=38):
    """Bars first to last of the piece with that path, alone."""
    import short_play
    from continuo.audio_io import write_wav
    from continuo.score import RENDERS
    from sketches import OUT
    with tempfile.TemporaryDirectory() as d:
        short_score.write(Path(d) / "try.mscz", TITLE, 64, 1, **ours(path))
        x = short_score.read(Path(d) / "try.mscz")
    a, b = first * 4 - 4, last * 4
    cut = {part: [(at - a, k, n) for at, k, n in getattr(x, part) if a <= at < b] for part in short_score.PARTS}
    x = replace(x, bars=last - first + 1, pedal={p - first + 1 for p in x.pedal if first <= p <= last}, **cut)
    write_wav(RENDERS / OUT / f"dream-chords-{path}.wav", short_play.sounds(x)[0], norm=False)
    print("dream-chords-" + path)


if __name__ == "__main__":
    if "chords" in sys.argv:
        for path in [p for p in PATHS if p in sys.argv] or PATHS:
            clip(path)
    else:
        for path in PATHS:
            if not file(path).exists():
                short_score.write(file(path), TITLE.replace("dream (", "dream, through F (") if path == "through-F" else TITLE, 64, 1, **ours(path))
