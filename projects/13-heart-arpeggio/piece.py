"""Arpeggio-drive + chromatic-swagger, combined over the progression Kyle liked in Royal
Blood's "Hole in Your Heart" (C# minor: i - VI - iv - bVII = C#m A F#m B, the B being
the drop to the flat 7). Wide Wolstenholme-style rig, recorded kit.

Form (126 bpm, 16 bars, ~30 s):
  A   8 bars  broken-chord sixteenths through the progression, twice; fill into B
  B   4 bars  half-time chromatic swagger on C#, last bar drops to B (bVII) with a fill
  A'  4 bars  the arpeggio returns; ends ringing on B

Drums do more than keep time: syncopated kicks against the bass accents, ghost notes
between the arpeggio notes, ride in A vs busy hats + open lifts in B, a china on the
swagger's off-beat, and fills where phrases end.

    .venv\\Scripts\\python projects\\13-heart-arpeggio\\piece.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "projects" / "11-wolstenholme-rig"))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.drums import bars  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from continuo.riff import STRING_NAMES  # noqa: E402
from continuo.wolstenholme import wolstenholme_rig  # noqa: E402
from render import CALM  # noqa: E402

OUT = ROOT / "renders" / "13-heart-arpeggio"
BPM = 126
TUNING = (28, 33, 38, 43)  # E1 A1 D2 G2


def tok(m, accent=False):
    """MIDI note -> riff token on the lowest string that reaches it within 9 frets."""
    for s in range(4):
        fret = m - TUNING[s]
        if 0 <= fret <= 9:
            name = "" if s == 0 else STRING_NAMES[s]
            return (">" if accent else "") + f"{name}{fret}"
    s = 3
    return (">" if accent else "") + f"{STRING_NAMES[s]}{m - TUNING[s]}"


CHORDS = {"C#m": (37, 3), "A": (33, 4), "F#m": (30, 3), "B": (35, 4)}  # root, third


def arp_bar(chord, last=False):
    """R 5 8 5 | R 5 10 5 | R 5 8 5 | R 5 10 8, where 10 is the third an octave up."""
    r, third = CHORDS[chord]
    cell = [0, 7, 12, 7, 0, 7, 12 + third, 7, 0, 7, 12, 7, 0, 7, 12 + third, 12]
    toks = [tok(r + c, accent=(i % 4 == 0)) for i, c in enumerate(cell)]
    if last:  # the last bar of A breaks into hits to set up B
        toks = [tok(r, True), "-", tok(r + 7), "-", tok(r + 12, True), "-", "-", ".",
                tok(r, True), "-", "-", ".", tok(r + 12, True), tok(r + 11), tok(r + 10), tok(r + 9)]
    return " ".join(toks)


def swagger_bar(root=37, end=None):
    """Chromatic slide down the octave: 0 0 12 0 11 - 0 10 - 0 9 - 7 - 5 -."""
    cells = [0, 0, 12, 0, 11, None, 0, 10, None, 0, 9, None, 7, None, 5 if end is None else end, None]
    acc = {0: True, 4: True, 7: True, 10: True}
    return " ".join("-" if c is None else tok(root + c, acc.get(i, False)) for i, c in enumerate(cells))


def drop_to_flat7():
    """Last bar of B: the swagger lands on B (bVII) and holds, hits on the off-beats."""
    b = 35
    return " ".join([tok(b, True), "-", "-", ".", tok(b + 12, True), "-", ".", tok(b, True),
                     "-", ".", tok(b + 12, True), "-", tok(b + 7), tok(b + 5), tok(b + 4), tok(b + 2)])


PROG = ["C#m", "A", "F#m", "B"]
BASS = (
    [arp_bar(c) for c in PROG] + [arp_bar(c, last=(c == "B")) for c in PROG]     # A
    + [swagger_bar(), swagger_bar(end=3), swagger_bar(), drop_to_flat7()]         # B
    + [arp_bar(c) for c in PROG[:3]] + [" ".join([tok(35, True)] + ["-"] * 15)]   # A'
)
RIFF = " ".join(BASS)

E = ". " * 16
# A-section bar, and its fill bar
A_KICK, A_SNARE, A_RIDE = "X . . . . . x . . . X . . x . .", ". . g . X . . g . g . . X . . g", ". . x . . . x . . . x . . . x ."
A_FILL_KICK, A_FILL_SNARE = "X . . . . . x . X . . . X . . .", ". . g . X . . . X . X X X X X X"
# B-section (half-time) bar, and its fill bar
B_KICK, B_SNARE = "X . . x . . x . . . . x . . x .", ". . . . . . . . X . . g . . g ."
B_HAT, B_OPEN, B_CHINA = "x x x x x x x x x x x x x x . x", ". . . . . . . . . . . . . . x .", ". . . . . . . . . . . . . . x ."
B_FILL_KICK, B_FILL_SNARE = "X . . . X . . . X . X . X . X .", ". . . . X . . . X . X X . . . ."

DRUMS = {
    "kick": bars(*[A_KICK] * 3, A_KICK, *[A_KICK] * 3, A_FILL_KICK,
                 *[B_KICK] * 3, B_FILL_KICK, *[A_KICK] * 3, "X . . . . . . . . . . . . . . ."),
    "snare": bars(*[A_SNARE] * 3, ". . g . X . . g . g . . X . X X", *[A_SNARE] * 3, A_FILL_SNARE,
                  *[B_SNARE] * 3, B_FILL_SNARE, *[A_SNARE] * 3, E),
    "ride": bars(*[A_RIDE] * 8, *[E] * 4, *[A_RIDE] * 3, E),
    "hat": bars(*[E] * 8, *[B_HAT] * 3, "x . x . x . x . x . . . . . . .", *[E] * 4),
    "open": bars(*[E] * 8, *[B_OPEN] * 3, *[E] * 5),
    "china": bars(*[E] * 8, *[B_CHINA] * 3, *[E] * 5),
    "tom1": bars(*[E] * 7, ". . . . . . . . . . . . . . . .", *[E] * 3,
                 ". . . . . . . . . . . . X X . .", *[E] * 4),
    "tom3": bars(*[E] * 11, ". . . . . . . . . . . . . . X .", *[E] * 4),
    "tom5": bars(*[E] * 11, ". . . . . . . . . . . . . . . X", *[E] * 4),
    "crash": bars("X . . . . . . . . . . . . . . .", *[E] * 7, "X . . . . . . . . . . . . . . .", *[E] * 3,
                  "X . . . . . . . . . . . . . . .", *[E] * 2, "X . . . . . . . . . . . . . . ."),
}

if __name__ == "__main__":
    steps = len(RIFF.split())
    assert steps == 16 * 16, steps
    assert all(len(v.split()) == steps for v in DRUMS.values()), {k: len(v.split()) for k, v in DRUMS.items()}
    drums = render_pattern(DRUMS, BPM)
    drums *= 0.1 / np.sqrt(np.mean(drums**2))
    rig = wolstenholme_rig(RIFF, BPM, **CALM)
    rig = rig * 0.1 / np.sqrt(np.mean(rig**2))
    n = max(len(rig), len(drums))
    mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.9 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
    report(write_wav(OUT / "heart-arpeggio-v1.wav", mix))
