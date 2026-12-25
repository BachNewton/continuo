"""More of 14-five-against-three, on the piano with the pedal: its tempo, its even eighths, its
fives low on the left and threes high on the right, its echo. Each chord lasts four bars and both
patterns start over with it. Two-minute loops.

    18a-same-chords   14's four chords four times; a note or two of the patterns changes each time
    18b-new-chords    the same, but the middle leaves for other chords and comes back
    18c-climbing      14's four chords; the threes climb the best part of an octave and come back
    18d-never-lands   the same patterns on chords that float: F# in every chord, no dominant, no home

The pedal stays down through each chord, and the bass rings a beat into the next one
unless the next bass is a half step away.

    .venv\\Scripts\\python projects\\27-howto-music\\more_of_14.py 18a [soft dream upright piano suitcase wurly salamander]
    .venv\\Scripts\\python projects\\27-howto-music\\more_of_14.py compare [the same]    one passage, 28 s
"""
import sys
from fractions import Fraction as F

import numpy as np
from scipy.signal import butter, sosfiltfilt

from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS
from continuo.space import delay, room

from sketches import OUT, Quiet, clashes, for_a_voice

BPM = 138
FIRST = [("Dmaj9", "d3 a3 c#4 e4 a3", None), ("Bm11", "b2 f#3 a3 d4 f#3", "e4 a4 d5"),
         ("Gmaj9", "g2 d3 b3 d4 a3", "f#4 a4 b4"), ("A13sus", "a2 e3 g3 d4 e3", "f#4 b4 e5")]  # 14 itself
AGAIN = [("Dmaj9", "d3 a3 c#4 e4 a3", "f#4 a4 c#5"), ("Bm11", "b2 f#3 a3 d4 f#3", "e4 a4 d5"),
         ("Gmaj9", "g2 d3 b3 d4 a3", "f#4 a4 d5"), ("A13sus", "a2 e3 g3 d4 e3", "f#4 b4 e5")]
LAST = [("Dmaj9", "d3 a3 c#4 e4 a3", "a4 f#4 c#5"), ("Bm11", "b2 f#3 a3 d4 f#3", "a4 e4 d5"),
        ("Gmaj9", "g2 d3 b3 d4 a3", "f#4 a4 b4"), ("A13sus", "a2 e3 g3 d4 e3", None)]  # as it began: one hand
PIECES = {
    "18a-same-chords": FIRST + AGAIN + [
        ("Dmaj9", "d3 a3 e4 c#4 a3", "f#4 c#5 e5"), ("Bm11", "b2 f#3 d4 a3 f#3", "a4 d5 e5"),
        ("Gmaj9", "g2 d3 d4 b3 a3", "f#4 b4 d5"), ("A13sus", "a2 e3 d4 g3 e3", "f#4 b4 e5")] + LAST,
    "18b-new-chords": FIRST + [
        ("F#m11", "f#2 c#3 a3 e4 c#3", "b4 c#5 e5"), ("Bm9", "b2 f#3 a3 d4 f#3", "f#4 a4 c#5"),
        ("Em11", "e2 b2 g3 d4 b3", "f#4 a4 d5"), ("A13sus", "a2 e3 g3 d4 e3", "f#4 b4 e5"),
        ("Bbmaj9", "bb2 f3 a3 d4 f3", "f4 a4 c5"), ("Gm11", "g2 d3 bb3 d4 f3", "f4 a4 c5"),
        ("Ebmaj9", "eb3 bb3 d4 g3 bb3", "f4 bb4 d5"), ("A13sus", "a2 e3 g3 d4 e3", "e4 b4 d5")] + LAST,
    "18c-climbing": FIRST + [
        ("Dmaj9", "d3 a3 c#4 e4 a3", "a4 c#5 e5"), ("Bm11", "b2 f#3 a3 d4 f#3", "a4 d5 e5"),
        ("Gmaj9", "g2 d3 b3 d4 a3", "b4 d5 f#5"), ("A13sus", "a2 e3 g3 d4 e3", "b4 e5 f#5"),
        ("Dmaj9", "d3 a3 c#4 e4 a3", "c#5 e5 a5"), ("Bm11", "b2 f#3 a3 d4 f#3", "d5 e5 a5"),
        ("Gmaj9", "g2 d3 b3 d4 a3", "b4 d5 a5"), ("A13sus", "a2 e3 g3 d4 e3", "b4 e5 f#5")] + LAST,
    "18d-never-lands": [
        ("Bm(add9)", "b2 f#3 d4 c#5 f#3", None), ("Dadd9/F#", "f#2 d3 a3 e4 d3", "f#4 a4 d5"),
        ("Gmaj9", "g2 d3 b3 d4 a3", "f#4 a4 b4"), ("Em9", "e2 b2 g3 d4 b3", "f#4 b4 d5"),
        ("Bm(add9)", "b2 f#3 b3 d4 f#3", "f#4 b4 c#5"), ("A69/C#", "c#3 a3 b3 e4 a3", "f#4 b4 e5"),
        ("Dmaj9", "d3 a3 c#4 e4 a3", "f#4 a4 c#5"), ("Em9", "e2 b2 g3 d4 b3", "f#4 b4 d5"),
        ("D#m9", "d#3 a#3 c#4 f#4 a#3", "a#4 c#5 f5"), ("Bmaj9", "b2 f#3 a#3 d#4 f#3", "f#4 a#4 c#5"),
        ("G#m11", "g#2 d#3 b3 c#4 d#3", "f#4 b4 c#5"), ("Emaj9", "e2 b2 g#3 d#4 b3", "f#4 b4 d#5"),
        ("Gmaj9", "g2 d3 b3 d4 a3", "f#4 b4 d5"), ("Dadd9/F#", "f#2 d3 a3 e4 d3", "f#4 a4 d5"),
        ("Em9", "e2 b2 g3 d4 b3", "f#4 a4 b4"), ("A69", "a2 e3 b3 f#4 e3", None)],
}
PIECES["compare"] = PIECES["18c-climbing"][2:6]
PIANOS = {"soft": "Soft Piano", "dream": "Dream Piano", "upright": "Upright Piano", "piano": "Piano",
          "suitcase": "Suitcase Piano", "wurly": "Wurly 200A", "salamander": None}
BASS = {"compare", "18b-new-chords", "18c-climbing"}  # from the second time round, a soft octave under each chord


def hand(name, which, seed=11):
    """One hand's pattern as a piece of its own: 1 the fives, 2 the threes, 0 both."""
    p = Quiet(name[4:].replace("-", " ").capitalize(), bpm=BPM, key_sharps=2, seed=seed)
    for i, (chord, five, three) in enumerate(PIECES[name]):
        t = i * 16
        p.chord(t, chord)
        p.pedals.append((p.when(t), p.when(t + 16) - 0.04))
        coming = midi(PIECES[name][(i + 1) % len(PIECES[name])][1].split()[0])
        for part, cell, touch in ((1, five, 46), (2, three, 41)):
            if not cell or which not in (0, part):
                continue
            keys = cell.split()
            for k in range(32):
                at = t + F(k, 2)
                key = keys[k % len(keys)]
                again = next((j for j in range(k + 1, 32) if keys[j % len(keys)] == key), None)
                end = t + F(again, 2) if again else t + 16 + (midi(key) <= 52 and abs(midi(key) - coming) != 1)  # E3 and below ring on
                p.play(at, key, touch + (5 if at % 4 == 0 and part == 2 else 0), F(1, 2), until=end,
                       staff="lh" if part == 1 else "rh")
        if which in (0, 1) and name in BASS and (name == "compare" or 4 <= i < 15):
            low = five.split()[0]
            deep = low[:-1] + str(int(low[-1]) - 1)
            if deep not in ("e1", "f#1"):
                p.play(t, deep, 40, 4, until=t + 17, staff="lh")
    p.resonance = 1.0
    return p


def sound(p, piano):
    """The hand on one of Muse's pianos (PIANOS), or on ours."""
    if piano == "salamander":
        return sum(p.stems().values())
    muse.BAND["piano"] = (*muse.BAND["piano"][:2], f"Muse Keys/{PIANOS[piano]}")
    muse.CACHE = RENDERS / ".muse" / piano  # muse.piano's own cache doesn't know which piano it was
    x = muse.piano(p.notes, BPM, touch="pp" if piano == "soft" else None)
    return unhissed(x) if piano == "soft" else x


def unhissed(x, above=6000):
    """The Soft Piano played pp has nothing up here but the hiss of its recording, which every held
    note adds to and which outlasts the note. (At ppp the hiss is 11 dB louder: never use that.)"""
    return sosfiltfilt(butter(4, above, "low", fs=SR, output="sos"), x, axis=0)


def centred(x, above=600, width=0.3):
    """The Soft Piano's upper overtones ring mostly on the left: bring both sides closer together
    above `above` Hz. The sum of the two sides, and so the tone, stays as it is."""
    middle, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    side = side - (1 - width) * sosfiltfilt(butter(2, above, "high", fs=SR, output="sos"), side)
    return np.stack([middle + side, middle - side], axis=1)


def render(name, piano="salamander"):
    beats = len(PIECES[name]) * 16
    seconds = beats * 60 / BPM
    players = []
    for which, pan in ((1, (.95, .55)), (2, (.55, .95))):
        x = sound(hand(name, which), piano)
        if piano == "soft":  # recorded with its own left and right, so it isn't panned again
            x, pan = centred(x), (.8, .8)
        players.append(x * np.array(pan))
    n = max(map(len, players)) + 4 * SR
    x = sum(pad_to(y, n) for y in players)
    x = room(delay(x, 0.75 * 60 / BPM, feedback=0.45, mix=0.22), mix=0.25, rt60=2.5)
    start, size = int(0.19 * SR), int(round(seconds * SR))
    if name == "compare":
        write_wav(RENDERS / OUT / f"piano-{piano}.wav", match_lufs(x[start:start + size + 3 * SR], -20), norm=False)
        return
    loop, tail = x[start:start + size].copy(), x[start + size:]
    loop[:len(tail)] += tail  # what still rings at the end sounds over the beginning
    loop[-start:] += x[:start]  # and the first notes begin just before the end
    loop = match_lufs(loop, -20)
    name_out = f"{name}-{piano}"
    path = RENDERS / OUT / f"{name_out}.wav"
    write_wav(path, loop, norm=False)
    write_wav(path.with_name(f"{name_out}-join.wav"), np.concatenate([loop[-10 * SR:], loop[:10 * SR]]), norm=False)
    p = hand(name, 0)
    p.save_score(f"{OUT}/{name}")
    print(name, "clashes:", clashes(p), "step at the join", round(float(np.abs(loop[0] - loop[-1]).max()), 4))
    for_a_voice(path)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for name in PIECES:
        if name.split("-")[0] in wanted:
            for piano in [w for w in wanted if w in PIANOS] or ["soft"]:
                render(name, piano)
