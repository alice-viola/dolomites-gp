"""Where the road runs through open country: no house close to the edge. There it gets a low guard rail and a grass edge instead of the high barrier and the pavement of the towns -> "rural": [side, from, to] in assets/garda/track.json. Run after city.py."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import grid; from grid import D; from scipy import ndimage as nd
T = np.load(D + 'track.npz'); P, N = T['p'], T['nr']; n = len(P); f = 'assets/garda/track.json'; J = json.load(open(f)); ST = grid.arr('standing', np.uint8, .5); out = []; tot = [0, 0]
for sd, b in ((0, -T['bl']), (1, T['br'])):
    near = np.zeros(n, bool)
    for d in np.arange(1, 13, .5): q = P + N * (b + (d if sd else -d))[:, None]; i, j = ((q[:, 1] - grid.Z0) * 2).astype(int), ((q[:, 0] - grid.X0) * 2).astype(int); near |= np.asarray(ST[i, j]) > 0
    town = nd.binary_dilation(near, iterations=12)
    for a, c, k in J['structures']: town[max(0, a - 6):c + 6] = True
    l, m = nd.label(~town)
    for k, s in enumerate(nd.find_objects(l)):
        a, c = s[0].start, s[0].stop
        if c - a >= 90: out.append([sd, a, c]); tot[sd] += c - a
J['rural'] = out
# where a driver would see the lake if rail and trees were not there: eye of the front wing camera, 9 directions ahead to the right, ground and houses in the way -> "view": [from, to] on the right side
G = grid.arr('gs', np.float32, 1., 1); LK = grid.arr('lake', np.uint8, 1., 1); t = np.gradient(P, axis=0); t /= np.hypot(*t.T)[:, None]; o = np.r_[np.arange(1, 14, .5), np.arange(14, 60, 1.), np.arange(60, 420, 4.)]; see = np.zeros(n, int); st = np.zeros(n, int)
for a, c, k in J['structures']: st[a:c] = 1 if k == 'bridge' else 2
for w in np.radians(np.arange(18, 83, 8)):
    d = N * np.sin(w) + t * np.cos(w); r = T['br'][:, None] / np.sin(w) + o; q = P[:, None] + d[:, None] * r[..., None] - [grid.X0, grid.Z0]; i, j = np.clip(q[..., 1].astype(int), 0, grid.NZ - 1), np.clip(q[..., 0].astype(int), 0, grid.NX - 1); lake = np.asarray(LK[i, j]) > 0; h = np.asarray(G[i, j]) + 7. * (np.asarray(ST[(q[..., 1] * 2).astype(int).clip(0, ST.shape[0] - 1), (q[..., 0] * 2).astype(int).clip(0, ST.shape[1] - 1)]) > 0)
    a = np.degrees(np.arctan2(np.where(lake, -9., h) - (T['y'] + .69)[:, None], r)); first = np.where(lake.any(1), lake.argmax(1), len(o)); a[np.arange(len(o))[None] >= first[:, None]] = -90; see += lake.any(1) & (a.max(1) < -.9)
v = (see >= 2) & (st < 2)
for a, c in J['windows']: v[a:c] = True
v[:J['start'] - 60] = v[J['finish'] + 60:] = False; f_ = v.copy()
for k in range(1, 31): f_[k:] |= v[:-k] # the rail that is in the way stands ahead
f_ = nd.binary_closing(np.pad(f_, 40), iterations=20)[40:-40]; hard = st == 2
for a, c in J['windows']: hard[a:c] = False
f_ &= ~hard; l, m = nd.label(f_); J['view'] = [[int(s[0].start), int(s[0].stop)] for s in nd.find_objects(l) if s[0].stop - s[0].start >= 10]; print('lake side with a low rail:', len(J['view']), 'stretches,', sum(b - a for a, b in J['view']), 'm', J['view'])
json.dump(J, open(f, 'w'), separators=(',', ':')); print(len(out), 'stretches, metres left and right', tot)
