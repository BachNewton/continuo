"""Round 1 of the djent guitar, on an original riff, compared with the reference riff.

    .venv\\Scripts\\python projects\\03-djent\\round1.py
"""
from pathlib import Path

import numpy as np
import soundfile as sf

from continuo import SR
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.compare import compare
from continuo.guitar import djent_chain, double_tracked, render_take

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "03-djent"
LEAD = ROOT / "references" / "Epic Games - Beyond the Flame (Lead).mp3"

# Original riff, drop C. Plain notes are palm-muted chugs on the low C; accents (">")
# ring open. The accents fall in groups of 3,3,3,3,4 across each bar, so they push
# against the 4/4 pulse and land back on the downbeat: djent's favourite trick, small.
BAR_A = ">0 0 0 >0 0 0 >1 0 0 >0 0 0 >3 - 0 0"
BAR_B = ">0 0 0 >0 0 0 >1 0 0 >0 0 0 >5 - >6 -"
BAR_C = ">0 0 0 >0 0 0 >1 0 0 >3 - - >A0 - - -"
RIFF = " ".join([BAR_A, BAR_B, BAR_A, BAR_C])
BPM = 180  # Kyle: the song is 90 bpm, felt double-time at 180

VARIANTS = {
    "djent-1-tight": lambda: double_tracked(RIFF, BPM),
    "djent-2-heavier": lambda: double_tracked(RIFF, BPM, gain_db=54.0, tight_hz=100.0),
    # One take, centred: to hear what double-tracking adds.
    "djent-3-single-take": lambda: np.repeat(djent_chain(render_take(RIFF, BPM, seed=1))[:, None], 2, axis=1),
}

if __name__ == "__main__":
    sounds = {}
    for name, make in VARIANTS.items():
        path = write_wav(OUT / f"{name}.wav", make())
        report(path)
        x, sr = sf.read(path)
        sounds[name] = (x.mean(axis=1), sr)
    ref, sr = sf.read(LEAD)
    sounds = {"ref Flame riff 1:40": (ref[int(100.05 * sr):int(110.6 * sr)].mean(axis=1), sr)} | sounds
    compare(sounds, OUT / "compare-djent-r1.png", "Beyond the Flame riff vs djent round 1")
