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

## Listening notes

Waiting on Kyle to confirm which part of 1:39–1:41 is the sound.
