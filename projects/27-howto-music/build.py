"""Daybreak grown into a build, 22 bars, written note by note.

- **Bars 1-8** The piano after bar 5 of The River Under the Ice (project 24): the left hand
  rolls over two octaves, in triplets and then in an uneven short-long-short, and the right
  hand sings off the beat with chords tucked in underneath. The harp answers every second bar.
- **Bars 9-12** The pulse from the river's bar 25: off-beat chords that tighten, eighths, then
  triplets, then sixteenths. The harp has the tune. Basses join, then violas.
- **Bars 13-18** After Gershwin: the harmony climbs in minor thirds (G, Bb, Db, E), the piano
  becomes a rhythm of repeated notes over a stride bass, and the violins sing over it, one
  unbroken rising line from D to E. Anticipation only: the layers gather, the level doesn't.
- **Bars 19-22** No climax. The violins step down instead of up, the opening comes back
  underneath them, and the layers leave.

Every string section is Muse Strings with the synth inside. No guitar until Kyle picks one.

    .venv\\Scripts\\python projects\\27-howto-music\\build.py
"""
from fractions import Fraction as F

import soundfile as sf

from continuo import muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.score import by_staff

from phrase import read
from pieces import Low
from sketches import OUT, clashes, for_a_voice, levels

CHORDS = "D D+ Bm/D Gm/D Gadd9 A/G D/F# A9sus D D+ Bm/D D7 G Bb Db E A9sus A9sus D D+ Gm/D D".split()
FORCE = [48, 49, 50, 50, 52, 54, 55, 52, 48, 50, 53, 54, 54, 55, 56, 56, 55, 52, 50, 49, 47, 44]


def even(n, notes):
    return " ".join(f"{k}:{n}" for k in notes.split())


T, S = "1/3", "1/4"
RIGHT = f"""
f#5:1 a4+d5:1/2 r:1/2 a4+d5:1/2 a5:1 a4+d5:1/2
g#5:1/2! f#5:1 a#4+d5:1/2 e5:1/2! d5:1/2 r:1
b4+d5:1/2 f#5:1 b4+d5:1/2 b5:1 a5:1/2! f#5:1/2
g5:3/2 bb4+d5:1/2 a5:1/2! g5:1/2 r:1
b5:1 b4+d5:1/2 r:1/2 d5+g5:1/2 d6:1 b5:1/2
c#6:1/2 a5:1 c#5+e5:1/2 b5:1/2! a5:1/2 r:1
a5:1/2 d5+f#5:1/2 b5:1/2! a5:1 d5+f#5:1/2 f#5:1
e5:1 b4+d5:1/2 g5:1/2 e5:1 b4:1
r:1/2 a3+d4+f#4:1/2! r:1/2 a3+d4+f#4:1/2! r:1/2 a3+d4+f#4:1/2! r:1/2 a3+d4+f#4:1/2!
r:1/2 a#3+d4+f#4:1/2! r:1/2 a#3+d4+f#4:1/2! r:1/2 a#3+d4+g#4:1/2! r:1/2 a#3+d4+f#4:1/2!
r:1/3 b3+d4+f#4:1/3! b3+d4+f#4:1/3! r:1/3 b3+d4+f#4:1/3! b3+d4+f#4:1/3! r:1/3 b3+d4+a4:1/3! b3+d4+a4:1/3! r:1/3 b3+d4+f#4:1/3! b3+d4+f#4:1/3!
r:1/3 c4+f#4+a4:1/3! c4+f#4+a4:1/3! r:1/2 c4+f#4+a4:1/4! c4+f#4+a4:1/4! r:1/2 c4+f#4+a4:1/4! c4+f#4+a4:1/4! r:1/4 d4+f#4+c5:1/4! d4+f#4+c5:1/4! d4+f#4+c5:1/4!
{even(S, "g4 g4 b4 g4 g4 b4 g4 b4 g4 g4 d5 g4 g4 d5 b4 d5")}
{even(S, "bb4 bb4 d5 bb4 bb4 d5 bb4 d5 f5 bb4 bb4 f5 bb4 bb4 d5 f5")}
{even(S, "db5 db5 f5 db5 db5 f5 db5 f5 db5 ab5 db5 db5 ab5 db5 f5 ab5")}
{even(S, "e5 e5 g#5 e5 e5 g#5 e5 b5 e5 e5 b5 e5 g#5 b5 e6 b5")}
{even(S, "a5 a5 d6 a5 a5 d6 a5 e6 d6 b5 a5 e5 b5 a5 e5 d5")}
{even(S, "g5 e5 d5 b4 e5 d5 b4 a4")} b4:1/2 e5:1/2 a4:1/2 d5:1/2
f#5:1 a4+d5:1/2 r:1/2 a4+d5:1/2 a5:1 a4+d5:1/2
g#5:1/2! f#5:1 a#4+d5:1/2 e5:1/2! d5:1/2 r:1
g5:3/2 bb4+d5:1/2 a5:1/2! g5:1/2 r:1
d4:1/3 a4:1/3 d5:1/3 f#5:3
"""
LEFT = f"""
{even(T, "d2 a2 d3 f#3 a3 d4 e4 d4 a3 f#3 d3 a2")}
d2:1/4 d3:1/2 a#3:1/4 f#3:1/3 d3:1/3 a#2:1/3 d2:1/4 d3:1/2 f#3:1/4 a#3:1/2 f#3:1/2
{even(T, "d2 b2 d3 f#3 b3 d4 e4 b3 f#3 d3 b2 d3")}
d2:1/4 d3:1/2 g3:1/4 bb3:1/3 g3:1/3 d3:1/3 d2:1/4 bb2:1/2 g3:1/4 d4:1/2 bb3:1/2
{even(T, "g1 d2 g2 d3 g3 b3 d4 b3 g3 d3 b2 d3")}
g1:1/4 g2:1/2 e3:1/4 a3:1/3 e3:1/3 c#3:1/3 g2:1/4 e3:1/2 a3:1/4 c#4:1/2 a3:1/2
{even(T, "f#1 d2 a2 d3 f#3 a3 d4 a3 f#3 d3 a2 d3")}
a1:1/4 a2:1/2 e3:1/4 g3:1/3 e3:1/3 a2:1/3 a1:1/4 e3:1/2 g3:1/4 b3:1/2 g3:1/2
d2+a2+f#3:2 d2:2
d2+a#2+f#3:2 d2:2
d2+b2+f#3:2 d2:2
d2+c3+f#3:2 d2:1 d3:1
g1+g2:1 d3+b3:1 d2:1 g3+b3:1
bb1+bb2:1 d3+bb3:1 f2:1 f3+bb3:1
db2:1 ab2+f3:1 ab1:1 f3+ab3:1
e2:1 b2+g#3:1 b1:1 e3+g#3:1
a1+a2:1 e3+g3:1 e2:1 g3+b3:1
a1+a2:1 e3+g3:1 e2:1 g3+b3:1
{even(T, "d2 a2 d3 f#3 a3 d4 e4 d4 a3 f#3 d3 a2")}
d2:1/4 d3:1/2 a#3:1/4 f#3:1/3 d3:1/3 a#2:1/3 d2:1/4 d3:1/2 f#3:1/4 a#3:1/2 f#3:1/2
d2:1/4 d3:1/2 g3:1/4 bb3:1/3 g3:1/3 d3:1/3 d2:1/4 bb2:1/2 g3:1/4 d4:1/2 bb3:1/2
d2+a2+d3:4
"""
HARP = f"""
r:4
r:2 {even(T, "d4 e4 f#4 a#4 d5 e5")}
r:4
r:2 {even(T, "d4 e4 g4 bb4 d5 e5")}
r:4
r:2 {even(T, "e4 f#4 a4 b4 c#5 e5")}
r:4
r:2 {even(T, "e4 g4 a4 b4 d5 e5")}
a5:2 f#5:3/2 d5:1/2
d5:1 f#5:1 a#5:2
b5:3 f#5:1
a5:2 c6:1 a5:1
r:2 {even(T, "d4 g4 a4 b4 d5 g5")}
r:2 {even(T, "f4 bb4 c5 d5 f5 bb5")}
r:2 {even(T, "ab4 db5 eb5 f5 ab5 db6")}
r:2 {even(T, "b4 e5 f#5 g#5 b5 e6")}
d6:2 b5:1 a5:1
e5:2 {even(T, "a4 b4 d5 e5 g5 a5")}
f#5:2 {even(T, "a4 b4 d5 e5 f#5 a5")}
f#5:1/3 d5:1/3 a#4:1/3 d5:3
r:2 {even(T, "d4 g4 bb4 d5 g5 bb5")}
a5:4
"""
REST = "r:4\n"
VIOLINS = REST * 12 + """d4:3 e4:1
f4:3 g4:1
ab4:3 bb4:1
b4:3 c#5:1
d5:3 e5:1
e5:4
d5:4
a#4:4
bb4:4
a4:4"""
VIOLAS = REST * 10 + """d4:4
c4:4
b3:2 d4:2
d4:4
db4:4
b3:4
b3:4
b3:4
a3:4
a#3:4
bb3:4
f#3:4"""
CELLOS = "\n".join(f"{k}:4" for k in ("a2 a#2 b2 bb2 b2 c#3 d3 e3 a2 a#2 b2 c3 "
                                       "b2 bb2 ab2 g#2 a2 e3 a2 a#2 bb2 a2").split())
BASSES = REST * 8 + "\n".join(f"{k}:4" for k in "d2 d2 d2 d2 g1 bb1 db2 e1 a1 a1 d2 d2".split()) + "\nr:4\nr:4"
GUITAR = ("a2 d3 a3|a#2 d3 a#3|b2 d3 b3|bb2 d3 g3|g2 d3 g3 b3|a2 e3 a3|f#2 d3 a3|a2 d3 g3 b3|"
          "a2 d3 a3|a#2 d3 a#3|b2 d3 b3|a2 d3 a3 c4|g2 d3 g3 b3|bb2 d3 f3|ab2 db3 f3|g#2 b2 e3|"
          "a2 d3 g3 b3|a2 d3 g3 b3|a2 d3 a3|a#2 d3 a#3|bb2 d3 g3|a2 d3 a3").split("|")


class Build(Low):
    EARLY = {(st, "sus"): 0.08 for st in ("vn", "va", "vc", "cb")}  # a bow takes a moment to speak


def perform(title, chords, force, right, left, harp, strings, blend="half", bpm=66, key_sharps=2,
            guitar=None, strums=None, balance={}):
    """Play parts written as lines of text (phrase.read). `force`: how hard, bar by bar.
    `strings`: {staff: lines}, on Muse Strings. `guitar`: one of muse_guitar.IDS, or none;
    `strums`: its chord for each bar. `balance`: LU against the piano."""
    p = Build(title, bpm=bpm, key_sharps=key_sharps)
    last = len(chords) - 1
    end = lambda at: (at // 4) * 4 + (6 if at // 4 == last else 4)
    hard = lambda at: force[int(at // 4)]
    for bar, name in enumerate(chords):
        t = F(bar * 4)
        p.chord(t, name)
        p.pedals.append((p.when(t), p.when(end(t)) - 0.05))
        if guitar:
            p.play(t, strums[bar].split(), 40, 4, until=end(t), staff="gtr", art="crafter")
    for at, notes, n, short in read(right):
        quick = -5 if n <= F(1, 3) else 0
        lean = 4 if len(notes) == 1 and n >= F(1, 2) else 0  # the tune over its chords
        p.play(at, notes, hard(at) - 2 + quick + lean, n, until=at + n if short else max(at + n, end(at)), staff="rh")
    for at, notes, n, _ in read(left):
        p.play(at, notes, hard(at) - (4 if at % 2 == 0 else 9), n, until=end(at), staff="lh")
    for at, notes, n, _ in read(harp):
        p.play(at, notes, hard(at) + (8 if n >= 1 else 0), n, until=max(at + n, end(at)), staff="harp")
    for staff, part in strings.items():
        for at, notes, n, _ in read(part):
            p.play(at, notes, hard(at) + 6, n, until=at + n, staff=staff)
    p.resonance = 1.0

    muse.use(p, blend)
    p.mixed = by_staff(p.stems())
    del p.stems  # from here on the levelled parts are the mix
    piano = lufs(p.mixed["piano"])
    for part, lu in (dict(vn=-5, va=-9, vc=-3, cb=-9, harp=0) | balance).items():
        if part in p.mixed:
            p.mixed[part] = p.mixed[part] * 10 ** ((piano + lu - lufs(p.mixed[part])) / 20)
    if guitar:
        p.muse_guitar(lu=-7, sound=guitar)
    return p


def build(guitar=None):
    strings = {"vn": VIOLINS, "va": VIOLAS, "vc": CELLOS, "cb": BASSES}
    return perform("Daybreak: the build", CHORDS, FORCE, RIGHT, LEFT, HARP, strings, guitar=guitar, strums=GUITAR)


def save(p, name):
    print(name, "clashes:", clashes(p))
    levels(p)
    wav, _ = p.save(f"{OUT}/{name}")
    x, _ = sf.read(wav)
    write_wav(wav, match_lufs(x, -20), norm=False)
    for_a_voice(wav)


if __name__ == "__main__":
    save(build(), "6f-daybreak-build")
