"""Producer pass on "heart arpeggio" (projects/13): the same notes and drums, mixed.

Each render adds one move to the previous one, so Kyle can A/B a single step:

    0-raw                  the current sum (piece.py's mix, unchanged)
    1-drum-bus             drums: transient shaper, bus glue, parallel crush, crushed room mics + room
    2-plus-bass-processing bass: tape saturation, parallel compression on 100-300 Hz, mono lows
    3-plus-sidechain       bass lows duck under each kick
    4-plus-shared-space    one plate reverb send for both, delay throws on phrase ends
    5-full-master          mix bus: glue, tape, limiter to -10 LUFS / -1 dBTP (loud: loudness is the point)
    5b-full-master-matched the same master turned down to the others' level, for a fair A/B with 4

0-4 and 5b are loudness-matched (same integrated LUFS), and inside each stage every
processed track is matched to its raw loudness, so the drum/bass balance never moves:
only character changes.

    .venv\\Scripts\\python projects\\14-producer-pass\\produce.py           # all renders
    .venv\\Scripts\\python projects\\14-producer-pass\\produce.py --fresh   # re-render the stems too

The two instrument stems are cached in renders/14-producer-pass/stems, so a settings
tweak re-mixes in seconds.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "projects" / "13-heart-arpeggio"))

from piece import BPM, DRUMS, RIFF, CALM  # noqa: E402  (piece imports CALM from project 11)

from continuo import SR  # noqa: E402
from continuo import mix as mx  # noqa: E402
from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.kit import Mix, render_pattern  # noqa: E402
from continuo.wolstenholme import wolstenholme_rig  # noqa: E402

OUT = ROOT / "renders" / "14-producer-pass"
STEMS = OUT / "stems"

# --- settings: one dict per stage --------------------------------------------------------
# All stems are set to -20 dBFS RMS before processing, so thresholds are absolute dBFS.

DRUM_BUS = dict(
    shape=dict(attack=0.0, sustain=0.2),                # transient shaper: a little more ring
    glue=dict(threshold_db=-24, ratio=2.0, attack_ms=30, release_ms=100,
              release_slow_ms=1200, sc_hpf_hz=90),       # aim: ~2 dB average reduction
    crush=dict(threshold_db=-34, ratio=10, attack_ms=0.1, release_ms=60, detector="peak",
               knee_db=6, auto_makeup=True),             # parallel copy, ~9 dB average reduction
    # crushing the whole kit pulls the cymbals up ~10 dB: shelve them back off the copy
    crush_eq=[("highpass", 45, 0.7), ("peak", 150, 0.8, 2.0), ("highshelf", 3500, 0.7, -8.0)],
    crush_db=-4.0,                                       # crushed copy level under the dry bus
    tape=dict(drive_db=6.0, asym=0.05, soften_hz=9000, soften_db=-0.5),   # rounds the peaks
    room_comp=dict(threshold_db=-40, ratio=10, attack_ms=1, release_ms=90, detector="peak",
                   auto_makeup=True),                    # the kit's room mics, squashed
    room_mics_db=1.0,                                    # room mics vs. their raw level
    room_send=dict(rt60=0.6, hp_hz=180),
    room_send_db=-17.0,
)

BASS = dict(
    tape=dict(drive_db=5.0, asym=0.08, soften_hz=6000, soften_db=-1.0),
    lowmid_hz=(100, 300),
    lowmid_comp=dict(threshold_db=-36, ratio=6, attack_ms=12, release_ms=160, detector="rms",
                     auto_makeup=True),
    lowmid_parallel_db=-3.0,                             # compressed low-mid copy under the band
    lowmid_drive_db=4.0,                                 # tape on the compressed copy only
    mono_below_hz=120,
    side_db=0.0,                                         # width of the dirt (0 = as the rig made it)
)

SIDECHAIN = dict(depth_db=5.0, attack_ms=1.0, hold_ms=20, release_ms=110, below_hz=250)

SPACE = dict(
    plate=dict(decay_s=1.5, predelay_ms=25, damping=0.45, hp_hz=250, lp_hz=7000),
    drum_send_db=-14.0,
    bass_send_db=-20.0,
    # delay throws on the bass: (bar, step, length in steps), 0-based; the last note of a phrase
    throws=[(7, 15, 1), (11, 15, 1), (15, 0, 4)],
    throw=dict(beats=0.75, feedback=0.45, tone_hz=2500, hp_hz=300),   # dotted-eighth echo
    throw_db=-6.0,
)

MIX_BUS = dict(
    glue=dict(threshold_db=-19, ratio=1.5, attack_ms=30, release_ms=120, release_slow_ms=1000,
              sc_hpf_hz=120),
    tape=dict(drive_db=3.0, asym=0.05, soften_hz=10000, soften_db=-0.8),
    master=dict(target_lufs=-10.0, ceiling_db=-1.0, lookahead_ms=1.5, release_ms=80),
)


# --- stems ----------------------------------------------------------------------------------

def stems(fresh=False):
    """kit close+overhead mics, kit room mics, kick key (direct mic only), bass rig.
    The kit splits linearly by mic, and render_pattern draws its timing/velocity in
    pattern order with kick first, so the kick-only render lands on the same hits."""
    names = ("kit", "room", "kick", "bass")
    paths = [STEMS / f"{n}.wav" for n in names]
    if not fresh and all(p.exists() for p in paths):
        return [sf.read(p, always_2d=True)[0] for p in paths]
    kit = render_pattern(DRUMS, BPM, mix=Mix(direct=1.0, overhead=0.7, room=0.0))
    room = render_pattern(DRUMS, BPM, mix=Mix(direct=0.0, overhead=0.0, room=0.5))
    kick = render_pattern({"kick": DRUMS["kick"]}, BPM, mix=Mix(direct=1.0, overhead=0.0, room=0.0))
    bass = wolstenholme_rig(RIFF, BPM, **CALM)
    s = 0.1 / mx.rms(kit + room)  # piece.py: drums at RMS 0.1, bass at RMS 0.1
    out = [kit * s, room * s, kick * s, bass * 0.1 / mx.rms(bass)]
    STEMS.mkdir(parents=True, exist_ok=True)
    for p, x in zip(paths, out):
        sf.write(p, x.astype(np.float32), SR, subtype="FLOAT")
    return out


# --- stages ---------------------------------------------------------------------------------

def drum_bus(kit, room, st=DRUM_BUS, log=None):
    bus = mx.transient_shaper(kit, **st["shape"])
    bus, gr = mx.glue(bus, **st["glue"], return_gr=True)
    crush, gr_c = mx.compressor(bus, **st["crush"], return_gr=True)
    crush = mx.eq_stereo(crush, *st["crush_eq"])
    r, gr_r = mx.compressor(room, **st["room_comp"], return_gr=True)
    dry = mx.mixdown(bus, (crush, st["crush_db"]), (r * mx.rms(room) / max(mx.rms(r), 1e-12), st["room_mics_db"]))
    dry = mx.tape(dry, **st["tape"])
    wet = mx.room_send(dry, **st["room_send"])
    if log is not None:
        log["drum glue GR (mean/max dB)"] = (gr.mean(), gr.min())
        log["drum crush GR (mean/max dB)"] = (gr_c.mean(), gr_c.min())
        log["room-mic comp GR (mean/max dB)"] = (gr_r.mean(), gr_r.min())
    return mx.mixdown(dry, (wet, st["room_send_db"]))


def bass_proc(bass, st=BASS, log=None):
    b = mx.tape(bass, **st["tape"])
    lo, hi = st["lowmid_hz"]
    low, band, high = mx.split_bands(b, lo, hi)
    c, gr = mx.compressor(band, **st["lowmid_comp"], return_gr=True)
    c = mx.tape(c, drive_db=st["lowmid_drive_db"], asym=0.1, soften_db=0.0)
    b = low + band + c * mx.db_to_gain(st["lowmid_parallel_db"]) + high
    b = mx.mono_below(b, st["mono_below_hz"])
    if st["side_db"]:
        b = mx.width(b, side_db=st["side_db"])
    if log is not None:
        log["bass low-mid comp GR (mean/max dB)"] = (gr.mean(), gr.min())
    return b


def sidechain(bass, kick, st=SIDECHAIN, log=None):
    y, gr = mx.duck(bass, kick, **st, return_gr=True)
    if log is not None:
        log["sidechain duck (mean/max dB)"] = (gr.mean(), gr.min())
    return y


def space(drums, bass, st=SPACE):
    send = mx.mixdown((drums, st["drum_send_db"]), (bass, st["bass_send_db"]))
    verb = mx.plate(send, **st["plate"])
    verb *= mx.rms(send) / max(mx.rms(verb), 1e-12)
    times = [mx.note_time(BPM, bar, step) for bar, step, _ in st["throws"]]
    lengths = [mx.note_time(BPM, 0, n) for _, _, n in st["throws"]]
    t = st["throw"]
    throw = sum(mx.pad_to(mx.delay_throw(bass, [tm], ln, t["beats"] * 60 / BPM, feedback=t["feedback"],
                                         tone_hz=t["tone_hz"], hp_hz=t["hp_hz"]), len(bass) + SR * 4)
                for tm, ln in zip(times, lengths))
    return mx.mixdown(verb, (throw, st["throw_db"]))


def mix_bus(x, st=MIX_BUS, log=None):
    y, gr = mx.glue(x, **st["glue"], return_gr=True)
    y = mx.tape(y, **st["tape"])
    m, g = mx.master(y, **st["master"])
    if log is not None:
        log["mix-bus glue GR (mean/max dB)"] = (gr.mean(), gr.min())
        log["limiter input gain (dB)"] = (g, g)
    return m


# --- run ----------------------------------------------------------------------------------

def matched(proc, raw):
    """Processed track at its raw version's integrated loudness."""
    return mx.match_lufs(proc, mx.lufs(raw))


def build(fresh=False):
    kit, room, kick, bass = stems(fresh)
    drums_raw = kit + room
    log = {}
    drums = matched(drum_bus(kit, room, log=log), drums_raw)
    bass_p = matched(bass_proc(bass, log=log), bass)
    bass_sc = matched(sidechain(bass_p, kick, log=log), bass)
    fx = space(drums, bass_sc)
    stages = {
        "0-raw": mx.mixdown(bass, (drums_raw, mx.gain_to_db(0.9))),
        "1-drum-bus": mx.mixdown(bass, (drums, mx.gain_to_db(0.9))),
        "2-plus-bass-processing": mx.mixdown(bass_p, (drums, mx.gain_to_db(0.9))),
        "3-plus-sidechain": mx.mixdown(bass_sc, (drums, mx.gain_to_db(0.9))),
    }
    stages["4-plus-shared-space"] = mx.mixdown(stages["3-plus-sidechain"], fx)
    stages["5-full-master"] = mix_bus(stages["4-plus-shared-space"], log=log)
    tracks = {"drums raw": drums_raw, "drums bus": drums, "bass raw": bass, "bass processed": bass_p,
              "bass + sidechain": bass_sc}
    return stages, tracks, log


def ltas_plot(stages, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy import signal

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8))
    for name, x in stages.items():
        m, s = mx.ms_encode(x)
        for ax, sig in ((a1, m), (a2, s)):
            f, p = signal.welch(sig, SR, nperseg=8192)
            ax.semilogx(f, 10 * np.log10(np.maximum(p, 1e-20)), label=name, lw=1)
    for ax, t in ((a1, "mid (mono sum), loudness-matched"), (a2, "side (width)")):
        ax.set_xlim(25, 16000)
        ax.set_title(t)
        ax.grid(True, which="both", alpha=0.3)
        ax.set_ylabel("dB")
    a1.set_ylim(-110, -30)
    a2.set_ylim(-110, -30)
    a1.legend(fontsize=8)
    a2.set_xlabel("Hz")
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


COLS = [("lufs", "LUFS"), ("tp_db", "TP dBTP"), ("crest_db", "crest dB"), ("crest_st_db", "crest 1s"),
        ("plr_db", "PLR dB"),
        ("sub", "sub <60"), ("low", "60-120"), ("lowmid", "120-300"), ("mid", "300-2k"),
        ("presence", "2-6k"), ("air", ">6k"), ("corr", "corr L/R"), ("corr_lo", "corr <80"),
        ("side_mid_db", "side/mid dB")]


def table(rows):
    head = "| render | " + " | ".join(c for _, c in COLS) + " |"
    lines = [head, "|" + "---|" * (len(COLS) + 1)]
    for name, m in rows.items():
        lines.append(f"| {name} | " + " | ".join(f"{m[k]:.2f}" if "corr" in k else f"{m[k]:.1f}"
                                                  for k, _ in COLS) + " |")
    return "\n".join(lines)


def main(fresh=False):
    stages, tracks, log = build(fresh)
    master = stages.pop("5-full-master")
    stages["5b-full-master-matched"] = master
    # common level: the loudest LUFS at which every A/B render stays under -1 dBTP
    plr = {k: mx.true_peak(v) - mx.lufs(v) for k, v in stages.items()}
    target = np.floor((-1.0 - max(plr.values())) * 2) / 2
    out = {k: mx.match_lufs(v, target) for k, v in stages.items()}
    out["5-full-master"] = master
    rows = {}
    for name in sorted(out):
        p = write_wav(OUT / f"{name}.wav", out[name], norm=False)
        report(p)
        rows[name] = mx.measure(out[name])
    ltas_plot({k: v for k, v in out.items() if k != "5-full-master"}, OUT / "compare.png")
    print(f"\nA/B renders matched to {target:.1f} LUFS integrated\n")
    print(table(rows))
    print("\nTracks (as they enter the mix):\n")
    print(table({k: mx.measure(v) for k, v in tracks.items()}))
    print("\nProcessing:")
    for k, (a, b) in log.items():
        print(f"  {k}: {a:.1f} / {b:.1f}")


if __name__ == "__main__":
    main(fresh="--fresh" in sys.argv)
