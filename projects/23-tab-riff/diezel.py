"""The riff through captures of real gear: our string-model DI -> a NAM capture of a
Diezel VH4 -> a Marshall 4x12 V30 cabinet IR (421 + Royer 121 blend), double-tracked hard
left and right. The Diezel VH4 and mics like these are what Muse's engineers name for
The 2nd Law (README, "The rig").

    .venv\\Scripts\\python projects\\23-tab-riff\\diezel.py

  diezel-a   amp alone ("VH4 Amp Only NO TS"), dark IR mix (EV MIX D)
  diezel-b   amp boosted by a Tube Screamer ("VH4 Amp Only"), dark IR
  diezel-c   boosted, bright IR mix (EV MIX B)

The DI is Songsterr's version (7-string, G#1 root) from render.py, peaking at -10 dBFS.
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from render import render_di  # noqa: E402

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.mix import band_shares, correlation, match_lufs  # noqa: E402
from continuo.rig import cab, di_at_level, load_amp, load_ir  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "23-tab-riff"
T3K = ROOT / "references" / "tone3000"
AMP_DRY = T3K / "diezel-vh4-tool" / "VH4 Amp Only NO TS.nam"
AMP_TS = T3K / "diezel-vh4-tool" / "VH4 Amp Only.nam"
IR_DARK = T3K / "marshall-4x12-v30-ir" / "EV MIX D.wav"
IR_BRIGHT = T3K / "marshall-4x12-v30-ir" / "EV MIX B.wav"
RECORD = ROOT / "references" / "Survival - Muse.mp3"
RIFF_AT, RIFF_LEN = 175.74, 11.7          # the riff's four bars in the single

VARIANTS = {"a": (AMP_DRY, IR_DARK), "b": (AMP_TS, IR_DARK), "c": (AMP_TS, IR_BRIGHT)}


def render(amp_path, ir_path, level_db=-10.0, seeds=(1, 2), slides="fret"):
    amp, ir = load_amp(amp_path), load_ir(ir_path)
    takes = [cab(amp(di_at_level(render_di("tab1", s, slides), level_db)), ir) for s in seeds]
    n = min(len(t) for t in takes)
    return np.stack([takes[0][:n], takes[1][:n]], axis=1)


def shares(x):
    return "  ".join(f"{k} {v:6.1f}" for k, v in band_shares(x).items())


def slide_test():
    """Variant b with the slides stepped across the frets, and with no slides at all."""
    for slides in ("fret", "none"):
        x = match_lufs(render(AMP_TS, IR_DARK, slides=slides), -16.0)
        report(write_wav(OUT / f"diezel-b-{'no' if slides == 'none' else slides}slide.wav", x, norm=False))


def main():
    if "slides" in sys.argv:
        return slide_test()
    rec, _ = librosa.load(RECORD, sr=48000, mono=False, offset=RIFF_AT, duration=RIFF_LEN)
    print(f"{'record (full mix)':18s} {shares(rec.T)}  corr {correlation(rec.T):.2f}")
    for name, (amp_path, ir_path) in VARIANTS.items():
        x = match_lufs(render(amp_path, ir_path), -16.0)
        print(f"{'diezel-' + name:18s} {shares(x)}  corr {correlation(x):.2f}")
        report(write_wav(OUT / f"diezel-{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
