// AudioWorklet host for the bass engine in dsp.js. Messages from the page:
//   {type: "init", data}                     data.json contents
//   {type: "chain", name}                    "bite" | "deep grit"
//   {type: "params", chain, params}          Python parameter names -> values
//   {type: "on", frame, id, string, fret, velocity, pluckScale}   frame 0 = now
//   {type: "off", frame, id}
//   {type: "allOff"}   release whatever sounds
//   {type: "stop"}     also drop notes scheduled ahead (the riff loop)
//   {type: "panic"}    silence and reset everything
import { Engine } from "./dsp.js";

class BassProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.engine = null;
    this.buf = new Float32Array(128);
    this.blowups = 0;
    this.port.onmessage = (e) => this.onMessage(e.data);
  }

  onMessage(m) {
    if (m.type === "init") {
      this.engine = new Engine(m.data);
      return;
    }
    const eng = this.engine;
    if (!eng) return;
    const now = currentFrame;
    if (m.type === "chain") eng.setChain(m.name);
    else if (m.type === "params") eng.setParams(m.chain, m.params);
    else if (m.type === "on" || m.type === "off") eng.schedule({ ...m, frame: Math.max(m.frame || 0, now) });
    else if (m.type === "allOff") eng.schedule({ type: "allOff", frame: now });
    else if (m.type === "stop") { eng.events = []; eng.schedule({ type: "allOff", frame: now }); }
    else if (m.type === "panic") eng.panic();
  }

  process(_inputs, outputs) {
    const out = outputs[0][0];
    if (!this.engine || !out) return true;
    const n = out.length;
    if (this.buf.length < n) this.buf = new Float32Array(n);
    this.engine.process(this.buf, n, currentFrame);
    // Output safety: never pass on NaN/Inf; if the engine blows up, reset it.
    let bad = false;
    for (let i = 0; i < n; i++) {
      const x = this.buf[i];
      if (!Number.isFinite(x)) { bad = true; break; }
      out[i] = x > 4 ? 4 : x < -4 ? -4 : x;
    }
    if (bad) {
      out.fill(0);
      this.engine.panic();
      this.port.postMessage({ type: "warning", text: "engine produced NaN/Inf: reset" });
    }
    return true;
  }
}

registerProcessor("continuo-bass", BassProcessor);
