"""The weave: any piece as lines through time.

Height is pitch and distance is time: sheet music without the symbols. The held notes are bands of
colour, the going-round figures are waves whose lengths are their numbers of notes, and the tune is
the bright line, in the colour of whoever has it, with the way ahead dotted. Rings at the present
moment beat with the drum.
"""
import math

import numpy as np

from ink import BRICK, CREAM, DEEP, GOLD, ITALIC, NIGHT, ORANGE, SERIF, SKY, mix
from orrery import FIGURES, colors_of
from piece import carriers, loops, themes, tune

NOW, STEP = 640, 150  # where the present stands, and how wide a beat is
GROUND = 985


def scene(piece, start, end):
    low, high = piece.span()

    def height(midi):
        return 900 - (midi - low) * 730 / (high - low)

    hands = {p: [(n.beat, n.midi, k) for n, k in v] for p, v in loops(piece).items()}
    ink = {p: FIGURES[i % 3] for i, p in enumerate(sorted(hands, reverse=True))}
    played = themes(piece)
    voice = colors_of(played)
    line_ = tune(piece, played)
    who = [carriers(played, n) for n in line_]
    kicks = [n.beat for n in piece.notes if n.staff in piece.drums]
    b0, b1 = piece.beat(start) - 6, piece.beat(end) + 10
    starts = {p: {round(b, 3): m for b, m, k in v if k == 0} for p, v in hands.items()}
    pairs = sorted(hands)[:2]
    meets = [(b, starts[pairs[0]][b], starts[pairs[1]][b]) for b in sorted(set(starts[pairs[0]]) & set(starts[pairs[1]]))] if len(pairs) > 1 else []

    # A band for each part that holds long notes: its lowest note at each moment
    bands = []
    for staff in sorted({n.staff for n in piece.notes} - piece.drums):
        long = [n for n in piece.notes if n.staff == staff and n.length >= 2 and n.beat < b1 and n.beat + n.length > b0]
        if sum(n.length for n in long) > 12:
            at = np.arange(b0, b1, 1 / 16)
            edge = np.full(len(at), 1200.)
            for n in sorted(long, key=lambda n: -n.midi):
                edge[(at >= n.beat) & (at < n.beat + n.length)] = height(n.midi)
            soft = np.hanning(18)
            edge = np.convolve(np.pad(edge, 9, "edge"), soft / soft.sum(), "same")[9:-9]
            if not any(np.abs(edge - b[1]).mean() < 8 for b in bands):
                bands.append((at, edge))
    bands.sort(key=lambda b: b[1].mean())

    def wave(c, notes, beat, color, wide):
        runs, run = [], []
        for n in [n for n in notes if beat - 5 < n[0] < beat + 9]:
            if run and n[0] - run[-1][0] > .3:
                runs.append(run)
                run = []
            run.append(n)
        for run in runs + [run]:
            if len(run) < 2:
                continue
            bs, ys = np.array([n[0] for n in run]), np.array([height(n[1]) for n in run])
            fine = np.arange(bs[0], bs[-1], 1 / 40)
            i = np.clip(np.searchsorted(bs, fine, "right") - 1, 0, len(bs) - 2)
            y = ys[i] + (ys[i + 1] - ys[i]) * (1 - np.cos(np.pi * (fine - bs[i]) / (bs[i + 1] - bs[i]))) / 2
            xy = np.column_stack([NOW + (fine - beat) * STEP, y])
            gone = fine <= beat
            lit = np.where(gone, np.clip(1 - (beat - fine) / 5, 0, 1), .5)
            c.line(xy, np.where(gone, wide + 6, 5), DEEP, np.minimum(lit * 1.5, .6))  # a dark edge, to show over the rings
            c.line(xy, np.where(gone, wide, 2.5), color, lit)
            for b, m, k in run:
                on = beat - b
                x, a = NOW - on * STEP, (max(0, 1 - on / 5) if on >= 0 else .6)
                pop = math.exp(-on * 5) if on >= 0 else 0
                if pop > .05:
                    c.glow(x, height(m), 50, color, .6 * pop)
                c.disc(x, height(m), 4 + 9 * pop, mix(color, CREAM, pop), a)

    def draw(c, t):
        beat = piece.beat(t)
        rows = np.linspace(0, 1, c.h, dtype=np.float32)[:, None, None]
        c.im[:] = mix(DEEP, DEEP, 0) * (1 - rows) + mix(NIGHT, BRICK, .28) * rows
        pulse = max([math.exp(-(beat - k) * 7) for k in kicks if 0 <= beat - k < 1] or [0])
        for r, col, a in ((330, BRICK, .22), (262, BRICK, .55), (200, ORANGE, .85), (142, GOLD, 1), (86, CREAM, 1)):
            c.disc(NOW, 600, r + 14 * pulse, col, a)

        px = np.arange(c.w) / c.k
        for i, (at, edge) in enumerate(bands):
            far = 1 - i / max(1, len(bands) - 1)
            top = np.interp(beat + (px - NOW) / STEP, at, edge)
            c.under(top, mix(mix(DEEP, NIGHT, .2), mix(SKY, BRICK, .3), far * .72), .93)
            c.line(np.column_stack([px, top])[::4], 2, CREAM, .22 + .2 * far)

        for b, y0, y1 in meets:
            on = beat - b
            if -9 < on < 5:
                x, a = NOW - on * STEP, (.8 * max(0, 1 - on / 5) if on >= 0 else .3)
                c.line([[x, height(y0)], [x, height(y1)]], 1.5, CREAM, a)
                if 0 <= on < 1.2:
                    for y in (y0, y1):
                        c.ring(x, height(y), 12 + 50 * on ** .6, 2.5, CREAM, (1 - on / 1.2) ** 2)
        for p in sorted(hands, reverse=True):
            wave(c, hands[p], beat, ink[p], 5)

        # The tune
        bs, ys = np.array([n.beat for n in line_]), np.array([height(n.midi) for n in line_])

        def flow(b):
            j = np.clip(np.searchsorted(bs, b, "right") - 1, 0, len(bs) - 2)
            u = np.clip((b - bs[j + 1]) / np.minimum(bs[j + 1] - bs[j], 1) + 1, 0, 1)
            return ys[j] + (ys[j + 1] - ys[j]) * u * u * (3 - 2 * u)

        def owners(b):
            return [voice[p] for p in who[max(0, int(np.searchsorted(bs, b + 1e-6, "right")) - 1)]] or [CREAM]
        for b in np.arange(max(bs[0], math.ceil((beat + .1) * 6) / 6), min(beat + 9, bs[-1]), 1 / 6):
            c.disc(NOW + (b - beat) * STEP, flow(b), 2.4, owners(b)[0], .6)
        back = np.arange(max(bs[0], beat - 5), min(beat, bs[-1]), 1 / 40)
        if len(back) > 1:
            f = 1 - (beat - back) / 5
            for k, color in reversed(list(enumerate(owners(beat)))):
                c.line(np.column_stack([NOW + (back - beat) * STEP, flow(back) + 7 * k]), 2 + 5 * f, color, .95 * f)
        for n in line_:
            on = beat - n.beat
            if -9 < on < 0:
                c.ring(NOW - on * STEP, height(n.midi), 9, 2, owners(n.beat)[0], .85)
            elif 0 <= on < 5:
                c.disc(NOW - on * STEP, height(n.midi), 7 + 6 * math.exp(-on * 4), owners(n.beat)[0], 1 - on / 5)
        if bs[0] <= beat <= bs[-1] + 4:
            color, y = owners(beat)[0], float(flow(beat))
            c.glow(NOW, y, 90, color, .45)
            c.disc(NOW, y, 15, color)

        # Below: a post for each stroke of the drum, and the chords
        c.line([[0, GROUND], [1920, GROUND]], 1.5, CREAM, .35)
        for k in kicks:
            on = beat - k
            if -9 < on < 5:
                hit = math.exp(-on * 5) if on >= 0 else 0
                c.line([[NOW - on * STEP, GROUND], [NOW - on * STEP, GROUND - 14 - 34 * hit]], 4 + 3 * hit,
                       mix(GOLD, CREAM, hit), 1 if hit > .05 else (.7 if on < 0 else .3))
        chords = [ch for i, ch in enumerate(piece.chords) if -14 < beat - ch[1] < 9 and (not i or piece.chords[i - 1][2] != ch[2])]
        for i, ch in enumerate(chords):
            x = NOW + (ch[1] - beat) * STEP
            past = i + 1 < len(chords) and chords[i + 1][1] <= beat
            now = ch[1] <= beat and not past
            if now:  # the chord in force waits at the present until the next one arrives
                x = max(x, min(NOW, NOW + (chords[i + 1][1] - beat) * STEP - 260 if i + 1 < len(chords) else NOW))
            c.text(x, GROUND + 45, ch[2], 38, CREAM, 1 if now else .2 if past else .45, SERIF)

        x = 90  # who has the tune
        for part in who[max(0, int(np.searchsorted(bs, beat, "right")) - 1)]:
            c.disc(x + 8, 152, 8, voice[part])
            c.text(x + 28, 152, part, 26, voice[part], .95, ITALIC)
            x += 60 + 13 * len(part)
        if piece.sections and piece.sections[0][0] <= t:
            s = max(s for s in piece.sections if s[0] <= t)
            c.text(90, 90, s[2], 40, CREAM, min(1, max(0, (t - s[0]) / .6)), ITALIC)
    return draw
