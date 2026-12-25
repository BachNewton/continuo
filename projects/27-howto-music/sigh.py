"""The horn sigh under Tchaikovsky's Romeo and Juliet love theme, alone and then in place. Kyle: "A descending, sighing
motif ... that acts like an emotional exhale against the rising violins ... Prove to me you know this part by sending me a
clip of it."

For study only. Read from the 1880 full score, bars 389-398, the theme's return in D (references/tchaikovsky-romeo/score.pdf,
IMSLP 878034, public domain). The horns fall by step twice a bar, B-A, B-A, and the pair itself sinks: A-G#, G-F#, F#-E,
E-D#, E-D, D-C#. Kyle doesn't like Muse's woodwinds, so a quiet piano has their pulsing triplets.

    yearning-tchaikovsky    the horns by themselves, a breath, then the whole orchestra from the top

    .venv\\Scripts\\python projects\\27-howto-music\\sigh.py
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F

import numpy as np

import full_15a as f
from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import RENDERS, plate_shares
from sketches import OUT

BPM, SECOND, END = 100, 42, 40  # the orchestra enters on beat 42; its last note is held to its beat 40
NAMES = "c c# d d# e f f# g g# a a# b".split()

# pitches as they sound, name:beats, one bar between bars; r rests
TUNE = """g#6:2 a6:3 c#6:1 d6:1 e6:1 | b5:1 a5:1 d6:4 b5:1 c#6:1 | a#5:2 f#6:3 a5:1 b5:1 c6:1 | f#5:1 g5:1 a#5:4 a5:2 |
          e5:1 f5:1 f5:1 f#5:1 b5:4"""
SIGH = """r:1 d4:1 f#4:1 a4:1 | b4:1 a4:1 b4:1 a4:1 | b4:1 a4:1 b4:1 a4:1 | a4:1 g#4:1 a4:1 g#4:1 | g4:1 f#4:1 f#4:1 e4:1 |
          e4:1 d#4:1 e4:1 d#4:1 | e4:1 d4:1 e4:1 d4:1 | d4:1 c#4:1 d4:1 c#4:1 | d4:4 | e4:1 d#4:3"""
THIRD = "f#4:4 e4:4 f#4:4 f4:4 e4:2 c#4:2 a3:4 a#3:4 g3:4 a3:4 b3:4"
FOURTH = "d4:4 c#4:4 d4:4 b3:4 c#4:2 a#3:2 f#3:4 g3:4 e3:4 d3:4 f#3:4"
BASS = "a2:4 g2:4 f#2:4 c#2:4 f#2:4 b1:4 e2:4 a1:12"
PULSE = [(4, "f#6 d6 f#5 d5"), (4, "e6 c#6 e5 c#5"), (4, "f#6 d6 f#5 d5"), (4, "f6 b5 f5 b4"), (2, "e6 c#6 e5 c#5"),
         (2, "c#6 a#5 c#5 a#4"), (4, "a5 f#5 a4 f#4"), (4, "a#5 g5 a#4 g4"), (4, "g5 e5 g4 e4"), (4, "a5 d5 a4 d4"),
         (4, "b5 f#5 b4 f#4")]
LEVELS = dict(violins1=0, violins2=-3, violas=-4, cellos=-4, sigh=-1, horns=-10, low=-8, bass=-7, pulse=-13)


def key(name):
    return NAMES.index(name[:-1]) + 12 * (int(name[-1]) + 1)


def line(text, up=0):
    out, at = [], 0
    for word in text.replace("|", " ").split():
        name, n = word.split(":")
        if name != "r":
            out.append((at, key(name) + up, int(n)))
        at += int(n)
    assert at == END, (at, text[:20])
    return out


def pulse():
    out, at = [], 0
    for beats, chord in PULSE:
        out += [(at + F(i, 3), key(k), F(1, 3)) for i in range(beats * 3) for k in chord.split()]
        at += beats
    assert at == END
    return out


PARTS = dict(violins1=("vn", line(TUNE)), violins2=("vn", line(TUNE, -12)), violas=("va", line(TUNE, -24)),
             cellos=("vc", line(TUNE, -24)), sigh=("hn", line(SIGH)), horns=("hn", line(THIRD) + line(FOURTH)),
             low=("vc", line(BASS, 12)), bass=("cb", line(BASS)), pulse=("piano", pulse()))


if __name__ == "__main__":
    s, p = f.compose()
    model = next(n for n in p.notes if n.staff == "vn")
    size = round(((SECOND + END) * 60 / BPM + 3) * SR)

    def vel(part, at):
        if part == "sigh" and at >= 4:  # each pair leans on its first note and lets go
            return 72 if at % 2 == 0 else 58
        return 64

    def play(part):
        staff, ns = PARTS[part]
        ns = [(a + SECOND, q, n, vel(part, a)) for a, q, n in ns] + [(a, q, n, vel(part, a)) for a, q, n in ns if part == "sigh"]
        notes = [replace(model, onset=F(a), name=NAMES[q % 12] + str(q // 12 - 1), dur=F(n), staff=staff, vel=v, at=None, secs=None)
                 for a, q, n, v in sorted(ns)]
        x = muse.piano(notes, BPM) if staff == "piano" else muse.ride(muse.play(notes, BPM, "4/4", staff), notes, BPM)
        return part, pad_to(x, size)[:size]

    with ThreadPoolExecutor(4) as pool:
        x = dict(pool.map(play, PARTS))
    cut = round((SECOND - .5) * 60 / BPM * SR)
    x = {k: y * 10 ** ((LEVELS[k] - lufs(y[cut:])) / 20) for k, y in x.items()}  # levelled where all of them play
    for k, y in x.items():
        print(f"{k:9} {lufs(y[cut:]):6.1f}")
    wet = plate_shares(x, decay_s=2.6, predelay_ms=30, hp_hz=200)
    y = sum(x.values()) + 0.3 * sum(w[:size] for w in wet.values())
    y *= np.minimum(1, np.arange(size)[::-1] / (2 * SR))[:, None]
    y = match_lufs(y, -20)
    y *= min(1, 10 ** (-1 / 20) / abs(y).max())
    write_wav(RENDERS / OUT / "yearning-tchaikovsky.wav", y, norm=False)
    print(f"{size / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}, "
          f"alone {lufs(y[:cut]):.1f}, together {lufs(y[cut:]):.1f}")
