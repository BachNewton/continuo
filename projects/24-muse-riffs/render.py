"""Render the ten riffs on the top-66 guitar sound (continuo.muse_rig).

    .venv\\Scripts\\python projects\\24-muse-riffs\\render.py [name-prefix ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from riffs import RIFFS  # noqa: E402

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.mix import match_lufs  # noqa: E402
from continuo.muse_rig import parse, render_riff  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "24-muse-riffs"


def check(r):
    """Every bar must be whole: 4 beats of steps_per_beat."""
    spb = r.get("steps_per_beat", 4)
    _, steps = parse(r["riff"])
    if steps != 8 * spb:
        raise ValueError(f"{r['name']}: {steps} steps, expected {8 * spb}")


def main():
    picks = sys.argv[1:]
    for r in RIFFS:
        if picks and not any(r["name"].startswith(p) for p in picks):
            continue
        check(r)
        text = " ".join([r["riff"], r["riff"], r["end"]])
        x = render_riff(text, r["bpm"], r.get("steps_per_beat", 4), room_db=r.get("room_db", 0.0))
        report(write_wav(OUT / f"{r['name']}.wav", match_lufs(x, -16.0), norm=False))


if __name__ == "__main__":
    main()
