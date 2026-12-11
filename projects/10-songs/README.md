# 10: three short songs

Goal: three original 60â€“90 s songs built only from what Kyle already approved: the
recorded Naked Drums kit, the Kerr bass rig (step 4, resonant: `RESONANT` + `resonate`),
djent guitar, and the clean echo-and-space arpeggio. Each song is **one simple idea**,
varied by arrangement (who plays, filter opens, drops, stops, builds), not by more notes.

    .venv\Scripts\python projects\10-songs\songs.py        # all three, or pass 1 / 2 / 3

Renders go to `renders/10-songs/<n>-<name>.wav`, each with a spectrogram PNG and a
printout of the section-by-section RMS (the arc, in numbers).

## 1. Low D Engine (Kerr rig + drums), 104 bpm, D, 28 bars

The idea: the open low D on a 3+3+2 / 3+3+2 grid, kick in unison on every hit,
answered every other bar by one high note bent up a whole tone (G to A).

| bars | section | what happens |
|---|---|---|
| 1â€“4 | intro | the riff alone, behind a low-pass that opens over four bars |
| 5â€“8 | build | kick joins in unison; hats in bar 7; snare fill into the main section |
| 9â€“16 | main | full groove, drive bar / answer bar; no kick under the high note |
| 17â€“18 | stop | one low D + crash left to ring for a bar, then four eighths, bass + kick + snare |
| 19â€“26 | main 2 | ride instead of hats, crashes every two bars; every fourth bar the bend goes C to D, home an octave up |
| 27â€“28 | end | the high answer once more, then one last low D with the crash, ringing out |

## 2. Threes (djent guitar + bass + drums), 130 bpm, drop C, 36 bars

The idea: a three-sixteenth chug (`0 0 .`) run straight across three bars of 4/4, so it
lands somewhere new on each beat and realigns only at bar 4, where two open power
chords ring: Eb5, then Db5 (the flat second, Phrygian dark). Bass and kick double
every chug.

| bars | section | what happens |
|---|---|---|
| 1â€“4 | intro | one guitar take, centred, behind a closing-to-open low-pass |
| 5â€“8 | build | second take spreads it hard left/right; bass and kick lock to the chugs; snare roll into the main section |
| 9â€“16 | main | half time (snare on 3), china on every cell start, crash + kick + snare on the chords |
| 17â€“20 | break | guitars drop out: bass and kick play the cell alone for two bars, guitars back for one, then a stop: one chord and silence |
| 21â€“32 | main 2 | snare moves to 2 and 4 (the feel doubles), china on quarters |
| 33â€“36 | end | the cells once more, then one open low C chord ringing out |

Guitar: `render_take` with `POWER_CHORD` into `djent_chain`, double-tracked. Bass: the
Kerr rig retuned to drop C (C1 G1 C2 F2), through `resonate`.

## 3. Undertow (clean arpeggio, answered by a heavy section), 150 bpm, C minor, 40 bars

The idea: one 3+3+2 eighth-note arpeggio shape over Cm(add9) â€“ Abmaj7 â€“ Eb(add9) â€“ Bb6
(clean neck pickup, lows cut and low notes softer, dotted-eighth echo and a long room).
The heavy section answers with the same four roots as open power chords that ring, then
chug on the low C, while the arpeggio keeps going on top: heavy under beautiful.

| bars | section | what happens |
|---|---|---|
| 1â€“8 | intro | the arpeggio alone |
| 9â€“16 | build | soft ride quarters and kick on 1, then hats and a half-time snare; a crescendoing snare roll that stops a beat early |
| 17â€“32 | heavy | overdrive-into-amp guitars (combos.py "a"), Kerr bass in drop C, half-time drums; china on quarters for the second half. The arpeggio steps back but never stops |
| 33â€“40 | release | one last low C chord rings out with the crash, then the arpeggio alone, ending on a held Cm(add9) |

## Mix and checks

Each part is levelled, summed, run through a stereo-linked bus compressor (`glue`) and a
peak limiter for the drum transients (`limit`, ceiling 14 dB above the song's RMS), then
written at the common loudness. Without the limiter, snare peaks held the songs ~2â€“3 dB
below the other renders (crest 21 dB). First pass of song 2 had the bass masking the
guitars (centroid 350 Hz); the bass came down to 0.6.

| song | length | peak | RMS | crest | section RMS (dB) |
|---|---|---|---|---|---|
| 1 | 68.6 s | âˆ’5.3 | âˆ’20.2 | 14.9 | intro âˆ’24.4, build âˆ’20.1, main âˆ’20.7, stop âˆ’23.6, main 2 âˆ’20.6, end âˆ’22.1 |
| 2 | 70.5 s | âˆ’5.6 | âˆ’21.2 | 15.6 | intro âˆ’26.7, build âˆ’20.0, main âˆ’20.2, break âˆ’21.7, main 2 âˆ’20.1, end âˆ’20.2 |
| 3 | 70.0 s | âˆ’5.7 | âˆ’21.3 | 15.5 | intro âˆ’25.5, build âˆ’23.8, heavy âˆ’17.7, release âˆ’23.3 |

Render time: song 1 ~7â€“11 min (the Kerr rig renders the riff several times), 2 ~4 min,
3 ~2.5 min.

## What Kyle heard


- Songs 1 and 2: "suck. They don't go anywhere. Too simple." Also held back by the instruments we're still improving.
- Song 3 (Undertow): "passable in comparison".
- Lesson: keep each *riff* simple, but a song has to develop and go somewhere; a one-idea loop with level changes isn't enough.
Not yet heard.
