# 21 · Sample tour: Salamander piano and VSCO 2 orchestra

**Goal:** hear the range and capabilities of the two downloaded libraries before
writing for them. This is the start of their instrument profiles.

Render: `.venv\Scripts\python projects\21-sample-tour\render.py` (about 1 minute).
Output goes to `renders/21-sample-tour/`. Each WAV has a `.cues.txt` that says what
plays when.

The player is `continuo/sampler.py`. It repitches each sample from its root note, layers
by velocity, cycles round robins, and fades notes out over the release. It skips
Salamander's release-resonance samples and VSCO's keyswitch patches, and resamples with
linear interpolation. All of these are fine for auditioning.

## The clips

| clip | what |
|---|---|
| p1-piano-range | every C from C1 to C8, plus the bottom A0 |
| p2-piano-dynamics | one chord at 7 velocities, ppp to fff |
| p3-piano-phrase | rolling i–VI–iv–V in C minor with a crescendo |
| o1-strings | contrabass, cellos, violas, violins, solo violin: each up its full range |
| o2-woodwinds | bassoon, clarinet, oboe, flute, piccolo |
| o3-brass | tuba, trombone, horn, trumpet |
| o4-percussion-keys | timpani, harp, marimba, xylophone, glockenspiel, tubular bells, organ, upright piano |
| o5-articulations | cellos and violins: sustain, quiet sustain, tremolo, spiccato, pizzicato; trumpet with mutes; horn muted; flute with and without vibrato |
| o6-dynamics | one note each on cello, horn, trombone and clarinet, at 5 velocities |
| o7-tutti | a C minor chord across the whole orchestra, then the strings alone, quietly |

## What the libraries hold (measured from the .sfz files)

**Salamander Grand** (Yamaha C5): A0–C8, 16 velocity layers, samples 19–26 s long.
Velocity 12 → 127 spans about 30 dB (measured on p2).

**VSCO 2 CE:**
- **Recorded ranges** (sustain patches):
  - **Strings:** contrabass C1–C4, cellos C2–F5, violas C3–D6, violins G3–D6, solo violin G3–C7.
  - **Woodwinds:** bassoon Bb1–Eb5, clarinet D3–F#6, oboe Bb3–F6, flute C4–C7, piccolo G4–G6.
  - **Brass:** tuba F1–D4, trombone Bb1–F4, horn A1–F5, trumpet E3–C6.
- **Velocity layers:** only 1–8 per instrument, most with 2–4. For comparison, the
  piano has 16. Expect some audible steps between dynamics.
- **Note lengths:** there are no loops, so a sustain lasts as long as its recording,
  roughly 4–15 s. That's enough for most writing.
- **Missing:** no legato (connected) samples. Phrases are separate notes, and that is
  the library's biggest limit for melodic lines.
- **Woodwinds and brass** are solo instruments, not sections.

## What Kyle heard

*(pending)*
