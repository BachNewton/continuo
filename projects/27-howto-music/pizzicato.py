"""Kyle's 15a with the past plucked: pizzicato where 15a is bowed, blending into 15a's own
Muse Strings and synth as they cross, and coming back at the end so the loop joins. Two
versions, alike but for who plucks (PLAYERS):

    15a-kyle-pizzicato-cello   VSCO 2's cellos pluck every line, at the pitch written. They go no
                               lower than C2, so the basses' lower plucks sound an octave up
    15a-kyle-pizzicato-muse    Muse Strings pluck the violins and violas, VSCO 2 the cellos and basses

Piano, harp and every bowed or synth note are kyles_tune.py's. The plucks are written by hand
(PLUCKS), a line per bar, on the notes the strings hold there in 15a. Each section's held notes
swell in and out on their own (HELD): violas first, basses last, and the basses are first back.

    .venv\\Scripts\\python projects\\27-howto-music\\pizzicato.py [cello] [muse] [notes]

`notes` checks the plucks against 15a's chords and lists the recordings, without rendering.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from fractions import Fraction as F
from functools import lru_cache

import numpy as np

import continuo.score
import cradle_orbit as co
import kyles_tune as kt
from continuo import SR, muse
from continuo.audio_io import write_wav
from continuo.mix import _k_weight, lufs, match_lufs
from continuo.sampler import _audio, midi, vsco
from continuo.score import INSTRUMENTS, RENDERS, Timeline, save_solos
from cradle_orbit import BARS, STRINGS, from_quiet, hall, rest
from phrase import read
from sketches import OUT

PLAYERS = dict(
    cello=dict.fromkeys(STRINGS, "CelloEnsPizz"),
    muse=dict(vn="Muse vn", va="Muse va", vc="CelloEnsPizz", cb="ContrabassPizz"),
)
MUSE_SOFT = 68  # mp: Muse plays the same soft recordings from pp to mp, only louder, so further above its noise

# How much of 15a's bowed-and-synth sound each section has, bar by bar.
HELD = dict(
    va=[(1, 0), (8.5, 0), (12, 1), (26, 1), (30.5, 0), (33, 0)],
    vn=[(1, 0), (9.5, 0), (14.5, 1), (26.5, 1), (31, 0), (33, 0)],
    vc=[(1, 0), (10, 0), (14.5, 1), (25, 1), (29.5, 0), (33, 0)],
    cb=[(1, 0), (12.5, 0), (17.5, 1), (23.5, 1), (27, 0), (33, 0)],
)

# The cello's creeping line (D D# E Eb D C D) is the thread; the others answer it, each bar in
# its own way, on the left hand's own subdivision: triplets in bars 1-8 and 31-32, else eighths.
PLUCKS = dict(
    vn="""r:2 b3+d4:1 r:1
r:2 b3:1 r:1
r:3 b3:1
r:1 c4:1 r:2
r:2 b3:1/3 r:5/3
r:8/3 b3:1/3 r:1
r:1 c4:1 r:2
r:2 c4:1 r:1
r:2 b3+g4:1 r:1
r:2 b3:1 r:1
r:3 b3+g4:1
r:4
r:1 g4:1 r:2
""" + rest(13) + """
r:3/2 eb4:1/2 r:2
r:3 d4:1
r:1 d4+f#4:1 r:2
r:2 c#4:1 e4:1
r:7/3 c4:1/3 e4:1/3 r:1
r:1 c4+eb4:1 r:2""",
    va="""r:1 g3:1 r:2
r:2 g3:1 r:1
r:2 g3:1 r:1
r:1 g3:1 r:2
r:8/3 g3:1/3 r:1
r:7/3 g3:1/3 r:4/3
r:1 g3:1 r:2
r:2 f#3:1 r:1
r:3 g3:1
""" + rest(17) + """
r:3/2 c4:1/2 r:2
r:3/2 b3:1/2 r:2
r:1 b3:1 r:2
r:2 g3:1 r:1
r:2 g3:1/3 r:5/3
r:1 f#3:1 r:2""",
    vc="""d3:1 r:3
d#3:1 r:3
r:1 e3:1 r:2
eb3:1 r:2 eb3:1
d3:1 r:3
r:2 c3:1/3 r:5/3
r:2 d3:1 r:1
d3:1 r:3
r:1 d3:1 r:2
d#3:1 r:3
r:1 e3:1 r:2
r:2 f3:1 r:1
r:1 e3:1 r:2
""" + rest(12) + """
r:3/2 g3:1/2 r:2
r:1/2 g3:1/2 r:3
r:3/2 g3:1/2 r:2
r:2 g3:1 r:1
e3:1 r:3
r:1 d3:1 r:2
d3:1 r:3""",
    cb="""g1:1 r:3
r:4
g1:1 r:3
r:4
e1:1 r:3
a1:1 r:3
d2:1 r:3
r:3 d2:1
g1:1 r:3
r:4
g1:1 r:3
g1:1 r:3
c2:1 r:3
r:2 c2:1 r:1
b1:1 r:3
e2:1 r:3
c2:1 r:3
""" + rest(6) + """
d2:1 r:3
b1:1 r:3
c2:1 r:3
c2:1 r:3
d2:1 r:3
e2:1 r:3
a1:1 r:3
d2:1 r:3
r:3 d2:1""",
)
# how hard each bar is plucked: small swells, and softer as the held notes take over
FORCE = [42, 43, 42, 45, 42, 41, 43, 46, 44, 41, 41, 40, 38, 36, 35, 34, 33,
         0, 0, 0, 0, 0, 0, 34, 35, 37, 40, 40, 42, 44, 44, 46]

SPEAKS = 0.006   # seconds after the beat that a pluck reaches 10 dB under its peak: the piano's own delay
TOGETHER = 1.0   # dB that all the plucks go up, once each section strokes as loud as it was bowed
BOWED = [*range(0, 8), 30, 31]  # the bars (from 0) that 15a leaves to the bow, for setting levels


# ------------------------------------------------------------------ the recordings
def onset(x, sr, under=10):
    """Seconds until a pluck first comes within `under` dB of its attack's peak (5 ms power)."""
    w = int(0.005 * sr)
    head = (x[:int(0.35 * sr)] ** 2).mean(axis=1)
    power = np.convolve(head, np.ones(w) / w)[:len(head)]
    return int(np.argmax(power > power[:int(0.25 * sr)].max() * 10 ** (-under / 10))) / sr


def pitch(x, sr, key):
    """Cents from `key`, over the first four partials, each counted by its strength."""
    m = x[int(0.03 * sr):int(1.0 * sr)].mean(axis=1)
    size, f0 = 1 << 19, 440 * 2 ** ((key - 69) / 12)
    spec, f = np.abs(np.fft.rfft(m * np.hanning(len(m)), size)), np.fft.rfftfreq(size, 1 / sr)
    cents, weight = [], []
    for h in (1, 2, 3, 4):
        near = (f > f0 * h * 2 ** (-0.6 / 12)) & (f < f0 * h * 2 ** (0.6 / 12))
        i = np.argmax(spec[near])
        cents.append(1200 * np.log2(f[near][i] / (f0 * h)))
        weight.append(spec[near][i])
    middle = np.average(cents, weights=weight)
    return middle, float(np.sqrt(np.average((np.array(cents) - middle) ** 2, weights=weight)))


def recordings(patch):
    """(name, MIDI key, audio, sample rate) of a patch's softly played plucks."""
    if not patch.startswith("Muse"):
        for r in vsco(patch).regions:
            if r["_lovel"] == 0:
                yield r["_path"].stem, r["_center"], *_audio(r["_path"])
        return
    # Muse, asked for each note the section plucks, six times, three seconds apart
    staff = patch.split()[1]
    keys = sorted({k for _, ks, *_ in read(PLUCKS[staff]) for k in ([ks] if isinstance(ks, str) else ks)}, key=midi)
    notes = [continuo.score.Note(F(4 * i), k, MUSE_SOFT, F(1), F(1), staff, "pizz")
             for i, k in enumerate(k for k in keys for _ in range(6))]
    x = np.pad(muse.play(notes, 80, "4/4", staff), ((int(0.1 * SR), 4 * SR), (0, 0)))
    for i, n in enumerate(notes):  # each from 0.05 s before its beat: Muse can speak 30 ms early
        yield f"{n.name}-{i % 6 + 1}", midi(n.name), x[int((3 * i + 0.05) * SR):int((3 * i + 2.8) * SR)], SR


@lru_cache(None)
def takes(patch):
    """Those recordings, measured."""
    out = []
    for name, key, x, sr in recordings(patch):
        at, full = onset(x, sr), onset(x, sr, 3)
        cents, spread = pitch(x[int(at * sr):], sr, key)
        end = 20 * np.log10(np.sqrt(np.mean(x[-int(0.1 * sr):] ** 2)) / abs(x).max() + 1e-9)
        out.append(dict(patch=patch, name=name, x=x, sr=sr, key=key, cents=cents, spread=spread, rise=full - at, end=end))
    return out


def sounding(n, patch):
    """The key that plays a pluck: its own, or an octave up if the patch doesn't go that low."""
    key = midi(n.name)
    return key + 12 if not patch.startswith("Muse") and key < vsco(patch).range[0] else key


def cast(plucks, players):
    """A soft recording for every pluck: near its pitch, in tune with itself, together, quiet at
    the end, and not one that sounds at the same moment or was used in the last few notes."""
    out, used = {}, []
    for n in plucks:
        patch = players[n.staff]
        key = sounding(n, patch)
        if any(m.onset == n.onset and k == key for (m, k, _) in out.values()):
            print(f"left out: {n.staff} {n.name} at bar {float(n.onset) / 4 + 1:.2f}, already plucked")
            continue

        def cost(t):
            since = next((i for i, (on, name) in enumerate(reversed(used)) if name == (patch, t["name"])), 99)
            again = any(on == n.onset and name == (patch, t["name"]) for on, name in used)
            return (abs(t["key"] - key) + t["spread"] / 5 + t["rise"] / 0.03 + max(t["end"] + 50, 0) / 6
                    + max(6 - since, 0) + 20 * again)

        best = min((t for t in takes(patch) if abs(t["key"] - key) <= 3), key=cost)
        used.append((n.onset, (patch, best["name"])))
        out[n.onset, n.staff, n.name] = (n, key, best)
    return out


@lru_cache(None)
def pluck(patch, name, key):
    """One note, in tune, all at the same loudness (its first 0.4 s), and where its attack is."""
    t = next(t for t in takes(patch) if (t["name"], abs(t["key"] - key) <= 3) == (name, True))
    x, sr = t["x"], t["sr"]
    step = sr / SR * 2 ** ((100 * (key - t["key"]) - t["cents"]) / 1200)
    pos = np.arange(int((len(x) - 1) / step)) * step
    i = pos.astype(int)
    y = x[i] * (1 - (pos - i)[:, None]) + x[i + 1] * (pos - i)[:, None]
    at = int(onset(y, SR) * SR)
    skip = max(at - int(0.02 * SR), 0)  # keep 20 ms before the attack
    y, at = y[skip:].copy(), at - skip
    up, down = min(at, int(0.005 * SR)), int(0.3 * SR)  # its whole ring, eased out where the recording stops
    y[:up] *= np.linspace(0, 1, up)[:, None]
    y[-down:] *= np.cos(np.linspace(0, np.pi / 2, down))[:, None] ** 2
    k = _k_weight(y[at:at + int(0.4 * SR)], SR)
    return y / np.sqrt(np.mean(k ** 2)) * 0.05, at


# ------------------------------------------------------------------ the notes
def written(p):
    """The plucks as notes of the piece, their time and force set."""
    out = []
    for staff, text in PLUCKS.items():
        assert len(text.splitlines()) == BARS, (staff, len(text.splitlines()))
        for at, keys, n, *_ in read(text):
            vel = FORCE[int(at // 4)] - (0 if at % 4 == 0 else 3 if F(at).denominator == 1 else 5)
            for k in [keys] if isinstance(keys, str) else keys:
                out.append(continuo.score.Note(F(at), k, vel, F(n), F(n), staff, "pizz", p.when(at), float(n) * 60 / p.bpm))
    return sorted(out, key=lambda n: (n.onset, n.staff))


def check(p, plucks, players):
    for bar in range(BARS):
        now = [n for n in plucks if n.onset // 4 == bar]
        chord = {n.name for n in p.notes if n.staff in STRINGS and n.onset < bar * 4 + 4 and n.onset + n.dur > bar * 4}
        wrong = [n.name for n in now if not any(m.name == n.name and m.staff == n.staff and m.onset <= n.onset < m.onset + m.dur
                                              for m in p.notes)]
        print(f"{bar + 1:2}", " ".join(f"{n.staff}:{n.name}@{float(n.onset % 4) + 1:.2f}" for n in now).ljust(72),
              "missing", sorted(chord - {n.name for n in now}, key=midi) if now else "-", f"NOT ITS OWN {wrong}" if wrong else "")
    for n, key, t in cast(plucks, players).values():
        print(f"{float(n.onset) / 4 + 1:5.2f} {n.staff} {n.name:4} plays {key} from {t['patch'] + ' ' + t['name']} ({key - t['key']:+d}), "
              f"{t['cents']:+.0f}c spread {t['spread']:.0f} rise {1000 * t['rise']:.0f} ms end {t['end']:.0f}")


# ------------------------------------------------------------------ the sound
def strokes(x, onsets, bpm):
    """The mean loudness of the 0.4 s after each stroke, K-weighted, in dB."""
    k = np.mean(_k_weight(x, SR) ** 2, axis=1)
    at = [int((co.Loop.LEAD + b * 60 / bpm) * SR) for b in sorted({float(b) for b in onsets})]
    return 10 * np.log10(np.mean([k[a:a + int(0.4 * SR)].mean() for a in at]))


def tops(x):
    """The loudest 0.4 s of each of those bars, averaged the same way."""
    k, bar, w = np.mean(_k_weight(x, SR) ** 2, axis=1), len(x) // BARS, int(0.4 * SR)
    c = np.concatenate([[0], np.cumsum(k)])
    return 10 * np.log10(np.mean([(c[b * bar + w:(b + 1) * bar] - c[b * bar:(b + 1) * bar - w]).max() / w for b in BOWED]))


def bowed(x):
    """The loudness of 15a's strings over the bars they were bowed alone."""
    k, bar = np.mean(_k_weight(x, SR) ** 2, axis=1), len(x) // BARS
    return 10 * np.log10(np.mean([k[b * bar:(b + 1) * bar].mean() for b in BOWED]))


def play(plucks, sections, bpm, players):
    """The plucked sections, spread a little from left to right, each one's strokes as loud as it
    was bowed, and then all of them moved by TOGETHER. The same in every version."""
    out, chosen = {}, cast(plucks, players)
    for staff in STRINGS:
        tl, mine = Timeline(), [n for n in plucks if (n.onset, n.staff, n.name) in chosen and n.staff == staff]
        whole = co.around(mine, bpm)
        for n in whole:
            if n.at < 0.1:  # 11 s before the loop starts: long gone
                continue
            _, key, t = chosen[(n.onset - co.BEFORE) % (BARS * 4), staff, n.name]
            y, at = pluck(t["patch"], t["name"], key)
            if players[staff] == "ContrabassPizz":  # it rings 3 s and more, into the next chord: damped by the next pluck
                after = min((m.at for m in whole if m.at > n.at + 0.1), default=1e9) - n.at
                y = y * np.cos(np.clip((np.arange(len(y)) - at) / SR - after, 0, 0.5) * np.pi)[:, None] ** 2
            tl.add(n.at + SPEAKS - at / SR, y * (n.vel / 44) ** 2)
        x = co.closed(tl.render(tail=4), bpm)
        sides = np.sqrt(np.mean(x ** 2, axis=0))  # the recordings lean to where that section sat: centre them first
        seat = (0.5 * INSTRUMENTS[staff].pan + 1) * np.pi / 4
        x = x / sides * [np.cos(seat), np.sin(seat)]
        out[staff] = x * 10 ** ((bowed(sum(sections[staff])) - strokes(x, [n.onset for n in mine if n.onset // 4 in BOWED], bpm)) / 20)
    out = {st: x * 10 ** (TOGETHER / 20) for st, x in out.items()}
    gap = tops(sum(out.values())) - bowed(sum(a + b for a, b in sections.values()))
    print(f"loudest 0.4 s of a plucked bar: {gap:+.1f} dB against 15a's bowed strings")
    return out


def crossed(sections, bpm):
    """15a's strings and synth, each section heard only as far as HELD says."""
    out = {}
    for st, (a, b) in sections.items():
        t = np.arange(len(a)) / SR - co.Loop.LEAD
        g = np.sin(co.curve(HELD[st], t, BARS * 240 / bpm) * np.pi / 2)[:, None]
        out[st] = a * g, b * g
    return out


def notated(p, plucks, mark):
    """The score: plucks marked pizz., and the held notes from where they begin to be heard."""
    held = []
    for n in p.notes:
        if n.staff not in STRINGS:
            held.append(n)
            continue
        points = HELD[n.staff]
        a, b = (F(int(points[1][0])) * 4, F(int(np.ceil(points[4][0])) - 1) * 4)  # whole bars
        start, end = max(n.onset, a), min(n.onset + n.dur, b)
        if start < end:
            held.append(replace(n, onset=start, dur=end - start, hold=end - start, at=p.when(start),
                                secs=float(end - start) * 60 / p.bpm))
    p.notes = held + plucks
    marks = []
    for st in STRINGS:
        mine = [n.onset for n in plucks if n.staff == st]
        first = min(n.onset for n in held if n.staff == st)
        marks += [(st, min(mine), mark), (st, first, "arco, swelling in"), (st, min(b for b in mine if b >= 80), mark)]
    plain = p.musicxml

    def musicxml():  # the words go inside the bars: the export drops them from a staff in two voices
        from music21 import expressions, stream
        score = plain()
        by_name = {part.partName: part for part in score.parts}
        for st, onset, text in marks:
            words = expressions.TextExpression(text)
            words.placement, words.style.fontStyle = "above", "italic"
            bar = by_name[INSTRUMENTS[st].label].getElementsByClass(stream.Measure)[int(onset // 4)]
            bar.insert(onset % 4, words)
        return score

    p.musicxml = musicxml


def main(version):
    NAME, players = f"15a-kyle-pizzicato-{version}", PLAYERS[version]
    co.ThreadPoolExecutor = continuo.score.ThreadPoolExecutor = lambda n: ThreadPoolExecutor(min(n, 3))
    p = kt.compose()
    plucks = written(p)
    if "notes" in sys.argv:
        return check(p, plucks, players)
    stems, sections = co.perform(p, co.A)
    stems["harp"] = stems["harp"] * 10 ** (kt.HARP / 20)
    held, plucked = crossed(sections, p.bpm), play(plucks, sections, p.bpm, players)
    solos = from_quiet(hall(stems | {st: sum(held[st]) + plucked[st] for st in STRINGS}))
    x = match_lufs(sum(solos.values()), -20)
    write_wav(RENDERS / OUT / f"{NAME}.wav", x, norm=False)
    high = {st: np.concatenate([plucked[st][:int(31.5 * SR)], np.zeros((12 * SR, 2))]) for st in ("vn", "va")}
    high = sum(hall(high).values())[:int(31.5 * SR)]  # bars 1-8, up to the next pluck
    high[-SR:] *= np.linspace(1, 0, SR)[:, None]
    write_wav(RENDERS / OUT / f"pizz-{version}-high.wav", match_lufs(high, -23), norm=False)
    k = 10 * SR
    write_wav(RENDERS / OUT / f"{NAME}-join.wav", np.concatenate([x[-k:], x[:k]]), norm=False)
    save_solos(f"{OUT}/{NAME}", solos)
    before = sum(a + b for a, b in sections.values())
    now = {st: (plucked[st], sum(held[st])) for st in STRINGS}  # the report's "synth over strings": held over plucked
    co.report(NAME, x, stems, now, p)
    bar = len(before) // BARS
    by_bar = lambda y: [co.level(y[b * bar:(b + 1) * bar]) for b in range(BARS)]
    after = sum(a + b for a, b in now.values())
    print("  strings against 15a's, dB a bar:", *(f"{b - a:+.0f}" for a, b in zip(by_bar(before), by_bar(after))))
    print(f"  strings over piano, LUFS: 15a {lufs(before) - lufs(stems['piano']):+.1f}, here {lufs(after) - lufs(stems['piano']):+.1f}; "
          f"harp over piano {lufs(stems['harp']) - lufs(stems['piano']):+.1f}")
    p.title = "The long way round (Kyle's melody, pizzicato)"
    p.played |= {st: list(dict.fromkeys(["Muse Strings" if "Muse" in players[st] else f"{vsco(players[st]).title} pizzicato", "Muse Strings", "synth"])) for st in STRINGS}
    notated(p, plucks, "pizz. (cello)" if version == "cello" else "pizz.")
    p.save_score(f"{OUT}/{NAME}")
    return stems, sections, held, plucked, solos


if __name__ == "__main__":
    for version in [v for v in PLAYERS if v in sys.argv] or PLAYERS:
        main(version)
