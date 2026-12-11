"""The Kerr rig favourites, rendered wide (mono bass amp in the centre, the guitar-amp
side voiced differently left and right): t15 on the technique riff, and the resonant
step 4c on the simple low-D riff.

    .venv\\Scripts\\python projects\\08-kerr-rig\\wide.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from simple import BPM as SIMPLE_BPM, RESONANT, RING, STEP3_DRUMS, resonate  # noqa: E402
from technique import BPM, DRUMS, RIFF, ROUND5  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "renders" / "08-kerr-rig" / "wide"


def with_drums(rig, drum_pattern, bpm, level=0.85):
    drums = render_pattern(drum_pattern, bpm)
    drums *= 0.1 / np.sqrt(np.mean(drums**2))
    rig = rig * 0.1 / np.sqrt(np.mean(rig**2))
    n = max(len(rig), len(drums))
    return np.pad(rig, ((0, n - len(rig)), (0, 0))) + level * np.pad(drums, ((0, n - len(drums)), (0, 0)))


if __name__ == "__main__":
    t15 = ROUND5["t15-plus-top-grit"]
    report(write_wav(OUT / "t15-wide.wav", with_drums(kerr_rig(RIFF, BPM, **t15, wide=True), DRUMS, BPM)))
    ring = " ".join([RING] * 4)
    step4c = resonate(kerr_rig(ring, SIMPLE_BPM, **RESONANT, wide=True), body=True)
    report(write_wav(OUT / "step4c-wide.wav", with_drums(step4c, STEP3_DRUMS, SIMPLE_BPM, 0.8)))
