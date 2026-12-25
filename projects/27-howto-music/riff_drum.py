"""A finished riff with its synthetic heartbeat replaced by a real drum (real_kick.py), at the riff's own
beats: NAME-kick-concert or NAME-kick-pedal, from the solo parts, with its score.

    .venv\\Scripts\\python projects\\27-howto-music\\riff_drum.py 21c concert
"""
import importlib
import sys

import numpy as np
import soundfile as sf
from scipy.ndimage import uniform_filter1d

import real_kick
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import _k_weight, lufs, match_lufs
from continuo.score import RENDERS
from heart_level import RIFFS
from sketches import OUT

SPAN = 15  # seconds measured together

which, kind = sys.argv[1:3]
script, name = RIFFS[which]
p = importlib.import_module(script).compose()
parts = {f.name: sf.read(f, always_2d=True, dtype="float32")[0] for f in (RENDERS / OUT / f"{name}.parts").glob("*.flac")}
parts.pop("Heartbeat.flac")
music = sum(parts.values())
size = len(music)
notes = sorted((n for n in p.notes if n.staff == "kick"), key=lambda n: n.at)
second = [i > 0 and n.at - notes[i - 1].at < 0.6 and n.vel < notes[i - 1].vel for i, n in enumerate(notes)]
d = real_kick.played(kind, [(n.at, n.vel / 60, dub) for n, dub in zip(notes, second)], size + 4 * SR)
d[:4 * SR] += d[size:]
d = d[:size]

felt = lambda x: 10 * np.log10(uniform_filter1d((_k_weight(x, SR) ** 2).mean(axis=1), 4800) + 1e-12)
ours, theirs = felt(d), felt(music)
edges = np.linspace(0, size, round(size / SR / SPAN) + 1).astype(int)
need = np.array([theirs[a:b].max() + real_kick.LOUDER - ours[a:b].max() if ours[a:b].max() > ours.max() - 18 else np.nan for a, b in zip(edges, edges[1:])])
need = np.where(np.isnan(need), np.nanmedian(need), need)
slow = np.arange(0, size, 480)
curve = uniform_filter1d(np.interp(slow, (edges[:-1] + edges[1:]) / 2, need, period=size), 400, mode="wrap")
d *= 10 ** (np.interp(np.arange(size), slow, curve) / 20)[:, None]

mix = music + d
x = match_lufs(mix, -21.8)  # as 15a-kyle-kick-*
x *= min(1, 10 ** (-1 / 20) / abs(x).max())
gain = np.sum(x * mix) / np.sum(mix ** 2)
out = f"{name}-kick-{kind}"
write_wav(RENDERS / OUT / f"{out}.wav", x, norm=False)
k = 10 * SR
write_wav(RENDERS / OUT / f"{out}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
(RENDERS / OUT / f"{out}.parts").mkdir(exist_ok=True)
for f, y in (parts | {"Heartbeat.flac": d}).items():
    sf.write(RENDERS / OUT / f"{out}.parts" / f, np.clip(y * gain, -1, 1), SR, subtype="PCM_16")
p.played = {"piano": ["Muse Soft Piano"], "harp": ["VSCO 2 Harp"], "kick": [f"{kind} drum"]} | {st: ["Muse Strings", "synth"] for st in ("vn", "va", "vc", "cb")}
p.save_score(f"{OUT}/{out}")
print(f"{out}: {len(notes)} thumps, {sum(second)} of them seconds; {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB, join {abs(x[0] - x[-1]).max():.4f}")
