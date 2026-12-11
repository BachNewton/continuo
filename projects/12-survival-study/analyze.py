"""Muse, "Survival" (single version, 4:17): measurements from the mix and Demucs stems.

    .venv\\Scripts\\python projects\\12-survival-study\\analyze.py [tempo|chords|bass|drums|vocal|all]

tempo   beat grid from the drum stem, local tempo over time
chords  one chord per beat (triad templates on bass+other chroma), merged into runs,
        plus a whole-song key estimate
bass    bass-stem pitch class per eighth note, by bar
drums   kick/snare/hat onset placement per 16th, folded into one bar per section
vocal   CREPE on the vocal stem: range, interval histogram, per-section contour
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs" / "Survival - Muse"
OUT = ROOT / "renders" / "12-survival-study"
SR, HOP = 22050, 256
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def load(name, sr=SR):
    x, s = sf.read(STEMS / f"{name}.wav")
    return librosa.resample(x.mean(axis=1), orig_sr=s, target_sr=sr)


def beat_grid():
    drums = load("drums")
    onset = librosa.onset.onset_strength(y=drums, sr=SR, hop_length=HOP)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=SR, hop_length=HOP, start_bpm=82)
    return float(np.atleast_1d(tempo)[0]), librosa.frames_to_time(beats, sr=SR, hop_length=HOP)


def tempo():
    t, bt = beat_grid()
    print(f"global tempo {t:.2f} bpm, {len(bt)} beats, first {bt[0]:.2f}s")
    ibi = np.diff(bt)
    for s in range(0, 260, 20):
        m = (bt[:-1] >= s) & (bt[:-1] < s + 20)
        if m.any():
            print(f"{s:4d}s  {60 / np.median(ibi[m]):6.1f} bpm")


def chords():
    bass, other = load("bass"), load("other")
    _, bt = beat_grid()
    bf = librosa.time_to_frames(bt, sr=SR, hop_length=HOP)
    chroma = librosa.feature.chroma_cqt(y=bass + other, sr=SR, hop_length=HOP)
    bchroma = librosa.feature.chroma_cqt(y=bass, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C1"), n_octaves=3)
    cs = librosa.util.sync(chroma, bf, aggregate=np.median)
    bs = librosa.util.sync(bchroma, bf, aggregate=np.median)
    times = np.concatenate([[0], bt])
    T, labels = [], []
    for r in range(12):
        for q, iv in (("", (0, 4, 7)), ("m", (0, 3, 7))):
            v = np.zeros(12)
            v[[(r + i) % 12 for i in iv]] = 1
            T.append(v / np.linalg.norm(v))
            labels.append(NAMES[r] + q)
    T = np.array(T)
    ch = [labels[int(np.argmax(T @ (c / (np.linalg.norm(c) + 1e-9))))] for c in cs.T]
    bn = [NAMES[int(np.argmax(b))] for b in bs.T]
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    prof = chroma.mean(axis=1)
    sc = sorted(((np.corrcoef(prof, np.roll(p, k))[0, 1], f"{NAMES[k]} {'major' if p is maj else 'minor'}")
                 for p in (maj, mnr) for k in range(12)), reverse=True)
    print("key estimates:", ", ".join(f"{n} {c:.2f}" for c, n in sc[:4]))
    print("chroma profile:", " ".join(f"{n}:{v:.2f}" for n, v in zip(NAMES, prof / prof.max())))
    runs = []
    for i, (c, b) in enumerate(zip(ch, bn)):
        t = times[min(i, len(times) - 1)]
        if runs and runs[-1][1] == c and runs[-1][2] == b:
            runs[-1][3] += 1
        else:
            runs.append([t, c, b, 1])
    print("time    chord  bass  beats")
    for t, c, b, n in runs:
        if n >= 2:
            print(f"{int(t // 60)}:{t % 60:05.2f}  {c:5s}  {b:4s}  {n}")


def bass():
    """Bass pitch class (and octave) per eighth note, one line per bar."""
    x = load("bass")
    _, bt = beat_grid()
    f0, vflag, _ = librosa.pyin(x, fmin=30, fmax=300, sr=SR, hop_length=HOP, frame_length=4096)
    tf = librosa.times_like(f0, sr=SR, hop_length=HOP)
    eighths = np.sort(np.concatenate([bt, (bt[:-1] + bt[1:]) / 2]))
    line = []
    for a, b in zip(eighths[:-1], eighths[1:]):
        m = (tf >= a) & (tf < b) & vflag
        line.append(librosa.hz_to_note(np.median(f0[m]), unicode=False) if m.sum() > 2 else ".")
    for i in range(0, len(line), 32):   # 4 bars of 8 eighths = 32
        print(f"{eighths[i]:6.1f}s  " + " | ".join(" ".join(line[j:j + 8]) for j in range(i, min(i + 32, len(line)), 8)))


def drums_fold(sections):
    """Onsets of kick (low band), snare (mid band) and hats (high band) of the drum stem,
    quantised to a 16th grid and counted per position over each section."""
    from scipy import signal as sg
    x, sr = sf.read(STEMS / "drums.wav")
    x = x.mean(axis=1)
    bands = {"kick": ("lowpass", 120), "snare": ("bandpass", (180, 1200)), "hat": ("highpass", 7000)}
    _, bt = beat_grid()
    sixteenths = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(bt[:-1], bt[1:])])
    step = np.median(np.diff(sixteenths))
    for label, (s0, s1, beat0) in sections.items():
        print(f"\n{label} ({s0}-{s1}s), counts per 16th position over the section's bars (beat 1 phase = beat index {beat0} mod 4)")
        for name, (kind, f) in bands.items():
            sos = sg.butter(4, f, btype=kind if kind != "bandpass" else "band", fs=sr, output="sos")
            y = sg.sosfilt(sos, x)
            env = librosa.onset.onset_strength(y=librosa.resample(y, orig_sr=sr, target_sr=SR), sr=SR, hop_length=HOP)
            on = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=HOP, units="time", delta=0.2)
            on = on[(on >= s0) & (on < s1)]
            counts = np.zeros(16)
            bars = 0
            for o in on:
                k = int(np.argmin(np.abs(sixteenths - o)))
                if abs(sixteenths[k] - o) < step / 2:
                    counts[((k - beat0 * 4) % 16)] += 1
            nb = sum(1 for b in range(len(bt)) if s0 <= bt[b] < s1 and (b - beat0) % 4 == 0)
            print(f"  {name:6s} " + " ".join(f"{int(c):2d}" for c in counts) + f"   (bars {nb})")


def vocal():
    from continuo.pitch import sung_mask, track
    x, sr = sf.read(STEMS / "vocals.wav")
    t, f0, per, lev = track(x, sr, fmin=80, fmax=1100)
    m = sung_mask(per, lev, per_min=0.4, below_db=25)
    midi = librosa.hz_to_midi(f0)
    v = midi[m]
    print(f"sung frames {m.sum()}, range p5..p95: {librosa.midi_to_note(np.percentile(v, 5))}..{librosa.midi_to_note(np.percentile(v, 95))}, "
          f"min {librosa.midi_to_note(v.min())} max {librosa.midi_to_note(v.max())}")
    # note segmentation: runs of stable rounded pitch >= 80 ms
    notes = []
    r = np.round(midi)
    i = 0
    while i < len(r):
        if not m[i]:
            i += 1
            continue
        j = i
        while j < len(r) and m[j] and r[j] == r[i]:
            j += 1
        if j - i >= 8:
            notes.append((t[i], t[j - 1] - t[i] + 0.01, int(r[i])))
        i = max(j, i + 1)
    np.save(OUT / "vocal_notes.npy", np.array(notes))
    iv = [b[2] - a[2] for a, b in zip(notes[:-1], notes[1:]) if b[0] - (a[0] + a[1]) < 0.4]
    h = {k: iv.count(k) for k in sorted(set(iv))}
    print("intervals between adjacent notes (semitones: count):", h)
    for s0 in range(0, 260, 8):
        seg = [n for n in notes if s0 <= n[0] < s0 + 8]
        if seg:
            print(f"{s0:4d}s " + " ".join(f"{librosa.midi_to_note(n[2], unicode=False)}{'-' if n[1] > 0.5 else ''}" for n in seg))
    pc = np.zeros(12)
    for n in notes:
        pc[n[2] % 12] += n[1]
    print("vocal pitch-class time share:", " ".join(f"{NAMES[k]}:{pc[k] / pc.sum():.2f}" for k in np.argsort(-pc)[:8]))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("tempo", tempo), ("chords", chords), ("bass", bass), ("vocal", vocal)):
        if what in (name, "all"):
            print(f"===== {name}")
            fn()
