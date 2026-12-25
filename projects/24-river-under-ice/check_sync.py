"""How far the Score window's clock is from the audio: Verovio's timemap, moved onto
the timing sidecar the way the window does it (scoreview.app.follow), against every
note's real start time.

    .venv\\Scripts\\python projects\\24-river-under-ice\\check_sync.py
"""
import json
import sys
from pathlib import Path

import verovio

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from render import build  # noqa: E402
from scoreview.app import follow  # noqa: E402

XML = ROOT / "renders" / "scores" / "24-river-under-ice__river.musicxml"

p, _ = build()
tk = verovio.toolkit()
tk.loadFile(str(XML))
tm = tk.renderToTimemap({"includeMeasures": True})
bars = [e for e in tm if "measureOn" in e]
long = [(i + 1, b["qstamp"] - a["qstamp"]) for i, (a, b) in enumerate(zip(bars, bars[1:]))
        if abs(b["qstamp"] - a["qstamp"] - 4) > 1e-6]
print(f"{len(bars)} bars; bars not 4 quarters long: {long or 'none'}")
tm = follow(tm, json.loads(XML.with_suffix(".timing.json").read_text()))
at = {round(e["qstamp"], 3): e["tstamp"] / 1000 for e in tm}
errs = []
for n in p.notes:
    q = round(float(n.onset), 3)
    if q in at:
        errs.append((abs(at[q] - n.at), float(n.onset), n.staff))
errs.sort(reverse=True)
print(f"notes on the score's clock: {len(errs)} of {len(p.notes)}")
print(f"mean |diff| {sum(e[0] for e in errs) / len(errs) * 1000:.0f} ms; worst:",
      ", ".join(f"{e[0] * 1000:.0f} ms (beat {e[1]:.2f} {e[2]})" for e in errs[:5]))
