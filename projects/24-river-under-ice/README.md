# 24 · The River Under the Ice, on VSCO 2

**Goal:** perform Composer's Rachmaninoff-style concerto movement on our sample
libraries, and follow it in the Score window. The orchestra is VSCO 2 CE and the piano
is Salamander.

The piece is original and comes from Kyle's Novelty-World repo. Its details:
- B♭ minor, 4/4, 66 bpm, 63 bars, about 3 min 50 s.
- **Source** (copied into `source/`, unchanged, at Novelty-World `a400d848`):
  - the score `rachmaninoff-river-under-ice.ts`, in Composer's "events" text;
  - the analysis, with sections, themes and a chord chart.
- **Structure:**

  | bars | section |
  |---|---|
  | 1–4 | Intro |
  | 5–14 | A, piano |
  | 15–24 | A′, strings |
  | 25–32 | B, in D♭ |
  | 33–42 | Build |
  | 43–51 | Climax, B in B♭ major |
  | 52–63 | Aftermath and coda |

## Run it
- **Render:** `.venv\Scripts\python projects\24-river-under-ice\render.py`, about 1 minute.
  - Writes `renders/24-river-under-ice/river.wav` and its spectrogram.
  - Writes the MusicXML (and a timing file) to `renders/scores/`.
- **Watch:** open `Score.lnk`. It shows the newest score, so this one comes up.
- **Check the sync:** `check_sync.py` reports how far the window's clock is from the audio.

## How the score becomes a performance
- **Reader:** `continuo/events.py` reads the events format, including the tempo map
  (with its two ritardandos) and the sustain pedal. It works for any Composer piece.
- **Timing:** every note plays exactly when the ticks say, rubato included.
  - The notation snaps each beat to its simplest grid: sixteenths, triplets,
    sextuplets or 32nds (a port of Composer's `quantise.ts`).
  - The Score window follows the performance through a timing file
    (`*.timing.json`), not through tempo marks. Verovio applies only one tempo per
    bar, so it can't follow a ritardando.
  - Measured: all 2,689 notes are on the clock, with a mean of 15 ms from the audio.
    The worst is a rolled chord's top note, at about 0.2 s.
- **Casting:**

  | Composer track | VSCO patch |
  |---|---|
  | violins | ViolinEnsSusVib |
  | strings_inner | violas, ViolaEnsSusVib |
  | cellos | CelloEnsSusVib |
  | basses | ContrabassSusVB |
  | flute, oboe, clarinet | FluteSusVib, OboeSusVib, ClarinetSus |
  | french_horns, trumpets, trombones | FHornSus, TrumpetSus, TromboneSus |
  | timpani | Timpani (its rolls are written out as 16ths) |
  | cymbals | GM-StylePerc: 49 crash, 51 suspended cymbal |
  | tolls | TubularBells |

- **Writing for VSCO's ranges:**
  - The violins play the climax tune (bars 43–50) in octaves, up to F7. VSCO's
    ensemble violins stop at D6, so the 18 upper-octave notes above that are dropped.
    The lower octave still has the tune, doubled by flute and oboe.
  - The sampler now stretches an instrument's edge sample by up to 3 semitones
    (`REACH`). So F6 in the violins, D6 in the trumpets and G4 in the trombones
    play where they're written.
- **Long notes:** VSCO has no loops, and a few notes are longer than their
  recordings. The low B♭ pedal in bars 1 and 59 lasts up to 14 s, and some viola
  chords about 11 s.
  - The sampler now holds a sustain by crossfading back into the middle of its own
    recording (`_stretch`, `extend=True`).
- **Levels:**
  - `calibrate()` makes velocity 100 equally loud on every instrument and on the
    piano. Raw, the patches spanned about 16 dB, from loud trumpets to quiet timpani.
  - The score's velocities then do the balancing.
  - Violas sit back 4 dB and trombones 3 dB, as pads, as in Composer's band.
  - Panning follows a concert seating.

## What Kyle heard
- **First render:** "some of these notes are just wrong, out of tune." Measuring every
  note's pitch found two bugs, both now fixed in `continuo/sampler.py`:
  - **Piano:** Salamander's 16 C4 samples carry no `pitch_keycenter`. The SFZ standard
    takes that to mean C4 (60), but the sampler guessed the region's lowest key (B3).
    So B3, C4 and C#4 played a semitone sharp at every velocity, in this piece and in
    every earlier piano render (projects 21 and 22).
  - **Timpani:** VSCO's hit recordings aren't at their mapped pitches: drum 1 is
    54 cents flat, and drums 2–5 are 42 to 78 cents sharp. A measured `RETUNE` table
    corrects each drum, and every timpani note in the piece now measures within
    3 cents. The roll recordings are worse and erratic (−74 to +163 cents) and stay
    uncorrected; this piece doesn't use them.
- **After the fixes:** every pitched note is within 15 cents. The exceptions are
  normal: piano stretch tuning at the top and bottom of the keyboard, and ensemble
  vibrato, both up to about 20 cents.
- **Second render:** *(pending)*

## The same piece through Composer's mix
`mixed.py` writes `renders/24-river-under-ice/river-mixed.wav`, as loud as `river.wav`
(-19 LUFS), so the two compare fairly. It uses the tools ported from Composer:

| tool | what it does |
|---|---|
| `continuo/band.py` | a slot in the spectrum per part, the accompaniment sinking under the tune, a hall with the lows kept out, gentle compression and tape |
| `continuo/clarity.py` | how clearly each line stands out, and a meter for thin, whining tones |
| `continuo/resonance.py` | a piano's open strings answering while keys or the pedal are down |
| `Instrument.released()` in `continuo/sampler.py` | Salamander's recordings of keys coming up |

**Line clarity, plain to mixed** (0 to 1, how much of a line is louder than everything
else in its pitch bands):
- Violins: 0.72 to 0.82 at bar 15, 0.43 to 0.56 in the build, 0.38 to 0.42 at the climax.
- At the climax the clarinet goes from 0.25 to 0.55 and the basses from 0.38 to 0.54.
- The parts that sink pay for it: at the climax the piano drops from 0.64 to 0.51 and the
  violas from 0.23 to 0.16.
- The climax is still crowded: flute, oboe and trumpets stay under 0.3. They double the
  violins' tune, and this measure counts a doubling as competition.

**Not heard yet.** The seats in `band.ORCHESTRA` are starting points.

## On Composer's synth instruments
`synths.py` plays the river on both sets Composer gave it, with our piano:

| version | sounds |
|---|---|
| `river-sketchbook` | plain, clear voices: Ribbon Strings, Apple Reed, Meadow Flute, Morning Brass, Ground Drone |
| `river-synth` | big analog stacks: Cathedral Strings, Dusk Lead, Hollow Reed, Horn Section, Vangelis Brass, Deep Sub |

- **The instruments** (21 of them) are in `continuo/analog.py`, for any piece:
  `p.sounds["vn"] = Synth("ribbon-strings")`. Their settings and descriptions are in
  `continuo/analog_library.json`. Each one matches Composer's own output to -151 dB.
- **The mix** keeps each part's level, place, slot and duck from Composer, and the same
  balance of orchestra to piano (2.9 LU over it in Sketchbook, 5.3 in the synth set).
  Loudness over time stays within 2.4 dB of Composer's own performance.
- **What differs from Composer:** the piano is Salamander, and the room is easier to hear.
  Composer's hall sits 36 to 43 dB under the dry sound.
- **Nothing is dropped:** the synths reach the violins' top octave.

**What Kyle heard on `river-synth`:** the piano is too loud, the violins are too loud when
they come in, and "the backing instruments aren't given enough attention".
- **Measured at bars 15-19:** the violas were 25 dB under the mix and the horns 15 under,
  so they were buried rather than quiet. Composer's own levels do that. The piano was
  already softer against the orchestra than Composer's in most sections.
- **Kyle picked `river-synth-fuller`** as closer to what he's after, over
  `river-synth-fullest`. Both have the violas, horns, brass, cellos and winds up,
  the piano and violins down, and the pads sinking less under the tune:

  | level under the mix, bars 15-19 | violins | piano | cellos | horns | violas |
  |---|---|---|---|---|---|
  | `river-synth` | -4 | -10 | -8 | -15 | -25 |
  | `river-synth-fuller` | -6 | -11 | -6 | -11 | -15 |
  | `river-synth-fullest` | -9 | -14 | -5 | -8 | -9 |

## With Muse's recorded instruments
Kyle asked for the river on the strings from project 29, then, with more of Muse
installed, "let's do it all with Muse". All of these are `river-synth-fuller` with
instruments swapped (`continuo/muse.py`):

| version | on Muse |
|---|---|
| `river-muse` | the four string sections |
| `river-muse-half` | the same, half strings and half the synth that glides inside them |
| `river-all-muse` | everything but the percussion: violins, violas, cellos, basses, flute, oboe, clarinet, six horns, four trumpets, three trombones, piano |
| `river-all-muse-our-piano` | the same orchestra, with our piano (Salamander) as in `river-synth-fuller` |

- **The percussion is still the synths'** (Felt Drum, Surf Wash, Bloom Toll): Muse's isn't
  installed, and MuseScore's stand-in is its basic SoundFont.
- **The balance is the one he picked:** each part rides, phrase by phrase, at the level of
  what it replaces. Matched only over the whole piece, the strings play so much softer in
  quiet music that the violas sank to 22 dB under the mix at bar 15 again.
- **Slow starters go early:** a bow or a breath swells in, so the notes arrived 30 ms
  (trombones) to 200 ms (basses) after the synths'. Those sections start that much sooner
  (`LEAD_S`).
- **Narrower than recorded:** Muse's sections come with a wide hall, as much side as middle,
  and together they turned hollow (left and right agreed 0.2, against 0.7 in the picked
  mix). Each is narrowed by 7 dB (`SIDE_DB`), and mono below 120 Hz.
- **Notes the sections don't have:** the trumpets' high D at the climax and four low
  trombone notes are played by Muse's solo trumpet and bass trombone.
- **The piano** is performed one voice at a time, so rolled chords and the voicing inside
  a chord survive MuseScore. Attacks land a median 7 ms after their time, as Salamander's do.
- **Tuning:** 90% of the notes are within 15 cents in every part.

**What Kyle heard:** "I think I'm good with this enough now", said of `river-all-muse-our-piano`.
He didn't single out any instrument.

## Open questions for the ear
- `river-all-muse-our-piano` (the one Kyle asked for): which instruments are better than the synths, and which are worse?
- Does the sampled piano sit with the synths, or does it need one of their pianos?
- Does the piano lead where it should, especially against the strings at bar 15?
- Do the climax (bars 43–51) and the horn and clarinet aftermath (bar 52) sound
  balanced?
- Can you hear the dropped violin top octave, or the stretched long notes?
