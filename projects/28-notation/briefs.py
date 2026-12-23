"""The six assignments' fixed facts: key, meter, tempo, length, instruments."""
from fractions import Fraction as F

from continuo.score import Piece

#                    bpm  meter  beats sharps bars staves
BRIEFS = {
    "romantic-1":     (80, "4/4", 4, 4, 8, ("rh", "lh", "vc")),
    "romantic-2":     (96, "3/4", 3, -4, 10, ("rh", "lh", "vc")),
    "counterpoint-1": (104, "4/4", 4, -1, 8, ("rh", "lh")),
    "counterpoint-2": (84, "3/4", 3, -2, 10, ("rh", "lh")),
    "mischief-1":     (126, "4/4", 4, -1, 10, ("cl", "mar", "vc", "cb")),
    "mischief-2":     (152, "3/4", 3, 1, 16, ("cl", "mar", "vc", "cb")),
}


def start(name):
    """The empty Piece for an assignment."""
    bpm, meter, _, sharps, _, _ = BRIEFS[name]
    p = Piece(name, bpm=bpm, meter=meter, key_sharps=sharps)
    p.seating = True
    return p


def beats(name):
    _, _, per_bar, _, bars, _ = BRIEFS[name]
    return F(per_bar * bars)
