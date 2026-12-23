# Your method: the shorthand

Write the pieces in the text notation of `continuo/shorthand.py`: every note by hand, voices
stacked bar by bar. Read its docstring; `print(tidy(text))` lines the voices up by beat, so
compose with that layout in view. Then `phrase(text).to(p)`.

Python is only for form and development: repeating, slicing or transposing a named phrase,
then writing out what changes. Never for making the notes of a phrase: no loops, chord
tables or `p.add()`.
