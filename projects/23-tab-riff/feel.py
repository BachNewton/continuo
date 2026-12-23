"""Punch and carry, measured at the riff's note onsets, per band (the record's low band
also holds bass and kick, its top band cymbals; the guitar dominates 500 Hz-3 kHz):
  punch  dB from just before a note (the last 15 ms of the previous one) to the peak of
         its first 30 ms: how hard each note lands
  carry  dB from that peak down to the level just before the next note: how much sound
         is left between notes (closer to 0 = more carried over)
Kyle's description of the record: noise carried between notes, but each note lands with
punch and energy.

    .venv\\Scripts\\python projects\\23-tab-riff\\feel.py [render.wav ...]
"""
import sys
from pathlib import Path

import librosa
import numpy as np
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parents[2]
STEP = 60 / 82 / 4
ONSETS = [0, 2, 3, 4, 6, 8, 10, 11, 12, 14]            # bar 81's gallop, in 16ths


BANDS = {"low 80-300": (80, 300), "mid 500-3k": (500, 3000), "top 3k-8k": (3000, 8000)}


def envelope(y, sr, band=(500, 3000)):
    z = sosfiltfilt(butter(4, list(band), btype="band", fs=sr, output="sos"), y)
    w = int(0.003 * sr)
    return 20 * np.log10(np.sqrt(np.convolve(z ** 2, np.ones(w) / w, "same")) + 1e-9)


def measure(y, sr, band=(500, 3000), bars=(0, 2)):
    e = envelope(y, sr, band)
    punch, carry = [], []
    for b in bars:
        for k, o in enumerate(ONSETS):
            t = (16 * b + o) * STEP
            nxt = (16 * b + (ONSETS[k + 1] if k + 1 < len(ONSETS) else 16)) * STEP
            i, j = int(t * sr), int(nxt * sr)
            before = e[i - int(0.015 * sr):i].mean() if i > int(0.015 * sr) else np.nan
            peak = e[i:i + int(0.03 * sr)].max()
            tail = e[j - int(0.015 * sr):j].mean()
            punch.append(peak - before)
            carry.append(tail - peak)
    return np.nanmedian(punch), np.nanmedian(carry)


def main():
    sr = 48000
    rec, _ = librosa.load(ROOT / "references" / "Survival - Muse.mp3", sr=sr, offset=175.74, duration=11.7)
    print(f"{'':22s}" + "".join(f"{name:>22s}" for name in BANDS))
    rows = [("record", rec)] + [(Path(f).stem, librosa.load(f, sr=sr, duration=11.7)[0]) for f in sys.argv[1:]]
    for label, y in rows:
        cells = [measure(y, sr, band) for band in BANDS.values()]
        print(f"{label:22s}" + "".join(f"   punch {p:+4.1f} carry {c:+5.1f}" for p, c in cells))


if __name__ == "__main__":
    main()
