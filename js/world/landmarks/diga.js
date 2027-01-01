// The dam of Pra da Stua, beside the finish: an arch of concrete 36 m high. Measured across every 3 m by tools/stua/dam.py. build({ lod }) -> [{ name, geometry }]
import { M } from './castello_kit.js';
let D = null;
export async function prepare(load) { D = await load('assets/dam.json'); }
export function build({ lod }) {
  const m = new M(lod), { top, at: [a, b], off, p, n, h } = D, N = p.length, st = lod ? 4 : 1, K = []; for (let i = 0; i < N; i += st) K.push(i); if (K.at(-1) !== N - 1) K.push(N - 1);
  const P = (i, o, y) => [p[i][0] + n[i][0] * o, y, p[i][1] + n[i][1] * o], turn = (p[1][0] - p[0][0]) * n[0][1] - (p[1][1] - p[0][1]) * n[0][0] > 0; // the side that is seen depends on the direction of the line
  const strip = (i, j, [o0, y0], [o1, y1], [e0, z0] = [o0, y0], [e1, z1] = [o1, y1], ao = 1) => { const q = [P(i, o0, y0), P(j, e0, z0), P(j, e1, z1), P(i, o1, y1)]; m.quad(...(turn ? q : q.reverse()), { ao }); };
  // from the lake over the crest and down to the foot: each pair of points is one face, seen from outside
  const wall = 1.05, t = .3, low = top - 26;
  for (let c = 0; c + 1 < K.length; c++) { const i = K[c], j = K[c + 1], f = k => [[a, low], [a, top + (lod ? 0 : wall)], ...(lod ? [] : [[a + t, top + wall], [a + t, top], [b - t, top], [b - t, top + wall]]), [b, top + (lod ? 0 : wall)], [b, h[k][0]], ...off.map((o, q) => [o, h[k][q]])], A = f(i), B = f(j);
    for (let q = 0; q + 1 < A.length; q++) m.with('concrete', q > A.length - off.length - 2 ? '#a9a596' : q ? '#bdb8ab' : '#9a978c', () => strip(i, j, A[q], A[q + 1], B[q], B[q + 1])); }
  return [{ name: 'Diga di Prà da Stua', geometry: m.build() }];
}
