// Visibility of the static scenery. three.js tests every object one by one through several calls and matrix products, again for each pass
// (two shadow maps, reflection, main view). Here the world box of each static mesh sits in one flat array, and for the length of a pass
// the parent's child list is swapped for the meshes that touch the view. Moving things and anything not culled stay in the list as they are.
import * as THREE from 'three';
const F = new THREE.Frustum(), M4 = new THREE.Matrix4(), box = new THREE.Box3(), c = new THREE.Vector3(), h = new THREE.Vector3(), pl = new Float64Array(24);
const fixed = o => o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && !o.matrixAutoUpdate && !o.children.length && (o.frustumCulled || o.userData.swept);
function sweep(p) { // read the list once: boxes, layers, and the rest
  const all = p.children, S = { p, all, n: all.length, m: [], o: [], vis: [] };
  for (const o of all) { if (!fixed(o)) { S.o.push(o); continue; } const g = o.geometry; if (!g.boundingBox && g.isInstancedBufferGeometry) { g.boundingBox = new THREE.Box3(); g.boundingSphere.getBoundingBox(g.boundingBox); } if (!g.boundingBox) g.computeBoundingBox(); o.userData.swept = true; o.frustumCulled = false; S.m.push(o); }
  S.b = new Float32Array(S.m.length * 6); S.l = new Int32Array(S.m.length); S.m.forEach((o, i) => { box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld); box.getCenter(c); box.getSize(h); S.b.set([c.x, c.y, c.z, h.x / 2 + .05, h.y / 2 + .05, h.z / 2 + .05], i * 6); S.l[i] = o.layers.mask; }); return S;
}
export class Cull {
  constructor(root) { this.root = root; this.sets = null; this.warm = false; this.was = null; }
  // small: leave out what looks smaller than this (radius / distance), used for the blurry reflection
  run(cam, small = 0) {
    const groups = [this.root, ...this.root.children.filter(o => o.isGroup && o.children.length > 20)]; if (!this.sets || groups.length !== this.sets.length || groups.some((g, i) => this.sets[i].p !== g || this.sets[i].n !== g.children.length)) this.sets = groups.map(sweep);
    if (this.warm) { this.was = []; for (const S of this.sets) for (const o of S.m) { this.was.push(o, o.visible); o.visible = true; } return 0; } // everything once: the graphics chip gets it now and not at first sight
    F.setFromProjectionMatrix(M4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth); F.planes.forEach((q, i) => { pl[i * 4] = q.normal.x; pl[i * 4 + 1] = q.normal.y; pl[i * 4 + 2] = q.normal.z; pl[i * 4 + 3] = q.constant; });
    const mask = cam.layers.mask, e = cam.matrixWorld.elements, X = e[12], Y = e[13], Z = e[14], s2 = small * small; let seen = 0;
    for (const S of this.sets) { const v = S.vis, b = S.b, l = S.l, m = S.m; v.length = 0; if (S.p.visible) for (let i = 0, j = 0; i < m.length; i++, j += 6) { if (!(l[i] & mask) || !m[i].visible) continue; const x = b[j], y = b[j + 1], z = b[j + 2], a = b[j + 3], h = b[j + 4], d = b[j + 5]; let k = 0;
        for (; k < 24; k += 4) { const p = pl[k], q = pl[k + 1], r = pl[k + 2]; if (p * x + q * y + r * z + pl[k + 3] + (p < 0 ? -p : p) * a + (q < 0 ? -q : q) * h + (r < 0 ? -r : r) * d < 0) break; } if (k < 24) continue;
        if (s2) { const u = x - X, w = y - Y, t = z - Z; if (a * a + h * h + d * d < s2 * (u * u + w * w + t * t)) continue; } v.push(m[i]); }
      seen += v.length; for (const o of S.o) v.push(o); S.p.children = v; }
    return seen; }
  done() { if (this.was) { for (let i = 0; i < this.was.length; i += 2) this.was[i].visible = this.was[i + 1]; this.was = null; } for (const S of this.sets) S.p.children = S.all; }
}
