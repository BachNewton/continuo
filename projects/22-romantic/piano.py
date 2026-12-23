"""Step 1, take 2: piano only, written like the opening of a Romantic piano concerto.

Kyle: C (the crash and chromatic plunge) was closest, but not liked; focus on the
piano alone, think Rachmaninoff concerto. Three openings, all in C# minor:

Kyle, mid-way: drop the Royal Blood progression; open with the dissonance, the
tension. So every variant starts on the dominant (G#) with dissonance piled on it,
and the C# minor tonic is withheld until the last chord.

    bells    slow and huge. A low G# octave tolls on each downbeat (a dominant pedal);
             the chord answers off the beat: V7b9, iv/G#, V7b9b13, D/G# (tritone),
             dim7/G#, V7, with the top voice climbing A4 -> B#5, pp to fff, -> C#m.
    cascade  C's idea rebuilt for piano: a full-keyboard dissonant crash (V7b9 with a
             diminished 7th on top), then double octaves falling chromatically in
             sixteenths, accented every 3 (a cross-rhythm against the beat), onto a
             hammered G#7 and the tonic.
    storm    a rolling left-hand engine in sixteenths on a G# pedal under syncopated
             right-hand chords in 3+3+2: V7b9, D/G#, A/G#, V7; twice, the second
             time an octave higher and louder, then C#m.

Pedalling is modelled by holding each note until the next pedal change.

    .venv\\Scripts\\python projects\\22-romantic\\piano.py
"""
import random
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import plate
from continuo.sampler import Timeline, midi, piano

OUT = Path(__file__).resolve().parents[2] / "renders" / "22-romantic"
random.seed(11)
P = piano()


class Score:
    def __init__(self):
        self.tl = Timeline()

    def chord(self, t, keys, vel, dur, top=8, spread=0.0):
        """Voice the top note above the rest; `spread` rolls the chord upward (s)."""
        keys = sorted(midi(k) for k in keys)
        for i, k in enumerate(keys):
            v = vel + (top if i == len(keys) - 1 else 0) - (4 if 0 < i < len(keys) - 1 else 0)
            tt = t + i * spread + random.uniform(-0.005, 0.005)
            vv = int(np.clip(v + random.randint(-4, 4), 1, 127))
            self.tl.add(max(tt, 0), P.note(k, vv, dur, release=0.6))

    def render(self, verb=0.22):
        dry = self.tl.render(tail=4)
        wet = plate(dry, decay_s=2.6, predelay_ms=30, hp_hz=200)
        out = np.pad(dry, ((0, len(wet) - len(dry)), (0, 0))) + verb * wet[:, :2]
        loud = np.flatnonzero(np.abs(out).max(axis=1) > np.abs(out).max() * 10 ** (-60 / 20))
        return out[:loud[-1] + int(0.3 * 48000)]


def bells():
    s, beat = Score(), 60 / 84
    bar = 4 * beat
    # (bass root, right-hand chord): G# tolls under everything; the top climbs
    plan = [
        ("g#2", ["f#3", "a3", "b#3", "d#4", "a4"]),          # V7b9: A grinds on G#
        ("g#2", ["f#3", "a3", "c#4", "f#4", "c#5"]),         # iv over the dominant
        ("g#2", ["f#3", "b#3", "e4", "a4", "e5"]),           # V7 b9 b13
        ("g#2", ["f#3", "a3", "d4", "f#4", "a4", "f#5"]),    # D major on G#: a tritone apart
        ("g#2", ["a3", "b#3", "d#4", "f#4", "a4", "a5"]),    # diminished 7th on G#
        ("g#2", ["b#3", "d#4", "f#4", "g#4", "b#4", "b#5"]), # V7, plain at last
    ]
    for i, (root, ch) in enumerate(plan):
        t = i * bar * (1 + 0.02 * max(0, i - 3))  # broadens into the dominant
        vel = 38 + i * 15
        r = midi(root)
        s.chord(t, [r - 12, r], vel + 6, bar * 1.05, top=0)             # the toll
        s.chord(t + 1.5 * beat, ch, vel, 2.5 * beat * 1.05, spread=0.012)  # answer, off the beat
        s.chord(t + 3 * beat, ch[1:], vel - 18, beat * 1.1)               # its echo
    t = 6 * bar * 1.06 - 0.5 * beat  # the tonic arrives an eighth early
    s.chord(t, ["c#1", "c#2", "g#2"], 124, 5.0, top=0)
    s.chord(t + 0.03, ["g#3", "c#4", "e4", "g#4", "c#5", "e5", "c#6"], 120, 5.0)
    return s.render()


def cascade():
    s, beat = Score(), 60 / 120
    six = beat / 4
    # the crash is the dominant with a flat 9 and a diminished 7th stacked on it
    s.chord(0, ["g#1", "g#2", "d#3"], 126, 2 * beat, top=0)
    s.chord(0.02, ["f#3", "a3", "b#3", "d#4", "f#4", "a4", "b#4", "d#5", "a5"], 124, 2 * beat)
    line = list(range(midi("c#6"), midi("g#2") - 1, -1))
    t0 = 2 * beat
    for i, k in enumerate(line):
        accent = i % 3 == 0
        vel = 70 + int(30 * i / len(line)) + (22 if accent else 0)
        t = t0 + i * six
        s.chord(t, [k - 12, k], vel, six * (2.5 if accent else 1.2), top=0)
        if accent:  # the left hand punches the beat-crossing accents an octave below
            s.chord(t, [max(k - 24, 21)], vel - 6, six * 2, top=0)
    t = t0 + len(line) * six + six
    dom = ["g#1", "g#2", "g#3", "b#3", "d#4", "f#4", "g#4"]
    for e in (0, 3, 6):  # G#7 hammered in 3+3+2
        s.chord(t + e * beat / 2, dom, 110 + 3 * e, beat * 1.4, spread=0.004)
    t += 7 * beat / 2
    s.chord(t, ["c#1", "c#2", "g#2"], 127, 5.0, top=0)
    s.chord(t + 0.02, ["g#3", "c#4", "e4", "g#4", "c#5", "e5", "g#5"], 124, 5.0)
    return s.render()


def storm():
    s, beat = Score(), 60 / 126
    bar, six = 4 * beat, beat / 4
    # a G# pedal rolls underneath; the right hand piles tension on it
    plan = [("g#2", ["b#3", "d#4", "a4"]),   # V7b9
            ("g#2", ["d4", "f#4", "a4"]),    # D major over G#: tritone
            ("g#2", ["e4", "a4", "c#5"]),    # A major over G#: a major 7th rubs
            ("g#2", ["f#4", "b#4", "d#5"])]  # V7
    for rep in range(2):
        for b, (root, ch) in enumerate(plan):
            t0 = (rep * 4 + b) * bar
            r = midi(root)
            lift = 12 * rep
            base = 58 + rep * 22 + b * 4
            # left hand: root, fifth, octave, fifth in sixteenths; 3+3+2 accents in eighths
            for i in range(16):
                k = (r - 12, r - 5, r, r - 5)[i % 4] if rep == 0 else (r - 12, r - 5, r, r + 7)[i % 4]
                acc = i in (0, 6, 12)
                s.chord(t0 + i * six, [k], base + (20 if acc else 0), six * (3 if acc else 1.5), top=0)
            for e in (0, 3, 6):  # right hand: syncopated chord stabs, with the top doubled
                top = midi(ch[-1]) + lift
                s.chord(t0 + e * beat / 2, [midi(k) + lift for k in ch] + [top + 12 if rep else top],
                        base + 18 + (6 if e == 3 else 0), beat * 0.9, spread=0.006)
    t = 8 * bar - beat / 2
    s.chord(t, ["c#1", "c#2", "g#2"], 127, 5.0, top=0)
    s.chord(t + 0.02, ["g#4", "c#5", "e5", "g#5", "c#6"], 124, 5.0)
    return s.render()


if __name__ == "__main__":
    for name, fn in (("bells", bells), ("cascade", cascade), ("storm", storm)):
        report(write_wav(OUT / f"piano-{name}.wav", fn()))
