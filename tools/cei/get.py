"""Everything the climb from Villa Lagarina to the Lago di Cei needs from outside -> raw/cei: height tiles (ground, first surface), aerial photos, OpenStreetMap houses and land, mountains round it. python3 tools/cei/get.py osm, then route.py, then get.py lidar dtm dsmf | photo | far"""
import sys, os, json, shutil, subprocess, time, math, numpy as np; sys.path[:0] = ['tools']; import stem, ortho
from geo import E0, N0, ll2xz
P = np.load('raw/cei/route.npz')['p'] if os.path.exists('raw/cei/route.npz') else None; UA = 'game-map-builder/1.0'
if sys.argv[1] == 'lidar':
    r = 300; need = {(int((E0 + x + a) // 500 * 500), int((N0 - z + b) // 500 * 500)) for x, z in P[::10] for a in (-r, 0, r) for b in (-r, 0, r)}; bb = [min(a for a, _ in need), min(b for _, b in need), max(a for a, _ in need) + 500, max(b for _, b in need) + 500]; os.makedirs('raw/cei/lidar', exist_ok=True)
    for k in sys.argv[2:]:
        o = subprocess.run(['curl', '-sS', '--fail', '-A', UA, '-m', '120', '-G', 'https://siat.provincia.tn.it/geoserver/stem/ows', '-d', f'service=WFS&version=1.0.0&request=GetFeature&typeName=stem:inqlid2014_{k}_asc&outputFormat=application/json&bbox={",".join(map(str, bb))}'], capture_output=True, check=True).stdout
        idx = {(p['x_min'], p['y_min']): p['location'] for p in (x['properties'] for x in json.loads(o)['features'])}; L = sorted(t for t in need if t in idx); print(k, 'needed', len(need), 'offered', len(L), flush=True)
        for i in range(0, len(L), 24):
            f = f'raw/cei/lidar/{k}{i // 24 + 1}.zip'
            if os.path.exists(f) and os.path.getsize(f) > 1000: continue
            for a in range(5):
                try:
                    if stem.fetch([idx[t] for t in L[i:i + 24]], f): break
                except subprocess.CalledProcessError as e: print(k, i, 'again', e.returncode, (e.stderr or b'')[-160:], flush=True)
                time.sleep(8 * (a + 1))
if sys.argv[1] == 'photo':
    near = sorted({(int((z + b) // 512), int((x + a) // 512)) for x, z in P[::20] for a in (-330, -165, 0, 165, 330) for b in (-330, -165, 0, 165, 330)}); mid = sorted({(int((z + b) // 2048), int((x + a) // 2048)) for x, z in P[::40] for a in (-1700, 0, 1700) for b in (-1700, 0, 1700)})
    J = [(ortho.url(b * 512, a * 512, 512, 768), f'raw/cei/ortho/n_{a}_{b}.jpg') for a, b in near] + [(ortho.url(b * 2048, a * 2048, 2048, 1024), f'raw/cei/ortho/m_{a}_{b}.jpg') for a, b in mid]
    print(len(near), 'near', len(mid), 'mid', flush=True); ortho.fetch(J); print('MB', sum(os.path.getsize(f) for _, f in J if os.path.exists(f)) / 1e6, 'missing', sum(not os.path.exists(f) or os.path.getsize(f) < 1500 for _, f in J))
if sys.argv[1] == 'osm':
    B = '(45.8930,10.9760,45.9800,11.0620)'; Q = dict(houses=['way[building]', 'way["building:part"]', 'relation[building]'], land=['way[landuse]', 'relation[landuse]', 'way[natural]', 'relation[natural]', 'way[leisure]', 'way[waterway]', 'relation[waterway]', 'way[barrier]', 'way[man_made]', 'way[aerialway]', 'way[piste:type]'.replace('piste:type', '"piste:type"'), 'node[natural=tree]', 'node[highway]', 'node[amenity]', 'node[tourism]', 'way[amenity]', 'node[place]'], roads=['way[highway]', 'way[railway]'])
    for name, sel in Q.items():
        f = f'raw/cei/{name}.json'
        if os.path.exists(f) and os.path.getsize(f) > 10000: continue
        for a in range(4):
            q = '[out:json][timeout:180];(' + ''.join(s + B + ';' for s in sel) + ');out geom;'; r = subprocess.run(['curl', '-sS', '-A', UA, '--fail-with-body', '-m', '240', '--data-urlencode', 'data=' + q, 'https://overpass-api.de/api/interpreter', '-o', f]); print(name, 'rc', r.returncode, os.path.getsize(f) // 1000, 'kB', flush=True)
            if r.returncode == 0: break
            time.sleep(20 * (a + 1))
if sys.argv[1] == 'far': # Mapterhorn heights and Sentinel-2 cloudless 2016
    from far import xz2ll; n14 = {}; tile = lambda lat, lon, z: (int((lon + 180) / 360 * 2 ** z), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z)); M = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'; S = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'; J = []; cx, cz = (P.min(0) + P.max(0)) / 2; print('centre', cx, cz)
    def add(z, pts, src, d, ext):
        T = {tile(*map(float, xz2ll(x, y)), z) for x, y in pts}; x0, y0 = [min(t[k] for t in T) for k in (0, 1)]; x1, y1 = [max(t[k] for t in T) for k in (0, 1)]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1): J.append((src.format(z=z, x=x, y=y), f'raw/cei/far/{d}/{z}_{x}_{y}.{ext}'))
    sq = lambda r: [(cx + a, cz + b) for a in np.linspace(-r, r, 9) for b in np.linspace(-r, r, 9)]
    add(14, [(x + a, z + b) for x, z in P[::50] for a in (-1500, 0, 1500) for b in (-1500, 0, 1500)], M, 'dem', 'webp'); add(13, sq(6500), M, 'dem', 'webp'); add(12, sq(14500), M, 'dem', 'webp'); add(10, sq(36500), M, 'dem', 'webp'); add(14, [(x + a, z + b) for x, z in P[::50] for a in (-1500, 0, 1500) for b in (-1500, 0, 1500)], S, 's2', 'jpg'); add(12, sq(14500), S, 's2', 'jpg'); add(11, sq(36500), S, 's2', 'jpg')
    for _, f in J: # the climb to Patone begins 4 km away and has many of the same tiles
        o = f.replace('raw/cei', 'raw/patone')
        if not os.path.exists(f) and os.path.exists(o): os.makedirs(os.path.dirname(f), exist_ok=True); shutil.copy(o, f)
    print(len(J), 'tiles', flush=True); J = [j for j in J if not (os.path.exists(j[1]) and os.path.getsize(j[1]) > 200)]; p = subprocess.run(['curl', '-sS', '--fail', '--create-dirs', '--parallel', '--parallel-max', '6', '--retry', '4', '-A', UA, '-m', '900', '-K', '-'], input='\n'.join(f'url = "{u}"\noutput = "{f}"' for u, f in J).encode()); print('rc', p.returncode, 'missing', [f for _, f in J if not os.path.exists(f)][:20])
