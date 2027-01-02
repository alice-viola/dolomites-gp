// Main-thread side of the sound. Everything is synthesised in js/audio/worklet.js; this file only packs and posts the game state.
//   const audio = await GameAudio.create(new AudioContext({ latencyHint: 'interactive', sampleRate: 48000 }));      // after a user gesture
//   audio.update(state) every frame, audio.event('downshift'), audio.setView('tcam')
// Without updates for half a second the sound fades out by itself, except in the 'menu' view, which idles on its own.
import { FIELDS, VIEWS, pack } from './mixer-dsp.js'; import { ENGINES } from './engines.js';

export class GameAudio {
  static async create(ctx, options = {}) {
    try { await ctx.audioWorklet.addModule(new URL('./worklet.js', import.meta.url)); return new GameAudio(ctx, true, options); } catch (e) { console.warn('No sound: AudioWorklet is not available here (it needs https or localhost).', e); return new GameAudio(ctx, false, options); }
  }
  constructor(ctx, ok, { destination = ctx.destination, ...processorOptions } = {}) {
    this.ctx = ctx; this.ok = ok; this.buf = new Float32Array(FIELDS.length); this.last = Date.now(); this.view = 'chase'; this.out = ctx.createGain(); this.out.connect(destination); if (ok) this.start(processorOptions);
  }
  start(processorOptions) {
    const n = this.node = new AudioWorkletNode(this.ctx, 'trento-sound', { numberOfInputs: 0, outputChannelCount: [2], processorOptions }); n.connect(this.out); this.onmeter = null; n.port.onmessage = e => this.onmeter?.(e.data);
    n.onprocessorerror = () => { console.warn('Audio processor stopped, starting a new one'); n.disconnect(); if ((this.crashes = (this.crashes || 0) + 1) < 4) { this.start({}); if (this.engine) this.setEngine(this.engine); this.setView(this.view, true); if (this.vol) this.setVolume(this.vol); } };
  }
  post(m) { if (this.ok) this.node.port.postMessage(m); }
  // s: see FIELDS and pack() in mixer-dsp.js; missing values get sensible defaults. trackside.radialSpeed is positive when the car moves away.
  update(s) {
    const now = Date.now(), dt = s.dt || Math.min(.1, (now - this.last) / 1000); this.last = now; pack(s, this.buf); this.buf[FIELDS.length - 1] = dt; this.post(this.buf);
  }
  event(name, strength = 1, pan = 0) { this.post({ event: name, strength, pan }); }
  setView(view, snap = false) { if (VIEWS[view]) { this.view = view; this.post({ view, snap }); } }
  setEngine(name) { if (ENGINES[name]) { this.engine = name; this.post({ engine: name }); } }      // 'v10' (default), 'four' (the 600), 'gp' (the 500 two-stroke), 'rotary' (the endurance car), 'flat6' (the GT car) 'rally' (the two litre turbo), 'turbo4' (the smaller new rally car) 'rally1' (the two larger ones) or 'turbo5' (the five-cylinder of the eighties), see engines.js
  setVolume(volume) { this.vol = { ...this.vol, ...volume }; this.post({ volume }); }         // { master, engine, effects, ambience }, 0..1 (up to 2)
  tune(t) { this.post({ tune: t }); }                                                        // { k: engine constants, view: values of the current view }, see dev/audio.html
  meter(cb) { this.onmeter = cb; this.post({ meter: !!cb }); }                               // twice a second: { load } = share of one core
  // both may come when a newer sound has already closed this one
  async suspend() { if (this.ctx.state === 'closed') return; const { gain } = this.out, t = this.ctx.currentTime; gain.cancelScheduledValues(t); gain.setTargetAtTime(0, t, .02); await new Promise(r => setTimeout(r, 120)); if (gain.value < .5 && this.ctx.state !== 'closed') await this.ctx.suspend().catch(() => { }); }
  async resume() { if (this.ctx.state === 'closed') return; await this.ctx.resume().catch(() => { }); const { gain } = this.out, t = this.ctx.currentTime; gain.cancelScheduledValues(t); gain.setTargetAtTime(1, t, .03); }
  dispose() { this.post({ stop: true }); this.node?.disconnect(); this.out.disconnect(); }
}
