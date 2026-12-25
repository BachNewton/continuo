"""Score: a desktop window that shows the music Claude is writing, live, as sheet music
or as a piano roll. The button at the top right switches between them, mid-play too.

Every time a piece is saved (continuo.score.Piece.save writes renders/scores/*.musicxml
and the matching WAV) the window redraws within half a second and jumps to that score.
While something plays it stays where it is: a new score only joins the list, and a new
version of the score on show is drawn when the sound stops.
The folder "Short scores for Kyle" always comes first, in the order of its numbers.
The list on the left has a folder per project, and inside it a folder per piece with
several versions (arrive2-falling, arrive2-lament), newest first. The folder of the
score on show opens by itself. Drag the list's right edge to make it wider or narrower.
Open folders, the width and the view are remembered in renders/scores/_view.json.
Each staff is named twice: the instrument as sheet music prints it, and in small type
under it the sound that played it (Violins / Cathedral Strings).

    zoom   Ctrl + mouse wheel, Ctrl +/-, or the - + buttons at the top right
    play   click any note (or rest) to play the render from there; the notes light
           up as they sound. Space or Esc stops, as does clicking empty paper.
    solo   click an instrument's name to hear that part alone, as loud as it is in the
           mix; again for everyone (or Esc, once stopped). While something plays, it carries on from
           the same place. Needs renders/<project>/<name>.parts/ (from Piece.save).

The piano roll (roll.js) fills the window: a keyboard along the bottom, and every
instrument's notes falling onto it as bars, a colour for each. The piece's name at the
top left opens the list. Zoom, play and solo work as above, and also:

    space  plays from where the roll is, or stops there
    wheel  moves through the piece
    hover  a note to see whose it is, in the names along the top

Its notes are the score's (roll_of), on the same clock as the sheet music, so a note
lasts as long as it's written.

The sound is the piece's own render (renders/<project>/<name>.wav), started at the
clicked note's time from Verovio's timemap, which uses the score's tempo. A score with
a timing sidecar (<name>.timing.json: [[beat, seconds], ...], from Piece.save) is a
performance with rubato: the timemap is redrawn to its times (follow()).

"To listen", at the top of the list, is what Claude has made that Kyle hasn't answered (listen.js,
continuo/listening.py): each clip plays there and has a place for his note, and leaves once he sends
one or presses Done. New clips come in when he presses Refresh, never by themselves. Space stops and goes on; click a clip's line to jump.

Rendering: Verovio (MusicXML to SVG) in Python; the window is pywebview (Edge
WebView2). A full score is some 30,000 shapes, far too many to repaint for every note,
so the music is never touched once drawn: lit notes are copies on a clear layer over
each page, and pages out of sight aren't drawn. Playback: winsound, from a temporary WAV cut at the start point. Kyle opens
it with Score.lnk in the repo root (make_shortcut.ps1).
"""
import io
import json
import re
import sys
import tempfile
import threading
import time
import wave
import winsound
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import soundfile as sf
import verovio
import webview

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from continuo import listening  # noqa: E402

RENDERS = ROOT / "renders"
SCORES = RENDERS / "scores"
VIEW = SCORES / "_view.json"
FIRST = "Short scores for Kyle__"  # projects/27-howto-music/short_play.py fills it
PLAY_FILE = Path(tempfile.gettempdir()) / "continuo-score-play.wav"

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
  body { margin: 0; display: flex; height: 100vh; font: 14px system-ui, sans-serif;
         background: #1b1c1f; color: #d8d6d0; }
  #list { width: 260px; flex: none; overflow-y: auto; background: #141518; user-select: none; }
  #list .row { display: flex; gap: 8px; align-items: baseline; padding: 6px 10px; cursor: pointer; }
  #list .row span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  #list .row small { opacity: .5; font-size: 11px; white-space: nowrap; }
  #list .row:hover { background: #24262c; }
  #list .row.on { background: #3a3d46; color: #fff; }
  #list .folder::before { content: "\\25B8"; width: 10px; opacity: .6; }
  #list .folder.open::before { content: "\\25BE"; }
  #list .project { font-weight: 600; border-top: 1px solid #23252a; }
  #edge { width: 7px; flex: none; cursor: col-resize; background: #1f2125; }
  #edge:hover, #edge.drag { background: #4a5060; }
  #main { flex: 1; min-width: 0; overflow-y: auto; overflow-x: hidden; padding: 16px 24px;
          scrollbar-gutter: stable; will-change: scroll-position; }  /* its own layer: scrolling only moves it */
  #zoom { position: fixed; top: 10px; right: 18px; display: flex; gap: 6px; z-index: 2; }
  #zoom button { width: 30px; height: 30px; border-radius: 6px; border: 1px solid #3a3d46;
                 background: #24262c; color: #e8e5de; font-size: 18px; cursor: pointer; }
  #zoom #other { width: auto; padding: 0 12px; font: inherit; }
  #zoom button:hover { background: #3a3d46; }
  /* Verovio draws in currentColor: light ink on the dark page */
  .page { position: relative; margin-bottom: 12px; content-visibility: auto; }
  .page > svg { display: block; position: absolute; inset: 0; z-index: 0; }
  .page svg { color: #e8e5de; }
  .page .label .rend, .page .labelAbbr .rend { color: #8d8f96; }
  #main svg .part { cursor: pointer; pointer-events: bounding-box; }
  #main svg .part:hover { color: #9fc4ff; }
  #main.solo .staff:not(.mine), #main.solo .part:not(.mine), #main.solo .part:not(.mine) .rend { color: #5b5d63; }
  #main.solo .part.mine, #main.solo .part.mine .rend { color: #f0b54a; }
  .page > svg.lights { z-index: 1; pointer-events: none; will-change: transform; }
  #main svg :not([fill="none"]) { fill: currentColor; }  /* noteheads default to black */
  #main svg g.note, #main svg g.rest, #main svg g.chord { cursor: pointer; }
  .lights .hover { color: #9fc4ff; }
  .lights .playing { color: #f0b54a; }
  /* The roll lies over the sheet music, which keeps its size and place underneath */
  #roll { display: none; position: fixed; inset: 0; z-index: 3; flex-direction: column; background: #1b1c1f; }
  .rolling #roll { display: flex; }
  .rolling #zoom { z-index: 5; }
  .rolling.listing #list, .rolling.listing #edge { position: relative; z-index: 4; }
  #bar { display: flex; gap: 14px; align-items: center; min-height: 50px; padding: 0 230px 0 10px; background: #141518; }
  #roll canvas { flex: 1; min-height: 0; width: 100%; display: block; }
  #bar button { border: 0; background: none; color: inherit; font: inherit; cursor: pointer;
                padding: 4px 8px; border-radius: 6px; white-space: nowrap; }
  #bar button:not(:disabled):hover { background: #24262c; }
  #bar button:disabled { cursor: default; }
  #piece { font-weight: 600 !important; }
  #players { display: flex; flex-wrap: wrap; }
  #players i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 6px; }
  #players .dim { opacity: .4; }
  #players .mine, #players .under { background: #3a3d46 !important; color: #fff; opacity: 1; }
  #list .hear { font-weight: 600; padding: 10px; border-bottom: 1px solid #23252a; }
  #list .hear.some small { opacity: 1; background: #f0b54a; color: #1b1c1f; border-radius: 9px; padding: 1px 8px; font-weight: 700; }
  #listen { display: none; flex: 1; min-width: 0; overflow-y: auto; padding: 8px 24px 60px; }
  .hearing #listen { display: block; }
  .hearing #main, .hearing #roll, .hearing #zoom { display: none; }
  #listen .sheet { max-width: 860px; margin: 0 auto; }
  #listen h2 { font-size: 19px; margin: 30px 0 2px; }
  #listen .ask { margin: 0 0 12px; color: #f0b54a; }
  #listen .none { opacity: .5; margin-top: 40vh; text-align: center; }
  #listen .clip { display: flex; gap: 12px; padding: 10px 12px; margin-bottom: 8px; border-radius: 8px; background: #212328; }
  #listen .clip.on { background: #2c2f37; }
  #listen button { border: 1px solid #3a3d46; background: #24262c; color: #e8e5de; border-radius: 6px; font: inherit; cursor: pointer; }
  #listen button:hover { background: #3a3d46; }
  #listen .go { width: 38px; height: 38px; flex: none; font-size: 15px; }
  #listen .on .go { color: #f0b54a; }
  #listen .body { flex: 1; min-width: 0; }
  #listen .head { display: flex; gap: 10px; align-items: baseline; }
  #listen .head b { white-space: nowrap; }
  #listen .head span { flex: 1; opacity: .75; }
  #listen .head small { opacity: .5; }
  #listen .head a { color: #9fc4ff; cursor: pointer; white-space: nowrap; }
  #listen .line { height: 4px; margin: 4px 0; padding: 5px 0; background: #3a3d46; background-clip: content-box; cursor: pointer; }
  #listen .line i { display: block; height: 4px; width: 0; background: #f0b54a; }
  #listen .say { display: flex; gap: 8px; align-items: flex-start; }
  #listen textarea { flex: 1; resize: none; overflow: hidden; border: 1px solid #33363e; border-radius: 6px; background: #191a1d;
                     color: inherit; font: inherit; padding: 5px 8px; }
  #listen .say button { padding: 5px 14px; }
  #listen .told { opacity: .8; font-style: italic; }
  #listen .fresh { position: sticky; top: 4px; float: right; padding: 6px 14px; z-index: 1; }
  #listen .past { margin-top: 30px; border: 0; background: none; opacity: .7; }
  #empty { opacity: .5; margin-top: 40vh; text-align: center; }
</style></head><body>
<div id="list"></div><div id="edge"></div>
<div id="main"><div id="empty">No scores yet. They appear here as Claude writes them.</div></div>
<div id="listen"></div>
<div id="roll"><div id="bar"><button id="piece" onclick="listing()" title="Choose a piece"></button>
<div id="players"></div></div><canvas></canvas></div>
<div id="zoom"><button id="other" onclick="setView(!roll.shown()); saveView()">Piano roll</button>
<button onclick="zoom(-1)" title="Zoom out (Ctrl -)">&minus;</button>
<button onclick="zoom(1)" title="Zoom in (Ctrl +)">+</button></div>
<script>
  let timemap = [], timers = [];
  let scores = [], current = null, open = new Set();
  const main = () => document.getElementById('main');
  const list = () => document.getElementById('list');

  function row(text, note, depth, cls, onclick) {
    const d = document.createElement('div');
    d.className = 'row ' + cls;
    d.style.paddingLeft = 10 + depth * 16 + (cls.includes('folder') ? 0 : 18) + 'px';  // past the arrow
    d.title = text;
    const name = document.createElement('span'), small = document.createElement('small');
    name.textContent = text; small.textContent = note;
    d.append(name, small);
    d.onclick = onclick;
    list().appendChild(d);
  }

  function folder(id, text, count, depth, cls) {
    row(text, count, depth, 'folder ' + cls + (open.has(id) ? ' open' : ''), () => {
      open.has(id) ? open.delete(id) : open.add(id);
      drawList(); saveView();
    });
    return open.has(id);
  }

  function groupBy(items, key) {
    const groups = new Map();
    for (const it of items) groups.set(it[key], [...(groups.get(it[key]) || []), it]);
    return groups;
  }

  function drawList() {
    const y = list().scrollTop;
    list().innerHTML = '';
    const waiting = heard.groups.reduce((n, g) => n + g.clips.length, 0);
    row('To listen', waiting || '', 0, 'folder hear' + (waiting ? ' some' : '') + (hearing() ? ' on' : ''), () => { listing(false); setHearing(true); });
    const file = (s, depth) => row(s.label, s.when, depth, s.name === current && !hearing() ? 'on' : '',
                                   () => { listing(false); if (hearing()) setHearing(false); pywebview.api.select(s.name); });
    for (const [project, mine] of groupBy(scores, 'project')) {
      if (!folder(project, project, mine.length, 0, 'project')) continue;
      for (const [piece, versions] of groupBy(mine, 'piece')) {
        if (versions.length === 1) file(versions[0], 1);
        else if (folder(project + '/' + piece, piece, versions.length, 1, ''))
          versions.forEach(s => file(s, 2));
      }
    }
    list().scrollTop = y;
  }

  function saveView() {
    pywebview.api.save_view({ open: [...open], width: Math.round(list().getBoundingClientRect().width),
                              roll: roll.shown(), speed: roll.speed });
  }

  function setView(rolling) {
    document.body.classList.toggle('rolling', rolling);
    listing(false);
    document.getElementById('other').textContent = rolling ? 'Sheet music' : 'Piano roll';
    document.activeElement?.blur();  // so space plays, and doesn't press the button again
    stopLights();
    if (began) schedule();
    roll.draw();
  }

  // The list, over the piano roll
  function listing(on) {
    document.body.classList.toggle('listing', on);
    document.activeElement?.blur();
  }

  const edge = document.getElementById('edge');
  edge.addEventListener('pointerdown', e => {
    edge.setPointerCapture(e.pointerId);
    edge.classList.add('drag');
  });
  edge.addEventListener('pointermove', e => {
    if (!edge.classList.contains('drag')) return;
    list().style.width = Math.min(Math.max(e.clientX - 3, 120), innerWidth * 0.6) + 'px';
  });
  edge.addEventListener('lostpointercapture', () => {
    edge.classList.remove('drag');
    pywebview.api.set_width(paperWidth());  // redraw the score to fit
    saveView();
  });

  function show(data) {
    if (data.view) {  // sent once, when the window opens
      open = new Set(data.view.open);
      if (data.view.width) list().style.width = data.view.width + 'px';
      if (data.view.speed) roll.speed = data.view.speed;
      if (data.view.roll) setView(true);
    }
    if (data.current !== current) {  // show where the score is
      current = data.current;
      const it = data.scores.find(s => s.name === current);
      if (it) for (const id of [it.project, it.project + '/' + it.piece]) open.add(id);
    }
    scores = data.scores;
    drawList();
    document.getElementById('piece').textContent = '\\u2630\\u2002' + (scores.find(s => s.name === current)?.label || 'Pieces');
    if (data.svg) {
      stopLights();
      if (!data.same) { asked++; began = null; at = 0; }
      const y = data.same ? main().scrollTop : 0;
      main().innerHTML = data.svg;
      for (const page of main().querySelectorAll('.page')) {  // sized, so it can go undrawn
        page.style.width = page.firstElementChild.getAttribute('width');
        page.style.height = page.firstElementChild.getAttribute('height');
      }
      main().scrollTop = y;
      timemap = data.timemap || [];
      if (!data.same || !data.solos.includes(solo)) solo = null;
      if (data.roll) roll.load(data.roll, data.solos);
      findParts(data.parts, data.solos, data.rows);
      if (began) schedule();
    }
  }

  function zoom(step) {
    if (!roll.shown()) { pywebview.api.zoom(step); return; }
    roll.speed *= step > 0 ? 1.15 : 1 / 1.15;
    saveView();
  }

  // tell Python how wide the paper can be, so the score never needs a sideways scroll
  const paperWidth = () => main().clientWidth - 48 - 6;  // 6 px slack for rounding
  let resizeTimer;
  window.addEventListener('pywebviewready', () => pywebview.api.set_width(paperWidth()));
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => pywebview.api.set_width(paperWidth()), 200);
  });
  window.addEventListener('wheel', e => {
    if (!e.ctrlKey) return;
    e.preventDefault();
    zoom(e.deltaY < 0 ? 1 : -1);
  }, { passive: false });

  function stopLights() {
    timers.forEach(clearTimeout); timers = [];
    for (const id of [...lit.keys()]) unlight(id);
  }
  function stop() { stopLights(); asked++; at = clock(); began = null; roll.draw(); pywebview.api.stop(); }

  // Solo. `parts`: [{name, short, staves}] from the top of the score; `solos`: the names
  // that have a recording of their own.
  let solo = null;
  function findParts(parts, solos, staff) {  // `staff`: a drawn staff's id -> which row of the full score it is
    const rows = parts.flatMap(p => Array(p.staves).fill(p.name));  // staff by staff
    for (const g of main().querySelectorAll('g.measure > g.staff')) g.dataset.part = rows[staff[g.id]];
    for (const g of main().querySelectorAll('g.label, g.labelAbbr')) {
      const text = g.querySelector('.text')?.textContent.replace(/\\s+/g, ' ').trim();
      const part = parts.find(p => p.name === text || p.short === text);
      if (!part || !solos.includes(part.name)) continue;
      g.dataset.part = part.name;
      g.classList.add('part');
    }
    drawSolo();
  }

  function drawSolo() {
    main().classList.toggle('solo', solo !== null);
    for (const g of main().querySelectorAll('[data-part]'))
      g.classList.toggle('mine', g.dataset.part === solo);
    roll.drawPlayers();
  }

  function setSolo(name) {
    solo = name;
    drawSolo();
    if (began) play(clock());
  }

  // The clear layer over a note's page: the same frame as the music, with nothing in it
  function layerOver(g) {
    const page = g.closest('.page');
    let layer = page.querySelector('.lights');
    if (!layer) {
      const music = page.firstElementChild, scale = music.querySelector('.definition-scale');
      layer = music.cloneNode(false);
      layer.removeAttribute('id');
      layer.classList.add('lights');
      layer.append(scale.cloneNode(false));
      layer.firstChild.append(scale.querySelector('.page-margin').cloneNode(false));
      page.append(layer);
    }
    return layer.firstChild.firstChild;
  }

  function copyOver(g, cls) {
    const copy = g.cloneNode(true);
    for (const el of [copy, ...copy.querySelectorAll('[id]')]) el.removeAttribute('id');
    copy.classList.add(cls);
    layerOver(g).append(copy);
    return copy;
  }

  const lit = new Map();  // note id -> its lit copy
  function unlight(id) { lit.get(id)?.remove(); lit.delete(id); }
  function light(ids, on) {
    if (roll.shown()) return;  // the sheet music is out of sight
    for (const id of ids || []) {
      unlight(id);
      const g = on && document.getElementById(id);
      if (g && (!solo || g.closest('.staff')?.dataset.part === solo)) lit.set(id, copyOver(g, 'playing'));
    }
  }

  let hovered = null, hoverCopy = null;
  document.addEventListener('mouseover', e => {
    const g = e.target.closest('#main g.note');
    if (g === hovered) return;
    hoverCopy?.remove();
    hovered = g;
    hoverCopy = g && copyOver(g, 'hover');
  });

  let began = null;  // what's playing: from which ms of the piece, and when that was
  let at = 0;  // where the music stands when nothing plays, in ms
  let asked = 0;
  const clock = () => began ? Math.min(began.ms + performance.now() - began.at, Math.max(roll.end, began.ms)) : at;
  function seek(ms) { at = Math.min(Math.max(ms, 0), roll.end); roll.draw(); }

  async function play(from) {  // a note's id, or ms from the start
    stopLights();
    const mine = ++asked;
    const startMs = await pywebview.api.play(from, solo);
    if (mine !== asked) return;  // a later click has taken over
    at = clock();
    began = startMs === null ? null : { ms: startMs, at: performance.now() };
    roll.draw();
    if (began) schedule();
  }

  // From where the playing is: light each note as it comes, and finish at the end
  function schedule() {
    const now = began.ms + performance.now() - began.at;
    for (const ev of timemap) {
      if (ev.tstamp < now - 1) continue;
      timers.push(setTimeout(() => { light(ev.off, false); light(ev.on, true); }, ev.tstamp - now));
    }
    const end = timemap.length ? timemap[timemap.length - 1].tstamp : 0;
    timers.push(setTimeout(() => { stopLights(); at = clock(); began = null; roll.draw(); }, end - now + 1500));
  }

  document.addEventListener('click', e => {
    if (!e.target.closest('#main')) return;
    const name = e.target.closest('.part')?.dataset.part;
    if (name) { setSolo(name === solo ? null : name); return; }
    const g = e.target.closest('g.note, g.rest, g.chord');
    if (g) play(g.id); else stop();
  });

  document.addEventListener('keydown', e => {
    if (hearing()) {
      if ((e.key === ' ' || e.key === 'Escape') && clip) { e.preventDefault(); if (!e.repeat && (clip.on || e.key === ' ')) toggleClip(clip.n); }
      return;
    }
    if (e.key === ' ' || e.key === 'Escape') {
      e.preventDefault();
      if (e.key === 'Escape' && document.body.classList.contains('listing')) listing(false);
      else if (e.key === 'Escape' && !began && solo) setSolo(null);
      else if (e.key === ' ' && roll.shown() && !began) { if (!e.repeat) play(at < roll.end ? at : 0); }
      else if (!e.repeat) stop();
    }
    if (e.ctrlKey && (e.key === '=' || e.key === '+')) { e.preventDefault(); zoom(1); }
    if (e.ctrlKey && e.key === '-') { e.preventDefault(); zoom(-1); }
  });
</script><script>/*roll.js*/</script><script>/*listen.js*/</script></body></html>"""
for _js in ("roll.js", "listen.js"):
    PAGE = PAGE.replace(f"/*{_js}*/", Path(__file__).with_name(_js).read_text(encoding="utf8"))


def place(files):
    """Where each score sits in the list: its project, and its piece within that. A
    piece's versions share their first word (arrive2-falling, arrive2-lament) or their
    number (1-handed-down, 1b-piano-to-harp); a numbered piece goes by its shortest name."""
    where, short = [], {}
    for f in files:
        project, _, label = f.stem.rpartition("__")
        number = re.match(r"\d+", label)
        key = (project, number[0] if number else label.split("-")[0])
        where.append((project, label, key))
        if number:
            short[key] = min(short.get(key, label), label, key=lambda x: (len(x), x))
    return [(project, label, short.get(key, key[1])) for project, label, key in where]


def when(seconds):
    """The time for today's scores, the day for older ones."""
    t = time.localtime(seconds)
    return time.strftime("%H:%M", t) if t[:3] == time.localtime()[:3] else f"{t.tm_mday} {time.strftime('%b', t)}"


def wav_for(score_name):
    """renders/scores/22-romantic__gallop.musicxml -> renders/22-romantic/gallop.wav"""
    return RENDERS / (Path(score_name).stem.replace("__", "/") + ".wav")


def solo_for(score_name, part):
    """A part's own recording, from Piece.save: renders/22-romantic/gallop.parts/Cellos.flac"""
    return wav_for(score_name).with_suffix(".parts") / f"{part}.flac"


def parts_of(path):
    """The score's parts from the top, as the page needs them to tell its staves apart."""
    root = ET.parse(path).getroot()
    staves = {p.get("id"): int(p.findtext(".//staves") or 1) for p in root.iter("part")}
    return [{"name": p.findtext("part-name") or "", "short": p.findtext("part-abbreviation") or "",
             "staves": staves[p.get("id")]} for p in root.iter("score-part")]


def follow(timemap, timing):
    """Move Verovio's timemap onto a performance's clock: each event's time comes from
    the sidecar's [[beat, seconds], ...], straight-line between its points and at the
    last stretch's pace past either end."""
    beats = np.array([b for b, _ in timing], float)
    secs = np.array([s for _, s in timing], float)
    if len(beats) < 2:
        return timemap
    lo = (secs[1] - secs[0]) / (beats[1] - beats[0])
    hi = (secs[-1] - secs[-2]) / (beats[-1] - beats[-2])
    for ev in timemap:
        q = ev["qstamp"]
        t = (secs[0] + (q - beats[0]) * lo if q < beats[0] else
             secs[-1] + (q - beats[-1]) * hi if q > beats[-1] else np.interp(q, beats, secs))
        ev["tstamp"] = float(t) * 1000
    return timemap


def roll_of(path, timemap):
    """The score's notes for the piano roll, timed by the sheet music's own timemap:
    {"parts": [name], "notes": [[part, midi, start ms, end ms]], "bars": [ms]}. Tied notes
    are one note. On a percussion staff the pitch only says which line it's written on, so
    midi is None."""
    root = ET.parse(path).getroot()
    beats, ms = [ev["qstamp"] for ev in timemap], [ev["tstamp"] for ev in timemap]
    notes, bars = [], []
    for i, part in enumerate(root.iter("part")):
        start, per_beat, shift, drum = Fraction(0), 1, 0, False
        held = {}  # midi -> the note a tie carries on
        for measure in part.iter("measure"):
            if i == 0:
                bars.append(start)
            t = longest = last = Fraction(0)
            for el in measure:
                length = Fraction(el.findtext("duration") or 0) / per_beat
                if el.tag == "attributes":
                    per_beat = int(el.findtext("divisions") or per_beat)
                    if el.find("transpose") is not None:
                        shift = (int(el.findtext("transpose/chromatic") or 0)
                                 + 12 * int(el.findtext("transpose/octave-change") or 0))
                    if el.find("clef") is not None:
                        drum = el.findtext("clef/sign") == "percussion"
                elif el.tag == "backup":
                    t -= length
                elif el.tag == "forward":
                    t += length
                elif el.tag == "note":
                    if el.find("chord") is None:
                        last, t = t, t + length
                    if el.find("rest") is None:
                        pitch = el.find("pitch")
                        midi = None if drum or pitch is None else (
                            12 * (int(pitch.findtext("octave")) + 1) + "C D EF G A B".index(pitch.findtext("step"))
                            + round(float(pitch.findtext("alter") or 0)) + shift)
                        ties = {x.get("type") for x in el.findall("tie")}
                        on, off = start + last, start + last + length
                        note = held.pop(midi, None) if "stop" in ties else None
                        if note is not None and note[3] == on:
                            note[3] = off
                        else:
                            note = [i, midi, on, off]
                            notes.append(note)
                        if "start" in ties:
                            held[midi] = note
                longest = max(longest, t)
            start += longest

    def at(beat):
        return round(float(np.interp(float(beat), beats, ms)), 1)

    return {"parts": [p.findtext("part-name") or "" for p in root.iter("score-part")],
            "notes": sorted(([p, m, at(on), at(off)] for p, m, on, off in notes), key=lambda n: n[2]),
            "bars": [at(b) for b in bars]}


def write_from(wav, start_s, out=PLAY_FILE):
    """The render from `start_s` on, as a 16-bit WAV winsound can play. Returns the
    path, or None if there's nothing to play."""
    x, sr = sf.read(wav, always_2d=True, dtype="float32")
    x = x[max(int(start_s * sr), 0):]
    if not len(x):
        return None
    fade = min(len(x), int(0.004 * sr))  # no click on the cut
    x[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    out.write_bytes(buf.getvalue())
    return out


def with_sounds(mei, xml):
    """The engraving with each part's sound in small type under its name, on every system.
    A score that doesn't say what played it keeps its plain names."""
    for part in ET.fromstring(xml).iter("score-part"):
        name, sound = part.findtext("part-name"), part.findtext("score-instrument/instrument-name")
        at = mei.find(f'xml:id="{part.get("id")}"')
        if not name or not sound or sound == name or at < 0:
            continue
        small = f'<lb/><rend fontsize="65%">{escape(sound)}</rend>'
        for tag in ("label", "labelAbbr"):
            end, stop = mei.find(f"</{tag}>", at), mei.find("<staffDef", at)
            if 0 <= end < (stop if stop >= 0 else len(mei)):  # this part's own
                mei = mei[:end] + small + mei[end:]
    return mei


def listen_data(shown):
    """What listen.js draws: {"groups": [{name, question, clips}] still waiting, "done": answered, newest first, "drafts"}.
    `shown`: the numbers of the clips on his page."""
    notes, told = listening.load(listening.NOTES), {}
    for note in notes["notes"]:
        told.update({n: note["text"] for n in note["clips"]})
    groups, done = {}, []
    for c in listening.load(listening.CLIPS)["clips"]:
        if c["n"] not in shown:
            continue
        wav = RENDERS / c["wav"]
        if not wav.is_file():
            continue
        c = c | {"secs": sf.info(wav).duration}
        if c["n"] in told:
            done.append(c | {"told": told[c["n"]]})
        else:
            groups.setdefault(c["group"], {"name": c["group"], "question": c["question"], "clips": []})["clips"].append(c)
    order = [n for note in notes["notes"] for n in note["clips"]]
    return {"groups": list(groups.values()), "done": sorted(done, key=lambda c: -order.index(c["n"])), "drafts": notes["drafts"]}


class Api:
    def __init__(self):
        self._window = None
        self.current = None
        self._scale = 42
        self._width = 1060  # px of paper; the page reports the real value
        self._tk = verovio.toolkit()
        self._lock = threading.Lock()
        try:  # what the list looked like last time, for the page's first draw
            self._view = json.loads(VIEW.read_text(encoding="utf8"))
        except (OSError, ValueError):
            self._view = None
        self._onset = None  # element id -> ms, when a timing sidecar drives the clock
        self._rows = {}
        self._shown = set()  # the clips on the To listen page
        self._until = 0.0  # when the sound runs out, on time.monotonic()'s clock

    def scores(self):
        files = sorted(SCORES.glob("*.musicxml"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [f for f in files if not f.name.startswith("_")]

    def render(self, path):
        # Verovio draws pageWidth * scale/100 pixels wide: exactly fill the paper
        width = int(self._width * 100 / self._scale)
        self._tk.setOptions({"pageWidth": max(width, 600), "adjustPageHeight": True,
                            "scale": self._scale, "breaks": "auto", "header": "auto",
                            "footer": "none", "condense": "auto", "pageMarginLeft": 50, "pageMarginRight": 50})
        if not self._tk.loadFile(str(path)):
            return f"<p>Couldn't read {path.name}</p>", []
        self._tk.loadData(with_sounds(self._tk.getMEI(), path.read_text(encoding="utf8")))
        self._rows = {i: int(n) - 1 for i, n in re.findall(r'<staff xml:id="([^"]+)" n="(\d+)"', self._tk.getMEI())}  # resting staves aren't drawn
        svg = "".join(f'<div class="page">{self._tk.renderToSVG(i)}</div>' for i in range(1, self._tk.getPageCount() + 1))
        svg = svg.replace("\u00e2\u20ac\u201c", "\u2013")  # Verovio garbles the dashes round a page number
        timemap = self._tk.renderToTimemap({"includeRests": True})
        sidecar = path.with_suffix(".timing.json")
        self._onset = None
        if sidecar.exists():
            timemap = follow(timemap, json.loads(sidecar.read_text(encoding="utf8")))
            self._onset = {i: ev["tstamp"] for ev in timemap for i in ev.get("on", [])}
        return svg, timemap

    def push(self, same=False, page=True):
        """Send the list, and with `page` the score on show, freshly engraved."""
        with self._lock:
            files = self.scores()
            if self.current is None and files:
                self.current = files[0].name
            svg, timemap, parts, roll = None, [], [], None
            path = SCORES / self.current if self.current else None
            if page and path and path.exists():
                svg, timemap = self.render(path)
                parts = parts_of(path)
                roll = roll_of(path, timemap) if timemap else None
            shelf = sorted((f for f in files if f.name.startswith(FIRST)), key=lambda f: f.name)
            files = shelf + [f for f in files if f not in shelf]
            data = {"current": self.current, "same": same, "svg": svg, "timemap": timemap,
                    "view": self._view, "parts": parts, "rows": self._rows if svg else {}, "roll": roll,
                    "solos": [p["name"] for p in parts if solo_for(self.current, p["name"]).exists()],
                    "scores": [{"name": f.name, "project": project, "label": label, "piece": piece,
                                "when": when(f.stat().st_mtime)}
                               for f, (project, label, piece) in zip(files, place(files))]}
            self._view = None
        self._window.evaluate_js(f"show({json.dumps(data)})")

    def refresh_listen(self):
        """New clips come onto the page only here: when the window opens, and when he presses Refresh."""
        self._shown = {c["n"] for c in listening.load(listening.CLIPS)["clips"]}
        self.push_listen()

    def push_listen(self):
        self._window.evaluate_js(f"hear({json.dumps(listen_data(self._shown))})")

    def play_clip(self, n, start_s):
        """A clip from "To listen". Returns how long it will sound, or None if there's nothing to play."""
        wav = next((RENDERS / c["wav"] for c in listening.load(listening.CLIPS)["clips"] if c["n"] == n), None)
        self.stop()
        path = write_from(wav, float(start_s)) if wav and wav.is_file() else None
        if path is None:
            return None
        secs = sf.info(path).duration
        winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        self._until = time.monotonic() + secs
        return secs

    def say(self, clips, text, group):
        """His note on these clips, "" if he only ticked them off; `group`: its name, when the note is on all of it."""
        with self._lock:
            data = listening.load(listening.NOTES)
            data["notes"].append({"at": time.strftime("%Y-%m-%d %H:%M"), "clips": clips, "group": group, "text": text})
            gone = {f"c{n}" for n in clips} | {f"g{group}"}
            data["drafts"] = {k: v for k, v in data["drafts"].items() if k not in gone}
            listening.save(listening.NOTES, data)
        self.push_listen()

    def save_drafts(self, drafts):
        with self._lock:
            data = listening.load(listening.NOTES)
            data["drafts"] = {k: v for k, v in drafts.items() if v.strip()}
            listening.save(listening.NOTES, data)

    def save_view(self, view):
        VIEW.write_text(json.dumps(view), encoding="utf8")

    def select(self, name):
        self.stop()
        self.current = name
        self.push()

    def set_width(self, px):
        px = int(px)
        if px > 100 and px != self._width:
            self._width = px
            self.push(same=True)

    def zoom(self, step):
        self._scale = int(min(max(self._scale * (1.15 if step > 0 else 1 / 1.15), 20), 120))
        self.push(same=True)

    def start_ms(self, element_id):
        """When the clicked note sounds, in ms from the start; None if unknown."""
        with self._lock:
            if self._onset is not None and element_id in self._onset:
                return self._onset[element_id]
            ms = self._tk.getTimeForElement(element_id)
        return None if ms is None or ms < 0 else float(ms)

    @property
    def playing(self):
        return time.monotonic() < self._until

    def play(self, start, solo=None):
        """From `start`, a clicked note's id or ms into the piece; with `solo`, that part
        alone. Returns the ms it starts at, or None if there's nothing to play."""
        self._until = float("inf")  # hold the page from the click on
        secs = 0.0
        try:
            ms = self.start_ms(start) if isinstance(start, str) else float(start)
            wav = (solo_for(self.current, solo) if solo else wav_for(self.current)) if self.current else None
            if ms is None or wav is None or not wav.exists():
                return None
            winsound.PlaySound(None, winsound.SND_PURGE)
            path = write_from(wav, ms / 1000 - 0.03)  # a hair early, so the attack isn't cut
            if path is None:
                return None
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            secs = sf.info(path).duration
            return ms
        finally:
            self._until = time.monotonic() + secs

    def stop(self):
        winsound.PlaySound(None, winsound.SND_PURGE)
        self._until = 0.0


def watch(api):
    seen = {}
    stale = False  # the score on show was saved again while it played
    time.sleep(0.5)
    api.refresh_listen()
    while True:
        time.sleep(0.5)
        files = api.scores()
        stamp = {f.name: f.stat().st_mtime for f in files}
        changed = [n for n, m in stamp.items() if seen.get(n) != m]
        moved, first, seen = stamp != seen, not seen, stamp
        if moved and api.playing:
            stale = stale or api.current in changed
            api.push(same=True, page=False)
        elif moved and changed and not first:
            newest = max(changed, key=stamp.get)
            same = newest == api.current
            api.current, stale = newest, False
            api.push(same=same)
        elif moved or (stale and not api.playing):
            stale = False
            api.push(same=True)


def main():
    SCORES.mkdir(parents=True, exist_ok=True)
    api = Api()
    api._window = webview.create_window("Score", html=PAGE, js_api=api, width=1400, height=900,
                                       background_color="#1b1c1f")
    webview.start(lambda: threading.Thread(target=watch, args=(api,), daemon=True).start())


if __name__ == "__main__":
    main()
