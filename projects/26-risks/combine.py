"""Collapse (rhythm risk) + Kill switch (sound risk). Kyle: "I wonder if 1 and 3 were
combined."

    .venv\\Scripts\\python projects\\26-risks\\combine.py [fused spliced]

  4-fused     the whole collapse played on a kill switch: one held B power chord, never
              picked; the riff's notes (B D E F) are Whammy-style pitch steps of that chord,
              its stabs the switch opening, its palm-muted chugs 32nd blips. It rotates
              against the bar, shrinks and implodes; one blip and silence; a 32nd stutter
              jumping octaves over the snare roll; the chord held, diving an octave; then
              the riff picked for real, half-time and huge.
  5-spliced   Collapse as before, picked; the snare-roll bar after the implosion becomes
              the kill-switch stutter, then the dive, into the same huge return.

Both 20 bars at 120 bpm.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pieces import (HALF, HAT8, HAT16, ONE, OUT, QUARTERS, REST, SN24, finish, kit, level,  # noqa: E402
                    report, write_wav)

from continuo import SR  # noqa: E402
from continuo.muse_rig import _patch, _warp, add_sub, process_di, render_riff  # noqa: E402

BPM = 120
BAR_S = 240 / BPM
BARS = 20
R12 = [">B1:5", "-", "mB1", "mB1", ">D2:5", "-", "mB1", ">E2:5", "-", "mB1", ">F2:5", "-"]
COLLAPSE = R12 * 8 + R12[:10] * 4 + R12[:8] * 4 + R12[:6] * 4 + R12[:4] * 4     # 13 bars
SHIFT = {"B1": 0, "D2": 3, "E2": 5, "F2": 6}                                   # semitones over B
AUG = [x for t in R12 for x in (t, "-")]                                       # 24 steps


def plan_from_tokens(tokens):
    """Riff tokens -> (open, semitones) per 32nd: a stab opens the switch for its length
    at its pitch step; a palm-muted chug is a 32nd blip; '-' holds what came before."""
    plan, last = [], (False, 0)
    for tok in tokens:
        if tok == "-":
            plan += [last, last]
        elif tok.startswith("m"):
            plan += [(True, 0), (False, 0)]
            last = (False, 0)
        else:
            s = SHIFT[tok.lstrip(">").split(":")[0]]
            last = (True, s)
            plan += [last, last]
    return plan


def switch_di(plan, chord=(35, 42, 47)):
    """A held chord (B1 F#2 B2, re-picked each bar so it sustains) gated and pitch-stepped
    per 32nd by `plan`. Pitch steps come from phase-vocoder shifts of the whole DI,
    crossfaded in with 1 ms ramps, like a Whammy set to each interval."""
    import librosa
    from scipy.signal import lfilter
    total = int((len(plan) / 32 * BAR_S + 2.0) * SR)
    sus = _patch("Sus_Down")
    di = np.zeros((total, 2), np.float32)
    for b in range(int(np.ceil(len(plan) / 32))):
        if not any(o for o, _ in plan[b * 32:(b + 1) * 32]):
            continue
        for k, m in enumerate(chord):
            x = sus.note(m, 108, BAR_S * 1.05)
            i = int((b * BAR_S + 0.006 * k) * SR)
            di[i:i + len(x)] += x[: total - i]
    per = BAR_S / 32
    idx = np.minimum((np.arange(total) / SR / per).astype(int), len(plan) - 1)
    opened = np.array([o for o, _ in plan], np.float32)[idx]
    shifts = np.array([s for _, s in plan])[idx]
    a = np.exp(-1 / (0.001 * SR))
    smooth = lambda v: lfilter([1 - a], [1, -a], v)  # noqa: E731
    out = np.zeros_like(di)
    for s in sorted(set(sh for o, sh in plan if o)):
        src = di if s == 0 else np.stack(
            [librosa.effects.pitch_shift(di[:, c], sr=SR, n_steps=s) for c in (0, 1)], axis=1)
        out += src * smooth((shifts == s).astype(np.float32))[:, None]
    return out * smooth(opened)[:, None]


def dive(g, bar):
    """The held chord dives an octave across one bar (a smooth whammy dive)."""
    s0, s1 = int(bar * BAR_S * SR), int((bar + 1) * BAR_S * SR)
    curve = -12 * np.clip(np.arange(s1 - s0) / (s1 - s0) / 0.9, 0, 1) ** 2
    g[s0:s1] = _warp(g[s0:s0 + int(2 * BAR_S * SR)], curve)[: s1 - s0] * np.linspace(1, 0.3, s1 - s0)[:, None]
    return g


def active_level(x, b0, b1, rms=0.1):
    """Scale so the part's RMS over bars b0..b1 (where it plays) is `rms`."""
    seg = x[int(b0 * BAR_S * SR):int(b1 * BAR_S * SR)]
    return x * rms / max(np.sqrt(np.mean(seg ** 2)), 1e-12)


STUTTER = [(True, 0), (False, 0), (True, 12), (False, 0)] * 8                 # one bar of 32nds
HELD = [(True, 0)] * 32
OFF = [(False, 0)] * 32
HIT = [(True, 0)] * 2 + [(False, 0)] * 30
PICKED_RETURN = " ".join(["."] * 16 * 16 + AUG * 2 + [">B1:8"] + ["-"] * 15)


def drums():
    return kit(BPM, BARS,
               kick=["X . . . . . . . X . . . . . . ."] * 13 + [ONE, REST, REST]
                    + ["X . . . . . . . . . X . . . . ."] * 3 + [ONE],
               snare=[SN24] * 13 + [REST, "g g g g x x x x x x x x X X X X", REST] + [HALF] * 3 + [REST],
               hat=[HAT8] * 6 + [HAT16] * 7 + [REST] * 7,
               china=[REST] * 16 + [QUARTERS] * 3 + [REST],
               crash=[ONE] + [REST] * 5 + [ONE] + [REST] * 6 + [ONE, REST, REST, ONE, REST, REST, ONE])


def fused():
    plan = plan_from_tokens(COLLAPSE) + HIT + STUTTER + HELD
    g = dive(switch_di(plan), 15)
    sw = process_di(g, room_db=-15.0)          # dry enough that the cuts read
    line = " ".join([">7" + " -" * 15] * 13 + [">7" + " ." * 15] + [". " * 15 + "."] * 2)
    sw = add_sub(sw, line, BPM)
    ret = render_riff(PICKED_RETURN, BPM)       # full room: the return is huge
    n = int((BARS * BAR_S + 3) * SR)
    gtr = (fit(active_level(sw, 0, 16), n) + fit(active_level(ret, 16, 20), n) * 1.3)
    return "4-fused", [gtr, level(drums()) * 0.85]


def spliced():
    picked = " ".join(COLLAPSE + [">B1:8"] + ["."] * 15 + ["."] * 32 + AUG * 2 + [">B1:8"] + ["-"] * 15)
    assert len(picked.split()) == BARS * 16
    pk = render_riff(picked, BPM)
    plan = [(False, 0)] * 32 * 14 + STUTTER + HELD
    g = dive(switch_di(plan), 15)
    sw = process_di(g, room_db=-15.0)
    n = int((BARS * BAR_S + 3) * SR)
    gtr = fit(active_level(pk, 0, 13), n) + fit(active_level(sw, 14, 16), n)
    return "5-spliced", [gtr, level(drums()) * 0.85]


def fit(x, n):
    out = np.zeros((n, 2))
    out[: min(n, len(x))] = x[:n]
    return out


VERSIONS = {"fused": fused, "spliced": spliced}

if __name__ == "__main__":
    import time
    for key in [a for a in sys.argv[1:] if a in VERSIONS] or list(VERSIONS):
        t0 = time.time()
        name, stems = VERSIONS[key]()
        report(write_wav(OUT / f"{name}.wav", finish(stems, BARS, BAR_S, 3.0)))
        print(f"  {time.time() - t0:.0f}s")
