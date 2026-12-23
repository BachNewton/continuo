"""Mix a band so each line can be picked out and it still sounds like one group.

Takes stems by name (sampled orchestra, synths, guitars: anything) and a Seat for each:

    seats = {"piano": Seat(low_cut=30, duck_db=-5), "vn": Seat(low_cut=180), "cb": BASS}
    out = mix_band(stems, seats, tune=("vn",))

Ported from Composer (Novelty-World, src/projects/composer/synth/band.ts), where the
measurements said which move matters: giving each part its own slot in the spectrum
barely raised the clarity of the lines (continuo/clarity.py), and sinking the
accompaniment while the tune sounds is what did. The moves, in order:

1. slot:  a low cut and a high cut per part, and a dip at 340 Hz, the mud between a
          bass and everything above it, on every part but the bass;
2. duck:  the accompaniment drops a few dB while the tune sounds and comes back after;
3. hall:  one shared reverb, with everything under 320 Hz kept out of it;
4. bus:   gentle glue compression, then tape, which only rounds the loudest peaks.

A tune that moves between parts: pass `tune_spans`, the seconds it sounds in, or mix
the sections apart. A part never ducks under itself if its Seat has duck_db=0.
"""
from dataclasses import dataclass

import numpy as np
from scipy import signal

from . import SR
from .fx import clip_stage
from .mix import db_to_gain, eq_stereo, gain_to_db, glue, pad_to, plate, plate_shares, stereo

MUD_HZ, MUD_Q = 340, 0.9
HALL = {"predelay_ms": 30, "hp_hz": 320, "lp_hz": 6500}


@dataclass(frozen=True)
class Seat:
    gain_db: float = 0.0
    pan: float = 0.0                # -1 left .. 1 right, a balance: neither side is boosted
    low_cut: float | None = None    # Hz. Set it just under the part's lowest note
    high_cut: float | None = None   # Hz. For pads; it takes the air off a tune
    mud_db: float = -4.0            # the dip at 340 Hz; 0 for the bass
    duck_db: float = 0.0            # how far it sinks under the tune, negative
    send_db: float | None = -12.0   # to the hall; None keeps it dry
    chorus: float = 0.0             # 0 to 1: a pad widens and moves, as on a Juno


BASS = Seat(mud_db=0.0, send_db=None)

# Seats for continuo.score's staves. Low cuts sit under each instrument's written range;
# the ducks and slots follow Composer's band. Starting points: not judged by ear yet.
ORCHESTRA = {
    "piano": Seat(low_cut=30, duck_db=-5, send_db=-14),
    "fl": Seat(low_cut=230), "ob": Seat(low_cut=210), "cl": Seat(low_cut=130),
    "hn": Seat(low_cut=80), "tpt": Seat(low_cut=150),
    "tbn": Seat(low_cut=50, high_cut=5000, duck_db=-3, send_db=-18),
    "timp": BASS, "cym": Seat(low_cut=250), "bells": Seat(low_cut=150),
    "vn": Seat(low_cut=180), "va": Seat(low_cut=120, high_cut=5000, duck_db=-4),
    "vc": Seat(low_cut=60), "cb": BASS,
}


def spans_of(x, gate_db=-35.0, sr=SR):
    """Where a part sounds, as [(start, end)] in seconds: 50 ms windows within `gate_db`
    of its loudest. Good enough for a held line; note times are exact, so prefer them."""
    w = int(0.05 * sr)
    p = np.mean(stereo(x) ** 2, axis=1)
    p = np.add.reduceat(p, np.arange(0, len(p), w)) / w
    if not p.max():
        return []
    on = np.concatenate([[0], (p > p.max() * 10 ** (gate_db / 10)).astype(int), [0]])
    edges = np.flatnonzero(np.diff(on)) * w / sr
    return list(zip(edges[::2], edges[1::2]))


def duck_curve(spans, n, depth_db, ease_s=0.06, sr=SR):
    """The gain, sample by sample, of a part that sinks `depth_db` during `spans`."""
    target = np.ones(n)
    for a, b in spans:
        target[max(0, int(a * sr)):max(0, int(np.ceil(b * sr)))] = db_to_gain(depth_db)
    a = 1 - np.exp(-1 / (ease_s * sr))
    y, _ = signal.lfilter([a], [1, a - 1], target, zi=[1 - a])
    return y


def chorus(x, wet, sr=SR):
    """A Juno-style ensemble: each side gets a copy of itself 10 to 18 ms late, the
    delay swept slowly and a quarter turn apart left to right."""
    i = np.arange(len(x))
    late = [np.interp(i - sr * (0.014 + 0.004 * np.sin(2 * np.pi * 0.53 * i / sr + turn)), i, x[:, c], left=0)
            for c, turn in enumerate((0, np.pi / 2))]
    return (x + np.stack(late, axis=1) * wet) / (1 + wet * 0.6)


def seat_stem(x, seat, tune_spans=(), sr=SR):
    """One part through its seat: slot, duck, gain, pan. No hall."""
    bands = []
    if seat.low_cut:
        bands.append(("highpass", seat.low_cut, 0.707))
    if seat.high_cut:
        bands.append(("lowpass", seat.high_cut, 0.707))
    if seat.mud_db:
        bands.append(("peak", MUD_HZ, MUD_Q, seat.mud_db))
    y = stereo(x)
    if bands:
        y = eq_stereo(y, *bands, sr=sr)
    if seat.duck_db:
        y = y * duck_curve(tune_spans, len(y), seat.duck_db, sr=sr)[:, None]
    if seat.chorus:
        y = chorus(y, seat.chorus, sr)
    sides = np.array([min(1.0, 1 - seat.pan), min(1.0, 1 + seat.pan)])
    return y * sides * db_to_gain(seat.gain_db)


def solos(parts, seats, hall_s=2.6, hall_db=0.0, sr=SR):
    """Each of mix_band's seated `parts` alone, with its own share of the hall: together
    they add up to the mix before the bus."""
    sends = {k: x * db_to_gain(seats[k].send_db) for k, x in parts.items() if seats[k].send_db is not None}
    wet = plate_shares(sends, hall_s, sr=sr, **HALL) if sends else {}
    return {k: pad_to(x, len(wet[k])) + wet[k] * db_to_gain(hall_db) if k in wet else x
            for k, x in parts.items()}


def bus(x, peak_drive=0.9, sr=SR):
    """The master: glue, then tape. The level going in is set by the loudest three
    seconds, so the compressor works on the climax (about 1-3 dB) and leaves quiet music
    alone. `peak_drive` is how hard the loudest peak meets the tape's curve: at 0.9 that
    peak loses about 2 dB and everything quieter passes nearly clean."""
    x = stereo(x)
    w = min(len(x), 3 * sr)
    power = np.concatenate([[0], np.cumsum(np.mean(x**2, axis=1))])
    loudest = np.sqrt(np.max(power[w:] - power[:-w]) / w)
    if not loudest:
        return x
    y = glue(x * db_to_gain(-16) / loudest, threshold_db=-20, ratio=1.8, sr=sr)
    peak = np.max(np.abs(y))
    return clip_stage(y / peak, float(gain_to_db(peak_drive)))


def mix_band(stems, seats, tune=(), tune_spans=None, hall_s=2.6, hall_db=0.0,
             master=True, return_parts=False, sr=SR):
    """The whole chain, as (n, 2). `stems`: {name: audio}. `seats`: {name: Seat}; a stem
    with no seat is an error, so a part can't go missing or slip past unmixed; a seat with
    no stem is a part that rests here.
    `tune`: the stems that carry the tune, read for when they sound; or say so in
    seconds with `tune_spans`. `return_parts` also gives the seated stems, dry, which
    is what clarity() should score."""
    missing = sorted((set(stems) | set(tune)) - set(seats))
    if missing:
        raise KeyError(f"no seat for {missing}")
    if tune_spans is None:
        tune_spans = [s for name in tune if name in stems for s in spans_of(stems[name], sr=sr)]
    n = max(len(x) for x in stems.values())
    parts = {k: pad_to(seat_stem(x, seats[k], tune_spans, sr), n) for k, x in stems.items()}
    out = sum(parts.values())
    sends = [parts[k] * db_to_gain(seats[k].send_db) for k in parts if seats[k].send_db is not None]
    if sends:
        send = sum(sends)
        if np.any(send):
            wet = plate(send, hall_s, sr=sr, **HALL)
            out = pad_to(out, len(wet)) + wet * db_to_gain(hall_db)
    if master:
        out = bus(out, sr=sr)
    return (out, parts) if return_parts else out
