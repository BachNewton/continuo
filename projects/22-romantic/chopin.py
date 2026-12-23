"""Step 1, take 3: loud openings that take their qualities from two Chopin pieces.

Kyle: open loud, not soft; bells was too derivative of Rachmaninoff. New references:
Chopin's Fantaisie-Impromptu and Revolutionary Etude. What we take (not quote):
a loud dissonant chord held at the start, then torrents of running notes; a left hand
that sweeps the keyboard; four against three between the hands.

All in C# minor, sitting on the dominant (G#) until the tonic at the end.

    torrent        fff V7b9 chord held, then left-hand sixteenths pour down a
                   diminished arpeggio and climb back chromatically, accented every 3
                   (a cross-rhythm against the beat), while the right hand hammers a
                   falling chromatic line in octaves.
    four-on-three  fff G# octaves with a diminished cluster, then right-hand sixteenths
                   winding chromatically upward (each group of four circles a note:
                   the note, a half step below, a half step above, the note) over
                   left-hand triplet arpeggios on G#. The hands never line up.
    tear           fff chord, then both hands race apart chromatically in contrary
                   motion, land on a wide diminished 7th, and hammer 3+3+2 over G#.

    .venv\\Scripts\\python projects\\22-romantic\\chopin.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.sampler import midi

from piano import OUT, Score

V7B9_LH = ["g#1", "g#2", "d#3"]
V7B9_RH = ["f#3", "a3", "b#3", "d#4", "f#4", "a4", "a5"]
TONIC_LH = ["c#1", "c#2", "g#2"]
TONIC_RH = ["g#3", "c#4", "e4", "g#4", "c#5", "e5", "c#6"]


def finish(s, t):
    s.chord(t, TONIC_LH, 127, 4.5, top=0)
    s.chord(t + 0.015, TONIC_RH, 124, 4.5)
    return s.render()


def torrent():
    s, beat = Score(), 60 / 144
    six = beat / 4
    s.chord(0, V7B9_LH, 127, 2 * beat, top=0)
    s.chord(0.015, V7B9_RH, 125, 2 * beat)
    # left hand: down the diminished 7th (F# D# B# A) from F#4 to G#1, then up chromatically
    dim = sorted({k for k in range(midi("g#1"), midi("f#4") + 1) if k % 12 in (6, 3, 0, 9)}
                 | {midi("g#1")}, reverse=True)
    up = list(range(midi("g#1") + 1, midi("g#3") + 1))
    run = dim + up
    t0 = 2 * beat
    for i, k in enumerate(run):
        acc = i % 3 == 0
        s.chord(t0 + i * six, [k], 92 + (24 if acc else 0) + i // 3, six * (2 if acc else 1.3), top=0)
    # right hand: octaves falling chromatically A5 -> D#5 on the off-beat accents (3+3+2)
    melody = [midi("a5") - i for i in range(len(run) // 3 + 1)]
    for j, k in enumerate(melody):
        t = t0 + 3 * j * six + six
        if t > t0 + len(run) * six:
            break
        s.chord(t, [k - 12, k], 108 + j, six * 2.5)
    t = t0 + len(run) * six
    for e in (0, 3, 6):
        s.chord(t + e * beat / 2, ["g#1", "g#2"] + ["b#3", "d#4", "f#4", "g#4", "b#4"], 116 + e, beat * 1.3)
    return finish(s, t + 7 * beat / 2)


def four_on_three():
    s, beat = Score(), 60 / 104
    s.chord(0, ["g#1", "g#2"], 127, 1.5 * beat, top=0)
    s.chord(0.015, ["f#4", "a4", "b#4", "d#5", "g#5"], 122, 1.5 * beat)
    t0 = 2 * beat
    bars = 3
    # left hand: triplet eighths, G# - D# - F# - A - F# - D#: the V7b9 spread over the pedal
    lh = ["g#1", "d#2", "f#2", "a2", "f#2", "d#2"]
    for i in range(bars * 4 * 3):
        k = midi(lh[i % 6]) + (12 if i // 12 == 2 and i % 6 else 0)
        s.chord(t0 + i * beat / 3, [k], 78 + i + (12 if i % 3 == 0 else 0), beat / 3 * 2.2, top=0)
    # right hand: sixteenths, each group circles a note, the centre rising through the
    # diminished 7th and filling in chromatically
    centres = [midi(n) for n in ("d#4", "f#4", "a4", "b#4", "d#5", "e5", "f#5", "g5",
                                 "g#5", "a5", "b5", "b#5")]
    for g, c in enumerate(centres):
        for j, k in enumerate((c, c - 1, c + 1, c)):
            t = t0 + (g * 4 + j) * beat / 4
            s.chord(t, [k], 72 + g * 4 + (14 if j == 0 else 0), beat / 4 * 1.4, top=0)
    t = t0 + bars * 4 * beat
    s.chord(t, ["g#1", "g#2"] + ["b#3", "d#4", "f#4", "b#4", "d#5"], 120, beat * 0.9)
    return finish(s, t + 1.5 * beat)


def tear():
    s, beat = Score(), 60 / 132
    six = beat / 4
    s.chord(0, V7B9_LH, 127, 1.5 * beat, top=0)
    s.chord(0.015, V7B9_RH, 125, 1.5 * beat)
    t0 = 1.5 * beat
    n = 24
    for i in range(n):  # contrary motion: right hand up from G#4, left hand down from G#3
        vel = 84 + i * 2
        s.chord(t0 + i * six, [midi("g#4") + i, midi("g#3") - i], vel, six * 1.4, top=0)
    t = t0 + n * six
    s.chord(t, ["a0", "a1", "b#2", "d#3"], 127, beat * 1.5, top=0)  # wide diminished 7th
    s.chord(t + 0.015, ["f#4", "a4", "b#4", "d#5", "f#5", "a5", "a6"], 125, beat * 1.5)
    t += 2 * beat
    for rep in range(2):
        for e in (0, 3, 6):
            vel = 110 + rep * 6 + e
            s.chord(t + e * beat / 2, ["g#1", "g#2"], vel, beat * 0.9, top=0)
            s.chord(t + e * beat / 2, ["a3", "b#3", "d#4", "f#4", "a4"]
                    if e < 6 else ["b#3", "d#4", "f#4", "g#4", "b#4"], vel - 4, beat * 0.8)
        t += 4 * beat
    return finish(s, t - beat / 2)


if __name__ == "__main__":
    for name, fn in (("torrent", torrent), ("four-on-three", four_on_three), ("tear", tear)):
        report(write_wav(OUT / f"chopin-{name}.wav", fn()))
