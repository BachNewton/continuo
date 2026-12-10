"""A synthesized drum kit designed for the qualities of nu-metal drums, not to copy a kit.

The qualities (Korn's David Silveria, Slipknot):
  kick   tight low end that gets out of the way fast, plus a hard beater "tick" around
         3-5 kHz so every hit cuts through distorted bass, even in fast double-kick runs
  snare  tuned high and ringy, a pitched "ping" over the wires; ghost notes carry the
         hip-hop-influenced groove between backbeats
  hats   crisp, metallic, with open-hat accents
  crash  a wash to mark sections

Each voice is a handful of synthesis ideas, named so we can tune them by ear:
  pitch sweep   a sine whose pitch falls fast: the thump of a kick or tom
  membrane modes  drums ring at inharmonic ratios (1 : 1.59 : 2.14 for a membrane)
  noise bands   filtered noise for snare wires and cymbal wash
  metal         square waves at clashing frequencies: the classic analog hat trick.
                Here metallic is the point (unlike the bass).

Patterns are text, one token per sixteenth, one line per voice:
    "X" accent   "x" normal   "g" ghost   "." rest
"""
from dataclasses import dataclass

import numpy as np
from scipy import signal

from . import SR

VELOCITY = {"X": 1.0, "x": 0.78, "g": 0.3}


@dataclass(frozen=True)
class Kit:
    kick_hz: float = 52.0          # where the kick's pitch settles
    kick_sweep_hz: float = 180.0   # where it starts
    kick_decay: float = 0.16       # seconds; short = tight
    kick_click: float = 0.6        # beater tick level
    snare_hz: float = 290.0        # fundamental of the shell ring; high = "ping"
    snare_ring: float = 0.07       # decay time of the pitched ring (1/e)
    snare_wires: float = 1.0       # level of the noise (wires)
    snare_wire_decay: float = 0.16
    hat_decay: float = 0.05
    open_hat_decay: float = 0.35
    hat_partials: int = 48         # inharmonic metal partials
    hat_lo_hz: float = 3000.0      # range they spread over: lower = darker, trashier
    hat_hi_hz: float = 14000.0
    hat_noise: float = 0.15        # air under the metal; too much = "noise machine"
    hat_seed: int = 7              # which set of partials: a different pair of hats
    crash_decay: float = 1.6


def _env(t, tau):
    return np.exp(-t / tau)


def _noise(n, rng):
    return rng.standard_normal(n)


def _band(x, lo, hi, sr=SR, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=sr, output="sos")
    return signal.sosfilt(sos, x)


def _hp(x, f, sr=SR, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=sr, output="sos"), x)


def kick(k: Kit, vel, rng, sr=SR):
    t = np.arange(int(0.6 * sr)) / sr
    f = k.kick_hz + (k.kick_sweep_hz - k.kick_hz) * np.exp(-t / 0.025)
    body = np.sin(2 * np.pi * np.cumsum(f) / sr) * _env(t, k.kick_decay)
    body = np.tanh(2.0 * body) / np.tanh(2.0)  # a little saturation: rounder, louder
    n = int(0.006 * sr)
    click = np.zeros_like(t)
    click[:n] = _band(_noise(n, rng), 2500, 7000) * _env(t[:n], 0.0012) * 4
    click[:n] += np.sin(2 * np.pi * 3800 * t[:n]) * _env(t[:n], 0.0015)
    return vel * (body + k.kick_click * vel * click)


def snare(k: Kit, vel, rng, sr=SR):
    t = np.arange(int(0.6 * sr)) / sr
    drop = 1 + 0.08 * np.exp(-t / 0.01)  # head stretches on impact: brief pitch rise
    shell = sum(a * np.sin(2 * np.pi * k.snare_hz * r * np.cumsum(drop) / sr)
                * _env(t, k.snare_ring / r)
                for r, a in [(1.0, 1.0), (1.59, 0.55), (2.14, 0.3)])
    wires = _band(_noise(len(t), rng), 1000, 9000) * _env(t, k.snare_wire_decay)
    crack = _hp(_noise(len(t), rng), 3000) * _env(t, 0.004) * 1.5
    # ghosts are softer *and* duller: fewer wires and crack relative to the shell
    return vel * (0.6 * shell + k.snare_wires * vel * wires + vel * crack)


_METAL_HZ = (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)  # clashing, non-harmonic


def _metal(n, sr=SR):
    t = np.arange(n) / sr
    return sum(np.sign(np.sin(2 * np.pi * f * 1.7 * t)) for f in _METAL_HZ)


def _hat_partials(k: Kit):
    """A fixed set of inharmonic partials: the 'identity' of this pair of hats.
    Seeded from the kit, so every hit is the same cymbal, struck differently."""
    r = np.random.default_rng(k.hat_seed)
    f = np.sort(np.exp(r.uniform(np.log(k.hat_lo_hz), np.log(k.hat_hi_hz), k.hat_partials)))
    a = r.uniform(0.4, 1.0, k.hat_partials)
    return f, a


def hat(k: Kit, vel, rng, open_=False, sr=SR):
    """Hi-hat as metal, not noise: many inharmonic partials ringing in the 3-14 kHz
    range (higher ones die faster), a short 'chick' on the attack, a little noise for
    air. Harder hits are brighter."""
    decay = k.open_hat_decay if open_ else k.hat_decay
    n = int((decay * 6 + 0.01) * sr)
    t = np.arange(n) / sr
    f, a = _hat_partials(k)
    f = f * (1 + rng.normal(0, 0.002, len(f)))  # each strike excites it a little differently
    tilt = (f / f[0]) ** (-(1.2 - vel))         # soft hits lose the top
    ph = rng.uniform(0, 2 * np.pi, len(f))
    metal = np.zeros(n)
    for fi, ai, ti, pi in zip(f, a * tilt, decay * (f[0] / f) ** 0.5, ph):
        metal += ai * np.sin(2 * np.pi * fi * t + pi) * _env(t, ti)
    metal /= np.sqrt(len(f))
    m = int(0.004 * sr)
    chick = np.zeros(n)
    chick[:m] = _band(_noise(m, rng), 2500, 9000) * _env(t[:m], 0.0012)
    air = _hp(_noise(n, rng), 6000) * _env(t, decay * 0.7) * k.hat_noise
    return vel * 0.6 * (metal + 1.2 * chick + air)


def crash(k: Kit, vel, rng, sr=SR):
    n = int(k.crash_decay * 4 * sr)
    t = np.arange(n) / sr
    x = _hp(0.2 * _metal(n) + _noise(n, rng), 3500, order=3)  # mostly wash; fixed metal tones ring "electronic"
    return vel * 0.45 * x * _env(t, k.crash_decay) * (1 - _env(t, 0.003))


VOICES = {
    "kick": kick,
    "snare": snare,
    "hat": hat,
    "open": lambda k, v, r: hat(k, v, r, open_=True),
    "crash": crash,
}
LEVELS = {"kick": 1.0, "snare": 0.75, "hat": 0.22, "open": 0.2, "crash": 0.18}


def render_pattern(pattern: dict, bpm: float, kit: Kit = Kit(), humanize: float = 1.0,
                   sr: int = SR, seed: int = 0) -> np.ndarray:
    """pattern: {voice: "X . x g ..."}; every line the same number of sixteenths.

    An open hat is choked by the next closed hat, as on a real hi-hat."""
    rng = np.random.default_rng(seed)
    step_s = 60.0 / bpm / 4
    steps = max(len(p.split()) for p in pattern.values())
    out = np.zeros(int((steps * step_s + 4) * sr))
    hat_steps = [i for i, tok in enumerate(pattern.get("hat", "").split()) if tok != "."]
    for voice, line in pattern.items():
        for i, tok in enumerate(line.split()):
            if tok == ".":
                continue
            vel = float(np.clip(VELOCITY[tok] * (1 + humanize * rng.normal(0, 0.05)), 0.1, 1.1))
            x = VOICES[voice](kit, vel, rng) * LEVELS[voice]
            if voice == "open":
                nxt = [h for h in hat_steps if h > i]
                if nxt:
                    x = x[: int((nxt[0] - i) * step_s * sr)]
            start = max(0, int((i * step_s + humanize * rng.normal(0, 0.002)) * sr))
            out[start:start + len(x)] += x[: len(out) - start]
    return out


def bars(*lines: str) -> str:
    """Join bar strings into one pattern line."""
    return " ".join(lines)
