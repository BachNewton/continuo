"""A djent-style rhythm guitar: string model -> boost -> high-gain amp -> 4x12 cab,
double-tracked.

What the reference riff (Beyond the Flame, 1:40) measured, and how each finding is built:
  - continuous chugging, ~9-11 notes a second, no gating   -> palm-muted sixteenths
  - extremely dense, noise-like mids (flatness 0.63)       -> boost into a high-gain amp
  - weight at 120-250 Hz, little below 60 Hz                -> tight low cut before the gain
  - strong 1-4 kHz, bright to 8 kHz                         -> pick attack + presence
  - two independent performances, hard left and right      -> double-tracking

Palm muting is the core articulation: the picking hand rests on the strings at the
bridge, so the string rings briefly and its high partials die almost at once. That's
a short, thumping "chug". Accented notes in the riff notation are played open.

The string model is continuo.bass.note with guitar dimensions and tuning (drop C:
the riff notation's four strings are C2 G2 C3 F3).
"""
from dataclasses import replace

import numpy as np

from . import SR
from .bass import INCH, Bass, Pluck, note, pickup_filter
from .fx import amp, clip_stage, eq, guitar_cab, rms_normalize
from .riff import parse_riff

DROP_C = (36, 43, 48, 53)

GUITAR = Bass(
    scale=25.5 * INCH, tuning=DROP_C,
    inharmonicity=(0.4e-4, 0.3e-4, 0.25e-4, 0.2e-4),
    sustain_t60=(3.0, 3.0, 2.5, 2.5),
    pickup_from_bridge=1.6 * INCH,      # bridge humbucker
    pickup_width=0.8 * INCH,            # two coils: a wider, darker aperture
    pickup_resonance_hz=3200.0, pickup_q=1.2, max_partial_hz=9000.0,
)
# Palm mute: the hand damps the string, so short sustain and fast-dying highs.
GUITAR_MUTED = replace(GUITAR, sustain_t60=(0.35, 0.35, 0.3, 0.3))

PICK_OPEN = Pluck(from_bridge=2.5 * INCH, width=0.05 * INCH, hardness_hz=6000.0, click=3.0,
                  damping_hz=1500.0, pitch_glide=0.004, mute_t60=0.06)
PICK_MUTED = replace(PICK_OPEN, damping_hz=380.0, pitch_glide=0.008)


POWER_CHORD = (0, 1, 2)   # root, fifth, octave: in drop C, the same fret on the low three strings


def render_take(text: str, bpm: float, humanize: float = 1.5, seed: int = 0,
                gate: float = 0.95, attack: float = 1.0, decay: float = 1.0,
                chord: tuple = (), strum_ms: float = 6.0,
                sr: int = SR) -> np.ndarray:
    """One performance of the riff as a DI. Plain notes are palm-muted; accents open.

    attack  scales the pick's hardness and click (and moves the pick toward the bridge
            as it grows): >1 is a sharper, clickier front edge, <1 a rounder one.
    decay   scales how long palm-muted notes ring: <1 is a tighter, drier chug, >1 lets
            each chug run on into the next.
    """
    rng = np.random.default_rng(seed)
    events, steps = parse_riff(text)
    step_s = 60.0 / bpm / 4
    out = np.zeros(int((steps * step_s + 1.0) * sr))
    muted_bass = replace(GUITAR_MUTED, sustain_t60=tuple(s * decay for s in GUITAR_MUTED.sustain_t60))

    def shape(p: Pluck) -> Pluck:
        return replace(p, hardness_hz=p.hardness_hz * attack, click=p.click * attack**2,
                       from_bridge=p.from_bridge / attack**0.5,
                       damping_hz=p.damping_hz * (decay**0.5 if p is PICK_MUTED else 1.0))

    open_pick, muted_pick = shape(PICK_OPEN), shape(PICK_MUTED)
    for step, n_steps, string, fret, accent in events:
        bass, pluck = (GUITAR, open_pick) if accent else (muted_bass, muted_pick)
        velocity = float(np.clip((0.95 if accent else 0.82) + humanize * rng.normal(0, 0.04), 0.3, 1))
        jitter = humanize * rng.normal(0, 0.004)
        # A chord is struck as a strum: the pick reaches each string a few ms later, a
        # little softer, and every string gets its own small variation.
        for k, s_off in enumerate(chord or (0,)):
            p = replace(pluck, from_bridge=pluck.from_bridge * (1 + humanize * rng.normal(0, 0.08)))
            v = velocity * (1 - 0.05 * k) * (1 + humanize * rng.normal(0, 0.03))
            x = note(bass, p, string + s_off, fret, float(np.clip(v, 0.2, 1)),
                     n_steps * step_s * gate, tail=0.25, sr=sr, seed=int(rng.integers(1 << 31)))
            t0 = step * step_s + jitter + k * strum_ms / 1000 * (1 + 0.3 * rng.normal())
            start = max(0, int(t0 * sr))
            out[start:start + len(x)] += x[: len(out) - start]
    return pickup_filter(out, GUITAR, sr)


# --- clean six-string, for arpeggios ---------------------------------------------------

E_STANDARD = (40, 45, 50, 55, 59, 64)
CLEAN_GUITAR = Bass(
    scale=25.5 * INCH, tuning=E_STANDARD,
    inharmonicity=(0.2e-4, 0.15e-4, 0.12e-4, 0.1e-4, 0.08e-4, 0.06e-4),  # low: no "pling"
    sustain_t60=(4.0, 4.0, 3.5, 3.5, 3.0, 3.0),
    pickup_from_bridge=6.0 * INCH,     # neck pickup: round and warm
    pickup_width=0.35 * INCH,          # single coil: narrow aperture, airy top
    pickup_resonance_hz=4500.0, pickup_q=1.6, max_partial_hz=10000.0,
)
SOFT_PICK = Pluck(from_bridge=7.0 * INCH, width=0.15 * INCH, hardness_hz=2500.0, click=0.2,
                  damping_hz=1800.0, pitch_glide=0.002, mute_t60=0.25)


def string_for(midi: int, tuning=E_STANDARD, max_fret: int = 12):
    """The highest string that can play the note within reach: low frets, open sound."""
    for s in range(len(tuning) - 1, -1, -1):
        if 0 <= midi - tuning[s] <= max_fret:
            return s, midi - tuning[s]
    return 0, max(midi - tuning[0], 0)


def render_notes(notes, bpm: float, guitar: Bass = CLEAN_GUITAR, pluck: Pluck = SOFT_PICK,
                 humanize: float = 1.0, seed: int = 0, swell_ms: float = 0.0,
                 sr: int = SR) -> np.ndarray:
    """notes: [(start_beat, length_beats, midi, velocity 0-127)] -> DI (mono).

    swell_ms fades each note in over that time (like rolling up the volume knob or an
    EBow): the pluck's front edge disappears and the note blooms instead."""
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    end = max(s + d for s, d, _, _ in notes)
    out = np.zeros(int((end * beat + 3.0) * sr))
    for start, length, m, vel in notes:
        s, fret = string_for(m, guitar.tuning)
        v = float(np.clip(vel / 127 * (1 + humanize * rng.normal(0, 0.04)), 0.1, 1))
        p = replace(pluck, from_bridge=pluck.from_bridge * (1 + humanize * rng.normal(0, 0.05)))
        x = note(guitar, p, s, fret, v, length * beat, tail=1.5, sr=sr, seed=int(rng.integers(1 << 31)))
        if swell_ms > 0:
            t = np.arange(len(x)) / sr
            x = x * (1 - np.exp(-t / (swell_ms / 1000 / 3)))  # ~95% open after swell_ms
        i = max(0, int((start * beat + humanize * rng.normal(0, 0.004)) * sr))
        out[i:i + len(x)] += x[: len(out) - i]
    return pickup_filter(out, guitar, sr)


def djent_chain(di: np.ndarray, gain_db: float = 48.0, tight_hz: float = 150.0,
                boost: bool = True, presence_db: float = 3.0, sr: int = SR) -> np.ndarray:
    """Boost -> amp -> cab.

    The boost is the overdrive-pedal trick: cut lows and push the mids *before* the amp,
    with only mild clipping of its own. The amp then distorts a tighter, mid-heavy signal,
    so low chugs stay articulate instead of turning to mush."""
    x = rms_normalize(di)
    if boost:
        x = eq(x, ("highpass", 200, 0.7), ("peak", 750, 0.8, 6), sr=sr)
        x = eq(clip_stage(x, 12, bias=0.05), ("lowpass", 6000, 0.7), sr=sr)
        x = rms_normalize(x)
    y = amp(x, gain_db=gain_db, tight_hz=tight_hz, mids_db=2, treble_db=1, sr=sr)
    y = guitar_cab(y, top_hz=8500, presence_db=presence_db, sr=sr)
    # Post-EQ from measuring the reference riff: firm low cut (it has almost nothing
    # below 60 Hz), a scoop at 250-500 Hz, upper mids, and air above 4 kHz.
    return eq(y, ("highpass", 75, 0.8), ("highpass", 75, 0.6), ("peak", 380, 0.9, -4),
              ("peak", 1500, 1.0, 2), ("peak", 3000, 1.2, -2), ("highshelf", 5000, 0.7, 4), sr=sr)


def double_tracked(text: str, bpm: float, chain=djent_chain, seeds=(1, 2), take_kw=None,
                   **chain_kw) -> np.ndarray:
    """Two separate takes, hard left and right: stereo (n, 2). `take_kw` goes to
    render_take (attack, decay, gate, ...), `chain_kw` to the chain."""
    takes = [chain(render_take(text, bpm, seed=s, **(take_kw or {})), **chain_kw) for s in seeds]
    n = min(len(t) for t in takes)
    return np.stack([takes[0][:n], takes[1][:n]], axis=1)
