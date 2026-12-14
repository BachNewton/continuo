"""Is wire's problem its overall tonal balance, or something inside the sound?

    .venv\\Scripts\\python projects\\20-terms\\spectrum_swap.py

Kyle: every wire variant (struck, swelled, bowed) has the problem; only the filtered saw
almost hides it. Swap the long-term average spectrum (LTAS) between the two with a
matching EQ (1/3-octave smoothed, linear phase):

0  wire as is
1  wire wearing the saw's balance    if this is fine, the problem is the balance
2  saw wearing wire's balance        if this is bad, same conclusion from the other side
3  saw as is
If 1 is still bad and 2 is fine, the problem is inside wire: something the average
spectrum doesn't show (the comb notches of the pluck point, the noise between
harmonics, how the harmonics move).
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

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "spectrum-swap"


def ltas(x):
    f, p = signal.welch(x, SR, nperseg=8192)
    return f, p


def smooth_octave(f, p, frac=3):
    out = np.empty_like(p)
    for i, fc in enumerate(f):
        lo, hi = fc * 2 ** (-1 / (2 * frac)), fc * 2 ** (1 / (2 * frac))
        sel = (f >= lo) & (f <= hi)
        out[i] = p[sel].mean() if sel.any() else p[i]
    return out


def match_to(x, target, max_db=40):
    """EQ x so its smoothed LTAS matches target's (linear-phase FIR)."""
    f, px = ltas(x)
    _, pt = ltas(target)
    g_db = 10 * np.log10((smooth_octave(f, pt) + 1e-20) / (smooth_octave(f, px) + 1e-20))
    g_db -= np.median(g_db[(f > 200) & (f < 2000)])
    g_db = np.clip(g_db, -max_db, max_db)
    g_db[f < 25] = g_db[np.argmax(f >= 25)]
    fir = signal.firwin2(4097, f / (SR / 2), 10 ** (g_db / 20))
    return signal.fftconvolve(x, fir, mode="same")


def main():
    wire = synth.play(RIFF, synth.wire, BPM, seed=1, tail_s=1.2)
    saw = eq(synth.play(RIFF, synth.saw, BPM, seed=1, tail_s=1.2), ("lowpass", 2500, 0.7))
    n = min(len(wire), len(saw))
    wire, saw = wire[:n], saw[:n]
    variants = {
        "0-wire-as-is": wire,
        "1-wire-with-saw-balance": match_to(wire, saw),
        "2-saw-with-wire-balance": match_to(saw, wire),
        "3-saw-as-is": saw,
    }
    clips = {k: match_lufs(fit(synth.pan(v, 0.0)), -18.0) for k, v in variants.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    print(f"{'clip':26s} {'low':>6s} {'lowmid':>7s} {'mid':>6s} {'presence':>9s} {'air':>6s}")
    for name, x in clips.items():
        b = band_shares(x)
        print(f"{name:26s} {b['low']:6.1f} {b['lowmid']:7.1f} {b['mid']:6.1f} {b['presence']:9.1f} {b['air']:6.1f}")
        report(write_wav(OUT / f"{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
