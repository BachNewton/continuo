"""romantic-1 and romantic-2, written in the shorthand."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from briefs import start
from continuo.shorthand import phrase

# The idea: A F# E B#, and the C# it leans on is missing. The piano leaves it unsaid; the
# cellos say it once, at the end.
LETTER = """
4/4
chords  | D#m7b5/F#=iiø65 G#7=V7                      | A=VI F#m/A=iv6                       |
rh ff   | a5q.> f#5e e5e b#4q.                        | rq f < e5e f#5e a5q. b5e             |
rh2 f   | [a4 c#5 d#5]q. re f#4h                      | rh mf [c#5 f#5]h                     |
vc f    | c#4h d#4h                                   | mf < e4q. c#4e f#4h                  |
lh f    | [f#1 f#2]q> c#3e a3e [g#1 g#2]h             | mf < [a1 a2]q e3e a3e a2q f#3e c#4e  |
lh2 f   | rh rq d#3e g#3e                             | rw                                   |
ped     | h e q.                                      | h h                                  |

chords  | F#7/A#=V65/VII E/B=III64                    | G#7/B#=V65 G#7=V7                    |
rh      | ff c#6q.> < a#5e g#5e e5q.                  | mf < d#5q. f#5e e5q mp d#5q          |
rh2     | f [c#5 e5 f#5]q. re mf b4h                  | mp [f#4 b#4]q. re b#4h               |
vc      | f e4q. f#4e g#4q b4q                        | mf < f#4h g#4q mp f#4q               |
lh      | f [a#1 a#2]q> c#3e f#3e mf [b1 b2]q e3e g#3e | mp b#2q f#3e g#3e g#2q d#3q         |
ped     | h h                                         | h q q                                |

chords  | F#m/A=iv6 Am=iv/III                         | E/G#=III6 Em/G=iii6                  |
rh      | p a5q. f#5e e5q rq                          | b5q. g#5e rh                         |
vc      | mp c#4h~e c4q.                              | p b3h e4q g4q                        |
lh      | p a2q f#3e a3e a2q e3q                      | g#2q e3e b3e g2q b2q                 |
ped     | h h                                         | h h                                  |

chords  | D/F#=bII6 D7=Ger/i                          | C#m=i                                |
rh      | pp a5h rh                                   | rq e5h.                              |
vc      | mp < a4q. f#4e e4e b#3q.                    | p c#4w                               |
lh      | pp f#2q d3e a3e d2q a2q                     | c#2e g#2e e3h.                       |
ped     | h h                                         | w                                    |
"""

# The idea: C G Ab. The G is the mark on the shore. Each wave starts a step higher and falls
# back to it, until at the peak the G goes under and becomes Gb.
TIDE = """
3/4
chords  | Fm=i          | -             | Gm7b5/F=iiø42   | C7/E=V65            |
rh p    | c5h g4q       | ab4h rq       | db5h g4q        | < bb4q. g4e c5q     |
vc p    | rh.           | rq c4q. ab3e  | bb3h.           | < g3h e3q           |
lh p    | f2q c3h       | f2e c3e f3h   | f2e db3e g3q db3q | < e2e c3e bb3q c3q |
ped     | h.            | h.            | h.              | h.                  |

chords  | Cm/Eb=v6            | Bbm6/Db=iv6               | C7=V7                          |
rh      | mp < eb5h g4e c5e   | mf < f5q. g4e bb4e db5e   | f < e5q. g5e bb5q              |
rh2 mp  | c5h rq              | [bb4 db5]q. re rq         | mf [g4 bb4]q. re f [e5 g5]q    |
vc      | mp < c4h bb3q       | mf < bb3q. db4e f4q       | f < g4q. e4e c4q               |
lh      | mp < eb2e c3e g3q eb3e c3e | mf < db2q bb2e f3e g3e bb3e | f < [c2 c3]e bb3e g3e e3e c3e g2e |
ped     | h.                  | h.                        | h.                             |

chords  | Gb=bII                                  | Fm/C=i64 - C7=V7    | Fm=i            |
rh      | ff db6h> gb5q                           | f < f5q c5q g4q     | p ab4h.         |
rh2     | f [db5 bb5]h rq                         | mp ab4q rh          | rh.             |
vc      | ff bb4q. gb4e db4q                      | mf < ab3h e3q       | p f3h.          |
lh      | ff [gb1 gb2]e> db3e gb3e bb3e db4e bb3e | f < c2q f3e ab3e [c2 bb2]q | p [f1 f2]e c3e f3h |
ped     | h.                                      | h q                 | h.              |
"""


def romantic_1():
    p = start("romantic-1")
    phrase(LETTER).to(p)
    return p


def romantic_2():
    p = start("romantic-2")
    phrase(TIDE).to(p)
    return p


PIECES = {"romantic-1": romantic_1, "romantic-2": romantic_2}