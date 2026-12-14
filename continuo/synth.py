"""Designed voices: small, original instruments built from named synthesis ideas.

Each voice is a function `(midi, vel 0-1, dur_s, rng, sr) -> mono array` covering the
note plus its release. Every note gets its own small variations (partial levels, phases,
vibrato rate, drift), so no two notes are the same static waveform.

    glass   modal mallet: a few near-harmonic partials, each decaying on its own clock.
            Harder hits bring up the upper partials (brightness tracks velocity).
    keys    two-operator FM: the modulation index starts high (a bright, struck front)
            and decays to near zero, so each note settles to an almost pure tone.
    pipe    additive, harmonics falling at n^-2.2: sustained and round. Higher harmonics
            bloom slightly later, vibrato fades in, and each harmonic drifts slowly.
    sub     sine-led bass: fundamental plus a little 2nd and 3rd, and a short "thumb"
            of upper harmonics at the onset so it reads on small speakers.
    saw     bright additive saw bass (harmonics at 1/n): raw material for distortion.
"""
import numpy as np
from scipy import signal

from . import SR


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _env_release(n_total, n_on, rel_s, sr):
    """1 while the note is held, then an exponential fall reaching -60 dB at rel_s."""
    env = np.ones(n_total)
    if n_on < n_total:
        k = np.arange(n_total - n_on)
        env[n_on:] = 10 ** (-3 * k / max(rel_s * sr, 1))
    return env


def _attack(n, ms, sr):
    a = np.ones(n)
    k = min(n, max(1, int(ms / 1000 * sr)))
    a[:k] = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    return a


def _drift(n, rng, depth, rate_hz, sr):
    """Slow random wobble around 1: low-passed noise, scaled to +-depth."""
    step = max(1, int(sr / (rate_hz * 8)))
    pts = rng.normal(0, 1, n // step + 3)
    d = np.interp(np.arange(n), np.arange(len(pts)) * step, pts)
    return 1 + depth * d / max(np.std(d), 1e-9)


def sine(m, vel, dur, rng, sr=SR, fade_ms=10.0):
    """The simplest instrument: one pure sine at the note's pitch, at a level set by
    velocity, with a 10 ms fade in and out so the start and end don't click. No overtones,
    no envelope shape, no variation: the starting point that everything is added to."""
    f = hz(m)
    n = int(dur * sr)
    x = np.sin(2 * np.pi * f * np.arange(n) / sr)
    k = min(n // 2, int(fade_ms / 1000 * sr))
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    x[:k] *= ramp
    x[n - k:] *= ramp[::-1]
    return vel * x


def harmonic(m, vel, dur, rng, sr=SR, amps=(1.0,), fade_ms=10.0):
    """The sine plus overtones: harmonic k (k = 1, 2, 3...) at k times the pitch, with
    level amps[k-1]. Fixed levels for the whole note, same 10 ms fades as `sine`. The recipe
    in `amps` is the tone colour; nothing else changes."""
    f = hz(m)
    n = int(dur * sr)
    t = np.arange(n) / sr
    x = np.zeros(n)
    for k, a in enumerate(amps, start=1):
        if a and f * k < 16000:
            x += a * np.sin(2 * np.pi * f * k * t)
    k = min(n // 2, int(fade_ms / 1000 * sr))
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    x[:k] *= ramp
    x[n - k:] *= ramp[::-1]
    return vel * x


def glass(m, vel, dur, rng, sr=SR, release=0.25, stretch=0.0):
    """stretch > 0 pulls the partials apart (ratio r becomes r**(1+stretch)), so they no
    longer line up as a harmonic series: the tone turns metallic and clangy."""
    f = hz(m)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    ratios = np.array([1.0, 2.0, 3.0, 4.0, 6.0]) ** (1 + stretch)
    ratios *= 1 + np.r_[0, rng.normal(0, 0.0015, 4)]
    amps = np.array([1.0, 0.35, 0.12, 0.06, 0.02]) * vel ** np.array([0, 0.5, 1.0, 1.5, 2.0])
    amps *= 1 + rng.normal(0, 0.1, 5)
    taus = np.array([1.6, 0.7, 0.35, 0.2, 0.1]) * (440 / f) ** 0.3
    x = np.zeros(n)
    for r, a, tau in zip(ratios, amps, taus):
        if f * r < 16000:
            x += a * np.exp(-t / tau) * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 2 * np.pi))
    return vel * x * _attack(n, 1.5, sr) * _env_release(n, int(dur * sr), release, sr)


def keys(m, vel, dur, rng, sr=SR, release=0.15):
    f = hz(m)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    index = (0.3 + 1.6 * vel) * np.exp(-t / (0.22 * (1 + 0.1 * rng.normal()))) + 0.12
    mod = np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi))
    car = np.sin(2 * np.pi * f * t + index * mod)
    ping = 0.05 * vel * np.exp(-t / 0.04) * np.sin(2 * np.pi * 4.003 * f * t)
    body = np.exp(-t / (2.5 * (440 / f) ** 0.3))
    return vel * (car + ping) * body * _attack(n, 2, sr) * _env_release(n, int(dur * sr), release, sr)


def pipe(m, vel, dur, rng, sr=SR, release=0.15):
    f = hz(m)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    vib_rate = 5.2 + rng.normal(0, 0.2)
    vib = 0.0025 * np.clip((t - 0.25) / 0.4, 0, 1) * np.sin(2 * np.pi * vib_rate * t)
    phase = 2 * np.pi * np.cumsum(f * (1 + vib)) / sr
    x = np.zeros(n)
    for h in range(1, 13):
        if f * h > 12000:
            break
        a = h ** -2.2 * (1 + 0.15 * rng.normal()) * vel ** (0.3 * (h - 1))
        bloom = _attack(n, 60 * (1 + 0.15 * h), sr)
        x += a * bloom * _drift(n, rng, 0.08, 3, sr) * np.sin(h * phase + rng.uniform(0, 2 * np.pi))
    return vel * x * _env_release(n, int(dur * sr), release, sr)


def sub(m, vel, dur, rng, sr=SR, release=0.06):
    f = hz(m)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    x = (np.sin(2 * np.pi * f * t) + 0.3 * vel * np.sin(4 * np.pi * f * t + 0.3)
         + 0.1 * vel * np.sin(6 * np.pi * f * t + 0.7))
    x *= np.exp(-t / 1.5)
    thumb = sum(np.sin(2 * np.pi * f * h * t + rng.uniform(0, 6.28)) / h for h in range(4, 9))
    x += 0.35 * vel * np.exp(-t / 0.03) * thumb
    return vel * x * _attack(n, 4, sr) * _env_release(n, int(dur * sr), release, sr)


def saw(m, vel, dur, rng, sr=SR, release=0.015):
    f = hz(m)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    x = np.zeros(n)
    for h in range(1, 40):
        if f * h > 10000:
            break
        x += np.sin(2 * np.pi * f * h * t + rng.uniform(0, 0.3)) / h
    return vel * x * _attack(n, 3, sr) * _env_release(n, int(dur * sr), release, sr)


def wire(m, vel, dur, rng, sr=SR, release=0.08, sustain=1.0, loss=0.0, excite_hz=None,
         bow=False):
    """Plucked wire: a burst of noise circulating in a tuned delay loop (Karplus-Strong).

    The loop's two-tap low-pass is the string's loss: each trip round the loop the
    highs fade a little more, so the note starts bright and mellows. Velocity opens
    that filter and the excitation's own low-pass, so harder plucks are brighter. The
    burst is comb-filtered as if plucked 18% along the string. A third loop tap gives
    fractional delay, so every pitch is in tune.

    loss (0..1) darkens the loop filter, so the highs die faster than the fundamental
    (less "wiry" ring). excite_hz low-passes the burst, so the pluck starts as a
    smoother shape with fewer noisy highs (less "fizz").

    bow=True drives the loop with a steady stream of soft noise for as long as the note
    is held, instead of one burst: no strike, and no free decay, the string is "bowed"."""
    f = hz(m)
    d = sr / f
    p = 0.5 + 0.4 * (0.4 + 0.5 * vel)                # 0.5 = darkest, 1 = no loss filter
    taps_lp = np.array([p, 1 - p])
    # The two-tap filter alone is far too gentle at low pitches (the loop only turns ~80
    # times a second at E2), so `loss` adds a one-pole low-pass inside the loop.
    pole = 0.6 * loss
    lag = pole / (1 - pole)                          # its delay at low frequencies, in samples
    n = int(d - (1 - p) - lag)
    c = d - (1 - p) - lag - n
    taps = np.convolve(taps_lp, [1 - c, c])
    t60 = float(np.clip(3.0 * sustain * (110 / f) ** 0.5, 0.4, 6.0))
    g = 0.001 ** (1 / (f * t60))
    n_total = int((dur + release) * sr)
    e = rng.normal(0, 1, n)
    e = signal.lfilter([1 - (0.7 - 0.5 * vel)], [1, -(0.7 - 0.5 * vel)], e)
    if excite_hz:
        e = signal.sosfiltfilt(signal.butter(2, min(excite_hz * (0.5 + vel), 0.45 * sr), fs=sr,
                                             output="sos"), e)
    k = max(1, int(0.18 * n))
    e[k:] -= e[:-k].copy()
    x = np.zeros(n_total)
    x[:min(n, n_total)] = e[:n_total]
    if bow:
        n_on = min(int(dur * sr), n_total)
        drive = signal.sosfilt(signal.butter(2, 1500, fs=sr, output="sos"), rng.normal(0, 1, n_on))
        x[:] = 0
        x[:n_on] = drive * _attack(n_on, 40, sr)
    a = np.zeros(n + 3)
    a[0], a[1] = 1, -pole
    a[n:n + 3] -= g * (1 - pole) * taps
    y = signal.lfilter([1, -pole], a, x)
    y = signal.lfilter(*signal.butter(1, 25, "highpass", fs=sr), y)
    y /= max(np.sqrt(np.mean(y[: int(0.2 * sr)] ** 2)), 1e-9)
    return 0.3 * vel * y * _env_release(n_total, int(dur * sr), release, sr)


def analog(m, vel, dur, rng, sr=SR, release=0.08, move=True, fc_static=1400.0,
           sweep=True, scoop=True, phases="aligned"):
    """Saw through a low-pass whose cutoff moves, built additively (each harmonic scaled
    by a 2nd-order low-pass response at that instant, so there is no filter state).

    move=True:  the cutoff opens with velocity and falls back over ~0.25 s (bright
                front, mellower body), the pitch scoops up into tune from 15 cents flat
                and then drifts slowly by ~3 cents. Every note's details differ.
    move=False: a fixed cutoff and a fixed pitch: the same frozen waveform on every note.

    With move=True, sweep=False holds the cutoff at its settled value (no falling
    filter), and scoop=False drops the pitch scoop (the slow drift stays).
    phases="aligned" starts every harmonic in phase, so each cycle has one sharp edge
    (a buzzy, raspy pulse train); "random" gives each harmonic its own phase: the same
    spectrum, but the energy is spread across the cycle instead of piled on one edge."""
    f = hz(m)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    if move:
        tau = 0.25 * (1 + 0.15 * rng.normal())
        fc = (500 + 900 * vel) + (2600 * vel * np.exp(-t / tau) if sweep else 0)
        bend = (-0.009 * np.exp(-t / 0.04) if scoop else 0) + 0.0017 * (_drift(n, rng, 1.0, 2.0, sr) - 1)
    else:
        fc = np.full(n, fc_static)
        bend = np.zeros(n)
    phase = 2 * np.pi * np.cumsum(f * (1 + bend)) / sr
    x = np.zeros(n)
    # Phases come from their own generator, so switching them leaves every other random
    # detail of the performance unchanged.
    prng = np.random.default_rng(int(rng.integers(1 << 31)))
    for h in range(1, 200):
        if f * h > 12000:
            break
        lp = 1 / np.sqrt(1 + (f * h / fc) ** 4)
        ph = prng.uniform(0, 2 * np.pi) if phases == "random" else 0.0
        x += lp * np.sin(h * phase + ph) / h
    return vel * x * _attack(n, 3, sr) * _env_release(n, int(dur * sr), release, sr)


def analog_line(notes, bpm, rng, glide_ms=0.0, release=0.12, sr=SR):
    """One continuous analog voice playing a monophonic line, like a mono synth in legato
    mode or one string being fretted to a new note without being re-struck.

    notes: [(start_beat, length_beats, midi, vel 0-1)]. The oscillator never stops: at each
    new note only the pitch changes (instantly, or sliding over glide_ms: portamento),
    so there is no gap, no overlap and no fresh attack. Each note still gets its accent:
    a velocity-scaled bump in level and a re-opened filter that falls back, both rising
    from wherever the previous note left them. Only the last note is released."""
    beat = 60.0 / bpm
    starts = np.array([int(s * beat * sr) for s, _, _, _ in notes])
    end = int((notes[-1][0] + notes[-1][1]) * beat * sr)
    n = end + int(release * sr) + int(0.05 * sr)
    t = np.arange(n) / sr
    note_idx = np.clip(np.searchsorted(starts, np.arange(n), side="right") - 1, 0, len(notes) - 1)
    pitch = np.array([m for _, _, m, _ in notes], float)[note_idx]
    if glide_ms > 0:
        a = np.exp(-1 / (glide_ms / 1000 / 3 * sr))
        pitch = signal.lfilter([1 - a], [1, -a], pitch, zi=[pitch[0] * a])[0]
    f = 440.0 * 2 ** ((pitch - 69) / 12) * (1 + 0.0017 * (_drift(n, rng, 1.0, 2.0, sr) - 1))
    amp = np.zeros(n)
    bright = np.zeros(n)
    for (s, _, _, v), i in zip(notes, starts):
        k = np.arange(n - i) / sr
        amp[i:] += v * 0.35 * np.exp(-k / 0.12)
        bright[i:] += 2600 * v * np.exp(-k / (0.25 * (1 + 0.15 * rng.normal())))
    amp += 0.65 * np.mean([v for *_, v in notes])
    # Accents overlap on fast notes; cap the filter so they can't stack up without limit.
    bright = np.minimum(bright, 2600)
    fc = 500 + 900 * np.mean([v for *_, v in notes]) + bright
    phase = 2 * np.pi * np.cumsum(f) / sr
    x = np.zeros(n)
    fmin = f.min()
    for h in range(1, 200):
        if fmin * h > 12000:
            break
        lp = 1 / np.sqrt(1 + (f * h / fc) ** 4) * (f * h < 12000)   # band-limit per sample
        x += lp * np.sin(h * phase) / h
    return x * amp * _attack(n, 3, sr) * _env_release(n, end, release, sr)


def swelled(voice, ms):
    """Wrap a voice so every note fades in over `ms`: the front edge (the strike) is gone,
    the rest of the note is untouched."""
    def v(m, vel, dur, rng, sr=SR, **kw):
        x = voice(m, vel, dur, rng, sr=sr, **kw)
        t = np.arange(len(x)) / sr
        return x * (1 - np.exp(-t / (ms / 1000 / 3)))
    return v


def play(notes, voice, bpm, seed=0, humanize=1.0, tail_s=1.5, sr=SR, **kw):
    """notes: [(start_beat, length_beats, midi, velocity 0-127)] -> mono.
    humanize scales a ~4 ms timing spread and ~5% velocity spread; 0 is exact."""
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    end = max(s + d for s, d, _, _ in notes)
    out = np.zeros(int((end * beat + tail_s) * sr))
    for start, length, m, v in notes:
        vel = float(np.clip(v / 127 * (1 + humanize * rng.normal(0, 0.05)), 0.05, 1))
        x = voice(m, vel, length * beat, rng, sr=sr, **kw)
        i = max(0, int((start * beat + humanize * rng.normal(0, 0.004)) * sr))
        out[i:i + len(x)] += x[: max(0, len(out) - i)]
    return out


def pan(x, p):
    """Constant-power pan of a mono signal: p in -1 (left) .. +1 (right)."""
    a = (p + 1) * np.pi / 4
    return np.stack([np.cos(a) * x, np.sin(a) * x], axis=1)
