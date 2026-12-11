"""A digital version of Mike Kerr's (Royal Blood) reported bass rig.

Reported (Guitar World, MusicRadar, Mixdown, Equipboard): a short-scale bass (Gretsch
Junior Jet, later a signature Fender Jaguar bass with Wide-Range humbuckers) -> EHX
POG2 octave generator (two of them) -> the signal split between guitar amps (e.g. a
Fender Supersonic) and bass amps (e.g. a Bassman). Possibly a fuzz/wah (EHX Cock
Fight) and a JHS Colour Box. "I use octave pedals and guitar amps"; the routing is
what matters. The exact settings aren't public, so these are informed guesses.

Stages:
  bass      30" short scale, bridge-ish wide humbucker, played with a pick
  POG2      dry + octave up, blended. Two ways to make the octave:
              "perfect": the same performance re-rendered 12 semitones up
              "pog": the DI pitch-shifted by a phase vocoder, as the pedal does; its
                     smearing and warble on fast notes is part of the POG's sound
  split     A: POG out -> optional fuzz -> cranked Fender-style guitar amp -> 2x12 cab
            B: dry bass -> warm tube bass amp (mild breakup) -> 4x10 cab
"""
from dataclasses import replace

import librosa
import numpy as np

from . import SR
from .bass import INCH, PICK, Bass, render_riff
from .fx import amp, clip_stage, eq, fuzz, guitar_cab, rms_normalize

def render_kerr_riff(text, bpm, bass=None, pluck=None, transpose=0, humanize=1.0, seed=0, sr=SR,
                     bend=2.0, tuning=None):
    """Riff with techniques (continuo.riff.parse_riff_ex): picked notes, hammer-ons and
    pull-offs (no pick attack, a little softer), and whole-tone bends."""
    from .bass import note, pickup_filter
    from .riff import parse_riff_ex

    bass, pluck = bass or SHORT_SCALE, pluck or KERR_PICK
    if tuning:
        bass = replace(bass, tuning=tuple(tuning))
    legato = replace(pluck, click=0.0, hardness_hz=pluck.hardness_hz * 0.35)
    rng = np.random.default_rng(seed)
    events, steps = parse_riff_ex(text)
    step_s = 60.0 / bpm / 4
    out = np.zeros(int((steps * step_s + 1.0) * sr))
    for step, n_steps, string, fret, accent, tech in events:
        p = legato if tech == "legato" else pluck
        vel = (0.95 if accent else 0.8) * (0.75 if tech == "legato" else 1.0)
        vel = float(np.clip(vel + humanize * rng.normal(0, 0.04), 0.2, 1))
        p = replace(p, from_bridge=p.from_bridge * (1 + humanize * rng.normal(0, 0.06)))
        x = note(bass, p, string, fret + transpose, vel, n_steps * step_s * 0.95, tail=0.3, sr=sr,
                 seed=int(rng.integers(1 << 31)),
                 bend_semis=bend if tech == "bend" else 0.0, bend_delay=0.05, bend_time=0.13)
        i = max(0, int((step * step_s + humanize * rng.normal(0, 0.004)) * sr))
        out[i:i + len(x)] += x[: len(out) - i]
    return pickup_filter(out, bass, sr)


SHORT_SCALE = replace(
    Bass(), scale=30 * INCH,
    inharmonicity=tuple(b / 3 for b in Bass().inharmonicity),   # avoid the "pling"
    pickup_from_bridge=2.2 * INCH, pickup_width=0.8 * INCH,     # wide-range humbucker
    pickup_resonance_hz=3000.0, pickup_q=1.3,
)
KERR_PICK = replace(PICK, click=1.5)


def octave_up(di, bpm, riff, method="pog", sr=SR, **riff_kw):
    """perfect: re-rendered 12 up. pog: phase-vocoder shift (smears attacks, partials
    beat: Kyle hears a metallic wobble). pog-smooth: the same with a 4x longer analysis
    window, which resolves low partials cleanly at the cost of softer attacks.
    analog: full-wave rectifier, the classic analog octave-up (Octavia): folding the
    wave's negative half up doubles its frequency, with a gritty ring of its own."""
    from scipy import signal as sg

    if method == "perfect":
        return rms_normalize(render_kerr_riff(riff, bpm, transpose=12, **riff_kw))
    if method == "analog":
        x = eq(di, ("lowpass", 600, 0.7), ("lowpass", 600, 0.7))  # rectifiers like simple waves
        y = np.abs(x)
        y = sg.sosfilt(sg.butter(2, 60, btype="high", fs=sr, output="sos"), y)  # lose the DC
        return rms_normalize(eq(y, ("lowpass", 5000, 0.7)))
    n_fft, hop = (8192, 512) if method == "pog-smooth" else (2048, 256)
    return rms_normalize(librosa.effects.pitch_shift(di.astype(np.float32), sr=sr, n_steps=12,
                                                     n_fft=n_fft, hop_length=hop))


def pog2(di, oct_up, dry=0.7, up=1.0):
    """POG2-style blend: dry and the octave-up voice, then a gentle low-pass, as the
    pedal's filter is usually set to tame the octave's fizz."""
    return eq(rms_normalize(dry * rms_normalize(di) + up * oct_up), ("lowpass", 6000, 0.7))


def fender_guitar_amp(x, gain_db=30.0):
    """Cranked Fender-style amp: bright, scooped mids (Fender tone stack), loose
    low end, plus a 2x12 cab."""
    x = eq(x, ("highpass", 90, 0.7), ("highshelf", 2500, 0.7, 3))
    y = clip_stage(x, gain_db * 0.6, bias=0.1)
    y = eq(y, ("lowpass", 7000, 0.7))
    y = clip_stage(y * 1.2, gain_db * 0.4, bias=-0.05)
    y = eq(y, ("lowshelf", 150, 0.7, 2), ("peak", 500, 0.8, -5), ("peak", 2200, 1.0, 3))
    return eq(y, ("highpass", 80, 0.8), ("peak", 120, 1.0, 3), ("peak", 2500, 1.3, 4),
              ("lowpass", 5500, 0.7), ("lowpass", 7000, 0.7))     # 2x12 cab


def tube_bass_amp(x, drive_db=12.0):
    """Warm tube bass amp just breaking up, plus a 4x10 cab."""
    y = clip_stage(eq(x, ("lowshelf", 100, 0.7, 3)), drive_db, bias=0.15)
    return eq(y, ("highpass", 35, 0.8), ("peak", 80, 1.0, 3), ("peak", 1500, 1.2, 2),
              ("lowpass", 4500, 0.7), ("lowpass", 5000, 0.7))     # 4x10 cab


def compress(x, threshold_db=-18.0, ratio=4.0, attack_ms=10.0, release_ms=120.0, sr=SR):
    """Feed-forward compressor: holds the low end at a steady, sustained level."""
    from scipy import signal as sg

    env = np.abs(x)
    a = np.exp(-1 / (attack_ms / 1000 * sr))
    r = np.exp(-1 / (release_ms / 1000 * sr))
    # one-pole follower, attack and release approximated by two passes
    fast = sg.lfilter([1 - a], [1, -a], env)
    slow = sg.lfilter([1 - r], [1, -r], env)
    level = 20 * np.log10(np.maximum(np.maximum(fast, slow), 1e-9))
    over = np.maximum(level - threshold_db, 0)
    gain = 10 ** (-over * (1 - 1 / ratio) / 20)
    return x * gain


def heavy_bass_amp(x):
    """Deeper bass path: low shelf for chest weight, scooped low mids so the weight
    stays clean, compression for sustain, and a big cab that goes deep."""
    x = eq(x, ("lowshelf", 90, 0.7, 6), ("peak", 350, 0.9, -4))
    x = compress(rms_normalize(x), threshold_db=-22, ratio=4)
    y = clip_stage(x, 10.0, bias=0.15)
    return eq(y, ("highpass", 30, 0.8), ("peak", 65, 1.0, 4), ("peak", 1500, 1.2, 1),
              ("lowpass", 4000, 0.7), ("lowpass", 4500, 0.7))


def dark_guitar_amp(x, gain_db=36.0):
    """A second, darker, mid-heavy British-style amp (fx.amp) into a 4x12: contrasts the
    bright Fender so the two layer instead of doubling."""
    return guitar_cab(amp(x, gain_db=gain_db, tight_hz=110, mids_db=5, treble_db=-3), top_hz=5000)


def kerr_rig(riff, bpm, octave="pog", guitar_fuzz=False, guitar_level=1.0, seed=0,
             sub_octave=0.0, heavy_bass=False, second_amp=None, second_level=0.8,
             guitar_gain=30.0, second_gain=36.0, fuzz_gain=26.0, fuzz_tone=3500.0, top_grit=0.0,
             bass_fuzz=0.0, tuning=None, bend=2.0, wide=False):
    """sub_octave: level of a POG-style octave-down voice blended into the bass path
    (the same performance 12 semitones down). heavy_bass: the deeper bass amp.
    second_amp: an octave method ("analog", ...) for a second POG feeding a second,
    darker guitar amp, panned opposite the first: Kerr runs two POGs and several amps.
    guitar_gain / second_gain / fuzz_gain / fuzz_tone: how hard and bright the dirt is.
    top_grit: level of an exciter on the guitar side: the highs (above ~1.5 kHz) split
    off, saturated hard, and blended back, so the top end gets rough on its own.
    bass_fuzz: level of a fuzz in parallel on the bass path (low-passed, so it adds a
    growling, furry midrange to the low end without thinning it).
    wide: the bass amp stays dead centre (a mono low end); the guitar-amp side is
    voiced twice, brighter left and mid-heavy right, the right 11 ms late: two amps
    in a room. (Kyle on the Muse rig: "something about the wide is doing magic.")"""
    if second_amp:
        di = rms_normalize(render_kerr_riff(riff, bpm, seed=seed, tuning=tuning, bend=bend))
        a2 = dark_guitar_amp(pog2(di, octave_up(di, bpm, riff, second_amp, tuning=tuning, bend=bend)), gain_db=second_gain)
        if top_grit:
            a2 = a2 + top_grit * _grit(a2)
        main = kerr_rig(riff, bpm, octave, guitar_fuzz, guitar_level, seed, sub_octave, heavy_bass,
                        guitar_gain=guitar_gain, fuzz_gain=fuzz_gain, fuzz_tone=fuzz_tone, top_grit=top_grit,
                        bass_fuzz=bass_fuzz, tuning=tuning, bend=bend, wide=wide)
        n = min(len(main), len(a2))
        a2 = rms_normalize(a2[:n]) * second_level
        if wide:  # the second amp spread too: left dry, right 7 ms later
            lag = int(0.007 * SR)
            return main[:n] + np.stack([0.5 * a2, 0.5 * np.concatenate([np.zeros(lag), a2])[:n]], axis=1)
        return main[:n] + np.stack([0.3 * a2, 0.7 * a2], axis=1)
    di = rms_normalize(render_kerr_riff(riff, bpm, seed=seed, tuning=tuning, bend=bend))
    a = pog2(di, octave_up(di, bpm, riff, octave, tuning=tuning, bend=bend))
    if guitar_fuzz:
        a = rms_normalize(fuzz(a, gain_db=fuzz_gain, tone_hz=fuzz_tone))
    a = fender_guitar_amp(a, gain_db=guitar_gain)
    if top_grit:
        a = a + top_grit * _grit(a)
    bass_in = di
    if sub_octave:
        sub = rms_normalize(render_kerr_riff(riff, bpm, seed=seed, transpose=-12, tuning=tuning, bend=bend))
        bass_in = rms_normalize(di + sub_octave * sub)
    b = heavy_bass_amp(bass_in) if heavy_bass else tube_bass_amp(bass_in)
    if bass_fuzz:
        f = eq(fuzz(bass_in, gain_db=32, tone_hz=1800), ("lowpass", 2500, 0.7))
        b = rms_normalize(b) + bass_fuzz * rms_normalize(f[:len(b)])
    n = min(len(a), len(b))
    # guitar amp a touch left, bass amp a touch right: two amps in a room
    ga, bb = rms_normalize(a[:n]) * guitar_level, rms_normalize(b[:n])
    if wide:
        gl = rms_normalize(eq(ga, ("highshelf", 2000, 0.7, 3))) * guitar_level
        gr = rms_normalize(eq(ga, ("peak", 600, 0.8, 3), ("highshelf", 2000, 0.7, -2))) * guitar_level
        lag = int(0.011 * SR)
        gr = np.concatenate([np.zeros(lag), gr])[:n]
        return np.stack([bb + gl, bb + gr], axis=1)
    return np.stack([0.6 * ga + 0.4 * bb, 0.4 * ga + 0.6 * bb], axis=1)


def _grit(x):
    """Exciter: the band above ~1.5 kHz, saturated hard (oversampled), then trimmed
    above 8 kHz so it adds rasp, not hiss. Returned at the input's RMS."""
    hi = eq(x, ("highpass", 1500, 0.7), ("highpass", 1500, 0.7))
    g = clip_stage(rms_normalize(hi), 24.0, bias=0.1, hard=0.4)
    g = eq(g, ("lowpass", 8000, 0.7))
    return rms_normalize(g, np.sqrt(np.mean(x**2)))