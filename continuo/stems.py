"""Find where a separated stem is exposed: per-window levels of every stem.

    python -m continuo.stems "references/stems/htdemucs/<song>" [seconds] [window]

Prints the level (dBFS) of each stem per window, so an intro where the bass plays
alone or nearly alone stands out.
"""
import sys
from pathlib import Path

import numpy as np

from .audio_io import db, read_wav

STEMS = ("bass", "other", "drums", "vocals")


def levels(folder, seconds=60, window=2.0):
    st = {k: read_wav(Path(folder) / f"{k}.wav") for k in STEMS}
    print("   s" + "".join(k.rjust(8) for k in STEMS))
    for s in np.arange(0, seconds, window):
        row = []
        for x, sr in st.values():
            seg = x[int(s * sr):int((s + window) * sr)]
            row.append(db(np.sqrt(np.mean(seg**2))) if len(seg) else -120.0)
        print(f"{s:4.0f}" + "".join(f"{v:8.1f}" for v in row))


if __name__ == "__main__":
    args = sys.argv[1:]
    levels(args[0], *(float(a) for a in args[1:]))
