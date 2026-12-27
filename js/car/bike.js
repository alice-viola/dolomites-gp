// 600 cc race bike "Paganella 600". createBike() -> { group, dims, update(state), proxy(mat), dispose() }, used like createCar(). See tools/bike for the baker.
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. The game leans the group, not this file. The rider comes from js/car/rider.js.
import * as THREE from 'three';
import { loadPack, toGeometry } from './load.js';
import * as TX from './textures.js';
import { word, width } from './letters.js';
import { LIB, G } from '../gfx/lib.js';

const { sin, cos, abs, min, max, asin, hypot, PI } = Math, rad = PI / 180, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
export const ZF = -.685, ZR = .685, RF = .300, RR = .315, RAKE = 24 * rad, TRAIL = .098, AX = [0, cos(RAKE), sin(RAKE)], HEAD = [0, 0, ZF - TRAIL]; // steering axis: direction and its point on the ground
export const PIV = [0, .440, .140], ARM = hypot(ZR - PIV[2], RR - PIV[1]), GRIP = [.285, .845, -.400], BAR = [.8743, -.1392, .4649]; // swingarm pivot; middle and direction of the right-hand grip
export const B = { frame: 0, fork: 1, leg: 2, wF: 3, sF: 4, arm: 5, wR: 6, sR: 7 }, NB = 8; // sF, sR: the spokes, hidden at speed

// ---- column-major 4x4 helpers writing into plain arrays (no allocation)
const m0 = new Float32Array(16), m1 = new Float32Array(16);
export const mul = (o, k, a, i, b, j) => { for (let c = 0; c < 4; c++) { const x = b[j + c * 4], y = b[j + c * 4 + 1], z = b[j + c * 4 + 2], w = b[j + c * 4 + 3]; for (let r = 0; r < 4; r++) o[k + c * 4 + r] = a[i + r] * x + a[i + 4 + r] * y + a[i + 8 + r] * z + a[i + 12 + r] * w; } };
/** rotation by a about the axis x, y, z through the point px, py, pz */
export const about = (m, x, y, z, a, px, py, pz) => { const c = cos(a), s = sin(a), t = 1 - c; m[0] = t * x * x + c; m[1] = t * x * y + s * z; m[2] = t * x * z - s * y; m[3] = 0; m[4] = t * x * y - s * z; m[5] = t * y * y + c; m[6] = t * y * z + s * x; m[7] = 0; m[8] = t * x * z + s * y; m[9] = t * y * z - s * x; m[10] = t * z * z + c; m[11] = 0; m[12] = px - m[0] * px - m[4] * py - m[8] * pz; m[13] = py - m[1] * px - m[5] * py - m[9] * pz; m[14] = pz - m[2] * px - m[6] * py - m[10] * pz; m[15] = 1; };

// ---- textures, drawn once and shared by all bikes
export const tex = (c, srgb, rx = 1, ry = 1, aniso = 8) => { const t = new THREE.CanvasTexture(c); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.repeat.set(rx, ry); return t; };
export const fit = (g, t, x, y, w, h, fill, o = {}) => { const k = width(t, o.track), sk = abs(o.skew ?? .18), sx = min(o.wide || 1.3, (w / h - sk) / k), H = sx < .7 ? w / (k * .7 + sk) : h, s = max(sx, .7), W = (k * s + sk) * H; word(g, t, x + (w - W) * (o.align ?? .5), y + (h - H) / 2, H, { fill, skew: o.skew ?? -.18, sx: s, track: o.track, r: o.r }); };
/** Words, numbers and stickers in colour with alpha, 2048 x 1024. All names are invented. */
function decals(A) {
  const c = TX.canvas(2048, 1024), g = c.getContext('2d'), blue = '#0a1a6e', ink = '#08080c', yel = '#ffc814', wh = '#f6f7f5', red = '#d0141c', box = (n, f) => { const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); f(w, h); g.restore(); };
  const poly = (f, ...P) => { g.fillStyle = f; g.beginPath(); P.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x, y)); g.closePath(); g.fill(); }, oval = (x, y, a, b, f, l, lw = 3) => { g.beginPath(); g.ellipse(x, y, a, b, 0, 0, 7); g.fillStyle = f; g.fill(); if (l) { g.strokeStyle = l; g.lineWidth = lw; g.stroke(); } }, rr = (x, y, w, h, r, f, l, lw = 3) => { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = f; g.fill(); if (l) { g.strokeStyle = l; g.lineWidth = lw; g.stroke(); } };
  const T = (t, x, y, w, h, f, o) => fit(g, t, x, y, w, h, f, { wide: 1.35, ...o }), peaks = (x, y, w, h, f) => poly(f, ...[[0, 1], [.16, .42], [.25, .60], [.42, 0], [.52, .30], [.60, .16], [.78, .66], [.85, .52], [1, 1]].map(([a, b]) => [x + a * w, y + b * h]));
  box('side', (w, h) => { T('PAGANELLA', w * .008, h * .05, w * .72, h * .90, blue, { align: 0 }); poly(blue, [w * .770, 0], [w, 0], [w * .975, h], [w * .745, h]); T('600', w * .775, h * .13, w * .195, h * .74, yel); });
  for (const n of ['num', 'tnum']) box(n, (w, h) => T('17', w * .06, h * .05, w * .88, h * .90, ink, { wide: 2.4, skew: n === 'num' ? 0 : -.14, r: .10 }));
  box('vigo', (w, h) => { T('VIGOLANA', w * .012, h * .30, w * .976, h * .67, yel, { track: .11 }); peaks(w * .30, h * .02, w * .32, h * .23, yel); });
  box('six', (w, h) => T('600', w * .04, h * .08, w * .92, h * .84, wh)); box('tank', (w, h) => { peaks(w * .01, h * .12, w * .30, h * .72, yel); T('DOLOMITES', w * .35, h * .10, w * .63, h * .42, wh); T('GP', w * .35, h * .60, w * .28, h * .32, yel, { align: 0 }); });
  box('flank', (w, h) => { T('PAGANELLA', w * .01, h * .04, w * .98, h * .52, wh); g.fillStyle = yel; g.fillRect(w * .015, h * .66, w * .60, h * .055); T('RACING TRENTO', w * .02, h * .78, w * .58, h * .19, wh, { track: .22 }); });
  box('strip', (W, h) => { const w = W / 6, at = (i, f) => { g.save(); g.translate(i * w, 0); f(); g.restore(); };
    at(0, () => { oval(w / 2, h / 2, w * .46, h * .46, red, wh, 5); T('SPECK', w * .17, h * .17, w * .66, h * .30, wh); T('SUBITO', w * .17, h * .53, w * .66, h * .28, wh); });
    at(1, () => { poly('#0f7a3a', [w * .05, h * .95], [w * .05, h * .34], [w * .50, h * .03], [w * .95, h * .34], [w * .95, h * .95]); peaks(w * .34, h * .14, w * .32, h * .22, wh); T('MALGA', w * .12, h * .42, w * .76, h * .24, wh, { skew: 0 }); T('RAPIDA', w * .12, h * .69, w * .76, h * .20, '#ffe27a', { skew: 0 }); });
    at(2, () => { rr(w * .03, h * .06, w * .94, h * .88, h * .44, '#ff9a1f', wh, 5); T('CANEDERLI', w * .10, h * .50, w * .80, h * .32, '#2a1405', { skew: 0, wide: 1.1 }); for (const k of [.36, .5, .64]) { oval(w * k, h * .31, h * .155, h * .15, '#f6dca6', '#2a1405', 4); oval(w * k - 6, h * .27, 3, 3, '#2f7d32'); oval(w * k + 5, h * .34, 3, 3, '#a8441a'); } });
    at(3, () => { rr(w * .04, h * .08, w * .92, h * .84, 16, wh, '#5a3317', 6); oval(w * .19, h * .56, h * .23, h * .24, '#5a3317'); oval(w * .125, h * .33, h * .09, h * .09, '#5a3317'); oval(w * .255, h * .33, h * .09, h * .09, '#5a3317'); oval(w * .19, h * .66, h * .10, h * .08, wh); T('ORSO', w * .36, h * .18, w * .56, h * .34, '#5a3317', { skew: 0 }); g.fillStyle = red; T('E FIGLI', w * .36, h * .58, w * .56, h * .24, red, { skew: 0 }); });
    at(4, () => { g.fillStyle = '#9a4a1c'; g.beginPath(); g.ellipse(w * .15, h * .52, h * .40, h * .38, 0, Math.PI, 0); g.fill(); rr(w * .15 - h * .14, h * .50, h * .28, h * .42, 9, '#f3e6c8'); T('FUNGHI', w * .34, h * .12, w * .62, h * .38, '#f3e6c8'); T('PORCINI', w * .34, h * .57, w * .62, h * .32, '#e08a3c'); });
    at(5, () => { poly('#1238c8', [w * .10, h * .08], [w * .98, h * .08], [w * .90, h * .92], [w * .02, h * .92]); peaks(w * .10, h * .22, w * .22, h * .54, yel); T('DOLOMITES', w * .35, h * .20, w * .56, h * .32, wh); T('GP', w * .35, h * .60, w * .28, h * .24, yel, { align: 0 }); }); });
  const t = tex(c, true); t.premultiplyAlpha = true; return t;
}
/** Trim sheet of the car plus a drilled steel brake disc on its free part: one sixth of the ring, inner edge below. */
export function sheet(L) {
  const t = TX.trimSheet(L), g = t.map.image.getContext('2d'), h = t.rm.image.getContext('2d'), [x, y, w, H] = L.reg.steel, rnd = TX.rng(5); g.fillStyle = '#8f9297'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,76,255)'; h.fillRect(x, y, w, H);
  for (let i = 0; i < 420; i++) { const v = 96 + rnd() * 92 | 0; g.fillStyle = `rgba(${v},${v},${v + 3},.35)`; g.fillRect(x, y + rnd() * H, w, 1); h.fillStyle = `rgba(0,${46 + rnd() * 80 | 0},255,.4)`; h.fillRect(x, y + rnd() * H, w, 1); } g.fillStyle = 'rgba(40,40,46,.6)'; g.fillRect(x, y, w, 4); g.fillRect(x, y + H - 6, w, 6);
  h.globalCompositeOperation = 'lighter'; const q = h.createLinearGradient(0, y, 0, y + H); for (const [p, v] of [[0, 60], [.2, 200], [.55, 220], [.85, 90], [1, 10]]) q.addColorStop(p, `rgb(${v},0,0)`); h.fillStyle = q; h.fillRect(x, y, w, H); h.globalCompositeOperation = 'source-over';
  for (let i = 0; i < 8; i++) for (let j = 0; j < 3; j++) { const a = x + ((i + .25 + j * .36) % 8) * w / 8, b = y + 21 + j * 40; for (const k of [0, -w, w]) { g.fillStyle = 'rgba(196,198,203,.75)'; g.beginPath(); g.ellipse(a + k, b, 12.4, 10.4, 0, 0, 7); g.fill(); g.fillStyle = '#050506'; g.beginPath(); g.ellipse(a + k, b, 10.4, 8.7, 0, 0, 7); g.fill(); h.fillStyle = 'rgb(0,225,0)'; h.beginPath(); h.ellipse(a + k, b, 10.4, 8.7, 0, 0, 7); h.fill(); } }
  for (const [n, c0, ro] of [['brush', [222, 224, 228], 74], ['tibrush', [196, 181, 160], 70]]) { const [X, Y, A, C] = L.reg[n]; g.fillStyle = `rgb(${c0})`; g.fillRect(X, Y, A, C); h.fillStyle = `rgb(0,${ro},255)`; h.fillRect(X, Y, A, C); for (let i = 0; i < 520; i++) { const v = rnd() * 60 - 34 | 0, a = X + rnd() * A * .8, b = Y + rnd() * C, l = min(X + A - a, 30 + rnd() * 160); g.fillStyle = `rgba(${c0.map(k => k + v)},.30)`; g.fillRect(a, b, l, 1); h.fillStyle = `rgba(0,${ro - 24 + rnd() * 62 | 0},255,.35)`; h.fillRect(a, b, l, 1); } if (n === 'tibrush') { const q = g.createLinearGradient(0, Y, 0, Y + C); [[0, 'rgba(66,84,150,.50)'], [.07, 'rgba(120,84,120,.34)'], [.15, 'rgba(176,120,52,.30)'], [.34, 'rgba(180,150,110,0)']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(X, Y, A, C); } } t.map.needsUpdate = t.rm.needsUpdate = true; return t;
}
/** Slick: u repeats twice round the wheel, v 0..0.46 side wall from shoulder to rim, 0.5..1 across the tread. data: R height, G roughness; blur: the mean round the wheel. */
function slick() {
  const W = 2048, H = 512, c = TX.canvas(W, H), d = TX.canvas(W, H), g = c.getContext('2d'), h = d.getContext('2d'), r = TX.rng(17), Y = v => H * (1 - v), both = f => { f(g, 0); f(h, 1); }; g.fillStyle = '#0f0f11'; g.fillRect(0, 0, W, H); h.fillStyle = 'rgb(140,196,0)'; h.fillRect(0, 0, W, H);
  { const q = g.createLinearGradient(0, 0, 0, H / 2); [[0, '#1b1b1d'], [.12, '#2a2a2b'], [.5, '#232324'], [.88, '#2a2a2b'], [1, '#1b1b1d']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(0, 0, W, H / 2); h.fillStyle = 'rgb(140,222,0)'; h.fillRect(0, 0, W, H / 2); }
  for (let i = 0; i < 1500; i++) { const k = 20 + r() * 34 | 0, x = r() * W, l = 30 + r() * 220; g.fillStyle = `rgba(${k},${k},${k},.20)`; const y = r() * H / 2; g.fillRect(x, y, l, 1 + r() * 2); g.fillRect(x - W, y, l, 1 + r() * 2); }
  both((q, k) => { q.strokeStyle = k ? 'rgb(20,235,0)' : '#060607'; q.lineCap = 'round'; for (const sx of [-1, 0, 1]) for (let i = 0; i < 9; i++) for (const m of [-1, 1]) { const x0 = (i + (m > 0 ? .5 : 0)) * W / 9 + sx * W, y = k => H / 4 + m * k * H / 2; q.lineWidth = 6; q.beginPath(); q.moveTo(x0, y(.445)); q.quadraticCurveTo(x0 + 26, y(.36), x0 + 92, y(.29)); q.stroke(); if (i % 3 === 0) { q.beginPath(); q.moveTo(x0 + 120, y(.225)); q.quadraticCurveTo(x0 + 150, y(.18), x0 + 205, y(.155)); q.stroke(); } } });
  for (const v of [.015, .435, .405]) { g.fillStyle = '#1e1e21'; g.fillRect(0, Y(v), W, 2); h.fillStyle = 'rgb(205,130,0)'; h.fillRect(0, Y(v), W, 3); }
  both((q, k) => { q.save(); q.translate(W * .5, Y(.212)); q.rotate(PI); const s = .62, a = 118; word(q, 'VIGOLANA', -width('VIGOLANA', .15) * a * s / 2, -a / 2, a, { fill: k ? 'rgb(196,120,0)' : '#ffe200', skew: -.16, sx: s, track: .15 }); q.restore(); });       // tops of the letters point to the tread
  both((q, k) => { q.save(); q.translate(W * .02, Y(.215)); q.rotate(PI); word(q, '600 GP', -330, -26, 52, { fill: k ? 'rgb(190,130,0)' : '#26262a', skew: 0, sx: .6, track: .15 }); q.restore(); });
  const a = TX.canvas(4, H), b = a.getContext('2d'); b.imageSmoothingQuality = 'high'; let s = c; for (let w = W / 4; w >= 4; w /= 4) { const e = TX.canvas(w, H); e.getContext('2d').drawImage(s, 0, 0, w, H); s = e; } b.drawImage(s, 0, 0, 4, H); return { map: tex(c, true, 2), data: tex(d, false, 2), blur: tex(a, true) };
}
/** Dash: labels on top, the row of digits below (0-9, N, empty). */
function dashFace() {
  const c = TX.canvas(1024, 1024), g = c.getContext('2d'), H = 587, T = (t, x, y, h, f, o) => word(g, t, x, y, h, { fill: f, skew: 0, track: .16, ...o }); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 1024); g.fillStyle = '#05070b'; g.fillRect(0, 0, 1024, H); g.fillStyle = '#26303d'; g.fillRect(24, 128, 976, 3); g.fillRect(24, H - 96, 976, 3); g.fillRect(338, 140, 3, H - 250);
  T('GEAR', 60, 150, 26, '#7f8a99'); T('KM/H', 850, H - 140, 30, '#7f8a99'); T('TC 3', 40, H - 66, 38, '#ffd21f'); T('EB 2', 300, H - 66, 38, '#e8edf2'); T('MAP RAIN', 540, H - 66, 38, '#49b6ff'); T('600', 884, H - 66, 38, '#e8edf2'); for (let i = 0; i <= 16; i += 2) T(String(i), 34 + i * 58.5, 98, 20, i > 13 ? '#ff4a3a' : '#7f8a99');
  [...'0123456789N'].forEach((k, i) => { const w = 1024 / 12, q = 200, x = i * w, s = min((w - 14) / (width(k) * q), .5); word(g, k, x + 7 + (w - 14 - width(k) * q * s) / 2, 800, q, { fill: '#fff', skew: 0, sx: s, r: .12 }); }); return tex(c, false);
}
export const pool = new Map(), take = (k, make) => { let e = pool.get(k); if (!e) pool.set(k, e = { v: make(), n: 0 }); e.n++; return e.v; };
export const release = k => { const e = pool.get(k); if (--e.n) return; pool.delete(k); (e.v.isTexture ? [e.v] : Object.values(e.v)).forEach(t => t.isTexture && t.dispose()); };

// ---- materials. The stock occlusion only dims reflections with USE_ENVMAP; the game feeds reflections another way, so do it here as well.
const SPEC_AO = ['aomap_fragment', '#ifndef USE_ENVMAP\nreflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);\n#endif'];
export const patch = (m, key, uniforms = {}, vs = [], fs = []) => { if (m.aoMap) fs = [...fs, SPEC_AO]; const ins = (src, list) => list.reduce((s, [c, code]) => s.replace(`#include <${c}>`, `#include <${c}>\n${code}`), src); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = ins(s.vertexShader, vs); s.fragmentShader = ins(s.fragmentShader, fs); }; m.customProgramCacheKey = () => key; return m; };
/** Paint: metallic colour with fine flakes, pictures, panel gaps with a bevel, clear coat. uv1.y = distance to the nearest gap (255 = 16 mm).
 *  Alpha of the vertex colour: metalness; above .97 satin plastic, .9 to .97 grip pad (both without clear coat). */
export const paintMaterial = (base, decal) => { const m = new THREE.MeshPhysicalMaterial({ ...base, color: 0xffffff, vertexColors: true, metalness: 1, roughness: .30, clearcoat: 1, clearcoatRoughness: .02, side: THREE.DoubleSide }); m.defines.USE_UV = ''; return patch(m, 'bike-paint', { uDecal: { value: decal } }, [['common', 'varying vec3 vCar;'], ['begin_vertex', 'vCar = position;']], [['common', `varying vec3 vCar; float vMet = 0., gap = 0., dull = 0., grip = 0.; uniform sampler2D uDecal;
    vec3 flk(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx) - .5; }`],
  ['color_fragment', '{ vec4 k = texture2D(uDecal, vUv, -.5); float a = vColor.a; dull = step(.9, a); grip = dull * step(a, .97); vMet = a * (1. - dull) * (1. - k.a); diffuseColor = vec4(diffuseColor.rgb * (1. - k.a) + k.rgb, opacity); float d = vAoMapUv.y * 16., w = max(fwidth(d), .02); gap = d > 15.5 ? 0. : (1. - smoothstep(.75 - .5 * w, .75 + .5 * w, d)) * min(1., 1.5 / w); diffuseColor.rgb *= 1. - .9 * gap; if (!gl_FrontFacing) { diffuseColor.rgb = vec3(.010); vMet = 0.; dull = 1.; grip = 0.; } }'],
  ['metalnessmap_fragment', 'metalnessFactor *= vMet; roughnessFactor = mix(mix(roughnessFactor, .50, dull), .8, gap);'],
  ['normal_fragment_maps', `{ vec3 fw = fwidth(vCar) * 1150.; float far = max(fw.x, max(fw.y, fw.z)), fa = .05 * step(.3, vMet) * (1. - smoothstep(.35, 1.2, far)); if (fa > .001) normal = normalize(normal + mat3(viewMatrix) * flk(floor(vCar * 1150.)) * fa);
    if (grip > .5) { float q = 1. - smoothstep(.25, .8, far * .0031 / .00087 * .28); vec2 p = vCar.zy / vec2(.0040, .0035); p.x += .5 * mod(floor(p.y), 2.); p = fract(p) - .5; float r = length(p); diffuseColor.rgb *= mix(1., .55 + 1.1 * smoothstep(.46, .26, r), q); normal = normalize(normal + mat3(viewMatrix) * vec3(0., p.y, p.x) * (q * .9 * step(r, .44))); }
    float d = vAoMapUv.y * 16., w = fwidth(d); if (d < 3. && w < 1.5) { float H = -.0005 * (1. - smoothstep(.6, 1.9, d)); vec3 X = dFdx(-vViewPosition), Yy = dFdy(-vViewPosition), R1 = cross(Yy, nonPerturbedNormal), R2 = cross(nonPerturbedNormal, X); float det = dot(X, R1) * faceDirection; vec3 gr = sign(det) * (dFdx(H) * R1 + dFdy(H) * R2), nn = normalize(abs(det) * nonPerturbedNormal - gr); nn = normalize(mix(nonPerturbedNormal, nn, 1. - smoothstep(.5, 1.5, w))); normal = nn; nonPerturbedNormal = nn; } }`],
  ['lights_physical_fragment', 'material.clearcoat *= 1. - dull; if (dull < .5 && vMet < .3 && dot(diffuseColor.rgb, vec3(1.)) < .03) { material.specularColor *= .15; material.specularColorBlended *= .15; }      // black under clear coat: only the coat mirrors']]); };
/** Trim sheet parts; uv1.y * 255 selects a glow slot: 1 front discs, 3 rear disc, 5 rain light. */
export const trimMaterial = (base, tr, glow) => patch(new THREE.MeshStandardMaterial({ ...base, map: tr.map, roughnessMap: tr.rm, metalnessMap: tr.rm, metalness: 1, roughness: 1 }), 'bike-trim', { uGlow: { value: glow } }, [], [['common', 'uniform vec3 uGlow[6];'], ['emissivemap_fragment', '{ int gi = int(vAoMapUv.y * 255. + .5); if (gi > 0 && gi < 6) totalEmissiveRadiance += uGlow[gi] * texelRoughness.r; }']]);
export const tyreMaterial = (base, t, blur) => patch(new THREE.MeshStandardMaterial({ ...base, map: t.map, roughnessMap: t.data, bumpMap: t.data, bumpScale: 2.2, roughness: 1, metalness: 0 }), 'bike-tyre', { uBlur: { value: blur }, uAvg: { value: t.blur } }, [['common', 'uniform vec2 uBlur; varying float vBl;'], ['begin_vertex', 'vBl = skinIndex.x < 4.5 ? uBlur.x : uBlur.y;']],
  [['common', 'uniform sampler2D uAvg; varying float vBl;'], ['map_fragment', 'diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(uAvg, vec2(.5, vMapUv.y)).rgb, vBl);'], ['normal_fragment_maps', 'normal = normalize(mix(normal, nonPerturbedNormal, vBl));']]);
/** Clear screen (uv.y = 0), the veil that replaces the spokes at speed (uv.y = 1, uv.x = share covered) and the glow of the rain light (uv - (0, 3) = -1..1). Really blended, no dither. */
export const clearMaterial = (blur, lamp) => { const m = new THREE.ShaderMaterial({ uniforms: { ...G, uBlur: { value: blur }, uLamp: { value: lamp } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  vertexShader: `#include <common>
    #include <skinning_pars_vertex>
    uniform vec3 uOrg, uLamp; uniform vec2 uBlur; varying vec3 vN, vW; varying vec2 vK;
    void main() {
      #include <beginnormal_vertex>
      #include <skinbase_vertex>
      #include <skinnormal_vertex>
      #include <begin_vertex>
      #include <skinning_vertex>
      vec4 w = modelMatrix * vec4(transformed, 1.); vN = mat3(modelMatrix) * objectNormal; vK = uv.y > 1.5 ? uv : vec2(uv.x * (skinIndex.x < 4.5 ? uBlur.x : uBlur.y), uv.y); gl_Position = projectionMatrix * viewMatrix * w; vW = w.xyz - uOrg; if (uv.y == 0.) vK.x = uv.x; if (uv.y > 1.5 ? uLamp.r < 1. : uv.y > .5 && vK.x <= 0.) gl_Position = vec4(2., 2., 2., 1.); }`,
  fragmentShader: `precision highp float; precision highp int; ${LIB}
    varying vec3 vN, vW; varying vec2 vK; uniform vec3 uLamp;
    void main() { if (vK.y > 1.5) { vec2 q = vec2(vK.x, vK.y - 3.); float r = length(q), e = max(1. - r, 0.); gl_FragColor = vec4(uLamp * (.085 * exp(-r * r * 26.) + .022 * exp(-r * 4.5)) * e * e * clamp(dot(normalize(vN), normalize(cameraPosition - vW - uOrg)) * 1.3, 0., 1.), 0.); return; }      // glow of the rain light, added
      vec3 V = normalize(cameraPosition - vW - uOrg), N = normalize(vN); if (dot(N, V) < 0.) N = -N; float nv = clamp(dot(N, V), 0., 1.), F = .04 + .96 * pow(1. - nv, 5.);
      if (vK.y > .1 && vK.y < .5) gl_FragColor = vec4(tvSH(N) * .05 + textureLod(uCarEnv, reflect(-V, N), 2.).rgb * .18, .42);      // cut edge of the screen
      else if (vK.y < .5) { float a = mix(.40, .20, smoothstep(0., .8, vK.x)); a += (.75 - a) * pow(1. - nv, 3.); gl_FragColor = vec4(textureLod(uCarEnv, reflect(-V, N), 0.).rgb * F + tvSH(N) * .006, a); }      // lightly smoked, darker at the foot
      else { TvEnv e = tvEnvAt(vW, N); vec3 al = vec3(.012, .012, .013), c = al * (tvAmbient(N, e) * .55 + textureLod(uCarEnv, reflect(-V, N), 4.).rgb * .5); gl_FragColor = vec4(c * vK.x, vK.x); } }` }); m.userData.tv = true; return m; };
/** Dash screen: gear and speed are picked from the row of digits, nothing is uploaded per frame. */
export const dashMaterial = (t, u) => { const m = new THREE.MeshStandardMaterial({ color: 0x050607, roughness: .22 }); m.defines.USE_UV = ''; return patch(m, 'bike-dash', { uScr: { value: t }, ...u }, [], [['common', `uniform sampler2D uScr; uniform vec4 uDig; uniform float uRev;
    float glyph(vec2 p, vec4 r, float d) { vec2 q = (p - r.xy) / r.zw, i = step(vec2(0.), q) * step(q, vec2(1.)); return i.x * i.y * texture2D(uScr, vec2((d + clamp(q.x, .02, .98)) / 12., .0215 + clamp(q.y, 0., 1.) * .1995)).g; }`],
  ['emissivemap_fragment', `{ vec2 p = vUv; vec3 e = texture2D(uScr, vec2(p.x, .427 + p.y * .573)).rgb * .8, w = vec3(.95, .97, 1.); e += w * glyph(p, vec4(.075, .22, .20, .48), uDig.x) * vec3(1., .85, .15) + w * (glyph(p, vec4(.375, .26, .17, .46), uDig.y) + glyph(p, vec4(.555, .26, .17, .46), uDig.z) + glyph(p, vec4(.735, .26, .17, .46), uDig.w));
    if (p.y > .86 && p.y < .965 && p.x > .03 && p.x < .97) { float x = (p.x - .03) / .94, k = floor(x * 32.) / 32.; float on = step(k, uRev) * step(.18, fract(x * 32.)); e += (k > .84 ? vec3(1., .10, .05) : k > .68 ? vec3(1., .75, .08) : vec3(.15, .75, 1.)) * (on * .95 + .04); } totalEmissiveRadiance += e * .9; }`]]); };
/** Ghost and distant bike: one mesh, colour and metalness (alpha) per vertex, roughness in uv1.y (1 = rain light). */
export const coarseMaterial = (base, lamp) => { const m = new THREE.MeshStandardMaterial({ ...base, vertexColors: true, metalness: 1, roughness: 1, side: THREE.DoubleSide }); m.defines.USE_UV = ''; return patch(m, 'bike-coarse', { uLamp: { value: lamp } }, [], [['common', 'uniform vec3 uLamp; float vMet = 0.;'],
  ['color_fragment', 'diffuseColor = vec4(vColor.rgb, opacity); vMet = vColor.a;'], ['roughnessmap_fragment', 'roughnessFactor = vAoMapUv.y;'], ['metalnessmap_fragment', 'metalnessFactor = vMet;'], ['emissivemap_fragment', 'if (vAoMapUv.y > .99) totalEmissiveRadiance += uLamp * .35;']]); };

/** lod 0 = the bike, lod 1 = the ghost (under 10k triangles). rider: false leaves the rider out. */
export async function createBike({ lod = 0, rider = true } = {}) {
  const [info, R] = await Promise.all([loadPack(new URL(`../../assets/car/bike${lod}.bin`, import.meta.url)), !rider ? null : import('./rider.js').then(m => m.createRider({ lod })).catch(e => { console.warn('No rider:', e?.message || e); return null; })]);
  const group = new THREE.Group(); group.name = 'bike'; const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, pal = info.palette.map((h, i) => [...lin(h), info.metal[i]]), trash = [], own = [], used = [], share = (k, make) => { used.push(k); return take(k, make); };
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { }; // matrices are written by update() in the frame of the bike
  const mesh = (name, mat, cast) => { const g = toGeometry(info, name, pal), o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .6, 0), 1.35); o.boundingBox = new THREE.Box3(new THREE.Vector3(-.5, -.1, -1.1), new THREE.Vector3(.5, 1.3, 1.1)); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  const base = { aoMap: share('ao', TX.aoRamp), aoMapIntensity: 1 }, glow = Array.from({ length: 6 }, () => new THREE.Vector3()), blur = new THREE.Vector2(), uDash = { uDig: { value: new THREE.Vector4(10, 11, 11, 0) }, uRev: { value: 0 } };
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; };
  const make = { // material, casts a shadow
    paint: () => [paintMaterial(base, share('decals', () => decals(info.decals))), true], carbon: () => { const t = share('carbon', weave); return [patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22, side: THREE.DoubleSide }), 'bike-carbon'), true]; },
    trim: () => [trimMaterial(base, share('trim', () => sheet(info.trim)), glow), true], tyre: () => [tyreMaterial(base, share('tyre', slick), blur), true], screen: () => [dashMaterial(share('dash', dashFace), uDash), false], clear: () => [clearMaterial(blur, glow[5]), false], bike: () => [coarseMaterial(base, glow[5]), true] };
  for (const m of info.meshes) { const o = mesh(m.name, ...make[m.name]()); if (m.name === 'clear') o.renderOrder = 5; } if (R) group.add(R.group);

  const V = (x, y, z) => new THREE.Vector3(x, y, z), ex = V(.1860, .3915, .4870), ed = V(.2333, .4238, .8751).normalize();
  const dims = { wheelbase: ZR - ZF, radiusF: RF, radiusR: RR, exhaust: [ex, ex.clone()], exhaustDir: [ed, ed.clone()], eye: V(0, 1.135, -.31), nose: V(0, 1.0, -.86), tcam: V(0, 1.60, .60), rearLight: V(0, .944, .904) };
  // the two bars: origin in the middle of the grip, x axis along the bar towards the right-hand side of the bike, y up, z back
  const bar0 = [-1, 1].map(s => { const x = V(BAR[0], s * BAR[1], s * BAR[2]), y = V(0, 1, 0).addScaledVector(x, -x.y).normalize(); return new THREE.Matrix4().makeBasis(x, y, x.clone().cross(y)).setPosition(s * GRIP[0], GRIP[1], GRIP[2]); }), grips = [new THREE.Matrix4(), new THREE.Matrix4()], Z4 = [0, 0, 0, 0];
  const soft = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }; let p0 = 0, p2 = 0, first = true;
  function update(s = {}) {
    const steer = s.steer || 0, sp = s.spin || Z4, tr = s.travel || Z4, bg = s.brakeGlow || Z4;
    about(m0, 1, 0, 0, 0, 0, 0, 0); mats.set(m0, 0);
    about(m0, AX[0], AX[1], AX[2], -steer, HEAD[0], HEAD[1], HEAD[2]); mats.set(m0, B.fork * 16); for (let k = 0; k < 2; k++) mul(grips[k].elements, 0, m0, 0, bar0[k].elements, 0);
    about(m1, 1, 0, 0, 0, 0, 0, 0); m1[13] = AX[1] * tr[0]; m1[14] = AX[2] * tr[0]; mul(mats, B.leg * 16, m0, 0, m1, 0); about(m1, 1, 0, 0, -sp[0], 0, RF, ZF); mul(mats, B.wF * 16, mats, B.leg * 16, m1, 0);
    about(m0, 1, 0, 0, -asin(clamp(tr[2] / ARM, -.3, .3)), PIV[0], PIV[1], PIV[2]); mats.set(m0, B.arm * 16); about(m1, 1, 0, 0, -sp[2], 0, RR, ZR); mul(mats, B.wR * 16, m0, 0, m1, 0);
    // the spokes fade into a veil with the angle covered since the last call
    const d0 = first ? 0 : abs(sp[0] - p0), d2 = first ? 0 : abs(sp[2] - p2); p0 = sp[0]; p2 = sp[2]; first = false; blur.x += (soft(.10, .45, d0) - blur.x) * .3; blur.y += (soft(.10, .45, d2) - blur.y) * .3; if (blur.x < .003) blur.x = 0; if (blur.y < .003) blur.y = 0;
    let k = B.wF * 16; if (blur.x > .92) mats.fill(0, k + 16, k + 32); else mats.copyWithin(k + 16, k, k + 16); k = B.wR * 16; if (blur.y > .92) mats.fill(0, k + 16, k + 32); else mats.copyWithin(k + 16, k, k + 16);
    let g = bg[0]; glow[1].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); g = bg[2]; glow[3].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); g = s.rainLight ? 7 : .05; glow[5].set(g, g * .012, g * .008);
    const v = min(999, max(0, Math.round(abs(s.speedKmh || 0)))), gr = s.gear | 0; uDash.uDig.value.set(gr > 0 ? gr : 10, v > 99 ? v / 100 | 0 : 11, v > 9 ? (v / 10 | 0) % 10 : 11, v % 10); uDash.uRev.value = clamp(s.rev ?? s.shiftLights ?? 0, 0, 1);
    skel.boneTexture.needsUpdate = true; R?.update(s, grips);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (R) p.add(R.proxy(mat)); return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); R?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
