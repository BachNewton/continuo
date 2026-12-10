// Port of continuo/drums.py: each hit is synthesized into a buffer at load time. The
// cymbal's partial set, the Butterworth filters and the kit constants come from data.json,
// so these are the same drums, struck with different noise.
//
// Python synthesizes every hit at its own humanized velocity. Here each pattern token
// (X accent, x normal, g ghost) gets a few pre-rendered variants, and the +-5% velocity
// humanizing is applied as gain at playback.

export const VARIANTS = 4;

export function gauss() {
  let u = 0;
  while (u === 0) u = Math.random();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * Math.random());
}

const noise = (n) => Float64Array.from({ length: n }, gauss);

// scipy.signal.sosfilt: sections [b0 b1 b2 a0 a1 a2], transposed direct form II.
function sosfilt(sos, x) {
  const y = Float64Array.from(x);
  for (const [b0, b1, b2, , a1, a2] of sos) {
    let s1 = 0, s2 = 0;
    for (let i = 0; i < y.length; i++) {
      const xi = y[i];
      const yi = b0 * xi + s1;
      s1 = b1 * xi - a1 * yi + s2;
      s2 = b2 * xi - a2 * yi;
      y[i] = yi;
    }
  }
  return y;
}

function kick(k, vel, sos, sr) {
  const N = Math.floor(0.6 * sr);
  const out = new Float64Array(N);
  let phase = 0;
  const norm = Math.tanh(2.0);
  for (let i = 0; i < N; i++) {
    const t = i / sr;
    const f = k.kick_hz + (k.kick_sweep_hz - k.kick_hz) * Math.exp(-t / 0.025);
    phase += f;  // np.cumsum(f) / sr
    const body = Math.sin((2 * Math.PI * phase) / sr) * Math.exp(-t / k.kick_decay);
    out[i] = Math.tanh(2.0 * body) / norm;
  }
  const n = Math.floor(0.006 * sr);
  const band = sosfilt(sos.kick_click, noise(n));
  for (let i = 0; i < n; i++) {
    const t = i / sr;
    const click = band[i] * Math.exp(-t / 0.0012) * 4
      + Math.sin(2 * Math.PI * 3800 * t) * Math.exp(-t / 0.0015);
    out[i] += k.kick_click * vel * click;
  }
  for (let i = 0; i < N; i++) out[i] *= vel;
  return out;
}

function snare(k, vel, sos, sr) {
  const N = Math.floor(0.6 * sr);
  const wires = sosfilt(sos.snare_wires, noise(N));
  const crack = sosfilt(sos.snare_crack, noise(N));
  const out = new Float64Array(N);
  const partials = [[1.0, 1.0], [1.59, 0.55], [2.14, 0.3]];
  let drop = 0;
  for (let i = 0; i < N; i++) {
    const t = i / sr;
    drop += 1 + 0.08 * Math.exp(-t / 0.01);  // head stretches on impact: brief pitch rise
    let shell = 0;
    for (const [r, a] of partials) {
      shell += a * Math.sin((2 * Math.PI * k.snare_hz * r * drop) / sr) * Math.exp(-t / (k.snare_ring / r));
    }
    out[i] = vel * (0.6 * shell
      + k.snare_wires * vel * wires[i] * Math.exp(-t / k.snare_wire_decay)
      + vel * crack[i] * Math.exp(-t / 0.004) * 1.5);
  }
  return out;
}

function hat(k, vel, sos, sr, partials, open) {
  const decay = open ? k.open_hat_decay : k.hat_decay;
  const N = Math.floor((decay * 6 + 0.01) * sr);
  const f = partials.f.map((x) => x * (1 + 0.002 * gauss()));
  const out = new Float64Array(N);
  for (let j = 0; j < f.length; j++) {
    const a = partials.a[j] * (f[j] / f[0]) ** -(1.2 - vel);  // soft hits lose the top
    const tau = decay * (f[0] / f[j]) ** 0.5;                   // higher partials die faster
    const ph = 2 * Math.PI * Math.random();
    // a damped sinusoid as a rotating phasor
    const w = (2 * Math.PI * f[j]) / sr, r = Math.exp(-1 / (tau * sr));
    const cr = r * Math.cos(w), ci = r * Math.sin(w);
    let zr = a * Math.cos(ph), zi = a * Math.sin(ph);
    for (let i = 0; i < N; i++) {
      out[i] += zi;
      const nr = zr * cr - zi * ci;
      zi = zr * ci + zi * cr;
      zr = nr;
    }
  }
  const scale = 1 / Math.sqrt(f.length);
  const m = Math.floor(0.004 * sr);
  const chick = sosfilt(sos.hat_chick, noise(m));
  const air = sosfilt(sos.hat_air, noise(N));
  for (let i = 0; i < N; i++) {
    const t = i / sr;
    let x = out[i] * scale + air[i] * Math.exp(-t / (decay * 0.7)) * k.hat_noise;
    if (i < m) x += 1.2 * chick[i] * Math.exp(-t / 0.0012);
    out[i] = vel * 0.6 * x;
  }
  return out;
}

const METAL_HZ = [205.3, 304.4, 369.6, 522.7, 540.0, 800.0];

function crash(k, vel, sos, sr) {
  const N = Math.floor(k.crash_decay * 4 * sr);
  const x = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    const t = i / sr;
    let metal = 0;
    for (const f of METAL_HZ) metal += Math.sign(Math.sin(2 * Math.PI * f * 1.7 * t));
    x[i] = 0.2 * metal + gauss();
  }
  const y = sosfilt(sos.crash, x);
  for (let i = 0; i < N; i++) {
    const t = i / sr;
    y[i] = vel * 0.45 * y[i] * Math.exp(-t / k.crash_decay) * (1 - Math.exp(-t / 0.003));
  }
  return y;
}

export function synthHit(voice, vel, d, sr) {
  const k = d.kit, sos = d.sos;
  let x;
  if (voice === "kick") x = kick(k, vel, sos, sr);
  else if (voice === "snare") x = snare(k, vel, sos, sr);
  else if (voice === "hat") x = hat(k, vel, sos, sr, d.hat_partials, false);
  else if (voice === "open") x = hat(k, vel, sos, sr, d.hat_partials, true);
  else if (voice === "crash") x = crash(k, vel, sos, sr);
  else throw new Error(voice);
  const lv = d.levels[voice];
  for (let i = 0; i < x.length; i++) x[i] *= lv;
  return x;
}

// Every (voice, token) the patterns use, VARIANTS renders each, as Float32Arrays.
export async function synthKit(d, sr, onProgress = () => {}) {
  const need = new Set();
  for (const pat of Object.values(d.patterns)) {
    for (const [voice, line] of Object.entries(pat)) {
      for (const tok of line.split(/\s+/)) if (tok && tok !== ".") need.add(`${voice}:${tok}`);
    }
  }
  const kit = {};
  let done = 0;
  for (const key of need) {
    const [voice, tok] = key.split(":");
    kit[key] = [];
    for (let v = 0; v < VARIANTS; v++) {
      kit[key].push(Float32Array.from(synthHit(voice, d.velocity[tok], d, sr)));
    }
    onProgress(++done / need.size);
    await new Promise((r) => setTimeout(r, 0));  // keep the page responsive
  }
  return kit;
}
