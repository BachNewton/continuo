"""Sextape study: every section of the song as a short excerpt (3-5 bars), played by our
own instruments, each measured against the same bars of the record. For private study,
not a recreation of the song.

    .venv\\Scripts\\python projects\\18-study-sextape\\render.py [section ...]   # default: all

What each part takes from the measurements and the transcriptions (see README.md):
  clean guitar  Chino's drop-C SG (C2 G2 C3 F3 A3 D4): the Cmaj7 arpeggio C2-C3-E3-B3 in
                quarters, the B3 bent up a half step and wavering in the second half of
                each 4-bar phrase, the B3-A3 rocking figure in the verses, the Fmaj7 shell
                F3-A3-E4 over F. A dotted-eighth echo (measured: 499 ms = 0.75 beat at
                90 bpm) and a plate. Kept near the centre: the record's intro and verses
                are almost mono (L/R correlation 0.96)
  heavy guitars the chorus: C2 pedal under a B2+B3 octave that rocks to C3+C4, then an A5;
                F5 with an E4 drone on top. Three single-note lines summed before the amp,
                so the maj7 (B over C) grinds inside the distortion. Two takes, hard left
                and right: the record's chorus guitars measure L/R correlation 0.0-0.2
  lead          Stef's 8-string: B3+B4 octaves B-B-B-A ... E over C/Am, B4-A4-G4-F4 over
                F/Dm; a swelled, bent E4 over the F pedal
  pad           Frank's keys stand-in: high swells (E5 + B5 over F, the #11; B5 D6 E6 in
                the chorus) on the clean guitar with a long plate
  bass          Sergio's picked Jaguar in drop C (C1 G1 C2 F2): C2/A1 and F2/D2 in the
                verses and pre-chorus, down an octave (C1 E1 A1, F1 D1 C1) in the chorus.
                Every chord change anticipated by an eighth (lands on the 4+)
  drums         the measured grooves per section (drumgrid.py, checked against the
                Songsterr drum tab): hats, open hats, ride, crash on every eighth, floor
                toms
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.bass import INCH, note, pickup_filter
from continuo.compare import compare, load, measure
from continuo.fx import amp, clip_stage, eq, guitar_cab, rms_normalize
from continuo.guitar import CLEAN_GUITAR, SOFT_PICK, render_take, string_for
from continuo.kerr import KERR_PICK, SHORT_SCALE, compress, render_kerr_riff, tube_bass_amp
from continuo.kit import Mix, render_pattern
from continuo.mix import eq_stereo, glue, plate, tape, width
from continuo.space import chorus, delay, stereo

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "18-study-sextape"
SONG = "Deftones - Sextape"
STEMS6 = ROOT / "references" / "stems" / "htdemucs_6s" / SONG
SR = 48000

DROP_C6 = (36, 43, 48, 53, 57, 62)
CLEAN = replace(CLEAN_GUITAR, tuning=DROP_C6)
# The lead: a bridge humbucker, long sustain (it feeds an amp, notes hang on)
LEAD = replace(CLEAN_GUITAR, tuning=(40, 45, 50, 55, 59, 64), pickup_from_bridge=1.6 * INCH,
               pickup_width=0.8 * INCH, pickup_resonance_hz=3200.0, pickup_q=1.2,
               sustain_t60=(6.0, 6.0, 5.0, 5.0, 4.5, 4.5))
JAGUAR_DROP_C = replace(SHORT_SCALE, scale=34 * INCH)   # Sergio's Fender Jaguar bass, 34"
BASS_TUNING = (24, 31, 36, 41)                         # C1 G1 C2 F2


# --- instruments -------------------------------------------------------------------------

def warp(x, curve, sr=SR):
    """Bend a rendered note: curve = [(seconds, semitones), ...] breakpoints, linear
    between them. The note is re-read at a rate of 2^(semitones/12), like a finger
    pushing the string: every partial moves together."""
    ts, ss = zip(*curve)
    t = np.arange(len(x)) / sr
    rate = 2 ** (np.interp(t, ts, ss) / 12)
    pos = np.cumsum(rate) - rate[0]
    return np.interp(pos, np.arange(len(x)), x, right=0.0)


def play(notes, bpm, guitar=CLEAN, pluck=SOFT_PICK, swell_ms=0.0, seed=0, humanize=1.0, max_fret=12, sr=SR):
    """notes: [(start_beat, length_beats, midi, velocity 0-127[, bend curve in beats])].
    A bend curve is [(beat offset from the note start, semitones), ...]."""
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    end = max(n[0] + n[1] for n in notes)
    out = np.zeros(int((end * beat + 3.0) * sr))
    for n in notes:
        start, length, m, vel = n[:4]
        s, fret = string_for(m, guitar.tuning, max_fret)
        v = float(np.clip(vel / 127 * (1 + humanize * rng.normal(0, 0.05)), 0.1, 1))
        p = replace(pluck, from_bridge=pluck.from_bridge * (1 + humanize * rng.normal(0, 0.05)))
        x = note(guitar, p, s, fret, v, length * beat, tail=1.5, sr=sr, seed=int(rng.integers(1 << 31)))
        if len(n) > 4 and n[4]:
            x = warp(x, [(b * beat, st) for b, st in n[4]], sr)
        if swell_ms:
            t = np.arange(len(x)) / sr
            x = x * (1 - np.exp(-t / (swell_ms / 1000 / 3)))
        i = max(0, int((start * beat + humanize * rng.normal(0, 0.006)) * sr))
        out[i:i + len(x)] += x[: len(out) - i]
    return pickup_filter(out, guitar, sr)


def dream(di, bpm, echo=0.4, feedback=0.45, verb=0.35, decay=2.8, spread=-9.0, chorus_mix=0.25):
    """Chino's clean: a touch of compression, lows softened (project 06: the low "dum"
    hits too hard otherwise), a slow shallow chorus, the dotted-eighth echo, and a plate.
    spread: side level in dB after the effects; the record keeps this part near mono."""
    # measured against the intro (01-intro-compare.png): the record leans on C3 (130 Hz), its
    # C2 fundamental ~10 dB down, and the top falls away above ~5 kHz
    x = eq(rms_normalize(di), ("highpass", 95, 0.7), ("highpass", 95, 0.7), ("lowshelf", 200, 0.7, -2),
           ("lowpass", 5500, 0.7), ("lowpass", 6500, 0.7), ("peak", 380, 0.9, -4))
    x = compress(x, threshold_db=-28, ratio=4, attack_ms=15, release_ms=250)
    x = chorus(x, depth_ms=1.2, rate_hz=0.5, mix=chorus_mix)
    x = delay(x, 0.75 * 60 / bpm, feedback=feedback, mix=echo, tone_hz=3000)
    x = x + verb * plate(x, decay_s=decay, predelay_ms=30, hp_hz=250, lp_hz=7000)[: len(x)]
    return width(x, side_db=spread)


def overdrive_amp(di, drive=12, gain=34):
    """Overdrive into a high-gain amp into a 4x12 (projects/03-djent/combos.py
    "a-overdrive-into-amp"), voiced thicker: a lower tight filter and less presence, for
    the Marshall JMP-1 / Matamp kind of sound rather than djent."""
    x = rms_normalize(di)
    od = eq(clip_stage(eq(x, ("highpass", 110, 0.7), ("peak", 750, 0.8, 5)), drive), ("lowpass", 5000, 0.7))
    y = guitar_cab(amp(rms_normalize(od), gain_db=gain, tight_hz=90, mids_db=1, treble_db=-2), presence_db=2)
    return eq(y, ("highpass", 70, 0.7), ("peak", 400, 0.9, -5), ("peak", 3000, 1.0, 5), ("lowpass", 8000, 0.7))


def heavy(lines, bpm, seeds=(11, 12), gain=40):
    """Double-tracked heavy guitar: `lines` are riff strings (drop C, strings C G c f),
    one per voice; each take sums its voices' DIs before the amp. Hard left/right."""
    takes = []
    for s in seeds:
        di = sum(render_take(r, bpm, seed=s * 10 + k, decay=1.4) for k, r in enumerate(lines))
        takes.append(overdrive_amp(di, gain=gain))
    n = min(len(t) for t in takes)
    return np.stack([takes[0][:n], takes[1][:n]], axis=1)


def lead(notes, bpm, swell_ms=0.0, gain=28, echo=0.35, verb=0.5):
    di = play(notes, bpm, LEAD, replace(SOFT_PICK, hardness_hz=3500, click=0.5), swell_ms=swell_ms, seed=7,
              max_fret=20)
    y = overdrive_amp(di, drive=10, gain=gain)
    y = delay(y, 0.75 * 60 / bpm, feedback=0.4, mix=echo, tone_hz=2500)
    y = y + verb * plate(y, decay_s=3.0, predelay_ms=40)[: len(y)]
    return width(y, side_db=-4)


def pad(notes, bpm):
    """Keys stand-in: slow swells high up, chorused and drowned in a long plate."""
    di = play(notes, bpm, CLEAN, swell_ms=700, seed=3, humanize=0.5, max_fret=27)
    x = chorus(eq(rms_normalize(di), ("highpass", 300, 0.7)), depth_ms=3.0, rate_hz=0.3, mix=0.6)
    return x + 1.2 * plate(x, decay_s=4.5, predelay_ms=60, hp_hz=400)[: len(x)]


def bass(riff, bpm, seed=0):
    """Sergio: picked Jaguar, drop C, into a warm tube amp just breaking up, compressed.
    Mono: the record's bass stem is centred (L/R correlation 0.8-0.97)."""
    di = render_kerr_riff(riff, bpm, bass=JAGUAR_DROP_C, pluck=replace(KERR_PICK, click=0.8),
                          tuning=BASS_TUNING, seed=seed)
    y = tube_bass_amp(rms_normalize(di), drive_db=9)
    y = compress(rms_normalize(y), threshold_db=-22, ratio=4, attack_ms=20, release_ms=150)
    return stereo(eq(y, ("lowshelf", 90, 0.7, 2)))


# --- drums: one string per bar, Songsterr-style cells: K kick, S snare, h hat, o open hat,
# r ride, C crash, T floor tom (low), t floor tom (high), lower case = softer -----------

CELL = {"K": "kick", "S": "snare", "h": "hat", "o": "open", "r": "ride", "C": "crash",
        "T": "tom5", "t": "tom4"}


def drums(bars, bpm, mix=Mix(direct=1.0, overhead=0.8, room=0.6), seed=1, ghost=()):
    """bars: list of 16-cell strings ("CK . . . Sr . r . ..."). Each bar is rendered on its
    own and summed at its offset: the kit's ride and crash re-choke every earlier voice,
    which makes long patterns very slow (see projects/12-survival-study)."""
    bar_s = 4 * 60 / bpm
    out = np.zeros((int((len(bars) * bar_s + 4.5) * SR), 2))
    for b, cells in enumerate(bars):
        pat = {}
        for i, c in enumerate(cells.split()):
            if c == ".":
                continue
            for ch in c:
                v = CELL[ch]
                line = pat.setdefault(v, ["."] * 16)
                accent = i % 4 == 0 and v in ("kick", "snare", "crash", "tom5", "tom4")
                soft = v in ("ride", "hat", "open") and i % 4 != 0
                line[i] = "g" if (b, i) in ghost else ("X" if accent else "x" if not soft else "x")
        if not pat:
            continue
        x = render_pattern({k: " ".join(v) for k, v in pat.items()}, bpm, mix, seed=seed + b)
        i0 = int(b * bar_s * SR)
        n = min(len(x), len(out) - i0)
        out[i0:i0 + n] += x[:n]
    # round 2: the record has 5-10 dB more 2-8 kHz than a plain kit mix (cymbal wash)
    return eq_stereo(out, ("highshelf", 3500, 0.7, 6))


# --- the sections ------------------------------------------------------------------------
# Notes as (beat, length, midi, velocity[, bend]). MIDI: C2 36, C3 48, E3 52, F3 53,
# A3 57, B3 59, C4 60, E4 64, A4 69, B4 71, E5 76, B5 83.

def arp_bar(b0, bend=None, ring=8):
    """The intro figure: C2 C3 E3 B3 on the beats, all left ringing for two bars."""
    return [(b0 + 0, ring, 36, 92), (b0 + 1, ring - 1, 48, 80), (b0 + 2, ring - 2, 52, 80),
            (b0 + 3, ring - 3, 59, 88, bend)]


# B3 pushed up to C4 and wavering back toward B in ~2 Hz cycles (read off
# guitar-top-intro.png, bars 3-4 of the record)
WAVER = [(0, 0), (0.25, 0), (0.55, 0.9), (0.9, 0.85), (1.2, 0.3), (1.5, 0.95), (1.85, 0.8),
         (2.15, 0.25), (2.45, 0.9), (2.8, 0.75), (3.2, 0.3), (3.6, 0.8), (4.2, 0.4), (5.0, 0.1)]


def verse_guitar(bars=4):
    """Verse: the arpeggio, then the B3-A3 rocking in the Am bar (rhythm after the
    Songsterr transcription, checked on guitar-top-intro.png)."""
    notes = []
    for k in range(0, bars, 2):
        b0 = 4 * k
        notes += [(b0, 4, 36, 92), (b0 + 1, 3, 48, 78), (b0 + 2, 2.5, 52, 78), (b0 + 3, 1.5, 59, 86),
                  (b0 + 3.5, 1.5, 57, 80),
                  (b0 + 5, 1.0, 59, 84), (b0 + 5.5, 1.0, 57, 78), (b0 + 6.25, 1.0, 59, 82),
                  (b0 + 7, 1.0, 52, 76), (b0 + 7.5, 1.0, 48, 76)]
        notes += [(b0 + 4, 4, 45, 70)]   # Am: the open A2 under it (the bass has A1)
    return notes


def f_shell(b0, top=64):
    """Fmaj7 shell: F3 alone, then A3+E4 above it: root, 3rd, 7th (the 5th left out)."""
    return [(b0, 1.0, 53, 86), (b0 + 1, 1.5, 57, 76), (b0 + 1, 1.5, top, 80), (b0 + 2.5, 1.0, 53, 80),
            (b0 + 3, 1.0, 57, 72), (b0 + 3, 1.0, top, 76), (b0 + 3.5, 0.5, 53, 72)]


def section_intro():
    bpm = 90
    gtr = play(arp_bar(0) + arp_bar(8, bend=WAVER), bpm, seed=1)
    keys = pad([(3, 13, 59, 50)], bpm)   # the keys' soft B3 under the arpeggio
    return bpm, 4, [(dream(gtr, bpm), 1.0), (keys, 0.12)]


def section_verse1():
    bpm = 90
    gtr = play(verse_guitar(4), bpm, seed=2)
    b = bass(" ".join(["d0 - - - - - - - - - - - - - A2 -", "- - - - - - - - - - - - - - - -"] * 2), bpm)
    keys = pad([(0, 3.5, 59, 50), (3.5, 4.5, 57, 50), (8, 3.5, 59, 50), (11.5, 4.5, 57, 50)], bpm)
    return bpm, 4, [(dream(gtr, bpm), 1.0), (b, 1.28), (keys, 0.15)]


def section_interlude():
    bpm = 90
    notes = sum((f_shell(4 * k) for k in range(4)), [])
    gtr = play(notes, bpm, seed=3)
    # Stef: a swelled E4 that bends up a whole step and back (both tabs mark a bend-release)
    ld = lead([(0, 7.5, 64, 80, [(0, 0), (2.0, 0), (2.6, 2), (4.0, 2), (5.0, 0)]),
               (8, 7.5, 64, 80, [(0, 0), (2.5, 0), (3.0, 2), (5.0, 1.6), (6.5, 0)])], bpm, swell_ms=500)
    keys = pad([(0, 16, 76, 60), (2, 14, 83, 45)], bpm)   # E5 + B5 over F: maj7 and #11
    b = bass(" ".join(["g0 - - - g0 - - - g0 - g0 - - - g0 -", "- - - - g0 - g0 - - - g0 - g0 - g0 g0"] * 2), bpm)
    d = drums(["h . h . Sh . h . h . h . Sh . h ."] * 3 + ["h . h . Sh . h . h . h . Sh . Kh ."], bpm)
    return bpm, 4, [(dream(gtr, bpm, echo=0.35), 0.8), (ld, 0.35), (keys, 0.2), (b, 1.28), (d, 0.9)]


V2_BASS = " ".join([
    "d0 - - - d0 - A4 hd0 d0 - - - pA3 - A2 -",     # C2, B1 hammered back to C2, slide down to A1 on the 4+
    "- - - - A2 - - - A2 - - - A2 - A1 hA2",        # A1, a G#1 grace into A1
    "d0 - - - d0 - - - d0 - - - pA3 - A2 -",
    "- - - - A2 - - - A2 - A2 - - - A0 hA2",        # G1 into A1
])


def section_verse2():
    bpm = 90
    gtr = play(verse_guitar(4), bpm, seed=4)
    d = drums(["Kh . h . Sh . h . h . Kh . Sh . Kh .", "h . Kh . Sh . h . h . Kh . Sh . Kh .",
               "Kh . h . Sh . h . h . Kh . Sh . Kh .", "h . Kh . Sh . h . h . Kh . Sh . h K"], bpm)
    keys = pad([(0, 3.5, 59, 50), (3.5, 4.5, 57, 50), (8, 3.5, 59, 50), (11.5, 4.5, 57, 50)], bpm)
    return bpm, 4, [(dream(gtr, bpm), 1.0), (bass(V2_BASS, bpm), 1.36), (d, 0.9), (keys, 0.12)]


def section_pre():
    bpm = 90
    notes = []
    for k in range(0, 4, 2):
        b0 = 4 * k
        for q in range(3):
            notes += [(b0 + q, 1.0, 53, 80), (b0 + q, 1.0, 57, 74), (b0 + q, 1.0, 64, 78)]
        notes += [(b0 + 3.5, 0.5, 69, 80)]
        for e, m in enumerate((69, 69, 64, 69, 69, 69, 64, 53)):   # A4 A4 E4 A4 A4 A4 E4 F3
            notes += [(b0 + 4 + e / 2, 0.6, m, 78)]
    gtr = play(notes, bpm, seed=5)
    ld = lead([(0, 15.5, 64, 78, [(0, 0), (3.0, 0), (3.5, 1), (6, 1), (7, 0)])], bpm, swell_ms=600)
    b = bass(" ".join(["g0 - g0 - g0 - g0 - g0 - g0 - d3 - d2 -", "d2 - d2 - d2 - d2 - d2 - d2 - d2 - d3 -"] * 2), bpm)
    d = drums(["Ko . o . So . o . o . Ko . So . Ko .", "o . Ko . So . o . o . Ko . So K o .",
               "Ko . o . So . o . o . Ko . So . Ko .", "o . Ko . So K o . Ko . Ko . So K o ."], bpm)
    return bpm, 4, [(dream(gtr, bpm, echo=0.3), 0.8), (ld, 0.3), (b, 1.36), (d, 0.9)]


# Chorus heavy riff, drop C (strings C G c f): C2 pedal, the B2+B3 octave rocking up to
# C3+C4 and back; then A5 (fret 9 on the low three strings)
CH_LOW = ">0 . 0 . 0 . 0 . 0 . 0 . 0 . 0 .   >9 - - - 9 . 9 . >9 - - - 9 . 9 ."
CH_MID = ">A4 . A4 . A4 . A5 . A4 . A4 . A4 . A5 .   >A9 - - - A9 . A9 . >A9 - - - A9 . A9 ."
CH_TOP = ">g6 . g6 . g6 . g7 . g6 . g6 . g6 . g7 .   >d9 - - - d9 . d9 . >d9 - - - d9 . d9 ."
# Chorus b: F5 (fret 5) and D5 (fret 2) with E4 on top as a drone (the maj7 of F, the 9th of D)
CB_LOW = ">5 . 5 . 5 . 5 . 5 . 5 . 5 . 5 .   >2 . 2 . 2 . 2 . 2 . 2 . 2 . 2 ."
CB_MID = ">A10 . A10 . A10 . A10 . A10 . A10 . A10 . A10 .   >A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 ."
CB_TOP = ">g11 - - - g11 - - - g11 - - - g11 - - -   >g11 - - - g11 - - - g11 - - - g11 - - -"


def section_chorus_a():
    bpm = 92
    h = heavy([" ".join([r] * 2) for r in (CH_LOW, CH_MID, CH_TOP)], bpm)
    ld = lead([(b0 + s, ln, m, 92) for b0 in (0, 8) for s, ln, m in
               ((0, 1, 59), (1, 1, 59), (2, 1, 59), (3, 0.5, 59), (3.5, 1.5, 57), (5, 0.5, 57), (5.5, 0.5, 52), (6, 2, 52))]
              + [(b0 + s, ln, m + 12, 92) for b0 in (0, 8) for s, ln, m in
                 ((0, 1, 59), (1, 1, 59), (2, 1, 59), (3, 0.5, 59), (3.5, 1.5, 57), (5, 0.5, 57), (5.5, 0.5, 52), (6, 2, 52))],
              bpm, echo=0.25, verb=0.35)
    gtr = play(verse_guitar(4), bpm, seed=6)
    keys = pad([(0, 8, 83, 50), (0, 8, 86, 45), (8, 8, 83, 50), (8, 8, 88, 45)], bpm)  # B5 D6 / B5 E6
    b = bass(" ".join(["0 - 0 - 0 - 0 - 4 - 0 - 4 - 9 -", "9 - 9 - 9 - 9 - 9 - 9 - 9 - 9 -",
                       "0 - 0 - 0 - 0 - 4 - 0 - 4 - A4 -", "A4 - 9 - 9 - 9 - 9 - 9 - 9 - 9 -"]), bpm)
    d = drums(["CK . . . Sr . r . Kr . Kr . Sr . Kr .", "r . Kr . Sr K r . Kr . Kr . Sr K r .",
               "CK . r . Sr . r S Kr . Kr . Sr . Kr .", "r . Kr . Sr K r . Kr S Kr K Sr K r ."], bpm)
    return bpm, 4, [(h, 0.75), (ld, 0.3), (dream(gtr, bpm, spread=-3), 0.25), (keys, 0.15), (b, 1.44), (d, 1.0)]


def section_chorus_b():
    bpm = 92
    h = heavy([" ".join([r] * 2) for r in (CB_LOW, CB_MID, CB_TOP)], bpm)
    line = ((0, 1, 71), (1, 1, 71), (2, 1, 71), (3, 0.5, 71), (3.5, 1.5, 69), (5, 0.5, 67), (5.5, 0.5, 67), (6, 2, 65))
    ld = lead([(b0 + s, ln, m, 92) for b0 in (0, 8) for s, ln, m in line]
              + [(b0 + s, ln, m - 12, 86) for b0 in (0, 8) for s, ln, m in line], bpm, echo=0.25, verb=0.35)
    b = bass(" ".join(["5 - 5 - 5 - 5 - 5 - 5 - 4 - 2 -", "2 - 2 - 2 - 2 - 2 - 2 - 0 - 0 -"] * 2), bpm)
    d = drums(["CK . C . CS . C . CK . CK . CS . CS .", "C . CK . CS . C . C S CK K CS K C .",
               "CK . C . CS . C S CK . CK . CS . CS .", "C t C K CS . C t Kt t T K So . . ."], bpm)
    return bpm, 4, [(h, 0.75), (ld, 0.3), (b, 1.44), (d, 1.0)]


def section_reprise():
    bpm = 91
    gtr = play(arp_bar(0) + arp_bar(8, bend=WAVER), bpm, seed=8)
    b = bass(" ".join([">0 - - - - - - - - - - - - - - -"] + ["- - - - - - - - - - - - - - - -"] * 3), bpm)
    # the held, bright B3 (the record's "other" stem: B3 B4 F#5 D#6, the harmonics of B3):
    # feedback or an EBow on the maj7
    fb = lead([(1, 15, 59, 70)], bpm, swell_ms=1500, gain=34, echo=0.3, verb=0.8)
    d = drums(["CK . . . . . . . . . . . . . . ."], bpm)
    return bpm, 4, [(dream(gtr, bpm), 1.0), (b, 1.28), (fb, 0.25), (d, 0.7)]


def section_verse3():
    bpm = 90.5
    gtr = play(verse_guitar(4), bpm, seed=9)
    b = bass(" ".join(["d0 - - - - - - - - - - - - - A2 -", "- - - - - - - - - - A2 - - - - -"] * 2), bpm)
    d = drums([". . . . Tt . . . . . . . Tt . . ."] * 4, bpm)
    return bpm, 4, [(dream(gtr, bpm), 1.0), (b, 1.28), (d, 0.9)]


def section_pre2():
    bpm = 92
    notes = []
    for k in range(4):
        b0 = 4 * k
        for e in range(8):
            notes += [(b0 + e / 2, 0.5, m, 82 if e % 2 == 0 else 70) for m in (53, 57, 64)]
    gtr = play(notes, bpm, seed=10)
    ld = lead([(0, 15.5, 64, 78, [(0, 0), (3.0, 0), (3.5, 2), (7, 1.7), (8, 0)])], bpm, swell_ms=600)
    keys = pad([(0, 16, 76, 60), (2, 14, 83, 45)], bpm)
    b = bass(" ".join(["g0 - - - g0 - - - g0 - g0 - - - g0 -", "- - - - g0 - g0 - - - g0 - g0 - g0 g0"] * 2), bpm)
    d = drums(["T . t . T . t . T . t . T . t .", "T . t . T . t . T t T . T . t t",
               "T . t . T . t t T . t . T . t t", "T t T . T t T . T t T t CS . . ."], bpm)
    return bpm, 4, [(dream(gtr, bpm, echo=0.3), 0.8), (ld, 0.3), (keys, 0.15), (b, 1.36), (d, 0.9)]


def section_outro():
    """The last chorus bars into the final hit: chorus b's riff, the fill, then one C
    chord left to ring for two bars."""
    bpm = 92
    hold = ("  >{} - - - - - - - - - - - - - - -  " + "- " * 16)
    h = heavy([" ".join([CB_LOW, hold.format("0")]), " ".join([CB_MID, hold.format("A4")]),
               " ".join([CB_TOP, hold.format("g6")])], bpm)      # C2 + B2 + B3: the last chord
    ring = play(arp_bar(16, ring=8), bpm, seed=12)
    b = bass(" ".join(["5 - 5 - 5 - 5 - 5 - 5 - 4 - 2 -", "2 - 2 - 2 - 2 - 2 - 2 - 0 - 0 -",
                       ">0 - - - - - - - - - - - - - - -", "- - - - - - - - - - - - - - - -"]), bpm)
    d = drums(["CK . C . CS . C . CK . CK . CS . CS .", "C t C K CS . C t Kt t T K So . . .",
               "CK . . . . . . . . . . . . . . ."], bpm)
    return bpm, 4, [(h, 0.75), (dream(ring, bpm), 0.6), (b, 1.44), (d, 1.0)]


SECTIONS = {  # name: (builder, record bars for the comparison)
    "01-intro": (section_intro, (1, 4)),
    "02-verse-1": (section_verse1, (9, 12)),
    "03-interlude": (section_interlude, (17, 20)),
    "04-verse-2": (section_verse2, (21, 24)),
    "05-pre-chorus": (section_pre, (29, 32)),
    "06-chorus-a": (section_chorus_a, (37, 40)),
    "07-chorus-b": (section_chorus_b, (49, 52)),
    "08-reprise": (section_reprise, (53, 56)),
    "09-verse-3": (section_verse3, (57, 60)),
    "10-pre-chorus-2": (section_pre2, (69, 72)),
    "11-outro": (section_outro, (87, 90)),
}


# --- mixing and measuring ----------------------------------------------------------------

def fit(x, n):
    x = stereo(np.asarray(x, dtype=float))
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def mixdown(bpm, bars, parts, tail_s=3.0):
    n = int((bars * 4 * 60 / bpm + tail_s) * SR)
    x = sum(g * fit(rms_normalize(p), n) for p, g in parts)
    x = glue(x, threshold_db=-30, ratio=3.0)
    x = tape(x, drive_db=7)
    fade = np.clip((n - np.arange(n)) / (0.25 * SR), 0, 1)[:, None]   # last 0.25 s fades out
    return x * fade


def bar_times():
    """The record's beat grid (analyze.beat_grid), cached: beat 4k is the downbeat of bar k+1."""
    f = OUT / "beat_grid.npy"
    if not f.exists():
        sys.path.insert(0, str(Path(__file__).parent))
        from analyze import beat_grid
        np.save(f, beat_grid()[1])
    return np.load(f)


def record_span(b0, b1):
    bt = bar_times()
    a = bt[(b0 - 1) * 4]
    b = bt[min(b1 * 4, len(bt) - 1)] if b1 * 4 < len(bt) else a + (b1 - b0 + 1) * 2.61
    return float(a), float(b)


def corr(x):
    l, r = x[:, 0], x[:, 1]
    return float(np.sum(l * r) / np.sqrt(np.sum(l ** 2) * np.sum(r ** 2) + 1e-20))


def ref_stereo(span):
    import soundfile as sf
    parts = []
    for s in ("guitar", "piano", "other", "bass", "drums"):
        x, sr = sf.read(STEMS6 / f"{s}.wav", always_2d=True)
        parts.append(x[int(span[0] * sr):int(span[1] * sr)])
    n = min(len(p) for p in parts)
    return sum(p[:n] for p in parts), sr


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [s for s in SECTIONS if not sys.argv[1:] or any(a in s for a in sys.argv[1:])]
    rows = []
    for name in todo:
        build, (b0, b1) = SECTIONS[name]
        bpm, bars, parts = build()
        bars = b1 - b0 + 1
        x = mixdown(bpm, bars, parts)
        path = write_wav(OUT / f"{name}.wav", x)
        report(path)
        span = record_span(b0, b1)
        ref, rsr = ref_stereo(span)
        res = compare({f"ref bars {b0}-{b1} (no vocals)": (ref.mean(axis=1), rsr),
                       name: (x.mean(axis=1), SR)}, OUT / f"{name}-compare.png",
                      f"{name} vs record bars {b0}-{b1} ({span[0]:.1f}-{span[1]:.1f} s)")
        rows.append((name, span, measure(ref.mean(axis=1), rsr), corr(ref), measure(x.mean(axis=1), SR), corr(x)))
    print("\n| section | | 30-60 | 60-120 | 120-250 | 250-500 | 0.5-1k | 1-2k | 2-4k | 4-8k | crest | flat | L/R corr |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, span, mr, cr, mx, cx in rows:
        for lab, m, c in (("record", mr, cr), ("ours", mx, cx)):
            print(f"| {name if lab == 'record' else ''} | {lab} | " + " | ".join(f"{v:.1f}" for v in m["bands_db"])
                  + f" | {m['crest_db']:.1f} | {m['flatness']:.2f} | {c:.2f} |")
