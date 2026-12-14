"""Kyle: wire "sounds too much like a metal wire being struck". Split that into its parts:
the strike (an instant, bright front edge) and the ring (a string resonance left to decay
on its own), and take each away in turn.

    .venv\\Scripts\\python projects\\20-terms\\struck_wire.py

0  wire as is        strike + ring
1  no strike         every note fades in over 40 ms: the ring is left
2  no ring (bowed)   the string driven steadily while held: string tone, no strike, no free decay
3  not a string      a filtered saw: neither
The distortion riff, dry, centred, loudness-matched.
"""
from pathlib import Path

from continuo import synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.fx import eq
from continuo.mix import match_lufs, true_peak

from distortion import BPM, RIFF, fit

OUT = Path(__file__).resolve().parents[2] / "renders" / "20-terms" / "struck-wire"

VARIANTS = {
    "0-wire-as-is": lambda: synth.play(RIFF, synth.wire, BPM, seed=1, tail_s=1.2),
    "1-no-strike-swelled": lambda: synth.play(RIFF, synth.swelled(synth.wire, 40), BPM, seed=1, tail_s=1.2),
    "2-no-ring-bowed": lambda: synth.play(RIFF, synth.wire, BPM, seed=1, tail_s=1.2, bow=True),
    "3-not-a-string-saw": lambda: eq(synth.play(RIFF, synth.saw, BPM, seed=1, tail_s=1.2),
                                     ("lowpass", 2500, 0.7)),
}


def main():
    clips = {k: match_lufs(fit(synth.pan(fn(), 0.0)), -18.0) for k, fn in VARIANTS.items()}
    worst = max(true_peak(v) for v in clips.values())
    if worst > -1.0:
        clips = {k: v * 10 ** ((-1.0 - worst) / 20) for k, v in clips.items()}
    for name, x in clips.items():
        report(write_wav(OUT / f"{name}.wav", x, norm=False))


if __name__ == "__main__":
    main()
