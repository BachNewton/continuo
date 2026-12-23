# 29 · Strings worth listening to

**Goal:** make sampled strings sound good. Kyle, on the cellos and basses in project 28:
"This string synthesizer is so bad it's nearly unbearable." And: "The point is not to avoid
using strings, it's to figure out how to make strings sound better."

## What was wrong
The recordings are real players (VSCO 2 CE, free). Much of the trouble was in how we
played them, one separate recording per note:

| fault | measured |
|---|---|
| Notes speak late | the quiet cello recordings take 0.3 to 2.8 s to reach full level |
| Levels jump | neighbouring recordings differ by 10 dB and more; most of all the basses and the plucked notes |
| Every note begins again | no note flows out of the one before (VSCO has no connected notes) |
| Tone flips | one velocity step (62 to 63) swaps the quiet recording for the loud one |
| Nothing moves | no swell in a long note, no taper at the end of a phrase |

Tuning is fine: the bowed notes sit within about 5 cents.

## What we do now
`continuo/strings.py` plays a whole line instead of single notes: levelled recordings,
crossfaded joins with a short slide in pitch, one loudness curve for the line, and a tone
that follows it.

One cello line, dry (`verify.py`):

| | before | now |
|---|---|---|
| latest note | 0.52 s after its beat | none late |
| loudness spread between notes, dynamics aside | 1.7 dB | 0.6 dB (0.7 with phrasing) |

## The clips
`.venv\Scripts\python projects\29-strings\render.py` renders one plain line for cellos over
basses, about 20 s, to `renders/29-strings/`. Same notes, same loudness.

| clip | what changes |
|---|---|
| 1-before | the strings as they were in project 28 |
| 2-joined | in time, level, and notes that connect |
| 3-phrased | the same, with swells and tapers |
| 4-phrased-hall | the same, darker and in a bigger hall |
| 5-light-bow | phrased, from the quiet recordings only; loud is only louder |
| 6-some-weight | phrased, a third of the hard-bowed recordings mixed in where it is loud |

## What Kyle heard
**Clips 1 to 4:** "The sound is getting cleaned up, but I think it's in the sample. To me, it
sounds like someone pushing down on the string with the bow with a lot of force, creating a
very gripping sound on the string."

He's right. The library has each cello note twice, played quietly and played hard, and clips
1 to 4 use the hard ones for anything mezzo forte and up. Against the quiet recordings, the
hard ones have (median of 13 notes) 10 dB more at 4 to 10 kHz and 4 dB more at 1 to 4 kHz,
and on most of the low notes 3 to 9 dB more noise between the harmonics.

`press` in `continuo/strings.py` sets how much of the hard recordings a loud note uses.

| share of the sound at 4 to 10 kHz | |
|---|---|
| 1-before | -27.9 dB |
| 3-phrased | -29.0 dB |
| 6-some-weight | -32.4 dB |
| 5-light-bow | -36.5 dB |

**Clips 5 and 6:** "I'm not sure if cleaning up the audio is going to help. What I'm hearing
are slight improvements, but I think fundamentally it's the sample. That's the problem."

So VSCO 2's cellos are out, and no more processing: the fix is other recordings.

## Muse Strings
Kyle installed it from MuseHub (free, 5.1 GB). `continuo/muse.py` writes a staff out as
notation, velocities turned back into dynamics and hairpins, and MuseScore performs it to a
WAV with no window and no sound, about 6 s per staff. `7-muse` in `render.py` is the same
line on it.

- **Sections:** violins 1 and 2, violas, cellos, basses. Solo players for all but the bass.
- **It connects touching notes by itself.** Slurs change nothing.
- **Timing:** a note after a rest starts about 12 ms after its beat, then swells: 0.2 to 0.3 s
  to 70% of its level at ff, 0.3 to 0.9 s at p and mf. A soft bow start, not a delay, but a
  line that needs a crisp entry has to be written loud or accented.
- **Tuning:** within 10 cents. **Tone:** darker than VSCO 2 (centroid 302 Hz against 390 to
  480 for the other clips).
- **Trap:** without the sounds installed MuseScore plays its basic SoundFont and says nothing.
  `muse.play` checks the folder first.

**What Kyle heard:** "It's much better." But: "right now, no matter how it goes, the strings
just sound too grippy." His idea: back the strings with a synth, "a synthesis of string
samples and synth".

### The sections, low to high
Kyle also wants violins and violas, and every section's full register.
`register.py` renders both.

| section | range | |
|---|---|---|
| violins | G3 to E7 | in tune within 10 cents (checked to E6) |
| violas | C3 to C6 | the most uneven: up to 20 dB between notes marked the same |
| cellos | C2 to at least E6 | even |
| basses | C1 to C4 | in tune within 13 cents |

Played at the same marking, the violins sit about 4 dB under the cellos, so a tune in the
violins gets +4 dB.

## Strings with a synth inside
`continuo/hybrid.py` adds one synth voice per line, playing the same notes. It is a rounded
sawtooth that never restarts (Kyle dislikes notes cut off at each new note): it glides
between touching notes, follows the line's loudness, and opens up as it gets louder. Width
comes from slow phase drift, not detuned copies, which he hears as "too electronic".

| clip | synth against strings | |
|---|---|---|
| together-1-strings | none | Muse Strings alone, all four sections |
| together-2-warmed | 3 dB under | a soft, dark synth filling the body |
| together-3-half-synth | equal | strings rolled off above 2.5 kHz (violins 5 kHz) |
| together-4-mostly-synth | 8 dB over | strings only for life and movement, rolled off above 1.8 kHz (violins 3.6 kHz) |
| together-5-evened | none | as `muse.use` plays them: loudness evened note by note |
| together-6-evened-half-synth | equal | the same, half and half |

`range-<section>` climbs the whole range twice: strings alone, then the half-and-half blend.

**What Kyle heard:** even without the synth, "much better than the ones you sent me in the
past". The synth isn't "better or worse", it's "a nice stylistic choice. I could see different
pieces wanting to go more heavily on the strings or more heavily on the synth, or a mix".

**Decision:** these are our go-to strings, and the blend is chosen per piece.

## Using them
```python
muse.use(p)                                     # every string staff of a Piece
muse.use(p, "half")                             # with the synth: "warmed", "half", "mostly"
muse.use(p, {"vn": "strings", "vc": "mostly"})  # staff by staff; the rest keep theirs
```
Then `p.audio()`, `p.stems()` and `p.save()` as usual. Over the whole piece each staff is as loud
as what it replaces, whatever the blend, so an existing mix carries over. Finished parts are kept in
`renders/.muse`, so only a changed part is played again.

- **Rubato:** notes with their own times (`at`) are followed. Checked on the river
  (project 24): all 399 string onsets exact.
- **Articulations:** sus, pizz, trem and spic. Only sustained notes get the synth.
- **Loudness is evened out** (`muse.ride`). By itself Muse Strings covers about 38 dB from pp
  to fff, twice what our velocities mean, varies up to 17 dB between notes marked the same,
  plays a plucked note at the mark before its own, and ignores a hairpin across a rest.
  `use` rides the fader note by note so the loudness follows the velocities, and leaves the
  tone and the swell inside each note alone. `muse.play` on its own is the raw performance.
- **Crisp entries:** quiet notes after a rest swell in slowly. Write them loud, or spic.
- **Licence, unconfirmed:** the terms, as quoted on MuseScore's forum, allow the sounds
  inside a composition combined with other sounds, not on their own. Read musehub.com/eula
  before publishing anything.


## Other libraries, if it isn't enough
| library | what we know |
|---|---|
| BBC Symphony Orchestra Discover | about 200 MB, one loudness level per technique, needs an account and plugin hosting. Weaker than it looked |
| Tokyo Scoring Strings Free | cello and violin sections with connected notes, 2 GB, a plugin: needs hosting |
| Pianobook "Cello Ensemble" | three loudness levels, ribbon mic, plays in our sampler; needs a login |
| Philharmonia samples | many playing styles, but low-bitrate MP3 |

Not done yet: the plucked notes still have uneven levels.
