# 20 — Terms: words to sounds

Kyle names a word or phrase that describes a sound, and Claude renders three clips of
it. When the word means more than one thing, each meaning gets its own clips. New
instruments are designed for this as needed. They live in `continuo/synth.py`
(glass, keys, pipe, sub, saw).

Every clip is loudness-matched (LUFS), so louder never reads as better.

## "clean" (`clean.py`)

Three senses, three clips each. E minor, 96 bpm, two bars.

| Sense | What makes it clean, in DSP terms | Clips |
|---|---|---|
| A. Undistorted | No added harmonics or noise. Few partials, falling smoothly with frequency (glass 1/n², pipe n^-2.2, FM keys whose index decays to near-sine). | glass mallet melody, FM keys chords, pipe line |
| B. Uncluttered | Each voice gets its own register, band (high-pass/low-pass carving) and pan position, so nothing masks anything. Mono low end. | two voices three octaves apart; three voices; three voices + light kit |
| C. Precise | Exact timing (humanize 0), exact note lengths, real silence between notes. The sound itself can be dirty. | staccato keys 16ths; kick and bass locked; distorted bass, gated tight |

Measurements (`clean.py` prints them):

- The undistorted clips keep 27–86 dB less power above 2 kHz than in total. The distorted
  C3 keeps only 20.6 dB less.
- The precise clips spend 31–62% of their frames more than 30 dB below their peak. A and B
  spend none.

Kyle's reaction: _pending_

## "distortion" (`distortion.py`)

New in this round:

- `wire`, a plucked voice in `continuo/synth.py`: a noise burst in a tuned delay loop
  (Karplus-Strong), brighter at higher velocity.
- `bitcrush`, `downsample` and `wavefold` in `continuo/fx.py`.

All clips are at 100 bpm. A and B use `wire`, double-tracked. C uses glass in Kyle's
range (E3–E4).

| Sense | Clips | DSP |
|---|---|---|
| A. The effect | overdrive, distortion, fuzz | soft tanh at low gain; two cascaded stages at high gain with a tight low cut; hard, asymmetric, near-square clipping |
| B. Harmonic vs intermodulation | single notes, power chords, full chords (same amp) | clipping one note adds harmonics; clipping a sum of notes also adds sum and difference tones |
| C. Digital / synthetic | bitcrush (4 bit), sample-rate reduction (3.5 kHz hold), wavefold (4 folds) | quantization error; aliasing plus hold images; folding instead of flattening |

Measurements:

- Overdrive keeps the most dynamics (median crest 10.6 dB, against 7.2–7.7 dB for
  distortion and fuzz).
- Spectral flatness at 100–5000 Hz rises 0.019 → 0.047 → 0.069 from single notes to
  power chords to full chords. That rise is the intermodulation filling the gaps
  between harmonics.
- The sample-rate clip shows alias bands at ~3.5 kHz and ~7 kHz.

The fourth sense, distortion as a fault (overload, clipped master, "it's distorting"),
is not rendered.

Kyle's reaction: _pending_

### The dry wire

Kyle on the dry `wire`: "sounds awful, the base is bad". He asked for help finding the
words for why. Compared with the old clean-guitar DI model, four faults measured.
`wire_faults.py` renders the riff with one fault fixed per clip:

| Candidate word | Measured | Fix in the variant |
|---|---|---|
| harsh / shrill | 2–6 kHz holds as much power as the mids | top rolled off above 3.5 kHz |
| thin | lowmid (120–300 Hz) -12.4 dB vs -2.5 | +9 dB bell at 200 Hz |
| fizzy / hissy | highs noise-like (flatness 2–8 kHz 0.065 vs 0.004) | low-passed pluck burst (`excite_hz`) |
| wiry / zingy | highs ring as long as the note | one-pole loss filter in the loop (`loss`) |

A bug turned up while doing this. Plain Karplus-Strong's two-tap loss filter barely
touches the highs at low pitch, because the loop turns only ~80 times a second at E2.
The new `loss` parameter adds a one-pole low-pass in the loop (tuning compensated).
`loss=0` renders exactly as before.

Kyle's reaction: none of the four fixes made the problem go away. His word for it is
**"tinny"**, and he asked for a reference of what Claude would call tinny, to isolate
what he hears.

### "tinny" (`tinny.py`)

The source is the clean-guitar string model playing the riff an octave up. Glass was
tried first, but it has nothing above 2 kHz to make tinny. There are three kinds:

1. **Small speaker:** below 600 Hz gone, a resonant peak at 1.8 kHz, top stops at 5 kHz.
2. **Tin can:** feedback combs at 1.1–2.3 ms, a small hard box ringing.
3. **Metallic partials:** string stiffness ×60, so the overtones no longer line up as a
   harmonic series.

Kyle's reaction: 0, 2 and 3 sound almost the same. The stiffness change was too subtle
to hear. His real complaint is that wire "sounds too much like a metal wire being
struck". So the problem is the string itself, not any one part of its spectrum: a
literal string with no instrument around it. That is the "evoke, don't emulate" trap.

### Strike vs ring (`struck_wire.py`)

"Struck wire" has two parts: the strike (an instant, bright front edge) and the ring (a
string resonance left to decay on its own). The clips take each away in turn:

0. As is.
1. No strike (each note swells in over 40 ms).
2. No ring (bowed: `wire(bow=True)` drives the loop steadily while held).
3. Not a string (filtered saw).

Kyle's reaction: all bad. Only the saw almost hides it; bowed and swelled both still have
it. So the problem is neither the strike nor the ring.

Note: the earlier "harsh" fix only moved presence from -3.8 to -5.1 dB, so it never
really tested brightness.

### Spectrum swap (`spectrum_swap.py`)

The clips swap the long-term average spectrum between wire and the saw (matching EQ,
1/3-octave smoothed). The swap worked:

- Wire with the saw's balance: presence -21.6 dB vs the saw's -21.8.
- Saw with wire's balance: presence -3.0 dB vs wire's -3.8. The saw stops at 10 kHz, so
  it can't take on wire's air above 6 kHz (-57.6 dB vs -7.1).

Kyle's reaction: 1 (wire with the saw's balance) and 3 (the saw) are better, so the
tone balance is a big part of it. "But it just doesn't sound good." He picked **"harsh"**
as the word to focus on.

## "harsh" (`harsh.py`)

Three pairs. Within each pair only one thing changes, and each pair is a different cause
of harshness on a different source:

| Pair | Cause | NOT harsh → HARSH | Measured |
|---|---|---|---|
| 1 | balance | saw riff rolled off above 2 kHz → flat to 10 kHz with +8 dB at 3.5 kHz | presence -26.7 → -11.7 dB |
| 2 | resonances | clean-string chords smooth → three narrow (Q 6) +12 dB peaks at 2.7/3.6/4.4 kHz | presence -25.1 → -15.8 dB |
| 3 | clipping | pipe line soft (tanh) → hard clip, same 8 dB drive | air -63.8 → -41.2 dB |

Kyle's reaction: none of these is the issue he hears. He asked what people dislike
when they hear "a MIDI synth". Claude's answer:

- **robotic:** identical timing and velocity
- **static:** a frozen waveform
- **choppy:** notes don't connect
- **dry and mono:** no room or width
- **fake / plasticky:** near-real but wrong (the uncanny middle)

## MIDI-ness (`midiness.py`)

New voice: `analog` in `continuo/synth.py`. It's a saw built additively under a moving
low-pass: the cutoff opens with velocity and falls back over ~0.25 s, and the pitch
scoops in from 15 cents flat, then drifts.

The baseline is an "alive" riff. Each clip puts back one MIDI trait (robotic, static
tone, choppy, dry mono), and the last puts back all four.

Kyle's reaction: these sound better than wire, but there is "something around the
middle of the sound, like an electronic rip".

### Rip suspects (`rip.py`)

Each clip takes one suspect away from the alive clip:

1. **Phases spread:** the same spectrum, but the saw's once-per-cycle sharp edge is
   smeared. The waveform crest rises 5.0 → 7.4 dB, because the energy is no longer
   piled on one edge.
2. **No filter sweep.**
3. **No pitch scoop.**
4. **Mids cut** 6 dB at 1.2 kHz.

`analog` takes phase from its own generator, so switching phases leaves every other
random detail the same.

Kyle's reaction: he was wrong about the middle. **The flaw is how each note is cut off
when the next one plays.** This matters for every voice so far: `play()` renders each
note as its own sound, so a note dies in its release time as the next starts from silence.

### Note transitions (`transitions.py`)

New: `synth.analog_line`, one continuous voice for a monophonic line. Only the pitch
changes, instantly or with a glide. Each note gets an accent (a level bump and a
re-opened filter) instead of a new attack.

The four clips:

0. Cut off (80 ms release, retriggered).
1. Long tails (0.35 s overlap).
2. Legato.
3. Legato + 35 ms glide.

The spectra match, so only the transitions differ.

Kyle's reaction: _pending_

## Exploring a voice (`showcase.py`, `range_finder.py`)

- `showcase.py` renders a voice across pitch, velocity, scale, arpeggios, chords and
  rhythm. So far it covers glass and sub.
- `range_finder.py` plays one motif a major third higher each bar, with every bar
  matched to the same loudness. Kyle names the timestamps where the voice starts and
  stops working, and we narrow from there.

Kyle on the showcases:

- He liked the **sub** `6-rhythm-syncopated` clip ("fun, let's explore this more"). It is
  a low line on E1, with octave jumps and steps up to G, A and B, in a syncopated pattern
  with accents and ghost notes.
- He likes glass, but only in a tight, lower range.
- On the coarse range finder he stops liking glass around G#3 at the bottom and E6 at the
  top (the pitch is the motif's root; the motif spans a 4th below to a 5th above it).
  Next: semitone finders around each edge, E3–C4 and C6–G#6.
- Semitone finders: all of E3–C4 works; all of C6–G#6 is too high. So the coarse "E6" was
  generous: the top edge is below C6. Next: C3–E3 (does it go lower?) and E5–B5.
- C3–E3 all good; E5–B5 too high. **Glass profile so far: works from C3 (motif root) up
  to at least C4; too high from E5.** The top edge lies somewhere in C#4–D#5, and the bottom
  may go below C3. Paused here at Kyle's request (2026-12-12).
