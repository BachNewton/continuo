"""Round 3: close the gaps that measuring the references found (see README).

  1. Texture: the references' 0.5-4 kHz region is 3-15x more noise-like (flatness) than
     ours. Ours is still too clean and tonal: "texture too simple" in numbers.
  2. Bite: the Royal Blood rig has a presence peak around 2.5 kHz and real energy out to
     ~6 kHz. Our cabinets and tone controls cut everything above ~2 kHz.
  3. Lows: Royal Blood's low end sits at 60-120 Hz with almost nothing below 55 Hz.
     Muse's Survival goes much deeper. Two different flavours.

    .venv\\Scripts\\python projects\\02-bass-voice\\round3.py
"""
from dataclasses import replace

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.bass import FINGER
from continuo.bass import render_riff as render_di
from continuo.fx import amp, bass_cab, eq, fuzz, guitar_cab, rms_normalize

from render import BPM, OUT, RIFF
from round2 import SOURCE


def di(riff=RIFF, bpm=BPM, transpose=0, cents=0.0):
    src = replace(SOURCE, tuning=tuple(t + cents / 100 for t in SOURCE.tuning))
    return rms_normalize(render_di(riff, bpm, src, FINGER, transpose=transpose))


def octave_path(grit: bool, riff=RIFF, bpm=BPM):
    """The guitar-amp path, opened up for bite. With `grit`, a fuzz is stacked in front
    of the amp (dirt into dirt), and a second copy detuned by 14 cents runs alongside.
    Their slow beating is the movement a static tone lacks."""
    def one(cents):
        x = di(riff, bpm, transpose=12, cents=cents)
        if grit:
            x = rms_normalize(fuzz(x, gain_db=20, tone_hz=4000, bias=0.2))
        return guitar_cab(amp(x, gain_db=34, treble_db=0), top_hz=7500, presence_db=8)
    if not grit:
        return rms_normalize(one(0))
    return rms_normalize(one(+7) + 0.8 * one(-7))


def bite(grit=False, riff=RIFF, bpm=BPM):
    """Royal Blood direction: split rig, presence opened, lows tightened below 55 Hz."""
    low = bass_cab(rms_normalize(fuzz(di(riff, bpm), gain_db=18, tone_hz=2500)), top_hz=5000)
    mix = rms_normalize(low) + 0.85 * octave_path(grit, riff, bpm)
    return eq(mix, ("highpass", 55, 0.9), ("highpass", 55, 0.6))


def deep_grit(riff=RIFF, bpm=BPM):
    """Muse direction: full-depth clean sub under a stacked, opened-up fuzz."""
    x = di(riff, bpm)
    clean_lows = eq(x, ("lowpass", 160, 0.7), ("lowpass", 160, 0.7))
    dirty = amp(fuzz(x, gain_db=30, tone_hz=4000), gain_db=16, tight_hz=90, treble_db=0)
    dirty = bass_cab(rms_normalize(dirty), top_hz=6000)
    return bass_cab(0.9 * rms_normalize(clean_lows), top_hz=6000) + 0.9 * rms_normalize(dirty)


VARIANTS = {
    "r3-1-bite": bite,
    "r3-2-bite-grit": lambda **kw: bite(grit=True, **kw),
    "r3-3-deep-grit": deep_grit,
}

if __name__ == "__main__":
    for name, make in VARIANTS.items():
        report(write_wav(OUT / f"{name}.wav", make()))
