"""Compare renders against reference bass tones.

Stems come from Demucs (htdemucs) run on Kyle's copies of the tracks:
    .venv\\Scripts\\python -m demucs -n htdemucs -o references\\stems references\\<song>.mp3
`python -m continuo.stems <stem folder>` shows where the bass is exposed.

Royal Blood has no guitarist, so the "other" stem is really the bass rig's octave/guitar
amp path. Bass + other together is the whole rig minus drums and vocals.

    .venv\\Scripts\\python projects\\02-bass-voice\\measure_refs.py [r2|r3]
"""
import sys
from pathlib import Path

from continuo.compare import compare, load

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "references"
STEMS = REF / "stems" / "htdemucs"
OUT = ROOT / "renders" / "02-bass-voice"
RB = STEMS / "Royal Blood - Little Monster"
MUSE = STEMS / "Survival - Muse"
FLYLEAF = STEMS / "Flyleaf - I'm So Sick"


def refs():
    return {
        "ref RB rig (bass+other)": load(RB / "bass.wav", RB / "other.wav"),
        "ref Muse bass stem": load(MUSE / "bass.wav"),
        # Intro, 0-17.5 s: bass alone under the vocal, so the separated bass stem is clean.
        "ref Flyleaf intro (stem)": load(FLYLEAF / "bass.wav", span=(0, 17.5)),
        # Intro, 0-17.5 s: bass entirely alone, so the original mix needs no separation.
        "ref Mexicola intro (mix)": load(REF / "Queens of the Stone Age - Mexicola.mp3", span=(0, 17.5)),
    }


ROUNDS = {
    "r2": {"r2-1 fuzz blend": "r2-1-fuzz-blend.wav", "r2-2 split": "r2-2-split.wav",
           "r2-3 split heavy": "r2-3-split-heavy.wav"},
    "r3": {"r3-1 bite": "r3-1-bite.wav", "r3-3 deep grit": "r3-3-deep-grit.wav"},
}

if __name__ == "__main__":
    rnd = sys.argv[1] if len(sys.argv) > 1 else "r3"
    sounds = refs() | {k: load(OUT / f) for k, f in ROUNDS[rnd].items()}
    compare(sounds, OUT / f"compare-refs-{rnd}.png", f"References vs {rnd}")
