"""The riff with the bass doubling it, the way the record locks guitar, bass and kick.

    .venv\\Scripts\\python projects\\23-tab-riff\\bass.py

Guitar: mix-0 (gtx.py: Metal-GTX DI, TS-boosted Diezel, dark V30 IR, big room, matching
EQ). Bass: the Wolstenholme rig (continuo/wolstenholme.py), Status bass in standard
tuning, playing G#1 (E string fret 4) on the guitar's gallop and walking F1-F#1-G1 where
the guitar climbs (projects/12-survival-study measured the bass walking F-Gb-G-Ab in this
section). No slides on the bass. The bass sits dry and centred under the guitar's room.

  bass-12     rig setting 12 from projects/11-wolstenholme-rig (full range, synth layer,
              wide dirt: Kyle "the wide does magic")
  bass-14     setting 14 "calm wide" (12 with less fizz)

The bass level is solved so the mix's G#1 sits where the record's does relative to G#2
(record: +0.8 dB; the guitar alone: about -40).
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from gtx import (AMP_TS, IR_DARK, OUT, RECORD, RIFF_AT, RIFF_LEN, apply_eq, match_eq,  # noqa: E402
                 produce, record_ltas, render_di, through_rig)
from render import BPM  # noqa: E402

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.mix import match_lufs  # noqa: E402
from continuo.wolstenholme import wolstenholme_rig  # noqa: E402

GALLOP = ">4 - 4 4 4 - 4 - >4 - 4 4 4 - 4 -"
CLIMB = ">4 - 4 4 4 - 4 - >4 - 1 - 2 - 3 -"
BASS = " ".join([GALLOP, CLIMB, GALLOP, CLIMB, ">4" + " -" * 15])

FULL = dict(dirty=0.8, muff_tone=0.6, sub_db=5, cab_top_hz=9000.0, presence_db=3.0)
RIGS = {"bass-12": dict(FULL, synth=0.6, stereo=True),
        "bass-14": dict(FULL, synth=0.6, stereo=True, presence_db=1.0, muff_tone=0.45)}
# Kyle on 12/14: "adds too much muddiness. It needs to add depth without noise." The
# dirt (Pork Loin + Big Muff) and the synth layer put grit into the guitar's own range;
# the clean path alone is the rig's sub foundation (compressed, low-passed at 220 Hz).
SUB_120_LEVEL = -8.2   # sub-120's solved bass level (dB re the guitar's RMS)
SUBS = {"sub-220": None, "sub-120": 120.0, "sub-120-hpg": 120.0}
# sub-120-hpg also high-passes the guitar at 110 Hz: the guitar alone already had more
# 60-120 Hz than the whole record (its cab boom around G#2), so the bass gets that range.


def g1_minus_g2(x, sr=48000):
    """dB of G#1 relative to G#2 over the riff (constant-Q, mono)."""
    y = librosa.resample(x.mean(axis=1) if x.ndim > 1 else x, orig_sr=sr, target_sr=22050)
    c = np.abs(librosa.cqt(y, sr=22050, fmin=librosa.midi_to_hz(32), n_bins=13,
                           bins_per_octave=12, hop_length=512)).mean(axis=1)
    return 20 * np.log10(c[0] / c[12])


def subs():
    """The clean sub path only (dirty=0, no synth, mono), level solved as before.
    sub-120 is low-passed again at 120 Hz so nothing of it reaches the guitar's range."""
    from continuo.fx import eq
    from continuo.mix import band_shares
    rec, _ = librosa.load(RECORD, sr=48000, mono=False, offset=RIFF_AT, duration=RIFF_LEN)
    goal = g1_minus_g2(rec.T)
    gtr = produce(through_rig(render_di(slides="fret"), AMP_TS, IR_DARK), 0.0, ratio=0, rt60=1.6)
    gtr, _ = match_eq(gtr, record_ltas())
    seg = int(RIFF_LEN * 48000)
    def row(label, x):
        sh = band_shares(x[:seg])
        print(f"{label:22s} " + "  ".join(f"{k} {sh[k]:6.1f}" for k in ("sub", "low", "lowmid", "mid")))
    row("record", rec.T)
    row("guitar alone", gtr)
    gtr_hp = np.stack([eq(gtr[:, c], ("highpass", 110, 0.7)) for c in (0, 1)], axis=1)
    for name, lp in SUBS.items():
        if "only" in sys.argv and name not in sys.argv:
            continue
        guitar = gtr_hp if name.endswith("hpg") else gtr
        bass = wolstenholme_rig(BASS, BPM, dirty=0.0, synth=0.0, sub_db=5)
        if lp:
            bass = np.stack([eq(bass[:, c], ("lowpass", lp, 0.7), ("lowpass", lp, 0.7)) for c in (0, 1)], axis=1)
        n = min(len(guitar), len(bass))
        g, b = guitar[:n], bass[:n] * np.sqrt(np.mean(guitar[:n] ** 2) / np.mean(bass[:n] ** 2))
        lo, hi = -30.0, 10.0
        for _ in range(14):
            mid = (lo + hi) / 2
            got = g1_minus_g2((g + b * 10 ** (mid / 20))[:seg])
            lo, hi = (mid, hi) if got < goal else (lo, mid)
        level = (lo + hi) / 2
        if name.endswith("hpg"):
            # The G#1/G#2 solve misreads once the guitar's own G#2 is high-passed (it
            # set the bass 3 dB lower and the sub fell to -10.4 vs the record's -7.0):
            # keep sub-120's level so only the guitar's high-pass differs.
            level = SUB_120_LEVEL
        mix = g + b * 10 ** (level / 20)
        row(f"{name} ({level:+.1f} dB)", mix)
        report(write_wav(OUT / f"{name}.wav", match_lufs(mix, -16.0), norm=False))
    for name in RIGS:   # the muddy ones, for comparison
        x, _ = librosa.load(OUT / f"{name}.wav", sr=48000, mono=False)
        row(name, x.T)


def open_top():
    """Kyle on sub-120-hpg: "feels compressed... as if the detail has been taken out, like
    the bit rate is too low." Measured (re 1 kHz): ours is 22 dB under the record at
    8 kHz and 3 dB at 6.4 kHz; both cab IR mixes fall ~21 dB from 6 to 8 kHz (a dark
    421 + ribbon blend), and the matching EQ stopped at 5 kHz while cutting 1.6-4 kHz.
      open-a   sub-120-hpg with the matching EQ extended to 12 kHz (limit 20 dB): the top
               the dark IR removed comes back, like adding the SM57 the engineers used
      open-b   open-a with the room 4 dB lower: less smear on each note's front edge"""
    from continuo.fx import eq
    from gtx import ltas, BANDS
    target = record_ltas()
    bass = wolstenholme_rig(BASS, BPM, dirty=0.0, synth=0.0, sub_db=5)
    bass = np.stack([eq(bass[:, c], ("lowpass", 120, 0.7), ("lowpass", 120, 0.7)) for c in (0, 1)], axis=1)
    rig = through_rig(render_di(slides="fret"), AMP_TS, IR_DARK)
    for name, room_db in (("open-a", 0.0), ("open-b", -4.0)):
        gtr = produce(rig, room_db, ratio=0, rt60=1.6)
        gtr, diff = match_eq(gtr, target, hi=12000.0, limit=20.0)
        gtr = np.stack([eq(gtr[:, c], ("highpass", 110, 0.7)) for c in (0, 1)], axis=1)
        n = min(len(gtr), len(bass))
        b = bass[:n] * np.sqrt(np.mean(gtr[:n] ** 2) / np.mean(bass[:n] ** 2))
        mix = gtr[:n] + b * 10 ** (SUB_120_LEVEL / 20)
        o, r = ltas(mix), target
        i1 = np.argmin(abs(BANDS - 1000))
        print(name, "vs record re 1 kHz:", "  ".join(f"{c / 1000:g}k {(o[k] - o[i1]) - (r[k] - r[i1]):+.1f}"
                                                     for k, c in enumerate(BANDS) if c >= 3000))
        report(write_wav(OUT / f"{name}.wav", match_lufs(mix, -16.0), norm=False))


def top_amount():
    """Kyle on open-a/b: "too much treble". Between sub-120-hpg (no top, "low bit rate")
    and open-a (the full correction; the record's top also holds cymbals, so matching it
    fully over-credits the guitar): the correction above 5 kHz scaled to 2/3 and 1/3,
    everything below 5 kHz as in open-a (room as open-a)."""
    from continuo.fx import eq
    from gtx import ltas, BANDS, apply_eq
    target = record_ltas()
    bass = wolstenholme_rig(BASS, BPM, dirty=0.0, synth=0.0, sub_db=5)
    bass = np.stack([eq(bass[:, c], ("lowpass", 120, 0.7), ("lowpass", 120, 0.7)) for c in (0, 1)], axis=1)
    raw = produce(through_rig(render_di(slides="fret"), AMP_TS, IR_DARK), 0.0, ratio=0, rt60=1.6)
    _, diff = match_eq(raw, target, hi=12000.0, limit=20.0)
    for name, amount in (("top-66", 2 / 3), ("top-33", 1 / 3)):
        d = diff.copy()
        d[BANDS > 5000] *= amount
        gtr = apply_eq(raw, d)
        gtr = np.stack([eq(gtr[:, c], ("highpass", 110, 0.7)) for c in (0, 1)], axis=1)
        n = min(len(gtr), len(bass))
        b = bass[:n] * np.sqrt(np.mean(gtr[:n] ** 2) / np.mean(bass[:n] ** 2))
        mix = gtr[:n] + b * 10 ** (SUB_120_LEVEL / 20)
        o, r = ltas(mix), target
        i1 = np.argmin(abs(BANDS - 1000))
        print(name, "vs record re 1 kHz:", "  ".join(f"{c / 1000:.1f}k {(o[k] - o[i1]) - (r[k] - r[i1]):+.1f}"
                                                     for k, c in enumerate(BANDS) if 5000 <= c <= 11000))
        report(write_wav(OUT / f"{name}.wav", match_lufs(mix, -16.0), norm=False))


def main():
    if "top" in sys.argv:
        return top_amount()
    if "open" in sys.argv:
        return open_top()
    if "subs" in sys.argv:
        return subs()
    rec, _ = librosa.load(RECORD, sr=48000, offset=RIFF_AT, duration=RIFF_LEN)
    goal = g1_minus_g2(rec)
    target = record_ltas()
    gtr = produce(through_rig(render_di(slides="fret"), AMP_TS, IR_DARK), 0.0, ratio=0, rt60=1.6)
    gtr, _ = match_eq(gtr, target)
    print(f"G#1 re G#2: record {goal:+.1f} dB, guitar alone {g1_minus_g2(gtr[: int(RIFF_LEN * 48000)]):+.1f} dB")
    for name, kw in RIGS.items():
        bass = wolstenholme_rig(BASS, BPM, **kw)
        n = min(len(gtr), len(bass))
        g, b = gtr[:n], bass[:n] * np.sqrt(np.mean(gtr[:n] ** 2) / np.mean(bass[:n] ** 2))
        # Solve the bass level (bisection on dB) for the record's G#1/G#2 balance.
        lo, hi = -30.0, 10.0
        for _ in range(14):
            mid = (lo + hi) / 2
            got = g1_minus_g2((g + b * 10 ** (mid / 20))[: int(RIFF_LEN * 48000)])
            lo, hi = (mid, hi) if got < goal else (lo, mid)
        level = (lo + hi) / 2
        mix = g + b * 10 ** (level / 20)
        print(f"{name}: bass at {level:+.1f} dB re the guitar's RMS -> G#1 re G#2 "
              f"{g1_minus_g2(mix[: int(RIFF_LEN * 48000)]):+.1f} dB")
        report(write_wav(OUT / f"{name}.wav", match_lufs(mix, -16.0), norm=False))


if __name__ == "__main__":
    main()
