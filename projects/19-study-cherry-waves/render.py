"""Cherry Waves study: three short excerpts of the instrumental bed, played by our own
instruments, with Kyle's isolated reference vocal laid on top in time. Private study
renders: they stay in renders/ (gitignored), because they contain the reference vocal.

    .venv\\Scripts\\python projects\\19-study-cherry-waves\\render.py [grid|a|b|c|v|all]   (grid: fit the 124-bpm grid to the vocal; v: vocal excerpts alone)

What the beds are built from (README.md has the sources and confidence):
  - grid: 124 bpm, 4/4, steady (Songsterr's transcription; its bar 9 lands on the vocal's
    first entry at 15.4 s, and every later section mark lands on a vocal boundary)
  - form (Songsterr bars): intro 1-8, verse I 9-24, pre-chorus I 25-32, chorus I 33-44,
    break 45-52, verse II 53-68, pre-chorus II 69-76, chorus II 77-92, bridge 93-108,
    chorus III 109-130, outro 131-162
  - verse: A pedal in the bass; a clean figure with a high B ringing over E, then F
    (5 -> b6 of A), then G (Delgado's part on record, per a tabber; every tab has the
    same pitches). The vocal sits on G#, F#, B over it: the major 7th, 6th and 9th of A.
  - pre-chorus: A5 / Asus2 wall, struck in quarters
  - chorus: D5 two bars, B5 two bars (bass D2 then B1); the third of the B chord is
    left to the vocal and a pad (B_THIRD below)
  - bridge: E5 E5 E5 E5 D5, then F5 with an added G and B (a Lydian F, #11), twice per
    two bars; the bass E-D-F
  - tunings, concert pitch: Carpenter 7-string drop F# (F#1 C#2 F#2 B2 E3 G#3 C#4),
    Chino Strat drop D, bass drop D. Our guitar model is drop C and our bass E standard:
    the same concert pitches are played, just fretted differently.

Excerpts (8 bars each, cut from the vocal at the same bars; every file starts 0.25 s
before bar 1 so the vocal's pickups are kept):
  a  verse I, bars 9-16 (0:15.5): clean echo figure, pad, A pedal bass, two drum feels
  b  pre-chorus I into chorus I, bars 29-36 (0:54.2): the dreamy-to-heavy turn, two
     guitar walls (fuzz into amp vs the djent chain)
  c  bridge, bars 93-100 (2:58.1): the E-D-F riff under the "wave" calls
"""
import sys
from pathlib import Path

import librosa
import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.drums import bars
from continuo.fx import eq, fuzz, guitar_cab, amp, rms_normalize
from continuo.guitar import POWER_CHORD, djent_chain, render_notes, render_take
from continuo.kit import Mix, render_pattern
from continuo.mix import (compressor, echo, glue, lufs, match_lufs, measure, mono_below,
                          pad_to, plate, stereo, width)
from continuo.space import chorus, room
from continuo.wolstenholme import wolstenholme_rig

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "references" / "Deftones Cherry Waves Vocals Only.mp3"
OUT = ROOT / "renders" / "19-study-cherry-waves"
SR = 48000
BPM = 124
BAR = 240 / BPM            # 1.935 s
T0 = 0.0                   # time of bar 1 in the reference; fitted by grid_fit() below
TAIL = 2.0                 # ring-out after the 8 bars
PRE = 0.25                 # pre-roll before bar 1 of an excerpt, so pickups aren't cut
B_THIRD = 62               # D4: the chorus B chord is minor (the vocal sings D, never D#; see README)

sys.path.insert(0, str(ROOT / "projects" / "03-djent"))


def bar_time(b):
    return T0 + (b - 1) * BAR


# --- the vocal --------------------------------------------------------------------------
def vocal(first_bar, n_bars=8):
    a = bar_time(first_bar)
    x, _ = librosa.load(SRC, sr=SR, mono=False, offset=a - PRE, duration=PRE + n_bars * BAR + TAIL)
    x = x.T
    f = np.ones(len(x))
    k = int(0.01 * SR)
    f[:k] = np.linspace(0, 1, k)
    f[-int(TAIL * SR):] = np.linspace(1, 0, int(TAIL * SR))  # fade over the ring-out
    return x * f[:, None]


def grid_fit():
    """Phase of a 124-bpm sixteenth grid that best matches the vocal's onsets, for the
    first and second half of the song separately (steady tempo = the same phase)."""
    y, sr = librosa.load(SRC, sr=22050, mono=True)
    hop = 64
    o = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    t = np.arange(len(o)) * hop / sr
    six = 60 / BPM / 4
    for name, a, b in (("0:15-2:30", 15, 150), ("2:30-4:40", 150, 280), ("whole", 15, 280)):
        m = (t >= a) & (t < b)
        best = []
        for ph in np.arange(0, six, 0.002):
            idx = np.round((t[m] - ph) / six)
            best.append((np.sum(o[m] * np.cos(2 * np.pi * (t[m] - ph) / six)), ph))
        s, ph = max(best)
        print(f"  {name}: sixteenth-grid phase {ph * 1000:.0f} ms (of {six * 1000:.0f})")


# --- instruments ------------------------------------------------------------------------
def n16(bar_tokens):
    return " ".join(bar_tokens)


def kit(pattern, mix=Mix(direct=1.0, overhead=0.8, room=0.7), seed=1):
    return render_pattern(pattern, BPM, mix, seed=seed)


def clean_figure(n_bars=8):
    """The verse figure: a high B ringing against E4 (2 bars), F4 (2 bars), in eighths,
    with sparse Strat notes above. Heavy echo (a tabber: 'play with heavy echo/delay')."""
    lower = [64, 64, 65, 65, 64, 64, 65, 67]          # E E F F E E F G, one per bar
    notes = []
    for b in range(n_bars):
        for e in range(8):
            m = 71 if e % 2 == 0 else lower[b]
            notes.append((b * 4 + e / 2, 0.9, m, 78 if e % 2 == 0 else 70))
    fig = render_notes(notes, BPM, seed=4)
    # Chino's sparse second guitar: E4 on 1, B4 on 3+, the C#4 (the third) now and then
    sparse = []
    for b in range(0, n_bars, 2):
        sparse += [(b * 4, 2.5, 64, 70), (b * 4 + 2.5, 3.0, 71, 64), (b * 4 + 6, 2.0, 61, 60)]
    gtr2 = render_notes(sparse, BPM, seed=9, swell_ms=120)
    n = max(len(fig), len(gtr2))
    fig = np.pad(fig, (0, n - len(fig)))
    gtr2 = np.pad(gtr2, (0, n - len(gtr2)))
    f = chorus(rms_normalize(fig), depth_ms=2.5, rate_hz=0.5, mix=0.5)
    g2 = stereo(rms_normalize(gtr2)) * np.array([0.35, 0.65])   # a little right
    dry = f + 0.6 * g2
    wet = echo(dry, 0.75 * 60 / BPM, feedback=0.45, tone_hz=2500, repeats=8)  # dotted eighth
    return room(pad_to(dry, len(wet)) + 0.6 * wet, mix=0.5, rt60=1.6)


def pad(chords, n_bars=8, level=1.0):
    """Delgado's pad (an RS7000 pad, per Songsterr's credits), as swelled clean-guitar
    notes through chorus and a long plate: [(bar, beats, midi notes)]."""
    notes = [(b * 4, d - 0.1, m, 70) for b, d, ms in chords for m in ms]
    x = render_notes(notes, BPM, seed=5, swell_ms=900)
    x = eq(x, ("lowpass", 3000, 0.7), ("highpass", 150, 0.7))
    x = chorus(rms_normalize(x), depth_ms=4, rate_hz=0.3, mix=0.6)
    w = plate(x, decay_s=3.0, predelay_ms=30)
    return pad_to(x, len(w)) + 1.2 * w * level


def wall(riff, chain="fuzz-amp", seeds=(1, 2)):
    """Double-tracked heavy guitar, hard left and right. chain: 'fuzz-amp' is combo b
    of projects/03-djent (fuzz into amp: a thick, saturated wall), 'djent' the tighter
    boost-into-amp chain."""
    from combos import COMBOS
    takes = []
    for s in seeds:
        di = rms_normalize(render_take(riff, BPM, chord=POWER_CHORD, seed=s, humanize=1.2, decay=1.6))
        y = COMBOS["b-fuzz-into-amp"](di) if chain == "fuzz-amp" else djent_chain(di, gain_db=40)
        # less fizz, more low-mid body than the djent voicing: the SNW wall is dark
        takes.append(eq(rms_normalize(y), ("highpass", 70, 0.7), ("lowpass", 7000, 0.7),
                        ("peak", 250, 0.8, 2)))
    n = min(len(t) for t in takes)
    return np.stack([takes[0][:n], takes[1][:n]], axis=1)


def bass(riff, dirty=0.3):
    """Chi's P-bass (finger, drop D on record) through the Wolstenholme rig set clean-ish:
    the clean sub path plus a little dirt for growl."""
    b = wolstenholme_rig(riff, BPM, dirty=dirty, muff_tone=0.3, dirty_top_hz=2500, sub_db=2)
    return mono_below(b, 150)


def bed_mix(parts, n):
    """parts: [(stereo array, gain_db)] -> glued bed."""
    x = sum(pad_to(rms_normalize(stereo(p)) * 10 ** (g / 20), n) for p, g in parts)
    x = glue(x, threshold_db=-24, ratio=2)
    # bus: the first renders measured dark (85% of the power under 500-650 Hz) and spiky
    # (crest 19-22 dB): less low shelf, more upper mids and air, then a soft clip
    x = np.stack([eq(c, ("lowshelf", 120, 0.7, -3), ("peak", 2500, 0.8, 3), ("highshelf", 5000, 0.7, 4))
                  for c in x.T], axis=1)
    x = rms_normalize(x, 0.1)
    x = np.tanh(2.5 * x) / 2.5
    return np.concatenate([np.zeros((int(PRE * SR), 2)), x])   # same pre-roll as the vocal


def with_vocal(bed, voc, vocal_db=0.0):
    """Vocal on top at about the bed's loudness (+vocal_db), then the same mild glue."""
    n = max(len(bed), len(voc))
    b = match_lufs(pad_to(bed, n), -20)
    v = match_lufs(pad_to(voc, n), -20 + vocal_db)
    return compressor(b + v, threshold_db=-18, ratio=2, attack_ms=20, release_ms=150)


# --- excerpt a: verse I, bars 9-16 -------------------------------------------------------
HATS8 = "x . g . x . g . x . g . x . g ."
NONE = ". " * 16
DRUMS_A = {
    "halftime": {   # the 62-bpm feel karaoke-version describes: snare on 3
        "kick": bars(*["X . . . . . x . . . . . . . . ."] * 8),
        "snare": bars(*[". . . . . . . . X . . . . . . ."] * 8),
        "hat": bars(*[HATS8] * 8),
    },
    "backbeat": {   # straight 124: snare on 2 and 4
        "kick": bars(*["X . . . . . x . X . . . . . . ."] * 8),
        "snare": bars(*[". . . . X . . . . . . . X . . ."] * 8),
        "hat": bars(*[HATS8] * 8),
    },
}
# bass, E standard frets (E1 A1 D2 G2): A1 pedal, E2, G#2-A2, up to B2 / D3
BASS_A = " ".join([
    ">A0 - - d2 - - d6 d7 - - A0 - - d2 - -",
    ">A0 - - d2 - - d6 d7 - - g4 - - g7 - -",
] * 4)


def excerpt_a():
    fig = clean_figure()
    p = pad([(b, 8, (45, 52, 59)) for b in range(0, 8, 2)])        # A2 E3 B3: Asus2
    bs = bass(BASS_A, dirty=0.15)
    n = int((8 * BAR + TAIL) * SR)
    voc = vocal(9)
    outs = {}
    for feel, pat in DRUMS_A.items():
        dr = kit(pat, Mix(direct=0.8, overhead=0.8, room=1.0))
        bed = bed_mix([(dr, -2), (bs, -3), (fig, 0), (p, -9)], n)
        outs[f"a-verse-{feel}-bed"] = bed
        outs[f"a-verse-{feel}+vocal"] = with_vocal(bed, voc)
    return outs


# --- excerpt b: pre-chorus I bars 29-32 into chorus I bars 33-36 --------------------------
# drop C frets on the low string, power chords: A5 = 9, D5 = 2, B5 = 11
PRE_RIFF = ">9 - - - " * 16                                          # quarters, 4 bars
CHO = (">2 - >2 - " * 8) + (">11 - >11 - " * 8)                  # eighths: D5 2 bars, B5 2 bars
DRUMS_B = {
    "kick": bars(*["X . . . X . . . X . . . X . . ."] * 4,          # pre: four on the floor
                 *["X . . . . . x . X . x . . . . ."] * 4),
    "snare": bars(*[". . . . X . . . . . . . X . . ."] * 4,
                  *[". . . . X . . . . . . . X . . ."] * 4),
    "hat": bars(*[HATS8] * 4, *[NONE] * 4),
    "open": bars(*[NONE] * 4, *["x . x . x . x . x . x . x . x ."] * 4),
    "crash": bars(*[NONE] * 3, ". . . . . . . . . . . . . . . .",
                  "X . . . . . . . . . . . . . . .", NONE, "X . . . . . . . . . . . . . . .", NONE),
}
# bass: A1 eighths (pre), D2 eighths 2 bars, B1 eighths with a lift to E2 (chorus)
BASS_B = " ".join([">A0 - A0 - A0 - A0 - A0 - A0 - d7 - g4 -"] * 3
                  + [">A0 - A0 - A0 - A0 - d6 - d6 - g4 - g7 -"]
                  + [">A5 - A5 - A5 - A5 - A5 - A5 - A5 - A5 -"] * 2
                  + [">7 - 7 - 7 - 7 - 7 - 7 - 7 - 7 -", ">7 - 7 - 7 - 7 - A7 - A7 - A7 - A7 -"])


def excerpt_b():
    riff = PRE_RIFF.strip() + " " + CHO.strip()
    p = pad([(0, 16, (45, 52, 59, 64)),                        # Asus2 under the pre-chorus
             (4, 8, (50, 57, 62, 66)),                         # D: D3 A3 D4 F#4
             (6, 8, (47, 54, 59, B_THIRD))])                   # B: B2 F#3 B3 + third
    bs = bass(BASS_B, dirty=0.45)
    dr = kit(DRUMS_B)
    n = int((8 * BAR + TAIL) * SR)
    voc = vocal(29)
    outs = {}
    for name, chain in (("fuzzwall", "fuzz-amp"), ("djentwall", "djent")):
        g = wall(riff, chain)
        bed = bed_mix([(dr, -1), (bs, -2), (g, -1), (p, -8)], n)
        outs[f"b-prechorus-chorus-{name}-bed"] = bed
        outs[f"b-prechorus-chorus-{name}+vocal"] = with_vocal(bed, voc)
    return outs


# --- excerpt c: bridge, bars 93-100 ------------------------------------------------------
# two-bar riff (drop C frets): E5 x4 eighths, D5 held, then F5 eighths for a bar
BRIDGE = ">4 - 4 - 4 - 4 - >2 - - - - - - - " + ">5 - 5 - 5 - 5 - 5 - 5 - 5 - >5 - - -"
BASS_C = " ".join([">A7 - A7 - A7 - A5 - - - - - - - - -", ">d3 - d3 - d3 - d3 - d3 - d3 - A5 - - -"] * 4)
DRUMS_C = {
    "kick": bars(*["X . . x . . X . . . X . . . . .", "X . . x . . X . . . X . . . x ."] * 4),
    "snare": bars(*[". . . . X . . . . . . . X . . ."] * 8),
    "open": bars(*["x . x . x . x . x . x . x . x ."] * 8),
    "crash": bars(*(["X . . . . . . . . . . . . . . ."] + [NONE] * 3) * 2),
}


def excerpt_c():
    g = wall(" ".join([BRIDGE] * 4))
    # the F chord's added G and B (Lydian #11) and the E/D colour, on a clean layer
    colour = []
    for k in range(4):
        b = k * 2
        colour += [(b * 4 + 4, 4, 67, 66), (b * 4 + 4, 4, 71, 62)]
    col = render_notes(colour, BPM, seed=11, swell_ms=300)
    col = room(chorus(rms_normalize(col), mix=0.5), mix=0.6, rt60=1.8)
    bs = bass(BASS_C, dirty=0.5)
    dr = kit(DRUMS_C)
    n = int((8 * BAR + TAIL) * SR)
    bed = bed_mix([(dr, -1), (bs, -2), (g, -1), (col, -9)], n)
    return {"c-bridge-bed": bed, "c-bridge+vocal": with_vocal(bed, vocal(93))}


def vocal_alone():
    return {f"vocal-{k}": vocal(b) for k, b in (("a-verse", 9), ("b-prechorus-chorus", 29), ("c-bridge", 93))}


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    OUT.mkdir(parents=True, exist_ok=True)
    if what == "grid":
        print("grid fit:")
        grid_fit()
    jobs = {"a": excerpt_a, "b": excerpt_b, "c": excerpt_c, "v": vocal_alone}
    for k, fn in jobs.items():
        if what in (k, "all"):
            for name, x in fn().items():
                path = write_wav(OUT / f"{name}.wav", x)
                report(path)
                if "+vocal" in name or name.endswith("bed"):
                    m = measure(x)
                    print(f"    lufs {m['lufs']:.1f}  crest {m['crest_db']:.1f} dB")
