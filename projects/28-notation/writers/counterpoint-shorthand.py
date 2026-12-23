"""counterpoint-1 and counterpoint-2, written in the shorthand."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from briefs import start
from continuo.shorthand import phrase

# The idea: A Bb E F. A half step up, a tritone down, a half step up. Its mirror is
# F E Bb A. The run passes over by the bar, the half bar, the beat, then both run at once
# into the same D.
CHASE = '''
4/4
chords  | A7b9=V7 - - -                                               | Dm=i - D7b9/F#=V7/iv -                                   |
rh f    | a5s> bb5s e5s f5s c#5s> d5s g#4s a4s e4s g4s a4s bb4s c#5s d5s e5s g5s | f5q. g5e a5q c6q                          |
lh f    | [a1 a2]q> rq mf c#3e' d3e' g#2e' a2e'                       | f d3s f3s a3s> bb3s e3s f3s c#3s d3s f#2s> a2s c3s eb3s d3s c3s bb2s a2s |

chords  | Gm=iv - C7=V7/III -                                         | F/A=III - Bb7=V7/bII -                                 |
rh      | bb5s> a5s eb6s d6s c6s bb5s g5s d5s e5s c5s bb4s g4s e4s g4s c5s g4s | mf a4e c5q f5q < ab5q.                         |
lh mf   | g2q d3e bb2e c3q bb2q                                       | a2s c3s f3s> e3s bb3s a3s f3s c3s d3s f3s bb3s d4s c4s ab3s f3s d3s |

chords  | Eb/G=bII - A7/G=V7 -                                        | Dm/F=i D7/F#=V7/iv Gm=iv G#dim7=viio7/V                 |
rh      | mp g5s> ab5s d5s eb5s bb4s eb5s g5s bb5s a5h                | < a5s> bb5s e5s f5s c6q d6s> eb6s a5s bb5s f6q          |
lh      | mp g2q bb2e eb3e < e3s c#3s g2s a2s c#3s e3s a3s g3s        | mf < f3q f#3s> g3s c#3s d3s g3q g#3s> a3s d#3s e3s      |

chords  | A7b9=V7 - - -                                               | Dm=i - - -                                              |
rh      | ff e6s> f6s b5s c#6s a5s> bb5s e5s f5s c#5s> d5s g#4s a4s bb4s a4s g4s e4s | d4e' re rq p a5s bb5s e5s f5s ff d5q>    |
lh      | ff a2s> g#2s d3s c#3s f3s> e3s bb3s a3s g3s f3s b3s c#4s g3s a3s bb3s c#4s | d4e' re rq rq [d2 d3]q>                  |
'''

# The idea: D Bb Eb D. The upper voice says it long and in minor, the lower one clipped
# and with B and E natural. At the end each has the other's manner and the other's notes.
POLITE = '''
3/4
chords  | Gm=i - Adim=iio          | G=I - D7=V7                         | Gm=i - Eb=VI                      |
rh mf   | d5q. bb4e eb5q           | d5h c5q                             | bb4q < c5e d5e g5q~               |
lh mf   | g3q' rq a3q'             | d4e' b3e' e4q d4e' f#3e'            | g3e' bb3s a3s g3e' f3e' eb3q      |

chords  | F7=V7/III - -            | G7=V7/iv - -                        | Cm=iv Fm=iv/iv Am7b5=iio7         |
rh      | g5e f5q. mf eb5e d5e     | < f5q. d5e g5q~                     | g5e eb5e ab5q g5q                 |
lh      | c4e' a3e' d4q c4e' bb3e' | < b3q> d4e' b3e' g3e' f3e'          | eb3e' c3e' f3e' c4e' a3q>         |

chords  | D7=V7 - Edim=viio/VII    | Eb=VI - D7=V7                       | Gm/D=i - Adim=iio                 |
rh      | f a5q. f#5e bb5q~        | < bb5e a5e g5e d5e c5e a4e          | p g4q' rq a4q'                    |
lh      | f d3e' e3s f#3s a3e' c4e' e3q> | mf < eb3h d3q                 | mp d3q. bb2e eb3q                 |

chords  | G=I - -                  |
rh      | d5e' b4e' e5q pp d5q     |
lh      | p d3q g2h                |
ped     | rq rq q                  |
'''


def chase():
    p = start("counterpoint-1")
    phrase(CHASE).to(p)
    return p


def polite():
    p = start("counterpoint-2")
    phrase(POLITE).to(p)
    return p


PIECES = {"counterpoint-1": chase, "counterpoint-2": polite}
