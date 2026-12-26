"""Turn a picture-at-a-time function into a video with the piece's own sound.

A scene module has  scene(piece, start, end) -> draw(canvas, second).
"""
import importlib
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import piece as pieces  # noqa: E402
from ink import Canvas  # noqa: E402

OUT = pieces.ROOT / "renders" / "30-youtube"
_draw = _canvas = _noise = None


def _begin(module, name, start, end, size):
    global _draw, _canvas, _noise
    _draw = importlib.import_module(module).scene(pieces.load(name), start, end)
    _canvas = Canvas(*size)
    # Fixed dither: keeps the dark gradients from banding in 8 bits, and doesn't move
    _noise = np.random.default_rng(1).random((size[1], size[0], 1), np.float32)


def _frame(t):
    _draw(_canvas, t)
    return (np.clip(_canvas.im, 0, 1) * 255 + _noise).clip(0, 255).astype(np.uint8).tobytes()


def still(module, t, start, end, out, name=pieces.DRAFT, size=(1920, 1080)):
    from PIL import Image
    _begin(module, name, start, end, size)
    Image.frombytes("RGB", size, _frame(t)).save(out)


def film(module, start, end, out, name=pieces.DRAFT, size=(1920, 1080), fps=60, workers=6):
    """The piece from second start to second end, with a short fade at each side of the cut."""
    p = pieces.load(name)
    n = round((end - start) * fps)
    fades = f"afade=t=in:d=0.15,afade=t=out:st={end - start - 1.2}:d=1.2"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(fps), "-i", "-", "-ss", str(start), "-t", str(end - start), "-i", str(p.wav),
           "-vf", f"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=in:d=0.4,fade=t=out:st={end - start - .8}:d=0.8",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-af", fades, "-c:a", "aac", "-b:a", "384k",
           "-movflags", "+faststart", str(out)]
    importlib.import_module(module).scene(p, start, end)  # once here, so the workers find what it measured already saved
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with ProcessPoolExecutor(workers, initializer=_begin, initargs=(module, name, start, end, size)) as pool:
        for f in pool.map(_frame, [start + i / fps for i in range(n)], chunksize=8):
            ff.stdin.write(f)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    print(out)


if __name__ == "__main__":
    # film.py SCENE SCORE SECTION SECONDS   or   film.py SCENE SCORE SECTION still SECOND ...
    # SCORE is a name in renders/scores, "folder/title". SECTION is how a section's name starts, or a beat.
    module, name, section, *rest = sys.argv[1:]
    p = pieces.load(name)
    a = max(0, p.at(float(section) if section.isdigit() else p.section(section)[0]) - 1.2)
    slug = p.name.split(",")[0].lower().replace(" ", "-")
    if rest[0] == "still":
        for s in rest[1:]:
            still(module, a + float(s), a, a + 32, OUT / f"{module}-{slug}-{s}.png", name)
    else:
        film(module, a, a + float(rest[0]), OUT / f"proof-{module}-{re.sub('[^a-z0-9]+', '-', section.lower()).strip('-')}.mp4", name)
