"""Royal Blood, "Hole in Your Heart": the chord progression from the audio. Kyle loves
the part where it drops to the flat 7.

Chroma of the non-drum, non-vocal stems (bass + other), one chord per beat by matching
major/minor triad templates, then merged into runs. The bass note (lowest strong pitch
class of the bass stem) is reported too, since a bass-led band's harmony lives there.

    .venv\\Scripts\\python projects\\09-royal-blood\\chords_hiyh.py
"""
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs" / "Royal Blood - Hole In Your Heart"
SR, HOP = 22050, 512
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def load(name):
    x, sr = sf.read(STEMS / f"{name}.wav")
    return librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)


bass, other, drums = load("bass"), load("other"), load("drums")
tempo, beats = librosa.beat.beat_track(y=drums, sr=SR, hop_length=HOP)
tempo = float(np.atleast_1d(tempo)[0])
chroma = librosa.feature.chroma_cqt(y=bass + other, sr=SR, hop_length=HOP)
bchroma = librosa.feature.chroma_cqt(y=bass, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C1"), n_octaves=3)
cs = librosa.util.sync(chroma, beats, aggregate=np.median)
bs = librosa.util.sync(bchroma, beats, aggregate=np.median)
bt = librosa.frames_to_time(np.concatenate([[0], beats]), sr=SR, hop_length=HOP)

templates, labels = [], []
for r in range(12):
    for q, iv in (("", (0, 4, 7)), ("m", (0, 3, 7))):
        t = np.zeros(12)
        t[[(r + i) % 12 for i in iv]] = 1
        templates.append(t / np.linalg.norm(t))
        labels.append(NAMES[r] + q)
T = np.array(templates)
chords = [labels[int(np.argmax(T @ (c / (np.linalg.norm(c) + 1e-9))))] for c in cs.T]
basses = [NAMES[int(np.argmax(b))] for b in bs.T]

# key: correlate the whole-song chroma with Krumhansl major/minor profiles
maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
prof = chroma.mean(axis=1)
scores = [(np.corrcoef(prof, np.roll(p, k))[0, 1], f"{NAMES[k]} {'major' if p is maj else 'minor'}")
          for p in (maj, mnr) for k in range(12)]
print(f"tempo ~{tempo:.0f} bpm; key estimate: {max(scores)[1]}")

# merge runs of identical (chord, bass)
runs = []
for i, (c, b) in enumerate(zip(chords, basses)):
    t = bt[min(i, len(bt) - 1)]
    if runs and runs[-1][1] == c and runs[-1][2] == b:
        runs[-1][3] += 1
    else:
        runs.append([t, c, b, 1])
print("time    chord  bass  beats")
for t, c, b, n in runs:
    if n >= 2:
        print(f"{int(t // 60)}:{t % 60:05.2f}  {c:5s}  {b:4s}  {n}")
