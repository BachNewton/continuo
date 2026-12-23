"""The riff played on recorded DI samples (Unreal Instruments' Metal-GTX: a humbucker
guitar recorded straight from its jack, double-tracked in stereo), through the same
Diezel VH4 capture and Marshall 4x12 V30 IR as diezel.py. Each stereo side is a separate
take, so each side goes through its own amp and cab: the double-tracking comes from two
real performances.

    .venv\\Scripts\\python projects\\23-tab-riff\\gtx.py

  gtx-a     amp alone (VH4 NO TS), dark IR
  gtx-b     Tube Screamer boost (VH4 + TS), dark IR
  gtx-di    the DI alone, no amp: what the samples sound like raw

Articulations (Metal-GTX's per-articulation patches):
  slide into the root   Slide_Down_8ST, keyed by where it lands (the library's longest
                        slide is 8 semitones, so it starts 8 frets up, not 12)
  slide-off             Slide_Out, keyed by where it starts (falls about an octave)
  gallop hits           Sus_Down on 8th-note positions, Sus_Up on the 16ths between:
                        alternate picking, the way the gallop is played
  palm-muted tremolo    Mute_Down / Mute_Up alternating 32nds

Samples: references/samples/metal-gtx (free incl. commercial use, no credit needed; the
sample files must not be modified or redistributed, so they are never committed).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from render import BPM, SEVEN_AB, bars, fret_slide  # noqa: E402
from diezel import AMP_DRY, AMP_TS, IR_BRIGHT, IR_DARK  # noqa: E402

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.mix import match_lufs  # noqa: E402
from continuo.rig import cab, load_amp, load_ir  # noqa: E402
from continuo.sampler import Instrument, Timeline  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders" / "23-tab-riff"
E_STD = (40, 45, 50, 55, 59, 64)    # standard tuning E2 A2 D3 G3 B3 E4
PROGRAMS = ROOT / "references" / "samples" / "metal-gtx" / "UI_METAL-GTX" / "Programs"


def patch(name):
    return Instrument(PROGRAMS / "Individual Patchs" / "METAL-GTX_Full" / f"{name}.sfz",
                      keyswitched=True, sample_dir=PROGRAMS)


def warp(y, curve):
    """Play a recording along a pitch curve (semitones per output sample): variable-rate
    resampling, so the real string walks down the frets in steps."""
    rate = 2 ** (np.concatenate([curve, np.full(len(y), curve[-1])]) / 12)
    pos = np.cumsum(rate)
    pos = pos[pos < len(y) - 1]
    i = pos.astype(np.int64)
    frac = (pos - i)[:, None]
    return (y[i] * (1 - frac) + y[i + 1] * frac).astype(np.float32)


def fret_slide_note(inst, start_key, frets, vel, dur, fade_out=False, floor=0.0):
    """A picked note at `start_key` that slides down `frets` frets over most of `dur`,
    one fret at a time (fret_slide), losing energy to friction; with fade_out the finger
    lifts off at the end (a slide-off)."""
    y = inst.note(start_key, vel, dur * 1.5)
    curve = fret_slide(frets, dur * 0.9)
    x = warp(y, curve)[: int(dur * 48000)]
    end = floor if fade_out else 0.5
    loss = np.linspace(1.0, end, len(x), dtype=np.float32) ** (2 if fade_out else 1)
    return x * loss[:, None]


def render_di(seed=0, vel=105, slides="fret", bpm=BPM, gate=1.0, off_floor=0.0,
              chord=(), rr=0, version="tab1"):
    """slides: "fret" walks a recorded note down the frets over the 8th note (real
    string, stepped pitch); "sample" uses Metal-GTX's own Slide_Down/Slide_Out.
    gate: each picked note sounds for this fraction of its length, then is choked by
    the fretting hand (the record chops every 16th; full-length notes ring and drag).
    off_floor: how much of the slide-off is left as the climb starts (0 = silence).
    chord: semitones added above each gallop hit, e.g. (7, 12) = root, fifth, octave
    (a power chord), struck as a fast downstroke.
    rr: start each patch's round robin here, so another take picks other recordings.
    version: "tab1" (Songsterr: 7-string, G#1 single notes), "tab2" (standard tuning,
    G#5 power chord G#2+D#3) or "tab2o" (G#2+D#3+G#3)."""
    tuning = SEVEN_AB if version == "tab1" else E_STD
    rng = np.random.default_rng(seed)
    sus_d, sus_u = patch("Sus_Down"), patch("Sus_Up")
    mute_d, mute_u = patch("Mute_Down"), patch("Mute_Up")
    slide, slide_out = patch("Slide_Down_8ST"), patch("Slide_Out")
    for inst in (sus_d, sus_u, mute_d, mute_u, slide, slide_out):
        inst._rr = rr
    step = 60.0 / bpm / 4
    tl = Timeline()

    def add(t, audio):
        tl.add(max(0.0, t + rng.normal(0, 0.003)), audio)

    def v(base=vel):
        return int(np.clip(base + rng.normal(0, 5), 60, 127))

    for b, bar in enumerate(bars(version)):
        for at, length, strings, how in bar:
            t0, dur = (16 * b + at) * step, length * step
            for s, f in strings:
                m = tuning[s] + f
                if how == "slide" and slides == "fret":
                    add(t0, fret_slide_note(sus_d, m, 12, v(), dur))
                elif how == "off" and slides == "fret":
                    add(t0, fret_slide_note(sus_d, m, 9, v(), dur, fade_out=True, floor=off_floor))
                elif how == "slide":
                    add(t0, slide.note(m - f, v(), dur))        # keyed by the landing note
                elif how == "off":
                    add(t0, slide_out.note(m, v(), dur))        # keyed by the starting note
                elif how == "trem":
                    for j in range(4):
                        inst = mute_d if j % 2 == 0 else mute_u
                        add(t0 + j * dur / 4, inst.note(m, v(vel - 10 * (j % 2)), dur / 4 * gate))
                else:
                    inst = sus_d if (16 * b + at) % 2 == 0 else sus_u
                    up = inst is sus_u
                    for k, iv in enumerate((0,) + tuple(chord)):
                        # A downstroke reaches the higher strings a few ms later; an
                        # upstroke the reverse.
                        order = (len(chord) - k) if up else k
                        order += (len(strings) - 1 - s) if up else s   # strum across strings too
                        add(t0 + 0.006 * order, inst.note(m + iv, v(vel - 6 * (k > 0)), dur * gate,
                                                          release=0.06 if gate < 1 else None))
    return tl.render(tail=0.6)


def through_rig(di, amp_path, ir_path, peak_dbfs=-10.0, pre=None):
    """Each stereo side (a separate take) through its own amp and cab. `pre` is a pedal
    in front of the amp (mono function), run after the DI is set to its level."""
    di = di * (10 ** (peak_dbfs / 20) / np.max(np.abs(di)))
    amp, ir = load_amp(amp_path), load_ir(ir_path)
    sides = []
    for c in (0, 1):
        x = di[:, c]
        if pre is not None:
            x = pre(x)
            x = x * (10 ** (peak_dbfs / 20) / np.max(np.abs(x)))
        sides.append(cab(amp(x), ir))
    return np.stack(sides, axis=1)


def feel():
    """The record and ours both measure 82.0 bpm; ours *feels* slower because its notes
    ring through each beat while the record's are choked at every 16th and never gap.
    gtx3-82: damped notes (gate 0.9, 60 ms damp) and the slide-off held into the climb, at 82 bpm.
    gtx3-100: the same at 100 bpm, for Kyle's ear."""
    target = record_ltas()
    for bpm in (82, 100):
        di = render_di(slides="fret", bpm=bpm, gate=0.9, off_floor=0.45)
        y, _ = match_eq(through_rig(di, AMP_TS, IR_DARK), target)
        report(write_wav(OUT / f"gtx3-{bpm}.wav", match_lufs(y, -16.0), norm=False))


def big_room(x, rt60=1.1, sr=48000):
    """100% wet stereo room evoking AIR's big room picked up by distant mics: the first
    reflections arrive later than in a small room (12-50 ms) and the tail is longer."""
    from scipy.signal import fftconvolve
    from continuo.space import room_ir
    from continuo.mix import eq_stereo, rms, stereo
    x = eq_stereo(stereo(x), ("highpass", 150, 0.7), sr=sr)
    wet = np.stack([fftconvolve(x[:, c], room_ir(rt60, early_ms=(12.4, 19.1, 27.3, 38.6, 51.2),
                                                  seed=c, sr=sr))[: len(x)] for c in range(2)], axis=1)
    return wet * rms(x) / max(rms(wet), 1e-12)


def produce(x, room_db=-10.0, ratio=4.0, attack_ms=20.0, release_ms=80.0, gr_db=5.0, rt60=1.1):
    """Room + bus compression. The compressor's slow attack lets each pick's first ~20 ms
    through (the punch), then clamps, and its release lifts the tail and the room between
    notes (the carry). Threshold is set so the average gain reduction is about gr_db."""
    from continuo.mix import compressor, rms
    y = x + big_room(x, rt60) * 10 ** (room_db / 20) if room_db is not None else x
    if ratio:
        level = 20 * np.log10(rms(y))
        thr = level - gr_db * ratio / (ratio - 1)
        y = compressor(y, threshold_db=thr, ratio=ratio, attack_ms=attack_ms,
                       release_ms=release_ms, detector="rms", rms_ms=5.0, auto_makeup=True)
    return y


def carry_test():
    """Start from the ringing gtx2 playing; search room level and compression for the
    record's punch/carry (feel.py), then render the closest two."""
    from feel import BANDS, measure, ROOT as _R
    import librosa
    target = record_ltas()
    x = through_rig(render_di(slides="fret"), AMP_TS, IR_DARK)
    rec, _ = librosa.load(RECORD, sr=48000, offset=RIFF_AT, duration=RIFF_LEN)
    goal = np.array([measure(rec, 48000, b) for b in BANDS.values()]).ravel()
    results = []
    # Compression was tried and changes nothing here: the high-gain amp already holds the
    # level flat, so a compressor only turns it down evenly. The room is the lever.
    ratio, gr = 0, 0
    for room_db in (None, -6.0, -3.0, 0.0):
        for rt60 in (0.8, 1.1, 1.6, 2.2):
            if room_db is None and rt60 != 0.8:
                continue
            y, _ = match_eq(produce(x, room_db, ratio, gr_db=gr, rt60=rt60), target)
            got = np.array([measure(y.mean(axis=1), 48000, b) for b in BANDS.values()]).ravel()
            err = np.sqrt(np.mean((got - goal) ** 2))
            results.append((err, room_db, rt60, got))
    results.sort(key=lambda r: r[0])
    print("                       low punch/carry  mid punch/carry  top punch/carry")
    print("goal (record)          " + " ".join(f"{v:+5.1f}" for v in goal))
    for err, room_db, rt60, got in results[:8]:
        print(f"room {str(room_db):>5} rt60 {rt60:3.1f} err {err:4.2f} " + " ".join(f"{v:+5.1f}" for v in got))
    return x, target, results


def room_renders():
    """gtx4: the ringing playing (gtx2), the TS-boosted rig, a big room (rt60 1.6 s) at
    0 dB and -3 dB against the dry guitar, then the matching EQ. The closest two of the
    carry_test search to the record's punch/carry."""
    target = record_ltas()
    x = through_rig(render_di(slides="fret"), AMP_TS, IR_DARK)
    for room_db, name in ((-3.0, "gtx4-room3"), (0.0, "gtx4-room0")):
        y, _ = match_eq(produce(x, room_db, ratio=0, rt60=1.6), target)
        report(write_wav(OUT / f"{name}.wav", match_lufs(y, -16.0), norm=False))


def explore():
    """mix-*: one change each from gtx4-room0 (ringing notes, TS-boosted Diezel, dark IR,
    big room 0 dB / 1.6 s, matching EQ), for Kyle to say which way is better.
      mix-0-base      gtx4-room0 again, for reference
      mix-1-hotter    the guitar hits the amp 6 dB harder (more gain, more saturation)
      mix-2-cleaner   6 dB softer (less gain: more note, less fizz)
      mix-3-fuzz      a fuzz pedal in front of the amp (Bellamy's Fuzz Factory habit)
      mix-4-power     power chords (root, fifth, octave) instead of single notes
      mix-5-quad      four takes instead of two: a thicker wall of guitars
      mix-6-bright    the brighter cab IR mix (EV MIX B)"""
    from continuo.fx import fuzz
    target = record_ltas()
    base_di = render_di(slides="fret")
    variants = {
        "mix-0-base": dict(),
        "mix-1-hotter": dict(peak_dbfs=-4.0),
        "mix-2-cleaner": dict(peak_dbfs=-16.0),
        "mix-3-fuzz": dict(pre=lambda x: fuzz(x, gain_db=24, tone_hz=3000, bias=0.3)),
        "mix-4-power": dict(di=render_di(slides="fret", chord=(7, 12))),
        "mix-5-quad": dict(extra=render_di(seed=1, slides="fret", rr=4)),
        "mix-6-bright": dict(ir=IR_BRIGHT),
    }
    diff = None   # the base's matching EQ, applied unchanged to every variant
    for name, kw in variants.items():
        di = kw.get("di", base_di)
        x = through_rig(di, AMP_TS, kw.get("ir", IR_DARK), kw.get("peak_dbfs", -10.0), kw.get("pre"))
        if "extra" in kw:
            e = through_rig(kw["extra"], AMP_TS, IR_DARK)
            n = min(len(x), len(e))
            x = x[:n] + e[:n]
        x = produce(x, 0.0, ratio=0, rt60=1.6)
        if diff is None:
            y, diff = match_eq(x, target)
        else:
            y = apply_eq(x, diff)
        report(write_wav(OUT / f"{name}.wav", match_lufs(y, -16.0), norm=False))


def voicings():
    """The record's riff has a strong G#3 (an octave above G#2): the shape of a G#5 power
    chord rooted on G#2, standard tuning at fret 4. mix-7-std-power: G#2+D#3.
    mix-8-std-power8: G#2+D#3+G#3. Otherwise as mix-0 (same EQ as the explore set)."""
    target = record_ltas()
    base = produce(through_rig(render_di(slides="fret"), AMP_TS, IR_DARK), 0.0, ratio=0, rt60=1.6)
    _, diff = match_eq(base, target)
    for name, version in (("mix-7-std-power", "tab2"), ("mix-8-std-power8", "tab2o")):
        x = produce(through_rig(render_di(slides="fret", version=version), AMP_TS, IR_DARK),
                    0.0, ratio=0, rt60=1.6)
        report(write_wav(OUT / f"{name}.wav", match_lufs(apply_eq(x, diff), -16.0), norm=False))


def main():
    if "voicings" in sys.argv:
        return voicings()
    if "explore" in sys.argv:
        return explore()
    if "room" in sys.argv:
        return room_renders()
    if "carry" in sys.argv:
        return carry_test()
    if "feel" in sys.argv:
        return feel()
    if "dial" in sys.argv:
        return dial_in()
    di = render_di(slides="sample")
    report(write_wav(OUT / "gtx-di.wav", match_lufs(di, -16.0), norm=False))
    for name, amp_path in (("a", AMP_DRY), ("b", AMP_TS)):
        x = match_lufs(through_rig(di, amp_path, IR_DARK), -16.0)
        report(write_wav(OUT / f"gtx-{name}.wav", x, norm=False))



# --- matching the record's tone -----------------------------------------------------------

from diezel import RECORD, RIFF_AT, RIFF_LEN  # noqa: E402

BANDS = 2 ** (np.arange(np.log2(100), np.log2(16000), 1 / 3))   # 1/3-octave centres


def ltas(x, sr=48000):
    """Long-term average spectrum in 1/3-octave bands, dB (mono sum)."""
    from scipy.signal import welch
    m = x.mean(axis=1) if x.ndim > 1 else x
    f, p = welch(m, sr, nperseg=8192)
    out = []
    for c in BANDS:
        sel = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append(10 * np.log10(p[sel].mean() + 1e-20))
    out = np.array(out)
    return out - out.max()


def record_ltas():
    import librosa
    rec, _ = librosa.load(RECORD, sr=48000, mono=False, offset=RIFF_AT, duration=RIFF_LEN)
    return ltas(rec.T)


def match_eq(x, target, lo=200.0, hi=5000.0, limit=9.0, sr=48000):
    """Matching EQ: a linear-phase filter that applies (target - ours) in lo..hi, flat
    outside, each band's change capped at `limit` dB. Both curves are normalised to the
    same overall level inside lo..hi first, so it changes balance, not loudness."""
    from scipy.signal import firwin2
    ours = ltas(x)
    inside = (BANDS >= lo) & (BANDS <= hi)
    diff = np.zeros_like(ours)
    d = (target - ours)[inside]
    # A 3-band median ignores single-band peaks: the record's held vocal (Eb5 = 622 Hz
    # and its 1244 Hz harmonic) shows up as two lone peaks that aren't the guitar.
    from scipy.signal import medfilt
    # (medfilt pads with zeros, so the two edge bands keep their own values)
    d = np.concatenate([d[:1], medfilt(d, 3)[1:-1], d[-1:]])
    diff[inside] = np.clip(d - d.mean(), -limit, limit)
    return apply_eq(x, diff, sr), diff


def apply_eq(x, diff, sr=48000):
    """The matching EQ's filter for a fixed set of band gains (dB at BANDS)."""
    from scipy.signal import firwin2, oaconvolve
    freqs = np.concatenate([[0], BANDS, [sr / 2]]) / (sr / 2)
    gains = 10 ** (np.concatenate([[0], diff, [0]]) / 20)
    h = firwin2(4097, freqs, gains)
    return np.stack([oaconvolve(x[:, c], h)[2048:2048 + len(x)] for c in range(x.shape[1])], axis=1)


def dial_in():
    """gtx2-b: the fret-walked slides on the TS-boosted rig. gtx2-b-match: plus a matching
    EQ toward the record's 200 Hz-5 kHz balance."""
    target = record_ltas()
    di = render_di(slides="fret")
    x = through_rig(di, AMP_TS, IR_DARK)
    if "skip" not in sys.argv:
        report(write_wav(OUT / "gtx2-b.wav", match_lufs(x, -16.0), norm=False))
    y, diff = match_eq(x, target)
    print("band   record   ours   EQ applied")
    ours = ltas(x)
    for c, r, o, d in zip(BANDS, target, ours, diff):
        if 150 <= c <= 8000:
            print(f"{c:7.0f} {r:7.1f} {o:7.1f} {d:+6.1f}")
    report(write_wav(OUT / "gtx2-b-match.wav", match_lufs(y, -16.0), norm=False))


if __name__ == "__main__":
    main()
