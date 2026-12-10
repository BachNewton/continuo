"""Kyle: what makes Chino special is "how he bends the notes, he slides into them at his
own rhythm and is comfortable holding some dissonance before he resolves with the
harmony." Measure exactly those three:

  bends     how long a slide between notes takes, how far below/above a note he
            starts, and how long he takes to settle
  rhythm    where his note starts land against the drum grid (ahead/behind, spread)
  dissonance  share of sung time on pitches outside the band's harmony at that moment,
            how long those notes are held, and whether they resolve by step

    .venv\\Scripts\\python projects\\07-voice\\measure_chino2.py
"""
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems" / "htdemucs"
SONGS = ["Deftones - Be Quiet And Drive", "Deftones - Sextape"]
SR, HOP = 22050, 256
DT = HOP / SR


def load(song, stem):
    x, sr = sf.read(STEMS / song / f"{stem}.wav")
    return librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)


def segment(midi, v):
    """Stable notes: runs within 0.6 st of their running median. Returns (i0, i1, pitch)."""
    notes, start = [], None
    for i in range(len(midi)):
        if v[i] and start is None:
            start = i
        elif start is not None and (not v[i] or abs(midi[i] - np.nanmedian(midi[start:i])) > 0.6):
            if i - start > 8:
                notes.append((start, i, float(np.nanmedian(midi[start:i]))))
            start = i if v[i] else None
    return notes


def run(song):
    voc = load(song, "vocals")
    inst = load(song, "bass") + load(song, "other")
    drums = load(song, "drums")
    f0, voiced, prob = librosa.pyin(voc, fmin=70, fmax=900, sr=SR, hop_length=HOP, frame_length=2048)
    v = voiced & (prob > 0.5)
    midi = librosa.hz_to_midi(np.where(v, f0, np.nan))
    notes = segment(midi, v)
    print(f"\n== {song}: {len(notes)} notes")

    # --- bends: transitions between adjacent notes, and approaches after silence
    glides, approach = [], []
    for (a0, a1, pa), (b0, b1, pb) in zip(notes, notes[1:]):
        gap = (b0 - a1) * DT
        if gap < 0.25 and abs(pb - pa) >= 0.8:
            # time from leaving note a (last frame within 0.5 st) to arriving at b
            seg = midi[a1 - 3:b0 + 30]
            leave = next((i for i in range(len(seg)) if abs(seg[i] - pa) > 0.5), 0)
            arrive = next((i for i in range(leave, len(seg)) if abs(seg[i] - pb) < 0.3), len(seg))
            glides.append((arrive - leave) * DT * 1000)
    for k, (b0, b1, pb) in enumerate(notes):
        if k == 0 or (b0 - notes[k - 1][1]) * DT > 0.25:  # note after silence
            s = midi[b0:b0 + 25]
            if np.isfinite(s[:3]).all():
                start = np.nanmedian(s[:3])
                settle = next((i for i in range(len(s)) if abs(s[i] - pb) < 0.25), len(s))
                approach.append(((start - pb) * 100, settle * DT * 1000))
    ap = np.array(approach)
    print(f"slides between notes: median {np.median(glides):.0f} ms, 75th pct {np.percentile(glides, 75):.0f} ms")
    if len(ap):
        print(f"phrase-start approaches: from {np.median(ap[:, 0]):+.0f} cents (25-75%: "
              f"{np.percentile(ap[:, 0], 25):+.0f} to {np.percentile(ap[:, 0], 75):+.0f}), settling in "
              f"{np.median(ap[:, 1]):.0f} ms; {np.mean(ap[:, 0] < -30):.0%} start >30 cents flat")

    # --- rhythm: note onsets vs the sixteenth grid of the drums
    tempo, beats = librosa.beat.beat_track(y=drums, sr=SR, hop_length=HOP, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    grid = []
    for b0, b1 in zip(beats, beats[1:]):
        grid += list(np.linspace(b0, b1, 5)[:-1])
    grid = np.array(grid)
    sixteenth = 60 / tempo / 4
    offs = []
    for b0, _, _ in notes:
        t = b0 * DT
        if grid.size and grid[0] < t < grid[-1]:
            j = np.argmin(np.abs(grid - t))
            offs.append((t - grid[j]) * 1000)
    offs = np.array(offs)
    print(f"tempo ~{tempo:.0f} bpm (sixteenth {sixteenth * 1000:.0f} ms); note starts vs nearest sixteenth: "
          f"median {np.median(offs):+.0f} ms, spread (IQR) {np.percentile(offs, 75) - np.percentile(offs, 25):.0f} ms, "
          f"{np.mean(offs > 15):.0%} >15 ms late, {np.mean(offs < -15):.0%} >15 ms early")

    # --- dissonance: vocal pitch class vs the band's strongest pitch classes per beat
    chroma = librosa.feature.chroma_cqt(y=inst, sr=SR, hop_length=HOP)
    n = min(chroma.shape[1], len(midi))
    sync = librosa.util.sync(chroma, librosa.time_to_frames(beats, sr=SR, hop_length=HOP), aggregate=np.median)
    beat_frames = librosa.time_to_frames(beats, sr=SR, hop_length=HOP)
    chord_of_frame = np.searchsorted(beat_frames, np.arange(n), side="right")
    chord_of_frame = np.clip(chord_of_frame, 0, sync.shape[1] - 1)
    tones = np.argsort(sync, axis=0)[-3:]  # 3 strongest pitch classes per beat
    diss = np.zeros(n, bool)
    vv = v[:n] & np.isfinite(midi[:n])
    pcs = np.round(midi[:n]).astype("float") % 12
    for i in np.where(vv)[0]:
        diss[i] = int(pcs[i]) not in tones[:, chord_of_frame[i]]
    print(f"sung time on non-chord tones: {diss[vv].mean():.0%}")
    held, resolved = [], []
    for b0, b1, p in notes:
        if b1 > n:
            continue
        if diss[b0:b1].mean() > 0.6:
            held.append((b1 - b0) * DT)
            nxt = [q for q in notes if q[0] >= b1][:1]
            if nxt:
                q0, q1, pq = nxt[0]
                if q1 <= n:
                    step = abs(round(pq) - round(p)) <= 2
                    resolved.append(step and diss[q0:q1].mean() < 0.4)
    if held:
        print(f"non-chord-tone notes: {len(held)} ({len(held) / len(notes):.0%} of notes), held median "
              f"{np.median(held):.2f} s vs all notes {np.median([(b1 - b0) * DT for b0, b1, _ in notes]):.2f} s; "
              f"{np.mean(resolved):.0%} resolve by step to a chord tone")


if __name__ == "__main__":
    for s in SONGS:
        run(s)
