# 23 — Build up an instrument one piece at a time

After the `wire` and `analog` rounds in `projects/20-terms`, Kyle kept hearing flaws we
couldn't name. Every voice carried many pieces at once. The last one he did name was the
cut-off between notes. So we start from the simplest possible instrument and add one
piece per step. Kyle listens after each step, so any flaw shows up in the step that
added it.

Every step plays the same material (`material.py`) as **one clip**, at Kyle's request:

- an E minor scale
- the chords Em, C, Am, B
- a syncopated melody around E4

Each melody note lasts until the next. Chord notes are softer, so all three sections sit
within ~2 dB of each other.

## Step 1: a pure sine (`step1.py`)

`continuo.synth.sine`: one sine at the note's pitch, at a level set by velocity, with
10 ms fades so it doesn't click. There are no overtones, no envelope, no variation, no
room, and it's mono.

Kyle's reaction: asked to add overtones next.

## Step 2: overtones (`step2.py`)

`continuo.synth.harmonic`: the step-1 note plus harmonics at fixed levels. There are
three recipes:

- **a soft:** all harmonics at 1/k², up to the 8th.
- **b hollow:** odd harmonics at 1/k, up to the 15th.
- **c bright:** all harmonics at 1/k, up to the 16th.

Kyle's reaction: _pending_
