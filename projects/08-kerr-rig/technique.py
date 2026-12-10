"""Kerr-style playing on the Kerr rig: open strings with hammer-ons and pull-offs off
them, syncopated accents, high-register fretted notes, and bends. Original riff, drop D.

Notation (continuo/riff.py parse_riff_ex): h/p = hammer-on/pull-off (no pick), b = bend
up a whole tone; string letters D A d g (d = D2, g = G2 string).

    .venv\\Scripts\\python projects\\08-kerr-rig\\technique.py
"""
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.drums import bars
from continuo.kerr import kerr_rig
from continuo.kit import render_pattern

OUT = Path(__file__).resolve().parents[2] / "renders" / "08-kerr-rig"
BPM = 110

BAR_A = ">d0 . hd3 pd0 >A0 . >g12 - g10 . d0 hd3 >bg12 - - ."
BAR_B = ">d0 . hd3 pd0 >A0 . >g14 - g12 . d0 hd5 >bg14 - - ."
BAR_C = ">0 . 0 . >d12 - hd14 - >bd15 - - - >0 . >A0 ."
RIFF = " ".join([BAR_A, BAR_B, BAR_A, BAR_C])

DRUMS = {
    "kick": bars(*["X . . . . . x . . . x . . . . ."] * 3, "X . x . . . . . . . . . X . X ."),
    "snare": bars(*[". . . . X . . . . . . . X . . ."] * 3, ". . . . X . . . X . . . . . . X"),
    "hat": bars(*["x . x . x . x . x . x . x . x ."] * 4),
    "crash": bars("X . . . . . . . . . . . . . . .", ". " * 16,
                  "X . . . . . . . . . . . . . . .", ". " * 16),
}

VARIANTS = {
    "t1-perfect-octave": dict(octave="perfect"),
    "t2-pog-octave": dict(octave="pog"),
    "t3-pog-plus-fuzz": dict(octave="pog", guitar_fuzz=True),
}

# Round 2 (Kyle: 1 best; 2 and 3 held back by a metallic, wobbly ringing: the
# phase-vocoder octave).
ROUND2 = {
    "t4-perfect-plus-fuzz": dict(octave="perfect", guitar_fuzz=True),
    "t5-pog-smooth": dict(octave="pog-smooth"),
    "t6-analog-octave": dict(octave="analog"),
}

# Round 3 (Kyle: t4-t6 best so far; t6 has a deep sound. Kerr's iconic sound is deep,
# rich, layered real low: you feel it in your chest). All on t6's analog octave.
ROUND3 = {
    "t7-sub-octave": dict(octave="analog", sub_octave=0.8),
    "t8-heavy-bass-amp": dict(octave="analog", heavy_bass=True),
    "t9-sub-plus-heavy": dict(octave="analog", sub_octave=0.8, heavy_bass=True),
}

# Round 4 (Kyle: t4 is a good sound but needs more texture, more fullness, "even more
# added"; t5 sounds like two guitars at once; t6 is deep). Rig alone, sub + heavy bass
# adds ~+5 dB at 30-60 Hz and +3 dB at 60-120 Hz (drums mask it in the mix).
T4 = dict(octave="perfect", guitar_fuzz=True)
ROUND4 = {
    "t10-t4-deep": dict(T4, sub_octave=1.0, heavy_bass=True),
    "t11-t4-layered": dict(T4, second_amp="analog"),
    "t12-t4-layered-deep": dict(T4, second_amp="analog", sub_octave=1.0, heavy_bass=True),
}

# Round 5 (Kyle: the higher end needs work, it's too clean). On t12.
T12 = dict(ROUND4["t12-t4-layered-deep"])
ROUND5 = {
    "t13-hotter-amps": dict(T12, guitar_gain=42.0, second_gain=46.0),
    "t14-hotter-brighter-fuzz": dict(T12, guitar_gain=42.0, second_gain=46.0, fuzz_gain=36.0, fuzz_tone=5500.0),
    "t15-plus-top-grit": dict(T12, guitar_gain=42.0, second_gain=46.0, fuzz_gain=36.0, fuzz_tone=5500.0,
                              top_grit=0.5),
}

if __name__ == "__main__":
    import sys
    if "r5" in sys.argv:
        VARIANTS = ROUND5
    if "r2" in sys.argv:
        VARIANTS = ROUND2
    if "r3" in sys.argv:
        VARIANTS = ROUND3
    if "r4" in sys.argv:
        VARIANTS = ROUND4
    drums = render_pattern(DRUMS, BPM)
    drums *= 0.1 / np.sqrt(np.mean(drums**2))
    for name, kw in VARIANTS.items():
        rig = kerr_rig(RIFF, BPM, **kw)
        rig *= 0.1 / np.sqrt(np.mean(rig**2))
        n = max(len(rig), len(drums))
        mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.85 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
        report(write_wav(OUT / f"{name}.wav", mix))
