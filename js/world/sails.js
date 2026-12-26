// The lake is not empty: windsurfers and small sailing boats cross it on the Ora, the south wind of the afternoon. They run across the wind (east-west), so the lee side is always north (-z).
import * as THREE from 'three';
import { adopt, G } from '../gfx/lib.js'; import { load } from './files.js';
const HUE = ['#e8412c', '#f6c521', '#1f8fd6', '#f2f2ee', '#23b07a', '#ef6fa6', '#ff7f1f', '#5a48c8'].map(h => new THREE.Color(h));
class Geo { // all shapes for one direction, forward = f (+1 or -1) along x
  constructor(f) { this.f = f; this.p = []; this.c = []; this.i = []; }
  v(x, y, z, c) { this.p.push(x * this.f, y, z); this.c.push(c.r, c.g, c.b); return this.p.length / 3 - 1; }
  t(a, b, c) { this.f > 0 ? this.i.push(a, b, c) : this.i.push(a, c, b); }
  grid(nu, nv, at, col) { const o = this.p.length / 3; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) this.v(...at(i / nu, j / nv), col(i / nu, j / nv)); for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = o + j * (nu + 1) + i, b = a + nu + 1; this.t(a, a + 1, b + 1); this.t(a, b + 1, b); } }
  limb(a, b, r0, r1, col, k = 6) { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A).normalize(), u = new THREE.Vector3(Math.abs(d.y) > .9 ? 1 : 0, Math.abs(d.y) > .9 ? 0 : 1, 0).cross(d).normalize(), w = d.clone().cross(u); this.grid(k, 1, (s, t) => { const q = s * Math.PI * 2, r = t ? r1 : r0; return A.clone().lerp(B, t).addScaledVector(u, Math.cos(q) * r).addScaledVector(w, -Math.sin(q) * r).toArray(); }, () => col); }
  ball(c, r, col) { this.grid(7, 5, (s, t) => { const a = s * Math.PI * 2, b = t * Math.PI; return [c[0] + r * Math.sin(b) * Math.cos(a), c[1] - r * Math.cos(b), c[2] - r * Math.sin(b) * Math.sin(a)]; }, () => col); }
  done() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3)); g.setIndex(this.i); g.computeVertexNormals(); return g; }
}
const C = h => new THREE.Color(h), WHITE = C('#ffffff'), FOAM = C('#eef4f4'), SUIT = C('#15181c'), SKIN = C('#b98363'), HAIR = C('#3a2a1e'), MAST = C('#2a2c30'), GLASS = C('#b9c4c6'), HULL = C('#ece9e0'), DECK = C('#c9b48c');
function board(f) { // 2.4 m board, 6 m2 sail, rider hanging out to windward (+z), a white trail
  const g = new Geo(f), s = new Geo(f), w = t => .30 * Math.pow(Math.max(0, 1 - Math.pow(Math.abs(t * 2 - 1.06), 2.6)), .6);
  g.grid(8, 6, (u, v) => { const x = -1.15 + 2.4 * u, a = v * Math.PI * 2, n = .12 + .16 * Math.max(0, u - .55); return [x, n + .055 * Math.sin(a) + .1, -w(u) * Math.cos(a)]; }, (u, v) => v < .5 ? WHITE : C('#d9502f'));
  g.grid(6, 2, (u, v) => [-1.0 - 7 * u, .03, (v - .5) * (.35 + 1.5 * u)], u => FOAM); g.grid(3, 2, (u, v) => [-.4 - .9 * u, .05 + .35 * u * (v > .4 && v < .6 ? 1 : .3), -.35 - .5 * v], () => FOAM);
  const mast = t => [.12 - .75 * t - .25 * t * t, .28 + 4.35 * t, .05 + .95 * t]; g.limb(mast(0), mast(.5), .03, .025, MAST); g.limb(mast(.5), mast(1), .025, .015, MAST);
  const chord = t => 2.0 * Math.pow(1 - t * .985, .62) * (.62 + .9 * t * (1 - t) + .25 * (1 - t)), sail = (u, t) => { const m = mast(t), c = chord(t) * u; return [m[0] - c, m[1] + .12 + (t < .2 ? (1 - t * 5) * u * .55 : 0), m[2] - .36 * Math.sin(Math.min(1, u * 1.25) * Math.PI * .72) * (1 - t * .6) - .18 * u * t]; };
  s.grid(6, 9, sail, (u, t) => t > .22 && t < .55 && u > .12 && u < .9 ? GLASS : t > .8 || t < .1 ? C('#3b3f45') : WHITE); const bm = .27, a = sail(.02, bm), b = sail(1, bm); g.limb([a[0], a[1], a[2] + .12], [b[0] - .1, b[1], b[2] + .22], .02, .02, MAST);
  const hip = [-.72, 1.02, .80], neck = [-.60, 1.50, 1.12]; g.limb([-.45, .30, .10], [-.62, .66, .42], .06, .075, SUIT); g.limb([-.62, .66, .42], hip, .075, .10, SUIT); g.limb([-.92, .30, .10], [-.86, .66, .44], .06, .075, SUIT); g.limb([-.86, .66, .44], hip, .075, .10, SUIT); g.limb(hip, neck, .145, .17, C('#c8362a')); g.ball([-.56, 1.70, 1.19], .12, SKIN); g.ball([-.58, 1.75, 1.22], .115, HAIR); for (const x of [-.42, -.82]) g.limb([x * .4 - .37, 1.45, 1.05], [x, 1.42, .52], .05, .04, SKIN);
  return [g.done(), s.done()];
}
function boat(f) { // 7 m, main sail and jib, heeling to the lee side
  const g = new Geo(f), s = new Geo(f), K = .21, H = p => [p[0], p[1] * Math.cos(K) + p[2] * Math.sin(K) * 1, p[2] * Math.cos(K) - p[1] * Math.sin(K)], w = u => 1.22 * Math.pow(Math.max(0, Math.sin(Math.PI * (.16 + .84 * u))), .75) * (u > .97 ? .3 : 1);
  g.grid(12, 6, (u, v) => { const x = -3.4 + 7 * u, a = (v - .5) * Math.PI, b = w(u); return H([x, .82 + .22 * u * u - 1.05 * Math.pow(Math.cos(a), .7), b * Math.sin(a)]); }, (u, v) => Math.abs(v - .5) > .36 ? C('#1d3f6e') : HULL); g.grid(12, 2, (u, v) => H([-3.4 + 7 * u, .82 + .22 * u * u, w(u) * (1 - 2 * v)]), () => DECK); g.grid(4, 1, (u, v) => [-3.4 - 5 * u, .03, (v - .5) * (1 + 1.4 * u)], () => FOAM);
  g.limb(H([.6, .8, 0]), H([.45, 9.4, 0]), .06, .04, C('#c9ccd0')); g.limb(H([.6, 1.65, 0]), H([-2.7, 1.6, -.55]), .05, .05, C('#c9ccd0'));
  s.grid(6, 9, (u, t) => { const c = 3.15 * Math.pow(1 - t, .8) * u; return H([.52 - .15 * t - c, 1.75 + 7.45 * t, -.42 * Math.sin(u * Math.PI * .7) * (1 - t * .5) - .5 * u * (1 - t * .3)]); }, (u, t) => t > .86 ? C('#c9cfd4') : WHITE); s.grid(5, 7, (u, t) => { const a = [3.35 - 2.8 * t, 1.1 + 6.6 * t], c = 2.7 * (1 - t) * u; return H([a[0] - c, a[1] + .25 * u * (1 - t), -.38 * Math.sin(u * Math.PI * .75) * (1 - t * .5) - .45 * u * (1 - t)]); }, () => WHITE);
  for (const x of [-2.2, -1.3]) { g.limb(H([x, .95, .75]), H([x, 1.5, .85]), .16, .19, x < -2 ? C('#d8b52a') : C('#2f6fb0')); g.ball(H([x, 1.72, .88]), .12, SKIN); } return [g.done(), s.done()];
}
export async function buildSails(P) {
  const L = await load('assets/sails.json'), group = new THREE.Group(), M = new THREE.Matrix4(), out = { group, n: L.length }; const hard = adopt(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .55, metalness: 0, side: THREE.DoubleSide })), soft = adopt(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .72, metalness: 0, side: THREE.DoubleSide }));
  const kinds = [board, boat].map((make, k) => { const R = L.filter(r => r[4] === k); return { R, dirs: [1, -1].map(f => make(f).map((g, j) => { const m = new THREE.InstancedMesh(g, j ? soft : hard, R.length); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.matrixAutoUpdate = false; if (j) for (let i = 0; i < R.length; i++) m.setColorAt(i, k ? WHITE : HUE[0]); m.count = 0; group.add(m); return m; })) }; });
  out.update = () => {
    group.visible = G.uNight.value.x < .5; if (!group.visible) return; const t = G.uTime.value;
    kinds.forEach(({ R, dirs }, k) => { const n = [0, 0]; for (const [x0, z0, x1, z1, , sp, hue, ph] of R) { const Ln = Math.hypot(x1 - x0, z1 - z0), q = (ph + t * sp / (2 * Ln)) % 1, d = q < .5 ? 0 : 1, u = d ? 2 - q * 2 : q * 2, e = u + .035 * Math.sin(u * 6.2832), wob = Math.sin(t * (k ? .9 : 2.1) + ph * 40), a = Math.atan2(z1 - z0, x1 - x0); M.makeRotationY(-a + wob * .03).multiply(new THREE.Matrix4().makeRotationX(wob * (k ? .03 : .05))).setPosition(x0 + (x1 - x0) * e, -.08 + (k ? .06 : .05) * wob, z0 + (z1 - z0) * e); const i = n[d]++; for (const m of dirs[d]) M.toArray(m.instanceMatrix.array, i * 16); if (!k) dirs[d][1].instanceColor.setXYZ(i, HUE[hue].r, HUE[hue].g, HUE[hue].b); } dirs.forEach((p, d) => p.forEach((m, j) => { m.count = n[d]; m.instanceMatrix.needsUpdate = true; if (j && !k) m.instanceColor.needsUpdate = true; })); });
  }; return out;
}
