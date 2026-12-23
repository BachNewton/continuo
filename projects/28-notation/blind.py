"""Render the writers' pieces as blind pairs: <piece>-A.wav and <piece>-B.wav, one per
notation, in an order drawn at random. Which is which goes to key.json, unprinted: nobody,
Claude included, opens it until Kyle has picked.

    .venv\\Scripts\\python projects\\28-notation\\blind.py [piece ...]  render the pairs
    .venv\\Scripts\\python projects\\28-notation\\blind.py reveal       print the key
"""
import json
import random
import secrets
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from briefs import BRIEFS
from check import load, problems
from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import db_to_gain, lufs, match_lufs, true_peak

OUT = HERE.parents[1] / "renders" / HERE.name
KEY = HERE / "key.json"
METHODS = ("python", "shorthand")
LOUDNESS = -20


def main(names):
    key = json.loads(KEY.read_text()) if KEY.exists() else {}
    for name in set(BRIEFS) - set(key):
        key[name] = secrets.SystemRandom().sample(METHODS, 2)
        KEY.write_text(json.dumps(key, indent=1))
    for name in names:
        style = name.split("-")[0]
        pair = {}
        for letter, method in zip("AB", key[name]):
            piece = load(HERE / "writers" / f"{style}-{method}.py")[name]()
            if problems(name, piece):
                sys.exit(f"{name}: a writer's file fails check.py")
            random.seed(name)  # the sampler's own choice of takes
            pair[letter] = match_lufs(muse.use(piece).audio(), LOUDNESS)
        # both as loud as each other, and turned down together if either would clip
        down = min(0, -1 - max(true_peak(x) for x in pair.values()))
        for letter, x in pair.items():
            x = x * db_to_gain(down)
            assert np.isfinite(x).all()
            write_wav(OUT / f"{name}-{letter}.wav", x, norm=False)
            print(f"{name}-{letter}  {len(x) / SR:5.1f} s  {lufs(x):6.1f} LUFS  peak {true_peak(x):.2f}")


if __name__ == "__main__":
    if sys.argv[1:] == ["reveal"]:
        for name, order in json.loads(KEY.read_text()).items():
            print(name, dict(zip("AB", order)))
    else:
        main(sys.argv[1:] or list(BRIEFS))
