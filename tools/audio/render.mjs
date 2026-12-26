// Offline renders with the game's own DSP: node tools/audio/render.mjs [outDir] [scenario ...]
// Prints peak, RMS, crest factor and the CPU share of one core for every scenario.
import { GameSound, FIELDS } from '../../js/audio/mixer-dsp.js';
import { SCENARIOS, script, wav } from './scenarios.mjs';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

export function render(name, { view, opt, sr = 48000 } = {}) {
  const s = script(name, sr), g = new GameSound(sr), n = s.sec * sr | 0, L = new Float32Array(n), R = new Float32Array(n), l = new Float32Array(128), r = new Float32Array(128), k = FIELDS.length;
  g.setEngine(s.engine); g.setView(view || s.view, true); opt?.(g); let si = 0, ei = 0, busy = 0n;
  for (let i = 0; i < n; i += 128) {
    while (si < s.times.length && s.times[si] <= i / sr + 1e-9) { g.setState(s.states.slice(si * k, si * k + k)); while (ei < s.events.length && s.events[ei][0] === si) g.event(...s.events[ei++].slice(1)); si++; }
    const t0 = process.hrtime.bigint(); g.process(l, r, 128); busy += process.hrtime.bigint() - t0; const m = Math.min(128, n - i); L.set(l.subarray(0, m), i); R.set(r.subarray(0, m), i);
  }
  return { L, R, cpu: Number(busy) / 1e9 / s.sec * 100 };
}

if (process.argv[1]?.endsWith('render.mjs')) {
  const dir = process.argv[2] || 'audio-out', pick = process.argv.slice(3); mkdirSync(dir, { recursive: true });
  for (const name of pick.length ? pick : Object.keys(SCENARIOS)) {
    const { L, R, cpu } = render(name); let pk = 0, e = 0, bad = 0; for (let i = 0; i < L.length; i++) { const a = L[i], b = R[i]; if (!(Math.abs(a) < 2 && Math.abs(b) < 2)) bad++; pk = Math.max(pk, Math.abs(a), Math.abs(b)); e += a * a + b * b; }
    const rms = Math.sqrt(e / L.length / 2), dB = x => (20 * Math.log10(x + 1e-9)).toFixed(1).padStart(6); writeFileSync(join(dir, name + '.wav'), Buffer.from(wav(L, R))); console.log(name.padEnd(15), 'peak', dB(pk), 'rms', dB(rms), 'crest', dB(pk / rms), 'cpu', cpu.toFixed(1) + '%', bad ? `BAD ${bad}` : '');
  }
}
