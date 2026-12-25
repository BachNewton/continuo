"""Five against three for one piano and its pedal: three pieces, each a loop.

    16a-meeting-points   Two hands on two clocks: one goes round in fives, the other in threes, and
                         they meet every 15 eighths. Each meeting is a barline and a new chord.
    16b-the-hidden-tune  One line. Five notes go round and every third one is held, so the five come
                         out again, slowly, in another order: the tune is hidden in its own
                         accompaniment. The 16th eighth is free, and leans into the next chord.
    16c-five-over-three  A slow waltz: five even notes laid over three beats. Phrases are five bars
                         long, three with fives and two where only the threes are left.

    .venv\\Scripts\\python projects\\27-howto-music\\five_three_piano.py [16a 16b 16c] [notes]

`notes` checks the writing without playing anything.
"""
import re
import sys
from fractions import Fraction as F

import numpy as np

import cradle_orbit as loop
from continuo import SR, score
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs
from continuo.sampler import midi
from continuo.score import RENDERS, by_staff, save_solos
from sketches import OUT, clashes

E = F(1, 2)


# ------------------------------------------------------------------ 16a
# chord ; left ; right. A slash ends a group; its first note is held for the whole group.
# . rests, - holds on. A second chord starts at the eighth after its @.
MEETING = """
Dmaj7       ; d2 a2 f#3 a3 c#4 / a2 f#3 a3 c#4 e4 / d3 f#3 a3 c#4 a3 ; f#5 - - / - - - / - - - / - - - / - - -
F#m7/C#     ; c#2 a2 e3 f#3 a3 / c#3 e3 a3 f#3 e3 / a2 e3 f#3 a3 c#4 ; e5 - - / - - - / - - - / a4 c#4 e4 / c#5 e4 a4
Bm7         ; b1 f#2 d3 a3 d4 / f#2 d3 f#3 a3 d4 / b2 d3 f#3 a3 f#3 ; d5 f#4 a4 / b4 f#4 a4 / d5 f#4 a4 / e5 a4 b4 / d5 f#4 a4
Am7 D7@10   ; a1 e2 c3 g3 c4 / e2 c3 g3 a3 c4 / d2 a2 c3 f#3 c4 ; e5 e4 g4 / b4 e4 g4 / a4 e4 g4 / c5 e4 a4 / e5 f#4 a4
Gmaj7       ; g1 d2 b2 f#3 b3 / d2 b2 d3 f#3 b3 / g2 b2 d3 f#3 a3 ; b4 d4 f#4 / d5 f#4 a4 / f#5 a4 d5 / e5 a4 d5 / d5 f#4 a4
Gm6         ; g1 d2 bb2 e3 bb3 / d2 bb2 e3 g3 bb3 / g2 bb2 d3 e3 g3 ; d5 e4 g4 / bb4 e4 g4 / d5 g4 bb4 / e5 g4 bb4 / g5 bb4 d5
Dmaj7/F#    ; f#1 d2 a2 f#3 a3 / d2 a2 d3 f#3 a3 / f#2 a2 d3 a3 c#4 ; f#5 a4 c#5 / e5 a4 c#5 / a4 e4 f#4 / c#5 f#4 a4 / e5 a4 c#5
A13sus A7@10 ; a1 e2 b2 g3 b3 / e2 d3 g3 b3 d4 / a2 e3 g3 c#4 g3 ; d5 g4 b4 / b4 e4 g4 / f#5 g4 b4 / e5 g4 c#5 / c#5 e4 g4
Bbmaj7      ; bb1 f2 d3 / a3 f3 d3 / bb2 f3 a3 / d3 f3 a3 / f2 d3 f3 ; d5 a4 f4 d4 f4 / c5 a4 f4 c4 f4 / a4 f4 d4 c4 d4
Fmaj7/A     ; a1 f2 c3 / e3 c3 a2 / c3 g3 c3 / a2 e3 c3 / f2 c3 e3 ; c5 a4 g4 c4 g4 / e5 c5 a4 g4 a4 / g4 e4 c4 a3 c4
Gm11        ; g1 d2 bb2 / f3 d3 bb2 / d3 f3 d3 / bb2 d3 f3 / d2 bb2 f3 ; bb4 g4 d4 c4 d4 / d5 bb4 f4 d4 f4 / f5 d5 bb4 f4 d4
C9sus C9@9  ; c2 g2 d3 / f3 d3 bb2 / g2 d3 f3 / c2 g2 e3 / bb2 e3 g3 ; f5 d5 bb4 f4 bb4 / d5 bb4 g4 d4 g4 / e5 bb4 g4 e4 d4
Fmaj7       ; f1 c2 a2 / e3 c3 a2 / c3 e3 a3 / e3 c3 a2 / c2 a2 e3 ; a4 e4 c4 a3 c4 / c5 a4 g4 c4 g4 / e5 c5 a4 g4 e4
E7sus E7@9  ; e2 b2 d3 / a3 d3 b2 / d3 a3 b3 / e2 b2 d3 / g#3 d3 b2 ; d5 b4 a4 e4 a4 / b4 a4 e4 d4 e4 / g#4 e4 d4 b3 d4
Amaj9       ; a1 e2 c#3 g#3 b3 / . . . . . / . . . . . ; . . . . . / c#4 e4 g#4 b4 c#5 / e5 b4 g#4 e4 c#4
F#m9        ; f#1 c#2 a2 c#3 e3 / . . . . . / . . . . . ; . . . . . / a3 c#4 e4 g#4 c#5 / e5 c#5 g#4 e4 c#4
Dmaj9       ; d2 a2 f#3 a3 c#4 / . . . . . / . . . . . ; . . . . . / e4 f#4 a4 c#5 e5 / f#5 c#5 a4 f#4 e4
C#7sus C#7@10 ; c#2 g#2 f#3 b3 c#4 / . . . . . / c#2 g#2 e#3 g#3 b3 ; . . . . . / f#4 g#4 b4 c#5 f#5 / e#5 - - - -
F#m7        ; f#1 c#2 a2 e3 a3 / c#2 a2 c#3 e3 a3 / f#2 c#3 e3 a3 c#4 ; f#5 a4 c#5 / e5 a4 c#5 / c#5 e4 a4 / e5 a4 c#5 / a5 c#5 e5
Bm11        ; b1 f#2 d3 a3 d4 / f#2 d3 f#3 a3 d4 / b2 f#3 a3 d4 a3 ; f#5 a4 d5 / e5 a4 d5 / d5 f#4 a4 / b4 e4 a4 / f#5 a4 d5
Em7         ; e2 b2 g3 b3 d4 / b2 g3 b3 d4 b3 / e3 g3 b3 d4 b3 ; g5 b4 d5 / d5 g4 b4 / b4 e4 g4 / d5 g4 b4 / e5 g4 b4
A13         ; a1 e2 c#3 g3 b3 / e2 c#3 g3 b3 c#4 / a2 e3 g3 c#4 g3 ; f#5 g4 b4 / e5 g4 b4 / c#5 e4 g4 / e5 g4 c#5 / c#5 e4 g4
Dmaj9/F#    ; f#1 d2 a2 f#3 c#4 / d2 a2 f#3 a3 c#4 / a2 d3 f#3 a3 f#3 ; a5 c#5 f#5 / f#5 a4 c#5 / e5 a4 c#5 / c#5 f#4 a4 / a4 e4 f#4
Gmaj9       ; g1 d2 b2 f#3 a3 / d2 b2 f#3 a3 b3 / g2 d3 f#3 a3 f#3 ; b4 f#4 a4 / a4 d4 f#4 / b4 f#4 a4 / d5 f#4 a4 / f#5 a4 d5
Gm6         ; g1 d2 bb2 e3 g3 / d2 bb2 e3 g3 bb3 / g2 d3 e3 bb3 g3 ; e5 g4 bb4 / d5 g4 bb4 / bb4 e4 g4 / d5 - - / - - -
A9sus A7@10 ; a1 e2 d3 g3 b3 / e2 d3 g3 b3 g3 / a2 e3 g3 c#4 g3 ; b4 d4 g4 / d5 g4 b4 / d5 - - / - g5 - / - - -
"""


def meeting():
    notes, changes, chords = [], [], []
    for bar, row in enumerate(MEETING.strip().splitlines()):
        names, *hands = (part.strip() for part in row.split(";"))
        t = F(15, 2) * bar
        for name in names.split():
            name, _, at = name.partition("@")
            chords.append((t + int(at or 0) * E, name))
        for staff, text in zip(("lh", "rh"), hands):
            i = 0
            for group in text.split("/"):
                keys = group.split()
                for j, k in enumerate(keys):
                    if k == "-":
                        at, key, n, st, v = notes[-1]
                        notes[-1] = (at, key, n if j and n >= F(len(keys), 2) and i * E + t < at + n else n + E, st, v)
                    elif k != ".":
                        first = j == 0 or keys[j - 1] == "-"
                        sings = first and staff == "rh"
                        moving = any(x not in "-." for x in keys[1:])
                        n = F(len(keys), 2) if first and moving else E
                        vel = 52 if sings else 45 if first and i == 0 else 41 if first else 36
                        notes.append((t + i * E, k, n, staff, vel))
                    i += 1
            assert i == 15, (bar + 1, staff, i)
    return notes, chords, F(15, 2) * (bar + 1)


# ------------------------------------------------------------------ 16b
# chord ; the tune, in order ; the note that leans ; the left hand's two bars.
# Five notes of tune: the line goes round in fives, and every third note is held. Three: it goes
# round in threes and every fifth is held. With `low`, the left hand has the line instead, and the
# right hand sings the tune alone.
HIDDEN = """
Ebmaj9       ; g4 d5 c5 bb4 f4 ; b4 ; eb2+bb2:1 g3:3 | bb3:2 g3:2
Cm9          ; c5 g4 bb4 d5 f5 ; e5 ; c2+g2:1 eb3:3 | bb3:2 eb3:2
Abmaj9       ; eb5 c5 g4 bb4 f4 ; e4 ; ab1+eb2:1 c3:3 | g3:2 c3:2
Bb13sus Bb13 ; f4 c5 bb4 g4 d5 ; f#4 ; bb1+f2:1 eb3:3 | bb1+d3:2 ab3:2
low Ebmaj9/G ; g4 bb4 f5 d5 c5 ; c5 ; g1 eb2 bb2 g3 d4 | g1 eb2 bb2 g3 d4
low Abm6     ; cb5 eb5 f4 ab4 eb4 ; a4 ; ab1 eb2 cb3 f3 ab3 | ab1 eb2 cb3 f3 ab3
C7sus C7     ; bb4 d5 g4 c5 e5 ; e4 ; c2+g2:1 f3:3 | c2+e3:2 bb3:2
Fm11         ; f4 c5 ab4 eb5 bb4 ; a4 ; f1+c2:1 ab2:3 | eb3:2 ab2:2
Bb9sus Bb9   ; bb4 f4 c5 ab4 d5 ; c5 ; bb1+f2:1 ab2:1 eb3:2 | bb1+ab2:1 d3:3
Gbmaj7       ; db5 bb4 f4 ; g4 ; gb1+db2:1 bb2:1 f3:2 | db3:1 bb2:1 f3:2
Dbmaj9/F     ; ab4 c5 eb5 ; a4 ; f1+ab2:1 db3:1 ab3:2 | db3:1 ab2:1 f3:2
Ebm9         ; bb4 db5 f5 ; d5 ; eb2+bb2:1 gb3:1 db4:2 | bb3:1 gb3:1 db3:2
Cbmaj7       ; eb5 bb4 gb4 ; e4 ; cb2+gb2:1 eb3:1 bb3:2 | gb3:1 eb3:1 bb2:2
Bb9sus Bb9   ; f4 c5 d5 ; f#5 ; bb1+f2:1 ab2:1 eb3:2 | bb1+ab2:1 d3:1 ab3:2
low Ebmaj9   ; g5 d5 f5 bb4 c5 ; c#5 ; eb2 bb2 g3 d4 bb3 | eb2 bb2 g3 d4 bb3
low Cm9      ; d5 g4 bb4 d5 g5 ; e5 ; c2 g2 eb3 bb3 g3 | c2 g2 eb3 bb3 g3
low Abmaj9 Abm6 ; eb5 c5 bb4 cb5 f4 ; a4 ; ab1 eb2 c3 g3 c4 | ab1 eb2 cb3 f3 ab3
low Bb13sus Bb13 ; bb4 c5 g4 f4 d5 ; f#4 ; bb1 f2 eb3 ab3 c4 | bb1 f2 d3 ab3 c4
"""


def hidden():
    notes, chords = [], []
    for unit, row in enumerate(HIDDEN.strip().splitlines()):
        names, tune, lean, left = (part.strip() for part in row.split(";"))
        t, names, tune, left = F(8 * unit), names.split(), tune.split(), left.split("|")
        low = names[0] == "low"
        names = names[low:]
        for i, name in enumerate(names):
            chords.append((t + 4 * i, name))
        k = len(tune)          # the line goes round in k
        held = 15 // k         # and every `held`th note is the tune's
        line = [None] * k
        for i, note in enumerate(tune):
            line[i * held % k] = note
        for i in range(15):
            if i % held == 0:  # held until, at the soonest, the line comes back to it
                notes.append((t + i * E, tune[i // held], 3 * E, "rh", 49 if i else 45))
            elif not low:
                notes.append((t + i * E, line[i % k], E, "rh", 38 if i % 2 else 36))
        notes.append((t + 15 * E, lean, E, "rh", 46))
        if low:  # five notes round and round; the new chord is taken on its own downbeat
            for bar, cell in enumerate(left):
                cell = cell.split()
                for i in range(8 if bar == 0 else 7):
                    j = (i if len(names) > 1 or not bar else i + 8) % 5
                    notes.append((t + 4 * bar + i * E, cell[j], E, "lh", 39 if j == 0 else 36))
            continue
        for bar, text in enumerate(left):
            at = t + 4 * bar
            for token in text.split():
                keys, n = token.split(":")
                for key in keys.split("+"):
                    notes.append((at, key, F(n), "lh", 37 if at == t else 40))
                at += F(n)
            assert at == t + 4 * bar + 4, row
    return notes, chords, F(8 * (unit + 1))


# ------------------------------------------------------------------ 16c
# chord ; left ; right, a bar of three beats each. Five notes share the bar evenly, three have a
# beat each, and note:beats says anything else.
OVER = """
Amaj9     ; a1 e2 c#3 ; e4 g#4 b4 c#5 e5
F#m9      ; f#1 c#2 a2 ; e5 c#5 g#4 e4 c#4
Dmaj7     ; d2 a2 f#3 ; a3 c#4 f#4 a4 c#5
Dm6       ; d2 a2 f3 ; f4+b4:2 d5:1
Amaj7/C#  ; c#2 a2 e3 ; g#4+c#5:3
Dmaj9     ; d2 a2 f#3 ; f#4 a4 c#5 e5 f#5
Bm9       ; b1 f#2 d3 ; e5 c#5 a4 f#4 a4
C#m7      ; c#2 g#2 e3 ; b4 g#4 e4 b3 e4
F#7b9/A#  ; a#1 f#2 e3 ; g4+c#5:2 e5:1
Bm        ; b1 f#2 d3 ; f#4+d5:3
E9sus     ; e2 b2 d3 ; a4 d5 f#5 d5 a4
E7        ; e2 b2 g#3 ; g#4 b4 d5 e5 g#5
Amaj9     ; a1 e2 c#3 ; e5 c#5 b4 g#4 e4
Cmaj9     ; c2 g2 e3 ; b4+e5:2 d5:1
Fmaj7     ; f1 c2 a2 ; c5+e5:3
Bbmaj9    ; bb1 f2 d3 a3 f3 ; d5 c5 a4
Gm7       ; g1 d2 bb2 f3 d3 ; bb4 d5 f5
Ebmaj9    ; eb2 bb2 g3 d4 bb3 ; g5 f5 d5
Cm9       ; c2 g2 eb3 ; g4+d5:2 bb4:1
D7sus D7@2 ; d2 a2 d2+c3 ; g4+c5:2 f#4+c5:1
Gmaj7     ; g1 d2 b2 ; f#4 b4 d5 f#5 d5
Em9       ; e2 b2 g3 ; d5 b4 f#4 d4 b3
Cmaj9     ; c2 g2 e3 ; e4 g4 b4 d5 e5
F#m7b5    ; f#1 e2 c3 ; a4+c5:2 e5:1
B7sus B7@2 ; b1 f#2 b1+a2 ; b4+e5:2 a4+d#5:1
Emaj9     ; e2 b2 g#3 ; g#4 b4 d#5 f#5 g#5
C#m7      ; c#2 g#2 e3 ; e5 b4 g#4 e4 g#4
Amaj7     ; a1 e2 c#3 g#3 c#4 ; c#5 e5 g#5
Am6       ; a1 e2 c3 ; f#4+c5:2 e5:1
E/G#      ; g#1 e2 b2 ; g#4+b4:3
F#m9      ; f#1 c#2 a2 ; c#4 e4 g#4 c#5 e5
Bm9       ; b1 f#2 d3 ; f#5 c#5 a4 f#4 c#5
E13sus    ; e2 b2 d3 a3 d4 ; c#5 b4 f#4
E7sus     ; e2 b2 a3 ; a4+d5:2 b4:1
E7        ; e2 d3 g#3 ; g#4+d5:2 b4:1
"""


def over():
    notes, chords = [], []
    for bar, row in enumerate(OVER.strip().splitlines()):
        names, *hands = (part.strip() for part in row.split(";"))
        t = F(3 * bar)
        for name in names.split():
            name, _, at = name.partition("@")
            chords.append((t + int(at or 0), name))
        for staff, text in zip(("lh", "rh"), hands):
            tokens, at = text.split(), t
            for i, token in enumerate(tokens):
                keys, _, n = token.partition(":")
                n = F(n) if n else F(3, len(tokens))
                top = max(keys.split("+"), key=midi)
                for key in keys.split("+"):
                    if staff == "lh":
                        vel = 44 if i == 0 else 37
                    elif len(tokens) == 5:
                        vel = (44, 39, 40, 41, 45)[i]
                    else:
                        vel = 49 if key == top else 39
                    notes.append((at, key, n, staff, vel))
                at += n
            assert at == t + 3, row
    return notes, chords, F(3 * (bar + 1))


VERSIONS = {  # title, writing, bpm, meter, sharps
    "16a-meeting-points": ("Meeting points", meeting, 112, "15/8", 2),
    "16b-the-hidden-tune": ("The hidden tune", hidden, 76, "4/4", -3),
    "16c-five-over-three": ("Five over three", over, 63, "3/4", 3),
}


def compose(name):
    title, write, bpm, meter, sharps = VERSIONS[name]
    notes, chords, beats = write()
    loop.BARS = beats / 4  # cradle_orbit's loop helpers count in bars of four
    p = loop.Loop(title, bpm=bpm, key_sharps=sharps, meter=meter)
    p.voices = True
    for at, chord in chords:
        p.chord(at, chord)
    changes = {at for at, _ in chords} | {beats}
    if write is hidden:
        changes |= {F(8 * u) + 15 * E for u in range(int(beats) // 8)}  # the leaning note sounds alone
    changes = sorted(changes)
    p.pedals = [(p.when(a), p.when(b) - 0.05) for a, b in zip(changes, changes[1:])]
    for at, key, n, staff, vel in notes:
        until = max(min(c for c in changes if c > at), at + n)
        p.play(at, key, vel, n, until=until, staff=staff)
    return p, beats


def perform(p):
    """The loop with its end ringing into its beginning, reverb and all."""
    q = loop.Loop(p.title, bpm=p.bpm, key_sharps=p.key_sharps, meter=p.meter)
    q.notes = loop.around(p.notes, p.bpm)
    beat, size = 60 / p.bpm, float(loop.BARS * 4)
    turns = [[t - p.LEAD + (loop.BEFORE + turn * size) * beat for t in span] for turn in (-1, 0, 1) for span in p.pedals]
    q.pedals, q.resonance = [(a, b) for a, b in turns if a >= 0], 1.0
    stems = {k: loop.closed(x, p.bpm) for k, x in by_staff(q.stems()).items()}
    p.played = q.played
    return loop.from_quiet(loop.hall(stems, 0.24))


def write_score(name, p):
    """The score, with a fifth of a three-beat bar written whole, as one of
    five quarters in the time of three."""
    cut, engrave = score.pieces, p.musicxml

    def with_labels():  # where a staff has two voices its bars come ready made: the words go inside
        whole = engrave()
        for part in whole.parts:
            bars = list(part.getElementsByClass("Measure"))
            for el in list(part.getElementsByClass(["TextExpression", "MetronomeMark"])) if bars else ():
                at = el.offset
                part.remove(el)
                home = [m for m in bars if m.offset <= at][-1]
                home.insert(at - home.offset, el)
        return whole

    p.musicxml = with_labels
    score.pieces = lambda a, b: [(a, b)] if (b - a) * 5 == 3 else cut(a, b)
    try:
        xml = p.save_score(name)
    finally:
        score.pieces = cut

    def plain(m):  # music21 writes a fifth as a dotted eighth, five in the time of four
        t = m[0]
        if "<normal-dot />" not in t or "<actual-notes>5<" not in t:
            return t
        t = t.replace("<type>eighth</type>", "<type>quarter</type>").replace("<normal-dot />", "")
        t = re.sub(r"\s*<dot />|\s*<beam[^>]*>[^<]*</beam>", "", t).replace("<normal-notes>4<", "<normal-notes>3<")
        return t.replace("<normal-type>eighth<", "<normal-type>quarter<")

    text = xml.read_text(encoding="utf8")
    xml.write_text(re.sub(r"<note.*?</note>", plain, text, flags=re.S), encoding="utf8")


def mud(p):
    """Notes a whole step or less apart that ring together below C3."""
    out, ns = set(), sorted(p.notes, key=lambda n: n.at)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            low, high = sorted((midi(a.name), midi(b.name)))
            if high < 48 and 0 < high - low <= 2 and b.at < a.at + a.secs - 0.1:
                out.add((float(a.onset), a.name, b.name))
    return sorted(out)


def report(name, x, p):
    secs = [loop.level(np.take(x, range(i, i + SR), axis=0, mode="wrap")) for i in range(0, len(x), SR // 2)]
    rise = max(b - a for a, b in zip(secs, secs[1:] + secs[:1]))
    steps = np.abs(np.diff(x, axis=0)).max(axis=1)
    spec, f = np.abs(np.fft.rfft(x.mean(axis=1))) ** 2, np.fft.rfftfreq(len(x), 1 / SR)
    print(f"{name}: {len(x) / SR:.1f} s, {lufs(x):.1f} LUFS, peak {20 * np.log10(abs(x).max()):.1f} dB, 1 s levels span "
          f"{max(secs) - min(secs):.1f} dB, biggest rise {rise:.1f} dB, 1-4 kHz "
          f"{10 * np.log10(spec[(f > 1000) & (f < 4000)].sum() / spec.sum()):.1f} dB")
    print(f"  join: step {abs(x[0] - x[-1]).max():.4f} (99th percentile {np.percentile(steps, 99):.4f}); last second "
          f"{loop.level(x[-SR:]):.1f}, across {loop.level(np.concatenate([x[-SR // 2:], x[:SR // 2]])):.1f}, first {loop.level(x[:SR]):.1f}")
    print("  every 3 s:", *(round(loop.level(x[i:i + 3 * SR])) for i in range(0, len(x) - SR, 3 * SR)), p.played)


if __name__ == "__main__":
    wanted = [a for a in sys.argv[1:] if a != "notes"]
    for name in VERSIONS:
        if wanted and name[:3] not in wanted:
            continue
        p, beats = compose(name)
        print(name, f"{float(beats) * 60 / p.bpm:.1f} s, {len(p.notes)} notes\n  clashes:", clashes(p), "\n  low:", mud(p))
        if "notes" in sys.argv:
            continue
        solos = perform(p)
        x = match_lufs(sum(solos.values()), -20)
        write_wav(RENDERS / OUT / f"{name}.wav", x, norm=False)
        write_wav(RENDERS / OUT / f"{name}-join.wav", np.concatenate([x[-10 * SR:], x[:10 * SR]]), norm=False)
        save_solos(f"{OUT}/{name}", solos)
        write_score(f"{OUT}/{name}", p)
        report(name, x, p)
