"""The distortion clips' sources with no distortion: wire playing the riff and the full
chords, double-tracked (hard left and right) exactly as distortion.py feeds them.

    .venv\\Scripts\\python projects\\20-terms\\dry_sources.py
"""
from pathlib import Path

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.mix import match_lufs
from continuo.space import room

from distortion import RIFF, chord_notes, double, fit, full

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "distortion"

for name, notes in {"wire-dry-riff": RIFF, "wire-dry-full-chords": chord_notes(full)}.items():
    x = match_lufs(fit(room(double(notes, lambda v: v), mix=0.1, rt60=0.4)), -18.0)
    report(write_wav(OUT / f"{name}.wav", x, norm=False))
