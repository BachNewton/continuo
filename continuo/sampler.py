"""A pitched sample player for SFZ instruments: Salamander Grand Piano, VSCO 2 CE.

Reads an .sfz with continuo.sfz, then plays notes: pick the region whose key range,
velocity range and round robin match; repitch the recording from its pitch_keycenter
(linear interpolation, which also converts the sample rate to ours); scale by the
region's volume and by velocity through amp_veltrack; cut the note at its duration
with an ampeg_release fade.

Release triggers (what Salamander's strings and hammers sound like as a key comes up)
play only through released(). Keyswitch patches are skipped: use the per-articulation .sfz files (CelloEnsPizz.sfz, not CelloEns-KS.sfz). VSCO
samples have no loops, so a note stops where its recording does, unless the patch is
loaded with extend=True: then a long note crossfades back into its own middle.
"""
import random
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

from . import SR
from .sfz import Preprocessor, parse_regions

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "references" / "samples"
VSCO = SAMPLES / "vsco2" / "VSCO-2-CE-1.1.0"
SALAMANDER = SAMPLES / "salamander" / "SalamanderGrandPianoV3_48khz24bit" / "SalamanderGrandPianoV3.sfz"

# Mike Georgiades' MG Soft Nylon Guitar (Lite), from Pianobook: D2 to G4, one velocity, two
# takes of each note. Its terms: only in our own recordings, mixed with other sounds, and
# never passed on as samples.
NYLON = SAMPLES / "mg-soft-nylon" / "MG Soft Nylon Guitar (Lite).dspreset"

# Meta Open Sound's nylon guitar (CC0): E2 to B5, every fret recorded, one take each. Its
# keyswitch 25 plays the fingerstyle layer at every velocity; 26 is the pick.
FINGERSTYLE = SAMPLES / "meta-nylon" / "meta-nylon-guitar.sfz"

# Three steel-string acoustics, from Pianobook (same terms as NYLON). `layer` in
# Instrument picks how hard they were played.
MODERN = SAMPLES / "modern-acoustic" / "Modern Acoustic Guitar.dspreset"
CRAFTER = SAMPLES / "crafter" / "Crafter 6 steel strings.dspreset"
MDM = SAMPLES / "mdm-acoustic" / "MDMAG Sustain Finger F.sfz"

TITLES = {SALAMANDER: "Salamander Grand", NYLON: "MG Soft Nylon", FINGERSTYLE: "Meta Nylon",
          MODERN: "Modern Acoustic", CRAFTER: "Crafter Steel", MDM: "MDM Acoustic"}

# Keys this far past an instrument's recorded range still play, by repitching its
# edge sample: a few semitones change the colour only a little.
REACH = 3

# Cents to add to recordings that aren't at the pitch their SFZ says, by sample-name
# prefix (the file name up to its second "_"). VSCO 2's timpani hits: each drum's
# principal tone (its strongest peak near the mapped pitch) measured 2026-12-14 over
# 0.05-1.5 s of every recording, against its pitch_keycenter; the median per drum,
# with every velocity and round robin within 6 cents of it. As mapped, drum 1 is
# flat and the rest sharp, so they clash with the harmony.
# The rolls (TimpaniRolls) are worse and erratic, -74 to +163 cents, recording by
# recording: not corrected, so avoid them until they are.
RETUNE = {"Timpani1_Hit": +54, "Timpani2_Hit": -78, "Timpani3_Hit": -49, "Timpani4_Hit": -42,
          "Timpani5_Hit": -57,
          # The harp's strings, 0 to 30 cents flat (measured 2026-12-23, strongest of the
          # first three partials), and the glockenspiel, 8 to 24 sharp (its median).
          "KSHarp_E1": +29, "KSHarp_G1": +28, "KSHarp_B1": +18, "KSHarp_D2": +8, "KSHarp_F2": +8,
          "KSHarp_A2": +7, "KSHarp_C3": +3, "KSHarp_E3": +7, "KSHarp_G3": +7, "KSHarp_B3": +15,
          "KSHarp_D4": +14, "KSHarp_F4": +1, "KSHarp_A4": +12, "KSHarp_C5": +11, "KSHarp_E5": +10,
          "KSHarp_G5": +6, "KSHarp_B5": +9, "KSHarp_D6": +8, "KSHarp_F6": +6, "KSHarp_A6": +16,
          "KSHarp_B6": +10, "KSHarp_D7": +8, "KSHarp_F7": +30, "glock_medium": -14}

_NOTE = re.compile(r"([a-gA-G])([#b]?)(-?\d+)")
_STEPS = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def _retune(sample):
    name = Path(sample.replace("\\", "/")).name
    return next((c for prefix, c in RETUNE.items() if name.startswith(prefix + "_")), 0)


_TAG = re.compile(r"<(groups|group|sample)\b([^>]*)>")
_ATTR = re.compile(r'(\w+)\s*=\s*"([^"]*)"')


def _decent(path):
    """A Decent Sampler preset (.dspreset) as SFZ regions, for plain sample maps: its
    effects and knobs are left out. Read tag by tag, not as XML, since the player accepts
    presets that XML doesn't. Its note names call middle C C3."""
    def db(text):
        return float(text[:-2]) if text.lower().endswith("db") else 20 * np.log10(float(text))

    def key(text):
        return int(text) if text.isdigit() else midi(text) + 12

    text = re.sub(r"<!--.*?-->", "", Path(path).read_text(encoding="utf8", errors="replace"), flags=re.S)
    level = {"groups": {}, "group": {}}
    regions = []
    for tag, attrs in _TAG.findall(text):
        a = dict(_ATTR.findall(attrs))
        if tag != "sample":
            level[tag] = a
            continue
        up = (level["groups"], level["group"], a)
        if not all(_NOTE.fullmatch(a[n]) or a[n].isdigit() for n in ("rootNote", "loNote", "hiNote")):
            continue  # a typo in the preset (Modern Acoustic Guitar has "D#")
        get = lambda name, default: next((x[name] for x in reversed(up) if name in x), default)
        regions.append({
            "sample": a["path"], "pitch_keycenter": key(a["rootNote"]),
            "lokey": key(a["loNote"]), "hikey": key(a["hiNote"]),
            "lovel": a.get("loVel", "0"), "hivel": a.get("hiVel", "127"),
            "tune": 100 * sum(float(x.get("tuning", 0)) for x in up),
            "volume": sum(db(x.get("volume", "0dB")) for x in up),
            "amp_veltrack": 100 * float(get("ampVelTrack", 1)), "ampeg_release": 0.4,
            "seq_position": get("seqPosition", "1")})
    takes = max(int(r["seq_position"]) for r in regions)
    for r in regions:
        if takes > 1:
            r["seq_length"] = takes
        else:
            del r["seq_position"]
    return regions


def midi(value) -> int:
    """A MIDI number from an int, '60', or a note name ('c4' = 60, 'F#2', 'Bb3')."""
    s = str(value).strip()
    if s.lstrip("-").isdigit():
        return int(s)
    m = _NOTE.fullmatch(s)
    if not m:
        raise ValueError(f"not a note: {value!r}")
    acc = {"#": 1, "b": -1}.get(m.group(2), 0)
    return 12 * (int(m.group(3)) + 1) + _STEPS[m.group(1).lower()] + acc


@lru_cache(maxsize=2048)
def _audio(path: Path):
    x, sr = sf.read(path, always_2d=True, dtype="float32")
    x = x if x.shape[1] == 2 else np.repeat(x, 2, axis=1)
    return x, sr


@lru_cache(maxsize=2048)
def _lead(path: Path):
    """Source frames of dead air before a struck or plucked recording speaks: up to 3 ms
    before it first comes within 20 dB of its attack's peak. VSCO's harp waits 4 to 72 ms,
    a different time for each string, so played from the top of the file an even
    line staggers."""
    x, sr = _audio(path)
    w = max(int(0.002 * sr), 1)
    head = np.abs(x[:int(0.6 * sr)]).max(axis=1) ** 2
    env = np.sqrt(np.convolve(head, np.ones(w) / w)[:len(head)])
    speaks = int(np.argmax(env > 0.1 * env[:int(0.4 * sr)].max()))
    return max(speaks - int(0.003 * sr), 0)


def _stretch(y, want, fade_s=0.6):
    """Hold a sustain past the end of its recording: after the attack, keep crossfading
    (equal power) into a later stretch of the same recording, from 30% to 75% of
    its length, until the note is `want` frames long. No new attack is heard; a slow
    swell or vibrato may repeat every few seconds."""
    a, b = int(0.30 * len(y)), int(0.75 * len(y))
    fade = min(int(fade_s * SR), (b - a) // 3)
    if fade < 64:
        return y
    t = np.linspace(0, np.pi / 2, fade, dtype=np.float32)[:, None]
    out = y[:b]
    while len(out) < want:
        seg = y[a:b]
        out = np.concatenate([out[:-fade], out[-fade:] * np.cos(t) + seg[:fade] * np.sin(t), seg[fade:]])
    return out[:want]


class Instrument:
    def __init__(self, sfz_path, extend=False, keyswitched=False, sample_dir=None, tight=False,
                 switch=None, layer=None):
        """`extend`: sustained patches hold any note length (see _stretch); off, a
        note stops where its recording does.
        `tight`: for struck and plucked instruments, skip the dead air before each
        attack (see _lead), so notes sound when they are asked to.
        `keyswitched`: keep regions that a keyswitch selects (sw_last). For a patch file
        that holds one articulation (Metal-GTX's Individual Patchs/*.sfz), every region
        carries the same keyswitch, so keeping them all plays that articulation.
        `switch`: keep only what this keyswitch (sw_last) selects, on the strings the map
        picks by itself (cc20 at 0, for Meta's guitars).
        `layer`: always play the recordings meant for this velocity, so the touch stays
        the same and a note's own velocity only sets its level.
        `sample_dir`: where sample paths are relative to, if not the .sfz's own folder
        (Metal-GTX's patches are written to be #included from Programs/)."""
        self.path = Path(sfz_path)
        self.extend = extend
        self.tight = tight
        self.layer = layer
        if self.path.suffix == ".dspreset":
            found = _decent(self.path)
        else:
            found = parse_regions(Preprocessor(self.path.parent).expand(self.path.name))
        root = Path(sample_dir) if sample_dir else self.path.parent
        self.regions, self.releases = [], []
        for r in found:
            trigger = r.get("trigger", "attack")
            if trigger not in ("attack", "release"):
                continue
            if switch is not None:
                if int(r.get("sw_last", -1)) != switch or int(r.get("locc20", 0)) > 0:
                    continue
            elif "sw_last" in r and not keyswitched:
                continue
            if "sample" not in r or r["sample"].startswith("*"):
                continue
            base = r.get("default_path", "").replace("\\", "/")
            r["_path"] = root / base / r["sample"].replace("\\", "/")
            key = r.get("key")
            r["_lo"] = midi(r.get("lokey", key if key is not None else 0))
            r["_hi"] = midi(r.get("hikey", key if key is not None else 127))
            # SFZ: with no pitch_keycenter (or key), the sample is taken to be C4 = 60.
            # Salamander's C4 regions rely on that; guessing lokey made them a semitone sharp.
            r["_center"] = midi(r.get("pitch_keycenter", key if key is not None else 60))
            r["_tune"] = float(r.get("tune", 0)) + _retune(r["sample"])
            r["_lovel"] = int(r.get("lovel", 0))
            r["_hivel"] = int(r.get("hivel", 127))
            (self.regions if trigger == "attack" else self.releases).append(r)
        self.takes = max((int(r.get("seq_length", 1)) for r in self.regions), default=1)
        self.trim = {}  # dB per (key, round robin), set by even()
        self._rr = 0

    @property
    def name(self):
        return self.path.stem

    @property
    def title(self):
        """What a score calls it: the library, then which of its instruments."""
        if self.path in TITLES:
            return TITLES[self.path]
        if VSCO not in self.path.parents:
            return self.path.stem
        word = re.sub(r"(Sus|Stac|Spic|Pizz|Trem|Vib|VB|Rolls)+$", "", self.path.stem).replace("FHorn", "French Horn").replace("VSUpright1", "Upright")
        return "VSCO 2 " + re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", word)

    @property
    def range(self):
        """The recorded keys; REACH more each side still play, repitched."""
        if not hasattr(self, "_range"):
            self._range = min(r["_lo"] for r in self.regions), max(r["_hi"] for r in self.regions)
        return self._range

    @property
    def velocity_layers(self):
        return len({(r["_lovel"], r["_hivel"]) for r in self.regions})

    def _pick(self, key, vel):
        vel = self.layer or vel
        lo, hi = self.range
        if hi < key <= hi + REACH or lo - REACH <= key < lo:
            key = min(max(key, lo), hi)  # just past the edge: stretch the edge sample
        hits = [r for r in self.regions
                if r["_lo"] <= key <= r["_hi"] and r["_lovel"] <= vel <= r["_hivel"]]
        if not hits:
            return None
        seq = [r for r in hits if "seq_length" in r]
        if seq:
            n = int(seq[0]["seq_length"])
            hits = [r for r in seq if int(r.get("seq_position", 1)) == self._rr % n + 1] or seq
        rand = [r for r in hits if "lorand" in r]
        if rand:
            x = random.random()
            hits = [r for r in rand if float(r["lorand"]) <= x < float(r.get("hirand", 1))] or rand
        return hits[0]

    def note(self, key, vel=80, dur=1.0, release=None):
        """One note as a stereo float32 array; silence if the key is out of range."""
        key = midi(key)
        vel = int(np.clip(vel, 1, 127))
        r = self._pick(key, vel)
        lo, hi = self.range
        trim = self.trim.get((min(max(key, lo), hi), self._rr % self.takes), 0.0)
        self._rr += 1
        if r is None:
            return np.zeros((int(dur * SR), 2), np.float32)
        x, sr = _audio(r["_path"])
        cents = 100 * (key - r["_center"]) + r["_tune"] + 100 * float(r.get("transpose", 0))
        step = (sr / SR) * 2 ** (cents / 1200)  # source frames per output frame
        rel = float(release if release is not None else r.get("ampeg_release", 0.3))
        # SFZ offset: start this many source frames into the sample (Metal-GTX's legato
        # patches skip the pick attack this way).
        start = int(float(r.get("offset", 0)))
        if self.tight:
            start = max(start, _lead(r["_path"]))
        start = min(start, len(x) - 2)
        have = int((len(x) - 1 - start) / step)
        want = int((dur + rel) * SR)
        pos = start + np.arange(min(want, have)) * step
        i = pos.astype(np.int64)
        frac = (pos - i)[:, None].astype(np.float32)
        y = x[i] * (1 - frac) + x[i + 1] * frac
        if want > have and self.extend:
            y = _stretch(y, want)
        n = len(y)
        # SFZ velocity curve: amp_veltrack=100 gives (vel/127)^2; 0 ignores velocity.
        track = float(r.get("amp_veltrack", 100)) / 100
        gain = 10 ** (float(r.get("volume", 0)) / 20) * (1 - track + track * (vel / 127) ** 2)
        gain *= 10 ** (trim / 20)
        env = np.ones(n, np.float32)
        cut = int(dur * SR)
        if cut < n:
            t = np.arange(n - cut) / SR
            env[cut:] = np.exp(-t * 6.9 / max(rel, 1e-3))  # -60 dB over the release
        att = int(max(float(r.get("ampeg_attack", 0)), 0.001 if self.tight else 0) * SR)
        if att > 1:
            env[:min(att, n)] *= np.linspace(0, 1, min(att, n), dtype=np.float32)
        fade = min(256, n)
        env[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        return (y * env[:, None] * gain).astype(np.float32)


    def even(self, vel=45, secs=1.0, slope=None):
        """Level this instrument from key to key, and return it. Some libraries jump by
        8 to 10 dB between neighbouring keys where one recording takes over from the
        next (VSCO's harp and Upright 1). Measured at `vel`: each recording's level,
        against a smooth curve through all of them, becomes a trim on its region. `slope`: a straight line of this many dB per key
        instead, for a library whose own curve is wrong (Modern Acoustic Guitar's top is
        20 dB below its bottom)."""
        lo, hi = self.range
        level = {}
        for key in range(lo, hi + 1):
            for take in range(self.takes):
                self._rr = take
                if self._pick(key, vel) is not None:
                    level[key, take] = 10 * np.log10(np.mean(self.note(key, vel, secs) ** 2) + 1e-12)
        self._rr = 0
        keys = np.array([k for k, _ in level])
        db = np.array(list(level.values()))
        if slope is None:
            smooth = np.polyval(np.polyfit(keys, db, 2), keys)
        else:
            smooth = np.median(db) + slope * (keys - np.median(keys))
        self.trim = dict(zip(level, (smooth - db).tolist()))
        return self

    def released(self, key, vel=80, held=1.0):
        """What is left when a key held for `held` seconds comes up: the strings' last
        ring as the damper lands, and the hammer falling back. Start it where the note
        ends. Quieter the longer the key was held (rt_decay, dB per second), since the
        string has died away by then. None if the instrument has no such recordings."""
        key, vel = midi(key), int(np.clip(vel, 1, 127))
        parts = []
        for r in self.releases:
            if not (r["_lo"] <= key <= r["_hi"] and r["_lovel"] <= vel <= r["_hivel"]):
                continue
            x, sr = _audio(r["_path"])
            track = float(r.get("pitch_keytrack", 100))  # 0: a noise, the same at any key
            cents = track * (key - r["_center"]) + r["_tune"]
            step = (sr / SR) * 2 ** (cents / 1200)
            pos = np.arange(int((len(x) - 1) / step)) * step
            i = pos.astype(np.int64)
            frac = (pos - i)[:, None].astype(np.float32)
            touch = float(r.get("amp_veltrack", 100)) / 100
            db = float(r.get("volume", 0)) - float(r.get("rt_decay", 0)) * held
            parts.append((x[i] * (1 - frac) + x[i + 1] * frac) * 10 ** (db / 20) * (1 - touch + touch * (vel / 127) ** 2))
        if not parts:
            return None
        out = np.zeros((max(len(y) for y in parts), 2), np.float32)
        for y in parts:
            out[:len(y)] += y
        return out


def vsco(name, extend=False, tight=False):
    return Instrument(VSCO / f"{name}.sfz", extend=extend, tight=tight)


def nylon(extend=False, tight=True):
    return Instrument(NYLON, extend=extend, tight=tight)


def fingerstyle(extend=False, tight=True):
    return Instrument(FINGERSTYLE, extend=extend, tight=tight, switch=25)


# Each steel-string at its softest usable touch: (its map, the velocity to play). Modern's
# softest layer is out of tune (its G string sags 25 cents flat), so it plays its middle one.
STEEL = {"crafter": (CRAFTER, 45), "mdm": (MDM, 12), "modern": (MODERN, 60)}


def steel(name, extend=False, tight=True):
    path, layer = STEEL[name]
    guitar = Instrument(path, extend=extend, tight=tight, layer=layer, keyswitched=True)
    guitar.slope = -0.15  # dB per key, for even(): about how the two well-recorded ones fall
    return guitar


def piano():
    return Instrument(SALAMANDER, tight=True)


class Timeline:
    """Place notes in seconds on a stereo buffer that grows as needed."""

    def __init__(self):
        self.buf = np.zeros((SR, 2), np.float32)

    def add(self, t, audio, gain=1.0, pan=0.0):
        start = int(t * SR)
        end = start + len(audio)
        if end > len(self.buf):
            self.buf = np.concatenate([self.buf, np.zeros((end - len(self.buf) + SR, 2), np.float32)])
        lr = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)], np.float32) * np.sqrt(2)
        self.buf[start:end] += audio * gain * lr

    def render(self, tail=0.5):
        nz = np.flatnonzero(np.abs(self.buf).max(axis=1) > 1e-5)
        end = (nz[-1] if len(nz) else 0) + int(tail * SR)
        return self.buf[:end]
