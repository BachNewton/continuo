# 26: Risks

**Goal:** Kyle on projects 24 and 25: "all generic, average. They never do anything
interesting, they never take risks, they never take shape." Both batches were safe
loops: an idea repeated, maybe answered, nothing changing or arriving. (CLAUDE.md warned:
riffs written in one go come out generic.)

So each piece here is built around **one deliberate risk**, and the risk is what gives
it a **shape**: it changes over time and arrives somewhere. Top-66 guitar
(`continuo/muse_rig.py`, now split into `process_di` + `add_sub` so a DI built some
other way can use the chain), its sub, the recorded kit.

```
.venv\Scripts\python projects\26-risks\pieces.py [collapse door kill]
```

| piece | risk | shape |
|---|---|---|
| 1 collapse (120 bpm, B) | rhythm: a 3-beat riff (B D E F, the F a tritone) over 4/4, rotating against the bar | rotates for 6 bars, then shrinks to 10, 8, 6, 4 sixteenths, accelerating against the steady beat; one hit and silence; a tremolo / snare-roll bar; the riff back in augmentation, half-time and huge |
| 2 wrong door (104 bpm, E) | harmony: the riff jumps a tritone, to Bb | E minor for 3 bars; Bb for 2, the drums dropping to half-time floor tom; a chromatic climb B C C# D D#, half a bar per step, the snare speeding up; E with octave chords and the full band |
| 3 kill switch (128 bpm, A) | sound: one held chord, the riff made by cutting the signal and by octave jumps (Bellamy's kill switch and Whammy) | stutter in 8ths, syncopated, 16ths with octave jumps, 32nds; then it opens and dives an octave; the chord returns, picked |

Kill switch builds its DI directly: the held A1 E2 A2 (re-picked every two bars), gated
per 32nd with 1 ms ramps, the octave-up from a phase-vocoder pitch shift
(`librosa.effects.pitch_shift`) crossfaded in where the pattern says 8, the dive a
smooth −12 semitone warp across bar 8.

Check: with the full room the kill-switch cuts were only 5 dB deep (the tail filled
them, as in project 24's stop-start); with the room 15 dB down they are 17.6 dB deep
(300 Hz–5 kHz, drums included).

## Combined: 1 + 3 (`combine.py`, `sources.py`)
Kyle: "I wonder if 1 and 3 were combined." Then: "you should try different instruments
with different effects."
- `4-fused`: the whole collapse played on a kill switch. One held B5 (B1 F#2 B2,
  re-struck each bar), the riff's notes as Whammy-style pitch steps (B D E F = 0, 3, 5,
  6 semitones), stabs = the switch open, chugs = 32nd blips. Then one blip and silence,
  a 32nd stutter jumping octaves over the snare roll, a held dive, and the riff picked
  for real (augmented, half-time, full room) as the payoff. 20 bars, 120 bpm.
- `5-spliced`: the picked collapse; the bar after the implosion becomes the stutter,
  then the dive, into the same return.
- `6..9`: the fused switch section on other sources, each rendering its own real notes
  at every pitch step (no phase vocoder), switch before effects:
  6 strings (VSCO contrabass + cellos, plate) · 7 synth (analog saw, wavefold ×6, 8 kHz
  sample-and-hold, 5-bit crush, chorus, dotted-8th delay) · 8 fuzz bass (Wolstenholme rig
  at full wall; took 48 min to render, cause not checked) · 9 organ (VSCO
  OrganLoud, fuzz, guitar cab, fast chorus as a Leslie). All return to the picked guitar.
- Check: the synth's first effects (2.5 folds, 7 bits) left it a plain dark saw, as dark
  as the strings (presence −23 dB); now presence −13.6, air −17.

## What Kyle heard
- 1 / 2 / 3: "I wonder if 1 and 3 were combined."
- 4 to 9: "I'm not feeling any of these." The project ends here.
