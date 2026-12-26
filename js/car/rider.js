// Rider of the race motorbike. createRider() -> { group, update(state, grips), proxy(mat), dispose() }, used by js/car/bike.js.
// Frame of the bike: origin on the ground half way between the axles, -z forward, +x right, y up. The game leans the bike, not this file.
import * as THREE from 'three'; import { loadPack, toGeometry } from './load.js'; import { aoRamp } from './textures.js';

// <pose> pure arithmetic without three.js: tools/rider/rest.mjs runs this part to give the mesh baker the same rest pose
const { sin, cos, tan, abs, min, max, sqrt, PI, atan2 } = Math, rad = PI / 180, clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, t) => a + (b - a) * t;
export const B = { pelvis: 0, spine: 1, chest: 2, neck: 3, head: 4, us: [5, 6], ua: [7, 8], el: [9, 10], fa: [11, 12], fw: [13, 14], ha: [15, 16], ts: [17, 18], th: [19, 20], kn: [21, 22], sh: [23, 24], fo: [25, 26] }, NB = 27; // pairs: left, right
export const LEN = { pelvis: .14, spine: .14, chest: .22, neck: .11, ua: .30, fa: .26, th: .43, sh: .42 };
const PEG = [.215, .421, .265], GRIP = [.285, .845, -.400], BAR = [.8743, -.1392, .4649], ANK = [0, .095, .125], WRI = [.020, .010, .084]; // ankle over the ball of the foot, wrist in the frame of the hand (right side)
const V = () => new Float64Array(3), set = (o, x, y, z) => { o[0] = x; o[1] = y; o[2] = z; return o; }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = o => { const l = 1 / (sqrt(dot(o, o)) || 1); o[0] *= l; o[1] *= l; o[2] *= l; return o; }, cross = (o, a, b) => { const x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0]; return set(o, x, y, z); };
const F = new Float64Array(NB * 16), vz = V(), vx = V();
const frame = (b, o, y, x) => { const k = b * 16; unit(cross(vz, x, y)); cross(vx, y, vz); for (let i = 0; i < 3; i++) { F[k + i] = vx[i]; F[k + 4 + i] = y[i]; F[k + 8 + i] = vz[i]; F[k + 12 + i] = o[i]; } F[k + 15] = 1; };
const point = (o, b, x, y, z) => { const k = b * 16; for (let i = 0; i < 3; i++) o[i] = F[k + i] * x + F[k + 4 + i] * y + F[k + 8 + i] * z + F[k + 12 + i]; return o; };
// limb direction from two angles (e above the horizontal, a to the right of straight ahead) and roll r (right side down)
const trunk = (b, o, e, a, r) => { set(d0, cos(e) * sin(a), sin(e), -cos(e) * cos(a)); set(d1, cos(a), 0, sin(a)); cross(d2, d1, d0); for (let i = 0; i < 3; i++) d1[i] = d1[i] * cos(r) - d2[i] * sin(r); frame(b, o, d0, d1); };
const d0 = V(), d1 = V(), d2 = V(), p0 = V(), p1 = V(), p2 = V(), pole = V(), hinge = V(), SK = new Float64Array(NB * 9), sa = V(), sv = V(); // SK: orientation of a swing bone in its parent, from the rest pose
// bone b turned from its rest direction in the parent by the shortest way: no twist against the parent
const swing = (b, par, o, dir, like, rest) => { const k = b * 16, p = par * 16, q = b * 9, l = like * 16;
  if (rest) { for (let i = 0; i < 16; i++) F[k + i] = F[l + i]; for (let c = 0; c < 3; c++) for (let r = 0; r < 3; r++) SK[q + c * 3 + r] = F[p + r * 4] * F[l + c * 4] + F[p + r * 4 + 1] * F[l + c * 4 + 1] + F[p + r * 4 + 2] * F[l + c * 4 + 2]; F[k + 12] = o[0]; F[k + 13] = o[1]; F[k + 14] = o[2]; return; }
  for (let r = 0; r < 3; r++) sa[r] = F[p + r * 4] * dir[0] + F[p + r * 4 + 1] * dir[1] + F[p + r * 4 + 2] * dir[2];
  const ax = SK[q + 3], ay = SK[q + 4], az = SK[q + 5], x = ay * sa[2] - az * sa[1], y = az * sa[0] - ax * sa[2], z = ax * sa[1] - ay * sa[0], c1 = 1 / max(1 + ax * sa[0] + ay * sa[1] + az * sa[2], .02);
  for (let c = 0; c < 3; c++) { const u = SK[q + c * 3], v = SK[q + c * 3 + 1], w = SK[q + c * 3 + 2], cx = y * w - z * v, cy = z * u - x * w, cz = x * v - y * u; sv[0] = u + cx + (y * cz - z * cy) * c1; sv[1] = v + cy + (z * cx - x * cz) * c1; sv[2] = w + cz + (x * cy - y * cx) * c1; for (let r = 0; r < 3; r++) F[k + c * 4 + r] = F[p + r] * sv[0] + F[p + 4 + r] * sv[1] + F[p + 8 + r] * sv[2]; }
  F[k + 12] = o[0]; F[k + 13] = o[1]; F[k + 14] = o[2]; F[k + 15] = 1; };
// two bones from A towards C: lengths l1, l2, bent to the side of `pole`; frames of upper bone, joint (half the bend) and lower bone
const dC = V(), J = V(), dU = V(), dL = V(), dH = V();
const limb = (up, half, low, A, C, l1, l2, sgn) => { for (let i = 0; i < 3; i++) dC[i] = C[i] - A[i]; const L = clamp(sqrt(dot(dC, dC)), abs(l1 - l2) * 1.02, (l1 + l2) * .9995); unit(dC); const q = dot(pole, dC); for (let i = 0; i < 3; i++) pole[i] -= q * dC[i]; unit(pole); const a = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = sqrt(max(l1 * l1 - a * a, 0));
  for (let i = 0; i < 3; i++) { J[i] = A[i] + dC[i] * a + pole[i] * h; dU[i] = dC[i] * a + pole[i] * h; dL[i] = dC[i] * (L - a) - pole[i] * h; } unit(dU); unit(dL); for (let i = 0; i < 3; i++) dH[i] = dU[i] + dL[i]; unit(dH); cross(hinge, dC, pole); for (let i = 0; i < 3; i++) hinge[i] *= sgn; frame(up, A, dU, hinge); frame(half, J, dH, hinge); frame(low, J, dL, hinge); };
// the inner knee and the inner elbow stay above the road: joint(w) sets the limb for w = 0 (closed) .. inn, a = lean to that side, r = height of the joint when its slider touches
const high = a => J[1] * cos(a) - abs(J[0]) * sin(a), lift = (joint, inn, a, r) => { if (a <= 0 || high(a) >= r) return; let lo = 0, hi = inn; for (let i = 0; i < 11; i++) { const m = (lo + hi) / 2; joint(m); if (high(a) < r) hi = m; else lo = m; } joint(lo); };
const G = [new Float64Array(16), new Float64Array(16)]; for (const [k, s] of [[0, -1], [1, 1]]) { const x = [BAR[0], s * BAR[1], s * BAR[2]], y = [-x[0] * x[1], 1 - x[1] * x[1], -x[2] * x[1]], l = Math.hypot(...y); for (let i = 0; i < 3; i++) y[i] /= l; const z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]; G[k].set([...x, 0, ...y, 0, ...z, 0, s * GRIP[0], GRIP[1], GRIP[2], 1]); }
/** Fills F. s = state (see createRider), grips = matrices with x along the bar to the right, y up, z back (or nothing); rest = the pose of the baked mesh: joints half open */
function solve(s, grips, rest) {
  const t = rest ? .5 : clamp(s.tuck ?? .4, 0, 1), lean = rest ? 0 : clamp(s.lean || 0, -1.2, 1.2), hang = rest ? 0 : clamp(s.hang || 0, -1, 1), deep = hang * lean > 0 ? clamp((abs(lean) - .75) / .3, 0, 1) * abs(hang) : 0, h = hang * (1 - .28 * deep), ah = abs(h), f = rest ? 0 : clamp(s.foot || 0, 0, 1), low = t + (1 - t) * .45 * ah, br = rest ? 0 : clamp(s.brake || 0, 0, 1) * (1 - t) * (1 - ah);
  // trunk
  set(p0, .20 * h - .07 * f, .935 - .015 * ah - .012 * f, mix(.282, .335, t) - .02 * br); trunk(0, p0, mix(63, 45, low) * rad, 9 * rad * h, (8 * h - 7 * f) * rad); point(p1, 0, 0, LEN.pelvis, 0);
  trunk(1, p1, mix(54, 15, low) * rad, 12 * rad * h, (10 * h - 3 * f) * rad); point(p1, 1, 0, LEN.spine, 0); trunk(2, p1, mix(39, -18, low) * rad, (14 * h + 2 * f) * rad, 13 * h * rad);
  point(p1, 2, 0, .252, .030); trunk(3, p1, mix(60, 35, low) * rad, 16 * rad * h, 10 * h * rad); point(p1, 3, 0, LEN.neck, 0);
  const yaw = rest ? 0 : s.headYaw ?? .5 * h, roll = rest ? 0 : lean / 3 - (s.headRoll || 0), pit = rest ? -8 * rad : mix(-5, -11, t) * rad, cr = cos(roll), sr = sin(roll), cy = cos(yaw), sy = sin(yaw), cp = cos(pit), sp = sin(pit); // columns of Rz(roll) Ry(-yaw) Rx(pitch)
  set(d1, cr * cy, sr * cy, sy); set(d0, cr * -sy * sp - sr * cp, sr * -sy * sp + cr * cp, cy * sp); frame(4, p1, d0, d1);
  for (let k = 0; k < 2; k++) { const sg = k ? 1 : -1, inn = max(0, sg * h), out = max(0, -sg * h);
    // hand on the grip: turned about the bar towards the shoulder, then the arm to the wrist
    const g = grips?.[k]?.elements || G[k], ha = B.ha[k]; point(p0, 2, sg * .182, .205, -.018); let gy = 0, gz = 0; for (let i = 0; i < 3; i++) { const e = p0[i] - g[12 + i]; gy += e * g[4 + i]; gz += e * g[8 + i]; }
    const al = rest ? 20 * rad : clamp((8 + (atan2(gy, gz) / rad - 26) * 1.05 - 16 * inn - (k ? 13 * clamp(s.throttle || 0, 0, 1) : 0)) * rad, -.35, .85), c = cos(al), n = sin(al); // al: the wrist lies this far above the plane of the bar
    for (let i = 0; i < 3; i++) { d1[i] = g[i]; d0[i] = g[4 + i] * c - g[8 + i] * n; p1[i] = g[12 + i]; } if (rest) { p1[1] -= .02; p1[2] -= .06; } frame(ha, p1, unit(d0), unit(d1)); point(p2, ha, sg * WRI[0], WRI[1], WRI[2]);
    for (let i = 0; i < 3; i++) dC[i] = p2[i] - p0[i]; const far = sqrt(dot(dC, dC)) - (LEN.ua + LEN.fa) * .985; if (far > 0) { unit(dC); for (let i = 0; i < 3; i++) p0[i] += dC[i] * min(far, .07); } // the shoulder blade follows a long reach
    const elbow = w => { set(pole, sg * ((mix(.75, .42, t) + .25 * inn - .05 * out) * (inn > 0 ? .1 + .9 * w / inn : 1)), mix(-.62, -.85, t) - .1 * inn + .45 * out, .12 + .2 * out); limb(B.ua[k], B.el[k], B.fa[k], p0, p2, LEN.ua, LEN.fa, -1); }; elbow(inn); if (inn > 0) lift(elbow, inn, sg * lean, .075); swing(B.us[k], 2, p0, dU, B.ua[k], rest); swing(B.fw[k], ha, J, dL, B.fa[k], rest);
    // foot on the peg, or the left one on the ground
    const fo = B.fo[k], down = k ? 0 : f, e = down * down * (3 - 2 * down), pt = (rest ? 8 : mix(16, 0, e)) * rad, yw = sg * ((rest ? 6 : 5 + 27 * inn + 4 * out) * (1 - e) + 9 * e) * rad; set(d1, cos(yw), 0, sin(yw)); set(d0, sin(yw) * -sin(pt), cos(pt), cos(yw) * sin(pt) * -1); 
    set(p1, sg * (PEG[0] + .034 * inn * (1 - deep)), PEG[1] - (rest ? .17 : 0), PEG[2]); if (e > 0) { const gx = -.36; p1[0] = mix(p1[0], gx, e) - .10 * sin(PI * e); p1[1] = mix(p1[1], gx * tan(lean), e); p1[2] = mix(p1[2], .10, e); }
    frame(fo, p1, d0, d1); point(p2, fo, ANK[0], ANK[1], ANK[2]); F[fo * 16 + 12] = p2[0]; F[fo * 16 + 13] = p2[1]; F[fo * 16 + 14] = p2[2];
    point(p0, 0, sg * .088, 0, 0); const knee = w => { set(pole, sg * (.18 + .30 * out - .06 * e + .95 * w), .02 + .26 * w, -1 + .20 * w); limb(B.th[k], B.kn[k], B.sh[k], p0, p2, LEN.th, LEN.sh, 1); }; knee(inn); if (inn > 0) lift(knee, inn, sg * lean, .092); swing(B.ts[k], 0, p0, dU, B.th[k], rest); }
  return F;
}
// </pose>
solve({}, null, true); const REST = F.slice(), INV = new Float64Array(NB * 16); for (let b = 0; b < NB; b++) { const k = b * 16; for (let r = 0; r < 3; r++) { for (let c = 0; c < 3; c++) INV[k + c * 4 + r] = REST[k + r * 4 + c]; INV[k + 12 + r] = -(REST[k + r * 4] * REST[k + 12] + REST[k + r * 4 + 1] * REST[k + 13] + REST[k + r * 4 + 2] * REST[k + 14]); } INV[k + 15] = 1; }

// ---- one material for leather, stretch fabric, plastic, lacquer and visor: the kind sits in the alpha of the colour, uv1 = occlusion and distance to the next seam, uv.x = place along the limb
const KIND = `vec4 rk = vec4(.44, 0., 0., .3); if (kind == 1) rk = vec4(.50, 0., 0., .3); else if (kind == 2) rk = vec4(.86, 0., 0., .3); else if (kind == 3) rk = vec4(.78, 0., 0., .3); else if (kind == 4) rk = vec4(.38, 0., .55, .16); else if (kind == 5) rk = vec4(.34, 1., 0., .3); else if (kind == 6) rk = vec4(.34, 0., 1., .025); else if (kind == 7) rk = vec4(.08, .92, 1., .02);`; // roughness, metalness, coat, roughness of the coat
const PARS = `varying vec3 vRest; float seamD, px; int kind;
float rh(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float rn(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(rh(i), rh(i + vec3(1, 0, 0)), f.x), mix(rh(i + vec3(0, 1, 0)), rh(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(rh(i + vec3(0, 0, 1)), rh(i + vec3(1, 0, 1)), f.x), mix(rh(i + vec3(0, 1, 1)), rh(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
vec3 tilt(vec3 n, vec3 p, float h) { vec3 dx = dFdx(p), dy = dFdy(p), a = cross(dy, n), b = cross(n, dx); float d = dot(dx, a); return normalize(abs(d) * n - sign(d) * (dFdx(h) * a + dFdy(h) * b)); }`;
const COLOR = `kind = int(floor(vColor.a * 8.)); diffuseColor = vec4(vColor.rgb, 1.); seamD = vAoMapUv.y * .040; px = length(fwidth(vRest)); float line = kind < 4 ? (1. - smoothstep(.0009, .0009 + max(px, .0008), seamD)) * min(1., .0022 / max(px, 1e-5)) : 0.;
  float rib = .5 + .5 * sin(vUv.x * 785.), ribF = kind == 1 ? 1. - smoothstep(.25, .6, fwidth(vUv.x) * 125.) : 0.; diffuseColor.rgb *= 1. - .62 * line; if (kind == 1) diffuseColor.rgb *= mix(.80, .55 + .5 * rib, ribF);
  float gF = 1. - smoothstep(.0003, .0011, px), grain = gF > 0. && kind < 4 ? rn(vRest * 900.) * .6 + rn(vRest * 2100.) * .4 : .5; if (kind < 2) diffuseColor.rgb *= 1. + (grain - .5) * .22 * gF; else if (kind == 2) diffuseColor.rgb *= 1. + (grain - .5) * .9 * gF;`;
const NORMAL = `{ float h = 0.; if (kind < 4) { h -= .0007 * exp(-seamD * seamD * 9e5) * (1. - smoothstep(.0006, .0024, px)); h += .0003 * exp(-pow((seamD - .0032) * 700., 2.)) * (1. - smoothstep(.0006, .0024, px)); h += grain * gF * (kind == 2 ? .00034 : .00011); h += rib * ribF * .0011; } if (h != 0.) normal = tilt(normal, -vViewPosition, h);
  float c = saturate(dot(normal, normalize(vViewPosition))), k = 12.566 * 310. * sqrt(1. - (1. - c * c) / 2.25); if (kind == 7) diffuseColor.rgb = .012 + .30 * (.5 - .5 * cos(k / vec3(650., 540., 450.))); else if (kind == 2 || kind == 3) diffuseColor.rgb += .035 * pow(1. - c, 3.); }`;
function skin(ao) {
  const m = new THREE.MeshPhysicalMaterial({ vertexColors: true, aoMap: ao, aoMapIntensity: 1, roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: .1 }); m.defines.USE_UV = '';
  const vs = [['common', 'varying vec3 vRest;'], ['begin_vertex', 'vRest = position;']], fs = [['color_pars_fragment', PARS], ['color_fragment', COLOR], ['metalnessmap_fragment', KIND + ' roughnessFactor = rk.x + (kind < 2 ? (grain - .5) * .12 * gF : 0.); metalnessFactor = rk.y;'], ['normal_fragment_maps', NORMAL], ['lights_physical_fragment', 'material.clearcoat = rk.z; material.clearcoatRoughness = max(rk.w, .02);'], ['aomap_fragment', '#ifndef USE_ENVMAP\nreflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);\n#endif']];
  const ins = (s, l) => l.reduce((r, [c, t]) => r.replace(`#include <${c}>`, `#include <${c}>\n${t}`), s); m.onBeforeCompile = s => { s.vertexShader = ins(s.vertexShader, vs); s.fragmentShader = ins(s.fragmentShader, fs); }; m.customProgramCacheKey = () => 'rider'; return m;
}

const RED = [.52, .0045, .0065], SUITS = { // other colours for the slots of the baked palette (linear); the fourth value is the kind of the material and stays; the last slot is the number on the hump, white on white here
  gp: p => p.map((c, i) => [...({ 0: RED, 1: RED, 3: [.005, .005, .006], 6: RED, 11: RED, 12: [.79, .82, .86], 16: RED, 17: [.005, .005, .006], 21: [.004, .0044, .0056], 22: [.004, .0044, .0056], 23: [.7913, .82279, .86316] }[i] || c.slice(0, 3)), c[3]]) };
const EYE = 7; // bones below this number are hidden from the rider's own eyes
/** state (all fields optional): lean (rad, right positive), hang (-1..1, right positive), tuck (0 upright for braking .. 1 flat on the tank), foot (0..1 left foot on the ground), headYaw (right positive), headRoll,
 *  hideHead (eye view: only arms, hands and legs are drawn), brake, throttle, steer. grips = [left, right] Matrix4 of the bars after steering: origin in the middle of the grip, x along the bar to the right, y up, z back. */
export async function createRider({ lod = 0, suit = '' } = {}) {
  const group = new THREE.Group(); group.name = 'rider'; const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { };
  const info = await loadPack(new URL(`../../assets/car/rider${lod ? 1 : 0}.bin`, import.meta.url)), g = toGeometry(info, 'rider', SUITS[suit]?.(info.palette) || info.palette), ao = aoRamp(), mat0 = skin(ao), trash = [g, ao, mat0], own = new THREE.SkinnedMesh(g, mat0);
  // eye view: what hangs on trunk, shoulders, neck and head (bones 0 to 6) stands at the end of the index and is left out; the shadow keeps the whole figure, so the proxy has its own range on the same buffers
  const ix = g.index.array, si = g.attributes.skinIndex, sw = g.attributes.skinWeight, trunkish = v => { let w = 0; for (let i = 0; i < 4; i++) if (si.getComponent(v, i) < EYE) w += sw.getComponent(v, i); return w > .02; }, off = Uint8Array.from({ length: si.count }, (_, v) => trunkish(v)), late = []; let seen = 0;
  for (let i = 0; i < ix.length; i += 3) if (off[ix[i]] | off[ix[i + 1]] | off[ix[i + 2]]) late.push(ix[i], ix[i + 1], ix[i + 2]); else { ix[seen++] = ix[i]; ix[seen++] = ix[i + 1]; ix[seen++] = ix[i + 2]; } ix.set(late, seen);
  const gp = new THREE.BufferGeometry(); gp.setIndex(g.index); for (const k of ['position', 'skinIndex', 'skinWeight']) gp.setAttribute(k, g.attributes[k]); trash.push(gp);
  own.bindMode = 'detached'; own.bind(skel, new THREE.Matrix4()); own.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .8, 0), 1.05); own.boundingBox = new THREE.Box3(new THREE.Vector3(-.9, -.1, -.8), new THREE.Vector3(.9, 1.7, .8)); own.name = 'rider'; own.castShadow = own.receiveShadow = true; group.add(own);
  const none = {};
  function update(s = none, grips) {
    solve(s, grips, false); for (let b = 0; b < NB; b++) { const k = b * 16; for (let c = 0; c < 4; c++) { const x = INV[k + c * 4], y = INV[k + c * 4 + 1], z = INV[k + c * 4 + 2], w = c === 3 ? 1 : 0; for (let r = 0; r < 3; r++) mats[k + c * 4 + r] = F[k + r] * x + F[k + 4 + r] * y + F[k + 8 + r] * z + F[k + 12 + r] * w; mats[k + c * 4 + 3] = w; } }
    g.setDrawRange(0, s.hideHead ? seen : Infinity);
    skel.boneTexture.needsUpdate = true;
  }
  const proxy = mat => { const p = new THREE.Group(), k = new THREE.SkinnedMesh(gp, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = own.boundingSphere; k.boundingBox = own.boundingBox; p.add(k); return p; };
  update(); return { group, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); skel.dispose(); group.removeFromParent(); } };
}
