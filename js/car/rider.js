// Rider of the race motorbike. createRider() -> { group, update(state, grips), proxy(mat), dispose() }, used by js/car/bike.js.
// Frame of the bike: origin on the ground half way between the axles, -z forward, +x right, y up. The game leans the bike, not this file.
import * as THREE from 'three';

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
const G = [new Float64Array(16), new Float64Array(16)]; for (const [k, s] of [[0, -1], [1, 1]]) { const x = [BAR[0], s * BAR[1], s * BAR[2]], y = [-x[0] * x[1], 1 - x[1] * x[1], -x[2] * x[1]], l = Math.hypot(...y); for (let i = 0; i < 3; i++) y[i] /= l; const z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]; G[k].set([...x, 0, ...y, 0, ...z, 0, s * GRIP[0], GRIP[1], GRIP[2], 1]); }
/** Fills F. s = state (see createRider), grips = matrices with x along the bar to the right, y up, z back (or nothing); rest = the pose of the baked mesh: joints half open */
function solve(s, grips, rest) {
  const t = rest ? .5 : clamp(s.tuck ?? .4, 0, 1), h = rest ? 0 : clamp(s.hang || 0, -1, 1), ah = abs(h), f = rest ? 0 : clamp(s.foot || 0, 0, 1), lean = rest ? 0 : clamp(s.lean || 0, -1.2, 1.2), low = t + (1 - t) * .45 * ah, br = rest ? 0 : clamp(s.brake || 0, 0, 1) * (1 - t) * (1 - ah);
  // trunk
  set(p0, .20 * h - .07 * f, .935 - .015 * ah - .012 * f, mix(.250, .335, t) - .02 * br); trunk(0, p0, mix(62, 45, low) * rad, 9 * rad * h, (8 * h - 7 * f) * rad); point(p1, 0, 0, LEN.pelvis, 0);
  trunk(1, p1, mix(52, 15, low) * rad, 12 * rad * h, (10 * h - 3 * f) * rad); point(p1, 1, 0, LEN.spine, 0); trunk(2, p1, mix(36, -18, low) * rad, (14 * h + 2 * f) * rad, 13 * h * rad);
  point(p1, 2, 0, .252, .030); trunk(3, p1, mix(60, 35, low) * rad, 16 * rad * h, 10 * h * rad); point(p1, 3, 0, LEN.neck, 0);
  const yaw = rest ? 0 : s.headYaw ?? .5 * h, roll = rest ? 0 : lean / 3 - (s.headRoll || 0), pit = rest ? -8 * rad : mix(-5, -11, t) * rad, cr = cos(roll), sr = sin(roll), cy = cos(yaw), sy = sin(yaw), cp = cos(pit), sp = sin(pit); // columns of Rz(roll) Ry(-yaw) Rx(pitch)
  set(d1, cr * cy, sr * cy, sy); set(d0, cr * -sy * sp - sr * cp, sr * -sy * sp + cr * cp, cy * sp); frame(4, p1, d0, d1);
  for (let k = 0; k < 2; k++) { const sg = k ? 1 : -1, inn = max(0, sg * h), out = max(0, -sg * h);
    // hand on the grip: turned about the bar towards the shoulder, then the arm to the wrist
    const g = grips?.[k]?.elements || G[k], ha = B.ha[k]; point(p0, 2, sg * .182, .205, -.018); let gy = 0, gz = 0; for (let i = 0; i < 3; i++) { const e = p0[i] - g[12 + i]; gy += e * g[4 + i]; gz += e * g[8 + i]; }
    const al = rest ? 20 * rad : clamp((8 + (atan2(gy, gz) / rad - 26) * 1.05 - 16 * inn - (k ? 13 * clamp(s.throttle || 0, 0, 1) : 0)) * rad, -.35, .85), c = cos(al), n = sin(al); // al: the wrist lies this far above the plane of the bar
    for (let i = 0; i < 3; i++) { d1[i] = g[i]; d0[i] = g[4 + i] * c - g[8 + i] * n; p1[i] = g[12 + i]; } if (rest) { p1[1] -= .02; p1[2] -= .06; } frame(ha, p1, unit(d0), unit(d1)); point(p2, ha, sg * WRI[0], WRI[1], WRI[2]);
    for (let i = 0; i < 3; i++) dC[i] = p2[i] - p0[i]; const far = sqrt(dot(dC, dC)) - (LEN.ua + LEN.fa) * .985; if (far > 0) { unit(dC); for (let i = 0; i < 3; i++) p0[i] += dC[i] * min(far, .07); } // the shoulder blade follows a long reach
    set(pole, sg * (mix(.75, .42, t) + .25 * inn - .05 * out), mix(-.62, -.85, t) - .1 * inn + .45 * out, .12 + .2 * out); limb(B.ua[k], B.el[k], B.fa[k], p0, p2, LEN.ua, LEN.fa, -1); swing(B.us[k], 2, p0, dU, B.ua[k], rest); swing(B.fw[k], ha, J, dL, B.fa[k], rest);
    // foot on the peg, or the left one on the ground
    const fo = B.fo[k], down = k ? 0 : f, e = down * down * (3 - 2 * down), pt = (rest ? 8 : mix(16, 0, e)) * rad, yw = sg * ((rest ? 6 : 5 + 30 * inn + 4 * out) * (1 - e) + 9 * e) * rad; set(d1, cos(yw), 0, sin(yw)); set(d0, sin(yw) * -sin(pt), cos(pt), cos(yw) * sin(pt) * -1); 
    set(p1, sg * (PEG[0] + .022 * inn), PEG[1] - (rest ? .17 : 0), PEG[2]); if (e > 0) { const gx = -.36; p1[0] = mix(p1[0], gx, e) - .10 * sin(PI * e); p1[1] = mix(p1[1], gx * tan(lean), e); p1[2] = mix(p1[2], .10, e); }
    frame(fo, p1, d0, d1); point(p2, fo, ANK[0], ANK[1], ANK[2]); F[fo * 16 + 12] = p2[0]; F[fo * 16 + 13] = p2[1]; F[fo * 16 + 14] = p2[2];
    point(p0, 0, sg * .088, 0, 0); set(pole, sg * (.18 + .62 * inn + .30 * out - .06 * e), .02, -1 + .12 * inn); limb(B.th[k], B.kn[k], B.sh[k], p0, p2, LEN.th, LEN.sh, 1); swing(B.ts[k], 0, p0, dU, B.th[k], rest); }
  return F;
}
// </pose>
solve({}, null, true); const REST = F.slice(), INV = new Float64Array(NB * 16); for (let b = 0; b < NB; b++) { const k = b * 16; for (let r = 0; r < 3; r++) { for (let c = 0; c < 3; c++) INV[k + c * 4 + r] = REST[k + r * 4 + c]; INV[k + 12 + r] = -(REST[k + r * 4] * REST[k + 12] + REST[k + r * 4 + 1] * REST[k + 13] + REST[k + r * 4 + 2] * REST[k + 14]); } INV[k + 15] = 1; }

// ---- rough figure: tubes along the bones in the rest pose
function rough(lod) {
  const p = [], n = [], c = [], si = [], sw = [], ix = [], seg = lod ? 8 : 20, hp = [], hc = [], hs = [], hw = [], hi = [];
  const at = (b, x, y, z) => { const k = b * 16; return [0, 1, 2].map(i => REST[k + i] * x + REST[k + 4 + i] * y + REST[k + 8 + i] * z + REST[k + 12 + i]); };
  // rings: [bone of the centre, y, x offset, z offset, rx, rz, colour, bone a, bone b, weight of b]
  const tube = (R, e = 2) => { const o = p.length / 3; for (const [b, y, ox, oz, rx, rz, col, a, d, w] of R) { const C = new THREE.Color(col); for (let i = 0; i < seg; i++) { const q = i / seg * 2 * PI, g = v => Math.sign(v) * abs(v) ** (2 / e); p.push(...at(b, ox + rx * g(cos(q)), y, oz + rz * g(sin(q)))); c.push(C.r, C.g, C.b); si.push(a, d, 0, 0); sw.push(1 - w, w, 0, 0); } }
    for (let j = 0; j < R.length - 1; j++) for (let i = 0; i < seg; i++) { const A = o + j * seg + i, E = o + j * seg + (i + 1) % seg; ix.push(A, A + seg, E, E, A + seg, E + seg); } for (const [j, f] of [[0, 0], [R.length - 1, 1]]) { const [b, y, ox, oz, , , col, a, d, w] = R[j], C = new THREE.Color(col), m = p.length / 3; p.push(...at(b, ox, y, oz)); c.push(C.r, C.g, C.b); si.push(a, d, 0, 0); sw.push(1 - w, w, 0, 0); for (let i = 0; i < seg; i++) { const A = o + j * seg + i, E = o + j * seg + (i + 1) % seg; f ? ix.push(m, E, A) : ix.push(m, A, E); } } };
  const bl = '#0b2a8c', wh = '#e9edf2', ye = '#ffd21f', bk = '#0c0d10';
  tube([[0, -.10, 0, .03, .10, .09, bl, 0, 0, 0], [0, -.03, 0, .02, .175, .13, bl, 0, 0, 0], [0, .06, 0, .01, .17, .125, bl, 0, 1, .1], [0, .14, 0, 0, .155, .115, bl, 0, 1, .5], [1, .07, 0, 0, .16, .115, wh, 1, 2, .1], [1, .14, 0, 0, .17, .12, wh, 1, 2, .5], [2, .08, 0, .005, .185, .125, bl, 2, 2, 0], [2, .15, 0, .01, .19, .12, bl, 2, 2, 0], [2, .20, 0, .015, .16, .10, bl, 2, 2, 0], [2, .245, 0, .025, .085, .075, bl, 2, 3, .3]], 2.4);
  tube([[2, .02, 0, .11, .03, .02, wh, 2, 2, 0], [2, .10, 0, .125, .07, .045, wh, 2, 2, 0], [2, .19, 0, .125, .08, .06, ye, 2, 2, 0], [2, .25, 0, .115, .06, .05, ye, 2, 2, 0]], 2.4); tube([[3, 0, 0, 0, .062, .066, bk, 2, 3, .5], [3, .11, 0, 0, .06, .06, bk, 3, 4, .5]]);
  for (const k of [0, 1]) { const s = k ? 1 : -1, us = B.us[k], ua = B.ua[k], el = B.el[k], fa = B.fa[k], fw = B.fw[k], ha = B.ha[k], ts = B.ts[k], th = B.th[k], kn = B.kn[k], sh = B.sh[k], fo = B.fo[k];
    tube([[ua, -.05, -s * .03, 0, .055, .06, bl, 2, us, .3], [ua, 0, 0, 0, .066, .068, bl, 2, us, .6], [ua, .07, 0, 0, .062, .063, bl, us, ua, 0], [ua, .15, 0, 0, .055, .056, wh, us, ua, .6], [ua, .24, 0, 0, .05, .05, wh, ua, el, .2], [el, 0, 0, 0, .046, .05, bk, el, el, 0], [fa, .06, 0, 0, .049, .047, bl, el, fa, .8], [fa, .13, 0, 0, .044, .042, bl, fa, fw, .4], [fa, .22, 0, 0, .036, .034, bl, fw, ha, .1], [fa, .25, 0, 0, .036, .034, bk, fw, ha, .4]]);
    tube([[fa, .18, 0, 0, .044, .042, bk, fw, ha, 0], [fa, .235, 0, 0, .036, .034, bk, fw, ha, .3]]); const hand = (y, z, rx, ry) => [ha, y, 0, z, rx, ry, bk, ha, ha, 0]; tube([hand(-.030, .0, .044, .03), hand(-.012, .004, .048, .042), hand(.018, .006, .048, .042), hand(.036, .012, .040, .030)], 2.6); tube([[ha, .0, s * .014, .055, .036, .05, bk, ha, ha, 0], [ha, .030, s * .012, .05, .032, .04, bk, ha, ha, 0]], 2.6);
    tube([[th, -.04, -s * .02, .0, .085, .09, bl, 0, ts, .35], [th, .05, 0, 0, .092, .096, bl, 0, ts, .8], [th, .14, 0, 0, .088, .09, bl, ts, th, .1], [th, .26, 0, 0, .076, .077, wh, ts, th, .9], [th, .36, 0, 0, .064, .065, bl, th, kn, .3], [kn, 0, 0, 0, .06, .063, ye, kn, kn, 0], [sh, .07, 0, .012, .058, .062, bk, kn, sh, .8], [sh, .16, 0, .018, .056, .06, wh, sh, sh, 0], [sh, .28, 0, .008, .046, .05, bk, sh, sh, 0], [sh, .39, 0, 0, .042, .046, bk, sh, fo, .3]]);
    tube([[fo, -.095, 0, -.055, .042, .135, bk, fo, fo, 0], [fo, -.06, 0, -.05, .044, .135, bk, fo, fo, 0], [fo, -.03, 0, -.02, .038, .085, bk, fo, fo, 0], [fo, .03, 0, .0, .040, .05, bk, fo, sh, .5]], 2.6); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4)); g.setIndex(ix); g.computeVertexNormals();
  const e = new THREE.SphereGeometry(1, lod ? 12 : 32, lod ? 8 : 24), P = e.attributes.position, col = new Float32Array(P.count * 3), W = new THREE.Color(wh), Y = new THREE.Color(ye), K = new THREE.Color('#050608'); for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), q = z < -.25 && abs(y - .02) < .30 ? K : y > .55 || y < -.55 ? Y : W; col.set([q.r, q.g, q.b], i * 3); P.setXYZ(i, ...at(4, x * .125, .06 + y * .134, -.015 + z * (z < 0 ? .150 : .142))); } e.setAttribute('color', new THREE.BufferAttribute(col, 3)); e.deleteAttribute('uv'); const m = P.count, I = new Uint16Array(m * 4).fill(0), X = new Float32Array(m * 4); for (let i = 0; i < m; i++) { I[i * 4] = 4; X[i * 4] = 1; } e.setAttribute('skinIndex', new THREE.BufferAttribute(I, 4)); e.setAttribute('skinWeight', new THREE.BufferAttribute(X, 4)); e.computeVertexNormals();
  return { suit: g, helmet: e };
}

/** state (all fields optional): lean (rad, right positive), hang (-1..1, right positive), tuck (0 upright for braking .. 1 flat on the tank), foot (0..1 left foot on the ground), headYaw (right positive), headRoll,
 *  hideHead (eye view), brake, throttle, steer. grips = [left, right] Matrix4 of the bars after steering: origin in the middle of the grip, x along the bar to the right, y up, z back. */
export async function createRider({ lod = 0 } = {}) {
  const group = new THREE.Group(); group.name = 'rider'; const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { };
  const geo = rough(lod), trash = [], own = [], mesh = (name, g, m) => { const o = new THREE.SkinnedMesh(g, m); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .8, 0), 1.05); o.boundingBox = new THREE.Box3(new THREE.Vector3(-.9, -.1, -.8), new THREE.Vector3(.9, 1.7, .8)); o.name = name; o.castShadow = o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, m); return o; };
  mesh('suit', geo.suit, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .5, metalness: 0 })); mesh('helmet', geo.helmet, new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .35, metalness: 0, clearcoat: 1, clearcoatRoughness: .03 }));
  const none = {}, hide = V();
  function update(s = none, grips) {
    solve(s, grips, false); for (let b = 0; b < NB; b++) { const k = b * 16; for (let c = 0; c < 4; c++) { const x = INV[k + c * 4], y = INV[k + c * 4 + 1], z = INV[k + c * 4 + 2], w = c === 3 ? 1 : 0; for (let r = 0; r < 3; r++) mats[k + c * 4 + r] = F[k + r] * x + F[k + 4 + r] * y + F[k + 8 + r] * z + F[k + 12 + r] * w; mats[k + c * 4 + 3] = w; } }
    if (s.hideHead) { point(hide, 2, 0, .22, .01); for (const b of [B.neck, B.head]) { mats.fill(0, b * 16, b * 16 + 16); mats[b * 16 + 12] = hide[0]; mats[b * 16 + 13] = hide[1]; mats[b * 16 + 14] = hide[2]; mats[b * 16 + 15] = 1; } } // the neck and the helmet shrink into the collar
    skel.boneTexture.needsUpdate = true;
  }
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; k.boundingBox = o.boundingBox; p.add(k); } return p; };
  update(); return { group, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); skel.dispose(); group.removeFromParent(); } };
}
