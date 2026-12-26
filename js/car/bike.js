// "Paganella 600": race bike with a four-cylinder engine. createBike() -> { group, dims, update(state), proxy(mat), dispose() }, used like createCar().
// Frame: origin on the ground half way between the axles, -z forward, +x right, y up. The game leans the group. The rider comes from js/car/rider.js.
import * as THREE from 'three';

const { sin, cos, tan, abs, min, max, PI } = Math, clamp = (x, a, b) => x < a ? a : x > b ? b : x, rad = PI / 180;
const ZF = -.685, ZR = .685, RF = .300, RR = .315, RAKE = 24 * rad, TRAIL = .098, AX = [0, cos(RAKE), sin(RAKE)], HEAD = [0, 0, ZF - TRAIL]; // steering axis: direction and its point on the ground
const PIV = [0, .420, .115], ARM = Math.hypot(ZR - PIV[2], RR - PIV[1]), GRIP = [.285, .845, -.400], SWEEP = 28 * rad, DROP = 8 * rad, BAR = [cos(DROP) * cos(SWEEP), -sin(DROP), cos(DROP) * sin(SWEEP)];
export const B = { frame: 0, fork: 1, leg: 2, wF: 3, sF: 4, arm: 5, wR: 6, sR: 7 }, NB = 8;

// ---- column-major 4x4 helpers without allocation
const m0 = new Float32Array(16), m1 = new Float32Array(16);
const mul = (o, k, a, i, b, j) => { for (let c = 0; c < 4; c++) { const x = b[j + c * 4], y = b[j + c * 4 + 1], z = b[j + c * 4 + 2], w = b[j + c * 4 + 3]; for (let r = 0; r < 4; r++) o[k + c * 4 + r] = a[i + r] * x + a[i + 4 + r] * y + a[i + 8 + r] * z + a[i + 12 + r] * w; } };
// rotation by a about the unit axis (x, y, z) through the point (px, py, pz)
const about = (m, x, y, z, a, px, py, pz) => { const c = cos(a), s = sin(a), t = 1 - c; m[0] = t * x * x + c; m[1] = t * x * y + s * z; m[2] = t * x * z - s * y; m[4] = t * x * y - s * z; m[5] = t * y * y + c; m[6] = t * y * z + s * x; m[8] = t * x * z + s * y; m[9] = t * y * z - s * x; m[10] = t * z * z + c; m[3] = m[7] = m[11] = 0; m[15] = 1; m[12] = px - m[0] * px - m[4] * py - m[8] * pz; m[13] = py - m[1] * px - m[5] * py - m[9] * pz; m[14] = pz - m[2] * px - m[6] * py - m[10] * pz; return m; };

// ---- first, simple shape: standard bodies and lofts, all in one mesh per material
class Heap {
  constructor() { this.p = []; this.n = []; this.c = []; this.r = []; this.b = []; this.i = []; }
  add(g, bone, col, metal, rough, m) { if (m) g.applyMatrix4(m); const c = new THREE.Color(col), P = g.attributes.position, N = g.attributes.normal, o = this.p.length / 3; for (let i = 0; i < P.count; i++) { this.p.push(P.getX(i), P.getY(i), P.getZ(i)); this.n.push(N.getX(i), N.getY(i), N.getZ(i)); this.c.push(c.r, c.g, c.b, metal); this.r.push(1, rough); this.b.push(bone, 0, 0, 0); } const I = g.index; if (I) for (let i = 0; i < I.count; i++) this.i.push(o + I.getX(i)); else for (let i = 0; i < P.count; i++) this.i.push(o + i); g.dispose(); return this; }
  done() { const g = new THREE.BufferGeometry(), n = this.p.length / 3, w = new Float32Array(n * 4); for (let i = 0; i < n; i++) w[i * 4] = 1; g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 4)); g.setAttribute('uv1', new THREE.Float32BufferAttribute(this.r, 2)); g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.b, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4)); g.setIndex(this.i); return g; }
}
// rings [z, centre y, half width, half height up, half height down, exponent] -> closed smooth body
function loft(R, seg = 28) { const p = [], ix = [], n = R.length; for (const [z, y, w, u, d, e = 2.4] of R) for (let i = 0; i < seg; i++) { const a = i / seg * 2 * PI, c = cos(a), s = sin(a), f = k => Math.sign(k) * abs(k) ** (2 / e); p.push(w * f(c), y + (s > 0 ? u : d) * f(s), z); } for (let j = 0; j < n - 1; j++) for (let i = 0; i < seg; i++) { const a = j * seg + i, b = j * seg + (i + 1) % seg; ix.push(a, b, a + seg, b, b + seg, a + seg); } for (const [j, f] of [[0, 1], [n - 1, 0]]) { const c = p.length / 3; p.push(0, R[j][1], R[j][0]); for (let i = 0; i < seg; i++) { const a = j * seg + i, b = j * seg + (i + 1) % seg; f ? ix.push(c, b, a) : ix.push(c, a, b); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); return g; }
const M4 = (x, y, z, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(sx, sy, sz));
const rod = (a, b, r, r2 = r, s = 14) => { const A = new THREE.Vector3(...a), D = new THREE.Vector3(...b).sub(A), l = D.length(), g = new THREE.CylinderGeometry(r2, r, l, s, 1); g.translate(0, l / 2, 0); return g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), D.normalize())).setPosition(A)); };
const lathe = (pts, seg = 40) => new THREE.LatheGeometry(pts.map(([r, x]) => new THREE.Vector2(r, x)), seg).rotateZ(-PI / 2);
const L = { blue: '#0b2a8c', white: '#e9edf2', yellow: '#ffd21f', black: '#0a0b0d', metal: '#8d9298', gold: '#b98a2e' };
function primitive(lod) {
  const paint = new Heap(), part = new Heap(), seg = lod ? 14 : 28, axisZ = y => HEAD[2] + y * tan(RAKE), tubeZ = y => axisZ(y) - .0325 / cos(RAKE);
  paint.add(loft([[-.80, .84, .03, .03, .03], [-.76, .84, .10, .07, .08], [-.66, .83, .16, .11, .15], [-.52, .79, .205, .13, .26], [-.38, .72, .225, .13, .42], [-.20, .61, .23, .10, .44], [.02, .50, .19, .06, .33], [.20, .40, .13, .05, .22]], seg), B.frame, L.blue, 0, .3);
  paint.add(loft([[-.36, .82, .06, .02, .04], [-.30, .83, .125, .05, .10], [-.12, .82, .15, .065, .12], [.06, .80, .14, .055, .12], [.18, .78, .10, .03, .08], [.24, .77, .07, .02, .04]], seg), B.frame, L.blue, 0, .3);
  paint.add(loft([[.18, .79, .10, .025, .03], [.32, .81, .135, .02, .05], [.46, .85, .125, .03, .06], [.62, .92, .09, .035, .05], [.78, .97, .05, .02, .025], [.86, .985, .02, .01, .01]], seg), B.frame, L.white, 0, .3);
  for (const s of [-1, 1]) { const tube = (y, x) => [s * x, y, tubeZ(y)];
    part.add(rod(tube(.52, .105), tube(.88, .105), .027), B.fork, L.gold, .9, .3).add(rod(tube(.29, .105), tube(.60, .105), .021), B.leg, L.metal, 1, .25).add(rod([s * (GRIP[0] - .16 * BAR[0]), GRIP[1] - .16 * BAR[1], GRIP[2] - .16 * BAR[2]], [s * (GRIP[0] + .06 * BAR[0]), GRIP[1] + .06 * BAR[1], GRIP[2] + .06 * BAR[2]], .013), B.fork, L.black, 0, .6);
    part.add(rod([s * .15, .410, .265], [s * .26, .410, .265], .011), B.frame, L.metal, .9, .4).add(rod([s * .10, PIV[1], PIV[2]], [s * .115, RR, ZR], .034, .024), B.arm, L.metal, .8, .35).add(lathe([[.10, -.0025], [.16, -.0025], [.16, .0025], [.10, .0025], [.10, -.0025]], 32).translate(s * .0725, RF, ZF), B.wF, L.metal, 1, .3); }
  part.add(rod([0, .60, .05], [0, .33, -.12], .17), B.frame, '#24262a', .6, .5).add(rod([.12, .33, .10], [.18, .50, .78], .046, .054, 18), B.frame, '#5d6166', 1, .35);
  for (const [z, R, b, s, w, rim] of [[ZF, RF, B.wF, B.sF, .060, .216], [ZR, RR, B.wR, B.sR, .090, .216]]) { const T = []; for (let i = 0; i <= 14; i++) { const a = -1.32 + i / 14 * 2.64; T.push([R - w * .95 + w * .95 * cos(a), w * sin(a)]); }
    part.add(lathe([[rim, -w * .8], ...T, [rim, w * .8]], lod ? 24 : 56).translate(0, R, z), b, '#0c0c0d', 0, .85).add(lathe([[rim, -w * .82], [rim + .006, -w * .82], [rim - .02, -w * .3], [rim - .02, w * .3], [rim + .006, w * .82], [rim, w * .82], [rim - .03, w * .3], [rim - .03, -w * .3], [rim, -w * .82]], lod ? 24 : 56).translate(0, R, z), b, L.yellow, .3, .4).add(lathe([[1e-4, -.05], [.03, -.05], [.03, .05], [1e-4, .05]], 16).translate(0, R, z), b, L.metal, .9, .35);
    for (let i = 0; i < 5; i++) { const a = i / 5 * 2 * PI; part.add(new THREE.CapsuleGeometry(.011, rim - .05, 3, 8).applyMatrix4(M4(0, R + cos(a) * (rim / 2 + .004), z + sin(a) * (rim / 2 + .004), a, 0, 0, 1.4, 1, 1)), s, L.yellow, .3, .4); } }
  return { paint: paint.done(), part: part.done() };
}
// roughness comes from uv1.y, metalness from the colour's alpha, the occlusion from uv1.x
function rm(m, key) { m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vRm;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRm = uv1;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vRm; float vMet = 0.;').replace('#include <color_fragment>', 'vMet = vColor.a; diffuseColor = vec4(vColor.rgb, opacity);').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vRm.y;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vMet;').replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= vRm.x; reflectedLight.indirectSpecular *= vRm.x;'); }; m.customProgramCacheKey = () => key; return m; }

export async function createBike({ lod = 0, rider = true } = {}) {
  const group = new THREE.Group(); group.name = 'bike'; const R = !rider ? null : await import('./rider.js').then(m => m.createRider({ lod })).catch(e => { console.warn('No rider:', e?.message || e); return null; });
  const skel = new THREE.Skeleton(Array.from({ length: NB }, () => new THREE.Bone())); skel.computeBoneTexture(); const mats = skel.boneMatrices; skel.update = () => { };
  const geo = primitive(lod), trash = [], own = [];
  const mesh = (name, g, mat) => { const o = new THREE.SkinnedMesh(g, mat); o.bindMode = 'detached'; o.bind(skel, new THREE.Matrix4()); o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .6, 0), 1.35); o.boundingBox = new THREE.Box3(new THREE.Vector3(-.5, -.1, -1.1), new THREE.Vector3(.5, 1.3, 1.1)); o.name = name; o.castShadow = o.receiveShadow = true; group.add(o); own.push(o); trash.push(g, mat); return o; };
  mesh('paint', geo.paint, rm(new THREE.MeshPhysicalMaterial({ vertexColors: true, metalness: 1, roughness: 1, clearcoat: 1, clearcoatRoughness: .03 }), 'bike-paint')); mesh('part', geo.part, rm(new THREE.MeshStandardMaterial({ vertexColors: true, metalness: 1, roughness: 1 }), 'bike-part')); if (R) group.add(R.group);
  const V = (x, y, z) => new THREE.Vector3(x, y, z), ex = V(.185, .52, .80), ed = V(.10, .24, .96).normalize();
  const dims = { wheelbase: ZR - ZF, radiusF: RF, radiusR: RR, exhaust: [ex, ex.clone()], exhaustDir: [ed, ed.clone()], eye: V(0, 1.13, -.34), nose: V(0, 1.0, -.86), tcam: V(0, 1.55, .55), rearLight: V(0, .955, .86) };
  // the two bars: origin in the middle of the grip, x axis along the bar towards the right hand side of the bike, y up, z back
  const bar0 = [-1, 1].map(s => new THREE.Matrix4().makeBasis(V(BAR[0], s * BAR[1], s * BAR[2]), V(0, 1, 0), V(0, 0, 1)).setPosition(s * GRIP[0], GRIP[1], GRIP[2])); for (const m of bar0) { const x = new THREE.Vector3().setFromMatrixColumn(m, 0), y = V(0, 1, 0).addScaledVector(x, -x.y).normalize(), p = new THREE.Vector3().setFromMatrixPosition(m); m.makeBasis(x, y, x.clone().cross(y)).setPosition(p); }
  const grips = [new THREE.Matrix4(), new THREE.Matrix4()], Z4 = [0, 0, 0, 0];
  function update(s = {}) {
    const steer = s.steer || 0, sp = s.spin || Z4, tr = s.travel || Z4;
    about(m0, 1, 0, 0, 0, 0, 0, 0); mats.set(m0, 0);
    about(m0, AX[0], AX[1], AX[2], -steer, HEAD[0], HEAD[1], HEAD[2]); mats.set(m0, B.fork * 16); for (let k = 0; k < 2; k++) mul(grips[k].elements, 0, m0, 0, bar0[k].elements, 0);
    about(m1, 1, 0, 0, 0, 0, 0, 0); m1[13] = AX[1] * tr[0]; m1[14] = AX[2] * tr[0]; mul(mats, B.leg * 16, m0, 0, m1, 0); about(m1, 1, 0, 0, -sp[0], 0, RF, ZF); mul(mats, B.wF * 16, mats, B.leg * 16, m1, 0); mats.copyWithin(B.sF * 16, B.wF * 16, B.wF * 16 + 16);
    about(m0, 1, 0, 0, -Math.asin(clamp(tr[2] / ARM, -.3, .3)), PIV[0], PIV[1], PIV[2]); mats.set(m0, B.arm * 16); about(m1, 1, 0, 0, -sp[2], 0, RR, ZR); mul(mats, B.wR * 16, m0, 0, m1, 0); mats.copyWithin(B.sR * 16, B.wR * 16, B.wR * 16 + 16);
    skel.boneTexture.needsUpdate = true; R?.update(s, grips);
  }
  const proxy = mat => { const p = new THREE.Group(); for (const o of own) if (o.castShadow) { const k = new THREE.SkinnedMesh(o.geometry, mat); k.bindMode = 'detached'; k.bind(skel, new THREE.Matrix4()); k.boundingSphere = o.boundingSphere; p.add(k); } if (R) p.add(R.proxy(mat)); return p; };
  update(); return { group, dims, update, proxy, dispose() { trash.splice(0).forEach(x => x.dispose()); R?.dispose(); skel.dispose(); group.removeFromParent(); } };
}
