// Decoder of the baked car geometry (tools/car/pack.py).
import * as THREE from 'three'; import { get } from '../world/files.js';
export async function loadPack(url) {
  const b = await get(url), n = new DataView(b).getUint32(4, true), info = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, n))); info.bytes = new Uint8Array(b, 8 + n); return info;
}
const p16 = (B, o, n, k) => { const r = new Uint16Array(n * k); for (let c = 0; c < k; c++) { let v = 0, l = o + 2 * c * n, h = l + n; for (let i = 0; i < n; i++) { const z = B[l + i] | B[h + i] << 8; v = v + (z & 1 ? -((z + 1) >> 1) : z >> 1) & 65535; r[i * k + c] = v; } } return r; };
const p8 = (B, o, n, k) => { const r = new Uint8Array(n * k); for (let c = 0; c < k; c++) { let v = 0; const l = o + c * n; for (let i = 0; i < n; i++) { v = v + B[l + i] & 255; r[i * k + c] = v; } } return r; };
/** palette: array of [r,g,b,m] linear 0..1 for the `ci` attribute (the fourth value lands in colour alpha) */
export function toGeometry(info, name, palette) {
  const m = info.meshes.find(x => x.name === name); if (!m) return null; const B = info.bytes, n = m.nv, g = new THREE.BufferGeometry();
  const q = p16(B, m.pos, n, 3), P = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) P[i * 3 + c] = m.lo[c] + q[i * 3 + c] * m.sc[c]; g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  const o = p16(B, m.nrm, n, 2), N = new Int16Array(n * 4); for (let i = 0; i < n; i++) { let x = o[i * 2] / 4095 - 1, y = o[i * 2 + 1] / 4095 - 1; const z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1); y = (1 - Math.abs(t)) * (y >= 0 ? 1 : -1); } const l = 32767 / Math.hypot(x, y, z); N[i * 4] = x * l; N[i * 4 + 1] = y * l; N[i * 4 + 2] = z * l; } g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true));
  if (m.uv !== undefined) { const u = p16(B, m.uv, n, 2), U = new Float32Array(n * 2); for (let i = 0; i < n * 2; i++) U[i] = m.uvlo[i & 1] + u[i] * m.uvsc[i & 1]; g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); }
  if (m.ao !== undefined) { const a = p8(B, m.ao, n, 1), p = m.pl !== undefined ? p8(B, m.pl, n, 1) : null, A = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { A[i * 4] = a[i]; A[i * 4 + 1] = p ? p[i] : 255; } g.setAttribute('uv1', new THREE.BufferAttribute(A, 4, true)); }
  if (m.ci !== undefined && palette) { g.userData.ci = p8(B, m.ci, n, 1); g.setAttribute('color', new THREE.BufferAttribute(new Uint16Array(n * 4), 4, true)); recolour(g, palette); }
  if (m.bone !== undefined) { const b = p8(B, m.bone, n, 3), I = new Uint8Array(n * 4), W = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { I[i * 4] = b[i * 3]; I[i * 4 + 1] = b[i * 3 + 1]; W[i * 4 + 1] = b[i * 3 + 2]; W[i * 4] = 255 - b[i * 3 + 2]; } g.setAttribute('skinIndex', new THREE.BufferAttribute(I, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(W, 4, true)); }
  const t = m.nt * 3, X = n > 65535 ? new Uint32Array(t) : new Uint16Array(t); for (let i = 0, hw = 0, a = m.idx, b = a + t, c = b + t; i < t; i++) { const v = hw - (B[a + i] | B[b + i] << 8 | B[c + i] << 16); X[i] = v; if (v === hw) hw++; } g.setIndex(new THREE.BufferAttribute(X, 1));
  g.boundingBox = new THREE.Box3(new THREE.Vector3(...m.lo), new THREE.Vector3(...m.lo.map((x, c) => x + 65535 * m.sc[c]))); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere()); return g;
}
/** Writes the colours of a palette into the vertices; the paint slot of every vertex is kept in g.userData.ci. */
export function recolour(g, palette) { const c = g.userData.ci, q = palette.map(p => [0, 1, 2, 3].map(k => Math.round((p[k] ?? 0) * 65535))), a = g.attributes.color, C = a.array; for (let i = 0; i < c.length; i++) { const p = q[c[i]] || q[0]; C[i * 4] = p[0]; C[i * 4 + 1] = p[1]; C[i * 4 + 2] = p[2]; C[i * 4 + 3] = p[3]; } a.needsUpdate = true; }
