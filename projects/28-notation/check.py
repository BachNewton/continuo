"""Check a writer's file without rendering it: length, staves, ranges, and every place
where two notes sound a half step (or its octaves) apart for half a beat or more.

    .venv\\Scripts\\python projects\\28-notation\\check.py projects\\28-notation\\writers\\<file>.py
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from briefs import BRIEFS, beats
from continuo.sampler import midi, piano, vsco
from continuo.score import INSTRUMENTS


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.PIECES


def problems(name, piece):
    """What breaks the assignment."""
    out, staves, ranges = [], BRIEFS[name][5], {}
    per_bar, end = BRIEFS[name][2], beats(name)
    for n in piece.notes:
        where = f"bar {n.onset // per_bar + 1} beat {float(n.onset % per_bar) + 1:g}, {n.staff} {n.name}"
        if n.staff not in staves:
            out.append(f"{where}: this piece has no {n.staff}")
            continue
        key = "piano" if n.staff in ("rh", "lh") else (n.staff, n.art)
        if key not in ranges:
            ranges[key] = (piano() if key == "piano" else vsco(INSTRUMENTS[n.staff].arts[n.art])).range
        lo, hi = ranges[key]
        if not lo <= midi(n.name) <= hi:
            out.append(f"{where}: out of range ({lo}-{hi} in MIDI, this is {midi(n.name)})")
        if not 0 <= n.onset < end:
            out.append(f"{where}: starts outside the {end} beats")
    last = max(n.onset + n.dur for n in piece.notes)
    if last <= end - per_bar:
        out.append(f"ends at beat {last}: the last bar is empty")
    missing = set(staves) - {n.staff for n in piece.notes}
    if missing:
        out.append(f"nothing written for {missing}")
    return out


def rubs(name, piece):
    per_bar = BRIEFS[name][2]
    notes = sorted(piece.notes, key=lambda n: n.onset)
    for i, a in enumerate(notes):
        for b in notes[i + 1:]:
            if b.onset >= a.onset + a.hold:
                break
            both = min(a.onset + a.hold, b.onset + b.hold) - b.onset
            if both >= 0.5 and abs(midi(a.name) - midi(b.name)) % 12 in (1, 11):
                yield (f"bar {b.onset // per_bar + 1} beat {float(b.onset % per_bar) + 1:g}: "
                       f"{a.staff} {a.name} and {b.staff} {b.name} for {float(both):g} beats")


if __name__ == "__main__":
    for name, build in load(sys.argv[1]).items():
        piece = build()
        found = problems(name, piece)
        print(f"{name}: {len(piece.notes)} notes, {'OK' if not found else 'PROBLEMS'}")
        for line in found:
            print("  !", line)
        for line in rubs(name, piece):
            print("  half step:", line)
