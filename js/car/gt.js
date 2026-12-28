// GT car "Carega", an own design. createGt() -> { group, dims, update(state), proxy(mat), dispose() }, used like createCar(). See tools/gt for the baker.
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. Materials: js/car/lm.js. The cabin with the driver comes from js/car/cabin.js.
import * as THREE from 'three';
import { loadPack, toGeometry } from './load.js';
import * as TX from './textures.js';
import { mul, about, tex, brand, patch, take, release, slick, paintMaterial, trimMaterial, tyreMaterial, clearMaterial, coarseMaterial } from './lm.js';

const { abs, min, max } = Math, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const ZF = -1.25, ZR = 1.25, RF = .342, RR = .355, TF = 1.676, TR = 1.684, AXLE = [[-TF / 2, RF, ZF], [TF / 2, RF, ZF], [-TR / 2, RR, ZR], [TR / 2, RR, ZR]];
const NB = 13, UP = 1, WH = 5, SP = 9, m0 = new Float32Array(16); // bones: car, 4 uprights, 4 wheels, 4 sets of spokes (hidden at speed)
/** Paint of the car: colours along its length (z, a little slanted), from the nose to the tail. */
const FADE = [[-2.2, '#e2521c'], [-.9, '#b81f33'], [.5, '#651350'], [2., '#1f1140']].map(([t, h]) => { const c = new THREE.Color(h); return [t, [c.r, c.g, c.b]]; });
const fadeAt = (y, z) => { const t = z - .55 * (y - .5); let i = 0; while (i < FADE.length - 2 && t > FADE[i + 1][0]) i++; const [a, A] = FADE[i], [b, B] = FADE[i + 1]; let u = clamp((t - a) / (b - a), 0, 1); u = u * u * (3 - 2 * u); return A.map((x, k) => x + (B[k] - x) * u); };
function fade(g, slot) { const c = g.userData.ci, p = g.attributes.position, a = g.attributes.color; for (let i = 0; i < c.length; i++) if (c[i] === slot) { const q = fadeAt(p.getY(i), p.getZ(i)); for (let k = 0; k < 3; k++) a.array[i * 4 + k] = Math.round(q[k] * 65535); } a.needsUpdate = true; return g; }
/** Adds code after a chunk of a finished material, which gets a key of its own. */
const more = (m, key, chunk, code) => { const f = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { f(s, r); s.fragmentShader = s.fragmentShader.replace(`#include <${chunk}>`, `#include <${chunk}>\n${code}`); }; m.customProgramCacheKey = () => key; return m; };
// at night the light of the street lamps comes from a map and knows no shadow: the inner side of the rims stays dark by its baked shadow
const DEEP = '#ifdef TV_WORLD\nif (uNight.x > .5) { float o_ = mix(.06, 1., smoothstep(.25, .85, texture2D(aoMap, vAoMapUv).r)); reflectedLight.directDiffuse *= o_; reflectedLight.directSpecular *= o_; }\n#endif';
// no neon line at the lower edge at night (the endurance car shows none either): on the long flat floor the mirror of the wet road, which only knows what the picture shows, would stretch it down to the road
const DARK = 'totalEmissiveRadiance = vec3(0.);';
/** Number and name in colour with alpha. All names are invented. */
function decals(A) {
  const c = TX.canvas(2048, 2048), g = c.getContext('2d'), wh = '#f6f6f2', box = (n, f) => { const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); g.ox = x; g.oy = y; f(w, h); g.restore(); };
  const text = (t, sx, sk, track) => (w, h) => { g.font = `800 ${h * 1.24}px "Avenir Next Condensed","DIN Condensed","Roboto Condensed","Arial Narrow",sans-serif`; g.fillStyle = wh; g.textBaseline = 'alphabetic'; const m = g.measureText(t), H = m.actualBoundingBoxAscent, gap = h * track, W = [...t].reduce((s, q) => s + g.measureText(q).width + gap, -gap), k = h * .92 / H, s = min(k * sx, (w * .985 - abs(sk) * h) / W); let x = (w - W * s) / 2; for (const q of t) { g.save(); g.translate(x, h * .96); g.transform(s, 0, sk * k, k, -sk * h * .46, 0); g.fillText(q, 0, 0); g.restore(); x += (g.measureText(q).width + gap) * s; } };
  box('num', text('58', .80, -.12, 0)); box('name', text('CAREGA', 1.3, -.16, .30)); box('gp', (w, h) => brand(g, w, h, wh)); const t = tex(c, true); t.premultiplyAlpha = true; t.anisotropy = 16; return t;
}
/** lod 0 = the car, lod 1 = the ghost (under 10k triangles, no cabin). */
export async function createGt({ lod = 0 } = {}) {
  const [info, C] = await Promise.all([loadPack(new URL(`../../assets/car/gt${lod}.bin`, import.meta.url)), lod ? null : import('./cabin.js').then(m => m.createCabin({ lod, file: 'gtcabin0', turn: 13, calm: .06 })).catch(e => { console.warn('No cabin:', e?.message || e); return null; })]);
  const group = new THREE.Group(); group.name = 'gt'; const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, pal = info.palette.map((h, i) => [...lin(h), info.metal[i]]), trash = [], own = [], used = [], share = (k, make) => { used.push(k); return take(k, make); };
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { }; // matrices are written by update() in the frame of the car
  const mesh = (name, mat, cast) => { const g = toGeometry(info, name, pal), o = new THREE.SkinnedMesh(g, mat); if (g.userData.ci) fade(g, info.fade); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .6, 0), 2.75); o.boundingBox = new THREE.Box3(new THREE.Vector3(-1.1, -.1, -2.5), new THREE.Vector3(1.1, 1.45, 2.6)); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  const base = { aoMap: share('ao', TX.aoRamp), aoMapIntensity: 1 }, glow = Array.from({ length: 10 }, () => new THREE.Vector3()), blur = new THREE.Vector2();
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; };
  const make = { // material, casts a shadow
    paint: () => [paintMaterial(base, share('gt-decals', () => decals(info.decals))), true], carbon: () => { const t = share('carbon', weave); return [more(patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22, side: THREE.DoubleSide }), 'lm-carbon'), 'gt-carbon', 'aomap_fragment', DARK), true]; },
    trim: () => [more(trimMaterial(base, share('gt-trim', () => TX.trimSheet(info.trim)), glow), 'gt-trim', 'lights_fragment_begin', DEEP), true], tyre: () => [tyreMaterial(base, share('tyre', slick), blur), true], clear: () => [clearMaterial(blur, glow[6]), false], body: () => [coarseMaterial(base, glow[5]), true] };
  for (const m of info.meshes) { const o = mesh(m.name, ...make[m.name]()); if (m.name === 'clear') o.renderOrder = 5; } if (C) { group.add(C.group); C.group.position.set(0, ...info.cabin); } // the cabin has a frame of its own

  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  const dims = { wheelbase: ZR - ZF, trackF: TF, trackR: TR, radiusF: RF, radiusR: RR, widthF: .30, widthR: .325, exhaust: [V(-.075, .60, 2.11), V(.075, .60, 2.11)], exhaustDir: [V(0, 0, 1), V(0, 0, 1)], eye: V(.270, .980, .080), tcam: V(0, 1.30, -.10), nose: V(0, .40, -2.25), front: V(0, .70, -1.85), rearLight: V(0, .447, 2.06), lamps: [V(-.80, .60, -2.05), V(.80, .60, -2.05)], frontWingTips: [V(-.95, .08, -2.1), V(.95, .08, -2.1)], rearWingTips: [V(-.958, 1.33, 2.43), V(.958, 1.33, 2.43)], plank: [V(0, .066, -1.6), V(0, .066, 1.6)] };
  const Z4 = [0, 0, 0, 0], soft = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, P0 = [0, 0, 0, 0], BL = [0, 0]; let first = true;
  function update(s = {}) {
    const steer = clamp(s.steer || 0, -.29, .29), sp = s.spin || Z4, tr = s.travel || Z4, bg = s.brakeGlow || Z4; about(m0, 1, 0, 0, 0, Z4); mats.set(m0, 0);
    for (let e = 0; e < 2; e++) { const d = first ? 0 : max(abs(sp[e * 2] - P0[e * 2]), abs(sp[e * 2 + 1] - P0[e * 2 + 1])); BL[e] += (soft(.08, .36, d) - BL[e]) * .3; if (BL[e] < .003) BL[e] = 0; } first = false; blur.set(BL[0], BL[1]); // the spokes fade into a veil with the angle covered since the last call
    for (let i = 0; i < 4; i++) { P0[i] = sp[i]; const u = (UP + i) * 16, w = (WH + i) * 16, q = (SP + i) * 16; about(m0, 0, 1, 0, i < 2 ? -steer : 0, AXLE[i]); m0[13] += clamp(tr[i], -.035, .034); mats.set(m0, u); // bump stops: the tyres stay clear of the arches
      about(m0, 1, 0, 0, -sp[i], AXLE[i]); mul(mats, w, mats, u, m0, 0); if (BL[i >> 1] > .92) mats.fill(0, q, q + 16); else mats.copyWithin(q, w, w + 16); const g = bg[i]; glow[1 + i].set(g * g * .75, g ** 5 * .3, g ** 8 * .04); }
    let g = s.rainLight ? 7 : .05; glow[5].set(g, g * .012, g * .008); g = s.headlights || 0; glow[8].set(1.3 + g * 12, 1.25 + g * 10.6, 1.1 + g * 7.6); g = (s.brake > .04 ? 3 : 0) + .55; glow[7].set(g, g * .022, g * .008); // strips of light in the lamps burn by day, too
    skel.boneTexture.needsUpdate = true; C?.update(s);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (C) { const k = C.proxy(mat); k.position.set(0, ...info.cabin); p.add(k); } return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); C?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
