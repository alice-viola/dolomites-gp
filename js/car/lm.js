// Closed endurance prototype "Adamello R4". createLm() -> { group, dims, update(state), proxy(mat), dispose() }, used like createCar(). See tools/lm for the baker.
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. The cabin with the driver comes from js/car/cabin.js.
import * as THREE from 'three';
import { loadPack, toGeometry } from './load.js';
import * as TX from './textures.js';
import { word, width } from './letters.js';
import { LIB, G } from '../gfx/lib.js';

const { sin, cos, abs, min, max, PI } = Math, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const ZF = -1.331, ZR = 1.331, RF = .320, RR = .355, TF = 1.500, TR = 1.504, AXLE = [[-TF / 2, RF, ZF], [TF / 2, RF, ZF], [-TR / 2, RR, ZR], [TR / 2, RR, ZR]];
const NB = 13, UP = 1, WH = 5, SP = 9; // bones: car, 4 uprights, 4 wheels, 4 sets of spokes (hidden at speed)

// ---- column-major 4x4 helpers writing into plain arrays (no allocation)
const m0 = new Float32Array(16);
const mul = (o, k, a, i, b, j) => { for (let c = 0; c < 4; c++) { const x = b[j + c * 4], y = b[j + c * 4 + 1], z = b[j + c * 4 + 2], w = b[j + c * 4 + 3]; for (let r = 0; r < 4; r++) o[k + c * 4 + r] = a[i + r] * x + a[i + 4 + r] * y + a[i + 8 + r] * z + a[i + 12 + r] * w; } };
/** rotation by a about the axis x, y, z through the point p */
const about = (m, x, y, z, a, p) => { const c = cos(a), s = sin(a), t = 1 - c, [px, py, pz] = p; m[0] = t * x * x + c; m[1] = t * x * y + s * z; m[2] = t * x * z - s * y; m[3] = 0; m[4] = t * x * y - s * z; m[5] = t * y * y + c; m[6] = t * y * z + s * x; m[7] = 0; m[8] = t * x * z + s * y; m[9] = t * y * z - s * x; m[10] = t * z * z + c; m[11] = 0; m[12] = px - m[0] * px - m[4] * py - m[8] * pz; m[13] = py - m[1] * px - m[5] * py - m[9] * pz; m[14] = pz - m[2] * px - m[6] * py - m[10] * pz; m[15] = 1; };

// ---- textures, drawn once and shared by all cars
const tex = (c, srgb, rx = 1, ry = 1, aniso = 8) => { const t = new THREE.CanvasTexture(c); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.repeat.set(rx, ry); return t; };
/** Text fitted into a box; line = colour of an even outline, edge its width as a share of the height. */
const fit = (g, t, x, y, w, h, fill, o = {}) => { const e = o.line ? o.edge ?? .09 : 0, k = width(t, o.track), sk = abs(o.skew ?? .18), h1 = h / (1 + 2 * e), sx = min(o.wide || 1.3, (w / h1 - sk - 2 * e) / k), H = sx < .7 ? w / (k * .7 + sk + 2 * e) : h1, s = max(sx, .7), W = (k * s + sk) * H, q = { skew: o.skew ?? -.18, sx: s, track: o.track, r: o.r }, X = x + (w - W) * (o.align ?? .5), Y = y + (h - H) / 2;
  if (e) for (let i = 0; i < 20; i++) word(g, t, X + cos(i * PI / 10) * e * H, Y + sin(i * PI / 10) * e * H, H, { ...q, fill: o.line }); word(g, t, X, Y, H, { ...q, fill }); };
/** The name of the game exactly as on the boards beside the road: one word, heavy condensed letters, two slanted bars at each end. line = colour of an outline */
function brand(g, w, h, fill, line) {
  const t = 'DolomitesGP'; g.save(); g.fillStyle = fill; g.lineJoin = 'round'; g.strokeStyle = line; g.font = '800 200px "Avenir Next Condensed","DIN Condensed","Roboto Condensed","Arial Narrow",sans-serif'; g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  const A = [...t].map(c => g.measureText(c).width), H = g.measureText('TGP').actualBoundingBoxAscent, gap = line ? 24 : 13, W = A.reduce((a, b) => a + b + gap, -gap), s = h * (line ? .70 : .80) / H, sx = min(1.5, w * .74 / (W * s)), X = (w - W * s * sx) / 2, b = h * .30, y0 = h * .86;
  const bars = f => { for (const k of [0, 1]) for (const [o, d] of [[X - h * .55 - k * b * 1.75, 1], [w - X + h * .55 + k * b * 1.75, 1]]) { g.beginPath(); g.moveTo(o - b / 2 - h * .14 * d, y0); g.lineTo(o - b / 2 + h * .14 * d, h * .14); g.lineTo(o + b / 2 + h * .14 * d, h * .14); g.lineTo(o + b / 2 - h * .14 * d, y0); g.closePath(); f(); } };
  const run = f => { let x = X; t.split('').forEach((c, i) => { g.setTransform(1, 0, 0, 1, 0, 0); g.translate(g.ox + x, g.oy + y0); g.scale(s * sx, s); f(c); x += (A[i] + gap) * s * sx; }); g.setTransform(1, 0, 0, 1, g.ox, g.oy); };
  if (line) { g.lineWidth = 34; run(c => g.strokeText(c, 0, 0)); g.lineWidth = h * .085; bars(() => g.stroke()); } run(c => g.fillText(c, 0, 0)); bars(() => g.fill()); g.restore();
}
/** Words, numbers and stickers in colour with alpha. All names are invented. */
function decals(A) {
  const c = TX.canvas(2048, 2048), g = c.getContext('2d'), wh = '#f6f7f4', ink = '#0a0a0c', ice = '#e9eeee', pet = '#0b4a58', yel = '#ffc814', red = '#d0141c', blu = '#12379c', box = (n, f) => { if (!A[n]) return; const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); g.ox = x; g.oy = y; f(w, h); g.restore(); };
  const poly = (f, ...P) => { g.fillStyle = f; g.beginPath(); P.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x, y)); g.closePath(); g.fill(); }, oval = (x, y, a, b, f, l, lw = 3) => { g.beginPath(); g.ellipse(x, y, a, b, 0, 0, 7); g.fillStyle = f; g.fill(); if (l) { g.strokeStyle = l; g.lineWidth = lw; g.stroke(); } }, rr = (x, y, w, h, r, f, l, lw = 3) => { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = f; g.fill(); if (l) { g.strokeStyle = l; g.lineWidth = lw; g.stroke(); } };
  const T = (t, x, y, w, h, f, o) => fit(g, t, x, y, w, h, f, { wide: 1.35, ...o });
  /** 91 in heavy upright figures. */
  const number = (w, h) => { rr(0, 0, w, h, 6, wh); const k = min(w * .74 / 1.14, h * .78), X = (w - 1.14 * k) / 2, Y = (h - k) / 2, P = (a, b) => [X + a * k, Y + b * k]; g.strokeStyle = ink; g.lineWidth = .172 * k; g.lineCap = 'butt'; g.lineJoin = 'round'; g.beginPath(); g.ellipse(...P(.312, .312), .226 * k, .228 * k, 0, 0, 7); g.stroke();
    g.beginPath(); g.moveTo(...P(.538, .30)); g.bezierCurveTo(...P(.545, .70), ...P(.50, .915), ...P(.30, .915)); g.bezierCurveTo(...P(.17, .915), ...P(.115, .86), ...P(.098, .725)); g.stroke(); poly(ink, P(1.09, 0), P(.955, 0), P(.90, .085), P(.70, .150), P(.70, .285), P(.905, .235), P(.905, 1), P(1.09, 1)); };
  box('big', (w, h) => T('ADAMELLO', w * .004, h * .02, w * .992, h * .96, ice, { skew: -.24, track: .10, wide: 1.5 })); box('panel', number); box('fend', number); box('gp', (w, h) => brand(g, w, h, ice)); box('lago', (w, h) => T('LAGORAI', w * .004, h * .02, w * .992, h * .96, pet, { skew: -.24, track: .10, wide: 1.4 })); box('ada', (w, h) => T('ADAMELLO', w * .005, h * .04, w * .99, h * .92, ice, { skew: -.24, track: .13 }));
  box('r4', (w, h) => T('ADAMELLO R4', w * .005, h * .05, w * .99, h * .90, ice, { track: .16 })); box('disc', (w, h) => { oval(w / 2, h / 2, w * .47, h * .47, wh, ink, 5); T('R4', w * .22, h * .30, w * .56, h * .40, ink, { skew: 0 }); });
  box('names', (w, h) => ['LA VOLPE', "IL LUPO", 'LO ORSO'].forEach((t, i) => { const y = h * (.03 + i * .33), H = h * .25, u = H * .5, F = [['#0a7a36', wh, red], [red, wh, red], [blu, yel, red]][i]; if (i === 1) F.forEach((f, k) => { g.fillStyle = f; g.fillRect(w * .02, y + k * H / 3, u * 3, H / 3); }); else F.forEach((f, k) => { g.fillStyle = f; g.fillRect(w * .02 + k * u, y, u, H); }); T(t, w * .24, y, w * .72, H, ink, { skew: 0, align: 0, track: .16 }); }));
  box('speck', (w, h) => { rr(3, 3, w - 6, h - 6, 10, wh); T('SPECK', w * .08, h * .12, w * .84, h * .42, red, { skew: 0 }); T('SUBITO', w * .08, h * .64, w * .84, h * .24, ink, { skew: 0 }); }); box('orso', (w, h) => { rr(3, 3, w - 6, h - 6, 10, wh); const b = '#5a3317'; oval(w * .19, h * .56, h * .23, h * .24, b); oval(w * .125, h * .33, h * .09, h * .09, b); oval(w * .255, h * .33, h * .09, h * .09, b); oval(w * .19, h * .66, h * .10, h * .08, wh); T('ORSO', w * .36, h * .18, w * .56, h * .34, b, { skew: 0 }); T('E FIGLI', w * .36, h * .58, w * .56, h * .24, red, { skew: 0 }); });
  box('oil', (w, h) => { rr(2, 2, w - 4, h - 4, 12, wh); oval(w * .095, h * .60, h * .26, h * .27, red); poly(red, [w * .095 - h * .235, h * .50], [w * .095, h * .08], [w * .095 + h * .235, h * .50]); T('CANEDERLI', w * .19, h * .20, w * .77, h * .60, ink, { track: .16 }); });
  const t = tex(c, true); t.premultiplyAlpha = true; t.anisotropy = 16; return t;
}
/** Slick and cover disc of the front wheels: u repeats twice round the wheel, v 0..0.46 side wall from shoulder to rim, 0.50..0.78 the disc from 66 to 208 mm, 0.82..1 across the tread. data (half the size): R height, G roughness; blur: the mean round the wheel. */
function slick() {
  const W = 2048, H = 1024, c = TX.canvas(W, H), d = TX.canvas(W / 2, H / 2), g = c.getContext('2d'), h = d.getContext('2d'), r = TX.rng(23), Y = v => H * (1 - v), both = f => { f(g, 0); f(h, 1); }, band = (a, b, f, k) => { g.fillStyle = f; g.fillRect(0, Y(b), W, Y(a) - Y(b)); h.fillStyle = k; h.fillRect(0, Y(b), W, Y(a) - Y(b)); }, V = m => .5 + .28 * (m - .066) / .142; h.scale(.5, .5); g.fillStyle = '#0f0f11'; g.fillRect(0, 0, W, H); h.fillStyle = 'rgb(140,196,0)'; h.fillRect(0, 0, W, H);
  { const q = g.createLinearGradient(0, 0, 0, Y(.80)); [[0, '#1b1b1d'], [.12, '#262627'], [.5, '#212122'], [.88, '#262627'], [1, '#1b1b1d']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(0, 0, W, Y(.80)); h.fillStyle = 'rgb(140,222,0)'; h.fillRect(0, 0, W, Y(.80)); }
  for (let i = 0; i < 1500; i++) { const k = 20 + r() * 34 | 0, x = r() * W, l = 30 + r() * 220; g.fillStyle = `rgba(${k},${k},${k},.20)`; const y = r() * Y(.81); g.fillRect(x, y, l, 1 + r() * 2); g.fillRect(x - W, y, l, 1 + r() * 2); }
  for (const v of [.02, .435, .400, .375]) band(v - .002, v, '#1e1e21', 'rgb(205,130,0)');
  both((q, k) => { for (const [x, t, a, f, s] of [[.27, 'VIGOLANA', 158, '#b0a43c', .44], [.77, 'ENDURANCE', 96, '#38383a', .44]]) { q.save(); q.translate(W * x, Y(.205)); q.rotate(PI); word(q, t, -width(t, .15) * a * s / 2, -a / 2, a, { fill: k ? 'rgb(196,120,0)' : f, skew: -.16, sx: s, track: .15 }); q.restore(); } });       // tops of the letters point to the tread
  band(.48, V(.131), '#d9d9d3', 'rgb(140,120,0)'); band(V(.131), .80, '#7c6238', 'rgb(140,112,0)'); band(V(.1140), V(.1162), '#3a3a3c', 'rgb(140,120,0)'); band(V(.1303), V(.1318), '#55492f', 'rgb(110,140,0)');
  for (const [m, t, a, f, s] of [[.1665, 'BONDONE RACING', .0330, '#e9e6da', 1.62], [.1150, 'TRENTO', .0165, '#17171a', 2.9]]) { const k = a / .142 * .28 * H, w = width(t, .16) * k * s; g.save(); g.translate(W * .5, Y(V(m))); g.scale(-1, 1); if (m < .13) { g.fillStyle = '#d9d9d3'; g.fillRect(-w / 2 - 30, -k * .7, w + 60, k * 1.4); } word(g, t, -w / 2, -k / 2, k, { fill: f, skew: m > .13 ? -.12 * s : 0, sx: s, track: .16 }); g.restore(); }          // here the tops of the letters point outwards to a larger v: mirrored in the picture
  const a = TX.canvas(4, H), b = a.getContext('2d'); b.imageSmoothingQuality = 'high'; let s = c; for (let w = W / 4; w >= 4; w /= 4) { const e = TX.canvas(w, H); e.getContext('2d').drawImage(s, 0, 0, w, H); s = e; } b.drawImage(s, 0, 0, 4, H); return { map: tex(c, true, 2), data: tex(d, false, 2), blur: tex(a, true) };
}
const pool = new Map(), take = (k, make) => { let e = pool.get(k); if (!e) pool.set(k, e = { v: make(), n: 0 }); e.n++; return e.v; };
const release = k => { const e = pool.get(k); if (--e.n) return; pool.delete(k); (e.v.isTexture ? [e.v] : Object.values(e.v)).forEach(t => t.isTexture && t.dispose()); };

// ---- materials. The stock occlusion only dims reflections with USE_ENVMAP; the game feeds reflections another way, so do it here as well.
const SPEC_AO = ['aomap_fragment', '#ifndef USE_ENVMAP\nreflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);\n#endif'];
const patch = (m, key, uniforms = {}, vs = [], fs = []) => { if (m.aoMap) fs = [...fs, SPEC_AO]; const ins = (src, list) => list.reduce((s, [c, code]) => s.replace(`#include <${c}>`, `#include <${c}>\n${code}`), src); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = ins(s.vertexShader, vs); s.fragmentShader = ins(s.fragmentShader, fs); }; m.customProgramCacheKey = () => key; return m; };
/** Paint: solid or metallic colour, pictures, panel gaps with a bevel, clear coat (the only layer that mirrors: with a mirroring base the sky would show twice at flat angles). uv1.y = distance to the nearest gap (255 = 16 mm). Alpha of the vertex colour: metalness; above .9 satin black without clear coat, .5 the printed film at the top of the windscreen, which one can look through from inside. */
const paintMaterial = (base, decal) => { const m = new THREE.MeshPhysicalMaterial({ ...base, color: 0xffffff, vertexColors: true, metalness: 1, roughness: .34, clearcoat: .55, clearcoatRoughness: .02, side: THREE.DoubleSide }); m.defines.USE_UV = ''; return patch(m, 'lm-paint', { uDecal: { value: decal } }, [], [['common', 'float vMet = 0., gap = 0., dull = 0.; uniform sampler2D uDecal;'],
  ['color_fragment', '{ vec4 k = texture2D(uDecal, vUv, -.5); float a = vColor.a; dull = step(.9, a); bool film = abs(a - .5) < .1; if (film && !gl_FrontFacing) discard; vMet = film ? 0. : a * (1. - dull) * (1. - k.a); diffuseColor = vec4(diffuseColor.rgb * (1. - k.a) + k.rgb, opacity); float d = vAoMapUv.y * 16., w = max(fwidth(d), .02); gap = d > 15.5 ? 0. : (1. - smoothstep(1.2 - .5 * w, 1.2 + .5 * w, d)) * min(1., 2.4 / w); diffuseColor.rgb *= 1. - .92 * gap; if (!gl_FrontFacing) { diffuseColor.rgb = vec3(.008); vMet = 0.; dull = 1.; } }'],
  ['metalnessmap_fragment', 'metalnessFactor *= vMet; roughnessFactor = mix(mix(roughnessFactor, .55, dull), .8, gap);'],
  ['normal_fragment_maps', `{ float d = vAoMapUv.y * 16., w = fwidth(d); if (d < 4. && w < 1.5) { float H = -.0007 * (1. - smoothstep(1., 2.8, d)); vec3 X = dFdx(-vViewPosition), Yy = dFdy(-vViewPosition), R1 = cross(Yy, nonPerturbedNormal), R2 = cross(nonPerturbedNormal, X); float det = dot(X, R1) * faceDirection; vec3 gr = sign(det) * (dFdx(H) * R1 + dFdy(H) * R2), nn = normalize(abs(det) * nonPerturbedNormal - gr); nn = normalize(mix(nonPerturbedNormal, nn, 1. - smoothstep(.5, 1.5, w))); normal = nn; nonPerturbedNormal = nn; } }`],
  ['lights_fragment_end', 'if (vMet < .3) reflectedLight.directDiffuse *= 1. - .5 * smoothstep(.3, .7, (diffuseColor.r - 1.5 * max(diffuseColor.g, diffuseColor.b)) / max(diffuseColor.r, .01)); if (uNight.x > .5 && dull < .5) { vec3 lamps = textureLod(uCarEnv, tvDirW(reflect(-geometryViewDir, clearcoatNormal)), 1.7).rgb; clearcoatSpecularIndirect += lamps * smoothstep(.2, 1.2, max(lamps.r, max(lamps.g, lamps.b))) * (.03 + 1.3 * pow4(1. - saturate(dot(clearcoatNormal, geometryViewDir)))) * mix(1., tvAo, .75); }'], // bright orange is bleached by the tone curve of the picture. Night: the coat mirrors neon edges and lamps more clearly, without the drops (they would fray the lines) and without the sky (a veil would shift the orange)
  ['lights_physical_fragment', 'material.clearcoat *= 1. - dull; if (dull < .5 && vMet < .3) { material.specularColor *= .1; material.specularColorBlended *= .1; material.specularF90 = .06; } else if (dull > .5) { material.specularColor *= .35; material.specularColorBlended *= .35; }\n#define wBead(p_, c_, a_, f_, s_) (wBead(p_, c_, a_, f_, s_) * vec3(vec2(uNight.x > .5 ? .06 : 1.), 1.))\n']]); }; // large smooth surfaces right in front of the camera: at night the drops lie almost flat, else each one mirrors the neon lines
/** Trim sheet parts; uv1.y * 255 selects a glow slot: 1-4 brake discs, 5 rain light, 6 reflectors and 8 bulbs of the head lamps, 7 tail and brake lamps, 9 brake lamps. The game's neon line under the car (night) is kept off wheels and small parts. */
const trimMaterial = (base, tr, glow) => patch(new THREE.MeshStandardMaterial({ ...base, map: tr.map, roughnessMap: tr.rm, metalnessMap: tr.rm, metalness: 1, roughness: 1 }), 'lm-trim', { uGlow: { value: glow } }, [], [['common', 'uniform vec3 uGlow[10]; vec3 ownGlow = vec3(0.);'], ['emissivemap_fragment', '{ int gi = int(vAoMapUv.y * 255. + .5); if (gi > 5 && gi < 10) { float nv = saturate(dot(normal, normalize(vViewPosition))); totalEmissiveRadiance += uGlow[gi] * (gi == 6 ? .03 + .97 * pow(smoothstep(.54, 1., nv), 2.6) : gi == 8 ? 1. : .22 + .78 * smoothstep(.84, .99, nv)); } else if (gi > 0 && gi < 6) totalEmissiveRadiance += uGlow[gi] * texelRoughness.r; ownGlow = totalEmissiveRadiance; }'], ['aomap_fragment', 'totalEmissiveRadiance = ownGlow;']]);
const FRONT = 'mod(skinIndex.x - 1., 4.) < 1.5'; // front or rear wheel
const tyreMaterial = (base, t, blur) => patch(new THREE.MeshStandardMaterial({ ...base, map: t.map, roughnessMap: t.data, bumpMap: t.data, bumpScale: 2.2, roughness: 1, metalness: 0 }), 'lm-tyre', { uBlur: { value: blur }, uAvg: { value: t.blur } }, [['common', 'uniform vec2 uBlur; varying float vBl;'], ['begin_vertex', `vBl = ${FRONT} ? uBlur.x : uBlur.y;`]],
  [['common', 'uniform sampler2D uAvg; varying float vBl;'], ['map_fragment', 'diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(uAvg, vec2(.5, vMapUv.y)).rgb, vBl);'], ['normal_fragment_maps', 'normal = normalize(mix(normal, nonPerturbedNormal, vBl));'], ['aomap_fragment', 'totalEmissiveRadiance = vec3(0.);']]);
/** Really blended things: uv.y 0 windows (nothing to see from inside), 1 the veil that replaces the spokes at speed (uv.x = share covered), 2 lamp covers. */
const clearMaterial = (blur, lamps) => { const m = new THREE.ShaderMaterial({ uniforms: { ...G, uBlur: { value: blur }, uLamp: { value: lamps } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  vertexShader: `#include <common>
    #include <skinning_pars_vertex>
    uniform vec3 uOrg; uniform vec2 uBlur; varying vec3 vN, vW; varying vec2 vK;
    void main() {
      #include <beginnormal_vertex>
      #include <skinbase_vertex>
      #include <skinnormal_vertex>
      #include <begin_vertex>
      #include <skinning_vertex>
      vec4 w = modelMatrix * vec4(transformed, 1.); vN = mat3(modelMatrix) * objectNormal; vK = uv; gl_Position = projectionMatrix * viewMatrix * w; vW = w.xyz - uOrg; if (abs(uv.y - 1.) < .1) { vK.x *= ${FRONT} ? uBlur.x : uBlur.y; if (vK.x <= 0.) gl_Position = vec4(2., 2., 2., 1.); }
    }`,
  fragmentShader: `precision highp float; precision highp int; ${LIB}
    varying vec3 vN, vW; varying vec2 vK; uniform vec3 uLamp;
    void main() { vec3 V = normalize(cameraPosition - vW - uOrg), N = normalize(vN); bool inside = !gl_FrontFacing; if (dot(N, V) < 0.) N = -N; float nv = clamp(dot(N, V), 0., 1.), F = .04 + .96 * pow(1. - nv, 5.);
      if (abs(vK.y - 1.) < .1) { TvEnv e = tvEnvAt(vW, N); vec3 al = vec3(.30, .20, .07), c = al * (tvAmbient(N, e) * .35 + textureLod(uCarEnv, reflect(-V, N), 4.).rgb * .55); gl_FragColor = vec4(c * vK.x, vK.x); return; }
      if (inside) { gl_FragColor = vec4(vec3(0.), .02); return; }
      vec3 r = textureLod(uCarEnv, reflect(-V, N), 0.).rgb * F + tvSH(N) * .004; if (vK.y > 1.5) { gl_FragColor = vec4(r, .26 + .4 * pow(1. - nv, 3.)); return; } // smoked
      gl_FragColor = vec4(r, .34 + .5 * pow(1. - nv, 3.)); }` }); m.userData.tv = true; return m; };
/** Ghost and distant car: one mesh, colour and metalness (alpha) per vertex, roughness in uv1.y (1 = rain light). */
const coarseMaterial = (base, lamp) => { const m = new THREE.MeshStandardMaterial({ ...base, vertexColors: true, metalness: 1, roughness: 1, side: THREE.DoubleSide }); return patch(m, 'lm-coarse', { uLamp: { value: lamp } }, [], [['common', 'uniform vec3 uLamp; float vMet = 0.;'],
  ['color_fragment', 'diffuseColor = vec4(vColor.rgb, opacity); vMet = vColor.a;'], ['roughnessmap_fragment', 'roughnessFactor = vAoMapUv.y;'], ['metalnessmap_fragment', 'metalnessFactor = vMet;'], ['emissivemap_fragment', 'if (vAoMapUv.y > .99) totalEmissiveRadiance += uLamp * .35;']]); };

export { mul, about, tex, brand, patch, take, release, slick, paintMaterial, trimMaterial, tyreMaterial, clearMaterial, coarseMaterial }; // for js/car/gt.js
/** lod 0 = the car, lod 1 = the ghost (under 10k triangles, no cabin). */
export async function createLm({ lod = 0 } = {}) {
  const [info, C] = await Promise.all([loadPack(new URL(`../../assets/car/lm${lod}.bin`, import.meta.url)), lod ? null : import('./cabin.js').then(m => m.createCabin({ lod })).catch(e => { console.warn('No cabin:', e?.message || e); return null; })]);
  const group = new THREE.Group(); group.name = 'lm'; const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, pal = info.palette.map((h, i) => [...lin(h), info.metal[i]]), trash = [], own = [], used = [], share = (k, make) => { used.push(k); return take(k, make); };
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { }; // matrices are written by update() in the frame of the car
  const mesh = (name, mat, cast) => { const g = toGeometry(info, name, pal), o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .5, 0), 2.75); o.boundingBox = new THREE.Box3(new THREE.Vector3(-1.1, -.1, -2.5), new THREE.Vector3(1.1, 1.2, 2.6)); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  const base = { aoMap: share('ao', TX.aoRamp), aoMapIntensity: 1 }, glow = Array.from({ length: 10 }, () => new THREE.Vector3()), blur = new THREE.Vector2();
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; };
  const make = { // material, casts a shadow
    paint: () => [paintMaterial(base, share('decals', () => decals(info.decals))), true], carbon: () => { const t = share('carbon', weave); return [patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22, side: THREE.DoubleSide }), 'lm-carbon'), true]; },
    trim: () => [trimMaterial(base, share('trim', () => TX.trimSheet(info.trim)), glow), true], tyre: () => [tyreMaterial(base, share('tyre', slick), blur), true], clear: () => [clearMaterial(blur, glow[6]), false], body: () => [coarseMaterial(base, glow[5]), true] };
  for (const m of info.meshes) { const o = mesh(m.name, ...make[m.name]()); if (m.name === 'clear') o.renderOrder = 5; } if (C) { group.add(C.group); C.group.position.z = info.cabin; } // the cabin has a frame of its own

  const V = (x, y, z) => new THREE.Vector3(x, y, z), ex = V(.985, .202, .800), ed = V(.94, -.02, .34).normalize();
  const dims = { wheelbase: ZR - ZF, trackF: TF, trackR: TR, radiusF: RF, radiusR: RR, widthF: .30, widthR: .355, exhaust: [ex], exhaustDir: [ed], eye: V(.270, .830, -.360), tcam: V(0, 1.13, -.36), nose: V(0, .36, -2.36), front: V(0, .70, -1.50), rearLight: V(0, .500, 1.87), lamps: [V(-.718, .350, -1.95), V(.718, .350, -1.95)], frontWingTips: [V(-.95, .07, -2.1), V(.95, .07, -2.1)], rearWingTips: [V(-.985, .89, 2.43), V(.985, .89, 2.43)], plank: [V(0, .06, -1.6), V(0, .06, 1.6)] };
  const Z4 = [0, 0, 0, 0], soft = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, P0 = [0, 0, 0, 0], BL = [0, 0]; let first = true;
  function update(s = {}) {
    const steer = clamp(s.steer || 0, -.33, .33), sp = s.spin || Z4, tr = s.travel || Z4, bg = s.brakeGlow || Z4; about(m0, 1, 0, 0, 0, Z4); mats.set(m0, 0);
    for (let e = 0; e < 2; e++) { const d = first ? 0 : max(abs(sp[e * 2] - P0[e * 2]), abs(sp[e * 2 + 1] - P0[e * 2 + 1])); BL[e] += (soft(.10, .45, d) - BL[e]) * .3; if (BL[e] < .003) BL[e] = 0; } first = false; blur.set(BL[0], BL[1]); // the spokes fade into a veil with the angle covered since the last call
    for (let i = 0; i < 4; i++) { P0[i] = sp[i]; const u = (UP + i) * 16, w = (WH + i) * 16, q = (SP + i) * 16; about(m0, 0, 1, 0, i < 2 ? -steer : 0, AXLE[i]); m0[13] += min(tr[i], i < 2 ? .014 : .032); mats.set(m0, u); // bump stops: the tyres stay clear of the arches
      about(m0, 1, 0, 0, -sp[i], AXLE[i]); mul(mats, w, mats, u, m0, 0); if (BL[i >> 1] > .92) mats.fill(0, q, q + 16); else mats.copyWithin(q, w, w + 16); const g = bg[i]; glow[1 + i].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); }
    let g = s.rainLight ? 7 : .05; glow[5].set(g, g * .012, g * .008); g = s.headlights || 0; glow[6].set(g * 13, g * 11.4, g * 8.4); glow[8].copy(glow[6]); g = (s.brake > .04 ? 2.6 : 0) + (s.headlights ? .55 : 0) + .01; glow[7].set(g, g * .022, g * .008); g = (s.brake > .04 ? 2.6 : 0) + .01; glow[9].set(g, g * .022, g * .008);
    skel.boneTexture.needsUpdate = true; C?.update(s);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (C) { const k = C.proxy(mat); k.position.z = info.cabin; p.add(k); } return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); C?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
