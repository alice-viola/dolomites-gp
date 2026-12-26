// 600 cc race bike "Paganella 600". createBike() -> { group, dims, update(state), proxy(mat), dispose() }, used like createCar(). See tools/bike for the baker.
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. The game leans the group, not this file. The rider comes from js/car/rider.js.
import * as THREE from 'three';
import { loadPack, toGeometry } from './load.js';
import * as TX from './textures.js';
import { word, width } from './letters.js';
import { LIB, G } from '../gfx/lib.js';

const { sin, cos, abs, min, max, asin, hypot, PI } = Math, rad = PI / 180, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const ZF = -.685, ZR = .685, RF = .300, RR = .315, RAKE = 24 * rad, TRAIL = .098, AX = [0, cos(RAKE), sin(RAKE)], HEAD = [0, 0, ZF - TRAIL]; // steering axis: direction and its point on the ground
const PIV = [0, .420, .115], ARM = hypot(ZR - PIV[2], RR - PIV[1]), GRIP = [.285, .845, -.400], BAR = [.8743, -.1392, .4649]; // swingarm pivot; middle and direction of the right-hand grip
const B = { frame: 0, fork: 1, leg: 2, wF: 3, sF: 4, arm: 5, wR: 6, sR: 7 }, NB = 8; // sF, sR: the spokes, hidden at speed

// ---- column-major 4x4 helpers writing into plain arrays (no allocation)
const m0 = new Float32Array(16), m1 = new Float32Array(16);
const mul = (o, k, a, i, b, j) => { for (let c = 0; c < 4; c++) { const x = b[j + c * 4], y = b[j + c * 4 + 1], z = b[j + c * 4 + 2], w = b[j + c * 4 + 3]; for (let r = 0; r < 4; r++) o[k + c * 4 + r] = a[i + r] * x + a[i + 4 + r] * y + a[i + 8 + r] * z + a[i + 12 + r] * w; } };
/** rotation by a about the axis x, y, z through the point px, py, pz */
const about = (m, x, y, z, a, px, py, pz) => { const c = cos(a), s = sin(a), t = 1 - c; m[0] = t * x * x + c; m[1] = t * x * y + s * z; m[2] = t * x * z - s * y; m[3] = 0; m[4] = t * x * y - s * z; m[5] = t * y * y + c; m[6] = t * y * z + s * x; m[7] = 0; m[8] = t * x * z + s * y; m[9] = t * y * z - s * x; m[10] = t * z * z + c; m[11] = 0; m[12] = px - m[0] * px - m[4] * py - m[8] * pz; m[13] = py - m[1] * px - m[5] * py - m[9] * pz; m[14] = pz - m[2] * px - m[6] * py - m[10] * pz; m[15] = 1; };

// ---- textures, drawn once and shared by all bikes
const tex = (c, srgb, rx = 1, ry = 1, aniso = 8) => { const t = new THREE.CanvasTexture(c); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.repeat.set(rx, ry); return t; };
const fit = (g, t, x, y, w, h, fill, o = {}) => { const k = width(t, o.track), sk = abs(o.skew ?? .18), sx = min(o.wide || 1.3, (w / h - sk) / k), H = sx < .7 ? w / (k * .7 + sk) : h, s = max(sx, .7), W = (k * s + sk) * H; word(g, t, x + (w - W) * (o.align ?? .5), y + (h - H) / 2, H, { fill, skew: o.skew ?? -.18, sx: s, track: o.track, r: o.r }); };
/** Words and numbers as masks: red, green, blue = first, second, third ink. */
function decals(A) {
  const k = .5, c = TX.canvas(2048 * k, 2048 * k), g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.scale(k, k); const box = (n, f) => { const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); f(w, h); g.restore(); };
  box('side', (w, h) => { fit(g, 'PAGANELLA', w * .02, h * .10, w * .96, h * .80, '#f00', { wide: 1.6 }); }); for (const n of ['num', 'tnum']) box(n, (w, h) => fit(g, '17', w * .06, h * .06, w * .88, h * .88, '#00f', { wide: 2.4, skew: n === 'num' ? 0 : -.16, r: .10 }));
  box('six', (w, h) => fit(g, '600', w * .04, h * .08, w * .92, h * .84, '#00f', { wide: 1.6 })); box('gp', (w, h) => fit(g, 'TRENTINO GP', w * .03, h * .14, w * .94, h * .72, '#f00')); box('small', (w, h) => fit(g, 'TRENTO', w * .03, h * .14, w * .94, h * .72, '#00f'));
  box('tank', (w, h) => { g.fillStyle = '#0f0'; g.beginPath(); const P = [[0, .9], [.10, .62], [.17, .70], [.30, .18], [.37, .34], [.45, .10], [.58, .60], [.66, .44], [.80, .80], [1, .9]]; P.forEach(([a, b], i) => g[i ? 'lineTo' : 'moveTo'](a * w * .42, b * h * .62)); g.closePath(); g.fill(); fit(g, 'TRENTINO', w * .44, h * .16, w * .54, h * .30, '#f00'); fit(g, 'GP', w * .44, h * .54, w * .30, h * .32, '#0f0', { align: 0 }); });
  return tex(c, false);
}
/** Trim sheet of the car plus a drilled steel brake disc on its free part. */
function sheet(L) {
  const t = TX.trimSheet(L), g = t.map.image.getContext('2d'), h = t.rm.image.getContext('2d'), [x, y, w, H] = L.reg.steel, rnd = TX.rng(5); g.fillStyle = '#85888c'; g.fillRect(x, y, w, H); h.fillStyle = 'rgb(0,82,255)'; h.fillRect(x, y, w, H);
  for (let i = 0; i < 420; i++) { const v = 96 + rnd() * 80 | 0; g.fillStyle = `rgba(${v},${v},${v + 3},.35)`; g.fillRect(x, y + rnd() * H, w, 1); h.fillStyle = `rgba(0,${50 + rnd() * 80 | 0},255,.4)`; h.fillRect(x, y + rnd() * H, w, 1); } g.fillStyle = 'rgba(40,40,46,.5)'; g.fillRect(x, y, w, 5); g.fillRect(x, y + H - 7, w, 7);
  h.globalCompositeOperation = 'lighter'; const q = h.createLinearGradient(0, y, 0, y + H); for (const [p, v] of [[0, 60], [.2, 200], [.55, 220], [.85, 90], [1, 10]]) q.addColorStop(p, `rgb(${v},0,0)`); h.fillStyle = q; h.fillRect(x, y, w, H); h.globalCompositeOperation = 'source-over';
  for (let i = 0; i < 12; i++) for (let j = 0; j < 3; j++) { const a = x + ((i + .5 + j * .33) % 12) * w / 12, b = y + (j + .72) * H / 3.5; g.fillStyle = '#060607'; g.beginPath(); g.ellipse(a, b, 5.2, 7.5, 0, 0, 7); g.fill(); h.fillStyle = 'rgb(0,220,0)'; h.beginPath(); h.ellipse(a, b, 5.2, 7.5, 0, 0, 7); h.fill(); } t.map.needsUpdate = t.rm.needsUpdate = true; return t;
}
/** Rain tyre: u repeats six times round the wheel, v 0..0.46 sidewall from shoulder to bead, 0.5..1 across the tread. data: R height, G roughness; blur: the mean round the wheel. */
function rainTyre() {
  const N = 512, c = TX.canvas(N, N), d = TX.canvas(N, N), g = c.getContext('2d'), h = d.getContext('2d'), r = TX.rng(17), Y = v => N * (1 - v); g.fillStyle = '#19191a'; g.fillRect(0, 0, N, N); h.fillStyle = 'rgb(140,205,0)'; h.fillRect(0, 0, N, N); h.fillStyle = 'rgb(140,232,0)'; h.fillRect(0, 0, N, N / 2);
  for (let i = 0; i < 900; i++) { const k = 14 + r() * 24 | 0; g.fillStyle = `rgba(${k},${k},${k},.22)`; g.fillRect(r() * N, r() * N / 2, 8 + r() * 60, 1 + r() * 2); }
  for (const [q, f] of [[g, '#050505'], [h, 'rgb(10,240,0)']]) { q.strokeStyle = f; q.lineCap = 'round'; for (const sx of [-1, 0, 1]) for (let i = 0; i < 4; i++) for (const m of [-1, 1]) { const x0 = (i + (m > 0 ? .5 : 0)) * N / 4 + sx * N, y = k => N / 4 + m * k * N / 2; q.lineWidth = 11; q.beginPath(); q.moveTo(x0, y(.035)); q.bezierCurveTo(x0 + 60, y(.10), x0 + 92, y(.26), x0 + 100, y(.46)); q.stroke(); q.lineWidth = 8; q.beginPath(); q.moveTo(x0 + 66, y(.055)); q.quadraticCurveTo(x0 + 118, y(.13), x0 + 134, y(.27)); q.stroke(); } }
  for (const v of [.44, .40, .30, .06, .03]) { g.fillStyle = '#242425'; g.fillRect(0, Y(v), N, 2); h.fillStyle = 'rgb(190,190,0)'; h.fillRect(0, Y(v), N, 2); } for (const q of [g, h]) fit(q, 'BONDONE', 60, Y(.255), 390, 46, q === g ? '#7d7f80' : 'rgb(190,170,0)', { skew: 0, wide: 1.5 });
  const a = TX.canvas(4, N), b = a.getContext('2d'); b.imageSmoothingQuality = 'high'; let s = c; for (let w = N / 4; w >= 4; w /= 4) { const e = TX.canvas(w, N); e.getContext('2d').drawImage(s, 0, 0, w, N); s = e; } b.drawImage(s, 0, 0, 4, N); return { map: tex(c, true, 6), data: tex(d, false, 6), blur: tex(a, true) };
}
/** Dash: labels on top, the row of digits below (0-9, N, empty). */
function dashFace() {
  const c = TX.canvas(1024, 1024), g = c.getContext('2d'), H = 587, T = (t, x, y, h, f, o) => word(g, t, x, y, h, { fill: f, skew: 0, track: .16, ...o }); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 1024); g.fillStyle = '#05070b'; g.fillRect(0, 0, 1024, H); g.fillStyle = '#26303d'; g.fillRect(24, 128, 976, 3); g.fillRect(24, H - 96, 976, 3); g.fillRect(338, 140, 3, H - 250);
  T('GEAR', 60, 150, 26, '#7f8a99'); T('KM/H', 850, H - 140, 30, '#7f8a99'); T('TC 3', 40, H - 66, 38, '#ffd21f'); T('EB 2', 300, H - 66, 38, '#e8edf2'); T('MAP RAIN', 540, H - 66, 38, '#49b6ff'); T('600', 884, H - 66, 38, '#e8edf2'); for (let i = 0; i <= 16; i += 2) T(String(i), 34 + i * 58.5, 98, 20, i > 13 ? '#ff4a3a' : '#7f8a99');
  [...'0123456789N'].forEach((k, i) => { const w = 1024 / 12, q = 200, x = i * w, s = min((w - 14) / (width(k) * q), .5); word(g, k, x + 7 + (w - 14 - width(k) * q * s) / 2, 800, q, { fill: '#fff', skew: 0, sx: s, r: .12 }); }); return tex(c, false);
}
const pool = new Map(), take = (k, make) => { let e = pool.get(k); if (!e) pool.set(k, e = { v: make(), n: 0 }); e.n++; return e.v; };
const release = k => { const e = pool.get(k); if (--e.n) return; pool.delete(k); (e.v.isTexture ? [e.v] : Object.values(e.v)).forEach(t => t.isTexture && t.dispose()); };

// ---- materials. The stock occlusion only dims reflections with USE_ENVMAP; the game feeds reflections another way, so do it here as well.
const SPEC_AO = ['aomap_fragment', '#ifndef USE_ENVMAP\nreflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);\n#endif'];
const patch = (m, key, uniforms = {}, vs = [], fs = []) => { if (m.aoMap) fs = [...fs, SPEC_AO]; const ins = (src, list) => list.reduce((s, [c, code]) => s.replace(`#include <${c}>`, `#include <${c}>\n${code}`), src); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = ins(s.vertexShader, vs); s.fragmentShader = ins(s.fragmentShader, fs); }; m.customProgramCacheKey = () => key; return m; };
/** Paint: masks of the pictures, panel gaps with a bevel. uv1.y = distance to the nearest gap (255 = 16 mm), metalness in the alpha of the vertex colour. */
const paintMaterial = (base, decal, inks) => { const m = new THREE.MeshPhysicalMaterial({ ...base, color: 0xffffff, vertexColors: true, metalness: 1, roughness: .34, clearcoat: 1, clearcoatRoughness: .02, side: THREE.DoubleSide }); m.defines.USE_UV = ''; return patch(m, 'bike-paint', { uDecal: { value: decal }, uCol: { value: inks } }, [], [['common', 'float vMet = 0.; float gap = 0.; uniform sampler2D uDecal; uniform vec4 uCol[3];'],
  ['color_fragment', '{ vec3 k = texture2D(uDecal, vUv, -.5).rgb; vec4 c = mix(mix(mix(vec4(diffuseColor.rgb, vColor.a), uCol[0], k.r), uCol[1], k.g), uCol[2], k.b); diffuseColor = vec4(c.rgb, opacity); vMet = c.a; float d = vAoMapUv.y * 16., w = max(fwidth(d), .02); gap = d > 15.5 ? 0. : (1. - smoothstep(.75 - .5 * w, .75 + .5 * w, d)) * min(1., 1.5 / w); diffuseColor.rgb *= 1. - .9 * gap; if (!gl_FrontFacing) { diffuseColor.rgb = vec3(.010); vMet = 0.; } }'],
  ['metalnessmap_fragment', 'metalnessFactor *= vMet; roughnessFactor = mix(dot(diffuseColor.rgb, vec3(1.)) < .02 ? .55 : roughnessFactor, .8, gap); if (!gl_FrontFacing) roughnessFactor = .6;'], ['lights_physical_fragment', 'if (!gl_FrontFacing) material.clearcoat = 0.;'],
  ['normal_fragment_maps', '{ float d = vAoMapUv.y * 16., w = fwidth(d); if (d < 3. && w < 1.5) { float H = -.0005 * (1. - smoothstep(.6, 1.9, d)); vec3 X = dFdx(-vViewPosition), Yy = dFdy(-vViewPosition), R1 = cross(Yy, nonPerturbedNormal), R2 = cross(nonPerturbedNormal, X); float det = dot(X, R1) * faceDirection; vec3 gr = sign(det) * (dFdx(H) * R1 + dFdy(H) * R2), nn = normalize(abs(det) * nonPerturbedNormal - gr); nn = normalize(mix(nonPerturbedNormal, nn, 1. - smoothstep(.5, 1.5, w))); normal = nn; nonPerturbedNormal = nn; } }']]); };
/** Trim sheet parts; uv1.y * 255 selects a glow slot: 1 front discs, 3 rear disc, 5 rain light. */
const trimMaterial = (base, tr, glow) => patch(new THREE.MeshStandardMaterial({ ...base, map: tr.map, roughnessMap: tr.rm, metalnessMap: tr.rm, metalness: 1, roughness: 1 }), 'bike-trim', { uGlow: { value: glow } }, [], [['common', 'uniform vec3 uGlow[6];'], ['emissivemap_fragment', '{ int gi = int(vAoMapUv.y * 255. + .5); if (gi > 0 && gi < 6) totalEmissiveRadiance += uGlow[gi] * (gi == 5 ? 1. : texelRoughness.r); }']]);
const tyreMaterial = (base, t, blur) => patch(new THREE.MeshStandardMaterial({ ...base, map: t.map, roughnessMap: t.data, bumpMap: t.data, bumpScale: 2.2, roughness: 1, metalness: 0 }), 'bike-tyre', { uBlur: { value: blur }, uAvg: { value: t.blur } }, [['common', 'uniform vec2 uBlur; varying float vBl;'], ['begin_vertex', 'vBl = skinIndex.x < 4.5 ? uBlur.x : uBlur.y;']],
  [['common', 'uniform sampler2D uAvg; varying float vBl;'], ['map_fragment', 'diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(uAvg, vec2(.5, vMapUv.y)).rgb, vBl);'], ['normal_fragment_maps', 'normal = normalize(mix(normal, nonPerturbedNormal, vBl));']]);
/** Clear screen (uv.y = 0) and the veil that replaces the spokes at speed (uv.y = 1, uv.x = share covered). Really blended, no dither. */
const clearMaterial = blur => { const m = new THREE.ShaderMaterial({ uniforms: { ...G, uBlur: { value: blur } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  vertexShader: `#include <common>
    #include <skinning_pars_vertex>
    uniform vec3 uOrg; uniform vec2 uBlur; varying vec3 vN, vW; varying vec2 vK;
    void main() {
      #include <beginnormal_vertex>
      #include <skinbase_vertex>
      #include <skinnormal_vertex>
      #include <begin_vertex>
      #include <skinning_vertex>
      vec4 w = modelMatrix * vec4(transformed, 1.); vN = mat3(modelMatrix) * objectNormal; vK = vec2(uv.x * (skinIndex.x < 4.5 ? uBlur.x : uBlur.y), uv.y); gl_Position = projectionMatrix * viewMatrix * w; vW = w.xyz - uOrg; if (uv.y > .5 && vK.x <= 0.) gl_Position = vec4(2., 2., 2., 1.); }`,
  fragmentShader: `precision highp float; precision highp int; ${LIB}
    varying vec3 vN, vW; varying vec2 vK;
    void main() { vec3 V = normalize(cameraPosition - vW - uOrg), N = normalize(vN); if (dot(N, V) < 0.) N = -N; float nv = clamp(dot(N, V), 0., 1.), F = .04 + .96 * pow(1. - nv, 5.);
      if (vK.y < .5) { float a = .05 + .55 * pow(1. - nv, 3.); gl_FragColor = vec4(textureLod(uCarEnv, reflect(-V, N), 0.).rgb * F * .85 + tvSH(N) * .010, a); }
      else { TvEnv e = tvEnvAt(vW, N); vec3 al = vec3(.55, .33, .08), c = al * (tvAmbient(N, e) * .55 + textureLod(uCarEnv, reflect(-V, N), 4.).rgb * .5); gl_FragColor = vec4(c * vK.x, vK.x); } }` }); m.userData.tv = true; return m; };
/** Dash screen: gear and speed are picked from the row of digits, nothing is uploaded per frame. */
const dashMaterial = (t, u) => { const m = new THREE.MeshStandardMaterial({ color: 0x050607, roughness: .22 }); m.defines.USE_UV = ''; return patch(m, 'bike-dash', { uScr: { value: t }, ...u }, [], [['common', `uniform sampler2D uScr; uniform vec4 uDig; uniform float uRev;
    float glyph(vec2 p, vec4 r, float d) { vec2 q = (p - r.xy) / r.zw, i = step(vec2(0.), q) * step(q, vec2(1.)); return i.x * i.y * texture2D(uScr, vec2((d + clamp(q.x, .02, .98)) / 12., .0215 + clamp(q.y, 0., 1.) * .1995)).g; }`],
  ['emissivemap_fragment', `{ vec2 p = vUv; vec3 e = texture2D(uScr, vec2(p.x, .427 + p.y * .573)).rgb * .8, w = vec3(.95, .97, 1.); e += w * glyph(p, vec4(.075, .22, .20, .48), uDig.x) * vec3(1., .85, .15) + w * (glyph(p, vec4(.375, .26, .17, .46), uDig.y) + glyph(p, vec4(.555, .26, .17, .46), uDig.z) + glyph(p, vec4(.735, .26, .17, .46), uDig.w));
    if (p.y > .86 && p.y < .965 && p.x > .03 && p.x < .97) { float x = (p.x - .03) / .94, k = floor(x * 32.) / 32.; float on = step(k, uRev) * step(.18, fract(x * 32.)); e += (k > .84 ? vec3(1., .10, .05) : k > .68 ? vec3(1., .75, .08) : vec3(.15, .75, 1.)) * (on * .95 + .04); } totalEmissiveRadiance += e * .9; }`]]); };
/** Ghost and distant bike: one mesh, colour and metalness (alpha) per vertex, roughness in uv1.y (1 = rain light). */
const coarseMaterial = (base, decal, inks, lamp) => { const m = new THREE.MeshStandardMaterial({ ...base, vertexColors: true, metalness: 1, roughness: 1, side: THREE.DoubleSide }); m.defines.USE_UV = ''; return patch(m, 'bike-coarse', { uDecal: { value: decal }, uCol: { value: inks }, uLamp: { value: lamp } }, [], [['common', 'uniform sampler2D uDecal; uniform vec4 uCol[3]; uniform vec3 uLamp; float vMet = 0.;'],
  ['color_fragment', '{ vec3 k = texture2D(uDecal, vUv).rgb; vec4 c = mix(mix(mix(vColor, uCol[0], k.r), uCol[1], k.g), uCol[2], k.b); diffuseColor = vec4(c.rgb, opacity); vMet = c.a; }'], ['roughnessmap_fragment', 'roughnessFactor = vAoMapUv.y;'], ['metalnessmap_fragment', 'metalnessFactor = vMet;'], ['emissivemap_fragment', 'if (vAoMapUv.y > .99) totalEmissiveRadiance += uLamp;']]); };

/** lod 0 = the bike, lod 1 = the ghost (under 10k triangles). rider: false leaves the rider out. */
export async function createBike({ lod = 0, rider = true } = {}) {
  const [info, R] = await Promise.all([loadPack(new URL(`../../assets/car/bike${lod}.bin`, import.meta.url)), !rider ? null : import('./rider.js').then(m => m.createRider({ lod })).catch(e => { console.warn('No rider:', e?.message || e); return null; })]);
  const group = new THREE.Group(); group.name = 'bike'; const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, pal = info.palette.map((h, i) => [...lin(h), info.metal[i]]), trash = [], own = [], used = [], share = (k, make) => { used.push(k); return take(k, make); };
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { }; // matrices are written by update() in the frame of the bike
  const mesh = (name, mat, cast) => { const g = toGeometry(info, name, pal), o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .6, 0), 1.35); o.boundingBox = new THREE.Box3(new THREE.Vector3(-.5, -.1, -1.1), new THREE.Vector3(.5, 1.3, 1.1)); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  const base = { aoMap: share('ao', TX.aoRamp), aoMapIntensity: 1 }, glow = Array.from({ length: 6 }, () => new THREE.Vector3()), blur = new THREE.Vector2(), uDash = { uDig: { value: new THREE.Vector4(10, 11, 11, 0) }, uRev: { value: 0 } }, inks = [['#f2f4f2', 0], ['#ffd21f', 0], ['#071a5e', .2]].map(([h, k]) => new THREE.Vector4(...lin(h), k));
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; };
  const make = { // material, casts a shadow
    paint: () => [paintMaterial(base, share('decals', () => decals(info.decals)), inks), true], carbon: () => { const t = share('carbon', weave); return [patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22, side: THREE.DoubleSide }), 'bike-carbon'), true]; },
    trim: () => [trimMaterial(base, share('trim', () => sheet(info.trim)), glow), true], tyre: () => [tyreMaterial(base, share('tyre', rainTyre), blur), true], screen: () => [dashMaterial(share('dash', dashFace), uDash), false], clear: () => [clearMaterial(blur), false], bike: () => [coarseMaterial(base, share('decals', () => decals(info.decals)), inks, glow[5]), true] };
  for (const m of info.meshes) { const o = mesh(m.name, ...make[m.name]()); if (m.name === 'clear') o.renderOrder = 5; } if (R) group.add(R.group);

  const V = (x, y, z) => new THREE.Vector3(x, y, z), ex = V(.1870, .5480, .8250), ed = V(.0460, .3910, .9190).normalize();
  const dims = { wheelbase: ZR - ZF, radiusF: RF, radiusR: RR, exhaust: [ex, ex.clone()], exhaustDir: [ed, ed.clone()], eye: V(0, 1.13, -.34), nose: V(0, 1.0, -.86), tcam: V(0, 1.55, .55), rearLight: V(0, .974, .905) };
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
    let g = bg[0]; glow[1].set(g * g * 2.6 + g * .3, g ** 4 * .7, g ** 7 * .08); g = bg[2]; glow[3].set(g * g * 2.6 + g * .3, g ** 4 * .7, g ** 7 * .08); g = s.rainLight ? 7 : .05; glow[5].set(g, g * .045, g * .025);
    const v = min(999, max(0, Math.round(abs(s.speedKmh || 0)))), gr = s.gear | 0; uDash.uDig.value.set(gr > 0 ? gr : 10, v > 99 ? v / 100 | 0 : 11, v > 9 ? (v / 10 | 0) % 10 : 11, v % 10); uDash.uRev.value = clamp(s.rev ?? s.shiftLights ?? 0, 0, 1);
    skel.boneTexture.needsUpdate = true; R?.update(s, grips);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (R) p.add(R.proxy(mat)); return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); R?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
