"""Guitar tone search: the riff's two guitars through candidate chains, each measured
against the 6-stem guitar of the verse (bars 13-20). Prints band shares, crest and
spectral flatness (the record's guitars are noise-dense: flatness ~0.6-0.8).

    .venv\\Scripts\\python projects\\17-study-be-quiet-and-drive\\tone.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from render import (GTR, RIFF_BB_BAR, RIFF_DB_BAR, SR, overdrive, reference, section_bpm,  # noqa: E402
                    strums)

from continuo.compare import compare  # noqa: E402
from continuo.fx import amp, eq, fuzz, guitar_cab, rms_normalize  # noqa: E402
from continuo.guitar import PICK_OPEN, render_notes  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "renders" / "17-study-be-quiet-and-drive"


def chain_a(di):   # the first render's chain
    y = amp(rms_normalize(overdrive(rms_normalize(di))), gain_db=30, tight_hz=90, mids_db=3, treble_db=1)
    return eq(guitar_cab(y, top_hz=6000, presence_db=5), ("highpass", 80, 0.7), ("peak", 3000, 1.0, 3), ("peak", 180, 0.9, -2))


def chain_b(di, gain=40):   # more gain, scooped 500-1k, brighter cab
    y = amp(rms_normalize(overdrive(rms_normalize(di), 16)), gain_db=gain, tight_hz=100, mids_db=-2, treble_db=4)
    y = guitar_cab(y, top_hz=8500, presence_db=7)
    return eq(y, ("highpass", 90, 0.7), ("peak", 700, 0.7, -8), ("peak", 3200, 0.8, 6), ("highshelf", 5000, 0.7, 3))


def chain_c(di):   # b with a fuzz in front (Carpenter's Hyper Fuzz): denser, noisier top
    y = fuzz(rms_normalize(di), gain_db=28, tone_hz=3500)
    return chain_b(eq(y, ("highpass", 150, 0.7)), gain=36)


def chain_d(di):   # b, hotter, with a second scoop lower
    return eq(chain_b(di, gain=48), ("peak", 400, 0.9, -4), ("highshelf", 6000, 0.7, 3))


def chain_e(di):   # b with the low-mid body put back (the stem's 120-500 Hz is 5-6 dB above b)
    return eq(chain_b(di), ("lowshelf", 220, 0.7, 5), ("peak", 350, 0.8, 4))


if __name__ == "__main__":
    b0, b1 = 13, 17
    bpm = section_bpm(b0, b1)
    di = render_notes(strums([RIFF_DB_BAR, RIFF_BB_BAR] * 2, bpm=bpm), bpm, GTR, PICK_OPEN, humanize=1.2, seed=11)
    gref, rsr = reference(b0, b1, ("guitar",))
    sounds = {"ref guitar stem, verse": (gref.mean(axis=1), rsr)}
    for name, fn in (("a first", chain_a), ("b scooped bright", chain_b), ("c fuzz into b", chain_c), ("d hot, double scoop", chain_d), ("e b + body", chain_e)):
        sounds[name] = (fn(di), SR)
    compare(sounds, OUT / "tone-search.png", "Verse guitar: stem vs candidate chains")
