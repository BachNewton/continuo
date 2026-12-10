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


TECHNIQUES = {"h": "legato", "p": "legato", "b": "bend"}


def parse_riff_ex(text: str):
    """Like parse_riff, with playing techniques. A token is
    [>][h|p|b][string]fret:
        h / p   hammer-on / pull-off: the note sounds without a pick attack
        b       bend: struck, then pushed up a whole tone
    Returns ([(step, length, string, fret, accent, technique or None)], total_steps)."""
    tokens = text.split()
    plain, techs = [], []
    for tok in tokens:
        if tok in ("-", "."):
            plain.append(tok)
            continue
        accent = tok.startswith(">")
        t = tok.lstrip(">")
        tech = TECHNIQUES.get(t[0]) if t and t[0] in TECHNIQUES else None
        if tech:
            t = t[1:]
        plain.append((">" if accent else "") + t)
        techs.append(tech)
    events, steps = parse_riff(" ".join(plain))
    return [e + (tq,) for e, tq in zip(events, techs)], steps


def midi(string: int, fret: int, tuning=DROP_D) -> int:
    return tuning[string] + fret
