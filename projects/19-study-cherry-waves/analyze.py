"""Deftones, "Cherry Waves" (2006): measurements from Kyle's isolated vocal (no full mix).

    .venv\\Scripts\\python projects\\19-study-cherry-waves\\analyze.py [contour|notes|delivery|space|harmony|tempo|all]

contour   CREPE pitch, one PNG per section with note names, octave suspects flagged
notes     note segmentation: range, register per section, intervals, scoops, falls,
          held notes, vibrato, pitch-class weight and a key estimate
delivery  per phrase: level, periodicity, noise in the top, roughness: breathy / full /
          strained-or-screamed
space     stereo width per section, reverb decay at phrase ends, echo (delay) search
harmony   a second simultaneous pitch (doubling at the unison vs harmony a third/fifth
          away), by harmonic-sum salience after removing the lead's own harmonics
tempo     syllable-onset periodicity: the song's pulse as the vocal implies it

Pitch: CREPE (continuo.pitch), cached by vocal_track.py. The file is an isolated vocal,
so every audible frame is his voice: frames are gated on loudness only.
"""
import sys
from pathlib import Path

import librosa
import matplotlib
import numpy as np
from scipy.ndimage import binary_closing, binary_opening, median_filter, uniform_filter1d

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vocal_track import OUT, SR, SRC, cached, load_mono  # noqa: E402

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
HOP = 0.01

# Sections: Songsterr's form at 124 bpm (bar n starts at (n-1) * 1.935 s), each opened
# 0.8 s early so a pickup into the section counts with it. Names are Songsterr's.
def _bar(n):
    return (n - 1) * 240 / 124


SECTIONS = [
    ("verse I", 15.0, _bar(25) - 0.8),
    ("pre-chorus I", _bar(25) - 0.8, _bar(33) - 0.8),
    ("chorus I", _bar(33) - 0.8, _bar(45)),
    ("break (whisper)", _bar(45), _bar(53) - 0.8),
    ("verse II", _bar(53) - 0.8, _bar(69) - 0.8),
    ("pre-chorus II", _bar(69) - 0.8, _bar(77) - 0.8),
    ("chorus II", _bar(77) - 0.8, _bar(93) - 0.8),
    ("bridge", _bar(93) - 0.8, _bar(109) - 3.5),     # chorus III's pickup starts at 3:25.7
    ("chorus III", _bar(109) - 3.5, _bar(131) - 0.8),
    ("outro", _bar(131) - 0.8, 282.0),
]


def name(m):
    m = int(round(m))
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def sung_frames():
    t, f0, per, level = cached()
    ldb = 20 * np.log10(level + 1e-9)
    gate = ldb > np.percentile(ldb[ldb > -120], 95) - 32
    midi = librosa.hz_to_midi(np.maximum(f0, 1.0))
    midi = median_filter(midi, 5)
    return t, midi, per, ldb, gate


def corrected(t, midi, gate):
    """Fold clear octave errors back: frames 11-13 semitones from the local median of
    the phrase move by an octave (the harmonics in the spectrogram decide which one is
    right; at 55.5 s CREPE read G#5 where the harmonic spacing says G#4)."""
    sus = octave_suspects(midi, gate)
    m = np.where(gate, midi, np.nan)
    w = 300
    pad = np.pad(m, w // 2, constant_values=np.nan)
    win = np.lib.stride_tricks.sliding_window_view(pad, w + 1)[: len(m)]
    with np.errstate(all="ignore"):
        local = np.nanmedian(win, axis=1)
    d = midi - local
    # spectral check: an f0 read an octave too high leaves real harmonics at 1.5 x f0
    # (the true odd harmonics); one read an octave too low has almost nothing at f0
    x = load_mono()
    S = np.abs(librosa.stft(x, n_fft=4096, hop_length=int(SR * HOP)))
    fr = librosa.fft_frequencies(sr=SR, n_fft=4096)

    def mag(i, hz):
        k = int(np.argmin(np.abs(fr - hz)))
        return S[max(k - 2, 0):k + 3, min(i, S.shape[1] - 1)].max() + 1e-9

    ok = np.zeros(len(midi), dtype=bool)
    for i in np.where(sus & (np.abs(np.abs(d) - 12) < 1.5))[0]:
        f0 = librosa.midi_to_hz(midi[i])
        if d[i] > 0:   # read high: are there partials at 0.5 and 1.5 x f0?
            ok[i] = max(mag(i, 0.5 * f0), mag(i, 1.5 * f0)) > 0.1 * mag(i, f0)
        else:          # read low: is the claimed fundamental nearly empty?
            ok[i] = mag(i, f0) < 0.1 * mag(i, 2 * f0)
    fix = ok
    out = midi.copy()
    out[fix] -= 12 * np.sign(d[fix])
    return out, sus & ~fix


def octave_suspects(midi, gate):
    """Frames more than 9 semitones from the median of the surrounding 3 s of singing."""
    m = np.where(gate, midi, np.nan)
    w = 300
    pad = np.pad(m, w // 2, constant_values=np.nan)
    win = np.lib.stride_tricks.sliding_window_view(pad, w + 1)[: len(m)]
    with np.errstate(all="ignore"):
        local = np.nanmedian(win, axis=1)
    return gate & (np.abs(m - local) > 9)


# --- notes ----------------------------------------------------------------------------
def segment_notes(t, midi, gate, min_s=0.09):
    """Stable stretches: |slope| under 6 st/s (over 50 ms) and within 0.6 st of the running
    note. Returns [(t0, t1, pitch, idx0, idx1)]."""
    slope = np.gradient(uniform_filter1d(midi, 5)) / HOP
    stable = gate & (np.abs(slope) < 6)
    notes, i, n = [], 0, len(midi)
    while i < n:
        if not stable[i]:
            i += 1
            continue
        j, ref = i, midi[i]
        while j + 1 < n and stable[j + 1] and abs(midi[j + 1] - ref) < 0.6:
            j += 1
            ref = np.median(midi[i:j + 1])
        if (j - i + 1) * HOP >= min_s:
            notes.append((t[i], t[j] + HOP, float(np.median(midi[i:j + 1])), i, j + 1))
        i = j + 1
    return notes


def onset_shape(midi, gate, note, look=0.35):
    """How the note starts: from the first sung frame of its run (if the note begins
    within `look` s of it), the pitch distance from where the voice entered."""
    t0, _, p, i0, _ = note
    k = i0
    while k > 0 and gate[k - 1] and (i0 - k) * HOP < look:
        k -= 1
    if k == 0 or gate[k - 1] or k == i0:
        return None   # not an attack from silence, or no glide before the stable part
    start = np.median(midi[k:k + 3])
    return float(start - p), (i0 - k) * HOP


def ending_shape(midi, gate, note, look=0.6):
    """How the note ends: if singing continues past it into silence within `look` s
    without another stable note, the pitch change to the last sung frame."""
    _, _, p, _, i1 = note
    k = i1
    while k < len(gate) and gate[k] and (k - i1) * HOP < look:
        k += 1
    if k >= len(gate) or gate[k] or k - i1 < 5:
        return None
    end = np.median(midi[k - 4:k])
    return float(end - p), (k - i1) * HOP


def vibrato(midi, note):
    """Rate (Hz) and extent (cents, half peak-to-peak) of the strongest 3.5-8 Hz wobble."""
    _, _, _, i0, i1 = note
    c = (midi[i0:i1] - np.median(midi[i0:i1])) * 100
    c = c - np.polyval(np.polyfit(np.arange(len(c)), c, 2), np.arange(len(c)))
    spec = np.abs(np.fft.rfft(c * np.hanning(len(c)), 1024))
    f = np.fft.rfftfreq(1024, HOP)
    band = (f > 3.5) & (f < 8)
    rate = f[band][np.argmax(spec[band])]
    from scipy.signal import butter, sosfiltfilt
    sos = butter(2, [max(rate - 1.5, 2), rate + 1.5], btype="band", fs=1 / HOP, output="sos")
    if len(c) < 30:
        return rate, 0.0
    v = sosfiltfilt(sos, c)
    return float(rate), float(np.sqrt(2) * np.std(v[5:-5]))


def notes_report():
    t, midi, per, ldb, gate = sung_frames()
    raw_sus = octave_suspects(midi, gate)
    midi, sus = corrected(t, midi, gate)
    notes = segment_notes(t, midi, gate)
    print(f"sung (loudness gate) on {gate.mean():.0%} of frames; octave suspects: {raw_sus.sum()} frames"
          f" ({raw_sus.sum() * HOP:.1f} s), folded by an octave: {(raw_sus & ~sus).sum()} frames; left flagged:")
    if sus.any():
        idx = np.where(sus)[0]
        runs = np.split(idx, np.where(np.diff(idx) > 5)[0] + 1)
        for r in runs:
            if len(r) >= 5:
                print(f"   suspect {t[r[0]]:.2f}-{t[r[-1]]:.2f}s at {name(np.median(midi[r]))}")
    pitches = np.array([n[2] for n in notes])
    durs = np.array([n[1] - n[0] for n in notes])
    print(f"\n{len(notes)} stable notes; range {name(pitches.min())}-{name(pitches.max())}, "
          f"duration-weighted p5-p95 {name(np.percentile(np.repeat(pitches, (durs * 100).astype(int)), 5))}-"
          f"{name(np.percentile(np.repeat(pitches, (durs * 100).astype(int)), 95))}")

    print("\nper section: range, median, most-held pitches (s)")
    for sname, a, b in SECTIONS:
        sel = [n for n in notes if a <= n[0] < b]
        if not sel:
            continue
        p = np.array([n[2] for n in sel])
        d = np.array([n[1] - n[0] for n in sel])
        w = {}
        for pp, dd in zip(p, d):
            w[name(pp)] = w.get(name(pp), 0) + dd
        top = sorted(w.items(), key=lambda kv: -kv[1])[:6]
        print(f"  {sname:20s} {name(p.min()):>4}-{name(p.max()):<4} median {name(np.median(np.repeat(p, (d * 100).astype(int)))):4s} "
              + " ".join(f"{k}:{v:.1f}" for k, v in top))

    # intervals between consecutive notes within a phrase (gap < 0.4 s)
    iv = []
    for n1, n2 in zip(notes, notes[1:]):
        if n2[0] - n1[1] < 0.4:
            iv.append(int(round(n2[2] - n1[2])))
    iv = np.array(iv)
    print("\nintervals between consecutive notes (semitones: count):")
    vals, cnt = np.unique(iv, return_counts=True)
    print("  " + "  ".join(f"{v:+d}:{c}" for v, c in zip(vals, cnt) if abs(v) <= 12))
    print(f"  repeats {np.mean(iv == 0):.0%}, steps (1-2) {np.mean((abs(iv) >= 1) & (abs(iv) <= 2)):.0%}, "
          f"thirds (3-4) {np.mean((abs(iv) >= 3) & (abs(iv) <= 4)):.0%}, 4ths/5ths {np.mean((abs(iv) >= 5) & (abs(iv) <= 7)):.0%}, "
          f"larger {np.mean(abs(iv) > 7):.0%}")

    # onsets and endings
    scoops, falls = [], []
    for nt in notes:
        o = onset_shape(midi, gate, nt)
        if o:
            scoops.append((nt[0], nt[2], *o))
        e = ending_shape(midi, gate, nt)
        if e:
            falls.append((nt[1], nt[2], *e))
    sc = np.array([s[2] for s in scoops])
    print(f"\nnote entries from silence: {len(sc)}; from below by >=1 st (scoop) {np.mean(sc <= -1):.0%}, "
          f"within 1 st {np.mean(abs(sc) < 1):.0%}, from above {np.mean(sc >= 1):.0%}; "
          f"median scoop {np.median(sc[sc <= -1]):.1f} st over {np.median([s[3] for s in scoops if s[2] <= -1]) * 1000:.0f} ms")
    fa = np.array([f[2] for f in falls])
    print(f"note endings into silence: {len(fa)}; falling >=1 st {np.mean(fa <= -1):.0%} (median {np.median(fa[fa <= -1]):.1f} st "
          f"over {np.median([f[3] for f in falls if f[2] <= -1]) * 1000:.0f} ms), held level {np.mean(abs(fa) < 1):.0%}, "
          f"rising {np.mean(fa >= 1):.0%}")
    big = sorted([f for f in falls if f[2] <= -3], key=lambda f: f[2])[:8]
    print("  biggest falls: " + ", ".join(f"{f[0]:.1f}s {name(f[1])} {f[2]:+.0f}st" for f in big))

    # every note, not just entries from silence: where the voice comes from in the
    # 150 ms before the stable part, and where it goes in the 200 ms after it
    up, down, flat_in, fall, rise, flat_out, glide_ms = 0, 0, 0, 0, 0, 0, []
    for k, nt in enumerate(notes):
        i0, i1 = nt[3], nt[4]
        pre = slice(max(i0 - 15, 0), max(i0 - 3, 0))
        if pre.stop - pre.start >= 6 and gate[pre].all():
            d = np.median(midi[pre][:4]) - nt[2]
            if d <= -0.8:
                up += 1
                glide_ms.append((i0 - pre.start) * 10)
            elif d >= 0.8:
                down += 1
            else:
                flat_in += 1
        nxt = notes[k + 1][3] if k + 1 < len(notes) else len(midi)
        post = slice(i1 + 3, min(i1 + 20, nxt))
        if post.stop - post.start >= 8 and gate[post].all():
            d = np.median(midi[post][-4:]) - nt[2]
            if d <= -0.8:
                fall += 1
            elif d >= 0.8:
                rise += 1
            else:
                flat_out += 1
    tot_in, tot_out = up + down + flat_in, fall + rise + flat_out
    print(f"\nall note approaches with a glide visible before them ({tot_in}): from below {up / tot_in:.0%}, "
          f"from above {down / tot_in:.0%}, level {flat_in / tot_in:.0%}")
    print(f"all note departures not straight into the next note ({tot_out}): falling {fall / tot_out:.0%}, "
          f"rising {rise / tot_out:.0%}, level {flat_out / tot_out:.0%}")
    gl = []
    for k in range(1, len(notes)):
        a, b = notes[k - 1], notes[k]
        if b[0] - a[1] < 0.5 and gate[a[4]:b[3]].all() and abs(b[2] - a[2]) >= 2:
            gl.append((b[0] - a[1]) * 1000)
    print(f"time between consecutive stable notes >=2 st apart (the glide): median {np.median(gl):.0f} ms, "
          f"p25-p75 {np.percentile(gl, 25):.0f}-{np.percentile(gl, 75):.0f} ms (n={len(gl)})")

    # held notes and vibrato
    held = [n for n in notes if n[1] - n[0] >= 0.6]
    print(f"\nheld notes (>=0.6 s): {len(held)}")
    vib = []
    for nt in held:
        r, ext = vibrato(midi, nt)
        drift = (midi[nt[4] - 5:nt[4]].mean() - midi[nt[3]:nt[3] + 5].mean()) * 100
        vib.append((nt[0], nt[1] - nt[0], nt[2], r, ext, drift))
    ex = np.array([v[4] for v in vib])
    print(f"  vibrato extent (cents, half p-p): median {np.median(ex):.0f}, p90 {np.percentile(ex, 90):.0f}; "
          f"rate median {np.median([v[3] for v in vib]):.1f} Hz; with extent >=25 c: {np.mean(ex >= 25):.0%}")
    print("  longest held: " + "; ".join(
        f"{v[0]:.1f}s {name(v[2])} {v[1]:.1f}s vib {v[4]:.0f}c@{v[3]:.1f}Hz drift {v[5]:+.0f}c"
        for v in sorted(vib, key=lambda v: -v[1])[:12]))
    tun = np.array([(n[2] - round(n[2])) * 100 for n in held])
    print(f"  held-note tuning vs A440 equal temperament: median {np.median(tun):+.0f} c, IQR "
          f"{np.percentile(tun, 25):+.0f}..{np.percentile(tun, 75):+.0f} c")

    # pitch classes and key
    pc = np.zeros(12)
    for n in notes:
        pc[int(round(n[2])) % 12] += n[1] - n[0]
    pc /= pc.max()
    print("\npitch-class weight (by held time): " + " ".join(f"{NAMES[i]}:{pc[i]:.2f}" for i in np.argsort(-pc)))
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    sc = sorted(((np.corrcoef(pc, np.roll(p, k))[0, 1], f"{NAMES[k]} {'major' if p is maj else 'minor'}")
                 for p in (maj, mnr) for k in range(12)), reverse=True)
    print("key estimates (Krumhansl, melody only): " + ", ".join(f"{n} {c:.2f}" for c, n in sc[:5]))
    for sname, a, b in SECTIONS:
        w = np.zeros(12)
        for n in notes:
            if a <= n[0] < b:
                w[int(round(n[2])) % 12] += n[1] - n[0]
        if w.sum():
            print(f"  {sname:20s} " + " ".join(f"{NAMES[i]}:{w[i] / w.max():.2f}" for i in np.argsort(-w)[:6]))
    chord_slots(notes)
    return notes


# chords per bar from the tabs (Songsterr bar grid, 124 bpm, bar 1 at 0.0 s); used only to
# ask which melody notes sit over which chord. Chorus: D two bars, B two bars.
BAR = 240 / 124


def chord_slots(notes):
    print("\nmelody pitch classes by inferred chord (held time, s):")
    slots = {}
    def add(key, n):
        d = slots.setdefault(key, np.zeros(12))
        d[int(round(n[2])) % 12] += n[1] - n[0]
    for n in notes:
        bar = int(n[0] // BAR) + 1          # 1-based bar the note starts in
        for c0, c1 in ((33, 44), (77, 92), (109, 130)):
            if c0 <= bar <= c1:
                add("chorus: over D" if ((bar - c0) // 2) % 2 == 0 else "chorus: over B", n)
        for v0, v1 in ((9, 24), (53, 68)):
            if v0 <= bar <= v1:
                add("verse (A pedal)", n)
        for p0, p1 in ((25, 32), (69, 76)):
            if p0 <= bar <= p1:
                add("pre-chorus (A)", n)
        if 131 <= bar <= 162:
            add("outro", n)
    for k, w in slots.items():
        order = np.argsort(-w)
        print(f"  {k:18s} " + " ".join(f"{NAMES[i]}:{w[i]:.1f}" for i in order if w[i] > 0.05))


# --- contour plots --------------------------------------------------------------------
def contour():
    t, midi, per, ldb, gate = sung_frames()
    sus = octave_suspects(midi, gate)
    notes = segment_notes(t, midi, gate)
    for sname, a, b in SECTIONS:
        m = (t >= a) & (t < b)
        fig, ax = plt.subplots(figsize=(max(10, (b - a) * 0.55), 6))
        y = np.where(gate & m, midi, np.nan)
        ax.plot(t[m], y[m], color="crimson", lw=1.3)
        ys = np.where(sus & m, midi, np.nan)
        ax.plot(t[m], ys[m], color="blue", lw=2.5, label="octave suspect")
        for n in notes:
            if a <= n[0] < b:
                ax.hlines(n[2], n[0], n[1], color="k", lw=3, alpha=0.35)
        lo, hi = 45, 76
        ax.set_yticks(range(lo, hi + 1))
        ax.set_yticklabels([name(k) for k in range(lo, hi + 1)], fontsize=7)
        ax.set_ylim(lo, hi)
        ax.set_xticks(np.arange(np.ceil(a), b, 1.0))
        ax.tick_params(axis="x", labelsize=7)
        ax.grid(alpha=0.3)
        ax2 = ax.twinx()
        ax2.plot(t[m], ldb[m], color="gray", lw=0.5, alpha=0.6)
        ax2.set_ylim(-90, 10)
        ax.set_title(f"Cherry Waves vocal, {sname} {a:.1f}-{b:.1f}s: CREPE pitch (red), notes (bars), level (gray)")
        fig.tight_layout()
        fig.savefig(OUT / f"contour-{a:05.1f}-{sname.split(' (')[0].replace(' ', '-')}.png", dpi=75)
        plt.close(fig)
    print("contour PNGs written to", OUT)


# --- delivery -------------------------------------------------------------------------
def frame_features():
    x = load_mono()
    n_fft, hop = 1024, int(SR * HOP)
    S = np.abs(librosa.stft(x, n_fft=n_fft, hop_length=hop)) ** 2
    f = librosa.fft_frequencies(sr=SR, n_fft=n_fft)
    tot = S.sum(axis=0) + 1e-12
    hf = S[f > 4000].sum(axis=0) / tot
    top = S[(f > 2000) & (f < 8000)]
    flat = np.exp(np.mean(np.log(top + 1e-12), axis=0)) / (np.mean(top, axis=0) + 1e-12)
    cent = (f[:, None] * S).sum(axis=0) / tot
    return hf, flat, cent


def phrases(gate, t, min_gap=0.25, min_len=0.3):
    m = binary_opening(binary_closing(gate, np.ones(int(min_gap / HOP))), np.ones(5))
    d = np.diff(np.r_[0, m.astype(int), 0])
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    return [(a, b) for a, b in zip(s, e) if (b - a) * HOP >= min_len]


def delivery():
    t, midi, per, ldb, gate = sung_frames()
    hf, flat, cent = frame_features()
    n = min(len(t), len(hf))
    t, per, ldb, gate, hf, flat, cent, midi = (v[:n] for v in (t, per, ldb, gate, hf, flat, cent, midi))
    ref = np.percentile(ldb[gate], 95)
    # Per-frame class. Breathy: periodicity weak and the top noisy at modest level.
    # Strained/screamed: loud, top noisy and rough (low periodicity) while pitched high.
    # Thresholds are relative to the whole take; they are a sorting aid, not a truth.
    loud = ldb > ref - 6
    noisy = flat > np.percentile(flat[gate], 75)
    weak = per < 0.5
    cls = np.full(n, "", dtype=object)
    cls[gate] = "full"
    cls[gate & weak & ~loud] = "breathy"
    cls[gate & noisy & ~loud] = "breathy"
    cls[gate & loud & noisy & weak] = "strained"
    print(f"frame classes over the sung take: full {np.mean(cls[gate] == 'full'):.0%}, "
          f"breathy {np.mean(cls[gate] == 'breathy'):.0%}, strained {np.mean(cls[gate] == 'strained'):.0%}")
    print("\nper section: level re loudest, periodicity, top-noise flatness, >4 kHz share, centroid, classes")
    for sname, a, b in SECTIONS:
        m = gate & (t >= a) & (t < b)
        if not m.any():
            continue
        c = cls[m]
        print(f"  {sname:20s} lvl {np.median(ldb[m]) - ref:+5.1f} dB  per {np.median(per[m]):.2f}  flat {np.median(flat[m]):.3f}  "
              f"hf {10 * np.log10(np.median(hf[m]) + 1e-9):+5.1f} dB  cent {np.median(cent[m]):5.0f} Hz  "
              f"full {np.mean(c == 'full'):.0%} breathy {np.mean(c == 'breathy'):.0%} strained {np.mean(c == 'strained'):.0%}")
    print("\nstrained / screamed candidates (>=0.25 s runs):")
    st = (cls == "strained")
    st = binary_closing(st, np.ones(8))
    d = np.diff(np.r_[0, st.astype(int), 0])
    for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
        if (b - a) * HOP >= 0.25:
            print(f"  {t[a]:6.2f}-{t[b - 1]:6.2f}s  {name(np.median(midi[a:b]))}  per {np.median(per[a:b]):.2f} flat {np.median(flat[a:b]):.3f}")
    print("\nbreathiest phrases (median periodicity, flatness):")
    ph = phrases(gate, t)
    rows = []
    for a, b in ph:
        rows.append((np.median(per[a:b]), np.median(flat[a:b]), t[a], t[b - 1], np.median(ldb[a:b]) - ref))
    for r in sorted(rows)[:10]:
        print(f"  {r[2]:6.2f}-{r[3]:6.2f}s per {r[0]:.2f} flat {r[1]:.3f} lvl {r[4]:+.1f} dB")
    fig, ax = plt.subplots(3, 1, figsize=(22, 8), sharex=True)
    def sm(v):   # moving average over sung frames only (NaN elsewhere)
        w = uniform_filter1d(gate.astype(float), 50)
        a = uniform_filter1d(np.where(gate, v, 0.0), 50) / np.maximum(w, 1e-9)
        return np.where(w > 0.2, a, np.nan)
    ax[0].plot(t, np.where(gate, ldb - ref, np.nan), lw=0.4)
    ax[0].set_ylabel("level dB")
    ax[1].plot(t, sm(per), lw=0.6)
    ax[1].set_ylabel("periodicity")
    ax[2].plot(t, sm(flat), lw=0.6)
    ax[2].set_ylabel("top flatness")
    for a_ in ax:
        for sname, a, b in SECTIONS:
            a_.axvline(a, color="k", lw=0.5)
        a_.grid(alpha=0.3)
    for sname, a, b in SECTIONS:
        ax[0].text(a, 5, sname, fontsize=7)
    ax[2].set_xticks(np.arange(0, 290, 5))
    fig.tight_layout()
    fig.savefig(OUT / "delivery.png", dpi=70)
    plt.close(fig)


# --- space: width, reverb, echo -------------------------------------------------------
def space():
    x, sr = librosa.load(SRC, sr=SR, mono=False)
    mid, side = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2
    print("stereo: side re mid per section (dB), L-R correlation")
    for sname, a, b in SECTIONS:
        i0, i1 = int(a * sr), int(b * sr)
        r = 20 * np.log10(np.std(side[i0:i1]) / np.std(mid[i0:i1]) + 1e-12)
        c = np.corrcoef(x[0, i0:i1], x[1, i0:i1])[0, 1]
        # side by band: reverb is usually wider than the dry voice and sits in the side
        print(f"  {sname:20s} side {r:+5.1f} dB  corr {c:.3f}")
    # reverb: decay slope in the tails where singing stops for >= 1 s
    hop = int(sr * HOP)
    lvl = 20 * np.log10(librosa.feature.rms(y=mid, frame_length=1024, hop_length=hop)[0] + 1e-9)
    t, midi, per, ldb, gate = sung_frames()
    print("\nreverb tails after the last sung frame (level slope over the first 400 ms, extrapolated RT60):")
    ends = [184.0, 194.6, 245.8, 252.6, 266.0, 272.8, 279.4, 28.9, 44.3, 85.2]
    for e in sorted(ends):
        i = int(e / HOP)
        seg = lvl[i:i + 300]
        if len(seg) < 100:
            continue
        pk = int(np.argmax(seg[:30]))
        y = seg[pk:pk + 120]
        y = y[y > -110]
        if len(y) < 20:
            continue
        sl = np.polyfit(np.arange(len(y)) * HOP, y, 1)[0]
        print(f"  {e:6.1f}s  slope {sl:6.1f} dB/s  -> RT60 ~ {60 / max(-sl, 1e-3):.1f} s   level 0.3 s later {seg[pk + 30] - seg[pk]:+.0f} dB")
    # echo: autocorrelation of the onset envelope
    oenv = librosa.onset.onset_strength(y=mid, sr=sr, hop_length=hop)
    oenv = oenv - uniform_filter1d(oenv, 100)
    ac = np.correlate(oenv, oenv, "full")[len(oenv) - 1:]
    ac /= ac[0]
    lags = np.arange(len(ac)) * HOP
    sel = (lags > 0.15) & (lags < 1.5)
    top = np.argsort(-ac[sel])[:6]
    print("\nonset-envelope autocorrelation peaks (s: r): " + ", ".join(
        f"{lags[sel][k]:.2f}:{ac[sel][k]:.2f}" for k in sorted(top)))
    # spectrogram close-ups of tails, for the eye
    fig, axs = plt.subplots(2, 3, figsize=(18, 7))
    for a_, e in zip(axs.flat, (28.0, 43.5, 183.0, 193.5, 245.0, 278.5)):
        i0 = int(e * sr)
        seg = mid[i0:i0 + int(3.5 * sr)]
        S = librosa.amplitude_to_db(np.abs(librosa.stft(seg, n_fft=2048, hop_length=256)), ref=np.max)
        a_.imshow(S[:300], origin="lower", aspect="auto", vmin=-80, cmap="magma",
                  extent=[e, e + len(seg) / sr, 0, 300 * sr / 2048])
        a_.set_title(f"tail from {e:.1f}s", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "tails.png", dpi=70)
    plt.close(fig)


# --- harmony / doubling ---------------------------------------------------------------
def harmony():
    """Second-voice search. Constant-Q magnitude, 3 bins per semitone; for each frame,
    harmonic-sum salience over candidate pitches; candidates near the lead (CREPE) or
    its octaves, or near a harmonic/subharmonic of it, are excluded. A second voice must
    hold its pitch for >= 0.3 s with salience >= 35% of the lead's."""
    x = load_mono()
    hop = int(SR * HOP)
    fmin = librosa.note_to_hz("C2")
    C = np.abs(librosa.cqt(x, sr=SR, hop_length=hop, fmin=fmin, n_bins=6 * 36, bins_per_octave=36))
    t, midi, per, ldb, gate = sung_frames()
    n = min(C.shape[1], len(t))
    C, midi, gate, t = C[:, :n], midi[:n], gate[:n], t[:n]
    cand = np.arange(librosa.note_to_midi("D3"), librosa.note_to_midi("C6"))
    lead_sal, sec_p, sec_sal = np.zeros(n), np.full(n, np.nan), np.zeros(n)
    base = librosa.note_to_midi("C2")
    for k, m0 in enumerate(cand):
        pass
    sal = np.zeros((len(cand), n))
    for k, m0 in enumerate(cand):
        for h, w in zip(range(1, 6), (1.0, 0.8, 0.6, 0.5, 0.4)):
            b = int(round((m0 + 12 * np.log2(h) - base) * 3))
            if b < C.shape[0]:
                sal[k] += w * C[max(b - 1, 0):b + 2].max(axis=0)
    lead_idx = np.clip(np.round(midi - cand[0]).astype(int), 0, len(cand) - 1)
    lead_sal = sal[lead_idx, np.arange(n)]
    rel = (cand[:, None] - midi[None, :])
    bad = np.zeros_like(sal, dtype=bool)
    for r in (0, 12, -12, 19, 24, -19, -24, 28, 31, 7, -5):   # octaves, harmonic and subharmonic positions
        bad |= np.abs(rel - r) < 0.7
    s2 = np.where(bad, 0, sal)
    k2 = np.argmax(s2, axis=0)
    sec_sal = s2[k2, np.arange(n)] / (lead_sal + 1e-9)
    sec_p = cand[k2].astype(float)
    ok = gate & (sec_sal >= 0.35)
    # require 0.3 s of the same second pitch
    runs, i = [], 0
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and ok[j + 1] and sec_p[j + 1] == sec_p[i]:
            j += 1
        if (j - i + 1) * HOP >= 0.3:
            runs.append((t[i], t[j], sec_p[i], np.median(midi[i:j + 1]), np.median(sec_sal[i:j + 1])))
        i = j + 1
    print(f"second-voice candidates held >= 0.3 s: {len(runs)}")
    ivs = {}
    for r in runs:
        iv = int(round(r[2] - r[3]))
        ivs[iv] = ivs.get(iv, 0) + (r[1] - r[0])
    print("  interval to the lead (semitones: total s): " + ", ".join(f"{k:+d}:{v:.1f}" for k, v in sorted(ivs.items())))
    for sname, a, b in SECTIONS:
        sel = [r for r in runs if a <= r[0] < b]
        if sel:
            tot = sum(r[1] - r[0] for r in sel)
            print(f"  {sname:20s} {tot:5.1f} s: " + ", ".join(
                f"{r[0]:.1f}s {name(r[2])} vs lead {name(r[3])} ({r[4]:.2f})" for r in sorted(sel, key=lambda r: -(r[1] - r[0]))[:4]))
    # unison doubling: double-tracking smears each harmonic (two slightly detuned
    # voices beat). Measure the spread of the 3rd-5th harmonic peaks around CREPE's f0.
    print("\nunison-double cue: bandwidth of harmonic peaks (cents, -6 dB width at h3-h5) per section")
    S = np.abs(librosa.stft(x, n_fft=8192, hop_length=hop))
    f = librosa.fft_frequencies(sr=SR, n_fft=8192)
    for sname, a, b in SECTIONS:
        idx = np.where(gate & (t >= a) & (t < b) & (per > 0.6))[0][::10]
        ws = []
        for i in idx:
            if i >= S.shape[1]:
                continue
            f0 = librosa.midi_to_hz(midi[i])
            for h in (3, 4, 5):
                fc = f0 * h
                band = (f > fc * 0.94) & (f < fc * 1.06)
                if band.sum() < 5:
                    continue
                spec = S[band, i]
                pk = spec.max()
                above = f[band][spec > pk / 2]
                ws.append(1200 * np.log2(above.max() / above.min()) if len(above) > 1 else 0)
        if ws:
            print(f"  {sname:20s} median {np.median(ws):5.0f} c (n={len(ws)})")


    # second unison cue: two voices on one pitch beat against each other, so the level
    # of each harmonic wobbles on a held note; one steady voice keeps it nearly flat
    print("\nunison-double cue: wobble of harmonic levels 2-4 on held notes (dB std, detrended)")
    held = [nt for nt in segment_notes(t, midi, gate) if nt[1] - nt[0] >= 0.6]
    S2 = np.abs(librosa.stft(x, n_fft=2048, hop_length=hop))
    f2 = librosa.fft_frequencies(sr=SR, n_fft=2048)
    for sname, a, b in SECTIONS:
        vals = []
        for nt in held:
            i0, i1 = nt[3] + 10, nt[4] - 10
            if not (a <= nt[0] < b) or i1 - i0 < 30:
                continue
            f0 = librosa.midi_to_hz(nt[2])
            env = []
            for h in (2, 3, 4):
                k = int(np.argmin(abs(f2 - h * f0)))
                e = 20 * np.log10(S2[k - 1:k + 2, i0:i1].max(axis=0) + 1e-9)
                e = e - np.polyval(np.polyfit(np.arange(len(e)), e, 1), np.arange(len(e)))
                env.append(np.std(e))
            vals.append(np.median(env))
        if vals:
            print(f"  {sname:20s} {np.median(vals):4.1f} dB (n={len(vals)})")


# --- tempo from the vocal -------------------------------------------------------------
def tempo():
    x = load_mono()
    hop = 256
    oenv = librosa.onset.onset_strength(y=x, sr=SR, hop_length=hop)
    for sname, a, b in SECTIONS:
        i0, i1 = int(a * SR / hop), int(b * SR / hop)
        seg = oenv[i0:i1]
        tg = librosa.feature.tempogram(onset_envelope=seg, sr=SR, hop_length=hop, win_length=min(len(seg), 1024))
        bpms = librosa.tempo_frequencies(tg.shape[0], sr=SR, hop_length=hop)
        prof = tg.mean(axis=1)
        sel = (bpms > 50) & (bpms < 200)
        top = np.argsort(-prof[sel])[:4]
        print(f"  {sname:20s} " + ", ".join(f"{bpms[sel][k]:.1f}" for k in top))
    # sweep: coherence of the onsets with a beat period, 118-130 bpm (sharp peak = steady)
    t = np.arange(len(oenv)) * hop / SR
    m = (t > 15) & (t < 280)
    o, tt = oenv[m] - oenv[m].mean(), t[m]
    print("beat-period sweep (coherence, phase of beat 1):")
    for bpm in np.arange(118, 130.1, 0.5):
        per = 60 / bpm
        z = np.sum(o * np.exp(2j * np.pi * tt / per))
        print(f"  {bpm:6.1f}  {abs(z) / np.abs(o).sum():.4f}  {(np.angle(z) % (2 * np.pi)) / (2 * np.pi) * per * 1000:4.0f} ms")
    t_all, _ = librosa.beat.beat_track(onset_envelope=oenv, sr=SR, hop_length=hop, start_bpm=124)
    print(f"whole take, beat tracker seeded at 124: {float(np.atleast_1d(t_all)[0]):.1f} bpm")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, fn in (("contour", contour), ("notes", notes_report), ("delivery", delivery),
                  ("space", space), ("harmony", harmony), ("tempo", tempo)):
        if what in (k, "all"):
            print(f"\n===== {k} =====")
            fn()
