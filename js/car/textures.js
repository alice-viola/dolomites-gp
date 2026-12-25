// Procedural textures of the car. Everything is drawn here at start-up, nothing is downloaded.
import * as THREE from 'three';
import { word, fit, width } from './letters.js';
export const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const tex = (c, srgb, rep, aniso = 8) => { const t = new THREE.CanvasTexture(c); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; return t; };
export const rng = s => () => (s = Math.imul(s ^ s >>> 15, 2246822519) + 0x9e3779b9 | 0, ((s ^ s >>> 13) >>> 0) / 4294967296);
/** 1D ramp used as aoMap: the baked occlusion sits in uv1.x, so the stock three.js AO path (diffuse, specular, clearcoat) does the rest. */
export function aoRamp() { const d = new Uint8Array(256 * 4); for (let i = 0; i < 256; i++) d.fill(i, i * 4, i * 4 + 4); const t = new THREE.DataTexture(d, 256, 1); t.minFilter = t.magFilter = THREE.LinearFilter; t.channel = 1; t.needsUpdate = true; return t; }

/** 1x2 lookup on uv1.y for the helmet: G roughness, B metalness; row 0 = shell, row 1 = visor. */
export function visorMap() { const t = new THREE.DataTexture(new Uint8Array([0, 90, 0, 255, 0, 18, 235, 255]), 1, 2); t.channel = 1; t.needsUpdate = true; return t; }

/** 2x2 twill, 4 tows per tile. Returns {map, normalMap, roughnessMap}. */
export function carbon(N = 256) {
  const c = canvas(N, N), n = canvas(N, N), g = c.getContext('2d'), h = n.getContext('2d'), C = g.createImageData(N, N), M = h.createImageData(N, N), r = rng(7), T = N / 4, fib = new Float32Array(N * 4); for (let i = 0; i < fib.length; i++) fib[i] = r();
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const i = Math.floor(x / T), j = Math.floor(y / T), warp = ((i + j) & 3) < 2, u = x / T - i, v = y / T - j, a = warp ? u : v, k = (y * N + x) * 4; let s = (warp ? (((i + j) & 3) === 0 ? v : v + 1) : (((i + j) & 3) === 2 ? 1 - u + 1 : 1 - u)) / 2; if (!warp) s = (((i + j) & 3) === 2 ? u : u + 1) / 2;
    const f = fib[(warp ? x : y) + (warp ? 0 : N)], nx = (a - .5) * 1.15 + (f - .5) * .30, lift = (s - .5) * .34, edge = Math.min(a, 1 - a, s * 2, 2 - 2 * s), dark = Math.min(1, .45 + edge * 7), b = 26 * dark * (.80 + .4 * f) * (warp ? 1.06 : .94);
    C.data[k] = b; C.data[k + 1] = b * 1.02; C.data[k + 2] = b * 1.08; C.data[k + 3] = 255; let X = warp ? nx : lift, Y = warp ? lift : nx; const l = 1 / Math.hypot(X, Y, 1); M.data[k] = 127.5 + 127.5 * X * l; M.data[k + 1] = 127.5 - 127.5 * Y * l; M.data[k + 2] = 127.5 + 127.5 * l; M.data[k + 3] = 255; }
  g.putImageData(C, 0, 0); h.putImageData(M, 0, 0); return { map: tex(c, true, true), normalMap: tex(n, false, true) };
}

/** Trim sheet: flat swatches plus a few drawn areas. Returns colour and data textures (R glow mask, G roughness, B metalness). */
export function trimSheet(L) {
  const S = L.size, c = canvas(S, S), m = canvas(S, S), g = c.getContext('2d'), h = m.getContext('2d'), rm = (r, k) => `rgb(0,${Math.round(r * 255)},${Math.round(k * 255)})`, R = L.reg, r = rng(3); g.fillStyle = '#111'; g.fillRect(0, 0, S, S); h.fillStyle = rm(.6, 0); h.fillRect(0, 0, S, S);
  Object.values(L.sw).forEach(([hex, ro, me], i) => { const x = i % L.per * L.cell, y = Math.floor(i / L.per) * L.cell; g.fillStyle = hex; g.fillRect(x, y, L.cell, L.cell); h.fillStyle = rm(ro, me); h.fillRect(x, y, L.cell, L.cell); });
  const rect = (n, col, ro, me) => { const [x, y, w, H] = R[n]; g.fillStyle = col; g.fillRect(x, y, w, H); h.fillStyle = rm(ro, me); h.fillRect(x, y, w, H); return [x, y, w, H]; };
  { const [x, y, w, H] = rect('heat', '#8f8a84', .3, 1), q = g.createLinearGradient(x, 0, x + w, 0); [[0, '#5b4a3c'], [.12, '#6d5136'], [.25, '#8c6a3c'], [.38, '#7a4a62'], [.52, '#3d4f8a'], [.66, '#6f86a0'], [.8, '#a39a86'], [1, '#6a5a4a']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(x, y, w, H); }
  { const [x, y, w, H] = rect('rad', '#101113', .6, .5); for (let i = 0; i < 32; i++) { g.fillStyle = '#2c2e31'; g.fillRect(x, y + i * 8, w, 3); for (let j = 0; j < 64; j++) { g.fillStyle = (i + j) & 1 ? '#1d1e21' : '#0a0a0b'; g.fillRect(x + j * 4, y + i * 8 + 3, 2, 5); } } }
  { const [x, y, w, H] = rect('disc', '#2a2a2c', .5, .1); for (let i = 0; i < 700; i++) { g.fillStyle = `rgba(${r() < .5 ? '70,70,74' : '12,12,13'},.35)`; g.fillRect(x, y + r() * H, w, 1); } for (let i = 0; i < 8; i++) for (let j = 0; j < 3; j++) { g.fillStyle = '#050505'; g.beginPath(); g.arc(x + (i + .5 + j * .33) * w / 8, y + (j + .8) * H / 4.4, 5, 0, 7); g.fill(); }
    h.globalCompositeOperation = 'lighter'; const q = h.createLinearGradient(0, y, 0, y + H); [[0, 120], [.14, 235], [.45, 215], [.78, 120], [1, 20]].forEach(([p, v]) => q.addColorStop(p, `rgb(${v},0,0)`)); h.fillStyle = q; h.fillRect(x, y, w, H); h.globalCompositeOperation = 'source-over';   // hottest in the outer half of the friction ring
    for (let i = 0; i < 90; i++) { h.fillStyle = `rgba(0,128,26,${.05 + r() * .22})`; h.fillRect(x, y + r() * H, w, 1 + r() * 2); } for (let i = 0; i < 8; i++) for (let j = 0; j < 3; j++) { h.fillStyle = 'rgba(40,128,26,.9)'; h.beginPath(); h.arc(x + (i + .5 + j * .33) * w / 8, y + (j + .8) * H / 4.4, 5, 0, 7); h.fill(); } }
  { const [x, y, w, H] = rect('gear', '#5c070a', .22, 0); for (let i = 0; i < 8; i++) for (let j = 0; j < 6; j++) { const a = x + (i + .5) * w / 8, b = y + (j + .5) * H / 6, q = g.createRadialGradient(a, b, 1, a, b, 15); q.addColorStop(0, '#ff6a50'); q.addColorStop(.35, '#d3151a'); q.addColorStop(1, '#4a0508'); g.fillStyle = q; g.beginPath(); g.arc(a, b, 14, 0, 7); g.fill(); const k = h.createRadialGradient(a, b, 1, a, b, 15); k.addColorStop(0, 'rgb(255,56,0)'); k.addColorStop(.5, 'rgb(150,56,0)'); k.addColorStop(1, 'rgb(36,56,0)'); h.fillStyle = k; h.fillRect(a - w / 16, b - H / 12, w / 8, H / 6); } }
  { // steering wheel face, 17 cm square: twill, bezel, button labels, rotary scales. X, Y: metres in the wheel plane -> pixels
    const [x, y, w] = rect('dash', '#131416', .42, 0), k = w / .17, X = v => x + (v + .085) * k, Y = v => y + (.085 - v) * k, txt = (t, a, b, H, fill) => { const n = width(t, .16) * H; word(g, t, X(a) - n / 2, Y(b) - H / 2, H, { fill, skew: 0, track: .16 }); }, line = (col, lw, ...p) => { g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); p.forEach(([a, b], i) => g[i ? 'lineTo' : 'moveTo'](X(a), Y(b))); g.stroke(); };
    for (let i = 0; i < 64; i++) for (let j = 0; j < 64; j++) if ((i + j) % 4 < 2) { g.fillStyle = '#1b1c1f'; g.fillRect(x + i * 8, y + j * 8, 8, 8); h.fillStyle = rm(.32, 0); h.fillRect(x + i * 8, y + j * 8, 8, 8); }
    g.fillStyle = '#08090a'; g.fillRect(X(-.0475), Y(.0630), .095 * k, .0575 * k); line('#ffcb00', 2, [-.0475, .0630], [.0475, .0630], [.0475, .0055], [-.0475, .0055], [-.0475, .0630]); line('#e9e9e4', 1.5, [-.034, .0665], [.034, .0665]);
    [[-.060, .0470, 'PIT'], [.060, .0470, 'NEUT'], [-.060, .0250, 'RADIO'], [.060, .0250, 'LIMIT'], [-.060, .0030, 'DRINK'], [.060, .0030, 'OIL'], [-.060, -.0190, 'BURN'], [.060, -.0190, 'MARK'], [0, -.0060, 'V10']].forEach(([a, b, t]) => txt(t, a, b, t === 'V10' ? 13 : 7.5, t === 'V10' ? '#ffcb00' : '#e9e9e4'));
    [[-.042, 'TC'], [0, 'DIFF'], [.042, 'MIX']].forEach(([a, t], n) => { for (let i = -5; i < 6; i++) { const f = i * .42, s = Math.sin(f), c = Math.cos(f); line(i > 2 ? ['#4aa3ff', '#ffcb00', '#ff4a3a'][n] : '#e9e9e4', 2, [a + s * .0168, -.034 + c * .0168], [a + s * .0190, -.034 + c * .0190]); } txt(t, a, -.0530, 8, '#ffcb00'); }); txt('TRENTO', 0, .0745, 9, '#e9e9e4'); }
  // screw heads and warning labels
  const K = L.stk, at = (n, f) => { const [x, y, w, H] = K[n]; for (const q of [g, h]) { q.save(); q.beginPath(); q.rect(x, y, w, H); q.clip(); q.translate(x, y); f(q, q === g, w, H); q.restore(); } }, disc = (q, x, y, r, f) => { q.fillStyle = f; q.beginPath(); q.arc(x, y, r, 0, 7); q.fill(); };
  at('screw', (q, a, w) => { q.fillStyle = a ? '#0a0b0d' : rm(.7, 0); q.fillRect(0, 0, w, w); disc(q, 32, 32, 25, a ? '#8e9298' : rm(.30, 1)); disc(q, 32, 32, 21, a ? '#a6aab0' : rm(.26, 1)); q.fillStyle = a ? '#0c0c0e' : rm(.8, 0); q.beginPath(); for (let i = 0; i < 6; i++) q.lineTo(32 + 12 * Math.cos(i * Math.PI / 3 + .3), 32 + 12 * Math.sin(i * Math.PI / 3 + .3)); q.fill(); });
  at('estop', (q, a, w) => { q.fillStyle = a ? '#e9e9e4' : rm(.35, 0); q.fillRect(0, 0, w, w); disc(q, 64, 64, 58, a ? '#c01414' : rm(.35, 0)); disc(q, 64, 64, 47, a ? '#e9e9e4' : rm(.35, 0)); if (a) word(q, 'E', 36, 32, 64, { fill: '#c01414', skew: 0 }); });
  at('flash', (q, a, w) => { q.fillStyle = a ? '#0b2f9c' : rm(.35, 0); q.fillRect(0, 0, w, w); if (a) { q.fillStyle = '#e9e9e4'; q.beginPath(); q.moveTo(64, 8); q.lineTo(122, 116); q.lineTo(6, 116); q.closePath(); q.fill(); q.fillStyle = '#c01414'; q.beginPath(); q.moveTo(70, 34); q.lineTo(50, 74); q.lineTo(66, 74); q.lineTo(54, 106); q.lineTo(84, 64); q.lineTo(68, 64); q.lineTo(78, 34); q.closePath(); q.fill(); } });
  at('nostep', (q, a, w, H) => { q.fillStyle = a ? '#f0b010' : rm(.4, 0); q.fillRect(0, 0, w, H); if (a) { q.strokeStyle = '#111'; q.lineWidth = 4; q.strokeRect(4, 4, w - 8, H - 8); fit(q, 'NO STEP', 14, 14, w - 28, H - 28, { fill: '#111', skew: 0 }); } });
  at('jack', (q, a, w, H) => { q.fillStyle = a ? '#e9e9e4' : rm(.4, 0); q.fillRect(0, 0, w, H); if (a) fit(q, 'LIFT HERE', 8, 14, w - 16, H - 28, { fill: '#c01414', skew: 0 }); });
  return { map: tex(c, true), rm: tex(m, false) };
}

/** Tyre: u runs half way round (repeat 2), v 0..0.46 = sidewall from shoulder to bead, 0.5..1 = tread.
 *  Returns map, data (R height, G roughness) and blur = the map averaged around the wheel, used at speed. */
export function tyre() {
  const W = 2048, H = 1024, c = canvas(W, H), g = c.getContext('2d'), d = canvas(W, H), h = d.getContext('2d'), r = rng(11), Y = v => H * (1 - v), dat = (a, b) => `rgb(${a},${b},0)`; g.fillStyle = '#262627'; g.fillRect(0, 0, W, H); h.fillStyle = dat(110, 178); h.fillRect(0, 0, W, H);
  // tread: scrubbed rubber, lighter in the running band, marbles and drag streaks along the rolling direction
  { const t = g.createLinearGradient(0, 0, 0, H / 2); [[0, '#252526'], [.10, '#302f2f'], [.5, '#353433'], [.90, '#302f2f'], [1, '#252526']].forEach(([p, k]) => t.addColorStop(p, k)); g.fillStyle = t; g.fillRect(0, 0, W, H / 2); h.fillStyle = dat(110, 226); h.fillRect(0, 0, W, H / 2);
    for (let i = 0; i < 5200; i++) { const k = 26 + r() * 48 | 0, x = r() * W, y = r() * H / 2, l = 20 + r() * r() * 260, w = 1 + r() * 2; g.fillStyle = `rgba(${k},${k},${k - 1},${.10 + r() * .22})`; g.fillRect(x, y, l, w); if (x + l > W) g.fillRect(x - W, y, l, w); }
    for (let i = 0; i < 2600; i++) { const x = r() * W, y = r() * H / 2, q = 1 + r() * 2.2; g.fillStyle = r() < .6 ? 'rgba(16,16,16,.55)' : 'rgba(84,82,78,.35)'; g.fillRect(x, y, q * 1.6, q); h.fillStyle = dat(r() < .5 ? 60 : 160, 235); h.fillRect(x, y, q * 1.6, q); } }
  // sidewall: concentric mould ribs, scuffed shoulder, bead protector
  for (let i = 0; i < 1500; i++) { const k = 28 + r() * 26 | 0; g.fillStyle = `rgba(${k},${k},${k},.16)`; g.fillRect(r() * W, Y(r() * .46), 60 + r() * 300, 1.5); }
  { const t = g.createLinearGradient(0, Y(0), 0, Y(.09)); t.addColorStop(0, 'rgba(56,55,54,.9)'); t.addColorStop(1, 'rgba(40,40,40,0)'); g.fillStyle = t; g.fillRect(0, Y(.09), W, Y(0) - Y(.09)); }
  const rib = (v, w, a, b) => { h.fillStyle = dat(a, b); h.fillRect(0, Y(v) - w / 2, W, w); }; for (const v of [.092, .100, .108]) rib(v, 3, 190, 150); rib(.332, 10, 205, 140); rib(.345, 4, 60, 190); rib(.375, 6, 185, 150); rib(.405, 14, 200, 150); g.fillStyle = 'rgba(12,12,12,.6)'; g.fillRect(0, Y(.345) - 2, W, 4);
  for (let i = 0; i < 128; i++) { h.fillStyle = dat(150, 165); h.fillRect(i * 16, Y(.327), 5, Y(.300) - Y(.327)); }
  // lettering is drawn upside down: letter tops point to the tread
  const put = (t, x, v, H_, o) => { for (const [q, f, L] of [[g, o.fill, 0], [h, dat(235, 128), 0]]) { q.save(); q.translate(x, Y(v)); q.rotate(Math.PI); const w = width(t, o.track ?? .13) * H_ * (o.sx ?? 1); word(q, t, -w / 2, -H_ / 2, H_, { ...o, fill: f }); q.restore(); } };
  put('PAGANELLA', 1160, .212, 128, { fill: '#e9e7df', sx: .96, track: .15 }); put('CORSA', 330, .243, 58, { fill: '#e2ab12', track: .18 }); put('330-660 R13', 330, .172, 34, { fill: '#a9a8a3', skew: 0 }); put('V10 SOFT', 1160, .118, 26, { fill: '#8f8e8a', skew: 0, track: .2 });
  for (const [x, y, k] of [[1930, .212, 1]]) for (const q of [g, h]) { q.save(); q.translate(x, Y(y)); q.rotate(Math.PI); q.fillStyle = q === g ? '#e2ab12' : dat(235, 128); q.beginPath(); q.moveTo(-74, 60); q.lineTo(-22, -34); q.lineTo(-2, -6); q.lineTo(30, -64); q.lineTo(84, 60); q.lineTo(50, 60); q.lineTo(28, 2); q.lineTo(2, 42); q.lineTo(-20, 16); q.lineTo(-44, 60); q.closePath(); q.fill(); q.restore(); }
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(30,30,30,${r() * .5})`; g.fillRect(r() * W, Y(.13 + r() * .16), 2 + r() * 22, 1 + r() * 2); }   // worn paint
  // average around the circumference by repeated halving
  let q = c; for (let w = W / 2; w >= 1; w /= 2) { const n = canvas(w, H), k = n.getContext('2d'); k.drawImage(q, 0, 0, w, H); q = n; }
  const m = tex(c, true, true, 16), D = tex(d, false, true, 8), B = tex(q, true, false, 4); m.repeat.x = D.repeat.x = 2; return { map: m, data: D, blur: B };
}

/** Woven cloth normal map. */
export function cloth(N = 64) {
  const c = canvas(N, N), g = c.getContext('2d'), M = g.createImageData(N, N); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const X = Math.sin(x / N * 4 * Math.PI) * .35, Y = Math.sin(y / N * 4 * Math.PI) * .35, l = 1 / Math.hypot(X, Y, 1), k = (y * N + x) * 4; M.data[k] = 127.5 + 127.5 * X * l; M.data[k + 1] = 127.5 + 127.5 * Y * l; M.data[k + 2] = 127.5 + 127.5 * l; M.data[k + 3] = 255; } g.putImageData(M, 0, 0); return tex(c, false, true);
}

/** Steering wheel display: top part = fixed artwork, bottom row = 12 glyphs (N 1..7 are gears, 0..9 speed): order 0-9, N, blank. */
export function screen() {
  const c = canvas(1024, 1024), g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 1024); const H = 548, G = '#7fe8a8', D = '#2f6a4a'; g.fillStyle = '#04120b'; g.fillRect(0, 0, 1024, H); g.strokeStyle = D; g.lineWidth = 4; g.strokeRect(10, 10, 1004, H - 20); g.beginPath(); g.moveTo(360, 20); g.lineTo(360, H - 90); g.moveTo(664, 20); g.lineTo(664, H - 90); g.moveTo(14, H - 88); g.lineTo(1010, H - 88); g.stroke();
  const T = (t, x, y, h, f = G, o) => word(g, t, x, y, h, { fill: f, skew: 0, track: .16, ...o }); T('SPEED', 40, 40, 34, D); T('KM/H', 40, 340, 34, D); T('GEAR', 450, 40, 30, D); T('OIL', 690, 44, 34, D); T('104', 850, 40, 46); T('H2O', 690, 134, 34, D); T('98', 880, 130, 46); T('FUEL', 690, 224, 34, D); T('38', 880, 220, 46, '#ffd24a'); T('MAP', 690, 314, 34, D); T('6', 924, 310, 46); T('TC 3', 40, H - 66, 40, '#ffd24a'); T('DIFF 5', 330, H - 66, 40); T('BB 57.5', 650, H - 66, 40);
  [...'0123456789N'].forEach((k, i) => { const w = 1024 / 12, q = 200, x = i * w; const s = (w - 14) / (width(k) * q); word(g, k, x + 7 + (w - 14 - width(k) * q * Math.min(s, .5)) / 2, 800, q, { fill: '#fff', skew: 0, sx: Math.min(s, .5), r: .12 }); });
  return tex(c, false, false, 8);
}

// ------------------------------------------------------------------ decal sheet: R = white paint, G = yellow paint, B = dark paint (masks, so edges never fringe)
const W = '#f00', Y = '#0f0', K = '#00f';
/** Flame / feather: cubic centre line p0..p3 with a tapering width. */
export function flame(g, p, w, col, { gap = 0, tip = .9, root = .35, n = 26 } = {}) {
  const L = [], R = []; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t, b = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t], d = [-3 * u * u, 3 * u * u - 6 * u * t, 6 * u * t - 3 * t * t, 3 * t * t]; let x = 0, y = 0, dx = 0, dy = 0; for (let k = 0; k < 4; k++) { x += b[k] * p[k * 2]; y += b[k] * p[k * 2 + 1]; dx += d[k] * p[k * 2]; dy += d[k] * p[k * 2 + 1]; } const l = Math.hypot(dx, dy) || 1, q = w * (root + (1 - root) * Math.sin(Math.min(1, t * 2.2) * Math.PI / 2)) * Math.pow(1 - t, tip); L.push([x - dy / l * q, y + dx / l * q]); R.push([x + dy / l * q, y - dx / l * q]); }
  g.beginPath(); [...L, ...R.reverse()].forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); if (gap) { g.strokeStyle = '#000'; g.lineWidth = gap * 2; g.lineJoin = 'round'; g.stroke(); } g.fillStyle = col; g.fill();
}
/** Original drawing: an eagle made of flames, beak to the right, box 1024 x 640. */
function eagle(g) {
  const f = (p, w, c = Y, o) => flame(g, p, w, c, { gap: 6, ...o }), both = (p, w, o) => { f(p, w, Y, o); flame(g, p.map((v, i) => v + (i < 2 ? (i ? 2 : -14) : 0)), w * .30, W, { root: .1, tip: 1.1 }); };
  // tail
  both([470, 470, 330, 520, 190, 500, 30, 590], 30); both([480, 490, 360, 560, 250, 560, 120, 632], 26); both([440, 455, 300, 470, 170, 440, 10, 505], 26);
  // wing feathers, back to front
  const F = [[560, 420, 400, 440, 210, 370, 20, 420], [575, 395, 410, 390, 220, 300, 14, 330], [595, 365, 440, 335, 250, 225, 24, 236], [615, 335, 480, 280, 300, 150, 62, 142], [640, 305, 520, 230, 370, 85, 130, 60], [668, 285, 575, 190, 450, 45, 225, 8], [700, 275, 640, 170, 545, 40, 350, 0]];
  F.forEach((p, i) => both(p, 34 - Math.abs(i - 3) * 1.5));
  // body, breast plumes
  f([905, 205, 800, 300, 700, 430, 420, 478], 66, Y, { root: .55, tip: .75 }); flame(g, [846, 262, 775, 340, 690, 410, 500, 452], 20, W, { root: .2 }); flame(g, [800, 330, 735, 400, 660, 440, 540, 462], 11, '#000', { root: .2 });
  // talons
  both([610, 470, 650, 520, 700, 545, 770, 530], 17); both([590, 480, 625, 545, 670, 585, 740, 588], 17); both([565, 485, 585, 555, 620, 610, 680, 632], 16);
  // neck plumes and head
  both([850, 200, 770, 190, 720, 150, 640, 170], 20); both([865, 165, 800, 130, 750, 90, 670, 92], 18); both([885, 140, 840, 95, 800, 50, 730, 34], 16);
  g.beginPath(); g.moveTo(850, 205); g.bezierCurveTo(840, 130, 890, 95, 940, 108); g.bezierCurveTo(985, 118, 1012, 150, 1018, 205); g.bezierCurveTo(1004, 186, 982, 180, 962, 188); g.bezierCurveTo(975, 205, 972, 222, 955, 236); g.bezierCurveTo(945, 215, 925, 214, 905, 236); g.bezierCurveTo(890, 250, 860, 240, 850, 205); g.closePath(); g.strokeStyle = '#000'; g.lineWidth = 10; g.stroke(); g.fillStyle = W; g.fill();
  g.beginPath(); g.moveTo(950, 122); g.bezierCurveTo(990, 126, 1012, 152, 1018, 205); g.bezierCurveTo(1002, 184, 980, 176, 952, 186); g.closePath(); g.fillStyle = Y; g.fill(); g.beginPath(); g.moveTo(900, 146); g.lineTo(942, 152); g.lineTo(922, 164); g.closePath(); g.fillStyle = '#000'; g.fill();
}
export function decals(A) {
  const S = 2048, c = canvas(S, S), g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, S, S);
  const box = (n, f) => { const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); f(w, h); g.restore(); };
  box('trento', (w, h) => { fit(g, 'TRENTO', 20, 26, w - 40, h - 86, { fill: W }); flame(g, [w - 30, h - 24, w * .7, h - 36, w * .35, h - 8, 10, h - 30], 13, Y, { root: .7 }); });
  box('bondone', (w, h) => fit(g, 'BONDONE', 20, 24, w - 40, h - 48, { fill: W }));
  box('trento2', (w, h) => fit(g, 'TRENTO', 30, 34, w - 60, h - 68, { fill: K }));
  box('eagle', () => eagle(g));
  box('ten', (w, h) => fit(g, '10', 16, 20, w - 32, h - 40, { fill: K, stroke: .06, line: W, track: .24, r: .2 })); box('ten2', (w, h) => fit(g, '10', 16, 20, w - 32, h - 40, { fill: W, track: .22, r: .2 }));
  box('v10', (w, h) => { fit(g, 'V10', 14, 14, w - 28, h * .62, { fill: W }); fit(g, '3.0 90', 60, h * .78, w - 130, h * .16, { fill: Y }); });
  box('fersina', (w, h) => fit(g, 'FERSINA', 14, 20, w - 28, h - 40, { fill: Y }));
  box('adige', (w, h) => fit(g, 'ADIGE', 10, 10, w - 20, h - 20, { fill: K }));
  box('tyrebrand', (w, h) => { g.fillStyle = W; g.beginPath(); g.roundRect(6, 14, w - 12, h - 28, 26); g.fill(); fit(g, 'PAGANELLA', 30, 32, w - 60, h - 64, { fill: K }); });
  for (const [n, t, k] of [['marzola', 'MARZOLA', W], ['calisio', 'CALISIO', W], ['vigolana', 'VIGOLANA', W], ['tn', 'TN 38100', W]]) box(n, (w, h) => fit(g, t, 10, 14, w - 20, h - 28, { fill: k }));
  return tex(c, false, false, 16);
}
