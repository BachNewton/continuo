"""Write notes by hand as text, stacked voice over voice, and put them in a Piece.

    SIGH = phrase('''
        4/4
        chords   | C#m=i                | G#7=V7            |
        rh   mf  | rq  g#4q a4e g#4e~q  | < b#4h. f c#5q>   |
        lh   p   | c#2w                 | [g#1 g#2]h  g#2h  |
        ped      | w                    | h h               |
    ''')
    SIGH.to(piece, at=0)

One line per voice, bars between `|`. A blank line starts the next system: write as many
bars side by side as stay readable. The voice is a staff of continuo.score ("rh", "lh",
"vc", "cb"...); "rh2" is a second voice on the same staff. A voice left out of a system
rests, and a line starting with # is a comment. Spaces don't matter: print(tidy(text))
lines the notes up by beat, so what sounds together stands in one column.

    g#4q      a note: name, octave, length. Lengths are w h q e s t (whole to 32nd),
              dotted "q.", tuplets "e3" (three in the time of two), "s5", "s6", "s7"
    a4e~q     lengths tied into one note; "a4e~" ties to the same note after the barline
    [c3 g3]h  a chord          rq   a rest
    g#4q>     accented         g#4q'   short: sounds for half its length
    p mf ff   dynamics, pp to fff, in force until the next one
    <         swell or fade evenly from here to the next dynamic
    spic      an articulation of that staff (score.INSTRUMENTS), in force until the next

Two lines aren't voices. `ped` is the sustain pedal: each length is one press, "rh" is
half a bar without; piano notes ring until their pedal lifts. `chords` names the harmony,
sharing the bar evenly, with "=V7" for the Roman numeral and "-" to hold.

Every bar must add up to the meter, or phrase() raises and says which one doesn't.

A phrase can be developed, never generated: SIGH.up(2, 3) is a minor third higher (letter
steps, semitones), SIGH.bars(1, 2) a slice, SIGH + OTHER one after the other, SIGH * 2 a
repeat. To vary it, slice it and write the changed bars out.
"""
import re
from dataclasses import dataclass, replace
from fractions import Fraction as F

from .sampler import midi
from .score import INSTRUMENTS

LENGTHS = {"w": F(4), "h": F(2), "q": F(1), "e": F(1, 2), "s": F(1, 4), "t": F(1, 8)}
TUPLETS = {"3": F(2, 3), "5": F(4, 5), "6": F(2, 3), "7": F(4, 7)}
DYNAMICS = {"pp": 40, "p": 54, "mp": 68, "mf": 82, "f": 98, "ff": 112, "fff": 124}
ACCENT = 14
LETTERS = "cdefgab"
NATURAL = dict(zip(LETTERS, (0, 2, 4, 5, 7, 9, 11)))

_LEN = r"[whqest][3567]?\.?"
_NAME = r"[a-g](?:#|b)?\d"
_TOKEN = re.compile(rf"(?P<what>r|{_NAME}|\[{_NAME}(?: +{_NAME})*\])"
                    rf"(?P<len>{_LEN}(?:~{_LEN})*)(?P<tie>~)?(?P<marks>[>']*)")
_SPLIT = re.compile(r"\[[^\]]*\]\S*|\S+")


@dataclass(frozen=True)
class Event:
    voice: str
    onset: F
    names: tuple
    dur: F
    vel: int
    art: str = "sus"
    short: bool = False

    @property
    def staff(self):
        return self.voice.rstrip("0123456789")


@dataclass
class Phrase:
    beats: F   # per bar
    length: F
    events: list
    chords: list  # (onset, symbol, roman)
    pedal: list   # (down, up)

    def up(self, steps, semitones):
        """Transposed: `steps` letter names and `semitones` up (negative: down), so the
        spelling stays right. A minor third is (2, 3)."""
        return replace(self, events=[replace(e, names=tuple(_shift(n, steps, semitones) for n in e.names))
                                     for e in self.events],
                       chords=[(t, _shift_chord(s, steps, semitones), r) for t, s, r in self.chords])

    def bars(self, first, last):
        """Bars `first` to `last`, counted from 1, both included."""
        a, b = (first - 1) * self.beats, last * self.beats
        return Phrase(self.beats, b - a,
                      [replace(e, onset=e.onset - a, dur=min(e.dur, b - e.onset))
                       for e in self.events if a <= e.onset < b],
                      [(t - a, s, r) for t, s, r in self.chords if a <= t < b],
                      [(d - a, min(u, b) - a) for d, u in self.pedal if a <= d < b])

    def __add__(self, other):
        n = self.length
        return Phrase(self.beats, n + other.length,
                      self.events + [replace(e, onset=e.onset + n) for e in other.events],
                      self.chords + [(t + n, s, r) for t, s, r in other.chords],
                      self.pedal + [(d + n, u + n) for d, u in other.pedal])

    def __mul__(self, times):
        out = self
        for _ in range(times - 1):
            out = out + self
        return out

    def to(self, piece, at=0, louder=0):
        """Add it to a Piece from beat `at`, every note `louder` in velocity. Returns the
        beat it ends on."""
        at = F(at)
        for e in self.events:
            hold = e.dur / 2 if e.short else e.dur
            if e.staff in ("rh", "lh"):
                hold = max([hold] + [u - e.onset for d, u in self.pedal if d <= e.onset < u])
            piece.add(at + e.onset, e.names, min(127, max(1, e.vel + louder)), e.dur, hold=hold,
                      staff=e.staff, art=e.art)
        for t, symbol, roman in self.chords:
            piece.chord(at + t, symbol, roman)
        return at + self.length


def phrase(text):
    beats, systems = _systems(text)
    events, chords, pedal, state, start = [], [], [], {}, F(0)
    for system in systems:
        for voice, first, bars in system:
            if voice == "chords":
                for i, bar in enumerate(bars):
                    names = bar.split()
                    for j, name in enumerate(names):
                        if name != "-":
                            symbol, _, roman = name.partition("=")
                            chords.append((start + beats * (i + F(j, len(names))), symbol, roman))
            elif voice == "ped":
                for i, bar in enumerate(bars):
                    t = start + i * beats
                    for tok, dur in _pedal(bar, beats, _where(start, beats, i, voice)):
                        if not tok.startswith("r"):
                            pedal.append((t, t + dur))
                        t += dur
            else:
                st = state.setdefault(voice, {"vel": None, "art": "sus", "ramp": None, "tie": None})
                for i, bar in enumerate(bars):
                    tokens = (first if i == 0 else []) + _SPLIT.findall(bar)
                    _bar(voice, tokens, start + i * beats, beats, st, events,
                         _where(start, beats, i, voice))
        start += beats * len(system[0][2])
    for voice, st in state.items():
        if st["tie"] is not None:
            raise ValueError(f"{voice}: a tie at the end goes nowhere")
        if st["ramp"] is not None:
            raise ValueError(f"{voice}: a < never reaches its next dynamic")
    return Phrase(beats, start, sorted(events, key=lambda e: e.onset), chords, pedal)


def tidy(text):
    """The same text with every bar's notes lined up by beat. Checks it first."""
    phrase(text)
    beats, systems = _systems(text)
    out = re.findall(r"^\s*(\d+/\d+)\s*$", text, re.M)
    for system in systems:
        rows = [[f"{voice} {' '.join(first)}".rstrip()] for voice, first, _ in system]
        for i in range(len(system[0][2])):
            cells = []
            for voice, _, bars in system:
                at, t, waiting = {}, F(0), []
                toks = _SPLIT.findall(bars[i])
                for j, tok in enumerate(toks):
                    dur = F(0)
                    if voice == "chords":
                        dur = beats / len(toks)
                    elif voice == "ped":
                        dur = _length(tok.lstrip("r"))
                    elif m := _TOKEN.fullmatch(tok):
                        dur = _length(m["len"])
                    waiting.append(tok)
                    if dur:
                        at[t], waiting = " ".join(waiting), []
                        t += dur
                if waiting:
                    at[t] = " ".join(waiting)
                cells.append(at)
            columns = sorted({t for at in cells for t in at})
            for t in columns:
                w = max(len(at.get(t, "")) for at in cells)
                for row, at in zip(rows, cells):
                    row.append(at.get(t, "").ljust(w))
            for row in rows:
                row.append("|")
        w = max(len(row[0]) for row in rows)
        out += [""] + [" ".join([row[0].ljust(w), "|"] + row[1:]) for row in rows]
    return "\n".join(out)


# ---------------------------------------------------------------- reading
def _systems(text):
    """(beats per bar, systems), a system being [(voice, tokens before the first bar, bars)]."""
    beats, systems, new = F(4), [], True
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            continue
        if not line:
            new = True
        elif m := re.fullmatch(r"(\d+)/(\d+)", line):
            beats = F(int(m[1]) * 4, int(m[2]))
        else:
            head, *bars = line.rstrip("|").split("|")
            voice, *first = head.split()
            if voice not in ("chords", "ped") and voice.rstrip("0123456789") not in ("rh", "lh", *INSTRUMENTS):
                raise ValueError(f"no staff called {voice!r}")
            if new:
                systems.append([])
                new = False
            systems[-1].append((voice, first, bars))
    start = 1
    for system in systems:
        counts = {voice: len(bars) for voice, _, bars in system}
        if len(counts) < len(system):
            raise ValueError(f"the system at bar {start} has a voice twice (call the second one rh2)")
        if len(set(counts.values())) > 1:
            raise ValueError(f"the system at bar {start} has lines of different lengths, in bars: {counts}")
        start += len(system[0][2])
    return beats, systems


def _bar(voice, tokens, t0, beats, st, events, where):
    t = t0
    for tok in tokens:
        if tok in DYNAMICS:
            if st["ramp"] is not None:
                _swell(events, voice, st["ramp"], t, st["vel"], DYNAMICS[tok])
                st["ramp"] = None
            st["vel"] = DYNAMICS[tok]
        elif tok == "<":
            st["ramp"] = t
        elif tok in _arts(voice):
            st["art"] = tok
        elif m := _TOKEN.fullmatch(tok):
            if st["vel"] is None:
                raise ValueError(f"{where}: no dynamic before the first note")
            dur, names = _length(m["len"]), tuple(m["what"].strip("[]").split())
            if st["tie"] is not None:
                old = events[st["tie"]]
                if old.names != names:
                    raise ValueError(f"{where}: {' '.join(old.names)} is tied, but {tok} follows")
                events[st["tie"]] = replace(old, dur=old.dur + dur)
                if not m["tie"]:
                    st["tie"] = None
            elif names != ("r",):
                vel = st["vel"] + (ACCENT if ">" in m["marks"] else 0)
                events.append(Event(voice, t, names, dur, vel, st["art"], "'" in m["marks"]))
                if m["tie"]:
                    st["tie"] = len(events) - 1
            t += dur
        else:
            raise ValueError(f"{where}: can't read {tok!r}")
    if t - t0 != beats:
        raise ValueError(f"{where}: {t - t0} beats, not {beats}: {' '.join(tokens)}")


def _swell(events, voice, a, b, v0, v1):
    for i, e in enumerate(events):
        if e.voice == voice and a <= e.onset < b:
            events[i] = replace(e, vel=e.vel + round((v1 - v0) * float((e.onset - a) / (b - a))))


def _pedal(bar, beats, where):
    out = [(tok, _length(tok.removeprefix("r"))) for tok in bar.split()]
    total = sum(d for _, d in out)
    if total != beats:
        raise ValueError(f"{where}: {total} beats, not {beats}: {bar.strip()}")
    return out


def _length(text):
    total = F(0)
    for part in text.split("~"):
        if not re.fullmatch(_LEN, part):
            raise ValueError(f"not a length: {part!r}")
        n = LENGTHS[part[0]]
        for ch in part[1:]:
            n *= F(3, 2) if ch == "." else TUPLETS[ch]
        total += n
    return total


def _arts(voice):
    staff = voice.rstrip("0123456789")
    return INSTRUMENTS[staff].arts if staff in INSTRUMENTS else ()


def _where(start, beats, i, voice):
    return f"bar {start / beats + i + 1}, {voice}"


# ---------------------------------------------------------------- transposing
def _spell(letter, octave, key):
    """The name of MIDI `key` written on `letter` in `octave`."""
    acc = key - (12 * (octave + 1) + NATURAL[letter])
    if abs(acc) > 1:
        raise ValueError(f"{letter}{octave} can't be spelled {acc:+d} semitones away: write it out")
    return letter + {0: "", 1: "#", -1: "b"}[acc] + str(octave)


def _shift(name, steps, semitones):
    i = LETTERS.index(name[0]) + steps
    return _spell(LETTERS[i % 7], int(name[-1]) + i // 7, midi(name) + semitones)


def _shift_chord(symbol, steps, semitones):
    def one(m):
        return _shift(m[0].lower() + "4", steps, semitones)[:-1].capitalize()
    return re.sub(r"(?<![A-Za-z0-9])[A-G][#b]?", one, symbol)
