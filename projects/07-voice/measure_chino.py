"""Measure Chino Moreno's singing from the separated vocal stems: what the voice does,
in numbers we can set on our voice synth.

  range        where the pitch sits (5th-95th percentile), and the median
  notes        stable-pitch segments: lengths, and the intervals between them
  slides       share of voiced time spent moving (> 1.5 semitones/s), onset scoops
  vibrato      rate and depth on long notes
  breath       harmonic-to-noise balance (lower = airier)
  production   stereo correlation (doubling), level of tails after phrases (reverb)

    .venv\\Scripts\\python projects\\07-voice\\measure_chino.py
"""
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs"
SONGS = ["Deftones - Be Quiet And Drive", "Deftones - Sextape"]
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
HOP = 256


def name(m):
    m = int(round(m))
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def measure(song):
    xs, sr = sf.read(STEMS / song / "vocals.wav")
    L, R = xs[:, 0], xs[:, 1]
    x = librosa.resample(xs.mean(axis=1), orig_sr=sr, target_sr=22050)
    sr2 = 22050
    f0, voiced, prob = librosa.pyin(x, fmin=70, fmax=900, sr=sr2, hop_length=HOP, frame_length=2048)
    t = np.arange(len(f0)) * HOP / sr2
    v = voiced & (prob > 0.5)
    midi = librosa.hz_to_midi(np.where(v, f0, np.nan))
    m = midi[v]
    print(f"\n== {song}")
    print(f"voiced {v.mean():.0%} of the time; range {name(np.percentile(m, 5))}-{name(np.percentile(m, 95))}, "
          f"median {name(np.median(m))}")

    # pitch-class profile (where the melody lives)
    pc = np.bincount(np.round(m).astype(int) % 12, minlength=12) / len(m)
    top = np.argsort(pc)[::-1][:6]
    print("most-sung pitch classes:", ", ".join(f"{NAMES[i]} {pc[i]:.0%}" for i in top))

    # slides: semitones per second in voiced runs
    d = np.abs(np.diff(midi)) / (HOP / sr2)
    moving = np.nanmean(d[v[1:] & v[:-1]] > 1.5)
    print(f"time sliding (>1.5 st/s): {moving:.0%}")

    # notes: runs of voiced frames within +-0.5 st of their running median
    notes, start = [], None
    for i in range(len(midi)):
        if v[i] and start is None:
            start = i
        elif start is not None and (not v[i] or abs(midi[i] - np.nanmedian(midi[start:i])) > 0.6):
            if i - start > 8:
                seg = midi[start:i]
                notes.append((t[start], (i - start) * HOP / sr2, np.nanmedian(seg), seg))
            start = i if v[i] else None
    lens = np.array([n[1] for n in notes])
    print(f"notes: {len(notes)}; length median {np.median(lens):.2f}s, 90th pct {np.percentile(lens, 90):.2f}s; "
          f"held >1s: {np.mean(lens > 1):.0%}")
    iv = np.round(np.diff([n[2] for n in notes])).astype(int)
    iv = iv[np.abs(iv) <= 12]
    vals, counts = np.unique(np.abs(iv), return_counts=True)
    print("interval sizes (semitones: share):", ", ".join(f"{a}:{c / len(iv):.0%}" for a, c in zip(vals, counts) if c / len(iv) >= 0.03))
    print(f"steps up vs down: {np.mean(iv > 0):.0%} up, {np.mean(iv < 0):.0%} down, {np.mean(iv == 0):.0%} repeated")

    # onset scoop: first 60 ms vs the note's median
    sc = [np.nanmedian(seg[:5]) - med for _, _, med, seg in notes if len(seg) > 20]
    print(f"onset vs settled pitch: median {np.median(sc) * 100:+.0f} cents")

    # vibrato on notes > 0.8 s: detrended pitch oscillation
    rates, depths = [], []
    for _, dur, med, seg in notes:
        if dur > 0.8 and np.isfinite(seg).all():
            y = seg - signal.savgol_filter(seg, 31, 2)
            f, p = signal.periodogram(y, sr2 / HOP)
            k = (f > 3) & (f < 9)
            if p[k].max() > 3 * np.median(p[k]):
                rates.append(f[k][np.argmax(p[k])])
                depths.append(np.std(y) * np.sqrt(2) * 100)
    if rates:
        print(f"vibrato on {len(rates)} long notes: rate {np.median(rates):.1f} Hz, depth +-{np.median(depths):.0f} cents")
    else:
        print("vibrato: little clear vibrato on long notes")

    # breathiness: harmonic vs residual energy on voiced frames
    h = librosa.effects.harmonic(x, margin=3)
    res = x - h
    fr = librosa.util.frame(x, frame_length=2048, hop_length=HOP)
    n = min(fr.shape[1], len(v))
    hv = librosa.util.frame(h, frame_length=2048, hop_length=HOP)[:, :n][:, v[:n]]
    rv = librosa.util.frame(res, frame_length=2048, hop_length=HOP)[:, :n][:, v[:n]]
    hnr = 10 * np.log10(np.sum(hv**2) / np.sum(rv**2))
    print(f"harmonic-to-noise on voiced frames: {hnr:.1f} dB (lower = breathier)")

    corr = np.corrcoef(L, R)[0, 1]
    print(f"stereo L/R correlation {corr:.2f} (doubling/width if well below 1)")

    # spectral balance of the vocal
    f, p = signal.welch(xs.mean(axis=1), sr, nperseg=8192)
    tot = p[(f > 80) & (f < 12000)].sum()
    bands = [(80, 300), (300, 1000), (1000, 3000), (3000, 6000), (6000, 12000)]
    print("vocal band shares:", ", ".join(f"{a}-{b}: {10 * np.log10(p[(f >= a) & (f < b)].sum() / tot):.0f} dB" for a, b in bands))
    return t, midi, v


if __name__ == "__main__":
    for s in SONGS:
        measure(s)
