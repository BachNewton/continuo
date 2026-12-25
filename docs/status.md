# Status: where we left off (2026-12-23)

Read this first in a new session, after CLAUDE.md and docs/taste-profile.md.

## Go-to strings: Muse Strings, with a synth inside when it suits (project 29, 2026-12-23)
- `muse.use(piece)` puts every string staff on them; `muse.use(piece, "half")` adds the synth
  ("warmed", "half", "mostly", or a dict per staff). It follows rubato (`at`) exactly, plays
  sus, pizz, trem and spic, and is as loud as whatever it replaces.
- Kyle: "definitely want to save this as our go-to strings"; the blend is a style choice.
- How to write for them, and what to avoid: `projects/29-strings/README.md`.
- Needs MuseScore 4 and Muse Strings from MuseHub (installed). MuseHub needn't be running.

## Now: a commission, music for how-to videos (project 27, 2026-12-23)
- Daybreak is the piece being developed. `6g-long-notes` (`long_notes.py`) awaits Kyle's ears: it
  works the way the love theme of Rhapsody in Blue does (the part he meant), with our own notes.
  It replaces `6f-daybreak-build`, which took after the music around that theme.
- It has no guitar yet. Steel from MuseHub is out; Kyle now names the Muse nylon and guitar A
  (Crafter). Three guitar ideas on both (12 to 14, `guitar_ideas.py`) await him.
- 3-cradle and 4-orbit on Muse Strings, with and without synth (`muse_sketches.py`), also await him.
- Three two-minute loops that combine 3-cradle and 4-orbit, strings (past) turning into synth
  (future) and back: 15a to 15c (`cradle_orbit.py`). "15a has potential": rebuilt on
  his form A B A B C as 19a and 19b (`taking_turns.py`), awaiting Kyle.
- **Who does what:** Kyle writes the melody; Claude does instruments, arrangement, chords, voicing, mixing and dynamics.
- **In focus:** Kyle's own melody for 15a, written in MuseScore (`kyles_tune.py` renders his file).
  Now worked on as **short scores** (piano and heartbeat, in MuseScore; `short_15a.py`, `short_21a.py`,
  `short_play.py`): composition first, then instruments and mix.
- Idea 14, five against three, on the piano: 18a to 18c (`more_of_14.py`) stay close to it and await him.
  16a to 16c went too far from it ("not right").
- Five Muse guitar tours (scales, arpeggios, chords) and three floating loops that aren't
  Daybreak (10a to 10c, `floating.py`) also await him.
- After that: the two-minute loop, with an opening and an ending. Everything is in
  `projects/27-howto-music/README.md`.
- In `continuo`: harp, marimba, glockenspiel and two guitar staves in `score.py`.
  `sampler.steel()` loads the steel-string guitars, `sampler.even()` levels an instrument
  from key to key, and `tight` skips the dead air before each attack.

## Guitar sound and riffs (projects 23 to 26, ended 2026-12-23)
- **The guitar sound is usable.** Kyle picked `top-66` ("Let's work with this"), built by
  measuring Muse's "Survival" in the full mix. It is `continuo/muse_rig.py`: riff text in,
  finished guitar and sub out. How it was built: `projects/23-tab-riff/README.md`.
- **The riffs all failed.** Ten in `projects/24-muse-riffs`, four in `projects/25-riffs`,
  nine pieces in `projects/26-risks`. Kyle's last word: "I'm not feeling any of these".
  None is worth developing.
- **Likely why (Claude's reading, not Kyle's):** every riff was written complete, in
  batches, which is what CLAUDE.md warns against. The sound moved forward because each
  round changed one thing in answer to Kyle's ear; the writing never worked that way.
- **To try next:** one gesture of a few notes, alone, until Kyle likes it.
- `continuo/muse_rig.py` needs downloads that git doesn't hold: Metal-GTX in
  `references/samples/metal-gtx`, and the Diezel capture and cab IR in
  `references/tone3000`. Links are in project 23's README. It also needs
  `neural-amp-modeler` in `.venv`.

## Composer's best parts, now in `continuo` (2026-12-23)
- **Ported:** `band.py` (the mix), `clarity.py` (line clarity and whine), `resonance.py`
  (open strings), piano key releases, and two voices per staff in the notation. How to
  switch each on is at the top of `continuo/score.py`. All are off by default, so older
  pieces sound the same.
- **Its synth instruments:** `analog.py` has the 21 non-piano sounds from its two river
  bands, matched to Composer's output. Any staff can play one through `Piece.sounds`.
- **The river's mix (project 24):** Kyle picked `river-synth-fuller`, where the backing
  instruments come forward, as closer to what he's after.
- **Muse's orchestra:** `muse.play`/`whole` perform winds and brass as well as strings, and
  `muse.piano` a piano with every note's own time and touch. `river-all-muse-our-piano` is
  what Kyle asked for: that mix with Muse's strings, winds and brass around our piano (its
  percussion isn't installed). He's happy enough with it to stop there. A mix of several Muse
  sections needs each one narrowed first (`SIDE_DB` in the river's `synths.py`).
- **Score window:** folders by project and piece, and a list edge that drags. It jumps to
  each new score, except while something is playing. Clicking an instrument's name solos
  that part, from the recordings `Piece.save` writes next to the mix (`<name>.parts/`); a
  script that mixes by itself calls `save_solos` (`projects/24-river-under-ice/synths.py`).
  Each staff
  is named twice, the printed instrument and the sound that played it. `Piece.save` does
  that by itself, from each player's `title`; older scores get it when they're rendered again.
- **Score window, piano roll** (`scoreview/roll.js`): the button at the top right switches
  between sheet music and a piano roll, where every instrument's notes fall onto a
  keyboard as wide as the window. An instrument keeps its colour in every piece. The notes come from
  the score, so they last as long as they're written. Kyle: "It's good", with a short
  keyboard that leaves room for the notes.
- **Known fault:** Verovio misreads the fives in `16c-five-over-three` (120 s of sheet music
  for a 100 s recording), so the sheet view drifts there. The piano roll is right.
- **Left in Composer:** its pianos, its 16-bit FM sounds, its streaming player, its automatic key and spelling
  detection (our note names already carry spelling), pedal marks on the page, and its
  analysis format and checker.
- **How the notes get written (Kyle's hunch: it makes a big difference to quality):**
  - Composer stores raw numbers, but its writers composed in a shorthand of note names
    with a bar check, then compiled it. The shorthand itself was never saved.
  - Ours are Python: helper functions generate many of the notes. Composer's own test
    found that code makes repetition so cheap it pulls toward sameness, and that the
    notes can't be seen without printing them.
  - That test (four formats, one brief) found the brief shaped the music more than the
    format did. Its lean: notes written out as text, code only for form and
    development.
  - Our blind test (project 28): Kyle heard no big difference. Both notations stay, and
    sessions try some of each (CLAUDE.md); the log is in that project's README.
  - Composer also plans themes by name, and checks every return of one against the notes.

## Latest (2026-12-14): The River Under the Ice on VSCO 2 (project 24)
- Composer's Rachmaninoff-style concerto movement (from Novelty-World) now plays on
  Salamander and VSCO 2. It shows in the Score window with the playhead following
  the rubato.
- **New:**
  - `continuo/events.py` reads any Composer events score.
  - `continuo/score.py` covers the full orchestra.
  - The sampler can hold long notes and stretch 3 semitones past an instrument's range.
  - Timing sidecars drive the Score window.
- **Sampler pitch bugs fixed** (Kyle heard wrong notes):
  - Salamander's B3–C#4 played a semitone sharp in every earlier piano render, in
    projects 21 and 22.
  - VSCO's timpani hits were up to 78 cents off; a measured correction now fixes them.
- **Waiting for Kyle's ears.** See `projects/24-river-under-ice/README.md`.

## Earlier (2026-12-14): sound vocabulary and voice build-up (another session)
- **`projects/20-terms`:** Kyle names a word, and Claude renders clips of each meaning.
  - Done: "clean", "distortion", "tinny" and "harsh".
  - New voices are in `continuo/synth.py` (glass, keys, pipe, sub, saw, wire, analog,
    analog_line, sine, harmonic).
  - New digital distortions are in `continuo/fx.py` (bitcrush, downsample, wavefold).
  - Glass works from motif root C3 to about C4 and is too high from E5. The top edge
    isn't pinned yet.
  - Kyle liked the sub syncopated rhythm and wants to explore it more.
- **Key finding:**
  - Kyle disliked every synth voice so far. After many wrong guesses (harsh, tinny,
    strike/ring, tone balance, MIDI-ness), he named the flaw: **how each note is cut
    off when the next one plays.**
  - `synth.play()` renders every note as its own sound. `analog_line` is the first
    continuous (legato) voice, in `transitions.py`. Kyle heard it but named "something
    else wrong" without saying what, and asked how the sound is made.
  - Untested suspects: the L/R double-take flam, the room's discrete early echoes, and
    instant level/filter jumps.
- **`projects/23-build-up`** (paused, Kyle wants a different approach):
  - Start from a pure sine and add one piece per step.
  - Every step plays scale, chords and melody in one clip.
  - Step 2 (three overtone recipes) is waiting for his pick.
- **Project 22, Romantic piece:** paused.
  - Opening (`gallop.py`) and the C#m arrival are keepers.
  - The melody over the progression isn't working yet.
  - See its README, "Where it stands".
- **New tools:**
  - **Score window** (`Score.lnk`): live sheet music in a dark theme, with zoom,
    click a note to play from there, and chord labels.
  - **`continuo/score.py`:** pieces written in beats, for piano plus cellos and basses.
  - **`continuo/sampler.py`:** plays SFZ instruments.
  - **`continuo/harmony.py`:** a clash check.
- **Commit:** still nothing committed since `e5d92a1`.

## Next session: start here
1. **BBC Symphony Orchestra Discover** (Spitfire, free, about 200 MB, VST3). Kyle is
   excited to try it.
   - Kyle creates the Spitfire account and runs their installer (his steps).
   - Then Claude tests hosting it offline from Python via Spotify `pedalboard`
     (untested), and compares it with VSCO 2 on the same short passage. Kyle's ear picks.
   - Read the EULA before publishing anything made with it.
2. **Concertos** (Kyle: three piano concertos, Rachmaninoff 2 and 3 as the ideal; they
   can be long). The pipeline is **score → performer → samples**:
   - **Score:** notes plus composer markings (dynamics, articulations, phrasing, tempo).
   - **Performer layer:** turns markings into library-specific playing: dynamic curves,
     legato overlaps, timing, articulation switching. Kyle: samples "need to be used
     correctly… you've got to do the work to play each part", and that suits Claude.
   - **Write for the instruments:** keep an instrument profile per library (CLAUDE.md
     rule).
   - Kyle likes cellos, finds woodwinds manageable, brass often tinny, and violins whiny.
   - **Samples downloaded** in `references/samples/`: Salamander Grand Piano V3
     (48k/24, CC-BY 3.0: credit it) and VSCO 2 CE (75 SFZ, CC0; no loops/legato).
     Both now play through `continuo/sampler.py`; the listening tour is
     `projects/21-sample-tour` (waiting for Kyle's ears).
3. **Live score: a read-only Score window now exists.** It is `Score.lnk`, built from
   `scoreview/app.py`. It is a dark-theme desktop window: Verovio renders whatever
   `continuo.score.Piece.save` last wrote to `renders/scores/`. Kyle can see notes and
   rhythm, zoom (Ctrl+wheel or the − + buttons), and click a note to hear the render
   from there with the notes lighting up. He can't edit them. Editing in MuseScore is still the plan below:
   **Live MuseScore link ("hot reload")**: Kyle wants real-time back-and-forth on an
   open score; reloading MusicXML is too slow. MuseScore Studio 4.7.4 is installed.
   - Plan: **our own plugin plus a small server**, modelled on ghchen99/mcp-musescore
     (best of the community ones, active, MS 4.7+).
   - All community plugins use MuseScore's `api.websocketserver`, which listens on
     **all interfaces, unauthenticated** (port 8765). Ours must check a secret token on
     every message, do no file writes and no code execution, and Kyle declines the
     firewall prompt.
   - mcp-score (tskovlund) was vetted: thin, stalled, runs arbitrary Python, needs 3.14.
4. **Commit:** everything since `d246e9d` is uncommitted (a lot).

## Finished 2026-12-11, waiting for Kyle's ears (each README has "What Kyle heard")
- **Deftones studies,** all complete with section renders:
  - `projects/17-study-be-quiet-and-drive`: drop C#, Db major, a stereo wall, no clean layer.
  - `projects/18-study-sextape`: C major, 90→92 bpm, B/A/E ringing through every chord.
  - `projects/19-study-cherry-waves`: A major, 124 bpm, his real vocal over our bed.
  - Shared vocal fingerprint: no phrase starts on beat 1; held 9ths and major 7ths;
    scoops; notes that sag flat; almost no vibrato.
- **The subagent's three voice-led arpeggio versions:** `projects/15-voices-subagent`.
- **Producer pass:** `projects/14-producer-pass`; mix tools in `continuo/mix.py`.
- **Open question for Kyle:** extend the Survival study (`projects/12-survival-study`)
  to recreate every section, not just the verse.

## What works (Kyle approved)
- **Drums:** the recorded Naked Drums kit (`continuo/kit.py`).
  - Six grooves in `projects/05-drums`: "POC working".
  - The `ride` voice renders very slowly (each hit re-chokes earlier voices).
- **Guitar:** djent build-up chain; clean cab, overdrive, fuzz, high-gain and combos liked.
- **Kerr bass rig** (`continuo/kerr.py`). Best: t4, t6, t12–t15. Step 4 is resonant.
  - Now has `wide=True`: the bass amp centred, the guitar-amp side voiced L/R.
  - **What drives a song:** the open low D with the kick.
- **Muse/Wolstenholme rig** (`continuo/wolstenholme.py`): 12/13 full range plus
  `stereo=True`. Kyle: "the wide is doing magic". `projects/11-wolstenholme-rig`.
- **Width is magic** (taste profile): a mono low end with the dirt voiced differently L/R.
- **Mix tools** (`continuo/mix.py`): compressor (parallel, sidechain), glue, transient
  shaper, ducking, tape, stereo EQ, M/S, plate, delay throw, limiter, LUFS. The producer
  pass, 0-raw → 5-master, is in `projects/14-producer-pass` (not yet heard).
- **Song study method:** `projects/12-survival-study` is the model. Kyle: "the best study
  all session".
- **Voice-led writing:** `projects/16-voices` is "better. Need work. But better."

## Rules learned (also in CLAUDE.md)
- Evoke, don't emulate.
- Claude owns all software: desktop apps, never a browser.
- Never play sound while testing.
- Lead with audio, short text.
- Start simple; songs must develop.
- Separate the composition from the sound, but write for the instruments.
- Study songs fully, using online breakdowns too.
- No fuzz for "resonance"; depth is not added sub.

## Open threads
1. **Vocals (Chino):** the goal is the voice synth's own range (whisper → scream, bent
   and held dissonances, real grit).
   - `projects/07-voice/range.py` was "comically bad".
   - Consider a better glottal model, or recorded human grit as a texture.
   - Copying his pitch was dropped (CREPE helped, but not enough).
2. **Royal Blood "Hole":** best tab is UG hole-bass-1495021 (drop Eb, ~136 bpm). Kyle
   pastes the tab text and Claude converts it to MIDI.
3. **"Hole in Your Heart":** C#m – A – F#m – B used in `projects/16-voices`. The audio
   also shows a drop to G at ~1:41 (unconfirmed).
4. **Chevelle *An Evening With El Diablo*:** separated, not yet measured. Step 4 of
   the Kerr rig sounds like it.
5. **NIN, Muse Unravelling:** stems are ready; waiting on Kyle's timestamps.
6. **Songs** (`projects/10-songs`): 1 and 2 "don't go anywhere"; 3 "passable".
7. **Tools:** the Board isn't tried yet. The Continuo instrument app is a candidate
   for removal (Kyle: "not what I'm looking for").
