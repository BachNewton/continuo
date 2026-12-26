"""The orrery: any piece as geometry on a wheel.

The keyboard is wound into a spiral with the home note at the top: one turn is an octave, low notes
lie near the middle, and every G is on the same spoke. So a chord is a shape on the rim, a
transposed tune is the same shape turned, and a figure of five notes going round draws five sides.
The drum is the centre. A tune that comes back retraces, in a new colour, the shape left by whoever
had it before, and joins the family tree at the left.
"""
import math
from functools import lru_cache

import numpy as np

from ink import BRICK, CREAM, DEEP, GOLD, ITALIC, NIGHT, ORANGE, SERIF, SKY, TEAL, VOICES, mix
from piece import carriers, loops, moving, spelled, themes, title_at, titles, tune

X, Y, RIM = 1060, 540, 455
FIGURES = [ORANGE, TEAL, GOLD]
WANDER = "#a4bdec"  # accompaniment that isn't a figure


def opening(notes, sides=7, most=16):
    """The start of a tune, up to so many different sides: a shape to know it by, not a tangle."""
    seen = set()
    for i, (a, b) in enumerate(zip(notes[:most], notes[1:most])):
        if a.midi != b.midi:
            seen.add(frozenset((a.midi, b.midi)))
        if len(seen) > sides:
            return notes[:i + 1]
    return notes[:most]


def ease(u):
    return u * u * (3 - 2 * u)


def colors_of(played):
    """An instrument keeps one colour for the whole piece."""
    parts = list(dict.fromkeys(s.part for s in played))
    return {p: VOICES[i % len(VOICES)] for i, p in enumerate(parts)}


def scene(piece, start, end):
    low, high = piece.span()
    INNER, STEP = 104, (RIM - 104 - 12) / (high - low)

    def spoke(pc):
        return math.radians((pc - piece.home) * 30 - 90)

    def out(midi):
        return INNER + (midi - low) * STEP

    def place(midi, x=X, y=Y, size=1.):
        return x + size * out(midi) * math.cos(spoke(midi)), y + size * out(midi) * math.sin(spoke(midi))
    figures = loops(piece)
    hands = {p: [(n.on, n.midi, k) for n, k in v] for p, v in figures.items()}
    ink = {p: FIGURES[i % 3] for i, p in enumerate(sorted(hands, reverse=True))}
    played = themes(piece)
    voice = colors_of(played)
    comet = tune(piece, played)
    lead = {id(n) for n in comet}
    under = moving(piece, comet)
    followed = [s for s in played if s.parent is not None and sum(id(n) in lead for n in s.notes) > len(s.notes) / 2]
    who = [[voice[p] for p in carriers(played, n)] or [CREAM] for n in comet]
    kicks = [n.on for n in piece.notes if n.staff in piece.drums]
    held = [n for n in piece.notes if n.length >= 4 and n.staff not in piece.drums]
    slides = []  # (held note, the one in the same part that it comes from, if that is a step or two away)
    for n in held:
        old = [m for m in held if m.staff == n.staff and abs(m.beat + m.length - n.beat) < .1 and 0 < abs(m.midi - n.midi) <= 4]
        slides.append((n, min(old, key=lambda m: abs(m.midi - n.midi), default=None)))
    chords, story = piece.chords, titles(piece)
    spiral = [place(m) for m in np.arange(low, high, .1)]
    sky = [None]

    def backdrop(c):
        if sky[0] is None or sky[0].shape != c.im.shape:
            c.im[:] = mix(DEEP, DEEP, 0)
            c.glow(X, Y, 1050, NIGHT, 1)
            for r, a in ((RIM, .5), (RIM + 6, .2)):
                c.ring(X, Y, r, 1.2, CREAM, a)
            for pc in range(12):
                u = np.array([math.cos(spoke(pc)), math.sin(spoke(pc))])
                c.line([[X, Y] + u * 104, [X, Y] + u * RIM], 1, CREAM, .07)
                c.line([[X, Y] + u * RIM, [X, Y] + u * (RIM + 6)], 1.5, CREAM, .6)
            c.line(spiral, 1.2, CREAM, .16)
            sky[0] = c.im.copy()
        c.im[:] = sky[0]

    def chord_shape(t):
        """The corners on the rim, gliding by the nearest way from the last chord to this one."""
        i = max((i for i, ch in enumerate(chords) if ch[0] <= t), default=0)
        now = sorted(chords[i][3], key=lambda pc: (pc - piece.home) % 12)
        u = ease(min(1, (t - chords[i][0]) / .45))
        if i and u < 1:
            was = chords[i - 1][3]
            pairs = [(min(was, key=lambda w: abs((pc - w + 6) % 12 - 6)), pc) for pc in now]
            corners = sorted(((b - (1 - u) * ((b - a + 6) % 12 - 6)) - piece.home) % 12 + piece.home for a, b in pairs)
        else:
            corners = [(pc - piece.home) % 12 + piece.home for pc in now]
        return corners, chords[i], now

    def hand(c, line, t, color, period):
        i = max((i for i, n in enumerate(line) if n[0] <= t), default=None)
        if i is None or t - line[i][0] > 1:
            return None
        here = place(line[i][1])
        if i + 1 < len(line) and line[i + 1][0] - line[i][0] < .4:
            u = ease((t - line[i][0]) / (line[i + 1][0] - line[i][0]))
            to = place(line[i + 1][1])
            here = (here[0] + (to[0] - here[0]) * u, here[1] + (to[1] - here[1]) * u)
        back = [n for n in line[max(0, i - 2 * period):i + 1] if t - n[0] < 2.6]
        path = [place(n[1]) for n in back] + [here]
        ages = np.array([t - n[0] for n in back] + [0])
        fade = np.clip(1 - ages / 2.6, 0, 1) ** 1.3
        # oldest first, so the newest pass over the same line is the one that shows
        c.line(path, 7 * fade + 1, color, fade * .16)
        c.line(path, 2.6, color, .15 + .8 * fade)
        for n in back[-period:]:
            age = t - n[0]
            c.disc(*place(n[1]), 6 + 7 * math.exp(-age * 7), color, 1)
        return here

    def along(s):
        """Where the tune is at second s."""
        j = max((j for j, n in enumerate(comet) if n.on <= s), default=0)
        a, b = comet[j], comet[min(j + 1, len(comet) - 1)]
        slide = max(min(.3, (b.on - a.on) * .6), 1e-6)
        u = ease(min(1, max(0, (s - (b.on - slide)) / slide)))
        (x0, y0), (x1, y1) = place(a.midi), place(b.midi)
        return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u

    @lru_cache(None)
    def meetings(pair):
        starts = [{round(t, 3) for t, _, k in hands[p] if k == 0} for p in pair]
        return sorted(starts[0] & starts[1])

    def family(c, t):
        """The tree of everyone who has had the tune now playing, each a small picture of its shape."""
        heard = [i for i, s in enumerate(played) if s.notes[0].on <= t]
        if not heard:
            return
        now = [i for i in heard if t < played[i].notes[-1].off + 4]
        theme = played[max(now or heard, key=lambda i: (i in now, id(played[i].notes[-1]) in lead, len(played[i].notes) if i in now else 0, i))].theme
        kin = [i for i in heard if played[i].theme == theme]
        deepest = max(played[i].depth for i in kin)
        rows = {}
        for i in kin:
            rows.setdefault(played[i].depth, []).append(i)
        gap = min(190, 800 / max(1, deepest))
        size = min(.2, gap / 2.6 / RIM, 380 / max(map(len, rows.values())) / 2.15 / RIM)
        spot = {}
        for d, row in rows.items():
            wide = min(170, 380 / len(row))
            for k, i in enumerate(row):
                spot[i] = (250 + (k - (len(row) - 1) / 2) * wide, 540 + (d - deepest / 2) * gap)
        for i in kin:
            s, (x, y) = played[i], spot[i]
            fresh = min(1, (t - s.notes[0].on) / .8)
            r = RIM * size
            if s.parent in spot:
                px, py = spot[s.parent]
                mid = (py + r + y - r) / 2
                top = py + r + (32 if 1 < len(rows[played[s.parent].depth]) < 4 else 0)
                way = np.array([[px, top], [px, max(top, mid)], [x, max(top, mid)], [x, y - r]])
                c.line(way, 2, CREAM, .5 * fresh)
            playing = s.notes[0].on <= t < s.notes[-1].off
            c.disc(x, y, r, mix(DEEP, SKY, .3 if playing else .12), fresh)
            c.ring(x, y, r, 1.5, voice[s.part], (.9 if playing else .4) * fresh)
            done = [n for n in opening(s.notes) if n.on <= t]
            c.line([place(n.midi, x, y, size) for n in done], 2.5, voice[s.part], 1 if playing else .75)
            for n in done[-1:]:
                c.disc(*place(n.midi, x, y, size), 5 if playing else 3, voice[s.part])
            if len(rows[s.depth]) < 4:
                side = len(rows[s.depth]) == 1
                c.text(x + (r + 12 if side else 0), y + (0 if side else r + 16), s.part, 20, voice[s.part], .9 * fresh, ITALIC, 0 if side else .5)

    def draw(c, t):
        backdrop(c)
        # The chord on the rim
        corners, chord, lit = chord_shape(t)
        fresh = math.exp(-max(0, t - chord[0]) * 1.2)
        rim = [(X + RIM * math.cos(spoke(q)), Y + RIM * math.sin(spoke(q))) for q in corners]
        c.shape(rim, SKY, .10 + .10 * fresh)
        c.line(rim + rim[:1], 1.6, CREAM, .45 + .4 * fresh)
        for x, y in rim:
            c.disc(x, y, 6, CREAM)
        for pc in range(12):
            on = pc in lit
            c.text(X + (RIM + 32) * math.cos(spoke(pc)), Y + (RIM + 32) * math.sin(spoke(pc)), spelled(pc, chord[2]),
                   26 if on else 20, CREAM, .95 if on else .28, SERIF, .5)

        # The kick: a sun, with a wave going out from each stroke
        beat = 0.
        for k in kicks:
            if 0 <= t - k < 1.5:
                age = t - k
                c.ring(X, Y, 62 + age * 300, 2.2, ORANGE, .55 * (1 - age / 1.5) ** 2)
                beat = max(beat, math.exp(-age * 9))
        c.glow(X, Y, 170 + 60 * beat, ORANGE, .35 + .3 * beat)
        for r, col in ((62, BRICK), (49, ORANGE), (35, GOLD), (20, CREAM)):
            c.disc(X, Y, r + 9 * beat * r / 62, col)

        # Held notes: each part slides from its last note to this one, and together they spell the chord
        spots = []
        for n, before in slides:
            if n.on - .1 < t < n.off + .8:
                a = min(1, (t - n.on + .1) / .4) * min(1, max(0, (n.off + .8 - t) / .8))
                x, y = place(n.midi)
                if before is not None:
                    a = min(1, max(0, (n.off + .8 - t) / .8))
                    u = ease(min(1, max(0, (t - n.on + .1) / .7)))
                    path = [place(before.midi + (n.midi - before.midi) * v) for v in np.linspace(0, u, 12)]
                    x, y = path[-1]
                    c.line(path, 5, GOLD, .8 * a * max(0, 1 - (t - n.on) / 3))
                if t < n.off:
                    spots.append((n.midi, x, y, a))
                c.ring(x, y, 17 + 1.5 * math.sin(t * 2 + n.midi), 1.5, GOLD, .7 * a)
                c.disc(x, y, 9, GOLD, a)
        spots.sort()
        if len(spots) > 1:
            c.line([p[1:3] for p in spots], 2, GOLD, [.5 * p[3] for p in spots])

        # What each tune looked like when somebody last had it: the shape to be retraced
        for s in played:
            if s in followed and s.notes[0].on - 1.5 < t < s.notes[-1].off + 1:
                was = played[s.parent]
                a = min(1, (t - s.notes[0].on + 1.5) / 1.5) * min(1, s.notes[-1].off + 1 - t)
                i = sum(n.on <= t for n in s.notes)  # the next few notes, as they went last time
                way = [place(n.midi) for n in was.notes[max(0, i - 2):i + 6]]
                c.line(way, 5, voice[was.part], .4 * a * np.linspace(1, .3, len(way)))

        # Accompaniment that wanders: each chord's shape, drawn note by note and let go
        for run in under:
            if run[0].on <= t < run[-1].off + 2:
                back = [n for n in run if t - 3 < n.on <= t]
                if back:
                    ages = np.array([t - n.on for n in back])
                    path = [place(n.midi) for n in back]
                    c.line(path, 2.6, WANDER, .9 * np.clip(1 - ages / 3, 0, 1))
                    for n, age in zip(back, ages):
                        c.disc(*place(n.midi), 4 + 8 * math.exp(-age * 5), WANDER, 1 - age / 3)

        at = {p: hand(c, line, t, ink[p], p) for p, line in hands.items()}
        at = {p: xy for p, xy in at.items() if xy}
        if len(at) > 1:
            for m in meetings(tuple(sorted(at)[:2])):
                if 0 <= t - m < 1.2:
                    age, a = t - m, (1 - (t - m) / 1.2) ** 2
                    for p in sorted(at)[:2]:
                        x, y = place(next(n[1] for n in hands[p] if abs(n[0] - m) < .002))
                        c.ring(x, y, 14 + 70 * age ** .6, 3, CREAM, a)
        for xy in at.values():
            c.disc(*xy, 9, CREAM)

        # The tune goes from note to note, drawing its shape, in the colours of those who have it
        i = max((i for i, n in enumerate(comet) if n.on <= t), default=None)
        if i is not None and t < comet[i].off + 1.5:
            owners = who[i]
            color = owners[0]
            back = np.arange(max(comet[0].on, t - 3.2), t, .008)
            pts = [along(s) for s in back] + [along(t)]
            f = np.clip(1 - (t - np.append(back, t)) / 3.2, 0, 1)
            x, y = pts[-1]
            c.line(pts, 1 + 11 * f ** 2, color, .8 * f ** 1.5)
            hit = math.exp(-(t - comet[i].on) * 5)
            c.glow(x, y, 60 + 45 * hit, color, .35 + .35 * hit)
            c.disc(x, y, 15 + 6 * hit, color)
            for j, other in enumerate(owners[1:]):
                c.ring(x, y, 25 + 9 * j + 6 * hit, 5, other)

        family(c, t)

        # Words
        words, a = title_at(story, t)
        c.text(1840, 90, words, 36, CREAM, a, ITALIC, 1.)
        c.text(1840, 980, chord[2], 52, CREAM, .95, SERIF, 1.)
        if len(at) > 1:
            a, b = sorted(at, reverse=True)[:2]
            c.text(1640, 880, str(a), 54, ink[a], .95, SERIF, 1.)
            c.text(1722, 882, "against", 26, CREAM, .6, ITALIC, .5)
            c.text(1805, 880, str(b), 54, ink[b], .95)
    return draw
