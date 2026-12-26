"""The roll: a piano roll that knows what the notes mean.

Ahead of the line is the score: thin wires. Behind it is the sound: each wire swells to the loudness
its instrument really had, moment by moment, from the solo recordings.
Colour is distance from home round the circle of fifths: home is gold, its near neighbours are orange
and green, and the far side is blue and violet. In place of a keyboard there are lanes for the notes
of the chord, which bend into the lanes of the next one.
Below is the whole piece at once, with an arc from each return of a tune to the time before.
"""
import math
from functools import lru_cache

import numpy as np

from ink import CREAM, DEEP, ITALIC, NIGHT, SERIF, mix
from piece import carriers, loops, loudness, spelled, themes, title_at, titles, tune

NOW, STEP = 560, 112
TOP, BOTTOM = 120, 775
MAP = (90, 1830, 935, 1035)  # the whole piece: left, right, top, bottom


@lru_cache(None)
def hue(fifths):
    """The colour of a note that many fifths from home, equally bright all the way round (OKLCH)."""
    h, l, chroma = math.radians(78 + 30 * fifths), .77, .125
    a, b = chroma * math.cos(h), chroma * math.sin(h)
    lms = [(l + .3963377774 * a + .2158037573 * b) ** 3, (l - .1055613458 * a - .0638541728 * b) ** 3,
           (l - .0894841775 * a - 1.291485548 * b) ** 3]
    lin = np.array([[4.0767416621, -3.3077115913, .2309699292], [-1.2684380046, 2.6097574011, -.3413193965],
                    [-.0041960863, -.7034186147, 1.707614701]]) @ lms
    lin = lin.clip(0, 1)
    return tuple(np.where(lin <= .0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - .055))


def scene(piece, start, end):
    low, high = piece.span()
    tall = (BOTTOM - TOP) / (high - low)

    def y_of(midi):
        return BOTTOM - (np.asarray(midi) - low) * tall

    def color(pc):
        return hue((pc - piece.home) * 7 % 12)

    played, story = themes(piece), titles(piece)
    lead = tune(piece, played)
    leading = {id(n) for n in lead}
    who = [carriers(played, n) for n in lead]
    figures = loops(piece)
    figure_notes = {id(n) for v in figures.values() for n, _ in v}
    loud, rate = loudness(piece), 50
    kicks = [n for n in piece.notes if n.staff in piece.drums]
    notes = [n for n in piece.notes if n.staff not in piece.drums]
    onsets = np.array([n.beat for n in notes])
    longest = max(n.length for n in notes)
    last = max(n.beat + n.length for n in piece.notes)
    chords = [ch for i, ch in enumerate(piece.chords) if not i or piece.chords[i - 1][3] != ch[3]]
    names = [ch for i, ch in enumerate(piece.chords) if not i or piece.chords[i - 1][2] != ch[2]]
    lanes = [[m for m in range(low - 1, high + 2) if m % 12 in ch[3]] for ch in chords]
    base = [None]

    def across(beat):
        return MAP[0] + (MAP[1] - MAP[0]) * beat / last

    def small(midi):
        return MAP[3] - 4 - (midi - low) / (high - low) * (MAP[3] - MAP[2] - 8)

    def backdrop(c):
        """What doesn't move, drawn once: the whole piece in small."""
        if base[0] is None or base[0].shape != c.im.shape:
            c.im[:] = mix(DEEP, NIGHT, .35)
            for i, ch in enumerate(chords):
                x0, x1 = across(ch[1]), across(chords[i + 1][1] if i + 1 < len(chords) else last)
                c.shape([[x0, MAP[2]], [x1, MAP[2]], [x1, MAP[3]], [x0, MAP[3]]], color(ch[3][0]), .2)
            for n in notes:
                y = small(n.midi)
                c.line([[across(n.beat), y], [across(n.beat + n.length), y]], 2.4 if id(n) in leading else 1.3, color(n.midi), .95 if id(n) in leading else .5)
            base[0] = c.im.copy()
        c.im[:] = base[0]

    def arcs(c, beat):
        for s in played:
            if s.parent is None or s.notes[0].midi < (low + high) / 2:
                continue
            a, b = across(played[s.parent].notes[0].beat), across(s.notes[0].beat)
            on = s.notes[0].beat <= beat
            now = on and beat < s.notes[-1].beat + s.notes[-1].length
            u = np.linspace(0, math.pi, 60)
            high_ = min(52, 12 + (b - a) * .07)
            pts = np.column_stack([(a + b) / 2 - np.cos(u) * (b - a) / 2, MAP[2] - 3 - np.sin(u) * high_])
            c.line(pts, 3 if now else 1.4, CREAM, .95 if now else .4 if on else .13)

    def swell(n, beats):
        """How thick a note is at each beat: the real loudness of its instrument just then."""
        t = np.interp(beats, clock_b, clock_s)
        e = loud.get(n.part)
        if e is None:
            return np.exp(-(t - n.on) * .8)
        return np.interp(t, np.arange(len(e)) / rate, e)

    clock_b, clock_s = np.array(piece.clock).T

    def draw(c, t):
        backdrop(c)
        beat = piece.beat(t)
        left, right = beat - NOW / STEP - .2, beat + (1920 - NOW) / STEP + .2
        x_of = lambda b: NOW + (np.asarray(b) - beat) * STEP

        # The lanes: the chord as the ground the notes stand on
        i0 = max((i for i, ch in enumerate(chords) if ch[1] <= left), default=0)
        for i in range(i0, len(chords)):
            b0 = chords[i][1]
            b1 = chords[i + 1][1] if i + 1 < len(chords) else last
            if b0 > right:
                break
            here = chords[i][1] <= beat < b1
            for m in lanes[i]:
                was = min(lanes[i - 1], key=lambda w: abs(w - m)) if i else m
                bend = min(.75, (b1 - b0) / 2)
                bs = np.append(b0 + np.linspace(0, bend, 10), b1) + tall * .5 / STEP * np.append(np.ones(10), -1)
                u = np.linspace(0, 1, 10)
                step = np.append(u * u * (3 - 2 * u), 1)
                ys = y_of(was + (m - was) * step if abs(was - m) <= 2 else np.full(11, m))
                fade = 1 if abs(was - m) <= 2 else np.append(u, 1)
                c.line(np.column_stack([x_of(bs), ys]), tall * .92, color(m), (.23 if here else .1) * fade)

        # What each figure and the tune look like as one line
        for v in figures.values():
            run = []
            for n, _ in v + [(None, 0)]:
                if n is None or run and n.beat - run[-1].beat > .4:
                    if len(run) > 1:
                        c.line(np.column_stack([x_of([m.beat for m in run]), y_of([m.midi for m in run])]), 1.5, CREAM, .3)
                    run = []
                if n is not None and left < n.beat < right:
                    run.append(n)

        shown = range(np.searchsorted(onsets, left - longest), np.searchsorted(onsets, right))
        for k in sorted(shown, key=lambda k: id(notes[k]) in leading):
            n = notes[k]
            b0, b1 = n.beat, n.beat + n.length * .94
            if b1 < left:
                continue
            first, y, tint = id(n) in leading, float(y_of(n.midi)), color(n.midi)
            if b1 > beat:  # still to come: a wire
                c.line([[x_of(max(b0, beat)), y], [x_of(b1), y]], 3.4 if first else 2, tint, .95 if first else .6)
                if b0 > beat:
                    c.disc(x_of(b0), y, 5 if first else 3, tint, .95 if first else .6)
            if b0 <= beat:  # already sounding: what it really sounded like
                bs = np.arange(max(b0, left), min(b1, beat), .05)
                bs = np.append(bs, min(b1, beat))
                size = 24 if first else 17
                wide = 2.5 + size * np.clip(swell(n, bs), 0, 1.3) ** .8 * np.clip((bs - b0) / .04 + .5, 0, 1)
                if len(bs) > 1:
                    c.line(np.column_stack([x_of(bs), np.full(len(bs), y)]), wide, tint if not first else mix(tint, CREAM, .35), 1 if first else .8)
                hit = math.exp(-(beat - b0) * 4)
                if hit > .03:
                    c.glow(NOW, y, 34 + 40 * hit + 25 * first, tint, .75 * hit)
                if beat < b1:
                    c.disc(NOW, y, 5 + 6 * hit + 3 * first, mix(tint, CREAM, .6))

        near = [n for n in lead if left - 4 < n.beat < right + 4]
        if len(near) > 1:
            pts = [p for n in near for p in ([x_of(n.beat), y_of(n.midi)], [x_of(n.beat + n.length * .9), y_of(n.midi)])]
            gaps = [k for k in range(1, len(near)) if near[k].beat - near[k - 1].beat - near[k - 1].length > 1]
            for a, b in zip([0] + gaps, gaps + [len(near)]):
                c.line(pts[2 * a:2 * b], 1.6, CREAM, .6)

        # The drum
        for k in kicks:
            if left < k.beat < right:
                on = beat - k.beat
                hit = math.exp(-on * 4) if on >= 0 else 0
                c.disc(x_of(k.beat), 808, 4 + 9 * hit, CREAM, .95 if hit > .05 else .55 if on < 0 else .3)
        beatnow = max([math.exp(-(beat - k.beat) * 5) for k in kicks if 0 <= beat - k.beat < 2] or [0])
        c.line([[NOW, TOP - 20], [NOW, 822]], 1.5 + 3 * beatnow, CREAM, .5 + .4 * beatnow)

        # The keyboard, but only the keys in use
        i = max((i for i, ch in enumerate(chords) if ch[1] <= beat), default=0)
        c.shape([[0, TOP - 30], [62, TOP - 30], [62, 790], [0, 790]], mix(DEEP, NIGHT, .35), .8)
        aside = False
        for k, m in enumerate(lanes[i]):
            aside = k > 0 and m - lanes[i][k - 1] < 2 and not aside  # two keys side by side: step one out
            if low <= m <= high:
                c.text(18 if aside else 40, float(y_of(m)), spelled(m, chords[i][2]), 17, color(m), .95, SERIF, .5)

        for k, ch in enumerate(names):
            nxt = names[k + 1][1] if k + 1 < len(names) else last
            if nxt > left and ch[1] < right:
                now = ch[1] <= beat < nxt
                x = float(x_of(ch[1]))
                if now:
                    x = max(x, min(NOW + 14, float(x_of(nxt)) - 200))
                c.text(x, 852, ch[2], 34, color(ch[3][0]), 1 if now else .5 if ch[1] > beat else .25)

        arcs(c, beat)
        x = across(beat)
        c.shape([[x, MAP[2] - 6], [MAP[1] + 2, MAP[2] - 6], [MAP[1] + 2, MAP[3] + 4], [x, MAP[3] + 4]], mix(DEEP, NIGHT, .35), .45)
        c.line([[x, MAP[2] - 8], [x, MAP[3] + 6]], 2.5, CREAM)

        words, a = title_at(story, t)
        c.text(90, 58, words, 38, CREAM, a, ITALIC)
        j = max((j for j, n in enumerate(lead) if n.on <= t), default=None)
        if j is not None and t < lead[j].off + 1:
            c.text(1830, 58, " and ".join(filter(None, [", ".join((who[j] or [lead[j].part])[:-1]), (who[j] or [lead[j].part])[-1]])), 28, CREAM, .8, ITALIC, 1.)
    return draw
