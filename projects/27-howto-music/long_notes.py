"""Daybreak after the love theme of Rhapsody in Blue (Andantino moderato): how it works, not
its notes. README, "What the love theme does", has the study.

- **The tune moves for one bar, then holds for three.** Each held note is a half step above
  the last (D, D#, E, then E, F, F#) while the bass steps down.
- **Under the held notes an inner voice goes round** Daybreak's own A, A#, B, A#: four notes on
  a rhythm of five, so it lands differently in every bar. The chords change around it.
- **Where the tune moves, everyone moves with it**, in chords. Where it holds, the piano rolls
  and pulses as in The River Under the Ice.
- **Handed down:** the cellos sing it, violas underneath. The violins take over, and the second
  time they sing it an octave up with the cellos underneath. No climax.

Bars 1-2 open, 3-10 cellos, 11-14 the turn, 15-22 violins, 23-24 home.

    .venv\\Scripts\\python projects\\27-howto-music\\long_notes.py
"""
from build import T, even, perform, save

PHRASE = "D Bm7 B7/A Em/G Em9 A9 G9 D/F#".split()
CHORDS = ["D", "D+"] + PHRASE + "B9 Em9 Gm6 A9sus".split() + PHRASE + ["Gm6", "D"]
FORCE = [54, 53, 51, 50, 50, 50, 51, 50, 50, 50, 51, 50, 50, 49, 49, 48, 48, 48, 49, 48, 48, 47, 46, 44]


def around(cell):
    """Three bars of the inner voice."""
    notes = (cell.split() * 4)[:15]
    beats = ("1/2", "1", "1/2", "1", "1") * 3
    rows = [f"{k}:{n}" for k, n in zip(notes, beats)]
    return "\n".join(" ".join(rows[i:i + 5]) for i in (0, 5, 10))


def rest(bars):
    return "r:4\n" * bars


FIRST, SECOND = around("a3 a#3 b3 a#3"), around("b3 c4 c#4 c4")

CELLOS = f"""{rest(2)}a3:1 d4:1/2 e4:1/2 f#4:1 e4:1
d4:4
d#4:4
e4:4
b3:1 e4:1/2 f#4:1/2 g4:1 f#4:1
e4:4
f4:4
f#4:4
a3:4
g3:4
g3:4
g3:4
a3:4
{FIRST}
g3:4
{SECOND}
bb3:4
a3:4"""
VIOLAS = f"""{rest(2)}a3:4
{FIRST}
g3:4
{SECOND}
d#4:4
d4:4
d4:4
d4:4
d4:4
f#4:4
-:4
g4:4
-:4
-:4
-:4
a4:4
bb4:4
a4:4"""
VIOLINS = f"""{rest(10)}f#4:1 b4:1/2 c#5:1/2 d#5:1 c#5:1
b4:4
d4:1 g4:1/2 a4:1/2 bb4:1 a4:1
f#4:2 e4:2
a4:1 d5:1/2 e5:1/2 f#5:1 e5:1
d5:4
d#5:4
e5:4
b4:1 e5:1/2 f#5:1/2 g5:1 f#5:1
e5:4
f5:4
f#5:4
e5:4
d5:4"""
BASSES = rest(10) + "\n".join(f"{k}:4" for k in "b1 e2 g1 a1 d2 b1 a1 g1 e2 a1 g1 f#1 g1 d2".split())

LEFT_PHRASE = f"""d2+a2:1 a2:1 d2+a2:1 b2:1
{even(T, "b1 f#2 b2 d3 f#3 d3 b2 f#2 d3 f#3 d3 b2")}
{even(T, "a1 f#2 a2 d#3 f#3 d#3 a2 f#2 a2 f#3 d#3 a2")}
{even(T, "g1 e2 g2 b2 e3 g3 e3 b2 g2 e3 b2 g2")}
e2+b2:1 g2:1 e2+b2:1 d3:1
{even(T, "a1 e2 g2 e3 g3 e3 a2 g2 e3 g3 e3 g2")}
{even(T, "g1 d2 g2 d3 f3 g3 f3 d3 g2 f3 d3 g2")}
{even(T, "f#1 d2 f#2 a2 d3 f#3 d3 a2 f#2 d3 a2 f#2")}"""
LEFT = f"""
{even(T, "d2 a2 d3 f#3 a3 d4 e4 d4 a3 f#3 d3 a2")}
{even(T, "d2 a#2 d3 f#3 a#3 d4 e4 d4 a#3 f#3 d3 a#2")}
{LEFT_PHRASE}
b1+f#2:1 a2:1 b1+f#2:1 a2:1
{even(T, "e2 b2 d3 g3 d3 b2 e2 b2 e3 g3 e3 b2")}
g1+d2:1 g2:1 g1+d2:1 bb2:1
a1:1/2 e2:1/2 a2:1/2 d3:1/2 g3:1/2 d3:1/2 a2:1/2 e2:1/2
{LEFT_PHRASE}
{even(T, "g1 d2 g2 bb2 d3 g3 d3 bb2 g2 d3 bb2 g2")}
d2+a2+d3:4
"""


def pulse(low, high):
    """Off the beat, letting go at once; the third lift reaches up."""
    return f"r:1/2 {low}:1/2! r:1 r:1/2 {high}:1/2! r:1/2 {low}:1/2!"


def quick(low, high):
    two = lambda c: f"r:1/3 {c}:1/3! {c}:1/3!"
    return " ".join(map(two, (low, low, high, low)))


SUNG = "d4+f#4:1! f#4+a4:1/2! g4+b4:1/2! a4+d5:1! g4+b4:1!"
SUNG_2 = "e4+g4:1! g4+b4:1/2! a4+c#5:1/2! b4+e5:1! a4+d5:1!"
RIGHT = "\n".join([
    "r:1/2 a4+d5:1/2 r:1 r:1/2 a4+e5:1/2 r:1/2 a4+d5:1/2", "r:1/2 a#4+d5:1/2 r:1 r:1/2 a#4+e5:1/2 r:1",
    SUNG, pulse("f#4+d5", "a4+f#5"), pulse("f#4+d#5", "a4+f#5"), pulse("g4+e5", "e5+g5"),
    SUNG_2, pulse("g4+e5", "b4+g5"), pulse("g4+b4", "b4+f5"), pulse("f#4+a4", "a4+f#5"),
    "f#4+a4:1! f#4+a4:1/2! a4+d#5:1/2! a4+f#5:1! a4+d#5:1!", pulse("g4+d5", "b4+f#5"),
    "bb3+e4:1! d4+g4:1/2! e4+g4:1/2! g4+d5:1! e4+g4:1!", pulse("e4+b4", "b4+e5"),
    SUNG, quick("f#4+a4", "a4+d5"), quick("f#4+a4", "a4+d#5"), quick("g4+e5", "e5+g5"),
    SUNG_2, quick("g4+b4", "b4+e5"), quick("g4+b4", "b4+d5"), quick("f#4+a4", "a4+f#5"),
    "r:1/2 g4+d5:1/2! r:3/2 g4+d5:1/2 r:1", "r:2 f#4+a4:2"])

CLOSE = {1: "d4 e4 f#4 a#4 d5 e5", 5: "e4 g4 d5 e5 g5 b5", 9: "a3 f#4 a4 b4 e5 f#5", 13: "a3 d4 e4 g4 b4 d5",
         17: "e5 g5 b5 d6 b5 g5", 21: "f#4 a4 b4 e5 f#5 a5", 22: "g5 e5 d5 bb4 g4 d4"}
HARP = "\n".join(f"r:2 {even(T, CLOSE[bar])}" if bar in CLOSE else "r:4" for bar in range(23)) + "\na4:4"

if __name__ == "__main__":
    p = perform("Daybreak: the long notes", CHORDS, FORCE, RIGHT, LEFT, HARP,
                {"vn": VIOLINS, "va": VIOLAS, "vc": CELLOS, "cb": BASSES},
                balance=dict(vn=-3, vc=-2, va=-4, cb=-11, harp=-4))
    save(p, "6g-long-notes")
