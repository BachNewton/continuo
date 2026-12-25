"""A short score: the shape of a piece before any instruments, as a MuseScore file Kyle edits by hand.

    melody       his tune, alone on the top staff
    right hand   what Claude adds: fills, moving lines, one side of an arpeggio
    left hand    voice 1  chords that move           voice 2  the bass
    strings      a plain tone that never dies away, on two staves: voice 1 and 2 of the upper are the violins and
                 the violas, of the lower the cellos and the basses
    drum         the heartbeat

    write(path, title, bpm, sharps, melody=, added=, chords=, bass=, violins=, violas=, cellos=, basses=, drum=, symbols=, sections=, pedal=)
    s = read(path)      the same parts back, whatever he changed: a deleted note is simply gone
    changes(old, new)   what differs, bar by bar

Kyle: a piano's chord "eventually rings out", while "the strings will continue to ring out, those voices
will still be heard". So the strings have
their own staves and tone, whatever the piano does.

A part is text, one line per bar of 4/4: `d5:2 e5:1 b4:1`, r a rest, + a chord, beats after the colon, `d5~` a note tied to the next.
Kyle leaves Claude notes in the score as staff text (Ctrl+T in MuseScore): `read` has them in `.words`, and
`changes` lists the new ones first.
`write` refuses to replace a file that exists: his edits live there. Each new state gets a new number.
Four bars to a line. Chord symbols are real ones, but silent.
"""
import json
import re
import sqlite3
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from fractions import Fraction as F
from pathlib import Path
from xml.sax.saxutils import escape

from . import short_font
from .muse import MUSESCORE, SOUNDS

DIV = 12
SHAPE = {F(4): ("whole", 0), F(3): ("half", 1), F(2): ("half", 0), F(3, 2): ("quarter", 1), F(1): ("quarter", 0),
         F(3, 4): ("eighth", 1), F(1, 2): ("eighth", 0), F(1, 4): ("16th", 0), F(1, 3): ("eighth", 0), F(2, 3): ("quarter", 0)}
BEATS = {"whole": F(4), "half": F(2), "quarter": F(1), "eighth": F(1, 2), "16th": F(1, 4), "32nd": F(1, 8)}
VOICES = {(0, 0): "added", (0, 1): "added", (1, 0): "chords", (1, 1): "bass"}  # the piano's, by staff and voice
HELD = "Clear"  # the strings' tone, a preset of short_font
# where MuseScore's faders start, in dB: Kyle's own balance for working by "trying to
# hear everything about equal so I can harmonize". Mixing comes later, and not in these files.
FADERS = {"melody": 0, "piano": 0, "strings": -0.7, "kick": 6.7}  # as he set them
CLEF = {"G": "<clef><sign>G</sign><line>2</line></clef>", "F": "<clef><sign>F</sign><line>4</line></clef>", "drum": "<clef><sign>percussion</sign></clef>"}
TEXTS = ("StaffText", "SystemText", "Expression", "RehearsalMark", "PlayTechAnnotation", "Sticking")
PARTS = ("melody", "added", "chords", "bass", "violins", "violas", "cellos", "basses", "drum")
STRINGS = {(0, 0): "violins", (0, 1): "violas", (1, 0): "cellos", (1, 1): "basses"}


@dataclass
class Short:
    title: str = ""
    bpm: float = 0
    bars: int = 0
    symbols: dict = field(default_factory=dict)  # beat: name
    pedal: set = field(default_factory=set)      # bars under a pedal mark
    words: list = field(default_factory=list)    # [(beat, staff, text)], Kyle's notes and the section names
    melody: list = field(default_factory=list)   # [(beat, note, beats)] and the same for the others
    added: list = field(default_factory=list)
    chords: list = field(default_factory=list)
    bass: list = field(default_factory=list)
    violins: list = field(default_factory=list)
    violas: list = field(default_factory=list)
    cellos: list = field(default_factory=list)
    basses: list = field(default_factory=list)
    held: list = field(default_factory=list)     # the one held staff of earlier files
    drum: list = field(default_factory=list)


def tokens(text):
    """[[(beat in the bar, [notes], beats)]], a list for each bar, rests as []."""
    out = []
    for i, row in enumerate(text.strip().splitlines(), 1):
        at, bar = F(0), []
        for token in row.split():
            keys, n = token.split(":")
            bar.append((at, [] if keys == "r" else keys.split("+"), F(n)))
            at += F(n)
        assert at == 4, f"bar {i} has {at} beats: {row}"
        out.append(bar)
    return out


# ---------------------------------------------------------------- writing
def _pieces(at, n):
    """A length as printable ones, tied; the first reaches the next beat."""
    out = []
    while n:
        if n in SHAPE:
            return out + [(at, n)]
        first = next(x for x in ((F(1) - at % 1) if at % 1 else F(2), F(1), F(1, 2), F(1, 4)) if x in SHAPE and x < n)
        out.append((at, first))
        at, n = at + first, n - first
    return out


def _note(key, n, voice, staff, tie, chord, drum, triplet):
    kind, dots = SHAPE[n]
    if key is None:
        what = "<rest/>"
    elif drum:
        what = "<unpitched><display-step>F</display-step><display-octave>4</display-octave></unpitched>"
    else:
        step, alter = key[0].upper(), key[1:-1].count("#") - key[1:-1].count("b")
        what = f"<pitch><step>{step}</step>{f'<alter>{alter}</alter>' if alter else ''}<octave>{key[-1]}</octave></pitch>"
    ties = "".join(f'<tie type="{t}"/>' for t in tie)
    notations = "".join(f'<tied type="{t}"/>' for t in tie) + (f'<tuplet type="{triplet}" bracket="no"/>' if triplet in ("start", "stop") else "")
    return (f"<note>{'<chord/>' if chord else ''}{what}<duration>{int(n * DIV)}</duration>{ties}"
            + ('<instrument id="P2-I36"/>' if drum else "") + f"<voice>{voice}</voice><type>{kind}</type>{'<dot/>' * dots}"
            + ("<time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification>" if triplet else "")
            + (f"<staff>{staff}</staff>" if staff else "") + (f"<notations>{notations}</notations>" if notations else "") + "</note>")


def _voice(bar, voice, staff, drum=False, before=()):
    """`before`: the notes tied over from the last bar."""
    out, came = [], set(before)
    for at, keys, n in bar:
        stay = {k[:-1] for k in keys if k.endswith("~")}
        keys = [k.rstrip("~") for k in keys]
        parts = _pieces(at, n)
        for i, (a, m) in enumerate(parts):
            tie = lambda k: [] if k is None else ["stop"] * (i > 0 or k in came) + ["start"] * (i < len(parts) - 1 or k in stay)
            third = {F(0): "start", F(1, 3): "mid", F(2, 3): "stop"}[a % 1] if m == F(1, 3) else None
            out += [_note(k, m, voice, staff, tie(k), j > 0, drum, third if j == 0 or not third else "mid") for j, k in enumerate(keys or [None])]
        came = stay
    return "".join(out)


KINDS = [("m7b5", "half-diminished", ()), ("maj9", "major-ninth", ()), ("maj7", "major-seventh", ()), ("m11", "minor-11th", ()), ("m9", "minor-ninth", ()),
         ("m7", "minor-seventh", ()), ("m6", "minor-sixth", ()), ("m", "minor", ()), ("+", "augmented", ()), ("dim7", "diminished-seventh", ()),
         ("9sus", "suspended-fourth", ((7, -1, "add"), (9, 0, "add"))), ("7sus", "suspended-fourth", ((7, -1, "add"),)), ("7b9", "dominant", ((9, -1, "add"),)),
         ("add9", "major", ((9, 0, "add"),)), ("69", "major-sixth", ((9, 0, "add"),)), ("13", "dominant-13th", ()), ("9", "dominant-ninth", ()), ("7", "dominant", ()), ("6", "major-sixth", ()), ("", "major", ())]


def _symbol(name):
    root, kind, bass = re.fullmatch(r"([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?", name).groups()
    _, value, degrees = next(k for k in KINDS if k[0] == kind)
    alter = lambda r: {"#": 1, "b": -1}.get(r[1:], 0)
    tag = lambda t, r: f"<{t}><{t}-step>{r[0]}</{t}-step>" + (f"<{t}-alter>{alter(r)}</{t}-alter>" if alter(r) else "") + f"</{t}>"
    more = "".join(f"<degree><degree-value>{v}</degree-value><degree-alter>{a}</degree-alter><degree-type>{t}</degree-type></degree>" for v, a, t in degrees)
    return f'<harmony>{tag("root", root)}<kind text="{escape(kind)}">{value}</kind>{tag("bass", bass) if bass else ""}{more}'


def musicxml(title, bpm, sharps, melody, added, chords, bass, violins, violas, cellos, basses, drum, symbols, sections, pedal):
    """`symbols`: one per bar, `|` where the chord changes on beat 3, `-` where it goes on. `sections`:
    {bar: words}. `pedal`: bars. `sharps`: the key's, or {bar: sharps} where it changes."""
    voices = {k: tokens(v) for k, v in dict(melody=melody, added=added, chords=chords, bass=bass, violins=violins, violas=violas, cellos=cellos, basses=basses, drum=drum).items()}
    names = symbols.split()
    count = len(names)
    assert all(len(v) == count for v in voices.values()), {k: len(v) for k, v in voices.items()}
    keys = sharps if isinstance(sharps, dict) else {1: sharps}
    tunes, piano, holds, beats = [], [], [], []
    back = f"<backup><duration>{4 * DIV}</duration></backup>"
    def voice(part, number, staff, i, drum=False):
        last = voices[part][i - 1][-1][1] if i else []
        return _voice(voices[part][i], number, staff, drum, {k[:-1] for k in last if k.endswith("~")})

    for i in range(count):
        bar = i + 1
        line = '<print new-system="yes"/>' if i and i % 4 == 0 else ""
        end = '<barline location="right"><bar-style>light-heavy</bar-style></barline>' if bar == count else ""
        opening = lambda staves, clefs: f"<attributes><divisions>{DIV}</divisions><key><fifths>{keys[1]}</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time>{staves}{clefs}</attributes>"
        head = ""
        if bar == 1:
            head = opening("", CLEF["G"])
            head += (f'<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>{bpm}</per-minute></metronome></direction-type>'
                     f'<sound tempo="{bpm}"/></direction>')
        key = f"<attributes><key><fifths>{keys[bar]}</fifths></key></attributes>" if bar in keys and bar > 1 else ""
        head += key
        if bar in sections:
            head += f'<direction placement="above"><direction-type><words font-weight="bold" font-size="13">{escape(sections[bar])}</words></direction-type></direction>'
        for h, name in enumerate(names[i].split("|") if names[i] != "-" else ()):
            head += _symbol(name) + (f"<offset>{h * 2 * DIV}</offset>" if h else "") + "</harmony>"
        tunes.append(f'<measure number="{bar}">{line}{head}{voice("melody", 1, None, i)}{end}</measure>')
        two = opening("<staves>2</staves>", CLEF["G"].replace("<clef>", '<clef number="1">') + CLEF["F"].replace("<clef>", '<clef number="2">')) if bar == 1 else key
        body = voice("added", 1, 1, i)
        mark = lambda kind: f'<direction placement="below"><direction-type><pedal type="{kind}" line="yes"/></direction-type><staff>2</staff></direction>'
        body += back + (mark("start") if bar in pedal else "") + voice("chords", 5, 2, i) + back + voice("bass", 6, 2, i)
        if bar in pedal:
            body += mark("stop")
        piano.append(f'<measure number="{bar}">{two}{body}{end}</measure>')
        four = two
        for part, number, staff in (("violins", 1, 1), ("violas", 2, 1), ("cellos", 5, 2), ("basses", 6, 2)):
            if number % 4 == 1 or any(keys for _, keys, _ in voices[part][i]):
                four += (back if number > 1 else "") + voice(part, number, staff, i)
        holds.append(f'<measure number="{bar}">{four}{end}</measure>')
        drums = opening("", CLEF["drum"]) if bar == 1 else ""
        beats.append(f'<measure number="{bar}">{drums}{voice("drum", 1, None, i, True)}{end}</measure>')
    return ('<?xml version="1.0" encoding="UTF-8"?><score-partwise version="4.0">'
            f"<work><work-title>{escape(title)}</work-title></work>"
            "<defaults><scaling><millimeters>5.3</millimeters><tenths>40</tenths></scaling><page-layout><page-height>1585</page-height><page-width>2241</page-width>"  # A4 on its side
            '<page-margins type="both"><left-margin>70</left-margin><right-margin>70</right-margin><top-margin>70</top-margin><bottom-margin>70</bottom-margin></page-margins></page-layout></defaults>'
            "<part-list>"
            '<score-part id="P4"><part-name>Melody</part-name><part-abbreviation>Mel.</part-abbreviation><score-instrument id="P4-I1"><instrument-name>Piano</instrument-name>'
            '<instrument-sound>keyboard.piano</instrument-sound></score-instrument><midi-instrument id="P4-I1"><midi-channel>3</midi-channel><midi-program>1</midi-program></midi-instrument></score-part>'
            '<score-part id="P1"><part-name>Piano</part-name><part-abbreviation>Pno.</part-abbreviation><score-instrument id="P1-I1"><instrument-name>Piano</instrument-name>'
            '<instrument-sound>keyboard.piano</instrument-sound></score-instrument><midi-instrument id="P1-I1"><midi-channel>1</midi-channel><midi-program>1</midi-program></midi-instrument></score-part>'
            '<score-part id="P3"><part-name>Strings</part-name><part-abbreviation>Str.</part-abbreviation><score-instrument id="P3-I1"><instrument-name>Sine Synthesizer</instrument-name>'
            '<instrument-sound>synth.tone.sine</instrument-sound></score-instrument><midi-instrument id="P3-I1"><midi-channel>2</midi-channel><midi-bank>1025</midi-bank><midi-program>81</midi-program></midi-instrument></score-part>'
            '<score-part id="P2"><part-name>Heartbeat</part-name><part-abbreviation>Hb.</part-abbreviation><score-instrument id="P2-I36"><instrument-name>Bass Drum</instrument-name>'
            '<instrument-sound>drum.group.set</instrument-sound></score-instrument><midi-instrument id="P2-I36"><midi-channel>10</midi-channel><midi-program>1</midi-program><midi-unpitched>37</midi-unpitched></midi-instrument></score-part>'
            f'</part-list><part id="P4">{"".join(tunes)}</part><part id="P1">{"".join(piano)}</part><part id="P3">{"".join(holds)}</part><part id="P2">{"".join(beats)}</part></score-partwise>')


def write(path, title, bpm, sharps, **parts):
    """The MuseScore file: chord symbols silent, the melody and the piano on Muse's Soft Piano, the strings and the kick on our own."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} may hold Kyle's edits: save under the next number")
    with tempfile.TemporaryDirectory() as d:
        xml, made = Path(d) / "short.musicxml", Path(d) / "made.mscz"
        xml.write_text(musicxml(title, bpm, sharps, **parts), encoding="utf8")
        subprocess.run([str(MUSESCORE), "-o", str(made), str(xml)], check=True, capture_output=True, timeout=300)
        with sqlite3.connect(f"file:{(SOUNDS / '.instruments').as_posix()}?mode=ro", uri=True) as db:
            number, name = db.execute("select id, name from instruments where path = ?", ("Muse Keys/Soft Piano",)).fetchone()
        sound = {"resourceMeta": {"id": str(number), "type": "muse_sampler_sound_pack", "vendor": "MuseSounds", "hasNativeEditorSupport": False,
                                  "attributes": {"museCategory": "Muse Keys", "musePack": "Muse Keys", "museName": name.strip(), "museUID": str(number)}}, "unitConfiguration": {}}
        path.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(made) as old, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as new:
            inside = next(n for n in old.namelist() if n.endswith(".mscx"))
            music = old.read(inside).decode("utf8")
            # As a synth, MuseScore stops every note at 95% of its length, so a long tie ends beats early. A string section holds.
            music = music.replace('<Instrument id="sine-synth">', '<Instrument id="strings">').replace("<instrumentId>synth.tone.sine<", "<instrumentId>strings.group<")
            parts = re.findall(r'<Part id="([^"]*)".*?<Instrument id="([^"]*)"', music, re.S)
            played = [(part, inst, *how) for (part, inst), how in zip(parts, ((sound, FADERS["melody"]), (sound, FADERS["piano"]),
                      (short_font.asked(HELD), FADERS["strings"]), (short_font.asked("Kick"), FADERS["kick"])), strict=True)]
            assert [p[1] for p in played[:3]] == ['piano', 'piano', 'strings'], parts
            for item in old.namelist():
                data = old.read(item)
                if item == inside:
                    data = re.sub(r"(<Harmony>)", r"\1<play>0</play>", music).replace("<name>sus4b7add9<", "<name>9sus<").replace("<name>sus4b7<", "<name>7sus<").encode("utf8")
                elif item == "audiosettings.json":
                    mixer = json.loads(data)
                    mixer["tracks"] = [t for t in mixer.get("tracks", []) if t.get("partId") not in [p[0] for p in played]] + [
                        {"partId": part, "instrumentId": inst, "in": asked, "out": {"auxSends": [], "balance": 0, "fxChain": {}, "volumeDb": db}, "soloMuteState": {"mute": False, "solo": False}} for part, inst, asked, db in played]
                    data = json.dumps(mixer).encode()
                new.writestr(item, data)


# ---------------------------------------------------------------- reading
def _name(note):
    step, pitch = int(note.findtext("tpc")) + 1, int(note.findtext("pitch"))
    alter = step // 7 - 2
    return "fcgdaeb"[step % 7] + ("#" * alter if alter > 0 else "b" * -alter) + str((pitch - alter) // 12 - 1)


def _chord_name(h):
    letters = lambda t: (lambda k: "FCGDAEB"[(k + 1) % 7] + ("#" * ((k + 1) // 7 - 2) if (k + 1) // 7 > 2 else "b" * (2 - (k + 1) // 7)))(int(t))
    info = h.find("harmonyInfo") if h.find("harmonyInfo") is not None else h
    bass = info.findtext("bass") or info.findtext("base")
    root = info.findtext("root")
    return (letters(root) if root else "") + (info.findtext("name") or "") + (f"/{letters(bass)}" if bass else "")


def read(path):
    with zipfile.ZipFile(path) as z:
        score = ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith(".mscx")))).find("Score")
    out, where = Short(), []
    for p in score.findall("Part"):
        kind = "drum" if p.find("Instrument/useDrumset") is not None else "strings" if re.search("sine|strings", p.findtext("Instrument/instrumentId") or "") else "piano"
        if kind == "strings" and len(p.findall("Staff")) == 1:
            kind = "held"
        if kind == "piano" and len(p.findall("Staff")) == 1:
            kind = "melody"
        where += [(kind, i) for i in range(len(p.findall("Staff")))]
    out.title = next((t.findtext("text") or "" for t in score.iter("Text") if t.findtext("style") == "title"), "")
    out.bpm = round(float(next(score.iter("Tempo")).findtext("tempo")) * 60, 2)
    for (kind, staff), body in zip(where, score.findall("Staff"), strict=True):
        at0, tied = F(0), {}
        for m, measure in enumerate(body.findall("Measure"), 1):
            size = 4 * F(measure.get("len") or "4/4")
            for v, voice in enumerate(measure.findall("voice")):
                part = VOICES.get((staff, v), "chords" if staff else "added") if kind == "piano" else STRINGS.get((staff, v), "cellos" if staff else "violins") if kind == "strings" else kind
                at, ratio = at0, F(1)
                for e in voice:
                    if e.tag == "Tuplet":
                        ratio = F(int(e.findtext("normalNotes")), int(e.findtext("actualNotes")))
                    elif e.tag == "endTuplet":
                        ratio = F(1)
                    elif e.tag == "location":
                        at += 4 * F(e.findtext("fractions"))
                    elif e.tag == "Harmony":
                        out.symbols[at] = _chord_name(e)
                    elif e.tag in TEXTS:
                        said = " ".join("".join(e.find("text").itertext()).split()) if e.find("text") is not None else ""
                        if said:
                            out.words.append((at, {"piano": ("right hand", "left hand"), "strings": ("upper strings", "lower strings")}.get(kind, (kind,) * 2)[staff], said))
                    elif e.tag == "Spanner" and e.get("type") == "Pedal" and e.find("next") is not None:
                        out.pedal.add(m)
                    elif e.tag in ("Chord", "Rest"):
                        grace = any(c.tag.startswith(("grace", "acciac", "appog")) for c in e)
                        length = e.findtext("durationType")
                        n = F(0) if grace else size if length == "measure" else BEATS[length] * (2 - F(1, 2 ** int(e.findtext("dots") or 0))) * ratio
                        if grace:
                            print(f"  bar {m}: a grace note, not read yet")
                            continue
                        for note in e.findall("Note"):
                            k = _name(note) if kind != "drum" else note.findtext("pitch")
                            row = tied.pop((part, k, at), None)
                            if row:
                                row[2] += n
                            else:
                                row = [at, k, n]
                                getattr(out, part).append(row)
                            if note.find("Spanner[@type='Tie']/next") is not None:
                                tied[part, k, at + n] = row
                        at += n
            at0 += size
        out.bars = max(out.bars, m)
    for part in PARTS:
        setattr(out, part, sorted(tuple(r) for r in getattr(out, part)))
    return out


def changes(old, new):
    """Lines of text: each bar and part that differs, what was there and what is there now."""
    known = [w[2] for w in old.words]
    out = [f"KYLE'S NOTE, bar {int(at // 4) + 1} beat {float(at % 4) + 1:g} ({staff}): {text}" for at, staff, text in new.words if text not in known]
    say = lambda rows: " ".join(f"{k}:{n}" for _, k, n in rows) or "nothing"
    for bar in range(1, max(old.bars, new.bars) + 1):
        here = lambda rows: [r for r in rows if (bar - 1) * 4 <= r[0] < bar * 4]
        for part in PARTS:
            a, b = here(getattr(old, part)), here(getattr(new, part))
            if a != b:
                out.append(f"bar {bar} {part}: {say(a)}  ->  {say(b)}")
        a, b = ([s.symbols[t] for t in sorted(s.symbols) if (bar - 1) * 4 <= t < bar * 4] for s in (old, new))
        if a != b:
            out.append(f"bar {bar} chord name: {' '.join(a) or 'none'}  ->  {' '.join(b) or 'none'}")
    if old.bpm != new.bpm:
        out.append(f"tempo: {old.bpm} -> {new.bpm}")
    return out
