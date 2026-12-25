"""Three ways from bar 22 to bar 25 of Kyle's 15a, on piano alone: bars 21 to 26, his tune unchanged.

Kyle: "Getting from measure 22 to measure 25 is a mess. Those chords do not work." A7/C# wants to
go to D; F#m11 ignored it, and D9sus then undid its C# before anything had settled.

    A  home by step      the C# rises to D as it wants to, then the bass walks down D C B
    B  through the minor  B minor instead of D, then A minor 7 and D9: the plainest road to G
    C  sinking           the bass slides C# C C B, by way of a borrowed C minor

    .venv\\Scripts\\python projects\\27-howto-music\\bars_22_25.py
"""
import numpy as np

import motifs as m
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS, Piece, save_solos
from taking_turns import soft_piano

FIRST, LAST = 21, 26
PATHS = {  # bar: one chord, or two of half a bar
    "A-home-by-step": {23: [("Dadd9", "d2 f#3 a3 e4")], 24: [("D7/C", "c2 f#3 a3 d4")]},
    "B-through-the-minor": {23: [("Bm7", "b1 f#3 a3 d4")], 24: [("Am7", "a1 g3 c4 e4"), ("D9", "d2 f#3 c4 e4")]},
    "C-sinking": {23: [("D9/C", "c2 f#3 a3 e4")], 24: [("Cm6", "c2 g3 a3 eb4")]},
}


def play(name, path):
    p = Piece(f"Bars 21 to 26, {name.replace('-', ' ')}", bpm=m.BPM, key_sharps=1)
    put = lambda t, key, n, st: p.add(t, key, 50, n, staff=st, at=m.LEAD + float(t) * m.beat, secs=float(n) * m.beat + 0.08)
    for bar in range(FIRST, LAST + 1):
        chords = path.get(bar, [(m.symbols[bar], " ".join(m.spelled(bar)))])
        for i, (symbol, keys) in enumerate(chords):
            t = (bar - FIRST) * 4 + 2 * i
            p.chord(t, symbol)
            for key in keys.split():
                put(t, key, 4 // len(chords), "lh")
            print("  ", bar, f"{symbol:8}", keys)
    for at, key, n in m.his["harp"]:
        if (FIRST - 1) * 4 <= at < LAST * 4:
            put(at - (FIRST - 1) * 4, key, n, "rh")
    size = int((m.LEAD + (LAST - FIRST + 1) * 4 * m.beat + 1.5) * SR)
    rh, lh = (pad_to(soft_piano([n for n in p.notes if n.staff == h], m.BPM), size)[:size] for h in ("rh", "lh"))
    x = rh + lh * 10 ** ((lufs(rh) + m.LEFT - lufs(lh)) / 20)
    x[-SR:] *= np.linspace(1, 0, SR)[:, None] ** 2
    x = match_lufs(x, -20)
    out = f"15a-bars-22-25-{name}"
    write_wav(RENDERS / m.OUT / f"{out}.wav", x, norm=False)
    p.played = {"piano": ["Muse Soft Piano"]}
    save_solos(f"{m.OUT}/{out}", {"piano": x})
    p.save_score(f"{m.OUT}/{out}")
    rubs = sorted({(int(a.onset // 4) + FIRST, a.name, b.name) for a in p.notes for b in p.notes
                   if abs(midi(a.name) - midi(b.name)) in (1, 13) and midi(a.name) < midi(b.name)
                   and a.onset < b.onset + b.dur and b.onset < a.onset + a.dur})
    print(f"{out}: {size / SR:.1f} s, peak {20 * np.log10(abs(x).max()):.1f} dB, half steps: {rubs}")


for name, path in PATHS.items():
    play(name, path)
