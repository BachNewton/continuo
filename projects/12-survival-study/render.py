"""Survival study: eight bars of the verse groove (0:35 in the single version), played
by our own instruments. A short excerpt for study, not a recreation of the song.

What it takes from the measurements (see README.md):
  - 82 bpm, 4/4, the gallop: kick and bass on 1 + a, 2+, 3 + a, 4+, snare on 2 and 4,
    cymbal on every eighth
  - the verse's 6-bar cycle  Bb | Bb | Ebm | Gb | Cb | Gb  (i5 i iv bVI bII bVI in Bb; tonic a power chord),
    then back to Bb for two bars, so the loop lands home
  - bass: Bb1 low on the E string, chromatic walk-ups in eighths into Gb and back to Bb
  - in the song's verse the guitars are nearly absent (6-stem split: -37 to -54 dB until
    1:28, then -18): bass, drums and piano carry it. The piano plays straight eighths
    with a Bb3 pedal-ish voicing; here a clean guitar plays those voicings (we have no
    piano), a stand-in for the piano part
  - from 1:28 on, distorted guitars chug the gallop; variant b adds them, plus slow
    triad swells as a stand-in for the choir and strings, to hear the "huge" layering

    .venv\\Scripts\\python projects\\12-survival-study\\render.py

Variants:
  a-verse           drums + bass (rig v4) + piano-part eighths on clean guitar: the verse as voiced
  b-verse-huge      a + double-tracked gallop chugs + triad swells: the later-section layering
  c-rhythm-section  drums + bass only: judge the gallop and the bass tone
"""
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.compare import compare, load
from continuo.drums import bars
from continuo.fx import eq, rms_normalize
from continuo.kerr import compress
from continuo.guitar import CLEAN_GUITAR, POWER_CHORD, djent_chain, render_notes, render_take
from continuo.kit import Mix, render_pattern
from continuo.space import chorus, room
from continuo.wolstenholme import wolstenholme_rig

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "12-survival-study"
STEMS = ROOT / "references" / "stems" / "htdemucs" / "Survival - Muse"
BPM = 82
SR = 48000

# --- drums: one bar = 16 sixteenths -------------------------------------------------
KICK = "X . x x . . x . X . x x . . x ."      # the gallop: 1 + a, 2+, 3 + a, 4+
SNARE = ". . . . X . . . . . . . X . . ."
# cymbal on every eighth. Played on closed hats: the kit's ride is very slow to render
# over many bars (each hit re-chokes every earlier ride voice in continuo.kit).
HATS = "X . x . X . x . X . x . X . x ."
NONE = ". " * 16
CRASH1 = "X" + " ." * 15
DRUMS = {
    "kick": bars(*[KICK] * 8),
    "snare": bars(*[SNARE] * 8),
}
# Cymbals as their own part, so they can sit louder: the record's verse has 6-7 dB more
# 2-8 kHz than a plain kit mix, nearly all of it cymbal wash.
CYMBALS = {
    "hat": bars(*[HATS] * 8),
    # crash at the top of the cycle and on the return home
    "crash": bars(CRASH1, *[NONE] * 5, CRASH1, NONE),
}

# --- bass (Status, E1 A1 D2 G2): token fret is on the E string unless prefixed A/d ----
def gallop(t):
    """A bass bar that follows the kick: notes on 1 + a, 2+, 3 + a, 4+, each ringing."""
    return f">{t} - {t} {t} - - {t} - >{t} - {t} {t} - - {t} -"


BASS = " ".join([
    gallop("6"), gallop("6"),                       # Bb1, Bb1
    gallop("d1"),                                   # Eb2
    gallop("d4"),                                   # Gb2 (F#2)
    ">A2 - A2 A2 - - A2 - >A2 - d1 - d2 - d3 -",    # Cb1 (B1), walk Eb Fb(E) F
    ">d4 - d4 d4 - - d4 - >d4 - 3 - 4 - A0 -",      # Gb2, drop to G1 G#1 A1 into Bb
    gallop("A1"), gallop("A1"),                     # Bb1 (A string, fret 1)
])

# --- guitars (drop C: C2 G2 C3 F3), power chords on the low string fret --------------
def chug(f):
    """Gallop chugs: eighths, plus the 'a' of beats 1 and 3; the 1 and 3 ring open."""
    return f">{f} . {f} {f} {f} . {f} . >{f} . {f} {f} {f} . {f} ."


GTR = " ".join([chug(10), chug(10), chug(3), chug(6), chug(11), chug(6), chug(10), chug(10)])

# --- triad swells: (bar, MIDI pitches); common-tone voice leading around Bb4/Gb4 ------
TRIADS = [
    (0, (62, 65, 70)),   # Bb  D4 F4 Bb4
    (2, (63, 66, 70)),   # Ebm Eb4 Gb4 Bb4
    (3, (61, 66, 70)),   # Gb  Db4 Gb4 Bb4
    (4, (63, 66, 71)),   # Cb  Eb4 Gb4 Cb5
    (5, (61, 66, 70)),   # Gb
    (6, (62, 65, 70)),   # Bb
]


def pad():
    notes = []
    ends = [b for b, _ in TRIADS[1:]] + [8]
    for (b, chord), e in zip(TRIADS, ends):
        for m in chord:
            notes.append((b * 4, (e - b) * 4 - 0.1, m, 80))
    x = render_notes(notes, BPM, CLEAN_GUITAR, swell_ms=450, seed=3)
    return room(chorus(x, depth_ms=3.0, rate_hz=0.4, mix=0.5), mix=0.6, rt60=1.8)


# --- the piano part: straight eighths, voicings read from the 6-stem piano split -------
PIANO = [
    (58, 65, 70),        # Bb5   Bb3 F4 Bb4 (no third, as played)
    (58, 65, 70),
    (58, 66, 70, 75),    # Ebm   Bb3 Gb4 Bb4 Eb5
    (58, 61, 66, 70),    # Gb    Bb3 Db4 Gb4 Bb4
    (59, 66, 71, 75),    # Cb    B3 F#4 B4 D#5
    (58, 61, 66, 70),    # Gb
    (58, 65, 70),        # Bb
    (58, 65, 70),
]


def piano_part():
    notes = []
    for bar, chord in enumerate(PIANO):
        for e in range(8):
            vel = 92 if e in (0, 4) else (70 if e in (2, 6) else 80)   # 2 and 4 weaker, as measured
            notes += [(bar * 4 + e / 2, 0.45, m, vel) for m in chord]
    x = render_notes(notes, BPM, CLEAN_GUITAR, seed=5)
    return room(x, mix=0.35, rt60=1.2)


def fit(x, n):
    x = x if x.ndim == 2 else np.repeat(x[:, None], 2, axis=1)
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def bus(x):
    """Mix bus, from the measured gap to the record (crest 13 dB vs our 20 dB; the record
    has less 250-500 Hz and more 2-8 kHz): linked compression, a low-mid dip, air, and
    a soft-clip limiter."""
    side = x.mean(axis=1)
    g = compress(side, threshold_db=-26, ratio=4, attack_ms=15, release_ms=150) / np.where(np.abs(side) > 1e-9, side, 1e-9)
    g = np.clip(np.nan_to_num(g, nan=1.0), 0, 1)[:, None]
    y = x * g
    y = np.stack(
        [eq(c, ("peak", 350, 0.9, -3), ("highshelf", 5000, 0.7, 4)) for c in y.T], axis=1)
    y = rms_normalize(y, 0.1)
    return np.tanh(2.5 * y) / 2.5


def mix(parts):
    n = int(8 * 4 * 60 / BPM * SR + 2.5 * SR)
    return bus(sum(g * fit(rms_normalize(p), n) for p, g in parts))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    drums = render_pattern(DRUMS, BPM, Mix(direct=1.0, overhead=1.0, room=0.6), seed=1)
    cym = render_pattern(CYMBALS, BPM, Mix(direct=0.6, overhead=1.0, room=0.6), seed=2)
    bass_v4 = wolstenholme_rig(BASS, BPM, dirty=0.45, muff_tone=0.2, dirty_top_hz=1600, sub_db=5)
    bass_dirty = wolstenholme_rig(BASS, BPM)
    gtr = np.stack([djent_chain(render_take(GTR, BPM, chord=POWER_CHORD, seed=s), gain_db=40)
                    for s in (1, 2)], axis=1)
    swell = pad()
    keys = piano_part()

    variants = {
        "a-verse": [(drums, 1.0), (cym, 0.2), (bass_v4, 0.9), (keys, 0.4)],
        "b-verse-huge": [(drums, 1.0), (cym, 0.2), (bass_v4, 0.9), (keys, 0.3), (gtr, 0.6), (swell, 0.3)],
        "c-rhythm-section": [(drums, 1.0), (cym, 0.2), (bass_v4, 0.9)],
    }
    for name, parts in variants.items():
        report(write_wav(OUT / f"{name}.wav", mix(parts)))
    write_wav(OUT / "bass-v4-alone.wav", bass_v4)

    # measurements against the song's verse (stems summed = the mix, 0:35-0:58)
    verse = (35.25, 58.7)
    print("\nWhole mix: render vs the song's verse")
    compare({
        "ref verse mix (stems summed)": load(*(STEMS / f"{s}.wav" for s in ("bass", "drums", "other", "vocals")), span=verse),
        "ref verse, no vocals": load(*(STEMS / f"{s}.wav" for s in ("bass", "drums", "other")), span=verse),
        "a-verse": load(OUT / "a-verse.wav"),
        "b-verse-huge": load(OUT / "b-verse-huge.wav"),
    }, OUT / "compare-mix.png", "Survival verse vs study render (long-term spectrum)")
    print("\nBass: rig vs the song's verse bass stem")
    compare({
        "ref verse bass stem": load(STEMS / "bass.wav", span=verse),
        "rig v4 on this line": (bass_v4.mean(axis=1), SR),
        "rig dirty=0.8 on this line": (bass_dirty.mean(axis=1), SR),
    }, OUT / "compare-bass.png", "Survival verse bass vs Wolstenholme rig")
