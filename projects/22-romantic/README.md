# 22 · A Romantic piece (Chopin, Rachmaninoff, Tchaikovsky)

## Kyle's brief (2026-12-12)
- **Energy and intensity.** The opening wakes you up and grabs your attention.
- **Rhythm:** syncopation and interesting rhythms.
- **Bass:** a bass that really drives the piece.
- **Avoid:** high violins that trill and screech while they sing.
- **Harmony:**
  - Dominant sevenths resolving to a minor tonic.
  - A flat-7 chord (♭VII) in the middle of a minor piece.
  - The "Hole in Your Heart" progression: C#m – A – F#m – B, which is i – ♭VI – iv – ♭VII.
  - Grant Kirkhope-style key changes and chromaticism (Banjo-Kazooie).

## Instruments, from the sample tour (project 21)
- **Piano:** Salamander, which has the most expressive dynamics. It carries the lead.
- **Low end:** cellos (Kyle likes them) and contrabasses, plus timpani.
- **Violins:** none high or exposed.

## Step 1: the opening gesture
`opening.py` renders three variants, about 11 s each, to `renders/22-romantic/`.
- All are in C# minor at 132 bpm.
- All use the progression i – ♭VII – ♭VI – V7 → i.
- The accents fall in a 3+3+2 grouping of eighths.
- The final tonic arrives an eighth early.

| variant | what |
|---|---|
| a-hammer | piano alone: driving bass octaves, off-beat chord stabs |
| b-engine | cellos and basses drive short bounced eighths, timpani on the accents, piano chords on top |
| c-plunge | a tonic crash, then piano, cellos and basses fall chromatically to a tremolo dominant |

## What Kyle heard
- **Openings a–c:** "C is the closest, but I don't even like that."
- **New direction:**
  - Piano only, written like a Rachmaninoff piano concerto.
  - Drop the Royal Blood progression.
  - **Open with the dissonance, the tension.**

## Step 1, take 2: piano only, opening on the tension
`piano.py` renders three variants to `renders/22-romantic/piano-*.wav`. Each one sits
on a G# dominant pedal with dissonance stacked on top (♭9, tritone, diminished 7th),
and C# minor is held back until the last chord.

| variant | what |
|---|---|
| bells | slow; a G# octave tolls on each downbeat while the chords above it grow harsher; the top line climbs; pp to fff |
| cascade | a dissonant crash across the whole keyboard, then octaves falling chromatically in a cross-rhythm |
| storm | the left hand rolls sixteenths on G#, the right hand plays syncopated 3+3+2 chord stabs; heard twice, the second time louder and higher |

**Kyle on bells:**
- "This opens soft and it's too derivative of Rachmaninoff. It should open loud."
- **New references:** Chopin's Fantaisie-Impromptu and Revolutionary Étude.

**What we take from them:**
- **Both:** a loud, held dominant-side chord at the start, then torrents of running
  notes.
- **Revolutionary Étude:** the left hand sweeps down and up across the keyboard while
  the right hand hammers octaves.
- **Fantaisie-Impromptu:** four against three. The right hand plays sixteenths over
  left-hand triplets, so the two hands never line up.

We evoke these qualities. We don't quote the pieces.

## Step 1, take 3: loud, Chopin-driven openings
`chopin.py` renders `renders/22-romantic/chopin-*.wav`. Each opens fff on a dissonant
chord.

| variant | what |
|---|---|
| torrent | the left hand pours sixteenths down and up the keyboard, accented every 3; the right hand hammers a falling chromatic line in octaves |
| four-on-three | the right hand winds chromatically in sixteenths over left-hand triplets on G#, building to the tonic |
| tear | both hands race apart in contrary motion, then hammer 3+3+2 over the G# bass |

**Kyle:** "They're doing too much. Too complex. If we can fall in love with something
simple then we've made something truly great."

## Step 1, take 4: one tiny idea
`simple.py` renders `renders/22-romantic/simple-*.wav`. Each is loud from the first
note, a few seconds long, and no more than a handful of notes.

| variant | what |
|---|---|
| two-chords | a dissonant dominant (G#7♭9) struck and held, then C# minor |
| sigh | bare octaves: A falling to G#, short then long, twice, then low C# |
| pulse | G# octaves in a 3+3+2 rhythm, then A grinding against them on the last hit |

**Kyle on sigh:** "This is interesting. Let's expand out this motif with some options."

## Step 2: growing the sigh
`sigh.py` renders `renders/22-romantic/sigh-*.wav`. Each option changes one thing.

| option | what |
|---|---|
| falling | three half-step sighs fall home: A–G#, E–D#, D–C# |
| mirror | the sigh twice, then turned upside down: B# rises to C# |
| offbeat | a low C# keeps the beat, so the long G# is heard landing off it |
| climb | the same sigh up three octaves, louder each time, then the low C# crashes in |

**Kyle on climb:**
- He likes it.
- Instead of resolving to the low chord, it should end in "a rapid descending arpeggio,
  something with an interesting rhythm, something that keeps trying to resolve tension
  and dissonance but just can't yet."

## Step 3: the climb, then a fall that can't resolve
`fall.py` renders `renders/22-romantic/fall-*.wav`. The climb is unchanged.

| option | what |
|---|---|
| diminished | a diminished 7th pours down in fast triplets, accents drifting across the beat; it stops on a low G# |
| bursts | three falling bursts, each one higher and longer, each stopping on B# (one step short of home); the last overshoots onto A (a deceptive cadence) |
| gallop | an uneven, stumbling fall whose long notes always land on a dissonance; it ends with A ringing over G# |

**Kyle on gallop:** "the closest to what I want but I don't just want to spell out a
dom7 chord."

## Step 3, take 2: a fall that is a line
`fall2.py` renders `renders/22-romantic/fall2-*.wav`. It keeps the climb, gallop's
stumbling rhythm, the dissonant long notes and the low G# ending.

| option | what the fall is made of |
|---|---|
| scale | runs down the C# harmonic minor scale, with its wide, exotic step from B# to A |
| sighs | the sigh motif sped up: half steps falling onto each long note, stepping down through an A major chord |
| shifting | each run is a different chord: G#7♭9, D major, a diminished 7th, then G#7♭9 again |

**Kyle:** "I still want a dom7, I just meant I don't want it to be the only chord spelled
on the way down." He also asked to see the sheet music update live: that is the Score
window (`Score.lnk`, `scoreview/app.py`).

## Step 3, take 3: the gallop fall through several chords
`fall3.py` is written in beats with `continuo.score`, so each variant also saves
sheet music to the Score window.
- **Each run fills exactly one beat** of sixteenth-note triplets: 4 + 2, 3 + 3 or 2 + 4.
  The long note lands somewhere different in each beat, so the rhythm limps.
- **Ending:** a low G# with A ringing above it, unresolved.

| option | chords on the way down |
|---|---|
| flat-seven | G#7, B7 (♭VII7), A add9 (♭VI), G#7 |
| neapolitan | G#7♭9, D major, G#7♭9, a diminished 7th on B |
| slide | dominant sevenths sliding down a half step at a time, G#7, G7, F#7, then snapping back to G#7 |

**Kyle:** fall-gallop "is still my favorite". It is now also written as a score:
`gallop.py`, which shows in the Score window. **Gallop is the current keeper.**

## Step 4: after gallop
**Kyle:** "Let's keep building from gallop, give me options."
- `gallop.py` now has `add_gallop()`, which places gallop at any start and in any key.
- `next.py` plays gallop unchanged, then each option starts at bar 4.

| option | what |
|---|---|
| drive | the bass engine starts: G# octaves in eighths, accented 3+3+2, under the sigh twice, then G#7 stabs. Still unresolved |
| arrive | the sigh upside down (B# rising to C#) finally lands on C# minor over a driving bass, then ♭VII (B), V7 (G#7) and home |
| lift | the whole gallop again a half step higher, now the dominant of D minor: the key slips up instead of resolving |

**Kyle on arrive:**
- "I like how this resolves to the C#m but I don't like how we continue with the driven
  left hand piano."
- "Instead I think I want to start driving with strings, cello and bass. Then the
  left-hand piano starts an arpeggio."
- "We need to come up with a better chord progression."

## Step 5: strings drive, the piano arpeggiates, three progressions
`arrive2.py` renders `renders/22-romantic/arrive2-*.wav`. Scores can now include
cellos and basses (`continuo.score.INSTRUMENTS`).

**Layout:**
- **Bars 1–4:** gallop and the arrival on C# minor, unchanged.
- **Bars 4–7:** cellos and basses drive spiccato eighths, accented 3+3+2.
- **Bars 8–11:** the piano's left hand joins with an eighth-note arpeggio.
- **Bar 12:** C# minor, everyone.

**Balance:** the strings were raised to match the piano's level, and the final chord
sits about 3 dB above the drive.

| progression | chords |
|---|---|
| falling | i – ♭VII – III – ♭VI – iv – ♭II – V7 – V7 (C#m B E A F#m D G#7) |
| lament | i – V6 – ♭VII – IV6 – ♭VI – ♭II – V7 – V7 (bass falls C# B# B A# A, then D, G#) |
| mediant | i – ♭VI – ♭IV – ♭IV – ♭II – ♭II – V7 – V7 (C#m A F D: chromatic mediants) |

**Kyle:** wants to hear the progressions alone, on piano, focusing on the bass line and
the lead voice.

`progressions.py` renders `renders/22-romantic/progression-*.wav`: block chords, two
beats each, with a bass octave and the lead voice on top. The bass and lead lines are
in its docstring. All three end with the lead rising B# to C# over V7 – i.

**Kyle:**
- All three progressions could work, but "I'd need a great melody."
- The left hand should play "an interesting rhythmic arpeggio, making sure to really
  carry the bass line."
- The right hand should play "a rhythmic counterpoint melody that's just the right
  balance of simple and complex."

## Step 6: melody over each progression
`melody.py` renders `renders/22-romantic/melody-*.wav`. It is piano only, with one
chord per bar.

**Left hand:** eighths accented 3+3+2. The bass is struck on beat 1 and again on the
"and" of 2. The last eighth steps chromatically into the next bass note, so the bass
line walks.

**Right hand:** two bar shapes take turns.
- **Sigh bar:** a long note, then the opening motif's half-step sigh.
- **Run bar:** a rest, three running eighths, then two quarters.

In "mediant" the sigh follows the chords chromatically: A–G#, B♭–A, G–F#, A–G#.

**Kyle on the melodies:**
- "These melodies suck, they don't go anywhere. They are confused and only work in the
  measure they're in. We've focused too much on trying to stick them to the sigh
  motif. Let's tell a story with the melody."
- The arpeggio "just repeats basically the same pattern... let's have it actually move
  up and down as a counterpoint to the melody, but anchoring with the bass."

## Step 6, take 2: a melody with a story
`melody2.py` renders `renders/22-romantic/melody2-{falling,mediant}.wav`.

**The melody** is one eight-bar line, with notes tied across the barlines:
- **Bars 1–2:** a question.
- **Bars 3–4:** the question again, higher.
- **Bar 5:** keeps climbing, and arrives at the climax early.
- **Bar 6:** the peak, D6, over the Neapolitan D chord.
- **Bars 7–8:** falls over V7 onto B#.
- **Bar 9:** home on C#.

**The left hand:**
- A root-position bass octave held through each bar.
- Then seven eighths in contrary motion to the melody in that bar.
- When a chord lasts two bars, the second bar turns the other way.

**Kyle:** "The left and right hand have some pretty awful dissonance, like you've botched
the harmony."

**Why:** `continuo.harmony.check` found 25 clashes in falling and 18 in mediant, for
two reasons:
- **Long or strong melody notes outside the chord:** A over G#7, C# over D, and D
  arriving early over F#m.
- **Left-hand notes ringing over the barline** into the next chord.

**Fix:**
- Those melody notes were rewritten as chord tones.
- The left-hand pedal now changes with each chord.

Only short passing notes on weak eighths remain: 2 in falling, 3 in mediant.

**Kyle:** "Melody still sucks." The piece is paused here (2026-12-14).

## Where it stands
**Keepers:**
- The opening: `gallop.py`, the sigh climb and the stumbling fall.
- The arrival on C# minor: the sigh upside down, B# rising to C#.
- Kyle's preferences for what follows:
  - Strings (cellos and basses) take the drive after the arrival.
  - Then the piano's left hand arpeggiates.

**Open:**
- **The progression:** any of falling, lament or mediant "could work".
- **The melody:** none works yet.
  - Bar-by-bar motif melodies "don't go anywhere".
  - The eight-bar story melody still "sucks" once its harmony was fixed.
  - Next time, try a different way in. For example, Kyle sings or describes a
    contour, or we study how a Chopin or Rachmaninoff melody moves over its bass,
    as in project 12. Don't keep generating lines.

