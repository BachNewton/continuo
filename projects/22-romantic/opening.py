"""Step 1 of the Romantic piece: the opening gesture only, in three variants.

All three are in C# minor at 132 bpm and share one harmonic idea, a descent to the
dominant (the "Andalusian" line):

    i (C#m) - bVII (B) - bVI (A) - V7 (G#7) -> i

That gives the flat-7 chord in the middle of a minor key and the dominant seventh
resolving to the minor tonic. The final tonic lands on the "and" of beat 4, an
eighth early (an anticipation), so the resolution is syncopated.

    A  hammer  piano alone: low octaves in 3+3+2 accents, off-beat chord stabs
    B  engine  cellos and basses: spiccato eighths in 3+3+2, timpani on the accents,
               piano chords on top
    C  plunge  a tonic crash, then piano, cellos and basses in chromatic octaves
               falling to the dominant

    .venv\\Scripts\\python projects\\22-romantic\\opening.py
"""
import random
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import plate
from continuo.sampler import Timeline, midi, piano, vsco

OUT = Path(__file__).resolve().parents[2] / "renders" / "22-romantic"
BPM = 132
E = 60 / BPM / 2  # one eighth note, in seconds
random.seed(7)

# 3+3+2: accents on eighths 0, 3 and 6 of each bar
ACCENTS = (0, 3, 6)


def at(bar, eighth):
    return (bar * 8 + eighth) * E


def human(t, vel):
    """No two notes alike: a few ms of timing and a few steps of velocity."""
    return t + random.uniform(-0.006, 0.006), int(np.clip(vel + random.randint(-5, 5), 1, 127))


class Band:
    """One Timeline per player, mixed at the end at set levels."""

    def __init__(self, **players):
        self.inst = players
        self.tracks = {k: Timeline() for k in players}

    def play(self, who, t, keys, vel, dur, inst=None):
        inst = inst or self.inst[who]
        for k in keys if isinstance(keys, (list, tuple)) else [keys]:
            tt, vv = human(t, vel)
            self.tracks[who].add(max(tt, 0), inst.note(midi(k), vv, dur))

    def mix(self, levels, verb=0.18):
        stems = [self.tracks[k].render(tail=3) * levels.get(k, 1.0) for k in self.tracks]
        n = max(len(s) for s in stems)
        dry = sum(np.pad(s, ((0, n - len(s)), (0, 0))) for s in stems)
        wet = plate(dry, decay_s=2.4, predelay_ms=25, hp_hz=250)
        out = np.pad(dry, ((0, len(wet) - n), (0, 0))) + verb * wet[:, :2]
        loud = np.flatnonzero(np.abs(out).max(axis=1) > np.abs(out).max() * 10 ** (-60 / 20))
        return out[:loud[-1] + int(0.3 * 48000)]


TONIC = ["g#3", "c#4", "e4", "g#4", "c#5"]
DOM7 = ["g#3", "b#3", "d#4", "f#4", "g#4"]
# bass roots for bars 0-3: C#2, B1, A1, G#1
ROOTS = [37, 35, 33, 32]
CHORDS = [["g#3", "c#4", "e4"], ["f#3", "b3", "d#4"], ["e3", "a3", "c#4"], ["f#3", "b#3", "d#4"]]


def octave(root):
    """The piano's bass octave under a root; the piano stops at A0, so G#1 doubles up."""
    return [root - 12, root] if root - 12 >= 21 else [root, root + 12]


def ending(band, who, bar, low):
    """V7 hammered, then i anticipated on the 'and' of 4 and left to ring."""
    t = at(bar, 7)
    band.play(who, t, [low, low + 12] + TONIC, 124, 3.5)


def hammer():
    band = Band(pno=piano())
    for bar, (root, chord) in enumerate(zip(ROOTS, CHORDS)):
        for e in range(8):
            accent = e in ACCENTS
            vel = (112 if accent else 68) + bar * 4
            band.play("pno", at(bar, e), octave(root), vel, E * (1.8 if accent else 0.9))
            if e in (3, 6):  # chord stabs on the off-beat accents
                band.play("pno", at(bar, e), chord, 96 + bar * 5, E * 1.6)
    ending(band, "pno", 3, 25)
    return band.mix({"pno": 1.0})


def engine():
    band = Band(vc=vsco("CelloEnsSpic"), cb=vsco("ContrabassSpic"), timp=vsco("Timpani"),
                pno=piano(), vcsus=vsco("CelloEnsSusVib"), cbsus=vsco("ContrabassSusVB"))
    # basses on the root, cellos an octave up, timpani on the accents (C2-C4 only)
    for bar, root in enumerate(ROOTS):
        for e in range(8):
            accent = e in ACCENTS
            vel = (110 if accent else 72) + bar * 5
            band.play("vc", at(bar, e), root + 12, vel, E * 0.9)
            band.play("cb", at(bar, e), root, vel, E * 0.9)
            if accent:
                band.play("timp", at(bar, e), root if root >= 36 else root + 12, vel - 10, 1.0)
        band.play("pno", at(bar, 3), CHORDS[bar], 100 + bar * 6, E * 1.6)
        band.play("pno", at(bar, 6), CHORDS[bar], 100 + bar * 6, E * 1.6)
    band.play("timp", at(3, 0), 44, 115, 1.5)  # G#2 on the dominant
    t = at(3, 7)
    band.play("pno", t, [25, 37] + TONIC, 124, 3.5)
    band.play("vcsus", t, [37, 49, 56], 118, 3.5)
    band.play("cbsus", t, [25, 37], 118, 3.5)
    band.play("timp", t, 37, 124, 3.0)
    return band.mix({"pno": 0.9, "vc": 1.3, "cb": 1.3, "timp": 0.9, "vcsus": 1.1, "cbsus": 1.1})


def plunge():
    band = Band(pno=piano(), vc=vsco("CelloEnsSpic"), cb=vsco("ContrabassSpic"),
                timp=vsco("Timpani"), vctrem=vsco("CelloEnsTrem"), cbsus=vsco("ContrabassSusVB"),
                vcsus=vsco("CelloEnsSusVib"))
    # bar 0: the wake-up crash, tonic fff, held for three beats
    band.play("pno", 0, [25, 37] + TONIC, 126, 1.5)
    band.play("cbsus", 0, [25, 37], 120, 1.4)
    band.play("vcsus", 0, [37, 49], 120, 1.4)
    band.play("timp", 0, 37, 124, 1.5)
    # bars 0.75-2: chromatic octaves falling C#4 -> G#2 in sixteenths, crescendo
    line = list(range(61, 43, -1))
    t0 = at(0, 6)
    for i, k in enumerate(line):
        t = t0 + i * E / 2
        vel = 82 + i * 2
        band.play("pno", t, [k - 12, k], vel, E * 0.6)
        band.play("vc", t, k, vel, E * 0.5)
        band.play("cb", t, k - 12, vel, E * 0.5)
    # dominant: G#7 struck on a syncopated rhythm over a tremolo G# pedal
    bar = 2
    band.play("vctrem", at(bar, 0), [44, 54], 112, 8 * E)  # G#2 + F#3: root and the 7th
    band.play("cbsus", at(bar, 0), [32], 116, 8 * E)
    band.play("timp", at(bar, 0), 44, 118, 1.0)
    for e in ACCENTS:
        band.play("pno", at(bar, e), [20, 32] + DOM7, 112 + e, E * 1.8)
    ending(band, "pno", bar, 25)
    t = at(bar, 7)
    band.play("cbsus", t, [25, 37], 122, 3.5)
    band.play("vcsus", t, [37, 49, 56], 120, 3.5)
    band.play("timp", t, 37, 126, 3.0)
    return band.mix({"pno": 0.9, "vc": 1.2, "cb": 1.2, "timp": 0.8, "vctrem": 1.1,
                     "cbsus": 1.1, "vcsus": 1.0})


if __name__ == "__main__":
    for i, (name, fn) in enumerate((("hammer", hammer), ("engine", engine), ("plunge", plunge))):
        report(write_wav(OUT / f"opening-{'abc'[i]}-{name}.wav", fn()))
