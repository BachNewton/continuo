"""Kyle's hunch: the real bass spectrum is "filled with all sorts of interesting overtones",
ours is simpler. Fine-resolution average spectra, 30 Hz-4 kHz: Survival's separated bass
vs our variant 5 (plain) and variant 8 (synth pedal).

    .venv\\Scripts\\python projects\\11-wolstenholme-rig\\overtones.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "11-wolstenholme-rig"
SRC = {
    "Survival bass (our separation)": ROOT / "references/stems/htdemucs/Survival - Muse/bass.wav",
    "ours: 5 plain (bass only)": OUT / "rigonly-5.wav",
    "ours: 8 synth pedal (bass only)": OUT / "rigonly-8.wav",
}

fig, axes = plt.subplots(len(SRC), 1, figsize=(16, 10), sharex=True)
for ax, (name, path) in zip(axes, SRC.items()):
    x, sr = sf.read(path)
    x = x.mean(axis=1) if x.ndim == 2 else x
    f, p = signal.welch(x[: 60 * sr], sr, nperseg=32768)
    m = (f > 30) & (f < 4000)
    db = 10 * np.log10(p[m] + 1e-20)
    ax.semilogx(f[m], db - db.max(), lw=0.8)
    ax.set_ylim(-80, 2)
    ax.set_ylabel("dB")
    ax.set_title(name)
    ax.grid(True, which="both", alpha=0.25)
axes[-1].set_xlabel("Hz")
fig.tight_layout()
fig.savefig(OUT / "overtones.png", dpi=80)
print(OUT / "overtones.png")
