"""Pre-render the vocabulary board: every quality at every level on every base sound.

    .venv\\Scripts\\python board\\build.py [base ...]

Writes renders/board/<base>/base.wav (level 0, shared by every row) and
<quality>_<level>.wav, then board/manifest.json for the app. Every clip of a base is
matched to one RMS level (the loudest that keeps every clip's peak under -1 dBFS), so
loudness never decides an A/B. Prints the measurement each quality is about, for -2
and +2, so Claude can check each move does what it says. The definitions live in
continuo/vocabulary.py.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from continuo import SR
from continuo.space import delay, room, stereo
from continuo.vocabulary import LEVELS, QUALITIES

ROOT = Path(__file__).resolve().parents[1]
BOARD = Path(__file__).resolve().parent
OUT = ROOT / "renders" / "board"
CLIP_S = 4.5      # every clip the same length, room for tails
FADE_S = 0.25
PEAK_CEILING = 10 ** (-1 / 20)
MAX_RMS_DBFS = -20.0


def _project(name):
    path = str(ROOT / "projects" / name)
    if path not in sys.path:
        sys.path.insert(0, path)


# --- base sounds -----------------------------------------------------------------------

def base_bass():
    """The r3-1-bite chain on the first bar of the "stomp" riff, landing on the next
    downbeat."""
    _project("02-bass-voice")
    from riffs import RIFFS
    from round3 import bite
    bpm, riff = RIFFS["stomp"]
    bar1 = " ".join(riff.split()[:16])
    x = bite(riff=bar1 + " >0 - - - - - - -", bpm=bpm)
    return room(stereo(x), mix=0.1, rt60=0.3)


def base_chug():
    """One take of the round-1 djent riff (bars A and B) through djent_chain."""
    _project("03-djent")
    from round1 import BAR_A, BAR_B, BPM
    from continuo.guitar import djent_chain, render_take
    x = djent_chain(render_take(f"{BAR_A} {BAR_B}", BPM, seed=1))
    return room(stereo(x), mix=0.1, rt60=0.3)


def base_arpeggio():
    """First two bars of Kyle's Weird Fishes MIDI on the clean guitar, through the
    echo-and-space treatment (step 2)."""
    from continuo.guitar import render_notes
    from continuo.midi_read import read
    bpm = 154
    tpb, tempos, metas, tracks = read(ROOT / "references" / "Weird Fishes _ Arpeggi - Radiohead.mid")
    guitar = next(n for _, name, n in tracks if "Guitar" in name and "Bass" not in name)
    start = (6 - 1) * 4
    notes = [(s - start, d, m, v) for s, d, m, v, _ in guitar if start <= s < start + 8]
    di = render_notes(notes, bpm)
    return room(delay(di, 0.75 * 60 / bpm, feedback=0.45, mix=0.35), mix=0.35, rt60=2.5)


def base_voice():
    """The first three notes of the project-07 LINE on the CROON voice, retimed to fit
    four seconds (D4 ooh, C4 ooh, F4 aah), in a small room."""
    from continuo.vocal import Voice, sing
    line = [(0, 2, 62, "u"), (2, 1, 60, "u"), (3, 2, 65, "a")]
    x = sing(line, 76, Voice(breath=0.3, tilt=1.2))
    return room(stereo(x), mix=0.2, rt60=0.8)


def base_drums():
    """Bar 1 of the ghost-bounce groove (Silveria) plus the next downbeat, on the
    recorded kit, with its swing and drag."""
    _project("05-drums")
    from grooves import BOUNCE, FEEL
    from continuo.kit import render_pattern
    pattern = {v: " ".join(line.split()[:17] + ["."] * 3) for v, line in BOUNCE.items()}
    return render_pattern(pattern, 98, **FEEL["ghost-bounce"])


BASES = {
    "bass": (base_bass, "r3-1-bite bass, stomp riff"),
    "chug": (base_chug, "djent palm-mute chug"),
    "arpeggio": (base_arpeggio, "Weird Fishes clean arpeggio, echo and space"),
    "voice": (base_voice, "formant voice, croon"),
    "drums": (base_drums, "ghost-bounce groove, recorded kit"),
}


def fit(x):
    """Stereo, exactly CLIP_S long, with a short fade so a cut tail doesn't click."""
    x = stereo(np.asarray(x, dtype=float))
    n = int(CLIP_S * SR)
    x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    f = int(FADE_S * SR)
    x[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
    return x


def label(level):
    return f"{level:+d}" if level else "0"


# --- measurements: the number each quality is about --------------------------------------

def band_db(x, lo, hi):
    f, p = signal.welch(x.mean(axis=1), SR, nperseg=8192)
    return 10 * np.log10(p[(f >= lo) & (f < hi)].sum() / p.sum())


def flatness(x, lo=200, hi=12000):
    f, t, s = signal.spectrogram(x.mean(axis=1), SR, nperseg=2048)
    s = s[(f >= lo) & (f < hi)] + 1e-20
    fl = np.exp(np.mean(np.log(s), axis=0)) / np.mean(s, axis=0)
    w = s.sum(axis=0)
    return 10 * np.log10(np.sum(fl * w) / w.sum())  # loudness-weighted, dB


def frame_db(x, ms=20):
    m = x.mean(axis=1)
    k = int(ms / 1000 * SR)
    fr = m[: len(m) // k * k].reshape(-1, k)
    return 10 * np.log10(np.mean(fr**2, axis=1) + 1e-20)


def tail_db(x, base):
    """Energy after the base's last loud moment (within 12 dB of its peak frame),
    relative to the whole clip: how much room and ring-out follows the music."""
    eb = frame_db(base)
    last = np.nonzero(eb > eb.max() - 12)[0][-1] + 3   # skip 60 ms past it
    e = 10 ** (frame_db(x) / 10)
    return 10 * np.log10(e[last:].sum() / e.sum() + 1e-20)


def side_mid_db(x, base=None):
    m, s = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
    return float(max(20 * np.log10(np.sqrt(np.mean(s**2)) / max(np.sqrt(np.mean(m**2)), 1e-12) + 1e-12), -99))


def onsets(base):
    """Note starts in the base, from the attack quality's own detector: where the fast
    (0.3 ms) envelope first runs 6 dB ahead of the slow (25 ms) one. Re-arms once the
    two are back within 3 dB."""
    from continuo.vocabulary import _detector, _follow
    d = _detector(base)
    fast, slow = _follow(d, 0.3, 80), _follow(d, 25, 80)
    r = 20 * np.log10(np.maximum(fast, 1e-9) / np.maximum(slow, 1e-9))
    r[slow < slow.max() * 10 ** (-40 / 20)] = 0
    starts, armed = [], True
    for i in np.nonzero((r > 6) | (r < 3))[0]:
        if armed and r[i] > 6:
            starts.append(max(i - int(0.001 * SR), 0))
            armed = False
        elif r[i] < 3:
            armed = True
    return np.array(starts)


def _energy(x, a, b):
    m = x.mean(axis=1)
    return np.sum(m[a:b] ** 2) + 1e-20


def front_db(x, base):
    """Attack: energy in the first 10 ms of each note against the next 50 ms, averaged
    over the base's onsets (dB). Up means a harder front edge."""
    ms = lambda v: int(v / 1000 * SR)
    vals = [10 * np.log10(_energy(x, t, t + ms(10)) / _energy(x, t + ms(10), t + ms(60)))
            for t in onsets(base) if t + ms(60) < len(x)]
    return float(np.mean(vals)) if vals else 0.0


def decay_db(x, base):
    """Sustain: energy in each note's ring-out (from 40 ms after its start to the next
    note, at most 400 ms) against its first 40 ms, averaged over the base's main notes
    (front within 12 dB of the loudest)."""
    ms = lambda v: int(v / 1000 * SR)
    on = onsets(base)
    fronts = np.array([_energy(base, t, t + ms(40)) for t in on])
    vals = []
    for i, t in enumerate(on):
        if fronts[i] < fronts.max() / 10 ** 1.2:
            continue  # main notes only: ghost notes sit inside the last hit's ring-out
        end = min(on[i + 1] if i + 1 < len(on) else len(x), t + ms(400))
        if end - t > ms(70):
            vals.append(10 * np.log10(_energy(x, t + ms(40), end) / (end - t - ms(40))
                                      / (_energy(x, t, t + ms(40)) / ms(40))))
    return float(np.mean(vals)) if vals else 0.0


def wobble_ms(x, base):
    """Peak-to-peak sweep of the time offset between clip and base: the delay sweep that
    makes the pitch move. Normalised cross-correlation in 20 ms windows, each search
    kept within 0.4 ms of the last offset so periodic sounds can't jump a cycle."""
    a, b = base.mean(axis=1), x.mean(axis=1)
    w, hop, reach = int(0.02 * SR), int(0.02 * SR), int(0.0004 * SR)
    loud = a.max() * 10 ** (-30 / 20)
    lag, lags = None, []
    for i in range(int(0.01 * SR), len(a) - w - int(0.006 * SR), hop):
        seg = a[i:i + w]
        if np.abs(seg).max() < loud:
            lag = None
            continue
        lo, hi = (0, int(0.005 * SR)) if lag is None else (max(0, lag - reach), lag + reach)
        best, best_c = lo, -2.0
        for k in range(lo, hi + 1):
            t = b[i + k:i + k + w]
            c = np.dot(seg, t) / (np.linalg.norm(seg) * np.linalg.norm(t) + 1e-12)
            if c > best_c:
                best, best_c = k, c
        lag = best
        lags.append(lag)
    return float(np.ptp(lags) / SR * 1000) if lags else 0.0


MEASURE = {
    "weight": ("band 30-120 Hz dB", lambda x, b: band_db(x, 30, 120)),
    "mud": ("band 250-400 Hz dB", lambda x, b: band_db(x, 250, 400)),
    "honk": ("band 800-1200 Hz dB", lambda x, b: band_db(x, 800, 1200)),
    "bite": ("band 2.5-4 kHz dB", lambda x, b: band_db(x, 2500, 4000)),
    "air": ("band 8-20 kHz dB", lambda x, b: band_db(x, 8000, 20000)),
    "grit": ("flatness 0.2-12 kHz dB", lambda x, b: flatness(x)),
    "fizz": ("flatness 3-16 kHz dB", lambda x, b: flatness(x, 3000, 16000)),
    "space": ("tail energy dB", tail_db),
    "width": ("side/mid dB", side_mid_db),
    "attack": ("front 10ms/body dB", front_db),
    "sustain": ("ring-out/front dB", decay_db),
    "wobble": ("delay sweep ms", wobble_ms),
}


# --- build ---------------------------------------------------------------------------------

def build_base(name):
    make, _ = BASES[name]
    t0 = time.time()
    base = fit(make())
    clips = {"base": base}
    for q in QUALITIES:
        for level in q.levels:
            if level:
                clips[f"{q.name}_{label(level)}"] = fit(q(base, level))
    # one RMS for the whole base: as loud as possible without any clip passing -1 dBFS
    crest = {k: np.abs(c).max() / np.sqrt(np.mean(c**2)) for k, c in clips.items()}
    target = min(10 ** (MAX_RMS_DBFS / 20), PEAK_CEILING / max(crest.values()))
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.wav"):
        old.unlink()
    for k, c in clips.items():
        c = c * target / np.sqrt(np.mean(c**2))
        sf.write(out / f"{k}.wav", c.astype(np.float32), SR, subtype="PCM_24")
        clips[k] = c
    print(f"{name}: {len(clips)} clips at {20 * np.log10(target):.1f} dBFS RMS "
          f"in {time.time() - t0:.1f}s")
    check(out, len(clips))
    meas = {}
    for q in QUALITIES:
        what, fn = MEASURE[q.name]
        vals = {label(lv): (fn(clips[f'{q.name}_{label(lv)}'] if lv else clips['base'], clips['base']))
                for lv in q.levels}
        meas[q.name] = {"measure": what, "values": vals}
        print(f"  {q.name:8s} {what:24s} " + "  ".join(f"{k:>2s} {v:7.2f}" for k, v in vals.items()))
    return meas


def check(out, expected):
    """Read the written files back: all there, none silent or clipped, one loudness."""
    files = sorted(out.glob("*.wav"))
    rms, peaks = [], []
    for f in files:
        x, sr = sf.read(f)
        assert sr == SR and x.ndim == 2 and len(x) == int(CLIP_S * SR), f
        rms.append(20 * np.log10(np.sqrt(np.mean(x**2))))
        peaks.append(20 * np.log10(np.abs(x).max()))
    spread = max(rms) - min(rms)
    ok = len(files) == expected and min(rms) > -45 and max(peaks) <= -0.9 and spread < 0.5
    print(f"  check: {len(files)}/{expected} files, RMS {min(rms):.2f}..{max(rms):.2f} dBFS "
          f"(spread {spread:.3f} dB), max peak {max(peaks):.2f} dBFS -> {'ok' if ok else 'FAIL'}")
    assert ok


def manifest():
    bases = []
    for name, (_, desc) in BASES.items():
        if not (OUT / name / "base.wav").exists():
            continue
        bases.append({"name": name, "description": desc})
    qualities = [{"name": q.name, "description": q.description,
                  "levels": [label(lv) for lv in LEVELS],
                  "available": [label(lv) for lv in q.levels]} for q in QUALITIES]
    return {"built": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "clip_url": "clips/{base}/{quality}_{level}.wav",
            "base_url": "clips/{base}/base.wav",
            "bases": bases, "qualities": qualities}


def main():
    t0 = time.time()
    names = sys.argv[1:] or list(BASES)
    meas = {}
    for name in names:
        meas[name] = build_base(name)
    (BOARD / "manifest.json").write_text(json.dumps(manifest(), indent=1) + "\n")
    report = OUT / "measurements.json"
    old = json.loads(report.read_text()) if report.exists() else {}
    report.write_text(json.dumps(old | meas, indent=1) + "\n")
    print(f"built {len(names)} bases in {time.time() - t0:.0f}s -> {OUT}")


if __name__ == "__main__":
    main()
