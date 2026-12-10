"""What Claude reads in place of listening: level numbers plus a picture of each render.

    python -m continuo.analyze renders/some/file.wav [more.wav ...]

Writes file.png next to each WAV (spectrogram above, long-term average spectrum below)
and prints one line of metrics per file.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from .audio_io import db, read_wav


def ltas(x, sr, nperseg=16384):
    """Long-term average spectrum: the tonal fingerprint of a whole clip."""
    f, p = signal.welch(x, sr, nperseg=min(nperseg, len(x)))
    return f, 10 * np.log10(np.maximum(p, 1e-20))


def metrics(x, sr):
    rms = np.sqrt(np.mean(x**2))
    peak = np.max(np.abs(x))
    f, p_db = ltas(x, sr)
    p = 10 ** (p_db / 10)
    centroid = np.sum(f * p) / np.sum(p)
    cum = np.cumsum(p) / np.sum(p)
    return {
        "dur_s": len(x) / sr,
        "peak_dbfs": db(peak),
        "rms_dbfs": db(rms),
        "crest_db": db(peak) - db(rms),
        "centroid_hz": centroid,
        "rolloff85_hz": f[np.searchsorted(cum, 0.85)],  # 85% of energy lies below this
    }


def plot(x, sr, out_png, title):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8), height_ratios=[3, 2])
    f, t, s = signal.spectrogram(x, sr, nperseg=4096, noverlap=3584)
    s_db = 10 * np.log10(np.maximum(s, 1e-20))
    vmax = s_db.max()
    a1.pcolormesh(t, f, s_db, vmin=vmax - 80, vmax=vmax, shading="auto", cmap="magma")
    a1.set_yscale("log")
    a1.set_ylim(25, 12000)
    a1.set_ylabel("Hz")
    a1.set_title(title)
    lf, lp = ltas(x, sr)
    a2.semilogx(lf, lp - lp.max())
    a2.set_xlim(25, 12000)
    a2.set_ylim(-90, 3)
    a2.set_xlabel("Hz")
    a2.set_ylabel("dB (rel. max)")
    a2.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=90)
    plt.close(fig)


def report(path):
    x, sr = read_wav(path)
    m = metrics(x, sr)
    plot(x, sr, Path(path).with_suffix(".png"), Path(path).name)
    print(f"{Path(path).name:32s} " + "  ".join(
        f"{k}={v:7.1f}" for k, v in m.items()))
    return m


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        report(arg)
