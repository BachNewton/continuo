"""Three short original songs from the approved ingredients: the recorded kit, the Kerr
bass rig (step 4, resonant), djent guitar and the clean echo-and-space arpeggio.

Each song is one simple idea, varied by arrangement only (who plays, drops, stops,
builds), never by adding notes.

    .venv\\Scripts\\python projects\\10-songs\\songs.py          all three
    .venv\\Scripts\\python projects\\10-songs\\songs.py 2        just song 2

Parts are written per section, one 16-token bar per string, and joined end to end, so
every part of a song shares one timeline. Bass tokens use continuo.riff.parse_riff_ex
(D A d g in drop D; songs 2 and 3 retune it to drop C), guitar tokens parse_riff
(drop C), drum tokens the kit's X x g . per sixteenth.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "projects" / "08-kerr-rig"))

from continuo import SR  # noqa: E402
from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.fx import amp, clip_stage, eq, guitar_cab, rms_normalize  # noqa: E402
from continuo.guitar import POWER_CHORD, djent_chain, render_notes, render_take  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.space import delay, room, stereo  # noqa: E402
from simple import RESONANT, resonate  # noqa: E402

OUT = ROOT / "renders" / "10-songs"
REST = " ".join(["."] * 16)
DROP_C_BASS = (24, 31, 36, 41)   # C1 G1 C2 F2: the bass in the guitar's drop-C frame


# --- arrangement helpers ---------------------------------------------------------------

def part(sections, name):
    """Join one part across sections: each section is {part: [bar, ...], 'bars': n};
    a part missing from a section rests for that section's bars."""
    out = []
    for s in sections:
        out += s.get(name, [REST] * s["bars"])
        assert len(s.get(name, [REST] * s["bars"])) == s["bars"], (name, s)
    for bar in out:
        assert len(bar.split()) == 16, (name, bar)
    return " ".join(out)


def drums(sections, bpm, voices=("kick", "snare", "hat", "open", "ride", "crash", "china",
                                  "tom1", "tom3", "tom5")):
    pattern = {v: part(sections, v) for v in voices if any(v in s for s in sections)}
    return render_pattern(pattern, bpm, seed=7)


def bar_starts(sections):
    out, b = [], 0
    for s in sections:
        out.append(b)
        b += s["bars"]
    return out, b


def envelope(points, n, bar_s):
    """Piecewise-linear automation from (bar, value) points, per sample."""
    bars, vals = zip(*points)
    return np.interp(np.arange(n) / SR, np.array(bars) * bar_s, vals)


def fit(x, n):
    x = stereo(x)
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def level(x, rms=0.1):
    return x * rms / max(np.sqrt(np.mean(x**2)), 1e-12)


def sweep(x, env, lo_hz=350):
    """Filter opening: blend a low-passed copy into the dry signal; env 0 = closed, 1 = open."""
    closed = np.stack([eq(x[:, c], ("lowpass", lo_hz, 0.7), ("lowpass", lo_hz, 0.7)) for c in range(2)], axis=1)
    return closed * (1 - env[:, None]) + x * env[:, None]


def glue(x, threshold_db=-16.0, ratio=3.0, attack_ms=8.0, release_ms=180.0):
    """Stereo-linked bus compressor: the whole band breathes together."""
    det = np.max(np.abs(x), axis=1)
    a, r = (np.exp(-1 / (t / 1000 * SR)) for t in (attack_ms, release_ms))
    fast = signal.lfilter([1 - a], [1, -a], det)
    slow = signal.lfilter([1 - r], [1, -r], det)
    lvl = 20 * np.log10(np.maximum(np.maximum(fast, slow), 1e-9))
    gain = 10 ** (-np.maximum(lvl - threshold_db, 0) * (1 - 1 / ratio) / 20)
    return x * gain[:, None]


def limit(x, ceiling_over_rms_db=14.0, release_ms=60.0, block=64):
    """Peak limiter for the drum transients, so a song reaches the common loudness
    instead of being held down by its loudest hit. The gain drops at once (per 64-sample
    block, from a running max that looks ~1 ms ahead) and recovers exponentially. The
    ceiling sits 14 dB above the song's RMS, so sustained parts are left alone."""
    from scipy.ndimage import maximum_filter1d

    ceiling = np.sqrt(np.mean(x**2)) * 10 ** (ceiling_over_rms_db / 20)
    peak = maximum_filter1d(np.max(np.abs(x), axis=1), size=int(0.002 * SR))
    want = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9))
    recover = np.exp(-block / (release_ms / 1000 * SR))
    gain = np.empty_like(want)
    g = 1.0
    for i in range(0, len(want), block):
        g = min(1 - (1 - g) * recover, want[i:i + block].min())
        gain[i:i + block] = g
    return x * gain[:, None]


def finish(stems, total_bars, bar_s, tail_s):
    """Sum stems on one timeline, trim to the song plus its ring-out, fade the very end."""
    n = int((total_bars * bar_s + tail_s) * SR)
    mix = sum(fit(x, n) for x in stems)
    mix = limit(glue(level(mix)))
    fade = int(1.5 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
    return mix


def section_levels(x, sections, bar_s):
    starts, _ = bar_starts(sections)
    out = []
    for s, b in zip(sections, starts):
        seg = x[int(b * bar_s * SR):int((b + s["bars"]) * bar_s * SR)]
        out.append(f"{s['name']} {20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-12):.1f}")
    return "  ".join(out)


# --- song 1: Low D Engine (Kerr rig + drums) ------------------------------------------
# The idea: the open low D, struck on a 3+3+2 / 3+3+2 grid in unison with the kick, and
# answered every other bar by one high note bent up a whole tone.

S1_BPM = 104
DRIVE = ">0 - - >0 - - >0 - >0 - - >0 - - >0 -"
ANSWER = ">0 - - >0 - - >0 - >bg12 - - - - - - -"       # G bent to A
ANSWER_UP = ">0 - - >0 - - >0 - >bg15 - - - - - - -"    # C bent up to D: home, an octave up
K_DRIVE = "X . . X . . X . X . . X . . X ."
K_ANSWER = "X . . X . . X . . . . . . . . ."              # no kick under the high note
SN = ". . . . X . . . . . . . X . . ."
HAT8 = "x . x . x . x . x . x . x . x ."
RIDE = "X . x . X . x . X . x . X . x ."
ONE = "X . . . . . . . . . . . . . . ."


def song1():
    bpm = S1_BPM
    sections = [
        dict(name="intro", bars=4, bass=[DRIVE] * 4),
        dict(name="build", bars=4, bass=[DRIVE, DRIVE, DRIVE, ANSWER],
             kick=[K_DRIVE, K_DRIVE, K_DRIVE, K_ANSWER],
             hat=[REST, REST, HAT8, HAT8],
             snare=[REST, REST, SN, ". . . . X . . . g g x x X X X X"]),
        dict(name="main", bars=8, bass=[DRIVE, ANSWER] * 4,
             kick=[K_DRIVE, K_ANSWER] * 4, snare=[SN] * 8, hat=[HAT8] * 8,
             crash=[ONE] + [REST] * 3 + [ONE] + [REST] * 3),
        dict(name="stop", bars=2,
             bass=[">0 - - - - - - - - - - - - - - -", ". . . . . . . . >0 . >0 . >0 . >0 ."],
             kick=[ONE, ". . . . . . . . X . X . X . X ."],
             snare=[REST, ". . . . . . . . X . X . X . X ."],
             crash=[ONE, REST]),
        dict(name="main2", bars=8, bass=[DRIVE, ANSWER, DRIVE, ANSWER_UP] * 2,
             kick=[K_DRIVE, K_ANSWER] * 4, snare=[SN] * 8, ride=[RIDE] * 8,
             open=[". . . . . . . . . . . . . . x ."] * 8,
             crash=[ONE, REST, ONE, REST] * 2),
        dict(name="end", bars=2, bass=[ANSWER_UP, ">0 - - - - - - - - - - - - - - -"],
             kick=[K_ANSWER, ONE], snare=[". . . . X . . . . . . . X X X X", ONE],
             ride=[RIDE, REST], crash=[ONE, ONE]),
    ]
    bar_s = 240 / bpm
    starts, total = bar_starts(sections)
    bass = resonate(kerr_rig(part(sections, "bass"), bpm, **RESONANT))
    n = len(bass)
    # intro: the riff alone, behind a closed filter that opens over four bars
    bass = sweep(bass, envelope([(0, 0.0), (3.5, 1.0)], n, bar_s), lo_hz=300)
    bass = level(bass) * envelope([(0, 0.6), (4, 1.0)], n, bar_s)[:, None]
    kit = level(drums(sections, bpm)) * 0.85
    return "1-low-d-engine", finish([bass, kit], total, bar_s, 4.0), sections, bar_s


# --- song 2: Threes (djent guitar + bass + drums) --------------------------------------
# The idea: a three-sixteenth chug (0 0 .) run straight across three bars of 4/4, so it
# lands somewhere new each beat and realigns only at bar 4, where two open chords ring
# (Eb5, then Db5: the flat second, Phrygian dark). Bass and kick double every chug.

S2_BPM = 130
_cell = " ".join(["0 0 ."] * 16).split()
_kcell = " ".join(["X x ."] * 16).split()
_ccell = " ".join(["X . ."] * 16).split()
CELLS = [" ".join(_cell[i * 16:(i + 1) * 16]) for i in range(3)]
K_CELLS = [" ".join(_kcell[i * 16:(i + 1) * 16]) for i in range(3)]
CH_CELLS = [" ".join(_ccell[i * 16:(i + 1) * 16]) for i in range(3)]
CHORDS = ">3 - - - - - - - >1 - - - - - - ."
K_CHORDS = "X . . . . . . . X . . . . . . ."
PHRASE = CELLS + [CHORDS]
K_PHRASE = K_CELLS + [K_CHORDS]
HALF = ". . . . . . . . X . . . . . . ."   # snare on 3: half time
TWO_FOUR = ". . . . X . . . . . . . X . . ."


def song2():
    bpm = S2_BPM
    stop = ">3 - - - - - - - . . . . . . . ."
    last = ">0 - - - - - - - - - - - - - - -"
    sections = [
        dict(name="intro", bars=4, gtr=PHRASE),
        dict(name="build", bars=4, gtr=PHRASE, bass=PHRASE, kick=K_PHRASE,
             snare=[REST, REST, REST, "g g g g x x x x x x X X X X X X"]),
        dict(name="main", bars=8, gtr=PHRASE * 2, bass=PHRASE * 2, kick=K_PHRASE * 2,
             snare=[HALF, HALF, HALF, K_CHORDS] * 2, china=CH_CELLS + [REST] + CH_CELLS + [REST],
             crash=[ONE, REST, REST, K_CHORDS] * 2),
        dict(name="break", bars=4, gtr=[REST, REST, CELLS[2], stop],
             bass=CELLS + [stop], kick=K_CELLS + [ONE],
             snare=[REST, REST, HALF, ONE], crash=[REST, REST, REST, ONE]),
        dict(name="main2", bars=12, gtr=PHRASE * 3, bass=PHRASE * 3, kick=K_PHRASE * 3,
             snare=[TWO_FOUR, TWO_FOUR, TWO_FOUR, K_CHORDS] * 3,
             china=["X . . . X . . . X . . . X . . ."] * 12,
             crash=[ONE, REST, REST, K_CHORDS] * 3),
        dict(name="end", bars=4, gtr=CELLS + [last], bass=CELLS + [last], kick=K_CELLS + [ONE],
             snare=[HALF, HALF, HALF, ONE], china=CH_CELLS + [REST], crash=[ONE, REST, REST, ONE]),
    ]
    bar_s = 240 / bpm
    _, total = bar_starts(sections)
    riff = part(sections, "gtr")
    takes = [djent_chain(render_take(riff, bpm, chord=POWER_CHORD, seed=s)) for s in (1, 2)]
    m = min(len(t) for t in takes)
    left, right = (rms_normalize(t[:m]) for t in takes)
    # intro: one take, centred and filtered; the second take spreads it wide at the build
    w = envelope([(0, 0.0), (3.9, 0.0), (4.0, 1.0)], m, bar_s)
    gtr = np.stack([left, w * right + (1 - w) * left], axis=1)
    gtr = sweep(gtr, envelope([(0, 0.0), (3.8, 1.0)], m, bar_s), lo_hz=500)
    gtr = level(gtr) * envelope([(0, 0.55), (4, 1.0)], m, bar_s)[:, None]
    bass = resonate(kerr_rig(part(sections, "bass"), bpm, **dict(RESONANT, tuning=DROP_C_BASS)))
    bass = level(bass) * 0.6     # first render: bass masked the guitars (centroid 350 Hz)
    kit = level(drums(sections, bpm)) * 0.9
    return "2-threes", finish([gtr, bass, kit], total, bar_s, 4.0), sections, bar_s


# --- song 3: Undertow (clean arpeggio, answered by a heavy section) --------------------
# The idea: one 3+3+2 eighth-note arpeggio shape over Cm(add9) - Abmaj7 - Eb(add9) - Bb6.
# The heavy section plays the same four roots underneath it, as open power chords that
# ring and then chug on the low C, while the arpeggio keeps going on top.

S3_BPM = 150
VOICINGS = [(48, 55, 62, 63),   # Cm(add9): C G D Eb, the D-Eb rub is the dream
            (44, 55, 60, 63),   # Abmaj7:  Ab G C Eb
            (51, 58, 65, 67),   # Eb(add9): Eb Bb F G
            (46, 53, 62, 67)]   # Bb6:     Bb F D G
SHAPE = (0, 1, 2, 3, 1, 2, 3, 2)   # 3+3+2 across the bar
ROOT_FRETS = (0, 8, 3, 10)          # the same roots on the drop-C guitar and bass


def arpeggio(n_bars, last_chord_bar):
    notes = []
    for b in range(n_bars):
        v = VOICINGS[b % 4]
        if b == last_chord_bar:
            notes += [(b * 4 + k * 0.08, 6.0, m, 72 * (0.5 if m < 57 else 1)) for k, m in enumerate(v)]
            break
        for i, idx in enumerate(SHAPE):
            m = v[idx]
            vel = (84 if i in (0, 3, 6) else 70) * (0.5 if m < 57 else 1.0)   # low notes softer
            notes.append((b * 4 + i * 0.5, 1.0, m, vel))
    return notes


def lows_cut(x):
    return eq(x, ("highpass", 110, 0.7), ("lowshelf", 260, 0.7, -8))


def echo_space(x, bpm):
    return room(delay(x, 0.75 * 60 / bpm, feedback=0.45, mix=0.35), mix=0.35, rt60=2.5)


def overdrive_into_amp(x):
    """combos.py 'a': overdrive pushing a high-gain amp, then the cab."""
    od = eq(clip_stage(eq(x, ("highpass", 120, 0.7), ("peak", 750, 0.8, 6)), 12), ("lowpass", 5000, 0.7))
    return guitar_cab(amp(rms_normalize(od), gain_db=36, tight_hz=100))


def song3():
    bpm = S3_BPM
    heavy = [f">{f} - - - - - - - - - 0 0 . 0 0 ." for f in ROOT_FRETS]
    k_heavy = "X . . . . . . . . . X x . X x ."
    ring_c = ">0 - - - - - - - - - - - - - - -"
    ride_q = "g . . . g . . . g . . . g . . ."
    sections = [
        dict(name="intro", bars=8),
        dict(name="build", bars=8,
             ride=[ride_q] * 4 + [REST] * 4, hat=[REST] * 4 + [HAT8] * 3 + [REST],
             kick=[ONE] * 4 + ["X . . . . . . . . . x . . . . ."] * 3 + [ONE],
             snare=[REST] * 4 + [HALF] * 3 + ["g g g g x x x x X X X X . . . ."]),
        dict(name="heavy", bars=16, gtr=heavy * 4, bass=heavy * 4, kick=[k_heavy] * 16,
             snare=[HALF] * 16, hat=[HAT8] * 8 + [REST] * 8,
             china=[REST] * 8 + ["X . . . X . . . X . . . X . . ."] * 8,
             crash=[ONE] + [REST] * 7 + [ONE] + [REST] * 7),
        dict(name="release", bars=8, gtr=[ring_c] + [REST] * 7, bass=[ring_c] + [REST] * 7,
             kick=[ONE] + [REST] * 7, crash=[ONE] + [REST] * 7),
    ]
    bar_s = 240 / bpm
    starts, total = bar_starts(sections)
    h0, r0 = starts[2], starts[3]

    arp = echo_space(lows_cut(render_notes(arpeggio(total, total - 1), bpm, seed=3)), bpm)
    n = len(arp)
    # the arpeggio steps back under the heavy section, then has the room to itself again
    arp = level(arp) * envelope([(0, 1.0), (h0 - 0.1, 1.0), (h0, 0.55), (r0, 0.55), (r0 + 1, 1.0)], n, bar_s)[:, None]

    riff = part(sections, "gtr")
    takes = [overdrive_into_amp(render_take(riff, bpm, chord=POWER_CHORD, seed=s)) for s in (4, 5)]
    m = min(len(t) for t in takes)
    gtr = level(np.stack([rms_normalize(t[:m]) for t in takes], axis=1)) * 1.1
    bass = resonate(kerr_rig(part(sections, "bass"), bpm, **dict(RESONANT, tuning=DROP_C_BASS)))
    bass = level(bass) * 0.85
    kit = level(drums(sections, bpm)) * 0.9
    # (level() sets each part's whole-song RMS, so a part that plays less is louder
    # while it plays: the heavy parts land well above the arpeggio, as intended)
    return "3-undertow", finish([arp * 0.85, gtr, bass, kit * 0.8], total, bar_s, 6.0), sections, bar_s


SONGS = {"1": song1, "2": song2, "3": song3}

if __name__ == "__main__":
    import time
    for key in [a for a in sys.argv[1:] if a in SONGS] or list(SONGS):
        t0 = time.time()
        name, mix, sections, bar_s = SONGS[key]()
        path = write_wav(OUT / f"{name}.wav", mix)
        report(path)
        print(f"  {time.time() - t0:.0f}s to render; section RMS dB: {section_levels(mix, sections, bar_s)}")
