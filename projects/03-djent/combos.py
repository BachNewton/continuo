"""Combinations of the build-up stages Kyle liked (clean cab, overdrive, fuzz, high-gain
amp). Order matters: each stage distorts what the previous one produced.

    .venv\\Scripts\\python projects\\03-djent\\combos.py
"""
import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import amp, clip_stage, eq, fuzz, guitar_cab, rms_normalize

from build_up import di
from round1 import OUT


def overdrive(x, gain_db=18):
    return eq(clip_stage(eq(x, ("highpass", 120, 0.7), ("peak", 750, 0.8, 6)), gain_db), ("lowpass", 5000, 0.7))


COMBOS = {
    # series: left to right
    "a-overdrive-into-amp": lambda x: guitar_cab(amp(rms_normalize(overdrive(x, 12)), gain_db=36, tight_hz=100)),
    "b-fuzz-into-amp": lambda x: guitar_cab(amp(rms_normalize(fuzz(x, gain_db=24, tone_hz=3000)), gain_db=30, tight_hz=100)),
    "c-overdrive-into-fuzz": lambda x: guitar_cab(fuzz(rms_normalize(overdrive(x, 12)), gain_db=28, tone_hz=3000)),
    # parallel: blended side by side
    "d-amp-plus-clean": lambda x: rms_normalize(guitar_cab(amp(x, gain_db=42, tight_hz=100)))
                                  + 0.6 * rms_normalize(guitar_cab(x)),
    "e-fuzz-plus-amp": lambda x: rms_normalize(guitar_cab(fuzz(x, gain_db=34, tone_hz=3000)))
                                 + rms_normalize(guitar_cab(amp(x, gain_db=42, tight_hz=100))),
}

if __name__ == "__main__":
    for name, make in COMBOS.items():
        y = make(di)
        report(write_wav(OUT / "build-up" / f"{name}.wav", np.repeat(y[:, None], 2, axis=1)))
