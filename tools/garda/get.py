"""Everything the Gardesana race needs from outside -> raw/garda: height tiles (ground, first surface), aerial photos, OpenStreetMap houses and land. python3 tools/garda/get.py lidar|photo|osm"""
import sys, os, json, subprocess, time, numpy as np; sys.path[:0] = ['tools']; import stem, ortho
from geo import E0, N0, ll2xz
R = np.load('raw/garda/route.npz'); P = R['p']
if sys.argv[1] == 'lidar':
    Q = P[::10]; r = 300; need = {(int((E0 + x + a) // 500 * 500), int((N0 - z + b) // 500 * 500)) for x, z in Q for a in (-r, 0, r) for b in (-r, 0, r)}; bb = [min(a for a, _ in need), min(b for _, b in need), max(a for a, _ in need) + 500, max(b for _, b in need) + 500]
    for k in sys.argv[2:]:
        o = subprocess.run(['curl', '-sS', '--fail', '-A', 'game-map-builder/1.0', '-m', '120', '-G', 'https://siat.provincia.tn.it/geoserver/stem/ows', '-d', f'service=WFS&version=1.0.0&request=GetFeature&typeName=stem:inqlid2014_{k}_asc&outputFormat=application/json&bbox={",".join(map(str, bb))}'], capture_output=True, check=True).stdout
        idx = {(p['x_min'], p['y_min']): p['location'] for p in (x['properties'] for x in json.loads(o)['features'])}; L = sorted(t for t in need if t in idx); print(k, 'needed', len(need), 'offered', len(L), flush=True)
        for i in range(0, len(L), 24):
            f = f'raw/garda/lidar/{k}{i // 24 + 1}.zip'
            if os.path.exists(f) and os.path.getsize(f) > 1000: continue
            for a in range(5):
                try:
                    if stem.fetch([idx[t] for t in L[i:i + 24]], f): break
                except subprocess.CalledProcessError as e: print(k, i, 'again', e.returncode, (e.stderr or b'')[-160:], flush=True)
                time.sleep(8 * (a + 1))
if sys.argv[1] == 'photo':
    near = sorted({(int((z + b) // 512), int((x + a) // 512)) for x, z in P[::20] for a in (-330, -165, 0, 165, 330) for b in (-330, -165, 0, 165, 330)}); mid = sorted({(int((z + b) // 2048), int((x + a) // 2048)) for x, z in P[::40] for a in (-1700, 0, 1700) for b in (-1700, 0, 1700)})
    J = [(ortho.url(b * 512, a * 512, 512, 768), f'raw/garda/ortho/n_{a}_{b}.jpg') for a, b in near] + [(ortho.url(b * 2048, a * 2048, 2048, 1024), f'raw/garda/ortho/m_{a}_{b}.jpg') for a, b in mid]
    print(len(near), 'near', len(mid), 'mid', flush=True); ortho.fetch(J); print('MB', sum(os.path.getsize(f) for _, f in J if os.path.exists(f)) / 1e6, 'missing', sum(not os.path.exists(f) or os.path.getsize(f) < 1500 for _, f in J))
if sys.argv[1] == 'osm':
    B = '(45.8330,10.8170,45.8990,10.8900)'; Q = dict(houses=['way[building]', 'way["building:part"]', 'relation[building]'], land=['way[landuse]', 'relation[landuse]', 'way[natural]', 'relation[natural][natural!=water]', 'way[leisure]', 'way[waterway]', 'way[barrier]', 'way[man_made]', 'node[natural=tree]', 'node[highway]', 'node[amenity]', 'node[tourism]', 'way[amenity]', 'node[place]'], roads=['way[highway]'])
    for name, sel in Q.items():
        f = f'raw/garda/{name}.json'
        if os.path.exists(f) and os.path.getsize(f) > 10000: continue
        q = '[out:json][timeout:180];(' + ''.join(s + B + ';' for s in sel) + ');out geom;'; r = subprocess.run(['curl', '-sS', '-A', 'game-map-builder/1.0', '--fail-with-body', '-m', '240', '--data-urlencode', 'data=' + q, 'https://overpass-api.de/api/interpreter', '-o', f]); print(name, 'rc', r.returncode, os.path.getsize(f) // 1000, 'kB', flush=True); time.sleep(3)
