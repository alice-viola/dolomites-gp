"""Makes the map of the free drive page longer towards the south, so that Avio is on it: python3 tools/stua/menu_map.py. tools/menu_map.py draws the whole map, but it needs the source data of all races; this only adds the roads and rivers of the new strip (raw/stua/south.json) to assets/menu/map.svg, and prints the road of the race and its places for js/game/menu.js"""
import sys, os, re, json, math, subprocess, numpy as np; sys.path.insert(0, 'tools'); from geo import ll2xz
X0, Z0, X1, Z1, OLD = -26500, -3400, 6500, 37400, 32300; S = .03; W, H, H0 = round((X1 - X0) * S), round((Z1 - Z0) * S), round((OLD - Z0) * S); F = 'raw/stua/south.json' # the same numbers as in tools/menu_map.py
if not os.path.exists(F): subprocess.run(['curl', '-sS', '--fail', '-A', 'game-map-builder/1.0', '-m', '240', '--data-urlencode', 'data=[out:json][timeout:180];(way[highway~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential)$"](45.7160,10.7720,45.7800,11.2010);way[waterway=river](45.7160,10.7720,45.7800,11.2010););out geom;', 'https://overpass-api.de/api/interpreter', '-o', F], check=True)
def line(g): x, z = ll2xz(np.array([q['lat'] for q in g]), np.array([q['lon'] for q in g])); return [((a - X0) * S, (b - Z0) * S) for a, b in zip(x.tolist(), z.tolist())]
def dp(p, e):
    """leaves out points that change the line by less than e"""
    if len(p) < 3: return p
    a, b = p[0], p[-1]; L = math.dist(a, b) or 1e-9; d = [abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / L if a != b else math.dist(a, q) for q in p[1:-1]]; m = max(range(len(d)), key=d.__getitem__)
    return dp(p[:m + 2], e)[:-1] + dp(p[m + 1:], e) if d[m] > e else [a, b]
path = lambda p: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in p)
svg = open('assets/menu/map.svg').read(); parts = {'riv': '" stroke="#565a62" stroke-width="2.4"/>', 'small': '" stroke="#323335" stroke-width=".7"/>', 'mid': '" stroke="#58595c" stroke-width="1.1"/>', 'big': '" stroke="#959699" stroke-width="1.6"/>'}; K = {'motorway': 'big', 'trunk': 'big', 'primary': 'big', 'secondary': 'mid', 'tertiary': 'mid', 'unclassified': 'small', 'residential': 'small'}
if f'viewBox="0 0 {W} {H0}"' in svg:
    new = {k: [] for k in parts}; inside = lambda p, h: any(0 <= x <= W and 0 <= y <= h for x, y in p)
    for e in json.load(open(F))['elements']:
        k = 'riv' if e['tags'].get('waterway') else K[e['tags']['highway']]; p = line(e['geometry'])
        if inside(p, H0) or not inside(p, H) or sum(math.dist(a, b) for a, b in zip(p, p[1:])) < 1.5: continue # the old map has every way that touches it
        new[k].append(path(dp(p, .35)))
    for k, end in parts.items(): assert svg.count(end) == 1, k; svg = svg.replace(end, ''.join(new[k]) + end)
    svg = svg.replace(f'viewBox="0 0 {W} {H0}" width="{W * 2}" height="{H0 * 2}"', f'viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}"'); assert f'0 0 {W} {H}"' in svg; open('assets/menu/map.svg', 'w').write(svg); print('added', {k: len(v) for k, v in new.items()}, len(svg) // 1024, 'KB')
j = json.load(open('assets/stua/track.json')); a = np.fromfile('assets/stua/track.bin', '<f4').reshape(-1, 12)[:j['n']].astype(float); p = [((x - X0) * S, (z - Z0) * S) for x, z in zip(a[:, 0] + a[:, 10], a[:, 2] + a[:, 11])]
print(W, 'x', H); print(path(dp(p[::6] + [p[-1]], .3))); print({s: tuple(round(float(v), 1) for v in p[s]) for s in (262, 5200, 11500)})
