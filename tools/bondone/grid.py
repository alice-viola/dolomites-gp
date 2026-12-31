"""One grid for the slope from Trento to Monte Bondone, in the metres of the lap (x east, z south). Big arrays are sparse files: only the strip along the road is ever written.
Cell (i, j) of an array with cell size c covers x = X0 + j c, z = Z0 + i c. Blocks of 512 m along the road are the unit of the ground pictures and of the light map."""
import numpy as np, os, json
X0, Z0, NX, NZ, BLK = -7168, -4096, 6144, 8192, 512; BX, BZ = NX // BLK, NZ // BLK; D = 'data/bondone/'; Y0 = 190.
TOWN = [(0, 420), (3440, 3990), (8650, 9100), (12960, 13430), (14570, 14870), (17380, 18125)] # metres of the race: junction at Montevideo, Sardagna, Candriai, Vaneze, Norge, Vason
def arr(name, dtype=np.float32, c=1., node=0, new=False, ch=None):
    f = D + name + '.dat'; sh = (int(NZ / c) + node, int(NX / c) + node) + ((ch,) if ch else ())
    if new and os.path.exists(f): os.remove(f)
    return np.memmap(f, dtype, 'r+' if os.path.exists(f) else 'w+', shape=sh)
def cell(x, z, c=1.): return ((np.asarray(z) - Z0) / c).astype(np.int64), ((np.asarray(x) - X0) / c).astype(np.int64)
def photo(a, b): return f"raw/bondone/ortho/n_{Z0 // BLK + a}_{X0 // BLK + b}.jpg" # near photos are named by absolute block
def sample(A, x, z, c=1., node=0):
    """bilinear; node=1: values sit on the grid corners, else in the middle of the cells"""
    u = (np.asarray(x) - X0) / c - (0 if node else .5); v = (np.asarray(z) - Z0) / c - (0 if node else .5); j = np.clip(np.floor(u).astype(np.int64), 0, A.shape[1] - 2); i = np.clip(np.floor(v).astype(np.int64), 0, A.shape[0] - 2); a = np.clip(u - j, 0, 1); b = np.clip(v - i, 0, 1)
    if A.ndim == 3: a, b = a[..., None], b[..., None]
    f = lambda i, j: np.asarray(A[i, j], np.float32); return (f(i, j) * (1 - a) + f(i, j + 1) * a) * (1 - b) + (f(i + 1, j) * (1 - a) + f(i + 1, j + 1) * a) * b
def blocks(P, R=300.):
    """blocks that come closer than R to the line P"""
    S = set()
    for x, z in P[::8]:
        for a in np.arange(int((x - R - X0) // BLK), int((x + R - X0) // BLK) + 1):
            for b in np.arange(int((z - R - Z0) // BLK), int((z + R - Z0) // BLK) + 1):
                bx, bz = X0 + a * BLK, Z0 + b * BLK; dx = max(bx - x, 0, x - bx - BLK); dz = max(bz - z, 0, z - bz - BLK)
                if dx * dx + dz * dz < R * R and 0 <= a < BX and 0 <= b < BZ: S.add((int(b), int(a)))
    return sorted(S)
def windows(P, size, R, pad):
    """squares of `size` m that touch the strip of half width R: (x0, z0, x1, z1) of the inside, and the same with the margin"""
    S = sorted({(int((z + b - Z0) // size), int((x + a - X0) // size)) for x, z in P[::8] for a in (-R, 0, R) for b in (-R, 0, R)})
    for i, j in S: x, z = X0 + j * size, Z0 + i * size; yield (x, z, x + size, z + size), (max(X0, x - pad), max(Z0, z - pad), min(X0 + NX, x + size + pad), min(Z0 + NZ, z + size + pad))
