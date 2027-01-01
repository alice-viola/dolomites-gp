"""The map of the free drive page: python3 tools/menu_map.py  ->  assets/menu/map.svg, and prints the size, the roads of the races and the places for js/game/menu.js"""
import sys, os, json, gzip, math, numpy as np; sys.path.insert(0, 'tools'); from geo import ll2xz
X0, Z0, X1, Z1 = -26500, -3400, 6500, 37400; S = .03; W, H = round((X1 - X0) * S), round((Z1 - Z0) * S) # part of the land in local metres, and map units per metre
def line(g): g = [q for q in g if q]; x, z = ll2xz(np.array([q['lat'] for q in g]), np.array([q['lon'] for q in g])); return [((a - X0) * S, (b - Z0) * S) for a, b in zip(x.tolist(), z.tolist())]
def dp(p, e):
    """leaves out points that change the line by less than e"""
    if len(p) < 3: return p
    a, b = p[0], p[-1]; L = math.dist(a, b) or 1e-9; d = [abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / L if a != b else math.dist(a, q) for q in p[1:-1]]; m = max(range(len(d)), key=d.__getitem__)
    return dp(p[:m + 2], e)[:-1] + dp(p[m + 1:], e) if d[m] > e else [a, b]
path = lambda p: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in p)
on = lambda p: any(0 <= x <= W and 0 <= y <= H for x, y in p)
roads = {'big': [], 'mid': [], 'small': []}; seen = set(); K = {'motorway': 'big', 'trunk': 'big', 'primary': 'big', 'secondary': 'mid', 'tertiary': 'mid', 'unclassified': 'small', 'residential': 'small'}
for f in ('raw/roads.json', 'raw/rovereto/roads.json', 'raw/garda/roads.json', 'raw/polsa/roads.json', 'raw/polsa/roads2.json', 'raw/bondone/roads.json', 'raw/stua/roads.json', 'raw/stua/south.json', 'raw/patone/roads.json', 'raw/cei/roads.json'):
    el = json.load(open(f))['elements']; N = {e['id']: e for e in el if e.get('type') == 'node'}
    for e in el:
        h = e.get('tags', {}).get('highway')
        if e.get('type') != 'way' or h not in K or e['id'] in seen: continue
        p = line(e['geometry'] if 'geometry' in e else [N[n] for n in e['nodes'] if n in N])
        if len(p) < 2: continue
        seen.add(e['id'])
        if sum(math.dist(a, b) for a, b in zip(p, p[1:])) >= 1.5 and on(p): roads[K[h]].append(path(dp(p, .35)))
r = json.load(open('raw/garda/lake.json'))['elements'][0]; segs = [line(m['geometry']) for m in r['members'] if m.get('role') == 'outer' and m.get('geometry')]; ring = segs.pop(0)
while segs:
    k = min(range(len(segs)), key=lambda i: min(math.dist(ring[-1], segs[i][0]), math.dist(ring[-1], segs[i][-1]))); s = segs.pop(k); ring += s if math.dist(ring[-1], s[0]) <= math.dist(ring[-1], s[-1]) else s[::-1]
lake = path(dp(ring[:len(ring) // 2], .3)[:-1] + dp(ring[len(ring) // 2:], .3)) + 'Z'
riv = []
for f in ('raw/rovereto/land.json', 'raw/polsa/land.json'):
    for e in json.load(open(f))['elements']:
        if e.get('type') == 'way' and e.get('tags', {}).get('waterway') == 'river' and 'geometry' in e and e['id'] not in seen: seen.add(e['id']); p = line(e['geometry']); on(p) and riv.append(path(dp(p, .35)))
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="{lake}" fill="#2b2d31" stroke="#565a62" stroke-width="1"/><path d="{"".join(riv)}" stroke="#565a62" stroke-width="2.4"/><path d="{"".join(roads["small"])}" stroke="#323335" stroke-width=".7"/><path d="{"".join(roads["mid"])}" stroke="#58595c" stroke-width="1.1"/><path d="{"".join(roads["big"])}" stroke="#959699" stroke-width="1.6"/></svg>'
open('assets/menu/map.svg', 'w').write(svg); print(W, 'x', H, len(svg) // 1024, 'KB')
AT = {'lap': (40, 4560), 'rovereto': (15400, 10520, 7180, 143), 'garda': (9220, 5640, 1500), 'polsa': (190, 2700, 6200, 6400, 7885, 8100, 10800, 14700, 15300, 15600), 'bondone': (262, 3500, 8700, 12960, 17400), 'stua': (262, 4560, 11500), 'patone': (98, 5620), 'cei': (170, 11800)}
for d, n in (('assets', 'lap'), ('assets/rovereto', 'rovereto'), ('assets/garda', 'garda'), ('assets/polsa', 'polsa'), ('assets/bondone', 'bondone'), ('assets/stua', 'stua'), ('assets/patone', 'patone'), ('assets/cei', 'cei')):
    j = json.load(open(d + '/track.json')); f = d + '/track.bin'; b = open(f, 'rb').read() if os.path.exists(f) else gzip.open(f + '.gz').read(); w = len(j['fields']); a = np.frombuffer(b, '<f4').reshape(-1, w)[:j['n']].astype(float); op = j.get('open')
    p = [((x - X0) * S, (z - Z0) * S) for x, z in ((a[:, 0] + (a[:, 10] if op else 0)).tolist() and zip((a[:, 0] + (a[:, 10] if op else 0)).tolist(), (a[:, 2] + (a[:, 11] if op else 0)).tolist()))]
    print(n, path(dp(p[::6] + [p[-1]], .3)) + ('' if op else 'Z')); print('  ', {s: tuple(round(v, 1) for v in p[s]) for s in AT[n]})
