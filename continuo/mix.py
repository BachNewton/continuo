"""Mix tools: what a producer does after the instruments are recorded.

Until now every render was the instruments summed, nothing more. On a record, each
track and then the whole mix go through dynamics (compressors, transient shapers),
saturation, EQ, stereo (mid/side) moves and shared space (reverb and delay sends), and
the final bus through a limiter. Those moves are a large part of what makes a mix sound
deep, glued and loud rather than "instruments in a vacuum".

Everything here works on stereo `(n, 2)` arrays (mono `(n,)` is promoted to stereo),
is offline and zero-latency (a lookahead is free when the whole file is in memory), and
leaves the input untouched. Levels are in dBFS: 0 dBFS is full scale, a track normalised
to RMS 0.1 sits at -20 dBFS.

Sections: helpers · EQ and mid/side · dynamics · saturation · space · master ·
measurement (LUFS, true peak, band shares, stereo correlation).
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d

from . import SR
from .fx import clip_stage, eq
from .space import delay as _space_delay
from .space import room_ir
from .vocabulary import _detector, _follow, _shape


# --- helpers ---------------------------------------------------------------------------

def stereo(x):
    """Promote (n,) to (n, 2); pass (n, 2) through."""
    x = np.asarray(x, dtype=float)
    return np.repeat(x[:, None], 2, axis=1) if x.ndim == 1 else x


def db_to_gain(d):
    return 10 ** (np.asarray(d) / 20)


def gain_to_db(g):
    return 20 * np.log10(np.maximum(g, 1e-12))


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)))


def pad_to(x, n):
    """Zero-pad (or trim) along time to n samples."""
    x = stereo(x)
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def mixdown(*tracks):
    """Sum tracks of different lengths. Each item is an array, or (array, gain_db)."""
    items = [(t, 0.0) if not isinstance(t, tuple) else t for t in tracks]
    n = max(len(a) for a, _ in items)
    return sum(pad_to(a, n) * db_to_gain(g) for a, g in items)


def note_time(bpm, bar, step=0, steps_per_bar=16, beats_per_bar=4):
    """Start time in seconds of a sixteenth `step` (0-based) in `bar` (0-based)."""
    beat = 60.0 / bpm
    return bar * beats_per_bar * beat + step * beat * beats_per_bar / steps_per_bar


# --- EQ and mid/side -----------------------------------------------------------------------

def eq_stereo(x, *bands, sr=SR):
    """fx.eq on each channel of an (n, 2) clip. fx.eq filters along the last axis, which
    for (n, 2) would filter across the two channels instead of along time: this wraps
    it. Bands are fx.eq's (kind, f, q[, gain_db])."""
    return eq(stereo(x).T, *bands, sr=sr).T


def split_bands(x, *edges, order=4, sr=SR):
    """Complementary band split at `edges` (Hz, ascending): returns len(edges)+1 bands
    that sum back to exactly x. Zero-phase low-passes (filtfilt), each band the
    difference of two, so recombining after processing adds no crossover colouring."""
    x = stereo(x)
    bands, rest = [], x
    for f in edges:
        low = signal.sosfiltfilt(signal.butter(order, f, fs=sr, output="sos"), rest, axis=0)
        bands.append(low)
        rest = rest - low
    bands.append(rest)
    return bands


def process_band(x, lo_hz, hi_hz, fn, sr=SR):
    """Run fn only on the lo_hz..hi_hz band and put it back: multiband processing (e.g.
    compress just the low mids without touching the sub or the top)."""
    low, band, high = split_bands(x, lo_hz, hi_hz, sr=sr)
    return low + fn(band) + high


def ms_encode(x):
    """Mid/side: mid = (L+R)/2 is what both speakers share (and all a mono speaker
    plays), side = (L-R)/2 is the difference: the width."""
    x = stereo(x)
    return (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2


def ms_decode(m, s):
    return np.stack([m + s, m - s], axis=1)


def mono_below(x, hz=120.0, order=4, sr=SR):
    """Remove the side signal below `hz`: the low end becomes mono, the top keeps its
    width. Producers do this because bass is where the energy is: out-of-phase lows
    cancel on mono playback, wander between speakers, and make vinyl cutters skip.
    Zero-phase high-pass on the side, so nothing above the corner moves."""
    m, s = ms_encode(x)
    s = s - signal.sosfiltfilt(signal.butter(order, hz, fs=sr, output="sos"), s)
    return ms_decode(m, s)


def side_eq(x, *bands, sr=SR):
    """EQ only the side channel (fx.eq bands). A side presence boost widens the
    bite without touching the centre; a side low-cut is a gentler mono_below."""
    m, s = ms_encode(x)
    return ms_decode(m, eq(s, *bands, sr=sr))


def width(x, side_db=0.0, mid_db=0.0):
    """Scale side and mid: +side_db is wider, -inf is mono. The mono fold-down (mid)
    is unchanged unless mid_db is set."""
    m, s = ms_encode(x)
    return ms_decode(m * db_to_gain(mid_db), s * db_to_gain(side_db))


# --- dynamics ------------------------------------------------------------------------------

_DEC = 12  # gain computers run at SR/12 = 4 kHz: envelopes are slow, Python loops are not


def _smooth_gr(target_db, attack_ms, release_ms, rate):
    """Ballistics on gain reduction (dB, <= 0): attack when reduction deepens, release
    when it recovers. Smoothing in the log domain is what analog compressors do."""
    a = np.exp(-1 / (max(attack_ms, 1e-3) / 1000 * rate))
    r = np.exp(-1 / (max(release_ms, 1e-3) / 1000 * rate))
    out = np.empty(len(target_db))
    g = 0.0
    for i, t in enumerate(target_db.tolist()):
        c = a if t < g else r
        g = c * g + (1 - c) * t
        out[i] = g
    return out


def _gain_computer(level_db, threshold_db, ratio, knee_db):
    """Static curve with a soft knee: above threshold, every `ratio` dB in gives 1 dB out."""
    over = level_db - threshold_db
    slope = 1 / ratio - 1
    gr = np.where(over > knee_db / 2, slope * over, 0.0)
    if knee_db > 0:
        k = np.abs(over) <= knee_db / 2
        gr = np.where(k, slope * (over + knee_db / 2) ** 2 / (2 * knee_db), gr)
    return gr


def compressor(x, threshold_db=-20.0, ratio=4.0, attack_ms=10.0, release_ms=120.0,
               knee_db=6.0, makeup_db=0.0, auto_makeup=False, detector="rms", rms_ms=10.0,
               mix=1.0, sidechain=None, sc_hpf_hz=None, release_slow_ms=None,
               return_gr=False, sr=SR):
    """Feed-forward compressor, stereo-linked (one gain for both channels, so the image
    doesn't shift).

    Detector: "peak" reacts to every transient (catches drum hits); "rms" (average power
    over rms_ms) follows perceived loudness and is smoother (bus/glue use). Gain
    computer: above threshold_db, output rises 1 dB per `ratio` dB, over a soft knee.
    Ballistics: attack/release smoothing of the gain reduction in dB. A slow attack lets
    the transient through before clamping: that is how compression adds punch.

    release_slow_ms turns on a programme-dependent ("auto") release: a second, slower
    follower runs alongside, and the deeper of the two wins. A lone transient recovers
    with the fast release; sustained compression recovers slowly, so the bus doesn't
    pump. sidechain: detect on another signal (e.g. ducking). sc_hpf_hz: high-pass the
    detector so the kick and bass don't drive the whole bus (classic bus-comp trick).

    mix < 1 is parallel ("New York") compression: the squashed copy is blended under the
    dry one. Quiet detail (room, ghost notes, string ring) comes up, transients stay
    intact: density without flattening. auto_makeup matches the wet copy's RMS to the
    input before the blend. return_gr also returns the gain reduction curve (dB)."""
    x = stereo(x)
    key = x if sidechain is None else stereo(sidechain)
    if sc_hpf_hz:
        key = eq_stereo(key, ("highpass", sc_hpf_hz, 0.7), sr=sr)
    if detector == "rms":
        p = uniform_filter1d(np.mean(key**2, axis=1), max(1, int(rms_ms / 1000 * sr)))
        lvl = np.sqrt(np.maximum(p, 0))
    else:
        lvl = np.max(np.abs(key), axis=1)
    n = len(x)
    pad = (-n) % _DEC
    lvl = np.pad(lvl, (0, pad)).reshape(-1, _DEC).max(axis=1)
    rate = sr / _DEC
    target = _gain_computer(gain_to_db(lvl), threshold_db, ratio, knee_db)
    gr = _smooth_gr(target, attack_ms, release_ms, rate)
    if release_slow_ms:
        gr = np.minimum(gr, _smooth_gr(target, attack_ms * 10, release_slow_ms, rate))
    gr_full = np.interp(np.arange(n), (np.arange(len(gr)) + 0.5) * _DEC, gr)
    wet = x * db_to_gain(gr_full + makeup_db)[:, None]
    if auto_makeup:
        wet = wet * rms(x) / max(rms(wet), 1e-12)
    out = (1 - mix) * x + mix * wet if mix < 1 else wet
    return (out, gr_full) if return_gr else out


def glue(x, threshold_db=-22.0, ratio=2.0, attack_ms=30.0, release_ms=100.0,
         release_slow_ms=1200.0, sc_hpf_hz=90.0, knee_db=6.0, mix=1.0, return_gr=False, sr=SR):
    """Bus "glue" compressor (SSL-style): low ratio, slow attack, auto release, a few dB
    of gain reduction at most. Everything on the bus is pushed down together by the same
    gain, so separate tracks start breathing as one: that shared movement is the glue.
    The 30 ms attack keeps transients, the sidechain high-pass stops the low end from
    pumping the rest. Settings: aim for 1-3 dB average reduction."""
    return compressor(x, threshold_db, ratio, attack_ms, release_ms, knee_db=knee_db,
                      detector="rms", rms_ms=5.0, release_slow_ms=release_slow_ms,
                      sc_hpf_hz=sc_hpf_hz, mix=mix, return_gr=return_gr, sr=sr)


def transient_shaper(x, attack=0.0, sustain=0.0, sr=SR):
    """Reshape each hit's envelope regardless of its level (unlike a compressor, there is
    no threshold).

    attack: differential envelopes (fast 0.3 ms vs slow 25 ms attack); at an onset the
    fast one leads, and the gain is `attack` dB per dB of lead (beyond a 3 dB deadband).
    + sharpens the first tens of ms (punch, click), - softens it.
    sustain: a 30 ms vs 1 s release pair measures how far into its decay a hit is; gain
    is `sustain` dB per dB of that. + lengthens the ring (fatter, roomier drums), -
    chokes it (tighter). The same detectors as vocabulary.attack/sustain, where level 1
    equals attack=0.5 or sustain=0.6."""
    x = stereo(x)
    if not attack and not sustain:
        return x
    d = _detector(x)
    g = np.zeros(len(x))
    if attack:
        lead = 20 * np.log10(np.maximum(_follow(d, 0.3, 80, sr), 1e-9) / np.maximum(_follow(d, 25, 80, sr), 1e-9))
        g += np.clip(attack * np.maximum(lead - 3.0, 0), -15, 15)
    if sustain:
        slow = _follow(d, 1, 1000, sr)
        tail = 20 * np.log10(np.maximum(slow, 1e-9) / np.maximum(_follow(d, 1, 30, sr), 1e-9))
        g += np.clip(sustain * tail, -18, 18) * (slow > d.max() * 10 ** (-50 / 20))
    return _shape(x, g, sr)


def duck(x, key, depth_db=4.0, attack_ms=1.0, hold_ms=15.0, release_ms=90.0,
         below_hz=None, return_gr=False, sr=SR):
    """Sidechain ducking: x dips by up to depth_db each time `key` hits, then recovers.

    Kick and bass share the same 40-120 Hz; when both hit at once the sum is a muddy,
    clipped bump and neither reads. Ducking the bass for the first ~100 ms of each kick
    gives the kick that space, and the bass's swell back in reads as groove. The key's
    envelope (attack/hold/release) is normalised to its loud hits, so depth_db is the dip
    on an accented kick and softer kicks duck less. below_hz: duck only the band below it
    (the part that collides with the kick), leaving the bass's dirt and width steady."""
    x = stereo(x)
    k = _detector(stereo(key))
    env = _follow(k, attack_ms, release_ms, sr)
    if hold_ms:
        h = max(1, int(hold_ms / 1000 * sr))
        env = maximum_filter1d(env, h, origin=-(h // 2))  # hold: look back h samples
    env = np.clip(env / max(np.percentile(env[env > 0], 99.5), 1e-12), 0, 1)
    n = min(len(x), len(env))
    env = np.pad(env[:n], (0, len(x) - n))
    gr = -depth_db * env
    g = db_to_gain(gr)[:, None]
    if below_hz:
        low, high = split_bands(x, below_hz, sr=sr)
        out = low * g + high
    else:
        out = x * g
    return (out, gr) if return_gr else out


# --- saturation ----------------------------------------------------------------------------

def tape(x, drive_db=6.0, asym=0.08, soften_hz=9000.0, soften_db=-1.5, head_bump_db=0.0,
         mix=1.0, sr=SR):
    """Tape-style saturation: soft (tanh) clipping, oversampled 8x so the harmonics it
    makes don't alias, gently asymmetric (`asym` bias: adds 2nd-order, even harmonics:
    warmth and thickness rather than buzz), then a gentle high shelf down (tape loses
    top as it saturates) and optionally a small head bump (a low resonance tape heads
    have, near 70 Hz).

    Calibrated like analog gear: the input is set to -18 dBFS RMS ("0 VU") before the
    drive, so drive_db means the same on any track. Output is level-matched to the
    input, so it changes tone, not loudness. On a loud part it also rounds off peaks:
    a soft, musical limiter before the real one."""
    x = stereo(x)
    s = 0.126 / max(rms(x), 1e-12)  # -18 dBFS RMS
    g = db_to_gain(drive_db)
    y = clip_stage(x * s, drive_db, bias=asym) / (g * s)
    y = signal.sosfiltfilt(signal.butter(1, 15, "highpass", fs=sr, output="sos"), y, axis=0)  # DC from asym
    bands = [("highshelf", soften_hz, 0.7, soften_db)]
    if head_bump_db:
        bands.append(("peak", 70, 1.2, head_bump_db))
    y = eq_stereo(y, *bands, sr=sr)
    y = y * rms(x) / max(rms(y), 1e-12)
    return (1 - mix) * x + mix * y if mix < 1 else y


# --- space: send effects -------------------------------------------------------------------

def plate_ir(decay_s=1.6, predelay_ms=20.0, damping=0.5, low_decay=0.8, seed=0, sr=SR):
    """Stereo impulse response evoking a plate reverb (a steel sheet with a pickup):
    dense from the first millisecond (no discrete early reflections, unlike a room), a
    smooth exponential tail, and highs dying faster than mids (`damping`: high-band
    RT60 = damping x decay_s). `low_decay` scales the low band's RT60: plates are
    lean at the bottom, which keeps the reverb out of the bass. Built from independent
    noise per channel, so the tail is fully decorrelated: as wide as the speakers."""
    rng = np.random.default_rng(seed)
    n = int(decay_s * 1.5 * sr)
    t = np.arange(n) / sr
    pre = int(predelay_ms / 1000 * sr)
    out = []
    for _ in range(2):
        noise = rng.standard_normal(n)
        low, mid, high = split_bands(noise[:, None].repeat(2, 1), 500, 4000, order=2, sr=sr)
        tail = sum(b[:, 0] * np.exp(-6.91 * t / (decay_s * m))
                   for b, m in ((low, low_decay), (mid, 1.0), (high, damping)))
        tail *= np.minimum(t / 0.004, 1)  # density builds over ~4 ms
        out.append(np.concatenate([np.zeros(pre), tail]))
    ir = np.stack(out, axis=1)
    return ir / np.sqrt(np.sum(ir**2, axis=0))


def plate(x, decay_s=1.6, predelay_ms=20.0, damping=0.5, hp_hz=200.0, lp_hz=8000.0,
          seed=0, sr=SR):
    """100% wet plate reverb, for a send: mono in (the mid of the send), stereo out.
    Producers high-pass the send (hp_hz) so the reverb never muddies the low end, and
    low-pass it (lp_hz) so it sits behind the dry sound instead of hissing. Output is
    scaled to the input's RMS: set the amount with the send level."""
    x = stereo(x)
    wet = _plate_tail(x, decay_s, predelay_ms, damping, hp_hz, lp_hz, seed, sr)
    return wet * rms(x) / max(rms(wet), 1e-12)


def plate_shares(sends, decay_s=1.6, predelay_ms=20.0, damping=0.5, hp_hz=200.0, lp_hz=8000.0,
                 seed=0, sr=SR):
    """One plate(sum of sends), split into each send's own share: {name: wet}. The sends
    ({name: audio}) are all one length. Sent through plate() alone, each would be scaled
    by itself, and a bass part would come back far wetter than it is in the mix."""
    sends = {k: stereo(x) for k, x in sends.items()}
    with ThreadPoolExecutor(8) as pool:
        tails = dict(zip(sends, pool.map(
            lambda x: _plate_tail(x, decay_s, predelay_ms, damping, hp_hz, lp_hz, seed, sr), sends.values())))
    gain = rms(sum(sends.values())) / max(rms(sum(tails.values())), 1e-12)
    return {k: wet * gain for k, wet in tails.items()}


def _plate_tail(x, decay_s, predelay_ms, damping, hp_hz, lp_hz, seed, sr):
    m = eq(x.mean(axis=1), ("highpass", hp_hz, 0.7), ("lowpass", lp_hz, 0.7), sr=sr)
    ir = plate_ir(decay_s, predelay_ms, damping, seed=seed, sr=sr)
    return np.stack([signal.fftconvolve(m, ir[:, c]) for c in range(2)], axis=1)


def room_send(x, rt60=0.5, hp_hz=150.0, sr=SR):
    """100% wet short room (space.room_ir, a different IR per channel), for a send."""
    x = stereo(x)
    x = eq_stereo(x, ("highpass", hp_hz, 0.7), sr=sr)
    wet = np.stack([signal.fftconvolve(x[:, c], room_ir(rt60, seed=c, sr=sr)) for c in range(2)], axis=1)
    return wet * rms(x) / max(rms(wet), 1e-12)


def echo(x, time_s, feedback=0.4, tone_hz=3000.0, repeats=8, hp_hz=250.0, sr=SR):
    """100% wet ping-pong echo, for a send (space.delay with the dry part removed).
    Each repeat loses top (tone_hz), like tape or analog delay; the send is high-passed
    so echoes of low notes don't smear the bass."""
    x = eq_stereo(stereo(x), ("highpass", hp_hz, 0.7), sr=sr)
    out = _space_delay(x, time_s, feedback=feedback, mix=1.0, tone_hz=tone_hz, repeats=repeats, sr=sr)
    return out - pad_to(x, len(out))


def delay_throw(x, times_s, length_s, time_s, feedback=0.45, tone_hz=2500.0, fade_ms=5.0,
                hp_hz=250.0, sr=SR):
    """Delay throw: automate the echo send open only for the moments listed (the last
    note of a phrase), closed the rest of the time. The echo then answers the phrase in
    the gap after it instead of smearing every note: an effect that's an arrangement
    move. Returns the wet echo (first repeat at the note's own level); mix it in like
    any send."""
    x = stereo(x)
    gate = np.zeros(len(x))
    f = max(1, int(fade_ms / 1000 * sr))
    for t in times_s:
        a, b = int(t * sr), int((t + length_s) * sr)
        gate[a:b] = 1.0
    gate = uniform_filter1d(gate, f)
    send = x * gate[:, None]
    if not send.any():
        return np.zeros_like(x)
    return echo(send, time_s, feedback=feedback, tone_hz=tone_hz, hp_hz=hp_hz, sr=sr)


# --- master --------------------------------------------------------------------------------

def true_peak(x, sr=SR):
    """True peak (dBTP): the peak of the waveform between samples, estimated by 4x
    oversampling (BS.1770). A DAC or an MP3 encoder reconstructs those in-between
    peaks, so a file can clip on playback even with every sample under 0 dBFS."""
    up = signal.resample_poly(stereo(x), 4, 1, axis=0)
    return float(gain_to_db(np.max(np.abs(up))))


def limiter(x, ceiling_db=-1.0, lookahead_ms=1.5, release_ms=80.0, sr=SR):
    """Lookahead brickwall limiter to a true-peak ceiling.

    For each sample, the gain needed to keep the (4x-oversampled) peak under the
    ceiling; a running minimum over the lookahead window starts reducing *before* each
    peak; a one-pole lets the gain recover over release_ms; a moving average over the
    lookahead turns the drop into a short ramp instead of a step (a step is a click).
    Because the ramp only averages values already at or below each peak's gain, nothing
    gets through. Stereo-linked. A final check re-runs with a lower ceiling if the
    smoothing let an inter-sample peak creep over."""
    x = stereo(x)
    ceiling = db_to_gain(ceiling_db)
    L = max(1, int(lookahead_ms / 1000 * sr))
    for _ in range(4):
        up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(axis=1)
        pk = up[: len(x) * 4].reshape(-1, 4).max(axis=1)
        pk = np.maximum(pk, np.abs(x).max(axis=1))
        need = np.minimum(1.0, ceiling / np.maximum(pk, 1e-12))
        gmin = minimum_filter1d(need, 2 * L + 1)  # window [n-L, n+L] covers the lookahead
        r = np.exp(-1 / (release_ms / 1000 * sr))
        out = np.empty(len(gmin))
        g = 1.0
        for i, v in enumerate(gmin.tolist()):
            g = v if v < g else r * g + (1 - r) * v
            out[i] = g
        c = np.concatenate([np.full(L, out[0]), out]).cumsum()
        g_s = (c[L:] - c[:-L]) / L  # trailing mean over the last L samples
        y = x * g_s[:, None]
        over = true_peak(y, sr) - ceiling_db
        if over <= 0.02:
            return y
        ceiling = ceiling * db_to_gain(-over - 0.02)
    return y


def master(x, target_lufs=-10.0, ceiling_db=-1.0, lookahead_ms=1.5, release_ms=80.0,
           iterations=6, sr=SR):
    """Drive the limiter until the output reaches target_lufs integrated, with peaks at
    ceiling_db true peak. Commercial rock masters sit around -10 to -8 LUFS; streaming
    services turn louder masters down to about -14, so past -10 the only effect is less
    punch. Returns (master, input_gain_db)."""
    x = stereo(x)
    g_db = target_lufs - lufs(x, sr)
    for _ in range(iterations):
        y = limiter(x * db_to_gain(g_db), ceiling_db, lookahead_ms, release_ms, sr)
        err = target_lufs - lufs(y, sr)
        if abs(err) < 0.1:
            break
        g_db += err * 1.3  # limiting eats some of each step
    return y, g_db


# --- measurement ---------------------------------------------------------------------------

def _k_weight(x, sr):
    """BS.1770 K-weighting: a +4 dB high shelf (the head's effect) and a 38 Hz high-pass
    (RLB), designed for any sample rate as in the standard's reference filters."""
    K = np.tan(np.pi * 1681.974450955533 / sr)
    Vh = 10 ** (3.999843853973347 / 20)
    Vb = Vh ** 0.4996667741545416
    Q = 0.7071752369554196
    a0 = 1 + K / Q + K * K
    b1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]
    a1 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    K = np.tan(np.pi * 38.13547087602444 / sr)
    Q = 0.5003270373238773
    a0 = 1 + K / Q + K * K
    b2, a2 = [1, -2, 1], [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=0), axis=0)


def lufs(x, sr=SR):
    """Integrated loudness (LUFS), ITU-R BS.1770-4 / EBU R128: K-weighted power in 400 ms
    blocks (75% overlap), blocks under -70 LUFS dropped, then blocks more than 10 LU
    under the remaining average dropped, the rest averaged. Loudness as ears and
    streaming services measure it, unlike RMS, which bass dominates."""
    y = _k_weight(stereo(x), sr)
    blk, hop = int(0.4 * sr), int(0.1 * sr)
    p = np.mean(y**2, axis=1) * 2  # sum over the two channels
    c = np.concatenate([[0], np.cumsum(p)])
    starts = np.arange(0, len(p) - blk + 1, hop)
    z = (c[starts + blk] - c[starts]) / blk
    if len(z) == 0:
        return -np.inf
    lk = -0.691 + 10 * np.log10(np.maximum(z, 1e-20))
    z = z[lk > -70]
    if len(z) == 0:
        return -np.inf
    rel = -0.691 + 10 * np.log10(np.mean(z)) - 10
    z = z[-0.691 + 10 * np.log10(z) > rel]
    return float(-0.691 + 10 * np.log10(np.mean(z)))


def match_lufs(x, target):
    """Scale to target integrated LUFS (a level change only)."""
    return stereo(x) * db_to_gain(target - lufs(x))


BANDS = {"sub": (20, 60), "low": (60, 120), "lowmid": (120, 300), "mid": (300, 2000),
         "presence": (2000, 6000), "air": (6000, 20000)}


def band_shares(x, sr=SR):
    """Share of total power (dB re total) in each band of BANDS, on the mono sum. The
    100-300 Hz 'lowmid' share is where the ear reads body and weight."""
    f, p = signal.welch(stereo(x).mean(axis=1), sr, nperseg=16384)
    tot = np.sum(p[(f >= 20) & (f < 20000)])
    return {k: float(10 * np.log10(max(np.sum(p[(f >= lo) & (f < hi)]), 1e-30) / tot))
            for k, (lo, hi) in BANDS.items()}


def correlation(x, lo_hz=None, hi_hz=None, sr=SR):
    """Pearson correlation of L and R (+1 mono, 0 unrelated, -1 out of phase), optionally
    in a band. Below ~120 Hz it should be close to +1."""
    x = stereo(x)
    if lo_hz or hi_hz:
        if lo_hz and hi_hz:
            sos = signal.butter(4, [lo_hz, hi_hz], "bandpass", fs=sr, output="sos")
        elif hi_hz:
            sos = signal.butter(4, hi_hz, "lowpass", fs=sr, output="sos")
        else:
            sos = signal.butter(4, lo_hz, "highpass", fs=sr, output="sos")
        x = signal.sosfilt(sos, x, axis=0)
    l, r = x[:, 0] - x[:, 0].mean(), x[:, 1] - x[:, 1].mean()
    return float(np.sum(l * r) / max(np.sqrt(np.sum(l * l) * np.sum(r * r)), 1e-30))


def measure(x, sr=SR):
    """The numbers a mix decision is about: loudness (LUFS), true peak, crest factor
    (sample peak over RMS: high means spiky and unglued, a master sits near 8-10 dB),
    crest_st_db (median crest over 1 s windows: micro-dynamics, not set by the one
    loudest hit), PLR (true peak minus LUFS), band shares, stereo correlation overall
    and below 80 Hz, and side/mid power ratio (how wide)."""
    x = stereo(x)
    m, s = ms_encode(x)
    out = {
        "lufs": lufs(x, sr),
        "tp_db": true_peak(x, sr),
        "rms_db": float(gain_to_db(rms(x))),
        "crest_db": float(gain_to_db(np.max(np.abs(x))) - gain_to_db(rms(x))),
    }
    win = [x[i:i + sr] for i in range(0, len(x) - sr + 1, sr)]
    cr = [gain_to_db(np.max(np.abs(w))) - gain_to_db(rms(w)) for w in win if rms(w) > 1e-4]
    out["crest_st_db"] = float(np.median(cr)) if cr else out["crest_db"]
    out["plr_db"] = out["tp_db"] - out["lufs"]
    out.update(band_shares(x, sr))
    out["corr"] = correlation(x, sr=sr)
    out["corr_lo"] = correlation(x, hi_hz=80, sr=sr)
    out["side_mid_db"] = float(gain_to_db(rms(s)) - gain_to_db(rms(m)))
    return out
