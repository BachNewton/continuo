// The page: dials, keyboard, MIDI, riff loop, presets. Sound is made in worklet.js
// (bass) and from drum buffers synthesized at load (drums.js).
import { parseRiff } from "./riff.js";
import { synthKit, gauss } from "./drums.js";
import { placeNote } from "./dsp.js";

const SR = 48000;
const INCH = 0.0254;
const LOOKAHEAD = 0.15;  // seconds of riff scheduled ahead of the audio clock
const $ = (s) => document.querySelector(s);

const data = await (await fetch("data.json")).json();

// --- dials ------------------------------------------------------------------------------
// Each dial names a stage of the chain and maps to one parameter of the round-3 Python
// function (preset files use those names). Per chain, null = not part of that chain.

const dB = (v) => `${v > 0 ? "+" : ""}${v.toFixed(1)} dB`;
const Hz = (v) => (v >= 1000 ? `${(v / 1000).toFixed(2)} kHz` : `${Math.round(v)} Hz`);
const level = (v) => (v <= 0 ? "off" : dB(20 * Math.log10(v)));
const r1 = (v) => Math.round(v * 10) / 10;

const SCALES = {
  lin: { toU: (v, s) => (v - s.min) / (s.max - s.min), fromU: (u, s) => s.min + u * (s.max - s.min) },
  log: { toU: (v, s) => Math.log(v / s.min) / Math.log(s.max / s.min), fromU: (u, s) => s.min * (s.max / s.min) ** u },
  // levels: off at the bottom, then -30 .. +6 dB
  level: {
    toU: (v) => (v <= 0 ? 0 : 0.03 + 0.97 * Math.min(1, Math.max(0, (20 * Math.log10(v) + 30) / 36))),
    fromU: (u) => (u < 0.03 ? 0 : 10 ** ((-30 + ((u - 0.03) / 0.97) * 36) / 20)),
  },
};

const pluck = {
  param: "from_bridge", scale: "lin", min: 1.5 * INCH, max: 15 * INCH,
  round: (v) => r1(v / INCH) * INCH, fmt: (v) => `${(v / INCH).toFixed(1)} in`,
  tip: "Where the finger plucks, measured from the bridge. Harmonic n is weighted by sin(nπ·p): "
    + "near the bridge keeps more upper harmonics (brighter, more snap), toward the neck is rounder. "
    + "A comb filter that shifts with every fret. Applies from the next note.",
  py: "Pluck.from_bridge → <code>from_bridge</code> (metres; FINGER: 6.0 in)",
};
const levelSpec = { scale: "level", round: (v) => Math.round(v * 100) / 100, fmt: level, min: 0, max: 2 };

const DIALS = [
  { id: "pluck", group: "source", chains: { "bite": pluck, "deep grit": pluck } },
  { id: "fuzz", group: "dirt", chains: {
    "bite": { param: "fuzz_gain_db", scale: "lin", min: 0, max: 48, round: r1, fmt: dB,
      tip: "Fuzz pedal drive on the bass path: very hard, asymmetric clipping, 8x oversampled. "
        + "The asymmetry adds even harmonics; more drive = more compression, sustain and fur.",
      py: "fx.fuzz(gain_db) → <code>bite(fuzz_gain_db)</code>, default 18 dB" },
    "deep grit": { param: "fuzz_gain_db", scale: "lin", min: 0, max: 48, round: r1, fmt: dB,
      tip: "Fuzz drive at the front of the dirty path (it feeds the amp: dirt into dirt). Very hard, "
        + "asymmetric clipping, 8x oversampled; more drive = more compression, sustain and fur.",
      py: "fx.fuzz(gain_db) → <code>deep_grit(fuzz_gain_db)</code>, default 30 dB" } } },
  { id: "gain", group: "dirt", chains: {
    "bite": { param: "amp_gain_db", scale: "lin", min: 0, max: 48, round: r1, fmt: dB,
      tip: "Guitar-amp drive on the octave path, split over two clip stages with filters between them, "
        + "so each stage distorts a different spectrum: density rather than plain fizz.",
      py: "fx.amp(gain_db) → <code>bite(amp_gain_db)</code>, default 34 dB" },
    "deep grit": { param: "amp_gain_db", scale: "lin", min: 0, max: 48, round: r1, fmt: dB,
      tip: "Amp drive after the fuzz: two clip stages with filters between them. Stacks a second, "
        + "differently voiced distortion on the fuzz.",
      py: "fx.amp(gain_db) → <code>deep_grit(amp_gain_db)</code>, default 16 dB" } } },
  { id: "tight", group: "dirt", chains: {
    "bite": { param: "tight_hz", scale: "log", min: 20, max: 400, round: Math.round, fmt: Hz,
      tip: "Cuts lows before the distortion so low notes stay articulate instead of turning to mush: "
        + "a high-pass in front of the octave path's amp.",
      py: "fx.amp(tight_hz) → <code>bite(tight_hz)</code>, default 120 Hz" },
    "deep grit": { param: "tight_hz", scale: "log", min: 20, max: 400, round: Math.round, fmt: Hz,
      tip: "Cuts lows before the amp's distortion so low notes stay articulate. The clean path "
        + "still carries the sub, so this can go high without losing weight.",
      py: "fx.amp(tight_hz) → <code>deep_grit(tight_hz)</code>, default 90 Hz" } } },
  { id: "bite", group: "cab", chains: {
    "bite": { param: "presence_db", scale: "lin", min: -12, max: 15, round: r1, fmt: dB,
      tip: "Presence peak at 2.5 kHz in the guitar cab: the cutting edge of the octave path, "
        + "where the Royal Blood rig peaks.",
      py: "fx.guitar_cab(presence_db) → <code>bite(presence_db)</code>, default +8 dB" },
    "deep grit": { param: "treble_db", scale: "lin", min: -12, max: 12, round: r1, fmt: dB,
      tip: "Treble shelf above 3 kHz in the amp's tone stack: opens or darkens the top of the dirt.",
      py: "fx.amp(treble_db) → <code>deep_grit(treble_db)</code>, default 0 dB" } } },
  { id: "cab", group: "cab", chains: {
    "bite": { param: "cab_top_hz", scale: "log", min: 1500, max: 10000, round: Math.round, fmt: Hz,
      tip: "Bass cabinet top cut: a steep low-pass standing in for the speaker. Lower = warmer, "
        + "less fizz; higher = more air and grit. Bass path only (the guitar cab stays at 7.5 kHz).",
      py: "fx.bass_cab(top_hz) → <code>bite(cab_top_hz)</code>, default 5 kHz" },
    "deep grit": { param: "cab_top_hz", scale: "log", min: 1500, max: 10000, round: Math.round, fmt: Hz,
      tip: "Bass cabinet top cut, on both the clean and the dirty path: a steep low-pass standing "
        + "in for the speaker. Lower = warmer, less fizz; higher = more air and grit.",
      py: "fx.bass_cab(top_hz) → <code>deep_grit(cab_top_hz)</code>, default 6 kHz" } } },
  { id: "octave", group: "mix", chains: {
    "bite": { param: "octave_level", ...levelSpec,
      tip: "Level of the octave-up path: the same notes 12 frets up through a high-gain guitar amp "
        + "and cab. The half of the split rig that reads as a guitar.",
      py: "<code>bite(octave_level)</code>, default 0.85 (−1.4 dB)" },
    "deep grit": null } },
  { id: "weight", group: "mix", chains: {
    "bite": null,
    "deep grit": { param: "clean_level", ...levelSpec,
      tip: "Level of the clean sub path: the DI low-passed at 160 Hz and never distorted, so the "
        + "low end stays solid under the dirt.",
      py: "<code>deep_grit(clean_level)</code>, default 0.9 (−0.9 dB)" } } },
];
const GROUPS = ["source", "dirt", "cab", "mix"];

// --- state --------------------------------------------------------------------------------

const state = {
  chain: "bite",
  params: Object.fromEntries(Object.entries(data.chains).map(([k, c]) => [k, { ...c.defaults }])),
};
let ctx = null, node = null, nodes = {}, kit = null;

function send(msg) { if (node) node.port.postMessage(msg); }
function sendParams(chain = state.chain) { send({ type: "params", chain, params: state.params[chain] }); }

function status(text, err = false) {
  const el = $("#status");
  el.textContent = text;
  el.classList.toggle("err", err);
}

// --- dial widgets -------------------------------------------------------------------------

const ARC0 = 135, ARC = 270;  // degrees: start angle, sweep
function polar(a, r) { const t = (a * Math.PI) / 180; return [36 + r * Math.cos(t), 36 + r * Math.sin(t)]; }
function arcPath(u, r = 30) {
  if (u <= 0.001) return "";
  const [x0, y0] = polar(ARC0, r), [x1, y1] = polar(ARC0 + ARC * u, r);
  return `M${x0},${y0} A${r},${r} 0 ${ARC * u > 180 ? 1 : 0} 1 ${x1},${y1}`;
}

const dialEls = {};
let explainLocked = null;

function buildRack() {
  const rack = $("#rack");
  for (const g of GROUPS) {
    const box = document.createElement("div");
    box.className = "group";
    box.innerHTML = `<h2>${g}</h2><div class="dials"></div>`;
    rack.append(box);
    for (const d of DIALS.filter((d) => d.group === g)) box.querySelector(".dials").append(makeDial(d));
  }
}

function specOf(d) { return d.chains[state.chain]; }

function makeDial(d) {
  const el = document.createElement("div");
  el.className = "dial";
  el.innerHTML = `<div class="name">${d.id}</div>
    <svg viewBox="0 0 72 72">
      <path class="track" d="${arcPath(1)}" fill="none" stroke-width="5" stroke-linecap="round"/>
      <path class="fill" fill="none" stroke-width="5" stroke-linecap="round"/>
      <circle class="knob" cx="36" cy="36" r="20" stroke-width="1.5"/>
      <line class="tick" x1="36" y1="36" x2="36" y2="20" stroke-width="2.5" stroke-linecap="round"/>
    </svg>
    <div class="value"></div>`;
  dialEls[d.id] = el;
  const svg = el.querySelector("svg");
  let drag = null;
  svg.addEventListener("pointerdown", (e) => {
    const s = specOf(d);
    if (!s) return;
    svg.setPointerCapture(e.pointerId);
    drag = { y: e.clientY, u: SCALES[s.scale].toU(state.params[state.chain][s.param], s) };
  });
  svg.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const s = specOf(d);
    const u = drag.u + (drag.y - e.clientY) / (e.shiftKey ? 900 : 180);
    setDial(d, SCALES[s.scale].fromU(Math.min(1, Math.max(0, u)), s));
  });
  const end = () => { drag = null; };
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("wheel", (e) => {
    const s = specOf(d);
    if (!s) return;
    e.preventDefault();
    const u0 = SCALES[s.scale].toU(state.params[state.chain][s.param], s);
    const u = u0 - Math.sign(e.deltaY) * (e.shiftKey ? 0.004 : 0.02);
    setDial(d, SCALES[s.scale].fromU(Math.min(1, Math.max(0, u)), s));
  }, { passive: false });
  svg.addEventListener("dblclick", () => {
    const s = specOf(d);
    if (s) setDial(d, data.chains[state.chain].defaults[s.param]);
  });
  el.addEventListener("mouseenter", () => explain(d));
  return el;
}

function setDial(d, v) {
  const s = specOf(d);
  state.params[state.chain][s.param] = s.round(v);
  drawDial(d);
  explain(d);
  scheduleParams();
}

let paramsQueued = false;
function scheduleParams() {
  if (paramsQueued) return;
  paramsQueued = true;
  requestAnimationFrame(() => { paramsQueued = false; sendParams(); });
}

function drawDial(d) {
  const el = dialEls[d.id], s = specOf(d);
  el.classList.toggle("off", !s);
  if (!s) {
    el.querySelector(".fill").setAttribute("d", "");
    el.querySelector(".tick").setAttribute("transform", `rotate(${ARC0 + 90} 36 36)`);
    el.querySelector(".value").textContent = "—";
    return;
  }
  const v = state.params[state.chain][s.param];
  const u = SCALES[s.scale].toU(v, s);
  el.querySelector(".fill").setAttribute("d", arcPath(u));
  el.querySelector(".tick").setAttribute("transform", `rotate(${ARC0 + ARC * u + 90} 36 36)`);
  el.querySelector(".value").textContent = s.fmt(v);
  el.classList.toggle("changed", Math.abs(v - data.chains[state.chain].defaults[s.param]) > 1e-9);
}

function drawAll() {
  for (const d of DIALS) drawDial(d);
  document.querySelectorAll(".chains button").forEach((b) =>
    b.classList.toggle("on", b.dataset.chain === state.chain));
}

function explain(d) {
  const s = specOf(d);
  const box = $("#explain");
  if (!s) {
    box.innerHTML = `<b>${d.id}</b> is not part of <b>${state.chain}</b>.`;
    return;
  }
  const v = state.params[state.chain][s.param];
  box.innerHTML = `<b>${d.id}</b> · ${s.fmt(v)} — ${s.tip}<br>Python: ${s.py}`;
}

// --- audio graph ---------------------------------------------------------------------------

function softClipCurve() {
  // linear to 0.8, then a tanh knee to a 0.95 ceiling
  const n = 4096, c = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1, a = Math.abs(x);
    c[i] = a < 0.8 ? x : Math.sign(x) * (0.8 + 0.15 * Math.tanh((a - 0.8) / 0.15));
  }
  return c;
}

async function startAudio() {
  ctx = new AudioContext({ sampleRate: SR, latencyHint: "interactive" });
  if (ctx.sampleRate !== SR) status(`audio runs at ${ctx.sampleRate} Hz, expected ${SR}`, true);
  await ctx.audioWorklet.addModule("worklet.js");
  node = new AudioWorkletNode(ctx, "continuo-bass",
    { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1] });
  node.port.onmessage = (e) => { if (e.data.type === "warning") status(e.data.text, true); };
  node.onprocessorerror = () => status("bass engine crashed: reload the page", true);
  send({ type: "init", data });
  send({ type: "chain", name: state.chain });
  for (const chain of Object.keys(data.chains)) sendParams(chain);

  const bass = ctx.createGain();
  const drums = ctx.createGain();
  const master = ctx.createGain();
  const limiter = ctx.createDynamicsCompressor();
  limiter.threshold.value = -4; limiter.knee.value = 0; limiter.ratio.value = 20;
  limiter.attack.value = 0.002; limiter.release.value = 0.12;
  const clip = ctx.createWaveShaper();
  clip.curve = softClipCurve(); clip.oversample = "4x";
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 2048;
  node.connect(bass).connect(master);
  drums.connect(master);
  master.connect(limiter).connect(clip).connect(analyser).connect(ctx.destination);
  nodes = { bass, drums, master, limiter, analyser };
  updateMixer();
  meter();

  initMidi();
  status("synthesizing drums…");
  const raw = await synthKit(data.drums, SR, (p) => status(`synthesizing drums… ${Math.round(p * 100)}%`));
  kit = {};
  for (const [key, variants] of Object.entries(raw)) {
    kit[key] = variants.map((arr) => {
      const b = ctx.createBuffer(1, arr.length, SR);
      b.copyToChannel(arr, 0);
      return b;
    });
  }
  status("ready: play the keyboard, or play the riff and turn dials while it loops");
}

const dbToGain = (v) => 10 ** (v / 20);

function updateMixer() {
  const bal = +$("#balance").value, mst = +$("#master").value;
  $("#balanceOut").textContent = bal <= -31 ? "off" : dB(bal);
  $("#masterOut").textContent = dB(mst);
  $("#velocityOut").textContent = (+$("#velocity").value).toFixed(2);
  if (!ctx) return;
  const t = ctx.currentTime;
  const riffGain = data.drums.gain[riff.name];
  nodes.drums.gain.setTargetAtTime(bal <= -31 ? 0 : riffGain * dbToGain(bal), t, 0.02);
  nodes.master.gain.setTargetAtTime(dbToGain(mst), t, 0.02);
}

function meter() {
  const buf = new Float32Array(nodes.analyser.fftSize);
  let peakHold = 0;
  const loop = () => {
    nodes.analyser.getFloatTimeDomainData(buf);
    let ss = 0, pk = 0;
    for (const v of buf) { ss += v * v; pk = Math.max(pk, Math.abs(v)); }
    const rms = 20 * Math.log10(Math.sqrt(ss / buf.length) + 1e-9);
    peakHold = Math.max(pk, peakHold * 0.95);
    const pkDb = 20 * Math.log10(peakHold + 1e-9);
    const pos = (x) => `${Math.max(0, Math.min(100, ((x + 60) / 60) * 100))}%`;
    $("#meterRms").style.width = pos(rms);
    $("#meterPeak").style.left = pos(pkDb);
    $("#meterText").textContent = rms < -90 ? "silence" : `${rms.toFixed(1)} / ${pkDb.toFixed(1)} dBFS`;
    $("#limitLight").classList.toggle("on", nodes.limiter.reduction < -0.5);
    requestAnimationFrame(loop);
  };
  loop();
}

// --- notes: computer keyboard, mouse, MIDI ------------------------------------------------

let nextId = 1;
const keyVoices = new Map();  // source key -> voice id

function noteOn(midi, velocity, source) {
  if (!node) return;
  const { string, fret } = placeNote(midi, data.source.tuning);
  const id = nextId++;
  // the pluck point wanders a little from note to note, as in render_riff's humanizing
  send({ type: "on", frame: 0, id, string, fret, velocity, pluckScale: 1 + 0.06 * gauss() });
  keyVoices.set(source, { id, midi });
  showKey(midi, true);
}

function noteOff(source) {
  const v = keyVoices.get(source);
  if (!v) return;
  keyVoices.delete(source);
  send({ type: "off", frame: 0, id: v.id });
  if (![...keyVoices.values()].some((o) => o.midi === v.midi)) showKey(v.midi, false);
}

// Two rows as on a tracker/DAW: Z row from the base C, Q row an octave up.
const LOWER = ["KeyZ", "KeyS", "KeyX", "KeyD", "KeyC", "KeyV", "KeyG", "KeyB", "KeyH", "KeyN", "KeyJ", "KeyM",
  "Comma", "KeyL", "Period", "Semicolon", "Slash"];
const UPPER = ["KeyQ", "Digit2", "KeyW", "Digit3", "KeyE", "KeyR", "Digit5", "KeyT", "Digit6", "KeyY", "Digit7",
  "KeyU", "KeyI", "Digit9", "KeyO", "Digit0", "KeyP", "BracketLeft", "Equal", "BracketRight"];
const KEYMAP = new Map([...LOWER.map((c, i) => [c, i]), ...UPPER.map((c, i) => [c, i + 12])]);
const LABEL = (c) => ({ Comma: ",", Period: ".", Semicolon: ";", Slash: "/", BracketLeft: "[", Equal: "=",
  BracketRight: "]" }[c] ?? c.replace(/^Key|^Digit/, ""));
const SPAN = 32;
let base = 24;  // C1: the Z row covers C1-E2, the Q row C2-G3

const NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const noteName = (m) => `${NAMES[m % 12]}${Math.floor(m / 12) - 1}`;

function buildPiano() {
  const piano = $("#piano");
  piano.innerHTML = "";
  const whites = [];
  for (let i = 0; i < SPAN; i++) if (![1, 3, 6, 8, 10].includes((base + i) % 12)) whites.push(i);
  const w = 100 / whites.length;
  let wi = 0;
  for (let i = 0; i < SPAN; i++) {
    const m = base + i;
    const black = [1, 3, 6, 8, 10].includes(m % 12);
    const key = document.createElement("div");
    key.className = `key ${black ? "black" : "white"}`;
    key.dataset.midi = m;
    if (black) {
      key.style.left = `calc(${wi * w}% - ${w * 0.3}%)`;
      key.style.width = `${w * 0.6}%`;
    } else {
      key.style.left = `${wi * w}%`;
      key.style.width = `${w}%`;
      wi++;
    }
    const pcs = [...KEYMAP].filter(([, off]) => off === i).map(([c]) => LABEL(c)).join(" ");
    key.innerHTML = `${m % 12 === 0 || m === base ? `<span class="note">${noteName(m)}</span>` : ""}<span class="pc">${pcs}</span>`;
    key.addEventListener("pointerdown", (e) => {
      key.setPointerCapture(e.pointerId);
      noteOn(m, +$("#velocity").value, `mouse${e.pointerId}`);
    });
    const up = (e) => noteOff(`mouse${e.pointerId}`);
    key.addEventListener("pointerup", up);
    key.addEventListener("pointercancel", up);
    piano.append(key);
  }
  $("#octave").textContent = `(${noteName(base)}–${noteName(base + SPAN - 1)})`;
  for (const v of keyVoices.values()) showKey(v.midi, true);
}

function showKey(midi, down) {
  const k = $(`#piano .key[data-midi="${midi}"]`);
  if (k) k.classList.toggle("down", down);
}

function typing(e) {
  const t = e.target;
  return t.tagName === "SELECT" || (t.tagName === "INPUT" && t.type !== "range");
}

window.addEventListener("keydown", (e) => {
  if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.code === "Space") { e.preventDefault(); if (!e.repeat) togglePlay(); return; }
  if (e.code === "Escape") { panic(); return; }
  if (e.code === "ArrowLeft" || e.code === "ArrowRight" || e.code === "ArrowDown" || e.code === "ArrowUp") {
    e.preventDefault();
    if (e.repeat) return;
    const up = e.code === "ArrowRight" || e.code === "ArrowUp";
    base = Math.max(12, Math.min(60, base + (up ? 12 : -12)));
    buildPiano();
    return;
  }
  const off = KEYMAP.get(e.code);
  if (off === undefined) return;
  e.preventDefault();
  if (e.repeat || keyVoices.has(e.code)) return;
  noteOn(base + off, +$("#velocity").value, e.code);
});
window.addEventListener("keyup", (e) => { if (KEYMAP.has(e.code)) noteOff(e.code); });
window.addEventListener("blur", () => { for (const k of [...keyVoices.keys()]) noteOff(k); });

async function initMidi() {
  const el = $("#midi");
  if (!navigator.requestMIDIAccess) { el.textContent = "MIDI: not supported by this browser"; return; }
  try {
    const access = await navigator.requestMIDIAccess();
    const bind = () => {
      const names = [];
      for (const input of access.inputs.values()) {
        names.push(input.name);
        input.onmidimessage = (m) => {
          const [st, note, vel] = m.data;
          const cmd = st & 0xf0;
          const src = `midi${input.id}:${note}`;
          if (cmd === 0x90 && vel > 0) noteOn(note, Math.max(0.05, vel / 127), src);
          else if (cmd === 0x80 || (cmd === 0x90 && vel === 0)) noteOff(src);
        };
      }
      el.textContent = names.length ? `MIDI: ${names.join(", ")}` : "MIDI: no inputs";
    };
    access.onstatechange = bind;
    bind();
  } catch {
    el.textContent = "MIDI: access refused";
  }
}

function panic() {
  stop();
  for (const k of [...keyVoices.keys()]) noteOff(k);
  send({ type: "panic" });
  status("silenced");
}

// --- riff loop -----------------------------------------------------------------------------

const riff = { name: "pedal", bpm: 132, playing: false, step: 0, next: 0, timer: null, sources: new Set() };
let plan = null;

function planRiff(name) {
  const r = data.riffs[name];
  const { events, steps } = parseRiff(r.text);
  const bass = new Array(steps).fill(null);
  for (const e of events) bass[e.step] = e;
  const drums = {};
  for (const [voice, line] of Object.entries(data.drums.patterns[name])) {
    drums[voice] = line.split(/\s+/).filter(Boolean);
  }
  return { steps, bass, drums };
}

function stepSec() { return 60 / riff.bpm / 4; }

function scheduleStep(i, t) {
  const now = ctx.currentTime;
  const ev = plan.bass[i];
  if (ev) {
    // render_riff's humanizing: velocity, timing, length, pluck point
    const vel = Math.min(1, Math.max(0.3, (ev.accent ? 0.95 : 0.78) + 0.04 * gauss()));
    const start = Math.max(now + 0.005, t + 0.004 * gauss());
    const dur = Math.max(0.01, ev.len * stepSec() * 0.92 + 0.006 * gauss());
    const id = nextId++;
    send({ type: "on", frame: Math.round(start * SR), id, string: ev.string, fret: ev.fret,
      velocity: vel, pluckScale: 1 + 0.06 * gauss() });
    send({ type: "off", frame: Math.round((start + dur) * SR), id });
  }
  if (!kit) return;
  for (const [voice, toks] of Object.entries(plan.drums)) {
    const tok = toks[i];
    if (!tok || tok === ".") continue;
    const variants = kit[`${voice}:${tok}`];
    const src = ctx.createBufferSource();
    src.buffer = variants[Math.floor(Math.random() * variants.length)];
    const g = ctx.createGain();
    g.gain.value = Math.min(1.1, Math.max(0.1, 1 + 0.05 * gauss()));
    src.connect(g).connect(nodes.drums);
    const start = Math.max(now, t + 0.002 * gauss());
    src.start(start);
    if (voice === "open" && plan.drums.hat) {
      // an open hat is choked by the next closed hat in the pattern
      const nxt = plan.drums.hat.findIndex((h, j) => j > i && h !== ".");
      if (nxt > 0) {
        const choke = t + (nxt - i) * stepSec();
        g.gain.setValueAtTime(g.gain.value, choke);
        g.gain.linearRampToValueAtTime(0, choke + 0.002);
        src.stop(choke + 0.01);
      }
    }
    riff.sources.add(src);
    src.onended = () => riff.sources.delete(src);
  }
}

function tick() {
  while (riff.next < ctx.currentTime + LOOKAHEAD) {
    scheduleStep(riff.step, riff.next);
    riff.next += stepSec();
    riff.step = (riff.step + 1) % plan.steps;
  }
}

function play() {
  if (!ctx || riff.playing) return;
  plan = planRiff(riff.name);
  riff.step = 0;
  riff.next = ctx.currentTime + 0.08;
  riff.playing = true;
  riff.timer = setInterval(tick, 25);
  tick();
  $("#play").classList.add("on");
  $("#play").textContent = "■ stop";
}

function stop() {
  if (!riff.playing) return;
  clearInterval(riff.timer);
  riff.playing = false;
  send({ type: "stop" });
  for (const s of riff.sources) { try { s.stop(); } catch { /* not started */ } }
  riff.sources.clear();
  $("#play").classList.remove("on");
  $("#play").textContent = "▶ play riff";
}

function togglePlay() { (riff.playing ? stop : play)(); }

function setRiff(name) {
  riff.name = name;
  riff.bpm = data.riffs[name].bpm;
  $("#tempo").value = riff.bpm;
  showTempo();
  updateMixer();
  if (riff.playing) { stop(); play(); }
}

function showTempo() {
  const def = data.riffs[riff.name].bpm;
  $("#tempoOut").textContent = riff.bpm === def ? `${riff.bpm} bpm` : `${riff.bpm} bpm (riff: ${def})`;
}

// --- presets ----------------------------------------------------------------------------

async function refreshPresets(select) {
  try {
    const names = await (await fetch("presets")).json();
    const list = $("#presetList");
    list.innerHTML = `<option value="">load preset…</option>`
      + names.map((n) => `<option>${n.replace(/[<&]/g, "")}</option>`).join("");
    if (select) list.value = select;
  } catch {
    status("presets need gui/serve.py (no preset list from this server)", true);
  }
}

async function loadPreset(name) {
  if (!name) return;
  const r = await fetch(`presets/${encodeURIComponent(name)}`);
  if (!r.ok) { status(`couldn't load ${name}`, true); return; }
  const p = await r.json();
  if (!data.chains[p.chain]) { status(`${name}: unknown chain ${p.chain}`, true); return; }
  state.params[p.chain] = { ...data.chains[p.chain].defaults, ...p.params };
  setChain(p.chain);
  sendParams(p.chain);
  $("#presetName").value = name;
  status(`loaded ${name} (${p.chain})`);
}

async function savePreset() {
  const name = $("#presetName").value.trim();
  if (!/^[A-Za-z0-9][A-Za-z0-9 _-]{0,63}$/.test(name)) {
    status("preset names: letters, digits, space, - and _", true);
    return;
  }
  const body = JSON.stringify({ chain: state.chain, params: state.params[state.chain] });
  try {
    const r = await fetch(`presets/${encodeURIComponent(name)}`, { method: "POST", body,
      headers: { "Content-Type": "application/json" } });
    const res = await r.json();
    if (!r.ok) throw new Error(res.error);
    await refreshPresets(res.saved);
    status(`saved presets/${res.saved}.json — render it offline: `
      + `.venv\\Scripts\\python projects\\02-bass-voice\\render_preset.py ${res.saved}`);
  } catch (err) {
    status(`save failed: ${err.message}`, true);
  }
}

function setChain(name) {
  state.chain = name;
  send({ type: "chain", name });
  drawAll();
}

// --- wiring ----------------------------------------------------------------------------

buildRack();
buildPiano();
drawAll();
for (const name of Object.keys(data.riffs)) $("#riff").append(new Option(name, name));
$("#riff").value = riff.name;
setRiff(riff.name);
refreshPresets();

document.querySelectorAll(".chains button").forEach((b) =>
  b.addEventListener("click", () => setChain(b.dataset.chain)));
$("#play").addEventListener("click", togglePlay);
$("#riff").addEventListener("change", (e) => { setRiff(e.target.value); e.target.blur(); });
$("#tempo").addEventListener("input", (e) => { riff.bpm = +e.target.value; showTempo(); });
$("#tempo").addEventListener("dblclick", () => setRiff(riff.name));
for (const id of ["#balance", "#master", "#velocity"]) $(id).addEventListener("input", updateMixer);
document.querySelectorAll("input[type=range]").forEach((r) => r.addEventListener("change", () => r.blur()));
$("#presetList").addEventListener("change", (e) => { loadPreset(e.target.value); e.target.blur(); });
$("#presetSave").addEventListener("click", savePreset);
$("#presetName").addEventListener("keydown", (e) => { if (e.key === "Enter") savePreset(); });
$("#presetDefaults").addEventListener("click", () => {
  state.params[state.chain] = { ...data.chains[state.chain].defaults };
  drawAll();
  sendParams();
});
$("#startBtn").addEventListener("click", async () => {
  $("#start").classList.add("hidden");
  try {
    await startAudio();
  } catch (err) {
    status(`audio failed to start: ${err.message}`, true);
    console.error(err);
  }
});
