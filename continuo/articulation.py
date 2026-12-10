"""Articulation measurements: how notes start and stop, not just how they're coloured.

For djent-style chugging, the silences matter as much as the notes:
  gate depth     how far the rests drop below the notes (a noise gate makes them dead)
  gated share    fraction of time spent in those silences
  attack         how fast a note reaches its peak (ms): the "pick click" speed
  onsets         note start times, for reading the rhythm
  lowest note    the fundamental of the lowest sustained notes: the tuning
"""
import numpy as np
from scipy import signal

from .audio_io import db

HOP_MS = 2.0


def envelope_db(x, sr, hop_ms=HOP_MS):
    hop = int(sr * hop_ms / 1000)
    frames = x[: len(x) // hop * hop].reshape(-1, hop)
    return db(np.sqrt(np.mean(frames**2, axis=1)))


def onsets(env, rise_db=10.0, lookback=5, min_gap=20):
    """Frames where the level rises sharply: note starts. `min_gap` frames apart."""
    diff = env[lookback:] - env[:-lookback]
    cand = np.where(diff > rise_db)[0] + lookback
    out = []
    for c in cand:
        if not out or c - out[-1] > min_gap:
            out.append(c)
    return np.array(out)


def lowest_note_hz(x, sr, fmax=150.0):
    f, p = signal.welch(x, sr, nperseg=32768)
    m = (f > 25) & (f < fmax)
    peaks, _ = signal.find_peaks(10 * np.log10(p[m] + 1e-30), prominence=6)
    return f[m][peaks] if len(peaks) else np.array([])


def measure(x, sr):
    env = envelope_db(x, sr)
    loud = np.percentile(env, 95)
    gated = env < loud - 35
    ons = onsets(env)
    attacks = []
    for o in ons:
        seg = env[o:o + 25]  # look 50 ms ahead for the peak
        start = env[max(o - 3, 0)]
        rise = np.argmax(seg)
        if seg[rise] - start > 15:
            attacks.append(rise * HOP_MS)
    quiet = env[gated]
    return {
        "gate_depth_db": float(loud - np.median(quiet)) if len(quiet) else 0.0,
        "gated_share": float(np.mean(gated)),
        "attack_ms_median": float(np.median(attacks)) if attacks else float("nan"),
        "onsets_s": ons * HOP_MS / 1000,
        "low_peaks_hz": lowest_note_hz(x, sr),
    }


def hz_to_note(f):
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    m = int(round(69 + 12 * np.log2(f / 440)))
    return f"{names[m % 12]}{m // 12 - 1}"
