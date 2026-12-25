"""Reads the notes out of a score Kyle edited in MuseScore (.mscz). Never writes to it.

    parts(path) -> {staff: [(beat, [names], beats)]}   ties joined, staves named as in continuo.score
"""
import xml.etree.ElementTree as ET
import zipfile
from fractions import Fraction as F

LENGTH = {"whole": F(4), "half": F(2), "quarter": F(1), "eighth": F(1, 2), "16th": F(1, 4), "32nd": F(1, 8)}
STAVES = {"Harp": ["harp"], "Piano": ["rh", "lh"], "Violins": ["vn"], "Violas": ["va"], "Cellos": ["vc"], "Basses": ["cb"]}


def name(note):
    """MuseScore's spelling (a place on the circle of fifths) and MIDI key, as `eb4`."""
    step, pitch = int(note.findtext("tpc")) + 1, int(note.findtext("pitch"))
    alter = step // 7 - 2
    return "fcgdaeb"[step % 7] + ("#" * alter if alter > 0 else "b" * -alter) + str((pitch - alter) // 12 - 1)


def length(element, bar):
    kind = element.findtext("durationType")
    if kind == "measure":
        return bar
    n = LENGTH[kind]
    return n * (2 - F(1, 2 ** int(element.findtext("dots") or 0)))


def parts(path, bar=F(4)):
    with zipfile.ZipFile(path) as z:
        score = ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith(".mscx")))).find("Score")
    names = [s for p in score.findall("Part") for s in STAVES[p.findtext("trackName")]]
    out = {}
    for staff, body in zip(names, score.findall("Staff"), strict=True):
        notes, tied = [], {}
        for i, measure in enumerate(body.findall("Measure")):
            for voice in measure.findall("voice"):
                at, ratio = i * bar, F(1)
                for e in voice:
                    if e.tag == "Tuplet":
                        ratio = F(int(e.findtext("normalNotes")), int(e.findtext("actualNotes")))
                    elif e.tag == "endTuplet":
                        ratio = F(1)
                    elif e.tag == "location":
                        at += 4 * F(e.findtext("fractions"))
                    elif e.tag in ("Chord", "Rest"):
                        n = length(e, bar) * ratio
                        assert not any(c.tag.startswith(("grace", "acciac", "appog")) for c in e), "a grace note: not read yet"
                        fresh = []
                        for note in e.findall("Note"):
                            k = name(note)
                            if (k, at) in tied:
                                row = tied.pop((k, at))
                                row[2] += n
                            else:
                                row = [at, k, n]
                                fresh.append(row)
                            if note.find("Spanner[@type='Tie']/next") is not None:
                                tied[k, at + n] = row
                        notes += fresh
                        at += n
        assert not tied, (staff, tied)
        out[staff] = sorted((a, k, n) for a, k, n in notes)
    return out
