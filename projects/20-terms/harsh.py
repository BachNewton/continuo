""""harsh" vs not harsh: three pairs. Within a pair only one thing changes; each pair is a
different cause of harshness on a different source.

    .venv\\Scripts\\python projects\\20-terms\\harsh.py

1  balance     too much energy at 2-5 kHz, where the ear is most sensitive.
               Saw riff: rolled off above 2 kHz vs flat to 10 kHz with +8 dB at 3.5 kHz.
2  resonances  narrow peaks in 2.5-4.5 kHz that ring on every note (whistly, piercing).
               Clean string chords: smooth vs three +12 dB, Q 6 peaks.
3  clipping    hard clipping adds strong high odd harmonics; soft clipping rounds the
               peaks and adds mostly low ones. Pipe melody: same drive, tanh vs hard clip.
Loudness-matched (LUFS weights 2-5 kHz up, so harsh clips don't win by being louder).
"""
from pathlib import Path

import numpy as np

from continuo import SR, synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import clip_stage, eq
from continuo.guitar import render_notes
from continuo.mix import band_shares, match_lufs, true_peak
from continuo.space import room

from clean import LINE
from distortion import BPM, RIFF, fit

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "harsh"

CHORD_ARP = [(i * .5, 1.5, m, 90 if i % 4 == 0 else 72)
             for i, m in enumerate([52, 59, 64, 67, 48, 55, 60, 64, 45, 52, 57, 60, 47, 54, 59, 63])]


def saw_riff():
    return synth.play(RIFF, synth.saw, BPM, seed=1, tail_s=1.2)


def strings():
    return render_notes(CHORD_ARP, BPM, seed=2)


def pipe_line():
    x = synth.play(LINE, synth.pipe, BPM, seed=3, tail_s=1.2)
    return x / np.max(np.abs(x))


PAIRS = {
    "1a-balance-NOT-harsh": lambda: eq(saw_riff(), ("lowpass", 2000, 0.7), ("lowpass", 2600, 0.7)),
    "1b-balance-HARSH": lambda: eq(saw_riff(), ("peak", 3500, 0.8, 8)),
    "2a-resonances-NOT-harsh": lambda: eq(strings(), ("lowpass", 6000, 0.7)),
    "2b-resonances-HARSH": lambda: eq(strings(), ("lowpass", 6000, 0.7), ("peak", 2700, 6, 12),
                                      ("peak", 3600, 6, 12), ("peak", 4400, 6, 12)),
    "3a-clipping-soft-NOT-harsh": lambda: clip_stage(pipe_line(), 8, hard=0.0),
    "3b-clipping-hard-HARSH": lambda: clip_stage(pipe_line(), 8, hard=1.0),
}


def main():
    clips = {k: match_lufs(fit(room(synth.pan(fn(), 0.0), mix=0.1, rt60=0.4)), -18.0)
             for k, fn in PAIRS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    print(f"{'clip':28s} {'mid':>6s} {'presence':>9s} {'air':>6s}")
    for name, x in clips.items():
        b = band_shares(x)
        print(f"{name:28s} {b['mid']:6.1f} {b['presence']:9.1f} {b['air']:6.1f}")
        report(write_wav(OUT / f"harsh-{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
