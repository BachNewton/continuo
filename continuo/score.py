"""A score written in beats: one source for both the audio and the sheet music.
Piano on two staves, plus any of the VSCO instruments in INSTRUMENTS on their own staves.

    p = Piece("fall", bpm=80)
    p.add(0, ["a3", "a4"], vel=124, dur=F(1, 2))          # beats from the start
    p.add(F(1, 2), ["g#3", "g#4"], vel=114, dur=F(3, 2))
    p.save("22-romantic/fall-x")   # WAV in renders/, MusicXML in renders/scores/

Note names keep their spelling (B# stays B#, not C) for the notation. Staff: each
add() goes on one staff, treble if its notes average middle C or above, unless
`staff` says otherwise. `hold` is how
long a note sounds (the pedal), in beats; `dur` is what's written. The notation keeps
each staff to one chord at a time: a note's written length is cut where the next
note on its staff begins.

Orchestra: add(..., staff="vc", art="spic") puts notes on the cello staff, played with
that articulation's samples (see INSTRUMENTS); "cb" is the contrabass, written at
sounding pitch on an octave-down bass clef. Every part is written at concert pitch.

A performance can live in the score: add(..., at=seconds, secs=seconds) plays the note
exactly then and for that long, while `onset`/`dur` stay the tidy written rhythm.
tempo() and key() mark changes on the notation.

Label harmony with chord(onset, "G#7b9", "V7b9"): the symbol goes above the treble
staff, the Roman numeral below the bass staff.

Off until asked for:
    p.sounds["vn"] = Synth("ribbon-strings")   a staff on a synth (analog.py)
    p.voices = True               two voices on a staff where a note is held over moving ones
    p.band = band.ORCHESTRA       a mix where the accompaniment sinks under p.tune
    p.tune = ("vn",)
    p.releases = True             piano: the sound of keys coming up
    p.resonance = 2.0             piano: open strings answering while keys or p.pedals hold

The Score window (`scoreview/app.py`) shows whatever was saved last.
"""
import json
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from fractions import Fraction as F
from functools import partial
from pathlib import Path

import numpy as np
import soundfile as sf

from . import SR
from .analyze import report
from .audio_io import write_wav
from .band import mix_band, solos
from .mix import pad_to, plate_shares
from .resonance import open_strings
from .sampler import STEEL, Timeline, fingerstyle, midi, nylon, piano, steel, vsco

ROOT = Path(__file__).resolve().parents[1]
RENDERS = ROOT / "renders"
SCORES = RENDERS / "scores"


@dataclass(frozen=True)
class Part:
    label: str       # name on the score
    clef: str        # treble, alto, bass, treble8vb and bass8vb (octave-down), perc
    arts: dict       # articulation -> VSCO patch, or a function that loads one
    gain: float = 1.0
    pan: float = 0.0  # -1 left .. 1 right, a concert seating
    group: str = ""  # staves bracketed together: wood, brass, perc, str
    extend: bool = True  # bowed or blown: hold long notes past the recording (sampler._stretch); struck or plucked: False
    even: bool = False   # level it from key to key (sampler.even)
    short: str = ""      # abbreviation, from the second system on; "": the first three letters


def _strings(prefix, sus):
    return {"sus": sus, "spic": f"{prefix}Spic", "pizz": f"{prefix}Pizz", "trem": f"{prefix}Trem"}


# staff -> Part, in score order: winds, brass, percussion, (piano), strings
INSTRUMENTS = {
    "fl": Part("Flute", "treble", {"sus": "FluteSusVib", "stac": "FluteStac"}, group="wood", pan=-0.1, short="Fl."),
    "ob": Part("Oboe", "treble", {"sus": "OboeSusVib", "stac": "OboeStac"}, group="wood", pan=0.1, short="Ob."),
    "cl": Part("Clarinet", "treble", {"sus": "ClarinetSus", "stac": "ClarinetStac"}, group="wood", pan=-0.15, short="Cl."),
    "hn": Part("Horns", "treble", {"sus": "FHornSus", "stac": "FHornStac"}, group="brass", pan=-0.35, short="Hn."),
    "tpt": Part("Trumpets", "treble", {"sus": "TrumpetSus", "stac": "TrumpetStac"}, group="brass", pan=0.25, short="Tpt."),
    "tbn": Part("Trombones", "bass", {"sus": "TromboneSus", "stac": "TromboneStac"}, group="brass", pan=0.4, short="Tbn."),
    "timp": Part("Timpani", "bass", {"sus": "Timpani", "roll": "TimpaniRolls"}, group="perc", pan=-0.2, extend=False, short="Timp."),
    "cym": Part("Cymbals", "perc", {"sus": "GM-StylePerc"}, group="perc", pan=0.15, extend=False, short="Cym."),
    "bells": Part("Tubular bells", "treble", {"sus": "TubularBells"}, group="perc", pan=0.3, extend=False, short="T. B."),
    "glock": Part("Glockenspiel", "treble", {"sus": "Glockenspiel"}, group="perc", pan=0.2, extend=False, short="Glock."),  # sounds an octave above its written keys
    "mar": Part("Marimba", "treble", {"sus": "Marimba"}, group="perc", pan=-0.25, extend=False, short="Mar."),
    "gtr": Part("Guitar", "treble8vb", {"sus": fingerstyle, "firm": nylon, **{name: partial(steel, name) for name in STEEL}}, pan=0.25, extend=False, even=True, short="Gtr."),
    "gtr2": Part("Guitar 2", "treble8vb", {"sus": fingerstyle, **{name: partial(steel, name) for name in STEEL}}, pan=-0.25, extend=False, even=True, short="Gtr. 2"),
    "harp": Part("Harp", "treble", {"sus": "Harp"}, pan=-0.3, extend=False, even=True, short="Hp."),
    "vn": Part("Violins", "treble", _strings("ViolinEns", "ViolinEnsSusVib"), group="str", pan=-0.45, short="Vln."),
    "va": Part("Violas", "alto", _strings("ViolaEns", "ViolaEnsSusVib"), group="str", pan=0.1, short="Vla."),
    "vc": Part("Cellos", "bass", _strings("CelloEns", "CelloEnsSusVib"), gain=2.0, group="str", pan=0.3, short="Vc."),
    "cb": Part("Basses", "bass8vb", {**_strings("Contrabass", "ContrabassSusVB")}, gain=2.0, group="str", pan=0.45, short="Cb."),
}
PIANO_AFTER = "harp"  # the solo piano sits between the percussion and the strings


@dataclass
class Note:
    onset: F
    name: str
    vel: int
    dur: F
    hold: F
    staff: str
    art: str = "sus"
    at: float | None = None    # when it sounds, in seconds; None: from onset and bpm
    secs: float | None = None  # how long it sounds, in seconds; None: from hold and bpm
    key: int | None = None     # the MIDI key it plays, when that isn't its written pitch


class Piece:
    def __init__(self, title, bpm, meter="4/4", key_sharps=4, seed=11):
        self.title, self.bpm, self.meter, self.key_sharps = title, bpm, meter, key_sharps
        self.notes: list[Note] = []
        self.labels: list[tuple[F, str, str]] = []
        self.tempos: list[tuple[F, float | None, str | None, str | None]] = []  # (onset, bpm, words, staff)
        self.keys: list[tuple[F, int]] = []  # key signature changes: (onset, sharps)
        self.gains: dict[str, float] = {}  # per staff ("piano" for both hands), over Part.gain
        self.sounds: dict = {}  # staff -> what plays it instead of its samples (analog.Synth)
        self.seating = False  # True: pan each part to its Part.pan; False: all centred
        self.voices = False  # two voices on a staff where a note is held over moving ones
        # The sound, beyond the plain sum. All off by default.
        self.band: dict | None = None  # seats (band.ORCHESTRA): mix with band.mix_band
        self.tune: tuple = ()          # the stems that carry the tune, for its ducking
        self.releases = False          # piano: play the strings and hammers of each key release
        self.resonance = 0.0           # piano: open strings answering (resonance.py), 0.7-2
        self.pedals: list[tuple[float, float]] = []  # sustain pedal, in seconds, for resonance
        self.piano = piano             # which piano plays: any function returning a sampler.Instrument
        self.played: dict = {}         # staff ("piano" for both hands) -> titles of what played it
        self.solos: dict = {}          # the same keys -> that part alone, as it sounds in the mix
        self.rng = random.Random(seed)

    def tempo(self, onset, bpm, text=None, staff=None):
        """At `onset`: with `bpm`, a tempo change the notation keeps unseen (it sets the
        Score window's timing); with `text` alone, words ('rit.'). Both go on the top
        staff unless `staff` says which: Verovio only places a mark mid-bar where a
        note starts on its staff at that beat, so a mark in a bar of rest lands wrong."""
        self.tempos.append((F(onset), bpm, text, staff))

    def key(self, onset, sharps):
        self.keys.append((F(onset), sharps))

    def chord(self, onset, symbol, roman=""):
        """Label the harmony from `onset`: a chord symbol above the treble staff
        ('G#7b9': b and # are drawn as flat and sharp signs) and a Roman numeral
        below the bass staff ('V7b9')."""
        self.labels.append((F(onset), symbol, roman))

    def add(self, onset, keys, vel, dur, hold=None, staff=None, art="sus", at=None, secs=None, key=None):
        onset, dur = F(onset), F(dur)
        hold = F(hold) if hold is not None else dur
        keys = [keys] if isinstance(keys, str) else list(keys)
        # one call, one staff: an octave or chord isn't split between the hands
        st = staff or ("rh" if np.mean([midi(k) for k in keys]) >= 60 else "lh")
        for k in keys:
            self.notes.append(Note(onset, k, vel, dur, hold, st, art, at, secs, key))
        return onset + dur

    # ------------------------------------------------------------ audio
    def stems(self):
        """Each instrument alone and dry, as {(staff, art) or "piano": audio}. Notes with
        `at`/`secs` play exactly when and as long as they say (a performance already in
        the score); the rest get a little humanising: a velocity and timing jitter, and
        the top of a piano chord brought out."""
        held = []
        beat = 60 / self.bpm
        tracks, players, self.played = {}, {}, {}
        by_onset = {}
        for n in self.notes:
            by_onset.setdefault((n.onset, n.staff in ("rh", "lh")), []).append(n)
        for (onset, is_piano), chord in by_onset.items():
            top = max(midi(n.name) for n in chord)
            for n in chord:
                if n.at is None:
                    v = n.vel + (6 if is_piano and midi(n.name) == top and len(chord) > 2 else 0)
                    v = int(np.clip(v + self.rng.randint(-4, 4), 1, 127))
                    t = max(float(onset) * beat + self.rng.uniform(-0.005, 0.005), 0)
                else:
                    v, t = n.vel, n.at
                secs = n.secs if n.secs is not None else float(n.hold) * beat
                if is_piano:
                    key, release = "piano", 0.6
                    if key not in players:
                        players[key] = self.piano()
                else:
                    part = INSTRUMENTS[n.staff]
                    key, release = (n.staff, n.art), None
                    if key not in players and n.staff in self.sounds:
                        players[key] = self.sounds[n.staff]
                    elif key not in players:
                        patch = part.arts[n.art]
                        load = patch if callable(patch) else partial(vsco, patch)
                        players[key] = load(extend=part.extend, tight=not part.extend)
                        if part.even:
                            players[key].even(slope=getattr(players[key], "slope", None))
                titles = self.played.setdefault("piano" if is_piano else n.staff, [])
                title = getattr(players[key], "title", None)
                if title and title not in titles:
                    titles.append(title)
                tl = tracks.setdefault(key, Timeline())
                pan = INSTRUMENTS[n.staff].pan if self.seating and not is_piano else 0.0
                tl.add(t, players[key].note(n.key if n.key is not None else midi(n.name), v, secs,
                                            release=release), pan=pan)
                if is_piano:
                    held.append((t, t + secs, midi(n.name)))
                    if self.releases:
                        ring = players[key].released(midi(n.name), v, secs)
                        if ring is not None:
                            tl.add(t + secs, ring)
        stems = {}
        for key, tl in tracks.items():
            gain = self.gains.get("piano", 1.0) if key == "piano" else self.gains.get(key[0], INSTRUMENTS[key[0]].gain)
            x = tl.render(tail=4)
            if key == "piano" and self.resonance:
                x = open_strings(x, held, self.pedals, self.resonance)
            stems[key] = x * gain
        return stems

    def audio(self, verb=0.22):
        """The mix: with `band` set, through mix_band; else the stems summed, with a
        plate reverb at `verb`. Leaves each part alone, reverb and all, in `solos`."""
        stems = by_staff(self.stems())
        if self.band:
            out, parts = mix_band(stems, self.band, self.tune, return_parts=True)
            self.solos = solos(parts, self.band)
            return trim_tail(out)

        n = max(len(x) for x in stems.values())
        dry = {k: pad_to(x, n) for k, x in stems.items()}
        wet = plate_shares(dry, decay_s=2.6, predelay_ms=30, hp_hz=200)
        self.solos = {k: pad_to(x, len(wet[k])) + verb * wet[k] for k, x in dry.items()}
        return trim_tail(sum(self.solos.values()))

    # ------------------------------------------------------------ notation
    def musicxml(self):
        """The score. Each part's <part-name> is the instrument as printed; its
        <instrument-name> is the sound that played it (once stems() has run), which the
        Score window writes underneath."""
        from music21 import (clef, expressions, instrument, key, layout, meter, metadata, stream,
                             tempo)
        from music21.stream import makeNotation

        CLEFS = {"treble": clef.TrebleClef, "alto": clef.AltoClef, "bass": clef.BassClef,
                 "treble8vb": clef.Treble8vbClef, "bass8vb": clef.Bass8vbClef, "perc": clef.PercussionClef}
        score = stream.Score()
        score.metadata = metadata.Metadata(title=self.title)
        used = {n.staff for n in self.notes}
        has_piano = bool(used & {"rh", "lh"})
        order = []
        for st in INSTRUMENTS:
            if st in used:
                order.append(st)
            if st == PIANO_AFTER and has_piano:
                order += ["rh", "lh"]
        parts = {}
        for st in order:
            if st in ("rh", "lh"):
                part = stream.PartStaff()
                if st == "rh":
                    inst = instrument.Piano()
                    inst.partName, inst.partAbbreviation = "Piano", "Pno."
                    inst.instrumentName = ", ".join(self.played.get("piano", ())) or "Piano"
                    part.insert(0, inst)
                part.insert(0, clef.TrebleClef() if st == "rh" else clef.BassClef())
            else:
                info = INSTRUMENTS[st]
                part = stream.Part()
                inst = instrument.Instrument()
                inst.partName, inst.partAbbreviation = info.label, info.short or info.label[:3] + "."
                inst.instrumentName = ", ".join(self.played.get(st, ())) or info.label
                part.insert(0, inst)
                part.insert(0, CLEFS[info.clef]())
            part.insert(0, key.KeySignature(self.key_sharps))
            part.insert(0, meter.TimeSignature(self.meter))
            parts[st] = part
        top = parts[order[0]]
        top.insert(0, tempo.MetronomeMark(number=self.bpm))
        end = max(n.onset + n.dur for n in self.notes)
        for st, part in parts.items():
            mine = sorted((n for n in self.notes if n.staff == st), key=lambda n: n.onset)
            upper, lower = split_voices(mine) if self.voices else (mine, [])
            if not lower:
                for el in written(mine, end):
                    part.append(el)
                continue
            # bar by bar, so a bar with one voice is written as one
            bar = part.getElementsByClass(meter.TimeSignature).first().barDuration.quarterLength
            both = [stream.Stream(), stream.Stream()]
            for flat, notes in zip(both, (upper, lower)):
                flat.insert(0, meter.TimeSignature(self.meter))
                for el in written(notes, end):
                    flat.append(el)
            bars = [f.makeMeasures().makeTies().getElementsByClass(stream.Measure) for f in both]
            for i, (m1, m2) in enumerate(zip(*bars)):
                m = stream.Measure(number=i + 1)
                sounding = [v for v in (m1, m2) if any(not e.isRest for e in v.notesAndRests)] or [m1]
                for j, v in enumerate(sounding):
                    home = stream.Voice(id=str(j + 1)) if len(sounding) > 1 else m
                    for e in list(v.notesAndRests):
                        if len(sounding) > 1 and not e.isRest:
                            e.stemDirection = "down" if j else "up"
                        home.insert(e.offset, e)
                    # Verovio reads a triplet without its bracket as plain notes
                    makeNotation.makeTupletBrackets(home, inPlace=True)
                    if home is not m:
                        m.insert(0, home)
                # music21 leaves bars built by hand alone: beam them, and print only the
                # accidentals the key signature doesn't already say
                sharps = [k for on, k in sorted([(F(0), self.key_sharps), *self.keys]) if on <= i * F(bar)][-1]
                time = meter.TimeSignature(self.meter)
                m.insert(0, time)
                makeNotation.makeBeams(m, inPlace=True)
                m.remove(time)
                m.makeAccidentals(inPlace=True, useKeySignature=key.KeySignature(sharps),
                                  overrideStatus=True)
                part.insert(F(i) * F(bar), m)
        # labels go in after the notes: append() places notes after the last element
        def mark_at(part, onset, el):
            bars = part.getElementsByClass(stream.Measure)  # a staff in two voices is made of bars, and prints only what's in them
            if bars:
                home = [m for m in bars if m.offset <= onset][-1]
                home.insert(onset - home.offset, el)
            else:
                part.insert(onset, el)

        for onset, sharps in self.keys:
            for part in parts.values():
                mark_at(part, onset, key.KeySignature(sharps))
        for onset, bpm, text, st in self.tempos:
            home = parts.get(st, top)
            if bpm is not None:
                mark = tempo.MetronomeMark(number=round(bpm, 2), referent=1.0)
                mark.style.hideObjectOnPrint = True
                mark_at(home, onset, mark)
            if text:
                words = expressions.TextExpression(text)
                words.placement = "above"
                words.style.fontStyle = "italic"
                words.style.fontWeight = "bold"
                mark_at(home, onset, words)
        for onset, symbol, roman in self.labels:
            for st, text, place in (("rh", symbol, "above"), ("lh", roman, "below")):
                if text:
                    te = expressions.TextExpression(pretty(text))
                    te.placement = place
                    te.style.fontWeight = "bold" if st == "rh" else "normal"
                    mark_at(parts.get(st, top), onset, te)
        for part in parts.values():
            score.insert(0, part)
        if has_piano:
            score.insert(0, layout.StaffGroup([parts["rh"], parts["lh"]], symbol="brace"))
        for g in ("wood", "brass", "perc", "str"):
            members = [parts[st] for st in INSTRUMENTS if st in parts and INSTRUMENTS[st].group == g]
            if members:
                score.insert(0, layout.StaffGroup(members, symbol="bracket"))
        score = score.makeNotation()
        return score

    def timing(self):
        """When each written onset sounds, as [[beat, seconds], ...], for a piece whose
        notes carry their own times (`at`): the earliest note at each onset, so a
        rolled chord starts with its first note. None when the bpm alone says it."""
        first = {}
        for n in self.notes:
            if n.at is not None:
                first[n.onset] = min(first.get(n.onset, n.at), n.at)
        return [[float(o), round(t, 4)] for o, t in sorted(first.items())] or None

    def save(self, name, analyze=True):
        """renders/<name>.wav, each part alone, and the score for the Score window."""
        wav = write_wav(RENDERS / f"{name}.wav", self.audio())
        save_solos(name, self.solos)
        xml = self.save_score(name)
        if analyze:
            report(wav)
        return wav, xml

    def save_score(self, name):
        """renders/scores/<name with / as __>.musicxml, plus <same>.timing.json when the
        notes carry their own times: the Score window follows the performance with it,
        rubato and all."""
        SCORES.mkdir(parents=True, exist_ok=True)
        xml = SCORES / f"{name.replace('/', '__')}.musicxml"
        sidecar = xml.with_suffix(".timing.json")
        times = self.timing()
        if times:
            sidecar.write_text(json.dumps(times), encoding="utf8")
        else:
            sidecar.unlink(missing_ok=True)
        self.musicxml().write("musicxml", fp=xml)
        return xml


def save_solos(name, parts):
    """Each part of renders/<name>.wav alone, for the Score window's solo:
    renders/<name>.parts/<printed name>.flac, as loud as it is in that mix."""
    folder = RENDERS / f"{name}.parts"
    folder.mkdir(exist_ok=True)
    mix, _ = sf.read(RENDERS / f"{name}.wav", always_2d=True)
    n = len(mix)
    parts = {k: pad_to(x, n)[:n] for k, x in parts.items()}
    whole = sum(parts.values())
    gain = np.sum(whole * mix) / np.sum(whole ** 2)  # what mixing and levelling did to them all
    kept = set()

    def write(k):
        out = folder / f"{'Piano' if k == 'piano' else INSTRUMENTS[k].label}.flac"
        sf.write(out, np.clip(parts[k] * gain, -1, 1), SR, subtype="PCM_16")
        kept.add(out)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(write, parts))
    for old in set(folder.glob("*.flac")) - kept:  # parts the piece no longer has
        old.unlink()


def split_voices(notes):
    """A staff's notes as (upper, lower): two voices where some notes are held while
    others move, one (all upper) where they all go together. At each onset, a note that
    lasts past the next onset on the staff, or past a shorter note of its chord, is held; the held notes and the moving ones
    part ways, and the higher of the two is the upper voice until both have ended."""
    upper, lower = [], []
    onsets = sorted({n.onset for n in notes})
    held_up, until = True, F(0)  # which voice holds, and for how long
    for on, nxt in zip(onsets, onsets[1:] + [None]):
        group = [n for n in notes if n.onset == on]
        over = min([on + n.dur for n in group] + ([nxt] if nxt is not None else []))
        held = [n for n in group if on + n.dur > over] if len({n.dur for n in group}) > 1 or nxt is not None else []
        moving = [n for n in group if n not in held]
        pitch = lambda ns: float(np.mean([midi(n.name) for n in ns]))
        if on >= until:
            if held:
                inside = moving or [n for n in notes if on < n.onset < on + max(h.dur for h in held)]
                held_up = pitch(held) >= pitch(inside)
                until = max(n.onset + n.dur for n in held)
                (upper if held_up else lower).extend(held)
                (lower if held_up else upper).extend(moving)
            else:
                upper.extend(group)
        else:  # something is still held: everything new moves against it
            (lower if held_up else upper).extend(group)
    return upper, lower


def written(notes, end):
    """One voice as music21 notes, chords and rests from 0 to `end`: one chord at a time,
    each cut where the next begins."""
    from music21 import chord, note, tie

    out, t = [], F(0)
    onsets = sorted({n.onset for n in notes}) + [None]
    for on, nxt in zip(onsets, onsets[1:]):
        group = [n for n in notes if n.onset == on]
        length = min(n.dur for n in group)
        if nxt is not None:
            length = min(length, nxt - on)
        out += [note.Rest(quarterLength=b - a) for a, b in pieces(t, on)]
        names = sorted({music21_name(n.name) for n in group}, key=lambda x: midi(x.replace("-", "b")))
        spans = pieces(on, on + length)
        for j, (a, b) in enumerate(spans):
            el = note.Note(names[0]) if len(names) == 1 else chord.Chord(names)
            el.quarterLength = b - a
            el.volume.velocity = max(n.vel for n in group)
            if len(spans) > 1:
                el.tie = tie.Tie("start" if j == 0 else "stop" if j == len(spans) - 1 else "continue")
            out.append(el)
        t = on + length
    return out + [note.Rest(quarterLength=b - a) for a, b in pieces(t, end)]


def by_staff(stems):
    """Piece.stems with an instrument's articulations summed: {"vc": ..., "piano": ...}."""
    out = {}
    for key, x in stems.items():
        name = key if isinstance(key, str) else key[0]
        if name in out:
            n = max(len(x), len(out[name]))
            x = pad_to(x, n) + pad_to(out[name], n)
        out[name] = x
    return out


def trim_tail(x):
    """End 0.3 s after the last sound within 60 dB of the peak."""
    loud = np.flatnonzero(np.abs(x).max(axis=1) > np.abs(x).max() * 10 ** (-60 / 20))
    return x[:loud[-1] + int(0.3 * SR)]


def pieces(a, b):
    """[a, b) as spans music21 can write. A span that starts or ends off the binary
    grid (a triplet, a sextuplet) is cut at each beat it crosses, so no tuplet spills
    over a beat, and then at the half beat if what's left isn't one triplet value (5/6 of
    a beat is an eighth tied to a triplet eighth). Written whole, music21 invents odd
    tuplets for those and overfills the bar."""
    if b <= a:
        return []
    if a.denominator & (a.denominator - 1) == 0 and b.denominator & (b.denominator - 1) == 0:
        return [(a, b)]
    cuts = [a] + [F(x) for x in range(int(a) + 1, -(-b.numerator // b.denominator))] + [b]
    out = []
    for x, y in zip(cuts, cuts[1:]):
        n, d = (y - x).numerator, (y - x).denominator
        half = F(int(x)) + F(1, 2)
        if x < half < y and not (n & (n - 1) == 0 and (d % 3 == 0 or y - x == 1)):
            out += [(x, half), (half, y)]
        elif y > x:
            out.append((x, y))
    return out


def pretty(text):
    """'G#7b9' -> 'G♯7♭9', 'bVII7' -> '♭VII7': flats and sharps as signs. A 'b'
    is a flat unless it's the note B (a capital, or the first letter)."""
    out = []
    for i, ch in enumerate(text):
        if ch == "#":
            out.append("♯")
        elif ch == "b" and i > 0 and text[i - 1] not in " /(":
            out.append("♭")
        elif ch == "b" and i + 1 < len(text) and (text[i + 1] in "VI" or text[i + 1].isdigit()):
            out.append("♭")
        else:
            out.append(ch)
    return "".join(out)


def music21_name(name):
    """Our names ('b#3', 'eb4') to music21's ('B#3', 'E-4'); the octave number is the
    written one in both, so B#3 sounds as middle C."""
    letter, rest = name[0].upper(), name[1:]
    acc = ""
    while rest and rest[0] in "#b":
        acc += "#" if rest[0] == "#" else "-"
        rest = rest[1:]
    return f"{letter}{acc}{rest}"
