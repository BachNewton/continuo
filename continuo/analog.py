"""Composer's synth instruments: plain, clear voices, or big analog stacks, each
standing where an orchestral instrument would without imitating one.

    from continuo.analog import Synth
    p.sounds["vn"] = Synth("ribbon-strings")   # that staff plays on it, in any Piece
    Synth("meadow-flute").note("d5", vel=90, dur=1.5)

Two families, named and described in analog_library.json:
    Sketchbook        one or two clean voices a note, a quick start, a soft decay
    Synth Orchestra   wide detuned stacks through a warm filter, slow to bloom

Ported from Novelty-World (src/projects/composer/synth/analog.ts and soft-kit.ts) and
checked against it sample by sample. How a note is made: a few oscillators, a hair out
of tune and drifting apart (thickness), into a four-pole low-pass that opens further
the harder the note is played (a harder note is brighter, not only louder). Two things
keep high notes from whining: above C6 a note loses top and level as it rises, and it
grows a soft body an octave or two below itself (`anchor`).
"""
import json
import math
from pathlib import Path

import numpy as np
from numba import njit

from . import SR
from .sampler import midi

LIBRARY = json.loads(Path(__file__).with_name("analog_library.json").read_text(encoding="utf8"))

BLOCK = 32
RETUNE = 4        # blocks between retunings: pitch moves slowly
HIGH = 84         # C6, where a thin sound turns into a whine
WAVES = {"saw": 0, "pulse": 1, "triangle": 2, "sine": 3}
STRENGTHS = 4     # touch is heard at this many steps, loudness at every one


class Synth:
    """One instrument, with the same note() as sampler.Instrument. `take` 0 or 1: two
    parts on the same sound get different waves, so a unison is two players."""

    def __init__(self, name, take=0):
        self.name, self.voice, self.take = name, LIBRARY[name], take
        self.title = self.voice["name"]  # what a score calls it

    @property
    def range(self):
        return tuple(self.voice["range"])

    def note(self, key, vel=80, dur=1.0, release=None):
        key, v = midi(key), float(np.clip(vel, 1, 127)) / 127
        strength = max(1, math.floor(v * STRENGTHS + 0.5)) / STRENGTHS
        fade = max(1, round((self.voice["release"] if release is None else release) * SR))
        held = round(dur * SR)
        x = tone(self.voice, key, strength, self.take, (held + fade) / SR)[:held + fade]
        if len(x) > held:
            x[held:] *= ((1 - np.arange(len(x) - held) / fade) ** 2)[:, None]
        return (x * v ** self.voice["dynamics"]).astype(np.float32)


def tone(voice, pitch, strength, take=0, seconds=1.0, sr=SR):
    """The raw tone as (n, 2), held for `seconds`, before velocity sets its level."""
    if voice.get("kind") == "soft-kit":
        return _hit(voice, pitch, strength, sr)
    f, amp = voice["filter"], voice["amp"]
    hz = 440 * 2 ** ((pitch - 69) / 12)
    rand = _random(pitch * 131 + math.floor(strength * 8 + 0.5) * 17 + take * 977 + voice["output"] * 4099 + 3)
    height = max(0, pitch - HIGH) / 12
    layers = [(l, 2 ** (-1.2 * height)) for l in voice["layers"]]
    anchor = voice.get("anchor", 0) * min(1, max(0, (pitch - 76) / 12))
    if anchor:
        below = dict(wave="triangle", voices=4, detune=14, width=0.7, level=anchor, transpose=-12)
        layers += [(below, 1.0), ({**below, "level": anchor * 0.7, "transpose": -24}, 1.0)]
    osc = []  # wave, phase, hz, cents, drift rate, drift phase, left, right, swing hz, swing depth
    for layer, own in layers:
        n, swing = layer["voices"], layer.get("pulseSwing", {"hz": 0, "depth": 0})
        phases = [rand() for _ in range(n)]
        rates = [2 * math.pi * (0.07 + 0.3 * rand()) for _ in range(n)]
        drifts = [2 * math.pi * rand() for _ in range(n)]
        each = own * layer["level"] / math.sqrt(n)
        for i in range(n):
            # alternate sides, so neighbouring pitches sit apart and the stack is wide
            place = 0 if n == 1 else (1 if i % 2 else -1) * layer["width"] * (i + 1) / n
            osc.append((WAVES[layer["wave"]], phases[i], hz * 2 ** (layer.get("transpose", 0) / 12),
                        0 if n == 1 else (i / (n - 1) - 0.5) * layer["detune"], rates[i], drifts[i],
                        each * math.cos((place + 1) * math.pi / 4) * math.sqrt(2),
                        each * math.sin((place + 1) * math.pi / 4) * math.sqrt(2), swing["hz"], swing["depth"]))
    motion = f.get("motion")
    motion = (motion["hz"], motion["octaves"], 2 * math.pi * rand()) if motion else (0.0, 0.0, 0.0)
    noise = voice.get("noise", {"level": 0})
    vibrato, drop = voice.get("vibrato", {"hz": 0, "cents": 0, "delay": 1}), voice.get("drop", {"cents": 0, "time": 1})
    feedback = f["resonance"] * 3.2
    env = f["envelope"]
    return _play(
        round(seconds * sr), sr, hz, np.array(osc, float).reshape(-1, 10), voice["drift"],
        (vibrato["hz"], vibrato["cents"], vibrato["delay"], drop["cents"], drop["time"]),
        (float(noise["level"]), float(noise.get("decay", 0)), _state(pitch * 7 + take * 13 + 1), _state(pitch * 11 + take * 17 + 2)),
        float(voice.get("drive", 1)), motion,
        f["hz"] * 2 ** (f["keyTrack"] * (pitch - 60) / 12 + f["velocity"] * (strength - 0.6) - height),
        float(f["opens"] * strength), (float(env["attack"]), float(env["decay"]), float(env["sustain"])), feedback,
        (float(amp["attack"]), amp["decay"] * 2.0 ** (-voice.get("keyDecay", 0) * (pitch - 60) / 12), float(amp["sustain"])),
        (1 + feedback * 0.5) * voice["output"] * 2 ** (-0.5 * height))


def _state(seed):
    return int(seed * 2654435761) & 0xFFFFFFFF or 1


def _random(seed):
    """Composer's random numbers, so a note here is the note there."""
    s = _state(seed)

    def draw():
        nonlocal s
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= s >> 17
        s ^= (s << 5) & 0xFFFFFFFF
        return s / 4294967296
    return draw


@njit(cache=True)
def _next(s):
    s ^= (s << 13) & 0xFFFFFFFF
    s ^= s >> 17
    s ^= (s << 5) & 0xFFFFFFFF
    return s


@njit(cache=True)
def _saw(phase, step):
    """A saw with the aliasing smoothed off each jump (PolyBLEP)."""
    value = 2 * phase - 1
    if phase < step:
        t = phase / step
        value -= t + t - t * t - 1
    elif phase > 1 - step:
        t = (phase - 1) / step
        value -= t * t + t + t + 1
    return value


@njit(cache=True)
def _envelope(attack, decay, sustain, t):
    if t < attack:
        r = t / attack
        return r * r * (3 - 2 * r)
    return sustain + (1 - sustain) * math.exp(-(t - attack) / decay)


@njit(cache=True)
def _soft(v):
    v = max(-3.0, min(3.0, v))
    return v * (27 + v * v) / (27 + 9 * v * v)


@njit(cache=True)
def _play(n, sr, hz, osc, drift, bend, noise, drive, motion, base_hz, opens, fenv, feedback, amp, make_up):
    out = np.zeros((n, 2))
    tau, phases, steps = 2 * math.pi, osc[:, 1].copy(), np.zeros(len(osc))
    block, poles = np.zeros((BLOCK, 2)), np.zeros((4, 2))
    level, decay, nl, nr = noise
    gain = _envelope(amp[0], amp[1], amp[2], 0.0)
    for b in range(-(-n // BLOCK)):
        start = b * BLOCK
        t = start / sr
        if b % RETUNE == 0:
            swing = bend[1] * min(1.0, max(0.0, t / bend[2] - 1)) * math.sin(tau * bend[0] * t)
            common = 2 ** ((swing + bend[3] * math.exp(-t / bend[4])) / 1200)
            for v in range(len(osc)):
                wander = drift * math.sin(osc[v, 4] * t + osc[v, 5])
                steps[v] = osc[v, 2] * common * (1 + (osc[v, 3] + wander) * (math.log(2) / 1200)) / sr
        block[:] = 0
        for v in range(len(osc)):
            wave, phase, step, left, right = osc[v, 0], phases[v], steps[v], osc[v, 6], osc[v, 7]
            duty = 0.5 + osc[v, 9] * math.sin(tau * osc[v, 8] * ((b // RETUNE) * RETUNE * BLOCK / sr))
            for i in range(BLOCK):
                phase += step
                if phase >= 1:
                    phase -= 1
                if wave == 0:
                    x = _saw(phase, step)
                elif wave == 1:
                    x = _saw(phase, step) - _saw((phase + duty) % 1, step)
                elif wave == 2:
                    x = 4 * abs(phase - 0.5) - 1
                else:
                    x = math.sin(tau * phase)
                block[i, 0] += x * left
                block[i, 1] += x * right
            phases[v] = phase
        if level:
            now = level * (math.exp(-t / decay) if decay else 1.0)
            for i in range(BLOCK):
                nl, nr = _next(nl), _next(nr)
                block[i, 0] += (nl / 4294967296 * 2 - 1) * now
                block[i, 1] += (nr / 4294967296 * 2 - 1) * now
        cutoff = base_hz * 2 ** (opens * _envelope(fenv[0], fenv[1], fenv[2], t) + motion[1] * math.sin(tau * motion[0] * t + motion[2]))
        g = 1 - math.exp(-tau * min(0.3 * sr, max(cutoff, hz * 1.5)) / sr)
        after = _envelope(amp[0], amp[1], amp[2], (start + BLOCK) / sr)
        for side in range(2):
            p, q, r, s = poles[0, side], poles[1, side], poles[2, side], poles[3, side]
            for i in range(BLOCK):
                x = block[i, side]
                if drive != 1:
                    x = _soft(x * drive)
                p += g * (x - feedback * _soft(s) - p)
                q += g * (p - q)
                r += g * (q - r)
                s += g * (r - s)
                if start + i < n:
                    out[start + i, side] = s * (gain + (after - gain) * i / BLOCK) * make_up
            poles[0, side], poles[1, side], poles[2, side], poles[3, side] = p, q, r, s
        gain = after
    return out


# ------------------------------------------------------------ the soft drum kit
def _drum(tone=(0, 0, 1, 1, 0), noise=(1, 0, 0, 0)):
    """tone: hz, sweep, sweep time, decay, level. noise: decay, level, from hz, to hz."""
    return tuple(map(float, tone)), tuple(map(float, noise))


_KICK = _drum((56, 130, 0.02, 0.13, 1), (0.005, 0.16, 300, 2400))
_SNARE = _drum((185, 60, 0.014, 0.07, 0.62), (0.085, 0.62, 900, 4800))
_CLOSED = _drum(noise=(0.017, 0.3, 3200, 5800))
_CRASH, _RIDE = _drum(noise=(0.5, 0.3, 1400, 4600)), _drum(noise=(0.2, 0.17, 2200, 5000))
KIT = {35: _KICK, 36: _KICK, 37: _drum(noise=(0.016, 0.55, 1000, 4000)), 38: _SNARE, 39: _SNARE, 40: _SNARE,
       42: _CLOSED, 44: _CLOSED, 46: _drum(noise=(0.09, 0.24, 3000, 5400)),
       49: _CRASH, 52: _CRASH, 55: _CRASH, 57: _CRASH, 51: _RIDE, 53: _RIDE, 59: _RIDE,
       **{k: _drum((hz, hz * 0.7, 0.03, 0.15, 0.85), (0.008, 0.12, 300, 2400))
          for k, hz in ((41, 75), (43, 95), (45, 120), (47, 145), (48, 175), (50, 205))}}


def _hit(voice, pitch, strength, sr):
    """A drum by its General MIDI key: a sine falling into its pitch, and a puff of
    noise that is duller when hit softly."""
    drum, noise = KIT.get(pitch, _CLOSED)
    longest = max(drum[3] if drum[4] else 0, noise[0] if noise[1] else 0)
    n = round(min(2.5, longest * 6) * sr)
    x = _strike(n, sr, drum, noise, strength, _state(pitch)) * voice["output"]
    return np.stack([x, x], axis=1)


@njit(cache=True)
def _strike(n, sr, drum, noise, strength, state):
    out = np.zeros(n)
    top = 1 - math.exp(-2 * math.pi * noise[3] * (0.55 + 0.45 * strength) / sr)
    under = 1 - math.exp(-2 * math.pi * noise[2] / sr)
    phase = low = lowest = 0.0
    for i in range(n):
        t, x = i / sr, 0.0
        if drum[4]:
            phase += (drum[0] + drum[1] * math.exp(-t / drum[2])) / sr
            x += math.tanh(1.8 * math.sin(2 * math.pi * phase)) * drum[4] * math.exp(-t / drum[3])
        if noise[1]:
            state = _next(state)
            low += top * (state / 2147483648 - 1 - low)
            lowest += under * (low - lowest)
            x += (low - lowest) * noise[1] * math.exp(-t / noise[0])
        out[i] = x * min(1.0, i / (0.0015 * sr))
    return out
