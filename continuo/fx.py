"""Distortion, amp and cabinet stages: where most of a heavy tone's texture comes from.

A static waveform through one saturator sounds "electronic" because nothing in the chain
reacts: every cycle gets the same treatment. Real heavy tones are chains in which filters
sit *between* nonlinear stages, so what each stage distorts depends on what the stage
before it emphasised, and the result shifts with playing dynamics. The cabinet then
shapes it hard: speakers barely reproduce anything above ~5 kHz, and that cut is a big
part of why amp distortion sounds warm rather than fizzy.

Every nonlinearity runs oversampled. At high gain, clipping creates harmonics far above
Nyquist that would otherwise fold back down as inharmonic aliasing: a common reason
digital distortion sounds cheap.
"""
import numpy as np
from scipy import signal

from . import SR


# --- filters (RBJ cookbook biquads) ---------------------------------------------

def biquad(kind: str, f: float, q: float = 0.707, gain_db: float = 0.0, sr: int = SR):
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f / sr
    cw, sw = np.cos(w0), np.sin(w0)
    alpha = sw / (2 * q)
    if kind == "lowpass":
        b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == "highpass":
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == "peak":
        b = [1 + alpha * A, -2 * cw, 1 - alpha * A]
        a = [1 + alpha / A, -2 * cw, 1 - alpha / A]
    elif kind in ("lowshelf", "highshelf"):
        s = 1 if kind == "lowshelf" else -1
        sq = 2 * np.sqrt(A) * alpha
        b = [A * ((A + 1) - s * (A - 1) * cw + sq),
             s * 2 * A * ((A - 1) - s * (A + 1) * cw),
             A * ((A + 1) - s * (A - 1) * cw - sq)]
        a = [(A + 1) + s * (A - 1) * cw + sq,
             -s * 2 * ((A - 1) + s * (A + 1) * cw),
             (A + 1) + s * (A - 1) * cw - sq]
    else:
        raise ValueError(kind)
    b, a = np.array(b), np.array(a)
    return np.concatenate([b / a[0], a / a[0]])


def eq(x, *bands, sr: int = SR):
    """Apply a chain of (kind, f, q[, gain_db]) bands."""
    sos = np.array([biquad(*band, sr=sr) for band in bands])
    return signal.sosfilt(sos, x)


def rms_normalize(x, level=0.1):
    return x * level / max(np.sqrt(np.mean(x**2)), 1e-12)


# --- nonlinear stages --------------------------------------------------------------

def oversampled(fn, x, factor: int = 8):
    return signal.resample_poly(fn(signal.resample_poly(x, factor, 1)), 1, factor)


def clip_stage(x, gain_db: float, bias: float = 0.0, hard: float = 0.0):
    """One gain stage. `bias` makes clipping asymmetric, which adds even harmonics
    (thicker, warmer). `hard` (0..1) blends towards hard clipping (squarer, fuzzier)."""
    g = 10 ** (gain_db / 20)

    def shape(v):
        v = g * v + bias
        soft = np.tanh(v)
        hard_c = np.clip(v, -1, 1)
        return (1 - hard) * soft + hard * hard_c - ((1 - hard) * np.tanh(bias) + hard * np.clip(bias, -1, 1))

    return oversampled(shape, x)


def fuzz(x, gain_db=32.0, tone_hz=2200.0, bias=0.35, sr: int = SR):
    """Fuzz pedal: thin the input a little, clip very hard and asymmetrically, then a
    tone low-pass to tame the fizz. Full of even and odd harmonics: the "furry" growl."""
    x = eq(x, ("highpass", 70, 0.7), ("peak", 800, 0.8, 4), sr=sr)
    y = clip_stage(x, gain_db, bias=bias, hard=0.6)
    return eq(y, ("highpass", 30, 0.7), ("lowpass", tone_hz, 0.6), sr=sr)


def amp(x, gain_db=24.0, tight_hz=120.0, mids_db=3.0, treble_db=-2.0, sr: int = SR):
    """Two cascaded gain stages with filtering between them, then a tone stack.

    `tight_hz` cuts lows *before* the distortion, so low notes don't turn to mush (the
    classic tight-metal trick). The filter between stages makes the second stage
    distort a different spectrum from the first, which gives density and texture."""
    x = eq(x, ("highpass", tight_hz, 0.7), ("peak", 700, 0.7, 3), sr=sr)
    y = clip_stage(x, gain_db * 0.5, bias=0.15)
    y = eq(y, ("highpass", 60, 0.7), ("lowpass", 6000, 0.7), sr=sr)
    y = clip_stage(y * 1.5, gain_db * 0.5, bias=-0.1)
    return eq(y, ("highpass", 30, 0.7), ("lowshelf", 120, 0.7, 2),
              ("peak", 800, 0.8, mids_db), ("highshelf", 3000, 0.7, treble_db), sr=sr)


# --- cabinets ------------------------------------------------------------------------
# Static EQ curves that evoke a speaker cabinet: its low resonance, its presence peak,
# a breakup notch, and the steep top-end roll-off that matters most.

def bass_cab(x, top_hz: float = 4000.0, sr: int = SR):
    """Large bass cabinet: deep low end, gentle presence, nothing much above 4 kHz."""
    return eq(x, ("highpass", 38, 0.8), ("peak", 90, 1.0, 3), ("peak", 450, 1.2, -2),
              ("peak", 1800, 1.5, 3), ("lowpass", top_hz, 0.7), ("lowpass", top_hz * 1.12, 0.7), sr=sr)


def guitar_cab(x, top_hz: float = 5200.0, presence_db: float = 5.0, sr: int = SR):
    """4x12 guitar cabinet: low resonance near 110 Hz, presence near 2.5 kHz, cone
    breakup notch, then a steep fall above 5 kHz."""
    return eq(x, ("highpass", 75, 0.9), ("peak", 110, 1.2, 4), ("peak", 2500, 1.2, presence_db),
              ("peak", 4200, 3.0, -6), ("lowpass", top_hz, 0.7), ("lowpass", top_hz * 1.25, 0.7), sr=sr)


# --- digital and synthetic distortion ---------------------------------------------------

def bitcrush(x, bits: int = 5):
    """Quantize the amplitude to 2**bits levels, no dither. The rounding error follows the
    signal, so it is heard as grit on loud notes and as a buzzy, gated hash as notes fade
    toward the smallest step (quantization distortion)."""
    peak = max(np.max(np.abs(x)), 1e-12)
    step = 2.0 / 2 ** bits
    return np.round(x / peak / step) * step * peak


def downsample(x, rate_hz: float = 4000.0, sr: int = SR):
    """Sample-and-hold at a lower rate with no anti-alias filter. Everything above
    rate/2 folds back down as inharmonic tones (aliasing), and the steps of the hold add
    images above it: a metallic, ringing, out-of-tune halo on every note."""
    k = max(1, int(round(sr / rate_hz)))
    idx = (np.arange(len(x)) // k) * k
    return x[idx]


def wavefold(x, folds: float = 3.0):
    """West-coast wavefolder: past the threshold the waveform folds back on itself
    instead of flattening (sin of the input). Louder input means more folds and a
    brighter, hollow, vocal timbre, so the tone sweeps as a note decays. Oversampled."""
    peak = max(np.max(np.abs(x)), 1e-12)
    return oversampled(lambda v: np.sin(np.pi / 2 * folds * v / peak), x) * peak
