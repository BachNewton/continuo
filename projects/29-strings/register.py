"""All four string sections on Muse Strings: each climbing its whole range, and all four
together, with and without a synth voice inside them (continuo/hybrid.py).

    .venv\\Scripts\\python projects\\29-strings\\register.py
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from continuo import SR, muse
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import db_to_gain, lufs, match_lufs, mixdown, plate, pad_to
from continuo.score import Piece, trim_tail
from continuo.shorthand import phrase

OUT = Path(__file__).resolve().parents[2] / "renders" / "29-strings"

# A minor, bottom to top; ranges measured: violins G3-E7, violas C3-C6, cellos C2-E6, basses C1-C4
CLIMB = {"vn": ("violins", "g3", 27), "va": ("violas", "c3", 22),
         "vc": ("cellos", "c2", 29), "cb": ("basses", "c1", 22)}
CLIMB_BPM = 100

TOGETHER_BPM = 66
TOGETHER = """
4/4
chords  | C#m            | A              | F#m            | D              | G#7            | C#m      |
vn mp < | c#5h.     d#5q | e5h.      c#5q | a5h.      g#5q | f f#5h    a5h  | mf g#5h.  a5q  | mp g#5w  |
va mp < | e4w            | c#4h      e4h  | f#4h      a4h  | f a4h     f#4h | mf d#4h   b#3h | mp c#4w  |
vc mp < | g#3w           | a3w            | c#4h      a3h  | f a3h     f#3h | mf d#3h   f#3h | mp e3w   |
cb mp < | c#2w           | a1w            | f#1w           | f d2w          | mf g#1w        | mp c#1w  |
"""

LIFT = {"vn": 4, "va": 1}  # dB: the tune over the cellos

BLENDS = {"1-strings": "strings", "2-warmed": "warmed", "3-half-synth": "half", "4-mostly-synth": "mostly"}


def climb(st):
    _, low, count = CLIMB[st]
    letters, octave = "abcdefg", int(low[-1])
    i = letters.index(low[0])
    p = Piece(st, bpm=CLIMB_BPM, key_sharps=0)
    for k in range(count):
        name = letters[i % 7]
        p.add(k, f"{name}{octave}", 82, 1 if k < count - 1 else 3, staff=st)
        i += 1
        if letters[i % 7] == "c":
            octave += 1
    return p


def together():
    p = Piece("together", bpm=TOGETHER_BPM)
    phrase(TOGETHER).to(p)
    return p


def finish(x, send=0.18):
    wet = plate(x, decay_s=2.6, predelay_ms=30, hp_hz=200)
    return trim_tail(pad_to(x, len(wet)) + send * wet[:, :2])


def main():
    ens = together()
    jobs = [("climb", st, climb(st).notes, CLIMB_BPM) for st in CLIMB]
    jobs += [("all", st, [n for n in ens.notes if n.staff == st], TOGETHER_BPM) for st in CLIMB]
    with ThreadPoolExecutor(4) as pool:
        audio = list(pool.map(lambda j: muse.play(j[2], j[3], staff=j[1]), jobs))
    for (kind, st, notes, bpm), x in zip(jobs, audio):
        if kind == "climb":
            takes = [match_lufs(finish(muse.section(x, notes, bpm, st, BLENDS[b])), -20)
                     for b in ("1-strings", "3-half-synth")]
            gap = np.zeros((int(0.8 * SR), 2))
            report(write_wav(OUT / f"range-{CLIMB[st][0]}.wav", np.concatenate([takes[0], gap, takes[1]]), norm=False))
    for name, blend in BLENDS.items():
        parts = [muse.section(x, notes, bpm, st, blend) * db_to_gain(LIFT.get(st, 0)) for (kind, st, notes, bpm), x in zip(jobs, audio) if kind == "all"]
        x = match_lufs(finish(mixdown(*parts)), -20)
        report(write_wav(OUT / f"together-{name}.wav", x, norm=False))
        print("   sections, LUFS:", [round(lufs(p), 1) for p in parts])
    for name, blend in (("5-evened", "strings"), ("6-evened-half-synth", "half")):  # as pieces get them
        p = together()
        p.gains = {"vn": 0.8, "va": 0.28, "vc": 0.5, "cb": 1.26}  # the balance above
        x = match_lufs(finish(mixdown(*muse.use(p, blend).stems().values())), -20)
        report(write_wav(OUT / f"together-{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
