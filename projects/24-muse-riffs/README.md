# 24: Muse-style riffs

**Goal:** ten original riffs in the style of Muse, on the guitar sound Kyle picked in
`projects/23-tab-riff` ("top-66"), for Kyle to listen to and pick from.

```
.venv\Scripts\python projects\24-muse-riffs\render.py [name-prefix ...]
```

Renders go to `renders/24-muse-riffs/`.

## The rig: `continuo/muse_rig.py`
The top-66 chain, frozen so every riff gets the same tone: Metal-GTX DI (each stereo side
a separate take) → NAM Diezel VH4 + Tube Screamer → Marshall 4x12 V30 IR (EV MIX D) →
big room (0 dB, rt60 1.6 s) → the matching EQ fitted to Survival, top-end restore at 2/3
(gains stored as numbers in the module) → guitar high-passed at 110 Hz → the
Wolstenholme rig's clean sub (low-passed at 120 Hz, −8.2 dB re the guitar) doubling the
low notes.

Riffs are text, one token per step: notes (`G#1`, chords `G#1+D#2`, power chords
`G#1:5` / `G#1:8`), `-` ring, `.` choke, and prefixes `m` palm mute, `t` tremolo, `s` slide
in (stepping fret by fret), `o` slide off, `h` legato (Metal-GTX's hammer-on patch, which
skips the pick attack with an SFZ `offset`, now supported by `continuo/sampler.py`),
`>` accent. Picking alternates by step. The bass follows picked single notes up to E2
and every chord's lowest note, and the guitar's rests silence it.

## The riffs (`riffs.py`)
Each is two bars, played twice, then an ending. Each evokes one Muse habit; none quotes
a real Muse riff (taste profile: "too close to the reference" is a dislike).

| # | name | bpm | key | the idea |
|---|---|---|---|---|
| 01 | gallop-turn | 132 | G# minor | the gallop on power chords, i to bVI, the harmonic minor's major V pulling home |
| 02 | pedal-point | 112 | G# harmonic minor | Bach-style pedal point: muted open low G# against a melody, touching the raised 7th |
| 03 | octave-engine | 140 | C# minor | 16th octave ostinato walking down C# B A G#, back up through the leading tone |
| 04 | phrygian-chug | 120 | E Phrygian dominant | muted 16th chugs on low E, stabs on F (the flat 2nd) and the mode's colours |
| 05 | tremolo-swell | 96 | G# minor | tremolo-picked power chords through i bVI bVII, iv bVI V |
| 06 | legato-romance | 104 | G# harmonic minor | legato arpeggios: i VI iv V, then the Neapolitan (A) to V7 |
| 07 | stop-start | 126 | B minor | huge hits and silence, answered by palm-muted pickups |
| 08 | diminished-spiral | 116 | G# harmonic minor | a dim7 arpeggio over a muted low G#, resolving to G# minor |
| 09 | chromatic-lament | 76 | G# minor | half-time: slide into the tonic, descend G# G F#, bVI to V, slide off |
| 10 | triplet-stomp | 100 | C# minor | swung triplets, a muted ghost before each beat, a falling turnaround |

## Checks
- Every riff parses to two whole bars (`render.py` refuses otherwise).
- Pitch: each patch's G#1, B1 and C#2 measured by autocorrelation on the raw samples
  (C#2 70–71 Hz: about 40 cents sharp, Metal-GTX's mutes carry `tune=7` plus the
  recording; still clearly C#2).
- 07 stop-start: with the full room (0 dB, 1.6 s) the rests were filled by the tail, so
  that riff uses `room_db=-12`; its rests now sit 23 dB below the hits.

## What Kyle heard
- "No these aren't great." Technique demonstrations rather than hooks, and no drums to
  groove against. Next attempt: projects/25-riffs.
