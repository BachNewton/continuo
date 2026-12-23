"""Three pieces, each built around one deliberate risk that gives it a shape: it changes
and arrives somewhere. Kyle on projects 24-25: "all generic, average. They never do
anything interesting, they never take risks, they never take shape."

    .venv\\Scripts\\python projects\\26-risks\\pieces.py [collapse door kill]

All on the top-66 guitar (continuo.muse_rig) with its sub, and the recorded kit.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "projects" / "10-songs"))

from continuo import SR  # noqa: E402
from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.muse_rig import _patch, _warp, add_sub, process_di, render_riff  # noqa: E402
from songs import finish, level  # noqa: E402

OUT = ROOT / "renders" / "26-risks"
NAMES = "C C# D D# E F F# G G# A A# B".split()
HAT8 = "x . x . x . x . x . x . x . x ."
HAT16 = "x x x x x x x x x x x x x x x x"
SN24 = ". . . . X . . . . . . . X . . ."
HALF = ". . . . . . . . X . . . . . . ."
REST = ". " * 15 + "."
ONE = "X" + " ." * 15
QUARTERS = "X . . . X . . . X . . . X . . ."


def n(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def j(*bars):
    return " ".join(bars)


def kit(bpm, bars, **voices):
    pattern = {}
    for v, seq in voices.items():
        assert len(seq) == bars, (v, len(seq), bars)
        pattern[v] = j(*seq)
    return render_pattern(pattern, bpm, seed=11)


# --- 1. Collapse ----------------------------------------------------------------------------
def collapse():
    """The risk is rhythm. A 3-beat riff (B D E F, the F a tritone over B) over 4/4 drums,
    so its accents rotate against the bar and only realign every three bars. Then it
    collapses: cut to 10, 8, 6, 4 sixteenths, four times each, faster and faster against
    the steady beat. One hit, the room ringing in the silence, a tremolo snare-roll bar,
    and the riff returns in augmentation (every note twice as long), half-time and huge."""
    bpm = 120
    r12 = [">B1:5", "-", "mB1", "mB1", ">D2:5", "-", "mB1", ">E2:5", "-", "mB1", ">F2:5", "-"]
    seq = r12 * 8 + r12[:10] * 4 + r12[:8] * 4 + r12[:6] * 4 + r12[:4] * 4        # 13 bars
    hit = [">B1:8"] + ["."] * 15                                                    # bar 14
    roll = ["tB1:8"] + ["-"] * 15                                                   # bar 15
    aug = [x for t in r12 for x in (t, "-")]                                        # 24 steps
    big = aug * 2                                                                   # bars 16-18
    end = [">B1:8"] + ["-"] * 15                                                    # bar 19
    gtr = " ".join(seq + hit + roll + big + end)
    assert len(gtr.split()) == 19 * 16
    bars = 19
    drums = kit(bpm, bars,
                kick=["X . . . . . . . X . . . . . . ."] * 13 + [ONE, REST] + ["X . . . . . . . . . X . . . . ."] * 3 + [ONE],
                snare=[SN24] * 13 + [REST, "g g g g x x x x x x x x X X X X"] + [HALF] * 3 + [REST],
                hat=[HAT8] * 6 + [HAT16] * 7 + [REST] * 6,
                china=[REST] * 15 + [QUARTERS] * 3 + [REST],
                crash=[ONE] + [REST] * 5 + [ONE] + [REST] * 6 + [ONE, REST, ONE, REST, REST, ONE])
    g = render_riff(gtr, bpm)
    return "1-collapse", [level(g), level(drums) * 0.85], bars, 240 / bpm


# --- 2. Wrong door ---------------------------------------------------------------------------
def motif(r, kind="5"):
    """One bar: root, b3 and 4 power chords stabbed over palm-muted chugs on the root."""
    a, b3, p4 = n(r), n(r + 3), n(r + 5)
    return [f">{a}:{kind}", "-", f"m{a}", f"m{a}", f">{b3}:{kind}", "-", f"m{a}", f">{p4}:{kind}",
            "-", "-", f"m{a}", f"m{a}", f">{b3}:{kind}", "-", f">{a}:{kind}", "-"]


def door():
    """The risk is harmony. Three bars of a heavy E minor riff; the fourth opens the wrong
    door: the same riff a tritone away, on Bb, low and alien, the drums dropping to
    half-time toms. Then it claws back chromatically, half a bar per step (B C C# D D#),
    the snare speeding up under it, and lands on E with octave power chords and the full
    band."""
    bpm = 104
    E, Bb = 40, 34
    seq = motif(E) * 3 + motif(Bb) * 2                                              # bars 1-5
    for r in (35, 36, 37, 38):                                                      # bars 6-7
        seq += motif(r)[:8]
    seq += motif(39)[:8] + ["tD#2:8"] + ["-"] * 7                                   # bar 8
    seq += motif(E, "8") * 3 + [">E2:8"] + ["-"] * 15                               # bars 9-12
    gtr = " ".join(seq)
    assert len(gtr.split()) == 12 * 16
    bars = 12
    k_main = "X . . . X . . X . . . . X . X ."
    drums = kit(bpm, bars,
                kick=[k_main] * 3 + [ONE] * 2 + [QUARTERS] * 3 + [k_main] * 3 + [ONE],
                snare=[SN24] * 3 + [REST] * 2 + ["x . x . x . x . x . x . x . x .", HAT16.replace("x", "x"),
                                                 "X X X X X X X X X X X X X X X X"] + [SN24] * 3 + [REST],
                hat=[HAT8] * 3 + [REST] * 5 + [REST] * 3 + [REST],
                open=[REST] * 8 + [". . x . . . x . . . x . . . x ."] * 3 + [REST],
                tom5=[REST] * 3 + ["X . x . X . x . X . x . X . x ."] * 2 + [REST] * 7,
                crash=[ONE] + [REST] * 7 + [ONE] * 3 + [ONE])
    g = render_riff(gtr, bpm)
    return "2-wrong-door", [level(g), level(drums) * 0.85], bars, 240 / bpm


# --- 3. Kill switch --------------------------------------------------------------------------
def kill():
    """The risk is sound. One held A power chord; the riff is made by cutting the guitar
    on and off (a kill switch, as on Bellamy's Mansons) and by jumping it up an octave
    (a Whammy), never by picking new notes. The stutter speeds up from 8ths to 16ths with
    octave jumps to 32nds; then it opens, held, and dives an octave down; the chord comes
    back, picked, on the last bar."""
    import librosa
    bpm = 128
    bars = 9
    bar_s = 240 / bpm
    total = int((bars * bar_s + 2.0) * SR)
    sus = _patch("Sus_Down")
    di = np.zeros((total, 2), np.float32)
    for b in (0, 2, 4, 6, 8):                     # re-picked every two bars, and at the end
        for k, m in enumerate((33, 40, 45)):     # A1 E2 A2
            x = sus.note(m, 108, (2 if b < 8 else 1.5) * bar_s)
            i = int((b * bar_s + 0.006 * k) * SR)
            di[i:i + len(x)] += x[: total - i]

    # Gate per 32nd: 1 open, 0 cut, 8 open and an octave up. 16th patterns are doubled.
    def s16(p):
        return "".join(c * 2 for c in p.replace(" ", ""))
    gate = [s16("1100110011001100"), s16("1100110011001100"),
            s16("1101101011011010"), s16("1101101011011088"),
            s16("1080108010801080"), s16("1080108010801088"),
            "10" * 8 + "80" * 8,
            "1" * 32,                          # held: the dive happens here
            "1" * 32]
    states = np.array([c for bar in gate for c in bar])
    per = 60 / bpm / 8
    t_idx = np.minimum((np.arange(total) / SR / per).astype(int), len(states) - 1)
    on = np.isin(states[t_idx], ["1", "8"]).astype(np.float32)
    up = (states[t_idx] == "8").astype(np.float32)
    a = np.exp(-1 / (0.001 * SR))
    from scipy.signal import lfilter
    on, up = lfilter([1 - a], [1, -a], on), lfilter([1 - a], [1, -a], up)
    hi = np.stack([librosa.effects.pitch_shift(di[:, c], sr=SR, n_steps=12) for c in (0, 1)], axis=1)
    g = (di * (1 - up)[:, None] + hi * up[:, None]) * on[:, None]

    # bar 8: the held chord dives an octave
    s0, s1 = int(7 * bar_s * SR), int(8 * bar_s * SR)
    curve = -12 * np.clip(np.arange(s1 - s0) / (s1 - s0) / 0.9, 0, 1) ** 2   # a smooth whammy dive
    g[s0:s1] = _warp(g[s0:s0 + int(2 * bar_s * SR)], curve)[: s1 - s0] * np.linspace(1, 0.3, s1 - s0)[:, None]

    x = process_di(g, room_db=-15.0)   # at full level the room filled the cuts (5 dB deep)
    line = " ".join([">5" + " -" * 15] * 7 + [". " * 15 + ".", ">5" + " -" * 15])
    x = add_sub(x, line, bpm)
    drums = kit(bpm, bars,
                kick=[QUARTERS] * 7 + [ONE, ONE],
                snare=[SN24] * 6 + ["x x x x x x x x X X X X X X X X", REST, REST],
                hat=[REST] * 2 + [HAT8] * 2 + [HAT16] * 2 + [REST] * 3,
                open=[REST] * 4 + [". . x . . . x . . . x . . . x ."] * 2 + [REST] * 3,
                crash=[ONE] + [REST] * 3 + [ONE] + [REST] * 2 + [ONE, ONE])
    return "3-kill-switch", [level(x), level(drums) * 0.85], bars, bar_s


PIECES = {"collapse": collapse, "door": door, "kill": kill}

if __name__ == "__main__":
    import time
    for key in [a for a in sys.argv[1:] if a in PIECES] or list(PIECES):
        t0 = time.time()
        name, stems, bars, bar_s = PIECES[key]()
        report(write_wav(OUT / f"{name}.wav", finish(stems, bars, bar_s, 3.0)))
        print(f"  {time.time() - t0:.0f}s")
