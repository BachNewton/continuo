# 08: Mike Kerr's rig, digitally

Reported rig (Guitar World, MusicRadar, Mixdown, Equipboard):
- **Bass:** short-scale (Gretsch Junior Jet, later a signature Fender Jaguar bass).
- **Octave:** EHX POG2 (two).
- **Pitch:** DigiTech Whammy / The Drop.
- **Amps:** the signal split between guitar amps (Fender Supersonic) and bass amps
  (Bassman). "Octave pedals and guitar amps"; the routing is what matters.

Settings aren't public: the chain in [`continuo/kerr.py`](../../continuo/kerr.py) is
informed guesses. Short-scale bass → POG2-style blend (dry + octave up) → split: a
cranked Fender-style guitar amp + 2x12, and a tube bass amp + 4x10.

## Playing style (Kyle)

Open strings with notes hammered and pulled off them, syncopated rhythms, a high
range, bends. The riff notation now has `h`/`p` (legato, no pick) and `b` (whole-tone
bend); see `parse_riff_ex` in `continuo/riff.py`. [`technique.py`](technique.py) has an
original riff in this style. **Kyle: "you've got the riff style right, now we just got
to get the sound."**

## Octave voice

- **Round 1:** the perfect octave (re-rendered 12 up) sounds best. The phase-vocoder
  "POG" octave has a metallic, wobbly ring: attacks smear, partials beat.
- **Round 2:** perfect + fuzz; a smoother phase vocoder (8192-sample window); an analog
  rectifier octave (Octavia-style). Kyle: these are the best so far; t5 sounds like two
  guitars; t6 is deep.
- **Depth and layers (t9–t12):** a sub-octave into a heavier compressed bass amp (+5 dB
  at 30–60 Hz on the rig alone); a second POG into a second, darker amp.
- **Grit (t13–t15):** hotter amps, a brighter fuzz, and a top-end exciter (t15). Kyle
  was asked which works; he said all three could work in context.
- **The moment Kyle loved** (t15 at ~6.5 s): the open low D (D1, ~37 Hz) hit with the
  kick, right after a bar up high. Contrast + heavy bass amp + bass/kick unison.

## Riffs

`riffs2.py` (gallop, swagger, pedal-climb): "the idea of the style is there and
correct" but "a bit uninspired… generic AI slop." Decision: go as simple as possible
and build up from there, together.

## Simple, step by step ([`simple.py`](simple.py))

1. **Step 1:** a high bend, then the open low D with the kick.
2. **Step 2:** the low D + kick drives every bar (eighths / syncopated 3-3-2). Kyle:
   both work; drop the high part.
3. **Step 3:** hotter, fuzzier. Kyle: not it, "maybe fuzz is not what I want… a
   richness, a deepness… something that resonates."
4. **Step 4:** resonance, shaped to Royal Blood *Hole*'s measured tone: weight at
   60–120 Hz, little sub, scooped mids, organ-like compression, notes ringing into
   each other. **Kyle: closer, and he likes it, but it sounds more like Chevelle
   *An Evening With El Diablo*.** That's a different style, riff and instrument sound,
   but another tone he loves.
