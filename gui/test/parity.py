"""Check the JS DSP (gui/dsp.js) against the Python it ports, numerically.

    .venv\\Scripts\\python gui\\test\\parity.py

Python renders reference signals into a temp folder; parity.mjs (Node) runs the JS
port on the same inputs and reports the error of each stage relative to its RMS.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_data as bd  # noqa: E402  (sets up the project paths)
from continuo.bass import FINGER, note, pickup_filter  # noqa: E402
from continuo.fx import amp, bass_cab, fuzz, guitar_cab  # noqa: E402


def save(folder, name, x):
    np.asarray(x, dtype=np.float64).tofile(folder / f"{name}.f64")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        # 1. single notes, string model + pickup: (string, fret, velocity, held seconds)
        notes = [(0, 0, 0.9, 0.5), (1, 3, 0.6, 0.3), (0, 12, 1.0, 0.4), (3, 7, 0.78, 0.2)]
        for i, (s, f, v, dur) in enumerate(notes):
            save(d, f"note{i}", pickup_filter(note(bd.SOURCE, FINGER, s, f, v, dur, tail=0.3), bd.SOURCE))
        # 2. stages on a shared input: the reference riff's DI, normalized as round3 does
        x = bd.di_raw(bd.RIFF, bd.BPM, 0, FINGER.from_bridge)
        x = x * 0.1 / np.sqrt(np.mean(x**2))
        save(d, "di", x)
        save(d, "fuzz_bite", fuzz(x, gain_db=18, tone_hz=2500))
        save(d, "amp_bite", amp(x, gain_db=34, tight_hz=120, treble_db=0))
        save(d, "fuzz_amp_deep", amp(fuzz(x, gain_db=30, tone_hz=4000), gain_db=16, tight_hz=90, treble_db=0))
        save(d, "bass_cab", bass_cab(x, top_hz=5000))
        save(d, "guitar_cab", guitar_cab(x, top_hz=7500, presence_db=8))
        (d / "notes.json").write_text(json.dumps(notes))
        # 3. whole chains on the raw DI, with the gains Python applied on this riff
        for chain in bd.DIALS:
            p = bd.defaults(chain)
            y, g = bd.STAGES[chain](bd.RIFF, bd.BPM, p)
            save(d, f"chain_{chain}", y)
            (d / f"gains_{chain}.json").write_text(json.dumps(g))
        save(d, "di_raw", bd.di_raw(bd.RIFF, bd.BPM, 0, FINGER.from_bridge))
        save(d, "di8_raw", bd.di_raw(bd.RIFF, bd.BPM, 12, FINGER.from_bridge))
        r = subprocess.run(["node", str(HERE / "parity.mjs"), str(d)], capture_output=True, text=True)
        print(r.stdout, r.stderr)
        sys.exit(r.returncode)


if __name__ == "__main__":
    main()
