# 01: Synthesized bass DI

**Closed.** Under the pick renders Kyle heard a bright, metallic ring "like a steel wire
getting stuck, like a pling". The likely cause is the model's stiff-string
inharmonicity: upper partials run sharp and ring on in the 2–4 kHz region, where the
pickup resonance boosts them. More importantly, the project changed the principle:
**evoke, don't emulate** (see CLAUDE.md). Imitating a human on a bass guitar lands in
between, not real and not good on its own. Continued as
[02-bass-voice](../02-bass-voice/README.md).

**Goal:** a convincing electric bass DI signal, synthesized rather than recorded, to
feed the tone work that follows (Royal Blood / Muse bass, Deftones / Slipknot
distortion). Distortion exaggerates every flaw in its input, so the source has to hold
up on its own first.

## The model

[`continuo/bass.py`](../../continuo/bass.py) is a modal physical model. Each string
mode is a damped sinusoid, and each piece of the physics is one factor:

| Physical thing | Effect on the sound |
|---|---|
| Pluck position | Comb filter: modes with a node at the pluck point are missing. Nearer the bridge = thinner, more nasal. |
| Pluck width and hardness | Low-pass on the excitation. Finger pad = round; pick edge = bright and clicky. |
| Pickup position | A second comb filter. Bridge pickup = honky and focused; neck = deep and round. |
| Pickup senses velocity, not displacement | Tilts the spectrum up by one step (×n per mode). |
| Coil resonance | Resonant low-pass around 2.8–3.4 kHz: the pickup's "voice". |
| String stiffness (inharmonicity) | Upper partials run slightly sharp. This is much of what makes a low string sound like metal rather than a synth. |
| Frequency-dependent losses | Highs die before lows, so each note darkens as it rings. |
| Tension modulation | A hard pluck starts slightly sharp and settles: the "boing". |

Fretting shortens the vibrating length, which moves both comb filters and increases
stiffness, just as on a real bass.

Riffs are written as text, one token per sixteenth (see `parse_riff`): `"0 . 0 0 . 0 3 -"`.

## Renders (round 1)

`.venv\Scripts\python projects\01-synth-bass-di\render.py` writes to
`renders/01-synth-bass-di/`. Every WAV is normalized to -20 dBFS RMS.

| File | What it is | Centroid |
|---|---|---|
| `notes-finger-neck.wav` | Held open D1, E2, D3: does a single note sound like a bass string? | 156 Hz |
| `riff-finger-neck.wav` | Original drop-D riff, fingers, neck pickup | 119 Hz |
| `riff-finger-bridge.wav` | Same, bridge pickup | 215 Hz |
| `riff-pick-bridge.wav` | Same, pick, bridge pickup (closest to a rock DI) | 254 Hz |

## Listening notes

**Round 1 (Kyle):** notes and finger/neck riff good. Finger/bridge OK. Pick/bridge
needs work.

**Round 2: isolating the pick problem.** [`diagnose_pick.py`](diagnose_pick.py) renders
two bars with one change each from the pick/bridge render:

| File | Change |
|---|---|
| `pick-0-as-before` | none (reference) |
| `pick-1-audible-click` | pick attack transient turned up. The original click measured −50 dB below the note, which is inaudible, so round 1 effectively had **no pick attack at all**. This one sits at −26 dB. |
| `pick-2-softer-pick` | softer, wider contact: less of the bright edge |
| `pick-3-picked-further-up` | picked 6" from the bridge instead of 3": less nasal |
| `pick-4-neck-pickup` | neck pickup instead of bridge |

Known gaps that may be audible:

- No fret buzz, finger or string noise. A real DI has a lot of small mechanical noise.
- Strings don't interact: no sympathetic ringing, no unmuted open strings.
- Every pluck has the same shape apart from small random variation in position and
  velocity.
