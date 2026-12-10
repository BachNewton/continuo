"""A sung voice from scratch: source-filter synthesis.

The source is the vocal folds: a stream of harmonics of the sung pitch, falling off
with frequency (a soft, rounded glottal pulse), plus breath: turbulence noise that
puffs once per vocal-fold cycle. The filter is the vocal tract: five resonances
(formants) whose positions are the vowel. Moving them moves "oo" to "ah".

What makes it read as a *person* rather than an oscillator is mostly in the pitch:
  scoop     each note starts a little flat and slides up to the target
  glide     legato notes slide into each other
  vibrato   arrives late in a held note, at ~5 Hz, and grows
  drift     a slow wander of a few cents; nobody sits exactly on pitch
and in the breath: how much air is mixed in, and how it follows the vowel.

Chino Moreno's characteristic sound leans breathy and airy (lots of aspiration, a
soft, dark source), with long held vowels, slides, and a tendency to hover.
"""
from dataclasses import dataclass

import numpy as np
from scipy import signal

from . import SR

# Formant frequencies and bandwidths (Hz) for a male voice; F4 and F5 roughly fixed.
VOWELS = {
    "u": ((300, 870, 2240, 3300, 4000), (60, 90, 120, 180, 220)),     # oo
    "o": ((570, 840, 2410, 3300, 4000), (70, 90, 120, 180, 220)),     # oh
    "a": ((730, 1090, 2440, 3400, 4000), (90, 110, 130, 180, 220)),   # ah
    "e": ((530, 1840, 2480, 3400, 4000), (70, 100, 130, 180, 220)),   # eh
    "i": ((270, 2290, 3010, 3500, 4100), (60, 100, 140, 180, 220)),   # ee
    "m": ((250, 1100, 2300, 3300, 4000), (60, 300, 300, 300, 300)),   # hum (closed mouth)
}


@dataclass(frozen=True)
class Voice:
    tilt: float = 1.0          # source roll-off beyond -12 dB/oct: higher = softer, darker
    breath: float = 0.35       # aspiration noise level: 0 = pressed, 1 = mostly air
    scoop_semis: float = 1.2   # how far below the note each attack starts
    scoop_ms: float = 90.0
    glide_ms: float = 70.0     # legato slide between notes
    vibrato_hz: float = 5.2
    vibrato_cents: float = 30.0
    vibrato_delay: float = 0.35  # seconds into a note before vibrato starts
    drift_cents: float = 8.0
    attack_ms: float = 70.0
    release_ms: float = 180.0
    formant_shift: float = 1.0   # >1 shorter vocal tract (younger/brighter), <1 darker


def _cascade_mag(f, F, B):
    """Magnitude of a cascade of formant resonators (unity at DC), Klatt-style."""
    g = np.ones_like(f)
    for Fk, Bk in zip(F, B):
        g = g * Fk**2 / np.sqrt((Fk**2 - f**2) ** 2 + (Bk * f) ** 2)
    return g


def _tracks(notes, bpm, v, total, rng, sr):
    """Per-sample pitch (Hz), formants (5 x n), bandwidths, and loudness."""
    beat = 60 / bpm
    t = np.arange(total) / sr
    midi = np.full(total, np.nan)
    amp = np.zeros(total)
    vib = np.zeros(total)
    vowel_idx = np.zeros(total, int)
    inten = np.full(total, np.nan)
    names = list(VOWELS)
    for k, nt in enumerate(notes):
        start, dur, m, vowel = nt[:4]
        opts = nt[4] if len(nt) > 4 else {}
        a, b = int(start * beat * sr), int((start + dur) * beat * sr)
        legato = k > 0 and abs(notes[k - 1][0] + notes[k - 1][1] - start) < 1e-6
        tt = t[a:b] - t[a]
        prev = notes[k - 1][2] if legato else m - opts.get("scoop", v.scoop_semis)
        tau = (v.glide_ms if legato else opts.get("scoop_ms", v.scoop_ms)) / 1000 / 3
        midi[a:b] = m + (prev - m) * np.exp(-tt / tau)
        if opts.get("fall"):  # a slide down off the end of the note
            fall_s = opts.get("fall_ms", 300) / 1000
            r = np.clip((tt - (tt[-1] - fall_s)) / fall_s, 0, 1) if len(tt) else tt
            midi[a:b] -= opts["fall"] * r * r * (3 - 2 * r)
        if opts.get("detune") and len(tt):  # held out of tune, then resolved
            q = np.clip((tt / tt[-1] - opts.get("resolve_at", 0.7)) / 0.15, 0, 1)
            midi[a:b] += opts["detune"] / 100 * (1 - q * q * (3 - 2 * q))
        if "intensity" in opts:
            inten[a:b] = opts["intensity"]
        ramp = np.clip((tt - v.vibrato_delay) / 0.5, 0, 1)
        vib[a:b] = ramp
        env = np.minimum(1, tt / (v.attack_ms / 1000)) if not legato else np.ones_like(tt)
        amp[a:b] = np.maximum(amp[a:b], env)
        vowel_idx[a:b] = names.index(vowel)
        # release tail after the note when the next note isn't legato
        nxt = notes[k + 1] if k + 1 < len(notes) else None
        m = midi[b - 1] if b > a else m  # the tail keeps wherever the note ended
        if not (nxt and abs(start + dur - nxt[0]) < 1e-6):
            r = int(v.release_ms / 1000 * sr * 3)
            rt = np.arange(min(r, total - b)) / sr
            amp[b:b + len(rt)] = np.maximum(amp[b:b + len(rt)], np.exp(-rt / (v.release_ms / 1000)))
            midi[b:b + len(rt)] = m
            vowel_idx[b:b + len(rt)] = names.index(vowel)
            if "intensity" in opts:
                inten[b:b + len(rt)] = opts["intensity"]
    midi = np.nan_to_num(midi, nan=np.nanmean(midi))
    drift = np.cumsum(rng.normal(0, 1, total))
    drift = signal.sosfilt(signal.butter(1, 0.7, fs=sr, output="sos"), drift)
    drift = drift / (np.std(drift) + 1e-9) * v.drift_cents / 100
    cents = vib * v.vibrato_cents / 100 * np.sin(2 * np.pi * v.vibrato_hz * t + rng.uniform(0, 6.28))
    f0 = 440 * 2 ** ((midi + drift + cents - 69) / 12)
    # vowels glide too: smooth the formant targets over ~80 ms
    F = np.array([[VOWELS[names[i]][0][j] for i in vowel_idx] for j in range(5)], float) * v.formant_shift
    B = np.array([[VOWELS[names[i]][1][j] for i in vowel_idx] for j in range(5)], float)
    sm = signal.butter(1, 4.0, fs=sr, output="sos")
    F = signal.sosfiltfilt(sm, F, axis=1)
    B = signal.sosfiltfilt(sm, B, axis=1)
    return f0, F, B, amp, inten


def sing(notes, bpm: float, v: Voice = Voice(), seed: int = 0, sr: int = SR) -> np.ndarray:
    """notes: [(start_beat, length_beats, midi, vowel[, opts])] with vowel in VOWELS.
    opts (optional dict): scoop (semitones below to start), scoop_ms, fall (semitones
    to slide down off the end), fall_ms, detune (cents to hold the note out of tune,
    e.g. -40), resolve_at (fraction of the note where it slides into tune), intensity
    (0 whisper, ~0.45 croon, ~0.8 belt, 1 scream). Mono."""
    rng = np.random.default_rng(seed)
    end = max(n[0] + n[1] for n in notes) * 60 / bpm
    total = int((end + 1.0) * sr)
    f0, F, B, amp, inten = _tracks(notes, bpm, v, total, rng, sr)
    return _render(f0, F, B, amp, v, rng, sr, inten=inten if np.isfinite(inten).any() else None)


def sing_contour(f0_hz, voiced, level, hop_s, vowel="o", v: Voice = Voice(), seed: int = 0,
                 sr: int = SR) -> np.ndarray:
    """Sing a given pitch curve: f0_hz / voiced / level are per-frame arrays (e.g. from a
    pitch tracker on a real vocal), hop_s apart. Our voice, someone else's melody: every
    bend, scoop and fall of the curve is kept; pitch-related Voice settings are ignored."""
    rng = np.random.default_rng(seed)
    n_frames = len(f0_hz)
    total = int(n_frames * hop_s * sr)
    tf = np.arange(n_frames) * hop_s
    ts = np.arange(total) / sr
    f = np.array(f0_hz, float)
    good = np.isfinite(f) & np.asarray(voiced, bool)
    f = np.interp(tf, tf[good], f[good])  # glide through unvoiced gaps
    f0 = np.interp(ts, tf, f)
    gate = np.interp(ts, tf, good.astype(float))
    gate = signal.sosfiltfilt(signal.butter(1, 25, fs=sr, output="sos"), gate)  # ~10 ms edges
    lv = np.interp(ts, tf, np.asarray(level, float))
    amp = np.clip(gate, 0, 1) * lv / (lv.max() + 1e-12)
    F0, B0 = VOWELS[vowel]
    F = np.repeat(np.array(F0, float)[:, None] * v.formant_shift, total, axis=1)
    B = np.repeat(np.array(B0, float)[:, None], total, axis=1)
    return _render(f0, F, B, amp, v, rng, sr)


def _render(f0, F, B, amp, v, rng, sr, inten=None):
    total = len(f0)
    if inten is not None:
        inten = np.nan_to_num(inten, nan=0.5)
        inten = signal.sosfiltfilt(signal.butter(1, 8, fs=sr, output="sos"), inten)
        scream = np.clip((inten - 0.72) / 0.28, 0, 1)
        # a screamed voice can't hold its pitch: fast, rough jitter
        jit = signal.sosfilt(signal.butter(2, 120, fs=sr, output="sos"), rng.normal(0, 1, total))
        f0 = f0 * (1 + 0.02 * scream * jit / (np.std(jit) + 1e-9))
        tilt = v.tilt * (1.7 - 1.3 * inten)  # louder = brighter, more pressed
    else:
        tilt = np.full(total, v.tilt)
    phase = 2 * np.pi * np.cumsum(f0) / sr

    # voiced part: harmonics through the formant cascade
    voiced = np.zeros(total)
    n_max = int(min(9000, 0.45 * sr) / f0.min())
    for n0 in range(1, n_max + 1, 8):
        n = np.arange(n0, min(n0 + 8, n_max + 1))[:, None]
        fn = n * f0[None, :]
        src = (1.0 / n**2) * np.exp(-tilt[None, :] * fn / 3000)   # soft glottal pulse
        mag = np.ones_like(fn)
        for k in range(5):
            mag = mag * F[k] ** 2 / np.sqrt((F[k] ** 2 - fn**2) ** 2 + (B[k] * fn) ** 2)
        mag = mag * (fn / 1000)                                    # radiation at the lips
        voiced += np.sum(src * mag * np.sin(n * phase[None, :]) * (fn < 0.45 * sr), axis=0)

    # breath: noise puffing once per glottal cycle, shaped by the same tract
    noise = rng.normal(0, 1, total) * (0.55 + 0.45 * np.cos(phase)) ** 2
    noise = signal.sosfilt(signal.butter(2, 400, btype="high", fs=sr, output="sos"), noise)
    breath = np.zeros(total)
    hop = int(0.02 * sr)
    zi = [None] * 5
    for i in range(0, total, hop):
        seg = noise[i:i + hop]
        for k in range(5):
            Fk, Bk = F[k, min(i, total - 1)], B[k, min(i, total - 1)]
            sos = _resonator(Fk, Bk, sr)
            if zi[k] is None:
                zi[k] = np.zeros((1, 2))
            seg, zi[k] = signal.sosfilt(sos, seg, zi=zi[k])
        breath[i:i + hop] = seg

    def rms(x):
        return np.sqrt(np.mean(x**2)) + 1e-12

    voiced /= rms(voiced)
    breath /= rms(breath)
    if inten is None:
        out = (1 - v.breath) * voiced + v.breath * 0.8 * breath
        return out * amp
    # the voice splitting under itself (a subharmonic: false folds, fry) when screamed
    voiced = voiced * (1 + 0.8 * scream * np.cos(phase / 2))
    # whisper is nearly all air; the croon keeps the voice's own breath; the scream adds rasp
    air = np.clip(v.breath * (1.2 - inten) + np.clip(0.3 - inten, 0, 0.3) / 0.3 * 0.8 + 0.3 * scream, 0, 0.95)
    out = (1 - air) * voiced + air * 0.8 * breath
    out = out * amp * (0.2 + 0.8 * inten)  # dynamic range: a whisper is quiet
    peak = np.max(np.abs(out)) + 1e-12
    g = 0.5 + 5 * scream  # grit: saturation in the voice itself, only as it screams
    sat = np.tanh(g * out / peak) / np.tanh(g) * peak
    return (1 - scream) * out + scream * sat


def _resonator(F, B, sr):
    r = np.exp(-np.pi * B / sr)
    c = -2 * r * np.cos(2 * np.pi * F / sr)
    a = np.array([1, c, r * r])
    b = np.array([a.sum(), 0, 0])  # unity gain at DC
    return np.concatenate([b, a])[None, :]
