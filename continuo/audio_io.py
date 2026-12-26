"""Writing renders so that A/B comparisons are fair."""
import os
import threading
from pathlib import Path

import numpy as np
import soundfile as sf

from . import SR

TARGET_RMS_DBFS = -20.0
PEAK_CEILING_DBFS = -1.0


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-12))


def normalize(x: np.ndarray) -> np.ndarray:
    """Scale to a common RMS level so loudness doesn't bias a comparison.

    If that would push the peak over the ceiling, scale down to the ceiling instead,
    and the render is quieter than its siblings. The analysis report shows the RMS, so
    that case is visible.
    """
    rms = np.sqrt(np.mean(x**2))
    gain = 10 ** (TARGET_RMS_DBFS / 20) / max(rms, 1e-12)
    peak = np.max(np.abs(x)) * gain
    ceiling = 10 ** (PEAK_CEILING_DBFS / 20)
    if peak > ceiling:
        gain *= ceiling / peak
    return x * gain


def write_wav(path, x: np.ndarray, sr: int = SR, norm: bool = True) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if norm:
        x = normalize(x)
    sf.write(path, x.astype(np.float32), sr, subtype="PCM_24")
    return path


def read_wav(path):
    x, sr = sf.read(path, always_2d=False)
    if x.ndim == 2:
        x = x.mean(axis=1)
    return x, sr


def save_whole(file, x):
    """np.save, but the file only appears once it is complete, so that several programs can share the recordings."""
    part = file.with_name(f"{file.stem}.{os.getpid()}-{threading.get_ident()}.part")
    with open(part, "wb") as f:
        np.save(f, x)
    try:
        os.replace(part, file)
    except PermissionError:  # another program has just made the same one, and is reading it
        part.unlink()
        if not file.exists():
            raise
