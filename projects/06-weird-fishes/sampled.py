"""The verse arpeggios on recorded guitars: a clean electric, and two acoustics played with the fingers.

Two players: the MIDI's higher line is one guitar (right), the lower the other (left). The electric is Metal-GTX's DI, whose two stereo sides are
separate takes, so each player gets their own; it goes through a speaker cabinet and no
amp, so nothing distorts. Low notes sit back (Kyle on the synthesised version: the low
"dum" "sounds too electric and hits too hard").

    .venv\\Scripts\\python projects\\06-weird-fishes\\sampled.py [name ...]
"""
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

import numpy as np

from continuo import SR, muse_guitar
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.midi_read import read
from continuo.mix import match_lufs
from continuo.rig import cab, load_ir
from continuo.sampler import Instrument, Timeline, steel
from continuo.score import Note
from continuo.space import delay, room

ROOT = Path(__file__).resolve().parents[2]
MIDI = ROOT / "references" / "Weird Fishes _ Arpeggi - Radiohead.mid"
GTX = ROOT / "references" / "samples" / "metal-gtx" / "UI_METAL-GTX" / "Programs"
SPEAKER = ROOT / "references" / "tone3000" / "marshall-4x12-v30-ir" / "EV MIX D.wav"
OUT = ROOT / "renders" / "06-weird-fishes"
BEAT = 60 / 154
FIRST_BAR, LAST_BAR = 6, 21
RING = 1.5            # beats a note keeps sounding past its written end
LOW, LOW_DB = 57, -4  # below A3


def players():
    """The two interlocking lines: (beat, length, key, velocity) for each."""
    start = (FIRST_BAR - 1) * 4
    guitar = next(n for _, name, n in read(MIDI)[3] if "Jazz Guitar" in name)
    steps = defaultdict(list)
    for s, d, m, v, _ in guitar:
        if start <= s < LAST_BAR * 4:
            steps[s - start].append((s - start, d, m, v))
    low, high = [], []
    for _, notes in sorted(steps.items()):
        notes.sort(key=lambda n: n[2])
        if len(notes) == 1 and low and high:  # alone: it belongs to the nearer line
            note = notes[0]
            nearer = min((low, high), key=lambda line: abs(note[2] - np.mean([n[2] for n in line[-2:]])))
            nearer.append(note)
        else:
            low.append(notes[0])
            high += notes[1:]
    return low, high


def play(line, guitar, side=None):
    out = Timeline()
    for s, d, m, v in line:
        again = min((s2 for s2, _, m2, _ in line if m2 == m and s2 > s), default=1e9)
        until = min(s + d + RING, again)
        y = guitar.note(m, v, (until - s) * BEAT)
        if side is not None:
            y = np.repeat(y[:, side:side + 1], 2, axis=1)
        out.add(0.1 + s * BEAT, y, gain=10 ** ((LOW_DB if m < LOW else 0) / 20))
    return out.render(tail=3.0).mean(axis=1)


def panned(low, high):
    n = max(len(low), len(high))
    low, high = np.pad(low, (0, n - len(low))), np.pad(high, (0, n - len(high)))
    return np.stack([low * 0.9 + high * 0.35, low * 0.35 + high * 0.9], axis=1)


def electric():
    guitar = Instrument(GTX / "Individual Patchs" / "METAL-GTX_Full" / "Sus_Down.sfz",
                        keyswitched=True, sample_dir=GTX, tight=True).even()
    speaker = load_ir(SPEAKER)
    low, high = players()
    return panned(cab(play(low, guitar, 0), speaker), cab(play(high, guitar, 1), speaker))


def acoustic(name):
    guitar = steel(name).even(slope=-0.15)
    low, high = players()
    return panned(play(low, guitar), play(high, guitar))


def nylon():
    """The nylon guitar of Muse Guitars Vol. 1, performed by MuseScore."""
    def one(line):
        notes = []
        for s, d, m, v in line:
            again = min((s2 for s2, _, m2, _ in line if m2 == m and s2 > s), default=1e9)
            at, n = (F(round(k * 4), 4) for k in (s, d))
            name = "c c# d d# e f f# g g# a a# b".split()[m % 12] + str(m // 12 - 1)
            notes.append(Note(at, name, 46, max(n, F(1, 4)), n, "gtr", secs=(min(s + d + RING, again) - s) * BEAT))
        x = muse_guitar.play(notes, 154, sound="Acoustic Nylon").mean(axis=1)
        return np.concatenate([np.zeros(int(0.1 * SR)), x])
    low, high = players()
    return panned(one(low), one(high))


def echo_space(x):  # the first round's step 2, which Kyle liked: a dotted eighth, long room
    return room(delay(x, 0.75 * BEAT, feedback=0.45, mix=0.35), mix=0.35, rt60=2.5)


VERSIONS = {
    "real-1-electric-close": lambda: room(electric(), mix=0.15, rt60=0.5),
    "real-2-electric-dream": lambda: echo_space(electric()),
    "acoustic-A-crafter": lambda: echo_space(acoustic("crafter")),
    "acoustic-C-muse-nylon": lambda: echo_space(nylon()),
    "acoustic-B-mdm": lambda: echo_space(acoustic("mdm")),
}

if __name__ == "__main__":
    for name in sys.argv[1:] or VERSIONS:
        report(write_wav(OUT / f"{name}.wav", match_lufs(VERSIONS[name](), -20), norm=False))
