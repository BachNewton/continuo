# 27 · Music for how-to videos (a commission)

## The brief
- **Length:** about 2 minutes, with an ending that runs smoothly back into the beginning,
  so it can repeat.
- **Style:** instrumental, warm, unhurried, a little old-fashioned. Piano, acoustic guitar
  or soft strings.
- **Under a voice:** no strong tune, sudden loud parts or heavy drums.
- **If possible:** a 3–4 s opening and a 6–8 s ending in the same style.
- **More words from the client:** major key, inspirational, forward-looking, hopeful,
  memories, kids, generations, ambient spaces.

**Kyle's direction:**
- **Any length.** "I'd rather do whatever length we want, and she can cut it down to whatever she likes inside of it. I'll
  make this piece for me, and she can sample it." So sections should cut out cleanly.
- Simple, beautiful and delightful without distracting. He wants to experiment.
- The look is 1970s sci-fi, but it feels early 20th century to him.
- Ideas to play with: Rachmaninoff, Gershwin, Philip Glass, Debussy preludes, Chopin, lo-fi.
- Not tied to major: any tonality with the right vibe.
- Instruments to try: piano, acoustic or classical guitar, harp, pitched percussion.

## Step 1: five sketches
`.venv\Scripts\python projects\27-howto-music\sketches.py [name ...]` renders to
`renders/27-howto-music/`, about 12 s each. Each is one idea over eight bars, then the
first chord again, so the turn back to the beginning can be heard. None has a tune.

| sketch | idea | harmony |
|---|---|---|
| 1-handed-down | one broken-chord pattern, tilted 3+3+2; the piano hands it to the harp halfway (generations) | E♭, a voice or two moving per bar; one A♭ minor for nostalgia |
| 2-parlour | lazy swung piano chords, with one half-step slide as a wink | F, the bass climbing chromatically (I – ♯i°7 – ii – V) |
| 3-cradle | a rocking left hand, a cello on the inner voice | D♭, the fifth creeping up and back (5 – ♯5 – 6 – ♭6) |
| 4-orbit | an old upright on worn tape, a music-box glockenspiel, quiet strings | C lydian (D over C), then F lydian |
| 5-horizon | chords sliding in parallel over long low notes, the harp climbing in the gaps | G, then ♭VI – ♭VII – I, which lifts without a dominant |

**Checked without listening:**
- No half steps or minor ninths ring together.
- 1–4 kHz, where consonants live, holds about 2–3% of the energy.
- All are at −20 LUFS. The biggest rise between neighbouring seconds is about 7 dB
  (horizon); the rest are 4 to 5 dB.

### The progressions alone
Kyle: "All I want is chord progressions with the leading voice and the bass voice.
Simplified so I can just see the chord movement."

`chords.py` reduces each sketch to one bass note and one block chord, with the chord's top
note as the leading voice, named and numbered. They show in the Score window as
`<sketch>-chords`. Checked against the sketches: same basses, and no note the sketch
doesn't play.

## Step 2: the guitar
"Handed down" with the pattern in different hands. Notes, tempo and loudness are the same
in all three, so only the instruments differ.

| version | bars 1–4 | bars 5–8 |
|---|---|---|
| 1-handed-down | piano | harp |
| 1b-piano-to-guitar | piano | guitar |
| 1c-guitar-to-harp | guitar, over held piano chords | harp |

**What Kyle heard:** "The guitar sounds too plucky, like the strings are getting plucked
with too much velocity. I was hoping for something softer."
- **Why:** each note was recorded at one firm strength, so playing it quieter keeps the
  shape of a hard pluck. The start's high end (above 1 kHz) stands 7 dB over the ring's;
  on the harp it is 6 dB, and on the piano 3 dB.
- **Direction:** leave recordings as they are, and find a guitar that was played softly.
  It doesn't have to be classical.

Two versions with Meta's finger-played nylon guitar, recordings untouched:

| version | guitar against the piano |
|---|---|
| 1d-piano-to-soft-guitar | 2 LU below, the same mix as 1b |
| 1e-soft-guitar-further-back | 7 LU below |

Its attack measures about as soft as the first guitar's (centre 269 Hz against 261; the
picked layers are 391 and 685). So the pluckiness may be the writing: exposed, even eighths
that fall about 15 dB in their first second.

**What Kyle heard:** "It sounds like fingernails plucking a classical guitar. That's not the
aesthetic I'm looking for. I'm imagining an acoustic guitar with bare fingers plucking the
strings." So: a steel-string acoustic and fingertips, not a classical guitar.

Three steel strings on the same pattern, with the guitar playing it from the first bar over
held piano chords: steel-A-crafter, steel-B-mdm and steel-C-modern.

**What Kyle heard:** "I need to hear a better showcase of the guitar. It shouldn't be mixed in
with the already created piece."

So `guitars.py` plays each one alone, the same 37 seconds: open strings, fingerpicking,
brushed chords, a little tune (guitar-A-crafter, guitar-B-mdm, guitar-C-modern). Show any
new instrument this way first.

**What Kyle heard:** guitar-C-modern was "comically out of tune". Its softest recordings are
at fault: every take of the G string sags 25 cents flat within half a second, and one low F
has a wrong note ringing under it. The guitar now plays its middle layer (worst note 6 cents
off). Check tuning through the whole length of a note, on every note a piece uses, not just
at its start.

Kyle would take a clean electric too, in the direction of Weird Fishes' arpeggios: see
`projects/06-weird-fishes`.

## What Kyle heard
**First render:** "Why does the rhythm feel so sloppy? Like it's playing drunk. The tempo
of the harp feels like it's all over the place, like it's delayed." Two causes:
- **The harp's recordings start late, each by a different amount.** There are 17 to 80 ms
  of dead air before the plucks, so an even line staggered. The pianos did it by less.
  `sampler.py` now skips the dead air for struck and plucked instruments (`tight`).
- **Claude's humanising:** random timing, chords spread note by note, and a slowdown every
  four bars.

Now the pieces play in strict time, and only loudness varies. Measured one by one, the
struck and plucked notes sound 4 to 18 ms after the beat.

**The sketches, once the guitar was settled:**
- "I like Guitar A Crafter."
- **3-cradle:** likes the progression, but "It needs work." The cello line should drop an
  octave, and the chords need "to go somewhere with more hope. It needs to lighten up a
  little bit."
- **4-orbit:** its chords do lighten up. "I don't like the glockenspiel."
- **5-horizon:** "I like the harp motif in Horizon. That's a good uplifting sound."

## Step 3: three pieces
`pieces.py`. All have the Crafter guitar, cradle's opening chords, its cello line an octave
lower, and horizon's harp motif arriving when the harmony lightens. No glockenspiel.

| piece | idea | harmony |
|---|---|---|
| 6-daybreak (65 s) | closest to cradle | cradle's first four bars, then its minor IV turns major. The second time the cello climbs past it to ♭7, then II |
| 7-kite (47 s) | orbit's climb on guitar, the harp answering in place of the glockenspiel | C; the cello climbs 5, ♯5, 6, ♭7 into orbit's chords on IV |
| 8-lanterns (43 s) | two guitars interlocking, one in quarters and one every third eighth, with an echo | D; the same climb, then ♭VI – ♭VII – I from horizon |

**Why cradle stayed dark:** its cello creeps up 5, ♯5, 6 and falls back through ♭6. Letting
the line climb on, or turning that ♭6 into the major IV's third, is what lightens it.

**Checked without listening:** no half steps ring together, every note used is within 8
cents, −20 LUFS. The low cellos take 0.2 to 0.5 s to swell in, so they start 0.3 s early.

**What Kyle heard, on 6-daybreak:**
- The piano "needs to be carrying the chord progression more through its arpeggios."
- The guitar "does not sound good plucked", had too much focus, and should "lean more into
  its open and lower strings."
- The harp should be louder, and its motif "should close out the measures." The cello can
  come forward too.

### Daybreak, second version
- **Key:** up a half step to D, which gives the guitar open A, D, G and B strings.
- **Piano:** cradle's rocking arpeggios, all the way through.
- **Guitar:** one soft stroke a bar across three or four low strings, left to ring, 7 LU
  under the piano.
- **Harp:** the climb fills beats 3 and 4, fitted to each chord, and stands 2 to 6 dB over
  everything else there. 6-daybreak has it in every bar, 6b in every second bar.
- **Cello:** Muse Strings (`Low.muse_cellos`), since Kyle had ruled out the VSCO cellos in
  project 29. Marked mf throughout: its mp is 10 dB quieter. Before delivery, confirm Muse
  Sounds' terms for client work; forum quotes of them allow it inside a mix.

**What Kyle heard:** "Drop the guitar. The piano's left hand should hold the chords. The
right hand should have a simple moving voice line. And the harp should also have a
descending motif that counterpoints the piano."

### Daybreak, third version: 6c-daybreak-mirror
Same chords and Muse cellos, no guitar.
- **Left hand:** one held chord a bar, with cradle's creeping note in the middle.
- **Right hand:** one line, a half note and then two steps.
- **Harp:** beats 3 and 4 of every bar, in contrary motion to the right hand. It climbs in
  odd bars, where the line steps down, and falls in even bars, where the line steps up.
  It sits a fifth or more higher than before to stay clear of the line, 1 to 6 dB over
  everything else there.
- **Watch:** the higher harp puts about 6% of the energy at 1 to 4 kHz, where consonants
  live, against 2 to 3% before. If it gets in a voice's way, lower the harp first.

**What Kyle heard:**
- The piano should have pedalled, sustained chords, with more of an arpeggio in the right
  hand: "It should really lead, and that's where we can have the tension. The harp
  shouldn't hold the tension. The harp is the main melody."
- After the motif, the harp shouldn't start higher than the motif ended, and "should then
  break out into a melody of its own. This is what's going to carry the piece."
- "We shouldn't be afraid to allow some of the low notes to ring out. It adds a lot of
  fullness."
- "Give me 3 different melody options."

### Daybreak, fourth version: 6d-melody-A, B and C
Same chords, piano and cello in all three; only the harp's tune differs.
- **Piano:** pedalled left-hand chords, with the open strings answering (`resonance`). The
  right hand's top note leans on the chord (a 4th or 9th) and gives way halfway through.
- **Harp:** its held notes are all chord tones. After every motif it starts at or below
  the motif's last note. Its low strings are plucked on beats 1 and 2, and ring into the
  next bar wherever they don't rub against it (23 of 33 notes).

| | the tune |
|---|---|
| A | falls in quick notes, then sings in long ones; motif every fourth bar |
| B | a lullaby lilt, long-short, rocking up and down; motif every fourth bar |
| C | wide and slow; motif nearly every second bar, each answered by a long arc |

**What Kyle heard:** "These melodies all suck. The harp never goes anywhere. It sticks to the
average, never does anything unsafe, risky, or new. The piano arpeggio is boring. It just
repeats the same pattern over and over again. The piano could be completely dropped and the
piece would effectively be no different."

**Why:** three finished tunes in one go, every held note a chord tone, bar-by-bar shapes, and
one piano figure transposed 32 times. The taste profile already warned against each.

### One phrase: 9-one-phrase (`phrase.py`)
Eight bars, written out note by note, with no patterns in code.
- **Ground:** the creeping cello line climbs D to A by half steps and never turns back:
  D, B7/D♯, Em, C♯7/E♯, F♯m, G, E7/G♯, A13.
- **Harp:** a call, the same call a step higher, three rising peaks (C♯6, D6, E6), a fall
  home. A3 to E6, with leaps.
- **Piano:** answers in the gaps and changes the chord under the harp's ringing notes. It
  holds the tension (C over B7, D over C♯7, F♯ over E7), surges into the peak, and ends the
  tune with the harp's opening climb falling.
- **Swell:** about 7 dB from the start to bar 7. That peak is loud and bright for music
  under a voice (10% of the energy at 1 to 4 kHz), so it may need taming in the final mix.

**What Kyle heard:** "This is better. It's going in the right direction, but it still needs
work."

### The phrase, one change at a time: 9b, 9c, 9d
Each changes one thing about 9-one-phrase, to find which part needed the work.

| | what changes | the weakness it tests |
|---|---|---|
| 9b-wider-leaps | the harp: one gesture, a short low note and a leap up to a long one, opening from a 6th to a 7th, an octave, a 10th and a 13th | the tune's rhythm had no hook |
| 9c-piano-current | the piano's right hand: unbroken sixteenths, tension notes on the beats, crests in a different place each bar | the piano kept changing figure and never became a line |
| 9d-longer-way-home | the ending: the landing on D is withheld (F♯7/A♯, Bm, Gm/B♭, D/A, A9sus), the harp's highest note (F♯6) comes hushed, and the opening motif leads home | the peak fell home in one bar |

9b still jumps about 7 dB into its leaps, the others at most 4 dB.

**What Kyle heard:** he didn't pick one. "Let's go back to 6-daybreak", with a MuseHub guitar.

### Back to Daybreak: 6e-daybreak-muse-guitar and 6f-daybreak-build
Kyle's direction:
- Take inspiration from the piano in The River Under the Ice, from bar 5, and its pulse at
  bar 25, plus the build before the crescendo in Rhapsody in Blue, where "the instrumentation
  and the arrangement is important". Not its climax: "we're not looking for the climax here."
- Muse Strings with synth inside: the strings are the "grandparents' legacy", the synth "the
  future". Fill it out with basses, violas and violins.
- "I don't think steel is working for me."

**6e** is 6-daybreak with the Muse steel guitar and synth in the cellos.

**6f** (`build.py`, 22 bars, no guitar yet), written note by note:

| bars | |
|---|---|
| 1-8 | The river's bar 5: the left hand rolls over two octaves, triplets then short-long-short; the right hand sings off the beat with chords tucked under it. The harp answers every second bar |
| 9-12 | The river's bar 25: off-beat chords that tighten from eighths to triplets to sixteenths. The harp has the tune; basses join, then violas |
| 13-18 | After Gershwin: the harmony climbs in minor thirds (G, B♭, D♭, E), the piano turns into a repeated-note rhythm over a stride bass, and the violins rise in one unbroken line |
| 19-22 | No climax: the violins step down, the opening returns underneath, the layers leave |

The fullest bars are about 4 dB above the opening.

Kyle then said which part he had meant: "I was specifically referring to The 'Love' (Andantino
moderato) Theme." 6g starts again from that.

**What we know about the build around it:** the piano starts the finale with a toccata that
becomes a rhythm over the orchestra's love theme (David Schiff's handbook, in a search
excerpt); repeated figures grow more insistent while the entrances gain weight
([MusiLLection](https://www.musillection.com/2026/07/gershwin-rhapsody-in-blue.html)); the
harmony moves by minor thirds ([Wikipedia](https://en.wikipedia.org/wiki/Rhapsody_in_Blue)).
Nobody we found lists which instrument enters when. That needs a score: the
[Library of Congress scan](https://www.loc.gov/resource/music.muslcdb-100261/?sp=29) (behind
a bot check) or the 1924 edition on IMSLP.

### Muse Guitars Vol. 1, one at a time
`guitars.py` plays the same 37 seconds on each: guitar-muse-electric-lp,
guitar-muse-electric-sc, guitar-muse-nylon. `continuo/muse_guitar.py` picks the sound by name
(MuseScore alone would choose the picked steel). Tuning on E2 to A4: LP within 10 cents, SC
and nylon within 18. The pack also has lead and heavy electrics, picked and plucked steel, and an
electric bass.

Kyle then asked for scales, arpeggios and chords in different registers, so `guitars.py tour`
plays a scale from E2 to E5, then arpeggios and chords from low to high: tour-muse-electric-lp,
tour-muse-electric-sc, tour-muse-lead-lp, tour-muse-lead-sc, tour-muse-nylon. The SC lead is by
far the brightest (centre near 2.1 kHz, against 200 to 600 Hz for the others).

**What Kyle heard:** *(pending)*

### Floating ideas, separate from Daybreak: 10a, 10b, 10c (`floating.py`)
Kyle asked what gives Aquatic Ambience (David Wise, Donkey Kong Country) its "dreamlike, never
resolving, always moving effect". By-ear transcriptions give Cm(add9), Ab(add9), Fm7,
Bb(add9)/D ([Hooktheory](https://www.hooktheory.com/theorytab/view/david-wise/donkey-kong-country---aquatic-ambience);
[Video Game Music Shrine](https://videogamemusicshrine.com/inside-the-score-donkey-kong-country-aquatic-ambience/)
hears F7sus4). Our reading: no dominant, C in every chord, a bass that sinks in thirds, ninths.
He doesn't want that harmony in Daybreak, but wants ideas that use the concept.

Each is an eight-bar loop at 72 bpm, played twice: the harmony, then with a tune (60 s).

| | the trick | chords |
|---|---|---|
| 10a-one-note-stays | D is in every chord and the harp keeps ringing it; the bass sinks while the violins climb | Dadd9, Bm7, Gadd9, Em7, Cadd9, Am11, F6, B♭maj9 |
| 10b-always-climbing | every second chord promises a home the next one avoids, a minor third higher each time; violins rise an octave, violas sink. Mostly synth in the strings | Dmaj9, G9sus, Fmaj9, B♭9sus, A♭maj9, D♭9sus, Bmaj9, E9sus |
| 10c-the-floor-moves | the harp plays only A, D, E; the bass changes what they mean. The violins have the tune | Dadd9, Bm11, B♭maj7♯11, G69, Dadd9, C69, B♭maj7♯11, Fmaj7 |

**What Kyle heard:** *(pending)*

7-kite and 8-lanterns still have the VSCO cellos. Kyle hasn't commented on them yet.

## Instruments
- **Piano:** Salamander Grand (CC-BY 3.0: the delivery must credit Alexander Holm).
- **Everything else:** VSCO 2 CE (CC0).
  - The harp and Upright 1 jump up to 10 dB between neighbouring keys. `sampler.even()`
    levels them.
  - The harp was 0–30 cents flat; `RETUNE` corrects it.
  - Cellos and violas take 0.1 to 0.3 s to speak, so their notes start 0.15 s early.
  - The glockenspiel sounds an octave above its written keys.
- **Guitar:** MG Soft Nylon Guitar (Lite) by Mike Georgiades, from
  [Pianobook](https://www.pianobook.co.uk/packs/mg-soft-nylon-guitar-lite/).
  - It needs a free account, so git doesn't hold it. Unpack it to
    `references/samples/mg-soft-nylon`.
  - D2 to G4, up to B♭4 by stretching. Nine recorded notes, two takes each, one loudness.
  - In tune within 7 cents, and its notes sound 4 to 16 ms after they're asked to.
  - **Terms:** commercial recordings are fine. It must be mixed with other sounds, so
    never guitar alone, and the client gets only the finished mix.
- **Second guitar:** Meta Nylon Guitar 1.0.1, from
  [Meta Open Sound](https://github.com/facebookincubator/Meta-open-sound) (CC0, 402 MB).
  Unpack the release's WAV zip to `references/samples/meta-nylon`.
  - Every fret is recorded, once. `sampler.fingerstyle()` plays its finger-played layer.
  - As recorded, neighbouring notes jump up to 18 dB, so it needs `even()`. Tuning is
    mostly within 20 cents, and flatter (to 30) from B♭4 up. Notes speak within 17 ms.
  - Its steel-string sibling (630 MB) has a soft layer too, but describes a pick attack.
- **Three steel strings,** from Pianobook (free account, same terms as above). Unpack them
  to `references/samples/crafter`, `modern-acoustic` and `mdm-acoustic`.
  `sampler.steel(name)` plays each at its softest usable touch. Measured on E3 to G4:

| guitar | attack centre | fades | hiss | evenness |
|---|---|---|---|---|
| [Crafter 6 Steel Strings](https://www.pianobook.co.uk/packs/crafter-6-steel-strings/), 4th softest of 12 layers | 374 Hz | 8 dB/s | −73 dB | good |
| [MDM Acoustic Guitar](https://www.pianobook.co.uk/packs/mdm-acoustic-guitar-v10-f/), softest of 5 finger layers | 425 Hz | 11 dB/s | −61 dB | good |
| [Modern Acoustic Guitar](https://www.pianobook.co.uk/packs/modern-acoustic-guitar/), middle of 3 layers | 321 Hz | 14 dB/s | −60 dB | poor: notes up to 16 dB apart |

- **Free plugin, if those fail:** Ample Guitar M Lite, a Martin D-41 played fingerstyle.
  Needs an installer and a plugin host (`pedalboard`). Its free version is limited; one
  source says to the first four frets.
- **Paid, if those fail:** Spitfire's
  [MG Soft Acoustic Guitar](https://www.spitfireaudio.com/en-eu/products/mg-soft-acoustic-guitar)
  (€89), a softly played steel-string Martin. It runs only in Kontakt, which our player
  can't read, so it would need a plugin host.

## Next
Once Kyle picks a direction: grow it to 2 minutes, make the loop seamless (the last
notes' ring carried over into the start), then the opening and the ending.

### What the love theme does
From three MIDI files Kyle put in `references/`: a two-piano version (`Rhapsody-In-Blue.mid`,
theme at 10:27), a solo piano version (Oguri, 9:46) and the QRS piano roll of the second half
(starts with it). For the theme they agree nearly note for note although they come from different
makers, so the notes can be trusted. All are piano only: they say nothing about who plays what.
The roll and Oguri's file forbid commercial use, so they are for study and none of their notes
are in our music.

- **It moves for two bars, then holds for six.** While it moves, everything moves with it, in
  full chords.
- **The held note is three notes, each a half step above the last**, two bars each, and the chord
  under it changes each time.
- **An inner voice turns under the held notes:** three neighbouring half steps, round and round,
  on a rhythm of five (short short long long long). Three against five never lines up, so it
  stays alive without going anywhere. It keeps its notes while the chords change around it.
- The second phrase does the same a fourth higher, then the bass starts walking and the tune climbs.

### 6g-long-notes: Daybreak from that (`long_notes.py`, text notation, 24 bars, 91 s)
| bars | |
|---|---|
| 1-2 | piano alone |
| 3-10 | Cellos sing: one bar moving, three bars held (D, D♯, E; then E, F, F♯) while the bass steps down. Violas turn on Daybreak's A, A♯, B, A♯, four notes against a rhythm of five |
| 11-14 | the turn: violins and basses enter |
| 15-22 | violins sing it an octave up, cellos take the inner voice |
| 23-24 | home |

Strings are Muse with synth ("half"). The biggest rise is under 3 dB.

### 3-cradle and 4-orbit on Muse Strings (`muse_sketches.py`)
Kyle asked for both on Muse Strings, alone and with the synth. The notes are unchanged.
- 3b-cradle-muse-strings, 3c-cradle-muse-strings-synth
- 4-orbit-{nylon, harp, crafter}-muse-strings, and the same with -synth: "Drop the
  glockenspiel." Its notes go to the Muse nylon, the harp or guitar A.

### Three guitar ideas (`guitar_ideas.py`, text notation)
Kyle wants to try the openings of Sextape and Rosemary and the arpeggios of Weird Fishes on the
Muse nylon and guitar A. These have our own notes, so the client can have them. All have a
dotted-eighth echo and a long room.

| clip | what it takes |
|---|---|
| 12-three-ringing-notes | Sextape (project 18): slow four-note climbs, the same three notes (A, E, F♯) ringing through every chord, a half-step lift at the top |
| 13-the-lean | Rosemary: a quick climb with a half-step rub in it, a fall to one low note, a slow rise, space. From two amateur tabs that disagree on tuning; we have no recording |
| 14-five-against-three | Weird Fishes: two guitars in even eighths, one in groups of five, one in threes |

The nylon dies away much sooner than the Crafter, so the pauses in 12 and 13 are emptier on it.
For the real Weird Fishes notes on the nylon, study only: `acoustic-C-muse-nylon` in project 06.

**What Kyle heard in 12**
- **Nylon, out:** "The pluck on this instrument is so overwhelmingly powerful... a very ugly slap."
  It has one recording for every dynamic, so it can't be played gently.
- **Crafter, low notes only:** "The higher notes really start to come off harsh. The lower notes
  have a really warm vibrance. The higher notes sound very plucky." Measured from E2 to B4, the
  bright part of the pluck climbs about 30 dB against the ring, and the ring dies sooner. Its softer
  recordings are no better, so the answer is the register: **A3 and below**.

So `12b-low-guitar-harp` and `12c-low-guitar-strings` keep the guitar there with a line of its own,
and give the high notes to the harp, or to violins with synth inside. *(pending)*

**What Kyle heard in 13** (the nylon version): "This could go somewhere. We need to figure out the
guitar first but I like the echo and I think I want to lean into maj7 chords." So: pick the touch,
then rewrite it on maj7 chords with the guitar at A3 and below. The echo stays: a dotted eighth,
45% feedback, 30% mix, in a 2.5 s room.

**All 12 touches** (`touches.py`): Kyle asked for "an example of each of the 12 levels of touch. I
think this is what we're looking for." touch-01 (softest) to touch-12, one phrase, equally loud,
and `touch-all-12-in-a-row`. What we have used so far is touch 4. 1 to 7 are about equally dark,
6 the darkest; from 8 each is brighter than the last, 15 dB by 12. His pick: *(pending)*

**Least plucky, measured** (`pluck.py`, every note E2 to B4: the pluck's spike over the ring, its
snap above 1.5 kHz, how fast the ring fades): **touch 5**, with 6 a near tie. On the low strings 1
to 6 are within about 1 dB of each other in spike; from 7 the snap grows quickly. The softest are not the least plucky:
their ring is quieter too. The high strings snap about 10 dB more than the low ones even at 5.

**Kyle's reactions** to 6g, the cradles, the orbits and 14: *(pending)*

## Cradle and orbit in one piece: 15a, 15b, 15c (`cradle_orbit.py`, text notation)
Kyle asked for three versions that combine 3-cradle and 4-orbit, about two minutes, looping,
"beautiful while still being simple". He loves "the way the strings barely move, but they anchor
and provide the grounding color for the entire spelling of the harmony". The strings alone are
the past, the synth strings are the future, and the piece goes between them.

All three are 32 bars. The strings spell every chord by themselves, moving mostly by a half or
whole step or not at all. The right-hand piano is out for 13 to 18 of the 32 bars, and the left hand
changes its figure (the longest run is 11 bars, in 15a). No nylon guitar.

| version | idea | past and future |
|---|---|---|
| 15a-the-long-way-round (G, 120 s) | Cradle's creeping line climbs on (D, D♯, E, F) instead of falling back, and that F leads into orbit's chords. The strings open from within an octave to two and a half, then close again | one crossing out (bars 8 to 18), one home (23 to 31) |
| 15b-two-rooms-one-door (D♭ and G, 116 s) | Cradle ends on A♭7♭9 and orbit on D7♭9, and above the bass those are the same four notes. The strings hold them while the bass changes, and the chord opens into the other key | they trade: 8 bars each, 4 each, then bar by bar, meeting in the middle |
| 15c-the-note-that-stays (D, 124 s) | A viola D belongs to nearly every chord of both pieces. It leaves only for C♯, its leading tone, and comes back | both at once: low strings past and high strings future, changing places in the middle |

- **The change of sound:** the synth plays the strings' own notes, kept as loud as they are moment
  by moment, and brightens as it takes over. All the strings together stay within 1 dB.
- **The loop:** the end is played into the beginning and the beginning after the end, and one turn
  is cut out, so ringing notes and reverb carry over. Each version has a `-join` clip: the last
  10 s, then the first 10.
- Orbit's worn-tape sound is left out: its pitch drift would blur the change in the strings.
- 15c has the Crafter on its low strings only, up to A3.
- No opening or ending yet.

**What Kyle heard:** "The mixing needs work. Some of the instruments overpower the other ones. Also, I
think some instrument needs to carry a melody. Imagine a grandmother singing a soft lullaby.
Something beautiful, bittersweet." With synth, the strings "have an opportunity to move more...
Sounds bad when it's just the strings, starts to sound good when it's the synth", and the other way
round for long notes. Later: "15a has potential. I want to think about form", and "In 15a the
Fmaj7#11 doesn't work."

Measured (`lullaby.py before`): the four string parts together were the loudest thing in every band,
5 to 8 dB over the piano between 200 and 3000 Hz, and the harp was 16 to 18 dB under them.
Levelling the parts on average had hidden both.

## Five against three on the piano: 16a, 16b, 16c (`five_three_piano.py`, text notation)
Kyle, on 14-five-against-three: "I want to use the piano with the pedal instead of guitar. I want
3 different versions and I want them each to be longer than what you gave me." Solo piano, no
echo, each a loop with a `-join` clip. The pedal changes with the harmony.

| version | how five meets three | form |
|---|---|---|
| 16a-meeting-points (D, 15/8, 104 s) | One hand goes round in fives, the other in threes. They meet every 15 eighths, and that meeting is the barline and the new chord | left hand in fives (bars 1-8), roles swapped (9-14), fives alone passed between the hands (15-18), both again, higher (19-26) |
| 16b-the-hidden-tune (E♭, 4/4, 114 s) | One line of five notes going round, every third one held: the same five notes come out slowly in another order, as the tune. 15 eighths of that, then a 16th that leans by a half step into the next chord | two-bar units: right hand (1-4), line in the left hand (5-6), right hand (7-9), three notes with every fifth held (10-14), left hand (15-18) |
| 16c-five-over-three (A, 3/4, 100 s) | Five even notes laid over three beats. Five-bar phrases: three bars with fives, two with only the threes | seven phrases: A, B minor, back to A and away to F, B♭ with the hands swapped, G, E, home |

**What Kyle heard:** *(pending)*

**What Kyle heard in 17a to 17c** (`lullaby.py`: 15a to 15c with a tune, sung by a clarinet, the
piano and a flute): "17c String movement has me intrigued. But all the 17s don't work with the
woodwinds. The Muse instruments are too breathy, too inconsistent, too clicky. We can't use those
instruments."

What sets 17c's strings apart, measured: in every bar with synth, exactly one part moves in eighths and
two others stand still (17a and 17b move everything at once). Violins and violas pass the line back
and forth a bar at a time, so it never stops, while the low strings hold; in the middle they swap.
The waves themselves, about ten half steps wide and turning twice a bar, are the same in all three.

### 18a to 18c: more of 14, on the piano (`more_of_14.py`)
On 16a to 16c Kyle said: "16 are not right. I wanted more of 14 but with piano instead of guitar."
They had taken the idea of five against three somewhere else: other keys, other textures, no echo.

These stay with 14: 138 bpm, even eighths, fives in the left hand and threes in the right, four
bars a chord, its echo (a little quieter, since the pedal already blurs). 1:51 each, looping. The
first time round is 14 note for note, and the end drops back to one hand, as it began.
- **18a-same-chords:** 14's four chords four times, a note or two of the patterns changing.
- **18b-new-chords:** the middle goes to F♯m11, Bm9, Em11, A, then B♭maj9, Gm11, E♭maj9, A.
- **18c-climbing:** 14's chords, the threes climbing and coming back.

**What Kyle heard:** "18 has potential, but the bass tones need to ring out longer. The pedal
lifting cuts them off. I also want to explore the different pianos that Muse provides us. Because
I'm thinking we need something softer." So the pedal now stays down through each chord (it cleared
every two bars), and notes from E3 down ring a beat into the next. `more_of_14.py compare` plays one
28 s passage on Muse's six pianos and ours: piano-{soft, dream, upright, piano, suitcase, wurly,
salamander}.

**He picked the Soft Piano:** "I love this one. This is usually my go-to when I'm writing music."
But he heard "a slight ringing, like a rattling in my left ear". Muse's recording has overtones
around 750 to 1100 Hz far to the left (F#3's fifth partial is 17 dB louder there), and our panning
of the low hand to the left added 5 dB. The joins between notes are clean. `centred` now brings the
two sides closer above 600 Hz, and the Soft Piano is no longer panned.

**18d-never-lands** (written in Python): "what if we tried this, but the chord progression was closer
to the dreamlike, never-resolving aquatic ambience?" 18a's patterns with F# in every chord, no
dominant, and a middle that slides down a half step into D# minor colours and leaves by a third.
*(pending)*

### General ideas for any of these pieces

- **A heartbeat** (`heartbeat.py`): "just the kick, something deep and low, like a heartbeat or a pulse
  that goes for the piece, something that adds depth", and nothing "that sticks out too much". He
  meant it "in general", not for one piece. A soft low sine on a note the piece's chords share, laid
  under a finished loop: -pulse (even) and -heart (lub-dub), under 18a and 18d so far. *(pending)*
- **Guitar as percussion** (`strums.py`): "The pluckiness of the guitar might work better if we play it
  6-string chords or 5-string chords at the start of the measure. So the pluck is used percussively."
  20-strums-soft and -firm (Crafter touches 5 and 9), alone and over 18a. *(pending)*

## Taking turns: 19a, 19b (`taking_turns.py`, text notation)
Kyle's form: "A, B, A, B, C. A is the past, grandparents. Traditional, slow, somber, bittersweet
strings. Then B is the future. grandchildren, change, movement, synthetic, hopeful, joyful, playful,
Then back to A. They take turns sharing stories. And then C is the harmony between the two. and also
the transition for the loop starting over again." G major, 64 bpm, 32 bars, 2:00, looping.

| | bars | what happens |
|---|---|---|
| A 0:00 | 8 | the lullaby (D B, A G, then the leap grows: E B, G D) over bowed strings that hold, the cello creeping D D♯ E E♭ |
| B 0:30 | 8 | the lullaby's first four notes quick, as a game on the piano; fives against the strings' threes in bars 11 and 12. Violins and violas (synth) pass eighths back and forth, low strings hold, bowed |
| A 1:00 | 4 | E minor, bass falling by half steps; the third bar sings the game's quick notes, slowly |
| B 1:15 | 4 | the game starts with the lullaby's slow leap, and borrows its C minor. The halves swap: cellos move, violins and violas hold |
| C 1:30 | 8 | both tunes at once. High strings move for four bars, then the low ones. The game slows from eighths to quarters to halves, until it is the lullaby's D B, and bar 1 begins |

- **Who sings:** the game is on Muse's Soft Piano. The lullaby is on the Soft Piano too in 19a, with
  cellos at the same pitch holding each note (a piano note alone sank under the strings within a
  second); in 19b a solo viola sings it.
- **No Fmaj7♯11.** Its places now have a job on the way to D: Am9 (the ii chord) in the first B
  and in C, and C minor 6, the lullaby's borrowed chord, in the second B.
- **Mix:** each part is held at its distance from the tune, section by section: strings altogether
  2 to 4 dB behind, left hand 11 to 13.
- `19-tunes` is the lullaby alone, the game alone, then both.

**What Kyle heard:** "Piano and strings are out of balance. Piano is so loud it's overpowering the
strings. I noticed it most in 19A with the strings with the synth mix, but it's in both." The strings
were 6 to 9 dB behind; they came up by about 6 dB in B, 5 (19a) and 3 (19b) in A. *(new mix pending)*

On `19-tunes`: "I suspect that piano's dynamic is set way too high, and it's putting it into a sample
that doesn't sound dark and soft." He was right. Muse's Soft Piano is 6 dB darker above 1 kHz at pp
than at p, and 3 dB darker again at ppp; pppp is no darker. Our notes sat on the border of pp and p,
so the tone also flipped from note to note. `muse.piano(touch="ppp")` now strikes every note at ppp
and only the loudness follows the velocities, in 18 and 19. *(pending)*

## Kyle writes the tune: 15a-the-long-way-round-kyle (`kyles_tune.py`)
He edited 15a in MuseScore: "I focused on the melody. Let's put our full attention on that now."
His file is `scores/15a-the-long-way-round-kyle.mscz`; `from_musescore.py` reads it and never writes
to it, and `kyles_tune.py` plays it with 15a's own sounds and mix. The piano (bars 1 to 15) hands the tune to the
harp (16 to 32). Left hand and strings are still 15a's. New or changed by him: piano 4, 7, 9 to 12,
14, 15; harp 17 to 23, 26, 29 to 32.

How he writes, against Claude's 17a on the same chords (`kyles_tune.py notes`; one piece, so a
first reading):

| | Kyle | Claude |
|---|---|---|
| intervals (steps / thirds / fourths and wider) | 32 / 32 / 36 % | 58 / 32 / 7 % |
| range | C4 to G5 | D4 to E5 |

- **One shape, new light.** G F♯ D E B in bar 11 (E minor) comes back note for note in bar 15 over
  B minor 7, where the G no longer belongs and falls onto F♯. Bars 9 and 10 change one note: D E B, D D♯ B.
- **He takes a pattern of mine and makes it run on:** the falling triplets of 25 and 27 now fill 26 too.
- **The tune joins the bass:** E, C, C♯ as whole notes in 20 to 22 are the bass notes.
- **The high point climbs into the loop:** B, C, D, E♭ in bars 29 to 32, then down to the B bar 1 opens on.

Bar 23 now stands on F♯ (F♯m11), to agree with his tune: it had his F♯ over the F of Fmaj7♯11, the
chord he had already rejected. Open: in bar 32 his B meets the piano's old C. In the notation, the
violins' held B3 is missing from bars 2 and 3 (our export).

**What Kyle heard:** the first render had a new balance and the Soft Piano. "It sounded like my mixing
changed. I wanted your original mixing for the 15A. For example, it sounds like the left-hand piano
got quieter." It had: 15a's left hand is about 4 dB louder than the right-hand tune, and the new mix put it
11 dB under. The original mix is back. Then "bump up the harp just a tad": 3 dB. **Don't rebalance or change instruments when he asks to hear
notes.**

He then asked for three riffs of about six minutes in his style, with grandparents (A), grandchildren (B),
the five against three on the Soft Piano, and a heartbeat whose rhythm and pitch may change: 21a to 21c. While they were being written he added:
more of 17c's string movement for the synth strings, and "sometimes I'll establish a motif and never
really reuse it again. I think this is an opportunity for the subagents to bring back some ideas that were
established but dropped." His dropped motifs: bars 9-10 (D E B, D D♯ B), 12 (the climb C E F G), 14 (D A D A), 19 (D F♯ D A F♯),
20-22 (the tune joins the bass), 30 (E B A. C) and 31 (the octave D D D).
*(in progress)*

`motifs.py` plays his eight motifs alone, "as if it was shown in a music theory textbook": first the bare
line (15a-motifs), then with a left hand "playing the accompanying chords as the strings spell them"
(15a-motifs-chords). *(pending)*

On the motifs he heard "a fuzz, growing static that starts to build in the background... like a bad recording". It was the
Soft Piano at ppp: its recording hisses about 11 dB more than at pp, each held note adds its own hiss, and it outlasts
the note. **Never use ppp.** `soft_piano` (19) and `more_of_14.py` (18) now play pp and cut what is above 6 kHz, where
pp has only hiss (`unhissed`): 16 dB less of it. The 18 and 19 files already rendered still have the hiss.

**15a-piano-alone** (`motifs.py whole`): "I want to see this piece in its most simplest illustration. Just the
piano." The strings' chords in the left hand, his tune and then the harp's in the right. *(pending)*

**15a-kyle-pizzicato** (`pizzicato.py`, a subagent): "using the VOS strings using pizzicato, and then blend it
into the muse strings with the synth mix when it changes." VOS taken as VSCO. *(in progress)*
On hearing it: "VOS pizz for violin and viola is awful. Try Muse." Then he asked "why is
Cello pizz so much better than the others?" Its soft plucks take 0.31 s to fade by 20 dB, against 0.16 to 0.18 s for violins
and violas, whose recordings are also cut to a third of the length: they are nearly all snap. So: "let's try to
keep using VOS and use only Cello. I'm curious how it sounds at a higher pitch" (15a-kyle-pizzicato-cello,
every pluck on the VSCO cellos), then "let me hear both": 15a-kyle-pizzicato-muse has Muse's violins and
violas over VSCO's low strings. `pizz-cello-high` and `pizz-muse-high` are the high plucks alone. *(pending)*

**Bars 22 to 25.** Playing it on piano alone let him "pick out something that just doesn't work. Getting from
measure 22 to measure 25 is a mess. Those chords do not work." A7/C♯ leans to D, and F♯m11 (Claude's
change) ignored it. Three ways through under his unchanged tune (`bars_22_25.py`): A, D then D7/C; B, Bm7
then Am7 D9; C, D9/C then Cm6. *(pending)*

## Three riffs on Kyle's tune: 21a, 21b, 21c (three subagents, Python with hand-written lines)
| | idea | |
|---|---|---|
| 21a-the-long-visit (`long_visit.py`, 6:00) | his whole tune as the spine, A B A B C A; the children retell it at double speed, the dream floats it at half | brings back his bars 9-10, 19 and 31 |
| 21b-five-notes-handed-down (`five_notes.py`, 5:53) | his cell G F♯ D E B, four times slower in the cellos, then a game, then the five of the five against three | brings back his bars 12 and 30 |
| 21c-the-dream-first (`dream_first.py`) | begins in the dream, his tune in the wrong keys (E♭, A, D♭, G minor); it is whole, in G, only at 4:29, after the heart has stopped. All its tune is his | brings back his bars 9-10, 14 and 20-22; 6:04 |

21a's bars 53 to 57 still have the chords of his bars 22 to 25, which he has rejected.

**What Kyle heard:** in 21a, "I don't think I can hear the heartbeat at all", then "it might not be the volume, it
might be the pitch." It was 7 to 12 dB lower than under 18a, because the brief said to keep it under the low strings.
At 3 dB above the music's low end, as under 18a:
"it needs to be much louder." `heart_level.py` now sets it 11 dB above, from the solo parts. Then: "Better, I want a thump thump.
I also am interested to hear a version with it bumped an octave." It is now always a pair of thumps (slow in A,
quick in B, once a bar in the dream), and `heart_level.py 21a up` writes 21a-...-octave-up (98 to 131 Hz). Run
`heart_level.py` again after rendering a riff's script. *(pending)*

**The split from here on.** After 21a and 21b: "Your melodies suck... Let me focus on melody. You focus on
instruments, arrangement, chords, voicing, mixing, dynamics." 21c was told, while being written, to use only his phrases. Tunes not his:
most of 21b, and in 21a the children's sections bend his bars to new notes.

**A real kick** (`real_kick.py`): "Why can't we just use a actual drum sample? Kick pedal. The pitching up an octave
did not work." So no octave-up, and no more synthetic heartbeat. kick-pedal (Naked Drums' softest strokes; CC-BY 4.0,
so the client's credits must name Wilkinson Audio), kick-concert and kick-muted (VSCO 2 bass drums), as a
thump-thump under the first 30 s of his 15a, unpitched and unfiltered. *(pending)*

On the concert drum: "This one or the first one [the pedal]. Even louder." `real_kick.py whole` puts each through all
of 15a, 6 dB louder: 15a-kyle-kick-concert and 15a-kyle-kick-pedal, at -21.8 LUFS to leave room for the peaks. *(pending)*

`riff_drum.py 21c concert` replaces a riff's synthetic heartbeat with a real drum at its own beats, from the solo parts:
21c-the-dream-first-kick-concert was sent that way. 21a and 21b wait for his choice of drum. *(pending)*

### Short scores: the shape first, production later

Kyle: "What I need now is a composer workshop view... just a piano and a drum kit (for the heart beat). The piano's left
hand has two voices, the chords and the bass voice. The right hand is the melody. You can also add voice movement in
the chords. You can also add the pedal arpeggios. The goal here is I can see the core shape of the piece and also put it
in a format that works in MuseScore so I can open it and make note changes directly." He calls it a **short score**.
"You don't have to leave the right hand empty. You can add what you like and I can change what I like. I might even
delete a whole chord if I don't think it works." Arpeggios are allowed. Later, maybe, a Claude command (`/workshop`).

- `continuo/short_score.py` writes and reads the MuseScore files, and lists what changed between two (text notation).
  Staves: his melody, alone ("it would be nice to have a staff that's dedicated to the melody"); the piano's right hand,
  Claude's; its left hand, voice 1 chords that move, voice 2 bass; Held; the heartbeat.
- **Held** stands in for strings: "the strings will continue to ring out, those voices will still be heard, but the piano
  sustain eventually rings out". It needs "something that sustains indefinitely and something that is pleasant enough
  that I can hear the pitch and the voice without distracting me as if it's the instrument". A chord that only holds is
  written there and not in the piano, with ties on the notes that stay.
- `scores/NAME-short-score-N.mscz` is the master copy of a piece. Once Kyle has opened one, never write to it: Claude's
  next version gets the next number, with a list of the bars that changed.
- `short_play.py NAME` plays a file as it stands (Soft Piano, concert drum) and shows it in the Score window. Kyle wants
  to see a score there before it opens in MuseScore.
- **15a-short-score-1** (`short_15a.py`): held chords, arpeggios from bar 9, chords in eighths from 17, home from 25.
  Bars 22 to 25 have A7/C#, Dadd9, D7/C, G/B, still his to choose.
- **21a-short-score-1** (`short_21a.py`): he liked "your riff on some of the 6 min ones that you made based on mine. It
  just needs work"; Claude picked 21a of the three. *(both pending)*
- **15a-dream-short-score-1** (`short_15a_dream.py`): "a short score version of 15a but with the dream sequence put in".
  21a's dream, 20 bars, after bar 24: D7/C leads to B minor where G/B was due, and the dream's D9sus then brings that
  G/B. The heart is silent in the bar before the dream and the bar before waking. 52 bars, 3:15. *(pending)*
- **15a-dream-short-score-2**: "In the dream section, I'm not sure if I like the C add 9. Let's try something different
  there. And then also, even though the score loops, I do think I need to be able to resolve it back to the G at the
  end." Bars 33 to 36 are now Am11, D9sus (falling fifths: E, A, D, and then B minor instead of G, so only the second
  D9sus gets home). The other option, Fmaj9 to Am7, is the clip dream-chords-through-F. Bars 53 and 54: an ending on G,
  the last time only. *(pending)*
- **The folder "Short scores for Kyle"** comes first in the Score window: "I'm struggling to find all these things in the
  app and listen to them." `short_play.py` fills it; SHELF there says which scores and in what order. It holds 15a, 15a
  with the dream (falling fifths; and through F, which is 15a-dream-short-score-3), and 21a.
- **Kyle's notes to Claude in a score** are staff text (click a note, Ctrl+T). `short_score.changes(old, new)` lists them
  first, with bar and beat.
- **Tones for Held**, bars 1 to 8 of 15a: held-tone-1-ocarina, -2-warm-pad, -3-synth-tone, all as MuseScore plays them from
  a saved score. Its drawbar organ sounds an octave under every note: not that. "None of them work.
  Too breathy. too slow of an attack with blurry, and then the synth tone is way too harsh."
- **Held tones from scratch** (`held_tone.py`): held-1-round (nearly a sine), held-2-clear (more overtones), held-3-touched
  (clear, with a soft strike that settles). No noise or vibrato, there within 20 ms, nothing over 1500 Hz. "Remember, it has to be
  able to be played natively in MuseScore": they are a SoundFont, "Short Score" (`continuo/short_font.py`, installed in
  Documents/MuseScore4/SoundFonts), with presets Round, Clear and Touched. The files ask for Clear until he picks. *(pending)*
- **The left hand came back**: "I think we've lost left hand piano because sometimes the left hand piano is doing something
  different than the strings." So the piano keeps its own part from his file, and Held has the strings' chords. Files:
  15a-short-score-3, 15a-dream-short-score-6 (falling fifths) and -7 (through F), 21a-short-score-3. He closed -4 unsaved.
- **The kick**: "The drum in MuseScore sounds more like a timpani rather than the kick of a drum kit." It had an orchestra's
  bass drum. The recorded kick pedal is now in our SoundFont, and in `short_play.py`.
- **Balance**: "I'm trying to hear everything about equal so I can harmonize. I think we'll do our mixing and dynamics here in
  this session once I've spelled everything out." The faders start with every voice about as loud (`FADERS`). When a new
  number is made from a file he has worked in, keep his faders.
- **The layout, in Kyle's words**: "one treble clef for me to focus on melody, voiced by a piano, mostly for convenience, a
  grand staff for piano. This is anything that is chords or arpeggio or maybe some kind of counterpoint. Another grand staff,
  which is a sine wave, which is the voicing of the strings, and then also a drum kit right now, just the kick drum."
  So Strings has two staves: violins and violas above, cellos and basses below, one voice each, with 15a's own string parts.
  Files: 15a-short-score-4, 15a-dream-short-score-8 (falling fifths) and -9 (through F), 21a-short-score-4. In the dream only
  cello and basses play; the upper staff is empty.
- **Ties that let go**: "I don't think they are tieing correctly across measures." The ties were joined, but MuseScore stops a
  synth's notes at 95% of their length, so a seven-bar tie ended over a beat early. The Strings part is now a string
  section by type (same tone), which holds a tie to within a fifth of a beat.
- **Kyle's first edit, 15a-dream-short-score-8 (Dec 25; his file now: read only).** He chose falling fifths. New melody in bars
  13-23, the last three an octave up; the dream's melody rewritten in quarters, high (bars 27-38); a new sixteenth-note kick
  in bars 25-36; six bars cut (the second Bm7, Gmaj9, Em9), so 48 bars, the reprise at 39 and the ending at 47. No text
  notes. His faders: melody 0, piano 0, strings -0.7, kick +6.7; start new files from those.
  The kick skips the downbeat in bars 31-32 on purpose: keep it.

## The full arrangement of Kyle's short score

"But now it doesn't have to be a short score anymore. That's the point. I've written what I wanted to write. Now I can go back
to the original arrangement." `full_15a.py` plays his 15a-dream-short-score-8 with 15a's instruments and levels: his tune on
the piano, then the harp from the middle of bar 16; strings that cross to the synth, stay there through the dream and cross
back; the dream's fives and threes on two pianos with 21a's echo; the kick pedal. Once through, with his ending. It is in the
app's "Short scores for Kyle" folder as "0 - 15a with the dream, FULL ARRANGEMENT". *(pending)*

**21c's strings, to keep.** On 21c-the-dream-first-kick-concert: "it's got some absolutely beautiful romantic string accompaniment
with some okay harp parts. I just don't want to lose that because I think it has something that my piece doesn't." What it has:
- one section at a time flows in eighths through the chord while the others hold, and they hand the line on (violins and
  violas a bar each, bars 31-36; cellos alone for six bars, 37-42; again 51-63 and 83-90);
- violins that sing in the dream, taking a harp phrase and holding it (bars 4-14), over quiet violas;
- basses that move by half steps under slow upper strings (bars 15-30).
In his piece the strings only hold, about 2 notes a bar in all to 21c's 5, and the violins and violas rest through the dream.
A copy is in the app folder as "5 - 21c the dream first (keep the strings)".

In the full arrangement the violins hold their B through bars 1 to 3 ("Let's fill it"), where his file has them rest. In the dream
the harp is 5 dB up and the kick 7 dB down (`IN_DREAM`), so that nine kicks a bar do not cover the tune.

### Clips from the full arrangement

New clips go on the Score app's "To listen" list (`continuo/listening.py`); his notes come back through
`python -m continuo.listening`.

**What Kyle heard:**
- The right-hand piano "needs to be a touch louder": +2 dB (`RIGHT`).
- The dream melody isn't for the harp. "That is maybe the most important melody of the piece. And because it's so
  simple, it needs just the right instrument to carry it." `audition.py` plays it on 23 instruments.
- The dream's strings: half Muse Strings, half synth (`FUTURE`).
- tremolo-3-climb-strings: "too spooky, like eerie ... it needs to be softer. I do like the climb. It's a great opener,
  but it just gets lost. It's got to build to something, even if that means we have to add something new." `climb.py`.
- tremolo-2-opening-synth gave him the idea of a sound "going closer and farther from a microphone ... The rhythm is in
  the warbling." `warble.py`.
- guitar-low-1-crafter and -2-mdm: "completely off the beat". They rocked a triplet early against his left hand. "I still
  think this piece needs guitar", perhaps on the low strings. `low_guitar.py` now plays his own notes.
- pizzicato-climb: "Pizzicato is cool. Not here, though."
- The kick's rhythm in the dream is "really powerful" but lost on small speakers: a synth doubles it in `pulse.py`.
- The dream again somewhere, with no pedal and a staccato sound, "same notes, but a whole different sound": `dry_dream.py`.
- "The whole piece needs to be fleshed out a little bit. Some of my ideas need to be repeated with new instruments."

**His notes on the first 42 clips in the app** (Dec 25 to 26), and what was made of them:

| clip | what he said | next |
|---|---|---|
| Climb with violins, harp, both | "This could work but maybe as a callback not an opening." The violin overpowers the right hand; the harp is barely heard | rebalanced: `climb.py` |
| Warble that speeds up on G+ | "Doesn't work here but I like the idea": in time with the dream's kick? | kept for later |
| Warble, five against three | "drop it" | dropped |
| Warble on the kick's rhythm, dream | "This is good." Less staccato, ring more, louder | `warble.py` |
| Synth pulse on the kick's rhythm | "Good, hold out the notes longer and louder"; small speakers show "we need it" | `pulse.py` |
| Low guitar | Muse nylon is the "only one in the set that works but much too quiet"; the others "suck" | `low_guitar.py` |
| Dream melody: solo viola, octave lower | "I think this works" | leads in `second_round.py` |
| French horn | "Pretty but the slow attack means it can't lead, maybe it can accompany" | accompanies the viola |
| Flute | "Pretty", but too high: "it should accompany lower". "Another note would start before the first note would end" (it had the pedal's lengths) | accompanies, low, in half notes |
| Nylon guitar | "Maybe but with chords not notes" | his tune on rolled chords |
| Marimba | "Yes, but maybe as a repeat, a callback later" | for a second dream |
| Glockenspiel | "maybe" | |
| Synth, warm lead | "What would this sound like playing one of the dream's arpeggios?" | the fives, and the threes |
| The other sixteen | "didn't do much for me" | dropped |
| The dream dry: piano, cellos and marimba, sequencer | "All of these fun. Good go with all of them." | all three go in |
| 21c's bars in his piece | "Lovely beautiful but the harp is off beat with the string"; "both the short and long work" | strings on the beat; piano or viola for the harp: `way_home.py` |
| Gershwin's inner line | "Yes this is what I liked. And I think already our piece has a lot of this." | |

**His notes on the next 14** (43 to 56):

| clip | what he said | next |
|---|---|---|
| Tchaikovsky's horn sigh | "Yes this is it. Not sure if or how we'd get something like this into our piece. Sometimes too many ideas can make a thing worse." | left out |
| Warble and pulse on the kick | "I like both." Loudness "matches with melody". "Everything combined could be a cacophony of beauty. We can get there by adding layers at a time or playing parts in isolation. Also repeating." | the shape of `journey.py`'s dreams |
| Viola with French horn | "Can't hear it, string quieter, horn louder" | horn up, strings down |
| Viola with flute | "Don't like flute here" | out |
| Warm synth on the fives, on the threes | "would it be crazy to fade between them which hand it gets?" | it crosses from hand to hand |
| Low nylon, louder | "When I said louder you knew I just meant the guitar right?" (the kick had risen with it) | only the guitar |
| Dream melody in guitar chords | "We keep this. We need some lower strings to ring too." | the two lowest strings ring through the bar |
| Climb: violins; harp; both | "Try the warm synth"; "harp too quiet"; "Yeah I like it" | synth and harp, harp up |
| 21c's bars: piano; solo viola | "Better"; "too close... too breathy, it's not gentle" | piano |

**Putting it together** (`journey.py`). "We still don't know how this is all going to be put together." "If this ends up being 8
minutes or something like that, and it keeps the listener engaged, and it doesn't feel like it gets lost, but it takes the
listener on a journey, with themes coming back, getting redeveloped, respoken with new instrumentation, I'm okay with all that."
Draft 1 is 105 bars, 6:34:

| from | section | his bars | who has it |
|---|---|---|---|
| 0:00 | The past | 1–8 | piano; the low nylon doubles his left hand in bars 3 to 5 |
| 0:30 | Opening up | 9–16 | as he wrote it; the climb is still small |
| 1:00 | The future | 17–24 | harp tune, strings turning to synth |
| 1:30 | The dream gathers | 25–26 twice, 27–34 | kick alone, warble, left hand, viola tune, then right hand |
| 2:15 | The dream on guitar | 27–36 | guitar chords have the tune; the synth crosses hands; the pulse joins |
| 2:52 | 21c's passage, and the first tune in E♭ | 21c 9–20, his 8 | violins and piano |
| 3:41 | The climb again | 9–16 | warm synth and harp, the big one |
| 4:11 | The dream dry | 27–34 twice | piano, then plucked cellos and marimba, then sequencer; the marimba takes the tune |
| 5:11 | The dream, everything | 27–38 | viola and guitar, horn, both arpeggios, warble and pulse, then it thins |
| 5:56 | Coming home, ending | 39–48 | as he wrote it |

Left out on purpose: the horn sigh, the glockenspiel, the warble that speeds up.

**The form as he wrote it** (48 bars, 3:00):

| bars | section | what's in it |
|---|---|---|
| 1–8 | The past | the first tune, in long notes, over rocking triplets; ends open on D7♭9 |
| 9–16 | Opening up | the climb D D♯ E F to Cmaj9, and the falling figure G F♯ D E B (bars 11 and 15) |
| 17–24 | The future | harp takes the tune at 16.5; A7/C♯ turns to D |
| 25–38 | The dream | five against three; the tune is in 27–36 |
| 39–46 | Coming home | a new tune over new chords; the triplets return in 45–46 |
| 47–48 | Ending | G |

What is strange: the first tune never comes back, not even in Coming home; the climb happens once; the dream's groove
stops as soon as it's established.

**Ways to answer those, not agreed yet:**
- *21c's heartbreaking part.* "A violin line and a dream sequence with completely new chords moving into a grandparent
  section that also sounds new." That is 21c's bars 9 to 20: Cmaj9, G♯m11 and B♭13sus under the violins' D E B, D♯ B, B♭,
  then his own first tune in E♭. `way_home.py` puts it between his dream and Coming home: his D9sus steps down to Cmaj9,
  and 21c's Am7♭5 goes through his own bar 8 (D7♭9) to G/B. It also brings the first tune back.
- *The dream dry* (`dry_dream.py`), as a second dream. The cello plucks are one new place for the pizzicato.
- *The climb a second time*, bigger, into the dry dream.
- *Something that yearns while his tune holds.* "There's something in it that I feel like is missing in our piece." Two
  models, for study only, none of their notes in our music:
  - `yearning.py`: the inner line under Gershwin's Rhapsody in Blue love theme.
  - `sigh.py`: the horn sigh under the love theme of Tchaikovsky's Romeo and Juliet, read from the 1880 full score (IMSLP
    878034, public domain), bars 389 to 398. The horns fall by step twice a bar, and the pair itself sinks: B-A, A-G♯,
    G-F♯, F♯-E, E-D♯, E-D, D-C♯. They keep moving in even quarters while the tune holds its long notes. It comes first at
    bar 213 in D♭, one horn alone under flutes and oboes, with murmuring strings.

Draft 1 is clip 57 on "To listen", with its sheet music (`journey.py score` writes only that). It is composed in Python,
from Kyle's MuseScore file. The kick keeps one level throughout while the other parts are moved section by section;
the dream with everything measures as the loudest section. No gaps or clicks at the joins. Kyle hasn't reacted yet.

**Kyle's notes on draft 1, and the plan for draft 2.** Measures are draft 1's. "Clip" means he picks by ear first.

| where | what he said | draft 2 |
|---|---|---|
| start | "opens a bit abruptly ... a little intro or a little quiet" | two bars: strings fade in on G, the triplets alone, and the coming-home gesture (D B G, D) once on soft piano |
| 2–3 | "strings are still absent" | violins climb D D♯ E over their held B |
| 3–8 | guitar "so quiet"; "can't just cut out at measure 6. It at least needs to resolve" | louder, on through the D7♭9 to the G of 9 |
| 7 | piano's A on beat 3 "sounds a bit electronic" | the A measures nearly pure, its two sides barely alike; bring them together, or another touch or piano |
| 17 | into the synth strings "too quickly ... almost like it sneaks up on you" | from 9 to about 20 (it took one bar); every other change gradual too |
| 21–23 | the harp shouldn't carry it; nor strings | warm synth, overlapping the harp in 20 |
| 29 | viola "too harsh" | clip: the viola softened, a section, a horn |
| 37 | low guitar strings "a lot louder"; synth "a bit louder"; guitar's first chord "abrupt" | low strings recorded apart from the tune; synth +3 dB; low strings start in 35 |
| 37 | perhaps drop the piano, but "something needs to take the other hand" | clip: with it, or the synth on both hands with a sound for each |
| all | pulse "a tad bit louder" | +1.5 dB |
| 45–46 | the viola can't play the repeated E's; "needs to resolve to something in 47" | guitar keeps the tune, down to D over a soft C chord |
| 64 | can't hear the harp: "too low or too quiet" | up an octave, +4 dB |
| 68 | abrupt: fade things, or "a bit of a rest" | one extra bar ringing out, no kick |
| 72 | the marimba has a hand and the melody | marimba the threes, plucked cellos the fives, dry piano the tune |
| 72 | the piano's low note to double the kick pedal, perhaps an octave up as well | on every kick, short, the upper octave louder |
| 76 | the deep piano wants "a rhythm of its own" | beats 1, 2½ and 4; with the kick's hits too from 80 |
| 76 | not the marimba; plucked cello? | clip: cello alone, or with a quiet harp two octaves up |
| before 84 | the dreams go on "for too long"; call back to something | eight bars of the first tune, soft piano and real strings, with the coming-home gesture in its gaps |
| 84 | "way too loud. You don't need to bump the volume" | no section is turned up; parts enter over the first bars |
| 84 | everything at once "might be too much"; guitar to "lead a driving rhythm" | one player a job: viola tune, guitar the kick's rhythm (clip), piano five against three, horn late; no pulse, warble or warm synth |
| 84 | viola can be "really beautiful", but no control: harsh, breathy | one dynamic a phrase with a swell, chosen joins, several takes |
| 92–93 | can the viola play it? "open to ideas" | viola holds the E, guitar plays the quick ones |
| 96 | "We need it sooner ... little teasers", like Tchaikovsky | its gesture once in the intro, twice in 47–52, three times before 84; whole only at 96 |
| end | "The final harp note can be a whole note" | whole, and left to ring |

He asked that nothing be edited while he listens: a new version gets a new name, and the one he has open stays as it is.

`choices.py` renders the open choices, cut from draft 1 with only the parts in question replaced: clips 58 to 65. In draft 1
the viola's velocities wandered between 44 and 58, which `muse.play` turns into markings that flip between pp and p from note
to note; `phrased()` gives the tune one marking. Muse guitars play at one loudness whatever the velocity, so the guitar's
low strings and light strokes are separate layers.

**His picks from the clips** (58 to 65): the horn leads the first dream ("I love it"), backed by the viola softened even more; the
viola section "doesn't work"; the guitar's dream without the piano; at 76 no rhythm of the deep piano's own ("have the piano double
the kick"), and the plucked cello is "too close to synth so it gets muddied. Let's keep looking"; the guitar on the kick's rhythm
needs its follow-up notes louder. Later, on hearing draft 1 again, he thought he had been "too harsh" about the viola.

**Draft 2** (`journey_2.py`, 128 bars, 8:00). He would not cut any of the dream, but break it up: "Sounds like the future section
needs to be doubled somewhere."

| from | section | who has it |
|---|---|---|
| 0:00 | Before | strings from nothing, his triplets, the first hint of Coming home |
| 0:08 | The past | as draft 1; violins climb with the cellos; the low guitar goes on to the G of the next section |
| 0:38 | Opening up | the synth starts to creep into the strings |
| 1:08 | The future | the warm synth takes the tune from the harp at his bar 21 |
| 1:38 | The dream gathers | horn, the viola far behind it |
| 2:22 | The dream on guitar | no piano; the synth has both hands; the guitar finishes the tune and lands on D over C |
| 3:00 | 21c's passage; the first tune in E♭ | two hints on the harp |
| 3:49 | The climb again, then a bar of rest | harp an octave up |
| 4:22 | The dream dry, first half | piano, then cellos and marimba with the piano still on the tune; the low piano doubles the kick |
| 4:52 | The future, again | horn, both piano hands on the nylon guitar, bowed strings only |
| 5:22 | The dream dry, second half | the sequencer alone in front, its sustain pedal going down and up; no tune (which pedalling is his to pick) |
| 5:52 | The first tune, remembered | 21c bars 15 to 22, "touchingly beautiful", a third up: his tune at its own pitch in G; three hints |
| 6:22 | The strings build, again | 21c bars 11 to 14, "absolutely beautiful", a third up, so that they arrive in G |
| 6:38 | The dream, everything | viola, driving guitar, piano five against three, horn in the second half; no pulse, warble or synth |
| 7:22 | Coming home, ending | his |

No section is turned up. A part's level is set once, against the past's piano and the kick. `journey_2.py record NAMES` plays layers
in separate processes: eight at a time takes a few minutes where one after another took over ten.

**The sequencer with a pedal** (`choices.py pedal`, clips 66 to 71). His idea for draft 1's bar 76: "the pedal on and off every quarter
note ... a real fading in and out effect, like a bit of a wobble". Three ways: a quarter down and a quarter up; down and up inside
every quarter; a smooth wave between dry and ringing. With the harp's tune over it: "Drop the harp so I can hear it better. I think
if we do this it needs to be the focus, another melody on top is too much." So the section has no tune at all.

More from hearing draft 1 again: the strings' build at 49 to 52 is "absolutely beautiful" and the piano after it "touchingly
beautiful", and neither came back (now both do); the triplets at 59 build and are dropped without intention (now three bars of them, then
a bar of almost nothing); the left hand at 101 is "a tad too quiet" (now 2 dB up, growing to 4). He asked for each draft's sheet music
to say what was changed and why: `CHANGED` in `journey_2.py` prints NEW and CHANGED over the measures.

## Kyle's notes on draft 2, and the plan for draft 3

| where | what he heard | plan |
|---|---|---|
| all | "the transitions are too abrupt" | a handover at each: something old rings on, something new starts a bar or two early, levels move gradually |
| 3 | not sure the heartbeat should start here: "build up to it or bring it in later" | fade in from about 9, full at The future (19) |
| 5 | guitar still too quiet: low notes "have to be boosted more than the high notes" | low notes lifted most, some string sound; the same check on every other low part |
| 5 | "the piano is so quiet and soft I can't even hear the melody" | his tune replayed firmer and on top; left hand and violins back; guitar set against the tune |
| 5 to 10 | the guitar copies the left hand exactly; it should do the same thing "but it doesn't have to hit all the notes", or play chords | `opening_guitar.py`: he picked 2, one chord a bar |
| 11 | the synth strings do not creep in, "the change is abrupt" | fade even in dB, from about 8 to 23 (it was even in amount, so nearly all of it came in the first bar); the triplets thin out, the guitar's chord rings on, the strings change notes at different times; check the other synth fades |
| 11 | "Piano's too quiet" | the opening's fix goes on through Opening up |
| 23 | the synth "comes out of nowhere": quieter, or an octave down | the warm synth plays 23 to 25 an octave lower (from E4 it leapt to C6) and comes in gradually from 21 |
| 28 | he likes the pulse fading in here, but it "just comes in sharp at the end" | it went from silence to full in one bar, and was only heard in the last beat of it: start just audible at 27 (about 30 dB down) and rise 5 dB or so a bar to full at about 33, under the horn |
| 37 | the guitar's way in is not heard at all: "bring it in with some chords building up in dynamics up to the level of where it starts" | strummed Am11 chords instead of single low notes: one in 37, two in 38, then quarter notes at its end, each stronger, the last just under the tune's first note at 39 |
| 31 to 38 | horn and solo viola together: "devastatingly beautiful, flawed in just the right human way. Maybe we want to hear it just once more. Or maybe once it's just enough" | leave these bars exactly as they are; a short echo, those two alone, at 115 to 118 on the way out of the big dream, easy to take out |
| 50 | the hint of Coming home: "it can't work if it's just one measure out of the blue" | it grows out of the guitar's last phrase and into the strings' build at 51, or it goes; the hints at 2 and 95 to 98 checked for the same |
| 62 | "that drop does not work at all" | `climb_join.py`: the triplets run on into the climb and the heartbeat never stops; his to pick |
| 69 | the harp's "funky rhythm": the pickup triplets into The future are played across the climb's even eighths, though a rest follows and not The future | take them out of 69, and put them at 78, where The future does return and had no way in |
| 71 | "double the heartbeat rhythm with pizzicato cello"; the tune "has gone on too long ... we might just want a bit of the texture", or a horn: "I'm a little lost in this part" | `cello_heart.py`: texture only, or with a distant horn; his to pick |
| 77 | the piano's upper octave changes register and "has a weird ringing sound" | the A2 recording's 330 Hz is cut and its top softened, here and at 93 |
| 84 to 85 | "the horn carries the melody so beautifully" | don't touch: same recording, level and accompaniment, also when the joins at 79 and 87 are smoothed |
| 87 | "drop the pedal down, pedal up thing"; instead "pull out that syncopated rhythm buried in the polyrhythm, and we give it to something like maybe the warm synth". He no longer means to write a tune here himself | `buried_tune.py`: two ways of finding it, the sequencer dry, heartbeat and low piano 3 dB down; his to pick |
| 88 | no piano here again, but "something back the 16th note rhythm"; "hearing the pulse again here would be nice" | the pulse has the heartbeat's rhythm and the piano is out, 87 to 94 (`buried_tune.py backing`; a muted guitar beside it to compare) |
| 95 | the join is "so bad, it's as if something broke" | `join_95.py`: sequencer, pulse and heartbeat fade out over the new chord, strings from 93 |
| 95 to 102 | the harp's hints are so high that they ask to be continued; "maybe we just ... have the piano and the strings", the "first quietness we've gotten in a while" | no harp here, right hand up 10 dB and left up 2; measure 2 is the only early hint of Coming home left |
| 103 to 106 | the join "comes out of nowhere", and the bars "just don't work. They either need to be reworked or dropped" | dropped: `into_dream.py` goes from 102's D7 to the dream at 107, with the build under the piano's last two bars. The strings' build he loves stays at 51 |
| 107 | the tune to the horn "instead of the viola, or I'd be willing to consider doubling them again" | `dream_horn.py`: both ways, his to pick; the last held notes at 115 go to whoever has the tune |
| 107 | the guitar "really needs to be more plucky ... it is carrying the rhythm. Be careful not to overdo it, but you gotta hear it" | sharper attack, shorter ring, 1.5 dB up; no added treble (`dream_horn.plucky`) |
| 107 | "drop the arpeggio and give more to the violins and viola section ... halfway between the strings and the synth ... have a little bit of motion" | `dream_horn.py strings`: no piano, two violin and two viola lines, half bowed and half synth; how much they move is his to pick |
| 111 | the horn "I could barely hear it" (it had a low line under the viola) | that line is gone; the horn has the tune from 107 and the strings are set under it |
| 115, 116 | the guitar's three quick notes at the end of the bar: "way too loud, way too plucky" | much softer, a flicker under the held note, or gone, as in the clips, where the guitar has faded by then |
| 117 | the solo viola's fall through three Ds "can't really handle that. It just doesn't sound very natural" | `dream_horn.py fall`: the horn has all three, the viola holds one quiet D behind it |
| 119 on | of the horn at 84: "definitely don't touch, but it might be add somewhere else. I'm not sure" | maybe: a short horn phrase answering the harp in Coming home. Count the horn's moments first (31, perhaps 73, 79, perhaps 115): too many and none is special |
| all guitars | "bump the bass and drop the treble" | `guitar_eq.py`: how far is his to pick; no added string sound |

A review by a separate Claude, its main measurements checked against the levels: the finale (107) is quieter than the climb and the
guitar's dream, and the violins stop as it arrives (bring them in high at 111, no turning up); the harp covers his tune at 66 to 69;
the viola's held E at 115 is lost under the guitar; the kick and low piano are as loud as the sequencer at 87; The future's return
at 79 lacks the run into its tune.

**His picks from the clips, and what he heard in them.**

| clips | what he said | in draft 3 |
|---|---|---|
| 73 to 75, opening guitar | "I like 2 best" | one chord a bar |
| 76 to 78, guitar EQ | "2. Warmer that's the one I want" | all guitars but the driving one, which has its own |
| 79, 80, no drop at 62 | "1" | straight through |
| 81, 82, no piano tune at 71 | "We can go with one but the piano needs to be brought down and the cello brought up" | texture only, piano down 4 dB, plucked cellos up |
| 83, 84, one more horn | "1 is better but the guitar is struggling with the rhythm here" | the horn has the last notes at 113. The guitar's main strums were within 10 ms of the beat, so it was the voicing, as he said of clip 95. The clip's guitar has gone with the bars it struggled in |
| 85, 86, hidden rhythm | "Close but not quite there, let's try the pulse instrument instead" | where the patterns meet, on the pulse synth, from 91 |
| 87, 88, no piano at 87 | "I like the pulse and we can just drop the warm pad entirely" | the pulse on the heartbeat, no warm synth |
| 89, into the gentle piano | "feels like a cheap trick. The sequencer needs to find a way to end so the other thing can fade in" | two new bars (95, 96): fives and threes thin out until only the notes where they meet are left, and land together on the piano's first chord |
| 90, into the big dream | "Too much happening all the instruments can't stay in sync" | only piano, held strings and heartbeat |
| 91, 92, who has the big dream | "Horn alone is best" | horn alone |
| 93, 94, strings in the big dream | "Hard to say, once it's only horn and guitar is better I'll have a strong opinion" | horn and guitar for four bars, then the strings join |
| 95, the horn's fall | "bring out horn a bit more"; "Viola low strings aren't good in the synth so drop it the horn can carry"; the guitar's rhythm that doesn't start on the downbeat; then "I'm not even sure if it's the rhythm, it's the voicing of the notes. It doesn't sound natural for guitar" | no solo viola in the big dream, horn up. Real chord shapes with open strings, the quick strokes on the top strings only; plain chords in 109 and 110 |

**Draft 3** (`journey_3.py`, 126 bars, 7:52): the strings' second build is gone and the sequencer has an ending, so everything from
"The first tune, remembered" on has moved: that is 97, the big dream 105, Coming home 117, the end 125.

**A review of draft 3's form** by a separate Claude, from the notes and levels; Kyle has yet to say what he wants of it. (1) The climb
(62) is about 2 dB louder than the big dream (105), whose violins swell up to it and then stop; hold a quiet high violin note through
105 to 108, bring the violins out from 109, the climb down 2 dB. (2) 19 of the 27 bars from 70 to 96 have no tune; it would cut 71 to
74, which he asked for, so that is his to judge by ear. (3) The ending answers the harmony but no main tune comes back; two more bars
with the first tune's opening on the soft piano. (4) 113 to 116 sag; hold the horn's last note into 117.

## Kyle's notes on draft 3, and the plan for draft 4

| where | what he said | plan |
|---|---|---|
| 2 | "We can drop the right hand on measure 2" | strings and his left hand's triplets only, so the tune's first note at 3 is the first the right hand plays. Coming home then has no hint before 117 |
| 5 | "Measure 5, guitar, still too quiet", the third time | `louder_guitar.py`: up 5 or 9 dB, nothing else changed; his to pick. It was 3 to 6 dB under all the rest together |
| 11 | "The left-hand piano is doing something funky" | my added triplets, seven of them scattered over 11 and 12 against his quarters: out. His left hand as he wrote it; the ringing guitar chord and the strings changing one after another carry the join |
| 21 | the warm synth an octave lower: "I can't hear it at all. So let's bump the octave up again and maybe fade into it or drop the volume a little bit" | back in its own octave, 2 dB softer than in draft 2, fading in from 21 |
| 27 to 31 | "The pulse fades in too late ... it needed to fade in sooner, not later" | heard from 27, full at 31 where the horn comes in |
| 71 | "The instruments are the correct volume relative to each other, but overall it needs to be louder" | everything 4 dB up; 75 to 78 with it, or it would drop there |
| 75 | "I don't think the piano works here. Marimba has to be quieter. Cello has to be louder. Maybe the pulse can go here"; then of the marimba: "Is that the only place where we have the marimba at all? We might just want to drop it" | no piano, no marimba anywhere, cellos up 4 dB, the pulse on the heartbeat's rhythm |
| 75 | "It's been some time since we've heard a melody at that point. So maybe we want to bring something in" | `melody_75.py`: the dream's own tune on a far horn or the warm synth, or no tune; his to pick |
| 79 | the guitar is "not as warm as it was in the beginning" | played the same way as the opening's, its low notes lifted too, and the tone of the two compared |
| 87 to 94 | "The pulse synth does not have to play the hidden rhythm. You can drop that"; its growing is fine "but it gets too loud"; "Maybe a little horn? Not sure. A lot's going on here"; "Maybe that part could have some strings, some of the favorite string parts that I liked" | hidden rhythm out, the pulse 4 dB lower at its loudest; `horn_87.py`: as it is, with a far horn, or with the shape of the violins' line at 51 |
| 95 | "I don't like how the synth ends there. Maybe we just fade it out to nothing, like it keeps going while we're fading the strings in" | both patterns, the pulse and the heartbeat go on through 95 and 96 and fade evenly in dB; strings from 95 |
| 104, 105 | "The guitar can carry the chords, but something else has to double the rhythm. Not sure what" | two ringing chords a bar; `rhythm_105.py`: the plucked cellos or the pulse synth on the rhythm |
| 109 | "I love when the strings come in at measure 109. Let's see if we can keep bringing them in earlier" | from 105, very soft, growing to where they were at 109 |
| 3 to 12 | clips 97 and 98, the guitar up 5 or 9 dB: "Let's go with 1. Up 5." | up 5 dB |
| 1 to 32 | clip 99: "This works" | kept |
| 75 | clips 100 to 102: "Let's go with 1", no melody | kept |
| 87 | clips 103 to 105: "It still crescendos too loud. Are you sure the pedal isn't held down? Strings are best but they don't do anything great here. We shouldn't come up with anything new. Should be something that we've liked before." | no pedal: each note is silent in 0.3 s and the level is flat; the swell was the fade-in. Synth and pulse 4 dB down and rising 4 dB, not 9; the big dream's own strings, on the same chords |
| 105 | clips 106 and 107: "Let's go with cellos but needs to be louder" | plucked cellos, 4 dB up |
| all | draft 4: "For my part, I'm happy with draft 4." | three outside reviews (form, notes, mix) for polish only; draft 4 is the one to go back to |

## The reviews of draft 4

Kyle, of draft 4: "For my part, I'm happy with draft 4." They asked for three outside reviews by other Claudes "to look at it a new way and see if
there's anything we've missed", polish only: form and flow, notes and playing, mix and sound. Draft 5 (`journey_5.py`) is what came of them:

| Measure | What | Why |
|---|---|---|
| all | 2.4 dB louder, by a limiter on the heartbeat's strongest hits | about 15 hits held the whole piece down |
| 59 to 62 | the piano's tune rises sooner | the triplets were 4 dB over it |
| 62 to 69, 107 to 111 | the climb 1 dB down, the big dream up to 1 dB up, all parts together | the climb was louder than the dream that tops it |
| 90, 108 | the lower violas hold E | C sharp was held against D |
| 95, 96 | the big dream's strings settle on G and ring; the held strings come in higher | the strings stopped dead and the total dipped |
| 105 to 108 | the cellos hold D | a mistake: moving the memory into G also raised the end of a note tied over into the dream, so they held F sharp |
| 105 to 112 | the plucked cellos swell 2 dB with the horn | two loudnesses, like a loop |
| 113 | the violins and violas hold their last chord and fade | they stopped at the bar line |
| 120 to 126 | the harp 3 dB up; the strings fade under its last note | it has the tune alone |
| the score | dynamics and hairpins, measured from the mix (`continuo/markings.py`) | Kyle: "having some kind of dynamics with crescendos or diminuendos ... would help me" |

Left for Kyle: the horn's last note held into 117 (`journey_5.py hold`; the note is theirs), and two bars at the end with the first tune on soft piano,
which two reviews suggested.
