"""Kyle on the MIDI-ness clips: better than wire, but "something around the middle of the
sound... like an electronic rip". Four suspects in `analog`; take each away from the alive
clip in turn.

    .venv\\Scripts\\python projects\\20-terms\\rip.py

0  alive (as before)
1  phases spread    same spectrum, but harmonics no longer all in phase: the sharp edge
                    once per cycle (a buzzy, raspy pulse train) is gone
2  no filter sweep  cutoff held where it settles: no bright-to-dark "zap" on each note
3  no pitch scoop   notes start in tune: no fast upward bend at each onset
4  mids scooped     -6 dB around 1.2 kHz: is it simply the midrange content?
Loudness-matched.
"""
from pathlib import Path

import numpy as np

from continuo import synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import eq_stereo, match_lufs, true_peak
from continuo.space import room

from distortion import fit
from midiness import BPM, notes_for

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "rip"


def alive(**voice_kw):
    takes = [synth.play(notes_for(False, False, s), synth.analog, BPM, seed=s, humanize=0.6,
                        tail_s=1.2, **voice_kw) for s in (1, 2)]
    n = min(len(t) for t in takes)
    return room(np.stack([takes[0][:n], takes[1][:n]], axis=1), mix=0.15, rt60=0.45)


VARIANTS = {
    "0-alive": lambda: alive(),
    "1-phases-spread": lambda: alive(phases="random"),
    "2-no-filter-sweep": lambda: alive(sweep=False),
    "3-no-pitch-scoop": lambda: alive(scoop=False),
    "4-mids-scooped": lambda: eq_stereo(alive(), ("peak", 1200, 0.8, -6)),
}


def main():
    clips = {k: match_lufs(fit(fn()), -18.0) for k, fn in VARIANTS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    for name, x in clips.items():
        report(write_wav(OUT / f"rip-{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
