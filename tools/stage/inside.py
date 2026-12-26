"""Does anything stand between the barriers? Checks every house wall, tree trunk, parked car, spectator, stand, lamp, bench and row of vines over the whole road.
python3 tools/stage/inside.py [assets/rovereto/ data/rovereto/]   ends with code 1 when something is in the way. A hedge at 23303 m is above the tunnel."""
import json, sys, os, numpy as np; from scipy.spatial import cKDTree
A, D = (sys.argv[1:3] + ['assets/rovereto/', 'data/rovereto/'])[:2] if len(sys.argv) > 2 else ('assets/rovereto/', 'data/rovereto/'); T = np.load(D + 'track.npz'); P, NR, TT, Y, bl, br = [T[k] for k in ('p', 'nr', 't', 'y', 'bl', 'br')]; K = cKDTree(P); n = len(P); J = json.load(open(A + 'track.json')) if os.path.exists(A + 'track.json') else {}; TUN = [(a - 2, b + 2) for a, b, k in J.get('structures', []) if k == 'tunnel']; bad = 0
def depth(x, z):
    """how far inside the barriers (metres, negative = behind them), road metre, side"""
    q = np.c_[np.ravel(x), np.ravel(z)].astype(float); d0, k = K.query(q, workers=4); d = ((q - P[k]) * NR[k]).sum(1); return np.where((d0 < 40) & (k > 0) & (k < n - 1), np.where(d < 0, bl[k], br[k]) - np.abs(d), -99.), k, d
def report(name, total, e, k, d, lim=0.):
    global bad; i = np.where(e > lim)[0]; i = i[np.argsort(-e[i])]; bad += len(i); print(f'{name}: {total}, in the way: {len(i)}', [(int(k[a]), round(float(d[a]), 1), round(float(e[a]), 2)) for a in i[:8]])
def most(E): e = np.stack([v[0] for v in E]); m = e.argmax(0); r = np.arange(e.shape[1]); return e[m, r], np.stack([v[1] for v in E])[m, r], np.stack([v[2] for v in E])[m, r]
raw = open(A + 'city.bin', 'rb').read(); W = np.concatenate([np.frombuffer(raw, np.float32, c[2] * 12, c[3]).reshape(-1, 12) for c in json.load(open(A + 'city.json'))['chunks']]); E = []
for t in np.linspace(0, 1, 41): e, k, d = depth(W[:, 0] * (1 - t) + W[:, 2] * t, W[:, 1] * (1 - t) + W[:, 3] * t); E.append((np.where(W[:, 4] - Y[k] < 4.4, e, -99.), k, d))
report('house walls', len(W), *most(E), .2)
R = np.fromfile(A + 'trees.bin', np.dtype([('p', '<f4', 3), ('b', 'u1', 4)]))['p']; report('trees', len(R), *depth(R[:, 0], R[:, 2]))
S = json.load(open(A + 'street.json')); c = np.array([v[:4] for v in S['cars']]); s, o = np.sin(c[:, 3]), np.cos(c[:, 3]); report('parked cars', len(c), *most([depth(c[:, 0] + s * a + o * b, c[:, 2] - o * a + s * b) for a in (-2.15, 0, 2.15) for b in (-.9, .9)]))
p = np.array([v[:3] for v in S['people']]); report('people', len(p), *depth(p[:, 0], p[:, 2]))
for name, L in json.load(open(A + 'props.json')).items():
    if name in ('lamps', 'signals', 'benches', 'bins', 'cabinets') and L: v = np.array([q[:3] for q in L]); report(name, len(v), *depth(v[:, 0], v[:, 2]))
E = []
for st in S['stands']:
    i, j, push, turn, L = (list(st) + [0, 0, 24][len(st) - 2:])[:5]; sd = 1 if j else -1; yaw = np.arctan2(TT[i][0], -TT[i][1]) + turn + (0 if sd > 0 else np.pi); x, z = P[i] + NR[i] * sd * ((br if j else bl)[i] + 1.15 + push); u, v = np.meshgrid(np.linspace(-L / 2 - .5, L / 2 + .5, 60), np.linspace(-.35, 6.5, 24)); e, k, d = depth(x + np.sin(yaw) * u + np.cos(yaw) * v, z - np.cos(yaw) * u + np.sin(yaw) * v); m = e.argmax(); E.append((e[m], k[m], d[m]))
report('stands', len(E), *[np.array(v) for v in zip(*E)])
if os.path.exists(A + 'vines.bin'):
    raw = open(A + 'vines.bin', 'rb').read(); Q = []; H = []
    for i, j, o, m, *_ in json.load(open(A + 'vines.json'))['tiles']: Q.append(np.frombuffer(raw, '<u2', m * 4, o).reshape(-1, 4) / 128 + [i * 256 - 2112, j * 256 - 2624] * 2); H.append(np.frombuffer(raw, np.uint8, m * 4, o + m * 12).reshape(-1, 4)[:, 3] / 100)
    Q, H = np.concatenate(Q), np.concatenate(H); e, k, d = most([depth(*(Q[:, :2] * (1 - t) + Q[:, 2:] * t).T) for t in (0, .25, .5, .75, 1)]); e = e + H; e[[any(a <= i <= b for a, b in TUN) for i in k]] = -99.; report('rows of vines and hedges', len(Q), e, k, d)
print('nothing stands on the road' if not bad else f'{bad} things stand on the road'); sys.exit(bad > 0)
