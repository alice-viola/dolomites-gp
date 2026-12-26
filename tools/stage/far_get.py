"""Mountains round the valley: elevation (Mapterhorn) and satellite colours (Sentinel-2 cloudless 2016, EOX), only the tiles that the lap does not have -> raw/rovereto/far"""
import sys, os, math, subprocess, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; from far import xz2ll
P = np.load('data/rovereto/centerline.npz')['p']; O = 'raw/rovereto/far/'
def tile(lat, lon, z): n = 2 ** z; return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
def strip(r, z): return {tile(*map(float, xz2ll(np.array(x + a), np.array(y + b))), z) for x, y in P[::200] for a in np.linspace(-r, r, 5) for b in np.linspace(-r, r, 5)}
def box(x0, z0, x1, z1, z): c = [tile(*map(float, xz2ll(np.array(float(x)), np.array(float(y)))), z) for x in (x0, x1) for y in (z0, z1)]; return {(a, b) for a in range(min(q[0] for q in c), max(q[0] for q in c) + 1) for b in range(min(q[1] for q in c), max(q[1] for q in c) + 1)}
M = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'; E = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'
J = [('dem', 13, strip(3500, 13), M, 'webp'), ('dem', 12, box(-15400, -4000, 9600, 21200, 12), M, 'webp'), ('dem', 10, box(-37000, -25500, 31000, 42500, 10), M, 'webp'), ('s2', 13, box(-15400, -4000, 9600, 21200, 13), E, 'jpg'), ('s2', 11, box(-37000, -25500, 31000, 42500, 11), E, 'jpg')]; cfg = []; n = 0
for k, z, T, u, ext in J:
    os.makedirs(O + k, exist_ok=True)
    for x, y in sorted(T):
        f = f'{O}{k}/{z}_{x}_{y}.{ext}'; old = f'raw/far/{k}/{z}_{x}_{y}.{ext}'; n += 1
        if os.path.exists(f): continue
        if os.path.exists(old): os.symlink(os.path.abspath(old), f)
        else: cfg.append(f'url = "{u.format(x=x, y=y, z=z)}"\noutput = "{f}"')
    print(k, z, len(T))
print(n, 'tiles,', len(cfg), 'to load')
if cfg: subprocess.run(['curl', '-sS', '--parallel', '--parallel-max', '6', '--retry', '3', '-m', '300', '-K', '-'], input='\n'.join(cfg).encode())
F = [os.path.join(d, f) for d, _, fs in os.walk(O) for f in fs if not os.path.islink(os.path.join(d, f))]; print('new MB', round(sum(map(os.path.getsize, F)) / 1e6, 1), 'empty', sum(os.path.getsize(f) < 200 for f in F))
