// Real-time port of continuo/bass.py (modal string + pickup) and continuo/fx.py (fuzz,
// amp, cabinets), with the two round-3 chains. Shared by the AudioWorklet (worklet.js)
// and the offline checks (gui/test/). Parameter names and defaults follow the Python.
//
// Differences from the Python, all deliberate:
//  - Stages that Python rms-normalizes over a whole render use fixed gains measured from
//    the Python renders (data.json, built by build_data.py), with dial curves on top.
//  - The 8x oversampling filters are the same FIR as scipy's resample_poly, but causal:
//    each clip stage delays by 20 samples, and parallel paths are delay-matched.
//  - The pitch glide is applied per processing segment (<= 128 samples) with the exact
//    phase at segment ends, instead of per sample.

export const SR = 48000;

// --- RBJ biquads (fx.biquad) ---------------------------------------------------------

export function biquadCoefs(kind, f, q = 0.707, gainDb = 0, sr = SR) {
  const A = 10 ** (gainDb / 40);
  const w0 = (2 * Math.PI * f) / sr;
  const cw = Math.cos(w0), sw = Math.sin(w0);
  const alpha = sw / (2 * q);
  let b, a;
  if (kind === "lowpass") {
    b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2];
    a = [1 + alpha, -2 * cw, 1 - alpha];
  } else if (kind === "highpass") {
    b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2];
    a = [1 + alpha, -2 * cw, 1 - alpha];
  } else if (kind === "peak") {
    b = [1 + alpha * A, -2 * cw, 1 - alpha * A];
    a = [1 + alpha / A, -2 * cw, 1 - alpha / A];
  } else if (kind === "lowshelf" || kind === "highshelf") {
    const s = kind === "lowshelf" ? 1 : -1;
    const sq = 2 * Math.sqrt(A) * alpha;
    b = [A * ((A + 1) - s * (A - 1) * cw + sq),
         s * 2 * A * ((A - 1) - s * (A + 1) * cw),
         A * ((A + 1) - s * (A - 1) * cw - sq)];
    a = [(A + 1) + s * (A - 1) * cw + sq,
         -s * 2 * ((A - 1) + s * (A + 1) * cw),
         (A + 1) + s * (A - 1) * cw - sq];
  } else {
    throw new Error(kind);
  }
  return [b[0] / a[0], b[1] / a[0], b[2] / a[0], a[1] / a[0], a[2] / a[0]];
}

// Second-order section, transposed direct form II (what scipy's sosfilt uses).
export class Biquad {
  constructor(coefs) {
    this.s1 = 0; this.s2 = 0;
    this.set(coefs);
  }
  set(c) {
    [this.b0, this.b1, this.b2, this.a1, this.a2] = c;
  }
  process(buf, n) {
    const { b0, b1, b2, a1, a2 } = this;
    let s1 = this.s1, s2 = this.s2;
    for (let i = 0; i < n; i++) {
      const x = buf[i];
      const y = b0 * x + s1;
      s1 = b1 * x - a1 * y + s2;
      s2 = b2 * x - a2 * y;
      buf[i] = y;
    }
    // Flush denormals: a decaying filter state can reach them after long silence.
    this.s1 = Math.abs(s1) < 1e-25 ? 0 : s1;
    this.s2 = Math.abs(s2) < 1e-25 ? 0 : s2;
  }
  reset() { this.s1 = 0; this.s2 = 0; }
}

// A chain of bands, like fx.eq: [kind, f, q, gainDb?] each.
export class EQ {
  constructor(bands) {
    this.filters = bands.map((b) => new Biquad(biquadCoefs(...b)));
  }
  update(bands) {
    bands.forEach((b, i) => this.filters[i].set(biquadCoefs(...b)));
  }
  process(buf, n) {
    for (const f of this.filters) f.process(buf, n);
  }
  reset() { for (const f of this.filters) f.reset(); }
}

// --- oversampled clipping (fx.oversampled, fx.clip_stage) ----------------------------

function besselI0(x) {
  let sum = 1, term = 1;
  for (let k = 1; k < 60; k++) {
    term *= (x / (2 * k)) ** 2;
    sum += term;
    if (term < 1e-17 * sum) break;
  }
  return sum;
}

// scipy.signal.firwin(numtaps, cutoff, window=("kaiser", beta)), cutoff relative to Nyquist.
export function firwin(numtaps, cutoff, beta) {
  const h = new Float64Array(numtaps);
  const M = (numtaps - 1) / 2;
  const i0b = besselI0(beta);
  let sum = 0;
  for (let n = 0; n < numtaps; n++) {
    const m = n - M;
    const x = cutoff * m;
    const sinc = x === 0 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x);
    const r = 2 * n / (numtaps - 1) - 1;
    const w = besselI0(beta * Math.sqrt(Math.max(0, 1 - r * r))) / i0b;
    h[n] = cutoff * sinc * w;
    sum += h[n];
  }
  for (let n = 0; n < numtaps; n++) h[n] /= sum;
  return h;
}

const OS = 8;                                         // the Python oversamples 8x
const FIR = firwin(2 * 10 * OS + 1, 1 / OS, 5.0);     // resample_poly's default filter
export const CLIP_DELAY = (FIR.length - 1) / OS;      // 20 samples per clip stage

// One gain stage: upsample 8x, shape, downsample 8x. `bias` makes clipping asymmetric
// (even harmonics); `hard` blends from tanh towards hard clipping.
export class ClipStage {
  constructor(gainDb = 0, bias = 0, hard = 0) {
    const taps = FIR.length;
    this.K = Math.ceil(taps / OS);
    // Polyphase upsampler: phase p uses taps p, p+8, ... scaled by 8 (resample_poly's h*up).
    this.phases = [];
    for (let p = 0; p < OS; p++) {
      const ph = new Float64Array(this.K);
      for (let k = 0; k < this.K; k++) ph[k] = k * OS + p < taps ? FIR[k * OS + p] * OS : 0;
      this.phases.push(ph);
    }
    this.down = FIR;
    this.xh = new Float64Array(2 * this.K);  // input history, doubled to avoid wrapping
    this.xi = 0;
    this.hl = 256;                           // high-rate history ring (>= taps), power of 2
    this.hh = new Float64Array(2 * this.hl);
    this.hi = 0;
    this.set(gainDb, bias, hard);
  }
  set(gainDb, bias, hard) {
    this.g = 10 ** (gainDb / 20);
    this.bias = bias;
    this.hard = hard;
    const hb = Math.max(-1, Math.min(1, bias));
    this.offset = (1 - hard) * Math.tanh(bias) + hard * hb;
  }
  process(buf, n) {
    const { K, phases, xh, hh, hl, down, g, bias, hard, offset } = this;
    const taps = down.length;
    const soft = 1 - hard;
    for (let i = 0; i < n; i++) {
      // push input sample (history newest-first at xh[xi..xi+K))
      this.xi = (this.xi - 1 + K) % K;
      const xi = this.xi;
      xh[xi] = buf[i];
      xh[xi + K] = buf[i];
      for (let p = 0; p < OS; p++) {
        const ph = phases[p];
        let u = 0;
        for (let k = 0; k < K; k++) u += ph[k] * xh[xi + k];
        const v = g * u + bias;
        const c = v > 1 ? 1 : v < -1 ? -1 : v;
        const s = (hard === 0 ? Math.tanh(v) : soft * Math.tanh(v) + hard * c) - offset;
        // high-rate history newest-first at hh[hi..hi+taps)
        this.hi = (this.hi - 1 + hl) & (hl - 1);
        hh[this.hi] = s;
        hh[this.hi + hl] = s;
        if (p === 0) {
          // Output aligned to the first (p = 0) high-rate sample of this input: an exact
          // 20-sample delay. Its 7 newer neighbours are in the history by the next input.
          this.pending = this.hi;
        }
      }
      // Downsample: y[n] = sum_j h[j] s[nL - j], where s[nL] is the p = 0 sample above.
      const base = this.pending;
      let y = 0;
      for (let j = 0; j < taps; j++) y += down[j] * hh[base + j];
      buf[i] = y;
    }
  }
  reset() {
    this.xh.fill(0); this.hh.fill(0);
  }
}

// Integer delay line, to line up parallel paths with different numbers of clip stages.
export class Delay {
  constructor(n) { this.n = n; this.buf = new Float64Array(Math.max(1, n)); this.i = 0; }
  process(buf, len) {
    if (this.n === 0) return;
    const d = this.buf, n = this.n;
    for (let k = 0; k < len; k++) {
      const y = d[this.i];
      d[this.i] = buf[k];
      buf[k] = y;
      this.i = (this.i + 1) % n;
    }
  }
  reset() { this.buf.fill(0); }
}

// fx.fuzz: thin the input a little, clip very hard and asymmetrically, tone low-pass.
export class Fuzz {
  constructor({ gainDb = 32, toneHz = 2200, bias = 0.35 } = {}) {
    this.pre = new EQ([["highpass", 70, 0.7], ["peak", 800, 0.8, 4]]);
    this.clip = new ClipStage(gainDb, bias, 0.6);
    this.post = new EQ([["highpass", 30, 0.7], ["lowpass", toneHz, 0.6]]);
    this.bias = bias;
  }
  setGain(gainDb) { this.clip.set(gainDb, this.bias, 0.6); }
  process(buf, n) { this.pre.process(buf, n); this.clip.process(buf, n); this.post.process(buf, n); }
  reset() { this.pre.reset(); this.clip.reset(); this.post.reset(); }
}

// fx.amp: two clip stages with filters between them, low cut before the gain, tone stack.
export class Amp {
  constructor({ gainDb = 24, tightHz = 120, midsDb = 3, trebleDb = -2 } = {}) {
    this.midsDb = midsDb;
    this.pre = new EQ([["highpass", tightHz, 0.7], ["peak", 700, 0.7, 3]]);
    this.c1 = new ClipStage(gainDb * 0.5, 0.15, 0);
    this.mid = new EQ([["highpass", 60, 0.7], ["lowpass", 6000, 0.7]]);
    this.c2 = new ClipStage(gainDb * 0.5, -0.1, 0);
    this.post = new EQ(this.postBands(trebleDb));
  }
  postBands(trebleDb) {
    return [["highpass", 30, 0.7], ["lowshelf", 120, 0.7, 2],
            ["peak", 800, 0.8, this.midsDb], ["highshelf", 3000, 0.7, trebleDb]];
  }
  set({ gainDb, tightHz, trebleDb }) {
    this.pre.update([["highpass", tightHz, 0.7], ["peak", 700, 0.7, 3]]);
    this.c1.set(gainDb * 0.5, 0.15, 0);
    this.c2.set(gainDb * 0.5, -0.1, 0);
    this.post.update(this.postBands(trebleDb));
  }
  process(buf, n) {
    this.pre.process(buf, n);
    this.c1.process(buf, n);
    this.mid.process(buf, n);
    for (let i = 0; i < n; i++) buf[i] *= 1.5;
    this.c2.process(buf, n);
    this.post.process(buf, n);
  }
  reset() { for (const s of [this.pre, this.c1, this.mid, this.c2, this.post]) s.reset(); }
}

export const bassCabBands = (top) => [
  ["highpass", 38, 0.8], ["peak", 90, 1.0, 3], ["peak", 450, 1.2, -2],
  ["peak", 1800, 1.5, 3], ["lowpass", top, 0.7], ["lowpass", top * 1.12, 0.7]];

export const guitarCabBands = (top, presence) => [
  ["highpass", 75, 0.9], ["peak", 110, 1.2, 4], ["peak", 2500, 1.2, presence],
  ["peak", 4200, 3.0, -6], ["lowpass", top, 0.7], ["lowpass", top * 1.25, 0.7]];

// --- the string (bass.note) ----------------------------------------------------------

function sincx(x) { return x === 0 ? 1 : Math.sin(x) / x; }

export const midiHz = (m) => 440 * 2 ** ((m - 69) / 12);

// Modes of one plucked note: frequencies, amplitudes and decay rates (bass.note).
export function stringModes(src, pluck, string, fret, velocity, fromBridge) {
  const length = src.scale * 2 ** (-fret / 12);
  const f0 = midiHz(src.tuning[string] + fret);
  const B = src.inharmonicity[string] * (src.scale / length) ** 2;
  const nModes = Math.floor(src.max_partial_hz / f0);
  const limit = Math.min(src.max_partial_hz, 0.45 * SR);
  const p = fromBridge / length, q = src.pickup_from_bridge / length;
  const fn = [], amp = [], sigma = [], mute = [];
  const vscale = velocity * (0.6 + 0.4 * velocity);
  for (let n = 1; n <= nModes; n++) {
    const f = n * f0 * Math.sqrt(1 + B * n * n);
    if (!(f < limit)) continue;
    let a = Math.sin(n * Math.PI * p) / (n * n)
      * sincx(n * Math.PI * pluck.width / (2 * length))
      / Math.sqrt(1 + (f / pluck.hardness_hz) ** 2)
      * Math.sin(n * Math.PI * q)
      * sincx(n * Math.PI * src.pickup_width / (2 * length))
      * n;
    a *= vscale;
    if (f > 3000) a *= Math.sqrt(velocity);
    const t60 = src.sustain_t60[string] / (1 + (f / pluck.damping_hz) ** 2);
    fn.push(f);
    amp.push(a);
    sigma.push(6.91 / t60);
    mute.push(6.91 / (pluck.mute_t60 / (1 + f / 400)));
  }
  return {
    fn: Float64Array.from(fn), amp: Float64Array.from(amp),
    sigma: Float64Array.from(sigma), mute: Float64Array.from(mute),
    glide: pluck.pitch_glide * velocity * velocity, tau: pluck.glide_tau,
  };
}

const TAIL = 0.3;       // render_riff renders each note's release this long, then cuts it
const CULL = 1e-6;      // modes below -120 dB of the loudest are dropped

// One sounding note. Each mode is a damped sinusoid evaluated as a rotating phasor,
// re-anchored to the exact analytic phase and envelope at the start of every segment.
export class StringVoice {
  constructor(modes, startFrame, id) {
    this.m = modes;
    this.start = startFrame;
    this.id = id;
    this.release = Infinity;          // frame of note-off
    this.alive = new Uint8Array(modes.fn.length).fill(1);
    let peak = 0;
    for (const a of modes.amp) peak = Math.max(peak, Math.abs(a));
    this.floor = peak * CULL;
    this.done = modes.fn.length === 0;
  }
  warp(t) {
    const { glide, tau } = this.m;
    return t + glide * tau * (1 - Math.exp(-t / tau));
  }
  // Add `len` samples starting at absolute frame `frame` into out[off..]. Segments never
  // straddle the note's start or release (the engine splits at events).
  render(out, off, len, frame) {
    const t0 = (frame - this.start) / SR;
    if (t0 < 0) return;
    const held = frame < this.release;
    const dur = held ? Infinity : (this.release - this.start) / SR;
    if (!held && t0 - dur > TAIL) { this.done = true; return; }
    const { fn, amp, sigma, mute } = this.m;
    const w0 = this.warp(t0), w1 = this.warp(t0 + len / SR);
    const heldT = Math.min(t0, dur), relT = Math.max(t0 - dur, 0);
    let any = false;
    for (let k = 0; k < fn.length; k++) {
      if (!this.alive[k]) continue;
      const env = Math.exp(-sigma[k] * heldT - mute[k] * relT);
      const a = amp[k] * env;
      if (Math.abs(a) < this.floor) { this.alive[k] = 0; continue; }
      any = true;
      const ph = 2 * Math.PI * fn[k] * w0;
      const dph = (2 * Math.PI * fn[k] * (w1 - w0)) / len;
      const r = Math.exp(-(held ? sigma[k] : mute[k]) / SR);
      const cr = r * Math.cos(dph), ci = r * Math.sin(dph);
      let zr = a * Math.cos(ph), zi = a * Math.sin(ph);
      for (let i = 0; i < len; i++) {
        out[off + i] += zi;
        const nr = zr * cr - zi * ci;
        zi = zr * ci + zi * cr;
        zr = nr;
      }
    }
    if (!any) this.done = true;
  }
}

// The pickup coil's resonance and a DC-blocking high-pass (bass.pickup_filter).
export function pickupFilter(src) {
  return new EQ([["lowpass", src.pickup_resonance_hz, src.pickup_q],
                 ["highpass", 25, Math.SQRT1_2]]);
}

// --- string placement for keyboard and MIDI -------------------------------------------

// The riff notation names a string and fret. A keyboard note doesn't, so play it where a
// bassist in drop D would: the highest string whose open note is at or below it (lowest
// fret). Below the low D, the D string is "detuned" by a negative fret.
export function placeNote(midi, tuning) {
  for (let s = tuning.length - 1; s >= 0; s--) {
    if (midi >= tuning[s]) return { string: s, fret: midi - tuning[s] };
  }
  return { string: 0, fret: midi - tuning[0] };
}

// --- gains: Python's rms_normalize, as fixed gains with dial curves --------------------

function interp(grid, ys, x, logx) {
  const X = (v) => (logx ? Math.log(v) : v);
  if (x <= grid[0]) return ys[0];
  const last = grid.length - 1;
  if (x >= grid[last]) return ys[last];
  let i = 0;
  while (grid[i + 1] < x) i++;
  const u = (X(x) - X(grid[i])) / (X(grid[i + 1]) - X(grid[i]));
  return ys[i] * (ys[i + 1] / ys[i]) ** u;   // geometric: gains move in dB
}

export function stageGains(chainData, params) {
  const g = { ...chainData.gains };
  for (const [dial, curve] of Object.entries(chainData.curves)) {
    const v = params[dial] ?? chainData.defaults[dial];
    const logx = dial.endsWith("_hz");
    for (const [stage, ys] of Object.entries(curve.stages)) {
      // a level of exactly 0 has no finite normalizing gain change worth chasing
      if (ys.some((y) => !(y > 0) || !isFinite(y))) continue;
      g[stage] *= interp(curve.grid, ys, v, logx);
    }
  }
  return g;
}

// Gains glide over one block so turning a dial doesn't click.
class SmoothGain {
  constructor(v) { this.v = v; this.target = v; }
  apply(buf, n) {
    const a = this.v, b = this.target;
    if (a === b) { for (let i = 0; i < n; i++) buf[i] *= a; return; }
    for (let i = 0; i < n; i++) buf[i] *= a + ((b - a) * (i + 1)) / n;
    this.v = b;
  }
}

// --- the round-3 chains ------------------------------------------------------------------

// bite: Royal Blood direction. Fuzzed DI into a bass cab, plus the octave-up path through
// a high-gain amp and guitar cab, lows high-passed at 55 Hz.
export class BiteChain {
  constructor(data) {
    this.data = data;
    this.usesOctave = true;
    this.fuzz = new Fuzz({ gainDb: 18, toneHz: 2500 });
    this.lowCab = new EQ(bassCabBands(5000));
    this.lowDelay = new Delay(CLIP_DELAY);   // fuzz has 1 clip stage, the amp has 2
    this.amp = new Amp({ gainDb: 34, tightHz: 120, trebleDb: 0 });
    this.octCab = new EQ(guitarCabBands(7500, 8));
    this.hp = new EQ([["highpass", 55, 0.9], ["highpass", 55, 0.6]]);
    this.g = {};
    for (const k of ["di", "fuzz", "low", "di8", "oct", "out"]) this.g[k] = new SmoothGain(1);
    this.octLevel = new SmoothGain(0.85);
    this.tmp = new Float64Array(128);
  }
  set(p, gains, init = false) {
    this.fuzz.setGain(p.fuzz_gain_db);
    this.lowCab.update(bassCabBands(p.cab_top_hz));
    this.amp.set({ gainDb: p.amp_gain_db, tightHz: p.tight_hz, trebleDb: 0 });
    this.octCab.update(guitarCabBands(7500, p.presence_db));
    for (const k in this.g) { this.g[k].target = gains[k]; if (init) this.g[k].v = gains[k]; }
    this.octLevel.target = p.octave_level;
    if (init) this.octLevel.v = p.octave_level;
  }
  // main, oct: pickup-filtered DI of the two voices. Result in main.
  process(main, oct, n) {
    const g = this.g;
    g.di.apply(main, n);
    this.fuzz.process(main, n);
    g.fuzz.apply(main, n);
    this.lowCab.process(main, n);
    g.low.apply(main, n);
    this.lowDelay.process(main, n);
    g.di8.apply(oct, n);
    this.amp.process(oct, n);
    this.octCab.process(oct, n);
    g.oct.apply(oct, n);
    this.octLevel.apply(oct, n);
    for (let i = 0; i < n; i++) main[i] += oct[i];
    this.hp.process(main, n);
    g.out.apply(main, n);
  }
  reset() {
    for (const s of [this.fuzz, this.lowCab, this.lowDelay, this.amp, this.octCab, this.hp]) s.reset();
  }
}

// deep grit: Muse direction. A clean low-passed DI for the sub, plus fuzz into amp into a
// bass cab.
export class DeepGritChain {
  constructor(data) {
    this.data = data;
    this.usesOctave = false;
    this.lp = new EQ([["lowpass", 160, 0.7], ["lowpass", 160, 0.7]]);
    this.cleanCab = new EQ(bassCabBands(6000));
    this.cleanDelay = new Delay(3 * CLIP_DELAY);  // the dirty path has 3 clip stages
    this.fuzz = new Fuzz({ gainDb: 30, toneHz: 4000 });
    this.amp = new Amp({ gainDb: 16, tightHz: 90, trebleDb: 0 });
    this.dirtyCab = new EQ(bassCabBands(6000));
    this.g = {};
    for (const k of ["di", "clean", "dirty", "dirty2", "out"]) this.g[k] = new SmoothGain(1);
    this.cleanLevel = new SmoothGain(0.9);
    this.tmp = new Float64Array(128);
  }
  set(p, gains, init = false) {
    this.cleanCab.update(bassCabBands(p.cab_top_hz));
    this.dirtyCab.update(bassCabBands(p.cab_top_hz));
    this.fuzz.setGain(p.fuzz_gain_db);
    this.amp.set({ gainDb: p.amp_gain_db, tightHz: p.tight_hz, trebleDb: p.treble_db });
    for (const k in this.g) { this.g[k].target = gains[k]; if (init) this.g[k].v = gains[k]; }
    this.cleanLevel.target = p.clean_level;
    if (init) this.cleanLevel.v = p.clean_level;
  }
  process(main, _oct, n) {
    const g = this.g, c = this.tmp;
    g.di.apply(main, n);
    for (let i = 0; i < n; i++) c[i] = main[i];
    this.lp.process(c, n);
    g.clean.apply(c, n);
    this.cleanLevel.apply(c, n);
    this.cleanCab.process(c, n);
    this.cleanDelay.process(c, n);
    this.fuzz.process(main, n);
    this.amp.process(main, n);
    g.dirty.apply(main, n);
    this.dirtyCab.process(main, n);
    g.dirty2.apply(main, n);
    for (let i = 0; i < n; i++) main[i] = c[i] + 0.9 * main[i];
    g.out.apply(main, n);
  }
  reset() {
    for (const s of [this.lp, this.cleanCab, this.cleanDelay, this.fuzz, this.amp, this.dirtyCab]) s.reset();
  }
}

// --- the engine: voices, events, chain ------------------------------------------------

// Monophonic: a new note releases the one sounding, whose mute tail rings on under it
// (as the Python riff renderer sums overlapping notes).
export class Engine {
  constructor(data) {
    this.data = data;
    this.src = data.source;
    this.pluck = data.pluck;
    this.voices = [];       // main path
    this.octVoices = [];    // octave path: the same notes, 12 frets up
    this.events = [];       // sorted by frame
    this.pickMain = pickupFilter(this.src);
    this.pickOct = pickupFilter(this.src);
    this.chains = { "bite": new BiteChain(data), "deep grit": new DeepGritChain(data) };
    this.chainName = "bite";
    this.params = {};
    for (const name of Object.keys(this.chains)) this.setParams(name, data.chains[name].defaults, true);
    this.main = new Float64Array(128);
    this.oct = new Float64Array(128);
  }
  get chain() { return this.chains[this.chainName]; }
  setParams(chainName, params, init = false) {
    const cd = this.data.chains[chainName];
    const p = { ...cd.defaults, ...params };
    this.params[chainName] = p;
    this.chains[chainName].set(p, stageGains(cd, p), init);
  }
  setChain(name) {
    if (name === this.chainName || !this.chains[name]) return;
    this.chainName = name;
    this.chain.reset();
  }
  // ev: {frame, type: "on"|"off", id, string, fret, velocity, pluckScale}
  schedule(ev) {
    let i = this.events.length;
    while (i > 0 && this.events[i - 1].frame > ev.frame) i--;
    this.events.splice(i, 0, ev);
  }
  allOff(frame) {
    for (const v of [...this.voices, ...this.octVoices]) v.release = Math.min(v.release, frame);
  }
  panic() {
    this.events = []; this.voices = []; this.octVoices = [];
    this.pickMain.reset(); this.pickOct.reset();
    for (const c of Object.values(this.chains)) c.reset();
  }
  apply(ev) {
    const f = ev.frame;
    if (ev.type === "on") {
      this.allOff(f);
      const p = this.params[this.chainName];
      const fb = p.from_bridge * (ev.pluckScale ?? 1);
      const v = Math.max(0, Math.min(1, ev.velocity));
      this.voices.push(new StringVoice(
        stringModes(this.src, this.pluck, ev.string, ev.fret, v, fb), f, ev.id));
      if (this.chain.usesOctave) {
        this.octVoices.push(new StringVoice(
          stringModes(this.src, this.pluck, ev.string, ev.fret + 12, v, fb), f, ev.id));
      }
    } else if (ev.type === "off") {
      for (const v of [...this.voices, ...this.octVoices]) {
        if (v.id === ev.id && v.release > f) v.release = f;
      }
    } else if (ev.type === "allOff") {
      this.allOff(f);
    }
  }
  // Render n (<= 128) samples starting at absolute frame `frame` into out (Float32Array).
  process(out, n, frame) {
    const main = this.main, oct = this.oct;
    main.fill(0, 0, n); oct.fill(0, 0, n);
    let pos = 0;
    while (pos < n) {
      while (this.events.length && this.events[0].frame <= frame + pos) {
        const ev = this.events.shift();
        this.apply({ ...ev, frame: Math.max(ev.frame, frame + pos) });
      }
      const next = this.events.length ? this.events[0].frame - frame : n;
      const end = Math.min(n, Math.max(next, pos + 1));
      for (const v of this.voices) v.render(main, pos, end - pos, frame + pos);
      for (const v of this.octVoices) v.render(oct, pos, end - pos, frame + pos);
      pos = end;
    }
    this.voices = this.voices.filter((v) => !v.done);
    this.octVoices = this.octVoices.filter((v) => !v.done);
    this.pickMain.process(main, n);
    this.pickOct.process(oct, n);
    this.chain.process(main, oct, n);
    for (let i = 0; i < n; i++) out[i] = main[i];
  }
}
