"""Step 3, take 2: a fall that is a line, not a spelled-out chord.

Kyle on fall-gallop: "the closest to what I want but I don't just want to spell out a
dom7 chord." Kept: the climb, the stumbling gallop (runs of uneven length, each ending
on a long note), long notes that land on dissonance, the low G# at the end. Changed:
what the fall is made of.

    scale     runs down the C# harmonic minor scale, so you hear its augmented 2nd
              (C# B# A: a wide, exotic step). Each long note is a dissonance against
              the G# bass: A (b9), C# (a 4th, wanting to fall to B#), F# (7th),
              A again, then E (b13), which rings at the end.
    sighs     the sigh motif itself, sped up: each long note is reached by a half step
              from above, like A-G#, and the sighs fall through an A major chord
              (C# A E: bVI, the chord that wants to sink onto the dominant). Long notes
              alternate two lengths, so it limps.
    shifting  each run is a different chord, slipping down chromatically underneath:
              G#7b9, then D major (a tritone from G#), then a diminished 7th on B,
              then G#7b9 again. Ends with A ringing over the low G#.

    .venv\\Scripts\\python projects\\22-romantic\\fall2.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.sampler import midi

from fall import climb
from piano import OUT
from sigh import BEAT

SIX = BEAT / 5  # five to the beat, as in gallop


def play(groups, end_top, long_len=(2, 2)):
    """groups: (shorts, long) note names. Shorts are fast; each long lasts
    long_len[i % 2] shorts. Ends on a low G# octave with `end_top` ringing above."""
    s, t = climb()
    t += 0.5 * BEAT
    for g, (shorts, long_n) in enumerate(groups):
        for n in shorts:
            s.chord(t, [midi(n)], 104 + 3 * g, SIX * 1.3, top=0)
            t += SIX
        n_long = long_len[g % 2]
        s.chord(t, [midi(long_n)], 122, SIX * (n_long + 0.6), top=0)
        t += n_long * SIX
    s.chord(t, ["g#1", "g#2"], 118, 3.5, top=0)
    s.chord(t + 0.01, [end_top], 112, 3.5, top=0)
    return s.render()


def scale():
    return play([
        (["c#6", "b#5"], "a5"),
        (["g#5", "f#5", "e5", "d#5"], "c#5"),
        (["b#4", "a4", "g#4"], "f#4"),
        (["e4", "d#4", "c#4", "b#3"], "a3"),
        (["g#3", "f#3"], "e3"),
    ], "e3", long_len=(2, 3))


def sighs():
    return play([
        (["d6"], "c#6"),
        (["a#5"], "a5"),
        (["f5"], "e5"),
        (["d5"], "c#5"),
        (["a#4"], "a4"),
        (["f4"], "e4"),
        (["d4"], "c#4"),
        (["a#3"], "a3"),
    ], "a3", long_len=(2, 3))


def shifting():
    return play([
        (["a5", "f#5", "d#5"], "b#4"),   # G#7b9
        (["a4", "f#4"], "d4"),           # D major
        (["b3", "g#3", "f3"], "d3"),     # diminished 7th on B
        (["b#2", "a2"], "f#2"),          # G#7b9 again
    ], "a3", long_len=(3, 2))


if __name__ == "__main__":
    for name, fn in (("scale", scale), ("sighs", sighs), ("shifting", shifting)):
        report(write_wav(OUT / f"fall2-{name}.wav", fn()))
