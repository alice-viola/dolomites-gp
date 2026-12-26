// The racing line was made for the F1 car, 1.80 m wide. An autopilot that needs more room keeps `room` metres between its middle and the barriers, with soft transitions,
// and still more inside a corner (cut metres for each 1/m of curve, at most `most`), because an autopilot that looks ahead cuts corners a little
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export function widened(T, room, cut, most) {
  const n = T.n, D = new Float32Array(n + 1), at = i => T.ix(i), o = new Float64Array(n), m = new Float64Array(n), w = 14;
  for (let i = 0; i < n; i++) { const s = i * T.ds, c = clamp(T.curv[i] * cut, -most, most), l = room - T.f('bl', s) - Math.min(0, c), r = T.f('br', s) - room - Math.max(0, c), d = T.line.d[i]; o[i] = l > r ? (l + r) / 2 - d : clamp(d, l, r) - d; }
  for (let i = 0; i < n; i++) for (let j = -w; j <= w; j++) { const v = o[at(i + j)]; if (Math.abs(v) > Math.abs(m[i])) m[i] = v; }
  for (let i = 0; i < n; i++) { let q = 0; for (let j = -w; j <= w; j++) q += m[at(i + j)]; D[i] = T.line.d[i] + q / (2 * w + 1); } D[n] = D[at(n)]; return D;
}
