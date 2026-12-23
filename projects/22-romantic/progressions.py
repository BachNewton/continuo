"""The three candidate progressions alone: piano, one chord every two beats, so Kyle can
choose. Kyle: "Focus on the bass line and the lead voice because these make a big
difference."

Each chord: the bass as a low octave (left hand), three notes in the right hand with
the lead on top. Both outer lines are written as melodies: the inner voices move as
little as possible between them. Every progression ends with the lead on B# rising to
C# over V7 - i: the sigh turned upside down, as in the arrival.

    falling   C#m  B    E    A    F#m  D    G#7  G#7  C#m
       bass   C#   B    E    A    F#   D    G#   G#   C#    (leaps of 4ths and 5ths)
       lead   E    D#   B    C#   C#   D    B#   B#   C#
    lament    C#m  G#/B# B   F#/A# A   D    G#7  G#7  C#m
       bass   C#   B#   B    A#   A    D    G#   G#   C#    (sinking half steps)
       lead   C#   D#   D#   C#   C#   D    B#   B#   C#
    mediant   C#m  A    F    F    D    D    G#7  G#7  C#m
       bass   C#   A    F    F    D    D    G#   G#   C#    (falling major thirds)
       lead   E    C#   C    A    A    F#   F#   B#   C#    (C# to C natural: the lurch)

    .venv\\Scripts\\python projects\\22-romantic\\progressions.py
"""
from fractions import Fraction as F

from continuo.score import Piece

# (symbol, roman, bass, right hand low to high: the last note is the lead)
PROGRESSIONS = {
    "falling": [
        ("C#m", "i", "c#2", ["g#4", "c#5", "e5"]),
        ("B", "bVII", "b1", ["f#4", "b4", "d#5"]),
        ("E", "III", "e2", ["e4", "g#4", "b4"]),
        ("A", "bVI", "a1", ["e4", "a4", "c#5"]),
        ("F#m", "iv", "f#1", ["f#4", "a4", "c#5"]),
        ("D", "bII", "d2", ["f#4", "a4", "d5"]),
        ("G#7", "V7", "g#1", ["d#4", "f#4", "b#4"]),
        ("G#7", "V7", "g#1", ["d#4", "f#4", "b#4"]),
        ("C#m", "i", "c#2", ["e4", "g#4", "c#5"]),
    ],
    "lament": [
        ("C#m", "i", "c#2", ["e4", "g#4", "c#5"]),
        ("G#/B#", "V6", "b#1", ["d#4", "g#4", "d#5"]),
        ("B", "bVII", "b1", ["f#4", "b4", "d#5"]),
        ("F#/A#", "IV6", "a#1", ["f#4", "a#4", "c#5"]),
        ("A", "bVI", "a1", ["e4", "a4", "c#5"]),
        ("D", "bII", "d2", ["f#4", "a4", "d5"]),
        ("G#7", "V7", "g#1", ["d#4", "f#4", "b#4"]),
        ("G#7", "V7", "g#1", ["d#4", "f#4", "b#4"]),
        ("C#m", "i", "c#2", ["e4", "g#4", "c#5"]),
    ],
    "mediant": [
        ("C#m", "i", "c#2", ["g#4", "c#5", "e5"]),
        ("A", "bVI", "a1", ["e4", "a4", "c#5"]),
        ("F", "bIV", "f1", ["f4", "a4", "c5"]),
        ("F", "bIV", "f1", ["c4", "f4", "a4"]),
        ("D", "bII", "d1", ["d4", "f#4", "a4"]),
        ("D", "bII", "d1", ["a3", "d4", "f#4"]),
        ("G#7", "V7", "g#1", ["b#3", "d#4", "f#4"]),
        ("G#7", "V7", "g#1", ["d#4", "f#4", "b#4"]),
        ("C#m", "i", "c#2", ["e4", "g#4", "c#5"]),
    ],
}


def build(name):
    p = Piece(f"progression · {name}", bpm=80)
    t = F(0)
    chords = PROGRESSIONS[name]
    for i, (symbol, roman, bass, rh) in enumerate(chords):
        last = i == len(chords) - 1
        dur = F(4) if last else F(2)
        octave = bass[:-1] + str(int(bass[-1]) + 1)
        p.chord(t, symbol, roman)
        p.add(t, [bass, octave], 104, dur, staff="lh")
        p.add(t, rh[:-1], 84, dur, staff="rh")     # inner voices, softer
        p.add(t, rh[-1:], 100, dur, staff="rh")    # the lead, on top
        t += dur
    return p


if __name__ == "__main__":
    for name in PROGRESSIONS:
        build(name).save(f"22-romantic/progression-{name}")
