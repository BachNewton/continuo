"""Open strings: what a piano's other strings do while a chord is held or pedalled.

Every note shakes all the strings a little, but a damped one can't ring. Hold a key, or
press the pedal (which lifts every damper), and those strings answer: the chord's colour
stays in the air between its notes. Ported from Composer (Novelty-World, synth/band.ts).

    y = open_strings(x, held=[(0.0, 1.5, 60), ...], pedals=[(0.0, 4.0)], amount=0.7)

Twelve strings, one per pitch class (C2 to B2), each a tuned echo that feeds back on
itself (a comb filter, which rings at its pitch and all that pitch's harmonics). All of
them hear everything; only the undamped ones are heard.
"""
import numpy as np
from scipy import signal

from . import SR
from .mix import stereo

LOW = 0.6  # one-pole low-pass in the loop: each pass loses some top, as a string does


def open_strings(x, held, pedals=(), amount=0.7, sr=SR):
    """`x` plus the strings that answer it. `held`: (start, end, midi key) per note, in
    seconds. `pedals`: (start, end) spans. `amount`: at 0.7, the
    most Composer uses, the strings sit about 40 dB under the playing, felt only in the
    gaps; 2 brings them up 9 dB. Mono in to the strings, spread left (C) to right (B)."""
    x = stereo(x).copy()
    n = len(x)
    drive = x.mean(axis=1) * 0.04
    span = lambda a, b: slice(max(0, int(a * sr)), max(0, int(b * sr)))
    pedal = np.zeros(n, bool)
    for a, b in pedals:
        pedal[span(a, b)] = True
    for note in range(12):
        free = pedal.copy()
        for a, b, key in held:
            if key % 12 == note:
                free[span(a, b)] = True
        if not free.any():
            continue
        feedback = np.where(free, 0.9985, 0.93)
        hz = 440 * 2 ** ((note + 36 - 69) / 12)
        # the loop's low-pass delays by (1 - LOW) / LOW samples: leave it out of the line
        size = round(sr / hz - (1 - LOW) / LOW)
        line, state, ring = np.zeros(size), [0.0], np.empty(n)
        for i in range(0, n, size):  # one trip round the loop at a time
            m = min(size, n - i)
            low, state = signal.lfilter([LOW], [1, LOW - 1], line[:m], zi=state)
            ring[i:i + m] = low
            line[:m] = drive[i:i + m] + low * feedback[i:i + m]
        fade = signal.lfilter([0.002], [1, -0.998], np.where(free, amount * 0.02, 0.0))
        side = (note - 5.5) / 12
        x += (ring * fade)[:, None] * [1 - side, 1 + side]
    return x
