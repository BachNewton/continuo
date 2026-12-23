# The assignment (every writer gets this same page)

Write two short, original pieces in one style. Each grows out of **one small idea of a few
notes**: find an idea worth loving first, then let the piece be about it. The owner will
listen to them next to pieces by other writers and choose with his ears alone.

Read `docs/taste-profile.md` first: it is what he likes, and why past writing failed.
What it comes down to here:
- One idea, and a line that goes somewhere across the whole piece: not one shape per bar,
  not a pattern copied onto each chord, not a loop.
- Every part is a line of its own. Clear beats busy.
- Dissonance only on purpose.
- Never a gesture he would recognise from a known piece.
- He finds tidy, average writing generic. A real choice beats a safe one.

## Styles

Key, meter, tempo, length and instruments are fixed. `briefs.start("<piece>")` gives you
the empty Piece with those set. Everything else is yours.

### romantic: piano (`rh`, `lh`) and cellos (`vc`, sus)
- `romantic-1`, C# minor, 4/4, 80 bpm, 8 bars. *A letter that was never sent.* Opens loud,
  on tension, and is quiet by the end.
- `romantic-2`, F minor, 3/4, 96 bpm, 10 bars. *The tide coming in at night.* Swells to one
  peak, late.

### counterpoint: piano alone (`rh`, `lh`), two or three voices
- `counterpoint-1`, D minor, 4/4, 104 bpm, 8 bars. *A chase through narrow streets.*
  Driving sixteenths that pass between the voices.
- `counterpoint-2`, G minor, 3/4, 84 bpm, 10 bars. *Two people who disagree politely.* Two
  equal voices with different characters.

### mischief: clarinet (`cl`, sus and stac), marimba (`mar`), cellos and basses (`vc`, `cb`, pizz)
Video game music, in the family of Grant Kirkhope: chromatic, sly, hummable.
- `mischief-1`, F major, 4/4, 126 bpm, 10 bars. *A thief who is bad at it.*
- `mischief-2`, E minor, 3/4, 152 bpm, 16 bars. *A clock shop after closing.*

Ranges: `vc` C2–F5, `cb` C1–C4 at sounding pitch, `cl` D3–F6, `mar` F2–C7.

## What to hand in

One Python file, at the path you were given, with `PIECES = {"<piece>": function, ...}`:
each function returns the finished Piece. Its last note may ring past the last bar; nothing
may start there.

- `.venv\Scripts\python projects\28-notation\check.py <your file>` checks length, staves
  and ranges, and lists the places where two notes sound a half step apart. Run it from the
  repo root. It is a list to look through, not to empty: a dissonance you meant stays.
- Nobody can listen while writing, and nothing may play sound or write audio.
- Write a draft, read it back note by note as a listener would hear it, and revise it once.
  Then stop.
- Read only `docs/taste-profile.md`, this folder's `assignment.md`, `briefs.py`, `check.py`
  and what your method page names. Don't open other files in `writers/` or other projects.
  Write only your own file.
- **Your report is one line: done, or what stopped you.** Say nothing about the music.
