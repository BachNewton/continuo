"""Step 2: add overtones. Same sine-and-fades note as step 1, plus harmonics at fixed
levels (continuo.synth.harmonic). Three recipes, so the choice is by ear:

    a  soft     all harmonics, level 1/k^2, up to the 8th: round, flute/ocarina-like
    b  hollow   odd harmonics only (1, 3, 5...), level 1/k, up to the 15th: woody, reedy
    c  bright   all harmonics, level 1/k, up to the 16th: full, buzzy, brassy edge

    .venv\\Scripts\\python projects\\23-build-up\\step2.py
"""
from pathlib import Path

from continuo import synth

from material import render_all

OUT = Path(__file__).resolve().parents[2] / "renders" / "23-build-up" / "step2"

RECIPES = {
    "a-soft": [1 / k**2 for k in range(1, 9)],
    "b-hollow": [(1 / k if k % 2 else 0.0) for k in range(1, 16)],
    "c-bright": [1 / k for k in range(1, 17)],
}

if __name__ == "__main__":
    render_all({name: (synth.harmonic, {"amps": amps}) for name, amps in RECIPES.items()},
               OUT, "step2")
