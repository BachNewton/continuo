"""Dynamics for a score whose loudness was made in the mix: p, mf and hairpins, measured from each part as it sounds."""
import xml.etree.ElementTree as ET

import numpy as np

STEPS = [("pp", -90), ("p", -41), ("mp", -36.5), ("mf", -32), ("f", -27.5)]  # LUFS in the mix where each begins
SILENT, SWELL = -55, 4  # LUFS; dB of change that earns a hairpin


def name(level):
    return [k for k, at in STEPS if level >= at][-1]


def knots(y, a, b, off):
    """The corners of a line that stays within `off` dB of y between a and b."""
    line = y[a] + (y[b] - y[a]) * np.arange(b - a + 1) / max(b - a, 1)
    away = np.abs(y[a:b + 1] - line)
    if b - a < 2 or away.max() <= off:
        return [a, b]
    m = a + int(away.argmax())
    return knots(y, a, m, off)[:-1] + knots(y, m, b, off)


def phrases(levels, rest=2):
    """[(first, last)] half bars that sound, a phrase carrying on over a gap shorter than `rest`."""
    on, out = np.flatnonzero(np.asarray(levels) > SILENT), []
    for i in on:
        if out and i - out[-1][1] <= rest:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


def marks(levels):
    """[(half bar, what)] from a part's level in each half bar: a dynamic's name, "crescendo", "diminuendo" or "stop"."""
    out, levels = [], np.asarray(levels, float)
    for a, b in phrases(levels):
        y = levels[a:b + 1].copy()
        y = np.array([y[max(i - 1, 0):i + 2].max() for i in range(len(y))])  # plucked notes die away between beats: that is no diminuendo
        y = np.array([np.median(y[max(i - 1, 0):i + 2]) for i in range(len(y))])
        now = name(y[0])
        out.append((a, now))
        ks = knots(y, 0, len(y) - 1, 2.5) if len(y) > 1 else []
        for i, j in zip(ks, ks[1:]):
            change = y[j] - y[i]
            if abs(change) >= SWELL and j - i >= 2 and name(y[j]) != now:
                out += [(a + i, "crescendo" if change > 0 else "diminuendo"), (a + j, "stop")]
            if name(y[j]) != now and abs(change) >= 2.5:
                now = name(y[j])
                out.append((a + j, now))
    return out


def mark(xml, levels):
    """Write them into the MusicXML at `xml`. `levels`: {a part's printed name: its LUFS in each half bar}."""
    head = open(xml, encoding="utf8").read().split("<score-partwise")[0]
    tree = ET.parse(xml)
    root, count = tree.getroot(), 0
    names = {p.get("id"): p.findtext("part-name") for p in root.iter("score-part")}
    for part in root.iter("part"):
        if names[part.get("id")] not in levels:
            continue
        bars, divisions, at = part.findall("measure"), 1, {}
        for half, what in marks(levels[names[part.get("id")]]):
            at.setdefault(half // 2, []).append((half % 2, what))
        for i, bar in enumerate(bars):
            divisions = int(bar.findtext("attributes/divisions") or divisions)
            here = next((k for k, e in enumerate(bar) if e.tag in ("note", "backup", "forward", "direction")), len(bar))
            for half, what in reversed(at.get(i, [])):
                d = ET.Element("direction", placement="below")
                kind = ET.SubElement(d, "direction-type")
                if what in ("crescendo", "diminuendo", "stop"):
                    ET.SubElement(kind, "wedge", type=what, number="1")
                else:
                    ET.SubElement(ET.SubElement(kind, "dynamics"), what)
                if half:
                    ET.SubElement(d, "offset").text = str(divisions * 2)
                ET.SubElement(d, "staff").text = "1"
                bar.insert(here, d)
                count += 1
    with open(xml, "w", encoding="utf8") as f:
        f.write(head + ET.tostring(root, encoding="unicode"))
    return count
