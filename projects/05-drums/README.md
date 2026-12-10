# 05-drums: grooves in the style of two nu-metal drummers

**Status (Kyle):** proof of concept working. All six grooves could work; they need the right musical context.

Goal: six original grooves on the Naked Drums kit (`continuo.kit`). Three take the
devices of Joey Jordison (Slipknot), three those of David Silveria (Korn). They use
each drummer's feel and devices in new patterns, not transcriptions of their songs.

Render: `.venv\Scripts\python projects\05-drums\grooves.py` writes
`renders/05-drums/<n>-<name>.wav` plus a spectrogram PNG for each.

| # | Name | Tempo | Devices |
|---|------|-------|---------|
| 1 | chug-lock | 150 | Jordison: kick sixteenth cells voiced like guitar chugs under a 2-and-4 backbeat; china on the and-of-4; bar 3 straight double-kick sixteenths with china quarters; bar 4 descending snare-tom fill |
| 2 | blast-halftime | 190 | Jordison: traditional blast (kick and snare alternating sixteenths, ride with the kick) flipping to half-time double kick with china quarters and snare on 3; bar 6 fast snare-into-tom roll |
| 3 | threes | 140 | Jordison: half-time breakdown (snare on 3) over a 3-sixteenth kick cell with china on each cell start, a dotted-eighth polymeter that realigns in bar 4; tom run grouped 3+3+3+3+4 |
| 4 | ghost-bounce | 98 | Silveria: swung sixteenth hats (swing 0.2) accented on the beats, snare ghosts around a backbeat dragged 14 ms, kick syncopated on the and-of-2 and and-of-3, open-hat lifts |
| 5 | slouch | 84 | Silveria: half-time feel, snare on 3 dragged 22 ms, kick on the a-of-1 and and-of-2, ghost notes, eighth hats lifting to an open hat on the and-of-4; bar 4 thins to a sparse tom answer |
| 6 | stop-time | 92 | Silveria: hip-hop break with swung sixteenth hats (swing 0.28) accented on the ands, open-hat flick on the a-of-3; bar 3 drops to kick and snare only, bar 4 dotted-eighth kicks under a ghost-note build |

Feel: `continuo.kit.render_pattern` takes `swing` (delay of the off-beat sixteenths,
as a fraction of a sixteenth; 1/3 is a full triplet shuffle) and `drag_ms` (snare
played late). Both default to 0. The Korn grooves use them, the Slipknot grooves play
straight.

## Findings

Not yet heard. Renders peak at -1 dBFS. All six hit the peak ceiling before the
-20 dBFS RMS target, so the sparser Korn grooves sit about 3 dB quieter in RMS
(-25.6 to -26.8) than the Slipknot ones (-22.2 to -23.1).
