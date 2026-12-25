"""The River Under the Ice: Composer's Romantic piano concerto movement, played on
Salamander (piano) and VSCO 2 CE (orchestra), shown in the Score window.

    .venv\\Scripts\\python projects\\24-river-under-ice\\render.py

Writes renders/24-river-under-ice/river.wav, its MusicXML for the Score window, a
spectrogram and metrics. The score comes from source/ (copied from Novelty-World:
src/projects/composer/pieces/); refresh it there and re-run.

Two timings live side by side. The audio plays every event exactly as written in the
ticks, with the rubato and the tempo map. The notation snaps each onset to the
simplest grid that fits its beat (sixteenths, triplets, sextuplets or 32nds), and
writes a timing sidecar so the Score window's playhead follows the performance.
"""
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from continuo.events import TICKS, read  # noqa: E402
from continuo.score import INSTRUMENTS, Piece  # noqa: E402
from continuo import SR  # noqa: E402
from continuo.sampler import REACH, piano, vsco  # noqa: E402

SOURCE = HERE / "source" / "rachmaninoff-river-under-ice.ts"
ANALYSIS = HERE / "source" / "rachmaninoff-river-under-ice.analysis.ts"
BAR = 4 * TICKS

# Composer's track -> our staff (see INSTRUMENTS in continuo/score.py)
CAST = {
    "flute": "fl", "oboe": "ob", "clarinet": "cl",
    "french_horns": "hn", "trumpets": "tpt", "trombones": "tbn",
    "timpani": "timp", "cymbals": "cym", "tolls": "bells",
    "piano_right_hand": "rh", "piano_left_hand": "lh",
    "violins": "vn", "strings_inner": "va", "cellos": "vc", "basses": "cb",
}
# Cymbals: Composer writes General MIDI drum keys, which VSCO's GM-style kit shares
# (49 crash, 51 suspended cymbal). They're drawn on a percussion staff at these places.
CYMBAL_DRAWN = {49: "a5", 51: "f5"}

# Levels. calibrate() matches every patch to the piano at the same velocity, so the
# score's own velocities do the balancing; TRIM (dB) then sits the pads back, as
# Composer's band does (strings_inner, trombones). Kyle's ear sets the rest.
TRIM = {"va": -4, "tbn": -3}


# ------------------------------------------------------------ keys and spelling
MAJOR = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
         "F": -1, "Bb": -2, "Eb": -3, "Ab": -4, "Db": -5, "Gb": -6, "Cb": -7}
MINOR = {"A": 0, "E": 1, "B": 2, "F#": 3, "C#": 4, "G#": 5, "D#": 6, "A#": 7,
         "D": -1, "G": -2, "C": -3, "F": -4, "Bb": -5, "Eb": -6, "Ab": -7}
LETTERS = "CDEFGAB"
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SHARP_ORDER, FLAT_ORDER = "FCGDAEB", "BEADGCF"


def sharps_of(name):
    """'Bbm' -> -5, 'Db' -> -5, 'Bm' -> 2"""
    return MINOR[name[:-1]] if name.endswith("m") else MAJOR[name]


def spell(pitch, sharps):
    """A MIDI pitch as a note name in a key: the scale's own spelling if it's in the
    scale, else the letter that needs the fewest accidentals (A natural, not B double
    flat, in B flat minor), breaking ties toward the key's side (A# in B minor)."""
    alter = {l: 0 for l in LETTERS}
    for l in (SHARP_ORDER[:sharps] if sharps > 0 else FLAT_ORDER[:-sharps]):
        alter[l] = 1 if sharps > 0 else -1
    pc, best = pitch % 12, None
    for l in LETTERS:
        a = (pc - NATURAL[l] + 6) % 12 - 6  # -6..5 semitones from the natural letter
        if abs(a) > 2:
            continue
        cost = (0 if a == alter[l] else 1 + abs(a)) * 10 + (0 if (a > 0) == (sharps > 0) or a == 0 else 1)
        if best is None or cost < best[0]:
            best = (cost, l, a)
    _, l, a = best
    octave = (pitch - a) // 12 - 1  # B#3 sounds as middle C: the letter's octave counts
    return l.lower() + ("#" * a if a > 0 else "b" * -a) + str(octave)


# ------------------------------------------------------------ the analysis' chord chart
def chart():
    """Chord labels and keys from the analysis: [(beat, symbol, roman)], [(beat, key)].
    Positions are 'bar' or 'bar.beat', both from 1."""
    text = ANALYSIS.read_text(encoding="utf8")
    body = text[text.index("chart(`") + 7:]
    body = body[:body.index("`")]
    chords, keys = [], []

    def at(pos):
        bar, _, beat = pos.partition(".")
        return F((int(bar) - 1) * 4 + (int(beat) - 1 if beat else 0))

    for line in body.splitlines():
        line = line.split("--")[0].strip()
        if not line or line.startswith("tempo"):
            continue
        if line.startswith("key "):
            _, pos, name, *_ = line.split()
            keys.append((at(pos), name))
            continue
        for entry in line.split("|"):
            pos, symbol, roman, *_ = entry.split() + ["-"]
            chords.append((at(pos), symbol, "" if roman == "-" else roman))
    return chords, keys


def key_at(keys, beat):
    name = keys[0][1]
    for b, k in keys:
        if b <= beat:
            name = k
    return name


def signatures(keys, total_beats, min_bars=4):
    """Key signatures to show: only keys that last `min_bars` or more (the build's
    two-bar sequence keeps the home signature, with accidentals), each from the next
    barline if it arrives mid-bar."""
    shown, current = [], sharps_of(keys[0][1])
    for (b, name), (b2, _) in zip(keys, keys[1:] + [(F(total_beats), None)]):
        s = sharps_of(name)
        if b2 - b >= 4 * min_bars and s != current:
            shown.append((F(-(-b // 4) * 4), s))
            current = s
    return shown


# ------------------------------------------------------------ played time -> written time
GRIDS = [(F(1, 4), 0.0), (F(1, 3), 0.05), (F(1, 6), 0.06), (F(1, 8), 0.08)]
LEAD = F(30, TICKS)  # an onset this close before a beat belongs to that beat


def grid_for(onsets):
    """Per beat, the grid its onsets (in beats) sit on best: a finer or odder grid must
    buy enough accuracy to be worth reading (Composer's notation/quantise.ts)."""
    cells = {}
    for b in onsets:
        cells.setdefault(int(b + LEAD), []).append(b)
    chosen = {}
    for cell, bs in cells.items():
        def cost(g):
            step, penalty = g
            return sum(abs((b - cell) - round((b - cell) / step) * step) for b in bs) / len(bs) + penalty
        chosen[cell] = min(GRIDS, key=cost)[0]
    return lambda b: cell_round(b, chosen)


def cell_round(b, chosen):
    cell = int(b + LEAD)
    step = chosen.get(cell, F(1, 4))
    return cell + round((b - cell) / step) * step


def held_end(end, onset, snap, slack=F(1, 5)):
    """Where a note's written length ends. A player lets go a little early (Composer's
    held notes stop a few ticks short of the beat); a note of a beat or more that ends
    within `slack` of a beat is written to that beat, not as a triple-dotted half
    and a 64th rest."""
    beat = round(end)
    if end - onset >= 1 and abs(end - beat) <= slack:
        return F(beat)
    return snap(end)


# ------------------------------------------------------------ writing for VSCO's ranges
def fit_ranges(staff, notes):
    """Fit a track to its VSCO patch's range (the recorded keys, plus REACH semitones
    the sampler stretches). In order:
    - a note out of range that doubles one an octave below at the same time is
      dropped: the lower line already carries it;
    - a phrase (notes with no gap over a beat) that still goes out moves by an octave
      as a whole, so the line keeps its shape;
    - a lone stray note moves by itself.
    Returns the pitches (None: dropped) and a note of what changed."""
    pitches = [n.pitch for n in notes]
    if staff not in INSTRUMENTS or INSTRUMENTS[staff].clef == "perc":
        return pitches, []
    lo, hi = vsco(INSTRUMENTS[staff].arts["sus"]).range
    lo, hi = lo - REACH, hi + REACH
    changed = []
    at = {}
    for n in notes:
        at.setdefault(n.tick, set()).add(n.pitch)
    for i, n in enumerate(notes):
        if n.pitch > hi and n.pitch - 12 in at[n.tick]:
            pitches[i] = None
            changed.append(f"bar {n.tick // BAR + 1}: dropped the top octave")
    phrases, end = [], None
    for i in sorted(range(len(notes)), key=lambda i: notes[i].tick):
        n = notes[i]
        if end is None or n.tick - end > TICKS:  # a gap of more than a beat
            phrases.append([])
        phrases[-1].append(i)
        end = n.tick + n.length if end is None else max(end, n.tick + n.length)
    for ph in phrases:
        ph = [i for i in ph if pitches[i] is not None]
        if not ph:
            continue
        top, bottom = max(pitches[i] for i in ph), min(pitches[i] for i in ph)
        shift = -12 if top > hi else 12 if bottom < lo else 0
        if shift and lo <= bottom + shift and top + shift <= hi:
            for i in ph:
                pitches[i] += shift
            changed.append(f"bar {notes[ph[0]].tick // BAR + 1}: a phrase of {len(ph)} notes {shift:+d}")
    for i, p in enumerate(pitches):
        if p is None:
            continue
        q = p
        while q > hi:
            q -= 12
        while q < lo:
            q += 12
        if q != p:
            changed.append(f"bar {notes[i].tick // BAR + 1}: one note {q - p:+d}")
            pitches[i] = q
    return pitches, changed


# ------------------------------------------------------------ levels
def loudness(inst, keys, vel=100):
    """Mean power in dB of the first second of a one-second note on each key."""
    return float(np.mean([10 * np.log10(np.mean(inst.note(k, vel, 1.0)[:SR] ** 2) + 1e-12) for k in keys]))


def calibrate(staves):
    """A gain per staff that makes velocity 100 as loud on every instrument as on the
    piano (each patch measured across its range; the cymbals on the keys we play),
    then TRIM on top."""
    ref = loudness(piano(), range(40, 85, 4))
    gains = {"piano": 1.0}
    for st in staves:
        if st in ("rh", "lh"):
            continue
        inst = vsco(INSTRUMENTS[st].arts["sus"])
        lo, hi = inst.range
        keys = list(CYMBAL_DRAWN) if st == "cym" else range(lo + 3, hi - 2, 3)
        gains[st] = 10 ** ((ref - loudness(inst, keys) + TRIM.get(st, 0)) / 20)
    return gains


# ------------------------------------------------------------ build
def build(sampled=True):
    """The Piece, and what had to change to fit VSCO's ranges. `sampled=False` keeps
    every note as written and sets no levels, for instruments that aren't VSCO's."""
    piece = read(SOURCE)
    chords, keys = chart()
    end_tick = max(n.tick + n.length for t in piece.tracks for n in t.notes)
    total_beats = -(-end_tick // BAR) * 4
    sigs = signatures(keys, total_beats)
    p = Piece(piece.header["title"], bpm=piece.bpm, meter=piece.header["metre"],
              key_sharps=sharps_of(piece.header["key"]))
    for b, s in sigs:
        p.key(b, s)
    for b, symbol, roman in chords:
        p.chord(b, symbol, roman)
    report = []
    for track in piece.tracks:
        staff = CAST[track.name]
        pitches, moved = fit_ranges(staff, track.notes) if sampled else ([n.pitch for n in track.notes], [])
        if moved:
            counts = {}
            for m in moved:
                counts[m] = counts.get(m, 0) + 1
            report.append(f"{track.name}: " + "; ".join(m + (f" (x{c})" if c > 1 else "") for m, c in counts.items()))
        beats = [F(n.tick, TICKS) for n in track.notes]
        snap = grid_for(beats)
        for n, pitch, b in zip(track.notes, pitches, beats):
            if pitch is None:
                continue
            onset = snap(b)
            written_end = held_end(F(n.tick + n.length, TICKS), onset, snap)
            dur = max(written_end - onset, F(1, 8))
            at = piece.time(n.tick)
            secs = piece.sounding(track, n)
            sharps = sharps_of(key_at(keys, onset))
            if staff == "cym":
                p.add(onset, CYMBAL_DRAWN[pitch], n.velocity, dur, staff=staff, at=at, secs=secs, key=pitch)
            else:
                p.add(onset, spell(pitch, sharps), n.velocity, dur, staff=staff, at=at, secs=secs)
    tempo_marks(p, piece)
    if sampled:
        p.gains = calibrate({n.staff for n in p.notes})
        p.seating = True
    p.pedals = sorted({(piece.time(x), piece.time(y)) for t in piece.tracks if t.role == "keys"
                       for x, y in t.pedal + piece.pedal})
    return p, report


def tempo_marks(p, piece):
    """The words: 'Adagio sostenuto', then 'rit.' and 'a tempo' around each glide.
    Each goes on the first staff with a note at that beat, since Verovio puts words in
    a bar of rest at the bar's start. The Score window's timing comes from the
    timing sidecar (Piece.timing), not from tempo marks. Call it after the notes."""
    order = list(INSTRUMENTS) + ["rh", "lh"]
    staff_at = {}
    for n in sorted(p.notes, key=lambda n: order.index(n.staff)):
        staff_at.setdefault(n.onset, n.staff)
    p.tempo(0, None, "Adagio sostenuto")
    for (t0, _, _), (t1, _, glide) in zip(piece.tempo, piece.tempo[1:]):
        if glide:
            for beat, words in ((F(round(t0 / TICKS * 4), 4), "rit."), (F(t1, TICKS), "a tempo")):
                beat = min((o for o in staff_at if o >= beat), default=beat)
                p.tempo(beat, None, words, staff=staff_at.get(beat))


if __name__ == "__main__":
    p, report = build()
    print("\n".join(report) or "everything in range")
    wav, xml = p.save("24-river-under-ice/river")
    print(wav, xml)
