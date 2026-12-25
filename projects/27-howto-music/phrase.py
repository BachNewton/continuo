"""One phrase, eight bars, written note by note: a harp and a piano that need each other.

- **The ground:** cradle's creeping cello line, but it never turns back. It climbs by half
  steps from D to A, and every second chord pulls into the next.
- **The harp** tells one story: a call, the same call a step higher, three rising peaks
  (C#6, D6, E6), a fall home. It leaps, and it covers two and a half octaves.
- **The piano** answers in the gaps and changes the chord under the harp's ringing notes.
  It holds the tension (C over B7, D over C#7, F# over E7), and it ends the tune, with the
  harp's opening climb turned upside down.

`VERSIONS` holds the phrase and versions of it that each change one thing.

    .venv\\Scripts\\python projects\\27-howto-music\\phrase.py [version ...]
"""
import sys
from fractions import Fraction as F

import numpy as np
import soundfile as sf

from continuo import SR
from continuo.audio_io import write_wav
from continuo.mix import match_lufs

from pieces import Low
from sketches import OUT, clashes, for_a_voice, levels

# One line per bar: note:beats, r a rest, - the last note held on, + a chord. The pedal holds piano notes to the
# end of the bar; ! marks one that lets go when the next note comes.
CHORDS = "D B7/D# Em C#7/E# F#m G E7/G# A13 D".split()
HARP = """
a3:1/3 b3:1/3 d4:1/3 e4:1/3 f#4:1/3 a4:1/3 f#5:2
r:1 b5:1 a5:1 d#5:1
e5:2 g4:1/3 b4:1/3 e5:1/3 g5:1/3 b5:1/3 e6:1/3
b5:2 g#5:1 e#5:1
f#5:1 c#6:2 a5:1
d6:3 g5:1
e6:3 d6:1
c#6:1 b5:1 a5:1 e5:1
f#5:4
"""
RIGHT = """
r:2 a4:1/2 e4:1/2 f#4:1/2 d4:1/2
d#4:1/4 f#4:1/4 a4:1/4 b4:1/4! c5:1! b4:1 a4:1
g4:1/2! f#4:1/2! e4:1/2 b4:1/2 e4+g4:2
d5:1/4! b4:1/4 g#4:1/4 e#4:1/4 g#4:1/4 b4:1/4 c#5:1/4 e#5:1/4 g#4:1 b4:1
a4:1! c#5:1/2 b4:1/2! a4:1/2! g#4:1/2! f#4:1
g3:1/4 b3:1/4 d4:1/4 g4:1/4 b4:1/4 d5:1/4! c#5:1/4! b4:1/4 a4:1! b4:1
b3:1/4 d4:1/4 e4:1/4 g#4:1/4 b4:1/4 d5:1/4 e5:1/4 g#5:1/4 f#5:1/2! e5:1/2 d5:1/2 b4:1/2
f#4:1! g4:1 e4:1 c#4:1
a4:1/3 f#4:1/3 e4:1/3 d4:1/3 b3:1/3 a3:1/3 d4:2
"""
LEFT = """
d2+a2+d3:4
d#2+a2+f#3:4
e2+b2+g3:4
e#2+c#3+g#3:4
f#2+c#3+a3:4
g2+d3:2 d3+g3:2
g#1+g#2+e3:2 e3+b3:2
a1+a2+g3:4
d2+a2+d3:4
"""
CELLO = "d2 d#2 e2 e#2 f#2 g2 g#2 a2 d2".split()
HARP_LOW = "d2 f#3|d#2 b2|e2 g3|e#2 c#3|f#2 a3|g2 b3|g#2 e3|a2 g3|d2 a2".split("|")
FORCE = [50, 52, 54, 57, 60, 66, 74, 56, 46]  # the swell, bar by bar

# The harp's tune is one gesture that keeps opening wider: a short low note, then a leap up to
# a long one. A sixth, a seventh, a seventh, an octave, a tenth, a thirteenth; then it falls.
WIDER = """
a3:1/3 b3:1/3 d4:1/3 e4:1/3 f#4:1/3 a4:1/3 f#5:2
d#5:2 b4:1/2 a5:3/2
e5:2 g4:1/3 b4:1/3 e5:1/3 g5:1/3 b5:1/3 e6:1/3
g#5:3/2 c#5:1/2 b5:2
f#5:3/2 c#5:1/2 c#6:2
b5:1 b4:1/2 d6:5/2
g#4:1 e6:3
c#6:3/2 b5:1/2 a5:1 e5:1
f#5:4
"""

# The piano is one unbroken current of sixteenths. Its crests and turns are never in the same
# place twice, and the notes that lean on the chord (!) sit on its beats.
CURRENT = """
r:2 a4:1/4 f#4:1/4 e4:1/4 d4:1/4 a3:1/4 d4:1/4 f#4:1/4 a4:1/4
c5:1/4! b4:1/4! a4:1/4 f#4:1/4 d#4:1/4 f#4:1/4 a4:1/4 b4:1/4! c5:1/4! b4:1/4 a4:1/4 f#4:1/4 d#5:1/4 b4:1/4 a4:1/4 f#4:1/4
f#4:1/4! g4:1/4 b4:1/4 e5:1/4 b4:1/4 g4:1/4 e4:1/4 b3:1/4 g4:1/4 e4:1/4 b3:1/4 g3:1/4 b3:1/4 e4:1/4 g4:1/4 b4:1/4
d5:1/4! c#5:1/4 b4:1/4 g#4:1/4 e#4:1/4 g#4:1/4 b4:1/4 c#5:1/4 e#5:1/4 c#5:1/4 b4:1/4 g#4:1/4 b4:1/4 g#4:1/4 e#4:1/4 c#4:1/4
b4:1/4! a4:1/4 f#4:1/4 c#4:1/4 f#4:1/4 a4:1/4 c#5:1/4 f#5:1/4 a5:1/4 f#5:1/4 c#5:1/4 a4:1/4 b4:1/4! a4:1/4 f#4:1/4 c#4:1/4
g3:1/4 b3:1/4 d4:1/4 g4:1/4 a4:1/4! b4:1/4 d5:1/4 g5:1/4 a5:1/4! g5:1/4 d5:1/4 b4:1/4 g4:1/4 b4:1/4 d5:1/4 g5:1/4
f#4:1/4! e4:1/4 g#4:1/4 b4:1/4 d5:1/4 e5:1/4 g#5:1/4 b5:1/4 f#5:1/4! e5:1/4 d5:1/4 b4:1/4 g#5:1/4 e5:1/4 d5:1/4 b4:1/4
f#5:1/4! e5:1/4 c#5:1/4 a4:1/4 g4:1/4 a4:1/4 c#5:1/4 e5:1/4 a4:1/4 g4:1/4 e4:1/4 c#4:1/4 e4:1/2 c#4:1/2
a4:1/3 f#4:1/3 e4:1/3 d4:1/3 b3:1/3 a3:1/3 d4:2
"""

# The landing on D is withheld: the bass creeps on up, the harp reaches its highest note of
# all, and that note is hushed. The motif that opened the phrase brings it home.
HARP_HOME = """
f#5:1 e5:1 c#6:2
f#6:3 d6:1
d6:2 bb5:1 g5:1
a5:2 f#5:1 d5:1
e5:2 a3:1/3 b3:1/3 d4:1/3 e4:1/3 f#4:1/3 a4:1/3
f#5:4
"""
RIGHT_HOME = """
c#4:1/4 e4:1/4 f#4:1/4 a#4:1/4! c#5:1 b4:1! a#4:1
r:1 d5:1/2 b4:1/2 f#4:1/2 d4:1/2 b3:1
d4:1/2 g4:1/2 a4:1! g4:1 bb4:1
f#4:1/2 a4:1/2 d5:1 a4:1 f#4:1
d5:1 b4:1 a4:2
a4:1/3 f#4:1/3 e4:1/3 d4:1/3 b3:1/3 a3:1/3 d4:2
"""
LEFT_HOME = """
a#1+a#2+f#3:4
b1+b2+f#3:4
bb1+bb2+g3:4
a1+a2+f#3:4
a1+a2+e3:4
d2+a2+d3:4
"""


def going_on(part, home):
    """The first eight bars of a part, then another way home."""
    return "\n".join(part.strip().splitlines()[:8] + home.strip().splitlines())


PHRASE = dict(title="one phrase", chords=CHORDS, harp=HARP, right=RIGHT, left=LEFT, cello=CELLO,
              low=HARP_LOW, force=FORCE)
VERSIONS = {
    "9-one-phrase": PHRASE,
    "9b-wider-leaps": PHRASE | dict(title="wider leaps", harp=WIDER,
                                     force=FORCE[:5] + [62, 67, 56, 46]),
    "9c-piano-current": PHRASE | dict(title="piano current", right=CURRENT),
    "9d-longer-way-home": PHRASE | dict(
        title="longer way home", chords=CHORDS[:8] + "F#7/A# Bm Gm/Bb D/A A9sus D".split(),
        harp=going_on(HARP, HARP_HOME), right=going_on(RIGHT, RIGHT_HOME),
        left=going_on(LEFT, LEFT_HOME), cello=CELLO[:8] + "a#2 b2 bb2 a2 a2 d2".split(),
        low=HARP_LOW[:8] + "a#2 f#3|b2 f#3|bb2 g3|a2 f#3|a2 e3|d2 a2".split("|"),
        force=FORCE[:7] + [64, 66, 50, 48, 48, 48, 45]),
}


def read(text):
    """[(beat, notes, beats, lets go)] from the lines above, each checked to fill its bar."""
    out = []
    for bar, row in enumerate(text.strip().splitlines()):
        at = F(bar * 4)
        for token in row.split():
            notes, n = token.rstrip("!").split(":")
            if notes == "-":
                k, was, long, short = out[-1]
                out[-1] = (k, was, long + F(n), short)
            elif notes != "r":
                out.append((at, notes.split("+"), F(n), token.endswith("!")))
            at += F(n)
        assert at == bar * 4 + 4, f"bar {bar + 1} has {at - bar * 4} beats: {row}"
    return out


def climb(title, chords, harp, right, left, cello, low, force):
    p = Low(f"Daybreak: {title}", bpm=69, key_sharps=2)
    last = len(chords) - 1
    ring = {last: 6}  # the last bar rings on
    end = lambda at: (at // 4) * 4 + ring.get(int(at // 4), 4)
    at_force = lambda at: force[int(at // 4)]
    for bar, name in enumerate(chords):
        t = bar * 4
        p.chord(t, name)
        p.play(t, cello[bar], 60, 4, until=end(F(t)) if bar == last else t + 4, staff="vc")
        for beat, k in enumerate(low[bar].split()):
            p.play(t + beat, k, at_force(t) - 4, 4 - beat, until=end(F(t)), staff="harplow")
        p.pedals.append((p.when(t), p.when(end(F(t))) - 0.05))
    for at, notes, n, _ in read(harp):
        p.play(at, notes, at_force(at) + (8 if n >= 1 else 0), n, until=max(at + n, end(at)), staff="harp")
    for at, notes, n, short in read(right):
        p.play(at, notes, at_force(at) - 2, n, until=at + n if short else max(at + n, end(at)), staff="rh")
    for at, notes, n, _ in read(left):
        p.play(at, notes, at_force(at) - 10, n, until=end(at), staff="lh")
    p.resonance = 1.0
    p.balance(vc=-6, harp=2, harplow=-5)
    p.muse_cellos({0: "mf"}, lu=-5)
    x = p.mixed["vc"]  # the cellos swell with the others
    at = [p.when(b * 4 + 2) for b in range(len(force))]
    gain = np.interp(np.arange(len(x)) / SR, at, [(f - 58) * 0.3 for f in force])
    p.mixed["vc"] = x * (10 ** (gain / 20))[:, None]
    return p


if __name__ == "__main__":
    for name in sys.argv[1:] or VERSIONS:
        p = climb(**VERSIONS[name])
        print(name, "clashes:", clashes(p))
        levels(p)
        wav, _ = p.save(f"{OUT}/{name}")
        x, _ = sf.read(wav)
        write_wav(wav, match_lufs(x, -20), norm=False)
        for_a_voice(wav)
