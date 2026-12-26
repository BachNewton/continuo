# 30 · A piece on YouTube: the sound and the picture

**Goal.** Get a finished piece onto YouTube with nothing lost that we could have kept, and give it a picture that
a music theorist and somebody who knows no theory can both enjoy. It must work for anything Kyle makes, not one
piece. Nothing has been uploaded.

## The recipe

```
.venv\Scripts\python projects\30-youtube\master.py piece.wav [film.mp4 | picture.png]
```

1. **Mix:** 48 kHz, 24-bit WAV, true peak at or under -1 dBTP. No compression or limiting for YouTube's sake.
2. **File:** `master.py` writes a **MOV: H.264 picture, 24-bit 48 kHz PCM sound**, sets the level with one gain,
   and checks the result.
3. **Before uploading, once per channel:** YouTube Studio on a computer, Settings > Channel > Advanced settings,
   untick **"Let YouTube enhance audio quality"**. It affects later uploads only.
4. **Upload unlisted first.** Look at right-click > Stats for nerds: the codec should be `opus (251)`, with no `DRC`, and
   the content loudness should be negative (not turned down). Listen, then make it public.

If YouTube ever refuses the MOV, use MP4 with AAC at 384 kbps. Measured, that costs at most 1 dB more error, and only above 4 kHz.

## The "weird compression" is a setting, not the codec

- **Stable volume** "balances the range between quiet and loud, continuously adjusting volume levels", and it is **on by
  default** for viewers ([YouTube][stable]). That is dynamic compression, and a quiet piece with a heartbeat is
  just what it would flatten. YouTube turns it off only for YouTube Music and official music videos.
- A creator can opt the channel's future uploads out; "viewers may not be able to use these features" then
  ([YouTube][enhance]). "May" is YouTube's word, so step 4 checks it.

## What YouTube does to the sound

| question | answer | how sure |
|---|---|---|
| Upload codec | The general page asks for MP4 with AAC-LC or Opus, 384 kbps stereo, 48 kHz ([1][general]). The music video page prefers FLAC or PCM, 24-bit, 48 kHz, and accepts .mov ([2][music]) | YouTube's own pages. The second is written for label partners; an ordinary channel taking PCM in a MOV is untested by us |
| What listeners get | Opus at about 128 kbps (format 251), or AAC-LC at 128 kbps (format 140); Opus at 50 or 70 kbps on poor connections. Some music has 256 kbps Opus for Premium ([list][formats]) | Community list, not YouTube |
| Does the picture's resolution change the sound? | We found no evidence that it does: sound is a separate stream with its own list of formats | Inferred |
| Loudness | Louder than -14 LUFS is turned down; **quieter is not turned up** ([2019][minus14], [2017][nerds]) | Measured by Ian Shepherd, years ago; YouTube publishes no figure |
| Peak | -1 dBTP is the usual advice for lossy delivery | Agrees with our test below |

## Measured on draft 1

`codec_test.py [wav]` encodes with ffmpeg at YouTube's bitrates, lines the result up to the sample and subtracts.
YouTube's own encoders may differ. "Error" is what is left over, relative to the music in that band.

| | Opus 128 | AAC 128 |
|---|---|---|
| level change, 30 Hz to 8 kHz | 0.02 dB or less | 0.1 dB or less |
| kick, 60 to 90 Hz: level / error | -0.01 / -27 dB | -0.01 / -38 dB |
| 1 to 4 kHz error | -23 dB | -22 dB |
| above 16 kHz | level kept, but mostly noise in place of the detail | 7 dB down |
| stereo width (side to middle) | within 0.2 dB to 16 kHz | within 0.1 dB to 16 kHz |
| quietest 10 s: level / error | -0.01 / -25 dB | -0.04 / -32 dB |
| last 6 s, the tail: level / error | 0.00 / -24 dB | -0.09 / -24 dB |
| true peak | 0.3 dB lower | unchanged |

- **Little is lost, and where there is little music.** Everything above 8 kHz is 45 dB or more under the whole.
- **Opus's error under 90 Hz is mostly not noise:** it hardly shrinks at 256 kbps. The likely cause is the
  encoder's high-pass at a few Hz, which shifts the phase of low notes slightly and leaves their level alone.
- **Peaks:** going in at 0 dBTP, Opus came out at +0.13 and clipped. At -1 the highest was -0.90. So -1 is enough.
- **Lossless upload against AAC 384 first:** error rises by 0 to 1 dB, all above 4 kHz. Against AAC 192: up to 4 dB.
  Lossless is free, so use it.

**The one real cost is level.** (Draft 2 is much the same: -22.6 LUFS, 8.6 dB under.) Draft 1 is **-23.1 LUFS with peaks at -1 dBTP**, so there is no room to turn it up, and
YouTube will play it 9 dB under a loud pop song. The peaks are few: in 94% of the piece they are under -7 dBFS.
Taking 3 to 6 dB off only those (mostly kick and piano together) in the mix would let the whole piece come up as much.
That changes the kick, so it is Kyle's to judge by ear. `master.py` never does it.

## The picture

**What Kyle asked for:** "Something that people who know music theory could appreciate. Also, people who don't know
anything about sheet music or anything about music theory could also follow along and enjoy." Then, on seeing it begin:
"What you're building is cool, but just remember it's something I want to work for lots of different things I make...
if we are going to go specific to the piece that inspired this, know that it's about passing down legacy. Think family trees and
heritage and heirlooms. But try not to do too much art. Focus on math and colors, geometry, the music."

| concept | the theorist gets | the newcomer gets | effort |
|---|---|---|---|
| **The roll** (what Kyle asked for first) | Every note, its length and how loud it was | The picture everybody already knows, with sparks | Working on every section |
| **1. The orrery** (proof made) | Pitch as a spiral, one turn an octave: chords are shapes, transposing turns them, half-step voice leading nudges one corner. Five against three as two polygons that meet every 15 notes | Shapes that draw themselves in time with the sound, a centre that beats, and a family tree of who had the tune | Working on every section |
| **2. The weave** (proof made) | Exact pitch and rhythm, with the counterpoint and cross-rhythm visible as wavelengths | You see what is coming and hear it arrive | Working; bands need care where parts rest |
| **3. The family tree, full screen** | The whole form as descent: each return of a theme, with its key, speed and changes | One tune growing into a family over the piece | Medium: `themes()` already finds it |
| **4. The living score** | Engraved notation, lit as it plays | Little, unless they read music | Medium: Verovio is here |

**The roll** (`roll.py`): a piano roll. Notes fall to a line, low pitches at the left and high at the right, as on a keyboard.
Each instrument has its colour, a note lights up as it crosses the line and throws sparks, and the line pulses with the kick.
- **A bar's thickness is how loud the note really was**, measured from the instrument's solo recording against that
  instrument's own loud, over 14 dB. So a quiet instrument at full strength looks as thick as a loud one. Notes one
  instrument plays together share a thickness, because the recording can't separate them.
- **Instruments on the same pitch at the same time lie side by side**, like strands of a ribbon. Together they get at most 1.6
  half steps of width, so they are thinner than the same notes would be alone. Draft 2 has 1,237 such pairs and River Under
  Ice 1,074; none cover each other. A few loud notes a half step apart still overlap (3 and 17 pairs).

- **A slide is a line joining two notes**, drawn at the moments it was heard. The score doesn't mark slides, so `slides.py`
  finds them in the solo recordings: a slide is one unbroken path through the pitches in between. On draft 2 the two warm
  synths slide all through the dream on guitar (143 to 180 s), and violins and violas once together, B to A at 86 s.
  Everything struck (piano, guitar, harp, marimba) came out at none, and so did all of River Under Ice. A half step is too
  narrow to hear this way; it, and any missed step, is filled in when most of the steps around it slide.

**`lanes.py`, set aside for later:** a roll with the chord's notes as bending lanes in place of a keyboard, colour by
distance from home on the circle of fifths, and the whole piece in small below, with arcs joining each return of a tune
to the time before (after Martin Wattenberg's "The Shape of Song").

**Words on the picture:** the score's section names are notes for the composer and are never shown. The orrery, weave and
lanes take a viewer's words from `titles/<piece>.txt`; the ones there are Claude's draft, for Kyle to rewrite. The roll has no words.

**Why the orrery:** the only one where theory *is* the picture rather than a label on it, and legacy comes from the
notes. When a tune returns, the shape its last owner drew is waiting in their colour and the new one retraces it, while the
tree at the left gains a branch. Concept 3 could be the ending: pull back and see the whole tree.

**Everything comes from the score** (MusicXML and its timing file); nothing is drawn by hand or set per piece:
- `piece.loops()` finds figures that go round, of 3 to 9 notes. The dream's five and three were found, not told.
- `piece.themes()` finds tunes that return in another part, key or speed, and who each came from. On draft 1:
  viola, guitar, piano, marimba (changed), marimba, then viola and guitar together; and the first tune's return in E♭.
- Draft 2 read without a change: its dream tune starts in two parts and goes to the guitar, the piano and back to the viola.
- Also tried on project 24, River Under Ice: the clarinet's tune passes to five parts at once in a new key.
- Limits: a tune needs 7 matching notes in a row, so a shorter or freely varied return is missed.

```
.venv\Scripts\python projects\30-youtube\film.py orrery "Short scores for Kyle/00 - The journey, draft 1" "The dream, everything" 31
```
`film.py SCENE SCORE SECTION SECONDS` writes `renders/30-youtube/proof-SCENE-SECTION.mp4`; `still 5 12` in place of the seconds writes pictures.
`ink.py` draws, `roll.py`, `orrery.py`, `weave.py` and `lanes.py` are the scenes.

**What Kyle heard and saw:**
- After the first two proofs: "See if you can figure out something inspired by a piano roll... I think we can do better. Also,
  see if this still works in sections that aren't just the dreams."
- On section names: they "are composer notes, but I think I would want to tell a different story. If someone is watching the video."
- Then: "just let's do a simple piano roll so we have that. We could do more fancy stuff later", with "particle effects and
  other fun colors", and "what if the thickness of the bar was relative to its velocity, its loudness?"
- On the roll: "It's good. The problem with this visualization is if there's multiple instruments on the same pitch, they can't
  be seen", and "it should come top to bottom", with the pitches across.
- "Are you able to detect which pitches slide? Because that would be nice to draw a line between them."
- *(the falling version: reaction pending)*

## Before anything goes public

- [ ] **Muse Sounds:** we have not confirmed that its terms allow this use, including a monetised video and others
      sampling the piece. Read the current licence first.
- [ ] **Naked Drums kick**, CC-BY 4.0: credit Wilkinson Audio, link the licence, say it was changed.
- [ ] **Salamander piano**, only if used, CC-BY 3.0: credit Alexander Holm, link the licence, say it was changed.
- [ ] **Every other library in the final mix:** list them from the final script and check each licence.
- [ ] **Content ID:** don't register the piece if it contains sounds others may also use, and expect that a claim is possible.

For the description, once checked:
> Kick drum: Naked Drums by Wilkinson Audio, CC BY 4.0 (creativecommons.org/licenses/by/4.0), edited.
> Piano: Salamander Grand Piano by Alexander Holm, CC BY 3.0 (creativecommons.org/licenses/by/3.0), edited.

[general]: https://support.google.com/youtube/answer/1722171?hl=en
[music]: https://support.google.com/youtube/answer/6039860
[stable]: https://support.google.com/youtube/answer/14106294?hl=en
[enhance]: https://support.google.com/youtube/answer/16619284?hl=en
[formats]: https://gist.github.com/MartinEesmaa/2f4b261cb90a47e9c41ba115a011a4aa
[minus14]: https://www.meterplugs.com/blog/2019/09/18/youtube-changes-loudness-reference-to-14-lufs.html
[nerds]: https://productionadvice.co.uk/stats-for-nerds/
