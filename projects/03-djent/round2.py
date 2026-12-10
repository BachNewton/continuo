"""Round 2: attack, decay, and the sound between the notes.

Kyle on round 1: "what's not right is the sound between the notes. Also attack and
decay, I think we need to play with those." Each variant moves one thing from round 1's
djent-1-tight, so the ear can say which direction each should go.

    .venv\\Scripts\\python projects\\03-djent\\round2.py
"""
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.guitar import double_tracked
from continuo.space import room

from round1 import BPM, OUT, RIFF

VARIANTS = {
    "djent-r2-1-decay-short": dict(take_kw=dict(decay=0.4)),
    "djent-r2-2-decay-long": dict(take_kw=dict(decay=2.5)),
    "djent-r2-3-attack-hard": dict(take_kw=dict(attack=1.6)),
    "djent-r2-4-attack-soft": dict(take_kw=dict(attack=0.6)),
    "djent-r2-5-room": dict(room=True),
}

if __name__ == "__main__":
    for name, kw in VARIANTS.items():
        use_room = kw.pop("room", False)
        x = double_tracked(RIFF, BPM, **kw)
        if use_room:
            x = room(x, mix=0.25, rt60=0.35)
        report(write_wav(OUT / f"{name}.wav", x))
