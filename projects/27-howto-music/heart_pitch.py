"""Is it the heartbeat's level or its pitch? Kyle: "It might not be the volume, it might be the pitch."
The first half minute of 21a with its heartbeat as written (49 to 62 Hz) and an octave higher, and
the heartbeat alone: four bars low, four bars high.

    .venv\\Scripts\\python projects\\27-howto-music\\heart_pitch.py
"""
import numpy as np
import soundfile as sf

import long_visit
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.score import RENDERS
from heartbeat import kick, low
from sketches import OUT

SECONDS = 30
BARS4 = 15.0
notes = [n for n in long_visit.compose().notes if n.staff == "kick" and n.at < SECONDS - 1]
folder = RENDERS / OUT / "21a-the-long-visit.parts"
parts = {f.stem: sf.read(f, always_2d=True, frames=SECONDS * SR)[0] for f in folder.glob("*.flac")}
parts.pop("Heartbeat")
music = sum(parts.values())
floor = np.percentile(low(music.mean(axis=1)), 95)
fade = np.minimum(1, np.minimum(np.arange(SECONDS * SR), np.arange(SECONDS * SR)[::-1]) / SR)[:, None]
alone = {}
# an octave up the ear hears it far better, so it needs less level
for kind, up, over in (("low", 0, 3), ("high", 1, 0)):
    k = np.zeros(SECONDS * SR)
    for n in notes:
        one, a = kick(f"{n.name[:-1]}{int(n.name[-1]) + up}") * n.vel / 60, round(n.at * SR)
        k[a:a + len(one)] += one[:len(k) - a]
    k *= floor * 10 ** (over / 20) / low(k).max()
    x = match_lufs(music + k[:, None], -20)
    write_wav(RENDERS / OUT / f"heartbeat-{kind}-in-21a.wav", x * fade, norm=False)
    alone[kind] = k[:int(BARS4 * SR)]
    print(kind, sorted({f"{n.name[:-1]}{int(n.name[-1]) + up}" for n in notes}), f"kick peak {20 * np.log10(abs(k).max()):.1f} dB, music's {20 * np.log10(abs(music).max()):.1f}")
both = np.concatenate([alone["low"], np.zeros(SR), alone["high"]])
both *= 10 ** (-10 / 20) / abs(both).max()
write_wav(RENDERS / OUT / "heartbeat-alone-low-then-high.wav", np.stack([both, both], axis=1), norm=False)
