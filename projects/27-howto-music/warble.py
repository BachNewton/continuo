"""A synth that moves closer to the microphone and farther away, and the rhythm is in the moving. Kyle, on
tremolo-2-opening-synth: "This gives me an idea, something warbling in and out at a different frequency, like something
going closer and farther from a microphone. I kind of like the idea that we build it like a pulse. The rhythm is in the
warbling."

Far is quieter, duller, and mostly the room; the pitch bends a little on the way (`moved`). The notes are the strings' own.

    warble-1-opening-speeds-up    bars 1 to 5: once a beat on G, three times on G+ as it tightens, and back; again on Cm/G
    warble-dream-longer           bars 25 to 34: it comes close on every one of his kicks and rings: "This is good"

The first "doesn't work here but I like the idea".

    .venv\\Scripts\\python projects\\27-howto-music\\warble.py
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
from scipy.signal import butter, sosfilt

import cradle_orbit as co
import full_15a as f
import real_kick
import taking_turns as tt
from continuo import SR, hybrid, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import RENDERS, Note, plate_shares
from cradle_orbit import LEVEL, Loop
from pulse import NOTES
from sketches import OUT
from tremolo_pizz import BEAT, cut

FAR = -15      # dB, how much quieter it is at its farthest
BEND = 0.0012  # seconds the sound takes to come back from there


def moved(x, near):
    """`x` with its distance following `near`, 1 at the microphone and 0 at the far end of the room: (dry, what the room hears)."""
    n = np.arange(len(x))
    late = n - (1 - near) * BEND * SR
    x = np.stack([np.interp(late, n, x[:, c]) for c in (0, 1)], axis=1)
    dull, clear = (sosfilt(butter(2, hz, fs=SR, output="sos"), x, axis=0) for hz in (450, 4500))
    dry = (dull * (1 - near)[:, None] + clear * near[:, None]) * 10 ** (FAR * (1 - near) / 20)[:, None]
    return dry, dull * 0.5


def turning(t, per_bar):
    """Near and far as a smooth wave; `per_bar`: how many times in each bar. Near on every bar line."""
    where = np.maximum(t, 0) / (4 * BEAT)
    counts = np.array([*per_bar, per_bar[-1], per_bar[-1]], float)
    done = np.concatenate([[0], np.cumsum(counts)])
    phase = np.interp(where, np.arange(len(done)), done)
    return (0.5 + 0.5 * np.cos(2 * np.pi * phase)) ** 1.3


def struck(t, hits):
    """Close at once on every hit, then away again."""
    near = np.zeros(len(t))
    for at, force in hits:
        here = slice(*np.searchsorted(t, (at - 0.025, at + 3)))  # by then it is gone
        u = t[here] - at
        near[here] = np.maximum(near[here], force * np.where(u < 0, np.clip(1 + u / 0.025, 0, 1), np.exp(-np.maximum(u, 0) / 0.24)))
    return near


def pad(notes, size, bright=0.55):
    flat = [replace(n, at=None, secs=None) for n in notes]
    x = np.pad(hybrid.voice(flat, 64, bright, width=0.6), ((round(Loop.LEAD * SR), 0), (0, 0)))
    return pad_to(x, size)[:size]


def finish(name, parts, room, kick, near, size):
    """`near`: {what: its distance curve}, to check the pad really follows it."""
    wet = plate_shares(parts | {"room": room}, decay_s=2.6, predelay_ms=30, hp_hz=200)
    music = sum(parts.values()) + 0.26 * sum(wet[k][:size] for k in parts) + 0.5 * wet["room"][:size]
    fade = (np.minimum(1, np.arange(size)[::-1] / (2 * SR)) * np.minimum(1, np.arange(size) / 96))[:, None]
    x = match_lufs((music + kick) * fade, -20)
    x = x * min(1, 10 ** (-1 / 20) / abs(x).max())
    write_wav(RENDERS / OUT / f"warble-{name}.wav", x, norm=False)
    follow = {k: round(float(np.corrcoef(co.loudness(parts[k], 0.03)[SR // 2:-4 * SR:240], c[SR // 2:-4 * SR:240])[0, 1]), 2) for k, c in near.items()}
    swing = {k: round(float(np.ptp(np.percentile(co.loudness(parts[k], 0.03)[SR // 2:-4 * SR], [5, 95]))), 1) for k in near}
    print(f"{name}: {size / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}; follows its curve {follow}, moves {swing} dB", flush=True)


def opening(name, high, low):
    s, p = f.compose()
    notes = cut(p, 1, 5)
    size = round((5 * 4 * BEAT + 3) * SR)
    t = np.arange(size) / SR - Loop.LEAD
    fit = lambda x: pad_to(x, size)[:size]
    of = lambda *st: [n for n in notes if n.staff in st]
    parts = {"rh": fit(tt.soft_piano(of("rh"), 64)), "lh": fit(tt.soft_piano(of("lh"), 64))}
    level = lufs(parts["rh"] + parts["lh"])
    parts["rh"] = parts["rh"] * 10 ** (f.RIGHT / 20)
    x = fit(muse.ride(muse.play(of("cb"), 64, "4/4", "cb"), of("cb"), 64)[int(0.02 * SR):])
    parts["cb"] = x * 10 ** ((level + LEVEL["cb"] - lufs(x)) / 20)
    curves, room = {"high": turning(t, high), "low": turning(t, low)}, 0
    for k, staves, up in (("high", ("vn", "va"), 1), ("low", ("vc",), 0)):
        dry, far = moved(pad(of(*staves), size), curves[k])
        gain = 10 ** ((level - 2 + up - lufs(dry)) / 20)
        parts[k], room = dry * gain, room + far * gain
    kick = real_kick.played("pedal", [(p.when(at), force, second) for at, force, second in p.hits if at < 20], size)
    kick = kick * 10 ** ((real_kick.felt(sum(parts.values())) - real_kick.felt(kick)) / 20)
    finish(name, parts, room, kick, curves, size)


def dream(name):
    s, p = f.compose()
    wet = f.perform(s, p, singer="upright")
    a, size = round(24 * 4 * BEAT * SR), round((10 * 4 * BEAT + 1) * SR)
    here = lambda x: x[a:a + size]
    t = np.arange(size) / SR - Loop.LEAD
    near = struck(t, [(float(at - 96) * BEAT, 1 if not second else 0.85) for at, _, second in p.hits if 96 <= at < 136])
    chords = [Note(F((bar - 25) * 4), k, 62, F(8), F(8), "va") for bar, ks in NOTES.items() if bar < 35 for k in ks.split()]
    chords += [replace(n, onset=n.onset) for n in cut(p, 25, 34) if n.staff == "vc"]
    dry, far = moved(pad(chords, size, 0.7), near)
    parts = {k: here(x) for k, x in wet.items() if k != "kick"}
    top = lambda x: np.percentile(co.loudness(x, 0.05), 95)
    gain = 10 ** ((top(parts["song"]) + 1 - top(dry)) / 20)
    parts = {"music": sum(parts.values()) / 1.0, "pad": dry * gain}
    finish(name, parts, far * gain, here(wet["kick"]), {"pad": near}, size)


if __name__ == "__main__":
    if "opening" in sys.argv:
        opening("1-opening-speeds-up", (4, 12, 4, 12, 4), (4, 12, 4, 12, 4))
    dream("dream-longer")
