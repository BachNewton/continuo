"""Hole-in-Your-Heart progression (C#m - A - F#m - B, the B being the drop to the flat 7)
rewritten as *voices*: a bass plus 3-4 upper voices that lead smoothly, with a top-line
melody, instead of one broken-chord shape transposed. Three versions, one form.

    .venv\\Scripts\\python projects\\15-voices-subagent\\voices.py        # all three
    .venv\\Scripts\\python projects\\15-voices-subagent\\voices.py 2      # just one

Form (102 bpm, 4/4, 17 bars, ~40 s + ring-out):
  A1   bars 1-4    the progression; melody falls a scale E5 D#5 C#5 B4 A4 G#4 F#4
  A2   bars 5-8    the progression; melody climbs back, peaks on E5 held over the B (4-3)
  mid  bars 9-12   half time; bass climbs F# G# A B under ringing chords, the melody
                   climbs G#-A-B-C#-E in long notes, arrival on B (bVII) with E5 -> D#5
  A'   bars 13-16  the progression again with new figures
  end  bar 17      C#m(add9) rolled and left ringing

See README.md for the voicings.
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "projects" / "11-wolstenholme-rig"))

from continuo import SR  # noqa: E402
from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.bass import INCH  # noqa: E402
from continuo.fx import amp, clip_stage, eq, guitar_cab, rms_normalize  # noqa: E402
from continuo.guitar import POWER_CHORD, SOFT_PICK, render_notes, render_take  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.riff import STRING_NAMES  # noqa: E402
from continuo.space import delay, room  # noqa: E402
from continuo.wolstenholme import wolstenholme_rig  # noqa: E402
from render import CALM  # noqa: E402  (projects/11-wolstenholme-rig)

OUT = ROOT / "renders" / "15-voices-subagent"
BPM = 102
BARS = 17
STEPS = BARS * 16
SECTIONS = {"A1": (0, 4), "A2": (4, 8), "mid": (8, 12), "A'": (12, 16), "end": (16, 17)}

NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def midi(name):
    """'C#4' -> 61 (C4 = 60)."""
    return 12 * (int(name[-1]) + 1) + NAMES[name[:-1]]


# --- the guitar voices, written out bar by bar ------------------------------------------
# One token per sixteenth. '-' adds nothing (what's ringing keeps ringing). A '*' marks a
# melody (top-voice) note: played louder and left to ring longer.
#
# The inner voices lead by common tone and step: open E4 is held through C#m (b3), A (5),
# F#m (7) and Bsus4 (4), then resolves to D#4 over the B; the tenor goes G#3 -> A3 and
# holds it while A changes function (root, b3, b7) before falling back to G#3.

A1 = [
    "G#3 C#4 E4 G#4 E5* - G#4 E4 D#5* - G#4 E4 C#4 E4 G#4 -",           # C#m: rise to the melody
    "C#5* - E4 A3 C#4 E4 A4 E4 B4* - - E4 C#4 A3 C#4 E4",                # A: start on top, fall
    "F#3 C#4 A3 E4 A4* - C#4 E4 G#4* - E4 C#4 A3 - E4 -",                # F#m7: zigzag, low
    "B3 F#4* E4 A3 F#4 E4 B3 E4 D#4 - - F#4* A3 D#4 F#4 -",              # Bsus4 -> B7: E4 resolves to D#4
]
A2 = [
    "C#4 G#3 E4 D#4 G#4* - - E4 B4* - G#4 D#4 E4 - C#4 G#3",             # C#m(add9): D#4/E4 cluster
    "A3 - - E4 - - G#4 - - C#5* - - B4* - E4 G#4",                       # Amaj9: dotted-eighth hemiola
    "F#3 A3 C#4 E4 G#4 C#5* - A4 E4 G#4 - C#5 E5* - - C#5",              # F#m9: long climb to E5
    "E5* - B4 F#4 A4 - F#4 B3 D#5* - B4 F#4 A3 - F#4 D#4",               # B: E5 held over B (4-3)
]
A3 = [
    "E5* G#4 E5 C#4 E5 G#4 E5 E4 D#5* G#4 D#5 C#4 D#5 G#4 D#5 E4",      # C#m: bariolage, Bach-style
    "C#5* B4 A4 G#4 E4 - C#4 E4 B4* - A4 E4 C#4 - A3 -",                 # A: scale run down
    "F#3 C#4 A4* E4 C#4 - A3 C#4 C#5* - E4 A4 G#4 - E4 C#4",             # F#m: wide leaps
    "E5* - - B4 F#4 E4 B3 F#4 D#5* - - B4 F#4 D#4 B3 -",                 # B: sus over B again
]
END = ["G#3 C#4 E4 G#4 D#5 - E5* - - - - - - - - -"]                    # C#m(add9) rolled

# Middle: one ringing chord per bar (strummed on 1, a lighter re-strum on the "and" of 3)
# under a sustained, swelled melody. Bass climbs F# G# A B; the melody climbs the scale
# that A1's melody fell down, and lands on the same 4-3 (E5 -> D#5) over the B.
MID_CHORDS = [  # (beats in bar, notes)
    [(0, ["F#3", "C#4", "E4", "A4"]), (2.5, ["C#4", "E4", "A4"])],               # F#m9
    [(0, ["G#3", "B3", "E4", "G#4"]), (2.5, ["B3", "E4", "G#4"])],               # E/G#
    [(0, ["A3", "E4", "B4"]), (2.5, ["C#4", "E4", "B4"])],                       # A(add9)
    [(0, ["B3", "F#4", "A4", "B4"]), (2, ["B3", "D#4", "F#4", "B4"])],           # Bsus -> B
]
MID_MELODY = [  # (bar, beat, beats, note)
    (0, 0, 2, "G#4"), (0, 2, 2, "A4"), (1, 0, 4, "B4"),
    (2, 0, 2, "C#5"), (2, 2, 2, "E5"), (3, 0, 2, "E5"), (3, 2, 2.5, "D#5"),
]


def arp_events(bars, first_bar, dyn=1.0):
    """Bar strings -> (start_beat, beats, midi, velocity). A note rings until a note a
    semitone or less away is struck (same string / same voice moving), at most 2 beats
    (8 in the last bar, which rings out)."""
    ev = []
    for b, line in enumerate(bars):
        for i, t in enumerate(line.split()):
            if t != "-":
                ev.append(((first_bar + b) * 16 + i, midi(t.rstrip("*")), t.endswith("*")))
    out = []
    for k, (s, m, mel) in enumerate(ev):
        cap = 32 if s >= (BARS - 1) * 16 else (12 if mel else 8)
        end = s + cap
        for s2, m2, _ in ev[k + 1:]:
            if s2 >= end:
                break
            if abs(m2 - m) <= 1:
                end = s2
                break
        vel = (104 if mel else 74) * dyn * (0.6 if m < 57 else 1.0)   # below A3: softer
        out.append((s / 4, (end - s) / 4, m, vel))
    return out


def mid_events(first_bar=8, chords=True, melody=True):
    ev = []
    if chords:
        for b, strums in enumerate(MID_CHORDS):
            for beat, notes in strums:
                soft = 0.75 if beat else 1.0
                for k, n in enumerate(notes):  # strummed low to high, 25 ms apart
                    m = midi(n)
                    t = (first_bar + b) * 4 + beat + k * 0.025 * BPM / 60
                    ev.append((t, 4 - beat + 0.5, m, 88 * soft * (0.6 if m < 57 else 1.0)))
    mel = [((first_bar + b) * 4 + beat, ln, midi(n), 100) for b, beat, ln, n in MID_MELODY] if melody else []
    return ev, mel


def guitar_part(seed):
    ev = (arp_events(A1, 0, 0.85) + arp_events(A2, 4, 0.95) + arp_events(A3, 12, 1.0)
          + arp_events(END, 16, 1.0))
    return render_notes(ev, BPM, seed=seed)


def echo_space(di, mix=0.35, verb=0.35):
    """The Weird Fishes echo-and-space chain (06 r3), plus a low cut so the guitar sits
    above the bass."""
    di = eq(di, ("highpass", 110, 0.7), ("lowshelf", 260, 0.7, -6))
    return room(delay(di, 0.75 * 60 / BPM, feedback=0.45, mix=mix), mix=verb, rt60=2.5)


def double(make, seeds=(11, 12), spread=0.3):
    """Two takes, panned apart: each side is mostly its own take."""
    a, b = make(seeds[0]), make(seeds[1])
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    return np.stack([a[:, 0] + spread * b[:, 0], b[:, 1] + spread * a[:, 1]], axis=1)


# --- bass lines (Wolstenholme rig tokens) ---------------------------------------------

TUNING = (28, 33, 38, 43)  # E1 A1 D2 G2


def tok(m, accent=False):
    """MIDI -> riff token on the lowest string that reaches it within 9 frets (from 13)."""
    for s in range(4):
        fret = m - TUNING[s]
        if 0 <= fret <= 9:
            return (">" if accent else "") + ("" if s == 0 else STRING_NAMES[s]) + str(fret)
    return (">" if accent else "") + f"g{m - 43}"


def bass_line(bars):
    """Bars of note names ('-' hold, '.' rest, '>' accent) -> riff text."""
    out = []
    for line in bars:
        ts = line.split()
        assert len(ts) == 16, line
        for t in ts:
            out.append(t if t in "-." else tok(midi(t.lstrip(">")), t.startswith(">")))
    return " ".join(out + ["-"] * 16)   # one extra bar: the last note rings out


def roots_line(a1, a2, mid, a3, end):
    roots = ["C#2", "A1", "F#1", "B1"]
    bars = [a1.replace("R", r) for r in roots] + [a2.replace("R", r) for r in roots]
    bars += [m for m in mid]
    bars += [a3.replace("R", r).replace("O", r[:-1] + str(int(r[-1]) + 1)) for r in roots]
    return bars + [end]


# v1: roots only. A1 rings; A2 3+3+2 pulse; middle climbs; A' adds an octave answer.
V1_BASS = roots_line(
    ">R - - - - - - - - - R - - - - -",
    ">R - - R - - R - >R - - - R - - -",
    [">F#1 - - - - - - - - - - - - - - -", ">G#1 - - - - - - - - - - - - - - -",
     ">A1 - - - - - - - - - - - - - - -", ">B1 - - - - - - - >B1 - - - - - - -"],
    ">R - - R - - R - >R - - R - - O -",
    ">C#2 - - - - - - - - - - - - - - -",
)

# v2: the bass alone carries the voices: a compound line (root on the beat, inner and
# top voices answering above it), different contour and rhythm every bar.
V2_BASS = [
    # A1: eighths and dotted figures, the held E3 and the G#2-A2-A2-A2-G#2 tenor implied
    ">C#2 G#2 C#3 E3 D#3 E3 G#2 - >C#2 - E3 - D#3 C#3 G#2 -",
    ">A1 - - A2 C#3 - E3 - >A1 - E3 - C#3 B2 A2 -",
    ">F#1 - E3 - A2 - E3 - >C#3 - E3 - F#1 - A2 C#3",
    ">B1 - F#2 B2 >E3 - - - >D#3 - - - B1 F#2 B2 A2",
    # A2: running sixteenths, the melody climbs inside the line
    ">C#2 C#3 G#2 C#3 E3 C#3 G#2 C#3 D#3 E3 >G#3 E3 D#3 C#3 B2 G#2",
    ">A1 - E3 C#3 - E3 A2 - E3 B2 - C#3 E3 - A2 C#3",
    ">F#1 F#2 C#3 F#2 G#2 A2 C#3 E3 - C#3 E3 F#3 >G#3 - F#3 E3",
    ">B1 - B2 - >E3 - - >D#3 B1 - - F#2 A2 B2 C#3 D#3",
    # mid: thinned to a duet: a ringing root, then the melody note above it
    ">F#1 - - - - - C#2 - >G#2 - - - A2 - - -",
    ">G#1 - - - - - E2 - >B2 - - - - - - -",
    ">A1 - - - - - E2 - >C#3 - - - >E3 - - -",
    ">B1 - - - - - B2 - >E3 - - - >D#3 - - -",
    # A': the running line again, new shapes
    ">C#2 - G#2 C#3 E3 - D#3 E3 >G#3 - E3 C#3 D#3 - C#3 G#2",
    ">A1 A2 E3 A2 C#3 A2 B2 C#3 >E3 - C#3 A2 B2 - A1 -",
    ">F#1 - C#3 - A2 - E3 - F#1 - >G#3 - E3 - C#3 -",
    ">B1 - - - >E3 - - >D#3 B1 - F#2 A2 B2 - A2 G#2",
    ">C#2 - - - - - - - - - - - - - - -",
]

# v3: roots, locking to the power chords in the middle (1 and the "and" of 3)
V3_BASS = roots_line(
    ">R - - - - - - - - - R - - - - -",
    ">R - - R - - R - >R - - - R - - -",
    [">F#1 - - - - - - - - - >F#1 - - - - -", ">G#1 - - - - - - - - - >G#1 - - - - -",
     ">A1 - - - - - - - - - >A1 - - - - -", ">B1 - - - - - - - - - - - - - - -"],
    ">R - - - - - - - - - >R - - - - -",
    ">C#2 - - - - - - - - - - - - - - -",
)

# v3 power chords, drop C, fret on the low string (root-fifth-octave), all open (">")
REST = ". " * 16
V3_POWER = " ".join(
    [REST] * 8
    + [">6 - - - - - - - - - >6 - - - - -", ">8 - - - - - - - - - >8 - - - - -",
       ">9 - - - - - - - - - >9 - - - - -", ">11 - - - - - - - - - - - - - - -"]
    + [">1 - - - - - - - - - >1 - - - - -", ">9 - - - - - - - - - >9 - - - - -",
       ">6 - - - - - - - - - >6 - - - - -", ">11 - - - - - - - - - - - - - - -"]
    + [">1 - - - - - - - - - - - - - - -", "- " * 16]   # last chord rings an extra bar
)


# --- drums ----------------------------------------------------------------------------

def drums(version):
    E = ". " * 16
    bar = {v: [E.strip()] * BARS for v in ("kick", "snare", "hat", "ride", "crash", "china", "tom3", "tom5")}

    def put(voice, b, line):
        bar[voice][b] = line

    # A1: guitar and bass alone for two bars, then soft time on the hats
    if version == 2:  # the duo: kick in unison with the bass's downbeats from bar 1
        for b in range(4):
            put("kick", b, "X . . . . . . . X . . . . . . .")
        for b in (2, 3):
            put("hat", b, "x . . . x . . . x . . . x . . .")
    else:
        for b in (2, 3):
            put("hat", b, "g . g . g . g . g . g . g . g .")
    # A2: the groove. One push kick on the "and" of 2; snare 2 and 4; hats eighths.
    for b in range(4, 8):
        put("kick", b, "X . . . . . x . X . . . . . . .")
        put("snare", b, ". . . . X . . . . . . . X . . .")
        put("hat", b, "x . x . x . x . x . x . x . x .")
    put("crash", 4, "X . . . . . . . . . . . . . . .")
    # fill 1, into the middle: last beat only
    put("hat", 7, "x . x . x . x . x . x . . . . .")
    put("snare", 7, ". . . . X . . . . . . . X x . .")
    put("tom3", 7, ". . . . . . . . . . . . . . X .")
    put("tom5", 7, ". . . . . . . . . . . . . . . X")
    # middle: half time (snare on 3), ride quarters. v3 heavier: china + kick on the chords.
    for b in range(8, 12):
        if version == 3:
            put("kick", b, "X . . . . . . . . . X . . . . .")
            put("china", b, "X . . . . . . . . . X . . . . .")
            put("ride", b, ". . . . x . . . x . . . x . . .")
        else:
            put("kick", b, "X . . . . . . . . . . x . . . .")
            put("ride", b, "x . . . x . . . x . . . x . . .")
        put("snare", b, ". . . . . . . . X . . . . . . .")
    put("crash", 8, "X . . . . . . . . . . . . . . .")
    put("crash", 11, "X . . . . . . . . . . . . . . .")   # the arrival on B
    put("kick", 11, "X . . . . . . . . . . . . . . .")
    put("china", 11, ". " * 16 if version != 3 else "X . . . . . . . . . . . . . . .")
    # fill 2, out of the middle: snare builds over beat 4
    put("ride", 11, "x . . . x . . . x . . . . . . .")
    put("snare", 11, ". . . . . . . . X . . . x x X X")
    # A': the groove on the ride (texture change), a second push kick
    for b in range(12, 16):
        put("kick", b, "X . . . . . x . X . . x . . . .")
        put("snare", b, ". . . . X . . . . . . . X . . .")
        put("ride", b, "x . x . x . x . x . x . x . x .")
    put("crash", 12, "X . . . . . . . . . . . . . . .")
    # bar 16: stop on beat 3 and leave a beat of air before the last chord
    put("kick", 15, "X . . . . . x . X . . . . . . .")
    put("snare", 15, ". . . . X . . . X . . . . . . .")
    put("ride", 15, "x . x . x . x . x . . . . . . .")
    put("kick", 16, "X . . . . . . . . . . . . . . .")
    put("crash", 16, "X . . . . . . . . . . . . . . .")
    pattern = {v: " ".join(lines) for v, lines in bar.items() if any("X" in l or "x" in l or "g" in l for l in lines)}
    for v, line in pattern.items():
        assert len(line.split()) == STEPS, (v, len(line.split()))
    return pattern


# --- mixing ---------------------------------------------------------------------------

def norm(x, level=0.1):
    x = x if x.ndim == 2 else np.stack([x, x], axis=1)
    return x * level / max(np.sqrt(np.mean(x**2)), 1e-12)


def mixdown(*layers):
    """(signal, gain) pairs, each RMS-normalised first; then the side channel below
    120 Hz is removed so the low end is mono."""
    n = max(len(x) for x, _ in layers)
    out = np.zeros((n, 2))
    for x, g in layers:
        x = norm(x)
        out[:len(x)] += g * x
    mid, side = (out[:, 0] + out[:, 1]) / 2, (out[:, 0] - out[:, 1]) / 2
    side = eq(side, ("highpass", 120, 0.7), ("highpass", 120, 0.7))
    out = np.stack([mid + side, mid - side], axis=1)
    # the last chord rings through one extra bar, fading, so the bass's mute isn't heard
    bar = int(4 * 60 / BPM * SR)
    a, b = BARS * bar, (BARS + 1) * bar
    fade = np.ones(len(out))
    fade[a:b] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, b - a))
    fade[b:] = 0
    return (out * fade[:, None])[: b + SR // 10]


def tame_peaks(x, over_rms_db=12.0, release_ms=60.0):
    """Drum-bus peak limiter: stick transients sit ~24 dB over the mix RMS and would cap
    the whole render's loudness. Clamp peaks to 12 dB over the kit's own RMS (2 ms
    look-around, 60 ms release); the hits keep their shape, just not their spikes."""
    from scipy.ndimage import maximum_filter1d
    from scipy import signal as sg
    env = maximum_filter1d(np.abs(x).max(axis=1), int(0.002 * SR))
    r = np.exp(-1 / (release_ms / 1000 * SR))
    thr = np.sqrt(np.mean(x**2)) * 10 ** (over_rms_db / 20)
    g = np.minimum(1.0, thr / np.maximum(env, 1e-9))
    g = -sg.lfilter([1 - r], [1, -r], -g + 1) + 1   # recover slowly, clamp at once
    g = np.minimum(g, np.minimum(1.0, thr / np.maximum(env, 1e-9)))
    return x * g[:, None]


def overdrive(x, gain_db=12):  # as projects/03-djent/combos.py
    return eq(clip_stage(eq(x, ("highpass", 120, 0.7), ("peak", 750, 0.8, 6)), gain_db), ("lowpass", 5000, 0.7))


def od_amp(di):  # combos "a-overdrive-into-amp", toned down a little for ringing chords
    y = guitar_cab(amp(rms_normalize(overdrive(di)), gain_db=32, tight_hz=100))
    return eq(y, ("highpass", 80, 0.7), ("peak", 400, 0.9, -2))


SWELL_PICK = replace(SOFT_PICK, hardness_hz=1100.0, click=0.0, width=0.4 * INCH, from_bridge=11 * INCH)


def version_1():
    """Clean, dreamy guitar (double-tracked, echo and space) over the wide bass on roots."""
    def take(seed):
        di = guitar_part(seed)
        chords, mel = mid_events()
        di_mid = render_notes(chords, BPM, seed=seed + 50)
        di_mel = render_notes(mel, BPM, pluck=SWELL_PICK, swell_ms=180, seed=seed + 90)
        n = max(len(di), len(di_mid), len(di_mel))
        x = np.zeros(n)
        x[:len(di)] += di
        x[:len(di_mid)] += 1.3 * di_mid
        x[:len(di_mel)] += 1.3 * di_mel
        return echo_space(x)
    gtr = double(take)
    bass = wolstenholme_rig(bass_line(V1_BASS), BPM, **dict(CALM, dirty=0.5))
    kit = tame_peaks(render_pattern(drums(1), BPM))
    return mixdown((gtr, 1.0), (bass, 0.5), (kit, 0.55))


def version_2():
    """Bass-led: the wide rig plays a compound line that carries all the voices."""
    bass = wolstenholme_rig(bass_line(V2_BASS), BPM, **CALM)
    kit = tame_peaks(render_pattern(drums(2), BPM))
    return mixdown((bass, 1.0), (kit, 0.8))


def version_3():
    """Heavy: the clean voiced arpeggio in the A sections; overdriven power chords,
    double-tracked, ring under the middle and A'; the swelled melody rides on top."""
    def clean(seed):
        x = guitar_part(seed)
        _, mel = mid_events(chords=False)
        m = render_notes(mel, BPM, pluck=SWELL_PICK, swell_ms=180, seed=seed + 90)
        y = np.zeros(max(len(x), len(m)))
        y[:len(x)] += x
        y[:len(m)] += 1.4 * m
        return echo_space(y, mix=0.3, verb=0.3)
    gtr = double(clean, spread=0.4)
    takes = [od_amp(render_take(V3_POWER, BPM, seed=s, gate=1.0, strum_ms=9, chord=POWER_CHORD)) for s in (1, 2)]
    n = min(len(t) for t in takes)
    power = room(np.stack([takes[0][:n], takes[1][:n]], axis=1), mix=0.25, rt60=1.6)
    bass = wolstenholme_rig(bass_line(V3_BASS), BPM, **dict(CALM, dirty=1.0))
    kit = tame_peaks(render_pattern(drums(3), BPM))
    return mixdown((gtr, 0.95), (power, 1.0), (bass, 0.75), (kit, 0.8))


VERSIONS = {"1": ("1-dreamy-guitar", version_1), "2": ("2-bass-led", version_2), "3": ("3-heavy", version_3)}


# --- measurements Claude reads ---------------------------------------------------------

def contours():
    """Each arpeggio bar's contour (direction of each move) and rhythm (onset steps): the
    check that no bar is another bar's shape transposed."""
    shapes = []
    for bars in (A1, A2, A3):
        for line in bars:
            ts = line.split()
            notes = [midi(t.rstrip("*")) for t in ts if t != "-"]
            ivs = tuple(np.diff(notes))
            onsets = tuple(i for i, t in enumerate(ts) if t != "-")
            shapes.append((ivs, onsets))
    n = len(shapes)
    same_iv = sum(shapes[i][0] == shapes[j][0] for i in range(n) for j in range(i + 1, n))
    same_rhythm = sum(shapes[i][1] == shapes[j][1] for i in range(n) for j in range(i + 1, n))
    print(f"arpeggio bars: {n}, pairs with identical interval shape: {same_iv}, "
          f"identical rhythm: {same_rhythm}, distinct rhythms: {len({s[1] for s in shapes})}")


def sections(path):
    import soundfile as sf
    x, sr = sf.read(path)
    bar = 4 * 60 / BPM
    parts = []
    for name, (a, b) in SECTIONS.items():
        seg = x[int(a * bar * sr):int(b * bar * sr)]
        mid, side = seg.mean(axis=1), (seg[:, 0] - seg[:, 1]) / 2
        rms = 20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-12)
        width = 20 * np.log10(np.sqrt(np.mean(side**2)) / (np.sqrt(np.mean(mid**2)) + 1e-12) + 1e-12)
        parts.append(f"{name} {rms:5.1f} dB (side/mid {width:5.1f} dB)")
    low = eq(x[:, 0] - x[:, 1], ("lowpass", 120, 0.7)) / 2
    low_mid = eq(x.mean(axis=1), ("lowpass", 120, 0.7))
    lw = 20 * np.log10(np.sqrt(np.mean(low**2)) / np.sqrt(np.mean(low_mid**2)) + 1e-12)
    print("   " + " | ".join(parts) + f" | side/mid <120 Hz {lw:5.1f} dB")


if __name__ == "__main__":
    contours()
    for key in sys.argv[1:] or list(VERSIONS):
        name, make = VERSIONS[key]
        path = write_wav(OUT / f"{name}.wav", make())
        report(path)
        sections(path)
