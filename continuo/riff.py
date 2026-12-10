"""Riffs written as text, one token per sixteenth note.

    "5"   fret 5 on the low string        "A3"  fret 3 on the A string (strings: D A d g)
    "-"   keep the previous note ringing  "."   silence (the previous note stops)
    ">0"  accented note

Frets are just a compact way to write bass lines in a drop-D frame; `midi()` turns them
into pitches for instruments that have no strings.
"""

STRING_NAMES = ("D", "A", "d", "g")
DROP_D = (26, 33, 38, 43)  # D1 A1 D2 G2


def parse_riff(text: str):
    """Return ([(step, length_in_steps, string, fret, accent), ...], total_steps)."""
    tokens = text.split()
    events = []
    for step, tok in enumerate(tokens):
        if tok in ("-", "."):
            if tok == "." and events and events[-1][1] is None:
                events[-1][1] = step - events[-1][0]
            continue
        if events and events[-1][1] is None:
            events[-1][1] = step - events[-1][0]
        accent = tok.startswith(">")
        tok = tok.lstrip(">")
        on_named = tok[0] in STRING_NAMES
        string = STRING_NAMES.index(tok[0]) if on_named else 0
        fret = int(tok[1:] if on_named else tok)
        events.append([step, None, string, fret, accent])
    if events and events[-1][1] is None:
        events[-1][1] = len(tokens) - events[-1][0]
    return [tuple(e) for e in events], len(tokens)


def midi(string: int, fret: int, tuning=DROP_D) -> int:
    return tuning[string] + fret
