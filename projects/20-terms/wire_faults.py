"""Why the dry wire sounds bad: the riff with one fault fixed per clip, so each word can be
checked by ear.

    .venv\\Scripts\\python projects\\20-terms\\wire_faults.py

The measured faults (vs. the old clean-guitar DI model), each with a candidate word:
    harsh / shrill   2-6 kHz holds as much power as the mids (presence -3.8 dB of total)
    thin             little body at 120-300 Hz (lowmid -12.4 dB vs -2.5)
    fizzy / hissy    the highs are noise-like (flatness 2-8 kHz 0.065 vs 0.004)
    wiry / zingy     the highs ring as long as the notes (4-8 kHz lasts 0.45 s vs 0.29 s)
Single take, centred and dry, so nothing but the source is heard. Loudness-matched.
"""
from pathlib import Path

import numpy as np
from scipy import signal

from continuo import SR, synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import eq
from continuo.mix import band_shares, match_lufs, true_peak

from distortion import BPM, RIFF, fit

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "wire-faults"


def take(**kw):
    return synth.play(RIFF, synth.wire, BPM, seed=1, tail_s=1.2, **kw)


def less_harsh(x):
    return eq(x, ("lowpass", 3500, 0.7), ("lowpass", 4500, 0.7))


def more_body(x):
    return eq(x, ("peak", 200, 0.8, 9), ("lowshelf", 120, 0.7, 3))


VARIANTS = {
    "0-as-is": lambda: take(),
    "1-fix-harsh-top-rolled-off": lambda: less_harsh(take()),
    "2-fix-thin-body-added": lambda: more_body(take()),
    "3-fix-fizzy-smooth-pluck": lambda: take(excite_hz=2500),
    "4-fix-wiry-highs-die-fast": lambda: take(loss=0.7),
    "5-all-four-fixed": lambda: more_body(less_harsh(take(excite_hz=2500, loss=0.7))),
}


def noise_flatness(x, lo=2000, hi=8000):
    f, t, s = signal.spectrogram(x.mean(axis=1), SR, nperseg=4096)
    s = s[(f >= lo) & (f <= hi)] + 1e-20
    tot = s.sum(axis=0)
    k = tot > 0.1 * tot.max()
    return float(np.median(np.exp(np.mean(np.log(s[:, k]), axis=0)) / np.mean(s[:, k], axis=0)))


def main():
    clips = {k: match_lufs(fit(synth.pan(fn(), 0.0)), -18.0) for k, fn in VARIANTS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    print(f"{'clip':32s} {'lowmid':>7s} {'mid':>6s} {'presence':>9s} {'air':>6s} {'flat2-8k':>9s}")
    for name, x in clips.items():
        p = write_wav(OUT / f"wire-{name}.wav", x, norm=False)
        b = band_shares(x)
        print(f"{name:32s} {b['lowmid']:7.1f} {b['mid']:6.1f} {b['presence']:9.1f} {b['air']:6.1f} "
              f"{noise_flatness(x):9.3f}")
        report(p)


if __name__ == "__main__":
    main()
