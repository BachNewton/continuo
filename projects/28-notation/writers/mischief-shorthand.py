"""Two pieces of mischief, written in the shorthand of continuo/shorthand.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from briefs import start
from continuo.shorthand import phrase

# The idea: three careful steps, a held breath, and the foot lands a half step low.
THIEF = """
    4/4
    chords      | F                             | E7 F                                  |
    cl  mp stac | f4q     a4q     c5q     rq    | sus g#4q.> a4e~q           rq         |
    mar p       | re  c4e re  b3e re  bb3e rq   | mp b3q.>   c4e rq          p g#5e a5e |
    vc  mp pizz | c3q     a2q     f2q     rq    | d3q.>      c3e rh                     |
    cb  mp pizz | f1q     rq      a1q     rq    | e1q.>      f1e~q           rq         |

    chords      | Gm                            | Db7 C7                                       |
    cl  mp stac | g4q     bb4q    d5q     rq    | sus db5q.> c5e stac < e5e g5e bb5e re        |
    mar p       | re  d4e re  c#4e re c4e rq    | mp cb4q.>  bb3e g4e f4e e4e re               |
    vc  mp      | bb2q    d3q     g3q     rq    | f3q.>      e3e  rh                           |
    cb  mp      | g1q     rq      bb1q    rq    | db2q.>     c2e  rq      c2e e2e              |

    chords      | F E7 Dm F/C                           | Bb - Bb Bdim7                              |
    cl  f sus   | a5q.        g#5e a5q     stac c5e f5e | bb4e d5e f5e sus c#5e d5q  stac b4e d5e    |
    mar mf      | a4e c5e b4e g#4e f4e a4e a4e c4e      | d4q      f4e e4e      f4e bb4e ab4e f4e    |
    vc  mf      | re  c3e re  d3e  re  d3e re  eb3e     | d3q      re  g2e      f2q      ab2q        |
    cb  mf      | f2q     e2q      d2q     c2q          | bb1q     re  a1e      bb1q     b1q         |

    chords      | F/C - C7 -                               | B7 C7                                                                       |
    cl  mf stac | < f5q   a5q         c6q          rq      | ff sus d#6q.> e6e rh                                                        |
    mar mf      | re [a4 c5]e re [g4 b4]e re [g4 bb4]e rq  | ff [f#4 a4 d#5]q.> f < e5s f5s c#5s d5s a4s bb4s f#4s g4s d#4s e4s          |
    vc  mf      | a2q     f2q         e2q          rq      | ff a2q.>  bb2e rq re f e2e>                                                 |
    cb  mf      | c2q     c2q         c2q          rq      | ff b1q.>  c2e  rq re f c2e>                                                 |

    chords      | F                             | - E7 - F                       |
    cl  pp stac | f4q     a4q     c5q     rq    | rh. f f5q'                     |
    mar pp      | re  c4e re  b3e re  bb3e rq   | rh. f [a4 c5]q'                |
    vc  pp      | rw                            | rq mf g#2q.> a2e f f2q'        |
    cb  pp      | f1q     rh.                   | rq mf e1q.   f1e f f1q'        |
"""

# The idea: tick, tock, and a half step too far. Around it three clocks keep three times:
# quarters in the marimba, dotted quarters in the cellos, whole bars in the basses.
CLOCKS = """
    3/4
    chords      | Em             | C7            | Em/B           | A7            |
    cl  mf sus  | g4q. e4e d#4q  | e4q a#4h      | b4q. g4e f#4q  | g4q c#5h      |
    mar p       | b5q' g5q' b5q' | g5q' a#5q' g5q' | b5q' g5q' b5q' | g5q' a5q' g5q' |
    vc  p pizz  | e3q.   b2q.    | c3q.   e3q.   | g3q.   e3q.    | e3q.   g3q.   |
    cb  mp pizz | e2h.           | c2h.          | b1h.           | a1h.          |

    chords      | G              | F             | F#m7b5         | B7            |
    cl  mf      | < d5q. b4e e5q | f f5h.        | < e5q. c5e a4q | mp f#4q d#4h  |
    mar p       | b5q' g5q' b5q' | a5q' c6q' a5q' | c6q' a5q' c6q' | a5q' b5q' a5q' |
    vc  p       | b3q.   g3q.    | a3q.   c4q.   | a3q.   e3q.    | d#3q.  a2q.   |
    cb  mp      | g1h.           | f1h.          | f#1h.          | b1h.          |

    chords      | Em/G                    | Am                      | F#7/A#                     | B7                           |
    cl  mf      | < g5q. e5e d#5q         | e5q a5h                 | f#5q a#5h                  | a5q b5q d#6q                 |
    mar p       | < b4e g4e b4e g4e b4e a4e | c5e a4e c5e e4e c5e a4e | c#5e a#4e c#5e f#4e c#5e a#4e | d#5e b4e d#5e f#4e a4e b4e |
    vc  mp      | < e3q.   b2q.           | e3q.   c3q.             | f#3q.  e3q.                | f#3q.  a3q.                  |
    cb  mp      | < g1h.                  | a1h.                    | a#1h.                      | b1q b1q b1q                  |

    chords      | Em - C7                      | - B7 -               | Em                | B7 - Em         |
    cl  ff      | e6h>            f a#5q~      | a#5q mf b5h          | rh.               | p d#4h rq       |
    mar ff      | [e5 g5 b5]h>    f [e5 g5 c6]q~ | [e5 g5 c6]q mf [d#5 a5]h | p g5q' e5q' rq | rh e4q         |
    vc  ff      | g3h>            f g2q~       | g2q mf f#3h          | rh.               | rh p e2q        |
    cb  ff      | e1h>            f c2q~       | c2q mf b1h           | rh.               | rh p e1q        |
"""


def mischief_1():
    p = start("mischief-1")
    phrase(THIEF).to(p)
    return p


def mischief_2():
    p = start("mischief-2")
    phrase(CLOCKS).to(p)
    return p


PIECES = {"mischief-1": mischief_1, "mischief-2": mischief_2}
