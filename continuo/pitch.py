"""Vocal pitch tracking with CREPE (torchcrepe): a neural tracker trained on voice. Its
Viterbi decoding prefers smooth melodies, so it doesn't invent octave leaps the way
pYIN did on Chino's breathy, reverberant vocal.

    track(audio, sr) -> (times_s, f0_hz, periodicity, level)
"""
import numpy as np
import torch
import torchcrepe
from scipy.signal import medfilt, resample_poly

CREPE_SR = 16000
HOP_S = 0.01


def track(x: np.ndarray, sr: int, fmin: float = 80.0, fmax: float = 800.0, model: str = "full"):
    if x.ndim == 2:
        x = x.mean(axis=1)
    g = np.gcd(sr, CREPE_SR)
    y = resample_poly(x, CREPE_SR // g, sr // g).astype(np.float32)
    audio = torch.from_numpy(y)[None, :]
    hop = int(CREPE_SR * HOP_S)
    f0, per = torchcrepe.predict(audio, CREPE_SR, hop, fmin, fmax, model, batch_size=512,
                                 device="cpu", decoder=torchcrepe.decode.viterbi,
                                 return_periodicity=True)
    f0 = f0[0].numpy()
    per = medfilt(per[0].numpy(), 3)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(y, (512, 512)), 1024)[::hop][: len(f0)]
    level = np.sqrt(np.mean(frames**2, axis=1))
    t = np.arange(len(f0)) * HOP_S
    return t, f0, per, level


def sung_mask(per, level, per_min: float = 0.2, below_db: float = 30.0):
    """Frames that are sung: periodic enough, and within `below_db` of the loud end."""
    ldb = 20 * np.log10(level + 1e-9)
    return (per > per_min) & (ldb > np.percentile(ldb, 95) - below_db)
