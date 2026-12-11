"""Chino's characteristic moves on "Sextape", measured from the CREPE track that
analyze.py vocal saved (renders/18-study-sextape/vocal_f0.npz).

    .venv\\Scripts\\python projects\\18-study-sextape\\vocal_moves.py

entries     where phrases start against the 16th grid (a phrase = sung after >= 250 ms
            of silence): on the beat, on the "+", or on the e/a between
scoops      how each phrase's first 150 ms approaches its target: cents below/above the
            pitch it settles on, and how long the slide takes
dissonance  held notes (>= 0.4 s) whose pitch class isn't in the bar's chord: which
            chord tone they are (7th, 9th, 11th, ...) and how long they hang
contour     one PNG per section: the pitch curve (cents resolution) over the bar grid
            and the chord tones, for reading the bends by eye
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from analyze import NAMES, OUT, beat_grid  # noqa: E402

# chord per bar (bar numbers as in bars.py), from bars.py + the tabs: (root pc, tones)
C, AM, F, DM = (0, (0, 4, 7)), (9, (9, 0, 4)), (5, (5, 9, 0)), (2, (2, 5, 9))   # triads; colours are reported as degrees
FORM = ([C] * 8 + [C, AM] * 4 + [F] * 4 + [C, AM] * 4 + [F, DM] * 4 + [C, AM] * 4 + [F, DM] * 4
        + [C] * 4 + [C, AM] * 4 + [F] * 8 + [C, AM] * 4 + [F, DM] * 4 + [C] * 4)
SECTIONS = {"verse 1": (9, 16), "verse 2": (21, 28), "pre-chorus": (29, 36), "chorus a": (37, 44),
            "chorus b": (45, 52), "verse 3": (57, 64), "pre-chorus 2": (65, 72),
            "chorus 2a": (73, 80), "chorus 2b": (81, 88)}
DEGREE = {0: "R", 1: "b9", 2: "9", 3: "m3", 4: "3", 5: "11", 6: "#11", 7: "5", 8: "b13", 9: "13/6",
          10: "b7", 11: "maj7"}


def bar_of(t, bt):
    k = int(np.searchsorted(bt, t, side="right")) - 1
    return k // 4 + 1, k % 4, (t - bt[max(k, 0)]) / (bt[min(k + 1, len(bt) - 1)] - bt[max(k, 0)] + 1e-9)


def main():
    d = np.load(OUT / "vocal_f0.npz")
    t, f0, m = d["t"], d["f0"], d["mask"]
    midi = 69 + 12 * np.log2(np.maximum(f0, 1) / 440)
    _, bt = beat_grid()
    # phrases
    starts, ends = [], []
    i = 0
    while i < len(t):
        if m[i]:
            j = i
            gap = 0
            while j < len(t) and gap < 25:
                gap = gap + 1 if not m[j] else 0
                j += 1
            starts.append(i)
            ends.append(j - gap)
            i = j
        else:
            i += 1
    print(f"===== entries: {len(starts)} phrases")
    pos = np.zeros(16)
    late = []
    for s in starts:
        bar, beat, frac = bar_of(t[s], bt)
        q = int(round(frac * 4)) % 4
        pos[beat * 4 + q] += 1
        late.append((frac * 4 - round(frac * 4)) * 60 / 90 / 4 * 1000)
    lab = "1 e + a 2 e + a 3 e + a 4 e + a".split()
    print("phrase starts per 16th:", " ".join(f"{lab[k]}:{int(v)}" for k, v in enumerate(pos)))
    on_beat = pos[0::4].sum()
    on_and = pos[2::4].sum()
    print(f"on the beat {on_beat / pos.sum():.0%}, on the + {on_and / pos.sum():.0%}, on e/a {1 - (on_beat + on_and) / pos.sum():.0%}; "
          f"offset from the nearest 16th: median {np.median(late):+.0f} ms, spread {np.std(late):.0f} ms")

    print("\n===== scoops (first 150 ms of each phrase vs the pitch it settles on)")
    sc = []
    for s, e in zip(starts, ends):
        if e - s < 30:
            continue
        target = np.median(midi[s + 15:min(e, s + 45)])
        head = midi[s:s + 4]
        cents = (np.median(head) - target) * 100
        k = s
        while k < s + 30 and abs(midi[k] - target) > 0.3:
            k += 1
        sc.append((cents, (k - s) * 10))
    sc = np.array(sc)
    below = sc[sc[:, 0] < -40]
    above = sc[sc[:, 0] > 40]
    print(f"{len(sc)} phrases: scoop up from below (>40 c) {len(below)} ({len(below) / len(sc):.0%}), "
          f"median {np.median(below[:, 0]) if len(below) else 0:.0f} c over {np.median(below[:, 1]) if len(below) else 0:.0f} ms; "
          f"fall from above {len(above)}; straight {len(sc) - len(below) - len(above)}")

    print("\n===== held non-chord notes (>= 0.4 s)")
    r = np.round(midi)
    held = {}
    i = 0
    while i < len(r):
        if not m[i]:
            i += 1
            continue
        j = i
        while j < len(r) and m[j] and r[j] == r[i]:
            j += 1
        dur = (j - i) * 0.01
        if dur >= 0.4:
            bar, _, _ = bar_of(t[i], bt)
            if 1 <= bar <= len(FORM):
                root, tones = FORM[bar - 1]
                pc = int(r[i]) % 12
                deg = DEGREE[(pc - root) % 12]
                key = "chord tone" if pc in tones else deg
                held.setdefault(key, []).append(dur)
        i = max(j, i + 1)
    tot = sum(sum(v) for v in held.values())
    for k, v in sorted(held.items(), key=lambda kv: -sum(kv[1])):
        print(f"  {k:10s} {len(v):3d} notes, {sum(v):5.1f} s ({sum(v) / tot:.0%}), longest {max(v):.1f} s")

    print("\n===== per section")
    for name, (b0, b1) in SECTIONS.items():
        a, b = bt[(b0 - 1) * 4], bt[min(b1 * 4, len(bt) - 1)]
        mm = m & (t >= a) & (t < b)
        if mm.sum() < 20:
            continue
        v = midi[mm]
        names = [f"{NAMES[int(round(x)) % 12]}{int(round(x)) // 12 - 1}" for x in np.percentile(v, (5, 50, 95))]
        print(f"  {name:13s} p5 {names[0]:4s} median {names[1]:4s} p95 {names[2]:4s}  sung {mm.sum() * 0.01 / (b - a):.0%} of the time")
        fig, ax = plt.subplots(figsize=(16, 4.5))
        ax.plot(t[mm], midi[mm], ".", ms=1.5, color="k")
        for k in range((b0 - 1) * 4, min(b1 * 4, len(bt))):
            ax.axvline(bt[k], color="0.6" if k % 4 else "r", lw=0.5 if k % 4 else 1.0)
        for bar in range(b0, b1 + 1):
            root, tones = FORM[bar - 1]
            x0, x1 = bt[(bar - 1) * 4], bt[min(bar * 4, len(bt) - 1)]
            for p in range(52, 80):
                if p % 12 in tones:
                    ax.hlines(p, x0, x1, color="tab:blue", alpha=0.25, lw=3)
            ax.text(x0, 79.3, NAMES[root] + ("m" if 3 in [(x - root) % 12 for x in tones] else ""), fontsize=8)
        ax.set_ylim(52, 80)
        ax.set_yticks(range(52, 80))
        ax.set_yticklabels([f"{NAMES[p % 12]}{p // 12 - 1}" for p in range(52, 80)], fontsize=6)
        ax.set_title(f"{name}: vocal pitch (black) over chord tones (blue), bar lines red")
        fig.tight_layout()
        fig.savefig(OUT / f"vocal-{name.replace(' ', '-')}.png", dpi=70)
        plt.close(fig)


if __name__ == "__main__":
    main()
