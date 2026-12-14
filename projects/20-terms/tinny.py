""""tinny": three kinds, on the clean-guitar string model (continuo.guitar) playing the
distortion riff an octave up, so the tinniness is isolated from wire's other faults. (Glass
was tried first: it has almost nothing above 2 kHz, so there was nothing to make tinny.)

    .venv\\Scripts\\python projects\\20-terms\\tinny.py

0  reference      the clean-guitar model as it is
1  small speaker  everything below ~600 Hz gone, top stops at 5 kHz, a narrow resonant
                  peak at 1.8 kHz: a cheap phone or laptop speaker
2  tin can        short metallic resonances (feedback combs at 1.1-2.3 ms): the sound
                  rings inside a small hard box
3  metallic       string stiffness x60: the partials pulled sharp, out of the harmonic
                  series, so the note itself clangs like thin sheet metal
Dry, centred, loudness-matched.
"""
from pathlib import Path

import numpy as np
from scipy import signal

from dataclasses import replace

from continuo import SR, synth
from continuo.guitar import CLEAN_GUITAR, render_notes
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import eq
from continuo.mix import band_shares, match_lufs, true_peak

from distortion import BPM, RIFF, fit

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "tinny"
NOTES = [(b, d, m + 12, v) for b, d, m, v in RIFF]


def source(stiffness=1.0):
    g = replace(CLEAN_GUITAR, inharmonicity=tuple(b * stiffness for b in CLEAN_GUITAR.inharmonicity))
    return render_notes(NOTES, BPM, guitar=g, seed=3)


def small_speaker(x):
    return eq(x, ("highpass", 600, 0.7), ("highpass", 600, 0.7), ("peak", 1800, 3.0, 9),
              ("lowpass", 5000, 0.7), ("lowpass", 5000, 0.7))


def tin_can(x, delays_ms=(1.1, 1.7, 2.3), feedback=0.75, wet=0.7):
    rings = []
    for d in delays_ms:
        k = int(d / 1000 * SR)
        a = np.zeros(k + 1)
        a[0], a[k] = 1, -feedback
        rings.append(signal.lfilter([1], a, x) * (1 - feedback))
    y = np.mean(rings, axis=0)
    return eq((1 - wet) * x + wet * y, ("highpass", 250, 0.7))


VARIANTS = {
    "0-reference-clean-string": lambda: source(),
    "1-tinny-small-speaker": lambda: small_speaker(source()),
    "2-tinny-tin-can": lambda: tin_can(source()),
    "3-tinny-metallic-partials": lambda: source(stiffness=60),
}


def main():
    clips = {k: match_lufs(fit(synth.pan(fn(), 0.0)), -18.0) for k, fn in VARIANTS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    print(f"{'clip':30s} {'low':>6s} {'lowmid':>7s} {'mid':>6s} {'presence':>9s} {'air':>6s}")
    for name, x in clips.items():
        p = write_wav(OUT / f"{name}.wav", x, norm=False)
        b = band_shares(x)
        print(f"{name:30s} {b['low']:6.1f} {b['lowmid']:7.1f} {b['mid']:6.1f} {b['presence']:9.1f} {b['air']:6.1f}")
        report(p)


if __name__ == "__main__":
    main()
