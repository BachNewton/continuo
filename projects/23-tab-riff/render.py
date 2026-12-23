"""Two tabs of the same riff (an "Instrumental" section, bars 81-82, played twice),
rendered so Kyle can hear where the tabs disagree.

    .venv\\Scripts\\python projects\\23-tab-riff\\render.py

Both versions keep the root on G#1 so the only difference is the writing:
  tab1   Songsterr's tuning: a 7-string with the low string dropped to G#1 (G#1 E2 A2 D3
         G3 B3 E4). Open-string root, single notes. The climb is on the E2 string,
         frets 1-2-3: F2 F#2 G2, palm-muted and tremolo-picked.
  tab2   standard tuning, an octave down (E1 A1 ...) so its fret 4 is the same G#1.
         The four hits after each slide are G#5 power chords (fret 4 + A fret 6).
         The climb is on the low string, frets 1-2-3: F1 F#1 G1, leading into G#.

Slides are the string model's bend run downward: struck at fret 12 (or 16), the pitch
glides 12 semitones down across the eighth note. The slide-off ("12\\" with no target)
glides 9 semitones and is muted as it falls.

Tempo: 82 bpm, measured on the record (projects/12-survival-study).
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.bass import note, pickup_filter
from continuo.guitar import GUITAR, GUITAR_MUTED, PICK_MUTED, PICK_OPEN, djent_chain
from continuo.mix import match_lufs

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "23-tab-riff"
SR = 48000
BPM = 82.0

SEVEN_AB = (32, 40, 45, 50, 55, 59, 64)      # Songsterr's 7-string: G#1 E2 A2 D3 G3 B3 E4
STD_LOW = (28, 33, 38, 43, 47, 52)           # E standard, an octave down: E1 A1 D2 G2 B2 E3


def guitar(tuning, muted=False):
    g = GUITAR_MUTED if muted else GUITAR
    n = len(tuning)
    return replace(g, tuning=tuning,
                   inharmonicity=tuple(np.linspace(0.45e-4, 0.1e-4, n)),
                   sustain_t60=tuple(np.linspace(g.sustain_t60[0], g.sustain_t60[-1], n)))


# A bar is a list of (16th step, length in 16ths, [(string, fret), ...], how).
#   how: "hit" open pick, "slide" down 12 semitones, "off" slide-off, "trem" palm-muted
#   tremolo (32nds)
def bars(version):
    if version == "tab1":
        root, chord = [(0, 0)], [(0, 0)]
        slide, climb = (0, 12), [(1, 1), (1, 2), (1, 3)]
    else:
        root, chord = [(0, 4)], [(0, 4), (1, 6)]
        slide, climb = (0, 16), [(0, 1), (0, 2), (0, 3)]
        if version == "tab2o":           # the full shape: G#2 D#3 G#3 (octave on the D string)
            chord = chord + [(2, 6)]

    def cell(at):  # slide into the root, two 16ths, two 8ths: "12\0 0 0 | 0 0"
        return [(at, 2, [slide], "slide"), (at + 2, 1, chord, "hit"), (at + 3, 1, chord, "hit"),
                (at + 4, 2, chord, "hit"), (at + 6, 2, chord, "hit")]

    bar81 = cell(0) + cell(8)
    bar82 = cell(0) + [(8, 2, [slide], "off")] + [
        (10 + 2 * i, 2, [sf], "trem") for i, sf in enumerate(climb)]
    end = [(0, 2, [slide], "slide"), (2, 14, chord, "hit")]   # land back on the root
    return [bar81, bar82, bar81, bar82, end]


def fret_slide(frets, dur, delay=0.02, curve=1.4, sr=SR):
    """A slide's pitch in semitones per sample, stepping down one fret at a time.

    On a fretted guitar the fret under the finger sets the string length, so a slide is
    a fast chromatic run, not a smooth sweep (a smooth sweep is a fretless or a synth:
    through high gain it turns into a laser). The finger speeds up as it goes (`curve`),
    and each fret change takes ~2 ms rather than being an instant jump."""
    t = np.arange(int(dur * sr)) / sr
    p = np.clip((t - delay) / (dur - delay), 0, 1) ** curve
    steps = -np.minimum(np.floor(p * (frets + 1)), frets)
    a = np.exp(-1 / (0.002 * sr))
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], steps)


def render_di(version, seed, slides="fret"):
    """slides: "fret" steps across the frets, "glide" is the old smooth sweep, "none"
    plays the slide's first note as a plain hit (to hear the riff with no pitch movement)."""
    rng = np.random.default_rng(seed)
    tuning = SEVEN_AB if version == "tab1" else STD_LOW
    open_g, muted_g = guitar(tuning), guitar(tuning, muted=True)
    step = 60.0 / BPM / 4
    score = bars(version)
    out = np.zeros(int((16 * len(score) * step + 2.0) * SR))

    def place(t0, x):
        i = max(0, int((t0 + rng.normal(0, 0.004)) * SR))
        out[i:i + len(x)] += x[: len(out) - i]

    for b, bar in enumerate(score):
        for at, length, strings, how in bar:
            t0 = (16 * b + at) * step
            dur = length * step
            v = float(np.clip(0.88 + rng.normal(0, 0.04), 0.3, 1))
            for k, (s, f) in enumerate(strings):
                seed_k = int(rng.integers(1 << 31))
                if how in ("slide", "off") and slides == "none":
                    place(t0, note(open_g, PICK_OPEN, s, f, v, dur * 0.95, tail=0.25, sr=SR,
                                   seed=seed_k))
                elif how in ("slide", "off") and slides == "glide":
                    semis = -12 if how == "slide" else -9
                    x = note(open_g, PICK_OPEN, s, f, v, dur * 0.97, tail=0.15, sr=SR, seed=seed_k,
                             bend_semis=semis, bend_delay=0.02, bend_time=dur * 0.85)
                    place(t0, x)
                elif how in ("slide", "off"):
                    span = dur * 0.97
                    curve = fret_slide(12 if how == "slide" else 9, span * 0.9)
                    x = note(open_g, PICK_OPEN, s, f, v, span, tail=0.15, sr=SR, seed=seed_k,
                             pitch_curve=curve)
                    # Friction: the sliding finger drains the string as it travels.
                    x[: len(curve)] *= np.linspace(1.0, 0.55, len(curve))
                    x[len(curve):] *= 0.55
                    place(t0, x)
                elif how == "trem":
                    for j in range(4):   # four 32nds in the eighth
                        vj = float(np.clip(v * (0.95 if j % 2 == 0 else 0.85), 0.3, 1))
                        x = note(muted_g, PICK_MUTED, s, f, vj, dur / 4 * 0.9, tail=0.2, sr=SR,
                                 seed=int(rng.integers(1 << 31)))
                        place(t0 + j * dur / 4, x)
                else:
                    x = note(open_g, PICK_OPEN, s, f, v * (1 - 0.05 * k), dur * 0.95, tail=0.25,
                             sr=SR, seed=seed_k)
                    place(t0 + k * 0.005, x)
    return pickup_filter(out, open_g, SR)


def plain(version, up=24):
    """The riff as a bare plucked tone (six harmonics, exponential decay), no amp: just the
    notes and rhythm. `up` transposes (two octaves by default: G#1 is ~52 Hz, too low to
    hear clearly as a pure tone). Slides glide the pitch; palm mutes decay fast."""
    tuning = SEVEN_AB if version == "tab1" else STD_LOW
    step = 60.0 / BPM / 4
    score = bars(version)
    out = np.zeros(int((16 * len(score) * step + 1.5) * SR))

    def tone(m, dur, decay_s, glide=0.0, glide_s=None):
        n = int((dur + 0.03) * SR)
        t = np.arange(n) / SR
        r = np.clip(t / (glide_s or 1), 0, 1) if glide else np.zeros(n)
        f = 440 * 2 ** ((m + glide * r - 69) / 12)   # one frequency per sample
        phase = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(k * phase) / k ** 1.5 * np.exp(-t * k / decay_s) for k in range(1, 7))
        env = np.exp(-t / decay_s) * np.clip((dur + 0.03 - t) / 0.03, 0, 1) * np.clip(t / 0.002, 0, 1)
        return x * env

    for b, bar in enumerate(score):
        for at, length, strings, how in bar:
            t0 = (16 * b + at) * step
            dur = length * step
            for s, f in strings:
                m = tuning[s] + f + up
                if how in ("slide", "off"):
                    x = tone(m, dur, 1.0, glide=-12 if how == "slide" else -9, glide_s=dur * 0.85)
                    if how == "off":
                        x *= np.linspace(1, 0, len(x))
                    xs = [(t0, x)]
                elif how == "trem":
                    xs = [(t0 + j * dur / 4, tone(m, dur / 4, 0.06)) for j in range(4)]
                else:
                    xs = [(t0, tone(m, dur, 0.5))]
                for t, x in xs:
                    i = int(t * SR)
                    out[i:i + len(x)] += x[: len(out) - i]
    return out


def main():
    if "plain" in sys.argv:
        for version in ("tab1",):
            path = write_wav(OUT / f"{version}-plain.wav", match_lufs(plain(version), -16.0), norm=False)
            report(path)
        return
    for version in ("tab1", "tab2"):
        takes = [djent_chain(render_di(version, seed), tight_hz=110) for seed in (1, 2)]
        n = min(len(t) for t in takes)
        x = np.stack([takes[0][:n], takes[1][:n]], axis=1)   # double-tracked, hard L/R
        x = match_lufs(x, -16.0)
        path = write_wav(OUT / f"{version}.wav", x, norm=False)
        report(path)


if __name__ == "__main__":
    main()
