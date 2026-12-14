"""Step 1: the simplest instrument, a pure sine (continuo.synth.sine). No overtones, no
envelope, no variation, no room, mono. Plays the shared material (material.py).

    .venv\\Scripts\\python projects\\23-build-up\\step1.py
"""
from pathlib import Path

from continuo import synth

from material import render_all

OUT = Path(__file__).resolve().parents[2] / "renders" / "23-build-up" / "step1"

if __name__ == "__main__":
    render_all({"sine": (synth.sine, {})}, OUT, "step1")
