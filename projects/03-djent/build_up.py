"""Build up from clean: one palm-muted power-chord phrase from a bridge humbucker,
then each type of distortion on top, one at a time. Single take, centred, same loudness.

    .venv\\Scripts\\python projects\\03-djent\\build_up.py
"""
import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import amp, clip_stage, eq, fuzz, guitar_cab, rms_normalize
from continuo.guitar import POWER_CHORD, djent_chain, render_take

from round1 import OUT

# Palm-muted chugs, then the chord left ringing open; again on frets 3 and 5.
PHRASE = ("0 0 0 0 0 0 0 0 >0 - - - - - - - "
          "3 3 3 3 5 5 5 5 >0 - - - - - - -")
BPM = 120

di = rms_normalize(render_take(PHRASE, BPM, chord=POWER_CHORD, seed=3))

STAGES = {
    "0-clean-di": lambda x: x,
    "1-clean-cab": lambda x: guitar_cab(x),
    "2-overdrive": lambda x: guitar_cab(eq(clip_stage(eq(x, ("highpass", 120, 0.7), ("peak", 750, 0.8, 6)), 18),
                                           ("lowpass", 5000, 0.7))),
    "3-fuzz": lambda x: guitar_cab(fuzz(x, gain_db=34, tone_hz=3000)),
    "4-high-gain-amp": lambda x: guitar_cab(amp(x, gain_db=42, tight_hz=100)),
    "5-boost-high-gain": lambda x: djent_chain(x),
}

if __name__ == "__main__":
    for name, stage in STAGES.items():
        y = stage(di)
        report(write_wav(OUT / "build-up" / f"{name}.wav", np.repeat(y[:, None], 2, axis=1)))
