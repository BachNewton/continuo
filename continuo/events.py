"""Read Composer's "events" scores (the Novelty-World repo, src/projects/composer).

A piece there is raw MIDI events written as numbers: 480 ticks to the quarter, note
lines `tick length pitch velocity`, `tempo <tick> <bpm>` (the tempo from that tick),
`glide <tick> <bpm>` (arrives at that tempo by that tick, evenly per beat from the
previous point), and `pedal <tick> <length>` (above the tracks for all of them, under
a `track <role> <name>` line for that track). Composer keeps the text inside a
TypeScript template string; read() takes either the bare text or the .ts file.

    piece = read(Path("rachmaninoff-river-under-ice.ts"))
    piece.time(7680)          # seconds at a tick, through every tempo change and glide
    piece.sounding(track, n)  # how long a note rings, with its track's sustain pedal
"""
import math
from dataclasses import dataclass, field
from pathlib import Path

TICKS = 480


@dataclass
class Event:
    tick: int
    length: int
    pitch: int
    velocity: int


@dataclass
class Track:
    role: str
    name: str
    notes: list[Event] = field(default_factory=list)
    pedal: list[tuple[int, int]] = field(default_factory=list)  # (start, end) in ticks


@dataclass
class Piece:
    header: dict
    tempo: list[tuple[int, float, bool]]  # (tick, bpm, glide)
    pedal: list[tuple[int, int]]
    tracks: list[Track]

    @property
    def bpm(self):
        return float(self.header["bpm"])

    def time(self, tick):
        """Seconds from the start to `tick`. Between two points the tempo holds, or, if
        the later one glides, moves evenly per beat; there 60/bpm integrates to a log."""
        t, points = 0.0, self.tempo
        for (t0, b0, _), (t1, b1, glide) in zip(points, points[1:] + [(math.inf, 0, False)]):
            if tick <= t0:
                break
            end = min(tick, t1)
            beats = (end - t0) / TICKS
            if glide and math.inf > t1 > t0:
                slope = (b1 - b0) / ((t1 - t0) / TICKS)  # bpm per beat
                b_end = b0 + slope * beats
                t += 60 * beats / b0 if abs(slope) < 1e-9 else 60 / slope * math.log(b_end / b0)
            else:
                t += 60 * beats / b0
        return t

    def bpm_at(self, tick):
        """The tempo in force at `tick` (mid-glide included)."""
        points = self.tempo
        for (t0, b0, _), (t1, b1, glide) in zip(points, points[1:] + [(math.inf, 0, False)]):
            if t0 <= tick < t1:
                return b0 + (b1 - b0) * (tick - t0) / (t1 - t0) if glide and t1 != math.inf else b0
        return points[-1][1]

    def release(self, track, note):
        """The tick a note stops sounding: its own end, or the end of a pedal that is
        down when the key is let go. A pedal change lifts the dampers, so pedals
        don't chain."""
        end = note.tick + note.length
        for a, b in track.pedal + self.pedal:
            if a <= end < b:
                return b
        return end

    def sounding(self, track, note):
        """Seconds the note sounds for, pedal included."""
        return self.time(self.release(track, note)) - self.time(note.tick)


def read(source):
    """A Piece from events text, or from a Composer .ts file holding it."""
    text = source.read_text(encoding="utf8") if isinstance(source, Path) else source
    if "`" in text:
        text = text.split("`")[1]
    header, tempo, pedal, tracks = {}, [], [], []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word, *rest = line.split()
        if word == "track":
            tracks.append(Track(rest[0], rest[1]))
        elif word in ("tempo", "glide"):
            tempo.append((int(rest[0]), float(rest[1]), word == "glide"))
        elif word == "pedal":
            span = (int(rest[0]), int(rest[0]) + int(rest[1]))
            (tracks[-1].pedal if tracks else pedal).append(span)
        elif ":" in line:
            k, v = line.split(":", 1)
            header[k.strip()] = v.strip()
        else:
            tick, length, pitch, velocity = map(int, line.split())
            tracks[-1].notes.append(Event(tick, length, pitch, velocity))
    tempo = [(0, float(header["bpm"]), False)] + sorted(tempo, key=lambda p: p[0])
    return Piece(header, tempo, pedal, tracks)
