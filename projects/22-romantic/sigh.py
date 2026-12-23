"""Step 2: grow the sigh. Kyle liked `simple-sigh`: bare octaves, A falling to G#
(the minor key's flat 6 sighing onto 5), short-long, twice, then a low C#.

Each option changes one thing:

    falling  three half-step sighs falling home: A-G#, E-D#, D-C#
             (flat 6 to 5, 3 to 2, flat 2 to 1). The last one lands on the tonic.
    mirror   the sigh asks twice, then the answer turns it upside down: B# rises to C#
             (the leading tone up a half step), same short-long rhythm.
    offbeat  a low C# octave keeps the beat underneath, so you hear the long G#
             land on the "and", against it (syncopation). Three sighs.
    climb    the same sigh three times, an octave higher and louder each time, then
             the low C# crashes underneath.

    .venv\\Scripts\\python projects\\22-romantic\\sigh.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.sampler import midi

from piano import OUT, Score

BEAT = 60 / 80


def sigh(s, t, hi, lo, vel, octave=3):
    """One sigh in bare octaves: `hi` short, `lo` long. Note names without octave."""
    a, b = midi(f"{hi}{octave}"), midi(f"{lo}{octave}")
    if b > a:  # keep the fall a fall
        b -= 12
    s.chord(t, [a, a + 12], vel, 0.5 * BEAT, top=0)
    s.chord(t + 0.5 * BEAT, [b, b + 12], vel - 10, 1.5 * BEAT, top=0)
    return t + 2 * BEAT


def falling():
    s, t = Score(), 0
    t = sigh(s, t, "a", "g#", 124)
    t = sigh(s, t, "e", "d#", 118, octave=4)
    t = sigh(s, t, "d", "c#", 120, octave=4)
    s.chord(t - 1.5 * BEAT, ["c#1", "c#2"], 118, 4.0, top=0)  # under the last long note
    return s.render()


def mirror():
    s, t = Score(), 0
    t = sigh(s, t, "a", "g#", 124)
    t = sigh(s, t, "a", "g#", 116)
    s.chord(t, ["b#3", "b#4"], 118, 0.5 * BEAT, top=0)
    s.chord(t + 0.5 * BEAT, ["c#4", "c#5"], 120, 3.0, top=0)
    s.chord(t + 0.5 * BEAT, ["c#1", "c#2"], 118, 3.0, top=0)
    return s.render()


def offbeat():
    s = Score()
    for beat in range(6):
        s.chord(beat * BEAT, ["c#1", "c#2"], 112 if beat % 2 == 0 else 96, 0.8 * BEAT, top=0)
    t = 0
    for vel in (124, 118, 112):  # the G# arrives on the "and", against the bass
        t = sigh(s, t, "a", "g#", vel)
    s.chord(6 * BEAT, ["c#1", "c#2"], 122, 3.0, top=0)
    return s.render()


def climb():
    s, t = Score(), 0
    for octave, vel in ((2, 108), (3, 116), (4, 124)):
        t = sigh(s, t, "a", "g#", vel, octave=octave)
    s.chord(t, ["c#1", "c#2"], 127, 4.0, top=0)
    return s.render()


if __name__ == "__main__":
    for name, fn in (("falling", falling), ("mirror", mirror), ("offbeat", offbeat), ("climb", climb)):
        report(write_wav(OUT / f"sigh-{name}.wav", fn()))
