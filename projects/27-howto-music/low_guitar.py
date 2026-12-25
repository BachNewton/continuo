"""A guitar on its low strings in the full arrangement. Kyle: "I still think this piece needs guitar. It's just I haven't
found a guitar that I like. Maybe some of the guitars are okay with some of the lower strings."

Bars 1 to 5, E2 to B3 only. The guitar plays his left hand note for note, an octave up where the guitar has no string
for it. (A first try wrote the figure a triplet early against his: "completely off the beat".) Every attack is measured
and put on the beat. The piano keeps his tune and the bass. Pianobook's guitars may only be used mixed.

    guitar-low-only-the-guitar-louder    against the first try, nothing else moves: the kick's level is set without the guitar

    .venv\\Scripts\\python projects\\27-howto-music\\low_guitar.py
"""
from fractions import Fraction as F

import numpy as np

import cradle_orbit as co
import full_15a as f
import real_kick
import taking_turns as tt
from continuo import SR, muse, muse_guitar
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS, by_staff, plate_shares
from cradle_orbit import LEVEL, STRINGS, Loop
from sketches import OUT
from tremolo_pizz import BEAT, cut

BARS = 5
GUITARS = {"only-the-guitar-louder": "Acoustic Nylon"}  # the one that works; Crafter, MDM and the clean electric "suck"
UNDER = 3  # LU against the piano; at -3 he could "barely hear what it's doing"


def attack(x):
    """Seconds until a pluck first comes within 6 dB of its attack's peak (3 ms power)."""
    head = np.convolve((x[:SR // 2] ** 2).mean(axis=1), np.ones(144) / 144, "same")
    return int(np.argmax(head > head.max() * 0.25)) / SR


def played(notes, sound):
    p = Loop("", bpm=64)
    for at, k, vel, secs, start in notes:
        p.add(at, k, vel, F(1, 2), staff="gtr", art=sound if sound in ("crafter", "mdm") else "sus", at=start, secs=secs)
    if sound in ("crafter", "mdm"):
        return by_staff(p.stems())["gtr"]
    x = muse_guitar.play(p.notes, 64, sound=sound)
    return np.pad(x, ((round(Loop.LEAD * SR), 0), (0, 0)))


def his_left_hand():
    """[his notes in each bar as (beat, name)], none below the guitar's low E."""
    s, _ = f.compose()
    up = lambda k: k if midi(k) >= 40 else k[:-1] + str(int(k[-1]) + 1)
    return [[(at - b * 4, up(k)) for at, k, _ in sorted(s.bass + s.chords) if b * 4 <= at < b * 4 + 4] for b in range(BARS)]


def guitar(sound):
    """The recordings speak at different times, so each note is played alone and moved by itself to the beat."""
    size, out, off, ones = round((BARS * 4 * BEAT + 5) * SR), None, [], {}
    for bar, row in enumerate(his_left_hand()):
        assert len(row) == 12 and all(40 <= midi(k) <= 59 for _, k in row), row
        for i, (at, k) in enumerate(row):
            beat, again = bar * 4 + float(at), next((q for q, j in row[i + 1:] if j == k), F(4))
            key = (k, again - at)
            if key not in ones:
                x = played([(F(0), k, 42, float(again - at) * BEAT + 0.03, 0.1)], sound)
                ones[key] = x, attack(x)
            x, late = ones[key]
            off.append(round(1000 * late))
            a = round((Loop.LEAD + beat * BEAT - late) * SR)
            out = np.zeros((size, 2)) if out is None else out
            x = x[max(0, -a):][:size - max(a, 0)]
            out[max(a, 0):max(a, 0) + len(x)] += x * (1 if i == 0 else 0.75)
    print(sound, "spoke at", sorted(set(off)), "ms, now all on the beat")
    return out


if __name__ == "__main__":
    s, p = f.compose()
    notes = cut(p, 1, BARS)
    size = round((BARS * 4 * BEAT + 3) * SR)
    fit = lambda x: pad_to(x, size)[:size]
    piano = {"rh": fit(tt.soft_piano([n for n in notes if n.staff == "rh"], 64)) * 10 ** (f.RIGHT / 20),
             "lh": fit(tt.soft_piano([n for n in notes if n.staff == "lh" and n.onset % 4 == 0], 64))}
    level = lufs(sum(piano.values()))
    base = dict(piano)
    for st in STRINGS:
        mine = [n for n in notes if n.staff == st]
        x = fit(muse.ride(muse.play(mine, 64, "4/4", st), mine, 64)[int(0.02 * SR):])
        base[st] = x * 10 ** ((level + LEVEL[st] - lufs(x)) / 20)
    hits = [(p.when(at), force, second) for at, force, second in p.hits if at < BARS * 4]
    kick = real_kick.played("pedal", hits, size)
    for name, sound in GUITARS.items():
        g = fit(guitar(sound))
        parts = base | {"gtr": g * 10 ** ((level + UNDER - lufs(g)) / 20)}
        wet = plate_shares(parts, decay_s=2.6, predelay_ms=30, hp_hz=200)
        parts = {k: x + 0.26 * wet[k][:size] for k, x in parts.items()}
        music, others = sum(parts.values()), sum(x for k, x in parts.items() if k != "gtr")
        fade = (np.minimum(1, np.arange(size)[::-1] / (2 * SR)) * np.minimum(1, np.arange(size) / 96))[:, None]
        x = match_lufs((music + kick * 10 ** ((real_kick.felt(others) - real_kick.felt(kick)) / 20)) * fade, -20)
        x = x * min(1, 10 ** (-1 / 20) / abs(x).max())
        write_wav(RENDERS / OUT / f"guitar-low-{name}.wav", x, norm=False)
        m = g.mean(axis=1)
        spec, hz = np.abs(np.fft.rfft(m)) ** 2, np.fft.rfftfreq(len(m), 1 / SR)
        near = [round(1200 * np.log2(hz[(b := (hz > q * 2 ** (-.5 / 12)) & (hz < q * 2 ** (.5 / 12)))][spec[b].argmax()] / q)) for q in (98.0, 146.83, 196.0)]
        print(f"{name}: {size / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f}; over 2 kHz {10 * np.log10(spec[hz > 2000].sum() / spec.sum()):.0f} dB; cents off at G2 D3 G3: {near}", flush=True)
