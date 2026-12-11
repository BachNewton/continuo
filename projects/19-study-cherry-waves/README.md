# 19 · Cherry Waves study (Deftones, 2006)

**Goal:** study Deftones' "Cherry Waves" (*Saturday Night Wrist*, track 4, 5:17) from the
only copy we have, Kyle's isolated vocal, `references/Deftones Cherry Waves Vocals
Only.mp3` (no full mix, so nothing of the band can be measured). The vocal is studied in
full. Harmony, tuning and parts come from other people's transcriptions, reconciled with
the vocal. Then 8-bar excerpts of the bed are played by our instruments with the real
vocal on top: private study renders, never committed.

```
.venv\Scripts\python projects\19-study-cherry-waves\vocal_track.py     # CREPE once, cached (renders/.../crepe.npz)
.venv\Scripts\python projects\19-study-cherry-waves\analyze.py contour|notes|delivery|space|harmony|tempo|all
.venv\Scripts\python projects\19-study-cherry-waves\render.py grid|a|b|c|v|all
```

Confidence labels: **high** = measured and agreeing with independent sources; **medium** =
one good measurement or several agreeing sources; **low** = a guess or a cue that could
mean something else. *Inferred* marks harmony read from the melody.

## Sources, and how far to trust them

| source | what it gives | trust |
|---|---|---|
| [Songsterr, full transcription](https://www.songsterr.com/a/wsa/deftones-cherry-waves-tab-s29220t2) (and [bass track](https://www.songsterr.com/a/wsa/deftones-cherry-waves-bass-tab-s29220)) | 124 bpm, 4/4; form with bar numbers; track list with players, instruments and tunings; a vocal track | community transcription, the most detailed; checked against our vocal (below) |
| [Premier Guitar, Carpenter interview (2016)](https://www.premierguitar.com/artists/deftones-a-little-darkness?page=2) | on *Saturday Night Wrist* he "drop-tuned the bottom string down to F#" (7-string) | press, high, but album-wide, not this song |
| [TuneLit](https://tunelit.com/bands/deftones/saturday-night-wrist/cherry-waves/) | 7-string drop F# (F# C# F# B E G# C#) for Carpenter, drop D for Chino's part and the bass; measured the CD at concert pitch, about 1-2 cents sharp | measured by the site, medium-high |
| [Hooktheory TheoryTab](https://www.hooktheory.com/theorytab/view/deftones/cherry-waves) | A major, 120 bpm; verse Asus2, E/B, C#7/B, G7/B (twice); pre-chorus/chorus A, then D, D/F#, B three times | one analyst, medium |
| [Ultimate Guitar chords, top version (137 ratings)](https://tabs.ultimate-guitar.com/tab/deftones/cherry-waves-chords-841811) | standard tuning, four chords: A, "A#2" (its shape is an A with F on top: A to A(b6)), D, Bm. Verse A to A(b6); chorus D and Bm alternating | popular fan chart, medium for the chord roots |
| [Ultimate Guitar tab, ver 5 (16 ratings)](https://tabs.ultimate-guitar.com/tab/deftones/cherry-waves-tabs-578946) | drop C. Verse: two clean parts, a high B ringing against E then F in eighths, and sparse E, B, F, C# notes; "a little delay". Pre-chorus: A5 for 8 bars. Chorus: D5 two bars, B5 two bars, a bend before the change. Bridge: E5 E5 E5 E5 D5, then F5 with G and B added; later big Asus2 and A(add9) chords | fan tab, medium-low; its concert pitches match the other sources |
| [Ultimate Guitar bass tab, ver 2](https://tabs.ultimate-guitar.com/tab/deftones/cherry-waves-bass-498592) | drop D, with timestamps (pre-chorus 0:46, chorus 1:02, verse II 1:40, pre-chorus 2:11, chorus 2:27, bridge 2:57, chorus 3:28). Verse: A pedal with E, G#-A and a B-to-D slide. Chorus: D in eighths for two bars, B for two, a slide up to E or a drop to A. Bridge: E E E D F, then E with a slide to the B above | fan tab, medium; every timestamp lands on a vocal boundary |
| [Cifra Club](https://www.cifraclub.com/deftones/cherry-waves/smjzsj.html) | drop C. Says the intro/verse figure is Frank Delgado's part, transcribed for guitar, "heavy echo/delay"; same E/B/F/C# pitches. Pre-chorus Asus2 (A E B E) for 8 bars. Chorus D5 then **A5** | fan tab, medium-low; the A5 disagrees with every other source |
| [karaoke-version](https://www.karaoke-version.com/custombackingtrack/deftones/cherry-waves.html), [SongBPM](https://songbpm.com/@deftones/cherry-waves) | A; "variable, ~62 bpm" / 124 bpm, 4/4, 5:18 | re-recording seller / algorithm, low-medium |
| [Wikipedia, *Saturday Night Wrist*](https://en.wikipedia.org/wiki/Saturday_Night_Wrist) | produced by Bob Ezrin and Deftones; Shaun Lopez vocal production; mixed by Ryan Williams; mastered by Howie Weinberg; Chino on second guitar; Frank Delgado keyboards and samples; released 31 Oct 2006 (Maverick); not a single | encyclopedic, high |
| [Revolver](https://www.revolvermag.com/node/25971), [Stereogum](https://stereogum.com/2238512/chino-moreno-deftones-crosses-team-sleep/interviews/weve-got-a-file-on-you) | Chino wrote and recorded the vocals late, at night at Shaun Lopez's home studio; Lopez "produced some Deftones stuff" | press, high for the album, nothing song-specific |
| [PopMatters review](https://popmatters.com/deftones-saturday-night-wrist-2495732151.html) | the band's deepest move into shoegaze; languid guitars, soft vocal opening, the hook wins | press, a description, not facts |
| [Rocksmith+ news](https://www.ubisoft.com/en-us/game/rocksmith/plus/news-updates/5oLRR6JiV9pDLxzsj3CiZP/deftones-on-rocksmith-saturday-night-wrist-songs-october-2026) | official bass, lead and rhythm arrangements exist | the best check we couldn't read; the official UG tab is paywalled too |

Not found: any interview about this song's parts, a drum transcription or drum
breakdown, or a rig rundown for this song. [Songfacts](https://www.songfacts.com/facts/deftones/cherry-waves)
says Carpenter wrote it with Chino while playing drums himself, but we couldn't find
the interview it cites (low).

## Reconciled facts

**Tempo and grid** (high): **124 bpm, 4/4, steady.** Songsterr says 124. Independently,
a sweep of the vocal's syllable onsets from 118 to 130 bpm peaks sharply at 124.0 (0.065
against at most 0.05 elsewhere). The beat phase is the same in the first and second half
of the song (within 10 ms), so the tempo doesn't drift: a click or a very steady band.
Bar 1 is at 0.0 s in our file, and Songsterr's bar 9 (15.48 s) is where the vocal enters
(15.40 s, a pickup). karaoke-version's "~62" is the same tempo counted in half time;
Hooktheory's 120 is slightly off.

**Form** (high for the boundaries; Songsterr's names, bar n starts at (n-1) × 1.935 s):

| bars | time | section | the vocal (measured) |
|---|---|---|---|
| 1-8 | 0:00 | intro | silent |
| 9-24 | 0:15.5 | verse I | low (median A3, D3-G#4), two halves: 0:15.4-0:29.0 and 0:29.8-0:44.3 |
| 25-32 | 0:46.5 | pre-chorus I | the highest, loudest, brightest part: median F#4, C#4 then the leap to B4, held 2.8 s at 0:50.6 (the longest note in the song) |
| 33-44 | 1:01.9 | chorus I | hangs on C#4 (7-12 s of it per chorus), falls to F#3-A3 and climbs back |
| 45-52 | 1:25.2 | break | a whisper layer only, 1:26-1:40: -25 dB, nothing above ~2 kHz, very wide |
| 53-68 | 1:40.6 | verse II | like verse I, now doubled (below) |
| 69-76 | 2:11.6 | pre-chorus II | |
| 77-92 | 2:27.1 | chorus II | |
| 93-108 | 2:58.1 | bridge | the "wave" calls, centred on A3 (to 3:14.7); then no vocal 3:14.8-3:25.7 |
| 109-130 | 3:29.0 | chorus III | from a pickup at 3:25.7; the climax, same C#4 centre |
| 131-162 | 4:11.6 | outro | four long phrases on B3, A3 and C#4, to 4:39.6; then 37 s with no vocal |

The UG bass tab's timestamps (0:46, 1:02, 1:40, 2:11, 2:27, 2:57, 3:28) agree with these
within a second.

**Tuning** (high for concert pitch, medium per instrument): concert A440, not tuned down.
Our held notes sit at a median +3 cents from equal temperament (IQR -2 to +6); TuneLit
measured the CD 1-2 cents sharp. Per instrument (Songsterr and TuneLit agree; Carpenter's
quote supports it): **Carpenter, ESP 7-string in drop F#** (F#1 C#2 F#2 B2 E3 G#3 C#4:
C#-standard six strings plus a low F#). **Chino, Stratocaster in drop D. Chi Cheng, P-bass
in drop D.** Frank Delgado plays a pad on a Yamaha RS7000. The drop-C and standard-tuning
fan tabs are transpositions: their frets land on the same concert pitches (A5, D5, B5, E5).

**Key** (medium-high): **A major.** The bass roots are A (verse, pre-chorus), D and B
(chorus), E (bridge). A melody-only key estimate says C# minor (0.72), but only because the
melody dwells on C#, which is the third of A. With the roots, it is A major.

## The vocal, measured

Pitch from CREPE (`continuo/pitch.py`), gated on loudness only: it's an isolated vocal, so
every audible frame is his voice. Sung on 72% of frames.

**Octave check** (high): CREPE jumped an octave on 3.0 s of the take. 1.9 s of that is
folded back when the spectrum confirms it (`analyze.corrected`: a partial at half or 1.5
times the reported f0 means the reading is an octave high). Example: at 0:55.5 CREPE says
G#5, but the harmonics are 415 Hz apart, so it's G#4. Still flagged and excluded from
claims: 1:37.3 (A5, the whisper), 1:59.6, 2:59.2 (B2), 4:18.5, 4:36.6. Two brief C#5 peaks
(0:57.4, 3:14.6) are octave-ambiguous; the folding read them as C#4. Treat them as
uncertain.

**Range and register** (high): a core of **F#3-A4** (p5-p95 by time), with brief dips to
C#3/D3 and peaks to B4 (C#5 uncertain). That's narrow, a low baritone singing in his
middle. The register moves by section:

- **Verses** sit low (median A3, D3-G#4).
- **Pre-choruses** are the top of the song: median F#4, B4 and C#4 held, G#4.
- **Choruses** come back down and centre on C#4 (F#3-A4).
- **The bridge** is on A3.
- **The outro** is on B3/A3/C#4.

There's no falsetto and no high belting.

**Contour and intervals** (high): mostly repeated notes and small steps. Between
consecutive notes: 44% repeats, 31% steps of 1-2 semitones, 18% thirds, 4% fourths or
fifths, 4% larger. Semitones are common in both directions (-1: 34 times, +1: 26). The
**falling minor third** is the commonest leap (27 times against 18 rising). Large leaps are
rare and mark the hooks: C#4 to B4 (a minor seventh) into the pre-chorus.

The verse line circles chromatic neighbours: G, G#, F and F# around A3. Its line-ends climb
to a held G#4 (2.0 s at 0:41.8, 1.7 s at 1:51.5).

**Harmony from the melody** (*inferred*, medium). We assumed the tabs' chord timing (chorus:
D for two bars, B for two) and asked which melody notes sit over which chord, by held time:

- **Over the verse's A pedal:** G# 11.1 s, F# 5.6, B 5.2, A 4.7. He sits on the **major
  seventh (G#)**, with the sixth and ninth: an Amaj7/6/9 colour.
- **Over the pre-chorus A:** B 7.4, C# 5.0, G# 3.7. The **ninth** leads: Asus2/Amaj9, as
  the tabs' Asus2 voicing says.
- **Over the chorus D:** C# 20.1 s, then A 3.0, F# 2.8. He holds the **major seventh of D**
  (Dmaj7). That held C# is the chorus's colour, and it's in the voice, not the guitars
  (the guitars play D5).
- **Over the chorus B:** C# 6.1, B 4.5, F# 4.2, **D 3.5, D# 0.0.** The B chord is
  **minor** (Bm add9). That agrees with the UG chords and bass tab and disagrees with
  Hooktheory's B major. The second chord is B, not Cifra's A: B and F# over it.
- **The verse's moving voice:** in the tabs it goes E to F to G over a B drone. Hooktheory
  hears that as E/B, C#7/B, G7/B. The vocal's G# fits E/B and C#7/B. His F# against the
  figure's F is a semitone rub if both are right. Low confidence on whether they coincide.

**Note shapes** (medium):

- **Onsets:** notes are joined by slow glides, not steps. Between notes 2 or more semitones
  apart, the glide takes a median **220 ms** (IQR 140-295 ms), nearly two sixteenths at 124
  bpm. Of the notes with a glide visible before them, 32% come from below (scoops), 26%
  from above and 42% start on pitch. So scoops are a habit, but not the rule.
- **Endings:** notes that don't run straight into the next one fall 38% of the time, rise
  25% and stay level 37%. Inside phrases he often drops below a held note and comes back
  up, a dip of a third to a fifth (C#4 to F3/E3 at 3:31, B3 to A3 at 3:47).
- **Sag:** long held C#4s **sag flat** as they go on. Over the held note the drift is -25
  to -75 cents (2:12.0: -49 c; 2:51.7: -75 c; 2:43.9: -36 c; 4:03.3: -24 c). That's the
  "bent out of tune" quality: the pitch is let go, not held up.

**Vibrato** (high): almost none. Held notes (67 of at least 0.6 s) have a median
half-extent of **7 cents** (p90 10 c). None reaches 25 c; a classical vibrato is 50-100 c.
What wobble there is runs at 4-6 Hz. This matches what Kyle hears. The life in held notes
comes from the sag and the doubling, not from vibrato.

**Delivery** (medium). Breathy, full and strained by frame features: periodicity, level,
noise flatness at 2-8 kHz.

- **The whole take:** 79% full, 18% breathy, 3% "strained".
- **Verses:** 5-6 dB under the loudest, breathy 24-26% of the time, darker (-15 to -16 dB
  share above 4 kHz, centroid about 1.5 kHz).
- **Pre-choruses:** the peak: -2.2 dB re the take, brightest (-11 dB above 4 kHz, centroid
  1.8-1.9 kHz). This is where he pushes, high and open.
- **Choruses:** nearly as loud (-2.5 to -3.3 dB), the fullest (87-89% full, breathy only
  7-9%), a little darker than the pre-choruses.
- **Bridge and outro:** back down (-5.8 and -9.1 dB), breathy 26-27%.
- **No screaming anywhere.** The "strained" moments are all 0.25-0.4 s, at the bottom of
  dips (F#3, B3). In the spectrogram they are sibilants plus a creaky, fry-like low note
  (2:31, 3:31), not screams.
- **The break (1:26-1:40):** whisper-level, low-passed and very wide.
- **Overall:** controlled, sustained, mid-voice singing that swells into the choruses.

**Doubling and harmonies** (medium-low):

- **Unison double.** The first half is a single voice; **from verse II on the lead is
  doubled.** Two voices on one pitch beat, so a held note's harmonic levels wobble. The
  wobble is 1-2.5 dB in verse I, pre-chorus I and chorus I (one steady voice) and 4-8 dB
  from verse II to the outro (chorus II 7.4, chorus III 6.9, outro 7.9). The harmonic peaks
  also widen, from 21-30 cents to 30-43.
- **Harmony lines.** No consistent one. The second-pitch search finds only short
  candidates, mostly the previous note's reverb ringing a step or third under the new one
  (the outro's A3 under B3), plus artifacts at a fifth below.

**Reverb and delay** (low-medium):

- **The stem is gated.** It drops to digital silence at phrase ends (0:29.7, 3:14.8,
  4:39.6), so tails are cut.
- **The reverb.** Where they show, the voice decays 30-50 dB/s (RT60 about 1.2-2 s), and
  the pitch rings on after he stops (an F4 hanging at 0:28.8-0:29.7 and 0:44): a medium-long
  plate or hall.
- **A delay?** The onset envelope repeats at 0.48-0.50 s, exactly one beat. That could be
  a quarter-note delay or just the rhythm; we can't separate them without the dry vocal.
- **Width.** The verses are wider (side -18 dB re mid) than everything else (-22 to -23
  dB), so there is more stereo effect on the quiet parts. The break is almost all side (-4 dB,
  L-R correlation 0.46).

Files: `contour-*.png` (one per section: pitch, notes, level), `delivery.png`, `tails.png`,
`zoom-spots.png` (the octave error and two "strain" spots), `level-overview.png`,
`spectrogram-overview.png`, and the printed numbers in `notes.txt`, `delivery.txt` and
`space-harmony.txt`, all in `renders/19-study-cherry-waves/`. The analysis uses
Songsterr's sections, each opened 0.8 s early so pickups count with the section they lead
into.

## Study renders

All in `renders/19-study-cherry-waves/` (gitignored). These are private: they contain the
reference vocal. Each is 8 bars at 124 bpm, starting 0.25 s before bar 1, plus 2 s of ring.
The bed and the vocal are cut at the same bars, matched in loudness and lightly
bus-compressed. Every file is level-matched (RMS -20 dBFS, about -18 LUFS).

| file | bars | what |
|---|---|---|
| `a-verse-halftime+vocal.wav` / `-bed` | 9-16 (0:15.5) | the clean figure (high B against E, E, F, F, E, E, F, G, one per bar, in eighths) with dotted-eighth echo, chorus and room; Chino's sparse E4/B4/C#4; an Asus2 pad (Delgado stand-in); P-bass line on the A pedal (E, G#-A, up to B/D); drums in **half time** (snare on 3: the "62 bpm" feel) |
| `a-verse-backbeat+vocal.wav` / `-bed` | 9-16 | the same with the snare on 2 and 4: pick the feel |
| `b-prechorus-chorus-fuzzwall+vocal.wav` / `-bed` | 29-36 (0:54.2) | 4 bars of A5 struck in quarters (four on the floor), then the chorus: D5 two bars, B5 two bars in ringing eighths, double-tracked hard left/right, **fuzz into amp** (combo b, `projects/03-djent/combos.py`); bass A1, then D2, then B1 lifting to E2; pad Asus2, D, Bm; open hats and crash in the chorus |
| `b-prechorus-chorus-djentwall+vocal.wav` / `-bed` | 29-36 | the same with the tighter **djent chain**: pick the wall |
| `c-bridge+vocal.wav` / `-bed` | 93-100 (2:58.1) | the bridge riff: E5 x4, D5, then a bar of F5 with a clean G and B above it (F Lydian, #11); bass E E E D, F; the "wave" calls on top |
| `vocal-*.wav` | | the vocal alone for each excerpt |

The pre-chorus in excerpt b holds B4 for 2.8 s over A5: the ninth over the tonic, at full
voice. The chorus's held C#4 sits over D5: the major seventh.

Kit: the recorded kit (`continuo/kit.py`). Bass: `continuo/wolstenholme.py` set mostly clean
(dirty 0.15-0.5), mono below 150 Hz. Clean guitar: `render_notes` with `continuo/space.py`
(chorus, room) and `continuo/mix.py` (echo, plate). Heavy guitar: `render_take` with
`POWER_CHORD` and the `combos.py` / `djent_chain` amps. Bus: glue, then a low-shelf cut,
upper-mid and air lift, and a soft clip. Without that bus the first renders measured dark
(85% rolloff at 500-650 Hz) and spiky (crest 19-22 dB); with it, rolloff is 660-1100 Hz
and crest 13-14 dB. The beds are still dark and bass-led, and there is no record to
measure that against.

## What we can and can't recreate yet

Can:

- The grid, form and harmony, and the vocal's place in it, with confidence.
- The verse's clean, echoing figure.
- The power-chord walls with double-tracked width.
- A clean P-bass-like line.
- The recorded kit.
- Real stereo width: hard-panned doubles, ping-pong echo, a mono low end.

Can't, or only roughly:

- **The drums are guessed.** No transcription of Abe's parts exists in our sources, so
  the grooves are placeholders (two verse feels to choose from).
- **Carpenter's 7-string tone.** Our guitar model is a 4-string drop-C frame, so the low
  F# string and his exact voicings (e.g. the sus2 shapes on the low strings) are
  approximated. The B5 sits an octave higher than it would on the 7-string; the bass
  carries the low B.
- **Delgado's pad and samples are unknown.** A swelled, chorused guitar stands in.
- **The record's production can't be measured.** We have no mix spectrum, loudness, width
  or reverb to compare against, so the bus is a guess. This is the gap the Survival study
  could close and this one can't.
- **Rhythmic detail of the parts.** Fan tabs disagree on eighths vs quarters, and on where
  the bends fall.

**A full-mix copy of the song would make this a complete study**, as for Survival. Demucs
stems would give:

- the drum grid per section, measured;
- the bass notes and tone;
- the guitars' chords, which would settle B vs Bm and the verse's E/F/G against the vocal;
- the long-term spectrum and loudness to match our bed against;
- the vocal's reverb and delay, by comparing the mix to this stem.

## Kyle heard

(not yet)
