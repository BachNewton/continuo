"""Three pieces from what Kyle liked in the sketches: cradle's chords with its cello line an
octave lower, orbit's lift without the glockenspiel, horizon's harp motif, and the Crafter
guitar.

Cradle's cello creeps up a half step a bar and then falls back, which keeps it dark. Here
it climbs on, or its one shadow turns major, and the harp motif arrives with the light.

    6-daybreak  D: cradle on the piano; the minor IV it ends on turns into a major IV.
                The harp closes every bar (6b: every second bar). 6c drops the guitar:
                held chords, one slow piano line, and the harp in contrary motion to it. 6d
                gives the harp the melody (three of them), over pedalled chords and a
                tense arpeggio
    7-kite      C: the cello climbs 5, #5, 6, b7 into orbit's chords; harp for glockenspiel
    8-lanterns  D: two guitars in interlocking rhythms with an echo; ends bVI, bVII, I

    .venv\\Scripts\\python projects\\27-howto-music\\pieces.py [name ...]
"""
import sys
from dataclasses import replace
from fractions import Fraction as F

import numpy as np
import soundfile as sf

from continuo import SR, muse, muse_guitar, score
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import midi
from continuo.score import INSTRUMENTS
from continuo.shorthand import DYNAMICS
from continuo.space import delay

from sketches import OUT, Quiet, clashes, for_a_voice, levels

GUITAR = "crafter"

# The harp's left hand, on a bass staff of its own right under the harp.
_parts = list(INSTRUMENTS.items())
_at = [k for k, _ in _parts].index("harp") + 1
_parts.insert(_at, ("harplow", replace(INSTRUMENTS["harp"], label="Harp, low", clef="bass", short="Hp. low")))
INSTRUMENTS.clear()
INSTRUMENTS.update(_parts)
score.PIANO_AFTER = "harplow"


_cellos = {}  # Muse Strings takes a while, and versions of a piece share their cello line


class Low(Quiet):
    """Quiet, with the bowed strings starting sooner: this low, the cellos need 0.2 to 0.5 s
    to swell in, and the bass line would trail the guitar."""
    EARLY = {("vc", "sus"): 0.3, ("va", "sus"): 0.3}

    def when(self, beat):
        return super().when(beat) + 0.15

    def muse_cellos(self, marks, lu, blend="strings"):
        """Swap the cellos for Muse Strings (continuo/muse.py), `lu` against the piano.
        `marks`: {bar: dynamic}. Kyle on the VSCO cellos: "fundamentally it's the sample"."""
        bar_marks = [None] * (int(max(n.onset for n in self.notes) // 4) + 1)
        for bar in range(len(bar_marks)):
            bar_marks[bar] = marks.get(bar, bar_marks[bar - 1])
        line = [replace(n, vel=DYNAMICS[bar_marks[int(n.onset // 4)]]) for n in self.notes if n.staff == "vc"]
        key = (self.bpm, *((n.name, n.onset, n.dur, n.vel) for n in line))
        x = _cellos[key] = _cellos[key] if key in _cellos else muse.play(line, self.bpm)
        x = muse.section(x, line, self.bpm, "vc", blend)
        start = int((self.when(0) - 0.08) * SR)  # a soft bow start: a little ahead of the beat
        x = np.concatenate([np.zeros((start, 2), np.float32), x])
        self.mixed["vc"] = x * 10 ** ((lufs(self.mixed["piano"]) + lu - lufs(x)) / 20)
        self.played["vc"] = ["Muse Strings"] + (["synth"] if blend != "strings" else [])

    def muse_guitar(self, lu, sound=muse_guitar.PLUCKED):
        """Swap the guitar for one of MuseHub's (muse_guitar.IDS), `lu` against the piano."""
        x = muse_guitar.play([n for n in self.notes if n.staff == "gtr"], self.bpm, sound=sound)
        x = np.concatenate([np.zeros((int(self.when(0) * SR), 2), np.float32), x])
        self.mixed["gtr"] = x * 10 ** ((lufs(self.mixed["piano"]) + lu - lufs(x)) / 20)
        self.played["gtr"] = [sound]


def motif(p, t, keys, vel=40, step=F(1, 3), start=1, until=None):
    """Horizon's harp: six notes climbing a five-note scale, starting on beat 2."""
    for i, k in enumerate(keys):
        p.play(t + start + i * step, k, vel + i - (4 if i == 5 else 0), step, until=until or t + 4, staff="harp")


def cello(p, t, k, vel=46):
    p.play(t, k, vel, 4, until=t + F(17, 4), staff="vc")


def daybreak(every=1, muse_cellos=True, guitar=GUITAR, blend="strings"):
    """The piano carries the chords, rocking as in cradle. The guitar is one soft stroke a
    bar across its low, mostly open strings, left to ring (D keeps them open). The harp's
    climb fills beats 3 and 4 and closes the bar: `every` bar, or every second one."""
    p = Low("Daybreak", bpm=66, key_sharps=2)
    home, sus = ["d4", "e4", "f#4", "a4", "b4", "d5"], ["e4", "g4", "a4", "b4", "d5", "e5"]
    high = ["f#4", "a4", "b4", "d5", "e5", "f#5"]
    aug, bright = ["d4", "e4", "f#4", "a#4", "d5", "e5"], ["e4", "f#4", "g#4", "b4", "c#5", "e5"]
    opening = [  # chord, piano arpeggio, piano top, guitar, cello, harp
        ("D", ["d2", "d3", "f#3", "a3", "d4"], "f#4", ["a2", "d3", "a3"], "a2", home),
        ("D+", ["d2", "d3", "f#3", "a#3", "d4"], "f#4", ["a#2", "d3", "a#3"], "a#2", aug),
        ("Bm/D", ["d2", "d3", "f#3", "b3", "d4"], "f#4", ["b2", "d3", "b3"], "b2", home),
    ]
    lift = ("Gadd9", ["g1", "d3", "g3", "b3", "d4"], "a4", ["g2", "d3", "g3", "b3"], "b2", home)
    bars = opening + [
        ("Gm/D", ["d2", "d3", "g3", "bb3", "d4"], "g4", ["bb2", "d3", "g3"], "bb2",
         ["d4", "e4", "g4", "bb4", "d5", "e5"]),
        lift,
        ("A/G", ["g1", "e3", "a3", "c#4", "e4"], "a4", ["a2", "e3", "a3"], "c#3",
         ["e4", "f#4", "a4", "b4", "c#5", "e5"]),
        ("D/F#", ["f#1", "d3", "a3", "d4", "f#4"], "a4", ["f#2", "d3", "a3"], "d3", high),
        ("A9sus", ["a1", "e3", "g3", "b3", "d4"], "g4", ["a2", "d3", "g3", "b3"], "e3", sus),
    ] + opening + [
        ("D7", ["d2", "d3", "f#3", "c4", "d4"], "f#4", ["a2", "d3", "a3", "c4"], "c3",
         ["d4", "e4", "f#4", "a4", "c5", "d5"]),
        lift,
        ("E/G#", ["g#1", "e3", "g#3", "b3", "e4"], "b4", ["g#2", "e3", "b3"], "b2", bright),
        ("D/A", ["a1", "f#3", "a3", "d4", "f#4"], "d5", ["a2", "d3", "a3", "d4"], "d3", high),
        ("A9sus", ["a1", "e3", "g3", "b3", "d4"], "b4", ["a2", "d3", "g3", "b3"], "b2", sus),
    ]
    for bar, (name, tones, top, strings, vc, harp) in enumerate(bars):
        t = bar * 4
        p.chord(t, name)
        closes = (bar + 1) % every == 0
        for i, k in enumerate([0, 1, 2, 3, 4, 3, 2, 3, 4, 3, 2, 1]):
            vel = 48 if i == 0 else 42 if i < 6 or not closes else 37  # makes way for the harp
            p.play(t + F(i, 3), tones[k], vel, F(1, 3), until=t + 4, staff="lh")
        p.play(t, top, 46, 4, staff="rh")
        p.play(t, strings, 40, 4, staff="gtr", art=GUITAR, roll=0.03)
        cello(p, t, vc, 50)
        if closes:
            motif(p, t, harp, vel=44, start=2, until=t + 4)
    end = len(bars) * 4
    p.chord(end, "D")
    p.play(end, ["d2", "a2", "f#3", "a3", "d4", "f#4"], 40, 4, until=end + 6, roll=0.07)
    p.play(end, ["a2", "d3", "a3"], 36, 4, until=end + 6, staff="gtr", art=GUITAR, roll=0.03)
    p.play(end, "a2", 46, 4, until=end + 4, staff="vc")
    p.balance(gtr=-7, vc=-2, harp=1)
    if muse_cellos:
        p.muse_cellos({0: "mf"}, lu=-2, blend=blend)  # its mp is 10 dB quieter, too big a step
    if guitar == "muse":
        p.muse_guitar(lu=-7)
    return p


def daybreak_mirror():
    """Daybreak without the guitar. The left hand holds each chord and the right hand has
    one slow line: a half note, then two steps. The harp closes every bar against it, in
    contrary motion: it climbs where the line steps down and falls where it steps up."""
    p = Low("Daybreak (mirror)", bpm=66, key_sharps=2)
    opening = [  # chord, left hand, right hand (half, quarter, quarter), cello, harp
        ("D", ["d2", "a2", "f#3"], ["a4", "f#4", "e4"], "a2", ["a4", "b4", "d5", "e5", "f#5", "a5"]),
        ("D+", ["d2", "a#2", "f#3"], ["f#4", "g#4", "a#4"], "a#2", ["d6", "a#5", "f#5", "e5", "d5", "a#4"]),
        ("Bm/D", ["d2", "b2", "f#3"], ["b4", "a4", "f#4"], "b2", ["b4", "d5", "e5", "f#5", "a5", "b5"]),
    ]
    lift = ("Gadd9", ["g2", "d3", "b3"], ["b4", "a4", "g4"], "b2", ["b4", "d5", "e5", "g5", "a5", "b5"])
    falling = ["d6", "b5", "a5", "g5", "e5", "d5"]
    bars = opening + [
        ("Gm/D", ["d2", "bb2", "g3"], ["g4", "a4", "bb4"], "bb2", ["e6", "d6", "g5", "e5", "d5", "bb4"]),
        lift,
        ("A/G", ["g2", "e3", "a3"], ["a4", "b4", "c#5"], "c#3", ["e6", "c#6", "b5", "a5", "f#5", "e5"]),
        ("D/F#", ["f#2", "d3", "a3"], ["d5", "b4", "a4"], "d3", ["d5", "e5", "f#5", "a5", "b5", "d6"]),
        ("A9sus", ["a2", "g3", "b3"], ["g4", "a4", "b4"], "e3", falling),
    ] + opening + [
        ("D7", ["d2", "c3", "f#3"], ["a4", "b4", "c5"], "c3", ["e6", "d6", "a5", "f#5", "e5", "d5"]),
        lift,
        ("E/G#", ["g#2", "e3", "b3"], ["g#4", "b4", "c#5"], "b2", ["e6", "c#6", "b5", "g#5", "f#5", "e5"]),
        ("D/A", ["a2", "d3", "f#3"], ["f#5", "e5", "d5"], "d3", ["d5", "e5", "f#5", "a5", "b5", "d6"]),
        ("A9sus", ["a2", "e3", "g3"], ["g4", "b4"], "b2", falling),  # the line slows, then home
    ]
    for bar, (name, chord, line, vc, harp) in enumerate(bars):
        t = bar * 4
        p.chord(t, name)
        p.play(t, chord, 40, 4, staff="lh")
        for beat, k in zip((0, 2, 3), line):
            n = 2 if beat == 0 or len(line) == 2 else 1
            p.play(t + beat, k, 54 if beat == 0 else 50, n, staff="rh")
        cello(p, t, vc, 50)
        motif(p, t, harp, vel=44, start=2, until=t + 4)
    end = len(bars) * 4
    p.chord(end, "D")
    p.play(end, ["d2", "a2", "f#3"], 38, 4, until=end + 6, staff="lh")
    p.play(end, "a4", 46, 4, until=end + 6, staff="rh")
    p.play(end, "a2", 46, 4, until=end + 4, staff="vc")
    p.balance(vc=-3, harp=1)
    p.muse_cellos({0: "mf"}, lu=-3)
    return p


T = F(1, 3)
RISE = "a4 b4 d5 e5 f#5 a5"


def climb(notes=RISE, long=None):
    """Horizon's motif on beats 3 and 4, after a half note or a rest."""
    return [(long, 2)] + [(k, T) for k in notes.split()]


def line(text):
    """'f#5:1 e5:2/3' as [(note, beats)]."""
    return [(k, F(n)) for k, n in (x.split(":") for x in text.split())]


# Each: 16 bars for the harp, all chord tones. Every motif is followed by a note no higher
# than its last.
MELODIES = {
    "A": [  # falls in quick notes, then sings in long ones
        climb(), line("f#5:1/3 e5:1/3 d5:1/3 e5:1 f#5:2"), line("d5:1 b4:1 d5:2"),
        climb("g4 a4 d5 e5 g5 a5", "g5"),
        line("g5:1/3 d5:1/3 b4:1/3 d5:1 g5:2"), line("e5:1 c#5:1 e5:2"), line("a5:2 f#5:2"),
        climb("a4 b4 d5 e5 g5 a5", "e5"),
        line("a5:1/3 f#5:1/3 d5:1/3 e5:1 f#5:2"), line("d5:2 f#5:2"), line("b5:3 f#5:1"),
        climb("f#4 a4 d5 e5 f#5 a5", "f#5"),
        line("g5:1/3 d5:1/3 b4:1/3 d5:1 b5:2"), line("b5:2 g#5:1 e5:1"), line("f#5:3 d5:1"),
        line("e5:2 b4:2")],
    "B": [  # a lullaby: a long-short lilt that rocks up and down
        climb(), line("f#5:1 d5:2/3 e5:1/3 d5:2"), line("b4:2/3 d5:1/3 f#5:1 b5:1 f#5:1"),
        climb("g4 a4 d5 e5 g5 a5", "d5"),
        line("g5:1 d5:2/3 e5:1/3 d5:2"), line("c#5:2/3 e5:1/3 a5:1 c#6:1 a5:1"),
        line("f#5:1 a5:2/3 f#5:1/3 d5:2"), climb("a4 b4 d5 e5 g5 a5", "e5"),
        line("a5:1 f#5:2/3 e5:1/3 d5:2"), line("f#5:1 d5:2/3 e5:1/3 f#5:2"),
        line("b4:2/3 d5:1/3 f#5:1 b5:2"), climb("f#4 a4 d5 e5 f#5 a5", "f#5"),
        line("g5:1 a5:2/3 b5:1/3 d6:2"), line("b5:1 e5:1 g#5:2"),
        line("f#5:1 a5:2/3 f#5:1/3 d5:2"), line("g5:1 e5:1 b4:2")],
    "C": [  # wide and slow: the motif every second bar, each answered by one long arc
        climb(), line("f#5:3 d5:1"), climb("b4 d5 e5 f#5 a5 b5", "b4"), line("g5:3 d5:1"),
        climb("d5 e5 g5 a5 b5 d6", "b4"), line("c#6:1 a5:1 e5:2"), climb(long="f#5"),
        line("g5:1 e5:1 d5:2"),
        climb(long="f#5"), line("f#5:2 d5:1 e5:1"), climb("b4 d5 e5 f#5 a5 b5", "f#5"),
        line("a5:2 f#5:1 d5:1"),
        line("g5:1 a5:1 b5:2"), line("b5:2 g#5:1 e5:1"), climb(long="f#5"), line("e5:2 b4:2")],
}

# chord, left hand, right hand (four rising notes for each half bar), cello, low harp
SONG = [
    ("D", "d2 a2 d3", "a3 d4 e4 g4", "a3 d4 e4 f#4", "a2", "d2 a3"),
    ("D+", "d2 a#2 d3", "a#3 d4 e4 f#4", "a#3 d4 f#4 g#4", "a#2", "d2 f#3"),
    ("Bm/D", "d2 b2 f#3", "b3 d4 f#4 a4", "b3 d4 e4 f#4", "b2", "d2 f#3"),
    ("Gm/D", "d2 bb2 g3", "bb3 d4 g4 a4", "bb3 d4 e4 g4", "bb2", "d2 g3"),
    ("Gadd9", "g2 d3 g3", "b3 d4 g4 a4", "b3 d4 e4 g4", "b2", "g2 b3"),
    ("A/G", "g2 e3 a3", "c#4 e4 a4 b4", "c#4 e4 f#4 a4", "c#3", "g2 e3"),
    ("D/F#", "f#2 d3 f#3", "a3 d4 e4 a4", "a3 d4 f#4 a4", "d3", "f#2 a3"),
    ("A9sus", "a2 e3 g3", "b3 d4 e4 g4", "b3 d4 g4 a4", "e3", "a2 e3"),
    ("D", "d2 a2 d3", "a3 d4 e4 f#4", "a3 d4 f#4 a4", "a2", "d2 a3"),
    ("D+", "d2 a#2 d3", "a#3 d4 e4 f#4", "a#3 d4 f#4 g#4", "a#2", "d2 f#3"),
    ("Bm/D", "d2 b2 f#3", "b3 d4 f#4 a4", "b3 d4 e4 f#4", "b2", "d2 f#3"),
    ("D7", "d2 c3 f#3", "c4 d4 f#4 a4", "c4 d4 e4 f#4", "c3", "d2 f#3"),
    ("Gadd9", "g1 d2 g2", "b3 d4 g4 a4", "b3 d4 e4 g4", "b2", "g2 b3"),
    ("E/G#", "g#2 b2 e3", "b3 e4 f#4 a4", "b3 e4 f#4 g#4", "b2", "g#2 e3"),
    ("D/A", "a2 d3 f#3", "a3 d4 f#4 a4", "a3 d4 e4 f#4", "d3", "a2 f#3"),
    ("A9sus", "a2 e3 g3", "b3 d4 e4 g4", "a3 c#4 e4 g4", "b2", "a2 e3"),
]


def daybreak_melody(which):
    """The harp has the melody: its motif climbs, falls back from no higher than it reached,
    and opens into a tune. Its own low strings are plucked under it and ring on, into the
    next bar wherever they fit that chord. The piano leads underneath: pedalled chords in
    the left hand, and a right-hand arpeggio that carries the tension, its top note leaning
    on the chord and giving way halfway through the bar."""
    p = Low(f"Daybreak (melody {which})", bpm=66, key_sharps=2)
    end = len(SONG) * 4
    for bar, (name, low, first, second, vc, plucks) in enumerate(SONG):
        t = bar * 4
        p.chord(t, name)
        p.play(t, low.split(), 40, 4, staff="lh")
        p.pedals.append((p.when(t), p.when(t + 4) - 0.05))
        for half, tones in enumerate((first.split(), second.split())):
            for i, k in enumerate([0, 1, 2, 3, 2, 1]):  # the pedal changes with each half
                vel = 52 if i == 3 and half == 0 else 47 if i in (0, 3) else 42
                p.play(t + 2 * half + F(i, 3), tones[k], vel, T, until=t + 2 * half + 2, staff="rh")
        cello(p, t, vc, 50)
        at = F(t)
        for k, n in MELODIES[which][bar]:
            if k:
                p.play(at, k, 47 if n == T else 58, n, until=max(at + n, t + 4), staff="harp")
            at += n
        assert at == t + 4, (which, bar + 1)
        _, low, first, second, vc, _ = SONG[(bar + 1) % len(SONG)]
        after = {midi(k) % 12 for k in " ".join((low, first, second, vc)).split()}
        for beat, k in enumerate(plucks.split()):
            fits = not {(midi(k) + 1) % 12, (midi(k) - 1) % 12} & after
            p.play(t + beat, k, 50 - 4 * beat, 4 - beat, until=t + (8 if fits else 4), staff="harplow")
    p.chord(62, "A7")
    p.chord(end, "D")
    p.play(end, ["d2", "a2", "d3"], 38, 4, until=end + 6, staff="lh")
    p.play(end, ["f#3", "a3", "d4"], 38, 4, until=end + 6, staff="rh")
    p.play(end, "d5", 50, 4, until=end + 6, staff="harp")
    p.play(end, "d2", 46, 4, until=end + 6, staff="harplow")
    p.play(end, "a2", 46, 4, until=end + 4, staff="vc")
    p.resonance = 1.0  # the pedal is down: the open strings answer
    p.balance(vc=-6, harp=2, harplow=-4)
    p.muse_cellos({0: "mf"}, lu=-6)
    return p


def kite():
    p = Low("Kite", bpm=72, key_sharps=0)
    light = ["g4", "a4", "b4", "d5", "e5", "g5"]
    bars = [  # chord, piano bass, guitar climb, cello, viola, harp
        ("C", "c2", ["e3", "g3", "c4", "e4"], "g2", None, None),
        ("C+", "c2", ["e3", "g#3", "c4", "e4"], "g#2", None, None),
        ("Am/C", "c2", ["e3", "a3", "c4", "e4"], "a2", None, None),
        ("C7", "c2", ["e3", "bb3", "c4", "e4"], "bb2", None, None),
        ("Fmaj9", "f1", ["c3", "a3", "e4", "g4"], "c3", "g3", light),
        ("G/F", "f1", ["d3", "b3", "d4", "g4"], "b2", "g3", None),
        ("Em7", "e1", ["b2", "g3", "d4", "g4"], "b2", "g3", light),
        ("Am9", "a1", ["e3", "c4", "g4", "b4"], "c3", "g3", None),
        ("Fmaj9", "f1", ["c3", "a3", "e4", "g4"], "c3", "g3", light),
        ("D7/F#", "f#1", ["d3", "a3", "c4", "a4"], "c3", "a3", None),
        ("Bbmaj7#11", "bb1", ["f3", "a3", "d4", "e4"], "d3", "a3", ["g4", "a4", "c5", "d5", "e5", "g5"]),
        ("G9sus", "g1", ["d3", "f3", "c4", "a4"], "c3", "a3", None),
    ]
    for bar, (name, bass, climb, vc, va, harp) in enumerate(bars):
        t = bar * 4
        last = bar == len(bars) - 1
        p.chord(t, name)
        p.play(t, bass, 44, 4, staff="lh")
        p.play(t, str(bass[:-1]) + str(int(bass[-1]) + 1), 38, 4, staff="lh")
        for i, k in enumerate(climb):
            stop = t + 3 if last and k == "c4" else t + 4
            p.play(t + F(i + 1, 2), k, 45 - i, F(1, 2), until=stop, staff="gtr", art=GUITAR)
        if last:  # the suspended C steps down to B, and the way home opens
            p.chord(t + 3, "G9")
            p.play(t, vc, 46, 3, staff="vc")
            p.play(t + 3, "b2", 46, 1, until=t + F(17, 4), staff="vc")
            p.play(t + 3, "b3", 40, 1, staff="gtr", art=GUITAR)
        else:
            cello(p, t, vc)
        if va:
            p.play(t, va, 40, 4, until=t + F(17, 4), staff="va")
        if harp:
            motif(p, t, harp, start=2, until=t + 5)
        elif not last:  # the guitar's own echo of its climb, where the harp rests
            p.play(t + 3, climb[2], 38, 1, until=t + 4, staff="gtr", art=GUITAR)
    end = len(bars) * 4
    p.chord(end, "C")
    p.play(end, ["c2", "c3"], 40, 4, until=end + 6, staff="lh")
    p.play(end, ["e3", "g3", "c4", "e4"], 40, 4, until=end + 6, staff="gtr", art=GUITAR, roll=0.06)
    p.play(end, "g2", 42, 4, until=end + 4, staff="vc")
    p.play(end, "g3", 38, 4, until=end + 4, staff="va")
    p.balance(gtr=2, vc=-2, va=-8, harp=-5)
    return p


def lanterns():
    p = Low("Lanterns", bpm=80, key_sharps=2)
    light = ["a4", "b4", "d5", "e5", "f#5", "a5"]
    bars = [  # chord, piano bass, left guitar, right guitar, cello, harp
        ("D", "d2", ["d3", "a3", "d4"], ["f#4", "a4", "d5"], "a2", None),
        ("D+", "d2", ["d3", "a#3", "d4"], ["f#4", "a#4", "d5"], "a#2", None),
        ("Bm/D", "d2", ["d3", "b3", "d4"], ["f#4", "b4", "d5"], "b2", None),
        ("D7", "d2", ["d3", "c4", "d4"], ["f#4", "a4", "d5"], "c3", None),
        ("Gadd9", "g1", ["g2", "d3", "b3"], ["a4", "b4", "d5"], "b2", light),
        ("A/G", "g1", ["g2", "e3", "c#4"], ["a4", "c#5", "e5"], "c#3", None),
        ("D/F#", "f#1", ["f#2", "d3", "a3"], ["a4", "d5", "f#5"], "d3", light),
        ("Bm7", "b1", ["b2", "f#3", "a3"], ["a4", "d5", "f#5"], "d3", None),
        ("Em9", "e1", ["e2", "b2", "g3"], ["f#4", "b4", "d5"], "b2", None),
        ("A9sus", "a1", ["a2", "e3", "g3"], ["g4", "b4", "d5"], "d3", None),
        ("Bbadd9", "bb1", ["bb2", "f3", "bb3"], ["c5", "d5", "f5"], "d3", ["f4", "g4", "a4", "c5", "d5", "f5"]),
        ("Cadd9", "c2", ["c3", "g3", "c4"], ["d5", "e5", "g5"], "e3", ["g4", "a4", "b4", "d5", "e5", "g5"]),
    ]
    for bar, (name, bass, left, right, vc, harp) in enumerate(bars):
        t = bar * 4
        p.chord(t, name)
        p.play(t, bass, 42, 4, staff="lh")
        for i, k in enumerate([0, 1, 2, 1]):  # one guitar walks in quarters
            p.play(t + i, left[k], 45 if i == 0 else 40, 1, until=t + 4, staff="gtr2", art=GUITAR)
        cello(p, t, vc)
        if harp:
            motif(p, t, harp, step=F(1, 2))
    for i in range(len(bars) * 8 // 3):  # the other plays every third eighth, across the bars
        at = F(3 * i, 2)
        bar = int(at // 4)
        p.play(at, bars[bar][3][i % 3], 41, F(3, 2) if at + F(3, 2) <= len(bars) * 4 else 1,
               until=max(bar * 4 + 4, at + 1), staff="gtr", art=GUITAR)
    end = len(bars) * 4
    p.chord(end, "D")
    p.play(end, ["d2", "a2"], 32, 4, until=end + 6, staff="lh", roll=0.06)
    p.play(end, ["d3", "a3", "d4"], 33, 4, until=end + 6, staff="gtr2", art=GUITAR, roll=0.06)
    p.play(end + 1, "f#4", 34, 3, until=end + 6, staff="gtr", art=GUITAR)
    p.play(end, "f#3", 42, 4, until=end + 4, staff="vc")
    p.balance(gtr=-1, gtr2=0, vc=-3, harp=-8)
    for part, (left, right) in {"gtr2": (1.2, 0.6), "gtr": (0.6, 1.2)}.items():
        x = p.mixed[part] * np.array([left, right])
        p.mixed[part] = delay(x, 0.75 * 60 / p.bpm, feedback=0.4, mix=0.28)
    return p


PIECES = {"6-daybreak": daybreak, "6b-daybreak-fewer-harps": lambda: daybreak(every=2),
          "6c-daybreak-mirror": daybreak_mirror,
          "6e-daybreak-muse-guitar": lambda: daybreak(guitar="muse", blend="half"),
          **{f"6d-melody-{m}": lambda m=m: daybreak_melody(m) for m in MELODIES},
          "7-kite": kite, "8-lanterns": lanterns}

if __name__ == "__main__":
    for name in sys.argv[1:] or PIECES:
        p = PIECES[name]()
        print(name, "clashes:", clashes(p))
        levels(p)
        print("  notes used:", {st: ",".join(map(str, sorted({midi(n.name) for n in p.notes if n.staff == st})))
                                for st in ("gtr", "gtr2", "vc", "va", "harp") if any(n.staff == st for n in p.notes)})
        wav, _ = p.save(f"{OUT}/{name}")
        x, _ = sf.read(wav)
        write_wav(wav, match_lufs(x, -20), norm=False)
        for_a_voice(wav)
