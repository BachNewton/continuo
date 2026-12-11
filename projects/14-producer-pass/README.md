# 14: producer pass on "heart arpeggio"

Goal: test the hypothesis from project 11. The depth Kyle loves comes from production
(saturated, compressed low mids, glue, a shared space, width), not from added sub.
Until now every render was the instruments summed, with no mix processing. This takes
project 13's piece (same notes, same drums, same `CALM` wide rig) and mixes it one move
at a time.

    .venv\Scripts\python projects\14-producer-pass\produce.py           # ~1 min (stems cached)
    .venv\Scripts\python projects\14-producer-pass\produce.py --fresh   # re-render stems (~4 min)

Every setting is in one dict per stage at the top of `produce.py` (`DRUM_BUS`, `BASS`,
`SIDECHAIN`, `SPACE`, `MIX_BUS`). The tools are in `continuo/mix.py`.

## Renders (`renders/14-producer-pass/`)

Each step adds one move to the step before it. 0–4 and 5b are matched to the same
integrated loudness (−20 LUFS). Inside each step every processed track is matched to
its raw loudness, so the drum/bass balance never moves and only the character changes.
`5-full-master` is loud on purpose (−10 LUFS): loudness is what a master is for.
`compare.png` overlays all the stages' spectra (mid and side).

| render | what it adds |
|---|---|
| `0-raw` | the current sum: bass rig + 0.9 × drums, no processing |
| `1-drum-bus` | drums: a little sustain (transient shaper), bus glue (2:1, 30 ms attack, auto release, −1.6 dB average), a parallel crushed copy (10:1, 0.1 ms attack, −9.8 dB average, highs shelved off, 4 dB under), the kit's room mics squashed (10:1), tape (6 dB drive) to round the peaks, a short room send |
| `2-plus-bass-processing` | bass: tape saturation (5 dB drive, slight asymmetry), a parallel compressed and saturated copy of 100–300 Hz only (6:1, −10.6 dB average, 3 dB under the band), lows mono below 120 Hz. The dirt keeps its width |
| `3-plus-sidechain` | bass below 250 Hz ducks up to 5 dB on each kick (1 ms attack, 20 ms hold, 110 ms release) |
| `4-plus-shared-space` | one plate send (1.5 s, 25 ms predelay, high-passed at 250 Hz) fed by drums (−14 dB) and bass (−20 dB), so both sit in the same room. Dotted-eighth delay throws on the bass's last note of bars 8 and 12, and on the final held B |
| `5-full-master` | mix bus: glue (1.5:1, −0.5 dB average), tape (3 dB drive), lookahead limiter to −10 LUFS / −1 dBTP (6.2 dB into it) |
| `5b-full-master-matched` | the same master turned down to −20 LUFS, for a fair A/B with 4 |

## Numbers

Band columns are each band's share of total power (dB). Crest is sample peak over RMS.
"crest 1s" is the median crest over 1 s windows, so one loud hit doesn't set it.
PLR = true peak − LUFS. "corr <80" is the L/R correlation below 80 Hz (1 = mono).

| render | LUFS | TP dBTP | crest dB | crest 1s | PLR dB | sub <60 | 60-120 | 120-300 | 300-2k | 2-6k | >6k | corr L/R | corr <80 | side/mid dB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0-raw | -20.0 | -1.4 | 20.5 | 17.6 | 18.6 | -9.3 | -4.0 | -5.1 | -7.9 | -21.8 | -27.2 | 0.77 | 0.98 | -8.6 |
| 1-drum-bus | -20.0 | -7.1 | 15.1 | 13.0 | 12.9 | -10.9 | -3.8 | -4.5 | -8.9 | -19.0 | -21.7 | 0.76 | 0.98 | -8.4 |
| 2-plus-bass-processing | -20.0 | -7.3 | 15.0 | 12.7 | 12.7 | -12.2 | -4.4 | -3.6 | -9.1 | -19.6 | -21.6 | 0.76 | 0.99 | -8.4 |
| 3-plus-sidechain | -20.0 | -8.1 | 14.2 | 12.8 | 11.9 | -12.1 | -4.4 | -3.7 | -8.9 | -19.4 | -21.6 | 0.75 | 0.99 | -8.2 |
| 4-plus-shared-space | -20.0 | -7.8 | 14.8 | 12.9 | 12.2 | -12.2 | -4.5 | -3.7 | -8.6 | -19.3 | -21.6 | 0.72 | 0.99 | -7.7 |
| 5-full-master | -10.0 | -1.0 | 11.6 | 10.7 | 9.0 | -12.8 | -4.5 | -3.6 | -8.7 | -18.9 | -21.4 | 0.70 | 0.99 | -7.4 |
| 5b-full-master-matched | -20.0 | -11.0 | 11.6 | 10.7 | 9.0 | -12.8 | -4.5 | -3.6 | -8.7 | -18.9 | -21.4 | 0.70 | 0.99 | -7.4 |

The tracks as they enter the mix:

| track | crest dB | crest 1s | sub <60 | 60-120 | 120-300 | 300-2k | 2-6k | >6k | corr <80 |
|---|---|---|---|---|---|---|---|---|---|
| drums raw | 23.5 | 20.5 | -8.1 | -4.9 | -5.8 | -6.0 | -23.4 | -25.0 | 1.00 |
| drums bus | 15.5 | 13.4 | -10.9 | -4.5 | -4.6 | -7.3 | -18.1 | -19.1 | 1.00 |
| bass raw | 12.1 | 10.2 | -10.3 | -3.1 | -4.6 | -12.0 | -20.6 | -33.7 | 0.96 |
| bass processed | 10.0 | 9.0 | -13.5 | -4.2 | -2.8 | -13.4 | -22.9 | -36.5 | 0.99 |
| bass + sidechain | 10.2 | 9.3 | -13.7 | -4.3 | -2.8 | -12.5 | -21.9 | -35.6 | 0.99 |

## What each step measurably did

- **Drum bus:** drum crest 23.5 → 15.5 dB (1 s windows: 20.5 → 13.4). The drums are
  denser and their peaks are no longer far above everything else. Most of that comes from
  the crushed copy and the tape: the glue alone *raises* crest slightly (a 30 ms attack
  lets each hit through and then holds the body down, which is what makes it punchy).
  The cymbals came up too (2–6 kHz +5 dB in the drums) even after shelving −8 dB off
  the crushed copy. Watch for sizzle.
- **Bass processing:** 120–300 Hz share −4.6 → −2.8 dB, the weight the ear reads as
  depth. The sub share fell instead (−10.3 → −13.5), at matched loudness: the depth
  here is built from the low mids, not added sub. Correlation below 80 Hz 0.96 → 0.99
  (mono lows). Side/mid stays about −5 dB, so the wide dirt is intact.
- **Sidechain:** a small but real change: −1.1 dB average, −5 dB on accented kicks,
  and only below 250 Hz. Mix crest 15.0 → 14.2 dB and true peak −7.3 → −8.1 dBTP:
  kick and bass peaks no longer stack.
- **Shared space:** overall L/R correlation 0.75 → 0.72 and side/mid −8.2 → −7.7 dB (the
  plate tail is fully decorrelated), with the lows still mono (0.99).
- **Master:** −10 LUFS, −1.0 dBTP, crest 11.6 dB (1 s: 10.7), PLR 9. That is
  commercial-rock territory: slightly more crest than a squashed modern master. Turned
  down to −20 LUFS (5b), its crest is 3.2 dB lower than step 4's at the same loudness.

## Didn't work, or watch for

- First pass: a 4 ms attack on the parallel crush and a +0.25 transient shaper made
  the drums *spikier* (crest 23.5 → 28 dB). A slow attack lets the hit through and
  squashes only what comes after it. Fixed with a 0.1 ms attack and tape on the bus.
- Without the high shelf, crushing the whole kit lifted 2–6 kHz by about 10 dB
  (cymbal wash). It is shelved back now, but the bus is still brighter than raw.
- `compare.png` shows a narrow line near 2.7 kHz in every stage. It is in the raw mix
  too, and the compression brings it up: probably a ring in the kit (ride or snare).
  A notch on the drum bus would fix it if Kyle hears it.
- The first throw normalised its echo to the gated note and spiked to +4 dBTP. The
  echo's first repeat now plays at the note's own level.

## What Kyle heard

(not yet heard)
