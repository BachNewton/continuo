"""The inner line that yearns under a held tune, shown on its models. Kyle: "another yearning, longing sound is the love theme
from Rhapsody in Blue ... The string section ... I want to hear a sample for you to prove it."

For study only: Gershwin's notes, read from Kyle's references/Rhapsody-In-Blue.mid, whose maker forbids commercial use. None
of them go in our music. The file is for two pianos, so who plays what is ours: violins the tune, violas the inner line.

    yearning-gershwin    the tune's first eight bars without the inner line, then from the top with it, into the climb

    .venv\\Scripts\\python projects\\27-howto-music\\yearning.py
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from music21 import midi as m21

import full_15a as f
from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.score import RENDERS, plate_shares
from sketches import OUT

FILE, START, BPM = Path(__file__).parents[2] / "references" / "Rhapsody-In-Blue.mid", 1226.72, 88
NAMES = "c c# d d# e f f# g g# a a# b".split()
LEVELS = dict(tune=0, inner=-2, chords=-7, bass=-6)


def theme():
    """[(beat, key, beats)] from the theme's first note to the chord the climb reaches, 56 beats on."""
    file = m21.MidiFile()
    file.open(str(FILE))
    file.read()
    file.close()
    out, now, on = [], 0, {}
    for e in file.tracks[2].events:
        if e.isDeltaTime():
            now += e.time
        elif e.isNoteOn() and e.velocity:
            on.setdefault(e.pitch, []).append(now)
        elif (e.isNoteOff() or e.isNoteOn()) and on.get(e.pitch):
            a = on[e.pitch].pop(0)
            at, n = (round((a / file.ticksPerQuarterNote - START) * 2) / 2, round((now - a) / file.ticksPerQuarterNote * 2) / 2)
            if 0 <= at <= 56 and n:
                out.append((at, e.pitch, 4 if at == 56 else n))
    return sorted(set(out))


def voices(notes):
    parts = dict(tune=[], inner=[], chords=[], bass=[])
    turning = lambda at, k: 8 <= at < 32 and k in (61, 62, 63) or 40 <= at < 56 and k in (64, 65, 66)
    for at in sorted({a for a, *_ in notes}):
        here = [(k, n) for a, k, n in notes if a == at]
        parts["inner"] += [(at, k, n) for k, n in here if turning(at, k) and n <= 1]
        here = sorted((k, n) for k, n in here if not (turning(at, k) and n <= 1))
        if here and here[-1][0] >= 60:
            parts["tune"].append((at, *here.pop()))
        parts["chords"] += [(at, k, n) for k, n in here if k >= 45]
        parts["bass"] += [(at, k, n) for k, n in here if k < 45]
    return parts


if __name__ == "__main__":
    s, p = f.compose()
    model = next(n for n in p.notes if n.staff == "vn")
    parts = voices(theme())
    for k, ns in parts.items():
        print(k, " ".join(f"{NAMES[q % 12]}{q // 12 - 1}@{a:g}:{n:g}" for a, q, n in ns)[:420])
    staff = dict(tune="vn", inner="va", chords="vc", bass="cb")
    size = round(((32 + 2 + 60) * 60 / BPM + 3) * SR)
    second = 34  # beats: once without the inner line, a breath, again with it

    def play(k):
        ns = [(a, q, n) for a, q, n in parts[k] if a < 32 and k != "inner"] + [(a + second, q, n) for a, q, n in parts[k]]
        notes = [replace(model, onset=F(a), name=NAMES[q % 12] + str(q // 12 - 1), dur=F(min(n, 32 - a) if a < 32 else n), staff=staff[k],
                         vel=62, at=None, secs=None) for a, q, n in ns]
        return k, pad_to(muse.ride(muse.play(notes, BPM, "4/4", staff[k]), notes, BPM), size)[:size]

    with ThreadPoolExecutor(4) as pool:
        x = dict(pool.map(play, parts))
    x = {k: y * 10 ** ((LEVELS[k] - lufs(y)) / 20) for k, y in x.items()}
    wet = plate_shares(x, decay_s=2.6, predelay_ms=30, hp_hz=200)
    y = sum(x.values()) + 0.3 * sum(w[:size] for w in wet.values())
    y *= np.minimum(1, np.arange(size)[::-1] / (2 * SR))[:, None]
    y = match_lufs(y, -20)
    y *= min(1, 10 ** (-1 / 20) / abs(y).max())
    write_wav(RENDERS / OUT / "yearning-gershwin.wav", y, norm=False)
    print(f"{size / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}")
