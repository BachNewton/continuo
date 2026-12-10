"""Round 2: why does the pick + bridge render (riff-pick-bridge) fall short?

Each variant changes one thing from that render, so the ear can say which part is wrong.

    .venv\\Scripts\\python projects\\01-synth-bass-di\\diagnose_pick.py
"""
from dataclasses import replace

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.bass import INCH, PICK, render_riff

from render import BAR_A, BAR_B, BPM, BRIDGE, NECK, OUT

RIFF = " ".join([BAR_A, BAR_B])  # two bars is enough to judge

VARIANTS = {
    "pick-0-as-before": (BRIDGE, PICK),
    # The original click measured -50 dB under the note: inaudible. Test a real one.
    "pick-1-audible-click": (BRIDGE, replace(PICK, click=4.0)),
    "pick-2-softer-pick": (BRIDGE, replace(PICK, hardness_hz=2200.0, width=0.15 * INCH)),
    "pick-3-picked-further-up": (BRIDGE, replace(PICK, from_bridge=6.0 * INCH)),
    "pick-4-neck-pickup": (NECK, PICK),
}

if __name__ == "__main__":
    for name, (bass, pluck) in VARIANTS.items():
        report(write_wav(OUT / f"{name}.wav", render_riff(RIFF, BPM, bass, pluck)))
