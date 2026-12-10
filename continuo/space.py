"""Space: a small synthetic room, so sounds sit somewhere instead of in a vacuum.

Between fast notes, a dry signal drops to nothing; in a real recording the room keeps
a little of each note alive under the next. The impulse response here is a few early
reflections (walls close by) plus a short diffuse tail (filtered noise decaying
exponentially), different per channel so it widens a stereo image.
"""
import numpy as np
from scipy import signal

from . import SR


def room_ir(rt60: float = 0.35, early_ms=(4.1, 7.3, 11.9, 17.2, 23.5), seed: int = 0,
            sr: int = SR) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(rt60 * 1.2 * sr)
    t = np.arange(n) / sr
    ir = np.zeros(n)
    for i, ms in enumerate(early_ms):
        ir[int(ms / 1000 * sr)] += 0.6 * (0.8 ** i) * rng.choice([-1, 1])
    tail = rng.standard_normal(n) * np.exp(-6.91 * t / rt60) * np.minimum(t / 0.02, 1)
    sos = signal.butter(2, [200, 6000], btype="band", fs=sr, output="sos")
    ir += 0.25 * signal.sosfilt(sos, tail)
    return ir / np.sqrt(np.sum(ir**2))


def stereo(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 2 else np.repeat(x[:, None], 2, axis=1)


def delay(x: np.ndarray, time_s: float, feedback: float = 0.45, mix: float = 0.35,
          tone_hz: float = 3500.0, repeats: int = 12, sr: int = SR) -> np.ndarray:
    """Ping-pong echo: repeats alternate left and right, and each pass through the loop
    loses some top (like a tape or analog delay), so the echoes soften as they fade."""
    x = stereo(x)
    d = int(time_s * sr)
    out = np.pad(x, ((0, d * repeats), (0, 0)))
    tap = x.mean(axis=1)
    sos = signal.butter(1, tone_hz, btype="low", fs=sr, output="sos")
    for k in range(1, repeats + 1):
        tap = signal.sosfilt(sos, tap) * feedback
        out[k * d:k * d + len(tap), k % 2] += mix * tap / feedback  # echo k: mix * fb^(k-1)
    return out


def chorus(x: np.ndarray, depth_ms: float = 2.5, rate_hz: float = 0.6, mix: float = 0.4,
           base_ms: float = 12.0, sr: int = SR) -> np.ndarray:
    """A copy of the signal through a slowly wobbling short delay: the pitch sways a
    few cents, and against the dry signal that shimmers. Opposite phase per side widens it."""
    x = stereo(x)
    n = len(x)
    t = np.arange(n) / sr
    out = x.copy()
    for ch, ph in ((0, 0.0), (1, np.pi)):
        dl = (base_ms + depth_ms * np.sin(2 * np.pi * rate_hz * t + ph)) / 1000 * sr
        idx = np.arange(n) - dl
        i0 = np.clip(np.floor(idx).astype(int), 0, n - 1)
        frac = idx - np.floor(idx)
        src = x[:, ch]
        wet = (1 - frac) * src[i0] + frac * src[np.clip(i0 + 1, 0, n - 1)]
        out[:, ch] = src + mix * wet
    return out


def room(x: np.ndarray, mix: float = 0.2, rt60: float = 0.35, sr: int = SR) -> np.ndarray:
    """Add room to mono (n,) or stereo (n, 2). `mix` is the wet level relative to dry."""
    stereo = x.ndim == 2
    chans = x.T if stereo else x[None, :]
    out = []
    for c, ch in enumerate(chans):
        wet = signal.fftconvolve(ch, room_ir(rt60, seed=c, sr=sr))[: len(ch)]
        out.append(ch + mix * wet * np.sqrt(np.mean(ch**2)) / max(np.sqrt(np.mean(wet**2)), 1e-12))
    out = np.array(out)
    return out.T if stereo else out[0]
