"""What makes a part sound like "a MIDI synth": start from a played-sounding version of the
riff, then put back one MIDI trait at a time.

    .venv\\Scripts\\python projects\\20-terms\\midiness.py

0  alive         varied timing and dynamics (accents, lazy offbeats), tone that moves inside
                 each note (cutoff falls after the attack, pitch scoops in and drifts),
                 notes joined to the next, two takes left/right in a small room
1  robotic       + exact grid, every note the same velocity
2  static        + every note the same frozen waveform (fixed cutoff, fixed pitch)
3  choppy        + notes cut to half length, gaps between them
4  dry mono      + one take, centred, no room
5  all MIDI      all four traits together
Voice: continuo.synth.analog (a saw with a moving low-pass). Loudness-matched.
"""
from pathlib import Path

import numpy as np

from continuo import SR, synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import match_lufs, true_peak
from continuo.space import room

from distortion import BPM, RIFF, fit

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "midiness"


def notes_for(robotic, choppy, seed):
    rng = np.random.default_rng(seed)
    out = []
    for i, (b, d, m, v) in enumerate(RIFF):
        nxt = RIFF[i + 1][0] if i + 1 < len(RIFF) else b + d
        length = d * 0.5 if choppy else (nxt - b) + 0.04       # joined: overlaps the next a little
        if robotic:
            out.append((b, length, m, 100))
        else:
            late = 0.03 if (b * 4) % 2 == 1 else 0.0             # offbeat 16ths sit back ~9 ms
            out.append((b + late + rng.normal(0, 0.012), length, m, v))
    return out


def take(robotic, static, choppy, seed):
    return synth.play(notes_for(robotic, choppy, seed), synth.analog, BPM, seed=seed,
                      humanize=0.0 if robotic else 0.6, tail_s=1.2, move=not static)


def render(robotic=False, static=False, choppy=False, dry=False):
    if dry:
        return synth.pan(take(robotic, static, choppy, 1), 0.0)
    a, b = take(robotic, static, choppy, 1), take(robotic, static, choppy, 2)
    n = min(len(a), len(b))
    return room(np.stack([a[:n], b[:n]], axis=1), mix=0.15, rt60=0.45)


VARIANTS = {
    "0-alive": {},
    "1-robotic": {"robotic": True},
    "2-static-tone": {"static": True},
    "3-choppy": {"choppy": True},
    "4-dry-mono": {"dry": True},
    "5-all-midi": {"robotic": True, "static": True, "choppy": True, "dry": True},
}


def main():
    clips = {k: match_lufs(fit(render(**kw)), -18.0) for k, kw in VARIANTS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    for name, x in clips.items():
        report(write_wav(OUT / f"midiness-{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
