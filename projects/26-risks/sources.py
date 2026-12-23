"""The fused switch-collapse (combine.py, "4-fused") played on other instruments and
effect chains. Kyle: "you should try different instruments with different effects."

    .venv\\Scripts\\python projects\\26-risks\\sources.py [strings synth fuzzbass organ]

Bars 1-16 are the same plan for every source: a held B chord, kill-switched and
pitch-stepped (B D E F, the octave jumps, the dive). Each source renders its own real
notes at every pitch step (no phase-vocoder shifting), re-struck each bar so it holds.
The switch comes before the effects, as on a pedalboard. Bars 17-20 stay the picked
top-66 guitar return, the payoff, with the same drums.

  6-strings    contrabass + cello sections (VSCO 2), clean, into a long plate:
               heavy meeting beautiful, the strings stuttering like a machine
  7-synth      our analog saw voice, wavefolded and bitcrushed, a dotted-8th delay and
               chorus: the NIN end of Muse
  8-fuzzbass   the Wolstenholme rig at full wall (fuzz, synth layer, octave fuzz, wide)
  9-organ      VSCO's loud organ through a fuzz pedal and a guitar cab, a fast chorus
               standing in for a Leslie
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from combine import (BAR_S, BARS, BPM, COLLAPSE, HELD, HIT, PICKED_RETURN, STUTTER,  # noqa: E402
                     active_level, dive, drums, fit, plan_from_tokens)
from pieces import OUT, finish, level, report, write_wav  # noqa: E402

from continuo import SR  # noqa: E402
from continuo.fx import bitcrush, downsample, eq, fuzz, guitar_cab, rms_normalize, wavefold  # noqa: E402
from continuo.mix import plate  # noqa: E402
from continuo.muse_rig import add_sub, render_riff  # noqa: E402
from continuo.sampler import vsco  # noqa: E402
from continuo.space import chorus, delay, room  # noqa: E402

PLAN = plan_from_tokens(COLLAPSE) + HIT + STUTTER + HELD          # 16 bars of 32nds
SHIFTS = sorted({s for o, s in PLAN if o})
HELD_BARS = 16
TOTAL = int((HELD_BARS * BAR_S + 2.0) * SR)


def held(strike):
    """strike(bar_start_s, shift) -> stereo audio of the chord, struck at that time.
    Returns {shift: (TOTAL, 2)} with the chord re-struck every bar."""
    out = {}
    for s in SHIFTS:
        buf = np.zeros((TOTAL, 2), np.float32)
        for b in range(HELD_BARS):
            x = strike(s)
            i = int(b * BAR_S * SR)
            buf[i:i + len(x)] += x[: TOTAL - i]
        out[s] = buf
    return out


def switch(renders):
    """Gate and pitch-step pre-rendered held chords by PLAN (1 ms ramps)."""
    from scipy.signal import lfilter
    per = BAR_S / 32
    idx = np.minimum((np.arange(TOTAL) / SR / per).astype(int), len(PLAN) - 1)
    opened = np.array([o for o, _ in PLAN], np.float32)[idx]
    shifts = np.array([s for _, s in PLAN])[idx]
    a = np.exp(-1 / (0.001 * SR))
    smooth = lambda v: lfilter([1 - a], [1, -a], v)  # noqa: E731
    out = sum(renders[s] * smooth((shifts == s).astype(np.float32))[:, None] for s in SHIFTS)
    return dive(out * smooth(opened)[:, None], 15)


def st(x):
    return np.stack([x, x], axis=1) if x.ndim == 1 else x


# --- sources --------------------------------------------------------------------------------
def strings():
    cb, vc = vsco("ContrabassSusVB", extend=True), vsco("CelloEnsSusVib", extend=True)

    def strike(s):
        parts = [cb.note(35 + s, 118, BAR_S * 1.02), vc.note(42 + s, 112, BAR_S * 1.02),
                 vc.note(47 + s, 108, BAR_S * 1.02)]
        n = min(len(p) for p in parts)
        return sum(p[:n] for p in parts)
    x = switch(held(strike))
    wet = plate(x, decay_s=2.4, predelay_ms=25)
    n = min(len(x), len(wet))
    return x[:n] + 0.35 * wet[:n]


def synth():
    from continuo.synth import analog
    rng = np.random.default_rng(3)

    def strike(s):
        parts = [analog(m + s, 0.95, BAR_S * 1.02, rng, release=0.02) for m in (35, 42, 47, 59)]
        n = min(len(p) for p in parts)
        return st(sum(p[:n] for p in parts))
    x = switch(held(strike))
    # At 2.5 folds and 7 bits this was a plain dark saw (presence -23 dB, like the strings);
    # 6 folds, an 8 kHz sample-and-hold (aliasing) and 5 bits make it a different animal.
    y = np.stack([bitcrush(downsample(wavefold(x[:, c], 6.0), 8000), 5) for c in (0, 1)], axis=1)
    y = np.stack([eq(y[:, c], ("highpass", 60, 0.7), ("lowpass", 7000, 0.7)) for c in (0, 1)], axis=1)
    y = chorus(y, depth_ms=3.0, rate_hz=0.4, mix=0.4)
    return delay(y, 0.75 * 60 / BPM, feedback=0.35, mix=0.25)


def fuzzbass():
    from continuo.wolstenholme import wolstenholme_rig
    full = dict(dirty=0.8, muff_tone=0.6, sub_db=5, cab_top_hz=9000.0, presence_db=3.0,
                synth=0.6, stereo=True, octave_fuzz=0.5)
    renders = {}
    for s in SHIFTS:       # the rig renders a whole riff: every bar a fresh strike, held
        line = " ".join([f">{7 + s}" + " -" * 15] * HELD_BARS)
        x = wolstenholme_rig(line, BPM, **full)
        renders[s] = fit(x, TOTAL).astype(np.float32)
    return switch(renders)


def organ():
    org = vsco("OrganLoud", extend=True)

    def strike(s):
        parts = [org.note(m + s, 120, BAR_S * 1.02) for m in (47, 54, 59)]
        n = min(len(p) for p in parts)
        return sum(p[:n] for p in parts)
    x = switch(held(strike))
    y = np.stack([guitar_cab(fuzz(rms_normalize(x[:, c]), gain_db=28, tone_hz=3500), top_hz=6000)
                  for c in (0, 1)], axis=1)
    y = chorus(y, depth_ms=1.5, rate_hz=5.5, mix=0.5)
    return room(y, mix=0.2, rt60=0.8)


SOURCES = {"strings": ("6-strings", strings), "synth": ("7-synth", synth),
           "fuzzbass": ("8-fuzzbass", fuzzbass), "organ": ("9-organ", organ)}

if __name__ == "__main__":
    import time
    keys = [a for a in sys.argv[1:] if a in SOURCES] or list(SOURCES)
    n = int((BARS * BAR_S + 3) * SR)
    ret = fit(active_level(render_riff(PICKED_RETURN, BPM), 16, 20), n) * 1.3
    kit_ = level(drums()) * 0.85
    line = " ".join([">7" + " -" * 15] * 13 + [">7" + " ." * 15] + [". " * 15 + "."] * 2)
    for key in keys:
        t0 = time.time()
        name, fn = SOURCES[key]
        x = st(fn())
        if key != "fuzzbass":                 # the fuzz bass is its own low end
            x = add_sub(x, line, BPM)
        gtr = fit(active_level(x, 0, 16), n) + ret
        report(write_wav(OUT / f"{name}.wav", finish([gtr, kit_], BARS, BAR_S, 3.0)))
        print(f"  {time.time() - t0:.0f}s")
