// Two-stroke GP bike of the class of 1994, "Brenta 500". createGp() -> { group, dims, update(state), proxy(mat), dispose() }, used exactly like createBike(). See tools/gp for the baker.
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. Chassis points, materials and the way of moving are those of the 600 (./bike.js); own are shape, pictures and the four exhausts.
import * as THREE from 'three';
import { loadPack, toGeometry } from './load.js';
import * as TX from './textures.js';
import { word, width } from './letters.js';
import { ZF, ZR, RF, RR, AX, HEAD, PIV, ARM, GRIP, BAR, B, NB, mul, about, tex, fit, take, release, patch, sheet, paintMaterial, trimMaterial, tyreMaterial, clearMaterial, dashMaterial, coarseMaterial } from './bike.js';

const { abs, min, max, asin, PI } = Math, clamp = (x, a, b) => x < a ? a : x > b ? b : x, m0 = new Float32Array(16), m1 = new Float32Array(16);
const WHITE = '#f4f5f2', INK = '#0a0a0c', YEL = '#ffc60c', RED = '#c80d12';
/** Words, numbers and stickers in colour with alpha, 2048 x 1024. All names are invented. */
function decals(A) {
  const c = TX.canvas(2048, 1024), g = c.getContext('2d'), box = (n, f) => { if (!A[n]) return; const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); f(w, h); g.restore(); };
  const T = (t, x, y, w, h, f, o) => fit(g, t, x, y, w, h, f, { wide: 1.6, ...o }), poly = (f, ...P) => { g.fillStyle = f; g.beginPath(); P.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x, y)); g.closePath(); g.fill(); }, peaks = (x, y, w, h, f) => poly(f, ...[[0, 1], [.16, .42], [.25, .60], [.42, 0], [.52, .30], [.60, .16], [.78, .66], [.85, .52], [1, 1]].map(([a, b]) => [x + a * w, y + b * h]));
  box('big', (w, h) => slab(g, 'BRENTA', 0, h * .02, w, h * .96, WHITE));
  box('num', (w, h) => heavy(g, w, h, .06)); box('tnum', (w, h) => heavy(g, w, h, .20));
  box('vigo', (w, h) => T('VIGOLANA', w * .01, h * .08, w * .98, h * .84, '#e2e4e6', { track: .12 }));
  box('yel', (w, h) => { g.fillStyle = WHITE; g.beginPath(); g.roundRect(w * .03, h * .02, w * .94, h * .96, 34); g.fill(); g.save(); g.clip(); g.fillStyle = YEL; g.fillRect(0, 0, w, h * .63); g.restore(); peaks(w * .12, h * .12, w * .76, h * .44, INK); poly(YEL, [w * .44, h * .12], [w * .50, h * .25], [w * .56, h * .20], [w * .53, h * .10]); T('ORSO', w * .12, h * .70, w * .76, h * .20, INK, { skew: 0 }); });
  box('tank', (w, h) => slab(g, 'BRENTA', 0, h * .04, w, h * .92, WHITE)); box('five', (w, h) => T('500', w * .04, h * .08, w * .92, h * .84, WHITE)); box('arm', (w, h) => plain(g, 'DolomitesGP', w * .01, h * .02, w * .98, h * .96, WHITE)); box('small', (w, h) => { g.fillStyle = YEL; g.fillRect(0, 0, w, h * .62); g.fillStyle = WHITE; g.fillRect(0, h * .62, w, h * .38); peaks(w * .16, h * .14, w * .68, h * .36, INK); });
  const t = tex(c, true); t.premultiplyAlpha = true; return t;
}
/** One line of plain heavy type, capitals and small letters, filling the box; the name of the game is always written DolomitesGP. */
function plain(g, t, x, y, w, h, fill) {
  g.save(); g.font = 'italic 900 200px "Helvetica Neue", Arial, sans-serif'; g.textBaseline = 'alphabetic'; g.fillStyle = fill; const m = g.measureText(t), a = m.actualBoundingBoxLeft, W = a + m.actualBoundingBoxRight, U = m.actualBoundingBoxAscent, H = U + m.actualBoundingBoxDescent; g.translate(x, y); g.scale(w / W, h / H); g.fillText(t, a, U); g.restore();
}
/** The number 94 in heavy plain digits, filling w x h, leaning by the share k. */
function heavy(g, w, h, k) {
  const W = 1.62, s = (w * .98 - k * h * .96) / (W * h * .96), H = h * .96; g.save(); g.translate(w * .01 + k * H, h * .02); g.transform(1, 0, -k, 1, 0, 0); g.scale(H * s, H); g.fillStyle = WHITE;
  g.beginPath(); g.roundRect(0, 0, .76, .64, .25); g.roundRect(.25, .185, .26, .27, .11); g.fill('evenodd'); g.beginPath(); g.moveTo(.76, .30); g.lineTo(.76, .60); g.bezierCurveTo(.76, .88, .60, 1, .32, 1); g.lineTo(.06, 1); g.lineTo(.06, .79); g.lineTo(.28, .79); g.bezierCurveTo(.44, .79, .51, .74, .51, .58); g.lineTo(.51, .30); g.closePath(); g.fill();
  g.translate(.82, 0); g.beginPath(); [[.40, 0], [.69, 0], [.69, .585], [.80, .585], [.80, .80], [.69, .80], [.69, 1], [.42, 1], [.42, .80], [0, .80], [0, .60]].forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x, y)); g.closePath(); g.moveTo(.42, .285); g.lineTo(.225, .585); g.lineTo(.42, .585); g.closePath(); g.fill('evenodd'); g.restore();
}
/** Heavy letters with square serifs, drawn for the big name on the side: every glyph is a set of filled bars in a box of height 1. */
const SLAB = (() => { const a = .31, f = .165, S = (x, w) => [[x, 0, w, f], [x, 1 - f, w, f]], q = (...p) => p; return {      // bars [x, y, w, h], polygons [[x, y], ...], bowls { b: [x, y, w, h, thickness] }
  B: { w: 1.02, r: [[.07, 0, a, 1], [0, 0, .5, f], [0, 1 - f, .5, f]], b: [[.20, 0, .74, .56, .235], [.20, .44, .84, .56, .25]] }, R: { w: 1.10, r: [[.07, 0, a, 1], [0, 0, .5, f], [0, 1 - f, .42, f], [.72, 1 - f, .38, f]], b: [[.20, 0, .81, .60, .235]], p: [q([.42, .50], [.76, .50], [1.04, 1], [.68, 1])] },
  E: { w: .94, r: [[.07, 0, a, 1], [0, 0, .90, .20], [0, .80, .94, .20], [.2, .405, .46, .19], [.74, 0, .16, .345], [.78, .655, .16, .345], [.55, .34, .12, .32]] }, N: { w: 1.16, r: [[.08, 0, .23, 1], [.85, 0, .23, 1], [0, 0, .34, f], [0, 1 - f, .38, f], [.78, 0, .38, f]], p: [q([.02, 0], [.42, 0], [1.08, 1], [.70, 1])] },
  T: { w: 1.02, r: [[.355, 0, a, 1], [0, 0, 1.02, .20], [0, 0, .16, .38], [.86, 0, .16, .38], [.24, 1 - f, .54, f]] }, A: { w: 1.14, r: [[0, 1 - f, .42, f], [.70, 1 - f, .44, f], [.30, .59, .50, .17]], p: [q([.40, 0], [.76, 0], [.38, 1], [.06, 1]), q([.42, 0], [.78, 0], [1.11, 1], [.74, 1])] } }; })();
function slab(g, t, x, y, w, h, fill, gap = .055, skew = .10) {
  const L = [...t].map(k => SLAB[k]), W = L.reduce((s, k) => s + k.w + gap, -gap), k = (w - skew * h) / (W * h); g.save(); g.translate(x + skew * h, y); g.transform(1, 0, -skew, 1, 0, 0); g.scale(h * k, h); g.fillStyle = fill;
  for (const { w: v, r = [], p = [], b = [] } of L) { for (const a of r) g.fillRect(...a); for (const a of p) { g.beginPath(); a.forEach(([i, j], n) => g[n ? 'lineTo' : 'moveTo'](i, j)); g.closePath(); g.fill(); } for (const [i, j, c, d, e] of b) { g.beginPath(); g.roundRect(i, j, c, d, [0, d * .48, d * .48, 0]); g.roundRect(i, j + e * .72, c - e, d - e * 1.44, [0, d * .26, d * .26, 0]); g.fill('evenodd'); } g.translate(v + gap, 0); } g.restore();
}
/** Trim sheet of the 600 with two own fields: a carbon brake disc and the raw welded sheet steel of the expansion chambers. */
function sheetGp(L) {
  const t = sheet(L), g = t.map.image.getContext('2d'), h = t.rm.image.getContext('2d'), rnd = TX.rng(11);
  { const [x, y, w, H] = L.reg.steel; g.fillStyle = '#202023'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,104,40)'; h.fillRect(x, y, w, H); for (let i = 0; i < 520; i++) { const v = 22 + rnd() * 30 | 0; g.fillStyle = `rgba(${v},${v},${v + 2},.4)`; g.fillRect(x, y + rnd() * H, w, 1); h.fillStyle = `rgba(0,${80 + rnd() * 70 | 0},40,.4)`; h.fillRect(x, y + rnd() * H, w, 1); } g.fillStyle = '#0c0c0e'; g.fillRect(x, y, w, 5); g.fillRect(x, y + H - 7, w, 7);
    h.globalCompositeOperation = 'lighter'; const q = h.createLinearGradient(0, y, 0, y + H); for (const [p, v] of [[0, 60], [.2, 210], [.55, 230], [.85, 100], [1, 10]]) q.addColorStop(p, `rgb(${v},0,0)`); h.fillStyle = q; h.fillRect(x, y, w, H); h.globalCompositeOperation = 'source-over'; }
  if (L.reg.chamb) { const [x, y, w, H] = L.reg.chamb, blot = (n, C, a, r0, r1) => { for (let i = 0; i < n; i++) { const X = x + rnd() * w, Y = y + rnd() * H, r = r0 + rnd() * r1, c = C[rnd() * C.length | 0]; for (const o of [0, H, -H]) { const q = g.createRadialGradient(X, Y + o, 0, X, Y + o, r); q.addColorStop(0, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(X - r, Y + o - r, 2 * r, 2 * r); } } };
    for (const k of [g, h]) { k.save(); k.beginPath(); k.rect(x, y, w, H); k.clip(); } g.fillStyle = '#adadb2'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,104,150)'; h.fillRect(x, y, w, H);
    blot(26, ['110,104,102', '92,97,112', '130,122,116'], .40, 40, 90); blot(60, ['72,68,68', '64,66,78', '184,184,188'], .28, 8, 34);
    for (let i = 0; i < 620; i++) { const v = 96 + rnd() * 120 | 0, a = x + rnd() * w, b = y + rnd() * H, l = 10 + rnd() * 90; g.fillStyle = `rgba(${v},${v - 3},${v - 7},.15)`; g.fillRect(a, b, l, 1); h.fillStyle = `rgba(0,${66 + rnd() * 100 | 0},150,.28)`; h.fillRect(a, b, l, 1); }
    const seam = (X, k) => { for (const [d, c, a] of [[26, '124,102,76', .26 * k], [13, '84,66,84', .30 * k], [7, '58,64,92', .30 * k]]) { const q = g.createLinearGradient(X - d, 0, X + d, 0); q.addColorStop(0, `rgba(${c},0)`); q.addColorStop(.5, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(X - d, y, 2 * d, H); } for (let Y = y; Y < y + H; Y += 3) { const v = 104 + rnd() * 74 | 0; g.fillStyle = `rgba(${v},${v - 4},${v - 10},.85)`; g.fillRect(X - .8 + rnd() * .5, Y, 1.7, 2.3); } h.fillStyle = 'rgba(0,150,150,.8)'; h.fillRect(X - 1, y, 2, H); };          // a weld with its brown and blue halo
    seam(x + .115 * w, .8); seam(x + .30 * w, 1.1); seam(x + .47 * w, .55); seam(x + .635 * w, 1); seam(x + .80 * w, .8);
    { const q = g.createLinearGradient(x, 0, x + w, 0); q.addColorStop(0, 'rgba(56,48,48,.50)'); q.addColorStop(.16, 'rgba(78,68,64,.20)'); q.addColorStop(.45, 'rgba(0,0,0,0)'); q.addColorStop(.86, 'rgba(60,50,46,.12)'); q.addColorStop(1, 'rgba(48,44,46,.42)'); g.fillStyle = q; g.fillRect(x, y, w, H); } g.restore(); h.restore(); }
  if (L.reg.brush) { const [x, y, w, H] = L.reg.brush; g.save(); h.save(); for (const k of [g, h]) { k.beginPath(); k.rect(x, y, w, H); k.clip(); } g.fillStyle = '#cbced2'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,96,240)'; h.fillRect(x, y, w, H);          // polished sheet of the arm: fine lines, no broad bands
    for (let i = 0; i < 520; i++) { const v = 168 + rnd() * 60 | 0, a = x + rnd() * w, b = y + rnd() * H, l = 20 + rnd() * 120; g.fillStyle = `rgba(${v},${v + 1},${v + 4},.20)`; g.fillRect(a, b, l, 1); h.fillStyle = `rgba(0,${76 + rnd() * 50 | 0},240,.30)`; h.fillRect(a, b, l, 1); } g.restore(); h.restore(); }
  for (const [n, f, k, W, c] of [['tag1', '#1747b8', 'SARCA', .62, '#f2f4f6'], ['tag2', '#c0101a', 'BRENTA', .70, '#f4f2ee']]) if (L.reg[n]) { const [x, y, w, H] = L.reg[n]; g.fillStyle = f; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,120,0)'; h.fillRect(x, y, w, H); if (n === 'tag2') slab(g, k, x + w * .13, y + H * .22, w * .74, H * .56, c, .07); else fit(g, k, x + w * .16, y + H * .22, w * .68, H * .56, c, { wide: 1.6 }); }
  t.map.needsUpdate = t.rm.needsUpdate = true; return t;
}
/** Slick with white letters: u repeats twice round the wheel, v 0..0.46 side wall from shoulder to rim, 0.5..1 across the tread. */
function slick() {
  const W = 2048, H = 512, c = TX.canvas(W, H), d = TX.canvas(W, H), g = c.getContext('2d'), h = d.getContext('2d'), r = TX.rng(23), Y = v => H * (1 - v), both = f => { f(g, 0); f(h, 1); }; g.fillStyle = '#0f0f11'; g.fillRect(0, 0, W, H); h.fillStyle = 'rgb(140,190,0)'; h.fillRect(0, 0, W, H);
  { const q = g.createLinearGradient(0, 0, 0, H / 2); [[0, '#19191b'], [.12, '#262628'], [.5, '#202022'], [.88, '#262628'], [1, '#19191b']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(0, 0, W, H / 2); h.fillStyle = 'rgb(140,216,0)'; h.fillRect(0, 0, W, H / 2); }
  for (let i = 0; i < 1500; i++) { const k = 20 + r() * 34 | 0, x = r() * W, l = 30 + r() * 220; g.fillStyle = `rgba(${k},${k},${k},.20)`; const y = r() * H / 2; g.fillRect(x, y, l, 1 + r() * 2); g.fillRect(x - W, y, l, 1 + r() * 2); }
  for (const v of [.015, .435, .405]) { g.fillStyle = '#1e1e21'; g.fillRect(0, Y(v), W, 2); h.fillStyle = 'rgb(205,130,0)'; h.fillRect(0, Y(v), W, 3); }
  both((q, k) => { q.save(); q.translate(W * .46, Y(.215)); q.rotate(PI); const s = .68, a = 122, f = k ? 'rgb(190,130,0)' : '#efefec', w = width('VIGOLANA', .17) * a * s; word(q, 'VIGOLANA', -w / 2, -a / 2, a, { fill: f, stroke: .028, line: f, skew: 0, sx: s, track: .17 }); word(q, 'RADIAL', w / 2 + 64, -36, 72, { fill: f, skew: -.30, sx: .62, track: .12, r: .3 }); q.restore(); });       // tops of the letters point to the tread
  const a = TX.canvas(4, H), b = a.getContext('2d'); b.imageSmoothingQuality = 'high'; let s = c; for (let w = W / 4; w >= 4; w /= 4) { const e = TX.canvas(w, H); e.getContext('2d').drawImage(s, 0, 0, w, H); s = e; } b.drawImage(s, 0, 0, 4, H); return { map: tex(c, true, 2), data: tex(d, false, 2), blur: tex(a, true) };
}
/** Dash: labels on top, the row of digits below (0-9, N, empty). Full scale 14,000 rpm. */
function dashFace() {
  const c = TX.canvas(1024, 1024), g = c.getContext('2d'), H = 587, T = (t, x, y, h, f, o) => word(g, t, x, y, h, { fill: f, skew: 0, track: .16, ...o }); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 1024); g.fillStyle = '#05070b'; g.fillRect(0, 0, 1024, H); g.fillStyle = '#26303d'; g.fillRect(24, 128, 976, 3); g.fillRect(24, H - 96, 976, 3); g.fillRect(338, 140, 3, H - 250);
  T('GEAR', 60, 150, 26, '#7f8a99'); T('KM/H', 850, H - 140, 30, '#7f8a99'); T('BRENTA', 40, H - 66, 38, '#ff4a3a'); T('H2O 62', 400, H - 66, 38, '#e8edf2'); T('500', 884, H - 66, 38, '#e8edf2'); for (let i = 0; i <= 14; i += 2) T(String(i), 30 + i * 66.5, 98, 20, i > 12 ? '#ff4a3a' : '#7f8a99');
  [...'0123456789N'].forEach((k, i) => { const w = 1024 / 12, q = 200, x = i * w, s = min((w - 14) / (width(k) * q), .5); word(g, k, x + 7 + (w - 14 - width(k) * q * s) / 2, 800, q, { fill: '#fff', skew: 0, sx: s, r: .12 }); }); return tex(c, false);
}

/** lod 0 = the bike, lod 1 = the ghost (under 10k triangles). rider: false leaves the rider out. */
export async function createGp({ lod = 0, rider = true } = {}) {
  const [info, R] = await Promise.all([loadPack(new URL(`../../assets/car/gp${lod}.bin`, import.meta.url)), !rider ? null : import('./rider.js').then(m => m.createRider({ lod, suit: 'gp' })).catch(e => { console.warn('No rider:', e?.message || e); return null; })]);
  const group = new THREE.Group(); group.name = 'gp'; const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, pal = info.palette.map((h, i) => [...lin(h), info.metal[i]]), trash = [], own = [], used = [], share = (k, make) => { used.push(k); return take(k, make); };
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { }; // matrices are written by update() in the frame of the bike
  const mesh = (name, mat, cast) => { const g = toGeometry(info, name, pal), o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .6, 0), 1.35); o.boundingBox = new THREE.Box3(new THREE.Vector3(-.5, -.1, -1.1), new THREE.Vector3(.5, 1.3, 1.1)); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  const base = { aoMap: share('ao', TX.aoRamp), aoMapIntensity: 1 }, glow = Array.from({ length: 6 }, () => new THREE.Vector3()), blur = new THREE.Vector2(), uDash = { uDig: { value: new THREE.Vector4(10, 11, 11, 0) }, uRev: { value: 0 } };
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; };
  const make = { // material, casts a shadow
    paint: () => [paintMaterial(base, share('gp-decals', () => decals(info.decals))), true], carbon: () => { const t = share('carbon', weave); return [patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22, side: THREE.DoubleSide }), 'bike-carbon'), true]; },
    trim: () => [trimMaterial(base, share('gp-trim', () => sheetGp(info.trim)), glow), true], tyre: () => [tyreMaterial(base, share('gp-tyre', slick), blur), true], screen: () => [dashMaterial(share('gp-dash', dashFace), uDash), false], clear: () => { const m = clearMaterial(blur, glow[5]); m.fragmentShader = m.fragmentShader.replace('mix(.40, .20,', 'mix(.20, .10,').replace('(.75 - a)', '(.55 - a)'); return [m, false]; }, bike: () => [coarseMaterial(base, glow[5]), true] };
  for (const m of info.meshes) { const o = mesh(m.name, ...make[m.name]()); if (m.name === 'clear') o.renderOrder = 5; } if (R) group.add(R.group);

  const V = (x, y, z) => new THREE.Vector3(x, y, z), EX = [[.2060 + .001, .6552, .8693], [.1893, .5382, .8413], [-.207, .6552, .8693], [-.1893, .5382, .8413]], ED = [[.0249, .4979, .8469], [.0368, .4988, .8586], [-.0249, .4979, .8469], [-.0368, .4988, .8586]];
  const dims = { wheelbase: ZR - ZF, radiusF: RF, radiusR: RR, exhaust: (info.exhaust || EX).map(p => V(...p)), exhaustDir: (info.exhaustDir || ED).map(p => V(...p).normalize()), eye: V(0, 1.135, -.31), nose: V(0, 1.0, -.86), tcam: V(0, 1.60, .60), rearLight: V(...(info.lamp || [0, .880, 1.0])) };
  // the two bars: origin in the middle of the grip, x axis along the bar towards the right-hand side of the bike, y up, z back
  const bar0 = [-1, 1].map(s => { const x = V(BAR[0], s * BAR[1], s * BAR[2]), y = V(0, 1, 0).addScaledVector(x, -x.y).normalize(); return new THREE.Matrix4().makeBasis(x, y, x.clone().cross(y)).setPosition(s * GRIP[0], GRIP[1], GRIP[2]); }), grips = [new THREE.Matrix4(), new THREE.Matrix4()], Z4 = [0, 0, 0, 0];
  const soft = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }; let p0 = 0, p2 = 0, first = true;
  function update(s = {}) {
    const steer = s.steer || 0, sp = s.spin || Z4, tr = s.travel || Z4, bg = s.brakeGlow || Z4;
    about(m0, 1, 0, 0, 0, 0, 0, 0); mats.set(m0, 0);
    about(m0, AX[0], AX[1], AX[2], -steer, HEAD[0], HEAD[1], HEAD[2]); mats.set(m0, B.fork * 16); for (let k = 0; k < 2; k++) mul(grips[k].elements, 0, m0, 0, bar0[k].elements, 0);
    about(m1, 1, 0, 0, 0, 0, 0, 0); m1[13] = AX[1] * tr[0]; m1[14] = AX[2] * tr[0]; mul(mats, B.leg * 16, m0, 0, m1, 0); about(m1, 1, 0, 0, -sp[0], 0, RF, ZF); mul(mats, B.wF * 16, mats, B.leg * 16, m1, 0);
    about(m0, 1, 0, 0, -asin(clamp(tr[2] / ARM, -.3, .3)), PIV[0], PIV[1], PIV[2]); mats.set(m0, B.arm * 16); about(m1, 1, 0, 0, -sp[2], 0, RR, ZR); mul(mats, B.wR * 16, m0, 0, m1, 0);
    // the spokes fade into a veil with the angle covered since the last call; three broad spokes need a little more than five slim ones
    const d0 = first ? 0 : abs(sp[0] - p0), d2 = first ? 0 : abs(sp[2] - p2); p0 = sp[0]; p2 = sp[2]; first = false; blur.x += (soft(.16, .62, d0) - blur.x) * .3; blur.y += (soft(.16, .62, d2) - blur.y) * .3; if (blur.x < .003) blur.x = 0; if (blur.y < .003) blur.y = 0;
    let k = B.wF * 16; if (blur.x > .92) mats.fill(0, k + 16, k + 32); else mats.copyWithin(k + 16, k, k + 16); k = B.wR * 16; if (blur.y > .92) mats.fill(0, k + 16, k + 32); else mats.copyWithin(k + 16, k, k + 16);
    let g = bg[0]; glow[1].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); g = bg[2]; glow[3].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); g = s.rainLight ? 7 : .05; glow[5].set(g, g * .012, g * .008);
    const v = min(999, max(0, Math.round(abs(s.speedKmh || 0)))), gr = s.gear | 0; uDash.uDig.value.set(gr > 0 ? gr : 10, v > 99 ? v / 100 | 0 : 11, v > 9 ? (v / 10 | 0) % 10 : 11, v % 10); uDash.uRev.value = clamp(s.rev ?? s.shiftLights ?? 0, 0, 1);
    skel.boneTexture.needsUpdate = true; R?.update(s, grips);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (R) p.add(R.proxy(mat)); return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); R?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
