"""The short scores' own sounds as a SoundFont, which MuseScore loads like its own and `write` in
short_score.py asks for by name:

    Round, Clear, Touched   the held line's tones: one looped wave of steady harmonics, so it holds for ever
    Kick                    a rock kit's kick pedal, a soft stroke (Naked Drums, Wilkinson Audio, CC-BY 4.0: credit it),
                            the same on every key. MuseScore's own bass drum is an orchestra's: "more like a timpani"

    .venv\\Scripts\\python -m continuo.short_font    writes it to Documents/MuseScore4/SoundFonts

MuseScore finds it the next time it starts.
"""
import math
import struct
from pathlib import Path

import numpy as np

NAME = "Short Score"
FOLDER = Path.home() / "Documents/MuseScore4/SoundFonts"
RATE, CYCLES, LENGTH = 48000, 17, 3119  # 17 whole cycles of middle C in 3119 samples, to 0.02 of a cent
# preset: the harmonics in dB, the attack in seconds, how far (dB) it settles and in how long (s)
TONES = {"Round": ((0, -24, -34), 0.03, 0, 1), "Clear": ((0, -11, -19, -30, -36), 0.02, 0, 1), "Touched": ((0, -11, -19, -30, -36), 0.008, 6, 0.5)}
RELEASE = 0.15
PRESETS = [*TONES, "Kick"]


def wave(levels):
    t = np.arange(LENGTH) * CYCLES / LENGTH
    x = sum(10 ** (db / 20) * np.sin(2 * np.pi * h * t) for h, db in enumerate(levels, 1))
    return x / abs(x).max() * 0.5


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def kick():
    """One soft stroke in mono, from its first moment, faded out by the time the drum has died away."""
    from .kit import PIECES, _gain, _layer, _matches, _sample

    key, layers = PIECES["kick"]
    x = np.zeros((RATE, 2))
    for mic, level in (("direct", 1.0), ("overhead", 0.5), ("room", 0.6)):
        for name in layers[mic]:
            for r in _layer(name):
                if _matches(r, key, 36, 0) and r["_path"] is not None:
                    y = _sample(r["_path"])[:RATE] * _gain(r, 36) * level
                    x[: len(y)] += y
    x = x.mean(axis=1)
    x = x[max(0, np.argmax(abs(x) > abs(x).max() * 0.05) - 96):][: int(0.8 * RATE)]
    return x * np.clip((len(x) - np.arange(len(x))) / (0.2 * RATE), 0, 1) / abs(x).max() * 0.95


def font():
    listed = lambda kind, *chunks: chunk(b"LIST", kind + b"".join(chunks))
    text = lambda s, n=20: s.encode()[: n - 1].ljust(n, b"\0")
    cents = lambda s: round(1200 * math.log2(s))
    pcm, phdr, pbag, pgen, inst, ibag, igen, shdr = (b"" for _ in range(8))
    gens = 0
    for i, name in enumerate(PRESETS):
        start = len(pcm) // 2
        if name == "Kick":
            x = kick()
            shdr += text(name) + struct.pack("<IIIIIBbHH", start, start + len(x), start, start + len(x), RATE, 60, 0, 0, 1)
            mine = [(38, cents(2)), (54, 0), (56, 0), (53, i)]  # rings on after the note, no loop, one pitch, sample
        else:
            levels, attack, settle, over = TONES[name]
            x = np.concatenate([wave(levels)] * 3)
            shdr += text(name) + struct.pack("<IIIIIBbHH", start, start + len(x), start + LENGTH, start + 2 * LENGTH, RATE, 60, 0, 0, 1)
            mine = [(34, cents(attack)), (36, cents(over * 100 / (settle or 100))), (37, settle * 10), (38, cents(RELEASE)), (54, 1), (53, i)]  # envelope, loop, sample
        x = np.concatenate([x, np.zeros(46)])
        pcm += (x * 32767).round().astype("<i2").tobytes()
        phdr += text(name) + struct.pack("<HHHIII", i, 0, i, 0, 0, 0)
        pbag += struct.pack("<HH", i, 0)
        pgen += struct.pack("<HH", 41, i)  # the instrument
        inst += text(name) + struct.pack("<H", i)
        ibag += struct.pack("<HH", gens, 0)
        igen += b"".join(struct.pack("<Hh", *g) for g in mine)
        gens += len(mine)
    n = len(PRESETS)
    phdr += text("EOP") + struct.pack("<HHHIII", 0, 0, n, 0, 0, 0)
    pbag += struct.pack("<HH", n, 0)
    pgen += bytes(4)
    inst += text("EOI") + struct.pack("<H", n)
    ibag += struct.pack("<HH", gens, 0)
    igen += bytes(4)
    shdr += text("EOS") + bytes(26)
    body = (listed(b"INFO", chunk(b"ifil", struct.pack("<HH", 2, 1)), chunk(b"isng", b"EMU8000\0"), chunk(b"INAM", NAME.encode() + b"\0" * (2 - len(NAME) % 2)))
            + listed(b"sdta", chunk(b"smpl", pcm))
            + listed(b"pdta", *(chunk(t, d) for t, d in ((b"phdr", phdr), (b"pbag", pbag), (b"pmod", bytes(10)), (b"pgen", pgen), (b"inst", inst),
                                                         (b"ibag", ibag), (b"imod", bytes(10)), (b"igen", igen), (b"shdr", shdr)))))
    return chunk(b"RIFF", b"sfbk" + body)


def asked(preset):
    """What MuseScore's mixer writes in a score for a part on this preset."""
    i = PRESETS.index(preset)
    return {"resourceMeta": {"id": f"{NAME}\\0\\{i}", "type": "fluid_soundfont", "vendor": "Fluid", "hasNativeEditorSupport": False,
                             "attributes": {"playbackSetupData": "undefined", "soundFontName": NAME, "presetName": preset, "presetBank": "0", "presetProgram": str(i)}},
            "unitConfiguration": {}}


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    out = FOLDER / f"{NAME}.sf2"
    out.write_bytes(font())
    print(out, out.stat().st_size, "bytes")
