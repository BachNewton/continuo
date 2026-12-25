"""Plays a short score as the file stands now, Kyle's edits included, and shows it in the Score window.

    .venv\\Scripts\\python projects\\27-howto-music\\short_play.py 15a-short-score-1

The melody and the piano are Muse's Soft Piano, the strings our own steady tone (held_tone.py), the heartbeat a recorded kick pedal. The four are
kept apart for the window's solo. Every short score goes in one folder of the window's list, FOLDER, by the
name it has in SHELF: "I'm struggling to find all these things in the app and listen to them." Only
the ones Kyle should consider belong there; take an old version out when a new one replaces it. Pedalled bars ring until the bar ends.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

import held_tone
import real_kick
import taking_turns as tt
from continuo import SR, short_score
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.muse import MUSESCORE
from continuo.sampler import midi
from continuo.score import RENDERS, SCORES
from continuo.short_score import read
from cradle_orbit import Loop

VEL = dict(melody=58, added=42, chords=38, bass=46)
FOLDER = "Short scores for Kyle"
SHELF = {"15a-short-score-4": "1 - 15a",
         "15a-dream-short-score-8": "2 - 15a with the dream (falling fifths)",
         "15a-dream-short-score-9": "3 - 15a with the dream (through F)",
         "21a-short-score-4": "4 - 21a the long visit"}
# Kyle is "trying to hear everything about equal so I can harmonize": each part against the piano's left and right hand
HELD, DRUM = -1, 0  # LU for the held tone; dB for the drum's thump against the piano's loudest moment, as the ear weighs them


class Sketch(Loop):
    LEAD = 0  # the Score window counts from the first beat


def sounds(s):
    """A Short as (mix, {part: as loud as it is in the mix}, how many piano notes, thumps)."""
    beat = 60 / s.bpm
    p = Sketch(s.title, bpm=s.bpm)
    for part, vel in VEL.items():
        rows = getattr(s, part)
        for at, k, n in rows:
            end = at + n
            if int(at // 4) + 1 in s.pedal:
                end = max(end, (at // 4 + 1) * 4)
                if part == "melody":  # until the tune moves on a step
                    end = min([end] + [max(t, at + n) for t, q, _ in rows if at < t < end and abs(midi(q) - midi(k)) <= 2])
            again = [t for q in VEL for t, j, _ in getattr(s, q) if j == k and at < t < end]
            p.play(at, k, vel - (0 if at % 4 == 0 else 4), n, until=min([end] + again), staff={"melody": "tune", "added": "rh"}.get(part, "lh"))
    size = round((s.bars * 4 * beat + 3) * SR)
    fade = np.minimum(1, np.arange(size)[::-1] / SR)[:, None]
    pianos = {name: pad_to(tt.soft_piano(notes, s.bpm), size)[:size] * fade
              for name, notes in (("Melody", [n for n in p.notes if n.staff == "tune"]), ("Piano", [n for n in p.notes if n.staff != "tune"])) if notes}
    if "Melody" in pianos and "Piano" in pianos:
        pianos["Melody"] = pianos["Melody"] * 10 ** ((lufs(pianos["Piano"]) - lufs(pianos["Melody"])) / 20)
    piano = pianos.get("Piano", sum(pianos.values()))
    hits = sorted({at for at, _, _ in s.drum})
    thumps = [(float(t) * beat, 0.8 if i and t - hits[i - 1] <= 0.5 else 1.0, bool(i and t - hits[i - 1] <= 0.5)) for i, t in enumerate(hits)]
    parts = dict(pianos)
    strings = s.violins + s.violas + s.cellos + s.basses
    if strings:
        tone = held_tone.held(strings, beat, size, short_score.HELD)
        parts["Strings"] = tone * 10 ** ((lufs(piano) + HELD - lufs(tone)) / 20)
    if thumps:
        d = real_kick.played("pedal", thumps, size)
        parts["Heartbeat"] = d * 10 ** ((real_kick.felt(piano) + DRUM - real_kick.felt(d)) / 20)
    parts = {k: y * np.minimum(1, np.arange(size) / 96)[:, None] for k, y in parts.items()}  # 2 ms, against a click
    mix = sum(parts.values())
    x = match_lufs(mix, -20)
    x *= min(1, 10 ** (-1 / 20) / abs(x).max())
    gain = np.sum(x * mix) / np.sum(mix ** 2)
    return x, {k: y * gain for k, y in parts.items()}, len(p.notes), len(hits)


def hear(name):
    file = Path(__file__).parent / "scores" / f"{name}.mscz"
    s = read(file)
    x, parts, notes, thumps = sounds(s)
    shown = SHELF[name]
    folder = RENDERS / FOLDER / f"{shown}.parts"
    folder.mkdir(parents=True, exist_ok=True)
    write_wav(RENDERS / FOLDER / f"{shown}.wav", x, norm=False)
    for k, y in parts.items():
        sf.write(folder / f"{k}.flac", np.clip(y, -1, 1), SR, subtype="PCM_16")
    # the score last: the window jumps to it as soon as it appears
    made = folder / "score.musicxml"
    subprocess.run([str(MUSESCORE), "-o", str(made), str(file)], check=True, capture_output=True, timeout=300)
    made.replace(SCORES / f"{FOLDER}__{shown}.musicxml")
    print(f"{name}: {s.bars} bars, {len(x) / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB, {notes} piano notes, {thumps} thumps")


if __name__ == "__main__":
    hear(sys.argv[1])
