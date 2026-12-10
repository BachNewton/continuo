# Status: where we left off (2026-12-10)

Read this first in a new session, after CLAUDE.md and docs/taste-profile.md.

## What works (Kyle approved)
- **Drums:** the recorded Naked Drums kit (`continuo/kit.py`, kit in references/drums).
  Six grooves in `projects/05-drums`: "POC working". The synthesized kit is retired.
- **Guitar:** djent build-up chain. Kyle liked clean cab, overdrive, fuzz, high-gain amp
  and all five combos (`projects/03-djent/build_up.py`, `combos.py`).
- **Kerr bass rig** (`continuo/kerr.py`, `projects/08-kerr-rig`). Best: t4 (perfect
  octave + fuzz), t6 (analog octave, deep), t12–t15 (layered, deep, grit). **What
  drives a song:** the open low D with the kick in unison. Step 4 (`simple.py step4`,
  resonant, shaped to Royal Blood "Hole": weight at 60–120 Hz, compression, notes
  ringing) is "closer", and sounds like Chevelle *An Evening With El Diablo*.
- **Kerr playing style:** hammer-ons/pull-offs off open strings, syncopation, high frets,
  bends (riff notation `h`/`p`/`b`). "Riff style right"; riffs must start *simple*.
- **Weird Fishes arpeggio** (`projects/06-weird-fishes`): echo-and-space version, with
  lows cut / low notes softer (r3 a, b) better.

## Rules learned this session (also in CLAUDE.md)
Evoke, don't emulate · Claude owns all software; desktop apps, never a browser · never
play sound while testing · lead with audio, short text · start simple and build up
together (otherwise "generic AI slop") · no fuzz for "resonance".

## Tools
- **Board** (Board.lnk): the vocabulary board, 5 bases × 12 qualities × 5 levels. Not
  yet tried by Kyle.
- **Continuo** (Continuo.lnk): the earlier instrument app. Kyle: "not what I'm looking
  for." Candidate for removal (`gui/`).

## Open threads
1. **Vocals (Chino):** `continuo/vocal.py` (formant voice) plus `sing_contour`.
   - Pitch tracking switched to CREPE (`continuo/pitch.py`) because pYIN made octave
     jumps. CREPE: "pitch is better" but it dropped in and out; on an isolated vocal,
     gate by loudness only (any sound is his voice): `crepe2-*` renders, not yet heard.
   - Findings: slow scoops, falls, held 9ths over chords, entries between beats, tiny
     vibrato. Kyle: the earlier voice was "too breathy". Screaming is still to do.
   - Clean sources: `references/*Cherry Waves Vocals Only*`, and BQAD "Far Away Drums
     Vocals Only" (htdemucs_ft separation was started).
2. **Royal Blood "Hole":** my draft transcription was wrong. Best tab: UG
   hole-bass-1495021, drop Eb (Eb A D G), ~136 bpm (Songsterr). Kyle pastes the tab
   text and Claude converts it to MIDI. He loves its long triplet rhythm, fret slide and
   tone.
3. **"Hole in Your Heart":** C# minor, ~99 bpm, A ↔ F#m sections, then a drop to G at
   ~1:41 (♭VII of A). Kyle hasn't confirmed that this is his "flat 7" moment.
4. **Chevelle *An Evening With El Diablo*:** separated; tone not measured yet.
5. **NIN, Muse Unravelling:** stems separated, waiting on Kyle's timestamps.

## Not committed
Everything since commit 2b8499b.
