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
  const c = TX.canvas(2048, 1024), g = c.getContext('2d'), box = (n, f) => { const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); f(w, h); g.restore(); };
  const T = (t, x, y, w, h, f, o) => fit(g, t, x, y, w, h, f, { wide: 1.6, ...o }), poly = (f, ...P) => { g.fillStyle = f; g.beginPath(); P.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x, y)); g.closePath(); g.fill(); }, peaks = (x, y, w, h, f) => poly(f, ...[[0, 1], [.16, .42], [.25, .60], [.42, 0], [.52, .30], [.60, .16], [.78, .66], [.85, .52], [1, 1]].map(([a, b]) => [x + a * w, y + b * h]));
  box('big', (w, h) => slab(g, 'BRENTA', 0, h * .02, w, h * .96, WHITE));
  for (const n of ['num', 'tnum']) box(n, (w, h) => T('94', w * .03, h * .03, w * .94, h * .94, WHITE, { wide: 2.4, skew: n === 'num' ? -.10 : -.22, r: .08, track: .16 }));
  box('vigo', (w, h) => T('VIGOLANA', w * .01, h * .08, w * .98, h * .84, '#e2e4e6', { track: .12 }));
  box('yel', (w, h) => { g.fillStyle = WHITE; g.beginPath(); g.roundRect(w * .03, h * .02, w * .94, h * .96, 34); g.fill(); g.save(); g.clip(); g.fillStyle = YEL; g.fillRect(0, 0, w, h * .63); g.restore(); peaks(w * .12, h * .12, w * .76, h * .44, INK); poly(YEL, [w * .44, h * .12], [w * .50, h * .25], [w * .56, h * .20], [w * .53, h * .10]); T('ORSO', w * .12, h * .70, w * .76, h * .20, INK, { skew: 0 }); });
  box('tank', (w, h) => slab(g, 'BRENTA', 0, h * .04, w, h * .92, WHITE)); box('five', (w, h) => T('500', w * .04, h * .08, w * .92, h * .84, WHITE)); box('arm', (w, h) => T('TRENTINO GP', w * .02, h * .12, w * .96, h * .76, WHITE));
  const t = tex(c, true); t.premultiplyAlpha = true; return t;
}
/** Heavy letters with square serifs, drawn for the big name on the side: every glyph is a set of filled bars in a box of height 1. */
const SLAB = (() => { const a = .27, f = .13, S = (x, w) => [[x, 0, w, f], [x, 1 - f, w, f]], q = (...p) => p; return {      // bars [x, y, w, h], polygons [[x, y], ...], bowls { b: [x, y, w, h, thickness] }
  B: { w: 1.02, r: [[.07, 0, a, 1], [0, 0, .5, f], [0, 1 - f, .5, f]], b: [[.20, 0, .72, .545, .20], [.20, .455, .82, .545, .22]] }, R: { w: 1.10, r: [[.07, 0, a, 1], [0, 0, .5, f], [0, 1 - f, .42, f], [.72, 1 - f, .38, f]], b: [[.20, 0, .78, .58, .20]], p: [q([.44, .50], [.74, .50], [1.02, 1], [.70, 1])] },
  E: { w: .94, r: [[.07, 0, a, 1], [0, 0, .90, .17], [0, .83, .94, .17], [.2, .415, .46, .17], [.76, 0, .14, .33], [.80, .67, .14, .33], [.54, .34, .12, .32]] }, N: { w: 1.16, r: [[.09, 0, .20, 1], [.87, 0, .20, 1], [0, 0, .34, f], [0, 1 - f, .38, f], [.78, 0, .38, f]], p: [q([.04, 0], [.40, 0], [1.07, 1], [.74, 1])] },
  T: { w: 1.02, r: [[.375, 0, a, 1], [0, 0, 1.02, .17], [0, 0, .14, .36], [.88, 0, .14, .36], [.24, 1 - f, .54, f]] }, A: { w: 1.14, r: [[0, 1 - f, .42, f], [.70, 1 - f, .44, f], [.30, .60, .50, .15]], p: [q([.42, 0], [.74, 0], [.36, 1], [.08, 1]), q([.44, 0], [.76, 0], [1.09, 1], [.76, 1])] } }; })();
function slab(g, t, x, y, w, h, fill, gap = .055, skew = .10) {
  const L = [...t].map(k => SLAB[k]), W = L.reduce((s, k) => s + k.w + gap, -gap), k = (w - skew * h) / (W * h); g.save(); g.translate(x + skew * h, y); g.transform(1, 0, -skew, 1, 0, 0); g.scale(h * k, h); g.fillStyle = fill;
  for (const { w: v, r = [], p = [], b = [] } of L) { for (const a of r) g.fillRect(...a); for (const a of p) { g.beginPath(); a.forEach(([i, j], n) => g[n ? 'lineTo' : 'moveTo'](i, j)); g.closePath(); g.fill(); } for (const [i, j, c, d, e] of b) { g.beginPath(); g.roundRect(i, j, c, d, [0, d * .48, d * .48, 0]); g.roundRect(i, j + e * .72, c - e, d - e * 1.44, [0, d * .26, d * .26, 0]); g.fill('evenodd'); } g.translate(v + gap, 0); } g.restore();
}
/** Trim sheet of the 600 with two own fields: a carbon brake disc and the raw welded sheet steel of the expansion chambers. */
function sheetGp(L) {
  const t = sheet(L), g = t.map.image.getContext('2d'), h = t.rm.image.getContext('2d'), rnd = TX.rng(11);
  { const [x, y, w, H] = L.reg.steel; g.fillStyle = '#202023'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,104,40)'; h.fillRect(x, y, w, H); for (let i = 0; i < 520; i++) { const v = 22 + rnd() * 30 | 0; g.fillStyle = `rgba(${v},${v},${v + 2},.4)`; g.fillRect(x, y + rnd() * H, w, 1); h.fillStyle = `rgba(0,${80 + rnd() * 70 | 0},40,.4)`; h.fillRect(x, y + rnd() * H, w, 1); } g.fillStyle = '#0c0c0e'; g.fillRect(x, y, w, 5); g.fillRect(x, y + H - 7, w, 7);
    h.globalCompositeOperation = 'lighter'; const q = h.createLinearGradient(0, y, 0, y + H); for (const [p, v] of [[0, 60], [.2, 210], [.55, 230], [.85, 100], [1, 10]]) q.addColorStop(p, `rgb(${v},0,0)`); h.fillStyle = q; h.fillRect(x, y, w, H); h.globalCompositeOperation = 'source-over'; }
  { const [x, y, w, H] = L.reg.chamb; g.save(); h.save(); for (const k of [g, h]) { k.beginPath(); k.rect(x, y, w, H); k.clip(); } g.fillStyle = '#8b8781'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,92,255)'; h.fillRect(x, y, w, H);
    for (let i = 0; i < 90; i++) { const X = x + rnd() * w, Y = y + rnd() * H, r = 14 + rnd() * 60, q = g.createRadialGradient(X, Y, 0, X, Y, r), c = ['96,84,72', '74,76,88', '128,112,92', '60,56,54'][rnd() * 4 | 0]; q.addColorStop(0, `rgba(${c},.34)`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(X - r, Y - r, 2 * r, 2 * r); }
    for (let i = 0; i < 700; i++) { const v = 90 + rnd() * 110 | 0, a = x + rnd() * w, b = y + rnd() * H, l = 6 + rnd() * 60; g.fillStyle = `rgba(${v},${v - 3},${v - 8},.16)`; g.fillRect(a, b, l, 1); h.fillStyle = `rgba(0,${60 + rnd() * 110 | 0},255,.3)`; h.fillRect(a, b, l, 1); }
    for (const p of [.13, .22, .31, .40, .49, .575, .66, .745, .83]) { const X = x + p * w; for (const [d, c, a] of [[13, '168,132,74', .34], [9, '110,74,96', .40], [6, '60,72,128', .42]]) { const q = g.createLinearGradient(X - d, 0, X + d, 0); q.addColorStop(0, `rgba(${c},0)`); q.addColorStop(.5, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(X - d, y, 2 * d, H); } for (let Y = y; Y < y + H; Y += 3) { const v = 120 + rnd() * 90 | 0; g.fillStyle = `rgb(${v},${v - 4},${v - 10})`; g.fillRect(X - 1, Y, 2.4, 2); } h.fillStyle = 'rgba(0,150,255,.8)'; h.fillRect(X - 1, y, 2.4, H); }
    { const Y = y + H * .78; g.fillStyle = 'rgba(70,64,70,.55)'; g.fillRect(x, Y - 3, w, 7); for (let X = x; X < x + w; X += 3) { const v = 118 + rnd() * 90 | 0; g.fillStyle = `rgb(${v},${v - 4},${v - 9})`; g.fillRect(X, Y - 1, 2, 2.4); } } g.restore(); h.restore(); }
  t.map.needsUpdate = t.rm.needsUpdate = true; return t;
}
/** Slick with white letters: u repeats twice round the wheel, v 0..0.46 side wall from shoulder to rim, 0.5..1 across the tread. */
function slick() {
  const W = 2048, H = 512, c = TX.canvas(W, H), d = TX.canvas(W, H), g = c.getContext('2d'), h = d.getContext('2d'), r = TX.rng(23), Y = v => H * (1 - v), both = f => { f(g, 0); f(h, 1); }; g.fillStyle = '#0f0f11'; g.fillRect(0, 0, W, H); h.fillStyle = 'rgb(140,190,0)'; h.fillRect(0, 0, W, H);
  { const q = g.createLinearGradient(0, 0, 0, H / 2); [[0, '#19191b'], [.12, '#262628'], [.5, '#202022'], [.88, '#262628'], [1, '#19191b']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(0, 0, W, H / 2); h.fillStyle = 'rgb(140,216,0)'; h.fillRect(0, 0, W, H / 2); }
  for (let i = 0; i < 1500; i++) { const k = 20 + r() * 34 | 0, x = r() * W, l = 30 + r() * 220; g.fillStyle = `rgba(${k},${k},${k},.20)`; const y = r() * H / 2; g.fillRect(x, y, l, 1 + r() * 2); g.fillRect(x - W, y, l, 1 + r() * 2); }
  for (const v of [.015, .435, .405]) { g.fillStyle = '#1e1e21'; g.fillRect(0, Y(v), W, 2); h.fillStyle = 'rgb(205,130,0)'; h.fillRect(0, Y(v), W, 3); }
  both((q, k) => { q.save(); q.translate(W * .46, Y(.215)); q.rotate(PI); const s = .66, a = 104, f = k ? 'rgb(190,130,0)' : '#efefec', w = width('VIGOLANA', .13) * a * s; word(q, 'VIGOLANA', -w / 2, -a / 2, a, { fill: f, skew: 0, sx: s, track: .13 }); word(q, 'RADIAL', w / 2 + 70, -31, 62, { fill: f, skew: -.30, sx: .62, track: .12, r: .3 }); q.restore(); });       // tops of the letters point to the tread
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
    trim: () => [trimMaterial(base, share('gp-trim', () => sheetGp(info.trim)), glow), true], tyre: () => [tyreMaterial(base, share('gp-tyre', slick), blur), true], screen: () => [dashMaterial(share('gp-dash', dashFace), uDash), false], clear: () => [clearMaterial(blur, glow[5]), false], bike: () => [coarseMaterial(base, glow[5]), true] };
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
