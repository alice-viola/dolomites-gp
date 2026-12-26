"""Height tiles (ground, first surface, buildings) along the race line -> raw/rovereto/lidar. Only tiles that the lap does not have. At most 24 per request, as the portal allows, one request after the other (it refuses several at once)."""
import sys, os, json, re, glob, zipfile, subprocess, time, numpy as np; sys.path.insert(0, 'tools'); import stem
from geo import E0, N0
OUT = 'raw/rovereto/lidar/'; KIND = ('dtm', 'dsmf', 'dbm'); q = np.load('raw/rovereto/route.npz')['p'][::20]; R = float(sys.argv[1]) if len(sys.argv) > 1 else 420
need = {(int((E0 + x + a) // 500 * 500), int((N0 - z + b) // 500 * 500)) for x, z in q for a in (-R, -R / 2, 0, R / 2, R) for b in (-R, -R / 2, 0, R / 2, R)}
def has(k):
    s = set()
    for f in glob.glob(f'raw/lidar/{k}*.zip') + glob.glob(f'{OUT}{k}*.zip'):
        for n in zipfile.ZipFile(f).namelist():
            m = re.search(r'5h(\d{4})\D?(\d{2})(\d{4})', n) or re.search(r'5h(\d{6})(\d{4})', n)
            if m: s.add(n)
    return s
bb = [min(a for a, _ in need), min(b for _, b in need), max(a for a, _ in need) + 500, max(b for _, b in need) + 500]; idx = {}
for k in KIND:
    f = f'raw/rovereto/idx_{k}.json'
    if not os.path.exists(f): subprocess.run(['curl', '-sS', '--fail', '-m', '120', '-G', 'https://siat.provincia.tn.it/geoserver/stem/ows', '-d', f'service=WFS&version=1.0.0&request=GetFeature&typeName=stem:inqlid2014_{k}_asc&outputFormat=application/json&bbox={",".join(map(str, bb))}', '-o', f], check=True)
    idx[k] = {(p['x_min'], p['y_min']): p['location'] for p in (x['properties'] for x in json.load(open(f))['features'])}
old = {k: ' '.join(n for f in glob.glob(f'raw/lidar/{k}*.zip') for n in zipfile.ZipFile(f).namelist()) for k in KIND}
def tile(l): return os.path.basename(l).split('_')[0]
def job(k):
    L = sorted(t for t in need if t in idx[k] and tile(idx[k][t]) not in old[k]); miss = [t for t in need if t not in idx[k]]; print(k, 'needed', len(need), 'to load', len(L), 'not offered', len(miss), flush=True)
    if '--go' not in sys.argv: return
    for i in range(0, len(L), 24):
        o = f'{OUT}{k}{i // 24 + 1}.zip'
        if os.path.exists(o) and os.path.getsize(o) > 1000: continue
        for a in range(5):
            try:
                if stem.fetch([idx[k][t] for t in L[i:i + 24]], o): break
            except subprocess.CalledProcessError as e: print(k, i, 'again', e.returncode, (e.stderr or b'')[-160:], (e.stdout or b'')[:160], flush=True)
            time.sleep(8 * (a + 1))
[job(k) for k in KIND]; print('done', sum(os.path.getsize(f) for f in glob.glob(OUT + '*.zip')) // 10**6, 'MB')
