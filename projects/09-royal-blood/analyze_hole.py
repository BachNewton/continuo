"""Royal Blood, "Hole": the riff from 0:06 to 0:34 (instrumental). Kyle loves its rhythm
(a long triplet across the bar), a big fret slide, and the bass tone.

  rhythm  tempo from the drums; bass note starts as positions in the bar, to see the
          triplet grouping
  slide   the bass pitch curve, plotted, with the biggest continuous glides listed
  tone    the rig (bass + other) against our step-3 renders: band balance, grit,
          and how long a note rings (decay)

    .venv\\Scripts\\python projects\\09-royal-blood\\analyze_hole.py
"""
from pathlib import Path

import librosa
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf

from continuo.compare import compare, load

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs" / "Royal Blood - Hole"
OUT = ROOT / "renders" / "09-royal-blood"
START, END = 6.0, 34.0
SR, HOP = 22050, 128
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def stem(name):
    x, sr = sf.read(STEMS / f"{name}.wav")
    return librosa.resample(x[int(START * sr):int(END * sr)].mean(axis=1), orig_sr=sr, target_sr=SR)


bass, other, drums = stem("bass"), stem("other"), stem("drums")

# rhythm
tempo, beats = librosa.beat.beat_track(y=drums, sr=SR, hop_length=HOP, units="time")
tempo = float(np.atleast_1d(tempo)[0])
on = librosa.onset.onset_detect(y=bass + other, sr=SR, hop_length=HOP, units="time", backtrack=True)
beat = 60 / tempo
print(f"tempo ~{tempo:.1f} bpm (beat {beat * 1000:.0f} ms); {len(on)} bass onsets in {END - START:.0f} s")
# positions of onsets within 4-beat bars, in beats, starting at the first strong beat
bar0 = beats[0]
pos = ((on - bar0) / beat) % 4
print("onset positions in the bar (beats, 0-4), first 40:", " ".join(f"{p:.2f}" for p in pos[:40]))
gaps = np.diff(on) / beat
print("gaps between onsets (beats), first 40:", " ".join(f"{g:.2f}" for g in gaps[:40]))
trip = np.mean(np.min(np.abs(gaps[:, None] - np.array([2 / 3, 4 / 3, 4 / 3 * 2])[None, :]), axis=1) < 0.1)
straight = np.mean(np.min(np.abs(gaps[:, None] - np.array([0.5, 1, 2])[None, :]), axis=1) < 0.1)
print(f"gaps near triplet values (2/3, 4/3, 8/3 beats): {trip:.0%}; near straight (1/2, 1, 2): {straight:.0%}")

# slide
f0, voiced, prob = librosa.pyin(bass, fmin=30, fmax=400, sr=SR, hop_length=HOP, frame_length=4096)
midi = librosa.hz_to_midi(np.where(voiced & (prob > 0.3), f0, np.nan))
t = START + np.arange(len(midi)) * HOP / SR
d = np.diff(midi) / (HOP / SR)
glides = []
i = 0
while i < len(d):
    if np.isfinite(d[i]) and abs(d[i]) > 6:  # moving > 6 semitones/s
        j = i
        while j < len(d) and np.isfinite(d[j]) and abs(d[j]) > 3 and np.sign(d[j]) == np.sign(d[i]):
            j += 1
        span = midi[j] - midi[i]
        if abs(span) >= 3:
            glides.append((t[i], (j - i) * HOP / SR, midi[i], midi[j]))
        i = j + 1
    else:
        i += 1
for g in glides[:10]:
    a, b = int(round(g[2])), int(round(g[3]))
    print(f"glide at {g[0]:.2f}s over {g[1] * 1000:.0f} ms: {NAMES[a % 12]}{a // 12 - 1} -> {NAMES[b % 12]}{b // 12 - 1} "
          f"({g[3] - g[2]:+.1f} semitones)")
ok = midi[np.isfinite(midi)]
lo, hi = np.percentile(ok, 2) - 2, np.percentile(ok, 98) + 2
fig, ax = plt.subplots(figsize=(18, 6))
ax.plot(t, midi, color="crimson", lw=1.4)
for b in beats:
    ax.axvline(START + b, color="tab:blue", lw=0.5, alpha=0.5)
for o in on:
    ax.axvline(START + o, color="k", lw=0.5, alpha=0.3, ymax=0.08)
ticks = np.arange(int(lo), int(hi) + 1)
ax.set_yticks(ticks)
ax.set_yticklabels([f"{NAMES[m % 12]}{m // 12 - 1}" for m in ticks], fontsize=7)
ax.set_ylim(lo, hi)
ax.grid(axis="y", alpha=0.25)
ax.set_title("Hole 0:06-0:34: bass pitch (red), beats (blue), note onsets (black ticks)")
OUT.mkdir(parents=True, exist_ok=True)
fig.tight_layout()
fig.savefig(OUT / "hole-bass-contour.png", dpi=80)
plt.close(fig)

# tone
rig = (sf.read(STEMS / "bass.wav")[0] + sf.read(STEMS / "other.wav")[0]).mean(axis=1)
sr0 = sf.info(STEMS / "bass.wav").samplerate
rig = rig[int(START * sr0):int(END * sr0)]
step3 = ROOT / "renders" / "08-kerr-rig" / "simple"
compare({"ref Hole rig (bass+other)": (rig, sr0),
         "step2b-syncopated": load(step3 / "step2b-syncopated.wav"),
         "step3a-hotter": load(step3 / "step3a-hotter.wav")}, OUT / "hole-tone-compare.png")
