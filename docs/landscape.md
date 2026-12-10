# Landscape: tools and projects near what we do

## How others made code-built instruments sound great (follow-up, 2026-12-10)

Kyle's steer: not AI or composition; how others made great-sounding instruments in code.

1. **Mutable Instruments** (Plaits, Rings, Elements; github.com/pichenettes/eurorack;
   code MIT (?)).
   - Rings and Elements are an exciter into a modal resonator bank: per-mode decay,
     stretched partials, a position comb, and odd/even modes split for stereo.
   - Plaits' drums: hats are square-oscillator clusters through a bandpass (not noise);
     kick and snare are resonant filters pinged by pulses.
   - Its low-pass gate makes level and brightness decay together: a big reason it sounds
     "alive".
2. **ChowKick** (Chowdhury-DSP) and Kurt Werner's 808 circuit work: a shaped pulse into a
   nonlinear resonant filter. The pitch drop comes from the filter itself, not a sine
   sweep. A direct fix for our electronic kick.
3. **Airwindows** (MIT (?)). "Console" encodes each channel with sin() and decodes the
   bus with asin(), so summing is gently nonlinear: loud overlapping parts interact
   instead of stacking sterilely. Also Density, Spiral and ToTape saturators.
4. **Valhalla DSP blog** (Sean Costello): reverb design.
   - Allpass diffusion; FDNs with Hadamard mixing and a low-pass in each loop.
   - Slowly modulated delays to kill metallic ringing; early reflections separate from
     the tail.
   - Insight for "between the notes": a real recording never goes digitally silent.
     There's always room tail, amp hiss and string residue.
5. **Julius O. Smith, *Physical Audio Signal Processing*; Faust physmodels; STK.**
   - Extended Karplus-Strong: a pick-position comb, and velocity controls brightness.
   - Commuted synthesis: the body's impulse response becomes the excitation.
   - Palm mute modelled as *time-varying localised damping* while the palm rests on the
     string. Nobody has written a dedicated palm-mute paper.

**Copy-paste performances:** vary every note (excitation, velocity tied to brightness
and decay, micro-timing, slow pitch and cutoff drift). Sample kits use 4–10 round-robins.
Double-tracks need independent variation.

**More:**
- **Drums:**
  - Snare: Bilbao's DAFx-14 snare (wires collide with the membrane, so wire noise is
    gated by the membrane's motion, not an independent burst).
  - Cymbals: Skare and Abel's ~2000-mode GPU cymbals (DAFx 2019, AES 2022).
  - `nlm` nonlinear modal externals (2026).
- **Amps:**
  - Guitarix (Faust): TubeScreamer, two 12AX7 stages, JCM2000 tonestack.
  - Pakarinen and Yeh 2009 review of tube amp modelling (free PDF).
  - Open amp and effect code: ZamTube (WDF triode), SwankyAmp, ChowDSP BYOD,
    ChowTapeModel.
- **Synths:**
  - Zavalishin, *The Art of VA Filter Design* (free PDF; ZDF/TPT filters with in-loop
    nonlinearities).
  - Open synths: Surge XT (BLIT oscillators, Plaits port, vintage filters) and Vital.
  - For NIN: low-pass-gate envelopes, Airwindows saturation, Syntorial's "Closer" bass
    recipe.

## First pass

Researched 2026-12-10 by a subagent. Licences marked (?) weren't verified. Check before
relying on them.

## Top candidates

1. **Faust:** a functional DSP language. One source compiles to a Web Audio worklet
   (`@grame/faustwasm`), C++, and more, and renders offline from Python via DawDreamer.
   That would give one source for both our real-time GUI and our Python renders.
   - Libraries include waveguide strings, virtual-analog filters and clippers.
   - Julius O. Smith publishes a Claude Code `faust` skill:
     `/plugin marketplace add josmithiii/gists`, then `/plugin install faust@josmithiii-gists`.
   - Grame ships `faustbrowser-mcp` (compile, run, set parameters, get audio metrics),
     the official form of our "Claude measures, can't hear" loop.
   - https://faustdoc.grame.fr/manual/llm/
2. **Neural Amp Modeler (NAM)** in the browser (`neural-amp-modeler-wasm`) and the
   TONE3000 capture library. Real amp captures to measure our chains against, or to use
   directly. Each capture has its own licence. https://www.tone3000.com/blog/introducing-the-nam-web-player
3. **python-audio-separator** with BS-RoFormer / Mel-RoFormer models: cleaner stems than
   htdemucs, especially bass (2026 benchmark). https://github.com/nomadkaraoke/python-audio-separator
4. **Drum sample kits** (licences from sfzinstruments.github.io/drums):
   - CC0 or public domain: Big Rusty Drums, Unruly Drums, SM Drums.
   - CC-BY-4.0: Muldjord (deep multi-mic rock kit, DrumGizmo/SFZ), Naked Drums (5
     velocity layers, 10 round-robins), DRS.
   - CC-BY-SA: Salamander, AVL.
5. **Strudel:** TidalCycles mini-notation in the browser, the fastest way to sketch
   polymeter and motor rhythms. A sketchpad, not a sound engine (no export, basic
   synths). AGPL-3.0. https://strudel.cc

## By area

- **Amp modelling:** AIDA-X (GPL-3); Spotify `pedalboard` (GPL-3, hosts VST3 from
  Python); Guitarix (amp stages written in Faust, so readable). Cab IRs: freeware
  packs (Kalthallen, Redwirez free, God's Cab) are mostly no-redistribution, so they
  live in gitignored `references/`.
- **Environments:** SuperCollider (deepest; not in a browser), Elementary Audio
  (functional JS DSP), Csound WASM, WebChucK.
- **Synths to study:** Surge XT (GPL-3, very readable DSP), Vital/Vitalium,
  Dexed (FM), Cardinal (VCV Rack in a browser). Syntorial has a NIN "Closer" bass
  recipe. Muse: Bellamy uses an Arturia MatrixBrute (musewiki.org/Keyboards).
- **ML DSP:** RAVE (IRCAM; ≥8 GB GPU, days of training; CC BY-NC (?)). A 2025
  Frontiers paper on differentiable gray-box effect modelling is the closest to fitting
  our hand-built chain parameters to a reference.
- **Analysis:** Matchering (GPL-3; EQ and loudness matching to a reference), librosa,
  Essentia (AGPL-3; richer descriptors).
- **AI + music:** Faust's LLM page (skill, MCP, agentic WASM composition); agentic
  Max/MSP via MCP (ISMIR 2025 LBD); LLM2FX (arXiv 2505.20770). Nothing found that
  publishes our "can't hear, so it measures" method.
- **Learning:** Julius O. Smith, *Physical Audio Signal Processing* (strings,
  pickups) https://ccrma.stanford.edu/~jos/; David Yeh's thesis on distortion circuits
  (2009); Wright et al. 2020 and the 2022 review of neural amp emulation (Applied
  Sciences); Will Pirkle's plugin books; DAFx proceedings; Jatin Chowdhury / ChowDSP.
