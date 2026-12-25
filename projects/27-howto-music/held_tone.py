"""The tone for a short score's held line, made from scratch. Kyle on MuseScore's own (ocarina, warm pad,
synth): "None of them work. Too breathy. too slow of an attack with blurry, and then the synth tone is
way too harsh." So: nothing but steady harmonics of the note, no noise, no vibrato, no chorus; there within
a few hundredths of a second; and next to nothing above 1500 Hz. continuo/short_font.py has the tones and
makes them a sound MuseScore plays ("it has to be able to be played natively in MuseScore"); this is the
same in Python, for short_play.py.

    .venv\\Scripts\\python projects\\27-howto-music\\held_tone.py    bars 1 to 8 of 15a on each of TONES
"""
from dataclasses import replace

import numpy as np

from continuo import SR
from continuo.short_font import RELEASE, TONES
from continuo.sampler import midi



def held(notes, beat, size, kind):
    """`notes`: [(beat, name, beats)]. One tone each, steady until its written end."""
    levels, attack, settle, over = TONES[kind]
    out = np.zeros(size)
    for at, k, n in notes:
        a, long = round(float(at) * beat * SR), float(n) * beat
        t = np.arange(min(round((long + RELEASE) * SR), size - a)) / SR
        f = 440 * 2 ** ((midi(k) - 69) / 12)
        x = sum(10 ** (db / 20) * np.sin(2 * np.pi * f * h * t) for h, db in enumerate(levels, 1))
        shape = np.sin(np.pi / 2 * np.clip(t / attack, 0, 1)) ** 2 * np.cos(np.pi / 2 * np.clip((t - long) / RELEASE, 0, 1)) ** 2
        out[a:a + len(t)] += x * shape * 10 ** (settle * (1 - np.clip(t / over, 0, 1)) / 20)
    return out[:, None] * [1.0, 1.0]


if __name__ == "__main__":
    import short_15a
    import short_play
    from continuo.audio_io import write_wav
    from continuo.mix import lufs, match_lufs
    from continuo.score import RENDERS
    from continuo.short_score import read
    from sketches import OUT

    s = read(short_15a.file())
    first = lambda rows: [(at, k, min(n, 32 - at)) for at, k, n in rows if at < 32]
    s = replace(s, bars=8, drum=[], **{p: first(getattr(s, p)) for p in ("melody", "added", "chords", "bass", "held")})
    piano = short_play.sounds(replace(s, held=[]))[0]
    for i, kind in enumerate(TONES, 1):
        x = held(s.held, 60 / s.bpm, len(piano), kind)
        x *= 10 ** ((lufs(piano) - 4 - lufs(x)) / 20)
        write_wav(RENDERS / OUT / f"held-{i}-{kind.lower()}.wav", match_lufs(piano + x, -20), norm=False)
        one = held([(0, "g3", 8)], 1, 9 * SR, kind)[:, 0]
        e = np.sqrt(np.convolve(one ** 2, np.ones(480) / 480, "same"))
        level = lambda a, b: 20 * np.log10(np.sqrt(np.mean(one[round(a * SR):round(b * SR)] ** 2)))
        F, f = np.abs(np.fft.rfft(x[:, 0])) ** 2, np.fft.rfftfreq(len(x), 1 / SR)
        print(f"{kind:8} there after {np.argmax(e > e[SR // 10:SR].max() * 0.7) / SR * 1000:.0f} ms; first second {level(.1, 1):.1f}, last {level(7, 8):.1f} dB; "
              f"over 1500 Hz {10 * np.log10(F[f > 1500].sum() / F.sum()):.0f} dB; settles {max(TONES[kind][2], 0)} dB")
