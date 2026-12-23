"""The guitar sound Kyle picked in projects/23-tab-riff ("top-66"), as a rig for writing:
riff text in, finished stereo guitar + sub bass out.

    from continuo.muse_rig import render_riff
    audio = render_riff("G#1 - G#1 G#1 ...", bpm=120)

Chain (each stage measured against Muse's "Survival"; details in the project README):
  DI      Unreal Instruments' Metal-GTX: a humbucker guitar recorded straight from its
          jack, double-tracked in stereo (each side a separate take)
  amp     NAM capture of a Diezel VH4 boosted by a Tube Screamer (TONE3000, "VH4 Amp Only")
  cab     Marshall 4x12 V30 IR, 421 + Royer 121 blend (TONE3000, "EV MIX D")
  room    a big room (early reflections 12-51 ms, rt60 1.6 s) as loud as the dry guitar:
          the sound carried between notes
  EQ      the matching EQ fitted to the record, its top-end restore at 2/3 ("top-66")
  bass    the Wolstenholme rig's clean sub only, low-passed at 120 Hz, doubling the riff's
          low notes; the guitar high-passed at 110 Hz so the bass owns the bottom

Riff text: one token per step (a 16th by default), separated by spaces.
  -              the previous note keeps ringing
  .              silence (the fretting hand chokes the string)
  G#1            a note; chords join notes with +: G#1+D#2+G#2
  G#1:5  G#1:8   power chord shorthands: root+fifth, root+fifth+octave
  prefixes (any order, before the note):
    m  palm mute            t  tremolo picking (32nds) for the note's length
    s  slide into the note from 12 frets up (s7G#1: from 7 frets up)
    o  slide off the note (falls 9 frets and fades)
    h  legato (hammer-on / pull-off: no pick attack)
    >  accent
Picking alternates down/up by step position; the bass follows every picked single note
up to E2 and the lowest note of every chord, held until its next note.
"""
import re
from pathlib import Path

import numpy as np

from . import SR

ROOT = Path(__file__).resolve().parents[1]
GTX = ROOT / "references" / "samples" / "metal-gtx" / "UI_METAL-GTX" / "Programs"
T3K = ROOT / "references" / "tone3000"
AMP = T3K / "diezel-vh4-tool" / "VH4 Amp Only.nam"
IR = T3K / "marshall-4x12-v30-ir" / "EV MIX D.wav"

# The top-66 matching EQ: gains (dB) at 1/3-octave centres, fitted to Survival's riff
# section and frozen here so every riff gets the same tone.
EQ_BANDS = [100.0, 126.0, 158.7, 200.0, 252.0, 317.5, 400.0, 504.0, 635.0, 800.0, 1007.9,
            1269.9, 1600.0, 2015.9, 2539.8, 3200.0, 4031.7, 5079.7, 6400.0, 8063.5, 10159.4,
            12800.0]
EQ_GAINS = [0.0, 0.0, 0.0, 0.0, 0.41, 0.41, 0.15, 0.15, 0.38, 0.38, 1.5, -0.84, -4.72, -6.9,
            -7.52, -7.52, -5.67, -3.12, -0.81, 11.9, 11.9, 0.0]
BASS_DB = -8.2    # the sub's level against the guitar's RMS (projects/23-tab-riff, sub-120)

_NOTE = re.compile(r"^([A-Ga-g][#b]?-?\d)$")


def _midi(name):
    from .sampler import midi
    return midi(name)


def parse(text):
    """-> ([(step, length, [midi...], flags, slide_frets)], total_steps)."""
    tokens = text.split()
    events = []
    for i, tok in enumerate(tokens):
        if tok == "-":
            continue
        if events and events[-1][1] is None:
            events[-1][1] = i - events[-1][0]
        if tok == ".":
            continue
        m = re.match(r"^([mtsohl>]*?)(\d*)([A-Ga-g].*)$", tok)
        if not m:
            raise ValueError(f"bad token {tok!r}")
        flags, frets, spec = m.group(1), m.group(2), m.group(3)
        if ":" in spec:
            root, kind = spec.split(":")
            r = _midi(root)
            notes = [r, r + 7] + ([r + 12] if kind == "8" else [])
        else:
            notes = [_midi(n) for n in spec.split("+")]
        events.append([i, None, notes, flags, int(frets) if frets else 12])
    if events and events[-1][1] is None:
        events[-1][1] = len(tokens) - events[-1][0]
    return [tuple(e) for e in events], len(tokens)


def _patch(name):
    from .sampler import Instrument
    return Instrument(GTX / "Individual Patchs" / "METAL-GTX_Full" / f"{name}.sfz",
                      keyswitched=True, sample_dir=GTX)


def _fret_curve(frets, dur, delay=0.02, curve=1.4):
    """A slide's pitch, one fret at a time (semitones per sample), speeding up."""
    from scipy.signal import lfilter
    t = np.arange(int(dur * SR)) / SR
    p = np.clip((t - delay) / max(dur - delay, 1e-3), 0, 1) ** curve
    steps = -np.minimum(np.floor(p * (frets + 1)), frets)
    a = np.exp(-1 / (0.002 * SR))
    return lfilter([1 - a], [1, -a], steps)


def _warp(y, curve):
    rate = 2 ** (np.concatenate([curve, np.full(len(y), curve[-1])]) / 12)
    pos = np.cumsum(rate)
    pos = pos[pos < len(y) - 1]
    i = pos.astype(np.int64)
    frac = (pos - i)[:, None]
    return (y[i] * (1 - frac) + y[i + 1] * frac).astype(np.float32)


def render_di(text, bpm, steps_per_beat=4, seed=0, vel=105):
    """The riff as a stereo DI (left and right are separate recorded takes)."""
    from .sampler import Timeline
    rng = np.random.default_rng(seed)
    sus_d, sus_u = _patch("Sus_Down"), _patch("Sus_Up")
    mute_d, mute_u = _patch("Mute_Down"), _patch("Mute_Up")
    legato = _patch("Hammer-On")
    step = 60.0 / bpm / steps_per_beat
    events, total = parse(text)
    tl = Timeline()

    def add(t, audio):
        tl.add(max(0.0, t + rng.normal(0, 0.003)), audio)

    def v(base):
        return int(np.clip(base + rng.normal(0, 5), 50, 127))

    for at, length, notes, flags, frets in events:
        t0, dur = at * step, length * step
        base = vel + (12 if ">" in flags else 0)
        down = at % 2 == 0
        for k, m in enumerate(notes):
            strum = 0.006 * (k if down else len(notes) - 1 - k)
            if "t" in flags:
                n = max(1, int(round(length * 8 / steps_per_beat)))    # 32nds
                for j in range(n):
                    inst = (mute_d if j % 2 == 0 else mute_u) if "m" in flags else (sus_d if j % 2 == 0 else sus_u)
                    add(t0 + j * dur / n + strum, inst.note(m, v(base - 8 * (j % 2)), dur / n))
            elif "s" in flags:
                slide = min(dur, 2 * 60.0 / bpm / 4)                   # at most an 8th note
                y = sus_d.note(m + frets, v(base), dur + 0.3)
                x = _warp(y, _fret_curve(frets, slide * 0.9))[: int(dur * SR)]
                ns = min(len(x), int(slide * SR))
                x[:ns] *= np.linspace(1.0, 0.6, ns, dtype=np.float32)[:, None]
                x[ns:] *= 0.6
                add(t0 + strum, x)
            elif "o" in flags:
                y = sus_d.note(m, v(base), dur + 0.3)
                x = _warp(y, _fret_curve(9, dur * 0.9))[: int(dur * SR)]
                x *= (np.linspace(1.0, 0.0, len(x), dtype=np.float32) ** 2)[:, None]
                add(t0 + strum, x)
            elif "h" in flags:
                add(t0, legato.note(m, v(base - 5), dur))
            else:
                inst = (mute_d if down else mute_u) if "m" in flags else (sus_d if down else sus_u)
                add(t0 + strum, inst.note(m, v(base), dur))
    return tl.render(tail=0.8), total * step


def bass_line(text, steps_per_beat=4):
    """The sub's riff text for the Wolstenholme rig: every picked guitar note below E2
    (or a chord's lowest note), dropped into the bass's E1-D#2 range, held until the
    next one. Legato and tremolo notes and higher lines leave the bass where it is."""
    events, total = parse(text)
    tokens = ["-"] * total
    have = False
    for at, length, notes, flags, _ in events:
        low = min(notes)
        # chords: their lowest note; single notes only when low (higher lines are melody)
        if "h" in flags or (len(notes) > 1 and low > 47) or (len(notes) == 1 and low > 40):
            continue
        while low > 47:
            low -= 12
        fret = low - 28
        tokens[at] = (">" if at % (4 * steps_per_beat) == 0 else "") + str(fret)
        have = True
    if not have:
        return None
    for i, tok in enumerate(text.split()):   # the guitar's silences silence the bass too
        if tok == ".":
            tokens[i] = "."
    if tokens[0] == "-":
        tokens[0] = "."
    return " ".join(tokens)


def process_di(di, room_db=0.0):
    """A stereo DI (n, 2) through amp, cab, room, the top-66 EQ and the 110 Hz high-pass:
    the guitar half of the chain, for DIs built some other way (gated, pitch-shifted)."""
    from scipy.signal import fftconvolve, firwin2, oaconvolve
    from .fx import eq
    from .mix import eq_stereo, rms, stereo
    from .rig import cab, load_amp, load_ir
    from .space import room_ir

    di = di * (10 ** (-10 / 20) / np.max(np.abs(di)))
    amp, ir = load_amp(AMP), load_ir(IR)
    x = np.stack([cab(amp(di[:, c]), ir) for c in (0, 1)], axis=1)
    hp = eq_stereo(stereo(x), ("highpass", 150, 0.7))
    wet = np.stack([fftconvolve(hp[:, c], room_ir(1.6, early_ms=(12.4, 19.1, 27.3, 38.6, 51.2),
                                                     seed=c))[: len(x)] for c in (0, 1)], axis=1)
    x = x + wet * rms(hp) / max(rms(wet), 1e-12) * 10 ** (room_db / 20)
    freqs = np.concatenate([[0], EQ_BANDS, [SR / 2]]) / (SR / 2)
    h = firwin2(4097, freqs, 10 ** (np.concatenate([[0], EQ_GAINS, [0]]) / 20))
    x = np.stack([oaconvolve(x[:, c], h)[2048:2048 + len(x)] for c in (0, 1)], axis=1)
    return np.stack([eq(x[:, c], ("highpass", 110, 0.7)) for c in (0, 1)], axis=1)


def add_sub(x, line, bpm, steps_per_beat=4):
    """The clean sub (bass riff text for the Wolstenholme rig) under a processed guitar."""
    from .fx import eq
    from .wolstenholme import wolstenholme_rig
    b = wolstenholme_rig(line, bpm * 4 / steps_per_beat, dirty=0.0, synth=0.0, sub_db=5)
    b = np.stack([eq(b[:, c], ("lowpass", 120, 0.7), ("lowpass", 120, 0.7)) for c in (0, 1)], axis=1)
    n = min(len(x), len(b))
    b = b[:n] * np.sqrt(np.mean(x[:n] ** 2) / np.mean(b[:n] ** 2))
    return x[:n] + b * 10 ** (BASS_DB / 20)


def render_riff(text, bpm, steps_per_beat=4, seed=0, room_db=0.0, bass=True):
    """Riff text -> stereo audio (n, 2) through the whole chain, unnormalised."""
    di, length = render_di(text, bpm, steps_per_beat, seed)
    x = process_di(di, room_db)
    line = bass_line(text, steps_per_beat) if bass else None
    if line:
        x = add_sub(x, line, bpm, steps_per_beat)
    return x[: int((length + 1.2) * SR)]
