"""The piece as the pictures need it, read from its sheet music and timing file.

load(name) gives a Piece: notes, chords and sections, with every beat placed in seconds. Nothing
here knows about any one piece: loops() finds figures that go round, and themes() finds tunes that
come back in another instrument, another key or at another speed.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DRAFT = "Short scores for Kyle/00 - The journey, draft 1"


@dataclass
class Note:
    part: str
    staff: int
    midi: int
    name: str
    beat: float
    length: float
    on: float = 0.0   # seconds
    off: float = 0.0


@dataclass
class Piece:
    name: str
    wav: Path
    notes: list      # in order of start
    chords: list     # (second, beat, "Gmaj9", [pitch classes])
    sections: list   # (second, beat, "The past")
    clock: list      # [[beat, second], ...]
    home: int        # pitch class of the last chord: where the piece ends up
    drums: set       # staves that only strike

    def span(self):
        """Lowest and highest pitch."""
        m = [n.midi for n in self.notes if n.staff not in self.drums]
        return min(m), max(m)

    def at(self, beat):
        b, s = np.array(self.clock).T
        if beat > b[-1]:
            return float(s[-1] + (beat - b[-1]) * (s[-1] - s[-2]) / (b[-1] - b[-2]))
        return float(np.interp(beat, b, s))

    def beat(self, sec):
        b, s = np.array(self.clock).T
        lo = (s[1] - s[0]) / (b[1] - b[0])
        if sec < s[0]:
            return float(b[0] + (sec - s[0]) / lo)
        if sec > s[-1]:
            return float(b[-1] + (sec - s[-1]) * (b[-1] - b[-2]) / (s[-1] - s[-2]))
        return float(np.interp(sec, s, b))

    def section(self, starts_with):
        """(beat it starts, beat the next one starts)"""
        marks = [b for _, b, _ in self.sections] + [self.notes[-1].beat + 4]
        i = next(i for i, s in enumerate(self.sections) if s[2].startswith(starts_with))
        return marks[i], marks[i + 1]


def load(name=DRAFT):
    folder, title = name.split("/")
    score = ROOT / "renders/scores" / f"{folder}__{title}.musicxml"
    kept = ROOT / "renders/30-youtube" / f".{title}.json"
    if not kept.exists() or kept.stat().st_mtime < score.stat().st_mtime:
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(_read(score)), encoding="utf8")
    d = json.loads(kept.read_text(encoding="utf8"))
    p = Piece(title, ROOT / "renders" / folder / f"{title}.wav", [Note(*n) for n in d["notes"]], [], [],
              json.loads(score.with_suffix(".timing.json").read_text()), 0, set())
    for n in p.notes:
        n.on, n.off = p.at(n.beat), p.at(n.beat + n.length)
    p.chords = [(p.at(b), b, name, pcs) for b, name, pcs in d["chords"]]
    p.sections = [(p.at(b), b, text) for b, text in d["sections"]]
    p.home = p.chords[-1][3][0] if p.chords else d["home"]
    for staff in {n.staff for n in p.notes}:
        mine = [n for n in p.notes if n.staff == staff]
        if len({n.midi for n in mine}) == 1 and max(n.length for n in mine) <= 1 and len(mine) > 8:
            p.drums.add(staff)
    return p


def _read(score):
    import music21 as m
    s = m.converter.parse(score)
    notes, words = [], []
    for staff, part in enumerate(s.parts):
        flat = part.stripTies().flatten()
        for n in flat.notes:
            if not isinstance(n, m.harmony.Harmony):
                notes += [[part.partName, staff, q.midi, q.name.replace("-", "b"), float(n.offset), float(n.quarterLength)]
                          for q in n.pitches]
        words += [(float(e.offset), e) for e in flat.getElementsByClass(m.expressions.TextExpression)]
    # Section names are in italics, and so are notes to the composer ("NEW: ..."), which aren't for the picture
    chords = {b: [b, _pretty(e.content), _tones(e.content)] for b, e in words if _tones(e.content)}
    sections = [[b, e.content] for b, e in words if e.style.fontStyle == "italic" and not _tones(e.content)]
    sections = [[b, text] for b, text in sections if not re.match(r"[A-Z]{3,}:", text)]
    chords = list(chords.values())
    keys = list(s.recurse().getElementsByClass(m.key.KeySignature))
    return {"home": (keys[-1].sharps * 7) % 12 if keys else 0, "notes": sorted(notes, key=lambda n: (n[4], n[2])), "chords": sorted(chords, key=lambda c: c[0]),
            "sections": sorted(sections, key=lambda c: c[0])}


KINDS = {"": (0, 4, 7), "+": (0, 4, 8), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11),
         "m9": (0, 3, 7, 10, 2), "maj9": (0, 4, 7, 11, 2), "9": (0, 4, 7, 10, 2), "m11": (0, 3, 7, 10, 2, 5),
         "9sus": (0, 5, 7, 10, 2), "13sus": (0, 5, 7, 10, 2, 9), "13": (0, 4, 7, 10, 2, 9), "7♭9": (0, 4, 7, 10, 1),
         "add9": (0, 4, 7, 2), "m6": (0, 3, 7, 9), "m7♭5": (0, 3, 6, 10), "6": (0, 4, 7, 9),
         "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "aug": (0, 4, 8), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "7sus4": (0, 5, 7, 10),
         "11": (0, 4, 7, 10, 2, 5), "7♯9": (0, 4, 7, 10, 3), "maj7♯11": (0, 4, 7, 11, 6), "mmaj7": (0, 3, 7, 11)}


def _pretty(symbol):
    return re.sub(r"(?<=[A-G])b", "♭", symbol).replace("#", "♯")


def _tones(symbol):
    """Pitch classes of a chord name such as "D7♭9" or "Em/G"; None if it isn't one."""
    if not re.fullmatch(r"[A-G][♯♭#b]?(maj|m|dim|aug|sus|add|[0-9♯♭#b+])*(/[A-G][♯♭#b]?)?", symbol):
        return None
    symbol = _pretty(symbol)

    def root(text):
        n = 2 if text[1:2] in "♯♭" and len(text) > 1 else 1
        return ({"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[text[0]]
                + {"♯": 1, "♭": -1}.get(text[1:2], 0)) % 12, text[n:]
    top, _, bass = symbol.partition("/")
    if top[:1] not in list("ABCDEFG"):
        return None
    r, kind = root(top)
    kind = kind.replace("b", "♭")
    if kind not in KINDS:
        print(f"unknown chord {symbol!r}: left out")
        return None
    tones = [(r + k) % 12 for k in KINDS[kind]]
    return tones + [b for b in [root(bass)[0]] if b not in tones] if bass else tones


def loops(piece, periods=range(3, 10)):
    """The going-round figures: {period: [(Note, place in the figure)]}. A figure of n notes is one
    where each note comes back n notes later. Its place counts from the chord it began with."""
    changes = {round(b, 3) for _, b, *_ in piece.chords}
    lines = {}
    for n in piece.notes:
        if n.length <= 0.5 and n.staff not in piece.drums:
            lines.setdefault(n.staff, {}).setdefault(round(n.beat, 3), []).append(n)
    found = {p: {} for p in periods}
    for line in lines.values():
        line = [v[0] for _, v in sorted(line.items()) if len(v) == 1]
        taken = [False] * len(line)  # a figure of 3 is also one of 6: the shortest counts
        for p in periods:
            def back(i):
                return (i + p < len(line) and line[i].midi == line[i + p].midi
                        and abs(line[i + p].beat - line[i].beat - p * line[i].length) < .01)
            fits = [False] * len(line)
            for i in range(len(line) - p):  # a whole figure that comes round again
                if not any(taken[i:i + 2 * p]) and all(back(j) for j in range(i, i + p)) and len({m.midi for m in line[i:i + p]}) >= min(p, 4):
                    fits[i:i + 2 * p] = [True] * (2 * p)
            taken = [a or b for a, b in zip(taken, fits)]
            place = 0
            for i, n in enumerate(line):
                if not fits[i]:
                    continue
                place = place + 1 if i and fits[i - 1] else 0
                if round(n.beat, 3) in changes and [m.midi for m in line[i:i + p]] != [m.midi for m in line[max(0, i - p):i]]:
                    place = 0
                found[p].setdefault(round(n.beat, 3), (n, place % p))
    return {p: [v[b] for b in sorted(v)] for p, v in found.items() if v}


@dataclass
class Statement:
    """One playing of a tune."""
    theme: int
    part: str
    staff: int
    notes: list
    parent: int = None  # which statement it was handed down from; None for the first
    depth: int = 0


def themes(piece, size=7):
    """Tunes that come back, as Statements in order of time. Two playings are the same tune when
    size notes running have the same steps and the same rhythm, whatever the key or the speed. Each
    playing's parent is the latest one that began before it, so two at once are brother and sister."""
    going = {id(n) for v in loops(piece).values() for n, _ in v}
    lines, seen = {}, {}
    for n in piece.notes:
        if n.length >= .5 and n.staff not in piece.drums and id(n) not in going:
            line = lines.setdefault(n.staff, {})
            if n.beat not in line or n.midi > line[n.beat].midi:
                line[n.beat] = n
    lines = {k: [v[b] for b in sorted(v)] for k, v in lines.items()}
    shapes = {}
    for staff, line in lines.items():
        for i in range(len(line) - size + 1):
            w = line[i:i + size]
            gaps = [b.beat - a.beat for a, b in zip(w, w[1:])]
            if len({n.midi for n in w}) >= 4 and max(gaps) <= 6 * min(gaps):
                key = (tuple(b.midi - a.midi for a, b in zip(w, w[1:])), tuple(round(g / gaps[0], 2) for g in gaps))
                shapes[staff, i] = key
                seen.setdefault(key, []).append(w[0].beat)
    again = {k for k, v in seen.items() if max(v) - min(v) >= 4}
    spans = []
    for staff, line in lines.items():
        hits = [i for i in range(len(line)) if shapes.get((staff, i)) in again]
        for i in hits:
            if spans and spans[-1][0] == staff and i < spans[-1][2] and line[i].beat - line[i - 1].beat <= 6:
                spans[-1][2] = i + size
                spans[-1][3].append(shapes[staff, i])
            else:
                spans.append([staff, i, i + size, [shapes[staff, i]]])
    spans.sort(key=lambda s: lines[s[0]][s[1]].beat)
    out, first = [], []  # first: for each tune, the shapes in it and the one it opens with
    for staff, a, b, keys in spans:
        theme = next((k for k, (known, _) in enumerate(first) if known & set(keys)), None)
        if theme is None:
            theme = len(first)
            first.append((set(), keys[0]))
        first[theme][0].update(keys)
        # A long stretch may hold the tune more than once: cut where it opens again
        cuts = [a] + [i for i in range(a + size, b) if shapes.get((staff, i)) == first[theme][1]] + [b]
        out += [Statement(theme, lines[staff][a].part, staff, lines[staff][i:j]) for i, j in zip(cuts, cuts[1:])]
    out.sort(key=lambda s: s.notes[0].beat)
    for i, s in enumerate(out):
        older = [j for j in range(i) if out[j].theme == s.theme and out[j].notes[0].beat < s.notes[0].beat - 1]
        if older:
            s.parent = older[-1]
            s.depth = out[older[-1]].depth + 1
    return out


def tune(piece, played):
    """The line to follow: whoever has a theme in the upper half of the piece's range, and
    otherwise the highest line that isn't a figure. A bass that repeats is a theme but not the tune."""
    lo, hi = piece.span()
    played = [s for s in played if np.mean([n.midi for n in s.notes]) > (lo + hi) / 2]
    going = {id(n) for v in loops(piece).values() for n, _ in v}
    has = {}
    for s in played:
        for n in s.notes:
            has.setdefault(n.beat, []).append(n)
    spans = [(s.notes[0].beat, s.notes[-1].beat + s.notes[-1].length) for s in played]
    out = {b: max(v, key=lambda n: n.midi) for b, v in has.items()}
    for n in piece.notes:
        if n.length >= .5 and n.midi > (lo + hi) / 2 and n.staff not in piece.drums and id(n) not in going:
            if n.beat not in has and not any(a <= n.beat < b for a, b in spans):
                if n.beat not in out or n.midi > out[n.beat].midi:
                    out[n.beat] = n
    return [out[b] for b in sorted(out)]


def moving(piece, lead):
    """The accompaniment that moves without going round: runs of short notes, one line for each staff
    that has them, without the figures and the tune. Doublings are left out."""
    skip = {id(n) for v in loops(piece).values() for n, _ in v} | {id(n) for n in lead}
    taken, out = {(n.beat, n.midi % 12) for n in piece.notes if id(n) in skip}, []
    for staff in sorted({n.staff for n in piece.notes} - piece.drums, reverse=True):
        line = {}
        for n in piece.notes:
            if n.staff == staff and n.length <= 1 and id(n) not in skip and (n.beat, n.midi % 12) not in taken:
                line.setdefault(n.beat, n)
        run = []
        for n in [line[b] for b in sorted(line)] + [None]:
            if run and (n is None or n.beat - run[-1].beat > 1.01):
                if len(run) >= 3:
                    out.append(run)
                    taken |= {(m.beat, m.midi % 12) for m in run}
                run = []
            run.append(n)
    return out


def titles(piece):
    """[(second, words)] for the viewer, from titles/<piece>.txt. The score's own section names are
    notes for the composer and never go on the picture."""
    slug = re.sub(r"^[\d\s-]+|, draft.*$", "", piece.name).lower().replace(" ", "-")
    path = Path(__file__).parent / "titles" / f"{slug}.txt"
    if not path.exists():
        return []
    out = []
    for row in path.read_text(encoding="utf8").splitlines():
        if "|" in row and not row.startswith("#"):
            where, words = (x.strip() for x in row.split("|", 1))
            found = [t for t, _, name in piece.sections if name.startswith(where)]
            if found:
                out.append((found[0], words))
            else:
                print(f"titles: no section begins {where!r}")
    return sorted(out)


def title_at(all_titles, t, hold=6.5):
    """(words, how strongly to show them) at second t: in over a second, and out again."""
    at = max((x for x in all_titles if x[0] <= t), default=None)
    if at is None:
        return "", 0
    age = t - at[0]
    return at[1], max(0, min(1, age, hold - age))


def spelled(pc, chord):
    """A pitch class's name, with flats when the chord's own name has them."""
    flats = re.search(r"[A-G]♭", chord) or re.match(r"(F|[CGDF]m(?!aj))(?!♯)", chord)
    return (["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"] if flats else
            ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "G♯", "A", "B♭", "B"])[pc % 12]


def loudness(piece, rate=50):
    """{part: how loud it really is, rate times a second, 1 = its own loud}, from the solo recordings
    beside the WAV. Empty if there are none."""
    import soundfile as sf
    folder = piece.wav.with_suffix(".parts")
    kept = ROOT / "renders/30-youtube" / f".{piece.name}.npz"
    solos = sorted(folder.glob("*.flac"))
    if not solos:
        return {}
    if not kept.exists() or kept.stat().st_mtime < max(f.stat().st_mtime for f in solos):
        out = {}
        for f in solos:
            x, sr = sf.read(f, dtype="float32", always_2d=True)
            hop = sr // rate
            n = len(x) // hop
            e = np.sqrt((x[:n * hop] ** 2).mean(1).reshape(n, hop).mean(1))
            loud = e[e > e.max() * .01]
            out[f.stem] = np.minimum(e / (np.percentile(loud, 95) if len(loud) else 1), 1.5).astype(np.float32)
        np.savez(kept, **out)
    with np.load(kept) as z:
        soft = np.hanning(rate // 4)  # a tenth of a second or so: swells and decays, not the tone's own flutter
        return {k: np.convolve(z[k], soft / soft.sum(), "same") for k in z.files}


def carriers(played, note):
    """The parts that have this note of this tune, together or in octaves."""
    own = {s.theme for s in played if any(n is note for n in s.notes)}
    return list(dict.fromkeys(s.part for s in played if s.theme in own for n in s.notes
                              if abs(n.beat - note.beat) < .01 and (n.midi - note.midi) % 12 == 0))


if __name__ == "__main__":
    import sys
    p = load(sys.argv[1] if len(sys.argv) > 1 else DRAFT)
    print(len(p.notes), "notes,", len(p.chords), "chords, home", p.home, "drums", p.drums)
    print("figures:", {k: len(v) for k, v in loops(p).items()})
    for i, s in enumerate(themes(p)):
        print(f"{i:3} tune {s.theme} {s.part:14} beat {s.notes[0].beat:6.1f} {len(s.notes):3} notes from {s.parent}", " ".join(n.name for n in s.notes[:12]))
