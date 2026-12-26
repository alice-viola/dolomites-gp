// Closed Le Mans prototype "Adamello R4". createLm() -> { group, dims, update(state), proxy(mat), dispose() }, used like createCar(). See tools/lm for the baker.
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. The cabin with the driver comes from js/car/cabin.js.
import * as THREE from 'three';
import { loadPack, toGeometry } from './load.js';
import * as TX from './textures.js';
import { word, width } from './letters.js';
import { LIB, G } from '../gfx/lib.js';

const { sin, cos, abs, min, max, PI } = Math, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const ZF = -1.331, ZR = 1.331, RF = .320, RR = .355, TF = 1.534, TR = 1.504, AXLE = [[-TF / 2, RF, ZF], [TF / 2, RF, ZF], [-TR / 2, RR, ZR], [TR / 2, RR, ZR]];
const NB = 13, UP = 1, WH = 5, SP = 9; // bones: car, 4 uprights, 4 wheels, 4 sets of spokes (hidden at speed)

// ---- column-major 4x4 helpers writing into plain arrays (no allocation)
const m0 = new Float32Array(16);
const mul = (o, k, a, i, b, j) => { for (let c = 0; c < 4; c++) { const x = b[j + c * 4], y = b[j + c * 4 + 1], z = b[j + c * 4 + 2], w = b[j + c * 4 + 3]; for (let r = 0; r < 4; r++) o[k + c * 4 + r] = a[i + r] * x + a[i + 4 + r] * y + a[i + 8 + r] * z + a[i + 12 + r] * w; } };
/** rotation by a about the axis x, y, z through the point p */
const about = (m, x, y, z, a, p) => { const c = cos(a), s = sin(a), t = 1 - c, [px, py, pz] = p; m[0] = t * x * x + c; m[1] = t * x * y + s * z; m[2] = t * x * z - s * y; m[3] = 0; m[4] = t * x * y - s * z; m[5] = t * y * y + c; m[6] = t * y * z + s * x; m[7] = 0; m[8] = t * x * z + s * y; m[9] = t * y * z - s * x; m[10] = t * z * z + c; m[11] = 0; m[12] = px - m[0] * px - m[4] * py - m[8] * pz; m[13] = py - m[1] * px - m[5] * py - m[9] * pz; m[14] = pz - m[2] * px - m[6] * py - m[10] * pz; m[15] = 1; };

// ---- textures, drawn once and shared by all cars
const tex = (c, srgb, rx = 1, ry = 1, aniso = 8) => { const t = new THREE.CanvasTexture(c); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.repeat.set(rx, ry); return t; };
const fit = (g, t, x, y, w, h, fill, o = {}) => { const k = width(t, o.track), sk = abs(o.skew ?? .18), sx = min(o.wide || 1.3, (w / h - sk) / k), H = sx < .7 ? w / (k * .7 + sk) : h, s = max(sx, .7), W = (k * s + sk) * H; word(g, t, x + (w - W) * (o.align ?? .5), y + (h - H) / 2, H, { fill, skew: o.skew ?? -.18, sx: s, track: o.track, r: o.r }); };
/** Words, numbers and stickers in colour with alpha. All names are invented. */
function decals(A) {
  const c = TX.canvas(2048, 2048), g = c.getContext('2d'); const t = tex(c, true); t.premultiplyAlpha = true; t.anisotropy = 16; return t;
}
/** Slick: u repeats twice round the wheel, v 0..0.46 side wall from shoulder to rim, 0.5..1 across the tread. data: R height, G roughness; blur: the mean round the wheel. */
function slick() {
  const W = 2048, H = 512, c = TX.canvas(W, H), d = TX.canvas(W, H), g = c.getContext('2d'), h = d.getContext('2d'), r = TX.rng(23), Y = v => H * (1 - v), both = f => { f(g, 0); f(h, 1); }; g.fillStyle = '#0f0f11'; g.fillRect(0, 0, W, H); h.fillStyle = 'rgb(140,196,0)'; h.fillRect(0, 0, W, H);
  { const q = g.createLinearGradient(0, 0, 0, H / 2); [[0, '#1b1b1d'], [.12, '#262627'], [.5, '#212122'], [.88, '#262627'], [1, '#1b1b1d']].forEach(([p, k]) => q.addColorStop(p, k)); g.fillStyle = q; g.fillRect(0, 0, W, H / 2); h.fillStyle = 'rgb(140,222,0)'; h.fillRect(0, 0, W, H / 2); }
  for (let i = 0; i < 1500; i++) { const k = 20 + r() * 34 | 0, x = r() * W, l = 30 + r() * 220; g.fillStyle = `rgba(${k},${k},${k},.20)`; const y = r() * H / 2; g.fillRect(x, y, l, 1 + r() * 2); g.fillRect(x - W, y, l, 1 + r() * 2); }
  for (const v of [.02, .435, .400, .375]) { g.fillStyle = '#1e1e21'; g.fillRect(0, Y(v), W, 2); h.fillStyle = 'rgb(205,130,0)'; h.fillRect(0, Y(v), W, 3); }
  both((q, k) => { for (const [x, t, a, f, s] of [[.27, 'VIGOLANA', 96, '#ffe200', .92], [.77, 'ENDURANCE', 62, '#e9e9e4', .92]]) { q.save(); q.translate(W * x, Y(.205)); q.rotate(PI); word(q, t, -width(t, .15) * a * s / 2, -a / 2, a, { fill: k ? 'rgb(196,120,0)' : f, skew: -.16, sx: s, track: .15 }); q.restore(); } });       // tops of the letters point to the tread
  const a = TX.canvas(4, H), b = a.getContext('2d'); b.imageSmoothingQuality = 'high'; let s = c; for (let w = W / 4; w >= 4; w /= 4) { const e = TX.canvas(w, H); e.getContext('2d').drawImage(s, 0, 0, w, H); s = e; } b.drawImage(s, 0, 0, 4, H); return { map: tex(c, true, 2), data: tex(d, false, 2), blur: tex(a, true) };
}
const pool = new Map(), take = (k, make) => { let e = pool.get(k); if (!e) pool.set(k, e = { v: make(), n: 0 }); e.n++; return e.v; };
const release = k => { const e = pool.get(k); if (--e.n) return; pool.delete(k); (e.v.isTexture ? [e.v] : Object.values(e.v)).forEach(t => t.isTexture && t.dispose()); };

// ---- materials. The stock occlusion only dims reflections with USE_ENVMAP; the game feeds reflections another way, so do it here as well.
const SPEC_AO = ['aomap_fragment', '#ifndef USE_ENVMAP\nreflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);\n#endif'];
const patch = (m, key, uniforms = {}, vs = [], fs = []) => { if (m.aoMap) fs = [...fs, SPEC_AO]; const ins = (src, list) => list.reduce((s, [c, code]) => s.replace(`#include <${c}>`, `#include <${c}>\n${code}`), src); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = ins(s.vertexShader, vs); s.fragmentShader = ins(s.fragmentShader, fs); }; m.customProgramCacheKey = () => key; return m; };
/** Paint: solid or metallic colour, pictures, panel gaps with a bevel, clear coat. uv1.y = distance to the nearest gap (255 = 16 mm). Alpha of the vertex colour: metalness; above .9 satin black without clear coat. */
const paintMaterial = (base, decal) => { const m = new THREE.MeshPhysicalMaterial({ ...base, color: 0xffffff, vertexColors: true, metalness: 1, roughness: .34, clearcoat: 1, clearcoatRoughness: .02, side: THREE.DoubleSide }); m.defines.USE_UV = ''; return patch(m, 'lm-paint', { uDecal: { value: decal } }, [], [['common', 'float vMet = 0., gap = 0., dull = 0.; uniform sampler2D uDecal;'],
  ['color_fragment', '{ vec4 k = texture2D(uDecal, vUv, -.5); float a = vColor.a; dull = step(.9, a); vMet = a * (1. - dull) * (1. - k.a); diffuseColor = vec4(diffuseColor.rgb * (1. - k.a) + k.rgb, opacity); float d = vAoMapUv.y * 16., w = max(fwidth(d), .02); gap = d > 15.5 ? 0. : (1. - smoothstep(1.2 - .5 * w, 1.2 + .5 * w, d)) * min(1., 2.4 / w); diffuseColor.rgb *= 1. - .92 * gap; if (!gl_FrontFacing) { diffuseColor.rgb = vec3(.008); vMet = 0.; dull = 1.; } }'],
  ['metalnessmap_fragment', 'metalnessFactor *= vMet; roughnessFactor = mix(mix(roughnessFactor, .55, dull), .8, gap);'],
  ['normal_fragment_maps', `{ float d = vAoMapUv.y * 16., w = fwidth(d); if (d < 4. && w < 1.5) { float H = -.0007 * (1. - smoothstep(1., 2.8, d)); vec3 X = dFdx(-vViewPosition), Yy = dFdy(-vViewPosition), R1 = cross(Yy, nonPerturbedNormal), R2 = cross(nonPerturbedNormal, X); float det = dot(X, R1) * faceDirection; vec3 gr = sign(det) * (dFdx(H) * R1 + dFdy(H) * R2), nn = normalize(abs(det) * nonPerturbedNormal - gr); nn = normalize(mix(nonPerturbedNormal, nn, 1. - smoothstep(.5, 1.5, w))); normal = nn; nonPerturbedNormal = nn; } }`],
  ['lights_physical_fragment', 'material.clearcoat *= 1. - dull; if (dull < .5 && vMet < .3 && dot(diffuseColor.rgb, vec3(1.)) < .03) { material.specularColor *= .15; material.specularColorBlended *= .15; }']]); };
/** Trim sheet parts; uv1.y * 255 selects a glow slot: 1-4 brake discs, 5 rain light, 6 head lamps, 7 rear lamps. */
const trimMaterial = (base, tr, glow) => patch(new THREE.MeshStandardMaterial({ ...base, map: tr.map, roughnessMap: tr.rm, metalnessMap: tr.rm, metalness: 1, roughness: 1 }), 'lm-trim', { uGlow: { value: glow } }, [], [['common', 'uniform vec3 uGlow[8];'], ['emissivemap_fragment', '{ int gi = int(vAoMapUv.y * 255. + .5); if (gi > 4 && gi < 8) totalEmissiveRadiance += uGlow[gi]; else if (gi > 0 && gi < 5) totalEmissiveRadiance += uGlow[gi] * texelRoughness.r; }']]);
const FRONT = 'mod(skinIndex.x - 1., 4.) < 1.5'; // front or rear wheel
const tyreMaterial = (base, t, blur) => patch(new THREE.MeshStandardMaterial({ ...base, map: t.map, roughnessMap: t.data, bumpMap: t.data, bumpScale: 2.2, roughness: 1, metalness: 0 }), 'lm-tyre', { uBlur: { value: blur }, uAvg: { value: t.blur } }, [['common', 'uniform vec2 uBlur; varying float vBl;'], ['begin_vertex', `vBl = ${FRONT} ? uBlur.x : uBlur.y;`]],
  [['common', 'uniform sampler2D uAvg; varying float vBl;'], ['map_fragment', 'diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(uAvg, vec2(.5, vMapUv.y)).rgb, vBl);'], ['normal_fragment_maps', 'normal = normalize(mix(normal, nonPerturbedNormal, vBl));']]);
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
      vec3 r = textureLod(uCarEnv, reflect(-V, N), 0.).rgb * F + tvSH(N) * .004; if (vK.y > 1.5) { gl_FragColor = vec4(r, .05 + .4 * pow(1. - nv, 3.)); return; }
      gl_FragColor = vec4(r, .34 + .5 * pow(1. - nv, 3.)); }` }); m.userData.tv = true; return m; };
/** Ghost and distant car: one mesh, colour and metalness (alpha) per vertex, roughness in uv1.y (1 = rain light). */
const coarseMaterial = (base, lamp) => { const m = new THREE.MeshStandardMaterial({ ...base, vertexColors: true, metalness: 1, roughness: 1, side: THREE.DoubleSide }); return patch(m, 'lm-coarse', { uLamp: { value: lamp } }, [], [['common', 'uniform vec3 uLamp; float vMet = 0.;'],
  ['color_fragment', 'diffuseColor = vec4(vColor.rgb, opacity); vMet = vColor.a;'], ['roughnessmap_fragment', 'roughnessFactor = vAoMapUv.y;'], ['metalnessmap_fragment', 'metalnessFactor = vMet;'], ['emissivemap_fragment', 'if (vAoMapUv.y > .99) totalEmissiveRadiance += uLamp * .35;']]); };

/** lod 0 = the car, lod 1 = the ghost (under 10k triangles, no cabin). */
export async function createLm({ lod = 0 } = {}) {
  const [info, C] = await Promise.all([loadPack(new URL(`../../assets/car/lm${lod}.bin`, import.meta.url)), lod ? null : import('./cabin.js').then(m => m.createCabin({ lod })).catch(e => { console.warn('No cabin:', e?.message || e); return null; })]);
  const group = new THREE.Group(); group.name = 'lm'; const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, pal = info.palette.map((h, i) => [...lin(h), info.metal[i]]), trash = [], own = [], used = [], share = (k, make) => { used.push(k); return take(k, make); };
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { }; // matrices are written by update() in the frame of the car
  const mesh = (name, mat, cast) => { const g = toGeometry(info, name, pal), o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .5, 0), 2.75); o.boundingBox = new THREE.Box3(new THREE.Vector3(-1.1, -.1, -2.5), new THREE.Vector3(1.1, 1.2, 2.6)); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  const base = { aoMap: share('ao', TX.aoRamp), aoMapIntensity: 1 }, glow = Array.from({ length: 8 }, () => new THREE.Vector3()), blur = new THREE.Vector2();
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; };
  const make = { // material, casts a shadow
    paint: () => [paintMaterial(base, share('decals', () => decals(info.decals))), true], carbon: () => { const t = share('carbon', weave); return [patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22, side: THREE.DoubleSide }), 'lm-carbon'), true]; },
    trim: () => [trimMaterial(base, share('trim', () => TX.trimSheet(info.trim)), glow), true], tyre: () => [tyreMaterial(base, share('tyre', slick), blur), true], clear: () => [clearMaterial(blur, glow[6]), false], body: () => [coarseMaterial(base, glow[5]), true] };
  for (const m of info.meshes) { const o = mesh(m.name, ...make[m.name]()); if (m.name === 'clear') o.renderOrder = 5; } if (C) group.add(C.group);

  const V = (x, y, z) => new THREE.Vector3(x, y, z), ex = V(.985, .165, .800), ed = V(1, -.05, .25).normalize();
  const dims = { wheelbase: ZR - ZF, trackF: TF, trackR: TR, radiusF: RF, radiusR: RR, widthF: .30, widthR: .355, exhaust: [ex], exhaustDir: [ed], eye: V(.270, .800, 0), tcam: V(0, 1.12, -.02), nose: V(0, .36, -2.34), rearLight: V(0, .40, 2.24), lamps: [V(-.71, .43, -2.06), V(.71, .43, -2.06)], frontWingTips: [V(-.95, .07, -2.1), V(.95, .07, -2.1)], rearWingTips: [V(-.985, .84, 2.44), V(.985, .84, 2.44)], plank: [V(0, .06, -1.6), V(0, .06, 1.6)] };
  const Z4 = [0, 0, 0, 0], soft = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, P0 = [0, 0, 0, 0], BL = [0, 0]; let first = true;
  function update(s = {}) {
    const steer = s.steer || 0, sp = s.spin || Z4, tr = s.travel || Z4, bg = s.brakeGlow || Z4; about(m0, 1, 0, 0, 0, Z4); mats.set(m0, 0);
    for (let e = 0; e < 2; e++) { const d = first ? 0 : max(abs(sp[e * 2] - P0[e * 2]), abs(sp[e * 2 + 1] - P0[e * 2 + 1])); BL[e] += (soft(.10, .45, d) - BL[e]) * .3; if (BL[e] < .003) BL[e] = 0; } first = false; blur.set(BL[0], BL[1]); // the spokes fade into a veil with the angle covered since the last call
    for (let i = 0; i < 4; i++) { P0[i] = sp[i]; const u = (UP + i) * 16, w = (WH + i) * 16, q = (SP + i) * 16; about(m0, 0, 1, 0, i < 2 ? -steer : 0, AXLE[i]); m0[13] += tr[i]; mats.set(m0, u); about(m0, 1, 0, 0, -sp[i], AXLE[i]); mul(mats, w, mats, u, m0, 0); if (BL[i >> 1] > .92) mats.fill(0, q, q + 16); else mats.copyWithin(q, w, w + 16); const g = bg[i]; glow[1 + i].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); }
    let g = s.rainLight ? 7 : .05; glow[5].set(g, g * .012, g * .008); g = s.headlights || 0; glow[6].set(g * 9, g * 8.2, g * 6.6); g = (s.brake > .04 ? 5 : 0) + (s.headlights ? .9 : 0) + .02; glow[7].set(g, g * .035, g * .012);
    skel.boneTexture.needsUpdate = true; C?.update(s);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (C) p.add(C.proxy(mat)); return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); C?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
