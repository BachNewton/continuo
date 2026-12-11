"""A digital version of Chris Wolstenholme's (Muse) reported bass setup around
"Survival" (The 2nd Law, 2012).

Reported (MuseWiki, Equipboard; fan-compiled, unverified for this exact song):
Status signature bass (graphite, active electronics) in standard tuning; on The 2nd
Law a Way Huge Pork Loin overdrive; a Big Muff fuzz in many of his sounds.
Measured: the Survival bass stem has a very deep sub (30-60 Hz share -6 dB), little
low-mid, and scooped mids: a big clean bottom with fuzz on top, not a mid-heavy grind.

Stages:
  bass     34" standard tuning (E1 A1 D2 G2), active pickup: flat, bright, deep
  split    clean path: compressed, low-passed: the sub foundation
           dirty path: Pork Loin-style overdrive into a Big Muff-style fuzz
           (hard clipping, its scooped tone stack), into a bass cab
  blend    clean + dirty
"""
from dataclasses import replace

import numpy as np

from . import SR
from .bass import FINGER, INCH, PICK, Bass, render_riff
from .fx import clip_stage, eq, rms_normalize
from .kerr import compress

STATUS = replace(
    Bass(), scale=34 * INCH, tuning=(28, 33, 38, 43),
    inharmonicity=tuple(b / 3 for b in Bass().inharmonicity),
    pickup_from_bridge=3.5 * INCH, pickup_width=0.7 * INCH,
    pickup_resonance_hz=6000.0, pickup_q=0.8,   # active electronics: flat, extended top
    sustain_t60=(6.0, 5.5, 5.0, 4.5),           # graphite neck: long, even sustain
)


def pork_loin(x, drive_db=18.0, blend=0.6):
    """Overdrive with a clean blend: low end stays intact, mids get hair."""
    d = clip_stage(eq(x, ("highpass", 150, 0.7), ("peak", 900, 0.8, 4)), drive_db, bias=0.1)
    d = eq(d, ("lowpass", 5000, 0.7))
    return rms_normalize(blend * rms_normalize(d) + (1 - blend) * rms_normalize(x))


def big_muff(x, sustain_db=34.0, tone=0.5):
    """Big Muff style: two hard clipping stages, then its famous scooped tone stack
    (a dip around 1 kHz). tone 0 = darker, 1 = brighter."""
    y = clip_stage(eq(x, ("highpass", 100, 0.7)), sustain_db * 0.5, bias=0.05, hard=0.8)
    y = eq(y, ("lowpass", 6000, 0.7))
    y = clip_stage(y, sustain_db * 0.5, bias=-0.05, hard=0.8)
    return eq(y, ("peak", 1000, 0.6, -9), ("lowshelf", 250, 0.7, 3 - 4 * tone),
              ("highshelf", 2500, 0.7, -3 + 6 * tone))


def bass_cab_deep(x, top_hz=4500.0):
    return eq(x, ("highpass", 30, 0.8), ("peak", 60, 1.0, 3), ("lowpass", top_hz, 0.7), ("lowpass", top_hz * 1.2, 0.7))


def clank(riff, bpm, n_samples, level=1.0, seed=0, sr=SR):
    """Playing noise a real bass makes on every note: the string slapping the frets and
    the finger or pick scraping it. A short burst of band-passed noise per note, louder
    on accents, different each time. Distortion turns this into much of the character."""
    from scipy import signal as sg

    from .riff import parse_riff

    rng = np.random.default_rng(seed + 99)
    events, _ = parse_riff(riff)
    step = 60.0 / bpm / 4
    out = np.zeros(n_samples)
    sos = sg.butter(2, [700, 3500], btype="band", fs=sr, output="sos")
    for s, _, _, _, accent in events:
        k = int(rng.uniform(0.008, 0.02) * sr)
        burst = rng.normal(0, 1, k) * np.exp(-np.arange(k) / (rng.uniform(0.002, 0.006) * sr))
        burst = sg.sosfilt(sos, burst) * (1.0 if accent else rng.uniform(0.4, 0.8))
        i = int(s * step * sr)
        out[i:i + k] += burst[: max(0, n_samples - i)]
    return level * out


def envelope_filter(x, base_hz=250.0, sweep_hz=2500.0, q=4.0, sr=SR):
    """Auto-wah: a resonant low-pass whose cutoff follows the playing. Each note opens the
    filter and it closes as the note decays: the vocal "quack" of a bass envelope filter."""
    from scipy import signal as sg

    env = np.abs(x)
    env = sg.lfilter([1 - np.exp(-1 / (0.15 * sr))], [1, -np.exp(-1 / (0.15 * sr))], env)
    env = env / (np.percentile(env, 99) + 1e-9)
    out = np.zeros_like(x)
    zi = np.zeros((1, 2))
    hop = int(0.005 * sr)
    for i in range(0, len(x), hop):
        fc = min(base_hz + sweep_hz * min(env[i], 1.5), 0.45 * sr)
        w0 = 2 * np.pi * fc / sr
        alpha = np.sin(w0) / (2 * q)
        cw = np.cos(w0)
        b = np.array([(1 - cw) / 2, 1 - cw, (1 - cw) / 2])
        a = np.array([1 + alpha, -2 * cw, 1 - alpha])
        sos = np.concatenate([b / a[0], a / a[0]])[None, :]
        out[i:i + hop], zi = sg.sosfilt(sos, x[i:i + hop], zi=zi)
    return out


def synth_layer(riff, bpm, tuning=(28, 33, 38, 43)):
    """A synth pedal tracking the bass (Akai Deep Impact-style): a saw/square voice an
    octave down plus at pitch, through a resonant filter that pings on each note. Here
    the tracking is perfect: the synth plays the same riff."""
    from .voice import BassVoice
    from .voice import render_riff as synth_riff

    v = BassVoice(sub_level=1.0, body_level=1.0, wave=0.6, cutoff_hz=500.0, env_hz=3000.0,
                  env_decay=0.09, resonance=2.5, drive=2.0, top_hz=5000.0)
    return synth_riff(riff, bpm, v, tuning=tuning)


def wolstenholme_rig(riff, bpm, pick=False, dirty=0.8, muff_tone=0.5, overdrive=True, seed=0,
                     dirty_top_hz=None, sub_db=0.0, character=0.0, amp_stage=False, humanize=1.0,
                     env_filter=False, octave_fuzz=0.0, synth=0.0, cab_top_hz=4500.0, stereo=False,
                     presence_db=0.0):
    """dirty_top_hz: low-pass on the fuzz path (darker fuzz). sub_db: shelf on the clean
    path below 70 Hz (more sub). character: level of fret clank / scrape mixed into the DI
    (before the dirt). amp_stage: the fuzz feeds a two-stage amp (filters between stages)
    instead of going straight to the cab. humanize: how unevenly the notes are played."""
    di = rms_normalize(render_riff(riff, bpm, STATUS, PICK if pick else FINGER, seed=seed, humanize=humanize))
    if character:
        di = di + character * 0.1 * clank(riff, bpm, len(di), seed=seed) / 0.1 * np.sqrt(np.mean(di**2)) / 0.3
    clean = eq(compress(rms_normalize(di), threshold_db=-24, ratio=4), ("lowpass", 220, 0.7), ("lowpass", 220, 0.7))
    d = pork_loin(di) if overdrive else di
    d = big_muff(d, tone=muff_tone)
    if amp_stage:
        from .fx import amp
        d = amp(rms_normalize(d), gain_db=14, tight_hz=60, mids_db=2, treble_db=-2)
    d = bass_cab_deep(d, cab_top_hz)
    if presence_db:
        d = eq(d, ("peak", 2500, 0.8, presence_db), ("highshelf", 6000, 0.7, presence_db * 0.6))
    if dirty_top_hz:
        d = eq(d, ("lowpass", dirty_top_hz, 0.7), ("lowpass", dirty_top_hz, 0.7))
    if sub_db:
        clean = eq(clean, ("lowshelf", 70, 0.7, sub_db))
    if env_filter:
        d = envelope_filter(d)
    out = rms_normalize(clean) + dirty * rms_normalize(d)
    if octave_fuzz:  # an octave-up voice, fuzzed hard: the Muse "screaming bass" layer
        from .bass import render_riff as rr
        o = rms_normalize(rr(riff, bpm, STATUS, PICK if pick else FINGER, seed=seed, humanize=humanize, transpose=12))
        o = bass_cab_deep(big_muff(o, sustain_db=40, tone=0.6), cab_top_hz)
        n = min(len(out), len(o))
        out = out[:n] + octave_fuzz * rms_normalize(o[:n])
    if synth:
        s = synth_layer(riff, bpm)
        n = min(len(out), len(s))
        out = out[:n] + synth * rms_normalize(s[:n])
    if stereo:
        # two "amps": the dirt path re-voiced per side (one brighter, one darker, the
        # right one 11 ms later), the clean sub stays in the middle
        n = len(out)
        dl = rms_normalize(eq(d[:n], ("highshelf", 2000, 0.7, 3)))
        dr = rms_normalize(eq(d[:n], ("peak", 600, 0.8, 3), ("highshelf", 2000, 0.7, -2)))
        lag = int(0.011 * SR)
        dr = np.concatenate([np.zeros(lag), dr])[:n]
        side = dirty * 0.6
        return np.stack([out + side * (dl - dr), out + side * (dr - dl)], axis=1)
    return np.stack([out, out], axis=1)
