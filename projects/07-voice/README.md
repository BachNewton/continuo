# 07: Voice

**Goal:** capture what Kyle loves in Chino Moreno's (Deftones) singing in a voice we
build. Kyle: what makes him special is "how he bends the notes, he slides into them at
his own rhythm and is comfortable holding some dissonance before he resolves with the
harmony." Never a clone of his actual voice.

## Voice synth

[`continuo/vocal.py`](../../continuo/vocal.py) is source-filter synthesis: harmonics of
the sung pitch plus pitch-synchronous breath noise, through five vowel formants. It
adds scoops, glides, delayed vibrato and drift.

[`render.py`](render.py) sings an original slow D-minor line, wordless (croon, falsetto,
doubled wash). **Kyle:** "might work… it's got the bones," but it needs to sound more
like Deftones.

## Measurements (Be Quiet and Drive, Sextape; Demucs vocal stems)

[`measure_chino.py`](measure_chino.py), trusted:

- **Narrow range:** Bb3–F4 (BQAD) and A3–A4 (Sextape).
- **Small steps:** semitones and whole tones dominate; many repeated notes.
- **Slides:** about 18% of voiced time.
- **Vibrato:** subtle, ±6–7 cents at ~5 Hz. Our synth's ±30 cents is far too wide.
- **Breathiness:** HNR 12–16 dB.
- **Doubling:** Sextape is doubled/wide (L/R correlation 0.75); BQAD is nearly mono (0.95).

[`measure_chino2.py`](measure_chino2.py) (bends, timing against the beat, dissonance)
is **not trustworthy yet**. The note segmentation splits notes wherever the pitch moves,
so it can't see bends (it reads "0 cents"). The timing spread and the chord estimate
from the separated band stems are too noisy. Next: plot his pitch curves against the
beat and the band's harmony, and read them directly.
