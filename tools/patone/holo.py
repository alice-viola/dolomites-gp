"""Places for the holograms and the air traffic of the rainy night: python3 tools/patone/holo.py prints SHOW and LANES for js/world/neon.js. A hologram stands ahead of the driver, above ground, trees and roofs, seen from as much of the road as possible."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/patone']; import grid
t = json.load(open('assets/patone/track.json')); n = t['n']; T = np.fromfile('assets/patone/track.bin', '<f4').reshape(-1, 12)[:n].astype(float); X, Y, Z, W = T[:, :4].T
DS = grid.arr('dsm', np.uint32, .5); M = np.load(grid.D + 'mid.npz')['h']; MX, MZ = -20480, 6144
def top(x, z): # height of the highest thing there
    i, j = ((z - grid.Z0) * 2).astype(int), ((x - grid.X0) * 2).astype(int); i, j = np.clip(i, 0, DS.shape[0] - 1), np.clip(j, 0, DS.shape[1] - 1); h = np.asarray(DS[i, j]).astype(float) / 100 - grid.Y0
    return np.where(h < -125, M[((z - MZ) / 8).astype(int), ((x - MX) / 8).astype(int)] + 15, h)
DIR = np.stack([np.sin(W), -np.cos(W)], 1); C = []
for s in range(90, 5840, 20):
    for off in (-22, -14, -7, 0, 7, 14, 22):
        for D in (70, 100, 140):
            a = W[s] + np.radians(off); x, z = X[s] + np.sin(a) * D, Z[s] - np.cos(a) * D; g = np.mgrid[-9:9.1:1.5, -9:9.1:1.5].reshape(2, -1); h = top(x + g[0], z + g[1]).max(); y = max(h + 9, Y[s] + 9)
            near = np.hypot(X - x, Z - z); k = near.argmin()
            if near[k] < 13 and y < Y[k] + 17 or y > Y[s] + D * .34: continue
            v = 0
            for q in range(s - 210, s + 41, 10):
                if q < 0: continue
                dx, dz, dy = x - X[q], z - Z[q], y - Y[q] - 1.4; d = np.hypot(dx, dz)
                if d < 28 or (dx * DIR[q, 0] + dz * DIR[q, 1]) / d < .87 or dy / d > .42: continue
                f = np.linspace(.03, .95, 60); v += (top(X[q] + dx * f, Z[q] + dz * f) < Y[q] + 1.4 + dy * f).all() * min(1, 90 / d)
            C.append((v, s, x, y, z))
C.sort(reverse=True); out = []
for want in ((90, 730), (730, 1370), (1370, 2010), (2010, 2650), (2650, 3290), (3290, 3930), (3930, 4570), (4570, 5210), (5210, 5850)):
    c = next(c for c in C if want[0] <= c[1] < want[1] and all(np.hypot(c[2] - o[2], c[4] - o[4]) > 260 for o in out)); out.append(c)
K = [('apple', 6, 5, 1, .35), ('eagle', 4, 6, 1.7, .30), ('trident', 1, 2, 1, .35), ('cup', 0, 4, 1, .35), ('fish', 1, 3, .95, .35), ('atom', 5, 1, 1, .40), ('planet', 4, 3, 1, .25), ('gelato', 2, 4, 1, .35), ('mountain', 3, 1, 1.1, .22)]
for c, k in zip(out, K): print(f'{k[0]:9s} s {c[1]:5d} seen {c[0]:.1f}  over the road {c[3] - Y[c[1]]:.0f} m')
print('SHOW', ', '.join(f"['{k[0]}', {c[2]:.0f}, {c[3] + (3 if k[0] in ('eagle', 'mountain') else 0):.0f}, {c[4]:.0f}, {k[1]}, {k[2]}, {k[3]:g}, {k[4]:g}]".replace('0.', '.') for c, k in zip(out, K)))
L = []
for x0, z0, x1, z1, up in ((-7240, 21470, -8640, 15470, 95), (-9240, 15570, -7640, 21370, 120), (-5940, 19970, -11140, 19470, 120), (-6340, 18470, -11340, 18970, 90), (-10640, 15370, -9540, 20970, 130), (-6240, 17370, -11540, 17670, 100), (-8040, 21570, -7840, 15270, 85), (-11440, 16370, -6440, 16770, 120), (-10340, 20370, -6240, 20770, 110)):
    f = np.linspace(0, 1, 400); h = M[((z0 + (z1 - z0) * f - MZ) / 8).astype(int), ((x0 + (x1 - x0) * f - MX) / 8).astype(int)]; b = (h.max() - h.min()); a0, a1 = h[:40].max(), h[-40:].max(); u = (h - (a0 + (a1 - a0) * f)).max(); L.append(f'[{x0}, {a0 + u + up:.0f}, {z0}, {x1}, {a1 + u + up:.0f}, {z1}]')
print('LANES', ', '.join(L))
