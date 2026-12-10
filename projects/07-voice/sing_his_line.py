"""Our voice singing Chino's exact pitch curve from Be Quiet and Drive 0:35-0:50 (his
melody, bends, scoops and timing; our timbre, wordless). Then placed back into the
song's own band (the separated bass + other + drums), so it can be heard in context.

Round 2 (Kyle: too breathy, and missing notes; the stem lost parts of his character):
  - vocal from the fine-tuned Demucs model (htdemucs_ft) when available
  - every frame with real vocal level keeps a pitch, not just the tracker's confident
    ones: low-confidence frames take the tracker's pitch, and gaps shorter than
    150 ms are bridged
  - a firmer voice: much less breath, brighter source

    .venv\\Scripts\\python projects\\07-voice\\sing_his_line.py
"""
from dataclasses import replace
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from continuo.analyze import report
from continuo.audio_io import write_wav
from continuo.space import room
from continuo.vocal import Voice, sing_contour

ROOT = Path(__file__).resolve().parents[2]
STEMS = ROOT / "references" / "stems"
SONG = STEMS / "htdemucs" / "Deftones - Be Quiet And Drive"
FT = STEMS / "htdemucs_ft" / "Deftones - Be Quiet And Drive" / "vocals.wav"
OUT = ROOT / "renders" / "07-voice" / "his-line"
START, END = 35.0, 50.0
SR_A, HOP = 22050, 128

vocal_path = FT if FT.exists() else SONG / "vocals.wav"
x, sr = sf.read(vocal_path)
voc = librosa.resample(x[int(START * sr):int(END * sr)].mean(axis=1), orig_sr=sr, target_sr=SR_A)
f0, voiced, prob = librosa.pyin(voc, fmin=70, fmax=900, sr=SR_A, hop_length=HOP, frame_length=2048,
                                 fill_na=None)  # keep the best guess even where unvoiced
# low-confidence guesses can jump an octave: a short median filter on pitch removes
# single-frame spikes without flattening real bends (5 frames = 29 ms)
from scipy.signal import medfilt  # noqa: E402

f0 = 2 ** medfilt(np.log2(np.nan_to_num(f0, nan=np.nanmedian(f0))), 5)
level = librosa.feature.rms(y=voc, frame_length=2048, hop_length=HOP)[0][: len(f0)]
level_db = 20 * np.log10(level + 1e-9)
sung = level_db > np.percentile(level_db, 95) - 30          # real vocal level present
# bridge short dropouts (consonants, breaths) inside phrases
gap = int(0.15 * SR_A / HOP)
s = sung.copy()
i = 0
while i < len(s):
    if not s[i]:
        j = i
        while j < len(s) and not s[j]:
            j += 1
        if 0 < i and j < len(s) and j - i <= gap:
            s[i:j] = True
        i = j
    else:
        i += 1
sung = s
print(f"vocal: {vocal_path.parent.parent.name}; frames with pitch: tracker-confident "
      f"{np.mean(voiced & (prob > 0.4)):.0%}, now kept {np.mean(sung):.0%}")

FIRM = Voice(breath=0.08, tilt=0.7)
FIRM_DARK = replace(FIRM, tilt=1.1, formant_shift=0.95)

band = sum(sf.read(SONG / f"{s}.wav")[0][int(START * sr):int(END * sr)] for s in ("bass", "other", "drums"))
band = librosa.resample(band.T, orig_sr=sr, target_sr=48000).T

if __name__ == "__main__":
    for name, v, vowel in (("r2-firm-ah", FIRM, "a"), ("r2-firm-dark-oh", FIRM_DARK, "o")):
        dry = sing_contour(f0, sung, level, HOP / SR_A, vowel=vowel, v=v)
        wet = room(np.stack([dry, dry], axis=1), mix=0.3, rt60=1.2)
        report(write_wav(OUT / f"{name}-alone.wav", wet))
        n = min(len(wet), len(band))
        mix = wet[:n] / np.sqrt(np.mean(wet[:n] ** 2)) * 0.1 + band[:n] / np.sqrt(np.mean(band[:n] ** 2)) * 0.12
        report(write_wav(OUT / f"{name}-in-the-song.wav", mix))
