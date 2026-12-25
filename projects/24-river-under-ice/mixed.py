"""The river through Composer's mix, to compare with render.py's plain sum.

    .venv\\Scripts\\python projects\\24-river-under-ice\\mixed.py

Writes renders/24-river-under-ice/river-mixed.wav at the loudness of river.wav, so
neither wins by being louder, and prints how clearly each line stands out in both. The
Score window lists it as river-mixed: the river's own score, playing this mix.
What it adds: a slot and a duck per part, a hall kept off the low end, a glue and tape
bus (continuo/band.py), open strings answering the piano (continuo/resonance.py), and
Salamander's key-release recordings.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.band import ORCHESTRA, mix_band, solos  # noqa: E402
from continuo.clarity import clarity  # noqa: E402
from continuo.mix import lufs, measure  # noqa: E402
from continuo.score import by_staff, save_solos, trim_tail  # noqa: E402
from render import build  # noqa: E402

OUT = HERE.parents[1] / "renders" / "24-river-under-ice"
TUNE = ("vn", "ob", "fl", "tpt")  # as Composer's band has it
SECTIONS = {"A piano": (5, 14), "A' strings": (15, 24), "B winds": (25, 32),
            "Build": (33, 42), "Climax": (43, 51), "Aftermath": (52, 58)}
BAR_S = 4 * 60 / 66  # the barlines hold through every ritardando


def main():
    p, _ = build()
    p.releases, p.resonance = True, 2.0
    plain = by_staff(p.stems())
    mixed, parts = mix_band(plain, ORCHESTRA, TUNE, return_parts=True)
    mixed = trim_tail(mixed)

    def score(job):
        stems, (a, b) = job
        return clarity(stems, (a - 1) * BAR_S, b * BAR_S)

    jobs = [(s, bars) for bars in SECTIONS.values() for s in (plain, parts)]
    with ThreadPoolExecutor(4) as pool:
        scores = list(pool.map(score, jobs))
    print("clarity, plain -> mixed")
    for i, name in enumerate(SECTIONS):
        a, b = scores[2 * i], scores[2 * i + 1]
        print(f"  {name:11}", "  ".join(f"{k} {a[k]:.2f}->{b.get(k, 0):.2f}" for k in a))

    old, sr = sf.read(OUT / "river.wav", always_2d=True)
    gain = 10 ** ((lufs(old, sr) - lufs(mixed)) / 20)
    wav = write_wav(OUT / "river-mixed.wav", mixed * gain, norm=False)
    for name, x in (("plain", old), ("mixed", mixed * gain)):
        m = measure(x)
        print(name, " ".join(f"{k} {v:.1f}" for k, v in m.items()))
    report(wav)
    save_solos("24-river-under-ice/river-mixed", solos(parts, ORCHESTRA))
    p.save_score("24-river-under-ice/river-mixed")


if __name__ == "__main__":
    main()
