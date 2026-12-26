"""Our go-to strings: Muse Strings, alone or with a synth voice inside them.

    muse.use(p)                      every string staff of a Piece, from here on
    muse.use(p, "half")              with the synth: "warmed", "half" or "mostly"
    muse.use(p, {"vn": "strings", "vc": "mostly"})    staff by staff; the rest keep theirs
    x = muse.play(notes, bpm=80, meter="4/4", staff="vc")    one staff alone, as audio

The blend is a style, chosen per piece: Kyle likes strings alone, mostly synth, and
anything between. The synth is hybrid.py.

MuseScore performs a notated part and writes a WAV, with no window and no sound. It
reads the notation like a player: dynamics and hairpins shape the line, and notes that
touch are connected. So this writes the staff out as a part, with velocities turned
back into markings. Slurs change nothing: the sections connect touching notes anyway.
Notes with their own times (`at`) are followed, rubato and all, by a tempo mark at every
onset. Articulations: sus, pizz, trem, spic.

The rest of the orchestra plays too, one staff at a time (BAND), and a piano:
    muse.play(notes, bpm, staff="hn")          six horns; also fl, ob, cl, tpt, tbn
    muse.piano(notes, bpm)                     both hands, every note with its own time and touch

Needs MuseScore Studio 4 and the sounds, installed from MuseHub. MuseScore plays its basic
SoundFont, saying nothing, when a sound is missing, when it doesn't know a name ("Horns" is
a piano), and once in a while for no reason. So play() checks the folder, asks for the BAND
by Muse's own number, and compares what it got with the SoundFont.
"""
import hashlib
import json
import re
import sqlite3
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import gaussian_filter1d, uniform_filter1d

from . import SR, hybrid
from .audio_io import save_whole
from .mix import db_to_gain, lufs, pad_to
from .score import INSTRUMENTS, RENDERS, by_staff, written
from .shorthand import DYNAMICS
from .strings import _lines, _N
from .sampler import midi

MUSESCORE = Path(r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe")
CACHE = RENDERS / ".muse"  # finished parts, so only what changed is played again
SOUNDS = Path.home() / "Muse Hub/Instruments"

# staff -> the part name MuseScore knows the section by, its clef, its folder of sounds
PARTS = {"vn": ("Violins", "treble", "Muse Strings/Violins 1"), "va": ("Violas", "alto", "Muse Strings/Violas"),
         "vc": ("Violoncellos", "bass", "Muse Strings/Cellos"),
         "cb": ("Contrabasses", "bass8vb", "Muse Strings/Contrabasses")}
# the same for the others, whose names only reach the solo players: _asked_for picks the folder's
BAND = {"fl": ("Flute", "treble", "Muse Woodwinds/Flute 1"), "ob": ("Oboe", "treble", "Muse Woodwinds/Oboe"),
        "cl": ("Bb Clarinet", "treble", "Muse Woodwinds/Clarinet in Bb"),
        "hn": ("Horn in F", "treble", "Muse Brass/French Horns a6"),
        "tpt": ("Trumpet", "treble", "Muse Brass/Trumpets a4"),
        "tbn": ("Trombone", "bass", "Muse Brass/Trombones a3"),
        # one player each, for the notes those two sections don't have
        "high trumpet": ("Trumpet", "treble", "Muse Brass/Trumpet"),
        "bass trombone": ("Bass Trombone", "bass", "Muse Brass/Bass Trombone"),
        "piano": ("Piano", "treble", "Muse Keys/Piano")}

BEYOND = {"tpt": (range(85, 128), "high trumpet"), "tbn": (range(0, 40), "bass trombone")}  # above C6, below E2

MARKS = DYNAMICS | {"ppp": 1}  # a velocity only `piano`'s touch asks for

# blend -> brightness of the synth, its level over the strings in dB, and where the
# strings roll off in Hz (the violins an octave higher), which is where the bow scrapes
BLENDS = {"strings": None, "warmed": (0.15, -3, None), "half": (0.45, 0, 2500), "mostly": (0.7, 8, 1800)}


def use(piece, blend="strings"):
    """Give the piece's string staves to Muse Strings: stems(), audio() and save() all play
    them. Over the whole piece each is as loud as what it replaces (VSCO, or a synth in
    `sounds`), whatever the blend, so `gains` and the mix carry over."""
    chosen = blend if isinstance(blend, dict) else {st: blend for st in PARTS}
    unknown = set(chosen) - set(PARTS) | set(chosen.values()) - set(BLENDS)
    if unknown:
        raise ValueError(f"unknown {unknown}: staves are {list(PARTS)}, blends are {list(BLENDS)}")
    before = piece.stems

    def stems():
        out = before()  # the staves as they were: how loud each should be
        mine = {st: [n for n in piece.notes if n.staff == st] for st in chosen}
        mine = {st: ns for st, ns in mine.items() if ns}

        def perform(st):
            x = play(mine[st], piece.bpm, piece.meter, st)
            return section(ride(x, mine[st], piece.bpm), mine[st], piece.bpm, st, chosen[st])

        with ThreadPoolExecutor(4) as pool:
            played = dict(zip(mine, pool.map(perform, mine)))
        for st, y in played.items():
            pan = INSTRUMENTS[st].pan if piece.seating else 0.0
            y = y * np.sqrt(2) * [np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]
            old = by_staff({k: out.pop(k) for k in list(out) if k[0] == st})[st]
            out[(st, "sus")] = y * db_to_gain(lufs(old) - lufs(y))
            piece.played[st] = ["Muse Strings"] + (["synth"] if BLENDS[chosen[st]] else [])
        return out

    piece.stems = stems
    return piece


def ride(x, notes, bpm):
    """The fader ridden note by note, so the loudness follows the velocities the way our
    other instruments do (40 log10: 20 dB from pp to fff). Left alone, Muse Strings
    covers twice that, and a plucked note plays at the mark before its own. The swell
    inside each note stays."""
    beat = 60 / bpm
    seconds = lambda n: n.at if n.at is not None else float(n.onset) * beat
    length = lambda n: n.secs if n.secs is not None else float(n.dur) * beat
    starts = sorted({seconds(n) for n in notes})
    power = uniform_filter1d((x.astype(float) ** 2).sum(axis=1), SR // 10, mode="constant")
    loud, want = [], []
    for t, after in zip(starts, starts[1:] + [np.inf]):
        now = [n for n in notes if seconds(n) == t]
        end = min(after, t + max(length(n) for n in now))
        part = power[int((t + 0.05) * SR):max(int((end - 0.05) * SR), int((t + 0.08) * SR))]
        loud.append(10 * np.log10(max(part.max(), 0) + 1e-12) if len(part) else -120)
        want.append(40 * np.log10(max(n.vel for n in now) / 127))
    gap = np.subtract(want, loud)
    gain = np.clip(gap - np.median(gap), -20, 26)
    times, values = [], []
    for t, after, g in zip(starts, starts[1:] + [len(x) / SR], gain):
        times += [t - 0.01, max(after - 0.05, t)]
        values += [g, g]
    slow = np.arange(0, len(x) + 48, 48)  # every ms
    curve = gaussian_filter1d(np.interp(slow / SR, times, values), 8)
    return x * db_to_gain(np.interp(np.arange(len(x)), slow, curve))[:, None]


def section(x, notes, bpm, staff, blend):
    """One staff's strings `x` with the synth voice inside them: darker and mono in the
    basses. Only sustained notes get it."""
    held = [n for n in notes if n.art == "sus"]
    if BLENDS[blend] is None or not held:
        return x
    bright, synth_db, top_hz = BLENDS[blend]
    low = staff == "cb"
    body = hybrid.voice(held, bpm, bright * (0.6 if low else 1), width=0 if low else 0.6)
    return hybrid.blend(x, body, synth_db, top_hz * 2 if top_hz and staff == "vn" else top_hz)


def play(notes, bpm, meter="4/4", staff="vc", keep=None, cache=True):
    """Stereo audio from time 0. `keep`: a path to leave the MusicXML at."""
    folder = (PARTS | BAND)[staff][2]
    if not (SOUNDS / folder).is_dir():
        raise RuntimeError(f"no {folder} in {SOUNDS}: install it from MuseHub")
    part = ["touching hairpins"] + [(n.onset, n.name, n.vel, n.dur, n.art, n.at, n.secs) for n in notes]
    done = CACHE / f"{hashlib.sha1(repr((part, bpm, meter, staff)).encode()).hexdigest()}.npy"
    if cache and done.exists() and not keep:
        return np.load(done)
    tempos, shift = _tempos(notes, bpm)
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "part.musicxml"
        notated(notes, bpm, meter, staff, tempos).write("musicxml", fp=xml)
        # music21 prints the words; MuseScore plucks only when told in the sound tag too
        text = re.sub(r'(<words[^>]*>(pizz\.|arco)</words>.*?)(</direction>)', lambda m: m[1]
                      + f'<sound pizzicato="{"yes" if m[2] == "pizz." else "no"}"/>' + m[3],
                      xml.read_text(encoding="utf8"), flags=re.S)
        xml.write_text(text, encoding="utf8")
        if keep:
            Path(keep).write_bytes(xml.read_bytes())
        x, sr = _performed(xml, folder if staff in BAND else None)
    x = signal.resample_poly(x, SR, sr, axis=0).astype(np.float32)
    k = round(abs(shift) * SR)
    x = np.pad(x, ((k, 0), (0, 0))) if shift > 0 else x[k:]
    if cache:
        CACHE.mkdir(parents=True, exist_ok=True)
        save_whole(done, x)
    return x


def whole(notes, bpm, meter, staff):
    """play(), with any notes the section doesn't have on the player that does, ridden to the
    same level."""
    keys, other = BEYOND.get(staff, ((), None))
    mine = [n for n in notes if midi(n.name) not in keys]
    rest = [n for n in notes if midi(n.name) in keys]
    x = ride(play(mine, bpm, meter, staff), mine, bpm)
    if not rest:
        return x
    y = ride(play(rest, bpm, meter, other), rest, bpm)

    def level(a, ns):  # against what the velocities ask for
        at = [(n.at if n.at is not None else float(n.onset) * 60 / bpm, n.vel) for n in ns]
        return np.median([10 * np.log10((a[int(t * SR):int((t + 0.5) * SR)] ** 2).sum(axis=1).mean() + 1e-12)
                          - 40 * np.log10(v / 127) for t, v in at])

    y = y * db_to_gain(level(x, mine) - level(y, rest))
    n = max(len(x), len(y))
    return pad_to(x, n) + pad_to(y, n)


def _performed(xml, folder=None):
    """MuseScore's performance of a file, made sure to be Muse's and not the SoundFont's.
    `folder`: the sound to ask for by number; None leaves it to the part's name."""
    def convert(source, name, *options):
        out = xml.with_name(name)
        subprocess.run([str(MUSESCORE), *options, "-o", str(out), str(source)],
                       check=True, capture_output=True, timeout=600)
        return out

    plain, sr = sf.read(convert(xml, "basic.wav", "--sound-profile", "MuseScore Basic"), always_2d=True)
    source, options = xml, ("--sound-profile", "MuseSounds")
    if folder:
        source, options = _asked_for(convert(xml, "named.mscz", *options), folder), ()
    for _ in range(3):
        x, sr = sf.read(convert(source, "part.wav", *options), always_2d=True)
        if x.any() and not _same(x, plain):
            return x, sr
    raise RuntimeError(f"MuseScore keeps playing its basic SoundFont instead of {folder or 'Muse Strings'}")


def _same(x, y):
    n = min(len(x), len(y))
    a, b = x[:n].sum(axis=1), y[:n].sum(axis=1)
    return abs(np.dot(a, b)) > 0.9 * np.linalg.norm(a) * np.linalg.norm(b)


def _asked_for(score, folder):
    """A copy of the .mscz whose every part plays the sound in `folder`."""
    with sqlite3.connect(f"file:{(SOUNDS / '.instruments').as_posix()}?mode=ro", uri=True) as db:
        number, name = db.execute("select id, name from instruments where path = ?", (folder,)).fetchone()
    pack = folder.split("/")[0]
    sound = {"resourceMeta": {"id": str(number), "type": "muse_sampler_sound_pack", "vendor": "MuseSounds",
                              "hasNativeEditorSupport": False,
                              "attributes": {"museCategory": pack, "musePack": pack, "museName": name.strip(),
                                             "museUID": str(number)}}, "unitConfiguration": {}}
    out = score.with_name("asked.mscz")
    with zipfile.ZipFile(score) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        music = old.read(f"{score.stem}.mscx").decode("utf8")
        parts = re.findall(r'<Part id="([^"]*)".*?<Instrument id="([^"]*)"', music, re.S)
        for item in old.namelist():
            data = old.read(item)
            if item == "audiosettings.json":
                mixer = json.loads(data)
                mixer["tracks"] = [{"partId": part, "instrumentId": inst, "in": sound,
                                    "out": {"auxSends": [], "balance": 0, "fxChain": {}, "volumeDb": 0},
                                    "soloMuteState": {"mute": False, "solo": False}} for part, inst in parts]
                data = json.dumps(mixer).encode()
            new.writestr(item, data)
    return out


def piano(notes, bpm, touch=None):
    """Both hands on Muse's piano, from time 0. MuseScore knows one tempo at a time and seven
    loudnesses, which would flatten rolled chords and the voicing inside a chord. So each
    voice, one note at a time, is performed by itself, held as long as the pedal holds it,
    and its notes are then set to their own velocities. The piano's own balance from low to
    high stays. `touch`: a marking ("ppp") every note is struck with, whatever its velocity, so
    the tone stays that of one recording and only the loudness follows the velocities. Muse's
    Soft Piano is far darker at pp than at p; ppp is a little darker still, but hisses."""
    beat, grid = 60 / bpm, 64  # steps a second
    seconds = lambda n: n.at if n.at is not None else float(n.onset) * beat
    twin, keyed = {}, []
    for n in notes:
        t0 = seconds(n)
        k = _N(midi(n.name), t0, t0 + (n.secs if n.secs is not None else float(n.hold) * beat), n.vel)
        twin[id(k)] = n
        keyed.append(k)
    lines = _lines(keyed, 0.0)

    def perform(line):
        steps = [round(k.t0 * grid) for k in line]
        for i in range(1, len(steps)):
            steps[i] = max(steps[i], steps[i - 1] + 1)
        out = []
        for k, a, b in zip(line, steps, steps[1:] + [10 ** 9]):
            length = max(1, min(round(k.t1 * grid) - a, b - a))
            out.append(replace(twin[id(k)], onset=F(a, 16), dur=F(length, 16), hold=F(length, 16), at=k.t0,
                               secs=None, staff="piano", art="sus", **({"vel": MARKS[touch]} if touch else {})))
        # half a minute at a time, each kept: a change is played again only where it is, and several stretches at once
        stretches = {}
        for n, a in zip(out, steps):
            stretches.setdefault(a // (30 * grid), []).append(n)
        bases = {i: 30 * grid * i for i in stretches}
        sounds = players.map(lambda i: play([replace(n, onset=n.onset - F(bases[i], 16), at=n.at - 30 * i) for n in stretches[i]], grid / 16 * 60, "4/4", "piano"), stretches)
        sounds = {bases[i] * SR // grid: y for i, y in zip(stretches, sounds)}
        x = np.zeros((max(a + len(y) for a, y in sounds.items()), 2), np.float32)
        for a, y in sounds.items():
            x[a:a + len(y)] += y
        power = uniform_filter1d((x.astype(float) ** 2).sum(axis=1), SR // 20, mode="constant")
        loud = [10 * np.log10(power[int(k.t0 * SR):int((k.t0 + 0.35) * SR)].max() + 1e-12) for k in line]
        return x, loud

    done = CACHE / f"{hashlib.sha1(repr(('piano', *([touch] if touch else []), [(k.key, k.t0, k.t1, k.vel) for k in keyed])).encode()).hexdigest()}.npy"
    if done.exists():
        return np.load(done)
    with ThreadPoolExecutor(len(lines)) as pool, ThreadPoolExecutor(8) as players:
        takes = list(pool.map(perform, lines))
    every = [k for line in lines for k in line]
    off = np.concatenate([loud for _, loud in takes]) - 40 * np.log10(np.array([k.vel for k in every]) / 127)
    keys = np.array([k.key for k in every])
    own = np.polyval(np.polyfit(keys, off, 2), keys)
    gain = iter(np.clip(own - off, -15, 15))
    out = np.zeros((max(len(x) for x, _ in takes), 2))
    for line, (x, _) in zip(lines, takes):
        times, values = [], []
        for k, after in zip(line, [k.t0 for k in line[1:]] + [len(x) / SR]):
            g = next(gain)
            times += [k.t0 - 0.01, max(after - 0.03, k.t0)]
            values += [g, g]
        slow = np.arange(0, len(x) + 48, 48)
        curve = np.interp(np.arange(len(x)), slow, np.interp(slow / SR, times, values))
        out[:len(x)] += x * db_to_gain(curve)[:, None]
    CACHE.mkdir(parents=True, exist_ok=True)
    save_whole(done, out.astype(np.float32))
    return out


def notated(notes, bpm, meter, staff, tempos=()):
    from music21 import clef, instrument, metadata, stream, tempo
    from music21 import meter as m21meter

    clefs = {"treble": clef.TrebleClef, "alto": clef.AltoClef, "bass": clef.BassClef,
             "bass8vb": clef.Bass8vbClef}
    name, sign, _ = (PARTS | BAND)[staff]
    end = max(n.onset + n.dur for n in notes)
    score = stream.Score()
    score.metadata = metadata.Metadata(title=staff)
    marked = set()
    for line in _voices(notes):
        part = stream.Part()
        inst = instrument.Instrument()
        inst.partName = inst.instrumentName = name
        part.insert(0, inst)
        part.insert(0, clefs[sign]())
        part.insert(0, m21meter.TimeSignature(meter))
        part.insert(0, tempo.MetronomeMark(number=bpm))
        for el in written(line, end):
            part.append(el)
        for onset, q in tempos:
            if onset in {n.onset for n in line} and onset not in marked:
                marked.add(onset)
                part.insert(onset, tempo.MetronomeMark(number=q))
        sounding = {F(el.offset).limit_denominator(960): el for el in part.notes}
        _markings(part, line, sounding)
        _articulations(part, line)
        score.insert(0, part)
    return score


def _voices(notes):
    """The staff's notes as single lines, each its own part."""
    twin = {}
    keyed = []
    for n in notes:
        k = _N(midi(n.name), float(n.onset), float(n.onset + n.dur), n.vel)
        twin[id(k)] = n
        keyed.append(k)
    return [[twin[id(k)] for k in line] for line in _lines(keyed, 0.001)]


def _tempos(notes, bpm):
    """(tempo marks as (onset, bpm), seconds to move the audio by) that put every onset at
    its `at`. Nothing to do for notes played from the bpm."""
    first = {}
    for n in notes:
        if n.at is not None:
            first[n.onset] = min(first.get(n.onset, n.at), n.at)
    if not first:
        return (), 0.0
    on = sorted(first)
    marks = [(a, float(b - a) * 60 / max(first[b] - first[a], 0.02)) for a, b in zip(on, on[1:])]
    marks.append((on[-1], bpm))
    return [(a, float(np.clip(q, 5, 900))) for a, q in marks], first[on[0]] - float(on[0]) * 60 / bpm


def _articulations(part, line):
    from music21 import articulations, expressions

    art = {n.onset: n.art for n in line}
    now, playing = None, "sus"
    for el in list(part.notes):
        begins = F(el.offset).limit_denominator(960)
        if begins in art:
            now = art[begins]
            if (now == "pizz") != (playing == "pizz"):
                part.insert(begins, expressions.TextExpression("pizz." if now == "pizz" else "arco"))
            playing = now
            if now == "spic":
                el.articulations.append(articulations.Staccato())
        if now == "trem":
            mark = expressions.Tremolo()
            mark.numberOfMarks = 3
            el.expressions.append(mark)


def _markings(part, line, sounding):
    """Dynamics where the level changes, and hairpins where three or more touching notes
    keep getting louder or softer. MuseScore ignores a hairpin that crosses a rest."""
    from music21 import dynamics

    level = lambda v: min(MARKS, key=lambda d: abs(MARKS[d] - v))
    ramps, i = [], 0
    while i < len(line) - 1:
        touch = lambda k: line[k].onset + line[k].dur >= line[k + 1].onset
        up = np.sign(line[i + 1].vel - line[i].vel) * touch(i)
        j = i + 1
        while up and j + 1 < len(line) and touch(j) and np.sign(line[j + 1].vel - line[j].vel) == up:
            j += 1
        if up and j - i >= 2 and level(line[i].vel) != level(line[j].vel):
            ramps.append((i, j, up))
        i = j
    inside = {k for i, j, _ in ramps for k in range(i + 1, j)}
    now = None
    for k, n in enumerate(line):
        if k not in inside and level(n.vel) != now:
            now = level(n.vel)
            part.insert(n.onset, dynamics.Dynamic(now))
    for i, j, up in ramps:
        pin = dynamics.Crescendo if up > 0 else dynamics.Diminuendo
        part.insert(0, pin(sounding[line[i].onset], sounding[line[j - 1].onset]))
