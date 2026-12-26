"""Where an instrument really slides from one pitch to the next, heard in its solo recording.

The score doesn't mark slides, so for every pair of touching notes we look at the sound between them.
A struck or bowed change leaves one pitch and lands on the other. A slide is one unbroken path through
the pitches in between, about as loud as the notes themselves or louder.

    python slides.py "folder/title"     # test on made-up tones, then count the slides per instrument
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SR, HOP, WIN, FFT = 12000, 120, 960, 8192  # a look every 10 ms, 80 ms wide


def salience(x, grid):
    """How strongly each pitch in grid (MIDI, in tenths) sounds in each frame, its first 8 harmonics summed."""
    frames = np.stack([x[i:i + WIN] for i in range(0, len(x) - WIN, HOP)]) * np.hanning(WIN)
    mag, f, out = np.abs(np.fft.rfft(frames, FFT)), 440 * 2 ** ((grid - 69) / 12), 0
    for h in range(1, 9):
        b = f * h * FFT / SR
        b = np.where(b < FFT / 2 - 2, b, 0)
        i = b.astype(int)
        out = out + np.where(b > 0, mag[:, i] * (1 - b + i) + mag[:, i + 1] * (b - i), 0) / h ** .3
    return out


def path(x, a, b, on, before, after):
    """(start, end) in seconds of a slide from pitch a to pitch b, or None. The new note begins at `on`;
    before and after are how long the two notes last."""
    way, wide = np.sign(b - a), abs(b - a)
    grid = np.arange(min(a, b) - 1, max(a, b) + 1.01, .1)
    half = WIN / SR / 2
    i0 = max(0, int((on - min(.45, before / 2) - half) * SR))
    s = salience(x[i0:int((on + min(.45, after / 2) + half) * SR)], grid) if len(x) > on * SR + WIN else []
    if len(s) < 12:
        return None
    between = (grid > min(a, b) + .55) & (grid < max(a, b) - .55)
    always = np.maximum(s[:3].mean(0), s[-3:].mean(0))  # other notes and their harmonics
    over = np.maximum(s - 1.3 * always, 0) * between
    ends = np.maximum(s[:, abs(grid - a) < .35].max(1), s[:, abs(grid - b) < .35].max(1)) + 1e-9
    strong, where = over.max(1) / ends, grid[over.argmax(1)]
    jump, best, run = max(.5, wide / 3.5), None, []
    for j in range(len(s) + 1):
        if j < len(s) and strong[j] > .5 and (not run or -.15 <= (where[j] - where[run[-1]]) * way <= jump):
            run.append(j)
            continue
        if (len(run) > 2 and abs(where[run[0]] - a) < .6 + jump and abs(where[run[-1]] - b) < .6 + jump
                and np.median(strong[run]) > .7 and (not best or len(run) > len(best))):
            best = run
        run = [j] if j < len(s) and strong[j] > .5 else []
    if not best:
        return None
    # The ends of the path are hidden by the notes themselves, so carry its pace on to both pitches
    t0, t1 = (i0 / SR + half + best[k] * HOP / SR for k in (0, -1))
    more = (t1 - t0 + .01) * .55 / max(wide - 1.1, .5)
    return t0 - more, t1 + more


def slides(piece):
    """[(index of a note, index of the next, start, end)] in seconds, for the notes of this piece."""
    import soundfile as sf
    from scipy.signal import resample_poly
    folder = piece.wav.with_suffix(".parts")
    solos = {f.stem: f for f in folder.glob("*.flac")}
    kept = piece.wav.parents[1] / "30-youtube" / f".{piece.name}.slides.json"
    if not solos:
        return []
    if kept.exists() and kept.stat().st_mtime > max(f.stat().st_mtime for f in solos.values()):
        return json.loads(kept.read_text())

    def listen(part):
        x, sr = sf.read(solos[part], dtype="float32", always_2d=True)
        x, found = resample_poly(x.mean(1), 1, sr // SR), []
        for staff in {n.staff for n in piece.notes if n.part == part} - piece.drums:
            mine = [(i, n) for i, n in enumerate(piece.notes) if n.staff == staff]
            line = []  # (from, to, slide or None) for each step in this staff
            for i, n in mine:
                old = [(j, m) for j, m in mine if abs(m.beat + m.length - n.beat) < .06 and m.midi != n.midi]
                j, m = min(old, key=lambda o: abs(o[1].midi - n.midi), default=(None, None))
                if m is not None and abs(m.midi - n.midi) <= 24:
                    heard = path(x, m.midi, n.midi, n.on, m.off - m.on, n.off - n.on) if abs(m.midi - n.midi) > 1 else None
                    line.append((j, i, heard))
            for k, (j, i, heard) in enumerate(line):
                beside = [q[2] for q in line[max(0, k - 4):k] + line[k + 1:k + 5]]
                sure = heard and heard[1] - heard[0] > .08
                if heard and (sure or any(beside)):
                    found.append((j, i, *heard))
                elif not heard and sum(map(bool, beside)) > 4:  # one missed, or a half step, too narrow to hear, in a line of slides
                    w = np.median([b[1] - b[0] for b in beside if b]) / 2
                    found.append((j, i, piece.notes[i].on - w, piece.notes[i].on + w))
        return found

    parts = [p for p in dict.fromkeys(n.part for n in piece.notes) if p in solos]
    with ThreadPoolExecutor(5) as pool:
        out = [[int(a), int(b), float(c), float(d)] for r in pool.map(listen, parts) for a, b, c, d in r]
    kept.write_text(json.dumps(out))
    return out


def test():
    """Tones that step, fade across, and slide: only the last may be found."""
    t = np.arange(int(1.2 * SR)) / SR

    def tone(m):
        phase = 2 * np.pi * np.cumsum(440 * 2 ** ((m - 69) / 12)) / SR
        return sum(np.sin(h * phase) / h for h in range(1, 8))
    for a, b in ((60, 64), (67, 60), (62, 64)):
        def ramp(d):
            return np.clip((t - .6 + d / 2) / d, 0, 1)
        hear = lambda x: path(x, a, b, .6, .6, .6)
        assert hear(tone(np.where(t < .6, a, b) * 1.)) is None
        assert hear(tone(a + 0 * t) * (1 - ramp(.15)) + tone(b + 0 * t) * ramp(.15)) is None
        for d in (.1, .2, .4):
            t0, t1 = hear(tone(a + (b - a) * ramp(d)))
            assert abs(t0 - .6 + d / 2) < .05 and abs(t1 - .6 - d / 2) < .05, (a, b, d, t0, t1)
    print("made-up tones: every slide found where it is, nothing else")


if __name__ == "__main__":
    from collections import Counter

    import piece as pieces
    test()
    for name in sys.argv[1:]:
        p = pieces.load(name)
        found, all_ = Counter(p.notes[b].part for _, b, _, _ in slides(p)), Counter(n.part for n in p.notes)
        print(name, {k: f"{found[k]} slides in {v} notes" for k, v in all_.items() if found[k]} or "no slides")
