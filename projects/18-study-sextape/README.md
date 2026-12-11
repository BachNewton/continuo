# 18 · Sextape study (Deftones, 2010)

**Goal:** understand how Deftones' "Sextape" (*Diamond Eyes*, track 8, 4:02) is built: every
part, every section. Measure it from Kyle's copy and its Demucs stems, reconcile that
with what other people have published (tabs, chord charts, interviews, rig rundowns),
and find out how much of each section our own instruments can play. Each render is a
short excerpt for private study, not a recreation of the song.

Reference: `references/Deftones - Sextape.mp3`. Stems: `references/stems/htdemucs/` (4)
and `references/stems/htdemucs_6s/` (6: adds guitar and piano; separated for this study).

```
.venv\Scripts\python projects\18-study-sextape\analyze.py tempo|chords|bass|vocal
.venv\Scripts\python projects\18-study-sextape\bars.py [start end]   # chords per half bar
.venv\Scripts\python projects\18-study-sextape\drumgrid.py [bars]    # drum bands per 16th, per section / per bar
.venv\Scripts\python projects\18-study-sextape\rhythm.py <stem> [htdemucs_6s]
.venv\Scripts\python projects\18-study-sextape\texture.py echo|tail|wobble|width
.venv\Scripts\python projects\18-study-sextape\vocal_moves.py        # after analyze.py vocal
.venv\Scripts\python projects\18-study-sextape\render.py [section]   # the study renders (~6 min for all)
```

Text outputs of every script are kept next to the renders in `renders/18-study-sextape/`
(`bars.txt`, `bass.txt`, `drumgrid.txt`, `drumbars.txt`, `rhythm.txt`, `texture.txt`,
`vocal.txt`, `vocal_moves.txt`), plus the plots (`guitar-top-intro.png`, `vocal-*.png`,
`zoom/`).

## Documented facts (with sources)

- Third single from *Diamond Eyes*, released 1 October 2010 (video by ZFCL premiered 3
  September). Writing credit to all five: Carpenter, Cunningham, Moreno, Delgado, Vega.
  Produced by Nick Raskulinecz; recorded and engineered by Paul Figueroa at The Pass (LA)
  (the album also used Amerycan, Hollywood); mastered by Ted Jensen.
  ([Wikipedia: Sextape](https://en.wikipedia.org/wiki/Sextape_(song)),
  [Wikipedia: Diamond Eyes](https://en.wikipedia.org/wiki/Diamond_Eyes))
- **Who mixed it is disputed between the two Wikipedia pages.** The song page credits
  Chris Lord-Alge; the album page says Raskulinecz mixed everything except the title
  track (which CLA mixed). Treat it as unconfirmed.
- Moreno wrote the opening riff, Sergio Vega joined in on it, and Stephen Carpenter
  "brought in all the soundscapes"; it "came together organically". Moreno played a
  Gibson SG through a Matamp (Green); Carpenter an ESP 8-string through his Marshall
  JMP-1 preamp and EL34 power amp, the rig he'd used for a decade.
  ([Guitar World, "Diamond in the Rough"](https://guitarworld.com/features/deftones-diamond-rough),
  [MusicRadar/Total Guitar interview, part 2](https://musicradar.com/totalguitar/interview-deftones-guitarist-stef-carpenter-part-two-252977))
- Carpenter's 8-strings are tuned F#-B-E-A-D-G-B-E; Vega played stock Fender Jaguar
  basses in standard, C and drop C, with a pick (Premier Guitar rig rundown, 2013 tour:
  later than the album, and on an Axe-Fx by then).
  ([Premier Guitar](https://www.premierguitar.com/rig-rundown-deftones-stephen-carpenter-sergio-vega))
- Moreno described it as built on "three notes that go through the whole" song. Critics
  heard delay-heavy guitar and keyboard interplay, jangly guitars (the Wikipedia article
  notes the shimmer is delay, not tremolo), early Smashing Pumpkins and Cocteau Twins;
  Slant called it shoegaze. (Wikipedia: Sextape, citing the reviews)
- The album was written collectively in the band's Sacramento rehearsal room after Chi
  Cheng's 2008 accident shelved *Eros*. They avoided Pro Tools while writing and aimed
  for a raw, optimistic record. Raskulinecz is described as a "compassionate drill
  sergeant". (Wikipedia: Diamond Eyes; Guitar World)

### What other people's breakdowns say, and how they check out

| source | says | against the audio |
|---|---|---|
| [UG chords](https://tabs.ultimate-guitar.com/tab/deftones/sextape-chords-1085743) (4.9★, 408 ratings; from an acoustic cover, standard tuning) | Cmaj7/G, Asus2, Fmaj7, Dsus2; verse C–A, pre-chorus F, chorus C–A then F–D. Every shape keeps open B and E ringing on top | **Section map agrees** with `bars.py`. The chord names are a capo-free acoustic reduction: the record's Am is Am(add9) and its D section is Dm, not Dsus2 (bass D, F in the guitar) |
| [UG tab](https://tabs.ultimate-guitar.com/tab/deftones/sextape-tabs-4412525) (beginner, with a [video lesson](https://youtu.be/r1Bq2hI2GIk)) | Drop C (C G C F A D), key C. Intro: open C with C3, E3, B3 above, the B bent and released. Verse adds open A3 under the B3. Fmaj7 as F3-A3-E4 (+ open A). Chorus: palm-muted C pedal with B2+B3 moving to C3+C4, then A5. A second guitar's descending lead B4-A4-G4-E4 | **Agrees** with the pitches I measure (C2/C3/E3/B3 arpeggio, the bend, the B-A rub). The chorus voicing is the basis of our heavy riff |
| [UG bass tab](https://tabs.ultimate-guitar.com/tab/deftones/sextape-bass-4223305) (drop C, 4.3★, only 5 ratings) | C2/A1 with a B-C hammer/pull and a slide into A; F2 eighths; chorus drops to open low C1, with E1, F1, D1, C1 | **Agrees** with pYIN and the spectrum (chorus harmonics at 65.9/98.2/131.9/164.2 Hz = C1 = 32.9 Hz with a weak fundamental) |
| [Songsterr](https://www.songsterr.com/a/wsa/deftones-sextape-bass-tab-s61942) (8 tracks; labels are the transcriber's) | One tempo, 91 bpm, 4/4, 92 bars. Sections at bars 1 Intro, 9 Verse 1, 17 Interlude, 21 Verse 2, 29 Pre-Chorus, 37 Chorus, 53 Reprise, 57 Verse 3, 65 Pre-Chorus 2, 73 Chorus 2/Outro. Parts: Chino SG drop C clean rhythm + a written-out delay overdub; Stef ESP 8-string F# standard (distorted lead); Vega Jaguar drop C (pick); Delgado synth pad (marked incomplete); Abe's drums | **Section boundaries land on exactly my bar numbers.** Drum grooves agree hit for hit with `drumgrid.py bars`. Disagreements: the tempo is not one 91: it is 90.0 then 92.0 (below); in pre-chorus 1 Songsterr has the bass on F1/D1, the audio has F2/D2 (no 43 Hz partial until the chorus); its "delay" track writes the echo as 16ths, which is the dotted-eighth echo I measure |
| [Hooktheory](https://www.hooktheory.com/theorytab/view/deftones/sextape) | C major, 92 bpm; intro/verse I7-I, vi | Key **agrees**; 92 bpm is right for the second half only |
| Gear-guide sites ([Guitar Chalk](https://www.guitarchalk.com/sextape-amp-settings/), [Killer Rig](https://killerrig.com/sound-like-deftones-amp-settings/)) | Chorus + delay + reverb; Mesa Rectifier | Generic guesses: they don't match the documented gear (Matamp, JMP-1). Ignored |

Not reached: Reddit (blocked in the browser pane, and no threads in search). One web
search summary claimed "Sextape" is on 2025's *Private Music*: wrong, it confused
TikTok-era coverage; ignored.

## Measured

**Tempo and meter** (high confidence). 4/4. The drumless intro and verse 1 run on an exact
90.0 bpm: the guitar's phrase restarts every 5.333 s (2 bars at 90), and counting 64
beats from its first note (1.43 s) lands on the drums' first hit at 44.10 s. With drums:
linear fits over 16 s windows give **90.0 bpm up to 1:32, 92.0 from 1:48** (91.5 in
between), 90 again through the reprise and verse 3 (2:20–2:51), then 92.0 to the end.
Inside each stretch the beat is steady to 5–10 ms, so the band locks to something
(a click with a tempo change, or a very steady drummer who pushes in the choruses).
Published tempos (91, 92) are averages of these two.

**Structure** (high; the names follow Songsterr and UG; bars from `bars.py`):

| time | bars | section | harmony | what plays |
|---|---|---|---|---|
| 0:01 | 1–8 | Intro | C (Cmaj7) | clean guitar alone: C2-C3-E3-B3 arpeggio + echo, the B bent in bars 3, 7; a soft keys B3 |
| 0:23 | 9–16 | Verse 1 | C \| Am(add9) | + bass (C2, A1), vocal; no drums |
| 0:44 | 17–20 | Interlude | Fmaj7 | drums enter (hats, snare 2 and 4, no kick until the last 4+); bass F2 eighths; keys E5 + B5; no vocal |
| 0:55 | 21–28 | Verse 2 | C \| Am | full band: kick on 1 (or 1+), 3+, 4+ |
| 1:16 | 29–36 | Pre-chorus | F \| Dm | open hats, bass F2/D2, guitar shell chords + A4-E4 line, vocal climbs to G4 |
| 1:37 | 37–44 | Chorus a | C \| Am | 92 bpm. Heavy double-tracked guitars hard L/R; bass drops to C1; ride; vocal holds G4 ("Tonight") |
| 1:58 | 45–52 | Chorus b | F \| Dm | crash on every eighth; bass F1-D1-C1; lead B4-A4-G4-F4; tom fill into... |
| 2:19 | 53–56 | Reprise | C (C1 pedal) | drums and vocal out after one hit; intro arpeggio over a held C1; a bright held B3 |
| 2:30 | 57–64 | Verse 3 | C \| Am | floor toms only, on 2 and 4 |
| 2:51 | 65–72 | Pre-chorus 2 | Fmaj7 pedal | 8 bars of F; floor-tom eighths with 16th pickups; bass F2 |
| 3:12 | 73–80 | Chorus 2a | C \| Am | as chorus a |
| 3:33 | 81–88 | Chorus 2b | F \| Dm | as chorus b, fill in bar 88 |
| 3:51 | 89– | End | C | one hit, the guitars ring out; silence by 4:02 |

**Harmony** (chords high; the "colour tones" medium-high). Key C major, Ionian, entirely
diatonic. Four chords, two pairs, each pair a root moving down a third:
- `C | Am` = **I – vi** (verses, chorus a), and `F | Dm` = **IV – ii** (pre-chorus,
  chorus b). Fmaj7 alone is a **IV pedal** (interlude, pre-chorus 2).
- Moving down a third keeps two notes in common (C-E-G → A-C-E), and the colours keep a
  third: **B, A and E ring through everything.** B is the maj7 of C and the 9th of Am;
  E is the maj7 of F and the 9th of Dm; A is the 6th/13th of C and the 3rd of F. So
  every chord is a maj7 or add9 (Cmaj7, Am(add9), Fmaj7, Dm(add9)/Dm11), and the guitar,
  the keys and the lead mostly play only these three notes. This is my reading of
  Moreno's "three notes that go through the whole song" (medium confidence: he may
  have meant the vocal's B-C-A, or the opening riff's).
- Over F the keys add B5: the **#11, a Lydian shimmer** (`other` stem 0:48: E5 strongest,
  B5 −14 dB, F2/F3/A3 under).
- The heavy chorus voices C as C2 + B2 + B3 (no third): a major 7th inside distortion
  beats and grinds; that rub is the beautiful/heavy meeting point.

**Every guitar and keys layer** (medium-high; the 6-stem split puts all guitars in one
stem, so the layers are separated by register, rhythm and width, and by the tabs):

1. **Chino's clean arpeggio** (drop C SG). Quarter notes C2-C3-E3-B3 left ringing for two
   bars. In bars 3 and 7 the B3 is bent up toward C4 and **wavers between B and C in
   ~2 Hz cycles** before sagging back (`guitar-top-intro.png`). The verses add a
   **B3-A3 rocking figure** (a whole-step rub between neighbouring strings) and E3, C3
   on the way down. Dark: little above 2 kHz (intro: −25.8 dB at 2–6 kHz, −55 dB air).
   Near mono (intro L/R correlation 0.96).
2. **The echo.** Dotted eighth: 499 ms = 0.75 beat at 90 bpm, the strongest
   non-note lag in the guitar's onset autocorrelation (r = 0.42), a second repeat at
   1.5 beats. The guitar's onset fold shows the echo too: the "a" of 1 is the
   second-strongest 16th in the intro (−7 dB). It turns quarter notes into a 16th-note
   shimmer (Songsterr writes the echo out as a 16th-note overdub). The record keeps the
   echo almost mono: it deepens rather than widens.
3. **Shell chords** over F: F3-A3-E4 (root, 3rd, 7th) with A4-E4 eighths on top in the
   pre-chorus. The guitar stem is slightly gritty here (flatness 0.19 vs 0.04 in the
   verse): an edge-of-breakup tone or the lead bleeding in.
4. **Heavy chorus guitars.** Distorted (flatness 0.49), a 2–4 kHz bite (−4.5 dB share),
   **two takes hard left and right** (guitar-stem L/R correlation 0.0–0.19, against 0.95
   in the verses). Palm-muted C pedal with the B2+B3 octave rocking to C3+C4, then A5;
   F5/D5 under a sustained E (tabs + `bars.py`).
5. **Stef's 8-string lead** (Songsterr): a held, bent E4 over the F sections; in the
   chorus B3+B4 octaves B-B-B-A ... E (B-A-E: the three notes again), over F/Dm
   B4-A4-G4-F4. Centred.
6. **Keys** (Frank Delgado; the 6-stem `other`): high and quiet, entering in waves
   (0:48, 1:04, 1:32–2:16, 3:08–3:52). E5 + B5 over F; B, D, E around B5–E6 in the
   chorus (C with maj7 and 9: Cmaj9). In the reprise a held tone whose peaks are B3, B4,
   F#5, B5, D#6 is the **harmonic series of B3**: a bright sustained B (feedback, an
   EBow-like swell or a synth) over the C1 drone. Wide in the chorus (correlation 0.17).
7. The 6-stem "piano" is mostly clean-guitar bleed (its notes are the guitar's C3, G3,
   F3-A3-E4); no evidence of a real piano.

**Bass** (high for notes, medium for tone). Picked, drop C.
- Verse 1 and 3: C2 held, **A1 arriving on the 4+ of the C bar** (an eighth early), held
  through the Am bar. pYIN per eighth: `C2 ×7, A1 | A1 ×8`.
- Verse 2: the same with ornaments: B1 hammered back to C2, a slide (A#1) into A1, G#1/G1
  grace notes.
- Interlude, pre-chorus 2: F2 eighths. Pre-chorus: F2 → D2 (again anticipated, through
  D#2).
- **Chorus: down an octave**: C1 C1 C1 C1 E1 C1 E1 A1 | A1..., and F1 ... E1 D1 | D1 ... C1
  C1. The open low C1 is the weight of the chorus (sub share −8.6 dB vs −17 in verse 1).
- Reprise: one C1 held for four bars.
- Rhythm fold: in the verses the 1, the 3+ and the 4+ carry the bass onsets: it follows
  the kick, which plays 1 (or 1+), 3+, 4+.
- Tone: the bass stem is almost all below 250 Hz (−28 dB at 250–500); flatness
  0.16–0.43, gritty, grittier in the chorus. Centred (correlation 0.8–0.97).

**Drums** (high; `drumgrid.py`, confirmed bar by bar by the Songsterr drum tab):
- Intro, verse 1: none.
- Interlude: closed hats on eighths, snare on 2 and 4, **no kick** until the 4+ of bar 4.
- Verse 2: hats on eighths, snare 2 and 4; kick on 1 in odd bars and on the 1+ in even
  bars, then 3+ and 4+ (the 4+ sometimes moves to the 4a). A half-time-feeling,
  syncopated kick that leaves beat 3 empty.
- Pre-chorus: the same kicks under **open hats** on every eighth; extra kicks on 2e/3 in
  bars 32 and 36.
- Chorus a: **ride** on eighths, crash on 1 of odd bars; kick 1, 3, 3+, 4+ (odd bars),
  1+, 2e, 3, 3+, 4e (even): busier, with snare ghosts.
- Chorus b: **crash on every eighth** (the wall), same kick family.
- Fills: one beat or two of snare 16ths and toms at the end of each half chorus. Bars 44
  and 80 run into chorus b; bars 52 and 88 stop dead on snare + open hat on beat 4,
  with silence after (into the reprise and the end).
- Reprise: one crash + kick on the downbeat, then nothing.
- Verse 3: **floor toms only**, both floor toms together on 2 and 4.
- Pre-chorus 2: floor-tom eighths (low on the beat, high off it) with 16th pickups:
  a tribal build.
- Kit sound: snare decay RT60 ≈ 0.9 s (−40 dB by 0.5 s): a real room, not a huge
  reverb. Kick and toms mono; cymbals fairly narrow (correlation 0.55–0.78 above 2 kHz).

**Vocal melody** (CREPE on the vocal stem; medium. The Songsterr vocal tab agrees on the
contours). Range: middle 90% A3–A4; extremes D3 and ~A5 (a falsetto ad-lib in the
chorus). Intervals between adjacent notes: 90 repeats, 107 semitones, 38 whole tones, a
few fourths and fifths.
- **Verse:** a near-chant on C4 that sags into B3, Bb3 and A3 and floats back
  (`vocal-verse-2.png`). C is the root of C and the 3rd of Am, so the voice holds a
  common tone while the chords move under it; the B3 it leans on is the maj7 of C.
- **Pre-chorus:** climbs A3 → C4 → G4, falls to D4: over F and Dm, the G is the 9th of
  F and the 11th of Dm.
- **Chorus a ("Tonight"):** a **G4 held for most of two bars**, across the change from C
  into Am (it becomes the b7 of Am), then scoops up from D4 to G4 again; doubled and
  wide (vocal L/R correlation 0.21, vs 0.9 in the verses). Songsterr has a harmony
  G4 → B4 above it.
- **Chorus b:** repeated E4 with G4, C4 and D4: E is the maj7 of F and the 9th of Dm.
- **The moves Kyle loves, measured** (`vocal_moves.py`): no phrase starts on beat 1;
  they enter on 2 (6), 2+ (7), 3 (5), 4 (8), and 30% on an e or a. 46% of phrases
  **scoop up** into their first note, from a median 1.7 semitones below, over 170 ms.
  Of the time spent on held notes (≥ 0.4 s), 53% is on chord tones and 47% on colours:
  **9ths 23%**, 6ths 9%, maj7 6%, b7 5% (longest 2.0 s), 11ths 3%. He sits on the 9th
  and lets the band move.

**Production: where the washed depth comes from** (measured on the mix per section;
the causes are inferences, medium confidence):
1. **A long build in loudness, a short one in width.** −16.1 LUFS intro, −11.2 verse 1,
   −10.3 verse 2, −9.1 pre-chorus, −8.2 chorus. Crest stays 11–12 dB: loud but not
   crushed. Width stays near mono (correlation 0.85–0.96) until the chorus, then opens
   to 0.54–0.64 (side/mid −12 → −5 dB). The lows stay centred (correlation 0.9 below
   80 Hz).
2. **Dark.** Air (6–20 kHz) at −17 to −23 dB of the total even in the chorus; the intro
   has almost nothing above 2 kHz. The wash is warm, not glassy.
3. **The echo, not the reverb, makes the haze.** The dotted-eighth repeats fill the 16ths
   between quarter notes, so sustained arpeggios never leave a gap; the room on the
   drums is moderate (RT60 ≈ 0.9 s).
4. **Common tones everywhere.** B, A and E sound in nearly every bar (guitar, keys,
   lead, vocal), so chord changes blur instead of switching: the harmonic version of
   sustain.
5. **Octave drop as the climax.** The chorus gets its weight from the bass going down to
   C1 and the guitars doubling hard L/R, not from more reverb.

## Study renders

One excerpt per section, 4 bars each (~13.5 s with the ring-out), in song order, in
`renders/18-study-sextape/`. Each has a `<name>-compare.png`: its long-term spectrum
over the same bars of the record (the 6 stems summed without the vocal).

| file | record bars | what plays |
|---|---|---|
| `01-intro.wav` | 1–4 | clean arpeggio C2-C3-E3-B3, the B3 bent toward C4 and wavering in bars 3–4; dotted-eighth echo, plate; a soft keys B3 |
| `02-verse-1.wav` | 9–12 | + the B3-A3 rocking figure, open A2 under Am; bass C2 with A1 on the 4+; keys B3 → A3 |
| `03-interlude.wav` | 17–20 | Fmaj7 shells (F3 + A3/E4); Stef's swelled E4 bending up a whole step; keys E5 + B5 (#11); bass F2; drums: hats, snare 2 and 4, kick only on the last 4+ |
| `04-verse-2.wav` | 21–24 | verse guitar; bass with the hammer-on, slide and grace notes; kick 1 (or 1+), 3+, 4+ |
| `05-pre-chorus.wav` | 29–32 | F/Dm shells + the A4-E4 eighths; bass F2 → D2 through D#2; open-hat groove; bent E4 lead |
| `06-chorus-a.wav` | 37–40 | 92 bpm. Heavy guitars hard L/R (C2 pedal, B2+B3 rocking to C3+C4, A5); octave lead B-B-B-A ... E; bass C1-E1-A1; ride, crash; high keys B5/D6/E6; the clean arpeggio underneath |
| `07-chorus-b.wav` | 49–52 | F5/D5 with an E4 drone on top; lead B4-A4-G4-F4 in octaves; bass F1-E1-D1-C1; crash on every eighth; the tom fill that stops dead |
| `08-reprise.wav` | 53–56 | one hit, then the intro arpeggio over a held C1; a bright swelled B3 (the feedback-like tone) |
| `09-verse-3.wav` | 57–60 | verse guitar and bass over floor toms on 2 and 4 |
| `10-pre-chorus-2.wav` | 69–72 | F pedal: shell eighths, bent E4, keys E5 + B5; floor-tom eighths with 16th pickups, the crash + snare stop |
| `11-outro.wav` | 87–90 | the last chorus-b bar, the fill, the final C hit ringing (C2 + B2 + B3 distorted, clean arpeggio over it) |

### Measured against the record (round 2)

Band shares in dB of the total (active frames); crest in dB; flat = spectral flatness
0.5–4 kHz (0 tones, 1 noise); L/R correlation (1 = mono). Round 1 (before the tuning
below) is in `round1/render-log.txt`.

| section | | 30-60 | 60-120 | 120-250 | 250-500 | 0.5-1k | 1-2k | 2-4k | 4-8k | crest | flat | L/R corr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01-intro | record | -48.2 | -23.5 | -1.4 | -6.3 | -15.3 | -18.3 | -28.5 | -39.0 | 14.4 | 0.03 | 0.96 |
|  | ours | -37.8 | -18.5 | -3.1 | -4.4 | -10.5 | -14.2 | -21.3 | -35.7 | 11.5 | 0.06 | 0.94 |
| 02-verse-1 | record | -15.4 | -7.4 | -2.7 | -8.5 | -11.1 | -16.8 | -20.6 | -24.1 | 12.5 | 0.02 | 0.94 |
|  | ours | -16.7 | -9.5 | -3.8 | -4.5 | -12.6 | -14.9 | -22.6 | -36.8 | 12.5 | 0.09 | 0.97 |
| 03-interlude | record | -21.9 | -4.8 | -4.3 | -7.1 | -11.8 | -17.9 | -19.6 | -21.1 | 12.4 | 0.21 | 0.91 |
|  | ours | -24.0 | -12.7 | -6.4 | -4.0 | -6.0 | -13.4 | -19.4 | -24.1 | 14.1 | 0.06 | 0.96 |
| 04-verse-2 | record | -9.5 | -4.2 | -4.6 | -12.0 | -11.6 | -18.3 | -19.8 | -21.9 | 13.5 | 0.14 | 0.90 |
|  | ours | -13.6 | -9.0 | -4.1 | -4.6 | -12.5 | -15.0 | -23.0 | -26.6 | 12.7 | 0.14 | 0.97 |
| 05-pre-chorus | record | -15.1 | -3.5 | -6.0 | -7.9 | -13.0 | -19.0 | -15.4 | -16.5 | 12.3 | 0.25 | 0.87 |
|  | ours | -16.0 | -9.6 | -6.5 | -4.0 | -7.5 | -13.4 | -20.7 | -21.7 | 12.3 | 0.08 | 0.98 |
| 06-chorus-a | record | -8.2 | -3.2 | -7.6 | -15.0 | -14.3 | -15.3 | -11.2 | -16.8 | 13.0 | 0.56 | 0.64 |
|  | ours | -10.2 | -5.0 | -4.6 | -9.3 | -11.9 | -14.1 | -17.1 | -24.9 | 13.3 | 0.27 | 0.82 |
| 07-chorus-b | record | -12.6 | -2.3 | -9.0 | -12.7 | -13.4 | -13.8 | -11.5 | -17.8 | 12.2 | 0.48 | 0.62 |
|  | ours | -13.3 | -4.9 | -4.2 | -9.4 | -12.2 | -14.2 | -16.9 | -19.7 | 13.4 | 0.31 | 0.81 |
| 08-reprise | record | -23.0 | -3.1 | -4.1 | -11.1 | -16.7 | -21.3 | -22.5 | -28.0 | 12.3 | 0.15 | 0.83 |
|  | ours | -23.1 | -8.3 | -3.2 | -6.0 | -11.2 | -14.9 | -19.8 | -29.3 | 14.2 | 0.07 | 0.95 |
| 09-verse-3 | record | -15.3 | -2.2 | -5.5 | -13.5 | -15.5 | -21.9 | -27.7 | -32.1 | 11.1 | 0.05 | 0.92 |
|  | ours | -13.7 | -7.6 | -4.0 | -5.1 | -13.7 | -15.8 | -23.6 | -34.2 | 12.6 | 0.11 | 0.98 |
| 10-pre-chorus-2 | record | -17.3 | -1.5 | -8.4 | -11.2 | -15.9 | -20.2 | -18.3 | -24.9 | 11.0 | 0.35 | 0.84 |
|  | ours | -15.6 | -7.5 | -7.3 | -4.7 | -6.5 | -14.5 | -20.7 | -29.4 | 12.0 | 0.04 | 0.97 |
| 11-outro | record | -13.8 | -2.2 | -7.9 | -12.3 | -13.2 | -16.3 | -13.3 | -18.8 | 13.1 | 0.49 | 0.62 |
|  | ours | -14.6 | -5.4 | -3.8 | -8.1 | -12.4 | -15.5 | -19.1 | -22.1 | 13.5 | 0.29 | 0.83 |

Round 2 tuning, from round 1's gaps: bass +4 dB, a −4 dB dip at 380 Hz on the clean
guitar, the heavy chain with 6 dB more gain, a −5 dB scoop at 400 Hz and +5 dB at 3 kHz,
the kit +6 dB above 3.5 kHz, and more bus glue (crest was 14–16 dB, the record's 11–13).

**What matches**
- Notes, harmony, form, rhythm: every section's chords, bass line (including the 4+
  anticipation and the chorus octave drop), and drum groove follow the measurements
  and the transcriptions.
- The clean-guitar picture: the intro's spectral shape above 100 Hz tracks the record
  within a few dB (`01-intro-compare.png`). Its width (0.94 vs 0.96) and the dotted-eighth
  echo are right.
- Crest factor now matches (11.5–14 dB vs 11–14), and so does the verse/chorus dynamics
  of the arrangement: near-mono verses, a wider chorus.
- The bass weight sits in the right octave per section: the 30–60 Hz share is within
  ~2 dB in most sections (verse 2 is 4 dB short; the intro, with no bass, 10 dB hot).

**What doesn't, and why**
- **Too much 250–500 Hz everywhere (+3 to +7 dB)**, and the clean guitar's 0.5–1 kHz too
  strong in the F sections (+5 dB). Our string model is fuller in the low mids than
  Chino's SG through the Matamp; the record's guitar is thinner and darker.
- **Still 2–7 dB short at 60–120 Hz.** The record's bass stem is a big, compressed
  60–120 Hz block (share −0.3 to −1.6 dB of the bass stem); ours spreads more upward.
- **The chorus isn't dense or bright enough.** Flatness 0.27–0.31 against 0.48–0.56,
  and 5–8 dB short at 2–8 kHz. The record's chorus guitars are a wall of high-gain noise
  plus crash wash; ours stay more tonal.
- **The chorus is narrower** (0.81–0.83 vs 0.62–0.64): the record also spreads the vocal
  doubles and the keys wide, and we have no vocal; our louder, centred bass pulls the
  correlation up.
- **The intro's lowest octave** is still ~5 dB hot (our C2 rings longer than Chino's).
- **The bend's waver** reads more like one bend-and-hold than the record's 2 Hz
  shimmer between B and C (`check-renders.png` vs `guitar-top-intro.png`).

## What we can and can't recreate yet

- **Can:** the composition (all of it), the drum grooves on the recorded kit, the bass
  line and its octave drop, the arpeggio with a dotted-eighth echo and plate, bends
  (new here: `warp()` in `render.py` bends any rendered note along a pitch curve), the
  near-mono verses opening to a hard-panned chorus, the overall dynamics.
- **Partly:** the heavy chorus tone (right voicing and width, not yet dense or bright
  enough); the keys (a swelled, chorused guitar in a long plate stands in for Frank's
  pad; it gets the register and the slow attack, not a synth's timbre); the bright held
  B3 in the reprise.
- **Can't yet:** Chino's vocal (`continuo/vocal.py` isn't good enough, so no guide tone
  here); the real thinness of the clean SG/Matamp; the wall of chorus distortion (a
  high-gain amp model with denser clipping, or a fuzz in parallel, is the next thing to
  try); the vocal doubles that make the chorus wide.

## Kyle heard

(not yet)
