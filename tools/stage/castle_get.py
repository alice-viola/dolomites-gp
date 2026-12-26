"""Three more height tiles: the hill of Castel Beseno, 1.1 km from the road -> raw/rovereto/lidar/{dtm,dsmf}7.zip and into data/rovereto/{dtm,dsm}.dat"""
import sys, os, json, zipfile, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import stem, grid; from lidar_merge import one
T = [(663500, 5088500), (663500, 5088000), (663000, 5088000)]
if __name__ == '__main__':
    for k, name in (('dtm', 'dtm'), ('dsmf', 'dsm')):
        idx = {(p['x_min'], p['y_min']): p['location'] for p in (x['properties'] for x in json.load(open(f'raw/rovereto/idx_{k}.json'))['features'])}; o = f'raw/rovereto/lidar/{k}7.zip'; L = [idx[t] for t in T if t in idx]; print(k, 'offered', len(L))
        if not os.path.exists(o): stem.fetch(L, o)
        A = grid.arr(name, np.uint16, .5)
        for n in zipfile.ZipFile(o).namelist():
            if not n.endswith('.zip'): continue
            x, y, v = one((o, n)); c = round((x - .25 - 664500 - grid.X0) * 2); r1 = round((5102500 - (y - .25) - grid.Z0) * 2); r = r1 - v.shape[0]; A[r:r1, c:c + v.shape[1]] = np.maximum(A[r:r1, c:c + v.shape[1]], v); print(n, v.shape, v[v > 0].min() / 100, v.max() / 100)
        A.flush(); print(os.path.getsize(o) // 1024, 'KB')
