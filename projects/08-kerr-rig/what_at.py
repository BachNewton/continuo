"""What's playing in the low end of a technique render at a given time?

    .venv\\Scripts\\python projects\\08-kerr-rig\\what_at.py <wav> <t0> <t1>
"""
import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from continuo.audio_io import read_wav  # noqa: E402
from continuo.riff import parse_riff_ex  # noqa: E402
from technique import BPM, DRUMS, RIFF  # noqa: E402

wav, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
x, sr = read_wav(wav)
lo = signal.sosfilt(signal.butter(4, [30, 120], btype="band", fs=sr, output="sos"), x)
for t in np.arange(t0, t1, 0.25):
    seg = lo[int(t * sr):int((t + 0.25) * sr)]
    print(f"{t:5.2f}s  30-120 Hz {20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-9):6.1f} dB")
step = 60 / BPM / 4
events, _ = parse_riff_ex(RIFF)
for s, n, string, fret, accent, tech in events:
    if t0 <= s * step <= t1:
        print(f"bass note at {s * step:.2f}s: string {'DAdg'[string]} fret {fret}, {n} steps, {tech or ''}")
for voice, line in DRUMS.items():
    hits = [i * step for i, tok in enumerate(line.split()) if tok != "." and t0 <= i * step <= t1]
    if hits:
        print(f"{voice}: " + " ".join(f"{h:.2f}" for h in hits))
