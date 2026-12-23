"""A guitar rig from captures of real gear: DI -> Neural Amp Modeler amp -> cabinet IR.

    amp = load_amp("references/tone3000/diezel-vh4-tool/VH4 Amp Only NO TS.nam")
    y = cab(amp(di_at_level(di, -10)), load_ir("references/tone3000/.../EV MIX D.wav"))

NAM (Neural Amp Modeler) is a neural network trained on a real amp: the network learns the
amp's input-to-output behaviour from test signals, so gain staging, compression and the
way the distortion changes with how hard you play come from the real circuit. A cabinet
IR (impulse response) is the speaker cabinet and microphone recorded as one filter.

Captures and IRs come from TONE3000 (licence "T3K": we may publish what we render, but
never redistribute the files). They live in references/tone3000/, which git ignores.

Input level matters: a capture expects a guitar-level signal. A real DI peaks somewhere
around -12 to -6 dBFS; hotter drives the amp harder, exactly like playing harder.
"""
import json
from functools import lru_cache

import numpy as np
import soundfile as sf
import torch
from scipy.signal import oaconvolve, resample_poly

from . import SR


@lru_cache(maxsize=8)
def _model(path: str):
    from nam.models import init_from_nam
    cfg = json.load(open(path))
    if cfg.get("architecture") == "SlimmableContainer":
        # NAM A2 files hold several sizes of the same WaveNet; take the full-size one.
        subs = cfg["config"]["submodels"]
        cfg = max(subs, key=lambda s: s["max_value"])["model"]
    if cfg.get("sample_rate", SR) != SR:
        raise ValueError(f"{path} is {cfg['sample_rate']} Hz; the workshop renders at {SR}")
    return init_from_nam(cfg).eval()


def load_amp(path):
    """Returns a function: mono DI (numpy) -> amp output (numpy, same length)."""
    model = _model(str(path))

    def run(x: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            return model(torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32))).numpy().astype(np.float64)
    return run


def load_ir(path) -> np.ndarray:
    ir, sr = sf.read(str(path))
    if ir.ndim > 1:
        ir = ir.mean(axis=1)
    if sr != SR:
        from math import gcd
        g = gcd(SR, sr)
        ir = resample_poly(ir, SR // g, sr // g)
    return ir / np.sqrt(np.sum(ir ** 2))     # unit energy: the IR shapes tone, not level


def cab(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    return oaconvolve(x, ir)[: len(x)]


def di_at_level(di: np.ndarray, peak_dbfs: float) -> np.ndarray:
    """Scale a DI so its peak sits at `peak_dbfs`: how hard the guitar hits the amp."""
    return di * (10 ** (peak_dbfs / 20) / (np.max(np.abs(di)) + 1e-12))
