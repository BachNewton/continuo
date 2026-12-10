# 03: Djent

**Goal:** understand the djent guitar sound Kyle loves, then design our own voice that
evokes it. Reference: *Beyond the Flame* (Epic Games, Fortnite Festival). Guitars by
Misha Mansoor (Periphery), Kiko Loureiro, Oumi Kapila and Gene Semel; Ra Díaz (Korn) on
bass; Dirk Verbeuren (Megadeth) on drums.

## Moments Kyle pointed at

- **1:40:** "a guitar sound that I have no words to describe"
- **2:08:** "a great bass solo"

[`inspect_flame.py`](inspect_flame.py) measures them.
`python -m continuo.zoom "<stems>" <start> <end> <out>` cuts per-stem clips plus an
`instruments` clip (bass + other) and draws stacked spectrograms
(`renders/03-djent/zoom/`).

**Stem caveat:** the "bass" stem is loud for the whole song. The guitars are tuned down
into bass range, so Demucs puts part of the guitar chugs into "bass". Judge the
`instruments` clip (bass + other) before trusting either stem alone.

What the spectrograms show (before Kyle confirms which sound he means):

- **1:39.6–1:40.1:** a hard stop. The low end and the drums cut out for about half a
  second, leaving a vocal and a cymbal tail, then everything slams back in at 1:40.1 on
  one sharp attack. Afterwards a band around 2–3 kHz pulses with each note in the
  "bass" stem: the bright click of low palm-muted notes.
- **2:08.3–2:12.7:** the drums drop out and the "bass" stem lights up from 1 to 6 kHz:
  a heavily distorted bass playing higher up (low peaks D#2, A#2, C3 rather than the
  song's low C#/D range), with only sparse cymbal hits. The full band returns at 2:12.8.

## Official stems

Kyle found the Demucs stems messy and added official stems: `Epic Games - Beyond the
Flame (Lead / Bass / Drums).mp3`. They're aligned to each other (273.1 s), and clips and
spectrograms are in `renders/03-djent/official/`. Use these from now on, not Demucs.

What they show:

- **1:39.1–1:39.95, the lead's climbing run:** short notes climb from around G3 through
  B3, D4, D#4, F4 and peak near D#6 (~1.2 kHz) at 1:39.9 ([`track_run.py`](track_run.py);
  noisy, since several guitars play at once). A very high, brief note at a run's peak is
  often a pinch-harmonic squeal (not confirmed).
- **1:39.6–1:39.9, the stop:** the bass stem goes completely silent and the drums are
  down to a cymbal tail, so the run's top is exposed. Everything slams back in at 1:40.05.
- **From 1:40.1:** the lead's 4–7 kHz top dips in a regular rhythm, a sign of gating or
  palm-mute patterns. Its 0.4–6 kHz content is dense and broadband (very high gain), and
  its low end is strong (low tuning).
- **2:08.1–2:13.4, the bass solo:** the bass stem alone (lead and drums silent). Melodic
  lines in the 1–3 kHz harmonics over a heavy low end: a distorted bass soloing in its
  upper register. The lead and drums re-enter at 2:13.4.

## The sound: the riff from 1:40

**Kyle confirmed:** the sound is the riff that slams back in at 1:40.05, after the stop
(it runs until 1:50.6, where a guitar solo section starts). "I love the energy and the
rhythm, the distortion and the grit." The solo after it is great but not the goal.
The song is 90 bpm, felt double-time at 180.

Measured ([`measure_riff.py`](measure_riff.py), [`measure_riff2.py`](measure_riff2.py)):

- **Relentless, not gated:** ~9.4 onsets/s (sixteenths at the felt 180 with some gaps);
  short-term level varies only 1.8 dB and never drops to silence.
- **Extremely dense:** flatness 0.63, the most noise-like reference so far.
- **Band balance:** weight at 120–250 Hz, almost nothing below 60 Hz, a dip at
  250–1k, strong 1–4 kHz, bright to 8 kHz.
- **Double-tracked:** L/R correlation 0.24. Two separate performances hard-panned, not
  one part copied. That's different from the detuned copies Kyle rejected: each side is
  its own human take, in tune.

## Round 1: djent guitar

[`continuo/guitar.py`](../../continuo/guitar.py): the string model with guitar
dimensions in drop C (bridge humbucker, pick near the bridge). Plain notes are
**palm-muted** (short sustain, highs die at once: the "chug"); accented notes ring open.
Chain: **boost** (low cut + mid push + mild clip before the amp, the overdrive-pedal trick
for tight chugs) → high-gain **amp** → **4x12 cab** → post-EQ fitted to the reference
riff. Two takes, hard left and right.

Original riff at 180 bpm: open-note accents in groups of 3,3,3,3,4 over continuous
sixteenth chugs. The accents push against the 4/4 and land back on the downbeat.

| File | Change | Flatness |
|---|---|---|
| `djent-1-tight` | default chain, double-tracked | 0.48 |
| `djent-2-heavier` | more gain, less low cut | 0.49 |
| `djent-3-single-take` | one take, centred: what doubling adds | 0.49 |
| reference riff | | 0.63 |

Band balance sits within ~2–3 dB of the reference in most bands (60–120 Hz is ~5 dB
light). Density is still short, and more gain doesn't add more (the amp is already
saturated). The reference stacks four guitarists, which may explain part of that.

**Round 1 (Kyle):** "what's not right is the sound between the notes. Also attack and
decay, I think we need to play with those."

## Round 2: attack, decay, space

`render_take` now takes `attack` (pick hardness and click, pick position) and `decay`
(palm-mute sustain and how fast its highs die). [`continuo/space.py`](../../continuo/space.py)
adds a small synthetic room: early reflections plus a 0.35 s diffuse tail, different per
side. [`round2.py`](round2.py) moves one thing per file from `djent-1-tight`:

| File | Change |
|---|---|
| `djent-r2-1-decay-short` | palm-mute sustain ×0.4: drier, more separated chugs |
| `djent-r2-2-decay-long` | ×2.5: each chug runs into the next |
| `djent-r2-3-attack-hard` | sharper pick, more click |
| `djent-r2-4-attack-soft` | rounder pick |
| `djent-r2-5-room` | small room: keeps a little of each note alive under the next |

**Round 2 (Kyle):** none of these move in the right direction. Something else is wrong.
Half-time clips sent (reference slowed with atempo; ours re-rendered at 90 bpm).

## Build-up from clean

Kyle's method: a clean, palm-muted bridge-humbucker power chord, then one distortion at
a time ([`build_up.py`](build_up.py); power chords via `chord=POWER_CHORD` in
`render_take`, strummed a few ms apart). Clips are in `renders/03-djent/build-up/`.

**Kyle likes 1 (clean cab), 2 (overdrive), 3 (fuzz) and 4 (high-gain amp), but not
5 (boost + high gain + the post-EQ fitted to the reference).** Worth remembering: the
chain tuned to the reference's measured spectrum was the one he didn't like.

[`combos.py`](combos.py) tries them together. Stacked: overdrive→amp, fuzz→amp,
overdrive→fuzz. Blended in parallel: amp + clean, fuzz + amp.

**Combos (Kyle):** "any of these could work as a starting place." The guitar is good
enough to build on. Next: a real drum kit, a keyboard synth, and the bass.
