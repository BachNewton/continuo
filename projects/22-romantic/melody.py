"""Step 6: a melody over each progression. Piano only, one chord per bar.

Kyle: "let's have the left hand do an interesting rhythmic arpeggio, making sure to
really carry the bass line. And then the right hand does a rhythmic counterpoint
melody that's just the right balance of simple and complex, that it's engaging but
also still melodic."

Left hand, eight eighths a bar, accented 3+3+2:
    1 bass   2 fifth   3 octave | 4 BASS again   5 tenth   6 octave | 7 TOP   8 approach
The bass note is struck on 1 and again on the "and" of 2 (syncopated), so it rings
through the bar; the last eighth is a chromatic step into the next bar's bass, so
the bass line walks instead of jumping.

Right hand: two bar shapes taking turns, so it's simple enough to follow and the
rhythm stays engaging:
    sigh bar   a long note (3 eighths), then the sigh: a half step down, short-long
               (the opening motif, A-G#), landing in the middle of the bar
    run bar    an eighth rest, three eighths running, two quarters
In "mediant" the sigh moves with the chromatic chords: A-G#, Bb-A, G-F#, A-G#.
The melody ends B# rising to C#, as the arrival did.

    .venv\\Scripts\\python projects\\22-romantic\\melody.py
"""
from fractions import Fraction as F

from music21 import pitch

from continuo.sampler import midi
from continuo.score import Piece

from arrive2 import CHORDS, climb_tones
from progressions import PROGRESSIONS

E = F(1, 2)  # an eighth

# one list per bar: (note or None for a rest, length in eighths)
MELODIES = {
    "falling": [
        [("g#4", 3), ("a4", 1), ("g#4", 4)],                                       # C#m
        [(None, 1), ("b4", 1), ("c#5", 1), ("d#5", 1), ("f#5", 2), ("d#5", 2)],    # B
        [("b5", 3), ("a5", 1), ("g#5", 4)],                                        # E
        [(None, 1), ("e5", 1), ("f#5", 1), ("g#5", 1), ("a5", 2), ("e5", 2)],      # A
        [("a5", 3), ("g#5", 1), ("f#5", 4)],                                       # F#m
        [(None, 1), ("d5", 1), ("e5", 1), ("f#5", 1), ("a5", 2), ("f#5", 2)],      # D
        [("b#5", 3), ("a5", 1), ("g#5", 4)],                                       # G#7
        [(None, 1), ("f#5", 1), ("e5", 1), ("d#5", 1), ("b#4", 4)],                # G#7
        [("c#5", 8)],                                                              # C#m
    ],
    "lament": [
        [("g#4", 3), ("a4", 1), ("g#4", 4)],                                       # C#m
        [(None, 1), ("b#4", 1), ("d#5", 1), ("f#5", 1), ("g#5", 2), ("d#5", 2)],   # G#/B#
        [("f#5", 3), ("e5", 1), ("d#5", 4)],                                       # B
        [(None, 1), ("c#5", 1), ("d#5", 1), ("e5", 1), ("f#5", 2), ("c#5", 2)],    # F#/A#
        [("e5", 3), ("d5", 1), ("c#5", 4)],                                        # A
        [(None, 1), ("f#5", 1), ("e5", 1), ("d5", 1), ("a4", 2), ("d5", 2)],       # D
        [("b#5", 3), ("a5", 1), ("g#5", 4)],                                       # G#7
        [(None, 1), ("f#5", 1), ("e5", 1), ("d#5", 1), ("b#4", 4)],                # G#7
        [("c#5", 8)],                                                              # C#m
    ],
    "mediant": [
        [("g#4", 3), ("a4", 1), ("g#4", 4)],                                       # C#m
        [(None, 1), ("a4", 1), ("c#5", 1), ("e5", 1), ("a5", 2), ("e5", 2)],       # A
        [("c6", 3), ("bb5", 1), ("a5", 4)],                                        # F
        [(None, 1), ("c5", 1), ("f5", 1), ("a5", 1), ("c6", 2), ("a5", 2)],        # F
        [("a5", 3), ("g5", 1), ("f#5", 4)],                                        # D
        [(None, 1), ("a5", 1), ("f#5", 1), ("d5", 1), ("a4", 2), ("d5", 2)],       # D
        [("b#5", 3), ("a5", 1), ("g#5", 4)],                                       # G#7
        [(None, 1), ("f#5", 1), ("e5", 1), ("d#5", 1), ("b#4", 4)],                # G#7
        [("c#5", 8)],                                                              # C#m
    ],
}


def approach(bass, next_bass):
    """A half step into the next bass note, from the side it's coming from."""
    m, n = midi(bass), midi(next_bass)
    k = n - 1 if n > m else n + 1
    p = pitch.Pitch(midi=k)
    if p.accidental is not None and p.accidental.name == "flat":
        p = p.getEnharmonic()  # we're in a sharp key: C# not Db
    return p.name.lower().replace("-", "b") + str(p.octave)


def left_hand(p, t, symbol, bass, next_bass, vel):
    _, letters = CHORDS[symbol]
    up = climb_tones(bass, letters, 6)  # bass, then chord tones rising
    lh = [up[0], up[2], up[3], up[0], up[4], up[3], up[5],
          approach(bass, next_bass) if next_bass else up[3]]
    for e, n in enumerate(lh):
        is_bass = e in (0, 3)
        acc = e in (0, 3, 6)
        hold = E * (3 if e == 0 else 4 if e == 3 else F(3, 2))  # the bass rings
        p.add(t + e * E, n, vel + (20 if is_bass else 10 if acc else 0), E,
              hold=hold, staff="lh")


def build(name):
    p = Piece(f"melody · {name}", bpm=80)
    chords = PROGRESSIONS[name]
    for bar, (symbol, roman, bass, _) in enumerate(chords):
        t = F(4 * bar)
        p.chord(t, symbol, roman)
        last = bar == len(chords) - 1
        if last:
            p.add(t, [bass[:-1] + "1", bass], 112, 4, staff="lh")
        else:
            left_hand(p, t, symbol, bass, chords[bar + 1][2], 74 + 2 * bar)
        for n, length in MELODIES[name][bar]:
            if n:
                p.add(t, n, 92 + (8 if length >= 3 else 0) + bar, E * length, staff="rh")
            t += E * length
    end = F(4 * (len(chords) - 1))
    p.add(end, ["e4", "g#4"], 80, 4, staff="rh")
    return p


if __name__ == "__main__":
    for name in MELODIES:
        build(name).save(f"22-romantic/melody-{name}")
