"""A synth voice that plays inside a string section, for one sound made of both.

    body = voice(notes, bpm=80, bright=0.4)       # score.Notes of one staff
    x = blend(strings, body, synth_db=0, top_hz=2500)

The strings bring what a synth lacks (bows, vibrato, many players moving); the synth
brings a smooth, solid tone with no bow in it. The more it carries, the less grip.

The voice is one oscillator per line that never restarts: its phase runs on through the
whole phrase, the pitch glides between touching notes, and one loudness curve shapes the
line (strings._dynamics). It opens up as it gets louder. Width comes from its harmonics
drifting apart in phase between left and right, not from detuned copies.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

from . import SR
from .mix import db_to_gain, eq_stereo, pad_to, rms, stereo
from .sampler import midi
from .strings import GAP, _dynamics, _lines, _N

GLIDE_S = 0.05
ATTACK_S, RELEASE_S = 0.09, 0.3
STEP = 64
BLOCK = 256 * STEP


def voice(notes, bpm, bright=0.4, shape=1.0, width=0.6, seed=2):
    """`bright`: 0 is close to a sine, 0.4 a warm rounded tone, 1 an open sawtooth.
    `width`: 0 for mono (basses)."""
    lines = _lines(_timed(notes, bpm), GAP * 60 / bpm)
    size = int((max(n.t1 for ln in lines for n in ln) + 1.0) * SR)
    rng = np.random.default_rng(seed)
    return sum(_line(ln, size, bright, shape, width, rng) for ln in lines).astype(np.float32)


def _timed(notes, bpm):
    """The notes in seconds: from the bpm, or from `at` and `secs` in a performance, where
    a note held a little into the next one ends as it starts."""
    beat, out = 60 / bpm, []
    starts = sorted({float(n.at) for n in notes if n.at is not None})
    for n in notes:
        t0 = n.at if n.at is not None else float(n.onset) * beat
        t1 = t0 + (n.secs if n.secs is not None else float(n.dur) * beat)
        if n.at is not None:
            t1 = min((s for s in starts if t0 < s and t1 - 0.3 < s < t1), default=t1)
        out.append(_N(midi(n.name), t0, t1, n.vel))
    return out


def _line(line, size, bright, shape, width, rng):
    t = np.arange(size) / SR
    # what changes slowly is worked out every STEP samples and drawn between
    slow = np.arange(0, size + STEP, STEP)
    db = _dynamics(line, size, shape)
    keys = np.full(len(slow), float(line[0].key))
    for n in line:
        keys[int(n.t0 * SR / STEP):] = n.key
    keys = gaussian_filter1d(keys, GLIDE_S / 2.5 * SR / STEP, mode="nearest")
    keys = np.interp(np.arange(size), slow, keys)
    drift = _wander(size, 0.7, rng, np.arange(size)) * 0.03  # 3 cents, slowly
    freq = 440 * 2 ** ((keys + drift - 69) / 12)
    turn = np.exp(2j * np.pi * np.cumsum(freq) / SR)

    # one swell per run of touching notes: an even attack, a natural release
    env, begin = np.zeros(size), None
    for n in line:
        begin = n.t0 if begin is None else begin
        if not n.next:
            run = slice(max(int((begin - ATTACK_S) * SR), 0), int((n.t1 + 3 * RELEASE_S) * SR))
            u = np.clip((t[run] - begin + ATTACK_S / 2) / ATTACK_S, 0, 1)
            env[run] = np.maximum(env[run], u * u * (3 - 2 * u)
                                  * np.exp(-6.9 * np.maximum(t[run] - n.t1, 0) / RELEASE_S))
            begin = None
    env *= 10 ** (db / 20)

    at = np.minimum(slow, size - 1)
    cutoff = 220 * 2 ** (bright * 3.2 + np.clip((db[at] + 14) / 8, -1.5, 1.2))
    mids, sides = [], []
    for h in range(1, int(min(48, 9000 / freq.min())) + 1):
        f = h * freq[at]
        amp = 1 / h / (1 + (f / cutoff) ** 2) * np.clip((17000 - f) / 2000, 0, 1)
        if amp.max() < 1e-4:
            break
        apart = width * min(h / 4, 1) * _wander(size, 0.25, rng, slow) * np.pi / 2
        mids.append(amp * np.cos(apart))
        sides.append(amp * np.sin(apart))

    # a block at a time, skipping the silent ones: whole arrays are too big to be quick
    out = np.zeros((size, 2))
    for i in range(0, size, BLOCK):
        here = slice(i, min(i + BLOCK, size))
        if not env[here].any():
            continue
        x, near = np.arange(here.start, here.stop), slice(i // STEP, here.stop // STEP + 2)
        z = np.ones(len(x), complex)
        for m, d in zip(mids, sides):
            z *= turn[here]
            mid = z.imag * np.interp(x, slow[near], m[near])
            side = z.real * np.interp(x, slow[near], d[near])
            out[here, 0] += mid + side
            out[here, 1] += mid - side
    return out * env[:, None] * 0.1


def _wander(size, hz, rng, at):
    """A smooth random curve between about -1 and 1, turning about `hz` times a second,
    read at the samples `at`."""
    n = int(size / SR * hz * 2) + 4
    return CubicSpline(np.linspace(0, size + STEP, n), rng.uniform(-1, 1, n))(at)


def blend(strings, body, synth_db=0.0, top_hz=None):
    """Both together, the synth `synth_db` over the strings in RMS. `top_hz` rolls the
    strings off above it, where the bow scrapes."""
    strings, body = stereo(np.asarray(strings, float)), stereo(np.asarray(body, float))
    if top_hz:
        strings = eq_stereo(strings, ("lowpass", top_hz, 0.6))
    n = max(len(strings), len(body))
    body = body * rms(strings) / rms(body) * db_to_gain(synth_db)
    return pad_to(strings, n) + pad_to(body, n)
