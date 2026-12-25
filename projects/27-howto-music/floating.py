"""Three loops that never quite land, each on one idea from how Aquatic Ambience floats: no
chord that pulls home, a note that never moves, a bass that keeps sinking, ninths that blur
the edges. New chords, in brighter keys. Each loop is eight bars, heard twice: first the
harmony, then with a tune.

- **10a, one note stays.** The bass falls in thirds (D B G E C A F Bb) while the violins climb.
  D belongs to all eight chords, and the harp keeps ringing it.
- **10b, always climbing.** Every second chord promises a home and the next one is somewhere
  else, a minor third up from the last. Four of those and it's back where it began. The violins
  rise a whole octave while the violas sink by half steps.
- **10c, the floor moves.** The harp has three notes, A D E, and never changes them. Only the
  bass moves, and it changes what they mean.

    .venv\\Scripts\\python projects\\27-howto-music\\floating.py [10a-one-note-stays ...]
"""
import sys

from build import even, perform, save

E8, T = "1/2", "1/3"
whole = lambda keys: "\n".join("r:4" if k == "r" else f"{k}:4" for k in keys.split())
waves = lambda rows: "\n".join(even(E8, row) for row in rows.strip().splitlines())
rows = lambda *parts: "\n".join(part.strip() for part in parts)
rest = lambda bars: "\n".join(["r:4"] * bars)

# ------------------------------------------------------------ 10a
SINK = waves("""
d2 a2 e3 f#3 a3 f#3 e3 a2
b1 f#2 d3 f#3 a3 d4 a3 f#3
g1 d2 b2 d3 a3 b3 a3 d3
e2 b2 g3 d4 b3 g3 d3 b2
c2 g2 e3 g3 d4 e4 d4 g3
a1 e2 c3 e3 g3 d4 c4 g3
f1 c2 a2 d3 f3 a3 c4 a3
bb1 f2 d3 f3 a3 c4 a3 f3
""")
STAYS = dict(
    title="One note stays", bpm=72, key_sharps=2,
    chords="Dadd9 Bm7 Gadd9 Em7 Cadd9 Am11 F6 Bbmaj9".split() * 2 + ["Dadd9"],
    force=[46, 46, 47, 48, 50, 49, 48, 47, 48, 50, 51, 52, 54, 52, 50, 48, 44],
    right=rows(rest(8), """
r:1 a4:1 f#5:3/2 e5:1/2
d5:1 a5:2 f#5:1
b5:3 a5:1
g5:1/2 d6:1 b5:1/2 g5:2
e6:3 d6:1
c6:1 g5:1 a5:1/2 e5:3/2
a5:1/2 c6:1 a5:1/2 f5:2
d5:1 f5:1 a5:2
f#5:4"""),
    left=rows(SINK, SINK, "d2+a2+e3+f#3:4"),
    harp=rows("""
r:1/2 d5:3 d6:1/2
r:1/2 d5:7/2
r:1/2 d5:3 d4:1/2
r:1/2 d5:7/2
r:1/2 d5:3 d6:1/2
r:1/2 d5:7/2
r:1/2 d5:3 d4:1/2
r:1/2 d5:7/2""", """
r:1/2 d5:3 d6:1/2
r:1/2 d5:7/2
r:1/2 d5:3 d4:1/2
r:1/2 d5:7/2
r:1/2 d5:3 d4:1/2
r:1/2 d5:7/2
r:1/2 d5:3 d4:1/2
r:1/2 d5:7/2
r:1/2 d5:7/2"""),
    strings=dict(
        vn=rows(*["f#4:4\na4:4\nb4:4\nb4:2 d5:2\ne5:4\ne5:2 c5:2\nc5:4\na4:4"] * 2, "f#4:4"),
        va=whole(" ".join(["a3 f#3 b3 g3 g3 a3 a3 f3"] * 2 + ["a3"])),
        vc=whole(" ".join(["d3 b2 g2 e2 c2 a2 f2 bb2"] * 2 + ["d3"])),
        cb=whole("r " * 8 + "d2 b1 g1 e1 c2 a1 f1 bb1 d2")),
    balance=dict(harp=-5, vn=-2, va=-5, vc=-1, cb=-7))

# ------------------------------------------------------------ 10b
RISES = f"""
r:4
r:2 {even(T, "d4 f4 a4 c5 d5 f5")}
r:4
r:2 {even(T, "f4 ab4 c5 eb5 f5 ab5")}
r:4
r:2 {even(T, "ab4 b4 eb5 gb5 ab5 b5")}
r:4
r:2 {even(T, "b4 d5 f#5 a5 b5 d6")}"""
PULSE = "\n".join(f"r:1/2 {c}:3/2 r:1/2 {c}:3/2" for c in (
    "c#4+e4+f#4 c4+d4+f4 c4+e4+g4 ab3+c4+eb4 c4+eb4+g4 b3+eb4+gb4 a#3+c#4+f#4 a3+d4+f#4").split())
CLIMBS = dict(
    title="Always climbing", bpm=72, key_sharps=0, blend="mostly",
    chords="Dmaj9 G9sus Fmaj9 Bb9sus Abmaj9 Db9sus Bmaj9 E9sus".split() * 2 + ["Dmaj9"],
    force=[46, 46, 47, 47, 48, 48, 49, 49, 48, 49, 50, 51, 52, 53, 52, 49, 44],
    right=rows(PULSE, """
f#5:3/2 c#5:1/2 e5:2
d5:1 a5:2 f5:1
a5:3/2 e5:1/2 g5:2
f5:1 c6:2 ab5:1
c6:3/2 g5:1/2 bb5:2
ab5:1 eb6:2 b5:1
d#6:1 c#6:1 a#5:1 f#5:1
a5:1 f#5:1 d5:1 b4:1
e5:4"""),
    left=rows(whole("d2+a2 g1+d2 f1+c2 bb1+f2 ab1+eb2 db2+ab2 b1+f#2 e2+b2"), waves("""
d2 a2 e3 f#3 c#4 f#3 e3 a2
g1 d2 a2 c3 f3 a3 f3 c3
f1 c2 g2 a2 e3 a3 e3 c3
bb1 f2 ab2 c3 eb3 ab3 eb3 c3
ab1 eb2 c3 eb3 g3 bb3 g3 eb3
db2 ab2 eb3 gb3 b3 eb4 b3 gb3
b1 f#2 d#3 f#3 a#3 c#4 a#3 f#3
e2 b2 f#3 a3 d4 a3 f#3 b2"""), "d2+a2+f#3+c#4:4"),
    harp=rows(RISES, RISES, "r:4"),
    strings=dict(
        vn=whole(" ".join(["e4 f4 g4 ab4 bb4 b4 c#5 d5"] * 2 + ["e4"])),
        va=whole(" ".join(["a3 a3 a3 ab3 g3 gb3 f#3 f#3"] * 2 + ["a3"])),
        vc=whole(" ".join(["d3 g2 f2 bb2 ab2 db3 b2 e2"] * 2 + ["d3"])),
        cb=whole("r " * 8 + "d2 g1 f1 bb1 ab1 db2 b1 e1 d2")),
    balance=dict(harp=-4, vn=-1, va=-3, vc=-1, cb=-7))

# ------------------------------------------------------------ 10c
THREE = ("a4 d5 e5 " * 46).split()  # three notes over eight eighths: they never line up the same
FLOOR = dict(
    title="The floor moves", bpm=72, key_sharps=2,
    chords="Dadd9 Bm11 Bbmaj7#11 G69 Dadd9 C69 Bbmaj7#11 Fmaj7".split() * 2 + ["Dadd9"],
    force=[46, 46, 48, 47, 48, 49, 48, 47, 48, 49, 50, 50, 52, 51, 50, 48, 44],
    right="""
r:1 f#4:3
d4:1 f#4:3
f4:2 d4:2
b3:1 g4:3
r:1 f#4:3
e4:1 g4:3
f4:2 d4:2
c5:2 f4:2
r:4
r:2 f#4:1 b4:1
r:4
r:2 d4:1 g4:1
r:4
r:2 g4:1 c5:1
r:4
r:2 f4:1 c5:1
d4+f#4:4""",
    left=rows(whole("d2+a2 b1+f#2 bb1+f2 g1+d2 d2+a2 c2+g2 bb1+f2 f1+c2"), """
d2:1 a2:1 f#3:1 a3:1
b1:1 f#2:1 d3:1 f#3:1
bb1:1 f2:1 d3:1 f3:1
g1:1 d2:1 b2:1 d3:1
d2:1 a2:1 f#3:1 a3:1
c2:1 g2:1 e3:1 g3:1
bb1:1 f2:1 d3:1 a3:1
f1:1 c2:1 a2:1 c3:1
d2+a2:4"""),
    harp=rows(*[even(E8, " ".join(THREE[8 * b:8 * b + 8])) for b in range(16)], "a4:1/2 d5:1/2 e5:3"),
    strings=dict(
        vn=rows(rest(8), """
f#4:3 a4:1
b4:2 f#4:2
f4:1 a4:1 c5:2
b4:3 g4:1
a4:1 d5:1 f#5:2
e5:3 c5:1
d5:2 a4:2
c5:2 a4:2
a4:4"""),
        va=whole(" ".join(["f#3 f#3 f3 b3 f#3 g3 f3 c4"] * 2 + ["f#3"])),
        vc=whole(" ".join(["d3 b2 bb2 g2 d3 c3 bb2 f2"] * 2 + ["d3"])),
        cb=whole("r " * 8 + "d2 b1 bb1 g1 d2 c2 bb1 f1 d2")),
    balance=dict(harp=-1, vn=0, va=-5, vc=-1, cb=-7))

IDEAS = {"10a-one-note-stays": STAYS, "10b-always-climbing": CLIMBS, "10c-the-floor-moves": FLOOR}

if __name__ == "__main__":
    for name in sys.argv[1:] or IDEAS:
        save(perform(**IDEAS[name]), name)
