"""The five sketches reduced to their harmony: one bass note, one block chord, and the
chord's top note as the leading voice. Plain piano, strict time, one chord at a time.

The left hand has only the bass, the right hand only the chord, so each line can be
followed by eye. The notes are the ones the sketches play; a fifth may be left out.

    .venv\\Scripts\\python projects\\27-howto-music\\chords.py [number ...]
"""
import sys

import soundfile as sf
from continuo.audio_io import write_wav
from continuo.mix import match_lufs

import sketches

# sketch, title, bpm, sharps, then (beats, symbol, numeral, bass, chord from low to high)
PROGRESSIONS = {
    "1": ("1-handed-down", "Handed down: chords", 78, -3, [
        (4, "Ebadd9", "I", "eb2", "g3 bb3 f4"),
        (4, "Cm7", "vi7", "c2", "g3 bb3 eb4"),
        (4, "Abmaj7", "IVmaj7", "ab1", "g3 c4 eb4"),
        (4, "Ab6", "IVadd6", "ab1", "f3 c4 eb4"),
        (4, "Eb/G", "I6", "g1", "g3 bb3 eb4"),
        (4, "Abm6", "iv (borrowed)", "ab1", "f3 cb4 eb4"),
        (4, "Bb9sus", "V9sus", "bb1", "ab3 c4 eb4"),
        (4, "Bb9", "V9", "bb1", "ab3 c4 d4"),
        (4, "Ebadd9", "I", "eb2", "g3 bb3 f4")]),
    "2": ("2-parlour", "Parlour: chords", 68, -1, [
        (4, "F69", "I", "f2", "a3 d4 g4"),
        (4, "F#dim7", "#i°7", "f#2", "a3 c4 eb4 f#4"),
        (4, "Gm9", "ii9", "g2", "bb3 f4 a4"),
        (4, "C9", "V9", "c2", "bb3 d4 e4"),
        (4, "Am7", "iii7", "a2", "c4 e4 g4"),
        (4, "D7b9", "V7b9/ii", "d2", "c4 eb4 f#4"),
        (4, "Gm7", "ii7", "g2", "bb3 d4 f4"),
        (2, "C13", "V13", "c2", "bb3 e4 a4"),
        (2, "C7b9", "V7b9", "c2", "bb3 db4 g4"),
        (4, "F69", "I", "f2", "a3 d4 g4")]),
    "3": ("3-cradle", "Cradle: chords", 66, -5, [
        (4, "Db", "I", "db2", "ab3 db4 f4"),
        (4, "Db+", "I+", "db2", "a3 db4 f4"),
        (4, "Bbm/Db", "vi6", "db2", "bb3 db4 f4"),
        (4, "Gbm/Db", "iv64 (borrowed)", "db2", "a3 db4 gb4"),
        (4, "Bbm7", "vi7", "bb1", "ab3 db4 f4"),
        (4, "Ebm9", "ii9", "eb2", "gb3 db4 f4"),
        (4, "Ab9sus", "V9sus", "ab1", "gb3 bb3 db4 eb4"),
        (4, "Ab7b9", "V7b9", "ab1", "gb3 a3 c4 eb4"),
        (4, "Db", "I", "db2", "ab3 db4 f4")]),
    "4": ("4-orbit", "Orbit: chords", 72, 1, [
        (4, "Cmaj9", "IVmaj9", "c2", "e3 b3 d4"),
        (4, "D/C", "V42", "c2", "f#3 a3 d4"),
        (4, "Bm7", "iii7", "b1", "d3 a3 d4"),
        (4, "Em9", "vi9", "e2", "g3 d4 f#4"),
        (4, "Cmaj9", "IVmaj9", "c2", "e3 b3 d4"),
        (4, "A7/C#", "V65/V", "c#2", "g3 a3 e4"),
        (4, "Fmaj7#11", "bVIImaj7", "f2", "a3 b3 e4"),
        (3, "D9sus", "V9sus", "d2", "g3 c4 e4"),
        (1, "D9", "V9", "d2", "f#3 c4 e4"),
        (4, "Cmaj9", "IVmaj9", "c2", "e3 b3 d4")]),
    "5": ("5-horizon", "Horizon: chords", 63, 1, [
        (3, "G", "I", "g1", "d3 g3 b3"),
        (1, "Am/G", "ii", "g1", "e3 a3 c4"),
        (4, "Bm/G", "iii", "g1", "f#3 b3 d4"),
        (3, "D/G", "V", "g1", "a3 d4 f#4"),
        (1, "Em/G", "vi", "g1", "b3 e4 g4"),
        (4, "D/G", "V", "g1", "a3 d4 f#4"),
        (3, "Em/C", "vi", "c2", "b3 e4 g4"),
        (1, "D/C", "V", "c2", "a3 d4 f#4"),
        (4, "Bm/C", "iii", "c2", "f#3 b3 d4"),
        (4, "Eb", "bVI", "eb2", "g3 bb3 eb4"),
        (4, "F", "bVII", "f2", "a3 c4 f4"),
        (4, "G", "I", "g1", "d3 g3 b3")]),
}


def reduce(number):
    _, title, bpm, sharps, chords = PROGRESSIONS[number]
    p = sketches.Quiet(title, bpm=bpm, key_sharps=sharps)
    t = 0
    for beats, symbol, numeral, bass, chord in chords:
        *inner, lead = chord.split()
        p.chord(t, symbol, numeral)
        p.play(t, bass, 50, beats, staff="lh")
        p.play(t, inner, 38, beats, staff="rh")
        p.play(t, lead, 54, beats, staff="rh")
        t += beats
    return p


if __name__ == "__main__":
    for number in sys.argv[1:] or PROGRESSIONS:
        wav, _ = reduce(number).save(f"{sketches.OUT}/{PROGRESSIONS[number][0]}-chords", analyze=False)
        x, _ = sf.read(wav)
        write_wav(wav, match_lufs(x, -20), norm=False)
        print("wrote", wav.name)
