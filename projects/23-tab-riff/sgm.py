"""The riff as MIDI through FluidSynth with the SGM v2.01 SoundFont: the same kind of
engine Songsterr's in-browser "Synth" playback uses (FluidSynth + an SGM-based General
MIDI SoundFont). A baseline, not our sound.

    .venv\\Scripts\\python projects\\23-tab-riff\\sgm.py [tab1|tab2]

Songsterr's tab (tab1: 7-string, open G#1 root, single notes, climb F2 F#2 G2) on three
of SGM's distortion patches; tab2 is the other tab (standard 6-string, G#5 power chords).

  sgm-tab1-dist      bank 0  prog 30  Distortion Guitar (the GM default)
  sgm-tab1-fast      bank 4  prog 30  Dist.Fast (in Songsterr's SoundFont list too)
  sgm-tab1-rhythm    bank 24 prog 30  Rock Rhythm

Channel 0 plays the hits, channel 1 the slides, channel 2 the palm-muted tremolo on SGM's
"Muted Dis.Gt" (bank 1, prog 28). A slide is a pitch-bend ramp with the bend range set to
12 semitones (RPN 0), on its own channel so its bend never touches the next note.
Reverb and chorus are off.
"""
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from render import BPM, SEVEN_AB, bars  # noqa: E402

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import read_wav, write_wav  # noqa: E402
from continuo.mix import match_lufs  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "23-tab-riff"
SF2 = ROOT / "references" / "samples" / "sgm" / "SGM-V2.01.sf2"
FLUIDSYNTH = Path.home() / "scoop" / "apps" / "fluidsynth" / "current" / "bin" / "fluidsynth.exe"
E_STD = (40, 45, 50, 55, 59, 64)
TPB = 480                      # ticks per beat
STEP = TPB // 4                # one 16th


def to_midi(version, patch=(0, 30), mute=(1, 28)):
    tuning = SEVEN_AB if version == "tab1" else E_STD
    events = []                # (tick, order, message): order puts offs before ons

    def at(tick, msg, order=1):
        events.append((int(tick), order, msg))

    for ch, (bank, prog) in ((0, patch), (1, patch), (2, mute)):
        at(0, mido.Message("control_change", channel=ch, control=0, value=bank), 0)
        at(0, mido.Message("program_change", channel=ch, program=prog), 0)
        for cc, v in ((101, 0), (100, 0), (6, 12), (38, 0)):   # RPN 0: bend range 12
            at(0, mido.Message("control_change", channel=ch, control=cc, value=v), 0)
        for cc, v in ((91, 0), (93, 0)):                          # no reverb, no chorus
            at(0, mido.Message("control_change", channel=ch, control=cc, value=v), 0)

    rng = np.random.default_rng(0)
    for b, bar in enumerate(bars(version)):
        for step, length, strings, how in bar:
            t0, dur = (16 * b + step) * STEP, length * STEP
            for s, f in strings:
                m = tuning[s] + f
                vel = int(np.clip(100 + rng.normal(0, 5), 60, 127))
                if how in ("slide", "off"):
                    semis = 12 if how == "slide" else 9
                    at(t0, mido.Message("pitchwheel", channel=1, pitch=0), 0)
                    at(t0, mido.Message("note_on", channel=1, note=m, velocity=vel))
                    glide = int(dur * 0.85)
                    for k in range(1, 25):   # smoothstep ramp, like the plain render
                        r = k / 24
                        r = r * r * (3 - 2 * r)
                        at(t0 + 10 + (glide - 10) * k / 24,
                           mido.Message("pitchwheel", channel=1, pitch=int(-8191 * semis / 12 * r)))
                    at(t0 + dur - 6, mido.Message("note_off", channel=1, note=m), 0)
                elif how == "trem":
                    for j in range(4):
                        tj = t0 + j * dur // 4
                        v = int(vel * (0.9 if j % 2 == 0 else 0.8))
                        at(tj, mido.Message("note_on", channel=2, note=m, velocity=v))
                        at(tj + dur // 4 - 25, mido.Message("note_off", channel=2, note=m), 0)
                else:
                    at(t0, mido.Message("note_on", channel=0, note=m, velocity=vel))
                    at(t0 + dur - 10, mido.Message("note_off", channel=0, note=m), 0)

    mid = mido.MidiFile(ticks_per_beat=TPB)
    track = mido.MidiTrack()
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0))
    last = 0
    for tick, _, msg in sorted(events, key=lambda e: (e[0], e[1])):
        track.append(msg.copy(time=tick - last))
        last = tick
    mid.tracks.append(track)
    return mid


PATCHES = {"dist": (0, 30), "fast": (4, 30), "rhythm": (24, 30)}


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "tab1"
    OUT.mkdir(parents=True, exist_ok=True)
    for label, patch in PATCHES.items():
        name = f"sgm-{version}-{label}"
        mid_path, raw = OUT / f"{name}.mid", OUT / f"{name}-raw.wav"
        to_midi(version, patch).save(mid_path)
        subprocess.run([str(FLUIDSYNTH), "-ni", "-q", "-R", "0", "-C", "0", "-r", "48000",
                        "-O", "s24", "-F", str(raw), str(SF2), str(mid_path)], check=True)
        x, sr = read_wav(raw)
        raw.unlink()
        path = write_wav(OUT / f"{name}.wav", match_lufs(x, -16.0), norm=False)
        report(path)


if __name__ == "__main__":
    main()
