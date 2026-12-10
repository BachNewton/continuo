"""Render a preset saved in the browser instrument (gui/), offline, through round 3.

    .venv\\Scripts\\python projects\\02-bass-voice\\render_preset.py <preset> [riff ...]

<preset> is a name in presets/ or a path to a preset file. Riffs are names from riffs.py
(pedal, stomp, seven), default all three; each renders with and without drums into
renders/02-bass-voice/presets/.
"""
import sys

from continuo import preset
from continuo.analyze import report
from continuo.audio_io import write_wav

from render import OUT
from riffs import RIFFS, with_drums
from round3 import CHAINS


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    name = sys.argv[1]
    chain, kwargs = preset.load(name)
    stem = preset.path(name).stem
    for riff_name in sys.argv[2:] or list(RIFFS):
        bpm, riff = RIFFS[riff_name]
        bass = CHAINS[chain](riff=riff, bpm=bpm, **kwargs)
        report(write_wav(OUT / "presets" / f"{stem}-{riff_name}.wav", bass))
        report(write_wav(OUT / "presets" / f"{stem}-{riff_name}-drums.wav",
                         with_drums(bass, riff_name, bpm)))


if __name__ == "__main__":
    main()
