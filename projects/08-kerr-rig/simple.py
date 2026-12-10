"""Simple, then build. Step 1: one idea, the moment Kyle loved in t15. A high note bent
up and held, then the open low D slammed twice with the kick. Looped four times on the
t15 rig, with the drums stripped to kick and snare.

    .venv\\Scripts\\python projects\\08-kerr-rig\\simple.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from continuo.analyze import report  # noqa: E402
from continuo.audio_io import write_wav  # noqa: E402
from continuo.drums import bars  # noqa: E402
from continuo.kerr import kerr_rig  # noqa: E402
from continuo.kit import render_pattern  # noqa: E402
from technique import ROUND5  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "renders" / "08-kerr-rig" / "simple"
RIG = ROUND5["t15-plus-top-grit"]
BPM = 100

STEP1 = ">bg12 - - - - - - - >0 - - . >0 - - ."
RIFF = " ".join([STEP1] * 4)
DRUMS = {
    "kick": bars(*[". . . . . . . . X . . . X . . ."] * 4),
    "snare": bars(*[". . . . X . . . . . . . . . . ."] * 4),
}

# Step 2 (Kyle: the open low D with the kick "is what I want more of. That's what
# drives the song."). The low D + kick in unison drives every bar; the high bend
# only answers, every other bar. Snare on 2 and 4 to keep time; nothing else.
EIGHTHS = ">0 . 0 . >0 . 0 . >0 . 0 . >0 . 0 ."
EIGHTHS_ANSWER = ">0 . 0 . >0 . 0 . >bg12 - - - - - - -"
KICK_EIGHTHS = "X . x . X . x . X . x . X . x ."
KICK_EIGHTHS_ANSWER = "X . x . X . x . . . . . . . . ."
SYNC = ">0 . . >0 . . >0 . >0 . . >0 . . >0 ."          # 3+3+2+3+3+2
SYNC_ANSWER = ">0 . . >0 . . >0 . >bg12 - - - - - - -"
KICK_SYNC = "X . . X . . X . X . . X . . X ."
KICK_SYNC_ANSWER = "X . . X . . X . . . . . . . . ."
SNARE = ". . . . X . . . . . . . X . . ."

STEP2 = {
    "step2a-eighths": (" ".join([EIGHTHS, EIGHTHS_ANSWER] * 2),
                       {"kick": bars(*[KICK_EIGHTHS, KICK_EIGHTHS_ANSWER] * 2), "snare": bars(*[SNARE] * 4)}),
    "step2b-syncopated": (" ".join([SYNC, SYNC_ANSWER] * 2),
                          {"kick": bars(*[KICK_SYNC, KICK_SYNC_ANSWER] * 2), "snare": bars(*[SNARE] * 4)}),
}


# Step 3 (Kyle: both work; drop the high part. Focus on the bass tone and the rhythm:
# more texture, more grit, more depth and range). Syncopated low D + kick only.
STEP3_RIFF = " ".join([SYNC] * 4)
STEP3_DRUMS = {"kick": bars(*[KICK_SYNC] * 4), "snare": bars(*[SNARE] * 4)}
BIG = dict(RIG, guitar_gain=48.0, second_gain=50.0, fuzz_gain=40.0, top_grit=0.8)
STEP3 = {
    "step3a-hotter": BIG,
    "step3b-hotter-bass-fuzz": dict(BIG, bass_fuzz=0.8),
    "step3c-hotter-bass-fuzz-room": dict(BIG, bass_fuzz=0.8),  # + a short room, below
}


# Step 4 (Kyle: not fuzz. "More of a richness, a deepness to it. Something that
# resonates.") Measured target, Royal Blood "Hole" riff (bass + other stems):
# energy centred at 60-120 Hz (-2 dB share), little below 60 (-17), scooped mids,
# and heavily compressed (peak-to-average ~10 dB), so notes sustain like an organ.
RESONANT = dict(RIG, top_grit=0.0, guitar_fuzz=False, guitar_gain=30.0, second_gain=34.0,
                sub_octave=0.0, heavy_bass=True)
RING = ">0 - - >0 - - >0 - >0 - - >0 - - >0 -"   # same rhythm, notes ring into the next


def resonate(x, body=False):
    """Rig-level shaping toward the Hole fingerprint: weight at 60-120 Hz, less sub,
    scooped mids, then heavy compression for organ-like sustain. With `body`, two
    resonant cabinet modes (85 and 170 Hz, narrow) that ring on after each hit."""
    from continuo.fx import eq
    from continuo.kerr import compress

    bands = [("highpass", 45, 0.8), ("peak", 85, 0.9, 5), ("peak", 700, 0.7, -5), ("peak", 1400, 1.0, -3)]
    if body:
        bands += [("peak", 85, 6.0, 6), ("peak", 170, 6.0, 4)]
    y = np.stack([eq(x[:, c], *bands) for c in range(2)], axis=1)
    return np.stack([compress(y[:, c] / np.sqrt(np.mean(y**2)) * 0.25, threshold_db=-24, ratio=6,
                              attack_ms=15, release_ms=250) for c in range(2)], axis=1)


STEP4 = {
    "step4a-resonant": (STEP3_RIFF, False),
    "step4b-resonant-ringing": (" ".join([RING] * 4), False),
    "step4c-resonant-ringing-body": (" ".join([RING] * 4), True),
}


def render(riff, drum_pattern, name, rig_kw=None, add_room=False):
    from continuo.space import room

    drums = render_pattern(drum_pattern, BPM)
    drums *= 0.1 / np.sqrt(np.mean(drums**2))
    rig = kerr_rig(riff, BPM, **(rig_kw or RIG))
    if add_room:
        rig = room(rig, mix=0.3, rt60=0.6)
    rig *= 0.1 / np.sqrt(np.mean(rig**2))
    n = max(len(rig), len(drums))
    mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.8 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
    report(write_wav(OUT / f"{name}.wav", mix))


if __name__ == "__main__":
    if "step4" in sys.argv:
        from continuo.compare import compare
        from continuo.audio_io import read_wav

        hole = ROOT_REFS = Path(__file__).resolve().parents[2] / "references" / "stems" / "htdemucs" / "Royal Blood - Hole"
        import soundfile as sf
        ref = (sf.read(hole / "bass.wav")[0] + sf.read(hole / "other.wav")[0]).mean(axis=1)[6 * 44100:34 * 44100]
        sounds = {"ref Hole rig": (ref, 44100)}
        drums = render_pattern(STEP3_DRUMS, BPM)
        drums *= 0.1 / np.sqrt(np.mean(drums**2))
        for name, (riff, body) in STEP4.items():
            rig = resonate(kerr_rig(riff, BPM, **RESONANT), body=body)
            sounds[name + " (rig only)"] = (rig.mean(axis=1), 48000)
            rig *= 0.1 / np.sqrt(np.mean(rig**2))
            n = max(len(rig), len(drums))
            mix = np.pad(rig, ((0, n - len(rig)), (0, 0))) + 0.8 * np.pad(drums, ((0, n - len(drums)), (0, 0)))
            report(write_wav(OUT / f"{name}.wav", mix))
        compare(sounds, OUT / "compare-step4.png")
    elif "step3" in sys.argv:
        for name, kw in STEP3.items():
            render(STEP3_RIFF, STEP3_DRUMS, name, kw, add_room=name.endswith("room"))
    elif "step2" in sys.argv:
        for name, (riff, drum_pattern) in STEP2.items():
            render(riff, drum_pattern, name)
    else:
        render(RIFF, DRUMS, "step1-bend-then-low-d")
