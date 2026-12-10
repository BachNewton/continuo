# 02: Bass voice

**Goal:** an original sound that takes the role of bass and holds up on its own. It
should evoke what we love in Royal Blood / Muse bass (weight, growl, bite, momentum)
without imitating a bass guitar. This replaces the realism goal of
[project 01](../01-synth-bass-di/README.md).

## Design

[`continuo/voice.py`](../../continuo/voice.py) builds the voice in three layers, one quality each:

| Layer | Quality | How |
|---|---|---|
| Sub | weight | Pure sine at the fundamental. Never saturated, so the low end stays solid and doesn't flub. |
| Body | growl | Saw/square blend, high-passed at 90 Hz, through a resonant low-pass that jumps open at the attack and settles (a "filter pluck"). Optional formant peak for a vowel-like midrange. Saturated with tanh. |
| Octave | edge | Same wave an octave up, saturated hard on its own: the split-signal idea behind Royal Blood's sound, not a copy of it. |

Plus a **punch**: the pitch starts a fraction of a semitone sharp and drops within ~12 ms,
which reads as a thump on the attack.

**Why no "pling":** every partial is an exact multiple of the fundamental. The project 01
model's stiff-string partials ran sharp, and that inharmonicity ringing on at 2–4 kHz is
the metallic sound Kyle disliked.

**Clean sub, dirty mids:** saturating the sub together with the mids makes the two
intermodulate, which muddies the low end. The first render here did that, and the
fundamental swamped everything by 20 dB. Splitting them is standard bass production
practice, and it's how the voice works now.

## Renders (round 1)

`.venv\Scripts\python projects\02-bass-voice\render.py` writes to `renders/02-bass-voice/`.
The riff is the same as in project 01, for comparison.

| File | What it is | Centroid |
|---|---|---|
| `riff-1-round` | Defaults: clean, round, filter pluck, mild saturation | 109 Hz |
| `riff-2-growl` | Brighter filter, 850 Hz formant, punch, heavier body saturation | 114 Hz |
| `riff-3-growl-octave` | Growl plus the saturated octave layer | 142 Hz |
| `notes-2-growl` | Growl, held D1 / E2 / D3 | 159 Hz |

The saturation in the growl keeps the harmonics alive for the whole held note, so it's a
sustained growl rather than a pluck that fades. Whether that's right is for the ear.

## Listening notes

**Round 1 (Kyle):** swung too far the other way. Too electronic, texture too simple.
Could work for game music, but it isn't the Royal Blood / Muse bass tone.

What that taught us: a perfectly periodic, static waveform through one saturator has
nothing in it that moves. Organic texture needs variation in the source *and* a chain
that reacts to it.

## Round 2: organic source, real chain

[`round2.py`](round2.py) feeds the project 01 finger/neck DI (the render Kyle liked),
with its string stiffness cut to a third to reduce the pling, through stages in
[`continuo/fx.py`](../../continuo/fx.py):

- **fuzz:** pre-EQ, very hard asymmetric clipping (even + odd harmonics), tone low-pass
- **amp:** two clipping stages with filters between them, low cut *before* the gain for
  tightness, then a tone stack
- **cabinets:** EQ curves for a bass cab and a 4x12 guitar cab. The steep top-end
  roll-off matters most.
- All clipping runs 8x oversampled, so there's no aliasing (a big source of
  "digital"-sounding distortion).

| File | Chain | Centroid |
|---|---|---|
| `r2-1-fuzz-blend` | Fuzz bass blended with the clean DI's low end, bass cab | 184 Hz |
| `r2-2-split` | Clean bass path + octave-up path through a distorted amp and guitar cab | 161 Hz |
| `r2-3-split-heavy` | Split, with fuzz on the bass path and more amp gain | 241 Hz |

The octave path re-renders the riff 12 frets up with identical timing and dynamics.
That's a perfectly tracking octave, which an octave pedal only approximates.

**Round 2 (Kyle):** much better, feels like rock now. Right direction, still not the
tone. Next step: measure reference clips to find what's missing.

## Measuring the references

Kyle supplied Royal Blood *Little Monster* and Muse *Survival*. Demucs separated them
into stems; [`measure_refs.py`](measure_refs.py) compares stems and renders with
[`continuo/compare.py`](../../continuo/compare.py), measuring active frames only. For
Royal Blood, bass + other stems = the whole rig (no guitarist: "other" is the octave/guitar-amp path).

Caveat: Demucs leaves artifacts and some bleed, which inflate flatness a little. Treat
the reference flatness as an upper bound.

What round 2 was missing (`compare-refs-r2.png`):

| Gap | References | Round 2 |
|---|---|---|
| **Texture** (spectral flatness 0.5–4 kHz) | 0.20–0.46 | 0.03–0.09: far too clean and tonal |
| **Bite** (2–4 kHz / 4–8 kHz share) | RB rig −13 / −25 dB, presence peak ~2.5 kHz | −24 to −32 / −45 to −61 dB |
| **Lows** (30–60 Hz share) | RB −26 dB (tight, lives at 60–120 Hz); Muse −6 dB (deep) | −4 to −14 dB |
| Compression (crest) | 10–12 dB | 10–12 dB: no gap |

## Round 3: closing the measured gaps

[`round3.py`](round3.py):

| File | Change | Flatness |
|---|---|---|
| `r3-1-bite` | Split rig, presence and top end opened, lows tightened below 55 Hz | 0.16 |
| `r3-2-bite-grit` | + fuzz stacked into the amp on the octave path, and a second copy detuned 14 cents for movement | 0.28 |
| `r3-3-deep-grit` | Muse direction: full clean sub, fuzz stacked into an amp, opened top | 0.27 |

Measured after round 3 (`compare-refs-r3.png`): texture is now in the reference range,
and the spectra track the references up to ~2 kHz. Still missing against the RB rig: its
sharp presence peak around 2.5 kHz (~8 dB above ours) and energy at 3.5–4 kHz, plus a
low-mid punch around 200–250 Hz. Ours also has a little too much at 0.5–2 kHz.

**Round 3 (Kyle):** bite and deep grit both work, in different contexts. Bite + grit
doesn't: too electronic. Lesson: the detuned double that raised its flatness is the
signature trick of synth pads (supersaw, chorus), so it reads as synth. Raising
flatness isn't the goal in itself: the texture has to come from where it comes from in
rock (the playing, the stages of dirt, the cabinet), not from detuned copies.

## Four references: a shared fingerprint

Kyle added Flyleaf *I'm So Sick* and QOTSA *Mexicola*. Both open with the bass exposed
for ~18 s. Mexicola's bass is entirely alone, so it's measured from the original mix with
no separation artifacts. `measure_refs.py r3` → `compare-refs-r3.png`:

| | 30–60 Hz | 2–4 kHz | flatness | level spread |
|---|---|---|---|---|
| RB rig | −26 | −13 | 0.46 | 3.9 dB |
| Flyleaf intro | −19 | −19 | 0.43 | 0.9 dB |
| Mexicola intro | −21 | −23 | 0.35 | 1.6 dB |
| Muse (outlier) | −6 | −44 | 0.20 | 5.1 dB |
| r3-1 bite | −22 | −20 | 0.16 | 4.3 dB |
| r3-3 deep grit | −12 | −25 | 0.27 | 3.9 dB |

Three of the four share a fingerprint:
- **Tight lows:** little below 55 Hz; the weight lives at 60–250 Hz.
- **Dense, noise-like mids:** flatness 0.35–0.46. Mexicola has no separation artifacts,
  so this gap is real. Our best is 0.16 (bite) and 0.27 (deep grit).
- **Even level:** short-term level varies only ~1–2 dB in the intros. The notes sustain
  into each other, from compression and from fuzz's own sustain. Ours varies ~4 dB, partly
  because our riff has rests.
- **Presence around 2.5 kHz** (RB clearly, Flyleaf a little; Mexicola is darker up top).

Tonal balance is already close: bite's curve sits within a few dB of Flyleaf and
Mexicola across most bands. What's left is **density and sustain**, not EQ.

## Feedback on bass + drums (stomp, bite, rebuilt hats)

- **Bass:** "plain, like every pluck is just a copy and paste without any real energy
  going anywhere." The timbre is fine; the *performance* is static. Every note has
  nearly the same velocity, articulation and length, and nothing builds across the
  phrase.
- **Hats and snare:** "a real nasty sizzle effect that feels electronic," in both hat
  variants. The snare's wires are band-passed white noise, and the hats still carry a
  noise "air" layer plus partials up to 14 kHz: static high-frequency noise reads as
  sizzle.
- **Kick:** OK, but "cleanly an electronic kick": a sine pitch sweep plus a click. Fine
  for an electronic kit, not for this sound.

## Riffs for context

Kyle: the chains need riffs to give them context. [`riffs.py`](riffs.py) has three
original drop-D riffs and renders each through every round-3 chain into
`renders/02-bass-voice/riffs/`:

- **pedal** (132 bpm): baroque motor rhythm. A D pedal alternates with the descending
  lament line D C Bb A, sequenced down each bar.
- **stomp** (96 bpm): half-time swagger with space and ringing notes.
- **seven** (120 bpm, 7/8): stabs and rests against the beat, tight choked notes.
