"""Five sketches for quiet how-to background music: one idea each, eight bars, then the
first chord again, so the turn back to the beginning is heard.

    1-handed-down  Glass: one broken-chord pattern; the piano hands it on to the harp
    2-parlour      Gershwin: lazy swung chords, the bass climbing by half steps
    3-cradle       Chopin and Rachmaninoff: a rocking left hand, a cello leaning through
                   one inner voice
    4-orbit        1970s space: an old upright on worn tape, lydian chords, a music box
    5-horizon      Debussy: chords sliding in parallel over a long low note, harp in the gaps

There is no tune in any of them, on purpose: a voice will be talking over the top.

    .venv\\Scripts\\python projects\\27-howto-music\\sketches.py [name ...]
"""
import math
import sys
from fractions import Fraction as F

import numpy as np
import soundfile as sf

from continuo import SR
from continuo.audio_io import write_wav
from continuo.fx import eq
from continuo.mix import lufs, match_lufs, tape
from continuo.sampler import midi, vsco
from continuo.score import Piece, by_staff

OUT = "27-howto-music"
BARS = 8


class Quiet(Piece):
    """A Piece played gently and in strict time: every note on the beat, chords struck
    together. The life is in the touch: each four-bar phrase swells a little, and no two
    notes are quite as loud."""

    # seconds a note starts early, by staff and articulation: it takes that long to speak
    EARLY = {("vc", "sus"): 0.15, ("va", "sus"): 0.15}

    def __init__(self, *args, finish=None, **kw):
        super().__init__(*args, **kw)
        self.finish = finish
        self.mixed = None  # the parts, once balance() has played and levelled them

    def when(self, beat):
        return 0.2 + float(beat) * 60 / self.bpm

    def play(self, onset, keys, vel, dur, until=None, staff=None, art="sus", roll=0.0):
        """`until`: the beat where the pedal lifts. `roll`: seconds between chord notes,
        for the closing chord only: anywhere else it blurs the beat."""
        keys = [keys] if isinstance(keys, str) else list(keys)
        until = until if until is not None else onset + dur
        staff = staff or ("rh" if np.mean([midi(k) for k in keys]) >= 60 else "lh")
        swell = 5 * math.sin(math.pi * (float(onset) % 16) / 16)
        for i, k in enumerate(keys):
            early = self.EARLY.get((staff, art), 0)
            t = self.when(onset) + i * roll - early
            v = int(vel + swell + self.rng.gauss(0, 1.8))
            self.add(onset, k, v, dur, staff=staff, art=art, at=t, secs=self.when(until) - early - t)

    def balance(self, **below):
        """Set each part's loudness in LU relative to the piano: balance(vc=-10)."""
        self.mixed = by_staff(super().stems())
        level = {k: lufs(x) for k, x in self.mixed.items()}
        for part, lu in below.items():
            self.mixed[part] = self.mixed[part] * 10 ** ((level["piano"] + lu - level[part]) / 20)

    def stems(self):
        return self.mixed or super().stems()

    def audio(self, verb=0.26):
        x = super().audio(verb)
        return self.finish(x) if self.finish else x


def handed_down(first="rh", second="harp", guitar="sus", back=2):
    """`first` and `second` have the pattern for four bars each. While the piano isn't
    playing it ("rh"), the piano holds the chord. `guitar`: "sus" is the softly
    fingered one, "firm" the first one we tried, and "crafter", "mdm" and "modern" the
    steel strings. `back`: how far the harp or guitar
    sits below the piano, in LU."""
    p = Quiet("Handed down", bpm=78, key_sharps=-3)
    chords = [  # bass, the three notes that rock
        ("Ebadd9", ["eb2", "bb2"], ["g3", "bb3", "f4"]),
        ("Cm7", ["c2", "g2"], ["g3", "bb3", "eb4"]),
        ("Abmaj7", ["ab1", "eb2"], ["g3", "c4", "eb4"]),
        ("Ab6", ["ab1", "eb2"], ["f3", "c4", "eb4"]),
        ("Eb/G", ["g1", "eb2"], ["g3", "bb3", "eb4"]),
        ("Abm6", ["ab1", "eb2"], ["f3", "cb4", "eb4"]),
        ("Bb9sus", ["bb1", "f2"], ["ab3", "c4", "eb4"]),
        ("Bb9", ["bb1", "f2"], ["ab3", "c4", "d4"]),
    ]
    for bar, (name, bass, tri) in enumerate(chords):
        t = bar * 4
        p.chord(t, name)
        p.play(t, bass, 46, 4, staff="lh")
        hands = first if bar < 4 else second
        if hands != "rh":
            p.play(t, tri, 36, 4, staff="rh")
        for i, k in enumerate([0, 2, 1, 0, 2, 1, 0, 2]):  # 3+3+2: it tilts, never marches
            p.play(t + F(i, 2), tri[k], (47, 0, 41, 45)[0 if i == 0 else 3 if i in (3, 6) else 2],
                   F(1, 2), until=t + 4, staff=hands,
                   art=guitar if hands == "gtr" else "sus")
    p.chord(32, "Ebadd9")
    p.play(32, ["eb2", "bb2", "g3", "bb3", "f4"], 40, 4, until=38, roll=0.06)
    p.balance(**{part: -back for part in (first, second) if part != "rh"})
    return p


def parlour():
    p = Quiet("Parlour", bpm=68, key_sharps=-1)
    chords = [  # bass, its answer on beat 3, right hand
        ("F69", "f2", "c3", ["a3", "d4", "g4"]),
        ("F#dim7", "f#2", "c3", ["a3", "eb4", "f#4"]),
        ("Gm9", "g2", "d3", ["bb3", "f4", "a4"]),
        ("C9", "c2", "g2", ["bb3", "d4", "e4"]),
        ("Am7", "a2", "e3", ["c4", "e4", "g4"]),
        ("D7b9", "d2", "a2", ["c4", "eb4", "f#4"]),
        ("Gm7", "g2", "d3", ["bb3", "d4", "f4"]),
        ("C13", "c2", "g2", ["bb3", "e4", "a4"]),
    ]
    late = F(8, 3)  # the swung "and" of beat 3
    for bar, (name, lo, hi, rh) in enumerate(chords):
        t = bar * 4
        p.chord(t, name)
        p.play(t, lo, 50, 2, until=t + 4, staff="lh")
        p.play(t + 2, hi, 40, 2, until=t + 4, staff="lh")
        p.play(t + 1, rh, 44, F(5, 3), until=t + F(5, 2), staff="rh")
        again = ["bb3", "db4", "g4"] if bar == 7 else rh
        if bar == 7:
            p.chord(t + late, "C7b9")
        p.play(t + late, again, 38, F(1, 3) if bar == 3 else F(4, 3), until=t + 4, staff="rh")
        if bar == 3:  # the one wink: a half-step slide down into the next chord
            for i, k in enumerate(["a4", "ab4", "g4"]):
                p.play(t + 3 + F(i, 3), k, 43 - 2 * i, F(1, 3), staff="rh")
    p.chord(32, "F69")
    p.play(32, ["f2", "c3", "a3", "d4", "g4"], 40, 4, until=38, roll=0.07)
    return p


def cradle():
    p = Quiet("Cradle", bpm=66, key_sharps=-5)
    chords = [  # low to high; the fourth note is the inner voice the cello shares
        ("Db", ["db2", "ab2", "f3", "ab3", "db4"], "f4"),
        ("Db+", ["db2", "a2", "f3", "a3", "db4"], "f4"),
        ("Bbm/Db", ["db2", "bb2", "f3", "bb3", "db4"], "f4"),
        ("Gbm/Db", ["db2", "a2", "gb3", "a3", "db4"], "gb4"),
        ("Bbm7", ["bb1", "f2", "db3", "ab3", "db4"], "f4"),
        ("Ebm9", ["eb2", "bb2", "db3", "gb3", "bb3"], "f4"),
        ("Ab9sus", ["ab1", "eb2", "gb3", "bb3", "db4"], "eb4"),
        ("Ab7b9", ["ab1", "eb2", "gb3", "a3", "c4"], "eb4"),
    ]
    for bar, (name, tones, top) in enumerate(chords):
        t = bar * 4
        p.chord(t, name)
        for i, k in enumerate([0, 1, 2, 3, 4, 3, 2, 3, 4, 3, 2, 1]):
            p.play(t + F(i, 3), tones[k], 46 if i == 0 else 41 if k == 3 else 36, F(1, 3),
                   until=t + 4, staff="lh")
        p.play(t, top, 45, 4, staff="rh")
        p.play(t, tones[3], 48, 4, until=t + F(17, 4), staff="vc")
    p.chord(32, "Db")
    p.play(32, ["db2", "ab2", "f3", "ab3", "db4", "f4"], 38, 4, until=38, roll=0.08)
    p.play(32, "ab3", 40, 4, until=36, staff="vc")
    p.balance(vc=-9)
    return p


def worn_tape(x):
    """An old recording: slow pitch drift (about 6 cents), a little flutter, a softened
    top and gentle saturation. No hiss or crackle."""
    t = np.arange(len(x)) / SR
    late = 0.004 + 0.0011 * np.sin(2 * np.pi * 0.5 * t) + 0.0004 * np.sin(2 * np.pi * 0.83 * t + 1) \
        + 0.00003 * np.sin(2 * np.pi * 6.1 * t)
    x = np.stack([np.interp(t - late, t, x[:, c]) for c in range(2)])
    x = eq(x, ("highpass", 60, 0.7), ("lowpass", 4200, 0.6)).T
    return tape(x * 0.1 / np.sqrt(np.mean(x ** 2)), drive_db=3.0)


def orbit():
    p = Quiet("Orbit", bpm=72, key_sharps=1, finish=worn_tape)
    p.piano = lambda: vsco("VSUpright1", tight=True).even()
    chords = [  # bass, the climb, a far-off answer, cello, viola
        ("Cmaj9", "c2", ["g2", "e3", "b3", "d4"], ["b4", "g4"], "g3", "d4"),
        ("D/C", "c2", ["a2", "f#3", "a3", "d4"], None, "f#3", "d4"),
        ("Bm7", "b1", ["f#2", "d3", "a3", "d4"], ["a4", "f#4"], "f#3", "d4"),
        ("Em9", "e2", ["b2", "g3", "d4", "f#4"], None, "g3", "d4"),
        ("Cmaj9", "c2", ["g2", "e3", "b3", "d4"], ["b4", "d5"], "g3", "d4"),
        ("A7/C#", "c#2", ["a2", "e3", "g3", "e4"], None, "g3", "e4"),
        ("Fmaj7#11", "f2", ["c3", "e3", "a3", "b3"], ["e5", "b4"], "a3", "e4"),
        ("D9sus", "d2", ["a2", "c3", "g3", "e4"], None, "g3", "e4"),
    ]
    for bar, (name, bass, climb, far, vc, va) in enumerate(chords):
        t = bar * 4
        p.chord(t, name)
        p.play(t, bass, 44, 4, staff="lh")
        last = bar == 7
        for i, k in enumerate(climb):
            p.play(t + F(i + 1, 2), k, 44 - i, F(1, 2),
                   until=t + 3 if last and k == "g3" else t + 4)
        if far:
            p.play(t + 3, far[0], 40, F(1, 2), until=t + 5, staff="glock")
            p.play(t + F(7, 2), far[1], 36, F(1, 2), until=t + 4, staff="glock")
        if last:
            p.chord(t + 3, "D9")
            p.play(t + 3, "f#3", 42, 1, staff="lh")
            p.play(t, vc, 40, 3, staff="vc")
            p.play(t + 3, "f#3", 40, 1, until=t + F(17, 4), staff="vc")
        else:
            p.play(t, vc, 40, 4, until=t + F(17, 4), staff="vc")
        p.play(t, va, 40, 4, until=t + F(17, 4), staff="va")
    p.chord(32, "Cmaj9")
    p.play(32, ["c2", "g2", "e3", "b3", "d4"], 42, 4, until=38, roll=0.08)
    p.play(32, "g3", 38, 4, until=36, staff="vc")
    p.play(32, "d4", 38, 4, until=36, staff="va")
    p.balance(vc=-6, va=-8, glock=-14)
    return p


def horizon():
    p = Quiet("Horizon", bpm=63, key_sharps=1)
    G, Am, Bm, D, Em = (["d3", "g3", "b3"], ["e3", "a3", "c4"], ["f#3", "b3", "d4"],
                        ["a3", "d4", "f#4"], ["b3", "e4", "g4"])
    low = [("g1", "d2")] * 4 + [("c2", "g2")] * 2 + [("eb2", "bb2"), ("f2", "c3")]
    names = ["G", "Bm/G", "D/G", "D/G", "Em/C", "Bm/C", "Eb", "F"]
    slide = [  # one shape moved up and down whole: (beat, chord)
        [(0, G), (3, Am)], [(0, Bm)], [(0, D), (3, Em)], [(0, D)],
        [(0, Em), (3, D)], [(0, Bm)],
        [(0, ["g3", "bb3", "eb4"])], [(0, ["a3", "c4", "f4"])],  # flat VI, flat VII, home
    ]
    five = ["d4", "e4", "f#4", "a4", "b4", "d5"]
    harp = {1: five, 3: five, 5: five, 7: ["c4", "f4", "g4", "a4", "c5", "d5"]}
    cello = [("d3", 0, 16), ("e3", 16, 8), ("g3", 24, 4), ("a3", 28, 4), ("b3", 32, 4)]
    for bar in range(BARS):
        t = bar * 4
        p.chord(t, names[bar])
        if bar % 2 == 0 or bar == 7:
            p.play(t, low[bar], 38, 4, until=t + (4 if bar >= 6 else 8), staff="lh")
        p.play(t + 2, low[bar][1], 34, 2, until=t + 4, staff="lh")  # keeps the air from emptying
        for beat, tri in slide[bar]:
            end = 3 if beat == 0 and len(slide[bar]) > 1 else 4
            p.play(t + beat, tri, 42 if beat == 0 else 38, end - beat, until=t + end + F(1, 8),
                   staff="rh")
        for i, k in enumerate(harp.get(bar, [])):
            p.play(t + 1 + F(i, 3), k, 40 + i - (4 if i == 5 else 0), F(1, 3), until=t + 4, staff="harp")
    for k, at, n in cello:
        p.play(at, k, 42, n, until=at + n + F(1, 4), staff="vc")
    p.chord(32, "G")
    p.play(32, ["g1", "d2", "d3", "g3", "b3"], 40, 4, until=38, roll=0.08)
    p.balance(harp=-4, vc=-5)
    return p


SKETCHES = {"1-handed-down": handed_down,
            "1b-piano-to-guitar": lambda: handed_down("rh", "gtr", guitar="firm"),
            "1c-guitar-to-harp": lambda: handed_down("gtr", "harp", guitar="firm"),
            "1d-piano-to-soft-guitar": lambda: handed_down("rh", "gtr"),
            "1e-soft-guitar-further-back": lambda: handed_down("rh", "gtr", back=7),
            "steel-A-crafter": lambda: handed_down("gtr", "gtr", guitar="crafter"),
            "steel-B-mdm": lambda: handed_down("gtr", "gtr", guitar="mdm"),
            "steel-C-modern": lambda: handed_down("gtr", "gtr", guitar="modern"),
            "2-parlour": parlour, "3-cradle": cradle,
            "4-orbit": orbit, "5-horizon": horizon}


def clashes(p):
    """Half steps and minor ninths that sound together for more than a moment."""
    out = set()
    ns = sorted(p.notes, key=lambda n: n.at)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            if b.at < a.at + a.secs - 0.35 and abs(midi(a.name) - midi(b.name)) in (1, 13):
                out.add((float(b.onset // 4 + 1), a.name, b.name))
    return sorted(out)


def levels(p):
    print("  parts, LUFS:", {k if isinstance(k, str) else k[0]: round(lufs(x), 1) for k, x in p.stems().items()})


def for_a_voice(path):
    """What matters under speech: energy in the consonant range, and surprises in level."""
    x, sr = sf.read(path)
    m = x.mean(axis=1)
    spec = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / sr)
    share = 10 * np.log10(spec[(f > 1000) & (f < 4000)].sum() / spec.sum())
    n = sr
    secs = [10 * np.log10(np.mean(m[i:i + n] ** 2) + 1e-12) for i in range(0, len(m) - 6 * n, n // 2)]
    jump = max(b - a for a, b in zip(secs, secs[1:]))
    print(f"  {len(m)/sr:.1f} s, {lufs(x):.1f} LUFS, 1-4 kHz {share:.1f} dB of total, "
          f"1 s level range {max(secs)-min(secs):.1f} dB, biggest rise {jump:.1f} dB")
    print("  level each half second:", *(round(s) for s in secs))


if __name__ == "__main__":
    for name in sys.argv[1:] or SKETCHES:
        p = SKETCHES[name]()
        print(name, "clashes:", clashes(p))
        levels(p)
        wav, _ = p.save(f"{OUT}/{name}")
        x, _ = sf.read(wav)
        write_wav(wav, match_lufs(x, -20), norm=False)  # equally loud, for a fair choice
        for_a_voice(wav)
