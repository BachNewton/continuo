"""The roll: a piano roll. Higher is higher, right is later, each instrument has its colour.
The louder a note really was, the thicker its bar and the more sparks it throws when it reaches the line.
"""
import math

import numpy as np

from ink import CREAM, mix, rgb
from piece import loudness

GROUND = "#0b0d1f"
BRIGHT = ["#ffd23f", "#ff5d8f", "#3ddbd9", "#a06bff", "#ff8a3d", "#5be37d", "#4da3ff", "#ff6bd6",
          "#c6f04d", "#ff5252", "#7fe7ff", "#c9a2ff", "#ffb38a", "#36c9a0"]
NOW, STEP = 640, 112  # where the present is, and how wide a beat is
TOP, BOTTOM = 90, 960
THIN, THICK = 4, 26  # how tall the softest and the loudest bars are
LIFE = 1.6  # seconds a spark lasts


def scene(piece, start, end):
    notes = [n for n in piece.notes if n.staff not in piece.drums]
    kicks = np.array([n.on for n in piece.notes if n.staff in piece.drums] or [-99.])
    low, high = min(n.midi for n in notes), max(n.midi for n in notes)
    tall = (BOTTOM - TOP) / (high - low)
    parts = list(dict.fromkeys(n.part for n in notes))
    paint = {part: BRIGHT[i % len(BRIGHT)] for i, part in enumerate(parts)}
    onsets = np.array([n.beat for n in notes])
    longest = max(n.length for n in notes)
    loud = loudness(piece)

    def force(n):
        """How loud a note was, 0 (14 dB under its instrument's loud) to 1. Measured over its first
        second and a half, so that a note which swells counts as loud too."""
        e = loud.get(n.part)
        if e is None:
            return .6
        i = int(n.on * 50)
        heard = e[i:max(i + 8, min(i + 75, int(n.off * 50)))]
        level = np.percentile(heard, 85) if len(heard) else .1
        return float(np.clip(1 + 20 * math.log10(max(level, 1e-4)) / 14, 0, 1))

    forces = [force(n) for n in notes]
    widths = [THIN + (THICK - THIN) * f ** 1.5 for f in forces]

    def sparks(c, n, k, t, y, tint):
        """Thrown out at the start and, while a note is held, a few more along the way. Worked out from
        the note alone, so any frame can be drawn on its own."""
        rng, hard = np.random.default_rng(k), forces[k]
        first = int(6 + 12 * hard)
        born = np.append(np.zeros(first), np.arange(.12, max(.12, min(n.off - n.on, 12)), .12))
        angle = rng.uniform(-1.35, 1.35, len(born)) + math.pi  # back over what has been played
        speed = rng.uniform(80, 640, len(born)) * (.5 + .6 * hard)
        speed[first:] *= .5
        size, life = rng.uniform(2, 6, len(born)), rng.uniform(.5, 1, len(born)) * LIFE
        age = t - n.on - born
        for i in np.flatnonzero((age >= 0) & (age < life)):
            far = speed[i] * (1 - math.exp(-age[i] * 2.2)) / 2.2  # thrown hard, slowed by the air
            x = NOW + math.cos(angle[i]) * far - 30 * age[i]
            up = y + math.sin(angle[i]) * far + 45 * age[i] ** 2
            left = 1 - age[i] / life[i]
            c.disc(x, up, size[i] * (.4 + .6 * left), mix(tint, CREAM, .6 * left), left)

    def draw(c, t):
        c.im[:] = rgb(GROUND)
        beat = piece.beat(t)
        left, right = beat - NOW / STEP - .3, beat + (1920 - NOW) / STEP + .3
        since = t - kicks[kicks <= t].max(initial=-99)
        thump = math.exp(-since * 6)
        c.line([[NOW, 0], [NOW, 1080]], 2 + 3 * thump, CREAM, .3 + .5 * thump)
        span = range(np.searchsorted(onsets, left - longest), np.searchsorted(onsets, right))
        for k in sorted(span, key=lambda k: (notes[k].on <= t < notes[k].off, -notes[k].length)):
            n, thick = notes[k], widths[k]
            y = BOTTOM - (n.midi - low) * tall
            x0 = NOW + (n.beat - beat) * STEP + thick / 2
            x1 = max(x0 + 1, NOW + (n.beat + n.length - beat) * STEP - thick / 2 - 3)
            if x1 < -thick:
                continue
            tint, on = paint[n.part], n.on <= t < n.off
            fresh = math.exp(-(t - n.on) * 3.5) if t >= n.on else 0
            c.line([[x0, y], [x1, y]], thick, tint, .8 if t < n.off else .42)
            if on:  # the part that has been played lights up
                c.line([[x0, y], [min(x1, max(NOW, x0 + 1)), y]], thick * (1 + .35 * fresh), mix(tint, CREAM, .4 + .4 * fresh))
                c.glow(NOW, y, 26 + 60 * fresh * forces[k], tint, .3 + .6 * fresh)
        for k in span:
            n = notes[k]
            if n.on <= t < n.off + LIFE:
                sparks(c, n, k, t, BOTTOM - (n.midi - low) * tall, paint[n.part])
    return draw
