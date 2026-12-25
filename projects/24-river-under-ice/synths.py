"""The river on Composer's two sets of synth instruments, with our piano; and that same
mix with Muse's recorded instruments (continuo/muse.py) in the strings' chairs, or in all
the chairs Muse has a sound for.

    .venv\\Scripts\\python projects\\24-river-under-ice\\synths.py [version ...]

Writes renders/24-river-under-ice/river-<version>.wav for each of VERSIONS (all of them,
if none is named) at the loudness of river.wav, and lists them in the Score window. Each part keeps the chair
Composer gave it: its sound, level, place left to right, slot in the spectrum and how
far it sinks under the tune. The piano stays Salamander, as loud against the rest as
Composer's own piano is (measured from its render). Every note is here as written: the
synths reach the violins' top octave, which VSCO's samples can't.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d

from mixed import OUT, TUNE
from render import build
from continuo import SR, muse
from continuo.analog import Synth
from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.band import ORCHESTRA, Seat, mix_band, solos
from continuo.mix import db_to_gain, gain_to_db, lufs, measure, mono_below, pad_to, width
from continuo.resonance import open_strings
from continuo.sampler import midi
from continuo.score import by_staff, save_solos, trim_tail

# staff: (sound, take, gain, pan, low cut, high cut, duck dB, chorus), as in Composer's
# pieces/rachmaninoff-river-under-ice.sketchbook.band.ts and .band.ts
SKETCHBOOK = {
    "vn": ("ribbon-strings", 0, 1.5, 0.3, 300, 5600, 0, 0),
    "vc": ("ribbon-strings", 1, 1.0, -0.36, 130, 4200, 0, 0),
    "va": ("ribbon-strings", 0, 0.42, -0.04, 200, 3400, -4, 0),
    "ob": ("apple-reed", 0, 0.95, 0.58, 380, 5000, 0, 0),
    "cl": ("apple-reed", 1, 0.9, -0.6, 240, 4600, 0, 0),
    "fl": ("meadow-flute", 0, 0.9, 0.72, 500, 5600, 0, 0),
    "hn": ("morning-brass", 0, 0.62, -0.5, 200, 4200, 0, 0),
    "tpt": ("morning-brass", 1, 1.05, 0.44, 400, 5600, 0, 0),
    "tbn": ("standing-bass", 0, 0.3, 0.2, 70, 1500, -3, 0),
    "bells": ("thumb-pluck", 0, 0.6, -0.14, 200, 2400, 0, 0),
    "cb": ("ground-drone", 0, 0.62, 0, None, 1500, 0, 0),
    "timp": ("hill-drum", 0, 0.6, -0.08, None, 1400, 0, 0),
    "cym": ("sketch-kit", 0, 0.5, 0.05, 500, 5600, 0, 0),
}
SYNTH = {
    "vn": ("cathedral-strings", 0, 2.1, 0.32, 320, 6000, 0, 0.2),
    "vc": ("dusk-lead", 0, 1.1, -0.36, 170, 1800, 0, 0),
    "va": ("juno-ensemble", 0, 0.4, -0.02, 260, 1500, -5, 0.3),
    "ob": ("hollow-reed", 0, 1.1, 0.6, 420, 4000, 0, 0),
    "cl": ("hollow-reed", 1, 1.1, -0.62, 280, 3000, 0, 0),
    "fl": ("air-voice", 0, 0.95, 0.72, 560, 5000, 0, 0),
    "hn": ("horn-section", 0, 1.0, -0.52, 220, 1800, 0, 0),
    "tpt": ("vangelis-brass", 0, 1.7, 0.46, 450, 5000, 0, 0),
    "tbn": ("low-brass", 0, 0.55, 0.2, 110, 1000, -4, 0),
    "bells": ("bloom-toll", 0, 0.5, -0.1, 150, 900, 0, 0),
    "cb": ("deep-sub", 0, 1.3, 0, None, 260, 0, 0),
    "timp": ("felt-drum", 0, 0.75, -0.08, None, 400, 0, 0),
    "cym": ("surf-wash", 0, 0.45, 0, 420, 2600, 0, 0),
}
# name: (chairs, orchestra over piano in LU as Composer has it, room seconds)
BANDS = {"sketchbook": (SKETCHBOOK, 2.9, 0.9), "synth": (SYNTH, 5.3, 1.8)}

# dB on top of the chairs. The violas (25 dB under the mix) and horns (15 under) were
# buried when the violins came in; the basses already stood out, so they stay.
FULLER = {"piano": -2, "vn": -2, "va": 7, "hn": 4, "tbn": 4, "tpt": 2, "vc": 2, "ob": 1, "cl": 1, "fl": 1}
FULLEST = {"piano": -4, "vn": -4, "va": 11, "hn": 7, "tbn": 7, "tpt": 4, "vc": 4, "ob": 2, "cl": 2, "fl": 2}
# version: (band, those dB, how much of the pads' duck under the tune is kept, and what goes
# to Muse instead: the string staves, in one of muse.BLENDS, or "all", or "all but piano")
VERSIONS = {"sketchbook": ("sketchbook", {}, 1, None), "synth": ("synth", {}, 1, None),
            "synth-fuller": ("synth", FULLER, 0.5, None), "synth-fullest": ("synth", FULLEST, 0, None),
            "muse": ("synth", FULLER, 0.5, "strings"), "muse-half": ("synth", FULLER, 0.5, "half"),
            "all-muse": ("synth", FULLER, 0.5, "all"),
            "all-muse-our-piano": ("synth", FULLER, 0.5, "all but piano")}

# Seconds each Muse section starts early. A bow or a breath swells in: measured on this
# piece, the notes arrive this much after the synths'.
LEAD_S = {"vn": 0.04, "va": 0.08, "vc": 0.11, "cb": 0.2, "hn": 0.13, "tbn": 0.03}

# Muse records each section in a wide hall, as much side as middle. A whole orchestra of
# that is hollow, so each is narrowed to about the width of the synth it replaces.
SIDE_DB = -7


def seat(gain, pan, low, high, duck, wide):
    # Composer's pan holds the power steady; Seat's only turns one side down. Make it up.
    makeup = np.sqrt(2 / (1 + (1 - abs(pan)) ** 2))
    return Seat(float(gain_to_db(gain * makeup)), pan, low, high, -4.0 if low else 0.0, duck,
                -14.0 if low else None, wide)


def perform(band):
    """The piece, the band's parts, dry, and its seats, with the piano set against the rest."""
    chairs, over, _ = BANDS[band]
    p, _ = build(sampled=False)
    p.gains = {st: 1.0 for st in chairs}
    p.sounds = {st: Synth(sound, take) for st, (sound, take, *_) in chairs.items()}
    p.releases, p.resonance = True, 2.0
    stems = by_staff(p.stems())
    seats = {"piano": ORCHESTRA["piano"], **{st: seat(*rest) for st, (_, _, *rest) in chairs.items()}}
    _, parts = mix_band(stems, seats, TUNE, master=False, return_parts=True)
    rest = lufs(sum(x for k, x in parts.items() if k != "piano"))
    stems["piano"] = stems["piano"] * db_to_gain(rest - over - lufs(parts["piano"]))
    return p, stems, seats


def ride(was, now, over_s=3.0, most_db=12.0):
    """A slow fader (gain per sample) that keeps `now` as loud as `was` from phrase to
    phrase; inside a phrase the playing keeps its own shape. Real players go further down
    than the synths, which buried the violas again. It holds still through rests."""
    step = SR // 20

    def level(x):
        power = (x ** 2).mean(axis=1)
        power = power[:len(power) // step * step].reshape(-1, step).mean(axis=1)
        return gain_to_db(np.sqrt(gaussian_filter1d(power, over_s * SR / step / 2)) + 1e-9)

    n = max(len(was), len(now))
    a, b = level(pad_to(was, n)), level(pad_to(now, n))
    plays = np.flatnonzero((a > a.max() - 45) & (b > b.max() - 45))
    db = np.interp(np.arange(len(a)), plays, (a - b)[plays])
    middle = np.median(db[plays])
    db = gaussian_filter1d(np.clip(db, middle - most_db, middle + most_db), over_s * SR / step / 4)
    return db_to_gain(np.interp(np.arange(n), (np.arange(len(a)) + 0.5) * step, db))


def section(job):
    notes, bpm, meter, st, blend, pedals = job
    if st == "piano":
        held = [(n.at, n.at + n.secs, midi(n.name)) for n in notes]
        return open_strings(muse.piano(notes, bpm), held, pedals, 2.0)
    x = muse.whole(notes, bpm, meter, st)[round(LEAD_S.get(st, 0) * SR):]
    x = mono_below(width(x, side_db=SIDE_DB))
    return muse.section(x, notes, bpm, st, blend) if blend in muse.BLENDS else x


def on_muse(p, stems, seats, room, blend):
    """The staves on Muse, each riding at the level of what it replaces. Their slots are the
    orchestra's: the synths' would cut the real instruments' own top."""
    chairs = muse.PARTS if blend in muse.BLENDS else muse.PARTS | muse.BAND
    staves = [st for st in chairs if st in stems and not (st == "piano" and blend == "all but piano")]
    lines = {st: [n for n in p.notes if n.staff in (("rh", "lh") if st == "piano" else (st,))] for st in staves}
    jobs = [(lines[st], p.bpm, p.meter, st, blend, p.pedals) for st in staves]
    with ProcessPoolExecutor(4) as pool:  # a blend takes a minute of one core per line of music
        new_stems = {**stems, **dict(zip(staves, pool.map(section, jobs)))}
    new = {**seats, **{st: replace(ORCHESTRA[st], pan=seats[st].pan, duck_db=seats[st].duck_db)
                       for st in staves}}

    def seated(stems, seats):
        return mix_band(stems, seats, TUNE, hall_s=room, master=False, return_parts=True)[1]

    was, now = seated(stems, seats), seated(new_stems, new)
    for st in staves:
        x = new_stems[st]
        new_stems[st] = x * ride(was[st], now[st])[:len(x), None]
    synth = ["synth"] if muse.BLENDS.get(blend) else []
    names = {st: ["Muse " + (muse.PARTS | muse.BAND)[st][2].split("/")[1]] + synth for st in staves}
    return new_stems, new, {**p.played, **names}


def main(names):
    old, sr = sf.read(OUT / "river.wav", always_2d=True)
    played = {band: perform(band) for band in dict.fromkeys(VERSIONS[n][0] for n in names)}
    for name in names:
        band, lift, kept, blend = VERSIONS[name]
        p, stems, seats = played[band]
        seats = {st: replace(s, gain_db=s.gain_db + lift.get(st, 0),
                             duck_db=s.duck_db * (1 if st == "piano" else kept)) for st, s in seats.items()}
        room, synths_played = BANDS[band][2], p.played
        if blend:
            stems, seats, p.played = on_muse(p, stems, seats, room, blend)
        mixed, parts = mix_band(stems, seats, TUNE, hall_s=room, return_parts=True)
        mixed = trim_tail(mixed)
        mixed = mixed * db_to_gain(lufs(old, sr) - lufs(mixed))
        wav = write_wav(OUT / f"river-{name}.wav", mixed, norm=False)
        save_solos(f"24-river-under-ice/river-{name}", solos(parts, seats, room))
        p.save_score(f"24-river-under-ice/river-{name}")
        p.played = synths_played
        print(name, " ".join(f"{k} {v:.1f}" for k, v in measure(mixed).items()))
        report(wav)


if __name__ == "__main__":
    main(sys.argv[1:] or list(VERSIONS))
