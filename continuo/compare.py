"""Measure how sounds differ: references against our renders.

Everything is measured only where the sound is actually playing (gated frames), so
silence and gaps don't dilute a song-length stem compared with a 10-second riff.

Measurements, and the knob each one points at:
  band balance   share of energy per octave band      -> EQ, cabinet, sub vs body mix
  LTAS curve     1/6-octave smoothed average spectrum -> where to boost or cut
  crest          peak vs RMS on active frames         -> compression, clipping amount
  short-term dynamics  spread of 50 ms RMS            -> compression, playing evenness
  flatness 0.5-4k      0 = pure tones, 1 = noise      -> distortion density, "texture"
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from .audio_io import db, read_wav

BANDS = [(30, 60), (60, 120), (120, 250), (250, 500), (500, 1000),
         (1000, 2000), (2000, 4000), (4000, 8000)]


def load(*paths, span=None):
    """Load and sum one or more files (e.g. bass + other stems), mono.
    `span=(start_s, end_s)` keeps only that section, e.g. an intro where the bass is exposed."""
    xs = [read_wav(p) for p in paths]
    sr = xs[0][1]
    n = min(len(x) for x, _ in xs)
    x = sum(x[:n] for x, _ in xs)
    if span:
        x = x[int(span[0] * sr):int(span[1] * sr)]
    return x, sr


def active(x, sr, frame=0.05, below_db=25.0):
    """Keep only 50 ms frames within `below_db` of the loud end of the clip."""
    hop = int(frame * sr)
    frames = x[: len(x) // hop * hop].reshape(-1, hop)
    level = db(np.sqrt(np.mean(frames**2, axis=1)))
    keep = level > np.percentile(level, 95) - below_db
    return frames[keep].ravel(), level[keep]


def smooth_octave(f, p, fraction=6):
    out = np.empty_like(p)
    for i, fc in enumerate(f):
        lo, hi = fc * 2 ** (-0.5 / fraction), fc * 2 ** (0.5 / fraction)
        m = (f >= lo) & (f <= hi)
        out[i] = p[m].mean() if m.any() else p[i]
    return out


def measure(x, sr):
    a, levels = active(x, sr)
    f, p = signal.welch(a, sr, nperseg=16384)
    total = p[(f >= 30) & (f <= 8000)].sum()
    bands = [10 * np.log10(p[(f >= lo) & (f < hi)].sum() / total) for lo, hi in BANDS]
    m = (f >= 500) & (f <= 4000)
    flat = np.exp(np.mean(np.log(p[m] + 1e-30))) / np.mean(p[m])
    return {
        "f": f, "ltas": 10 * np.log10(smooth_octave(f, p) + 1e-30),
        "bands_db": bands,
        "crest_db": db(np.max(np.abs(a))) - db(np.sqrt(np.mean(a**2))),
        "dyn_spread_db": float(np.std(levels)),
        "flatness": float(flat),
    }


def compare(sounds: dict, out_png: Path, title: str = ""):
    """sounds: {label: (x, sr)}. Prints a table and writes an overlay plot."""
    results = {k: measure(x, sr) for k, (x, sr) in sounds.items()}
    head = "".join(f"{lo}-{hi}".rjust(10) for lo, hi in BANDS)
    print(f"{'':28s}{head}{'crest':>8s}{'dyn':>6s}{'flat':>7s}")
    for k, r in results.items():
        bands = "".join(f"{b:10.1f}" for b in r["bands_db"])
        print(f"{k:28s}{bands}{r['crest_db']:8.1f}{r['dyn_spread_db']:6.1f}{r['flatness']:7.3f}")

    fig, ax = plt.subplots(figsize=(12, 6))
    for k, r in results.items():
        f, l = r["f"], r["ltas"]
        m = (f >= 30) & (f <= 10000)
        ref = l[(f >= 60) & (f <= 2000)].mean()  # align curves on their 60-2k average
        ax.semilogx(f[m], l[m] - ref, label=k, lw=2.2 if k.startswith("ref") else 1.2)
    ax.set_xlim(30, 10000)
    ax.set_ylim(-50, 25)
    ax.set_xlabel("Hz")
    ax.set_ylabel("dB (aligned on 60 Hz-2 kHz average)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    ax.set_title(title or "Long-term average spectrum, active frames")
    fig.tight_layout()
    fig.savefig(out_png, dpi=90)
    plt.close(fig)
    return results
