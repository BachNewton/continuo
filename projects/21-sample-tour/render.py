"""A listening tour of the two sample libraries we downloaded: what each instrument's
range is, what articulations and dynamics exist, how they sound together.

    .venv\\Scripts\\python projects\\21-sample-tour\\render.py

Writes WAVs to renders/21-sample-tour/, each with a spectrogram PNG and a .cues.txt
listing what plays when.
"""
from pathlib import Path

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.sampler import Timeline, midi, piano, vsco

OUT = Path(__file__).resolve().parents[2] / "renders" / "21-sample-tour"
NAMES = "C C# D Eb E F F# G Ab A Bb B".split()


def name(k):
    return f"{NAMES[k % 12]}{k // 12 - 1}"


class Tour:
    """A timeline that also writes down what plays when."""

    def __init__(self):
        self.tl = Timeline()
        self.t = 0.0
        self.cues = []

    def cue(self, text):
        self.cues.append(f"{int(self.t // 60)}:{self.t % 60:04.1f}  {text}")

    def save(self, fname):
        path = write_wav(OUT / fname, self.tl.render(tail=1.5))
        Path(str(path).replace(".wav", ".cues.txt")).write_text("\n".join(self.cues) + "\n")
        report(path)


def sweep(tour, inst, step=5, dur=0.7, vel=90, label=None):
    """Walk an instrument up its whole range: lowest note, then every `step` semitones,
    always ending on its top note."""
    lo, hi = inst.range
    keys = list(range(lo, hi, step)) + [hi]
    tour.cue(f"{label or inst.name}: {name(lo)} to {name(hi)}, every {step} semitones")
    for k in keys:
        tour.tl.add(tour.t, inst.note(k, vel, dur))
        tour.t += dur
    tour.t += 1.2


# ---------------------------------------------------------------- piano

def piano_range():
    tour, p = Tour(), piano()
    tour.cue("Salamander grand: every C from C1 to C8, plus the bottom A0, mezzo-forte")
    for k in [21] + list(range(24, 109, 12)):
        tour.tl.add(tour.t, p.note(k, 80, 1.3))
        tour.t += 1.5
    tour.save("p1-piano-range.wav")


def piano_dynamics():
    tour, p = Tour(), piano()
    tour.cue("the same C major chord at 7 velocities, ppp to fff (16 recorded layers)")
    for vel in (12, 30, 50, 70, 90, 110, 127):
        for k in ("c3", "g3", "e4", "c5"):
            tour.tl.add(tour.t, p.note(k, vel, 1.6))
        tour.t += 2.0
    tour.save("p2-piano-dynamics.wav")


def piano_phrase():
    """Rolling arpeggios over four octaves, i - VI - iv - V in C minor, swelling."""
    tour, p = Tour(), piano()
    tour.cue("a short rolling passage, i - VI - iv - V in C minor, crescendo")
    chords = [("c2", "c3", "g3", "c4", "eb4", "g4", "c5", "eb5"),
              ("ab1", "ab2", "eb3", "c4", "eb4", "ab4", "c5", "eb5"),
              ("f1", "f2", "c3", "f3", "ab3", "c4", "f4", "ab4"),
              ("g1", "g2", "d3", "g3", "b3", "d4", "g4", "b4")]
    eighth = 0.16
    for ci, chord in enumerate(chords):
        bar = list(chord) + list(chord[-2:0:-1])  # up, then back down
        for i, k in enumerate(bar[:14]):
            vel = 45 + ci * 18 + (10 if i in (0, 7) else 0)
            tour.tl.add(tour.t + i * eighth, p.note(k, vel, 2.2 if i == 0 else 0.6))
        tour.t += 14 * eighth
    for k in ("c1", "c2", "g3", "c4", "eb4", "g4", "c5"):
        tour.tl.add(tour.t, p.note(k, 115, 3.0))
    tour.t += 3
    tour.save("p3-piano-phrase.wav")


# ---------------------------------------------------------------- orchestra

def section(fname, title, names, **kw):
    tour = Tour()
    tour.cue(title)
    for n in names:
        sweep(tour, vsco(n), **kw)
    tour.save(fname)


def articulations():
    tour = Tour()
    phrase = ["c3", "eb3", "g3", "f3"]

    def play(inst_name, label, keys, dur, gap):
        inst = vsco(inst_name)
        tour.cue(f"{label} ({inst_name})")
        for k in keys:
            tour.tl.add(tour.t, inst.note(k, 95, dur))
            tour.t += gap
        tour.t += 0.8

    for sec, octv in (("CelloEns", 0), ("ViolinEns", 2)):
        keys = [midi(k) + 12 * octv for k in phrase]
        play(f"{sec}SusVib", f"{sec} sustain, vibrato", keys, 0.9, 0.9)
        play(f"{sec}SusVib-Quiet", f"{sec} sustain, played quietly", keys, 0.9, 0.9)
        play(f"{sec}Trem", f"{sec} tremolo", keys, 0.9, 0.9)
        play(f"{sec}Spic", f"{sec} spiccato (short, bounced)", keys * 2, 0.2, 0.22)
        play(f"{sec}Pizz", f"{sec} pizzicato (plucked)", keys * 2, 0.4, 0.3)
    keys = [midi(k) + 12 for k in phrase]
    play("TrumpetSus", "trumpet sustain", keys, 0.9, 0.9)
    play("TrumpetStac", "trumpet staccato", keys * 2, 0.2, 0.22)
    play("TrumpetStraightMuteSus", "trumpet, straight mute", keys, 0.9, 0.9)
    play("TrumpetHarmonMuteSus", "trumpet, harmon mute", keys, 0.9, 0.9)
    play("FHornSus", "French horn sustain", [k - 12 for k in keys], 0.9, 0.9)
    play("FHornMute", "French horn, muted", [k - 12 for k in keys], 0.9, 0.9)
    play("FluteSusNV", "flute, no vibrato", [k + 12 for k in keys], 0.9, 0.9)
    play("FluteSusVib", "flute, vibrato", [k + 12 for k in keys], 0.9, 0.9)
    play("FluteStac", "flute staccato", [k + 12 for k in keys] * 2, 0.2, 0.22)
    tour.save("o5-articulations.wav")


def dynamics():
    tour = Tour()
    for inst_name, key in (("CelloEnsSusVib", "c3"), ("FHornSus", "f3"),
                           ("TromboneSus", "bb2"), ("ClarinetSus", "g4")):
        inst = vsco(inst_name)
        tour.cue(f"{inst_name} {key}: velocity 20, 50, 80, 110, 127 "
                 f"({inst.velocity_layers} recorded layers)")
        for vel in (20, 50, 80, 110, 127):
            tour.tl.add(tour.t, inst.note(key, vel, 1.8))
            tour.t += 2.1
        tour.t += 0.8
    tour.save("o6-dynamics.wav")


def tutti():
    """One C minor chord voiced across the orchestra, then a timpani roll under it."""
    tour = Tour()
    tour.cue("tutti C minor chord, everything at once, 5 s")
    parts = {
        "ContrabassSusVB": ["c2"], "CelloEnsSusVib": ["c3", "g3"],
        "ViolaEnsSusVib": ["eb4"], "ViolinEnsSusVib": ["g4", "c5"],
        "TubaSus": ["c2"], "TromboneSus": ["g2", "eb3"], "FHornSus": ["c4"],
        "TrumpetSus": ["g4"], "BassoonSus": ["c3"], "ClarinetSus": ["eb4"],
        "OboeSusNV": ["g5"], "FluteSusNV": ["c6"],
    }
    for n, keys in parts.items():
        inst = vsco(n)
        for k in keys:
            tour.tl.add(tour.t, inst.note(k, 100, 5.0), gain=0.6)
    tour.tl.add(tour.t, vsco("Timpani").note("c2", 120, 3.0))
    tour.t += 6.5
    tour.cue("strings alone, same chord, quietly")
    for n in ("ContrabassSusVB", "CelloEnsSusVib", "ViolaEnsSusVib", "ViolinEnsSusVib"):
        inst = vsco(n)
        for k in parts[n]:
            tour.tl.add(tour.t, inst.note(k, 45, 5.0))
    tour.save("o7-tutti.wav")


if __name__ == "__main__":
    piano_range()
    piano_dynamics()
    piano_phrase()
    section("o1-strings.wav", "strings, low to high, sustain with vibrato",
            ["ContrabassSusVB", "CelloEnsSusVib", "ViolaEnsSusVib", "ViolinEnsSusVib", "SViolinVib"])
    section("o2-woodwinds.wav", "woodwinds, low to high, sustain",
            ["BassoonSus", "ClarinetSus", "OboeSusNV", "FluteSusNV", "PiccoloSus"])
    section("o3-brass.wav", "brass, low to high, sustain",
            ["TubaSus", "TromboneSus", "FHornSus", "TrumpetSus"])
    section("o4-percussion-keys.wav", "tuned percussion and keys",
            ["Timpani", "Harp", "Marimba", "Xylophone", "Glockenspiel", "TubularBells",
             "OrganQuiet", "UprightPiano"], dur=0.6)
    articulations()
    dynamics()
    tutti()
