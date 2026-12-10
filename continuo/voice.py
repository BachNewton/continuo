"""An original bass voice, designed for qualities rather than realism.

Three layers, each owning one quality:

    sub     weight    a pure sine at the fundamental, steady while the note is held
    body    growl     a harmonic-rich wave through a low-pass whose cutoff jumps open at
                      the attack and settles (the "pluck" is a filter move, not a string),
                      with an optional vowel-like formant peak
    octave  edge      the same idea an octave up, saturated hard on its own: a nod to
                      Royal Blood's split bass, not a copy of it

All partials are exact integer multiples of the fundamental. The physical model's
stiff-string partials ran slightly sharp, and that inharmonicity, ringing on in the
2-4 kHz region, is the metallic "pling" Kyle disliked. Here the top end is shaped only
by the filter envelope, so it dies as soon as the attack is over.

Synthesis is additive: each harmonic is a sinusoid whose amplitude follows the filter's
magnitude response at that harmonic's frequency, recomputed as the cutoff moves. That
gives a sweeping filter with no aliasing and no phase artefacts.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy import signal

from . import SR
from .riff import DROP_D, midi, parse_riff


@dataclass(frozen=True)
class BassVoice:
    # sub: weight
    sub_level: float = 1.0
    # body: growl
    body_level: float = 0.8
    wave: float = 0.0             # 0 = saw (every harmonic), 1 = square (odd harmonics only)
    cutoff_hz: float = 320.0      # where the filter settles while a note is held
    env_hz: float = 2000.0        # how far above that it opens at the attack
    env_decay: float = 0.08       # seconds for the opening to fall to 1/e
    resonance: float = 0.8        # filter Q: >0.7 adds a peak at the cutoff
    key_track: float = 0.5        # 0: cutoff ignores pitch; 1: cutoff follows pitch fully
    velocity_to_cutoff: float = 0.6
    formant_hz: float = 0.0       # vowel-like peak in the body; 0 = off
    formant_q: float = 2.0
    formant_db: float = 0.0
    # octave: edge
    octave_level: float = 0.0
    octave_cutoff_hz: float = 1600.0
    octave_drive: float = 4.0
    # articulation
    attack: float = 0.003         # seconds
    release: float = 0.05         # seconds to fall 60 dB after the note ends
    punch_semitones: float = 0.0  # pitch starts this far sharp and drops: a thump
    punch_tau: float = 0.012
    # glue
    body_hp_hz: float = 90.0      # body starts here; below it the sub alone carries weight
    drive: float = 1.0            # tanh saturation of the body only (the sub stays clean)
    top_hz: float = 7000.0        # final low-pass: keeps saturation fizz out
    max_hz: float = 12000.0


def _lowpass_mag(f, fc, q):
    r = f / fc
    return 1.0 / np.sqrt((1 - r**2) ** 2 + (r / q) ** 2)


def _peak_mag(f, f0, q, gain_db):
    """Magnitude of a peaking EQ: +gain_db at f0, unity far away."""
    if f0 <= 0 or gain_db == 0:
        return np.ones_like(f)
    g = 10 ** (gain_db / 20)
    r = f / f0
    bp = (r / q) / np.sqrt((1 - r**2) ** 2 + (r / q) ** 2)  # 1 at f0, 0 far away
    return 1 + (g - 1) * bp


def _harmonic_amps(n, wave):
    return np.where(n % 2 == 0, 1.0 - wave, 1.0) / n


def _highpass_mag(f, fc):
    r = f / fc
    return r**2 / np.sqrt((1 - r**2) ** 2 + 2 * r**2)  # 2-pole Butterworth


def _layer(v, phase, f0, cutoff, q, n_max, sr, formant=True):
    """Sum harmonics of `phase` whose amplitudes track a moving low-pass."""
    n = np.arange(1, n_max + 1)
    n = n[n * f0 < min(v.max_hz, 0.4 * sr)]
    a = _harmonic_amps(n, v.wave) * _highpass_mag(n * f0, v.body_hp_hz)
    if formant:
        a = a * _peak_mag(n * f0, v.formant_hz, v.formant_q, v.formant_db)
    out = np.zeros_like(phase)
    for i in range(0, len(n), 24):
        nn = n[i:i + 24, None]
        gain = _lowpass_mag(nn * f0, cutoff[None, :], q)
        out += (a[i:i + 24, None] * gain * np.sin(nn * phase[None, :])).sum(axis=0)
    return out


def _layers(v: BassVoice, f0, velocity, duration, tail, sr):
    total = int((duration + tail) * sr)
    t = np.arange(total) / sr

    freq = f0 * 2 ** (v.punch_semitones * np.exp(-t / v.punch_tau) / 12)
    phase = 2 * np.pi * np.cumsum(freq) / sr

    amp = np.minimum(t / v.attack, 1.0)
    amp *= np.where(t > duration, np.exp(-6.91 * (t - duration) / v.release), 1.0)

    vel = 1 - v.velocity_to_cutoff * (1 - velocity)
    cutoff = v.cutoff_hz * (f0 / 55.0) ** v.key_track + v.env_hz * vel * np.exp(-t / v.env_decay)

    sub = np.sin(phase)
    body = _layer(v, phase, f0, cutoff, v.resonance, 200, sr)
    octave = np.zeros(total)
    if v.octave_level > 0:
        oct_cut = v.octave_cutoff_hz + 0.5 * v.env_hz * vel * np.exp(-t / v.env_decay)
        octave = _layer(v, 2 * phase, 2 * f0, oct_cut, 0.9, 100, sr, formant=False)
    return sub * amp, body * amp, octave * amp


@lru_cache(maxsize=32)
def _calibration(v: BassVoice, sr: int):
    """RMS of each layer on a reference note, so the *_level knobs are relative levels."""
    sub, body, octave = _layers(v, 55.0, 1.0, 0.5, 0.0, sr)
    rms = lambda x: max(np.sqrt(np.mean(x**2)), 1e-9)
    return rms(sub), rms(body), rms(octave)


def note(v: BassVoice, midi_note: int, velocity: float, duration: float,
         tail: float = 0.3, sr: int = SR) -> np.ndarray:
    f0 = 440.0 * 2 ** ((midi_note - 69) / 12)
    sub, body, octave = _layers(v, f0, velocity, duration, tail, sr)
    c_sub, c_body, c_oct = _calibration(v, sr)
    octave = np.tanh(v.octave_drive * octave / c_oct) / np.tanh(v.octave_drive)
    g = 0.3 * v.drive  # tanh(g x)/g: nearly clean at small g, level roughly kept as g grows
    body = np.tanh(g * body / c_body) / g
    mix = v.sub_level * sub / c_sub + v.body_level * body + v.octave_level * octave
    return 0.25 * velocity * mix


def finish(x: np.ndarray, v: BassVoice, sr: int = SR) -> np.ndarray:
    b, a = signal.butter(2, v.top_hz, btype="low", fs=sr)
    hb, ha = signal.butter(2, 25, btype="high", fs=sr)
    return signal.lfilter(hb, ha, signal.lfilter(b, a, x))


def render_riff(text: str, bpm: float, v: BassVoice, tuning=DROP_D, gate: float = 0.9,
                humanize: float = 1.0, sr: int = SR, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    events, steps = parse_riff(text)
    step_s = 60.0 / bpm / 4
    out = np.zeros(int((steps * step_s + 1.0) * sr))
    for step, n_steps, string, fret, accent in events:
        velocity = float(np.clip((0.95 if accent else 0.8) + humanize * rng.normal(0, 0.03), 0.3, 1))
        start = max(0, int((step * step_s + humanize * rng.normal(0, 0.003)) * sr))
        x = note(v, midi(string, fret, tuning), velocity, n_steps * step_s * gate, sr=sr)
        out[start:start + len(x)] += x[: len(out) - start]
    return finish(out, v, sr)
