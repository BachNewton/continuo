"""Check a score's harmony: where does the melody fight the chord?

For every melody note, against the chord label in force and every left-hand note
sounding at the same moment, report:
    - a melody note that isn't in the chord, with how long it lasts and whether it
      falls on a strong beat (beats 1 and 3): a long or strong non-chord tone is
      what sounds like botched harmony; a short one on a weak eighth is a passing
      note and fine
    - a minor 2nd / minor 9th (1 or 13 semitones, or any octave of 1) or a major
      7th against a sounding left-hand note

Use: check(piece, CHORDS) and print the result before every render of new writing.
"""
from fractions import Fraction as F

from .sampler import midi

NAMES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def pc(name):
    return midi(name) % 12


def chord_pcs(symbol, chords):
    """Pitch classes of a chord symbol, from a {symbol: (bass, letters)} table."""
    return {pc(f"{L}4") for L in chords[symbol][1]}


def check(piece, chords, melody_staff="rh"):
    """Return [(beat, note, problem)] for one Piece. `chords` maps symbols to
    (bass letter, chord-tone letters), as in arrive2.CHORDS."""
    labels = sorted(piece.labels)
    out = []
    lh = [n for n in piece.notes if n.staff == "lh"]
    for n in sorted((n for n in piece.notes if n.staff == melody_staff), key=lambda n: n.onset):
        symbol = [s for t, s, _ in labels if t <= n.onset][-1]
        if symbol not in chords:
            continue
        tones = chord_pcs(symbol, chords)
        strong = n.onset % 2 == 0
        if pc(n.name) not in tones:
            weight = "LONG" if n.dur >= F(1) else "strong" if strong else "short"
            out.append((n.onset, n.name, f"not in {symbol} ({weight}, {float(n.dur)} beats)"))
        for m in lh:
            if m.onset < n.onset + n.dur and n.onset < m.onset + m.hold:
                iv = (midi(n.name) - midi(m.name)) % 12
                if iv in (1, 11) and midi(n.name) > midi(m.name):
                    kind = "minor 9th/2nd" if iv == 1 else "major 7th"
                    out.append((n.onset, n.name, f"{kind} against {m.name} in the left hand"))
    return out
