"""The riffs with the recorded Naked Drums kit instead of the synthesized one.

    .venv\\Scripts\\python projects\\02-bass-voice\\real_drums.py
"""
import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import rms_normalize
from continuo.kit import render_pattern

from render import OUT
from riffs import DRUMS, RIFFS
from round3 import VARIANTS


def mix(bass_mono, drums_st, drum_level=1.0):
    n = max(len(bass_mono), len(drums_st))
    bass = np.pad(rms_normalize(bass_mono), (0, n - len(bass_mono)))
    drums = np.pad(drums_st, ((0, n - len(drums_st)), (0, 0)))
    drums = drums * (0.1 * drum_level / max(np.sqrt(np.mean(drums**2)), 1e-12))
    return bass[:, None] + drums


if __name__ == "__main__":
    for riff_name in ("stomp", "pedal"):
        bpm, riff = RIFFS[riff_name]
        drums = render_pattern(DRUMS[riff_name], bpm)
        report(write_wav(OUT / "real-drums" / f"{riff_name}-drums-only.wav", drums))
        bass = VARIANTS["r3-1-bite"](riff=riff, bpm=bpm)
        report(write_wav(OUT / "real-drums" / f"{riff_name}-bite-drums.wav", mix(bass, drums)))
