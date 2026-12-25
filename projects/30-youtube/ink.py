"""Drawing on a float picture: soft-edged shapes, fast enough for video, and letters from Pillow.

A picture is an (h, w, 3) float32 array in 0..1. Sizes are in the units of a 1080-line frame;
Canvas scales them to whatever it is drawing.
"""
import re
from functools import lru_cache

import numpy as np
from numba import njit
from PIL import Image, ImageDraw, ImageFont

NIGHT, DEEP = "#16213d", "#0e1730"
CREAM, ORANGE, TEAL, GOLD, BRICK, SKY = "#f3e6c8", "#ee7b3c", "#58b8a6", "#e8b04a", "#c2483a", "#6d8fc9"
# One colour for each instrument that carries a tune. Orange and teal belong to the figures.
VOICES = [CREAM, "#e58fa8", "#a9c96b", "#8fb0ee", GOLD, "#c79be0", "#d9c7a0", "#7fd0d8"]
FONTS = "C:/Windows/Fonts/"
SERIF, ITALIC, SIGNS = FONTS + "constan.ttf", FONTS + "constani.ttf", FONTS + "seguisym.ttf"


def rgb(c):
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) if isinstance(c, str) else np.asarray(c, np.float32)


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


@njit(cache=True, fastmath=True)
def _disc(im, x, y, r, soft, c, a):
    h, w, _ = im.shape
    for j in range(max(0, int(y - r - soft - 1)), min(h, int(y + r + soft + 2))):
        for i in range(max(0, int(x - r - soft - 1)), min(w, int(x + r + soft + 2))):
            d = np.sqrt((i - x) ** 2 + (j - y) ** 2)
            v = (r - d) / soft + .5
            if v > 0:
                v = min(v, 1.) * a
                for k in range(3):
                    im[j, i, k] += (c[k] - im[j, i, k]) * v


@njit(cache=True, fastmath=True)
def _glow(im, x, y, r, c, a):
    h, w, _ = im.shape
    for j in range(max(0, int(y - r)), min(h, int(y + r + 1))):
        for i in range(max(0, int(x - r)), min(w, int(x + r + 1))):
            d = ((i - x) ** 2 + (j - y) ** 2) / (r * r)
            if d < 1:
                v = (1 - d) ** 3 * a
                for k in range(3):
                    im[j, i, k] += (c[k] - im[j, i, k]) * v


@njit(cache=True, fastmath=True)
def _ring(im, x, y, r, t, c, a):
    h, w, _ = im.shape
    for j in range(max(0, int(y - r - t - 1)), min(h, int(y + r + t + 2))):
        for i in range(max(0, int(x - r - t - 1)), min(w, int(x + r + t + 2))):
            v = t / 2 + .5 - abs(np.sqrt((i - x) ** 2 + (j - y) ** 2) - r)
            if v > 0:
                v = min(v, 1.) * min(t, 1.) * a
                for k in range(3):
                    im[j, i, k] += (c[k] - im[j, i, k]) * v


@njit(cache=True, fastmath=True)
def _stroke(im, cover, p, t, al, c):
    """One line through the points p, t[i] wide and al[i] strong at each; it never darkens itself."""
    h, w, _ = im.shape
    x0 = max(0, int(p[:, 0].min() - t.max() - 2)); x1 = min(w, int(p[:, 0].max() + t.max() + 3))
    y0 = max(0, int(p[:, 1].min() - t.max() - 2)); y1 = min(h, int(p[:, 1].max() + t.max() + 3))
    if x1 <= x0 or y1 <= y0:
        return
    cover[y0:y1, x0:x1] = 0
    for s in range(len(p) - 1):
        ax, ay, bx, by = p[s, 0], p[s, 1], p[s + 1, 0], p[s + 1, 1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        m = max(t[s], t[s + 1]) / 2 + 1
        for j in range(max(y0, int(min(ay, by) - m)), min(y1, int(max(ay, by) + m + 2))):
            for i in range(max(x0, int(min(ax, bx) - m)), min(x1, int(max(ax, bx) + m + 2))):
                u = 0. if l2 == 0 else min(1., max(0., ((i - ax) * dx + (j - ay) * dy) / l2))
                d = np.sqrt((i - ax - u * dx) ** 2 + (j - ay - u * dy) ** 2)
                wide = t[s] + (t[s + 1] - t[s]) * u
                v = min(1., max(0., wide / 2 + .5 - d)) * min(wide, 1.) * (al[s] + (al[s + 1] - al[s]) * u)
                if v > cover[j, i]:
                    cover[j, i] = v
    for j in range(y0, y1):
        for i in range(x0, x1):
            v = cover[j, i]
            if v > 0:
                for k in range(3):
                    im[j, i, k] += (c[k] - im[j, i, k]) * v


@njit(cache=True, fastmath=True)
def _under(im, top, c, a):
    """Fill everything below the line y = top[x]."""
    h, w, _ = im.shape
    for i in range(w):
        for j in range(max(0, int(top[i])), h):
            v = min(1., j + .5 - top[i]) * a
            if v > 0:
                for k in range(3):
                    im[j, i, k] += (c[k] - im[j, i, k]) * v


@lru_cache(4000)
def _word(text, font, size, track):
    f, signs = ImageFont.truetype(font, size), ImageFont.truetype(SIGNS, round(size * .82))
    runs = list(text) if track else re.findall("[♯♭]|[^♯♭]+", text)
    fonts = [signs if r in "♯♭" else f for r in runs]
    wide = [g.getlength(r) * (.92 if g is signs else 1) + track for r, g in zip(runs, fonts)]
    im = Image.new("L", (int(sum(wide)) + size, int(size * 1.6)))
    d, x = ImageDraw.Draw(im), size // 4
    for r, g, w in zip(runs, fonts, wide):
        d.text((x - (size * .01 if g is signs else 0), size * 1.12 - (size * .06 if g is signs else 0)), r, font=g, fill=255, anchor="ls")
        x += w
    return np.asarray(im, np.float32) / 255, sum(wide) - track


class Canvas:
    def __init__(self, w, h):
        self.w, self.h, self.k = w, h, h / 1080
        self.im = np.zeros((h, w, 3), np.float32)
        self.cover = np.zeros((h, w), np.float32)

    def disc(self, x, y, r, c, a=1., soft=1.):
        _disc(self.im, x * self.k, y * self.k, r * self.k, max(1., soft * self.k), rgb(c), a)

    def glow(self, x, y, r, c, a=.5):
        _glow(self.im, x * self.k, y * self.k, r * self.k, rgb(c), a)

    def ring(self, x, y, r, t, c, a=1.):
        _ring(self.im, x * self.k, y * self.k, r * self.k, t * self.k, rgb(c), a)

    def line(self, pts, t, c, a=1.):
        p = np.asarray(pts, np.float64) * self.k
        if len(p) > 1:
            wide, al = (np.broadcast_to(np.asarray(v, np.float64), len(p)).copy() for v in (t, a))
            _stroke(self.im, self.cover, p, wide * self.k, al, rgb(c))

    def under(self, top, c, a=1.):
        _under(self.im, np.asarray(top, np.float64) * self.k, rgb(c), a)

    def shape(self, pts, c, a=1.):
        """A filled polygon."""
        p = np.asarray(pts) * self.k
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 2, [self.w, self.h])
        m = Image.new("L", ((x1 - x0) * 3, (y1 - y0) * 3))
        ImageDraw.Draw(m).polygon([tuple(q) for q in (p - [x0, y0] + .5) * 3], fill=255)
        m = np.asarray(m.reduce(3), np.float32)[..., None] / 255 * a
        self.im[y0:y1, x0:x1] += (rgb(c) - self.im[y0:y1, x0:x1]) * m

    def text(self, x, y, words, size, c, a=1., font=SERIF, align=0., track=0.):
        """align 0 starts at x, .5 centres on it, 1 ends at it. y is the middle of the line."""
        if a <= 0 or not words:
            return
        size = round(size * self.k)
        m, wide = _word(words, font, size, track * self.k)
        x = round(x * self.k - align * wide - size // 4)
        y = round(y * self.k - size * .72)
        sy, sx = slice(max(0, y), min(self.h, y + m.shape[0])), slice(max(0, x), min(self.w, x + m.shape[1]))
        if sx.stop <= sx.start or sy.stop <= sy.start:
            return
        m = m[sy.start - y:sy.stop - y, sx.start - x:sx.stop - x, None] * a
        self.im[sy, sx] += (rgb(c) - self.im[sy, sx]) * m
