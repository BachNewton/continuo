# Status: where we left off (2026-12-11)

Read this first in a new session, after CLAUDE.md and docs/taste-profile.md.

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
     `continuo/sfz.py` still needs pitched-instrument support (pitch_keycenter,
     lokey/hikey, release, ampeg).
3. **Live MuseScore link ("hot reload")**: Kyle wants real-time back-and-forth on an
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
