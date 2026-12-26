"""The roll: a piano roll. Notes fall to the line; low pitches are at the left, high at the right,
as on a keyboard, and each instrument has its colour. Where an instrument slides, a line joins the two notes.
The louder a note really was, the thicker its bar and the more sparks it throws when it reaches the line.
"""
import math

import numpy as np

from ink import CREAM, mix, rgb
from piece import loudness
from slides import slides

GROUND = "#0b0d1f"
BRIGHT = ["#ffd23f", "#ff5d8f", "#3ddbd9", "#a06bff", "#ff8a3d", "#5be37d", "#4da3ff", "#ff6bd6",
          "#c6f04d", "#ff5252", "#7fe7ff", "#c9a2ff", "#ffb38a", "#36c9a0"]
NOW, STEP = 850, 100  # how far down the present is, and how long a beat is
LEFT, RIGHT = 90, 1830
GAP = 1.5  # between instruments that share a pitch
LIFE = 1.6  # seconds a spark lasts


def share(notes, widths, room):
    """Instruments on the same pitch at the same time lie side by side, like the strands of a ribbon,
    centred on the pitch. Returns each note's (distance from the pitch, thickness) in pixels."""
    out = [(0., w) for w in widths]
    rows = {}
    for k, n in enumerate(notes):
        rows.setdefault(n.midi, []).append(k)
    for row in rows.values():
        row.sort(key=lambda k: (notes[k].beat, -notes[k].length))
        groups, until = [], -9
        for k in row:  # a group runs until the pitch has rested for two beats, so that repeated notes stay level
            if notes[k].beat >= until + 2:
                groups.append([])
            groups[-1].append(k)
            until = max(until, notes[k].beat + notes[k].length)
        for group in groups:
            strands = []  # each a list of notes; an instrument never needs a second one
            for k in group:
                n = notes[k]
                clash = [any(notes[j].beat + notes[j].length > n.beat + .01 and notes[j].part != n.part for j in s) for s in strands]
                own = [i for i, s in enumerate(strands) if not clash[i] and notes[s[-1]].part == n.part]
                free = own or [i for i, c in enumerate(clash) if not c]
                if free:
                    strands[free[0]].append(k)
                else:
                    strands.append([k])
            if len(strands) < 2:
                continue
            wide = [max(widths[k] for k in s) for s in strands]
            fit = min(1, (room - GAP * (len(strands) - 1)) / sum(wide))
            x = -(sum(wide) * fit + GAP * (len(strands) - 1)) / 2
            for s, h in zip(strands, wide):
                for k in s:
                    out[k] = (x + h * fit / 2, max(3., widths[k] * fit))
                x += h * fit + GAP
    return out


def scene(piece, start, end):
    at = [i for i, n in enumerate(piece.notes) if n.staff not in piece.drums]
    notes, spot = [piece.notes[i] for i in at], {i: k for k, i in enumerate(at)}
    slid = []  # (from, to, seconds along the way, the same in beats)
    for i, j, a, b in slides(piece):
        when = np.linspace(a, b, 14)
        slid.append((spot[i], spot[j], when, np.array([piece.beat(w) for w in when])))
    kicks = np.array([n.on for n in piece.notes if n.staff in piece.drums] or [-99.])
    low, high = min(n.midi for n in notes), max(n.midi for n in notes)
    key = (RIGHT - LEFT) / (high - low)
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
    widths = [key * (.2 + 1.1 * f ** 1.5) for f in forces]  # soft to loud, in half steps

    places = share(notes, widths, 1.6 * key)

    def across(k):
        return LEFT + (notes[k].midi - low) * key + places[k][0]

    def sparks(c, n, k, t, x, tint):
        """Thrown up at the start and, while a note is held, a few more along the way. Worked out from
        the note alone, so any frame can be drawn on its own."""
        rng, hard = np.random.default_rng(k), forces[k]
        first = int(6 + 12 * hard)
        born = np.append(np.zeros(first), np.arange(.12, max(.12, min(n.off - n.on, 12)), .12))
        angle = rng.uniform(-1.2, 1.2, len(born))  # from straight up
        speed = rng.uniform(80, 640, len(born)) * (.5 + .6 * hard)
        speed[first:] *= .5
        size, life = rng.uniform(2, 6, len(born)), rng.uniform(.5, 1, len(born)) * LIFE
        age = t - n.on - born
        for i in np.flatnonzero((age >= 0) & (age < life)):
            far = speed[i] * (1 - math.exp(-age[i] * 2.2)) / 2.2  # thrown hard, slowed by the air, then falling
            left = 1 - age[i] / life[i]
            c.disc(x + math.sin(angle[i]) * far, NOW - math.cos(angle[i]) * far + 130 * age[i] ** 2,
                   size[i] * (.4 + .6 * left), mix(tint, CREAM, .6 * left), left)

    def draw(c, t):
        c.im[:] = rgb(GROUND)
        beat = piece.beat(t)
        first, last = beat - (1080 - NOW) / STEP - .3, beat + NOW / STEP + .3
        thump = math.exp(-(t - kicks[kicks <= t].max(initial=-99)) * 6)
        c.line([[0, NOW], [1920, NOW]], 2 + 3 * thump, CREAM, .3 + .5 * thump)
        span = range(np.searchsorted(onsets, first - longest), np.searchsorted(onsets, last))
        for k in sorted(span, key=lambda k: (notes[k].on <= t < notes[k].off, -notes[k].length)):
            n, thick, x = notes[k], places[k][1], across(k)
            y0 = NOW - (n.beat - beat) * STEP - thick / 2  # the bar's start, which is its lower end
            y1 = min(y0 - 1, NOW - (n.beat + n.length - beat) * STEP + thick / 2 + 3)
            if y1 > 1080 + thick:
                continue
            tint, on = paint[n.part], n.on <= t < n.off
            fresh = math.exp(-(t - n.on) * 3.5) if t >= n.on else 0
            c.line([[x, y0], [x, y1]], thick, tint, .8 if t < n.off else .42)
            if on:  # the part that has been played lights up
                c.line([[x, y0], [x, max(y1, min(NOW, y0 - 1))]], thick * (1 + .25 * fresh), mix(tint, CREAM, .4 + .4 * fresh))
                c.glow(x, NOW, 26 + 60 * fresh * forces[k], tint, .3 + .6 * fresh)
        for i, j, when, beats in slid:  # on the way from one pitch to the next, at the moments it was heard
            y = NOW - (beats - beat) * STEP
            if y[-1] < 1100 and y[0] > -20:
                u = np.linspace(0, 1, len(when))
                x = across(i) + (across(j) - across(i)) * u * u * (3 - 2 * u)
                tint = paint[notes[j].part]
                now = max(0, 1 - max(0, t - when[-1]) * 2) if t > when[0] else 0
                c.line(np.column_stack([x, y]), 5 + 3 * now, mix(tint, CREAM, .6 * now), .85 if t < when[-1] else .42 + .5 * now)
                if when[0] < t < when[-1]:
                    here = np.interp(t, when, x)
                    c.glow(here, NOW, 40, tint, .6)
                    c.disc(here, NOW, 7, mix(tint, CREAM, .7))
        for k in span:
            n = notes[k]
            if n.on <= t < n.off + LIFE:
                sparks(c, n, k, t, across(k), paint[n.part])
    return draw
