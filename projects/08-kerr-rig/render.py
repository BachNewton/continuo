"""Mike Kerr's reported rig, digitally (continuo/kerr.py), on the stomp riff with the
recorded drum kit.

    .venv\\Scripts\\python projects\\08-kerr-rig\\render.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "projects" / "02-bass-voice"))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from riffs import DRUMS, RIFFS  # noqa: E402

OUT = ROOT / "renders" / "08-kerr-rig"
BPM, RIFF = RIFFS["stomp"]

VARIANTS = {
    "1-perfect-octave": dict(octave="perfect"),
    "2-pog-octave": dict(octave="pog"),
    "3-pog-plus-fuzz": dict(octave="pog", guitar_fuzz=True),
}

if __name__ == "__main__":
    drums = render_pattern(DRUMS["stomp"], BPM)
    drums = drums * (0.1 / np.sqrt(np.mean(drums**2)))
    for name, kw in VARIANTS.items():
        rig = kerr_rig(RIFF, BPM, **kw)
        rig = rig * (0.1 / np.sqrt(np.mean(rig**2)))
        n = max(len(rig), len(drums))
        mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.9 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
        report(write_wav(OUT / f"{name}.wav", mix))
