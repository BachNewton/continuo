"""Inspect the two moments Kyle pointed at in Beyond the Flame: 1:40 (a guitar sound with
no words for it yet) and 2:08 (bass solo).

    .venv\\Scripts\\python projects\\03-djent\\inspect_flame.py
"""
from pathlib import Path

import numpy as np
from scipy import signal

from continuo.articulation import envelope_db, hz_to_note, measure
from continuo.audio_io import read_wav

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs" / "Beyond The Flame"


def section(stem_names, start, end):
    xs = [read_wav(STEMS / f"{s}.wav") for s in stem_names]
    sr = xs[0][1]
    return sum(x for x, _ in xs)[int(start * sr):int(end * sr)], sr


def band_pulse_rate(x, sr, lo, hi):
    """How fast energy in one band pulses (Hz): the rate of chugs or gating."""
    sos = signal.butter(4, [lo, hi], btype="band", fs=sr, output="sos")
    env = envelope_db(signal.sosfilt(sos, x), sr, hop_ms=5)
    env = env - env.mean()
    f, p = signal.welch(env, 200, nperseg=min(1024, len(env)))
    m = (f > 1.5) & (f < 30)
    return f[m][np.argmax(p[m])]


def describe(label, x, sr):
    m = measure(x, sr)
    lows = ", ".join(f"{f:.0f} Hz ({hz_to_note(f)})" for f in m["low_peaks_hz"][:4])
    print(f"\n{label}")
    print(f"  gate depth {m['gate_depth_db']:.0f} dB, gated share {m['gated_share']:.0%}, "
          f"attack {m['attack_ms_median']:.0f} ms, onsets/s {len(m['onsets_s']) / (len(x) / sr):.1f}")
    print(f"  low peaks: {lows}")
    for lo, hi in [(60, 200), (2000, 3500)]:
        print(f"  {lo}-{hi} Hz pulses at {band_pulse_rate(x, sr, lo, hi):.1f} Hz")


if __name__ == "__main__":
    describe("1:40 stop (99.0-100.2) all instruments", *section(["bass", "other"], 99.0, 100.2))
    describe("1:40 after (100.2-108) bass stem", *section(["bass"], 100.2, 108))
    describe("1:40 after (100.2-108) other stem", *section(["other"], 100.2, 108))
    describe("2:08 solo (128.3-132.7) bass stem", *section(["bass"], 128.3, 132.7))
    describe("2:08 solo (128.3-132.7) other stem", *section(["other"], 128.3, 132.7))
