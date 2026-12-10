"""Plot Chino's sung pitch over time, with the beat grid, so bends, slides, timing and
held dissonances can be read directly instead of through a fragile statistic.

    .venv\\Scripts\\python projects\\07-voice\\plot_contours.py "<song>" start end
"""
import sys
from pathlib import Path

import librosa
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs"
OUT = ROOT / "renders" / "07-voice" / "contours"
SR, HOP = 22050, 128
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def stem(song, name, start, end):
    x, sr = sf.read(STEMS / song / f"{name}.wav")
    x = x[int(start * sr):int(end * sr)].mean(axis=1)
    return librosa.resample(x, orig_sr=sr, target_sr=SR)


def plot(song, start, end):
    voc = stem(song, "vocals", start, end)
    inst = stem(song, "bass", start, end) + stem(song, "other", start, end)
    drums = stem(song, "drums", start, end)
    f0, voiced, prob = librosa.pyin(voc, fmin=70, fmax=900, sr=SR, hop_length=HOP, frame_length=2048)
    midi = librosa.hz_to_midi(np.where(voiced & (prob > 0.4), f0, np.nan))
    t = start + np.arange(len(midi)) * HOP / SR
    _, beats = librosa.beat.beat_track(y=drums, sr=SR, hop_length=HOP, units="time")
    chroma = librosa.feature.chroma_cqt(y=inst, sr=SR, hop_length=HOP)
    ct = start + np.arange(chroma.shape[1]) * HOP / SR

    lo, hi = np.nanpercentile(midi, 1) - 3, np.nanpercentile(midi, 99) + 3
    fig, ax = plt.subplots(figsize=(18, 7))
    # band harmony as faint pitch-class bands, repeated across the plotted octaves
    for octave in range(int(lo // 12), int(hi // 12) + 1):
        ax.imshow(chroma, aspect="auto", origin="lower", cmap="Greys", alpha=0.35,
                  extent=[ct[0], ct[-1], octave * 12 - 0.5, octave * 12 + 11.5])
    for b in beats:
        ax.axvline(start + b, color="tab:blue", lw=0.6, alpha=0.5)
    ax.plot(t, midi, color="crimson", lw=1.6)
    ax.set_ylim(lo, hi)
    ax.set_xlim(start, end)
    ticks = np.arange(int(lo), int(hi) + 1)
    ax.set_yticks(ticks)
    ax.set_yticklabels([f"{NAMES[m % 12]}{m // 12 - 1}" for m in ticks], fontsize=7)
    ax.grid(axis="y", alpha=0.25)
    ax.set_title(f"{song} {start}-{end}s: sung pitch (red), beats (blue), band pitch classes (grey)")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{song.split(' - ')[1].replace(' ', '_')}_{start:g}-{end:g}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)
    print(path)


if __name__ == "__main__":
    plot(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]))
