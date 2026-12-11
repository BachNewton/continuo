"""Be Quiet and Drive study: every section as a short excerpt (4 bars, 4-5 s per bar's
pair), played by our own instruments, and measured against the same bars of the record.
For private study, not a recreation of the song.

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\render.py [section ...]

What each part takes from the measurements and sources (README.md):
  tuning   drop C# (Db Ab Db Gb Bb Eb), bass C#1 G#1 C#2 F#2: open low Db is the tonic
  tempo    each section at its own measured tempo (no click: 89 bpm intro, ~96 by the
           post-chorus, back to ~91 in the breakdown)
  guitars  two independent takes, hard left and right, nothing in the middle (the guitar
           stem's L/R correlation is -0.08). Open-string chord voicings, not power chords:
           Db2 Db3 F3 F4 (no 5th, the 3rd on top) | Bb2 F3 Bb3 C4 (Bbsus2), a B5 slip
           and an Ab5 lead-back. Chorus: the intro's maj7 shapes over open Ab and Db.
           Tone: high-gain but not tight-djent (ADA MP-1 preamp into a Marshall: an
           overdrive into a British amp, bright 2-4 kHz)
  bass     Chi Cheng: P-bass, fingers, Ampeg SVT: a round tube bass amp with a little
           grit, mono. Verse: Db, then Bb with B hammer-ons and an A-Ab walk into Db.
           Chorus: whole notes. Breakdown: Db-F-Gb-G walk-ups.
  drums    the recorded kit. Verse: busy 16th kick (1, 1a, 2e, 2a, 3, 3a, 4e, 4a), snare
           on 2 and 4, hats on every 16th. Chorus: kick on 1 only, cymbal wash.
           Breakdown: kick in a 3-3-2 figure under crash 8ths. Fills: 16ths on beats
           3-4, kick doubling the e's and a's.
"""
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from analyze import STEMS6, downbeats  # noqa: E402

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.bass import FINGER, Bass, INCH  # noqa: E402
from continuo.compare import compare  # noqa: E402
from continuo.fx import amp, clip_stage, eq, guitar_cab, rms_normalize  # noqa: E402
from continuo.guitar import GUITAR, PICK_OPEN, render_notes  # noqa: E402
from continuo.kerr import compress, render_kerr_riff, tube_bass_amp  # noqa: E402
from continuo.kit import Mix, render_pattern  # noqa: E402
from continuo.mix import correlation, eq_stereo, glue, master, measure, pad_to, stereo  # noqa: E402
from continuo.space import chorus, delay, room  # noqa: E402
from dataclasses import replace  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "17-study-be-quiet-and-drive"
SR = 48000

# --- instruments ------------------------------------------------------------------------
DROP_CS = (37, 44, 49, 54, 58, 63)                 # Db2 Ab2 Db3 Gb3 Bb3 Eb4
GTR = replace(GUITAR, tuning=DROP_CS,
              inharmonicity=(0.4e-4, 0.3e-4, 0.25e-4, 0.2e-4, 0.15e-4, 0.1e-4),
              sustain_t60=(3.0, 3.0, 2.5, 2.5, 2.2, 2.0))
PBASS = replace(Bass(), scale=34 * INCH, tuning=(25, 32, 37, 42),   # C#1 G#1 C#2 F#2
                pickup_from_bridge=4.5 * INCH, pickup_width=0.8 * INCH,   # P split coil, mid
                pickup_resonance_hz=2500.0, pickup_q=1.3)


def overdrive(x, gain_db=12):
    """The boost in front of the amp (projects/03-djent/combos.py 'a'): low cut, a mid
    push, mild clipping. Here it stands in for the ADA MP-1's tube preamp."""
    return eq(clip_stage(eq(x, ("highpass", 120, 0.7), ("peak", 750, 0.8, 6)), gain_db), ("lowpass", 5000, 0.7))


def deftones_amp(di, gain_db=40.0):
    """Overdrive into a British high-gain amp into a 4x12, EQ'd to the guitar stem
    (tone.py, chain "e": within ~2.5 dB of the verse guitar stem in every band from 60 Hz
    to 8 kHz). Its shape: a strong scoop at 500-1k, the biggest share at 2-4 kHz (the
    fizz that reads as "wall"), body put back at 150-400 Hz, nothing below 70 Hz.
    Looser than the djent chain (tight_hz 100, not 150): open chords bloom, not chug."""
    y = amp(rms_normalize(overdrive(rms_normalize(di), 16)), gain_db=gain_db, tight_hz=100, mids_db=-2, treble_db=4)
    y = guitar_cab(y, top_hz=8500, presence_db=7)
    return eq(y, ("highpass", 90, 0.7), ("highpass", 70, 0.7), ("peak", 700, 0.7, -8), ("peak", 3200, 0.8, 6),
              ("highshelf", 5000, 0.7, 3), ("lowshelf", 220, 0.7, 5), ("peak", 350, 0.8, 4))


def strums(bars, bpm_unused=None, strum_ms=9.0, bpm=92.0):
    """bars: list of [(16th position, voicing, velocity)]: each chord rings until the next
    strum. A strum reaches the strings low to high a few ms apart."""
    notes = []
    beat_strum = strum_ms / 1000 * bpm / 60
    events = [(b * 16 + p, v, vel) for b, bar in enumerate(bars) for p, v, vel in bar]
    end = len(bars) * 16
    for i, (s, voicing, vel) in enumerate(events):
        nxt = events[i + 1][0] if i + 1 < len(events) else end + 8   # the last chord rings on
        for k, m in enumerate(voicing):
            notes.append((s / 4 + k * beat_strum, (nxt - s) / 4 * 0.97, m, vel * (1 - 0.04 * k)))
    return notes


def guitars(bars, bpm, gain_db=40.0, fx=None):
    """Two takes (different seeds and humanizing), hard left and right."""
    takes = []
    for seed in (11, 23):
        di = render_notes(strums(bars, bpm=bpm), bpm, GTR, PICK_OPEN, humanize=1.2, seed=seed)
        y = deftones_amp(di, gain_db)
        takes.append(rms_normalize(y))
    n = min(len(t) for t in takes)
    x = np.stack([takes[0][:n], takes[1][:n]], axis=1)
    return fx(x) if fx else x


def chi_bass(riff, bpm, seed=0):
    """P-bass, fingers, into an SVT-style tube amp, mono. Matched to the verse bass stem,
    which is dark and round: almost all of it is below 250 Hz (250-500 Hz sits 19 dB
    under 60-120 Hz). So the amp's output is low-passed hard, with weight at 100-200 Hz
    and only a trace of grit (a first version had 12-20 dB too much above 250 Hz)."""
    di = rms_normalize(render_kerr_riff(riff, bpm, bass=PBASS, pluck=FINGER, seed=seed, bend=0))
    y = tube_bass_amp(compress(di, threshold_db=-20, ratio=3), drive_db=14)
    y = eq(y, ("lowpass", 320, 0.7), ("lowpass", 450, 0.7), ("peak", 150, 0.9, 3), ("highpass", 32, 0.7))
    grit = eq(clip_stage(eq(di, ("highpass", 250, 0.7)), 20, bias=0.1), ("lowpass", 1200, 0.7))
    y = rms_normalize(y) + 0.04 * rms_normalize(grit[:len(y)])
    return stereo(rms_normalize(y))


# --- voicings (MIDI): measured on the 6-stem guitar, checked against Songsterr / UG ------
DB = (37, 49, 53, 65)          # Db2 Db3 F3 F4: open low and middle Db, the 3rd doubled, no 5th
BBSUS2 = (46, 53, 58, 60)      # Bb2 F3 Bb3 C4
B5 = (47, 54, 59)              # B2 F#3 B3: the slip up a semitone
AB5 = (44, 51, 56)             # Ab2 Eb3 Ab3: the 5th of Db, leading back
# The intro: Songsterr tabs Ab3+G4 / Db4+C5 over the open Bb and Eb strings; the 6-stem
# guitar's strongest peaks sit higher (G4 Eb5 Ab5 | Db4 C5 Db5 Ab5, an Ab5 on top of both:
# frets 12-18, as one other tab has it). These voicings follow the measured register.
INTRO_AB = (67, 70, 75, 80)    # G4 Bb4 Eb5 Ab5: Abmaj7sus2 (no 3rd), maj7 at the bottom
INTRO_DB = (61, 72, 73, 80)    # Db4 C5 Db5 Ab5: Dbmaj7 (no 3rd), the maj7 rubbing the octave
CH_AB = (44, 49, 56, 67)       # Ab2 Db3 Ab3 G4: open Ab and Db under Ab and G (Abmaj7sus4)
CH_DB = (37, 49, 53, 61, 72)   # Db2 Db3 F3 Db4 C5: Dbmaj7
DB5 = (37, 44, 49)             # Db2 Ab2 Db3
F5, GB5, G5 = (41, 48, 53), (42, 49, 54), (43, 50, 55)

# riff rhythm: strums lock to the kick: 1, 1a, 2, 2a, 3a, 4, 4a (guitar stem onsets)
RIFF_DB_BAR = [(p, DB, v) for p, v in ((0, 110), (3, 90), (4, 100), (7, 90), (8, 100), (11, 90), (12, 100), (15, 85))]
RIFF_BB_BAR = [(0, BBSUS2, 110), (3, BBSUS2, 90), (4, BBSUS2, 100), (7, BBSUS2, 90), (8, BBSUS2, 100),
               (11, BBSUS2, 90), (12, B5, 100), (14, AB5, 95)]
POST_DB_BAR = [(p, DB, 105 if p % 4 == 0 else 85) for p in range(0, 16, 2)] + [(p, DB, 70) for p in (3, 7, 11, 15)]
POST_DB_BAR.sort(key=lambda e: e[0])
POST_BB_BAR = sorted([(p, BBSUS2, 105 if p % 4 == 0 else 85) for p in range(0, 12, 2)] + [(p, BBSUS2, 70) for p in (3, 7)]
                     + [(12, B5, 100), (14, AB5, 95)], key=lambda e: e[0])
DOTTED = (0, 3, 6, 8, 11, 14)  # dotted-8th strum (Songsterr's intro rhythm), 3+3+2 per half
INTRO_BARS = [[(p, ch, 90 if p in (0, 8) else 70) for p in DOTTED] for ch in (INTRO_AB, INTRO_DB, INTRO_AB, INTRO_DB)]
CHORUS_BARS = [[(p, ch, 105 if p in (0, 8) else 80) for p in DOTTED] for ch in (CH_AB, CH_DB, CH_AB, CH_DB)]
BREAK_A = [(0, DB5, 110), (2, DB5, 95), (5, F5, 105), (8, F5, 100), (10, F5, 95), (13, GB5, 105)]
BREAK_B = [(0, DB5, 110), (2, DB5, 95), (5, DB5, 100), (8, DB5, 105), (10, DB5, 95), (13, DB5, 100)]

# --- bass (riff tokens: fret on the Db string unless prefixed A = the Ab string) ------------
B_DB = ">0 - - 0 - - 0 - >0 - - 0 - - 0 -"                   # Db1, re-picked 3+3+2
B_BB = ">9 - h10 p9 - h10 - p9 9 - - 9 8 - A0 -"              # Bb1, B hammer-ons, A, Ab into Db
B_AB_WHOLE = ">A0 - - - - - - - - - - - - - - -"
B_DB_WHOLE = ">0 - - - - - - - - - - - - - - -"
B_BREAK_A = ">0 - 0 - - 0 - - 4 - 4 - - 5 6 -"                # Db Db | F F | Gb G (kick-locked)
B_BREAK_B = ">0 - 0 - - 0 - - 0 - 0 - - 0 - -"

# --- drums (16 steps per bar) -------------------------------------------------------------
N = ". " * 16
K_DB = "X . . x . x . x X . . x . x . x"      # 1, 1a, 2e, 2a, 3, 3a, 4e, 4a
K_BB = "X . . x . . . . X x . x . x . x"      # 1, 1a, 3, 3e, 3a, 4e, 4a
SN = ". . . . X . . . . . . . X . . ."
K_FILL = "X . . x . x . x . x . x . x . x"    # the fill bar: kick doubles the e's and a's of 3-4
SN_FILL = ". . . . X . . . X x . x X x . x"   # snare 16ths on beats 3-4
CRASH1 = "X" + " ." * 15
HATS16 = "x " * 16
OPEN8 = "X . x . X . x . X . x . X . x ."


def bar_pattern(*bars):
    return " ".join(bars)


def drums_verse(open_hats, fill=True):
    k = [K_DB, K_BB, K_DB, K_FILL if fill else K_BB]
    s = [SN, SN, SN, SN_FILL if fill else SN]
    pat = {"kick": bar_pattern(*k), "snare": bar_pattern(*s), "crash": bar_pattern(CRASH1, N, N, N)}
    if open_hats:   # riff/interludes: a washier, open hat (the crack band is lit on every 16th)
        pat["open"] = bar_pattern(*[OPEN8] * 4)
    else:           # verse: tighter hats, every 16th
        pat["hat"] = bar_pattern(*[HATS16] * 4)
    return pat


def drums_chorus():
    # kick on 1 (and 1e / 3 now and then), snare 2 and 4, cymbal wash on every 8th
    k = ["X x . . . . . . . . . . . . . .", "X . . . . . . . x x . . . . . .",
         "X x . . . . . . . . . . . . . .", K_FILL]
    s = [SN, ". . . . X . . . . g . . X . . .", SN, SN_FILL]
    crash = bar_pattern(CRASH1, "x . . . x . . . x . . . x . . .", "X . . . x . . . x . . . x . . .", "x . . . x . . . . . . . . . . .")
    return {"kick": bar_pattern(*k), "snare": bar_pattern(*s), "crash": crash, "open": bar_pattern(*["x . x . " * 4] * 4)}


def drums_breakdown():
    k = "X . X . . X . . X . X . . X . ."      # 3-3-2 x2 (1, 1+, 2e | 3, 3+, 4e)
    return {"kick": bar_pattern(*[k] * 4), "snare": bar_pattern(*[SN] * 4),
            "crash": bar_pattern(*["X . x . X . x . X . x . X . x ."] * 4)}


# --- sections: (record bars for the measurement, bars of our excerpt) ---------------------
SECTIONS = {
    "01-intro": (0, 4),
    "02-riff": (5, 9),           # the band comes in (0:14); the interludes are the same riff
    "03-verse": (17, 21),        # verse 1, bars 5-8, ending on the phrase fill (0:45)
    "04-chorus": (37, 41),       # chorus 1, second half, with the fill (1:37)
    "05-post-chorus": (61, 65),  # after chorus 2 (2:38): the riff, strummed harder
    "06-breakdown": (69, 73),    # the Db pedal walk-up (2:59)
}


def section_bpm(b0, b1):
    db = downbeats()
    return 60 * 4 * (b1 - b0) / (db[b1] - db[b0])


def make(name):
    b0, b1 = SECTIONS[name]
    bpm = section_bpm(b0, b1)
    n = int(4 * 4 * 60 / bpm * SR + 2.0 * SR)
    t0 = time.time()
    if name == "01-intro":
        fx = lambda x: room(delay(chorus(x, depth_ms=3.0, rate_hz=0.8, mix=0.6), 60 / bpm * 0.75, feedback=0.3, mix=0.25),
                            mix=0.3, rt60=1.0)
        thin = lambda x: eq_stereo(fx(x), ("highpass", 300, 0.7), ("highpass", 250, 0.7), ("peak", 700, 0.8, -3))
        parts = [(guitars(INTRO_BARS, bpm, gain_db=36, fx=thin), 1.0)]
    elif name in ("02-riff", "03-verse"):
        g = guitars([RIFF_DB_BAR, RIFF_BB_BAR] * 2, bpm)
        b = chi_bass(" ".join([B_DB, B_BB, B_DB, B_BB]), bpm)
        d = render_pattern(drums_verse(open_hats=(name == "02-riff")), bpm, Mix(direct=1.0, overhead=0.8, room=0.5), seed=3)
        parts = [(g, 1.3), (b, 0.8), (d, 0.9)]
    elif name == "04-chorus":
        g = guitars(CHORUS_BARS, bpm, fx=lambda x: chorus(x, depth_ms=2.0, rate_hz=0.6, mix=0.35))
        b = chi_bass(" ".join([B_AB_WHOLE, B_DB_WHOLE] * 2), bpm)
        d = render_pattern(drums_chorus(), bpm, Mix(direct=0.8, overhead=1.0, room=0.7), seed=4)
        parts = [(g, 1.3), (b, 0.7), (d, 0.8)]
    elif name == "05-post-chorus":
        g = guitars([POST_DB_BAR, POST_BB_BAR] * 2, bpm, gain_db=44)
        b = chi_bass(" ".join([B_DB, B_BB, B_DB, B_BB]), bpm)
        d = render_pattern(drums_verse(open_hats=True), bpm, Mix(direct=1.0, overhead=0.9, room=0.6), seed=5)
        parts = [(g, 1.3), (b, 0.8), (d, 0.9)]
    elif name == "06-breakdown":
        g = guitars([BREAK_A, BREAK_B] * 2, bpm, gain_db=44)
        b = chi_bass(" ".join([B_BREAK_A, B_BREAK_B] * 2), bpm)
        d = render_pattern(drums_breakdown(), bpm, Mix(direct=1.0, overhead=1.0, room=0.6), seed=6)
        parts = [(g, 1.3), (b, 0.8), (d, 0.9)]
    # The record has 2-5 dB more at 4-8 kHz (cymbal wash) and is denser: crest 15-16 dB
    # and a short-term level spread of 1.4 dB, against our first pass's 17-18 and 2.4-3.
    parts = [(eq_stereo(p, ("highshelf", 5000, 0.7, 4)) if k == len(parts) - 1 and len(parts) > 1 else p, gain)
             for k, (p, gain) in enumerate(parts)]
    x = sum(gain * pad_to(rms_normalize(p), n) for p, gain in parts)
    x = glue(x, threshold_db=-28, ratio=3, attack_ms=10)
    y, _ = master(x, target_lufs=-14.0)
    report(write_wav(OUT / f"{name}.wav", y))
    print(f"  {name}: {bpm:.1f} bpm, rendered in {time.time() - t0:.0f} s")
    return y, parts


def reference(b0, b1, stems=("bass", "drums", "guitar", "other", "piano")):
    """The record's same bars, vocals excluded: the 6 stems summed (stereo)."""
    db = downbeats()
    x = None
    for s in stems:
        y, sr = sf.read(STEMS6 / f"{s}.wav")
        y = y[int(db[b0] * sr):int(db[b1] * sr)]
        x = y if x is None else x + y
    return x, sr


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or list(SECTIONS)
    rows = []
    for name in names:
        y, parts = make(name)
        b0, b1 = SECTIONS[name]
        ref, rsr = reference(b0, b1)
        print(f"\n{name}: render vs the record's bars {b0}-{b1 - 1} (vocals excluded)")
        res = compare({f"ref {name} (bars {b0}-{b1 - 1})": (ref.mean(axis=1), rsr), name: (y.mean(axis=1), SR)},
                      OUT / f"{name}-compare.png", f"{name}: record vs study render (long-term spectrum)")
        g = parts[0][0]
        gref, _ = reference(b0, b1, ("guitar",))
        ms, mr = measure(y, SR), measure(ref, rsr)
        print(f"  stereo: guitar L/R corr ours {correlation(g):.2f} vs stem {correlation(gref, sr=rsr):.2f}; "
              f"mix corr ours {ms['corr']:.2f} vs record {mr['corr']:.2f}; side/mid ours {ms['side_mid_db']:.1f} vs {mr['side_mid_db']:.1f} dB")
        rows.append((name, res))
    # the verse, part by part, against its stems
    if "03-verse" in names:
        b0, b1 = SECTIONS["03-verse"]
        bpm = section_bpm(b0, b1)
        print("\n03-verse, parts against their stems")
        g = guitars([RIFF_DB_BAR, RIFF_BB_BAR] * 2, bpm)
        gref, rsr = reference(b0, b1, ("guitar",))
        compare({"ref guitar stem (verse)": (gref.mean(axis=1), rsr), "our two guitars": (g.mean(axis=1), SR)},
                OUT / "03-verse-guitar-compare.png", "Verse guitars: stem vs ours")
        b = chi_bass(" ".join([B_DB, B_BB, B_DB, B_BB]), bpm)
        bref, rsr = reference(b0, b1, ("bass",))
        compare({"ref bass stem (verse)": (bref.mean(axis=1), rsr), "our Chi bass": (b.mean(axis=1), SR)},
                OUT / "03-verse-bass-compare.png", "Verse bass: stem vs ours")
        write_wav(OUT / "03-verse-bass-alone.wav", master(b, target_lufs=-16)[0])
        write_wav(OUT / "03-verse-guitars-alone.wav", master(g, target_lufs=-16)[0])
