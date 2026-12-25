// V10-era single seater. createCar() -> { group, dims, update(state), dispose() }. See tools/car for the baker.
import * as THREE from 'three';
import { loadPack, toGeometry, recolour } from './load.js';
import * as TX from './textures.js';
import { liveryById } from './liveries.js';

const { sin, cos, tan, sqrt, tanh, abs, min, max } = Math, rad = Math.PI / 180, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const WB = 3.10, TF = 1.47, TR = 1.42, R = .33, CAMF = 2.6 * rad, CAMR = 1 * rad;
const B = { cFL: 1, cFR: 2, cRL: 3, cRR: 4, uFL: 5, uFR: 6, wFL: 7, wFR: 8, wRL: 9, wRR: 10, tFL: 11, tFR: 12, wheel: 13, head: 14, uaL: 15, uaR: 16, faL: 17, faR: 18, uRL: 19, uRR: 20 }, SPOKES = 14, NB = 25;   // spoke bones = wheel bones + 14, collapsed at speed
// steering geometry (right side): lower ball joint, king pin direction, track rod end
const LBJ = [.612, .205, -1.558], KP = (() => { const d = [-.012, .247, .016], l = Math.hypot(...d); return d.map(x => x / l); })(), TRE = [.585, .445, -1.662];
const SWC = [0, .560, -.470], SWT = -24 * rad, HEAD = [0, .584, .020], SHOULDER = [.172, .575, .035], L1 = .285, L2 = .255, WRIST = [.146, -.030, .062];

// ---- minimal column-major 4x4 helpers writing straight into the bone array (no allocation)
const m0 = new Float32Array(16), m1 = new Float32Array(16);
const ident = m => { m.fill(0); m[0] = m[5] = m[10] = m[15] = 1; return m; };
const axis = (m, x, y, z, a) => { const c = cos(a), s = sin(a), t = 1 - c; m[0] = t * x * x + c; m[1] = t * x * y + s * z; m[2] = t * x * z - s * y; m[3] = 0; m[4] = t * x * y - s * z; m[5] = t * y * y + c; m[6] = t * y * z + s * x; m[7] = 0; m[8] = t * x * z + s * y; m[9] = t * y * z - s * x; m[10] = t * z * z + c; m[11] = 0; m[12] = m[13] = m[14] = 0; m[15] = 1; return m; };
const mul = (o, k, a, i, b, j) => { for (let c = 0; c < 4; c++) { const x = b[j + c * 4], y = b[j + c * 4 + 1], z = b[j + c * 4 + 2], w = b[j + c * 4 + 3]; for (let r = 0; r < 4; r++) o[k + c * 4 + r] = a[i + r] * x + a[i + 4 + r] * y + a[i + 8 + r] * z + a[i + 12 + r] * w; } };

const PATCH = { // paint: decal masks, metallic flakes, panel gaps with a small bevel. uv1.y = distance to the nearest gap (255 = 16 mm)
  vs: 'varying vec3 vCar;', fs: `varying vec3 vCar; uniform sampler2D uDecal; uniform vec4 uCol[3]; float gap = 0.;
    vec3 flk(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx) - .5; }`,
  color: `{ vec3 k = texture2D(uDecal, vUv, -.6).rgb; vec4 c = mix(mix(mix(vec4(diffuseColor.rgb, vColor.a), uCol[0], k.r), uCol[1], k.g), uCol[2], k.b); diffuseColor = vec4(c.rgb, opacity); vMet = c.a;
    float d = vAoMapUv.y * 16., w = max(fwidth(d), .02); gap = d > 15.5 ? 0. : (1. - smoothstep(.75 - .5 * w, .75 + .5 * w, d)) * min(1., 1.5 / w); diffuseColor.rgb *= 1. - .9 * gap; }`,
  normal: `{ vec3 fw = fwidth(vCar) * 1150.; float fa = .05 * vMet * (1. - smoothstep(.35, 1.2, max(fw.x, max(fw.y, fw.z)))); if (fa > .001) normal = normalize(normal + mat3(viewMatrix) * flk(floor(vCar * 1150.)) * fa);
    float d = vAoMapUv.y * 16., w = fwidth(d); if (d < 3. && w < 1.5) { float H = -.0005 * (1. - smoothstep(.6, 1.9, d)); vec3 X = dFdx(-vViewPosition), Yy = dFdy(-vViewPosition), R1 = cross(Yy, nonPerturbedNormal), R2 = cross(nonPerturbedNormal, X); float det = dot(X, R1) * faceDirection; vec3 gr = sign(det) * (dFdx(H) * R1 + dFdy(H) * R2); vec3 nn = normalize(abs(det) * nonPerturbedNormal - gr); nn = normalize(mix(nonPerturbedNormal, nn, 1. - smoothstep(.5, 1.5, w))); normal = nn; nonPerturbedNormal = nn; } }` };
// The stock AO chunk only dims reflections when USE_ENVMAP is set; the game feeds reflections another way, so do it here as well.
const SPEC_AO = ['aomap_fragment', '#ifndef USE_ENVMAP\nreflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);\n#endif'];
const patch = (m, key, uniforms = {}, vs = [], fs = []) => { // vs, fs: [[chunk, code inserted after it], ...]
  if (m.aoMap) fs = [...fs, SPEC_AO]; const ins = (src, list) => list.reduce((s, [c, code]) => s.replace(`#include <${c}>`, `#include <${c}>\n${code}`), src); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = ins(s.vertexShader, vs); s.fragmentShader = ins(s.fragmentShader, fs); }; m.customProgramCacheKey = () => key; m.userData.uniforms = uniforms; return m; };
function paintMaterial(base, decal, inks) {
  const m = new THREE.MeshPhysicalMaterial({ ...base, color: 0xffffff, vertexColors: true, metalness: 1, roughness: .36, clearcoat: 1, clearcoatRoughness: .02 }); m.defines.USE_UV = '';
  return patch(m, 'car-paint', { uDecal: { value: decal }, uCol: { value: inks } }, [['common', PATCH.vs], ['begin_vertex', 'vCar = position;']],
    [['common', 'float vMet = 0.;'], ['color_pars_fragment', PATCH.fs], ['color_fragment', PATCH.color], ['metalnessmap_fragment', 'metalnessFactor *= vMet; roughnessFactor = mix(roughnessFactor, .8, gap);'], ['normal_fragment_maps', PATCH.normal]]);
}
/** Trim sheet parts; uv1.y * 255 selects a glow slot: 1..4 brake discs, 5 rain light. */
const trimMaterial = (base, tr, glow) => patch(new THREE.MeshStandardMaterial({ ...base, map: tr.map, roughnessMap: tr.rm, metalnessMap: tr.rm, metalness: 1, roughness: 1 }), 'car-trim', { uGlow: { value: glow } }, [],
  [['common', 'uniform vec3 uGlow[6];'], ['emissivemap_fragment', '{ int gi = int(vAoMapUv.y * 255. + .5); if (gi > 0 && gi < 6) { totalEmissiveRadiance += uGlow[gi] * texelRoughness.r; } }']]);
/** Tyre: albedo and relief fade into their average around the wheel when it spins fast (uBlur per wheel). */
const tyreMaterial = (base, t, blur) => patch(new THREE.MeshStandardMaterial({ ...base, map: t.map, roughnessMap: t.data, bumpMap: t.data, bumpScale: 1.6, roughness: 1, metalness: 0 }), 'car-tyre', { uBlur: { value: blur }, uAvg: { value: t.blur } },
  [['common', 'uniform float uBlur[4]; varying float vBl;'], ['begin_vertex', 'vBl = uBlur[int(skinIndex.x + .5) - 7];']],
  [['common', 'uniform sampler2D uAvg; varying float vBl;'], ['map_fragment', 'diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(uAvg, vec2(.5, vMapUv.y)).rgb, vBl);'], ['normal_fragment_maps', 'normal = normalize(mix(normal, nonPerturbedNormal, vBl));']]);
/** Stand-in for the spokes at speed. Coverage is dithered, not blended: it needs no sorting, writes depth and resolves under temporal AA. */
const blurMaterial = (tr, ao, blur) => patch(new THREE.MeshStandardMaterial({ aoMap: ao, aoMapIntensity: 0, map: tr.map, roughnessMap: tr.rm, metalnessMap: tr.rm, metalness: 1 }), 'car-blur', { uBlur: { value: blur } },
  [['common', 'uniform float uBlur[4]; varying float vBl;'], ['begin_vertex', 'vBl = uBlur[int(skinIndex.x + .5) - 7];']], [['common', 'varying float vBl;'], ['map_fragment', `{
#ifdef TV_LIB
    float ign = tvIGN(gl_FragCoord.xy);
#else
    float ign = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));
#endif
    if (vAoMapUv.x * vBl <= ign) discard; }`]]);
/** Shell and visor; uv1.y = 1 marks the visor, whose thin-film tint (310 nm optical thickness) shifts from blue to violet to red with the viewing angle. */
const helmetMaterial = (base, rm) => patch(new THREE.MeshPhysicalMaterial({ ...base, vertexColors: true, roughnessMap: rm, metalnessMap: rm, metalness: 1, roughness: 1, clearcoat: 1, clearcoatRoughness: .02 }), 'car-helmet', {}, [],
  [['normal_fragment_maps', '{ float c = saturate(dot(normal, normalize(vViewPosition))), k = 12.566 * 310. * sqrt(1. - (1. - c * c) / 2.25); if (vAoMapUv.y > .5) diffuseColor.rgb = .012 + .34 * (.5 - .5 * cos(k / vec3(650., 540., 450.))); }']]);
/** Distant car: one mesh, colour and metalness (alpha) per vertex, roughness in uv1.y (1 = rain light). */
const coarseMaterial = (base, decal, inks, lamp) => { const m = new THREE.MeshStandardMaterial({ ...base, vertexColors: true, metalness: 1, roughness: 1 }); m.defines.USE_UV = ''; return patch(m, 'car-coarse', { uDecal: { value: decal }, uCol: { value: inks }, uLamp: { value: lamp } }, [], [['common', 'uniform sampler2D uDecal; uniform vec4 uCol[3]; uniform vec3 uLamp; float vMet = 0.;'],
  ['color_fragment', '{ vec3 k = texture2D(uDecal, vUv).rgb; vec4 c = mix(mix(mix(vColor, uCol[0], k.r), uCol[1], k.g), uCol[2], k.b); diffuseColor = vec4(c.rgb, opacity); vMet = c.a; }'],
  ['roughnessmap_fragment', 'roughnessFactor = vAoMapUv.y;'], ['metalnessmap_fragment', 'metalnessFactor = vMet;'], ['emissivemap_fragment', 'if (vAoMapUv.y > .99) totalEmissiveRadiance += uLamp;']]); };
/** Steering wheel display. uv y 0..0.75 = LCD, 0.8..1 = shift lights; digits are picked from the glyph row, so nothing is uploaded per frame. */
const screenMaterial = (tex, u) => { const m = new THREE.MeshStandardMaterial({ color: 0x050607, roughness: .25 }); m.defines.USE_UV = ''; return patch(m, 'car-screen', { uScr: { value: tex }, ...u }, [], [['common', `uniform sampler2D uScr; uniform vec4 uDig; uniform float uShift;
    float glyph(vec2 p, vec4 r, float d){ vec2 q = (p - r.xy) / r.zw, i = step(vec2(0.), q) * step(q, vec2(1.)); return i.x * i.y * texture2D(uScr, vec2((d + clamp(q.x, .02, .98)) / 12., .0215 + clamp(q.y, 0., 1.) * .1995)).g; }`],
  ['emissivemap_fragment', `{ vec2 p = vec2(vUv.x, vUv.y / .75); if (vUv.y < .78) { vec3 e = texture2D(uScr, vec2(p.x, .465 + p.y * .535)).rgb; e += vec3(1., .95, .75) * glyph(p, vec4(.405, .24, .19, .58), uDig.x) + vec3(.5, .95, .7) * (glyph(p, vec4(.035, .42, .095, .34), uDig.y) + glyph(p, vec4(.135, .42, .095, .34), uDig.z) + glyph(p, vec4(.235, .42, .095, .34), uDig.w)); totalEmissiveRadiance += e * 1.1; }
    else { float n = 15., x = vUv.x * n, k = floor(x); vec2 q = vec2(fract(x) - .5, ((vUv.y - .8) / .2 - .5) * .75); float on = step(k + .5, uShift * n), l = 1. - smoothstep(.30, .40, length(q)), c = exp(-dot(q, q) * 18.); vec3 c0 = k < 5. ? vec3(.05, 1., .15) : k < 10. ? vec3(1., .06, .03) : vec3(.10, .22, 1.); diffuseColor.rgb = mix(diffuseColor.rgb, c0 * .10 + .02, l); totalEmissiveRadiance += c0 * on * (l * 2.4 + c * 3.); } }`]]); };

/** Textures are drawn once and shared by all cars; the last dispose() frees them. */
const pool = new Map(), take = (k, make) => { let e = pool.get(k); if (!e) pool.set(k, e = { v: make(), n: 0 }); e.n++; return e.v; };
const release = k => { const e = pool.get(k); if (--e.n) return; pool.delete(k); (e.v.isTexture ? [e.v] : Object.values(e.v)).forEach(t => t.isTexture && t.dispose()); };

/** livery: id from js/car/liveries.js. setLivery(id) on the result repaints the car at once. */
export async function createCar({ lod = 0, livery } = {}) {
  const info = await loadPack(new URL(`../../assets/car/car${lod}.bin`, import.meta.url)), group = new THREE.Group(); group.name = 'car';
  const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; }, trash = []; let liv = liveryById(livery);
  const palette = l => info.palette.map((h, i) => { const c = l.paint[info.slots[i]]; return c ? [...lin(c[0]), c[1]] : [...lin(h), info.metal[i]]; }), pal = palette(liv), geo = n => toGeometry(info, n, pal);
  const used = [], tex = (k, make) => { used.push(k); return take(k, make); }, ao = tex('ao', TX.aoRamp), base = { aoMap: ao, aoMapIntensity: 1 };
  // ---- skeleton in the car frame: matrices are written by update(), never multiplied with world matrices (keeps precision far from the origin)
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())), bones = skel.boneMatrices; skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { };
  const mesh = (name, mat, skinned, cast) => { const g = geo(name); let o; if (skinned) { o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .45, 0), 2.7); o.boundingBox = new THREE.Box3(new THREE.Vector3(-1, -.1, -2.6), new THREE.Vector3(1, 1.15, 2.2)); } else o = new THREE.Mesh(g, mat); o.name = name; o.castShadow = cast; o.receiveShadow = true; group.add(o); trash.push(g, mat); };
  const glow = Array.from({ length: 6 }, () => new THREE.Vector3()), blurW = new Float32Array(4), uScreen = { uDig: { value: new THREE.Vector4(10, 11, 11, 0) }, uShift: { value: 0 } }, inks = liv.inks.map(([h, k]) => new THREE.Vector4(...lin(h), k));
  const weave = () => { const t = TX.carbon(); for (const k of [t.map, t.normalMap]) k.repeat.set(1 / .012, 1 / .012); return t; }, fabric = () => { const t = TX.cloth(); t.repeat.set(1 / .0036, 1 / .0036); return t; }, sheet = () => tex('trim', () => TX.trimSheet(info.trim)), decals = () => tex('decals-' + liv.id, () => TX.decals(info.decals, liv));
  const make = { // material, skinned, casts a shadow
    paint: () => [paintMaterial(base, decals(), inks), false, true], carbon: () => { const t = tex('carbon', weave); return [patch(new THREE.MeshPhysicalMaterial({ ...base, map: t.map, normalMap: t.normalMap, normalScale: new THREE.Vector2(.55, .55), metalness: 0, roughness: .42, clearcoat: .55, clearcoatRoughness: .22 }), 'car-carbon'), true, true]; },
    trim: () => [trimMaterial(base, sheet(), glow), true, true], tyre: () => [tyreMaterial(base, tex('tyre', TX.tyre), blurW), true, true], cloth: () => [patch(new THREE.MeshStandardMaterial({ ...base, vertexColors: true, normalMap: tex('cloth', fabric), normalScale: new THREE.Vector2(.42, .42), roughness: .88 }), 'car-cloth'), true, true],
    helmet: () => [helmetMaterial(base, tex('visor', TX.visorMap)), true, true], screen: () => [screenMaterial(tex('screen', TX.screen), uScreen), true, false], blur: () => [blurMaterial(sheet(), ao, blurW), true, false], car: () => [coarseMaterial(base, decals(), inks, glow[5]), true, true] };
  for (const m of info.meshes) mesh(m.name, ...make[m.name]()); const blur = group.getObjectByName('blur'); if (blur) blur.visible = false;

  const V = (x, y, z) => new THREE.Vector3(x, y, z), dims = { wheelbase: WB, trackF: TF, trackR: TR, radiusF: R, radiusR: R, widthF: .33, widthR: .38, exhaust: [V(-.2035, .4931, 1.1757), V(.2035, .4931, 1.1757)], exhaustDir: [V(-.03, .20, 1).normalize(), V(.03, .20, 1).normalize()], eye: V(0, .728, -.105), tcam: V(0, 1.095, .270), nose: V(0, .27, -2.41), rearLight: V(0, .362, 2.052), frontWingTips: [V(-.70, .25, -2.25), V(.70, .25, -2.25)], rearWingTips: [V(-.50, .87, 2.03), V(.50, .87, 2.03)], plank: [V(0, .03, -1), V(0, .07, 1.5)] };

  const put = (b, m) => mats.set(m, b * 16), shift = (b, x, y, z) => { const i = b * 16; mats.fill(0, i, i + 16); mats[i] = mats[i + 5] = mats[i + 10] = mats[i + 15] = 1; mats[i + 12] = x; mats[i + 13] = y; mats[i + 14] = z; };
  const wheelAt = (bU, bW, sx, rear, travel, steer, spin) => { // upright = T(travel) K(steer) T(centre) Rz(camber); wheel = upright Rx(-spin)
    const cam = (rear ? CAMR : CAMF) * sx, cx = (rear ? TR : TF) / 2 * sx, cz = rear ? WB / 2 : -WB / 2; ident(m1); const c = cos(cam), s = sin(cam); m1[0] = c; m1[1] = s; m1[4] = -s; m1[5] = c;
    if (rear) { m1[12] = cx; m1[13] = R + travel; m1[14] = cz; put(bU, m1); }
    else { axis(m0, KP[0] * sx, KP[1], KP[2], -steer); const px = LBJ[0] * sx, py = LBJ[1], pz = LBJ[2], dx = cx - px, dy = R - py, dz = cz - pz; mul(mats, bU * 16, m0, 0, m1, 0); const i = bU * 16; mats[i + 12] = px + m0[0] * dx + m0[4] * dy + m0[8] * dz; mats[i + 13] = py + m0[1] * dx + m0[5] * dy + m0[9] * dz + travel; mats[i + 14] = pz + m0[2] * dx + m0[6] * dy + m0[10] * dz;
      const ex = TRE[0] * sx - px, ey = TRE[1] - py, ez = TRE[2] - pz; shift(sx < 0 ? B.tFL : B.tFR, m0[0] * ex + m0[4] * ey + m0[8] * ez - ex, m0[1] * ex + m0[5] * ey + m0[9] * ez - ey + travel, m0[2] * ex + m0[6] * ey + m0[10] * ez - ez); }
    axis(m0, 1, 0, 0, -spin); mul(mats, bW * 16, mats, bU * 16, m0, 0); };
  const bas = (b, ox, oy, oz, yx, yy, yz) => { // y axis = limb, x axis = y cross z (same convention as the baker)
    let xx = yy, xy = -yx, l = 1 / sqrt(xx * xx + xy * xy); xx *= l; xy *= l; const i = b * 16; mats[i] = xx; mats[i + 1] = xy; mats[i + 2] = 0; mats[i + 3] = 0; mats[i + 4] = yx; mats[i + 5] = yy; mats[i + 6] = yz; mats[i + 7] = 0; mats[i + 8] = xy * yz; mats[i + 9] = -xx * yz; mats[i + 10] = xx * yy - xy * yx; mats[i + 11] = 0; mats[i + 12] = ox; mats[i + 13] = oy; mats[i + 14] = oz; mats[i + 15] = 1; };
  const arm = (bU, bF, sx) => { const i = B.wheel * 16, wx = WRIST[0] * sx, wy = WRIST[1], wz = WRIST[2], tx = mats[i] * wx + mats[i + 4] * wy + mats[i + 8] * wz + mats[i + 12], ty_ = mats[i + 1] * wx + mats[i + 5] * wy + mats[i + 9] * wz + mats[i + 13], tz = mats[i + 2] * wx + mats[i + 6] * wy + mats[i + 10] * wz + mats[i + 14], sX = SHOULDER[0] * sx, sY = SHOULDER[1], sZ = SHOULDER[2];
    let dx = tx - sX, dy = ty_ - sY, dz = tz - sZ; const L0 = sqrt(dx * dx + dy * dy + dz * dz), L = min(L0, (L1 + L2) * .999); dx /= L0; dy /= L0; dz /= L0; const a = (L1 * L1 - L2 * L2 + L * L) / (2 * L), h = sqrt(max(L1 * L1 - a * a, 0)), pd = -dy + .12 * dz; let px = -pd * dx, py = -1 - pd * dy, pz = .12 - pd * dz; const pl = 1 / sqrt(px * px + py * py + pz * pz); const ex = sX + dx * a + px * pl * h, ey = sY + dy * a + py * pl * h, ez = sZ + dz * a + pz * pl * h;
    bas(bU, sX, sY, sZ, (ex - sX) / L1, (ey - sY) / L1, (ez - sZ) / L1); const fl = sqrt((tx - ex) ** 2 + (ty_ - ey) ** 2 + (tz - ez) ** 2); bas(bF, ex, ey, ez, (tx - ex) / fl, (ty_ - ey) / fl, (tz - ez) / fl); };
  const Z4 = [0, 0, 0, 0], prev = new Float64Array(4), soft = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }; let first = true;
  function update(s = {}) {
    const st = s.steer || 0, t = s.travel || Z4, sp = s.spin || Z4, bg = s.brakeGlow || Z4; ident(m0); put(0, m0);
    for (let i = 0; i < 4; i++) shift(1 + i, 0, t[i], 0);
    wheelAt(B.uFL, B.wFL, -1, false, t[0], st, sp[0]); wheelAt(B.uFR, B.wFR, 1, false, t[1], st, sp[1]); wheelAt(B.uRL, B.wRL, -1, true, t[2], 0, sp[2]); wheelAt(B.uRR, B.wRR, 1, true, t[3], 0, sp[3]);
    let any = false; for (let i = 0; i < 4; i++) { // motion blur of the wheels from the angle covered since the last call
      const d = first ? 0 : abs(sp[i] - prev[i]); prev[i] = sp[i]; blurW[i] += (soft(.12, .50, d) - blurW[i]) * .3; if (blurW[i] < .003) blurW[i] = 0; any ||= blurW[i] > 0; const w = (B.wFL + i) * 16, k = w + SPOKES * 16; if (blurW[i] > .92) mats.fill(0, k, k + 16); else mats.copyWithin(k, w, w + 16);
      const g = bg[i]; glow[i + 1].set(g * g * 4 + g * .5, g ** 4 * 1.05, g ** 7 * .12); }
    first = false; if (blur) blur.visible = any; const rl = s.rainLight ? 7 : 0; glow[5].set(rl, rl * .045, rl * .025);
    const v = min(999, max(0, Math.round(abs(s.speedKmh || 0)))), gr = s.gear | 0; uScreen.uDig.value.set(gr > 0 ? gr : 10, v > 99 ? v / 100 | 0 : 11, v > 9 ? (v / 10 | 0) % 10 : 11, v % 10); uScreen.uShift.value = clamp(s.shiftLights || 0, 0, 1);
    axis(m1, 1, 0, 0, SWT); axis(m0, 0, 0, 1, -1.9 * tanh(st * 5 / 1.9)); mul(mats, B.wheel * 16, m1, 0, m0, 0); mats[B.wheel * 16 + 12] = SWC[0]; mats[B.wheel * 16 + 13] = SWC[1]; mats[B.wheel * 16 + 14] = SWC[2];
    arm(B.uaR, B.faR, 1); arm(B.uaL, B.faL, -1);
    if (s.hideHead) mats.fill(0, B.head * 16, B.head * 16 + 16); else { axis(m0, 0, 1, 0, -(s.headYaw || 0)); axis(m1, 0, 0, 1, -(s.headRoll || 0)); mul(mats, B.head * 16, m1, 0, m0, 0); mats[B.head * 16 + 12] = HEAD[0]; mats[B.head * 16 + 13] = HEAD[1]; mats[B.head * 16 + 14] = HEAD[2]; }
    skel.boneTexture.needsUpdate = true;
  }
  function setLivery(id) {
    const l = liveryById(id); if (l === liv) return; const old = 'decals-' + liv.id; liv = l; palette(l).forEach((c, i) => { pal[i] = c; }); l.inks.forEach(([h, k], i) => inks[i].set(...lin(h), k)); const t = decals(); used.splice(used.indexOf(old), 1);
    for (const o of group.children) { const g = o.geometry, u = o.material.userData.uniforms; if (g.userData.ci) recolour(g, pal); if (u?.uDecal) u.uDecal.value = t; } release(old);
  }
  /** Extra set of meshes (same geometry and pose) for a separate shadow or height pass. */
  const proxy = mat => { const p = new THREE.Group(); for (const o of group.children) if (o.castShadow) { let k; if (o.isSkinnedMesh) { k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; } else k = new THREE.Mesh(o.geometry, mat); p.add(k); } return p; };
  update(); return { group, dims, update, setLivery, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); used.splice(0).forEach(release); skel.dispose(); group.removeFromParent(); } };
}
