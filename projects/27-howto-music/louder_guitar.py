"""Bars 3 to 12 of draft 3 with the opening's guitar louder. Kyle, for the third time: "Measure 5, guitar, still too quiet". As
loud as his tune on the meter, it still hides: it has the left hand's notes in the left hand's register. Only the guitar is raised.

    .venv\\Scripts\\python projects\\27-howto-music\\louder_guitar.py
"""
import choices as ch
from continuo.score import RENDERS

if __name__ == "__main__":
    ch.DRAFT = RENDERS / "Short scores for Kyle/00 - The journey, draft 3.parts"
    c = ch.Cut(3, 12)
    g, rest = c.stems["Guitar"], sum(x for k, x in c.stems.items() if k != "Guitar")
    for i, up in enumerate((5, 9), 1):
        y = g * 10 ** (up / 20)
        print(f"+{up} dB: guitar against all the rest, by bar", [round(c.level(y, m, m) - c.level(rest, m, m), 1) for m in range(5, 12)], "before", [round(c.level(g, m, m) - c.level(rest, m, m), 1) for m in range(5, 12)][:3])
        c.save(f"louder-guitar-{i}-up-{up}", {"guitar": y, "rest": rest})
