"""Chino's vocal from Kyle's clean vocals-only Cherry Waves (no separation needed):
pitch curve plotted, then sung by our voice with every sung frame kept.

    .venv\\Scripts\\python projects\\07-voice\\cherry_waves.py [start end]
"""
import sys
from pathlib import Path

import librosa
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import medfilt

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.space import room
from continuo.vocal import Voice, sing_contour

ROOT = Path(__file__).resolve().parents[2]
SRC = next((ROOT / "references").glob("*Cherry Waves*"))
OUT = ROOT / "renders" / "07-voice" / "cherry-waves"
SR_A, HOP = 22050, 128
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

start, end = (float(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (14.0, 30.0)
voc, _ = librosa.load(SRC, sr=SR_A, mono=True, offset=start, duration=end - start)
from continuo.pitch import HOP_S, sung_mask, track  # noqa: E402

_, f0, per, level = track(voc, SR_A)
sung = sung_mask(per, level, per_min=0.0, below_db=50.0)  # isolated vocal: any sound is his voice
HOP_FRAME = HOP_S
print(f"CREPE: sung on {np.mean(sung):.0%} of frames")

OUT.mkdir(parents=True, exist_ok=True)
tag = f"{start:g}-{end:g}"
t = start + np.arange(len(f0)) * HOP_FRAME
midi = np.where(sung, librosa.hz_to_midi(f0), np.nan)
fig, ax = plt.subplots(figsize=(18, 6))
ax.plot(t, midi, color="crimson", lw=1.5)
lo, hi = np.nanpercentile(midi, 1) - 2, np.nanpercentile(midi, 99) + 2
ticks = np.arange(int(lo), int(hi) + 1)
ax.set_yticks(ticks)
ax.set_yticklabels([f"{NAMES[m % 12]}{m // 12 - 1}" for m in ticks], fontsize=7)
ax.set_ylim(lo, hi)
ax.grid(alpha=0.25)
ax.set_title(f"Cherry Waves {tag}s: Chino's pitch")
fig.tight_layout()
fig.savefig(OUT / f"crepe-contour-{tag}.png", dpi=80)
plt.close(fig)

write_wav(OUT / f"original-{tag}.wav", librosa.resample(voc, orig_sr=SR_A, target_sr=48000))
for name, v, vowel in (("firm-ah", Voice(breath=0.08, tilt=0.7), "a"),
                       ("firm-dark-oh", Voice(breath=0.08, tilt=1.1, formant_shift=0.95), "o")):
    dry = sing_contour(f0, sung, level, HOP_FRAME, vowel=vowel, v=v)
    report(write_wav(OUT / f"crepe2-{name}-{tag}.wav", room(np.stack([dry, dry], axis=1), mix=0.25, rt60=1.0)))
