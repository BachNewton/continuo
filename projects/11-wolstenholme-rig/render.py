"""Chris Wolstenholme's reported Survival-era bass setup (continuo/wolstenholme.py) on a
simple low-E riff with drums, measured against the Survival bass stem.

    .venv\\Scripts\\python projects\\11-wolstenholme-rig\\render.py
"""
from pathlib import Path

import numpy as np
import soundfile as sf

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.compare import compare, load
from continuo.drums import bars
from continuo.kit import render_pattern
from continuo.wolstenholme import wolstenholme_rig

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "11-wolstenholme-rig"
SURVIVAL = ROOT / "references" / "stems" / "htdemucs" / "Survival - Muse" / "bass.wav"
BPM = 120

# Simple: driving eighths on the open low E, a lift on the last beat of every other bar.
BAR_A = ">0 . 0 . >0 . 0 . >0 . 0 . >0 . 0 ."
BAR_B = ">0 . 0 . >0 . 0 . >0 . 0 . >3 . 5 ."
RIFF = " ".join([BAR_A, BAR_B] * 2)
DRUMS = {
    "kick": bars(*["X . . . X . . . X . . . X . . ."] * 4),
    "snare": bars(*[". . . . X . . . . . . . X . . ."] * 4),
    "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
}

VARIANTS = {
    "1-fingers": dict(),
    "2-pick-brighter-muff": dict(pick=True, muff_tone=0.8),
    "3-more-fuzz": dict(dirty=1.3),
    # tuned to the measured stem: bigger clean bottom, darker and quieter fuzz on top
    "4-tuned-to-survival": dict(dirty=0.45, muff_tone=0.2, dirty_top_hz=1600, sub_db=5),
}

# Round 2 (Kyle: 4 sounds best but needs more; the riff sucks, make it Muse-like; still
# not enough character, still electronic). Original riff in a Muse manner: relentless
# sixteenths, an E pedal jumping its octave, chromatic passing notes, and a
# Baroque-style descending sequence to turn the phrase. Standard tuning (strings D A d g
# in the notation are E A D G here).
MUSE_BPM = 116
M1 = ">0 0 12 0 0 12 0 0 >A5 0 12 0 0 12 0 0"
M2 = ">0 0 12 0 0 12 0 0 >3 0 12 0 >2 0 12 0"
M4 = ">0 0 12 0 >A3 A3 A2 A2 >A0 A0 7 7 >5 5 3 2"
MUSE_RIFF = " ".join([M1, M2, M1, M4])
MUSE_DRUMS = {
    "kick": bars(*["X . . . . . . . X . x . . . . ."] * 3, "X . . . X . . . X . . . X . X ."),
    "snare": bars(*[". . . . X . . . . . . . X . . ."] * 4),
    "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
    "crash": bars("X . . . . . . . . . . . . . . .", ". " * 16, ". " * 16, ". " * 16),
}
TUNED = dict(dirty=0.45, muff_tone=0.2, dirty_top_hz=1600, sub_db=5)
ROUND2 = {
    "5-muse-riff": dict(TUNED),
    "6-muse-riff-character": dict(TUNED, character=1.0, humanize=1.8),
    "7-muse-riff-character-amp": dict(TUNED, character=1.0, humanize=1.8, amp_stage=True, dirty=0.6,
                                      dirty_top_hz=2500),
}

# Round 3 (Kyle: not fingers/pick/fret noise; "I think it's all FX").
ROUND3 = {
    "8-fx-synth-pedal": dict(TUNED, synth=0.9),
    "9-fx-envelope-filter": dict(TUNED, env_filter=True, dirty=0.8, dirty_top_hz=4000),
    "10-fx-octave-fuzz": dict(TUNED, octave_fuzz=0.7),
}

# Round 4 (Kyle: 8-10 good, right way of working; amps and FX. But still too simple, lost
# depth: "a Muse song over a bad speaker at a lower bitrate", missing the full range).
# The stem-matched darkness was a mistake (separation moves a bass's fuzz top into
# "other"): open the top end again, keep the sub, add width.
FULL = dict(dirty=0.8, muff_tone=0.6, sub_db=5, cab_top_hz=9000.0, presence_db=3.0)
ROUND4 = {
    "11-full-range-synth": dict(FULL, synth=0.6),
    "12-full-range-synth-wide": dict(FULL, synth=0.6, stereo=True),
    "13-full-wall": dict(FULL, synth=0.6, stereo=True, env_filter=True, octave_fuzz=0.5),
}

# Round 5 (Kyle: 12 and 13 good, the wide does magic; 11 too noisy; "still missing some
# depth, like an undertone"). On 12 with less fizz, three kinds of undertone:
#   sub-octave: a clean sine an octave below every note (felt more than heard)
#   drone: the key's root and fifth held underneath the riff, like an organ pedal
#   space: a big dark room on the wide dirt only, so it blooms behind the notes
CALM = dict(FULL, synth=0.6, stereo=True, presence_db=1.0, muff_tone=0.45)


def undertone(kind, rig):
    from scipy import signal as sg

    from continuo import SR
    from continuo.riff import parse_riff
    from continuo.space import room

    n = len(rig)
    t = np.arange(n) / SR
    if kind == "drone":  # E1 + B1, slow swell, an octave-and-fifth organ pedal
        d = np.sin(2 * np.pi * 41.2 * t) + 0.5 * np.sin(2 * np.pi * 61.7 * t) + 0.25 * np.sin(2 * np.pi * 82.4 * t)
        d *= np.minimum(t / 2.0, 1.0)
        layer = d / np.sqrt(np.mean(d**2)) * 0.5
        return rig + np.stack([layer, layer], axis=1) * np.sqrt(np.mean(rig**2))
    if kind == "sub-octave":  # a sine one octave below each riff note, gently enveloped
        events, _ = parse_riff(MUSE_RIFF)
        step = 60 / MUSE_BPM / 4
        layer = np.zeros(n)
        tuning = (28, 33, 38, 43)
        for s, ln, string, fret, _ in events:
            f = 440 * 2 ** ((tuning[string] + fret - 12 - 69) / 12)
            a, b = int(s * step * SR), min(int((s + ln) * step * SR), n)
            tt = np.arange(b - a) / SR
            layer[a:b] += np.sin(2 * np.pi * f * tt) * np.minimum(tt / 0.01, 1) * np.exp(-tt / 0.6)
        layer = sg.sosfilt(sg.butter(2, 25, btype="high", fs=SR, output="sos"), layer)
        layer = layer / np.sqrt(np.mean(layer**2)) * 0.6
        return rig + np.stack([layer, layer], axis=1) * np.sqrt(np.mean(rig**2))
    if kind == "space":
        side = (rig[:, 0] - rig[:, 1]) / 2
        mid = (rig[:, 0] + rig[:, 1]) / 2
        wet = room(np.stack([side, -side], axis=1), mix=0.9, rt60=2.2)
        return np.stack([mid + wet[:, 0], mid + wet[:, 1]], axis=1)
    raise ValueError(kind)


ROUND5 = {"14-calm-wide": None, "15-undertone-sub-octave": "sub-octave",
          "16-undertone-drone": "drone", "17-undertone-space": "space"}

if __name__ == "__main__":
    import sys
    if "r5" in sys.argv:
        drums = render_pattern(MUSE_DRUMS, MUSE_BPM)
        drums *= 0.1 / np.sqrt(np.mean(drums**2))
        base = wolstenholme_rig(MUSE_RIFF, MUSE_BPM, **CALM)
        for name, kind in ROUND5.items():
            rig = base if kind is None else undertone(kind, base)
            rig = rig * 0.1 / np.sqrt(np.mean(rig**2))
            n = max(len(rig), len(drums))
            mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.8 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
            report(write_wav(OUT / f"{name}.wav", mix))
        sys.exit()
    if "r4" in sys.argv:
        VARIANTS, RIFF, BPM, DRUMS = ROUND4, MUSE_RIFF, MUSE_BPM, MUSE_DRUMS
    if "r3" in sys.argv:
        VARIANTS, RIFF, BPM, DRUMS = ROUND3, MUSE_RIFF, MUSE_BPM, MUSE_DRUMS
    if "r2" in sys.argv:
        VARIANTS, RIFF, BPM, DRUMS = ROUND2, MUSE_RIFF, MUSE_BPM, MUSE_DRUMS
    drums = render_pattern(DRUMS, BPM)
    drums *= 0.1 / np.sqrt(np.mean(drums**2))
    ref, sr = sf.read(SURVIVAL)
    sounds = {"ref Survival bass stem": (ref.mean(axis=1), sr)}
    for name, kw in VARIANTS.items():
        rig = wolstenholme_rig(RIFF, BPM, **kw)
        sounds[name + " (rig only)"] = (rig.mean(axis=1), 48000)
        rig *= 0.1 / np.sqrt(np.mean(rig**2))
        n = max(len(rig), len(drums))
        mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.8 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
        report(write_wav(OUT / f"{name}.wav", mix))
    compare(sounds, OUT / "compare-survival.png")
