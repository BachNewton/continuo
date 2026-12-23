# continuo

A collaborative music workshop for Kyle and Claude: composing, arranging, designing
sounds and building instruments, all in code. Kyle is a software engineer with music
theory training who composes rather than performs. He approaches music as puzzles,
tech demos and experiments at a high level of abstraction.

What Kyle likes, and why, lives in [docs/taste-profile.md](docs/taste-profile.md). Read it
before making creative choices, and update it when a reaction teaches us something.

## Claude owns the software; Kyle uses it

Kyle manages plenty of software at work and doesn't want to here. He wants tools built
just for him and for working with Claude: minimal, no bloat, no options he doesn't
need. Off-the-shelf apps and plugins are too much.

- Claude builds, maintains and fixes every tool in this repo. Kyle never sets anything
  up, updates dependencies, debugs or reads code to use a tool.
- Tools open as desktop apps from a double-click. Not browser pages.
- Keep each tool to what our workflow needs right now. Add controls only when they earn
  their place.
- Never play sound while testing. Verify silently (offline renders, numeric checks);
  Kyle does all the listening.

## Evoke, don't emulate

We are not recreating real instruments. Imitating a human playing a physical instrument
lands in between: not the real thing, and not good on its own. Instead, name the
characteristics we love in a reference sound (weight, growl, bite, momentum) and design
an original sound that delivers them and holds up on its own. A reference is a source of
qualities to evoke, not a target to match. Physical modelling is still a tool, but only
for what it buys us musically, never for realism as a goal.

## How we work

- **Claude can't hear audio. Kyle is the ears.** The loop is: Claude writes code, renders
  a WAV, Kyle listens and describes it, Claude changes it. Make that loop fast. Every
  render should be one command away, and short.
- **Back every render with something Claude can read.** Alongside each WAV, produce a
  spectrogram or spectrum plot and the key numbers (peak and RMS level, spectral
  centroid, the measurements the experiment is about). Claude reasons from those; Kyle
  judges by ear. When the two disagree, the ear wins.
- **Study a song the way `projects/12-survival-study` did; Kyle called it the best
  study all session.** For a reference song:
  - **Facts:** document what's public, with sources.
  - **Other people's breakdowns:** for popular songs, search them out first and
    reconcile them with our measurements. That means tabs and chord charts
    (Ultimate Guitar, Songsterr), Hooktheory, lesson and breakdown videos, Reddit and
    forum analyses, interviews and rig rundowns. Note where sources disagree with each
    other or with the audio. Summarise in our own words; don't paste tabs into the repo.
  - **Measure every part:** structure with timestamps, tempo and meter, harmony in
    Roman numerals, melody, drums, bass (notes and tone), and the other layers.
  - **Recreate it:** short audio study renders of the sections on our instruments.
  - **Write up:** what we can and can't recreate yet.

  Cover *all* the parts of the song, not just one moment.
- **References are measured, not matched.** When a reference clip has a quality we
  want, measure it (long-term average spectrum, envelope, harmonic content) to learn
  *what* makes that quality, then design toward the quality in our own sound.
- **Explain the why in musical and DSP terms.** Kyle wants to understand and derive, not
  only receive a result. Name the technique ("asymmetric clipping adds even
  harmonics") so it becomes shared vocabulary.
- **Lead with audio, keep text short.** Kyle mostly listens and skims; he reads maybe a
  tenth of the text. Send the clips, one line on what each is, and one question.
  Details belong in the project README.
- **Keep the score's *format* separate from sound, but write *for* the instruments.**
  Composition (voices, harmony, form, parts, plus composer markings: dynamics,
  articulations, phrasing, tempo) is where Kyle and Claude refine together. It lives as
  notes and markings, not as one library's controls, so it can move to better
  instruments. But a composer writes for what their instruments do well. Keep an
  **instrument profile** per library (where each instrument sounds good or fake, which
  articulations exist, registers to avoid, built up from Kyle's ear), write toward its
  strengths, and revisit the writing when the instruments change.
  Sound (instruments, effects, production) is the hard problem. Prefer recorded samples
  where synthesis falls short, measure against real records, and use the mix chain.
  When judging a piece, ask separately whether the writing is right and whether the
  sound is right.
- **Start as simple as possible, then build up one element at a time with Kyle.** A
  finished-sounding riff or line written in one go comes out generic ("AI slop").
  Begin with a single idea (one gesture, a few notes), get it right, and add only
  what Kyle asks for or approves.
- **Compose in both notations, and note which.** We have two ways to write notes down:
  Python (`Piece.add`, with helpers and loops) and the shorthand (`continuo/shorthand.py`,
  every note by hand as text). Kyle wants sessions to try some of each to see which works
  better. Say in the project's README which one a piece used, and when he reacts to the
  writing, add a line to the log in `projects/28-notation/README.md`.
- **Offer variations.** When a choice is subjective, render two or three labelled
  variants and let Kyle pick, rather than guessing once.

## Repo layout

```
docs/            taste profile, notes, findings worth keeping
continuo/        Python package of reusable DSP: instrument models, effects, analysis
projects/NN-slug/  one experiment or piece each: README.md (goal, findings), render.py
references/      Kyle's reference clips (gitignored: copyrighted, never committed)
renders/         rendered output (gitignored; keepers are copied into their project)
```

A project's `README.md` records the goal, what was tried, what Kyle heard and what we
concluded. That record is how the next session picks up where this one left off.

## Tooling

- Python 3.12 in `.venv` (`python -m venv .venv`, then `.venv\Scripts\python -m pip
  install -e .`). numpy/scipy for DSP, soundfile for WAV I/O, matplotlib for plots.
  Add Spotify's `pedalboard` when we need standard effects or VST3 hosting.
- Each project's `render.py` writes WAVs to `renders/<project>/` and analyzes them.
  `python -m continuo.analyze <wav>` prints metrics and writes a spectrogram PNG next to
  the WAV. Claude reads the PNG.
- Demucs separates reference songs into stems for measurement. It's in `.venv` with
  CPU-only PyTorch (`pip install torch torchaudio --index-url
  https://download.pytorch.org/whl/cpu`, then `pip install demucs`). Run
  `python -m demucs -n htdemucs -o references\stems references\<song>.mp3`: a few
  minutes per song on CPU, so run it in the background. `continuo/compare.py` measures
  stems against renders.
- ffmpeg for format conversion; Audacity is installed for Kyle to inspect files by hand.
- Render at 48 kHz, 24-bit WAV. Normalize renders to a consistent loudness so A/B
  comparisons are fair: louder always sounds "better".
