"""The sequencer section of draft 2 (bars 87 to 94) as a MuseScore file with an empty treble staff on top, for Kyle's melody.

    .venv\\Scripts\\python projects\\27-howto-music\\sequencer_sheet.py

Writes scores/sequencer-melody.mscz, and never over one that is already there: he writes in it.
"""
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

from music21 import clef, dynamics, expressions, instrument, key, metadata, meter, note, stream, tempo

import journey_2 as q
from continuo.muse import MUSESCORE
from continuo.score import music21_name

OUT = Path(__file__).parent / "scores" / "sequencer-melody.mscz"
START, BARS = (q.SEQ - 1) * 4, q.MEMORY - q.SEQ
WORDS = {0: "Gmaj9", 8: "Dmaj9/F#", 16: "Em9", 24: "Am11"}


def part(name, short, program, sign, notes, mark):
    p = stream.Part(id=name)
    ins = instrument.Instrument()
    ins.partName, ins.partAbbreviation, ins.instrumentName, ins.midiProgram = name, short, name, program
    kick = sign == "kick"
    if kick:
        ins = instrument.BassDrum()
        ins.partName, ins.partAbbreviation = name, short
    here = {}
    for at, k, length in notes:
        here.setdefault(at, []).append((k, length))
    for b in range(BARS):
        m = stream.Measure(number=b + 1)
        if b == 0:
            m.append([ins, clef.PercussionClef() if kick else sign(), key.KeySignature(1), meter.TimeSignature("4/4")])
            if mark:
                m.insert(0, dynamics.Dynamic(mark))
        ats = sorted(a for a in here if b * 4 <= a < b * 4 + 4)
        spot = F(b * 4)
        for a, nxt in zip(ats, [*ats[1:], F(b * 4 + 4)]):
            if a > spot:
                m.insert(spot - b * 4, note.Rest(quarterLength=a - spot))
            length = min(here[a][0][1], nxt - a)
            if kick:
                n = note.Unpitched(displayName="F4", quarterLength=length)
                n.storedInstrument = ins
            else:
                names = [music21_name(k) for k, _ in here[a]]
                n = note.Note(names[0], quarterLength=length) if len(names) == 1 else q_chord(names, length)
            m.insert(a - b * 4, n)
            spot = a + length
        if spot < b * 4 + 4:
            m.insert(spot - b * 4, note.Rest(quarterLength=b * 4 + 4 - spot))
        p.append(m)
    return p


def q_chord(names, length):
    from music21 import chord
    return chord.Chord(names, quarterLength=length)


def main():
    if OUT.exists():
        sys.exit(f"{OUT.name} is already there, and Kyle may have written in it")
    at = lambda ns: [(F(n.onset) - START, n.name, F(1, 4)) for n in ns if START <= n.onset < START + BARS * 4]
    low = [n for n in q.L["on the kick"] if n.onset >= START]
    low = [x for n in low for x in at([n]) + at(q.octave([n], 1))]
    s = stream.Score()
    s.metadata = metadata.Metadata(title="Sequencer section, for Kyle's melody", composer="")
    tune = part("Melody", "Mel.", 46, clef.TrebleClef, [], None)
    first = tune.getElementsByClass(stream.Measure).first()
    first.insert(0, tempo.MetronomeMark(number=64))
    for beat, word in WORDS.items():
        tune.getElementsByClass(stream.Measure)[beat // 4].insert(0, expressions.TextExpression(word))
    s.append([tune,
              part("Synth, high", "Syn. hi", 80, clef.TrebleClef, at(q.L["dry"]["sequencer3"]), "p"),
              part("Synth, low", "Syn. lo", 80, clef.BassClef, at(q.L["dry"]["sequencer5"]), "p"),
              part("Piano", "Pno.", 0, clef.BassClef, low, "mp"),
              part("Kick", "Kick", 0, "kick", [(F(h[0]).limit_denominator(16) - START, "kick", F(1, 4)) for h in q.HITS if START <= h[0] < START + BARS * 4], "mp")])
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "a.musicxml"
        s.write("musicxml", xml, makeNotation=True)
        subprocess.run([str(MUSESCORE), "-o", str(OUT), str(xml)], check=True, capture_output=True)
    print(OUT)


if __name__ == "__main__":
    main()
