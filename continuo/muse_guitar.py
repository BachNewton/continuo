"""The guitars from MuseHub (Muse Guitars Vol. 1): steel, nylon and clean electric.

    x = muse_guitar.play(notes, bpm=66)          a Piece's guitar notes, as audio from beat 0
    x = muse_guitar.play(notes, 66, sound="Electric SC - Clean")      any of IDS

MuseScore performs the notes, as in muse.py. Left alone it would choose the guitar played with
a pick, so the score it gets names the sound. Every note is on the beat and rings for as long
as its `secs`: each ringing line is its own part, all on the same guitar. The high strings of
the steel guitar and the LP were recorded about 12 dB quieter than the low ones, so they are
marked louder; on the steel guitar and the nylon a marking changes the level, not the tone: ppp
to fff is one recording turned up by 23 dB, so its pluck can't be softened by playing gently.
"""
import hashlib
import json
import subprocess
import tempfile
import zipfile
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from . import SR, muse
from .audio_io import save_whole
from .sampler import midi

SOUNDS = Path.home() / "Muse Hub/Instruments/Muse Guitars Vol 1"
IDS = {"Acoustic Nylon": "13010", "Acoustic Steel Picked": "13011", "Acoustic Steel Plucked": "13012",
       "Electric LP - Clean": "13014", "Electric SC - Clean": "13017",
       "Electric LP - Lead": "13016", "Electric SC - Lead": "13019"}
PLUCKED = "Acoustic Steel Plucked"
FADES = ((60, "f"), (50, "mf"), (0, "mp"))  # from this key up
MARKS = {"Acoustic Steel Picked": FADES, PLUCKED: FADES, "Electric LP - Clean": FADES}
LATE = {PLUCKED: 0.022, "Acoustic Nylon": 0.018}  # seconds before it speaks, taken off


def play(notes, bpm, meter="4/4", sound=PLUCKED):
    """Stereo audio from beat 0."""
    if not (SOUNDS / sound).is_dir():
        raise RuntimeError(f"no {sound} in {SOUNDS}: install Muse Guitars Vol. 1 from MuseHub")
    # a ringing note stops on the nearest half beat: MuseScore refuses odd fractions
    marks, late = MARKS.get(sound, ((0, "mf"),)), int(LATE.get(sound, 0) * SR)
    beats = lambda n: max(F(round((n.onset + n.secs * bpm / 60) * 2), 2) - n.onset, F(n.dur)) if n.secs else F(n.dur)
    heard = [(F(n.onset), n.name, beats(n)) for n in notes]
    done = muse.CACHE / f"{hashlib.sha1(repr((heard, bpm, meter, sound, marks)).encode()).hexdigest()}.npy"
    if done.exists():
        return np.load(done)[late:]
    with tempfile.TemporaryDirectory() as tmp:
        xml, plain, named, wav = (Path(tmp) / f for f in ("a.musicxml", "a.mscz", "b.mscz", "b.wav"))
        parts = _written(heard, bpm, meter, marks)
        parts.write("musicxml", fp=xml)
        _musescore("--sound-profile", "MuseSounds", "-o", plain, xml)
        _name_sound(plain, named, len(parts.parts), sound)
        _musescore("-o", wav, named)
        x, sr = sf.read(wav, always_2d=True)
    x = signal.resample_poly(x, SR, sr, axis=0).astype(np.float32)
    muse.CACHE.mkdir(parents=True, exist_ok=True)
    save_whole(done, x)
    return x[late:]


def _musescore(*args):
    subprocess.run([str(muse.MUSESCORE), *map(str, args)], check=True, capture_output=True, timeout=300)


def _written(heard, bpm, meter, marks):
    """One part for each line of notes that ring over each other."""
    from music21 import clef, dynamics, instrument, note, stream, tempo
    from music21 import meter as m21meter

    lines = []
    for onset, name, dur in sorted(heard):
        line = next((v for v in lines if v[-1][0] + v[-1][2] <= onset), None)
        if line is None:
            lines.append(line := [])
        line.append((onset, name, dur))
    bar = m21meter.TimeSignature(meter).barDuration.quarterLength
    end = -(-max(onset + dur for onset, _, dur in heard) // F(bar)) * F(bar)  # MuseScore refuses short bars
    score = stream.Score()
    for line in lines:
        part = stream.Part()
        inst = instrument.AcousticGuitar()
        inst.partName = inst.instrumentName = "Acoustic Guitar"
        for el in (inst, clef.Treble8vbClef(), m21meter.TimeSignature(meter),
                   tempo.MetronomeMark(number=bpm)):
            part.insert(0, el)
        now, at = None, F(0)
        for onset, name, dur in line:
            mark = next(m for key, m in marks if midi(name) >= key)
            if mark != now:
                part.insert(onset, dynamics.Dynamic(now := mark))
            if onset > at:
                part.insert(at, note.Rest(quarterLength=onset - at))
            part.insert(onset, note.Note(name[0] + name[1:].replace("b", "-"), quarterLength=dur))
            at = onset + dur
        if end > at:
            part.insert(at, note.Rest(quarterLength=end - at))
        score.insert(0, part)
    return score


def _name_sound(plain, named, parts, sound):
    meta = {"attributes": {"museCategory": "Muse Guitars Vol. 1", "museName": sound, "museUID": IDS[sound],
                           "playbackSetupData": "plucked_strings.guitar.acoustic"},
            "hasNativeEditorSupport": False, "id": IDS[sound], "type": "muse_sampler_sound_pack",
            "vendor": "MuseSounds"}
    out = {"auxSends": [], "balance": 0, "fxChain": {}, "volumeDb": 0}
    tracks = [{"instrumentId": "guitar-steel", "partId": str(i + 1), "out": out,
               "in": {"resourceMeta": meta, "unitConfiguration": {}}} for i in range(parts)]
    with zipfile.ZipFile(plain) as a, zipfile.ZipFile(named, "w", zipfile.ZIP_DEFLATED) as b:
        for f in a.namelist():
            data = a.read(f)
            if f == "audiosettings.json":
                data = json.dumps(json.loads(data) | {"tracks": tracks}).encode()
            b.writestr(f, data)
