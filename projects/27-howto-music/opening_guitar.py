"""Bars 3 to 12 of draft 2 with other guitars. Kyle: "If the guitar and the piano are just doing the same thing ... it should do
the same thing, but it doesn't have to hit all the notes", then "another idea we could try is the guitar does chords instead of
arpeggios".

Also in all of them, from his notes on draft 2: his tune played firmer and on top, violins lower, the heartbeat fading in from 9,
and the guitar's low notes boosted more than its high ones.

    .venv\\Scripts\\python projects\\27-howto-music\\opening_guitar.py
"""
from fractions import Fraction as F

import numpy as np

import choices as ch
import journey_2 as q
import low_guitar
import taking_turns as tt
from continuo import SR, muse
from continuo.mix import eq_stereo, lufs
from continuo.sampler import midi
from continuo.score import RENDERS
from tremolo_pizz import BEAT

ch.DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 2.parts"
A, B = 3, 12
ROLL = .035
CHORDS = {5: "g2 b2 e3 g3", 6: "g2 c3 eb3 g3", 7: "e2 b2 d3 g3 b3", 8: "a2 c3 g3 b3", 9: "a2 d3 g3 c4", 10: "a2 d3 f#3 c4"}
LAND = "g2 b2 d3 g3 b3"
KEEP = (0, 3, 4, 6, 9)  # of his twelve triplets: every beat, and the top of the figure


def events(how):
    """[(measure, beat, name, beats it rings, gain)]"""
    out = []
    for m, grip in CHORDS.items():
        ks = grip.split()
        if how == "arpeggio":
            row = low_guitar.his_left_hand()[m - 3]
            out += [(m, float(row[i][0]), row[i][1], 4 - float(row[i][0]), 1 if i == 0 else .75) for i in KEEP]
        elif how == "chords":
            out += [(m, i * ROLL / BEAT, k, 4, 1 if i == 0 else .8) for i, k in enumerate(ks)]
        else:  # the bass note on one, the rest of the chord on three
            out += [(m, 0, ks[0], 4, 1)] + [(m, 2 + i * ROLL / BEAT, k, 2, .8) for i, k in enumerate(ks[1:])]
    return out + [(11, i * ROLL / BEAT, k, 6, .85) for i, k in enumerate(LAND.split())]


def cents(y, k):
    """How far a recorded note is from its pitch: its first three partials, weighed by their strength."""
    seg, n = y[round(.15 * SR):round(2.5 * SR)].mean(axis=1), 1 << 20
    spec, hz = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n)), np.fft.rfftfreq(n, 1 / SR)
    found = []
    for h in (1, 2, 3):
        f = 440 * 2 ** ((midi(k) - 69) / 12) * h
        near = (hz > f * 2 ** (-.6 / 12)) & (hz < f * 2 ** (.6 / 12))
        found.append((1200 * np.log2(hz[near][spec[near].argmax()] / f), spec[near].max()))
    return float(np.average([c for c, _ in found], weights=[w for _, w in found]))


def guitar(c, wanted):
    """Every pitch is recorded once, ringing; then each note is put on its own beat by its measured attack."""
    names = sorted({k for _, _, k, _, _ in wanted}, key=midi)
    x = low_guitar.played([(F(8 * i), k, 42, 6 * BEAT, i * 8 * BEAT + .1) for i, k in enumerate(names)], "Acoustic Nylon")
    one, heard = {}, []
    for i, k in enumerate(names):
        y = x[round((i * 8 * BEAT) * SR):][:round(7.8 * BEAT * SR)]
        off = cents(y, k)
        # in tune, by reading the recording faster or slower; and every pitch as loud as the others before the ear's correction
        at = np.arange(int(len(y) * 2 ** (off / 1200)) - 1) * 2 ** (-off / 1200)
        y = np.stack([np.interp(at, np.arange(len(y)), y[:, j]) for j in (0, 1)], axis=1)
        y = y * 10 ** ((-30 - lufs(y[:round(2 * SR)])) / 20)
        one[k] = y, low_guitar.attack(y)
        heard.append((k, round(off), round(cents(y, k))))
    print("  cents off, before and after:", heard)
    out = np.zeros((c.size + 8 * SR, 2))
    for m, beat, k, rings, gain in wanted:
        y, late = one[k]
        low = 5 * np.clip((55 - midi(k)) / 15, 0, 1)  # dB: the ear hears low notes less, so E2 gets the most
        n = min(len(y), round((rings * BEAT + .15 + late) * SR))
        y = y[:n] * np.clip((n - np.arange(n)) / (.12 * SR), 0, 1)[:, None]
        a = round((ch.Loop.LEAD + ((m - A) * 4 + beat) * BEAT - late) * SR)
        out[a:a + n] += y * gain * 10 ** (low / 20)
    return eq_stereo(out[:c.size], ("peak", 1100, .8, 3))


def tune(notes):
    """The right hand with a firmer touch than the pp it had."""
    band, cache = muse.BAND["piano"], muse.CACHE
    muse.BAND["piano"], muse.CACHE = (*band[:2], "Muse Keys/Soft Piano"), RENDERS / ".muse" / "soft"
    try:
        return tt.centred(tt.unhissed(muse.piano(notes, 64, touch="p")))
    finally:
        muse.BAND["piano"], muse.CACHE = band, cache


def main():
    c = ch.Cut(A, B)
    s = c.stems
    his = s["Piano"]
    rh, lh = c.fit(tune(c.notes(q.L["rh"]))), c.fit(tt.soft_piano(c.notes(q.L["lh"]), 64))
    mid = rh.mean(axis=1, keepdims=True)
    rh = mid + .4 * (rh - mid)
    rest = {k: x for k, x in s.items() if k not in ("Piano", "Guitar", "Violins", "Heartbeat")}
    rest |= {"Violins": s["Violins"] * 10 ** (-3 / 20), "Heartbeat": s["Heartbeat"] * c.gain((8.9, -80), (9, -26), (11, -12), (13, -6)),
             "rh": ch.wet(c.like(rh, his, 3, 10, 0)), "lh": ch.wet(c.like(lh, his, 3, 10, -3) * c.gain((4.8, 0), (5, -1)))}
    print("his tune", round(c.level(rest["rh"], 5, 10), 1), "left hand", round(c.level(rest["lh"], 5, 10), 1), "before, both", round(c.level(his, 5, 10), 1))
    for i, how in enumerate(("arpeggio", "chords", "bass then chord"), 1):
        g = ch.wet(c.like(guitar(c, events(how)), his, 5, 10, -1))
        c.save(f"opening-guitar-tuned-{i}-{how.replace(' ', '-')}", rest | {"guitar": g})


if __name__ == "__main__":
    main()
