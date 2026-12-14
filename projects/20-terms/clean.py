""""clean": three senses of the word, three clips each, on the new voices in continuo.synth.

    .venv\\Scripts\\python projects\\20-terms\\clean.py

A  undistorted   no added harmonics or noise: few partials, falling smoothly
B  uncluttered   every voice in its own register and band, nothing masking anything
C  precise       exact timing, exact note lengths, silence between notes (sound can be dirty)

E minor, 96 bpm, two bars each. All clips matched to one loudness (LUFS), so louder
never reads as cleaner. Prints the measurements each sense is about.
"""
from pathlib import Path

import numpy as np
from scipy import signal

from continuo import SR
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.drums import bars
from continuo.fx import amp, eq, rms_normalize
from continuo.kit import Mix, render_pattern
from continuo.mix import band_shares, eq_stereo, lufs, match_lufs, mono_below, true_peak
from continuo.space import room
from continuo.synth import glass, keys, pan, pipe, play, saw, sub

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "clean"
BPM = 96
BEAT = 60 / BPM
CLIP_S = 8 * BEAT + 1.3
TARGET_LUFS = -18.0

# --- material ------------------------------------------------------------------------

MELODY = [(0, .5, 76, 90), (.5, .5, 79, 80), (1, .5, 83, 95), (1.5, .5, 81, 80), (2, .5, 79, 85),
          (2.5, .5, 78, 78), (3, .5, 76, 85), (3.5, .5, 74, 75), (4, .5, 76, 92), (4.5, .5, 71, 75),
          (5, .5, 79, 85), (5.5, .5, 78, 78), (6, 2, 76, 88)]
CHORDS = [(0, 2, (52, 59, 62, 66, 67)), (2, 2, (48, 55, 59, 64)), (4, 2, (45, 52, 55, 59, 60)),
          (6, 1, (47, 54, 57, 64)), (7, 1, (47, 54, 57, 63))]
LINE = [(0, 1, 71, 85), (1, .5, 72, 80), (1.5, .5, 71, 72), (2, 1, 69, 82), (3, 1, 67, 80),
        (4, 1.5, 66, 84), (5.5, .5, 67, 72), (6, 2, 64, 86)]
ROOTS = [(0, 2, 40, 100), (2, 2, 36, 100), (4, 2, 33, 100), (6, 2, 35, 100)]
ARP_SHAPES = [(64, 71, 67, 71), (64, 72, 67, 72), (64, 72, 69, 72), (63, 71, 66, 71)]


def rolled(chords, spread_beats=0.03, vel=80):
    return [(b + k * spread_beats, d - k * spread_beats, m, vel - 4 * k)
            for b, d, ms in chords for k, m in enumerate(ms)]


def arpeggio():
    return [(c * 2 + i * .5, .5, m, 72 if i % 2 == 0 else 56)
            for c, shape in enumerate(ARP_SHAPES) for i, m in enumerate(shape)]


def up(notes, semis):
    return [(b, d, m + semis, v) for b, d, m, v in notes]


def st(x, p=0.0):
    return pan(x, p) if x.ndim == 1 else x


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = np.zeros((n, 2))
    for t in tracks:
        out[:len(t)] += t
    return out


# --- A: undistorted ------------------------------------------------------------------

def a1_glass():
    return room(st(play(MELODY, glass, BPM, seed=1)), mix=0.15, rt60=0.6)


def a2_keys():
    return room(st(play(rolled(CHORDS), keys, BPM, seed=2)), mix=0.12, rt60=0.5)


def a3_pipe():
    return room(st(play(LINE, pipe, BPM, seed=3)), mix=0.15, rt60=0.6)


# --- B: uncluttered ------------------------------------------------------------------

def b1_two_voices():
    """Melody and bass, three octaves apart: nothing in between to mask either."""
    return room(mix(st(play(LINE, pipe, BPM, seed=4)), st(0.9 * play(ROOTS, sub, BPM, seed=5))),
                mix=0.12, rt60=0.5)


def _three():
    hi = pan(eq(play(up(LINE, 12), pipe, BPM, seed=6), ("highpass", 300, 0.7)), 0.35)
    mid = pan(eq(play(arpeggio(), glass, BPM, seed=7), ("highpass", 200, 0.7)), -0.35)
    lo = pan(eq(play(ROOTS, sub, BPM, seed=8), ("lowpass", 1500, 0.7)), 0.0)
    return hi * 0.55, mid * 0.9, lo * 0.9


def b2_three_voices():
    """Three voices, three registers, three timbres, three places in the stereo field."""
    return room(mix(*_three()), mix=0.12, rt60=0.5)


def b3_with_drums():
    """B2 plus a light kit; mono below 120 Hz so the low end sits still in the middle."""
    R = ". . . . . . . . . . . . . . . ."
    pat = {"kick": bars("X . . . . . . . X . x . . . . .", "X . . . . . . . X . x . . . . ."),
           "snare": bars(". . . . x . . . . . . . x . . .", ". . . . x . . . . . . . x . . ."),
           "hat": bars(*["g . g . g . g . g . g . g . g ."] * 2), "crash": bars(R, R)}
    drums = render_pattern(pat, BPM, Mix(direct=1.0, overhead=0.5, room=0.15), seed=9)
    drums = rms_normalize(drums, 0.06)
    return mono_below(room(mix(*_three(), drums), mix=0.1, rt60=0.45), 120)


# --- C: precise ----------------------------------------------------------------------

def c1_keys_staccato():
    """Sixteenths, exact timing, every note cut at half its slot."""
    shapes = [(64, 71, 76, 71)] * 4 + [(64, 72, 76, 72)] * 2 + [(63, 71, 75, 71)] * 2
    notes =[(b * 1.0 + i * .25, .125, m, v) for (b, s) in enumerate(shapes)
             for i, (m, v) in enumerate(zip(s, (110, 66, 88, 66)))]
    return room(st(play(notes, keys, BPM, seed=10, humanize=0, release=0.03)), mix=0.06, rt60=0.3)


KICK_STEPS = (0, 3, 6, 10, 13)


def c2_locked():
    """Kick and bass on exactly the same sixteenths, bass notes cut short. Close mics only."""
    k = ["X" if i in KICK_STEPS else "." for i in range(16)]
    pat = {"kick": bars(" ".join(k), " ".join(k)),
           "snare": bars(". . . . X . . . . . . . X . . .", ". . . . X . . . . . . . X . . ."),
           "hat": bars(*["x . x . x . x . x . x . x . x ."] * 2)}
    drums = rms_normalize(render_pattern(pat, BPM, Mix(direct=1.0, overhead=0.3, room=0.0),
                                         humanize=0, seed=11), 0.1)
    pitches = [40] * 5 + [43, 43, 43, 45, 47]
    notes = [((bar * 16 + s) / 4, 0.2, pitches[bar * 5 + j], 110 if s == 0 else 95)
             for bar in range(2) for j, s in enumerate(KICK_STEPS)]
    bass = st(rms_normalize(play(notes, sub, BPM, seed=12, humanize=0, release=0.03), 0.1))
    return mix(drums, bass)


def c3_dirty_but_tight():
    """Distorted bass, played exactly and cut exactly: clean playing on a dirty sound.
    Dirt voiced two ways (brighter left, mid-heavy right 11 ms later), clean sub centred."""
    eighths = [40, 40, 52, 40, 40, 50, 40, 47, 40, 40, 52, 40, 43, 43, 45, 47]
    notes = [(i * .5, .3, m, 115 if i % 4 == 0 else 95) for i, m in enumerate(eighths)]
    di = rms_normalize(play(notes, saw, BPM, seed=13, humanize=0, tail_s=1.3))
    left = eq(amp(di, gain_db=26, tight_hz=150, mids_db=1, treble_db=2),
              ("highpass", 120, 0.7), ("peak", 2500, 1.0, 3), ("lowpass", 6000, 0.7))
    right = eq(amp(di, gain_db=26, tight_hz=150, mids_db=5, treble_db=-3),
               ("highpass", 120, 0.7), ("peak", 800, 0.9, 3), ("lowpass", 4500, 0.7))
    right = np.r_[np.zeros(int(0.011 * SR)), right][:len(right)]
    # Gate after the amp so the distortion's noise floor can't fill the gaps.
    gate = np.zeros(len(di))
    for b, d, _, _ in notes:
        i0, i1 = int(b * BEAT * SR), int((b + d) * BEAT * SR + 0.012 * SR)
        gate[i0:i1] = 1
    gate = signal.filtfilt(*signal.butter(1, 200, fs=SR), gate)
    dirt = np.stack([rms_normalize(left, 0.1) * gate,
                     rms_normalize(right, 0.1) * np.r_[np.zeros(int(0.011 * SR)), gate][:len(gate)]], 1)
    low = st(rms_normalize(play(notes, sub, BPM, seed=14, humanize=0, release=0.015, tail_s=1.3), 0.12))
    return mix(dirt * 0.8, low)


CLIPS = {
    "A1-undistorted-glass": a1_glass,
    "A2-undistorted-keys": a2_keys,
    "A3-undistorted-pipe": a3_pipe,
    "B1-uncluttered-two-voices": b1_two_voices,
    "B2-uncluttered-three-voices": b2_three_voices,
    "B3-uncluttered-with-drums": b3_with_drums,
    "C1-precise-keys-staccato": c1_keys_staccato,
    "C2-precise-kick-bass-locked": c2_locked,
    "C3-precise-dirty-but-tight": c3_dirty_but_tight,
}


def fit(x):
    n = int(CLIP_S * SR)
    x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    fade = int(0.3 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return x


def gaps(x):
    """Share of 10 ms frames (during the music) more than 30 dB below the loudest frame."""
    m = x.mean(axis=1)[: int(8 * BEAT * SR)]
    h = int(0.01 * SR)
    e = np.sqrt(np.mean(m[: len(m) // h * h].reshape(-1, h) ** 2, axis=1))
    return float(np.mean(20 * np.log10(e / e.max() + 1e-12) < -30))


def main():
    renders = {name: fit(fn()) for name, fn in CLIPS.items()}
    renders = {k: match_lufs(v, TARGET_LUFS) for k, v in renders.items()}
    worst = max(true_peak(v) for v in renders.values())
    if worst > -1.0:
        renders = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in renders.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"{'clip':32s} {'LUFS':>6s} {'TP':>6s} {'>2kHz':>6s} {'gaps':>5s} {'lowmid':>7s} {'mid':>6s}")
    for name, x in renders.items():
        p = write_wav(OUT / f"{name}.wav", x, norm=False)
        bs = band_shares(x)
        print(f"{name:32s} {lufs(x):6.1f} {true_peak(x):6.1f} {10*np.log10(10**(bs['presence']/10)+10**(bs['air']/10)):6.1f} {gaps(x):5.2f} "
              f"{bs['lowmid']:7.1f} {bs['mid']:6.1f}")
        report(p)


if __name__ == "__main__":
    main()
