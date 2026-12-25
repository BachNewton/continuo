"""Kyle's motifs from his 15a tune, one at a time on the Soft Piano, twice over: a single line with
nothing under it, then with a left hand holding each bar's chord, in the very notes the strings
hold there (the top violin note is left out where it only doubles a lower one).
The tune comes from his own MuseScore file. One clip each, and one score that holds them all.

    .venv\\Scripts\\python projects\\27-howto-music\\motifs.py [whole]

`whole` plays all of 15a this way instead (15a-piano-alone): the strings' chords held in the left
hand, and his whole tune, the piano's part and then the harp's, in the right.
"""
import sys

import numpy as np

import from_musescore
import kyles_tune
from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS, Piece, save_solos
from cradle_orbit import STRINGS
from kyles_tune import FILE
from sketches import OUT
from taking_turns import soft_piano

BPM, LEAD, TAIL = 64, 0.1, 1.6
MOTIFS = [("1-one-note-changes", "rh", 9, 10), ("2-five-notes", "rh", 11, 11), ("3-climb", "rh", 12, 12), ("4-rocking", "rh", 14, 14),
          ("5-up-and-fall", "harp", 19, 19), ("6-long-notes", "harp", 20, 22), ("7-leap-and-push", "harp", 30, 30), ("8-octave", "harp", 31, 31)]

LEFT = -4  # dB: the left hand against the tune
his, beat, piece = from_musescore.parts(FILE), 60 / BPM, kyles_tune.compose()
symbols = {int(b // 4) + 1: name for b, name, *_ in piece.labels if b % 4 == 0}


def spelled(bar, half=0):
    """The strings' notes on the first beat of a bar (or of its second half), low to high."""
    t = (bar - 1) * 4 + 2 * half
    held = sorted({n.name for n in piece.notes if n.staff in STRINGS and n.onset <= t < n.onset + n.dur}, key=midi)
    return held[:-1] if midi(held[-1]) % 12 in {midi(k) % 12 for k in held[:-1]} else held


def render(title, out, clip, chords):
    p, start = Piece(title, bpm=BPM, key_sharps=1), 0
    put = lambda t, keys, vel, n, staff: p.add(t, keys, vel, n, staff=staff, at=LEAD + float(t) * beat, secs=float(n) * beat + 0.08)
    for name, staff, first, last in MOTIFS:
        for bar in range(first, last + 1):
            number = f"{name[0]}. bar {first}" + (f"-{last}" if last > first else "") if bar == first else ""
            p.chord(start + (bar - first) * 4, "   ".join(filter(None, [number, symbols[bar] if chords else ""])) or " ")
            if chords:
                put(start + (bar - first) * 4, spelled(bar), 50, 4, "lh")
        for at, key, n in his[staff]:
            if (first - 1) * 4 <= at < last * 4:
                put(start + at - (first - 1) * 4, key, 50, n, "rh")
        start += (last - first + 2) * 4  # an empty bar after each
    size = int((LEAD + start * beat) * SR)
    hands = [pad_to(soft_piano([n for n in p.notes if n.staff == h], BPM), size)[:size] for h in ("rh", "lh")[:1 + chords]]
    x = hands[0]
    if chords:
        x = x + hands[1] * 10 ** ((lufs(hands[0]) + LEFT - lufs(hands[1])) / 20)
    x = match_lufs(x, -20)
    write_wav(RENDERS / OUT / f"{out}.wav", x, norm=False)
    p.played = {"piano": ["Muse Soft Piano"]}
    save_solos(f"{OUT}/{out}", {"piano": x})
    p.save_score(f"{OUT}/{out}")
    start = 0
    for name, staff, first, last in MOTIFS:
        long = (last - first + 1) * 4
        y = x[int(start * beat * SR):][:int((LEAD + long * beat + TAIL) * SR)].copy()
        y[-SR:] *= np.linspace(1, 0, SR)[:, None] ** 2
        write_wav(RENDERS / OUT / f"{clip}-{name}.wav", y, norm=False)
        now = [n for n in p.notes if start <= n.onset < start + long]
        print(f"{clip}-{name:20} {len(y) / SR:4.1f} s, peak {20 * np.log10(abs(y).max()):5.1f} dB |", *(n.name for n in now if n.staff == "rh"),
              "|", *(symbols[b] + ": " + " ".join(spelled(b)) + ";" for b in range(first, last + 1) if chords))
        start += long + 4


def whole():
    p = Piece("The long way round, piano alone", bpm=BPM, key_sharps=1)
    put = lambda t, key, n, staff: p.add(t, key, 50, n, staff=staff, at=LEAD + float(t) * beat, secs=float(n) * beat + 0.08)
    names = {b: name for b, name, *_ in piece.labels}
    for bar in range(1, 33):
        halves = [0] if spelled(bar) == spelled(bar, 1) else [0, 1]
        for h in halves:
            t = (bar - 1) * 4 + 2 * h
            p.chord(t, names[t])
            for key in spelled(bar, h):  # a note up among the tune's goes down an octave
                put(t, key if midi(key) <= midi("g4") else f"{key[:-1]}{int(key[-1]) - 1}", 4 // len(halves), "lh")
    for staff, first, last in (("rh", 1, 15), ("harp", 16, 32)):
        for at, key, n in his[staff]:
            if (first - 1) * 4 <= at < last * 4:
                put(at, key, n, "rh")
    size = int((LEAD + 128 * beat + 3) * SR)
    rh, lh = (pad_to(soft_piano([n for n in p.notes if n.staff == h], BPM), size)[:size] for h in ("rh", "lh"))
    x = rh + lh * 10 ** ((lufs(rh) + LEFT - lufs(lh)) / 20)
    x[-2 * SR:] *= np.linspace(1, 0, 2 * SR)[:, None] ** 2
    x = match_lufs(x, -20)
    write_wav(RENDERS / OUT / "15a-piano-alone.wav", x, norm=False)
    p.played = {"piano": ["Muse Soft Piano"]}
    save_solos(f"{OUT}/15a-piano-alone", {"piano": x})
    p.save_score(f"{OUT}/15a-piano-alone")
    print(f"15a-piano-alone: {size / SR:.1f} s, peak {20 * np.log10(abs(x).max()):.1f} dB")
    for bar in range(1, 33):
        now = [n for n in p.notes if n.onset // 4 == bar - 1]
        print(f"  {bar:2} {names[(bar - 1) * 4]:9}", *(n.name for n in now if n.staff == "lh"), "|", *(f"{n.name}:{n.dur}" for n in now if n.staff == "rh"))


if __name__ == "__main__":
    if "whole" in sys.argv:
        whole()
    else:
        render("Kyle's motifs", "15a-motifs", "motif", False)
        render("Kyle's motifs, with the strings' chords", "15a-motifs-chords", "motif-chords", True)
