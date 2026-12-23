"""Modal physical model of an electric bass string, heard through a magnetic pickup.

A vibrating string is a sum of modes. Mode n is a damped sinusoid, and every physical
fact about the instrument shows up as a factor on its amplitude, frequency or decay:

    amplitude  = pluck position x pluck width x pluck hardness
                 x pickup position x pickup width x (velocity sensing)
    frequency  = n * f0 * sqrt(1 + B n^2)          (stiff-string inharmonicity)
    decay      = faster for higher modes            (string losses)

Positions are measured from the bridge and divided by the *vibrating* length, so
fretting a note moves the pluck and pickup "comb filters" exactly as on a real bass.
After the modes are summed, the pickup coil's resonance (a resonant low-pass, set by
inductance and cable capacitance) shapes the output.
"""
from dataclasses import dataclass, replace

import numpy as np
from scipy import signal

from . import SR
from .riff import parse_riff

INCH = 0.0254


@dataclass(frozen=True)
class Bass:
    scale: float = 34 * INCH                     # open-string vibrating length (m)
    tuning: tuple = (26, 33, 38, 43)             # MIDI notes of open strings: D1 A1 D2 G2
    inharmonicity: tuple = (2.5e-4, 1.6e-4, 1.0e-4, 0.7e-4)  # B of each open string
    sustain_t60: tuple = (5.0, 4.5, 4.0, 3.5)    # seconds for the fundamental to fall 60 dB
    pickup_from_bridge: float = 5.5 * INCH       # neck pickup ~5-6", bridge pickup ~1.5-2"
    pickup_width: float = 0.6 * INCH             # magnetic aperture: wider = darker
    pickup_resonance_hz: float = 2800.0          # coil + cable resonance
    pickup_q: float = 1.4                        # height of the resonant peak
    max_partial_hz: float = 9000.0


@dataclass(frozen=True)
class Pluck:
    from_bridge: float = 6.0 * INCH   # where the string is struck
    width: float = 0.4 * INCH         # contact width: finger pad ~0.4", pick edge ~0.05"
    hardness_hz: float = 1200.0       # contact-time low-pass: soft finger vs hard pick
    click: float = 0.0                # level of the pick's attack transient
    damping_hz: float = 700.0         # mode frequency at which sustain has halved
    pitch_glide: float = 0.006        # attack sharpness at full velocity (tension modulation)
    glide_tau: float = 0.06           # how fast the glide settles (s)
    mute_t60: float = 0.12            # how fast a released note dies (s)


FINGER = Pluck()
PICK = Pluck(from_bridge=3.0 * INCH, width=0.06 * INCH, hardness_hz=4500.0, click=0.25)


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _sinc(x):
    return np.sinc(x / np.pi)  # numpy's sinc is sin(pi x)/(pi x)


def note(bass: Bass, pluck: Pluck, string: int, fret: int, velocity: float,
         duration: float, tail: float = 0.4, sr: int = SR, seed=None,
         bend_semis: float = 0.0, bend_delay: float = 0.06, bend_time: float = 0.12,
         pitch_curve=None) -> np.ndarray:
    """One plucked note: `duration` seconds held, then muted, plus `tail` to ring out.

    Returns the raw string-velocity signal at the pickup, before the coil filter, so that
    overlapping notes can be summed and filtered once.
    """
    rng = np.random.default_rng(seed)
    length = bass.scale * 2 ** (-fret / 12)
    f0 = midi_hz(bass.tuning[string] + fret)
    B = bass.inharmonicity[string] * (bass.scale / length) ** 2  # shorter = stiffer

    n_modes = int(bass.max_partial_hz / f0)
    n = np.arange(1, n_modes + 1)
    fn = n * f0 * np.sqrt(1 + B * n**2)
    keep = fn < min(bass.max_partial_hz, 0.45 * sr)
    n, fn = n[keep], fn[keep]

    p = pluck.from_bridge / length
    q = bass.pickup_from_bridge / length
    amp = (
        np.sin(n * np.pi * p) / n**2                        # ideal pluck at p (displacement)
        * _sinc(n * np.pi * pluck.width / (2 * length))     # finite contact width
        / np.sqrt(1 + (fn / pluck.hardness_hz) ** 2)        # contact hardness
        * np.sin(n * np.pi * q)                             # pickup position
        * _sinc(n * np.pi * bass.pickup_width / (2 * length))  # pickup aperture
        * n                                                 # pickup senses velocity
    )
    amp *= velocity * (0.6 + 0.4 * velocity)  # harder plucks are a little brighter overall
    amp *= np.where(fn > 3000, velocity ** 0.5, 1.0)

    t60 = bass.sustain_t60[string] / (1 + (fn / pluck.damping_hz) ** 2)
    sigma = 6.91 / t60
    mute_sigma = 6.91 / (pluck.mute_t60 / (1 + fn / 400.0))

    total = int((duration + tail) * sr)
    t = np.arange(total) / sr
    held = np.minimum(t, duration)
    released = np.maximum(t - duration, 0.0)

    g = pluck.pitch_glide * velocity**2
    if pitch_curve is not None:
        # Any pitch movement, in semitones per sample (e.g. a slide stepping across frets).
        c = np.zeros(total)
        c[: min(total, len(pitch_curve))] = pitch_curve[:total]
        if len(pitch_curve) < total:
            c[len(pitch_curve):] = pitch_curve[-1]
        warp = np.cumsum((1 + g * np.exp(-t / pluck.glide_tau)) * 2 ** (c / 12)) / sr
    elif bend_semis:
        # A bend raises the string's tension after the pick: every partial rises together.
        r = np.clip((t - bend_delay) / bend_time, 0, 1)
        r = r * r * (3 - 2 * r)  # smooth start and arrival, like a finger pushing
        factor = (1 + g * np.exp(-t / pluck.glide_tau)) * 2 ** (bend_semis * r / 12)
        warp = np.cumsum(factor) / sr
    else:
        warp = t + g * pluck.glide_tau * (1 - np.exp(-t / pluck.glide_tau))

    out = np.zeros(total)
    for i in range(0, len(n), 24):  # chunks of modes keep memory bounded
        sl = slice(i, i + 24)
        phase = 2 * np.pi * fn[sl, None] * warp[None, :]
        env = np.exp(-sigma[sl, None] * held[None, :] - mute_sigma[sl, None] * released[None, :])
        out += (amp[sl, None] * env * np.sin(phase)).sum(axis=0)

    if pluck.click > 0:
        k = int(0.004 * sr)
        burst = rng.standard_normal(k) * np.exp(-np.arange(k) / (0.0008 * sr))
        b, a = signal.butter(2, [1500, 6000], btype="band", fs=sr)
        out[:k] += pluck.click * velocity * np.max(np.abs(amp)) * signal.lfilter(b, a, burst)
    return out


def pickup_filter(x: np.ndarray, bass: Bass, sr: int = SR) -> np.ndarray:
    """Coil resonance (RBJ resonant low-pass) plus a DC-blocking high-pass."""
    w0 = 2 * np.pi * bass.pickup_resonance_hz / sr
    alpha = np.sin(w0) / (2 * bass.pickup_q)
    cw = np.cos(w0)
    b = np.array([(1 - cw) / 2, 1 - cw, (1 - cw) / 2])
    a = np.array([1 + alpha, -2 * cw, 1 - alpha])
    y = signal.lfilter(b / a[0], a / a[0], x)
    hb, ha = signal.butter(2, 25, btype="high", fs=sr)
    return signal.lfilter(hb, ha, y)


def render_riff(text: str, bpm: float, bass: Bass = Bass(), pluck: Pluck = FINGER,
                humanize: float = 1.0, sr: int = SR, seed: int = 0,
                transpose: int = 0) -> np.ndarray:
    """Render a riff as a DI signal: what you'd record straight from the bass's jack.

    `transpose` shifts every note by that many frets. With the same seed, the timing and
    dynamics match the untransposed render exactly, so the two can be layered as a
    perfectly tracking octave (what an octave pedal approximates)."""
    rng = np.random.default_rng(seed)
    events, steps = parse_riff(text)
    step_s = 60.0 / bpm / 4
    tail = 0.5
    out = np.zeros(int((steps * step_s + tail) * sr) + sr)
    for step, n_steps, string, fret, accent in events:
        velocity = (0.95 if accent else 0.78) + humanize * rng.normal(0, 0.04)
        velocity = float(np.clip(velocity, 0.3, 1.0))
        jitter = humanize * rng.normal(0, 0.004)  # ~4 ms timing spread
        duration = n_steps * step_s * 0.92 + humanize * rng.normal(0, 0.006)
        p = replace(pluck, from_bridge=pluck.from_bridge * (1 + humanize * rng.normal(0, 0.06)))
        x = note(bass, p, string, fret + transpose, velocity, duration, tail=0.3, sr=sr,
                 seed=int(rng.integers(1 << 31)))
        start = max(0, int((step * step_s + jitter) * sr))
        out[start:start + len(x)] += x[: len(out) - start]
    return pickup_filter(out, bass, sr)
