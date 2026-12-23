# 23: Survival breakdown riff

**Goal:** prove we have the breakdown riff from Muse's "Survival" (Songsterr's
"Instrumental", bars 81–82, played twice), then recreate its guitar sound.

**On the record:** 2:55.7–3:07 of the single, right after "win", at **82 bpm** (measured on
the full mix; the 16th grid at 82 lines up with every hit). Song facts and the whole-song
measurements are in `projects/12-survival-study`.

## The riff
- **Cell (two beats):** an 8th that slides an octave down into the root, two 16ths on the
  root, then two 8ths on the root.
- **Bar 81:** the cell twice.
- **Bar 82:** the cell once, a slide-off with no target, then a chromatic climb
  **F–F#–G** (8ths, palm-muted, tremolo-picked in 32nds) back into G#.
- **The two tabs** agree on the notes and differ in octave and voicing:
  - Songsterr: a 7-string, low string dropped to G#1 (G#1 E2 A2 D3 G3 B3 E4). Open-string
    root, single notes, the climb on the E2 string above the root.
  - The other tab: standard 6-string, G#5 power chords at fret 4 (G#2), the climb on the
    low E below the root.
- **Full mix:** the climb is F–F#–G (confirmed); the slides show as octave falls into G#.
  The section is very loud (about −5.6 LUFS) and wide above 200 Hz (L/R correlation
  0.35): double-tracked guitars. Measure tone from the full mix, not Demucs stems (Kyle:
  the separation strips out the fullness we're trying to match).

## The rig (research, 2026-12-14)
No interview names the amp or tuning for Survival itself.
- **Studio (strongest source):** engineers Adrian Bushby and Tommaso Colliva on *The 2nd
  Law* at AIR: real mic'd amps, not modelling. Diezel VH4, Vox AC30, Marshall 1959HW,
  Hiwatt 100, Roland JC-120 and Fender combos into Mills 4x12s. Two mics per speaker
  (always an SM57, plus a 421, Neumann FET, Royer 121, 414 or ribbon), U87 room mics,
  Neve 31106 preamps, Pultec/Neve EQ. Bass: clean Markbass blended with distorted Marshall
  DBS heads and Z.Vex fuzzes. ([Tingen, 2013](https://tingen.org/muse-2nd-law))
- **Consistent studio palette across albums:** Diezel, Marshall, AC30
  ([Drones, SOS](https://www.soundonsound.com/techniques/inside-track-muses-drones);
  [Simulation Theory, Premier Guitar](https://www.premierguitar.com/artists/muses-matt-bellamy-unusual-collisions)).
- **Guitars:** a Manson 7-string (Black 7 String live from Sept 2012, with Survival in its
  song list; an Alloy 7-string in the studio), fan wiki only
  ([MuseWiki](https://musewiki.org/Manson_Black_7_String)). The Olympics performance was
  mimed on the Eb-tuned Manson Carbon.
- **Live 2012–13:** two Kemper Profilers in parallel plus an Axe-Fx II; Fuzz Factory,
  Fuzz Head, Whammy, OC-2 octave ([MuseWiki](https://musewiki.org/Guitar_effects); not
  confirmed by an interview).
- **Tuning:** Songsterr's 7-string with low Ab fits the 7-string Mansons; MuseWiki's tab
  says standard; a 2012 lesson reportedly says Eb. Unsettled.

## Tools (research, 2026-12-14)
**Songsterr's Synth playback** (read from its page code): MIDI through FluidSynth in the
browser with "SGM Plus HQ", their build of the free SGM General MIDI SoundFont. It also
has a server-rendered audio path; which one this tab uses wasn't confirmed.

**Free route to the real sound** (DI → amp → cab):
- **Amp:** [Neural Amp Modeler](https://github.com/sdatkinson/neural-amp-modeler) (MIT).
  `nam.models.init_from_nam` loads a `.nam` capture in Python with the torch already in
  `.venv`. Captures on [TONE3000](https://www.tone3000.com) (licence "T3K": use and publish
  renders, don't redistribute the file; download by hand, keep out of git): Diezel VH4,
  Marshall JCM800, AC30, Fuzz Factory, Big Muff. NAM A2 files may need unpacking first.
- **Cab:** a 4x12 V30 impulse response from TONE3000, applied with
  `scipy.signal.oaconvolve`.
- **DI (the playing):** sampled DI guitars with palm mutes and slides, e.g. Unreal
  Instruments [Metal-GTX](https://sfzinstruments.github.io/guitars/metal_gtx) (SFZ, through
  our own sampler; licence to check); our modal string model as fallback. Newer options:
  [GRM Guitar](https://github.com/innermost47/grm-guitar-vst) (open-source physical model
  with an offline render, very new) and the Unirock HumStrat VST3 (unsigned installer:
  Kyle's call).
- **Fuzz is NAM's weak case** (no self-oscillation, no pickup interaction).

## Renders
- `tab1-plain.wav` (`render.py plain`): a bare plucked tone two octaves up, notes and
  rhythm only. Every 16th checked against the spectrum.
- `sgm-tab1-{dist,fast,rhythm}.wav` (`sgm.py`): FluidSynth 2.6.4 + SGM v2.01
  (`references/samples/sgm/`, from [archive.org](https://archive.org/details/SGM-V2.01)):
  Songsterr's 7-string version on three distortion patches, tremolo on "Muted Dis.Gt".
- `tab1.wav` / `tab2.wav` (`render.py`): first pass through our own djent chain, not yet
  sent.
- `diezel-{a,b,c}.wav` (`diezel.py`): our string-model DI (peak −10 dBFS) → NAM capture of
  a Diezel VH4 → Marshall 4x12 V30 IR (421 + Royer 121 blend), double-tracked hard L/R.
  The rig code is `continuo/rig.py`.
  - a: amp alone, dark IR (EV MIX D). b: Tube Screamer boost, dark IR. c: boost, bright
    IR (EV MIX B).
  - Gear (TONE3000, T3K licence, in `references/tone3000/`, never committed):
    [Diezel VH4 (Tool) amp head](https://www.tone3000.com/tones/diezel-vh4-tool-amp-head-64284)
    by buoliver, [Marshall 4x12 V30 IR](https://www.tone3000.com/tones/marshall-4x12-v30-ir-2129)
    by magister.
  - NAM A2 files are a `SlimmableContainer`; `rig.py` loads the full-size WaveNet inside
    it with `neural-amp-modeler` 0.13.0 (in `.venv`). About 6× real time on CPU.
  - Against the full mix (band shares, dB): mids 300 Hz–2 kHz −7 to −9 (record −4.8);
    2–6 kHz −3.5 to −6 (record −10.5). So ours is thinner in the mids and fizzier on top,
    though the record's numbers include bass, drums and vocal. Below 80 Hz the cab
    rolls off; the record's G#1 weight is the bass.

- `gtx-{a,b,di}.wav` (`gtx.py`): the riff on **recorded DI samples**, Unreal
  Instruments' [Metal-GTX](https://unreal-instruments.wixsite.com/unreal-instruments/metal-gtx)
  (humbucker DI, 44.1k/24 FLAC, F#1–E5 double-tracked in stereo; free incl. commercial
  use, no credit; don't modify or redistribute the samples; in
  `references/samples/metal-gtx/`). Same Diezel + IR; each stereo side (a separate take)
  through its own amp and cab. a: no boost, b: TS boost, di: raw.
  - Played from its per-articulation patches (`Programs/Individual Patchs/METAL-GTX_Full/`)
    with `Instrument(..., keyswitched=True, sample_dir=Programs)`. Slide_Down samples are
    keyed by the landing note and land in ~0.1 s; the longest is 8 semitones, so the
    slide into G#1 starts 8 frets up. Slide_Out is keyed by the starting note.
  - Picking: downstrokes on the 8th positions, upstrokes on the 16ths between.

- `gtx2-b.wav`, `gtx2-b-match.wav` (`gtx.py dial`): dialing in toward the record.
  - Slides: a recorded G#2 (Sus_Down) walked down 12 frets in steps across the 8th note
    by variable-rate resampling (`warp` + `fret_slide`), losing energy to friction; the
    slide-off walks 9 frets and fades as the finger lifts. The record's slides fill most
    of the 8th (~0.2–0.3 s), unlike the library's 0.1 s Slide_Down.
  - Tone: the record's riff section (full mix, 1/3-octave long-term average spectrum)
    has more 250 Hz–1 kHz and less 1.6–4 kHz than ours. `match_eq` applies that tilt
    with a linear-phase FIR, 200 Hz–5 kHz only (bass/kick below, cymbals above), smoothed
    by a 3-band median so the held vocal (Eb5 622 Hz, 1244 Hz) isn't matched. Applied:
    +1.4 to +4.4 dB at 250 Hz–1 kHz, −2.2 to −4.7 dB at 1.6–4 kHz.

- `gtx3-82.wav`, `gtx3-100.wav` (`gtx.py feel`): Kyle heard gtx2 as too slow. Measured:
  the record's riff, its chorus and our render all autocorrelate at exactly 82.0 bpm
  (beat lag 0.731 s, bar 2.926 s). The difference is feel: our 80–300 Hz envelope swelled
  through each beat and dropped out at the slide-off; the record's is chopped at every
  16th and never gaps. Fix: each picked note damped at 90% of its length (60 ms damp),
  the slide-off fading only to 45% as the climb starts. A 70% gate overshot (silent
  gaps of −30 to −40 dB; the record's dips are −5 to −15). 100 bpm rendered for Kyle's
  ear alongside the measured 82.

- `gtx4-room3.wav`, `gtx4-room0.wav` (`gtx.py room`): back to ringing notes, plus a big
  room. Kyle on the record: "noise carried between the notes, but each note lands, with
  a punch and energy... the rhythm is clear at the same time, there's this reverberance
  between the notes."
  - `feel.py` measures it at each onset, per band: punch (dB jump into the note) and
    carry (dB sag before the next). Record: about +3 / −3.5 in every band: dense,
    always sounding. gtx2 (ringing) was close in low and mid, spiky on top (+5.0/−5.5);
    gtx3 (damped) made every band worse.
  - Bus compression doesn't change it: the high-gain amp already holds the level flat,
    so a compressor just turns everything down evenly (tested at 4 and 8 dB GR: no
    change once level-matched).
  - A big room (`big_room`: reflections at 12–51 ms like distant room mics, rt60 1.6 s,
    high-passed at 150 Hz) is the lever. Searched room level × rt60 against the record:
    0 dB / 1.6 s is closest (mid +3.6/−3.2, top +3.5/−3.1), −3 dB next.

- `mix-0..6` (`gtx.py explore`): one change each from gtx4-room0, the matching EQ fitted
  once on the base and applied unchanged to all (refitting per variant would erase the
  differences). 0 base · 1 DI 6 dB hotter into the amp · 2 6 dB softer · 3 our fuzz
  (`continuo.fx.fuzz`, 24 dB) before the amp · 4 power chords (root, fifth, octave,
  strummed 6 ms per string) · 5 four takes (a second DI pass, other round robins) ·
  6 bright IR mix (EV MIX B).

- `mix-7-std-power`, `mix-8-std-power8` (`gtx.py voicings`): standard tuning, G#5 at
  fret 4 (G#2+D#3, and +G#3). Prompted by the record's strong G#3 (CQT note profile over
  the riff, relative to G#2: record D#3 −7.9, G#3 −6.4, D#4 −12.3, G#4 −17.7). The
  hypothesis failed: distance over D#3–G#4 is 3.9 dB for mix-0, 4.0 mix-4, 5.3 mix-7,
  5.7 mix-8, and no voicing reaches the record's G#3, so that peak is partly other
  instruments. The big gap is **G#1: record +0.8 dB vs ours about −40**. That is the bass
  doubling the riff an octave down; a guitar cab can't make it.

- `bass-12.wav`, `bass-14.wav` (`bass.py`): mix-0's guitar plus the Wolstenholme bass
  rig doubling the riff (G#1 gallop, walking F1–F#1–G1 under the climb, no slides),
  rig settings 12 and 14 from `projects/11-wolstenholme-rig`. The bass level is solved
  by bisection for the record's G#1-vs-G#2 balance (+0.8 dB; guitar alone −43.5): about
  −3 dB under the guitar's RMS. Bass dry and centred, under the guitar's room.

- `sub-220`, `sub-120`, `sub-120-hpg` (`bass.py subs`): the bass rig's clean sub path
  only (dirty=0, no synth, mono). sub-120 low-passed again at 120 Hz. sub-120-hpg also
  high-passes the guitar at 110 Hz (the guitar alone had more 60–120 Hz than the whole
  record: its cab boom at G#2), at sub-120's bass level (−8.2 dB; re-solving the G#1/G#2
  balance misreads once the guitar's G#2 is cut). Band shares (sub/low/lowmid/mid):
  record −7.0/−6.8/−7.8/−4.8; bass-12 −7.3/−5.5/−7.5/−6.2; sub-220 −7.2/−4.8/−8.0/−6.6;
  sub-120 −7.8/−5.0/−9.3/−5.7; sub-120-hpg −7.7/−7.1/−9.0/−4.7 (closest).

- `open-a`, `open-b` (`bass.py open`): Kyle on sub-120-hpg: "compressed... as if the
  detail has been taken out, like the bit rate is too low" (the same words as the bass
  rig's round 4: a missing top end). Measured re 1 kHz: ours was 22 dB under the record at
  8 kHz. Both cab IR mixes fall ~21 dB from 6 to 8 kHz (a dark 421 + ribbon blend; the
  engineers always had an SM57 too). The matching EQ now runs 200 Hz–12 kHz (limit 20 dB)
  and BANDS reach 16 kHz. Bug fixed on the way: the smoothing overwrote the edge band
  with its neighbour, so the 8 kHz correction was never applied. Now within ~2–4 dB of
  the record up to 10 kHz (12.8 kHz still −20: mostly the record's cymbals). b: room
  4 dB lower.

- `top-66`, `top-33` (`bass.py top`): the above-5 kHz part of open-a's correction scaled
  to 2/3 and 1/3 (8 kHz: −9.5 and −15.0 dB re the record; open-a −3.7, sub-120-hpg −22).
  The record's top also holds cymbals, so a full match over-credits the guitar.

## What Kyle heard
- Diezel a/b/c (smooth-glide slides): "better I guess but this is wrong. Doesn't sound
  like a guitar. Sounds like a sci-fi laser sound effect put through a distortion pedal."
  Likely cause: the slides swept pitch continuously, which no fretted guitar does (the
  fret under the finger sets the length, so a slide is a fast chromatic run); a smooth
  sweep into high gain is the classic laser. `render.py` now steps slides fret by fret
  (`fret_slide`, `continuo.bass.note(pitch_curve=...)`). Test pair:
  `diezel-b-fretslide.wav` and `diezel-b-noslide.wav` (`diezel.py slides`).
  If the no-slide version still isn't a guitar, the DI itself is the problem: next step
  is recorded DI samples.
- Fret-step slide / no-slide: "the fast chromatic run is better, but the rest of it is
  not working." So the string-model DI is the weak link → recorded DI samples (gtx.py).
- top-66 / top-33: picked **top-66**: "Let's work with this." Frozen as
  `continuo/muse_rig.py` and used for `projects/24-muse-riffs`.
- open-a / open-b: "Now it sounds like too much treble or something like that." → top-66/33.
- sub-220 / sub-120 / sub-120-hpg: "The sound feels compressed or something, as if the
  detail has been taken out, like the bit rate is too low." → open-a/b.
- bass-12 / bass-14: "The bass adds too much muddiness. It needs to add depth without
  noise." The rig's fuzz and synth layer muddy the guitar's range → clean sub only.
- mix-7 / mix-8 (standard-tuning power chords): "Both of these worse." Keep Songsterr's
  7-string single notes.
- mix-0..6: "Aside from mix-4-power.wav I can barely hear any difference." Once the amp
  saturates and the room fills in, gain, fuzz, takes and mic blend fold into the same
  wall; the notes (voicing, register) are the lever that's audible.
- gtx4-room3 / gtx4-room0: "These are the best two so far." No specific notes; asked
  for a spread of directions to steer by ear (mix-*).
- gtx3-82 / gtx3-100: "100 is too fast, the first clip is not right." Damping the
  notes lost what the record has (see gtx4). Tempo stays 82.
- gtx2-b / gtx2-b-match: "Much better. Tempo needs to be faster to match." (The matched
  EQ is the keeper.)
- gtx a/b/di: "The slide needs work, but this is the best guitar sound we've created so
  far. It's not the guitar sound I'm looking for, but it's not a bad sound. It's just
  different." Recorded DI + NAM + IR is the right foundation; now dial in toward Muse.
- Plain clip: moved on to the sound (tempo first heard as 100 bpm; the record is 82).
- SGM clips: "all crap. Nothing like what I heard on Songsterr and nothing like the
  real song." Dead end. Songsterr's Synth button is labelled "audio generated by
  Songsterr Engine", so it most likely plays their server-rendered audio, not the
  in-browser FluidSynth path; we can't see that engine.
