"""Draft 4 against draft 5 where they differ most, and draft 5 with the horn's last note held into Coming home: clips for Kyle.

    .venv\\Scripts\\python projects\\27-howto-music\\morning.py

The held note's clip comes from `journey_5.py hold clip 113 121 morning-horn-held`.
"""
import numpy as np
import soundfile as sf

from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import limiter, lufs, match_lufs
from continuo.score import RENDERS

SPOTS = {"95-the-synth-fades": (93, 100), "105-the-big-dream": (103, 116), "120-the-end": (117, 126)}
if __name__ == "__main__":
    for name, (first, last) in {**SPOTS, "horn-as-it-is": (113, 121)}.items():
        for draft in (4, 5):
            if name == "horn-as-it-is" and draft == 4:
                continue
            a, n = round((first - 1) * 3.75 * SR), round(((last - first + 1) * 3.75 + (6 if last == 126 else 1)) * SR)
            x, _ = sf.read(RENDERS / f"Short scores for Kyle/00 - The journey, draft {draft}.wav", start=a, frames=n)
            n = len(x)
            y = limiter(match_lufs(x * np.minimum(1, np.minimum(np.arange(n) / 960, np.arange(n)[::-1] / SR))[:, None], -20))
            write_wav(RENDERS / "27-howto-music" / f"choice-morning-{name}{'' if name.startswith('horn') else f'-draft-{draft}'}.wav", y, norm=False)
            print(f"{name} draft {draft}: {n / SR:.0f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}")
