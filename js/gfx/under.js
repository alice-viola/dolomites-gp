// The shade of a vehicle on the road under and around it: how much of the sky each point of the ground still sees. tools/under.mjs computes it from the real shapes, assets/under.bin keeps it.
// One layer per car; four per motorbike, because its shade changes with the lean: upright, 20, 40 and 60 degrees.
export const W = 128, H = 224, LONG = H / W, STEP = Math.PI / 9, LEANS = 4;
export const LAYER = { car: [0, 2.4], sim: [0, 2.4], lm: [1, 2.4], gt: [2, 2.4], bike: [3, 1.8, true], gp: [3 + LEANS, 1.8, true], rally: [3 + 2 * LEANS, 2.4], tremalzo: [4 + 2 * LEANS, 2.4], pasubio: [5 + 2 * LEANS, 2.4], zugna: [6 + 2 * LEANS, 2.4], marmolada: [7 + 2 * LEANS, 2.4] }, COUNT = 8 + 2 * LEANS; // first layer, half the width of the picture in metres, leans
/** [first of two layers, share of the second, side it leans to, half width] */
export const layer = (kind, lean, out) => { const [n, w, two] = LAYER[kind] ?? LAYER.car, a = two ? Math.min(LEANS - 1, Math.abs(lean) / STEP) : 0, i = two ? Math.min(LEANS - 2, Math.floor(a)) : 0; return out.set(n + i, a - i, lean < 0 && two ? -1 : 1, w); };
