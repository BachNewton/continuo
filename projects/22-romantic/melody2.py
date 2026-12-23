"""Step 6, take 2: a melody that tells a story; a left hand that answers it.

Kyle on melody.py: "These melodies suck, they don't go anywhere. They are confused
and only work in the measure they're in. We've focused too much on trying to stick
them to the sigh motif. Let's tell a story with the melody." And: the arpeggio "just
repeats basically the same pattern, transposed for the chord... let's have it
actually move up and down as a counterpoint to the melody, but anchoring with the
bass, so we have a strong position in the chord."

The melody is written as one eight-bar line, not bar by bar. Its story:
    bars 1-2  the question: rise through the chord to a long note, then step down
    bars 3-4  the same idea again, a step or a third higher: it's going somewhere
    bar 5     it doesn't settle; it keeps climbing (a long note off the beat)
    bar 6     the peak, D6, over the Neapolitan D major: the darkest chord, the
              highest note
    bars 7-8  the fall, with the tension of V7 under it, onto the leading tone B#
    bar 9     home: C#
Notes cross the barlines (tied), so the line doesn't restart every bar.

The left hand:
    beat 1    the bass, a low octave in root position, held all bar: the anchor
    then      seven eighths of chord tones whose shape answers the melody in that
              bar: when the melody climbs, the left hand falls, and vice versa
              (contrary motion); when the melody holds, it arches. It stays a
              fourth below the melody so the hands never tangle. When a chord
              lasts two bars, the second bar turns the other way.

Two progressions, the same story in both: falling and mediant (they share the
opening and the climax, and differ on the way there).

    .venv\\Scripts\\python projects\\22-romantic\\melody2.py
"""
from fractions import Fraction as F

from continuo.sampler import midi
from continuo.score import Piece

from arrive2 import CHORDS, climb_tones
from progressions import PROGRESSIONS

E = F(1, 2)

# one line across all the bars: (note or None, length in eighths); 8 eighths a bar
MELODIES = {
    # Long notes and strong beats are chord tones; anything else is a short passing
    # note on a weak eighth (checked with continuo.harmony).
    "falling": [
        # 1 C#m: the question
        (None, 1), ("g#4", 1), ("c#5", 2), ("e5", 4),
        # 2 B: step down, and lean onward (C# passes between D# and B)
        ("d#5", 3), ("c#5", 1), ("b4", 2), ("c#5", 1), ("d#5", 1),
        # 3 E: the question again, a third higher
        ("e5", 1), ("b4", 1), ("e5", 2), ("g#5", 4),
        # 4 A: it reaches higher, then breathes down through the chord
        ("a5", 3), ("e5", 1), ("c#5", 2), ("e5", 2),
        # 5 F#m: climbing, the long C# lands off the beat
        ("f#5", 2), ("a5", 1), ("c#6", 5),
        # 6 D: the peak, D6, on the downbeat of the darkest chord
        ("d6", 4), ("a5", 2), ("f#5", 2),
        # 7 G#7: falling through the dominant
        ("g#5", 3), ("f#5", 1), ("d#5", 2), ("b#4", 1), ("d#5", 1),
        # 8 G#7: onto the leading tone
        ("f#5", 3), ("d#5", 1), ("b#4", 4),
        # 9 C#m: home
        ("c#5", 8),
    ],
    "mediant": [
        # 1 C#m: the question
        (None, 1), ("g#4", 1), ("c#5", 2), ("e5", 6),
        # 2 A: E held across into the new chord, then up to its root
        ("c#5", 1), ("e5", 1), ("a5", 8),              # tied over into bar 3
        # 3 F: A held (the note A and F share), then C natural: the lurch
        ("c6", 2), ("a5", 1), ("g5", 1),
        # 4 F: rising (G passes)
        ("f5", 3), ("g5", 1), ("a5", 2), ("c6", 2),
        # 5 D: on and up; the peak arrives early, already over D (B passes)
        ("a5", 3), ("f#5", 1), ("a5", 2), ("b5", 1), ("d6", 6),
        # 6 D: the peak, held, then down through the chord
        ("a5", 2), ("f#5", 1),
        # 7 G#7: falling through the dominant
        ("g#5", 3), ("f#5", 1), ("d#5", 2), ("b#4", 1), ("d#5", 1),
        # 8 G#7: onto the leading tone
        ("f#5", 3), ("d#5", 1), ("b#4", 4),
        # 9 C#m: home
        ("c#5", 8),
    ],
}


def timeline(melody):
    """[(onset beat, note, length beats)] for the notes, rests dropped."""
    out, t = [], F(0)
    for n, eighths in melody:
        if n:
            out.append((t, n, E * eighths))
        t += E * eighths
    return out


def melody_in_bar(notes, bar):
    """The melody pitches sounding during a bar, in order (held notes count)."""
    a, b = F(4 * bar), F(4 * bar + 4)
    return [midi(n) for t, n, d in notes if t < b and t + d > a]


def shape_for(pitches):
    """Contrary motion: the left hand's shape answering the melody's in this bar."""
    if len(pitches) < 2 or abs(pitches[-1] - pitches[0]) <= 2:
        return "arch"
    return "down" if pitches[-1] > pitches[0] else "up"


def left_hand(p, t, symbol, bass, mel, vel, avoid=None):
    _, letters = CHORDS[symbol]
    low = midi(bass) + 13  # above the bass octave, so the line never repeats it
    ceiling = min(min(mel) - 5, midi("e4")) if mel else midi("e4")
    tones = [n for n in climb_tones(bass, letters, 14)[1:] if low <= midi(n) <= ceiling]
    if len(tones) < 4:  # a low melody: give the hand at least a little room
        tones = climb_tones(bass, letters, 6)[2:6]
    shape = shape_for(mel)
    if shape == avoid:  # same chord as last bar: don't repeat its pattern, turn around
        shape = {"up": "down", "down": "up", "arch": "down"}[shape]
    if shape == "up":
        line = tones[:7] if len(tones) >= 7 else (tones + tones[-2::-1])[:7]
    elif shape == "down":
        down = tones[::-1]
        line = down[:7] if len(down) >= 7 else (down + down[-2::-1])[:7]
    else:  # arch: up and back
        peak = tones[:5]
        line = (peak + peak[-2::-1])[:7]
    p.add(t, [bass, bass[:-1] + str(int(bass[-1]) + 1)], vel + 18, E, hold=4, staff="lh")
    for e, n in enumerate(line, start=1):
        acc = e in (3, 6)
        hold = min(E * F(3, 2), 4 - e * E)  # the pedal changes with the chord
        p.add(t + e * E, n, vel + (8 if acc else 0), E, hold=hold, staff="lh")
    return shape


def build(name):
    p = Piece(f"melody2 · {name}", bpm=76)
    chords = PROGRESSIONS[name]
    notes = timeline(MELODIES[name])
    for t, n, d in notes:
        p.add(t, n, 96 + int(min(max(midi(n) - 68, 0), 16)), d, staff="rh")  # higher = louder
    prev = (None, None)
    for bar, (symbol, roman, bass, _) in enumerate(chords):
        t = F(4 * bar)
        p.chord(t, symbol, roman)
        if bar == len(chords) - 1:
            p.add(t, [bass[:-1] + "1", bass], 110, 4, staff="lh")
            p.add(t, ["e4", "g#4"], 80, 4, staff="rh")
        else:
            avoid = prev[1] if prev[0] == symbol else None
            shape = left_hand(p, t, symbol, bass, melody_in_bar(notes, bar), 70 + 2 * bar, avoid)
            prev = (symbol, shape)
    return p


if __name__ == "__main__":
    for name in MELODIES:
        build(name).save(f"22-romantic/melody2-{name}")
