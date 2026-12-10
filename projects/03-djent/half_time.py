"""Half-time listening: our riff at 90 bpm, to pick out what's wrong between notes.

    .venv\\Scripts\\python projects\\03-djent\\half_time.py
"""
import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.guitar import djent_chain, double_tracked, render_take

from round1 import BPM, OUT, RIFF

HALF = BPM / 2

if __name__ == "__main__":
    report(write_wav(OUT / "half-ours-double.wav", double_tracked(RIFF, HALF)))
    single = djent_chain(render_take(RIFF, HALF, seed=1))
    report(write_wav(OUT / "half-ours-single.wav", np.repeat(single[:, None], 2, axis=1)))
