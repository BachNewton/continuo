"""Step 3, take 3: the gallop fall, passing through several chords, the dom7 among them.

Kyle: "I still want a dom7, I just meant I don't want it to be the only chord spelled
on the way down." Kept from fall-gallop: the climb, short-short-long runs of uneven
length, long notes on colour tones, the low G# with A ringing at the end (unresolved).

Written in beats (continuo.score), so each saves its sheet music for the Score window.
Rhythm: every run fills exactly one beat of sixteenth-note triplets (six slots): some
runs are 4 shorts + a long of 2, some 3 + 3, some 2 + 4, so the long note lands in a
different place in each beat and the gallop limps. Each beat sits on one staff, so
the sheet music reads cleanly.

    flat-seven   G#7 (V7) - B7 (bVII7, Kyle's flat-7 chord, here as a dominant that
                 points away, to E) - A add9 (bVI) - G#7 again.
    neapolitan   G#7 - D major (the Neapolitan, a tritone from G#: maximum distance
                 from the dominant) - G#7 - diminished 7th on B (G# B D F).
    slide        dominant sevenths sliding down a half step at a time, G#7, G7, F#7,
                 each one failing to resolve, then snapping back to G#7.

    .venv\\Scripts\\python projects\\22-romantic\\fall3.py
"""
from fractions import Fraction as F

from continuo.sampler import midi
from continuo.score import Piece

SHORT = F(1, 6)


def climb(p):
    t = F(0)
    for octave, vel in ((2, 108), (3, 116), (4, 124)):
        p.add(t, [f"a{octave}", f"a{octave + 1}"], vel, F(1, 2))
        p.add(t + F(1, 2), [f"g#{octave}", f"g#{octave + 1}"], vel - 10, F(3, 2))
        t += 2
    return t


def fall(title, groups, labels):
    p = Piece(f"fall3 · {title}", bpm=80)
    p.chord(0, "N.C.", "(V)")
    t = climb(p)
    for g, (symbol, roman) in enumerate(labels):  # one chord per beat of the fall
        p.chord(t + g, symbol, roman)
    for g, (shorts, long_n) in enumerate(groups):
        notes = shorts + [long_n]
        staff = "rh" if sum(midi(n) for n in notes) / len(notes) >= 60 else "lh"
        for n in shorts:
            p.add(t, n, 104 + 3 * g, SHORT, hold=SHORT * F(13, 10), staff=staff)
            t += SHORT
        ln = 1 - SHORT * len(shorts)  # the long note fills the rest of the beat
        p.add(t, long_n, 122, ln, hold=ln + SHORT / 2, staff=staff)
        t += ln
    p.chord(t, "G#(b9)", "V(b9)")
    p.add(t, ["g#1", "g#2"], 118, 3)
    p.add(t, ["a3"], 112, 3, staff="rh")
    return p


VARIANTS = {
    "flat-seven": [
        (["g#5", "f#5", "d#5", "b#4"], "a4"),   # G#7, long on the flat 9
        (["f#4", "d#4", "b3"], "a3"),           # B7, long on its 7th
        (["e3", "c#3"], "b2"),                  # A, long on its 9th
        (["g#2", "f#2", "d#2"], "b#1"),         # G#7, long on the leading tone
    ],
    "neapolitan": [
        (["b#5", "a5", "f#5"], "d#5"),          # G#7b9
        (["d5", "a4", "f#4"], "e4"),            # D major, long on its 9th
        (["d#4", "b#3", "a3", "g#3"], "f#3"),   # G#7b9, long on the 7th
        (["f3", "d3", "b2"], "g#2"),            # B diminished 7th
    ],
    "slide": [
        (["g#5", "f#5", "d#5"], "b#4"),         # G#7
        (["b4", "g4", "f4"], "d4"),             # G7
        (["c#4", "a#3", "f#3"], "e3"),          # F#7
        (["d#3", "b#2"], "f#2"),                # back to G#7
    ],
}


LABELS = {
    "flat-seven": [("G#7b9", "V7b9"), ("B7", "bVII7"), ("A(add9)", "bVI"), ("G#7", "V7")],
    "neapolitan": [("G#7b9", "V7b9"), ("D", "bII"), ("G#7b9", "V7b9"), ("B°7", "°7")],
    "slide": [("G#7", "V7"), ("G7", "bV7"), ("F#7", "IV7"), ("G#7", "V7")],
}


if __name__ == "__main__":
    for name, groups in VARIANTS.items():
        fall(name, groups, LABELS[name]).save(f"22-romantic/fall3-{name}")
