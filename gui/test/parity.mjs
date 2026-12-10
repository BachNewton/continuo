// Node half of parity.py: run the JS port on the same inputs, report errors.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import {
  SR, CLIP_DELAY, EQ, Fuzz, Amp, StringVoice, stringModes, pickupFilter,
  bassCabBands, guitarCabBands, BiteChain, DeepGritChain, Engine,
} from "../dsp.js";
import { parseRiff } from "../riff.js";

const dir = process.argv[2];
const data = JSON.parse(readFileSync(new URL("../data.json", import.meta.url)));
const load = (n) => {
  const b = readFileSync(join(dir, `${n}.f64`));
  return new Float64Array(b.buffer, b.byteOffset, b.length / 8);
};
const rms = (x) => Math.sqrt(x.reduce((s, v) => s + v * v, 0) / x.length);

function blocks(x, fn) {
  const y = Float64Array.from(x);
  for (let i = 0; i < y.length; i += 128) {
    const n = Math.min(128, y.length - i);
    const b = y.subarray(i, i + n);
    fn(b, n);
  }
  return y;
}

// relative error after removing a known delay, skipping the edges
function compare(name, ref, got, delay = 0, tol = 1e-3) {
  const n = ref.length - delay - 2000;
  let e = 0;
  for (let i = 1000; i < n; i++) e += (got[i + delay] - ref[i]) ** 2;
  const rel = Math.sqrt(e / (n - 1000)) / rms(ref.subarray(1000, n));
  const ok = rel < tol;
  console.log(`${ok ? "ok  " : "FAIL"} ${name.padEnd(16)} error ${(20 * Math.log10(rel)).toFixed(1)} dB re RMS`);
  return ok;
}

let pass = true;
const notes = JSON.parse(readFileSync(join(dir, "notes.json")));
notes.forEach(([s, f, v, dur], i) => {
  const ref = load(`note${i}`);
  const out = new Float64Array(ref.length);
  const voice = new StringVoice(stringModes(data.source, data.pluck, s, f, v, data.pluck.from_bridge), 0, 1);
  const rel = Math.round(dur * SR);
  for (let pos = 0; pos < out.length;) {
    let n = Math.min(128, out.length - pos);
    if (pos < rel && pos + n > rel) n = rel - pos;    // split at the release, as the engine does
    if (pos === rel) voice.release = rel;
    voice.render(out, pos, n, pos);
    pos += n;
  }
  // Python truncates each note at duration + tail; compare that span
  const pf = pickupFilter(data.source);
  const y = blocks(out, (b, n) => pf.process(b, n));
  pass = compare(`note ${s}/${f} v${v}`, ref, y, 0, 1e-3) && pass;
});

const di = load("di");
pass = compare("fuzz (bite)", load("fuzz_bite"),
  blocks(di, (() => { const f = new Fuzz({ gainDb: 18, toneHz: 2500 }); return (b, n) => f.process(b, n); })()),
  CLIP_DELAY, 1e-2) && pass;
pass = compare("amp (bite oct)", load("amp_bite"),
  blocks(di, (() => { const a = new Amp({ gainDb: 34, tightHz: 120, trebleDb: 0 }); return (b, n) => a.process(b, n); })()),
  2 * CLIP_DELAY, 1e-2) && pass;
pass = compare("fuzz>amp (deep)", load("fuzz_amp_deep"),
  blocks(di, (() => {
    const f = new Fuzz({ gainDb: 30, toneHz: 4000 }), a = new Amp({ gainDb: 16, tightHz: 90, trebleDb: 0 });
    return (b, n) => { f.process(b, n); a.process(b, n); };
  })()), 3 * CLIP_DELAY, 1e-2) && pass;
pass = compare("bass_cab", load("bass_cab"),
  blocks(di, (() => { const e = new EQ(bassCabBands(5000)); return (b, n) => e.process(b, n); })()), 0, 1e-6) && pass;
pass = compare("guitar_cab", load("guitar_cab"),
  blocks(di, (() => { const e = new EQ(guitarCabBands(7500, 8)); return (b, n) => e.process(b, n); })()), 0, 1e-6) && pass;

// Whole chains, fed the Python DI (raw, before normalizing) with this riff's gains.
for (const chain of ["bite", "deep grit"]) {
  const g = { ...JSON.parse(readFileSync(join(dir, `gains_${chain}.json`))), out: 1 };
  const Chain = chain === "bite" ? BiteChain : DeepGritChain;
  const c = new Chain(data);
  c.set(data.chains[chain].defaults, g, true);
  const main = load("di_raw"), oct = load("di8_raw");
  const y = new Float64Array(main.length);
  const a = new Float64Array(128), b = new Float64Array(128);
  for (let i = 0; i < main.length; i += 128) {
    const n = Math.min(128, main.length - i);
    a.set(main.subarray(i, i + n)); b.set(oct.subarray(i, i + n));
    c.process(a, b, n);
    y.set(a.subarray(0, n), i);
  }
  const delay = chain === "bite" ? 2 * CLIP_DELAY : 3 * CLIP_DELAY;
  pass = compare(`chain ${chain}`, load(`chain_${chain}`), y, delay, 1e-2) && pass;
}

// Real-time cost: the engine playing the pedal riff (busiest), octave voices included.
for (const chain of ["bite", "deep grit"]) {
  const eng = new Engine(data);
  eng.setChain(chain);
  const { events, steps } = parseRiff(data.riffs.pedal.text);
  const stepS = 60 / data.riffs.pedal.bpm / 4;
  let id = 0;
  for (let loop = 0; loop < 2; loop++) {
    for (const e of events) {
      const t = (loop * steps + e.step) * stepS;
      eng.schedule({ type: "on", frame: Math.round(t * SR), id: ++id, string: e.string, fret: e.fret,
        velocity: e.accent ? 0.95 : 0.78, pluckScale: 1 });
      eng.schedule({ type: "off", frame: Math.round((t + e.len * stepS * 0.92) * SR), id });
    }
  }
  const secs = 2 * steps * stepS;
  const out = new Float32Array(128);
  let peak = 0, ss = 0, N = 0;
  const t0 = performance.now();
  for (let f = 0; f < secs * SR; f += 128) {
    eng.process(out, 128, f);
    for (const v of out) {
      if (!Number.isFinite(v)) { console.log("FAIL NaN"); pass = false; break; }
      peak = Math.max(peak, Math.abs(v)); ss += v * v; N++;
    }
  }
  const ms = performance.now() - t0;
  console.log(`cpu  ${chain.padEnd(10)} ${(ms / secs / 10).toFixed(1)}% of one core in real time; ` +
    `output RMS ${(20 * Math.log10(Math.sqrt(ss / N))).toFixed(1)} dBFS, peak ${(20 * Math.log10(peak)).toFixed(1)} dBFS`);
}

process.exit(pass ? 0 : 1);
