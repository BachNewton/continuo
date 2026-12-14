"""Find the range Kyle likes a voice in: one phrase, repeated a major third higher each bar.

    .venv\\Scripts\\python projects\\20-terms\\range_finder.py [voice] [low_midi] [high_midi] [step]

Defaults: glass, E2 (40) to E7 (100), steps of 4 semitones. Every bar is matched to the
same loudness, so the ear judges the register, not the level. Prints a timestamp ->
pitch table: Kyle says where it starts and stops working, and we narrow from there.
"""
import sys
from pathlib import Path

import numpy as np

from continuo import SR, synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.space import room

sys.path.insert(0, str(Path(__file__).resolve().parent))
from showcase import BPM, rhythm  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms"
NAMES = "C C# D D# E F F# G G# A A# B".split()
# The glass rhythm motif from the showcase, written relative to its first note (E5).
MOTIF = rhythm("X . x g . x . X . g x . X . . x", (0, 3, -5, -2, 0, 7, 5, 3))


def name(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def main(voice="glass", low=40, high=100, step=4):
    bar = 4 * 60 / BPM
    fn = getattr(synth, voice)
    pitches = list(range(low, high + 1, step))
    out = np.zeros((int((len(pitches) * bar + 1.5) * SR), 2))
    for i, root in enumerate(pitches):
        notes = [(b, d, root + m, v) for b, d, m, v in MOTIF]
        x = synth.pan(synth.play(notes, fn, BPM, seed=i, tail_s=0.6), 0.0)
        x = match_lufs(x, -20.0)
        a = int(i * bar * SR)
        out[a:a + len(x)] += x[: len(out) - a]
        print(f"{int(i * bar // 60)}:{i * bar % 60:04.1f}  {name(root)}")
    out = room(out, mix=0.12, rt60=0.5)
    peak = np.max(np.abs(out))
    if peak > 0.89:
        out *= 0.89 / peak
    p = write_wav(OUT / voice / f"range-finder-{name(low)}-to-{name(high)}.wav", out, norm=False)
    print(f"LUFS={lufs(out):.1f}")
    report(p)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else "glass", *(int(v) for v in a[1:4]))
