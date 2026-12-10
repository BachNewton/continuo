"""A preset saved untouched in the GUI must render exactly the stock round-3 chains.

    .venv\\Scripts\\python projects\\02-bass-voice\\test_preset.py

The GUI's defaults come from gui/data.json (exported from the round-3 signatures by
gui/build_data.py). This builds the preset the GUI saves with no dial moved, sends it
through JSON and continuo.preset, and checks the render is bit-identical to bite() and
deep_grit() called with no arguments.
"""
import json
from pathlib import Path

import numpy as np

from continuo import preset
from round3 import CHAINS

DATA = Path(__file__).resolve().parents[2] / "gui" / "data.json"


def main():
    data = json.loads(DATA.read_text())
    for chain, make in CHAINS.items():
        saved = json.loads(json.dumps({"chain": chain, "params": data["chains"][chain]["defaults"]}))
        name, kwargs = preset.kwargs(saved)
        assert name == chain
        assert np.array_equal(make(**kwargs), make()), f"{chain}: default preset render differs"
        print(f"ok  {chain}: default preset renders bit-identical to {make.__name__}()")
    assert preset.kwargs({"chain": "bite", "params": {}}) == ("bite", {})
    try:
        preset.kwargs({"chain": "bite + grit", "params": {}})
        raise AssertionError("unknown chain accepted")
    except ValueError:
        pass
    print("ok  preset loader")


if __name__ == "__main__":
    main()
