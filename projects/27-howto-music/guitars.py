"""A guitar on its own, to judge its sound: the same music on each guitar.

    open strings    one at a time, left to ring
    fingerpicking   the thumb alternates in the bass, the fingers answer above it
    brushed chords  the thumb strokes across the strings
    a little tune   over a bass note, ending on a chord that rings away

With `tour` first, what each register of a Muse guitar sounds like instead: a scale from the
lowest string to high on the neck, then arpeggios and chords, each going from low to high.

Everything in the first is a shape a hand can hold in standard tuning. One touch of reverb, no other
processing.

    .venv\\Scripts\\python projects\\27-howto-music\\guitars.py [crafter mdm modern muse-electric-lp ...]
    .venv\\Scripts\\python projects\\27-howto-music\\guitars.py tour [muse-nylon ...]
"""
import sys
from fractions import Fraction as F

import numpy as np
import soundfile as sf
from continuo import SR, muse_guitar
from continuo.audio_io import write_wav
from continuo.mix import match_lufs

import sketches

NAMES = {"crafter": "A", "mdm": "B", "modern": "C"}
MUSE = {"muse-steel": muse_guitar.PLUCKED, "muse-electric-lp": "Electric LP - Clean",
        "muse-electric-sc": "Electric SC - Clean", "muse-nylon": "Acoustic Nylon",
        "muse-lead-lp": "Electric LP - Lead", "muse-lead-sc": "Electric SC - Lead"}
SHAPES = {  # low to high: two thumb strings, then three finger strings
    "Cmaj7": ["c3", "e3", "g3", "b3", "e4"],
    "Am7": ["a2", "e3", "g3", "c4", "e4"],
    "Fmaj7": ["f2", "c3", "a3", "c4", "e4"],
    "G6": ["g2", "d3", "g3", "b3", "e4"],
}


SCALE = "e2 f#2 g2 a2 b2 c3 d3 e3 f#3 g3 a3 b3 c4 d4 e4 f#4 g4 a4 b4 c5 d5 e5".split()
ARPEGGIOS = [("Em", "e2 b2 e3 g3 b3 g3 e3 b2"), ("Cmaj7", "c3 g3 b3 e4 g4 e4 b3 g3"),
             ("G", "g3 d4 g4 b4 d5 b4 g4 d4"), ("Cmaj7", "c4 g4 b4 e5 g5 e5 b4 g4")]
CHORDS = [("Em", "e2 b2 e3 g3"), ("G", "g2 d3 g3 b3"), ("Cadd9", "c3 g3 d4 e4"), ("D", "d3 a3 d4 f#4"),
          ("G", "d4 g4 b4"), ("Em", "e4 g4 b4 e5"), ("Cmaj7", "c3 g3 e4 b4")]


def tour(guitar):
    p = sketches.Quiet(MUSE[guitar], bpm=84, key_sharps=1)
    pluck = lambda t, k, n, until: p.play(t, k, 46, n, until=until, staff="gtr", art="crafter")
    for i, k in enumerate(SCALE):
        pluck(F(i, 2), k, F(1, 2) if i < 21 else F(3, 2), F(i + 1, 2) if i < 21 else 12)
    for bar, (name, notes) in enumerate(ARPEGGIOS, 3):
        p.chord(bar * 4, name)
        keys = notes.split()
        for i, k in enumerate(keys):
            again = keys.index(k, i + 1) if k in keys[i + 1:] else 8
            pluck(bar * 4 + F(i, 2), k, F(1, 2), bar * 4 + F(again, 2))  # until its string is plucked again
    for i, (name, notes) in enumerate(CHORDS):
        t = 28 + 2 * i
        p.chord(t, name)
        pluck(t, notes.split(), 2 if i < 6 else 4, t + (2 if i < 6 else 4))
    return on_muse(p, guitar)


def on_muse(p, guitar):
    x = muse_guitar.play(p.notes, p.bpm, sound=MUSE[guitar])
    p.mixed = {"gtr": np.concatenate([np.zeros((int(p.when(0) * SR), 2), np.float32), x])}
    p.played["gtr"] = [MUSE[guitar]]
    return p


def showcase(guitar):
    p = sketches.Quiet(MUSE.get(guitar) or f"Guitar {NAMES[guitar]}: {guitar}", bpm=76, key_sharps=0)
    line = []  # (beat, note, velocity, written length, the beat its chord ends, roll)

    for i, k in enumerate(["e2", "a2", "d3", "g3", "b3", "e4"]):
        line.append((i, k, 46, 1 if i < 5 else 3, 8, 0))

    t = 8
    for name in ("Cmaj7", "Am7", "Fmaj7", "G6"):
        p.chord(t, name)
        low, low2, s3, s2, s1 = SHAPES[name]
        for i, k in enumerate([low, s3, s2, s3, low2, s3, s1, s2]):
            line.append((t + F(i, 2), k, 48 if i in (0, 4) else 42, F(1, 2), t + 4, 0))
        line.append((t, s1, 44, F(1, 2), t + 4, 0))  # the pinch: thumb and finger together
        t += 4

    for name in ("Cmaj7", "Am7", "Fmaj7", "G6"):
        p.chord(t, name)
        for i, k in enumerate(SHAPES[name]):
            line.append((t, k, 42, 2, t + 2, 0.03 * i))
        t += 2

    p.chord(t, "Am7")
    for beat, k in ((0, "c4"), (1, "e4"), (2, "a4"), (3, "g4")):
        line.append((t + beat, k, 48, 1, t + 4, 0))
    line += [(t, "a2", 42, 1, t + 4, 0), (t + 2, "e3", 38, 1, t + 4, 0)]
    p.chord(t + 4, "Fmaj7")
    for beat, k, n in ((0, "e4", 2), (2, "c4", 1), (3, "d4", 1)):
        line.append((t + 4 + beat, k, 47, n, t + 8, 0))
    line += [(t + 4, "f2", 42, 2, t + 8, 0), (t + 6, "a3", 38, 1, t + 8, 0)]
    p.chord(t + 8, "C")
    for i, k in enumerate(["c3", "e3", "g3", "c4", "e4"]):
        line.append((t + 8, k, 42, 4, t + 14, 0.045 * i))

    for beat, k, vel, dur, end, roll in line:
        again = [b for b, k2, *_ in line if k2 == k and b > beat]  # a string plucked again stops
        until = min([end] + again)
        at = p.when(beat) + roll
        p.add(beat, k, vel + p.rng.randint(-2, 2), dur, staff="gtr", art="crafter" if guitar in MUSE else guitar, at=at, secs=p.when(until) - at)
    return on_muse(p, guitar) if guitar in MUSE else p


if __name__ == "__main__":
    touring = "tour" in sys.argv
    for guitar in [a for a in sys.argv[1:] if a != "tour"] or [*([] if touring else NAMES), *MUSE]:
        p = (tour if touring else showcase)(guitar)
        wav, _ = p.save(f"{sketches.OUT}/{'tour' if touring else 'guitar'}-" + (guitar if guitar in MUSE else f"{NAMES[guitar]}-{guitar}"))
        x, _ = sf.read(wav)
        write_wav(wav, match_lufs(x, -20), norm=False)
        sketches.for_a_voice(wav)
