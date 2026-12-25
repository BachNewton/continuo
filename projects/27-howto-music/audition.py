"""Kyle's dream melody on many instruments, each over the same eight bars (27 to 34) of the full arrangement. Kyle: "Give me
lots of different instruments. I want to hear a whole bunch, and I'll find it."

    .venv\\Scripts\\python projects\\27-howto-music\\audition.py            all of them
    .venv\\Scripts\\python projects\\27-howto-music\\audition.py horn cello  only these

The rest of the music is played once and kept. Each instrument is moved so that its notes speak on the beat (they start
speaking up to 0.15 s apart), and brought to the same loudness. Low ones play an octave below.
"""
import sys
from dataclasses import replace

import numpy as np
from scipy.signal import butter, sosfiltfilt

import cradle_orbit as co
import full_15a as f
from continuo import SR, hybrid, muse, muse_guitar
from continuo.audio_io import write_wav
from continuo.mix import lufs, match_lufs, pad_to
from continuo.sampler import midi
from continuo.score import RENDERS, by_staff
from cradle_orbit import Loop, around, closed, hall
from sketches import OUT

muse.BAND["horn"] = ("Horn in F", "treble", "Muse Brass/French Horn")
muse.BAND["cello"] = ("Violoncello", "bass", "Muse Strings/Cello Solo")
FIRST, LAST = 26, 34  # bars, from 0


def down(notes, octaves=1):
    return [replace(n, name=n.name[:-1] + str(int(n.name[-1]) - octaves)) for n in notes]


def vsco(notes, bpm, staff):
    p = Loop("", bpm=bpm)
    p.notes = [replace(n, staff=staff, vel=62) for n in notes]
    return by_staff(p.stems())[staff]


def tone(notes, partials, attack, fade, vibrato=0.0, glide=0.0):
    """Our own: sine partials (times the note, loudness, how fast each dies)."""
    size = round((max(n.at + n.secs for n in notes) + 4) * SR)
    out, t = np.zeros(size), np.arange(size) / SR
    if glide:  # one line that slides from note to note, its vibrato arriving late, never re-struck
        keys, near, amp = np.zeros(size), np.zeros(size), np.zeros(size)
        ns = sorted(notes, key=lambda n: n.at)
        for a, b in zip(ns, ns[1:] + [None]):
            i, end = round(a.at * SR), round((b.at if b else a.at + a.secs) * SR)
            end = min(end, round((a.at + max(a.secs, float(a.dur) * 60 / 64)) * SR))
            keys[i:] = midi(a.name)
            near[i:end] = np.clip((t[i:end] - a.at - 0.25) / 0.4, 0, 1)
            amp[i:end] = 1
            amp[max(end - round(0.03 * SR), i):end] = 0.35  # a breath, so repeated notes are heard
        from scipy.ndimage import gaussian_filter1d
        keys[:round(ns[0].at * SR)] = midi(ns[0].name)
        keys, near, amp = (gaussian_filter1d(q[::48], w) for q, w in ((keys, glide * 1000), (near, 60), (amp, attack * 1000)))
        keys, near, amp = (np.interp(np.arange(size), np.arange(len(q)) * 48, q) for q in (keys, near, amp))
        hz = 440 * 2 ** ((keys - 69 + vibrato * near * np.sin(2 * np.pi * 5.3 * t)) / 12)
        phase = 2 * np.pi * np.cumsum(hz) / SR
        out = amp * sum(g * np.sin(m * phase) for m, g, _ in partials)
    else:
        for n in notes:
            i, hz = round(n.at * SR), 440 * 2 ** ((midi(n.name) - 69) / 12)
            u = t[:size - i]
            held = np.clip(1 - (u - max(n.secs, 1.2)) / fade, 0, 1) ** 2
            out[i:] += held * np.minimum(1, u / attack) * n.vel / 64 * sum(g * np.sin(2 * np.pi * m * hz * u) * np.exp(-u / d) for m, g, d in partials)
    return np.stack([out, out], axis=1)


K = lambda folder, octaves=0: lambda ns, bpm: f.keys(down(ns, octaves) if octaves else ns, bpm, f"{folder}")
B = lambda staff, octaves=0: lambda ns, bpm: muse.ride(*(lambda flat: (muse.play(flat, bpm, "4/4", staff), flat, bpm))([replace(n, at=None, secs=None) for n in (down(ns, octaves) if octaves else ns)]))
G = lambda sound: lambda ns, bpm: muse_guitar.play([replace(n, at=None) for n in down(ns)], bpm, sound=sound)
V = lambda staff, octaves=0: lambda ns, bpm: vsco(down(ns, octaves) if octaves else ns, bpm, staff)
MANY = {
    "upright-piano": K("Upright Piano"), "grand-piano": K("Piano"), "dream-piano": K("Dream Piano"),
    "electric-piano-rhodes": K("Suitcase Piano"), "electric-piano-wurly": K("Wurly 200A"),
    "celesta": K("Celesta"), "harpsichord": K("Harpsichord"), "hammond-organ": K("Hammond Organ", 1),
    "violin": B("soloist"), "viola-octave-lower": B("solo", 1), "cello-octave-lower": B("cello", 1), "violin-section": B("vn"),
    "french-horn-octave-lower": B("horn", 1), "trumpet-octave-lower": B("high trumpet", 1), "flute": lambda ns, bpm: vsco([replace(n, secs=float(n.dur) * 60 / bpm - .05) for n in ns], bpm, "fl"),
    "nylon-guitar-octave-lower": G("Acoustic Nylon"), "electric-guitar-octave-lower": G("Electric LP - Clean"),
    "marimba-octave-lower": V("mar", 1), "glockenspiel": V("glock", 1),
    "synth-strings-lead": lambda ns, bpm: hybrid.voice([replace(n, at=None, secs=None) for n in ns], bpm, 0.35, width=0.3),
    "synth-theremin": lambda ns, bpm: tone(ns, [(1, 1, 0), (2, .12, 0), (3, .04, 0)], 0.03, 0.2, vibrato=0.28, glide=0.03),
    "synth-music-box": lambda ns, bpm: tone(ns, [(1, 1, 1.1), (2, .25, .7), (4.02, .22, .25), (6.9, .1, .08)], 0.002, 1.5),
    "synth-warm-bell-octave-lower": lambda ns, bpm: tone(down(ns), [(1, 1, 1.8), (2, .3, 1.2), (4, .3, .35), (10, .05, .05)], 0.004, 1.5),
}


def spoken(x, notes, octaves):
    """Seconds after its beat that each note, heard at its own pitch, reaches half its height: only notes that change pitch."""
    late, last = [], None
    for n in sorted(notes, key=lambda n: n.at):
        key = midi(n.name) - 12 * octaves
        if last is not None and key == last or n.dur < 1:
            last = key
            continue
        last, hz = key, 440 * 2 ** ((key - 69) / 12)
        a = round((n.at - 0.3) * SR)
        seg = x[max(a, 0):a + round(0.9 * SR)].mean(axis=1)
        y = sosfiltfilt(butter(2, [hz * .96, hz * 1.04], "bandpass", fs=SR, output="sos"), seg)
        e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, "same"))
        peak = e[round(.25 * SR):].max()
        late.append(np.argmax(e > peak / 2) / SR - 0.3 + max(-a, 0) / SR)
    return np.array(late)


def on_beat(x, notes, octaves):
    """`x` moved so that its notes speak on the beat; how far, in samples, and how far off each note still is."""
    k = round(float(np.median(spoken(x, notes, octaves))) * SR)
    x = x[k:] if k > 0 else np.pad(x, ((-k, 0), (0, 0)))
    return x, k, spoken(x, notes, octaves)


if __name__ == "__main__":
    s, p = f.compose()
    bpm, bar = p.bpm, 240 / p.bpm * SR
    co.BARS = s.bars + f.SPARE
    file = RENDERS / ".muse" / "full" / "audition-backing.npz"
    if not file.exists():
        wet = f.perform(s, p, singer="upright")
        np.savez(file, song=wet.pop("song").astype(np.float32), rest=sum(wet.values()).astype(np.float32))
    kept = np.load(file)
    song, rest = kept["song"].astype(float), kept["rest"].astype(float)
    size = len(rest)
    turn = np.clip(np.interp(np.arange(size) / bar, [f.DREAM[0], f.DREAM[0] + 1, f.DREAM[1] - 1, f.DREAM[1]], [0, 1, 1, 0]), 0, 1)[:, None]
    top = lambda x: np.percentile(co.loudness(x[a:b], 0.4), 90)
    a, b = (round((p.LEAD + q * 4 * 60 / bpm) * SR) for q in (FIRST, LAST))
    notes = around([n for n in p.notes if n.staff == "song"], bpm)
    for i, (name, play) in enumerate(MANY.items(), 1):
        if sys.argv[1:] and not any(w in name for w in sys.argv[1:]):
            continue
        try:
            x = np.asarray(play(notes, bpm), float)
            low = 1 if "lower" in name or "organ" in name else 0
            x, k, left = on_beat(x, notes, low)
            x = hall({"song": closed(x, bpm)})["song"][:size]
            x = pad_to(x, size) * 10 ** (f.IN_DREAM["song"] * turn / 20)
            # halfway between equal peaks and equal averages, so held notes don't drown struck ones
            x *= 10 ** (((top(song) - top(x)) + (lufs(song[a:b]) - lufs(x[a:b]))) / 40)
            y = match_lufs((rest + x)[a:b + SR], -20)
            y *= (np.minimum(1, np.arange(len(y)) / (0.05 * SR)) * np.minimum(1, np.arange(len(y))[::-1] / SR))[:, None]
            y *= min(1, 10 ** (-1 / 20) / abs(y).max())
            write_wav(RENDERS / OUT / f"dream-melody-{i:02d}-{name}.wav", y, norm=False)
            print(f"{i:02d} {name}: {len(y) / SR:.1f} s, {lufs(y):.1f} LUFS, peak {20 * np.log10(abs(y).max()):.1f}; moved {-k / SR * 1000:.0f} ms, "
                  f"notes now {np.percentile(left, 10) * 1000:.0f} to {np.percentile(left, 90) * 1000:.0f} ms from the beat; tune against the rest {lufs(x[a:b]) - lufs(rest[a:b]):.1f}", flush=True)
        except Exception as e:
            print(f"{i:02d} {name}: FAILED {type(e).__name__} {str(e)[:200]}", flush=True)
