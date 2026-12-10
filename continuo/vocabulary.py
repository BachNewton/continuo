"""The shared vocabulary for sound: one quality, one isolated processing move.

Each quality is a function `(x, level) -> y` on a finished stereo clip (n, 2), with
level in -2..+2 and 0 meaning "untouched". Only that one dimension changes; loudness is
matched afterwards (see board/build.py), so louder never reads as better. When Kyle
says "grit +1, air -1", these definitions are what both of us mean.

The board (board/) renders every quality at every level on a few base sounds. Each
quality's docstring says what it does in DSP terms; its first line is the one-line
description the board shows on hover.

Some qualities can only be added, not taken away (there's no general way to remove a
wobble that isn't there). Those list `levels` without the negative steps, and the
board leaves those cells empty.
"""
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from scipy import signal

from . import SR
from .fx import clip_stage, eq
from .space import room

LEVELS = (-2, -1, 0, 1, 2)


# --- helpers -------------------------------------------------------------------------

def _per_channel(fn, x):
    return np.stack([fn(x[:, c]) for c in range(x.shape[1])], axis=1)


def _eq(x, *bands, sr=SR):
    """fx.eq along time for (n,) or (n, 2) clips (fx.eq filters the last axis)."""
    return eq(x.T, *bands, sr=sr).T


def _rms(x):
    return np.sqrt(np.mean(x**2))


def _match(y, x):
    """Scale y to x's RMS: so a stage changes character, not level."""
    return y * _rms(x) / max(_rms(y), 1e-12)


def _split(x, f, sr=SR):
    """Complementary band split: low by zero-phase low-pass, high = x - low, so the two
    bands sum back to exactly x (no crossover colouring)."""
    sos = signal.butter(4, f, btype="low", fs=sr, output="sos")
    low = signal.sosfiltfilt(sos, x, axis=0)
    return low, x - low


def _sharpen(x, power, sr=SR):
    """Spectral sharpening: in each short frame, raise the magnitude spectrum to
    `power` (> 1) and restore the frame's energy. Peaks (harmonics) grow relative to
    the noise between them, so the sound turns more tonal and less grainy. The inverse
    of what saturation does (saturation fills the gaps with new partials)."""
    def one(ch):
        f, t, z = signal.stft(ch, sr, nperseg=2048, noverlap=1536)
        mag = np.abs(z)
        sharp = mag ** power
        scale = np.sqrt(np.sum(mag**2, axis=0) / np.maximum(np.sum(sharp**2, axis=0), 1e-30))
        z2 = sharp * scale * np.exp(1j * np.angle(z))
        return signal.istft(z2, sr, nperseg=2048, noverlap=1536)[1][: len(ch)]
    return _per_channel(one, x)


def _gain_from_db(g_db):
    return 10 ** (g_db / 20)


# --- the qualities -----------------------------------------------------------------

def weight(x, level, sr=SR):
    """Low shelf at 100 Hz, 4 dB per step: body and heft below the fundamental zone.

    RBJ low shelf, Q 0.7. Lifts or cuts everything under ~100 Hz together (the weight
    you feel more than hear), leaving the notes' pitch region alone."""
    return _eq(x, ("lowshelf", 100, 0.7, 4.0 * level), sr=sr) if level else x


def mud(x, level, sr=SR):
    """Bell at 320 Hz, 4 dB per step: the boxy, woolly low-mid build-up.

    Peaking EQ, Q 1.0, centred where many instruments' second and third harmonics
    pile up. Up is thick and cloudy, down is clearer but thinner."""
    return _eq(x, ("peak", 320, 1.0, 4.0 * level), sr=sr) if level else x


def honk(x, level, sr=SR):
    """Bell at 1 kHz, 4 dB per step: the nasal, horn-like midrange.

    Peaking EQ, Q 1.2. The 'telephone' region: up pushes the sound forward and nasal,
    down scoops it (the classic metal mid-scoop lives here)."""
    return _eq(x, ("peak", 1000, 1.2, 4.0 * level), sr=sr) if level else x


def bite(x, level, sr=SR):
    """Presence bell at 3.2 kHz, 4 dB per step: edge and articulation.

    Peaking EQ, Q 1.0, over 2.5-4 kHz, where the ear is most sensitive. Up is more
    cutting and forward (pick attack, consonants), down is rounder and further away."""
    return _eq(x, ("peak", 3200, 1.0, 4.0 * level), sr=sr) if level else x


def air(x, level, sr=SR):
    """High shelf at 9 kHz, 5 dB per step: sheen and openness on top.

    RBJ high shelf, Q 0.7. Only touches what sits above ~8 kHz (breath, cymbal
    shimmer, string noise), so it opens or closes the top without adding edge."""
    return _eq(x, ("highshelf", 9000, 0.7, 5.0 * level), sr=sr) if level else x


def grit(x, level, sr=SR):
    """Saturation added on top (+), or spectral sharpening to clean it up (-).

    +: soft clipping (tanh with a little bias for even harmonics), 8x oversampled so no
    aliasing, driven 10 dB (+1) or 20 dB (+2) above a fixed reference level, then
    matched back to the input's RMS. It fills the spectrum between partials with new
    harmonics and intermodulation: denser, grainier, more 'noisy' (higher spectral
    flatness).
    -: spectral sharpening (magnitude^1.25 or ^1.5 per frame, energy kept): partials
    stand out more from the noise between them, so the tone reads smoother and purer."""
    if level == 0:
        return x
    if level < 0:
        return _match(_sharpen(x, 1 + 0.25 * -level, sr), x)
    ref = x * 0.25 / max(_rms(x), 1e-12)  # drive relative to a fixed level, not the clip's
    drive_db = {1: 10.0, 2: 20.0}[level]
    y = _per_channel(lambda c: clip_stage(c, drive_db, bias=0.1), ref)
    return _match(y, x)


FIZZ_SPLIT_HZ = 3000.0


def fizz(x, level, sr=SR):
    """Distortion only above 3 kHz (+), or sharpening only above 3 kHz (-).

    The clip is split at 3 kHz (complementary, so the bands sum back to the input).
    +: only the top band is saturated (8x oversampled tanh, 14 dB or 26 dB drive), high-
    passed again to keep its new products up there, and matched to its old level, then
    rejoined to the untouched lows: a buzzy, sizzling top on an unchanged body.
    -: the top band is spectrally sharpened instead, so the highs read cleaner."""
    if level == 0:
        return x
    low, high = _split(x, FIZZ_SPLIT_HZ, sr)
    if level < 0:
        new = _sharpen(high, 1 + 0.3 * -level, sr)
    else:
        ref = high * 0.2 / max(_rms(high), 1e-12)
        drive_db = {1: 14.0, 2: 26.0}[level]
        new = _per_channel(lambda c: clip_stage(c, drive_db), ref)
        new = _eq(new, ("highpass", FIZZ_SPLIT_HZ, 0.7), ("highpass", FIZZ_SPLIT_HZ, 0.7), sr=sr)
    return low + _match(new, high)


def space(x, level, sr=SR):
    """Reverb send (+), or de-reverb (-): how much room the sound sits in.

    +: continuo.space.room with a long 2.2 s tail, wet at 0.3 (+1) or 0.75 (+2) of the
    dry level, per channel so it also spreads a little.
    -: spectral de-reverberation (Lebart-style): late reverb in each frequency bin is
    predicted from the energy 60 ms earlier decayed at a 1 s rt60, and subtracted.
    Tails and room between the notes shrink; the notes themselves stay."""
    if level == 0:
        return x
    if level > 0:
        return room(x, mix={1: 0.3, 2: 0.75}[level], rt60=2.2, sr=sr)
    strength = {-1: 0.6, -2: 1.2}[level]

    def one(ch):
        nper, hop = 1024, 256
        f, t, z = signal.stft(ch, sr, nperseg=nper, noverlap=nper - hop)
        p = np.abs(z) ** 2
        d = max(1, int(round(0.06 * sr / hop)))
        decay = np.exp(-2 * 6.91 * d * hop / sr / 1.0)
        late = np.zeros_like(p)
        late[:, d:] = decay * p[:, :-d]
        g = np.clip(1 - strength * late / np.maximum(p, 1e-20), 0.08, 1.0)
        g = signal.lfilter([0.5], [1, -0.5], g, axis=1)  # smooth over time: less musical noise
        return signal.istft(z * np.sqrt(g), sr, nperseg=nper, noverlap=nper - hop)[1][: len(ch)]
    return _per_channel(one, x)


def width(x, level, sr=SR):
    """Stereo spread from mono (-2) to wide (+2), by mid/side. No detuned copies.

    Mid = (L+R)/2, side = (L-R)/2. -: side scaled to 50% (-1) or 0% (-2, mono). +: side
    raised 30% or 60%, plus a Haas-style side signal: the mid, delayed 13 ms and high-
    passed above 200 Hz, added to L and subtracted from R (0.3 or 0.6 of the mid). The
    mid is never touched, so the mono fold-down is unchanged and the lows stay centred."""
    if level == 0:
        return x
    m = (x[:, 0] + x[:, 1]) / 2
    s = (x[:, 0] - x[:, 1]) / 2
    if level < 0:
        s = s * (1 + 0.5 * level)
    else:
        d = int(0.013 * sr)
        haas = np.concatenate([np.zeros(d), m[:-d]])
        haas = eq(haas, ("highpass", 200, 0.7), sr=sr)
        s = s * (1 + 0.3 * level) + 0.3 * level * haas
    return np.stack([m + s, m - s], axis=1)


def _detector(x):
    return np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)


def _follow(x, attack_ms, release_ms, sr=SR):
    """Envelope follower: rectified signal through a one-pole with different attack and
    release coefficients, run at 1 kHz (envelopes are slow) and upsampled back."""
    dec = sr // 1000
    n = len(x)
    pad = (-n) % dec
    v = np.pad(x, (0, pad)).reshape(-1, dec).max(axis=1)
    a = np.exp(-1 / (attack_ms / 1000 * 1000))
    r = np.exp(-1 / (release_ms / 1000 * 1000))
    out = np.empty_like(v)
    e = 0.0
    for i, s in enumerate(v):
        c = a if s > e else r
        e = c * e + (1 - c) * s
        out[i] = e
    t_lo = (np.arange(len(v)) + 0.5) * dec
    return np.interp(np.arange(n), t_lo, out)


def _shape(x, gain_db, sr=SR):
    g = _gain_from_db(gain_db)
    g = signal.sosfiltfilt(signal.butter(1, 200, fs=sr, output="sos"), g)  # no zipper
    return x * g[:, None]


def attack(x, level, sr=SR):
    """Transient shaper: the onset of each note sharpened (+) or softened (-).

    Differential envelopes: a fast follower (0.3 ms attack) and a slow one (25 ms
    attack), same 80 ms release. At an onset the fast one leads, so their ratio is a
    'this is a transient' signal. Past a 3 dB deadband (steady ripple), gain = k times
    that ratio in dB (k = 0.5 per step, capped at +-15 dB). Only the first few tens of ms of each note change; the body does not."""
    if level == 0:
        return x
    d = _detector(x)
    fast = _follow(d, 0.3, 80, sr)
    slow = _follow(d, 25, 80, sr)
    ratio_db = 20 * np.log10(np.maximum(fast, 1e-9) / np.maximum(slow, 1e-9))
    ratio_db = np.maximum(ratio_db - 3.0, 0)  # deadband: ignore steady waveform ripple
    gain_db = np.clip(0.5 * level * ratio_db, -15, 15)
    return _shape(x, gain_db, sr)


def sustain(x, level, sr=SR):
    """Decay shaper: each note's ring-out lengthened (+) or choked shorter (-).

    Differential envelopes again, on the release side: both followers attack fast
    (1 ms); one releases in 30 ms, the other in 1 s. While a note decays the slow
    one stays up, so their ratio measures 'how far into the decay'; gain = ratio^k in
    dB (k = 0.6 per step, capped +-18 dB). Upward-compresses (+) or expands (-) the
    tail. Gated 50 dB below the peak so silence is not pumped up."""
    if level == 0:
        return x
    d = _detector(x)
    fast = _follow(d, 1, 30, sr)
    slow = _follow(d, 1, 1000, sr)
    ratio_db = 20 * np.log10(np.maximum(slow, 1e-9) / np.maximum(fast, 1e-9))
    gate = slow > d.max() * 10 ** (-50 / 20)
    gain_db = np.clip(0.6 * level * ratio_db, -18, 18) * gate
    return _shape(x, gain_db, sr)


def wobble(x, level, sr=SR):
    """Slow pitch wobble (vibrato) through a modulated delay: tape-wow movement.

    The whole signal (no dry copy, so nothing detuned against it) runs through a delay
    line swept by a 1.5 Hz sine, the same on both channels: pitch drifts +-12 cents
    (+1) or +-30 cents (+2). Positive only: an existing wobble can't be removed."""
    if level <= 0:
        return x
    cents = {1: 12.0, 2: 30.0}[level]
    rate = 1.5
    depth_s = (2 ** (cents / 1200) - 1) / (2 * np.pi * rate)  # peak delay swing
    n = len(x)
    t = np.arange(n) / sr
    dl = (depth_s * (1 + np.sin(2 * np.pi * rate * t)) + 0.0005) * sr
    idx = np.arange(n) - dl
    i0 = np.clip(np.floor(idx).astype(int), 0, n - 1)
    frac = (idx - np.floor(idx))[:, None]
    return (1 - frac) * x[i0] + frac * x[np.clip(i0 + 1, 0, n - 1)]


# --- the dictionary ------------------------------------------------------------------

@dataclass(frozen=True)
class Quality:
    name: str
    fn: Callable
    levels: tuple = field(default=LEVELS)

    @property
    def description(self) -> str:
        return (self.fn.__doc__ or "").strip().splitlines()[0]

    def __call__(self, x, level, sr=SR):
        return self.fn(x, level, sr=sr)


QUALITIES = [
    Quality("weight", weight),
    Quality("mud", mud),
    Quality("honk", honk),
    Quality("bite", bite),
    Quality("air", air),
    Quality("grit", grit),
    Quality("fizz", fizz),
    Quality("space", space),
    Quality("width", width),
    Quality("attack", attack),
    Quality("sustain", sustain),
    Quality("wobble", wobble, levels=(0, 1, 2)),
]
BY_NAME = {q.name: q for q in QUALITIES}
