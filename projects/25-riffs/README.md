# 25: Riffs as hooks

**Goal:** Kyle on project 24's ten Muse-style riffs: "No these aren't great. ... you make
the best riffs you can come up with using any instrument or style you want."

What went wrong in 24: each riff demonstrated a technique (gallop, pedal point,
tremolo...) instead of being a hook, and none had drums to groove against. Project 10's
lesson still holds: keep each riff simple, but it has to go somewhere.

So here: four riffs, each a hook in AAAB form (an idea three times, then an answer that
turns it round), played twice with drums that lock to it, the drums opening up the
second time. Each leans on one thread of the taste profile. Instruments are the ones
Kyle approved: the Kerr bass rig (resonant, projects/08), the recorded kit, and the
top-66 guitar (`continuo/muse_rig.py`) with its sub.

```
.venv\Scripts\python projects\25-riffs\riffs.py [a b c d]
```

| | name | bpm | instruments | the hook |
|---|---|---|---|---|
| A | two-voices | 112 | Kerr bass + top-66 guitar + kit | counterpoint: a low D figure, the guitar answering in the gap and climbing each bar; then contrary motion, bass climbing as the guitar falls, meeting on the leading tone |
| B | drone-on-top | 96 | top-66 guitar + sub + kit | heavy meets beautiful: D Bb / G A power chords in driving 8ths, changes landing early, A ringing on top of all of them (maj7 over Bb, add9 over G); the answer lifts the top to C# and resolves |
| C | hiccup-hook | 124 | Kerr bass (drop C) + kit | a hummable unison line: C, a rest, C C, G held, chromatic fall G F# F Eb C; the answer leaps up the octave |
| D | seven | 132 | top-66 guitar + sub + kit | 7/8 (2+2+3): muted chugs on low E, stabs E5 G5 A5 Bb5 (the tritone); the answer falls C5 B5 Bb5 |

## What Kyle heard
- "The problem is there's all generic, average. They never do anything interesting,
  they never take risks, they never take shape." → projects/26-risks.
