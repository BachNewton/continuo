"""Read a MIDI file into notes, and summarize it: tracks, tempo, meter, and per-bar
pitch content per track, so the structure (sections, chords, arpeggio patterns) is
readable as text.

    python -m continuo.midi_read <file.mid> [first_bar last_bar]
"""
import sys
from collections import defaultdict

import mido

NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def note_name(n):
    return f"{NAMES[n % 12]}{n // 12 - 1}"


def read(path):
    mid = mido.MidiFile(path)
    tpb = mid.ticks_per_beat
    tempos, metas, tracks = [], [], []
    for ti, track in enumerate(mid.tracks):
        t, on, notes, name = 0, {}, [], ""
        for msg in track:
            t += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "set_tempo":
                tempos.append((t, mido.tempo2bpm(msg.tempo)))
            elif msg.type == "time_signature":
                metas.append((t, f"{msg.numerator}/{msg.denominator}"))
            elif msg.type == "note_on" and msg.velocity > 0:
                on[(msg.channel, msg.note)] = (t, msg.velocity)
            elif msg.type in ("note_off", "note_on"):
                k = (msg.channel, msg.note)
                if k in on:
                    s, v = on.pop(k)
                    notes.append((s / tpb, (t - s) / tpb, msg.note, v, msg.channel))
        if notes:
            tracks.append((ti, name, sorted(notes)))
    return tpb, sorted(tempos), sorted(metas), tracks


def summarize(path, first=None, last=None):
    tpb, tempos, metas, tracks = read(path)
    print("tempo:", ", ".join(f"{bpm:.1f} @beat {t / tpb:.0f}" for t, bpm in tempos[:6]))
    print("meter:", ", ".join(f"{m} @beat {t / tpb:.0f}" for t, m in metas[:6]))
    beats_per_bar = int(metas[0][1].split("/")[0]) if metas else 4
    for ti, name, notes in tracks:
        lo, hi = min(n[2] for n in notes), max(n[2] for n in notes)
        chans = sorted({n[4] for n in notes})
        print(f"\ntrack {ti} '{name}': {len(notes)} notes, {note_name(lo)}-{note_name(hi)}, channels {chans}")
        bars = defaultdict(list)
        for s, d, n, v, c in notes:
            bars[int(s // beats_per_bar) + 1].append(n)
        for b in sorted(bars):
            if (first and b < first) or (last and b > last):
                continue
            pcs = sorted({n % 12 for n in bars[b]})
            print(f"  bar {b:3d}: {len(bars[b]):3d} notes, pitch classes {' '.join(NAMES[p] for p in pcs)}")


if __name__ == "__main__":
    args = sys.argv[1:]
    summarize(args[0], *(int(a) for a in args[1:3]))
