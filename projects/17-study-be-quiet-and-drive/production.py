"""Production measurements per section: loudness, crest, band shares, stereo width of the
mix and of each 6-stem part (the guitars' width is the question), and the guitar
stem's left and right content compared (two different takes, or one take panned?).

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\production.py
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
from analyze import MIX, STEMS6, downbeats  # noqa: E402
from drumgrid import SECTIONS  # noqa: E402

from continuo.mix import correlation, measure, ms_encode, rms, gain_to_db  # noqa: E402


def span(x, sr, b0, b1):
    db = downbeats()
    return x[int(db[b0] * sr):int(db[b1] * sr)]


if __name__ == "__main__":
    mix, sr = sf.read(MIX)
    stems = {k: sf.read(STEMS6 / f"{k}.wav")[0] for k in ("guitar", "bass", "drums", "vocals")}
    secs = {"intro": (0, 4), **SECTIONS}
    print("MIX per section: LUFS, short-term crest, band shares (dB re total), L/R correlation, side/mid")
    print(f"{'':15s}{'LUFS':>6s}{'crest':>6s}{'sub':>6s}{'low':>6s}{'lowmid':>7s}{'mid':>6s}{'pres':>6s}{'air':>6s}{'corr':>6s}{'<80':>6s}{'S/M':>6s}")
    for name, (b0, b1) in secs.items():
        m = measure(span(mix, sr, b0, b1), sr)
        keys = [k for k in m if k not in ("lufs", "tp_db", "rms_db", "crest_db", "crest_st_db", "plr_db", "corr", "corr_lo", "side_mid_db")]
        print(f"{name:15s}{m['lufs']:6.1f}{m['crest_st_db']:6.1f}" + "".join(f"{m[k]:6.1f}" for k in keys[:6])
              + f"{m['corr']:6.2f}{m['corr_lo']:6.2f}{m['side_mid_db']:6.1f}")
    print("band keys:", keys)

    print("\nSTEMS: L/R correlation (full, 100-500 Hz, 1-4 kHz) and side/mid dB, per section")
    for name, (b0, b1) in secs.items():
        row = []
        for k, x in stems.items():
            seg = span(x, sr, b0, b1)
            if rms(seg) < 1e-3:
                row.append(f"{k} -")
                continue
            mm, ss = ms_encode(seg)
            row.append(f"{k} {correlation(seg, sr=sr):.2f}/{correlation(seg, 100, 500, sr=sr):.2f}/{correlation(seg, 1000, 4000, sr=sr):.2f} S/M {gain_to_db(rms(ss)) - gain_to_db(rms(mm)):.0f}")
        print(f"  {name:15s} " + "   ".join(row))

    # Two takes or one? Cross-correlate L and R of the guitar stem in the verse: one take
    # panned (or a stereo effect) gives a sharp peak; two performances give a low, smeared one.
    g = span(stems["guitar"], sr, 13, 21)
    sos = signal.butter(4, [200, 3000], "bandpass", fs=sr, output="sos")
    l, r = signal.sosfilt(sos, g[:, 0]), signal.sosfilt(sos, g[:, 1])
    n = len(l)
    c = signal.correlate(l, r, mode="full", method="fft") / np.sqrt(np.sum(l * l) * np.sum(r * r))
    lag = np.arange(-n + 1, n)
    w = np.abs(lag) < int(0.05 * sr)
    k = np.argmax(np.abs(c[w]))
    print(f"\nguitar stem, verse 1, L vs R 200-3k: peak normalised xcorr {c[w][k]:.2f} at {lag[w][k] / sr * 1000:.1f} ms "
          "(1.0 = the same signal; a double-tracked pair is typically 0.2-0.5)")
    print(f"guitar L/R level: L {gain_to_db(rms(g[:, 0])):.1f} dB, R {gain_to_db(rms(g[:, 1])):.1f} dB")
    # LTAS of each side 1-6 kHz: are the two sides voiced differently?
    for side, x in (("L", g[:, 0]), ("R", g[:, 1])):
        f, p = signal.welch(x, sr, nperseg=8192)
        tot = p[(f > 80) & (f < 8000)].sum()
        print(f"  {side}: " + " ".join(f"{lo}-{hi}:{10 * np.log10(p[(f >= lo) & (f < hi)].sum() / tot):.1f}"
                                     for lo, hi in ((80, 250), (250, 800), (800, 2000), (2000, 4000), (4000, 8000))))
