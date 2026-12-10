"""Zoom in on a moment: cut a clip from each stem and draw a detailed spectrogram.

    python -m continuo.zoom "<stem folder>" <start_s> <end_s> <out_dir>
    python -m continuo.zoom label=path [label=path ...] <start_s> <end_s> <out_dir>

The first form reads Demucs stems (bass, other, drums, vocals) from a folder. The second
takes any files, such as official stems. Writes <label>-<start>-<end>.wav for listening,
plus one PNG with a fine-grained spectrogram per file on a shared time axis.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy import signal

from .audio_io import read_wav

DEMUCS_STEMS = ("other", "bass", "drums", "vocals")


def zoom_files(files: dict, start, end, out_dir, mix_label=None):
    """files: {label: path}. With `mix_label`, also writes the sum of all files."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = f"{start:g}-{end:g}"
    fig, axes = plt.subplots(len(files), 1, figsize=(14, 3.2 * len(files)), sharex=True)
    axes = np.atleast_1d(axes)
    clips = []
    for ax, (label, path) in zip(axes, files.items()):
        x, sr = read_wav(path)
        clip = x[int(start * sr):int(end * sr)]
        clips.append(clip)
        sf.write(out_dir / f"{label}-{tag}.wav", clip.astype(np.float32), sr, subtype="PCM_24")
        f, t, s = signal.spectrogram(clip, sr, nperseg=2048, noverlap=1792)
        s_db = 10 * np.log10(np.maximum(s, 1e-20))
        vmax = s_db.max()
        ax.pcolormesh(t + start, f, s_db, vmin=vmax - 70, vmax=vmax, shading="auto", cmap="magma")
        ax.set_yscale("log")
        ax.set_ylim(40, 16000)
        ax.set_ylabel(f"{label}\nHz")
    if mix_label:
        n = min(len(c) for c in clips)
        mix = 0.7 * sum(c[:n] for c in clips)
        sf.write(out_dir / f"{mix_label}-{tag}.wav", mix.astype(np.float32), sr, subtype="PCM_24")
    axes[-1].set_xlabel("seconds")
    fig.tight_layout()
    fig.savefig(out_dir / f"zoom-{tag}.png", dpi=80)
    plt.close(fig)


def zoom(folder, start, end, out_dir):
    """Demucs stems, plus an `instruments` clip (bass + other): low-tuned guitars often
    land partly in the "bass" stem."""
    folder = Path(folder)
    zoom_files({s: folder / f"{s}.wav" for s in DEMUCS_STEMS}, start, end, out_dir)
    zoom_files({"bass": folder / "bass.wav", "other": folder / "other.wav"}, start, end,
               Path(out_dir) / "_instruments", mix_label="instruments")


if __name__ == "__main__":
    *srcs, start, end, out = sys.argv[1:]
    start, end = float(start), float(end)
    if len(srcs) == 1 and "=" not in srcs[0]:
        zoom(srcs[0], start, end, out)
    else:
        zoom_files(dict(s.split("=", 1) for s in srcs), start, end, out)
