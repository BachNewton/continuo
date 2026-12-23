"""Step 3: the climb, then a rapid descending arpeggio that can't resolve yet.

Kyle on sigh-climb: "instead of resolving to the low chord let's do a rapid descending
arpeggio. Something with an interesting rhythm. Something that keeps trying to resolve
tension and dissonance but just can't yet."

The climb is unchanged (A-G# in octaves, three octaves up, louder each time). Then:

    diminished  a diminished 7th (B# D# F# A) pours down in fast triplets, accented
                every 4th note, so the accents drift across the beat. A diminished
                chord has no root to settle on; it stops on a low G# (the dominant),
                still waiting.
    bursts      the dominant 7th (G# B# D# F#) falls in three bursts, each starting
                higher and falling further, each stopping on B#, the note that wants
                to rise to C#. The third burst overshoots past it onto A: a deceptive
                landing (V to bVI) instead of home.
    gallop      a dominant 7th with a flat 9 falls in a stumbling gallop (runs of 4, 2,
                4 short notes, each ending on a long one); every long note lands on a
                dissonance (A or F#), never on G# or B#.

    .venv\\Scripts\\python projects\\22-romantic\\fall.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.sampler import midi

from piano import OUT, Score
from sigh import BEAT, sigh


def climb():
    s, t = Score(), 0
    for octave, vel in ((2, 108), (3, 116), (4, 124)):
        t = sigh(s, t, "a", "g#", vel, octave=octave)
    return s, t - 0.5 * BEAT  # the fall starts as the last G# lands... half a beat in


def chord_tones(pcs, hi, lo):
    """Every note of the pitch classes `pcs` from `hi` down to `lo`, inclusive."""
    return [k for k in range(midi(hi), midi(lo) - 1, -1) if k % 12 in pcs]


def diminished():
    s, t = climb()
    t += 0.5 * BEAT
    step = BEAT / 6  # sixteenth-note triplets
    notes = chord_tones({0, 3, 6, 9}, "a5", "b#1")
    for i, k in enumerate(notes):
        acc = i % 4 == 0
        s.chord(t + i * step, [k], 112 + (14 if acc else 0) - i // 2, step * (3 if acc else 1.6), top=0)
    t += len(notes) * step
    s.chord(t, ["g#1", "g#2"], 116, 3.5, top=0)
    return s.render()


def bursts():
    s, t = climb()
    t += 0.5 * BEAT
    step = BEAT / 8  # thirty-second notes
    v7 = {8, 0, 3, 6}
    for hi, lo, vel in (("g#5", "b#4", 112), ("d#6", "b#3", 118), ("f#6", "b#1", 124)):
        notes = chord_tones(v7, hi, lo)
        last = len(notes) - 1
        for i, k in enumerate(notes):
            acc = i in (0, 3, 6, 8, 11, 14)  # 3+3+2 inside each burst
            s.chord(t + i * step, [k], vel + (10 if acc else 0), step * 1.8 if i < last else 1.2, top=0)
        t += last * step + 3 * step  # the held B#, then the next burst
    s.chord(t, ["a0", "a1"], 127, 3.5, top=0)  # deceptive: A, not C#
    s.chord(t + 0.01, ["c#3", "e3"], 112, 3.5, top=0)
    return s.render()


def gallop():
    s, t = climb()
    t += 0.5 * BEAT
    six = BEAT / 5  # fast, but not metronomic: five to the beat
    pcs = {8, 0, 3, 6, 9}
    # the long notes, all dissonances; the chord tones between them are the shorts,
    # so the groups come out uneven (4, 2, 4 shorts): a gallop that stumbles
    longs = [midi(n) for n in ("a5", "f#4", "a3", "f#2")]
    prev = midi("b5")
    for g, long_k in enumerate(longs):
        shorts = [k for k in range(prev - 1, long_k, -1) if k % 12 in pcs]
        for k in shorts:
            s.chord(t, [k], 104 + 4 * g, six * 1.3, top=0)
            t += six
        s.chord(t, [long_k], 122, six * 2.6, top=0)
        t += 2 * six
        prev = long_k
    s.chord(t, ["g#1", "g#2"], 118, 3.5, top=0)  # the final A rings over a low G#
    s.chord(t + 0.01, ["a3", "a4"], 116, 3.5, top=0)
    return s.render()


if __name__ == "__main__":
    for name, fn in (("diminished", diminished), ("bursts", bursts), ("gallop", gallop)):
        report(write_wav(OUT / f"fall-{name}.wav", fn()))
