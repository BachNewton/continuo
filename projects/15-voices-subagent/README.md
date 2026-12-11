# 15: Hole in Your Heart, rewritten as voices

Goal: answer Kyle's notes on `13-heart-arpeggio` v1:

- "The arpeggios just repeat the same shape like a copy and paste transpose. Think about
  voices and voice movement."
- "Drums are doing too much. Make it great and focused."
- "The middle part sounds too much like a video game."

Same progression, C#m – A – F#m – B (i – VI – iv – ♭VII, the drop to the flat 7), now
written as a bass plus 3–4 upper voices that lead smoothly, with a melody on top. Three
versions with the same form and harmony, each with a different lead instrument.

    .venv\Scripts\python projects\15-voices-subagent\voices.py        # all three, or 1 / 2 / 3

Renders: `renders/15-voices-subagent/{1-dreamy-guitar,2-bass-led,3-heavy}.wav`, each
with a spectrogram PNG. The script also prints each section's RMS and stereo width, and
checks that no two arpeggio bars share an interval shape.

## Form (102 bpm, 17 bars, about 40 s plus ring-out)

| bars | section | what happens |
|---|---|---|
| 1–4 | A1 | the progression; the melody falls a scale: E5 D#5 · C#5 B4 · A4 G#4 · F#4 |
| 5–8 | A2 | the progression; the melody climbs back and peaks on E5 held over the B (4–3) |
| 9–12 | middle | half time. Bass climbs F# – G# – A – B; ringing chords F#m9 – E/G# – A(add9) – Bsus→B; the melody climbs G#4 A4 B4 C#5 E5 in long notes and arrives on B with E5→D#5 |
| 13–16 | A′ | the progression again, new figures |
| 17 | end | C#m(add9) rolled up and left ringing, D#5 resolving to E5 on top |

## The voice leading

**Common tones held, steps elsewhere.**

- **Open E4 as a pedal.** E is in three of the four chords: C#m (♭3), A (5), F#m (7). Over
  the B it becomes a sus4 and resolves down to D#4 on beat 3. The guitar's open string
  rings through the first three bars and resolves in the fourth.
- **The tenor holds A while its function changes.** G#3 (C#m's 5th) steps up to A3, which
  is the root of A, the ♭3 of F#m and the ♭7 of B, then falls back to G#3 when C#m returns.
  One held note, three different meanings.
- **The melody is a scale.** A1's top voice walks down E5 to F#4, one step per half
  bar, and every note is a colour tone: ♭3 then 9 of C#m, 3 then 9 of A, ♭3 then 9 of
  F#m. A2 climbs back up. The middle climbs that same scale again in long notes, over a
  bass that also climbs (F# G# A B), so the swell is built from material you have already
  heard.
- **One motif, the 4–3 over the ♭VII.** Every time the B arrives, something holds E over
  it and lets it fall to D#: the inner E4 in bar 4, the melody's E5 in bars 8, 12 and 16.
  That suspension is the moment the drop to the flat 7 lands.
- **Colours:** C#m(add9) has D#4 against E4 (a ringing second), A becomes Amaj9 (G#, B),
  F#m becomes F#m7 and F#m9 (E, G#), and B goes Bsus4 → B7 (A in the tenor).

**Every bar has its own figure.** No two of the 12 arpeggio bars share an interval
shape, and 11 of the 12 have different rhythms:

| bar | chord | figure |
|---|---|---|
| 1 | C#m | rise from G#3 to the melody, hover, fall |
| 2 | A | start on the melody, fall to A3, rise again |
| 3 | F#m7 | zigzag in the low register |
| 4 | Bsus4→B7 | the E4 suspension resolving to D#4 on beat 3 |
| 5 | C#m(add9) | the D#4–E4 cluster, a turning figure |
| 6 | Amaj9 | dotted-eighth hemiola (3+3+3+3+4): plays against the dotted-eighth echo |
| 7 | F#m9 | one long climb, up to E5 |
| 8 | B | E5 held over B, down to D#5 |
| 13 | C#m | bariolage: the melody note alternates with the voices below it, Bach-style |
| 14 | A | a scale run down from C#5 |
| 15 | F#m | wide leaps |
| 16 | B | the suspension again, with the inner D#4 arriving late |

Notes ring like a let-ring guitar part: each one sustains until a note a semitone away
is struck (the same voice moving on), so whole-step seconds ring together and
half-step resolutions cut cleanly.

## Drums: few hits, each with a job

- Bars 1–2: none. Bars 3–4: soft eighth-note hats only, keeping time.
- A2: one groove. Kick on 1 and 3 with one push on the "and" of 2, snare on 2 and 4,
  eighth hats. A crash where it starts.
- Fill 1: the last beat of bar 8 only (snare, snare, tom, floor tom), into the middle.
- Middle: half time (snare on 3), ride quarters, crash on the first bar and on the
  arrival on B. Fill 2: the snare builds over the last beat of bar 12.
- A′: the groove moves to the ride (texture change) with a second push kick; bar 16
  stops on beat 3 and leaves a beat of air before the last chord.

## The three versions

1. **Dreamy guitar** (`1-dreamy-guitar`): the voiced arpeggio on the clean neck-pickup
   guitar through the Weird Fishes echo-and-space chain (dotted-eighth ping-pong,
   2.5 s room), low notes played softer and the lows cut. Double-tracked: two
   performances, each mostly on its own side. Middle: strummed ringing chords, plus the
   melody as slow volume swells (EBow-like). Wide Wolstenholme rig (`CALM`, less dirt)
   on roots.
2. **Bass-led** (`2-bass-led`): bass and drums only, a two-piece. The rig plays one
   compound line: the root on the beat, the inner and top voices answering above it
   (the held E3, the G#2→A2 tenor, the E3→D#3 suspension), the way a Bach cello suite
   implies chords with one line. A2 runs sixteenths with the melody climbing inside
   them. The middle thins to a duet: a ringing root, then the melody note above it. In
   A1 the kick is in unison with the bass's downbeats.
3. **Heavy** (`3-heavy`): A1 and A2 are the clean voiced arpeggio (less echo). In the
   middle, overdriven power chords (03 combo "overdrive into amp", drop C) climb F#5 G#5
   A5 B5, double-tracked hard left and right and left ringing, with the swelled clean
   melody on top, china and kick on the chords. In A′ the power chords keep ringing
   under the clean arpeggio (heavy meeting beautiful). The rig is dirtier.

All three: each layer RMS-matched before mixing; side channel below 120 Hz removed, so
the low end is mono and the width lives above it. The kit goes through a peak clamp
(12 dB over its own RMS): stick transients otherwise capped the whole render ~5 dB under
the loudness target. The last chord rings one extra bar and fades (42.5 s total).

Measured (section RMS, dBFS): v1 A1 -21.9, A2 -19.4, mid -19.4, A′ -18.4; v2 is flatter
(-20.5 / -19.0 / -19.6 / -19.4); v3 builds most (-23.2 / -20.3 / -19.5 / -17.5), and its
middle is the widest section of any version (side/mid -2.7 dB, from the hard-panned
power chords).

## What Kyle heard

Not heard yet.
