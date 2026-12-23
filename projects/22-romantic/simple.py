"""Step 1, take 4: one tiny idea each. Loud from the first note, a handful of notes.

Kyle: "If we can fall in love with something simple then we've made something
truly great."

    two-chords  G#7b9 struck fff and held, then C# minor. The whole idea is the pull
                of the dominant (and the A grinding a half step above G#) into the tonic.
    sigh        bare octaves: A falls to G# (b6 to 5, the minor key's sigh), short-long,
                twice, then the low C# answers.
    pulse       G# octaves in 3+3+2, twice; on the last hit the A lands on top of them.

    .venv\\Scripts\\python projects\\22-romantic\\simple.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav

from piano import OUT, Score

BPM = 80
BEAT = 60 / BPM


def two_chords():
    s = Score()
    s.chord(0, ["g#1", "g#2"], 127, 3 * BEAT, top=0)
    s.chord(0.015, ["f#3", "b#3", "d#4", "a4"], 122, 3 * BEAT)
    s.chord(3.5 * BEAT, ["c#1", "c#2"], 124, 4.5, top=0)
    s.chord(3.5 * BEAT + 0.015, ["g#3", "c#4", "e4", "g#4"], 118, 4.5)
    return s.render()


def sigh():
    s = Score()
    t = 0
    for vel in (124, 116):
        s.chord(t, ["a3", "a4"], vel, 0.5 * BEAT, top=0)            # short
        s.chord(t + 0.5 * BEAT, ["g#3", "g#4"], vel - 10, 1.5 * BEAT, top=0)  # long
        t += 2 * BEAT
    s.chord(t, ["c#1", "c#2"], 122, 4.0, top=0)
    return s.render()


def pulse():
    s = Score()
    e = BEAT / 2 * 80 / 112  # eighths at 112 bpm: this one needs to move
    t = 0
    for rep in range(2):
        for i in (0, 3, 6):
            s.chord(t + i * e, ["g#1", "g#2"], 120 + 3 * rep, 2 * e, top=0)
        t += 8 * e
    s.chord(t, ["g#1", "g#2"], 127, 3.0, top=0)
    s.chord(t + 0.01, ["a3", "a4"], 124, 3.0, top=0)
    return s.render()


if __name__ == "__main__":
    for name, fn in (("two-chords", two_chords), ("sigh", sigh), ("pulse", pulse)):
        report(write_wav(OUT / f"simple-{name}.wav", fn()))
