"""A bowed section that plays lines, from VSCO 2's sustained recordings.

    x = play(notes, bpm=80, patch="CelloEnsSusVib")     # score.Notes of one staff

Playing each note as its own recording gives lines that start late, jump in level and
begin again at every note. This plays the way a section does instead:

- **Joined notes.** Where one note runs into the next, the second starts from the middle
  of its recording, already sounding, and the two crossfade while the pitch slides the
  last step. Only a note after a gap, or a repeated note, gets a bow attack.
- **One dynamic for the line.** Every recording is first levelled (they differ by 10 dB
  between neighbouring keys, and swell and sag by themselves). Then one curve sets the
  loudness: it moves from note to note, long notes swell a little and phrases taper.
- **A light bow.** The loud recordings are pressed hard into the string: 10 dB more above
  4 kHz than the quiet ones, and more scrape. `press` is how much of them a fortissimo
  uses. At 0 the quiet recordings play everything, and loud is only louder.
- **In time.** The quiet cello recordings take 0.3 to 2.8 s to reach full level. Notes
  skip that and speak on the beat.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.ndimage import uniform_filter1d

from . import SR
from .sampler import _audio, midi, vsco

JOIN_S = 0.11      # crossfade between joined notes
SLIDE_S = 0.07     # the pitch slide inside it
SLIDE_MAX = 2      # semitones: a leap slides only its last step
ATTACK_S = 0.09    # a phrase's first note speaks this long before the beat
RELEASE_S = 0.35
GAP = 0.06         # beats: a shorter gap than this still counts as joined


@dataclass
class _N:
    key: int
    t0: float
    t1: float
    vel: int
    prev: "_N | None" = None
    next: "_N | None" = None


def play(notes, bpm, patch="CelloEnsSusVib", shape=1.0, press=0.0, seed=3):
    """Stereo audio from time 0. `shape` scales the swells and tapers; 0 leaves only the
    written dynamics. `press`, 0 to 1: see above."""
    beat = 60 / bpm
    lines = _lines([_N(midi(n.name), float(n.onset) * beat, float(n.onset + n.dur) * beat, n.vel)
                    for n in notes], GAP * beat)
    end = max(n.t1 for line in lines for n in line) + RELEASE_S + 0.5
    out = np.zeros((int(end * SR), 2))
    rng = np.random.default_rng(seed)
    for line in lines:
        level = _dynamics(line, len(out), shape)
        for n in line:
            _note(out, n, level, patch, press, rng)
    return out.astype(np.float32)


def _lines(notes, gap):
    """Notes sorted into single lines: each note continues the nearest line in pitch that
    ends where it starts, or else begins again on any line that is free."""
    lines = []
    for n in sorted(notes, key=lambda n: (n.t0, -n.key)):
        free = [ln for ln in lines if ln[-1].t1 <= n.t0 + gap and ln[-1].t0 < n.t0]
        joined = [ln for ln in free if n.t0 - ln[-1].t1 <= gap]
        if free:
            line = min(joined or free, key=lambda ln: abs(ln[-1].key - n.key))
            if joined:
                n.prev, line[-1].next = line[-1], n
            line.append(n)
        else:
            lines.append([n])
    return lines


def _dynamics(line, length, shape):
    """The line's loudness over time, in dB below fff."""
    ts, dbs = [], []
    for n in line:
        db = 40 * np.log10(max(n.vel, 1) / 127)
        d = n.t1 - n.t0
        swell = shape * 3.0 * np.clip((d - 0.5) / 1.5, 0, 1)
        start = db - (0 if n.prev else shape * 1.5)
        finish = db if n.next else db - shape * 5 * np.clip(d / 1.0, 0.3, 1)
        ts += [n.t0 + 0.02, n.t0 + 0.45 * d, n.t1 - 0.02]
        dbs += [start, db + swell, finish]
    curve = np.interp(np.arange(length) / SR, ts, dbs)
    return uniform_filter1d(curve, int(0.12 * SR), mode="nearest")


def _note(out, n, level, patch, press, rng):
    repeat = n.prev is not None and n.prev.key == n.key
    fresh = n.prev is None or repeat
    lead = ATTACK_S if fresh else JOIN_S / 2
    a = max(n.t0 - lead, 0.0)
    fall = JOIN_S if n.next else RELEASE_S
    b = n.t1 + (JOIN_S / 2 if n.next else RELEASE_S)
    i, m = int(a * SR), int((b - a) * SR)
    m = min(m, len(out) - i)
    t = a + np.arange(m) / SR

    bend = np.zeros(m)  # semitones away from the note
    if n.prev and not repeat:
        step = np.clip(n.prev.key - n.key, -SLIDE_MAX, SLIDE_MAX)
        bend += step * (1 - _ease((t - n.t0) / SLIDE_S + 0.5))
    if n.next and n.next.key != n.key:
        step = np.clip(n.next.key - n.key, -SLIDE_MAX, SLIDE_MAX)
        bend += step * _ease((t - n.t1) / SLIDE_S + 0.5)

    rise = (0.05 + 0.07 * (1 - press)) if fresh else JOIN_S
    gain = np.sin(np.pi / 2 * np.clip((t - a) / rise, 0, 1))
    if n.next:
        gain *= np.cos(np.pi / 2 * np.clip((t - (b - fall)) / fall, 0, 1))
    else:
        gain *= np.exp(-6.9 * np.clip((t - n.t1) / fall, 0, 1)) * np.clip((b - t) / 0.03, 0, 1)

    db = level[i:i + m]
    loud = press * np.clip((db + 20) / 14, 0, 1)  # the share of the loud recording: none at pp
    skip = rng.uniform(0, 1.2)
    y = np.zeros((m, 2))
    for layer, mix in ((40, np.cos(np.pi / 2 * loud)), (100, np.sin(np.pi / 2 * loud))):
        if mix.max() < 0.02:
            continue
        take = _take(patch, n.key, layer)
        start = 0.0 if fresh and layer == 100 else take.steady + skip
        y += _read(take, start, n.key + bend) * mix[:, None]
    out[i:i + m] += y * (gain * 10 ** (db / 20))[:, None]


def _ease(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


@dataclass(frozen=True)
class _Take:
    x: np.ndarray    # levelled
    sr: int
    center: float    # the key it was recorded at, tuning included
    steady: float    # seconds until it has fully spoken


@lru_cache(maxsize=256)
def _take(patch, key, layer):
    r = _instrument(patch)._pick(key, layer)
    if r is None:
        raise ValueError(f"{patch} doesn't reach key {key}")
    x, sr = _audio(r["_path"])
    x = np.array(x, dtype=np.float64)
    # its own loudness over time, smoothed over 0.4 s, taken out
    power = uniform_filter1d((x ** 2).mean(axis=1), int(0.4 * sr), mode="nearest")
    env = np.sqrt(power + 1e-12)
    body = np.percentile(env, 80)
    fast = np.sqrt(uniform_filter1d((x ** 2).mean(axis=1), int(0.03 * sr), mode="nearest"))
    steady = min(np.argmax(fast > 0.6 * body) / sr + 0.1, 1.5)
    last = np.flatnonzero(env > 0.35 * body)[-1]
    x = x[:last] / np.maximum(env[:last], 0.25 * body)[:, None]
    center = r["_center"] - (r["_tune"] + 100 * float(r.get("transpose", 0))) / 100
    return _Take(x * 0.1, sr, center, steady)


@lru_cache(maxsize=8)
def _instrument(patch):
    return vsco(patch)


def _read(take, start, keys):
    """The take from `start` seconds, played at `keys` (one per output frame). Past its
    end it carries on from its steady part, crossfaded."""
    step = take.sr / SR * 2 ** ((keys - take.center) / 12)
    pos = start * take.sr + np.concatenate([[0], np.cumsum(step)[:-1]])
    x = _held(take, pos[-1] + 2)
    k = pos.astype(np.int64)
    f = (pos - k)[:, None]
    return x[k] * (1 - f) + x[k + 1] * f


def _held(take, frames):
    x, sr = take.x, take.sr
    fade = int(0.5 * sr)
    body = x[int(take.steady * sr):]
    fade = min(fade, len(body) // 3)
    u = np.linspace(0, np.pi / 2, fade)[:, None]
    while len(x) <= frames:
        x = np.concatenate([x[:-fade], x[-fade:] * np.cos(u) + body[:fade] * np.sin(u), body[fade:]])
    return x
