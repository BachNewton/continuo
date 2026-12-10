"""First-pass transcription of Royal Blood "Hole" bars 45-48, from the sheet music Kyle
shared, played on our rig so we can study it. A draft: some note values are ambiguous at
the image's resolution, and Kyle checks it against the record.

Sounding pitch, drop C (low string C1; strings named D A d g in the notation are C1 G1 C2
F2 here). Bends are 1 1/4 steps (2.5 semitones), held through tied notes.

    .venv\\Scripts\\python projects\\09-royal-blood\\hole_bars45.py
"""
import sys
from pathlib import Path

import mido
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "projects" / "08-kerr-rig"))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.riff import parse_riff_ex  # noqa: E402
from simple import RESONANT, resonate  # noqa: E402

OUT = ROOT / "renders" / "09-royal-blood"
DROP_C = (24, 31, 36, 41)
BPM = 120  # not yet measured; Kyle can correct

BARS = [
    ">10 - 10 - >bd4 - - 0 2 0 2 >bd4 - - 0 -",   # 45
    "10 0 10 - >bd4 - - 0 2 0 2 - 0 0 - -",       # 46
    "9 - 9 - >bd4 - - 10 9 10 9 >bd4 - - 10 -",   # 47
    "9 8 9 - >bd4 - - 8 9 8 9 8 9 8 9 -",         # 48
]
RIFF = " ".join(BARS)


def to_midi(path, riff, bpm, tuning):
    events, _ = parse_riff_ex(riff)
    mid = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    msgs = []
    for step, n, string, fret, accent, tech in events:
        note = tuning[string] + fret
        t0, t1 = step * 120, (step + n) * 120
        msgs += [(t0, mido.Message("note_on", note=note, velocity=110 if accent else 90)),
                 (t1, mido.Message("note_off", note=note, velocity=0))]
        if tech == "bend":  # pitch bend up 2.5 semitones over ~1/16, assuming a +-12 bend range
            msgs.append((t0 + 30, mido.Message("pitchwheel", pitch=int(8191 * 2.5 / 12))))
            msgs.append((t1, mido.Message("pitchwheel", pitch=0)))
    now = 0
    for t, m in sorted(msgs, key=lambda x: x[0]):
        tr.append(m.copy(time=t - now))
        now = t
    mid.save(path)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    to_midi(OUT / "hole-bars45-48.mid", RIFF, BPM, DROP_C)
    for name, bpm in (("hole-bars45-48", BPM), ("hole-bars45-48-half-speed", BPM / 2)):
        rig = resonate(kerr_rig(RIFF, bpm, **RESONANT, tuning=DROP_C, bend=2.5), body=True)
        report(write_wav(OUT / f"{name}.wav", rig))
