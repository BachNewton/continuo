"""Step 5: after the arrival on C# minor, strings take the drive, then the piano's
left hand starts an arpeggio. Three chord progressions to choose from.

Kyle on next-arrive: "I like how this resolves to the C#m but I don't like how we
continue with the driven left hand piano. Instead I think I want to start driving
with strings, cello and bass. Then the left-hand piano starts an arpeggio. We need
to come up with a better chord progression."

Kept: gallop, then the sigh turned upside down (B# rising to C#) landing on C# minor
at bar 4. Then eight bars, one chord each:
    bars 4-7    cellos and basses drive: short bowed eighths (spiccato), accented
                3+3+2; basses on the root, cellos an octave above
    bars 8-11   the piano's left hand joins: an eighth-note arpeggio, root - 5th -
                octave - 10th - 12th and back down
    bar 12      home: C# minor, everyone

The progressions (every one ends on V7 and resolves to i):
    falling   i - bVII - III - bVI - iv - bII - V7 - V7
              C#m B E A F#m D G#7: the flat-7 chord opens a fall through the
              relative major (E), the Neapolitan (D) darkens the approach to V7.
    lament    i - V6 - bVII - IV6 - bVI - bII - V7 - V7
              the bass sinks a half step a bar (C# B# B A# A), then D, G#.
    mediant   i - bVI - bIV - bIV - bII - bII - V7 - V7
              C#m A F D: roots falling by major thirds, chords that share one note
              and swap the rest (chromatic mediants, the Kirkhope-style lurch).

    .venv\\Scripts\\python projects\\22-romantic\\arrive2.py
"""
from fractions import Fraction as F


from continuo.score import Piece
from continuo.sampler import midi

from gallop import LENGTH, add_gallop

START = F(12)
EIGHTH = F(1, 2)

# symbol, roman, bass note (letter), chord tones (letters)
CHORDS = {
    "C#m": ("c#", ["c#", "e", "g#"]), "B": ("b", ["b", "d#", "f#"]),
    "E": ("e", ["e", "g#", "b"]), "A": ("a", ["a", "c#", "e"]),
    "F#m": ("f#", ["f#", "a", "c#"]), "D": ("d", ["d", "f#", "a"]),
    "G#7": ("g#", ["g#", "b#", "d#", "f#"]), "G#/B#": ("b#", ["g#", "b#", "d#"]),
    "F#/A#": ("a#", ["f#", "a#", "c#"]), "F": ("f", ["f", "a", "c"]),
}

PROGRESSIONS = {
    "falling": [("C#m", "i"), ("B", "bVII"), ("E", "III"), ("A", "bVI"),
                ("F#m", "iv"), ("D", "bII"), ("G#7", "V7"), ("G#7", "V7")],
    "lament": [("C#m", "i"), ("G#/B#", "V6"), ("B", "bVII"), ("F#/A#", "IV6"),
               ("A", "bVI"), ("D", "bII"), ("G#7", "V7"), ("G#7", "V7")],
    "mediant": [("C#m", "i"), ("A", "bVI"), ("F", "bIV"), ("F", "bIV"),
                ("D", "bII"), ("D", "bII"), ("G#7", "V7"), ("G#7", "V7")],
}


def in_range(letter, lo, hi):
    """`letter` (e.g. 'b#') with the octave that puts it between MIDI lo and hi."""
    for octave in range(0, 8):
        name = f"{letter}{octave}"
        if lo <= midi(name) <= hi:
            return name
    raise ValueError(letter)


def climb_tones(start, letters, count):
    """Chord tones rising from `start` (a note name), `count` of them."""
    out, cur = [start], midi(start)
    while len(out) < count:
        best = None
        for L in letters:
            for octave in range(0, 9):
                name = f"{L}{octave}"
                k = midi(name)
                if k > cur and (best is None or k < midi(best)):
                    best = name
        out.append(best)
        cur = midi(best)
    return out


def drive(p, t, symbol, vel):
    """A bar of spiccato eighths, 3+3+2: basses on the bass note, cellos an octave up."""
    bass_letter, _ = CHORDS[symbol]
    cb = in_range(bass_letter, midi("e1"), midi("d#2"))
    vc = in_range(bass_letter, midi("e2"), midi("d#3"))
    for e in range(8):
        acc = e in (0, 3, 6)
        v = vel + (18 if acc else 0)
        p.add(t + e * EIGHTH, cb, v, EIGHTH, staff="cb", art="spic")
        p.add(t + e * EIGHTH, vc, v, EIGHTH, staff="vc", art="spic")


def arpeggio(p, t, symbol, vel):
    """root - 5th - octave - 10th - 12th - 10th - octave - 5th, in eighths."""
    bass_letter, letters = CHORDS[symbol]
    start = in_range(bass_letter, midi("c2"), midi("b2"))
    up = climb_tones(start, letters, 7)
    pattern = [up[0], up[2], up[3], up[4], up[5], up[4], up[3], up[2]]
    for e, n in enumerate(pattern):
        p.add(t + e * EIGHTH, n, vel + (12 if e == 0 else 0), EIGHTH,
              hold=EIGHTH * 3, staff="lh")  # held a little: the pedal


def build(name):
    p = Piece(f"arrival → {name}", bpm=80)
    add_gallop(p, end_hold=START - LENGTH)
    p.add(START - EIGHTH, ["b#4", "b#5"], 118, EIGHTH)          # the sigh, upside down
    p.add(START, ["c#5", "c#6"], 126, 4)
    for bar, (symbol, roman) in enumerate(PROGRESSIONS[name]):
        t = START + 4 * bar
        p.chord(t, symbol, roman)
        drive(p, t, symbol, 92 + 3 * bar)
        if bar >= 4:
            arpeggio(p, t, symbol, 84 + 4 * (bar - 4))
    end = START + 32
    p.chord(end, "C#m", "i")
    p.add(end, ["c#1", "c#2"], 116, 4)
    p.add(end, ["g#4", "c#5", "e5", "g#5", "c#6"], 112, 4)
    p.add(end, "c#2", 72, 4, staff="cb", art="sus")
    p.add(end, ["c#3", "g#3"], 72, 4, staff="vc", art="sus")
    return p


if __name__ == "__main__":
    for name in PROGRESSIONS:
        build(name).save(f"22-romantic/arrive2-{name}")
