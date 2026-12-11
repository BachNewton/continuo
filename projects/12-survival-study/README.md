# 12 · Survival study (Muse, 2012)

**Goal:** understand how Muse's "Survival" (*The 2nd Law*; London 2012 Olympics song) is
built, measure it from Kyle's copy and its Demucs stems, and find out how much of it our
own instruments can play. A short excerpt for private study, not a recreation.

Reference: `references/Survival - Muse.mp3` (the 4:17 single version; the album version
adds a "Prelude", 5:15). Stems: `references/stems/htdemucs/` (4) and
`references/stems/htdemucs_6s/` (6: adds guitar and piano).

```
.venv\Scripts\python projects\12-survival-study\analyze.py tempo|chords|bass|vocal
.venv\Scripts\python projects\12-survival-study\bars.py [start end]   # chords per half bar
.venv\Scripts\python projects\12-survival-study\drumgrid.py           # drum bands per 16th
.venv\Scripts\python projects\12-survival-study\rhythm.py <stem> [htdemucs_6s]
.venv\Scripts\python projects\12-survival-study\render.py             # the study render
```

## Documented facts

- Written by Matt Bellamy, produced by Muse; released 27 June 2012 as the lead single from
  *The 2nd Law*; single 4:17, album version with "Prelude" 5:15. Played at the 2012
  closing ceremony. ([Wikipedia](https://en.wikipedia.org/wiki/Survival_(Muse_song)))
- Bellamy described it as strings, choir and metal
  ([Rolling Stone](https://www.rollingstone.com/music/music-news/inside-muses-wild-new-album-the-2nd-law-188701/)).
  First conceived as a duet with a pianist, which is why guitar and piano play at the same
  time; an early version had a choir and no lyrics
  ([NME](https://www.nme.com/news/music/muse-194-1272636)).
- Album credits: Bellamy guitar, keyboards, vocals, orchestral arrangements; David
  Campbell conductor and additional orchestral arrangements; engineers Adrian Bushby and
  Tommaso Colliva; recorded mainly at AIR Studios (London) and EastWest (LA). Who mixed
  this song specifically isn't confirmed (album mixers include Chris Lord-Alge).
  ([Wikipedia: The 2nd Law](https://en.wikipedia.org/wiki/The_2nd_Law),
  [MusicBrainz](https://musicbrainz.org/release/4ab8c9f5-f0cf-4847-81ff-5583721ee104))
- Backing-track sellers list 82 bpm and A#m / Bb
  ([Karaoke Version](https://www.karaoke-version.com/custombackingtrack/muse/survival.html),
  [Song Galaxy](https://songgalaxy.com/Multitrack/Muse/Survival-Olympics-2012/GLU1928.html)).
- Reception: The Guardian heard "swelling strings, battle drums, ludicrous falsetto
  shrieking and chugga-chugga guitar", and compared it to Queen.
- Bass gear (Status graphite bass, Pork Loin overdrive, Big Muff) is fan-compiled, see
  `continuo/wolstenholme.py`; unverified for this song.

## Measured (single version, bar = 2.93 s)

**Tempo and meter** (high confidence): 82.0 bpm, dead steady (click track), 4/4.
Downbeats found where the bass changes and the snare backbeat agree.

**Structure** (high for the boundaries, which every stem agrees on; names are ours):

| time | bars | section | what plays |
|---|---|---|---|
| 0:00 | 6 | Intro A | piano alone (Bb octaves, F→Gb on top), a held F4/Gb4 voice |
| 0:17 | 6 | Intro B | + "battle drums": big low drum on 1 and 3, snare 2 and 4 |
| 0:35 | 18 | Verse | bass and the gallop groove enter; piano eighths; low chanted vocal. 3 × the 6-bar cycle, no fills |
| 1:28 | 11 | Build | Bb pedal; distorted guitars enter (+20 dB); vocal climbs to Bb4, drops out 1:36–1:48, falsetto at 1:52 |
| 2:00 | 5 | Turn | Eb pedal, bass pumping octaves Eb1/Eb2, Eb → Eb7 = V7 of Ab |
| 2:14 | 14 | Chorus (in Ab) | the verse's progression a whole step down, major; vocal C4–C5, Fb–Eb sigh |
| 2:55 | 22 | Pedal / solo | Ab pedal, bass walks F–Gb–G–Ab every 2 bars; held Eb5 vocal, then guitar solo 3:04–3:52 with tom fills every 4 bars |
| 3:52 | 6 | Ending | vocal returns, climbs to a held Ab5 falsetto; continuous tom/snare 16ths; out at 4:12 |

**Harmony** (chords medium-high, tonic quality medium). Whole-song chroma: Ab minor/Eb
major estimates, because the song moves through Bb, Eb and Ab.
- Verse (and intro), 6-bar cycle, in Bb:
  `Bb5 | Bb5 | Ebm | Gb | Cb | Gb` = `i(5) | i | iv | bVI | bII | bVI`.
  The tonic is a power chord: the 6-stem piano and guitar show D and Db about equal, the
  vocal uses neither. Everything around it is from Bb minor, and Cb is the **Neapolitan
  (bII)** as a root-position major chord: the Romantic, Phrygian move. The pitch set is
  Eb harmonic minor (Bb Phrygian dominant), so it can also be heard as Ebm: V–i–III–VI–III.
- Build: Bb pedal with Gb/Bb and Ebm/Bb above it (bVI and iv over the pedal).
- Turn: Eb pedal → Eb7, the dominant of Ab. The song modulates **down** a whole step.
- Chorus, in Ab: `Ab | Ab | Db | Fb | Bbb(A) | Fb` = `I | I | IV | bVI | bII | bVI`:
  the verse cycle again, now with a major tonic (vocal sings C) and major IV.
- Pedal/solo: Ab pedal, Fm/Ab, Fb/Ab, G/Ab colour over it; ends on Ab.

**Melody** (CREPE on the vocal stem; low-medium confidence, octaves checked by section).
Range about E3–Ab5 (p5–p95 E3–E5). Mostly repeated notes and semitones: of the adjacent
note pairs, 154 repeats, 49 semitone steps, only a few leaps, mostly octaves at climaxes.
- Verse: chanted, low, narrow: F3–Gb3 with Fb/E below, on 16th-note syllables (vocal
  onsets on every 16th). The core motif is **5 ↔ b6 (F–Gb)**, the semitone the piano
  intro also plays.
- Build: climbs Bb3 → Cb4, then leaps an octave to a held Bb4; falsetto D5–F5.
- Chorus: C4 → C5, centred on Fb4–Eb4: the same **b6 → 5 sigh**, now in Ab.
- Climaxes: a held Eb5 at 2:56, a held Ab5 falsetto at 4:04.

**Drums** (high for the verse grid):
- Intro B: low drum on 1 and 3, snare and hats on 2 and 4.
- Verse onward: **the gallop.** Kick on 1, 1+, 1a, 2+, 3, 3+, 3a, 4+ (`X . x x . . x .`
  twice), snare on 2 and 4, cymbal on every eighth. 17 identical bars in the verse,
  no fills.
- Build, chorus: the same gallop with more variation; one-beat fills at section ends.
- Solo: a tom/snare 16th fill on beats 3–4 every 4 bars.
- Ending: tom and snare 16ths almost throughout.

**Bass** (high for notes and rhythm):
- It doubles the kick's gallop (onsets on 1 + a, 2+, 3 + a, 4+) and lets the notes ring,
  so it reads as a continuous pedal.
- It plays the roots, low: Bb1, Eb2, Gb2, B1. Into the 5th and 6th bars of the cycle it
  walks up chromatically in eighths: B1–Eb2–E2–F2–Gb2, then drops to G1–G#1–A1 into Bb1.
- Turn: Eb1/Eb2 octave pumping. Chorus: Ab1, Db2, E2, A1 roots with the same kind of walk.
- Tone: big sub, little above 250 Hz in the stem (bands below). The stem's fuzz top is
  partly lost to the Demucs split.

**Guitars, piano, orchestra** (6-stem split; medium):
- The piano carries the intro and verse, in straight eighths with weaker 2 and 4. It
  pedals Bb3 under F/Gb, Eb, Cb voicings.
- Guitars are almost absent until 1:28, then sit at the bass's level. They play
  palm-muted power chords on the gallop: eighths plus the "a" of 1 and 3. In the solo
  section they play 16ths and a lead.
- The 6-stem "other" (choir, strings, synths) is near silent except bursts at 2:16 and
  3:04–3:44. The choir in this single version is mostly blended into the vocal stem
  (the held intro voice).
- What makes it huge: everything locks to one rhythm (kick, bass and guitars all play
  the gallop). On top of that come stacked octaves (bass Eb1/Eb2, vocal leaps), sustained
  layers over a pedal, a steady click, and a vocal that climbs over three octaves to a
  falsetto.

## Study render

Eight bars at 82 bpm (about 23 s plus the ring-out): the verse's 6-bar cycle, then two bars
of Bb to land home. Renders go to `renders/12-survival-study/`.

| file | what |
|---|---|
| `a-verse.wav` | drums (gallop) + Wolstenholme rig v4 + the piano part's eighths on clean guitar: the verse as voiced |
| `b-verse-huge.wav` | a + double-tracked palm-muted power-chord gallop + slow triad swells (choir and strings stand-in): the layering of the later sections over the verse harmony |
| `c-rhythm-section.wav` | drums + bass only: judge the gallop and the bass tone |
| `bass-v4-alone.wav` | the rig on this bass line, no mix bus |
| `compare-mix.png`, `compare-bass.png` | long-term spectra against the song's verse (0:35–0:58) |

The mix bus (linked compression, low-mid dip, air, soft clip) and the separate, quieter
cymbal part come from the measured gap to the record. Before them, the crest factor was
20 dB against the record's 13 dB, and the 2–8 kHz band was 7 dB short.

Measured against the verse (stems summed, vocals excluded; band shares in dB):

| | 30-60 | 60-120 | 120-250 | 250-500 | 0.5-1k | 1-2k | 2-4k | 4-8k | crest |
|---|---|---|---|---|---|---|---|---|---|
| record verse, no vocals | -3.8 | -3.4 | -10.5 | -20.4 | -22.1 | -21.0 | -20.6 | -21.8 | 13.3 |
| a-verse | -6.6 | -3.1 | -7.8 | -12.2 | -13.6 | -20.2 | -26.2 | -19.9 | 12.5 |
| b-verse-huge | -6.9 | -3.4 | -7.8 | -11.2 | -12.5 | -16.5 | -21.1 | -19.3 | 12.8 |

Gaps: our render has about 8 dB too much at 250 Hz–1 kHz, from the piano stand-in and the
rig's midrange. It is 2–3 dB short below 60 Hz and about 5 dB short at 2–4 kHz. The
record's top is far noisier (spectral flatness 0.78 against our 0.14–0.31): cymbal wash
plus distortion.

Bass, the rig on this line against the verse bass stem: the sub and low end match within
1 dB (30–120 Hz). v4 has 4–10 dB more from 120 Hz to 2 kHz. Its note-to-note dynamics are
flatter (1.9 dB against 4.6), because the record's gallop articulates more. Its
flatness is lower (0.02 against 0.12). The record's bass is cleaner than rig default
(dirty=0.8, flatness 0.36) and grittier than v4. The Eb "turn" section (2:00) has a
different bass sound with a bump at 2–3.5 kHz: brighter, more fuzz or a synth layer.

Rendering note: the kit's ride is very slow over many bars (each hit re-chokes every
earlier ride voice in `continuo/kit.py`: 8.5 s for one bar, 30 s for two), so the eighths
are on closed hats.

## Kyle heard

(not yet)
