"""Voice-led arpeggios over the "Hole in Your Heart" progression (C#m - A - F#m - B, the
B being the drop to the flat 7), in three instrument settings.

Kyle on v1 (projects/13): the arpeggio was one shape transposed; drums too busy; the
middle sounded like a video game. This version:

  Harmony as voices: a bass plus three upper voices that move by the smallest steps.
    Common tones hold, G#->A and A->B move a step, and the top voice is a melody:
      pass 1: C#4  B3  C#4  D#4   (rises into the bVII)
      pass 2: E4   E4  F#4  F#4   with a 4-3 suspension (E->D#) inside the B chord
    The bass walks A - G# - F# into the third chord.
  Figures change every bar: rising, turning, falling, a neighbour-note figure, and a
    suspension bar, so no two bars share a shape.
  Middle (half-time): the voices slow to ringing whole-bar chords, with a slow melody
    G#4 | A4 | G#4 (held as a 9th over F#m: a dissonance left hanging) | F#4 -> D#4.
  Drums: few notes. Pass 1 only hats and kick, pass 2 adds the backbeat, the middle is
    half-time with a ride; one fill into the middle, one into the return.

Form at 112 bpm: A (8 bars) - middle (4) - A' (4) - final chord (1), ~37 s.

    .venv\\Scripts\\python projects\\16-voices\\piece.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "projects" / "11-wolstenholme-rig"))
sys.path.insert(0, str(ROOT / "projects" / "03-djent"))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.drums import bars  # noqa: E402
from continuo.fx import amp, clip_stage, eq, guitar_cab, rms_normalize  # noqa: E402
from continuo.guitar import POWER_CHORD, render_notes, render_take  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.riff import STRING_NAMES  # noqa: E402
from continuo.space import delay, room, stereo  # noqa: E402
from continuo.wolstenholme import wolstenholme_rig  # noqa: E402
from render import CALM  # noqa: E402

OUT = ROOT / "renders" / "16-voices"
BPM = 112
E = ". " * 16

# --- harmony as voices: (bass, [upper voices low->high]) per bar -------------------
PASS1 = [(37, [52, 56, 61]),   # C#m: E3 G#3 C#4
         (33, [52, 57, 59]),   # A(add9): E3 A3 B3
         (30, [54, 57, 61]),   # F#m: F#3 A3 C#4
         (35, [54, 59, 63])]   # B: F#3 B3 D#4
PASS2 = [(37, [56, 61, 64]),   # C#m: G#3 C#4 E4
         (33, [57, 61, 64]),   # A: A3 C#4 E4
         (30, [57, 61, 66]),   # F#m: A3 C#4 F#4
         (35, [59, 64, 66])]   # Bsus4 (E4 resolves to D#4 halfway)
BASS_PASSING = {1: 32}  # in the A bar, the bass steps down to G#1 on the last beat

# figures: b = bass, 1-3 = upper voices, n = upper neighbour of the top voice
FIGURES = {
    "rise":     "b 1 2 3 2 1 2 3 b 1 2 3 2 3 2 1",
    "turn":     "b 1 3 2 1 3 2 1 b 2 3 1 2 3 1 2",
    "fall":     "b 3 2 1 3 2 1 2 b 3 2 1 2 1 2 3",
    "neighbor": "b 1 2 3 n 3 2 1 b 1 2 3 n 3 2 1",
    "open":     "b 2 3 1 3 2 1 2 b 2 3 1 3 n 3 2",
}
PLAN1 = ["rise", "turn", "fall", "neighbor"]
PLAN2 = ["turn", "neighbor", "open", "rise"]


def figure_notes(bar_i, bar, plan, start_bar, suspension=False):
    """Sixteenth notes for one bar; each rings for two sixteenths (lets voices overlap)."""
    bass, up = bar
    notes = []
    for k, tok in enumerate(FIGURES[plan].split()):
        v = list(up)
        if suspension and k >= 8:
            v = [v[0], v[1] - 1, v[2]]  # 4-3: E4 -> D#4
        if tok == "b":
            m = bass + 12  # bass note in the guitar's register
            if bar_i in BASS_PASSING and k >= 12:
                m = BASS_PASSING[bar_i] + 12
        elif tok == "n":
            m = v[2] + 2
        else:
            m = v[int(tok) - 1]
        vel = 92 if k % 4 == 0 else 70 + (k % 3) * 4
        notes.append(((start_bar * 16 + k) / 4, 0.5, m, vel))
    return notes


def arpeggio_section(plan, harmony, start_bar, last_suspension=False):
    out = []
    for i, (fig, bar) in enumerate(zip(plan, harmony)):
        out += figure_notes(i, bar, fig, start_bar + i, suspension=last_suspension and i == 3)
    return out


MID = [(37, [56, 61, 68]), (33, [57, 61, 69]), (30, [57, 61, 68]), (35, [59, 63, 66])]


def middle_notes(start_bar):
    """Half-time: each chord rolled slowly once and left ringing; a slow top melody."""
    out = []
    for i, (bass, up) in enumerate(MID):
        b0 = (start_bar + i) * 4
        for j, m in enumerate([bass + 12] + up):
            out.append((b0 + j * 0.25, 4.0 - j * 0.25, m, 84 - j * 4))
        if i == 3:  # the top falls F#4 -> D#4 at the bar's midpoint
            out.append((b0 + 2, 2.0, 63, 80))
    return out


GUITAR = (arpeggio_section(PLAN1, PASS1, 0) + arpeggio_section(PLAN2, PASS2, 4, last_suspension=True)
          + middle_notes(8) + arpeggio_section(PLAN2, PASS2, 12, last_suspension=True)
          + [(64, 4.0, 49, 84), (64.25, 3.75, 56, 78), (64.5, 3.5, 61, 76), (64.75, 3.25, 64, 74)])  # C#m

# --- bass line (wide rig, monophonic tokens) ----------------------------------------
TUNING = (28, 33, 38, 43)


def tok(m, accent=False):
    for s in range(4):
        fret = m - TUNING[s]
        if 0 <= fret <= 9:
            return (">" if accent else "") + ("" if s == 0 else STRING_NAMES[s]) + str(fret)
    return (">" if accent else "") + f"g{m - TUNING[3]}"


def bass_bar(root, passing=None, feel="roots"):
    if feel == "roots":  # root on 1, pushed on the and-of-2, octave on 3
        cells = [tok(root, True), "-", "-", "-", "-", "-", tok(root), "-",
                 tok(root + 12, True), "-", "-", "-", tok(root) if passing is None else tok(passing), "-", "-", "-"]
    else:  # half-time: one long note, a push before the next bar
        cells = [tok(root, True)] + ["-"] * 13 + [tok(root + 12), "-"]
    return " ".join(cells)


ROOTS = [37, 33, 30, 35]
BASS = " ".join(
    [bass_bar(r, 32 if i == 1 else None) for i, r in enumerate(ROOTS)] * 2
    + [bass_bar(r, feel="half") for r in ROOTS]
    + [bass_bar(r, 32 if i == 1 else None) for i, r in enumerate(ROOTS)]
    + [" ".join([tok(37, True)] + ["-"] * 15)])

# --- drums: focused ------------------------------------------------------------------
DRUMS = {
    "kick": bars(*["X . . . . . x . X . . . . . . ."] * 4,                 # pass 1
                 *["X . . . . . x . X . x . . . . ."] * 4,                 # pass 2
                 *["X . . . . . . . . . . . . . x ."] * 4,                 # middle, half-time
                 *["X . . . . . x . X . x . . . . ."] * 4, "X . . . . . . . . . . . . . . ."),
    "snare": bars(*[E] * 4,
                  *[". . . . X . . . . . . . X . . ."] * 3, ". . . . X . . . . . . . X . X X",
                  *[". . . . . . . . X . . . . . . ."] * 3, ". . . . . . . . X . . . X X X X",
                  *[". . . . X . . . . . . . X . . ."] * 4, E),
    "hat": bars(*["x . x . x . x . x . x . x . x ."] * 8, *[E] * 4,
                *["x . x . x . x . x . x . x . x ."] * 4, E),
    "ride": bars(*[E] * 8, *["x . . . x . . . x . . . x . . ."] * 4, *[E] * 5),
    "crash": bars("X . . . . . . . . . . . . . . .", *[E] * 7, "X . . . . . . . . . . . . . . .", *[E] * 3,
                  "X . . . . . . . . . . . . . . .", *[E] * 3, "X . . . . . . . . . . . . . . ."),
}
STEPS = 17 * 16

# --- instruments -----------------------------------------------------------------------
DOTTED = 0.75 * 60 / BPM


def clean_guitar(notes):
    soft = [(s, d, m, v * (0.6 if m < 50 else 1.0)) for s, d, m, v in notes]  # gentle low notes
    x = eq(render_notes(soft, BPM), ("highpass", 110, 0.7), ("lowshelf", 260, 0.7, -6))
    return room(delay(x, DOTTED, feedback=0.4, mix=0.3), mix=0.3, rt60=2.2)


def bass_line():
    return wolstenholme_rig(BASS, BPM, **CALM)


def bass_lead():
    """The arpeggio itself on the bass rig: an octave down, one voice at a time."""
    toks = ["."] * STEPS
    for s, d, m, v in sorted(GUITAR):
        i = int(round(s * 4))
        if i < STEPS and toks[i] == ".":
            toks[i] = tok(m - 12, accent=v >= 90)
    for i in range(1, STEPS):  # ring through gaps
        if toks[i] == "." and toks[i - 1] != ".":
            toks[i] = "-"
    return wolstenholme_rig(" ".join(toks), BPM, **CALM)


def heavy_middle():
    """Ringing overdriven power chords for the middle, double-tracked L/R."""
    # drop C tuning: frets for C#5, A5, F#5, B5 on the low string
    chord_bar = lambda fret: " ".join([f">{fret}"] + ["-"] * 11 + [f"{fret}", f"{fret}", f">{fret}", "-"])
    riff = " ".join([" ".join(["."] * 16)] * 8 + [chord_bar(f) for f in (1, 9, 6, 11)]
                    + [" ".join(["."] * 16)] * 5)

    def take(seed):
        x = render_take(riff, BPM, seed=seed, chord=POWER_CHORD)
        od = eq(clip_stage(eq(rms_normalize(x), ("highpass", 120, 0.7), ("peak", 750, 0.8, 6)), 12), ("lowpass", 5000, 0.7))
        return guitar_cab(amp(rms_normalize(od), gain_db=36, tight_hz=100))
    a, b = take(1), take(2)
    n = min(len(a), len(b))
    return np.stack([a[:n], b[:n]], axis=1)


def mix(parts):
    n = max(len(p) for p, _ in parts)
    out = np.zeros((n, 2))
    for p, level in parts:
        p = stereo(p)
        out[: len(p)] += p / (np.sqrt(np.mean(p**2)) + 1e-12) * 0.1 * level
    return out


if __name__ == "__main__":
    assert len(BASS.split()) == STEPS, len(BASS.split())
    assert all(len(v.split()) == STEPS for v in DRUMS.values())
    drums = render_pattern(DRUMS, BPM)
    gtr = clean_guitar(GUITAR)
    bass = bass_line()
    report(write_wav(OUT / "1-clean-guitar-voices.wav", mix([(gtr, 1.0), (bass, 0.8), (drums, 0.75)])))
    report(write_wav(OUT / "2-bass-led-voices.wav", mix([(bass_lead(), 1.0), (drums, 0.75)])))
    report(write_wav(OUT / "3-heavy-middle.wav", mix([(gtr, 0.9), (bass, 0.8), (heavy_middle(), 0.9), (drums, 0.8)])))
