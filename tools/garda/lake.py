"""Where the lake (and the mouths of the rivers at its level) is, on the 1 m nodes of the strip -> data/garda/lake.dat: metres to the shore * 4 (0 = land). The scans measure the surface of the water: flat at 64.9 m."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import grid, bld; from grid import X0, Z0, NX, NZ, D; from scipy import ndimage as nd; from PIL import Image, ImageDraw
LEVEL = 64.9
def outline(): E = json.load(open('raw/garda/lake.json'))['elements'][0]; return [bld.xz(r) for r in bld.rings(E['members'], 'outer')], [bld.xz(r) for r in bld.rings(E['members'], 'inner')]
def mask(x0, z0, w, h, step):
    """lake of the street map on the nodes x0 + j step, z0 + i step"""
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); o, i = outline(); f = lambda r: [((x - x0) / step, (z - z0) / step) for x, z in r]; [d.polygon(f(r), fill=1) for r in o]; [d.polygon(f(r), fill=0) for r in i]; return np.asarray(im) > 0
if __name__ == '__main__':
    A = grid.arr('dtm', np.uint16, .5); a = np.asarray(A[::2, ::2]).astype(np.int32); a = np.pad(a, ((0, 1), (0, 1)), mode='edge'); M = mask(X0, Z0, NX + 1, NZ + 1, 1.); none = a < 5000; flat = (np.abs(a - LEVEL * 100) < 34) & ~none; flat = nd.binary_opening(flat, np.ones((3, 3))); L, n = nd.label(flat | (M & none)); sz = np.bincount(L.ravel()); core = np.unique(L[M & flat]); keep = np.isin(L, [k for k in core if k and sz[k] > 1500]); w = nd.binary_closing(keep, np.ones((3, 3))) & ((a < (LEVEL + .6) * 100)); print('lake km2 in the strip', (w.sum() / 1e6).round(2), 'by the map', (M.sum() / 1e6).round(2), 'outside of the map\'s lake', int((w & ~M).sum()), 'm2')
    d = nd.distance_transform_edt(w); O = grid.arr('lake', np.uint8, 1., 1, new=True); O[:] = np.clip(np.ceil(d * 4), 0, 255); Image.fromarray((np.stack([w * 200, M * 120, (a > 6600) * 90], -1)).astype(np.uint8)[::4, ::4]).save('dev/garda/lake.png')
