"""Export what the browser instrument needs from the Python code into gui/data.json.

    .venv\\Scripts\\python gui\\build_data.py

Run it again after changing a round-3 chain, a riff or the drum kit. It exports:

  defaults     each chain's dial parameters, read from the round-3 function signatures
  gains        the level at every point where the Python chain calls rms_normalize
  curves       how those levels move as each dial turns (see below)
  riffs/drums  the riffs, drum patterns and kit constants, so JS doesn't copy them by hand

Why gains: the Python chains rms-normalize between stages, over the whole render. A
real-time chain can't see the whole render, so it uses fixed gains instead: the ones
Python applied, averaged (geometrically) over the four riffs. How hard the fuzz is driven
then matches the offline renders.

Why curves: in Python, turning a dial changes a stage's output level and the next
rms_normalize cancels it; a render's loudness stays the same. The curves record those
normalizing gains as each dial moves alone (others at default) on the reference riff, so
the GUI can cancel the same level changes. Dials combine as a product, an approximation.
"""
import inspect
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "projects" / "02-bass-voice"))

from continuo import SR  # noqa: E402
from continuo.bass import FINGER, INCH  # noqa: E402
from continuo.bass import render_riff as render_di  # noqa: E402
from continuo.drums import LEVELS, VELOCITY, Kit, _hat_partials, render_pattern  # noqa: E402
from continuo.fx import amp, bass_cab, eq, fuzz, guitar_cab  # noqa: E402
from continuo.riff import parse_riff  # noqa: E402

import round3  # noqa: E402
from render import BPM, RIFF  # noqa: E402
from riffs import DRUMS, RIFFS  # noqa: E402
from round2 import SOURCE  # noqa: E402

OUT = Path(__file__).resolve().parent / "data.json"

DIALS = {
    "bite": ["from_bridge", "fuzz_gain_db", "amp_gain_db", "tight_hz", "presence_db",
             "octave_level", "cab_top_hz"],
    "deep grit": ["from_bridge", "fuzz_gain_db", "amp_gain_db", "tight_hz", "treble_db",
                  "clean_level", "cab_top_hz"],
}

# Dial ranges. Each grid includes the chain's default, so a curve is exactly 1 there.
GRIDS = {
    "from_bridge": [x * INCH for x in (1.5, 2.5, 4.0, 6.0, 8.0, 11.0, 15.0)],
    "fuzz_gain_db": [0, 6, 12, 18, 24, 30, 36, 42, 48],
    "amp_gain_db": [0, 8, 16, 24, 34, 40, 48],
    "tight_hz": [20, 40, 60, 90, 120, 180, 260, 400],
    "presence_db": [-12, -6, 0, 4, 8, 12, 15],
    "treble_db": [-12, -6, -3, 0, 3, 6, 12],
    "cab_top_hz": [1500, 2500, 3500, 5000, 6000, 8000, 10000],
    "octave_level": [0, 0.25, 0.5, 0.85, 1.0, 1.4, 2.0],
    "clean_level": [0, 0.25, 0.5, 0.9, 1.0, 1.4, 2.0],
}

CAL_RIFFS = {"reference": (BPM, RIFF), **RIFFS}


def defaults(chain):
    sig = inspect.signature(round3.CHAINS[chain])
    return {k: float(sig.parameters[k].default) for k in DIALS[chain]}


def rms(x):
    return float(np.sqrt(np.mean(x**2)))


def norm(x, gains, key, level=0.1):
    """rms_normalize, recording the gain it applied (same arithmetic, so bit-identical)."""
    r = max(np.sqrt(np.mean(x**2)), 1e-12)
    gains[key] = level / r
    return x * level / r


_di_cache = {}


def di_raw(riff, bpm, transpose, from_bridge):
    key = (riff, bpm, transpose, from_bridge)
    if key not in _di_cache:
        src = replace(SOURCE, tuning=tuple(t + 0.0 / 100 for t in SOURCE.tuning))
        _di_cache[key] = render_di(riff, bpm, src, replace(FINGER, from_bridge=from_bridge),
                                   transpose=transpose)
    return _di_cache[key]


def bite_stages(riff, bpm, p):
    g = {}
    x = norm(di_raw(riff, bpm, 0, p["from_bridge"]), g, "di")
    low = bass_cab(norm(fuzz(x, gain_db=p["fuzz_gain_db"], tone_hz=2500), g, "fuzz"),
                   top_hz=p["cab_top_hz"])
    x8 = norm(di_raw(riff, bpm, 12, p["from_bridge"]), g, "di8")
    o = amp(x8, gain_db=p["amp_gain_db"], tight_hz=p["tight_hz"], treble_db=0)
    o = norm(guitar_cab(o, top_hz=7500, presence_db=p["presence_db"]), g, "oct")
    mix = norm(low, g, "low") + p["octave_level"] * o
    return eq(mix, ("highpass", 55, 0.9), ("highpass", 55, 0.6)), g


def deep_stages(riff, bpm, p):
    g = {}
    x = norm(di_raw(riff, bpm, 0, p["from_bridge"]), g, "di")
    clean = eq(x, ("lowpass", 160, 0.7), ("lowpass", 160, 0.7))
    dirty = amp(fuzz(x, gain_db=p["fuzz_gain_db"], tone_hz=4000), gain_db=p["amp_gain_db"],
                tight_hz=p["tight_hz"], treble_db=p["treble_db"])
    dirty = bass_cab(norm(dirty, g, "dirty"), top_hz=p["cab_top_hz"])
    out = (bass_cab(p["clean_level"] * norm(clean, g, "clean"), top_hz=p["cab_top_hz"])
           + 0.9 * norm(dirty, g, "dirty2"))
    return out, g


STAGES = {"bite": bite_stages, "deep grit": deep_stages}


def loop_len(riff, bpm):
    return int(round(len(riff.split()) * 60.0 / bpm / 4 * SR))


def folded(x, n):
    """The steady state of x played as a loop of n samples: tails wrap into the start."""
    y = np.zeros(n)
    for i in range(0, len(x), n):
        seg = x[i:i + n]
        y[:len(seg)] += seg
    return y


def gmean(v):
    return float(np.exp(np.mean(np.log(v))))


def build_chain(chain):
    d = defaults(chain)
    run = STAGES[chain]
    per_riff, out_loop, bass_loops = {}, [], {}
    for name, (bpm, riff) in CAL_RIFFS.items():
        y, g = run(riff, bpm, d)
        if name == "reference":
            ref = round3.CHAINS[chain](riff=riff, bpm=bpm)
            assert np.array_equal(y, ref), f"{chain}: replica differs from round3"
        per_riff[name] = g
        loop = folded(y, loop_len(riff, bpm))
        out_loop.append(0.1 / rms(loop))
        bass_loops[name] = loop
    gains = {k: gmean([g[k] for g in per_riff.values()]) for k in per_riff["reference"]}
    gains["out"] = gmean(out_loop)
    spread = {k: float(20 * np.log10(max(g[k] for g in per_riff.values())
                                     / min(g[k] for g in per_riff.values())))
              for k in per_riff["reference"]}
    print(f"{chain}: per-riff gain spread (dB)", {k: round(v, 2) for k, v in spread.items()})

    # Dial curves on the reference riff: every normalizing gain, plus the final one.
    bpm, riff = CAL_RIFFS["reference"]
    y0, g0 = run(riff, bpm, d)
    g0["out"] = 0.1 / rms(y0)
    curves = {}
    for dial in DIALS[chain]:
        grid = sorted(set(GRIDS[dial]) | {d[dial]})
        rows = []
        for v in grid:
            y, g = run(riff, bpm, {**d, dial: v})
            g["out"] = 0.1 / rms(y)
            rows.append({k: g[k] / g0[k] for k in g0})
        stages = {k: [r[k] for r in rows] for k in g0
                  if max(abs(20 * np.log10(r[k])) for r in rows) > 0.01}
        curves[dial] = {"grid": grid, "stages": stages}
        print(f"  {dial}: " + ", ".join(
            f"{k} {20 * np.log10(min(s)):+.1f}..{20 * np.log10(max(s)):+.1f} dB"
            for k, s in stages.items()))
    return {"defaults": d, "gains": gains, "curves": curves}, bass_loops


def sos(order, f, btype):
    return signal.butter(order, f, btype=btype, fs=SR, output="sos").tolist()


def drums_data(bass_loops_by_chain):
    """Kit constants, plus a drum level per riff that reproduces riffs.py's balance
    (drums at 0.9x the bass RMS over whole renders), measured as looped steady state."""
    kit = Kit()
    f, a = _hat_partials(kit)
    levels = {}
    for name, (bpm, riff) in RIFFS.items():
        n = loop_len(riff, bpm)
        drums = render_pattern(DRUMS[name], bpm)
        d_loop = folded(drums, n)
        ratios = []
        for chain, loops in bass_loops_by_chain.items():
            y, _ = STAGES[chain](riff, bpm, defaults(chain))
            bass_n = y * 0.1 / rms(y)            # with_drums: rms_normalize(bass)
            drums_n = drums * 0.09 / rms(drums)  # and rms_normalize(drums, 0.1 * 0.9)
            ratios.append(rms(folded(drums_n, n)) / rms(folded(bass_n, n)))
        # GUI drums: raw kit output x level, bass sits at 0.1 RMS in the loop.
        levels[name] = 0.1 * gmean(ratios) / rms(d_loop)
    return {
        "kit": {k: getattr(kit, k) for k in kit.__dataclass_fields__},
        "hat_partials": {"f": f.tolist(), "a": a.tolist()},
        "levels": LEVELS,
        "velocity": VELOCITY,
        "sos": {
            "kick_click": sos(2, [2500, 7000], "band"),
            "snare_wires": sos(2, [1000, 9000], "band"),
            "snare_crack": sos(2, 3000, "high"),
            "hat_chick": sos(2, [2500, 9000], "band"),
            "hat_air": sos(2, 6000, "high"),
            "crash": sos(3, 3500, "high"),
        },
        "patterns": DRUMS,
        "gain": levels,
    }


def main():
    chains, loops = {}, {}
    for chain in DIALS:
        chains[chain], loops[chain] = build_chain(chain)
    riffs = {}
    for name, (bpm, text) in RIFFS.items():
        events, steps = parse_riff(text)
        riffs[name] = {"bpm": bpm, "text": text, "steps": steps}
    data = {
        "sr": SR,
        "source": {
            "scale": SOURCE.scale, "tuning": list(SOURCE.tuning),
            "inharmonicity": list(SOURCE.inharmonicity), "sustain_t60": list(SOURCE.sustain_t60),
            "pickup_from_bridge": SOURCE.pickup_from_bridge, "pickup_width": SOURCE.pickup_width,
            "pickup_resonance_hz": SOURCE.pickup_resonance_hz, "pickup_q": SOURCE.pickup_q,
            "max_partial_hz": SOURCE.max_partial_hz,
        },
        "pluck": {k: getattr(FINGER, k) for k in FINGER.__dataclass_fields__},
        "chains": chains,
        "riffs": riffs,
        "drums": drums_data(loops),
    }
    OUT.write_text(json.dumps(data, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
