""""distortion": three senses, three clips each.

    .venv\\Scripts\\python projects\\20-terms\\distortion.py

A  the effect     overdrive, distortion, fuzz: how hard and how square the clipping is
B  harmonic vs intermodulation distortion: the same amp on single notes, power chords,
                  full chords. Clipping a sum of notes adds sum and difference tones.
C  digital and synthetic: bitcrush, sample-rate reduction, wavefolding, on glass in the
                  register Kyle likes it in

A and B use `wire` (new plucked voice) double-tracked: two performances, hard left and
right. Every clip matched to one loudness, so more distortion never wins by being louder.
"""
from pathlib import Path

import numpy as np
from scipy import signal

from continuo import SR, synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import (amp, bitcrush, clip_stage, downsample, eq, fuzz, guitar_cab,
                         rms_normalize, wavefold)
from continuo.mix import band_shares, lufs, match_lufs, true_peak
from continuo.space import room

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "distortion"
BPM = 100
BEAT = 60 / BPM
CLIP_S = 8 * BEAT + 1.2

RIFF = [(0, .5, 40, 115), (.5, .25, 40, 88), (.75, .25, 40, 88), (1, .5, 43, 105), (1.5, .5, 40, 95),
        (2, .5, 45, 110), (2.5, .25, 40, 88), (2.75, .25, 40, 88), (3, .5, 46, 105), (3.5, .5, 45, 100),
        (4, .5, 40, 115), (4.5, .25, 40, 88), (4.75, .25, 40, 88), (5, .5, 43, 105), (5.5, .5, 40, 95),
        (6, .75, 50, 110), (6.75, .25, 47, 95), (7, 1, 45, 110)]

# Chord hits: (start, length, root, minor?)
HITS = [(0, 1.5, 40, True), (1.5, 1, 43, False), (2.5, 1.5, 45, False),
        (4, 1.5, 48, False), (5.5, 1, 45, False), (6.5, 1.5, 47, True)]


def chord_notes(shape, strum_ms=9):
    """shape(root, minor) -> offsets. Strummed low to high."""
    out = []
    for b, d, root, minor in HITS:
        for k, off in enumerate(shape(minor)):
            dt = k * strum_ms / 1000 / BEAT
            out.append((b + dt, d - dt, root + off, 108 - 3 * k))
    return out


def single(minor):
    return (0,)


def power(minor):
    return (0, 7, 12)


def full(minor):
    return (0, 7, 12, 15 if minor else 16, 19)


def double(notes, chain, seeds=(1, 2)):
    """Two performances through the same chain, hard left and right."""
    takes = [chain(rms_normalize(synth.play(notes, synth.wire, BPM, seed=s, tail_s=1.2)))
             for s in seeds]
    n = min(len(t) for t in takes)
    return np.stack([takes[0][:n], takes[1][:n]], axis=1)


# --- A: the effect -------------------------------------------------------------------

def overdrive(x):
    """Low gain, soft (tanh) clipping with a mid push: the waveform's peaks round off,
    adding mostly low harmonics. Dynamics survive: soft notes stay cleaner."""
    x = eq(x, ("highpass", 90, 0.7), ("peak", 720, 0.8, 6))
    y = clip_stage(x * 0.6, 10, bias=0.1)
    return guitar_cab(eq(y, ("lowpass", 5000, 0.7)), presence_db=3)


def distortion(x):
    """High gain, two cascaded stages, lows cut before the gain: compressed, sustained,
    dense, with every note the same loudness."""
    return guitar_cab(amp(x, gain_db=34, tight_hz=130, mids_db=2, treble_db=0), presence_db=4)


def fuzzed(x):
    """Very hard, asymmetric clipping into an almost square wave, no tight low cut:
    woolly, furry, every harmonic, even and odd. The tone filter tames the fizz."""
    return guitar_cab(fuzz(x, gain_db=38, tone_hz=2600, bias=0.35), top_hz=6000, presence_db=2)


def a1_overdrive():
    return double(RIFF, overdrive)


def a2_distortion():
    return double(RIFF, distortion)


def a3_fuzz():
    return double(RIFF, fuzzed)


# --- B: harmonic vs intermodulation ---------------------------------------------------

def crunch(x):
    return guitar_cab(amp(x, gain_db=28, tight_hz=120, mids_db=2, treble_db=0), presence_db=4)


def b1_single_notes():
    return double(chord_notes(single), crunch)


def b2_power_chords():
    return double(chord_notes(power), crunch)


def b3_full_chords():
    return double(chord_notes(full), crunch)


# --- C: digital and synthetic ---------------------------------------------------------

GLASS_MOTIF = [(0, .225, 57, 118), (.5, .225, 60, 88), (.75, .225, 52, 45), (1.25, .225, 55, 88),
               (1.75, .225, 57, 118), (2.25, .225, 64, 45), (2.5, .225, 62, 88), (3, .225, 60, 118),
               (3.75, .225, 57, 88)]
GLASS_MOTIF = GLASS_MOTIF + [(b + 4, d, m, v) for b, d, m, v in GLASS_MOTIF]


def glass_dry():
    return synth.play(GLASS_MOTIF, synth.glass, BPM, seed=20, tail_s=1.2)


def mono_room(x):
    return room(synth.pan(x, 0.0), mix=0.12, rt60=0.5)


def c1_bitcrush():
    return mono_room(bitcrush(glass_dry(), bits=4))


def c2_downsample():
    return mono_room(downsample(glass_dry(), rate_hz=3500))


def c3_wavefold():
    return mono_room(eq(wavefold(glass_dry(), folds=4.0), ("lowpass", 9000, 0.7)))


CLIPS = {
    "A1-effect-overdrive": a1_overdrive,
    "A2-effect-distortion": a2_distortion,
    "A3-effect-fuzz": a3_fuzz,
    "B1-harmonic-single-notes": b1_single_notes,
    "B2-harmonic-power-chords": b2_power_chords,
    "B3-intermod-full-chords": b3_full_chords,
    "C1-digital-bitcrush": c1_bitcrush,
    "C2-digital-sample-rate": c2_downsample,
    "C3-synthetic-wavefold": c3_wavefold,
}


def fit(x):
    n = int(CLIP_S * SR)
    x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    fade = int(0.3 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return x


def crest(x):
    """Median crest factor over 100 ms windows: lower = more squashed by clipping."""
    m = x.mean(axis=1)
    h = int(0.1 * SR)
    w = m[: len(m) // h * h].reshape(-1, h)
    r = np.sqrt(np.mean(w**2, axis=1))
    keep = r > 0.1 * r.max()
    return float(np.median(20 * np.log10(np.max(np.abs(w[keep]), axis=1) / r[keep])))


def flatness(x, lo=100, hi=5000):
    """Spectral flatness inside lo..hi Hz over the loud frames: 0 = clear pitches,
    toward 1 = noise. Intermodulation fills the gaps between harmonics and raises it."""
    f, t, s = signal.spectrogram(x.mean(axis=1), SR, nperseg=4096, noverlap=2048)
    s = s[(f >= lo) & (f <= hi)] + 1e-20
    tot = s.sum(axis=0)
    loud = tot > 0.1 * tot.max()
    fl = np.exp(np.mean(np.log(s[:, loud]), axis=0)) / np.mean(s[:, loud], axis=0)
    return float(np.median(fl))


def main():
    renders = {k: match_lufs(fit(fn()), -18.0) for k, fn in CLIPS.items()}
    worst = max(true_peak(v) for v in renders.values())
    if worst > -1.0:
        renders = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in renders.items()}
    print(f"{'clip':28s} {'LUFS':>6s} {'TP':>6s} {'crest':>6s} {'>2kHz':>6s} {'flat':>7s}")
    for name, x in renders.items():
        p = write_wav(OUT / f"{name}.wav", x, norm=False)
        bs = band_shares(x)
        hi = 10 * np.log10(10 ** (bs["presence"] / 10) + 10 ** (bs["air"] / 10))
        print(f"{name:28s} {lufs(x):6.1f} {true_peak(x):6.1f} {crest(x):6.1f} {hi:6.1f} {flatness(x):7.4f}")
        report(p)


if __name__ == "__main__":
    main()
