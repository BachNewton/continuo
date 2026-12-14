"""Hear one instrument across its range: pitch, velocity, scale, arpeggio, chords, rhythm.

    .venv\\Scripts\\python projects\\20-terms\\showcase.py [voice ...]     (default: glass sub)

Writes renders/20-terms/<voice>/<n>-<what>.wav. The clips of one voice are matched to
one loudness, except that inside the velocity clip the level is meant to change.
"""
import sys
from pathlib import Path

import numpy as np

from continuo import SR
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, true_peak
from continuo.space import room
from continuo import synth

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms"
BPM = 96
E_MINOR = (0, 2, 3, 5, 7, 8, 10)


def scale_run(root, octaves, step=.5, vel=85):
    """Up and back down the natural minor scale, with a little accent on each beat."""
    up = [root + 12 * o + d for o in range(octaves) for d in E_MINOR] + [root + 12 * octaves]
    seq = up + up[-2::-1]
    return [(i * step, step, m, vel + (12 if (i * step) % 1 == 0 else -6)) for i, m in enumerate(seq)]


def arpeggios(chords, step=.25, vel=80, last_len=2):
    """Each chord broken upward then back down, one note per step."""
    notes, t = [], 0.0
    for ms in chords:
        seq = list(ms) + list(ms[-2:0:-1])
        for i, m in enumerate(seq):
            notes.append((t, step, m, vel + (14 if i == 0 else 0)))
            t += step
    notes.append((t, last_len, chords[0][0], vel + 10))
    return notes


def chords(blocks, spread=0.0, vel=80):
    """blocks: [(start, length, (midi...), vel)]. spread rolls each chord, in beats."""
    return [(b + k * spread, d - k * spread, m, v - 3 * k)
            for b, d, ms, v in blocks for k, m in enumerate(ms)]


def rhythm(pattern, pitches, step=.25, length=None):
    """pattern: one token per step, X accent, x normal, g ghost, . rest; pitches cycle."""
    vel = {"X": 118, "x": 88, "g": 45}
    notes, k = [], 0
    for i, tok in enumerate(pattern.split()):
        if tok != ".":
            notes.append((i * step, length or step * 0.9, pitches[k % len(pitches)], vel[tok]))
            k += 1
    return notes


GLASS = {
    "1-pitch-range-E2-to-E7": [(i * 1.0, 1.0, 40 + 12 * i, 90) for i in range(6)],
    "2-velocity-20-to-127": [(i * .75, .75, 76, v) for i, v in enumerate((20, 35, 50, 65, 80, 95, 110, 127))],
    "3-scale-E4-to-E6": scale_run(64, 2, step=.25),
    "4-arpeggios-Em9-Cmaj7-Am9-B7": arpeggios([(64, 67, 71, 74, 78), (60, 64, 67, 71, 76),
                                                (57, 60, 64, 67, 71), (59, 63, 66, 69, 75)]),
    "5-chords-struck-then-rolled": chords([(0, 2, (52, 59, 62, 66, 67), 85), (2, 2, (48, 55, 59, 64, 71), 85)])
                                   + chords([(4, 2, (57, 64, 67, 71, 72), 80), (6, 2, (59, 66, 69, 75, 78), 80)],
                                            spread=0.08),
    "6-rhythm-syncopated": rhythm("X . x g . x . X . g x . X . . x " * 2,
                                  (76, 79, 71, 74, 76, 83, 81, 79)),
}

SUB = {
    "1-pitch-range-E0-to-E4": [(i * 1.0, 1.0, 16 + 12 * i, 100) for i in range(5)],
    "2-velocity-20-to-127": [(i * .75, .75, 40, v) for i, v in enumerate((20, 35, 50, 65, 80, 95, 110, 127))],
    "3-scale-E1-to-E3": scale_run(28, 2, step=.25, vel=95),
    "4-arpeggios-root-fifth-octave": arpeggios([(28, 35, 40, 43), (24, 31, 36, 40),
                                                (33, 40, 45, 48), (35, 42, 47, 51)], step=.25, vel=95),
    "5-chords-octaves-fifths-triad": chords([(0, 2, (28, 40), 100), (2, 2, (28, 35), 100),
                                             (4, 2, (40, 47), 100), (6, 2, (40, 43, 47), 100)]),
    "6-rhythm-syncopated": rhythm("X . . x . . X . . x X . . x . g " * 2, (28, 28, 28, 40, 31, 31, 33, 35)),
}

SHOWCASES = {"glass": GLASS, "sub": SUB}


def render(voice, notes, seed):
    x = synth.play(notes, getattr(synth, voice), BPM, seed=seed, tail_s=1.8)
    x = room(synth.pan(x, 0.0), mix=0.12, rt60=0.5)
    fade = int(0.3 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return x


def main(voices):
    for voice in voices:
        clips = {name: render(voice, notes, seed=i) for i, (name, notes) in enumerate(SHOWCASES[voice].items())}
        target = -18.0
        clips = {k: match_lufs(v, target) for k, v in clips.items()}
        worst = max(true_peak(v) for v in clips.values())
        if worst > -1.0:
            clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
        for name, x in clips.items():
            p = write_wav(OUT / voice / f"{voice}-{name}.wav", x, norm=False)
            print(f"{voice}/{name:36s} LUFS={lufs(x):6.1f} TP={true_peak(x):6.1f}")
            report(p)


if __name__ == "__main__":
    main(sys.argv[1:] or list(SHOWCASES))
