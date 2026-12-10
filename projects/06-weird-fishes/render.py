"""The dreamy clean arpeggio: the verse guitar from Kyle's Weird Fishes MIDI (bars 6-21,
two interlocking voices, 154 bpm), played on our clean neck-pickup guitar and built up
in steps toward the dream.

    .venv\\Scripts\\python projects\\06-weird-fishes\\render.py
"""
from pathlib import Path

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.guitar import render_notes
from continuo.midi_read import read
from continuo.space import chorus, delay, room, stereo

ROOT = Path(__file__).resolve().parents[2]
MIDI = ROOT / "references" / "Weird Fishes _ Arpeggi - Radiohead.mid"
OUT = ROOT / "renders" / "06-weird-fishes"
BPM = 154
FIRST_BAR, LAST_BAR = 6, 13   # first 8 bars of the 16-bar verse cycle

tpb, tempos, metas, tracks = read(MIDI)
guitar = next(n for _, name, n in tracks if "Guitar" in name and "Bass" not in name)
start = (FIRST_BAR - 1) * 4
notes = [(s - start, d, m, v) for s, d, m, v, _ in guitar if start <= s < LAST_BAR * 4]

dotted_eighth = 0.75 * 60 / BPM  # the classic arpeggio echo: lands between the notes
di = render_notes(notes, BPM)

STEPS = {
    "1-clean": lambda: room(stereo(di), mix=0.15, rt60=0.4),
    "2-echo-and-space": lambda: room(delay(di, dotted_eighth, feedback=0.45, mix=0.35), mix=0.35, rt60=2.5),
    "3-dream": lambda: room(chorus(delay(di, dotted_eighth, feedback=0.5, mix=0.4), mix=0.45),
                            mix=0.5, rt60=3.5),
}

# Round 2 (Kyle: 1 and 2 good, 3 too much going on; 1 and 2 too plucky). All on step 2's
# echo and space, each a little less plucky than the last.
from dataclasses import replace  # noqa: E402

from continuo.guitar import SOFT_PICK  # noqa: E402
from continuo.bass import INCH  # noqa: E402

SOFTER = replace(SOFT_PICK, hardness_hz=1100.0, click=0.0, width=0.4 * INCH, from_bridge=11 * INCH)


def echo_space(d):
    return room(delay(d, dotted_eighth, feedback=0.45, mix=0.35), mix=0.35, rt60=2.5)


ROUND2 = {
    "r2-a-soft-pick": lambda: echo_space(render_notes(notes, BPM, pluck=SOFTER)),
    "r2-b-soft-pick-short-swell": lambda: echo_space(render_notes(notes, BPM, pluck=SOFTER, swell_ms=40)),
    "r2-c-soft-pick-long-swell": lambda: echo_space(render_notes(notes, BPM, pluck=SOFTER, swell_ms=120)),
}

# Round 3 (Kyle: none of r2 better, so it's not the pluck. "The low 'dum' sound that
# is the foundation sounds too electric and hits too hard.") Original pick, step 2's
# echo and space; each variant softens the foundation a different way.
from continuo.fx import eq  # noqa: E402
from continuo.guitar import CLEAN_GUITAR  # noqa: E402

low_soft = [(s, d, m, v * (0.5 if m < 57 else 1.0)) for s, d, m, v in notes]  # below A3
MIDDLE = replace(CLEAN_GUITAR, pickup_from_bridge=3.5 * INCH, pickup_width=0.3 * INCH)


def lows_cut(x):
    return eq(x, ("highpass", 110, 0.7), ("lowshelf", 260, 0.7, -8))


ROUND3 = {
    "r3-a-lows-cut": lambda: echo_space(lows_cut(di)),
    "r3-b-low-notes-softer": lambda: echo_space(render_notes(low_soft, BPM)),
    "r3-c-middle-pickup-lows-cut": lambda: echo_space(lows_cut(render_notes(notes, BPM, guitar=MIDDLE))),
}

if __name__ == "__main__":
    import sys
    todo = ROUND3 if "r3" in sys.argv else ROUND2 if "r2" in sys.argv else STEPS
    for name, make in todo.items():
        report(write_wav(OUT / f"{name}.wav", make()))
