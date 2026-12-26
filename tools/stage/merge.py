"""Height tiles (0.5 m) of the lap and of the valley -> data/rovereto/{dtm,dsm}.dat, uint16 centimetres, 0 = no data"""
import sys, glob, zipfile, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import grid; from lidar_merge import one; from concurrent.futures import ProcessPoolExecutor
def main():
    for k, name in (('dtm', 'dtm'), ('dsmf', 'dsm')):
        A = grid.arr(name, np.uint16, .5, new=True); jobs = [(f, n) for f in sorted(glob.glob(f'raw/lidar/{k}[0-9].zip') + glob.glob(f'raw/rovereto/lidar/{k}[0-9].zip')) for n in zipfile.ZipFile(f).namelist() if n.endswith('.zip')]; m = 0
        with ProcessPoolExecutor(8) as ex:
            for x, y, v in ex.map(one, jobs):
                c = round((x - .25 - 664500 - grid.X0) * 2); r1 = round((5102500 - (y - .25) - grid.Z0) * 2); r = r1 - v.shape[0]; a, b = max(r, 0), max(c, 0); e, g = min(r1, A.shape[0]), min(c + v.shape[1], A.shape[1])
                if e > a and g > b: A[a:e, b:g] = np.maximum(A[a:e, b:g], v[a - r:e - r, b - c:g - c]); m += 1
        A.flush(); print(name, m, 'tiles')
if __name__ == '__main__': main()
