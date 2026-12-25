"""Plays the heartbeat of a finished riff again from its script's notes and sets how loud it is, without
playing anything else again: the rest comes from the solo parts (renders/.../NAME.parts).

It sits OVER dB above the music's own low end, section by section. Under a lone piano 3 was enough
(heartbeat.py); with low strings Kyle could not hear that: "it needs to be much louder". Then: "I want a
thump thump. I also am interested to hear a version with it bumped an octave": `up` writes that as
NAME-octave-up, with a little less level, since the ear hears it more easily there.

    .venv\\Scripts\\python projects\\27-howto-music\\heart_level.py 21a [up]
"""
import importlib
import sys

import numpy as np
import soundfile as sf
from scipy.ndimage import uniform_filter1d

from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.score import RENDERS
from heartbeat import kick, low
from sketches import OUT

RIFFS = {"21a": ("long_visit", "21a-the-long-visit"), "21b": ("five_notes", "21b-five-notes-handed-down"), "21c": ("dream_first", "21c-the-dream-first")}
OVER, OVER_UP = 11, 7
SPAN = 15  # seconds measured together


def played(notes, size, shift=0):
    out = np.zeros(size)
    for n in notes:
        one, k = kick(n.name) * n.vel / 60, round(n.at * SR) + shift
        np.add.at(out, np.arange(k, k + len(one)) % size, one)
    return out


def again(which, up):
    script, name = RIFFS[which]
    p = importlib.import_module(script).compose()
    folder = RENDERS / OUT / f"{name}.parts"
    parts = {f.name: sf.read(f, always_2d=True, dtype="float32")[0] for f in folder.glob("*.flac")}
    heart = "Heartbeat.flac"
    was, music = parts.pop(heart).mean(axis=1), sum(parts.values())
    size, notes = len(was), [n for n in p.notes if n.staff == "kick"]
    # the finished file was turned by a few hundredths of a second to begin at silence: follow it
    first = played([n for n in notes if n.onset % 4 == 0], size)
    match = np.fft.irfft(np.fft.rfft(was) * np.conj(np.fft.rfft(first)), size)
    near = np.arange(-round(0.045 * SR), round(0.045 * SR))
    shift = int(near[np.argmax(match[near])])
    for n in notes:
        n.name = f"{n.name[:-1]}{int(n.name[-1]) + up}"
    beat = played(notes, size, shift)

    ours, floor = low(beat), low(music.mean(axis=1))
    count = round(size / SR / SPAN)
    edges = np.linspace(0, size, count + 1).astype(int)
    spans = [slice(a, b) for a, b in zip(edges, edges[1:])]
    over = OVER_UP if up else OVER
    need = [20 * np.log10(np.percentile(floor[s], 95) / ours[s].max()) + over if ours[s].max() > ours.max() / 8 else np.nan for s in spans]
    need = np.where(np.isnan(need), np.nanmedian(need), need)
    slow = np.arange(0, size, 480)
    curve = uniform_filter1d(np.interp(slow, (edges[:-1] + edges[1:]) / 2, need, period=size), 400, mode="wrap")
    beat *= 10 ** (np.interp(np.arange(size), slow, curve) / 20)

    mix = music + beat[:, None]
    x = match_lufs(mix, -20)
    gain = np.sum(x * mix) / np.sum(mix ** 2)
    out = name + "-octave-up" * up
    write_wav(RENDERS / OUT / f"{out}.wav", x, norm=False)
    k = 10 * SR
    write_wav(RENDERS / OUT / f"{out}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
    (RENDERS / OUT / f"{out}.parts").mkdir(exist_ok=True)
    for f, y in (parts | {heart: np.repeat(beat[:, None], 2, axis=1)}).items():
        sf.write(RENDERS / OUT / f"{out}.parts" / f, np.clip(y * gain, -1, 1), SR, subtype="PCM_16")
    p.played = {"piano": ["Muse Soft Piano"], "harp": ["VSCO 2 Harp"], "kick": ["a low sine"]} | {st: ["Muse Strings", "synth"] for st in ("vn", "va", "vc", "cb")}
    if up:
        p.title += ", heartbeat an octave up"
    p.save_score(f"{OUT}/{out}")
    bars = {}
    for n in notes:
        bars.setdefault(int(n.onset // 4), []).append(n)
    print(f"{out}: {len(notes)} thumps, {min(map(len, bars.values()))} to {max(map(len, bars.values()))} a bar, {sorted({n.name for n in notes})}; moved {shift / SR * 1000:.0f} ms; "
          f"{lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}, kick peak {20 * np.log10(abs(beat).max() * gain):.1f} dB, join {abs(x[0] - x[-1]).max():.4f}")


if __name__ == "__main__":
    again(sys.argv[1], int("up" in sys.argv))
