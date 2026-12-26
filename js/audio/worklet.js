// AudioWorklet shell around the DSP. Port messages in: a Float32Array is one packed game state (pack() in mixer-dsp.js), objects carry event, view, engine, volume, tune, meter or stop.
// processorOptions.script replays a prepared run without messages: OfflineAudioContext renders of it match tools/audio/render.mjs to within a few hundredths of a dB (Chrome and node round some maths differently).
import { GameSound, FIELDS } from './mixer-dsp.js';

class TrentoSound extends AudioWorkletProcessor {
  constructor({ processorOptions: o = {} }) {
    super(); this.g = new GameSound(sampleRate); this.on = true; this.view = 'chase'; this.vol = {}; this.engine = 'v10'; this.script = o.script; this.si = 0; this.ei = 0; this.spare = new Float32Array(128);
    this.busy = 0; this.n = 0; this.slow = 0; this.meter = false; if (o.engine) this.motor(o.engine); if (o.view) this.look(o.view, true); this.port.onmessage = e => this.take(e.data);
  }
  look(v, snap) { this.view = v; this.g.setView(v, snap); }
  motor(e) { this.engine = e; this.g.setEngine(e); }
  take(d) {
    const { g } = this;
    if (d instanceof Float32Array) g.setState(d); else if (d.event) g.event(d.event, d.strength, d.pan); else if (d.view) this.look(d.view, d.snap); else if (d.engine) this.motor(d.engine);
    else if (d.volume) { Object.assign(this.vol, d.volume); g.setVolume(d.volume); } else if (d.tune) g.tune(d.tune); else if ('meter' in d) this.meter = d.meter; else if (d.stop) this.on = false;
  }
  play(s) {                                                                                  // scripted run
    const n = FIELDS.length; while (this.si < s.times.length && s.times[this.si] <= currentTime + 1e-9) { this.g.setState(s.states.slice(this.si * n, this.si * n + n)); while (this.ei < s.events.length && s.events[this.ei][0] === this.si) this.g.event(...s.events[this.ei++].slice(1)); this.si++; }
  }
  process(_, [out]) {
    if (this.script) this.play(this.script);
    const l = out[0], r = out[1] || this.spare, t = Date.now(); this.g.process(l, r, l.length); this.busy += Date.now() - t; this.n += l.length;
    if (l[0] !== l[0]) { this.g = new GameSound(sampleRate); this.g.setEngine(this.engine); this.g.setView(this.view, true); this.g.setVolume(this.vol); l.fill(0); r.fill(0); }      // never stay stuck on a NaN
    if (this.n > sampleRate * .5) {                                                          // Date.now() has only 1 ms steps, but its average over half a second is honest
      const load = this.busy / (this.n / sampleRate * 1000); this.busy = this.n = 0; this.slow = load > .55 ? this.slow + 1 : 0;
      if (this.slow > 3 && !this.script) { this.slow = -20; if (this.g.economy()) this.port.postMessage({ economy: true }); }
      if (this.meter) this.port.postMessage({ load });
    }
    return this.on;
  }
}
registerProcessor('trento-sound', TrentoSound);
