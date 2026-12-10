"""Hi-hat variants on the stomp beat (Kyle: the first hats sounded like a white-noise
machine).

    .venv\\Scripts\\python projects\\02-bass-voice\\hats.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.drums import Kit, render_pattern

from render import OUT
from riffs import DRUMS, RIFFS

VARIANTS = {
    "hats-1-bright": Kit(),
    "hats-2-dark-trashy": Kit(hat_lo_hz=1800.0, hat_hi_hz=10000.0, hat_noise=0.12, hat_decay=0.06),
}

if __name__ == "__main__":
    bpm, _ = RIFFS["stomp"]
    for name, kit in VARIANTS.items():
        report(write_wav(OUT / "riffs" / f"stomp-{name}.wav", render_pattern(DRUMS["stomp"], bpm, kit)))
