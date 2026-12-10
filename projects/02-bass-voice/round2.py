"""Round 2: an organic source through a real distortion chain.

Round 1's synth voice was too electronic and its texture too simple. Hypothesis: the
texture of the Royal Blood / Muse tones comes from two things the synth lacked:
  1. a source that varies from note to note and cycle to cycle (the string model's
     finger/neck DI, which Kyle liked, with its stiffness turned down to avoid the pling)
  2. a chain in which filters sit between nonlinear stages, ending in a cabinet

    .venv\\Scripts\\python projects\\02-bass-voice\\round2.py
"""
from dataclasses import replace

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.bass import FINGER, Bass
from continuo.bass import render_riff as render_di
from continuo.fx import amp, bass_cab, eq, fuzz, guitar_cab, rms_normalize

from render import BPM, OUT, RIFF

# Finger, neck pickup, a third of the stiffness: less metallic ring for the fuzz to amplify.
SOURCE = replace(Bass(), inharmonicity=tuple(b / 3 for b in Bass().inharmonicity))


def di(transpose=0):
    return rms_normalize(render_di(RIFF, BPM, SOURCE, FINGER, transpose=transpose))


def fuzz_blend():
    """Fuzz bass: the fuzzed signal for growl, blended with the clean DI's low end so
    the weight survives (fuzz on its own goes thin and woolly in the lows)."""
    x = di()
    clean_lows = eq(x, ("lowpass", 160, 0.7), ("lowpass", 160, 0.7))
    dirty = rms_normalize(fuzz(x))
    return bass_cab(0.9 * rms_normalize(clean_lows) + 0.8 * dirty)


def split(low_fuzz: bool = False, gain_db: float = 24.0):
    """Split signal: a bass path into a bass cabinet, plus an octave-up path into a
    distorted guitar amp and cabinet. Together they read as bass and guitar at once."""
    x = di()
    low = fuzz(x, gain_db=18, tone_hz=1500) if low_fuzz else eq(x, ("lowpass", 2500, 0.7))
    low = bass_cab(rms_normalize(low))
    octave = guitar_cab(amp(di(transpose=12), gain_db=gain_db))
    return rms_normalize(low) + 0.75 * rms_normalize(octave)


VARIANTS = {
    "r2-1-fuzz-blend": fuzz_blend,
    "r2-2-split": split,
    "r2-3-split-heavy": lambda: split(low_fuzz=True, gain_db=34.0),
}

if __name__ == "__main__":
    for name, make in VARIANTS.items():
        report(write_wav(OUT / f"{name}.wav", make()))
