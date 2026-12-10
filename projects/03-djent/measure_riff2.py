"""Follow-up on the 1:40 riff: tempo from the onset-strength autocorrelation, stereo
width, and tone per channel.

    .venv\\Scripts\\python projects\\03-djent\\measure_riff2.py
"""
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from continuo.articulation import envelope_db

ROOT = Path(__file__).resolve().parents[2]
LEAD = ROOT / "references" / "Epic Games - Beyond the Flame (Lead).mp3"
START, END = 100.05, 110.6

xs, sr = sf.read(LEAD)
xs = xs[int(START * sr):int(END * sr)]
L, R = xs[:, 0], xs[:, 1]
mono = xs.mean(axis=1)

# tempo: autocorrelate the positive level changes (onset strength)
hop = 0.005
env = envelope_db(mono, sr, hop_ms=hop * 1000)
flux = np.maximum(np.diff(env), 0)
flux -= flux.mean()
ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
lags = np.arange(len(ac)) * hop
cands = []
for bpm in np.arange(60, 220, 0.5):
    beat = 60 / bpm
    score = sum(ac[int(round(k * beat / hop))] for k in (1, 2, 4) if int(round(k * beat / hop)) < len(ac))
    cands.append((score, bpm))
cands.sort(reverse=True)
print("tempo candidates (bpm):", ", ".join(f"{b:.1f}" for _, b in cands[:6]))

corr = np.corrcoef(L, R)[0, 1]
side = (L - R) / 2
mid = (L + R) / 2
print(f"L/R correlation {corr:.2f} (1 = mono, 0 = unrelated); side/mid energy "
      f"{10 * np.log10(np.mean(side**2) / np.mean(mid**2)):.1f} dB")

# Are L and R the same performance? Compare their onset envelopes.
eL = envelope_db(L, sr, 5.0)
eR = envelope_db(R, sr, 5.0)
print(f"L/R level-envelope correlation {np.corrcoef(eL, eR)[0, 1]:.2f}")
for name, ch in (("L", L), ("R", R)):
    f, p = signal.welch(ch, sr, nperseg=16384)
    c = np.sum(f * p) / np.sum(p)
    print(f"{name}: centroid {c:.0f} Hz")
