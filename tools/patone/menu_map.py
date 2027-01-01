"""Prints the road of this race and its places for js/game/menu.js, in the units of assets/menu/map.svg, which already shows Rovereto and Isera: python3 tools/patone/menu_map.py"""
import json, math, numpy as np; X0, Z0, S = -26500, -3400, .03 # the same numbers as in tools/menu_map.py
def dp(p, e):
    """leaves out points that change the line by less than e"""
    if len(p) < 3: return p
    a, b = p[0], p[-1]; L = math.dist(a, b) or 1e-9; d = [abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / L if a != b else math.dist(a, q) for q in p[1:-1]]; m = max(range(len(d)), key=d.__getitem__)
    return dp(p[:m + 2], e)[:-1] + dp(p[m + 1:], e) if d[m] > e else [a, b]
j = json.load(open('assets/patone/track.json')); a = np.fromfile('assets/patone/track.bin', '<f4').reshape(-1, 12)[:j['n']].astype(float); p = [((x - X0) * S, (z - Z0) * S) for x, z in zip(a[:, 0] + a[:, 10], a[:, 2] + a[:, 11])]
print('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in dp(p[::6] + [p[-1]], .25))); print({s: tuple(round(float(v), 1) for v in p[s]) for s in (98, 5620)})
