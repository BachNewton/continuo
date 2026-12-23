"""Numbers for the cello line alone, dry: before (note by note) against now (joined).

- late: when each note reaches 70% of its level, after its beat
- pitch: cents off, measured in the middle of the note
- dip: how far the level falls at the join into the next note
- spread: how unevenly loud the notes are, after taking the written dynamics out
"""
import numpy as np
from scipy.ndimage import uniform_filter1d

from continuo import SR
from continuo.sampler import midi
from render import BPM, muse_strings, new, old, piece


def look(x, notes):
    m = x.mean(axis=1)
    env = np.sqrt(uniform_filter1d((x ** 2).mean(axis=1), int(0.04 * SR)) + 1e-14)
    db = 20 * np.log10(env)
    late, pitch, dip, level = [], [], [], []
    for a, b in zip(notes, notes[1:] + [None]):
        t0, t1 = float(a.onset) * 60 / BPM, float(a.onset + a.dur) * 60 / BPM
        i, j = int(t0 * SR), int(t1 * SR)
        body = np.median(db[i + (j - i) // 3:j - (j - i) // 5])
        s = max(i - int(0.1 * SR), 0)
        late.append(1000 * (np.argmax(db[s:j] > body - 3) + s - i) / SR)
        level.append(body - 40 * np.log10(a.vel / 127))
        seg = m[i + (j - i) // 4:j - (j - i) // 8]
        f0 = 440 * 2 ** ((midi(a.name) - 69) / 12)
        X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 19)); f = np.fft.rfftfreq(1 << 19, 1 / SR)
        c, w = [], []
        for h in (1, 2, 3):
            k = (f > f0 * h * 0.965) & (f < f0 * h * 1.035)
            c.append(1200 * np.log2((X[k] ** 2 * f[k]).sum() / (X[k] ** 2).sum() / (f0 * h))); w.append(X[k].max())
        pitch.append(np.average(c, weights=w))
        if b is not None:
            dip.append(min(db[j - int(.08 * SR):j + int(.12 * SR)].min() - body, 0))
    f = lambda v: f"median {np.median(v):6.1f}  worst {v[np.argmax(np.abs(v))]:6.1f}"
    print("  late ms ", f(np.array(late)))
    print("  pitch c ", f(np.array(pitch)))
    print("  dip dB  ", f(np.array(dip)))
    print(f"  spread   {np.std(level):.1f} dB")
    jump = np.abs(np.diff(m, 2)); print(f"  sharpest click-like step / typical: {jump.max() / np.percentile(jump, 99.9):.1f}")


if __name__ == "__main__":
    notes = sorted((n for n in piece().notes if n.staff == "vc"), key=lambda n: n.onset)
    for name, x in (("before", old()[0]), ("phrased", new(1.0)[0]), ("light", new(1.0, 0.0)[0]),
                    ("muse", muse_strings()[0])):
        print(name)
        look(np.asarray(x, dtype=float), notes)
