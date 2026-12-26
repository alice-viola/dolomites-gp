# OpenStreetMap data along the road Rovereto - Trento -> raw/rovereto/{roads,houses,land}.json. Six boxes that follow the valley; the boxes come from the three road lines of a route planner.
import json, sys, subprocess, os, numpy as np; sys.path.insert(0, 'tools'); from geo import ll2xz; from far import xz2ll
P = np.concatenate([np.array(json.load(open(f'raw/rovereto/r{n}.json'))['routes'][0]['geometry']['coordinates']) for n in 'ABC']); x, z = ll2xz(P[:, 1], P[:, 0]); M = 900; box = []
for a in range(-1200, 18400, 1650):
    k = (z > a - 500) & (z < a + 2150)
    if not k.any(): continue
    la, lo = xz2ll(np.array([x[k].min() - M, x[k].max() + M]), np.array([a + 1650 + (500 if a > 16500 else 0), a - (500 if a < 0 else 0)])); box.append(f'({la[0]:.5f},{lo[0]:.5f},{la[1]:.5f},{lo[1]:.5f})')
Q = dict(roads=['way[highway]', 'way[railway]'], houses=['way[building]', 'way["building:part"]', 'relation[building]'], land=['way[landuse]', 'relation[landuse]', 'way[natural]', 'relation[natural]', 'way[leisure]', 'way[waterway]', 'way[barrier]', 'way[man_made]', 'way[historic]', 'relation[historic]', 'way[power]', 'node[power]', 'node[natural=tree]', 'node[highway]', 'node[barrier]', 'node[amenity]', 'node[historic]', 'node[man_made]', 'node[tourism]', 'node[place]', 'node[railway]', 'way[amenity]', 'relation[waterway]', 'node[shop]'])
for name, sel in Q.items():
    f = f'raw/rovereto/{name}.json'
    if os.path.exists(f) and os.path.getsize(f) > 10000: print(name, 'is there'); continue
    q = '[out:json][timeout:180];(' + ''.join(s + b + ';' for s in sel for b in box) + ');out geom;'
    r = subprocess.run(['curl', '-sS', '-A', 'game-map-builder/1.0', '--fail-with-body', '-m', '240', '--data-urlencode', 'data=' + q, 'https://overpass-api.de/api/interpreter', '-o', f]); print(name, 'rc', r.returncode, os.path.getsize(f) // 1000, 'kB', flush=True)
