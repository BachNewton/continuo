"""Step 4: what comes after gallop. Gallop plays unchanged; its unresolved low G#
(with A above) rings into bar 4, where each option starts.

    drive   the bass engine starts: G# octaves in eighths, accented 3+3+2, under the
            sigh (A-G#) twice; then G#7 chords stabbed on the accents. Still the
            dominant, still unresolved, but now it has a pulse.
    arrive  the payoff: the sigh turned upside down (B# rising to C#) lands on C#
            minor at last, over a driving C# bass; then bVII (B major) and V7 (G#7),
            each driven the same way, and home to C# minor.
    lift    the whole gallop again, a half step higher: now it's the dominant of
            D minor (A-Bb sigh, A7b9 fall). The key slips up instead of resolving
            (a Kirkhope-style shift).

    .venv\\Scripts\\python projects\\22-romantic\\next.py
"""
from fractions import Fraction as F

from continuo.score import Piece

from gallop import LENGTH, add_gallop

START = F(12)  # bar 4
EIGHTH = F(1, 2)


def opening(title):
    p = Piece(f"gallop → {title}", bpm=80)
    add_gallop(p, end_hold=START - LENGTH)
    return p


def drive_bar(p, t, octave, chord=None):
    """Eight eighths of a bass octave, accented 3+3+2; optional RH chord on the accents."""
    for e in range(8):
        acc = e in (0, 3, 6)
        p.add(t + e * EIGHTH, octave, 120 if acc else 84, EIGHTH, staff="lh")
        if chord and acc:
            p.add(t + e * EIGHTH, chord, 112, EIGHTH, staff="rh")


def drive():
    p = opening("drive")
    p.chord(START, "G# pedal", "V")
    drive_bar(p, START, ["g#1", "g#2"])
    drive_bar(p, START + 4, ["g#1", "g#2"], ["b#4", "d#5", "f#5", "g#5"])
    for t, vel in ((START, 120), (START + 2, 126)):
        p.add(t, ["a4", "a5"], vel, EIGHTH)
        p.add(t + EIGHTH, ["g#4", "g#5"], vel - 8, F(3, 2))
    p.chord(START + 4, "G#7", "V7")
    p.add(START + 8, ["g#1", "g#2"], 124, 3)
    p.add(START + 8, ["b#4", "d#5", "f#5", "g#5"], 120, 3)
    return p


def arrive():
    p = opening("arrive")
    p.add(START - EIGHTH, ["b#4", "b#5"], 118, EIGHTH)          # the sigh, upside down
    p.add(START, ["c#5", "c#6"], 126, 4)
    bars = [("C#m", "i", ["c#1", "c#2"], None),
            ("B", "bVII", ["b0", "b1"], ["d#5", "f#5", "b5"]),
            ("G#7", "V7", ["g#1", "g#2"], ["b#4", "d#5", "f#5", "g#5"])]
    for i, (sym, rn, octave, chord) in enumerate(bars):
        p.chord(START + 4 * i, sym, rn)
        drive_bar(p, START + 4 * i, octave, chord)
    end = START + 12
    p.chord(end, "C#m", "i")
    p.add(end, ["c#1", "c#2"], 126, 4)
    p.add(end, ["g#4", "c#5", "e5", "g#5", "c#6"], 122, 4)
    return p


def lift():
    p = opening("lift")
    add_gallop(p, START, up="m2", label=False)
    p.chord(START, "N.C.", "(V/bii)")
    p.chord(START + 6, "A7b9", "V7b9/bii")
    p.chord(START + LENGTH, "A(b9)", "V(b9)/bii")
    return p


if __name__ == "__main__":
    for name, fn in (("drive", drive), ("arrive", arrive), ("lift", lift)):
        fn().save(f"22-romantic/next-{name}")
