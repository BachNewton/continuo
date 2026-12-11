"""What makes "Sextape" washed and deep: the effects and the stereo image, measured.

    .venv\\Scripts\\python projects\\18-study-sextape\\texture.py [echo|tail|wobble|width|all]

echo    autocorrelation of the onset envelope of the 6-stem guitar (and the mix) in the
        intro and verse: peaks at lags that aren't note spacings are echoes. Lags are also
        printed in beats at 90 bpm.
tail    how the sound dies where the band stops: the break (2:19) and the end (3:53).
        Decay rate in dB/s over the tail, and the RT60 it implies.
wobble  frequency of one sustained guitar partial over time (the held B3 in the intro):
        a chorus or vibrato shows up as a periodic pitch sway. Rate (Hz) and depth (cents).
width   per section and stem: L/R correlation (1 = mono, 0 = fully decorrelated) and
        side/mid level (dB), overall and per band (<150 Hz, 150-2k, >2k).
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
from analyze import MIX, STEMS, STEMS6  # noqa: E402

BEAT = 60 / 90.0
SECTIONS = {  # seconds, from bars.py (bar lines)
    "intro": (1.43, 22.76), "verse 1": (22.76, 44.1), "interlude": (44.1, 54.76),
    "verse 2": (54.76, 76.1), "pre-chorus": (76.1, 97.4), "chorus a": (97.4, 118.3),
    "chorus b": (118.3, 139.2), "reprise": (139.2, 149.8), "verse 3": (149.8, 171.2),
    "pre-chorus 2": (171.2, 192.0), "chorus 2a": (192.0, 212.9), "chorus 2b": (212.9, 233.8),
}


def read(path):
    x, sr = sf.read(path, always_2d=True)
    return x, sr


def echo():
    for label, path in (("guitar (6s)", STEMS6 / "guitar.wav"), ("other (4s)", STEMS / "other.wav")):
        x, sr = read(path)
        for name in ("intro", "verse 1"):
            a, b = SECTIONS[name]
            y = x[int(a * sr):int(b * sr)].mean(axis=1)
            y = librosa.resample(y, orig_sr=sr, target_sr=22050)
            env = librosa.onset.onset_strength(y=y, sr=22050, hop_length=128)
            env = env - env.mean()
            ac = np.correlate(env, env, "full")[len(env) - 1:]
            ac /= ac[0]
            lag_s = np.arange(len(ac)) * 128 / 22050
            m = (lag_s > 0.08) & (lag_s < 1.6)
            pk, _ = signal.find_peaks(ac[m], prominence=0.03)
            top = sorted(pk, key=lambda i: -ac[m][i])[:7]
            print(f"{label:12s} {name:8s} echo/onset lags: " + ", ".join(
                f"{lag_s[m][i] * 1000:.0f} ms ({lag_s[m][i] / BEAT:.2f} beat, r={ac[m][i]:.2f})" for i in sorted(top)))


def tail():
    x, sr = read(MIX)
    g, _ = read(STEMS6 / "guitar.wav")
    for label, y in (("mix", x), ("guitar", g)):
        for name, t0, t1 in (("reprise 2:19-2:29", 139.3, 149.5), ("end 3:53-4:02", 233.9, 243.0)):
            seg = y[int(t0 * sr):int(t1 * sr)].mean(axis=1)
            hop = int(0.05 * sr)
            lv = 20 * np.log10(np.sqrt(np.mean(seg[: len(seg) // hop * hop].reshape(-1, hop) ** 2, axis=1)) + 1e-9)
            t = np.arange(len(lv)) * 0.05
            pk = int(np.argmax(lv[:20]))
            mm = (t > t[pk] + 0.3) & (lv > lv.max() - 45)
            slope = np.polyfit(t[mm], lv[mm], 1)[0] if mm.sum() > 4 else float("nan")
            print(f"{label:7s} {name:18s} level at 0/1/2/4/6 s: " + " ".join(
                f"{lv[min(int(s / 0.05), len(lv) - 1)]:6.1f}" for s in (0, 1, 2, 4, 6)) +
                f"   slope {slope:6.1f} dB/s -> RT60 {(-60 / slope if slope < 0 else float('nan')):.1f} s")


def wobble():
    """Track one partial with a narrow STFT peak search (parabolic interpolation)."""
    g, sr = read(STEMS6 / "guitar.wav")
    for ch_name, y in (("L", g[:, 0]), ("R", g[:, 1]), ("mid", g.mean(axis=1))):
        for (t0, t1, f_lo, f_hi, label) in ((2.4, 6.6, 238, 256, "B3 247 Hz, intro bar 1-2"),
                                              (2.4, 6.6, 490, 500, "B4 494 Hz partial")):
            seg = y[int(t0 * sr):int(t1 * sr)]
            f, t, Z = signal.stft(seg, sr, nperseg=8192, noverlap=8192 - 256)
            band = (f >= f_lo) & (f <= f_hi)
            mag = np.abs(Z[band])
            fb = f[band]
            est = []
            for k in range(mag.shape[1]):
                i = int(np.argmax(mag[:, k]))
                if 0 < i < len(fb) - 1:
                    a, b, c = np.log(mag[i - 1:i + 2, k] + 1e-12)
                    p = 0.5 * (a - c) / (a - 2 * b + c)
                    est.append(fb[i] + p * (fb[1] - fb[0]))
                else:
                    est.append(fb[i])
            est = np.array(est)
            cents = 1200 * np.log2(est / np.median(est))
            cents = signal.detrend(cents)
            fr = sr / 256
            ff, pp = signal.welch(cents, fr, nperseg=min(256, len(cents)))
            mm = (ff > 0.2) & (ff < 8)
            print(f"{ch_name:3s} {label:26s} pitch sway: std {np.std(cents):4.1f} cents, p-p {np.ptp(cents):5.1f}, "
                  f"strongest rate {ff[mm][np.argmax(pp[mm])]:.2f} Hz")


def width():
    stems = {"mix": MIX, "guitar": STEMS6 / "guitar.wav", "other(6s)": STEMS6 / "other.wav",
             "piano(6s)": STEMS6 / "piano.wav", "bass": STEMS / "bass.wav",
             "drums": STEMS / "drums.wav", "vocals": STEMS / "vocals.wav"}
    data = {k: read(p) for k, p in stems.items()}
    bands = {"all": None, "<150": ("low", 150), "150-2k": ("band", (150, 2000)), ">2k": ("high", 2000)}
    print("corr = L/R correlation, S/M = side vs mid level in dB (more negative = narrower)")
    for k, (x, sr) in data.items():
        print(f"\n{k}")
        print(f"  {'section':13s}" + "".join(f"{b:>15s}" for b in bands))
        for name, (a, b) in SECTIONS.items():
            seg = x[int(a * sr):int(b * sr)]
            if np.sqrt(np.mean(seg ** 2)) < 10 ** (-45 / 20):
                continue
            row = []
            for bn, spec in bands.items():
                s = seg
                if spec:
                    kind, fc = spec
                    sos = signal.butter(4, fc, btype=kind, fs=sr, output="sos")
                    s = signal.sosfilt(sos, seg, axis=0)
                l, r = s[:, 0], s[:, 1]
                corr = np.sum(l * r) / np.sqrt(np.sum(l ** 2) * np.sum(r ** 2) + 1e-20)
                sm = 10 * np.log10(np.mean(((l - r) / 2) ** 2) / (np.mean(((l + r) / 2) ** 2) + 1e-20) + 1e-12)
                row.append(f"{corr:6.2f} {sm:6.1f}dB")
            print(f"  {name:13s}" + "".join(f"{c:>15s}" for c in row))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("echo", echo), ("tail", tail), ("wobble", wobble), ("width", width)):
        if what in (name, "all"):
            print(f"===== {name}")
            fn()
