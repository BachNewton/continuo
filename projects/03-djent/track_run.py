"""Pitch-track the lead stem's climbing run before the 1:40 stop.

Per 20 ms frame: the strongest spectral peak between 80 Hz and 2.5 kHz and its note name,
plus how much of the frame's energy sits above 1 kHz (high = squeal/harmonic-like).

    .venv\\Scripts\\python projects\\03-djent\\track_run.py [start end]
"""
import sys
from pathlib import Path

import numpy as np

from continuo.articulation import hz_to_note
from continuo.audio_io import read_wav

ROOT = Path(__file__).resolve().parents[2]
LEAD = ROOT / "references" / "Epic Games - Beyond the Flame (Lead).mp3"

start, end = (float(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (98.8, 100.3)
x, sr = read_wav(LEAD)
hop, win = int(0.02 * sr), 4096
prev = None
for i in range(int(start * sr), int(end * sr), hop):
    seg = x[i:i + win] * np.hanning(win)
    spec = np.abs(np.fft.rfft(seg))
    f = np.fft.rfftfreq(win, 1 / sr)
    m = (f > 80) & (f < 2500)
    peak = f[m][np.argmax(spec[m])]
    hi = spec[f > 1000].sum() ** 2 / max((spec**2).sum(), 1e-12)
    level = 20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-12)
    note = hz_to_note(peak)
    mark = "" if note == prev else "  <-"
    prev = note
    print(f"{i / sr:7.2f}s  {peak:7.1f} Hz  {note:4s} level {level:6.1f} dB{mark}")
