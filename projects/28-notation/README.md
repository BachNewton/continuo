# 28 · Does the notation Claude composes in change the music?

**Kyle's hunch:** it makes a big difference to quality. This tests it by ear, blind.

| method | how the notes get written |
|---|---|
| Python | the way we have worked so far (`projects/22-romantic/arrive2.py`): helper functions, chord tables and loops build many of the notes |
| shorthand | every note by hand as text, voices stacked bar by bar, a bar check; code only to repeat, slice or transpose a phrase (`continuo/shorthand.py`) |

## The test
- **Six writers** (subagents), one per style and method, none able to see another's work.
  All got the same page (`assignment.md`); only their method page differed.
- **Three styles, two pieces each**, 8 to 16 bars, about 20 s: six pairs. Key, meter,
  tempo, length and instruments are fixed per piece.
- **Same sound:** same instruments, room and loudness (−20 LUFS, or lower for both when one would clip).
- **Blind for both of us.** `blind.py` draws which method is A and which is B, separately
  for each piece, and puts the answer in `key.json`. Nobody opens it, or the writers'
  files, until Kyle has picked. Then `blind.py reveal`.

`.venv\Scripts\python projects\28-notation\blind.py` renders to `renders/28-notation/`.

| pair | style | character |
|---|---|---|
| romantic-1 | piano and cellos, C# minor | a letter that was never sent |
| romantic-2 | piano and cellos, F minor | the tide coming in at night |
| counterpoint-1 | piano, D minor | a chase through narrow streets |
| counterpoint-2 | piano, G minor | two people who disagree politely |
| mischief-1 | clarinet, marimba, plucked strings, F major | a thief who is bad at it |
| mischief-2 | clarinet, marimba, plucked strings, E minor | a clock shop after closing |

**Reading the result.** If the notation made no difference, a 6–0 sweep either way would
still happen about 1 time in 32, and 5–1 or better about 1 in 5. So 6–0 is good
evidence, 5–1 is a lean, and anything closer means the notation isn't what matters.
One writer per style and method also means a pair can differ because of the writer.

**A slip:** two writers used the same temporary file name, so the counterpoint Python
writer saw about 15 lines of a mischief piece. Its own two pieces were already finished
and it changed nothing afterwards.

## What Kyle heard
**On the strings:** "This string synthesizer is so bad it's nearly unbearable." The four
pairs with strings were rendered again on our go-to strings (`projects/29-strings`), with
the same notes and the same A and B. The two counterpoint pairs are piano alone.

**On the pairs, with the new strings:** "Sound is much better, but I'm not noticing a big
difference between A and B." No picks pair by pair, and the key is still sealed.

## Decision
Open. Kyle isn't ready to call it: both notations stay, and sessions compose some pieces in
each to see which works better. The key stays sealed until he picks or asks for it.

## Log: pieces outside the test
One line per piece whose writing Kyle has reacted to. Keep it to the writing, not the sound.

| date | piece | notation | what Kyle said about the writing |
|---|---|---|---|
