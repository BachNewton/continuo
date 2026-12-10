"""Measure the riff Kyle loves: Beyond the Flame lead, from 1:40.05 (where it slams back in
after the stop) to 1:50.6 (where the section changes).

  tuning   lowest strong spectral peaks (palm-muted chugs sit on the lowest string)
  rhythm   onset times -> inter-onset intervals in sixteenths at the detected tempo
  gating   how deep and how often the level drops between notes
  tone     band balance, flatness, and the presence region

    .venv\\Scripts\\python projects\\03-djent\\measure_riff.py
"""
from pathlib import Path

import numpy as np
from scipy import signal

from continuo.articulation import envelope_db, hz_to_note, onsets
from continuo.audio_io import read_wav
from continuo.compare import measure as tone

ROOT = Path(__file__).resolve().parents[2]
LEAD = ROOT / "references" / "Epic Games - Beyond the Flame (Lead).mp3"
START, END = 100.05, 110.6


def tempo_from_onsets(times, lo=70, hi=200):
    """Best tempo whose sixteenth grid the onsets fit (BPM)."""
    best, best_err = None, 1e9
    for bpm in np.arange(lo, hi, 0.25):
        step = 60 / bpm / 4
        phase = (times - times[0]) / step
        err = np.mean(np.abs(phase - np.round(phase)))
        if err < best_err:
            best, best_err = bpm, err
    return best, best_err


x, sr = read_wav(LEAD)
x = x[int(START * sr):int(END * sr)]

f, p = signal.welch(x, sr, nperseg=32768)
m = (f > 30) & (f < 200)
pk, _ = signal.find_peaks(10 * np.log10(p[m] + 1e-30), prominence=5)
print("low peaks:", ", ".join(f"{f[m][i]:.1f} Hz {hz_to_note(f[m][i])}" for i in pk[:6]))

env = envelope_db(x, sr, hop_ms=2.0)
on = onsets(env, rise_db=6.0, lookback=4, min_gap=25) * 0.002
bpm, err = tempo_from_onsets(on)
step = 60 / bpm / 4
print(f"onsets: {len(on)} in {END - START:.1f} s ({len(on) / (END - START):.1f}/s); "
      f"best grid {bpm:.2f} bpm (mean off-grid {err:.2f} sixteenths)")
grid = np.round((on - on[0]) / step).astype(int)
print("onset positions (sixteenths from first):", " ".join(map(str, grid[:48])))
print("gaps (sixteenths):", " ".join(map(str, np.diff(grid)[:48])))

loud = np.percentile(env, 95)
print(f"level: median {np.median(env) - loud:.1f} dB below peak; "
      f"time >20 dB down {np.mean(env < loud - 20):.0%}, >30 dB down {np.mean(env < loud - 30):.0%}")

t = tone(x, sr)
bands = "  ".join(f"{b:.1f}" for b in t["bands_db"])
print(f"bands 30-60..4k-8k: {bands}")
print(f"crest {t['crest_db']:.1f} dB, level spread {t['dyn_spread_db']:.1f} dB, flatness {t['flatness']:.3f}")
