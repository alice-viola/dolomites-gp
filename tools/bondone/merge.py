"""Height tiles (0.5 m) along the climb -> data/bondone/{dtm,dsm}.dat, uint32 centimetres (16 bits end at 655 m, this road climbs to 1,650 m), 0 = no data"""
import sys, io, glob, zipfile, numpy as np; sys.path[:0] = ['tools', 'tools/bondone']; import grid; from concurrent.futures import ProcessPoolExecutor
def one(a):
    t = zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(a[0]).read(a[1]))); t = t.read(t.namelist()[0]); h = {}; pos = 0
    for _ in range(6): e = t.index(b'\n', pos); k, v = t[pos:e].split(); h[k.lower()] = float(v); pos = e + 1
    v = np.array(t[pos:].split(), np.float32).reshape(int(h[b'nrows']), int(h[b'ncols'])); return h[b'xllcenter'], h[b'yllcenter'], np.where(v < 0, 0, np.round(v * 100)).astype(np.uint32)
def main():
    for k, name in (('dtm', 'dtm'), ('dsmf', 'dsm')):
        A = grid.arr(name, np.uint32, .5, new=True); jobs = [(f, n) for f in sorted(glob.glob(f'raw/bondone/lidar/{k}[0-9].zip')) for n in zipfile.ZipFile(f).namelist() if n.endswith('.zip')]; m = 0
        with ProcessPoolExecutor(8) as ex:
            for x, y, v in ex.map(one, jobs):
                c = round((x - .25 - 664500 - grid.X0) * 2); r1 = round((5102500 - (y - .25) - grid.Z0) * 2); r = r1 - v.shape[0]; a, b = max(r, 0), max(c, 0); e, g = min(r1, A.shape[0]), min(c + v.shape[1], A.shape[1])
                if e > a and g > b: A[a:e, b:g] = np.maximum(A[a:e, b:g], v[a - r:e - r, b - c:g - c]); m += 1
        A.flush(); print(name, m, 'tiles')
if __name__ == '__main__': main()
