"""Deftones, "Be Quiet and Drive (Far Away)" (Kyle's copy: a 3:31 edit; the album
version is 5:08): measurements from the mix, the Demucs stems and the "drums and vocals
only" file.

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\analyze.py [tempo|levels|align|chords|bass|vocal|feel|key|all]

tempo   beat grid from the drum stem (cached), local tempo over time, bar lines
levels  per-bar level of each 6-stem part: where layers enter and leave
align   the drums+vocals-only file against the mix (it starts 13.6 s later and runs
        on into the album outro that this edit cuts)
chords  one chord per bar half (templates on the 6-stem guitar + bass chroma)
bass    bass-stem note per eighth, by bar (pYIN, 30-300 Hz)
vocal   CREPE on the clean vocal (drums+vocals file, htdemucs_ft): range, intervals,
        contour per section, held notes against the bass
feel    from the vocal notes: placement against the beat, scoops, held intervals over the bass
key     whole-song key estimate (Krumhansl profiles on the guitar + bass chroma)
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
SONG = "Deftones - Be Quiet And Drive"
MIX = ROOT / "references" / f"{SONG}.mp3"
STEMS4 = ROOT / "references" / "stems" / "htdemucs" / SONG
STEMS6 = ROOT / "references" / "stems" / "htdemucs_6s" / SONG
DV = ROOT / "references" / "Deftones Be Quiet and Drive Far Away Drums Vocals Only.mp3"
DV_STEMS = ROOT / "references" / "stems" / "htdemucs_ft" / "Deftones Be Quiet and Drive Far Away Drums Vocals Only"
OUT = ROOT / "renders" / "17-study-be-quiet-and-drive"
SR, HOP = 22050, 256
NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]


def dv_time(t_mix):
    """Mix time -> time in the drums+vocals file (measured: offset -13.59 s at 20 s,
    -13.75 s at 185 s, a 0.1% speed difference between the two transfers)."""
    return t_mix - 13.59 - 0.00095 * (t_mix - 20)


def mix_time(t_dv):
    return (t_dv + 13.59 - 0.019) / (1 - 0.00095)


def load(path, sr=SR):
    x, s = sf.read(path)
    x = x.mean(axis=1) if x.ndim == 2 else x
    return librosa.resample(x, orig_sr=s, target_sr=sr)


def stem(name, model=6, sr=SR):
    return load((STEMS6 if model == 6 else STEMS4) / f"{name}.wav", sr)


def beat_grid():
    """Beat times (s) from the 4-stem drum stem. The tempo drifts (no click track), so
    the tracker follows it; the guitar-only intro (0-12 s) is extrapolated backwards."""
    cache = OUT / "beats.npy"
    if cache.exists():
        return np.load(cache)
    drums = stem("drums", 4)
    onset = librosa.onset.onset_strength(y=drums, sr=SR, hop_length=HOP)
    _, beats = librosa.beat.beat_track(onset_envelope=onset, sr=SR, hop_length=HOP, start_bpm=93, tightness=200)
    bt = librosa.frames_to_time(beats, sr=SR, hop_length=HOP)
    bt = bt[bt > 11.5]
    step = np.median(np.diff(bt[:16]))
    bt = np.concatenate([np.arange(bt[0] - step, 0, -step)[::-1], bt])
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(cache, bt)
    return bt


# Downbeats: the beat index whose phase puts the snare on 2 and 4 and the bass changes
# on 1 (found by `tempo`, checked against the chord changes).
PHASE = 0


def downbeats():
    bt = beat_grid()
    return bt[PHASE::4]


def tempo():
    bt = beat_grid()
    ibi = np.diff(bt)
    print(f"{len(bt)} beats, median {60 / np.median(ibi):.2f} bpm, first real beat >11.5 s")
    odd = np.where(np.abs(ibi / np.median(ibi) - 1) > 0.15)[0]
    print("irregular beat gaps at:", ", ".join(f"{bt[i]:.2f}s ({ibi[i]:.3f})" for i in odd) or "none")
    for s in range(0, 205, 16):
        m = (bt[:-1] >= s) & (bt[:-1] < s + 16)
        if m.any():
            print(f"{s:4d}s  {60 / np.mean(ibi[m]):6.2f} bpm")
    # phase: snare energy (180-1200 Hz band onsets of the drum stem) per beat mod 4
    from scipy import signal as sg
    x, sr = sf.read(STEMS4 / "drums.wav")
    x = x.mean(axis=1)
    for name, band in (("kick <100", (None, 100)), ("snare 1.5-5k", (1500, 5000))):
        sos = sg.butter(4, band[1] if band[0] is None else band, btype="low" if band[0] is None else "band", fs=sr, output="sos")
        e = np.abs(sg.sosfiltfilt(sos, x))
        acc = np.zeros(4)
        for k, t in enumerate(bt):
            if 14 < t < 200:
                i = int(t * sr)
                acc[k % 4] += e[i:i + int(0.04 * sr)].max()
        print(f"  {name:12s} per beat index mod 4: " + " ".join(f"{20 * np.log10(a / acc.max()):5.1f}" for a in acc))


def levels():
    names = ("bass", "guitar", "other", "piano", "drums", "vocals")
    st = {k: sf.read(STEMS6 / f"{k}.wav") for k in names}
    db = downbeats()
    print("bar  time  " + "".join(k.rjust(8) for k in names))
    for k, (a, b) in enumerate(zip(db[:-1], db[1:])):
        row = []
        for x, sr in st.values():
            seg = x[int(a * sr):int(b * sr)]
            row.append(20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-9))
        print(f"{k:3d} {int(a // 60)}:{a % 60:05.2f}" + "".join(f"{v:8.1f}" for v in row))


def align():
    fps = 11025 / 128
    def env(p):
        return librosa.onset.onset_strength(y=load(p, 11025), sr=11025, hop_length=128)
    mv = env(STEMS4 / "vocals.wav") + env(STEMS4 / "drums.wav")
    dv = env(DV)
    for t0 in range(20, 200, 15):
        a = int(t0 * fps)
        w = mv[a:a + int(12 * fps)]
        w = (w - w.mean()) / w.std()
        cs = [np.dot(w, (dv[L:L + len(w)] - dv[L:L + len(w)].mean()) / (dv[L:L + len(w)].std() + 1e-9)) / len(w)
              for L in range(0, len(dv) - len(w), 2)]
        L = 2 * int(np.argmax(cs))
        print(f"mix {t0:3d}s -> dv {L / fps:7.2f}s (offset {L / fps - t0:+.2f}, model {dv_time(t0) - t0:+.2f}) r={max(cs):.2f}")


TEMPLATES = {"5": (0, 7), "": (0, 4, 7), "m": (0, 3, 7), "add9": (0, 2, 4, 7), "madd9": (0, 2, 3, 7),
             "sus2": (0, 2, 7), "sus4": (0, 5, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10),
             "6": (0, 4, 7, 9), "7": (0, 4, 7, 10), "maj7#11": (0, 4, 6, 7, 11), "5add9": (0, 2, 7)}
PRIOR = {"5": 0.97, "": 1.0, "m": 1.0, "add9": 0.95, "madd9": 0.95, "sus2": 0.92, "sus4": 0.9,
         "maj7": 0.94, "m7": 0.94, "6": 0.9, "7": 0.9, "maj7#11": 0.86, "5add9": 0.0}


def chord_templates():
    T, lab = [], []
    for r in range(12):
        for q, iv in TEMPLATES.items():
            if PRIOR[q] == 0:
                continue
            v = np.zeros(12)
            v[[(r + i) % 12 for i in iv]] = 1
            T.append(PRIOR[q] * v / np.linalg.norm(v))
            lab.append(NAMES[r] + q)
    return np.array(T), lab


def chords(s0=0, s1=215):
    gtr, bass = stem("guitar"), stem("bass")
    ch = librosa.feature.chroma_cqt(y=gtr, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C2"), n_octaves=6)
    bch = librosa.feature.chroma_cqt(y=bass, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("C1"), n_octaves=3)
    T, lab = chord_templates()
    db = downbeats()
    for k, d in enumerate(db[:-1]):
        if not s0 <= d < s1:
            continue
        cells = []
        for a, b in ((d, (d + db[k + 1]) / 2), ((d + db[k + 1]) / 2, db[k + 1])):
            fa, fb = librosa.time_to_frames([a, b], sr=SR, hop_length=HOP)
            c = np.median(ch[:, fa:fb], axis=1)
            bb = np.mean(bch[:, fa:fb], axis=1)
            name = lab[int(np.argmax(T @ (c / (np.linalg.norm(c) + 1e-9))))]
            top = "".join(NAMES[i].ljust(3) for i in np.argsort(-c)[:4])
            cells.append(f"{name:8s}/{NAMES[int(np.argmax(bb))]:3s}[{top}]")
        print(f"bar {k:3d} {int(d // 60)}:{d % 60:05.2f}  " + "  ".join(cells))


def key():
    gtr, bass = stem("guitar"), stem("bass")
    prof = librosa.feature.chroma_cqt(y=gtr + bass, sr=SR, hop_length=HOP).mean(axis=1)
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    sc = sorted(((np.corrcoef(prof, np.roll(p, k))[0, 1], f"{NAMES[k]} {'major' if p is maj else 'minor'}")
                 for p in (maj, mnr) for k in range(12)), reverse=True)
    print("key estimates:", ", ".join(f"{n} {c:.2f}" for c, n in sc[:5]))
    print("chroma profile:", " ".join(f"{n}:{v:.2f}" for n, v in zip(NAMES, prof / prof.max())))


def bass():
    x = stem("bass", 4)
    bt = beat_grid()
    f0, vflag, _ = librosa.pyin(x, fmin=30, fmax=300, sr=SR, hop_length=HOP, frame_length=4096)
    tf = librosa.times_like(f0, sr=SR, hop_length=HOP)
    eighths = np.sort(np.concatenate([bt, (bt[:-1] + bt[1:]) / 2]))
    eighths = eighths[eighths >= bt[PHASE]]
    line = []
    for a, b in zip(eighths[:-1], eighths[1:]):
        m = (tf >= a) & (tf < b) & vflag
        line.append(librosa.hz_to_note(np.median(f0[m]), unicode=False) if m.sum() > 2 else ".")
    for i in range(0, len(line), 16):
        print(f"bar {i // 8:3d} {eighths[i]:6.1f}s  " + " | ".join(" ".join(f"{n:4s}" for n in line[j:j + 8]) for j in range(i, min(i + 16, len(line)), 8)))


def vocal():
    from continuo.pitch import sung_mask, track
    cache = OUT / "vocal_track.npz"
    if cache.exists():
        z = np.load(cache)
        t, f0, per, lev = z["t"], z["f0"], z["per"], z["lev"]
    else:
        x, sr = sf.read(DV_STEMS / "vocals.wav")
        t, f0, per, lev = track(x, sr, fmin=80, fmax=1000)
        t = mix_time(t)                               # report in mix time
        np.savez(cache, t=t, f0=f0, per=per, lev=lev)
    m = sung_mask(per, lev, per_min=0.4, below_db=25)
    midi = librosa.hz_to_midi(f0)
    v = midi[m]
    print(f"sung frames {m.sum()}, p5..p95 {librosa.midi_to_note(np.percentile(v, 5), unicode=False)}..{librosa.midi_to_note(np.percentile(v, 95), unicode=False)}, "
          f"min {librosa.midi_to_note(v.min(), unicode=False)} max {librosa.midi_to_note(v.max(), unicode=False)}")
    notes = []
    r = np.round(midi)
    i = 0
    while i < len(r):
        if not m[i]:
            i += 1
            continue
        j = i
        while j < len(r) and m[j] and abs(midi[j] - midi[i]) < 0.7:
            j += 1
        if j - i >= 8:
            seg = midi[i:j]
            notes.append((t[i], t[j - 1] - t[i] + 0.01, int(np.round(np.median(seg))),
                          float(seg[:4].mean() - np.median(seg)), float(np.median(seg) - np.round(np.median(seg)))))
        i = max(j, i + 1)
    notes = np.array(notes)
    np.save(OUT / "vocal_notes.npy", notes)
    iv = [int(b[2] - a[2]) for a, b in zip(notes[:-1], notes[1:]) if b[0] - (a[0] + a[1]) < 0.4]
    print("intervals between adjacent notes (semitones: count):", {k: iv.count(k) for k in sorted(set(iv))})
    for s0 in range(28, 215, 8):
        seg = [n for n in notes if s0 <= n[0] < s0 + 8]
        if seg:
            print(f"{s0:4d}s " + " ".join(f"{librosa.midi_to_note(int(n[2]), unicode=False)}{'~' if n[1] > 0.6 else ''}" for n in seg))
    pc = np.zeros(12)
    for n in notes:
        pc[int(n[2]) % 12] += n[1]
    print("vocal pitch-class time share:", " ".join(f"{NAMES[k]}:{pc[k] / pc.sum():.2f}" for k in np.argsort(-pc)[:9]))


def feel():
    """From the vocal notes (run `vocal` first): where notes and phrase entries fall
    against the beat, how notes start (scoops), and which intervals the held notes make
    against the bass root of their bar (the roots from `bass`)."""
    from collections import Counter
    notes = np.load(OUT / "vocal_notes.npy")      # t, dur, midi, start offset (st), tuning offset (st)
    bt, db = beat_grid(), downbeats()
    six = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(bt[:-1], bt[1:])])
    step = np.median(np.diff(six))
    pos = [int(np.argmin(abs(six - n[0]))) % 4 for n in notes if np.min(abs(six - n[0])) < step / 2]
    print("note starts by 16th within the beat (on, e, +, a):", [pos.count(i) for i in range(4)], "of", len(pos))
    barpos = []
    for i, n in enumerate(notes):
        if i == 0 or n[0] - (notes[i - 1][0] + notes[i - 1][1]) > 0.6:
            b = int(np.searchsorted(db, n[0], side="right")) - 1
            if 0 <= b < len(db) - 1:
                barpos.append(int(round((n[0] - db[b]) / ((db[b + 1] - db[b]) / 16))) % 16)
    print("phrase entries, 16th position in the bar (0 = downbeat):", sorted(barpos))
    print(f"  off the beat: {np.mean([p % 4 != 0 for p in barpos]):.2f}; on beat 1: {np.mean([p == 0 for p in barpos]):.2f}")
    long = notes[:, 1] > 0.3
    so = notes[long, 3]
    print(f"start offset (first 40 ms vs the note's median, semitones): median {np.median(so):.2f}; "
          f"starting >0.3 st flat (scoop up): {np.mean(so < -0.3):.2f}; >0.3 st sharp (fall in): {np.mean(so > 0.3):.2f}")
    print("held-note tuning vs equal temperament (cents): median %.0f, IQR %.0f..%.0f" % tuple(100 * np.percentile(notes[long, 4], [50, 25, 75])))

    def root(b):
        if 13 <= b <= 32 or 41 <= b <= 52 or 61 <= b <= 68:
            return 37 if b % 2 else 46, "verse/post" if b < 61 else "post-chorus"
        if 33 <= b <= 40 or 53 <= b <= 60:
            return (44 if b % 2 else 37), "chorus"
        if b >= 69:
            return 37, "breakdown"
        return None, None

    names = ["R", "b9", "9", "m3", "3", "4", "#4", "5", "b6", "6", "b7", "maj7"]
    per = {}
    for t, d, m, _, _ in notes:
        b = int(np.searchsorted(db, t, side="right")) - 1
        if d < 0.5 or not 0 <= b < len(db) - 1:
            continue
        r, sec = root(b)
        if r is None:
            continue
        per.setdefault(sec, Counter())[names[int(m - r) % 12]] += d
        per.setdefault("all", Counter())[names[int(m - r) % 12]] += d
    print("held notes (>0.5 s) as intervals above the bar's bass root, share of time:")
    for sec, c in per.items():
        tot = sum(c.values())
        print(f"  {sec:12s}", ", ".join(f"{k} {v / tot:.2f}" for k, v in c.most_common(6)))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    fns = (("tempo", tempo), ("levels", levels), ("align", align), ("key", key), ("chords", chords),
           ("bass", bass), ("vocal", vocal), ("feel", feel))
    for name, fn in fns:
        if what in (name, "all"):
            print(f"===== {name}")
            fn()
