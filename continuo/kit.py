"""A recorded drum kit played from our text patterns: Naked Drums by Wilkinson Audio
(CC-BY-4.0), downloaded to references/drums/naked-drums.

Every hit picks the velocity layer that matches and the next of 10 round-robin takes,
so no two hits in a row are the same recording. The same take is used across all
microphones of a hit, so the mics stay phase-coherent. We mix the mics ourselves:

    direct    close mics on each drum: punch and detail
    overhead  the kit from above: cymbals and the kit as one instrument
    room      close room pair: the space the kit was played in

Patterns use the same voices and tokens as continuo.drums (X accent, x normal,
g ghost, . rest), plus "china", "ride", and toms "tom1".."tom5".
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from . import SR
from .sfz import load_layer

ROOT = Path(__file__).resolve().parents[1]
KIT_DIR = ROOT / "references" / "drums" / "naked-drums" / "Wilkinson Audio" / "Naked Drums"
STEREO = KIT_DIR / "Stereo"
PREAMBLE = ["../Data/keymap.txt", "../Data/macro.txt", "../Data/global.txt"]

# voice -> (MIDI key, layer files per mic)
PIECES = {
    "kick": (36, {"direct": ["DI_Kick_In", "DI_Kick_Sub"], "overhead": ["OH_Kick"], "room": ["CR_Kick"]}),
    "snare": (38, {"direct": ["DI_Snare_Tops", "DI_Snare_Bot"], "overhead": ["OH_Snare"], "room": ["CR_Snare"]}),
    "hat": (42, {"direct": ["DI_Hats"], "overhead": ["OH_Hats"], "room": ["CR_Hats"]}),
    "open": (49, {"direct": ["DI_Hats"], "overhead": ["OH_Hats"], "room": ["CR_Hats"]}),
    "ride": (51, {"direct": ["DI_Ride"], "overhead": ["OH_Ride"], "room": ["CR_Ride"]}),
    "crash": (55, {"overhead": ["OH_Crash1"], "room": ["CR_Crash1"]}),
    "china": (50, {"overhead": ["OH_China1"], "room": ["CR_China1"]}),
    **{f"tom{i}": (k, {"direct": [f"DI_Tom{i}"], "overhead": [f"OH_Tom{i}"], "room": [f"CR_Tom{i}"]})
       for i, k in zip(range(1, 6), (48, 47, 45, 43, 41))},
}
VELOCITY = {"X": 118, "x": 96, "g": 42}


@dataclass(frozen=True)
class Mix:
    direct: float = 1.0
    overhead: float = 0.7
    room: float = 0.5


@lru_cache(maxsize=None)
def _layer(name):
    regions, defines = load_layer(STEREO, PREAMBLE, f"../Data/stereo/{name}.txt")
    base = STEREO / defines.get("$dir", "../Samples")
    for r in regions:
        r["_path"] = None if r.get("sample", "").startswith("*") else base / r["sample"]
    return regions


@lru_cache(maxsize=4096)
def _sample(path: Path):
    x, sr = sf.read(path, always_2d=True)
    x = x if x.shape[1] == 2 else np.repeat(x, 2, axis=1)
    if sr != SR:
        g = np.gcd(SR, sr)
        x = signal.resample_poly(x, SR // g, sr // g, axis=0)
    return x.astype(np.float32)


def _matches(r, key, vel, rr):
    if int(r.get("key", -1)) != key:
        return False
    if not int(r.get("lovel", 1)) <= vel <= int(r.get("hivel", 127)):
        return False
    if "sw_last" in r and r["sw_last"] != r.get("sw_default", r["sw_last"]):
        return False
    n = int(r.get("seq_length", 1))
    return n <= 1 or int(r.get("seq_position", 1)) == (rr % n) + 1


def _gain(r, vel):
    db = sum(float(r.get(k, 0)) for k in ("volume", "group_volume", "master_volume"))
    veltrack = float(r.get("amp_veltrack", 99)) / 100
    return 10 ** (db / 20) * ((vel / 127) ** 2) ** veltrack


def render_pattern(pattern: dict, bpm: float, mix: Mix = Mix(), humanize: float = 1.0,
                   seed: int = 0, sr: int = SR, swing: float = 0.0,
                   drag_ms: float = 0.0) -> np.ndarray:
    """Stereo (n, 2) render of a drum pattern.

    swing delays every off-beat sixteenth (the e and a) by that fraction of a
    sixteenth: 0 is straight, 1/3 a full triplet shuffle, 0.15-0.25 a lazy hip-hop
    lilt. drag_ms plays every snare hit that many milliseconds late, behind the beat.
    Both default to 0, which renders exactly as before.
    """
    rng = np.random.default_rng(seed)
    step_s = 60.0 / bpm / 4
    steps = max(len(p.split()) for p in pattern.values())
    hits = []
    for voice, line in pattern.items():
        for i, tok in enumerate(line.split()):
            if tok != ".":
                vel = int(np.clip(VELOCITY[tok] * (1 + humanize * rng.normal(0, 0.06)), 1, 127))
                t = i * step_s + humanize * rng.normal(0, 0.003)
                if swing and i % 2:
                    t += swing * step_s
                if drag_ms and voice == "snare":
                    t += drag_ms / 1000
                hits.append((max(t, 0.0), voice, vel))
    hits.sort()

    rr_count = {}
    voices = []  # [start_sample, audio (n,2), off_by, off_time]
    for t, voice, vel in hits:
        key, layers = PIECES[voice]
        rr = rr_count.get(key, int(rng.integers(10)))
        rr_count[key] = rr + 1 + (rng.random() < 0.2)  # occasionally skip a take
        start = int(t * sr)
        fired_groups = set()
        for mic, names in layers.items():
            level = getattr(mix, mic)
            for name in names:
                for r in _layer(name):
                    if not _matches(r, key, vel, rr):
                        continue
                    if "group" in r:
                        fired_groups.add(r["group"])
                    if r["_path"] is None or level == 0:
                        continue
                    audio = _sample(r["_path"]) * (_gain(r, vel) * level)
                    voices.append([start, audio, r.get("off_by"), float(r.get("off_time", 0.1))])
        # choke earlier voices whose off_by group just fired (e.g. open hat by closed)
        for v in voices:
            if v[0] < start and v[2] in fired_groups:
                v[1] = _choke(v[1], start - v[0], v[3], sr)

    n = int((steps * step_s + 4) * sr)
    out = np.zeros((n, 2), np.float32)
    for start, audio, _, _ in voices:
        m = min(len(audio), n - start)
        if m > 0:
            out[start:start + m] += audio[:m]
    return out


def _choke(audio, at, off_time, sr):
    if at >= len(audio):
        return audio
    fade = np.exp(-np.arange(len(audio) - at) / (max(off_time, 0.005) * sr / 6.9))
    out = audio.copy()
    out[at:] *= fade[:, None]
    return out
