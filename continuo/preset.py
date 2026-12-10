"""Presets saved by the browser instrument (gui/), for rendering offline.

A preset names a round-3 chain and its dial settings, in the chains' own parameter names:

    {"chain": "bite", "params": {"fuzz_gain_db": 24.0, "tight_hz": 150.0, ...}}

Parameters left out keep the chain's defaults, so an empty "params" is the stock chain.
`load` returns the chain name and the keyword arguments for it:

    chain, kwargs = preset.load("my-preset")
    x = round3.CHAINS[chain](riff=..., bpm=..., **kwargs)

projects/02-bass-voice/render_preset.py does exactly that.
"""
import json
from pathlib import Path

PRESETS = Path(__file__).resolve().parents[1] / "presets"
CHAINS = ("bite", "deep grit")


def path(name_or_path) -> Path:
    p = Path(name_or_path)
    if p.suffix == ".json" and p.exists():
        return p
    return PRESETS / f"{p.stem if p.suffix == '.json' else name_or_path}.json"


def kwargs(preset: dict) -> tuple[str, dict]:
    """(chain name, keyword arguments) from a preset dict."""
    chain = preset["chain"]
    if chain not in CHAINS:
        raise ValueError(f"unknown chain {chain!r}: expected one of {CHAINS}")
    return chain, {k: float(v) for k, v in preset.get("params", {}).items()}


def load(name_or_path) -> tuple[str, dict]:
    """(chain name, keyword arguments) from presets/<name>.json, or a path to one."""
    return kwargs(json.loads(path(name_or_path).read_text()))
