"""One plain cello line, bass under it, played several ways: what makes strings sound good?

    .venv\\Scripts\\python projects\\29-strings\\render.py [clip ...]
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import eq_stereo, match_lufs, pad_to, plate
from continuo.score import Piece, trim_tail
from continuo.shorthand import phrase
from continuo.strings import play
from continuo import hybrid, muse

OUT = Path(__file__).resolve().parents[2] / "renders" / "29-strings"
BPM = 72

LINE = """
4/4
vc p  | c#3h.      d#3q     | e3h     g#3q f#3e e3e | < d#3h.    e3e f#3e | f g#3h  c#4q  b3q  |
cb p  | c#2w                | c#2w                  | < b1w               | mf e2w             |

vc    | a3h.   g#3e f#3e    | g#3h    e3h           | mf < f#3q g#3q a3q b#3q | f c#4w      |
cb    | f#1w                | c#2w                  | mf g#1w                 | c#2w        |

vc    | mp e3q d#3q c#3h~   | c#3w                  |
cb    | mp g#1h     c#2h~   | c#2w                  |
"""


def piece():
    p = Piece("strings", bpm=BPM)
    phrase(LINE).bars(3, 8).to(p)
    return p


def old():
    """As in the blind pairs: every note its own recording."""
    s = piece().stems()
    return s["vc", "sus"], s["cb", "sus"]


def new(shape, press=1.0):
    notes = piece().notes
    vc = play([n for n in notes if n.staff == "vc"], BPM, "CelloEnsSusVib", shape, press)
    cb = play([n for n in notes if n.staff == "cb"], BPM, "ContrabassSusVB", shape, press, seed=5)
    return vc, cb * 10 ** (-3 / 20)


def muse_strings():
    """The same notes on Muse Strings, performed by MuseScore."""
    with ThreadPoolExecutor() as pool:
        return tuple(pool.map(lambda st: muse.play([n for n in piece().notes if n.staff == st], BPM, staff=st),
                              ("vc", "cb")))


def layered(bright, synth_db, top_hz):
    """Muse Strings with a synth voice inside each part."""
    out = []
    for st, x in zip(("vc", "cb"), muse_strings()):
        body = hybrid.voice([n for n in piece().notes if n.staff == st], BPM,
                            bright if st == "vc" else bright * 0.6, width=0.6 if st == "vc" else 0)
        out.append(hybrid.blend(x, body, synth_db, top_hz))
    return tuple(out)


def hall(x, send, decay=2.6, **kw):
    wet = plate(x, decay_s=decay, predelay_ms=30, hp_hz=200, **kw)
    return pad_to(x, len(wet)) + send * wet[:, :2]


def mixed(vc, cb):
    n = max(len(vc), len(cb))
    return pad_to(vc, n) + pad_to(cb, n)


def dark(x):
    return eq_stereo(x, ("lowshelf", 160, 0.7, -2), ("highshelf", 3500, 0.7, -3))


CLIPS = {
    "1-before": lambda: hall(mixed(*old()), 0.22),
    "2-joined": lambda: hall(mixed(*new(0.0)), 0.22),
    "3-phrased": lambda: hall(mixed(*new(1.0)), 0.22),
    "4-phrased-hall": lambda: hall(dark(mixed(*new(1.0))), 0.5, decay=3.2, lp_hz=5500),
    "5-light-bow": lambda: hall(mixed(*new(1.0, press=0.0)), 0.3),
    "6-some-weight": lambda: hall(mixed(*new(1.0, press=0.35)), 0.3),
    "7-muse": lambda: hall(mixed(*muse_strings()), 0.15),
    "8-warmed": lambda: hall(mixed(*layered(0.15, -3, None)), 0.2),
    "9-half-synth": lambda: hall(mixed(*layered(0.45, 0, 2500)), 0.2),
    "10-mostly-synth": lambda: hall(mixed(*layered(0.7, 8, 1800)), 0.25),
}

if __name__ == "__main__":
    for name in sys.argv[1:] or CLIPS:
        x = match_lufs(trim_tail(np.asarray(CLIPS[name]())), -20)
        report(write_wav(OUT / f"{name}.wav", x, norm=False))
