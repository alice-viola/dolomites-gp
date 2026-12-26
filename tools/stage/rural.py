"""Where the road runs through open country: no house close to the edge. There it gets a low guard rail and a grass edge instead of the high barrier and the pavement of the towns -> "rural": [side, from, to] in assets/rovereto/track.json. Run after city.py."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import grid; from grid import D; from scipy import ndimage as nd
T = np.load(D + 'track.npz'); P, N = T['p'], T['nr']; n = len(P); f = 'assets/rovereto/track.json'; J = json.load(open(f)); ST = grid.arr('standing', np.uint8, .5); out = []; tot = [0, 0]
for sd, b in ((0, -T['bl']), (1, T['br'])):
    near = np.zeros(n, bool)
    for d in np.arange(1, 13, .5): q = P + N * (b + (d if sd else -d))[:, None]; i, j = ((q[:, 1] - grid.Z0) * 2).astype(int), ((q[:, 0] - grid.X0) * 2).astype(int); near |= np.asarray(ST[i, j]) > 0
    town = nd.binary_dilation(near, iterations=12); town[:700] = True; town[21500:] = True
    for a, c, k in J['structures']: town[max(0, a - 6):c + 6] = True
    l, m = nd.label(~town)
    for k, s in enumerate(nd.find_objects(l)):
        a, c = s[0].start, s[0].stop
        if c - a >= 90: out.append([sd, a, c]); tot[sd] += c - a
J['rural'] = out; json.dump(J, open(f, 'w'), separators=(',', ':')); print(len(out), 'stretches, metres left and right', tot)
