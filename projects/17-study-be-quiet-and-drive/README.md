# 17 · Be Quiet and Drive (Far Away) study (Deftones, 1997)

**Goal:** understand how "Be Quiet and Drive (Far Away)" (*Around the Fur*) is built:
every part, from Kyle's copy, its Demucs stems and a "drums and vocals only" file. Then
find out how much of each section our own instruments can play. The section renders
are short excerpts for private study, not a recreation of the song.

References (gitignored):
- `references/Deftones - Be Quiet And Drive.mp3`: Kyle's copy, a **3:31 edit**. The
  album version is 5:08, and this edit fades during the breakdown at about 3:20.
- `references/Deftones Be Quiet and Drive Far Away Drums Vocals Only.mp3`: 4:43. It starts
  13.6 s into the song and runs on through the album outro that the edit cuts.
- Stems:
  - `references/stems/htdemucs/` (4 stems).
  - `references/stems/htdemucs_6s/` (6 stems: adds guitar, made for this study).
  - `references/stems/htdemucs_ft/<drums vocals file>/`: `vocals` is the cleanest vocal,
    `no_vocals` the cleanest drums.

```
.venv\Scripts\python projects\17-study-be-quiet-and-drive\analyze.py tempo|levels|align|key|chords|bass|vocal|feel
.venv\Scripts\python projects\17-study-be-quiet-and-drive\voicing.py <stem> <bar> [n] [4|6] [cells] [top]  # notes with octave
.venv\Scripts\python projects\17-study-be-quiet-and-drive\drumgrid.py [bars]   # drum bands per 16th, per section or per bar
.venv\Scripts\python projects\17-study-be-quiet-and-drive\rhythm.py <stem> [4|6]   # which 16ths a part plays
.venv\Scripts\python projects\17-study-be-quiet-and-drive\production.py        # loudness, bands, width per section
.venv\Scripts\python projects\17-study-be-quiet-and-drive\tone.py              # guitar chain search against the stem
.venv\Scripts\python projects\17-study-be-quiet-and-drive\render.py [section]  # the study renders + comparisons
```

Bar numbers below are `analyze.py`'s: bar 0 starts at 0:00.6.

## Documented facts

Sources are marked **[doc]** (Wikipedia, a magazine interview) or **[fan]** (tab sites,
gear wikis, algorithmic sites).

- **[doc] Recording:**
  - Produced by Terry Date with the band, at Studio Litho, Seattle, April–June 1997.
  - Mixed by Date and Ulrich Wild (Wild also engineered), mastered by Ted Jensen.
  - The song is track 6 of *Around the Fur* (Maverick, 28 Oct 1997) and runs 5:08.
  - Second single, 6 July 1998. Peaks: US Mainstream Rock 29, UK 50. Certified 2x
    Platinum (RIAA).
  - Credited to all four members: Carpenter, Cheng, Cunningham and Moreno.
  - ([Wikipedia: album](https://en.wikipedia.org/wiki/Around_the_Fur),
    [Wikipedia: single](https://en.wikipedia.org/wiki/Be_Quiet_and_Drive_(Far_Away)))
- **[doc] Production approach:** Date deliberately went more bass-heavy than on his metal
  records, with a hip-hop-style low end and less top. Most of the material came from
  Carpenter and Cunningham playing as a three-piece.
  ([Louder: how we made Around the Fur](https://www.loudersound.com/features/deftones-how-we-made-around-the-fur))
- **[doc] Carpenter's rig on the album:**
  - Guitar: ESP signature model with Seymour Duncan JB pickups.
  - Amps: an ADA MP-1 preamp into a Marshall 9200 power amp, replacing his earlier two
    JCM800s.
  - Effects: Rocktron Intellifex for delays, plus Boss octave, reverb and Hyper Fuzz
    pedals.
  - Guitar World calls the song "swirling, shoegaze-tinged".
  - ([Guitar World, 2017](https://www.guitarworld.com/artists/stephen-carpenter-looks-back-deftones-breakthrough-album-around-fur))
  - His 2021 playthrough uses his modern 7-string rig, not the 1997 one
    ([Guitar World](https://www.guitarworld.com/news/stephen-carpenter-be-quiet-drive-playthrough)).
- **[doc] Chino plays no guitar on it.** His first guitar on a Deftones album is on
  *White Pony*
  ([Guitar World](https://www.guitarworld.com/news/deftones-chino-moreno-reveals-stef-carpenter-wasnt-too-happy-about-him-playing-guitar-on-white-pony)).
- **[doc, general] Chi Cheng:** Fender P-basses played with the fingers, Ampeg SVT-2 Pro
  heads, sometimes a SansAmp
  ([Premier Guitar](https://www.premierguitar.com/artists/in-remembrance-chi-chengs-low-end-legacy)).
  - [fan] Equipboard says a fretless P on this album
    ([Equipboard](https://equipboard.com/albums/deftones-around-the-fur)).
  - Abe Cunningham used a different snare on almost every track (Wikipedia). His 1997
    kit is undocumented.
- **[fan] Tuning: drop C#**, low to high Db Ab Db Gb Bb Eb; bass C#1 G#1 C#2 F#2.
  - Sources: the Guitar World transcription (Feb 1998) on
    [UG](https://tabs.ultimate-guitar.com/tab/deftones/be-quiet-and-drive-far-away-chords-2337043),
    [Songsterr](https://www.songsterr.com/a/wsa/deftones-be-quiet-and-drive-far-away-tab-s13996)
    and [BigBassTabs](https://www.bigbasstabs.com/deftones_bass_tabs/be_quiet_and_drive.html).
  - A few low-rated tabs say drop D, which is the same shapes a half step high.
  - **Measured: agrees.** The bass's lowest note is C#1 (34.6 Hz), and the key centre is
    Db.
- **[fan] Tempo and key:**
  - Tempo: about 93–94 bpm (Songsterr, Hooktheory, AcousticBrainz, Karaoke Version).
    Songsterr has 80 bpm for the intro.
  - Key: Db major (Hooktheory, UG), F minor (AcousticBrainz), Bb minor (Karaoke Version).
  - [Hooktheory 1](https://hooktheory.com/theorytab/view/deftones/be-quiet-and-drive-(far-away)),
    [Hooktheory 2](https://hooktheory.com/theorytab/view/deftones/be-quiet-and-drive),
    [AcousticBrainz](https://acousticbrainz.org/6b4a24ce-a2d8-499e-8dd2-3d9760d5c86b)
- **[fan] Meaning:** no direct quote from Chino found. Songfacts repeats an unconfirmed
  rumour of a Depeche Mode influence
  ([Songfacts](https://www.songfacts.com/facts/deftones/be-quiet-and-drive-far-away)).

Not reachable: Reddit threads (no results), YouTube lesson transcripts, the paywalled
LickLibrary lesson, and UG's official, bass and drum tabs.

### What the transcriptions say, against the audio

| question | sources | audio | verdict |
|---|---|---|---|
| verse chords | Db – Bbsus2 (Songsterr, Hooktheory "I – V/ii", UG) | Db / Bb, bass Db1 / Bb1 | agree |
| Db voicing | low Db open + F3 + F4, middle Db open, no 5th (Songsterr, UG) | Db3 F3 Db4 F4, F4 loudest; the Ab3 seen is the low Db's 3rd harmonic | agree |
| lead-back into Db | Bb–B hammer-on, then Ab (Songsterr, BigBassTabs) | bass: Bb, B on 16ths 3, 6, 7, then **A on beat 4, Ab on 4+** | sources miss the A (a passing note or slide) |
| chorus | intro shapes, Ab/Db: Abmaj7 – Dbmaj7, "Db Lydian V7 – I7" (Songsterr, Hooktheory) **vs** the verse riff under "far away" (UG, Heartwood) | Ab-bass bars with Db Ab G on top, then Dbmaj7, bass whole notes Ab1 / Db1 (1:27, 2:18) | Songsterr and Hooktheory are right. UG's "chorus" is our post-chorus (2:38), which is on the verse riff |
| chorus voicing | open Db string under Ab3 + G4 (UG) **vs** open top strings (Songsterr) | Db3 Ab3 Db4 G4 over Ab, Db3 Db4 F4 C5 over Db | UG's voicing |
| intro register | Ab3+G4 / Db4+C5 (Songsterr, UG) **vs** frets 12–18 over open strings (chords-and-tabs) | strongest peaks G4 Eb5 Ab5 / Db4 C5 Db5 Ab5, with a constant Ab5 on top | an octave higher than Songsterr; low-medium confidence (distortion partials) |
| breakdown | Db pedal, slid E5–F5–Gb5 (Songsterr); bass E–F–Gb | guitar Db → F5 → Gb5; bass Db Db Db F F F Gb G per eighth | close; we hear G at the top of the bass walk |
| chorus cymbal | ride (Songsterr) **vs** crash (Melodics) | cymbal band lit on every 16th, kick only on 1 | wash; can't separate ride from crash |
| drum fills | "32nd-note snare fills" (Songsterr) | 16ths on beats 3–4, kick doubling the e's and a's | 16ths (a 32nd would show as onsets between our 16ths; none do) |

## Measured

**Tempo and meter** (high confidence): 4/4, **no click**. It drifts upward:

| span | tempo (bpm) |
|---|---|
| intro (0:00) | 89 |
| verse 1 (0:35) | 91.6 |
| 1:30 | 93.8 |
| post-chorus (2:40) | 96 |
| breakdown (2:59) | about 90.6, a drop |

Bar ≈ 2.6 s. The kick on beats 1 and 3 and the snare on 2 and 4 fix the downbeat, and
the chord and bass changes agree with it.

**Structure** (boundaries high, from the stems; names follow Songsterr):

| time | bars | section | what plays |
|---|---|---|---|
| 0:00.6 | 4 + pickup | Intro | guitars alone: Abmaj7 / Dbmaj7 shimmer, dotted strum, chorus; drum fill in at 0:11 |
| 0:14.1 | 8 | Riff (band in) | the Db / Bb riff, drums and bass enter |
| 0:35.4 | 8 | Verse 1 | vocal enters on the same riff |
| 0:56.2 | 4 | Interlude | riff, no vocal (0:59–1:06) |
| 1:06.5 | 8 | Verse 2 | |
| 1:27.1 | 8 | Chorus 1 | Ab / Db maj7 shapes, bass whole notes, drums open up (kick on 1, cymbal wash) |
| 1:47.7 | 4 | Interlude | riff, no vocal |
| 1:57.9 | 8 | Verse 3 | |
| 2:18.5 | 8 | Chorus 2 | |
| 2:38.9 | 8 | Post-chorus | riff again, vocal climbs and widens (UG calls this the chorus) |
| 2:59.0 | 8+ | Breakdown | Db pedal, bass and guitar walk up F–Gb–G, kick in 3-3-2, vocal holds Eb5 |
| ~3:20 | | (edit fades) | |
| album only | ~4 + 24 | Outro | drums stop for 4 bars (vocal carries on), then a looser, busier groove under the vocal, fading near 4:30 album time (drums+vocals file only) |

The layers barely change level. The guitar stem stays at −20 ± 1 dB from 0:14 to the end.
The song's dynamics come from the arrangement, not from loud and quiet: the drum
pattern, chorus whole notes and a vocal that rises.

**Harmony** (chords high, voicings medium-high). Whole-song key estimate: Db major
(0.85), then Bb minor.
- **Intro:** Abmaj7(sus2) | Dbmaj7(sus2), one bar each.
  - The notes: Ab Bb Eb G, then Db C Bb Eb, with an Ab on top throughout.
  - The open Bb and Eb strings ring against fretted notes, giving a maj7 and a 9th with
    no 3rd.
  - In Db: **V maj7 – I maj7**. G natural over Ab is a maj7, but over Db it is the #11,
    so the colour is **Db Lydian** (Hooktheory says so too).
- **Riff / verse / interludes / post-chorus:**
  - Chords: `Db | Bbsus2 (→ B5 → Ab5)` = `I | vi(sus2)`, or in Hooktheory's reading
    `I | V/ii`.
  - The Db chord is open low Db and open middle Db with the 3rd (F) doubled on top: a
    major triad without its 5th, voiced around its 3rd. That is why it sounds bright,
    not like a power chord.
  - The Bb bar has no 3rd (Bb F C). Is it Bb minor (vi) or Bb major (V/ii)? The
    voicing doesn't say: the guitar's chroma there has D and Db about equal (0.55 and
    0.50 of F). The vocal decides. Over the Bb bars it sings C 80% of the time and Db
    11%, and never D.
  - Hold the minor reading: Bbm(add9) = **vi**, which makes the riff **I – vi** in Db
    major, with the singer holding the 9th (C) over it.
  - Over the Db bars the vocal sings Eb 58% (the 9th) and F 21% (the 3rd).
  - At the end of the Bb bar, the bass and guitar slip up to B (a chromatic neighbour),
    then walk B–A–Ab into Db. **Ab is V of Db**, approached chromatically from above.
- **Chorus:**
  - Chords: `Ab(sus4, maj7) | Dbmaj7` = **V(sus4 maj7) – Imaj7**.
  - Over the Ab bass, the guitars hold Db3 Ab3 Db4 G4: the tonic note Db rings over the
    dominant bass. It is a pedal-and-suspension sound, not a cadence.
  - The vocal adds E natural over Db, a #9 / b3 rub.
- **Breakdown:** a Db pedal. Power chords slide up `Db5 → F5 → Gb5 (→ G)` while the bass
  walks Db–F–Gb–G: I – iii – IV – #IV chromatic, a climb that never resolves.
- Everything sits on open strings. The low Db (and Ab in the chorus) rings under nearly
  every bar: **drones with add9 / maj7 colours on top.**

**Guitars** (6-stem split; medium-high):
- **Two independent takes, hard left and right, nothing in the middle.**
  - The guitar stem's L/R correlation is −0.08 in every section (−0.05 to −0.10), and
    0.04 in the intro.
  - Cross-correlating the two sides gives no peak at any lag. They are separate
    performances, not one take panned or chorused, and they match in level (L −20.3,
    R −21.0 dB).
  - The two sides are voiced alike, within 1 dB per band. This is the "wide" Kyle loves,
    in its purest form.
- **One tone, not clean plus heavy.** No clean layer shows up in any section. The
  "beauty" comes from the voicings (open strings, maj7s, 9ths) played through a
  distorted amp, not from a separate clean guitar.
  - The intro has the same distorted tone with chorus and delay, thinner: almost nothing
    below 250 Hz, and its 2–4 kHz share is the highest of the song.
- **Register:**
  - Riff: Db2 to F4.
  - Chorus: Db3–C5 over the bass.
  - Intro: high, G4–Ab5.
- **Tone:**
  - The biggest share is 2–4 kHz, then 250–800 Hz, with a scoop at 500–1 kHz and nothing
    below 70 Hz.
  - Very noise-dense (flatness 0.75): high gain, but loose, not tight-djent.
  - That fits an MP-1 preamp into a Marshall with JB pickups.
- **Rhythm:**
  - Strums lock to the kick: 1, 1a, 2, 2a, 3a, 4, 4a, with the chords ringing between.
  - The post-chorus strums more evenly (every 16th about level): more drive, same chords.
  - Intro and chorus: Songsterr's dotted-8th strum. Our onset data is flat there (ringing
    chords), so we can't confirm it.

**Bass** (high for notes; medium for rhythm):
- **Riff and verse:** Db1 a whole bar. Then Bb1 with hammer-ons to B1 (16ths 3, 6, 7),
  A1 on beat 4 and Ab1 on 4+, into Db.
  - The bass follows the guitar roots exactly, an octave and more below.
  - Onsets fall on the 8th-note offbeats (the "+"s): it re-picks between the kicks.
- **Chorus:** whole notes, Ab1 | Db1, as Songsterr has it.
- **Breakdown:** Db1 Db1 Db1 F1 F1 F1 Gb1 G1 per eighth, with a D grace note in the
  second bar.
- **Tone:** dark and round. Shares: 60–120 Hz −2.6 dB, 120–250 −5.3, 250–500 −24.5, and
  almost nothing above. Mono (correlation 0.91).
  - That is a fingered P-bass with the top rolled off (fretless or not, we can't tell).
  - Date's "hip-hop low end": weight from the bass's fundamentals and the kick, not from
    midrange grind.

**Drums** (high for the grooves; from the drums-only file):
- **Verse, riff, interludes:** a 2-bar groove, as dense with kicks as hip-hop. Snare on 2
  and 4, hats on every 16th.
  - Bar A (Db): kick on **1, 1a, 2e, 2a, 3, 3a, 4e, 4a**, i.e. `X..x.x.xX..x.x.x`.
  - Bar B (Bb): kick on **1, 1a, 3, 3e, 3a, 4e, 4a**.
  - The kick plays most of the e's and a's, the 16ths just before and after the beats,
    so the groove rolls under a slow backbeat.
  - Riff and interlude bars light the snare-crack band on every 16th (open, washy hats);
    the verses are cleaner (tighter hats).
- **Chorus:**
  - Kick on 1 (often 1e too, sometimes 3 and 3e), snare on 2 and 4 with a ghost before
    3, cymbal wash on every 16th.
  - The bottom drops out: the mix's sub share falls 4 dB against the verse.
  - The drum stem drops 3–4 dB. The chorus lifts by opening up, not by getting heavier.
- **Fills:**
  - At every 4-bar phrase end (bars 12, 20, 24, 28, 32, 40, 44, 52, 60, 64, 68), on
    beats 3–4.
  - Snare 16ths with the kick doubling the e's and a's, a crash on the next 1.
  - Songsterr's "32nds" don't show up.
- **Breakdown:** kick on 1, 1+, 2e, 3, 3+, 4e, a **3-3-2** figure in each half bar
  (`X.X..X..X.X..X..`), locked to the guitars' slides. Snare on 2 and 4, crash wash.
- **Album outro:** 4 bars without drums, then looser and busier. The kick is everywhere,
  ride wash, and it fades.

**Vocal melody** (CREPE on the clean vocal; low-medium for individual notes, medium for
the statistics; octaves checked against the known register):
- **Range:** A3–Ab4 for 90% of sung time, with extremes E3 and Bb5 (the A5 "notes" at
  0:28, 1:00 and 1:41 are likely artifacts).
- **Steps:** of 311 adjacent note pairs, 86 are repeats, 119 semitones, 45 whole tones;
  leaps are rare. This matches `projects/07-voice` (Bb3–F4).
- **Pitch content:** C 28%, Eb 24%, Bb 10%, Db 9%, F 7%, E 5% of sung time.
- **Verses:** C4–Eb4 with B3 and Bb3 below, circling C–Db–C. Held notes are **80% the
  9th above the bass**: Eb over Db, C over Bb. That is the "held 9th".
- **Chorus:**
  - A chromatic descent Eb4–D4–Db4–C4.
  - Held notes: the 5th (41%), the **maj7** (30%: C over Db, G over Ab), and **E natural
    over Db** (16%), the b3/#9 rub.
- **Post-chorus:** wider and agitated, F#3–B4 with leaps of 4ths to 6ths.
- **Breakdown:** a held **Eb5** (the 9th again, an octave up) and B4 (b7).
- **Placement:**
  - Phrase entries: **none on beat 1, 71% off the beat**. Most start mid-bar, between
    the "a" of 2 and beat 3.
  - Note starts: the "a" of the beat is the most common position (61 of 186), then on the
    beat (52), e (35) and + (38). Notes arrive a 16th early.
- **Pitch detail:**
  - Held notes sit a little sharp: median +7 cents, IQR −7 to +16.
  - Only 9% of notes start more than 0.3 semitones flat within the first 40 ms. The
    slow scoops heard in `07-voice` are slower than that window, so this doesn't rule
    them out.
- **Width:**
  - Near mono, with a little stereo reverb (correlation 0.93) in verses and choruses.
  - Drier and dead centre in the post-chorus (0.98) and breakdown (1.00).
  - Only the interlude at 1:48 has a wide, quiet vocal sound (0.47).

**Production** (medium-high: what makes it sound this way):
1. **The guitar wall is stereo, not mono.** Two full-range distorted takes, one per side,
   fill the stereo field with nothing shared. Mix correlation is 0.4–0.5. Everything else
   (bass 0.91, drums 0.86, vocal 0.93) sits in the middle, in the hole the guitars leave.
2. **The presence band carries it.**
   - 2–6 kHz is the mix's largest share in the intro and nearly ties the lows
     elsewhere. Section shares: sub −10 to −15, low −5 to −8, low-mid −7 to −8, mid −4
     to −8, presence −5.4 to −7.3, air −17 to −19 dB.
   - That bright, fizzy distortion over a round, dark bass is the "shoegaze swirl over a
     hip-hop bottom".
3. **Open strings and drones.** Low Db (and Ab) ring under almost everything. Distortion
   on a drone plus maj7 / 9th colours makes the "swirl": intermodulation between close
   intervals (C against Db, G against Ab) beats and shimmers.
4. **Dynamics by arrangement, not level.**
   - Every section is −12 to −13 LUFS (intro −18) with a crest of 13–14 dB: compressed
     but not crushed, typical of 1997.
   - The chorus is no louder than the verse. It differs by removing the kick density and
     the bass motion.
5. **Played, not gridded.** No click, tempo rising 89 → 96 bpm across the song, and a
   vocal that enters between beats.

## Study renders

Six sections, 4 bars each, at each section's measured tempo, in song order. Our
instruments:
- the recorded kit;
- guitars (`render_notes` on a drop-C# six-string, the `continuo.guitar` string model,
  overdrive into amp into 4x12, tuned in `tone.py`), two takes hard L/R;
- a P-bass into an SVT-style tube amp.

No vocals. Renders go to `renders/17-study-be-quiet-and-drive/`, loudness-matched at
−14 LUFS.

| file | section (record bars) | what |
|---|---|---|
| `01-intro.wav` | Intro (0–3) | Abmaj7sus2 / Dbmaj7 shimmer in the measured high register, dotted strum, chorus + dotted-8th delay + room |
| `02-riff.wav` | Riff, band in (5–8) | Db / Bbsus2 riff, B5 slip and Ab5 lead-back, open washy hats, the 2-bar kick groove, phrase fill |
| `03-verse.wav` | Verse 1 (17–20) | same riff and groove with tighter 16th hats: what sits under the voice |
| `04-chorus.wav` | Chorus 1 (37–40) | Abmaj7sus4 / Dbmaj7 over open Ab and Db, bass whole notes, kick on 1, cymbal wash |
| `05-post-chorus.wav` | Post-chorus (61–64) | the riff strummed in even 16ths, hotter, at 95 bpm |
| `06-breakdown.wav` | Breakdown (69–72) | Db pedal, F5 → Gb5 slides with the bass walking Db–F–Gb–G, 3-3-2 kick, crash 8ths |
| `03-verse-guitars-alone.wav`, `03-verse-bass-alone.wav` | | the verse parts on their own |
| `NN-*-compare.png`, `03-verse-guitar-compare.png`, `03-verse-bass-compare.png`, `tone-search.png` | | long-term spectra against the record |

### Measured against the record (same bars, 6 stems summed, vocals excluded)

Band shares in dB of the total; crest in dB; "dyn" is the spread of 50 ms levels;
flatness is 0–1, where 1 is noise. S/M is side over mid in dB (how wide).

| | 30-60 | 60-120 | 120-250 | 250-500 | 0.5-1k | 1-2k | 2-4k | 4-8k | crest | dyn | flat | S/M |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| record intro | -45.6 | -34.1 | -31.7 | -24.2 | -14.9 | -7.6 | -2.0 | -7.9 | 13.8 | 8.2 | 0.60 | -0.2 |
| 01-intro | (cut) | (cut) | -31.7 | -21.8 | -14.5 | -8.4 | -1.6 | -9.4 | 17.0 | 3.7 | 0.42 | 0.0 |
| record riff | -10.0 | -5.2 | -7.4 | -11.9 | -13.6 | -12.0 | -7.2 | -13.0 | 16.0 | 1.4 | 0.82 | -3.4 |
| 02-riff | -9.6 | -5.5 | -8.6 | -10.7 | -12.7 | -12.4 | -6.3 | -13.8 | 18.0 | 2.9 | 0.65 | -3.5 |
| record verse | -9.7 | -4.5 | -7.5 | -11.5 | -15.2 | -12.9 | -7.8 | -14.3 | 15.4 | 1.6 | 0.84 | -3.5 |
| 03-verse | -9.6 | -5.4 | -8.6 | -10.7 | -12.7 | -12.4 | -6.4 | -14.2 | 18.3 | 2.8 | 0.65 | -3.7 |
| record chorus | -12.6 | -6.1 | -6.4 | -13.6 | -14.4 | -11.0 | -6.0 | -12.5 | 15.6 | 1.4 | 0.78 | -2.9 |
| 04-chorus | -13.6 | -6.5 | -8.1 | -9.9 | -12.2 | -11.3 | -5.5 | -12.6 | 18.7 | 2.7 | 0.67 | -2.8 |
| record post-chorus | -10.3 | -4.8 | -7.3 | -12.7 | -14.6 | -12.7 | -7.0 | -12.6 | 15.9 | 1.5 | 0.80 | -3.5 |
| 05-post-chorus | -9.7 | -5.3 | -8.8 | -11.2 | -13.1 | -12.2 | -6.2 | -13.5 | 18.4 | 2.6 | 0.66 | -3.6 |
| record breakdown | -12.3 | -5.6 | -7.7 | -11.7 | -13.1 | -11.5 | -6.4 | -11.0 | 15.9 | 2.0 | 0.87 | -3.2 |
| 06-breakdown | -10.6 | -4.3 | -8.6 | -10.2 | -14.3 | -12.9 | -7.3 | -14.7 | 17.9 | 2.8 | 0.62 | -3.8 |

Verse parts against their stems:

| | 30-60 | 60-120 | 120-250 | 250-500 | 0.5-1k | 1-2k | 2-4k | 4-8k | flat |
|---|---|---|---|---|---|---|---|---|---|
| guitar stem | -43.2 | -17.2 | -10.3 | -7.6 | -12.3 | -8.7 | -3.2 | -13.5 | 0.75 |
| our two guitars | -41.3 | -17.1 | -11.0 | -10.5 | -11.3 | -9.2 | -2.7 | -10.7 | 0.58 |
| bass stem | -8.3 | -2.6 | -5.3 | -24.5 | -35.6 | -38.8 | -43.3 | -55.7 | 0.37 |
| our Chi bass | -6.4 | -1.9 | -8.9 | -23.1 | -36.8 | -46.1 | -70.2 | (none) | 0.00 |

**What matches:**
- **Band balance:** within about 1–2 dB in most bands of every section. The main misses
  are 1.2–2.5 dB too much at 250 Hz–1 kHz in the band sections (3.7 dB at 250–500 in
  the chorus), and the breakdown's 4–8 kHz, which is 3.7 dB short.
- **Width:** side/mid within 0.6 dB of the record in every section. Our guitars'
  L/R correlation is 0.00 against the stem's −0.06 to −0.09.
- **Guitar tone:** within 3 dB of the stem in every band. The bass below 500 Hz is
  within 2–4 dB.
- The first pass had guitars 12 dB too heavy at 0.5–1 kHz and 6–15 dB short above
  2 kHz, and a bass with 12–20 dB too much above 250 Hz. Those were fixed by measuring
  (`tone.py`, `chi_bass`).

**What doesn't:**
- **Density:** our crest is 17–19 dB against 15.5–16, and our short-term level spread
  2.6–2.9 dB against 1.4–2.0. The record is denser and more even, mostly the drums: our
  kit's transients stick out of a bus that only glues lightly. The next move is drum-bus
  compression, parallel or with a slow attack, before the mix bus.
- **Noise:** our flatness is 0.62–0.67 against 0.78–0.87. The record's top is noisier:
  cymbal wash plus denser distortion. Our guitars alone are 0.58 against the stem's 0.75.
- **The bass's top:** nothing above 1 kHz, where the stem has finger and string noise
  at −39 to −56 dB. Our string model has no finger noise.
- The record breathes in tempo. Each render is locked to its section's average.

## What we can and can't recreate yet

**Can** (the measurements back these up):
- The harmony and voicings: open-string drones with maj7 and 9th colours, the Db / Bbsus2
  riff with its B5 slip and Ab5 lead-back, the Ab-over-Db chorus suspension, and the
  breakdown climb.
- Two-take hard-L/R guitar width, matched to the record's side/mid within 0.6 dB.
- A guitar tone with the record's spectral shape, and a dark, round P-bass bottom.
- Abe's 2-bar 16th-kick verse groove, the open chorus, the 3-3-2 breakdown kick, and
  phrase-end fills.
- Each section at its own measured tempo.

**Can't yet:**
- **The vocal.** It is the song's most distinctive part, and none of it is in the
  renders: the held 9ths (80% of held verse notes), entries that never land on beat 1,
  notes arriving a 16th early, the E-natural rub in the chorus and the Eb5 cry in the
  breakdown. `continuo/vocal.py` can't sing this convincingly (see `docs/status.md`).
  A sine or clean-guitar guide tone could carry the line for study if Kyle wants it.
- **Guitar techniques the string model lacks:**
  - the whole-step bends in the interludes (Songsterr);
  - the intro's last-16th slides;
  - natural harmonics in the breakdown;
  - pick scrapes;
  - real slides: the breakdown's F5 → Gb5 is re-struck, not slid.
- **The intro's exact register and part.** The tabs disagree, and our measurement sits
  an octave above Songsterr's. Medium-low confidence.
- **Cymbal detail.** The ride is too slow to render over many bars (see the Survival
  study), so the chorus uses crash and open hat. Abe's ghost notes, flams (Melodics) and
  the outro's looser groove are simplified or absent.
- **Density and noise:** drum-bus compression and noisier cymbals, the two measured gaps
  above.
- **The album outro.** Kyle's copy is a 3:31 edit. The drums+vocals file shows the
  outro's shape (4 bars without drums, then a looser groove under the vocal, a fade near
  4:30), but we have no guitars or bass for it, so it isn't rendered.
- **Tempo drift within a section** (89 → 96 bpm across the song).

## Kyle heard

(not yet)
