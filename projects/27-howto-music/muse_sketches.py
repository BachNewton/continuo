"""3-cradle and 4-orbit, note for note, on Muse Strings: alone, and with the synth inside.
In 4-orbit the glockenspiel's notes go to the nylon guitar, the harp or the Crafter guitar.

    .venv\\Scripts\\python projects\\27-howto-music\\muse_sketches.py [cradle] [orbit]
"""
import sys

import numpy as np

from continuo import SR, muse, muse_guitar
from continuo.mix import lufs
from continuo.score import by_staff

from build import save
from sketches import Quiet, cradle, orbit

BLENDS = {"strings": "strings", "strings-synth": "half"}
CRADLE = {"strings": "3b-cradle-muse-strings", "half": "3c-cradle-muse-strings-synth"}
FAR = {"nylon": ("gtr", "sus"), "harp": ("harp", "sus"), "crafter": ("gtr", "crafter")}


def on_muse(sketch, blend, far=None):
    """`far`: who has the glockenspiel's notes."""
    Quiet.EARLY = {("vc", "sus"): 0.08, ("va", "sus"): 0.08}  # Muse speaks sooner than VSCO did
    p = sketch()
    levels = {k: lufs(x) - lufs(p.mixed["piano"]) for k, x in p.mixed.items() if k in ("vc", "va")}
    for n in p.notes:
        if n.staff in levels:
            n.secs = min(n.secs, float(n.dur) * 60 / p.bpm)  # it ends where the next begins
        if n.staff == "glock":
            n.staff, n.art = FAR[far]
            levels[n.staff] = -8
    p.mixed = None
    muse.use(p, blend)
    p.mixed = by_staff(p.stems())
    del p.stems
    if far == "nylon":
        sound = "Acoustic Nylon"
        x = muse_guitar.play([n for n in p.notes if n.staff == "gtr"], p.bpm, sound=sound)
        p.mixed["gtr"] = np.concatenate([np.zeros((int(p.when(0) * SR), 2), np.float32), x])
        p.played["gtr"] = [sound]
    for part, lu in levels.items():
        p.mixed[part] = p.mixed[part] * 10 ** ((lufs(p.mixed["piano"]) + lu - lufs(p.mixed[part])) / 20)
    return p


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["cradle", "orbit"]
    for name, blend in BLENDS.items():
        if "cradle" in wanted:
            save(on_muse(cradle, blend), CRADLE[blend])
        if "orbit" in wanted:
            for far in FAR:
                save(on_muse(orbit, blend, far), f"4-orbit-{far}-muse-{name}")
