"""The test material every build-up step plays, as one clip at 100 bpm:

    beats  0-8    E minor scale, E3-E4 and back, eighth notes
    beats  9-17   chords Em - C - Am - B, two beats each
    beats 18-26   a rhythmic melody: the syncopated pattern Kyle liked, around E4

Each melody note lasts until the next one.
"""
from pathlib import Path

import numpy as np

from continuo import synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import match_lufs, true_peak

BPM = 100
E_MINOR = (0, 2, 3, 5, 7, 8, 10, 12)

SCALE = [(i * .5, .5, 52 + d, 100) for i, d in enumerate(E_MINOR + E_MINOR[-2::-1])]

# Velocity 55 each: four notes together sit at about one melody note's loudness.
CHORDS = [(9 + 2 * i, 2, m, 55) for i, ms in enumerate([(52, 55, 59, 64), (48, 55, 60, 64),
                                                       (45, 52, 57, 60), (47, 54, 59, 63)])
          for m in ms]

_PATTERN = "X . x g . x . X . g x . X . . x X . x g . x . X . g x . X . . x".split()
_PITCHES = (64, 67, 59, 62, 64, 71, 69, 67)
_HITS = [i for i, t in enumerate(_PATTERN) if t != "."]
_VEL = {"X": 112, "x": 88, "g": 55}
MELODY = [(18 + i * .25, ((_HITS[k + 1] if k + 1 < len(_HITS) else len(_PATTERN)) - i) * .25,
           _PITCHES[k % len(_PITCHES)], _VEL[_PATTERN[i]]) for k, i in enumerate(_HITS)]

NOTES = SCALE + CHORDS + MELODY


def render_all(voices: dict, out_dir: Path, prefix: str, lufs_target=-20.0):
    """voices: name -> (voice function, kwargs). One clip each, loudness-matched."""
    clips = {name: match_lufs(synth.play(NOTES, fn, BPM, humanize=0.0, tail_s=0.6, **kw),
                              lufs_target)
             for name, (fn, kw) in voices.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    for name, x in clips.items():
        report(write_wav(out_dir / f"{prefix}-{name}.wav", x, norm=False))
