"""Places for the holograms and the air traffic of the rainy night: python3 tools/polsa/holo.py prints SHOW and LANES for js/world/neon.js. A hologram stands ahead of the driver, above ground, trees and roofs, seen from as much of the road as possible."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/polsa']; import grid
t = json.load(open('assets/polsa/track.json')); n = t['n']; T = np.fromfile('assets/polsa/track.bin', '<f4').reshape(-1, 12)[:n].astype(float); X, Y, Z, W = T[:, :4].T
DS = grid.arr('dsm', np.uint32, .5); M = np.load(grid.D + 'mid.npz')['h']; MX, MZ = -22528, 16384
def top(x, z): # height of the highest thing there
    i, j = ((z - grid.Z0) * 2).astype(int), ((x - grid.X0) * 2).astype(int); i, j = np.clip(i, 0, DS.shape[0] - 1), np.clip(j, 0, DS.shape[1] - 1); h = np.asarray(DS[i, j]).astype(float) / 100 - grid.Y0
    return np.where(h < -140, M[((z - MZ) / 8).astype(int), ((x - MX) / 8).astype(int)] + 15, h)
DIR = np.stack([np.sin(W), -np.cos(W)], 1); C = []
for s in range(160, 15700, 30):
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
for want in ((0, 1700), (1700, 3400), (3400, 5200), (5200, 6900), (6900, 8600), (8600, 10400), (10400, 12300), (12300, 14200), (14200, 15700)):
    c = next(c for c in C if want[0] <= c[1] < want[1] and all(np.hypot(c[2] - o[2], c[4] - o[4]) > 350 for o in out)); out.append(c)
K = [('apple', 6, 5, 1, .35), ('eagle', 4, 6, 1.7, .30), ('trident', 1, 2, 1, .35), ('cup', 0, 4, 1, .35), ('fish', 1, 3, .95, .35), ('atom', 5, 1, 1, .40), ('planet', 4, 3, 1, .25), ('gelato', 2, 4, 1, .35), ('mountain', 3, 1, 1.1, .22)]
for c, k in zip(out, K): print(f'{k[0]:9s} s {c[1]:5d} seen {c[0]:.1f}  over the road {c[3] - Y[c[1]]:.0f} m')
print('SHOW', ', '.join(f"['{k[0]}', {c[2]:.0f}, {c[3] + (3 if k[0] in ('eagle', 'mountain') else 0):.0f}, {c[4]:.0f}, {k[1]}, {k[2]}, {k[3]:g}, {k[4]:g}]".replace('0.', '.') for c, k in zip(out, K)))
L = []
for x0, z0, x1, z1, up in ((-8500, 25600, -8300, 30200, 95), (-8900, 30200, -9100, 25600, 150), (-7800, 27400, -12600, 27900, 120), (-10200, 26500, -11500, 31500, 90), (-12200, 31800, -10900, 26400, 130), (-9000, 29200, -14600, 28700, 100), (-14300, 27600, -13500, 32000, 85), (-12900, 32000, -13900, 27800, 120), (-15000, 30300, -10500, 30600, 110)):
    f = np.linspace(0, 1, 400); h = M[((z0 + (z1 - z0) * f - MZ) / 8).astype(int), ((x0 + (x1 - x0) * f - MX) / 8).astype(int)]; b = (h.max() - h.min()); a0, a1 = h[:40].max(), h[-40:].max(); u = (h - (a0 + (a1 - a0) * f)).max(); L.append(f'[{x0}, {a0 + u + up:.0f}, {z0}, {x1}, {a1 + u + up:.0f}, {z1}]')
print('LANES', ', '.join(L))
