"""Ten original riffs in the style of Muse, each built on one Muse habit (named in its
`idea`), never on a real Muse riff. Text format: continuo.muse_rig (one token per step).

Each riff is two bars, played twice, then an ending.
"""


def bars(*beats):
    return " ".join(beats)


RIFFS = [
    dict(
        name="01-gallop-turn", bpm=132, key="G# minor",
        idea="The gallop (8th + two 16ths) on power chords, i to bVI, then the harmonic "
             "minor's major V pulling back home.",
        riff=bars(*["G#1:5 - G#1:5 G#1:5"] * 4,
                  *["E2:5 - E2:5 E2:5"] * 2, *["D#2:5 - D#2:5 D#2:5"] * 2),
        end=">G#1:8 - - - - - - -",
    ),
    dict(
        name="02-pedal-point", bpm=112, key="G# harmonic minor",
        idea="Bach-style pedal point: a palm-muted open low G# alternating with a melody "
             "that climbs and falls on the higher strings, touching the raised 7th (F##).",
        riff=bars("mG#1 B2 mG#1 C#3", "mG#1 D#3 mG#1 E3", "mG#1 D#3 mG#1 C#3", "mG#1 B2 mG#1 A#2",
                  "mG#1 B2 mG#1 A#2", "mG#1 G2 mG#1 A#2", "mG#1 B2 mG#1 C#3", "mG#1 D#3 mG#1 G2"),
        end=">G#1+G#2 - - - - - - -",
    ),
    dict(
        name="03-octave-engine", bpm=140, key="C# minor",
        idea="A 16th-note octave ostinato (muted low note, ringing octave above) walking "
             "down C# B A G#, then A and the leading tone B# back up to C#.",
        riff=bars(*["mC#2 C#3 mC#2 C#3"] * 2, "mB1 B2 mB1 B2", "mA1 A2 mA1 A2",
                  *["mG#1 G#2 mG#1 G#2"] * 2, "mA1 A2 mA1 A2", "mC2 C3 mC2 C3"),
        end=">C#2:8 - - - - - - -",
    ),
    dict(
        name="04-phrygian-chug", bpm=120, key="E Phrygian dominant",
        idea="Palm-muted 16th chugs on the open low E, broken by accented stabs on F (the "
             "flat 2nd) and the Phrygian-dominant colours above it.",
        riff=bars("mE2 mE2 mE2 mE2", "mE2 mE2 >F2:5 -", "mE2 mE2 mE2 mE2", ">G#2+B2 - >F2:5 -",
                  "mE2 mE2 mE2 mE2", "mE2 mE2 >F2:5 -", "mE2 mE2 >C3:5 -", ">B2:5 - >F2:5 -"),
        end=">E2:8 - - - - - - -",
    ),
    dict(
        name="05-tremolo-swell", bpm=96, key="G# minor",
        idea="Tremolo-picked power chords (32nds) moving through a Romantic progression: "
             "i bVI bVII | iv bVI V. Momentum without a rhythm figure.",
        riff=bars("tG#1:8 - - -", "- - - -", "tE2:8 - - -", "tF#2:8 - - -",
                  "tC#2:8 - - -", "tE2:8 - - -", "tD#2:8 - - -", "- - - -"),
        end=">G#1:8 - - - - - - -",
    ),
    dict(
        name="06-legato-romance", bpm=104, key="G# harmonic minor",
        idea="A legato arpeggio run (pick the low octave, hammer and pull the rest): i, VI, "
             "iv, V, then the Neapolitan (A major) to V7 with its leading tone.",
        riff=bars("G#1+G#2 hB2 hD#3 hB2", "E2+G#2 hB2 hE3 hB2", "C#2+C#3 hE3 hG#3 hE3", "D#2+G2 hA#2 hD#3 hA#2",
                  "A1+A2 hC#3 hE3 hC#3", "A1+A2 hC#3 hE3 hC#3", "D#2+G2 hA#2 hD#3 hA#2", "D#2+G2 hA#2 hC#3 hA#2"),
        end=">G#1:8 - - - - - - -",
    ),
    dict(
        name="07-stop-start", bpm=126, key="B minor", room_db=-12.0,
        idea="Huge hits with silence between them, each pair of hits answered by a "
             "palm-muted pickup that leads into the next. (Room 12 dB down: at full level "
             "its 1.6 s tail filled the silences.)",
        riff=bars(">B1:8 - - -", ". . . .", ">B1:8 - . .", "mB1 mB1 mD2 mB1",
                  ">G1:8 - - -", ". . . .", ">F#1:8 - . .", "mF#1 mG1 mA#1 mB1"),
        end=">B1:8 - - - - - - -",
    ),
    dict(
        name="08-diminished-spiral", bpm=116, key="G# harmonic minor",
        idea="A diminished-7th arpeggio (F## A# C# E) spiralling over a muted low G#, "
             "resolving into the G# minor arpeggio in the second bar.",
        riff=bars("mG#1 hG2 hA#2 hC#3", "mG#1 hE3 hC#3 hA#2", "mG#1 hG2 hA#2 hC#3", "mG#1 hE3 hD#3 hC#3",
                  "mG#1 hD#3 hB2 hG#2", "mG#1 hB2 hD#3 hG#3", "mG#1 hD#3 hB2 hG#2", "mG#1 hG2 hA#2 hB2"),
        end=">G#1+G#2+D#3 - - - - - - -",
    ),
    dict(
        name="09-chromatic-lament", bpm=76, key="G# minor",
        idea="Half-time and heavy: a slide into the tonic, then a chromatic descent "
             "(G# G F#), bVI to V, and a slide-off. Grand rather than fast.",
        riff=bars("sG#1:8 - - -", "- - - -", "G1:8 - - -", "F#1:8 - - -",
                  "E2:8 - - -", "- - - -", "D#2:8 - - -", "mD#2 mD#2 oD#2:8 -"),
        end="sG#1:8 - - - - - - -",
    ),
    dict(
        name="10-triplet-stomp", bpm=100, key="C# minor", steps_per_beat=3,
        idea="A swung triplet stomp: a power chord on the beat, a muted ghost on the last "
             "triplet, and a falling turnaround (B A G#) at the end of the second bar.",
        riff=bars("C#2:5 - mC#2", "C#2:5 - mC#2", "E2:5 - mE2", "F#2:5 - mF#2",
                  "C#2:5 - mC#2", "C#2:5 - mC#2", "B1:5 - A1:5", "- G#1:5 -"),
        end=">C#2:8 - - - - -",
    ),
]
