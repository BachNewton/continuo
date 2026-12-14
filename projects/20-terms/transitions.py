"""Kyle: the flaw is "how the sound is cut off when it plays the next note". Same riff,
same voice, four ways of handing one note to the next.

    .venv\\Scripts\\python projects\\20-terms\\transitions.py

0  cut off (as before)  every note is its own sound: it dies in 80 ms as the next one
                        starts from silence (retriggered, hard note-off)
1  long tails           every note keeps ringing ~0.35 s under the next one (overlap)
2  legato               one continuous voice: only the pitch changes, nothing stops or
                        restarts; each note is marked by an accent, not a new attack
3  legato + glide       as 2, and the pitch slides into each note over 35 ms (portamento)
Two takes left/right in a small room, as the alive clip. Loudness-matched.
"""
from pathlib import Path

import numpy as np

from continuo import synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import match_lufs, true_peak
from continuo.space import room

from distortion import fit
from midiness import BPM, notes_for

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "transitions"


def separate(seed, release):
    return synth.play(notes_for(False, False, seed), synth.analog, BPM, seed=seed,
                      humanize=0.6, tail_s=1.2, release=release)


def line(seed, glide_ms):
    rng = np.random.default_rng(seed)
    notes = [(b, d, m, float(np.clip(v / 127 * (1 + 0.03 * rng.normal()), 0.1, 1)))
             for b, d, m, v in notes_for(False, False, seed)]
    return synth.analog_line(notes, BPM, rng, glide_ms=glide_ms)


def stereo_pair(fn):
    a, b = fn(1), fn(2)
    n = min(len(a), len(b))
    return room(np.stack([a[:n], b[:n]], axis=1), mix=0.15, rt60=0.45)


VARIANTS = {
    "0-cut-off-as-before": lambda: stereo_pair(lambda s: separate(s, 0.08)),
    "1-long-tails": lambda: stereo_pair(lambda s: separate(s, 0.35)),
    "2-legato": lambda: stereo_pair(lambda s: line(s, 0.0)),
    "3-legato-glide": lambda: stereo_pair(lambda s: line(s, 35.0)),
}


def main():
    clips = {k: match_lufs(fit(fn()), -18.0) for k, fn in VARIANTS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    for name, x in clips.items():
        report(write_wav(OUT / f"transition-{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
