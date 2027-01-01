"""The Lago di Cei: its outline from the map with the two islands, and the height of its water. The heights show the surface of the water and not the bed, so the bed is made here."""
import json, numpy as np; from PIL import Image, ImageDraw; from scipy import ndimage as nd
ID, LEVEL = 2293192, 917.35 # metres above the sea: the lowest heights measured on the water
def rings():
    import bld; e = next(e for e in json.load(open('raw/cei/land.json'))['elements'] if e['type'] == 'relation' and e['id'] == ID); return [[np.asarray(bld.xz(r)) for r in bld.rings(e['members'], k)] for k in ('outer', 'inner')]
def mask(x0, z0, w, h, c=1.):
    """1 where the middle of a cell of size c lies in the water"""
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); f = lambda r: [((x - x0) / c - .5, (z - z0) / c - .5) for x, z in r]; o, i = rings()
    for r in o: d.polygon(f(r), fill=1)
    for r in i: d.polygon(f(r), fill=0)
    return np.asarray(im) > 0
def bed(H, x0, z0):
    """heights on a 1 m grid whose first point is (x0, z0), with the bed of the lake in them: 0.4 m deep at the shore, 3 m further out"""
    m = 30; h, w = H.shape; M = mask(x0 - m - .5, z0 - m - .5, w + 2 * m, h + 2 * m)
    if not M.any(): return H
    d = nd.distance_transform_edt(M)[m:-m, m:-m]; return np.where(d > 0, np.minimum(H, LEVEL - .2 - np.minimum(.22 * d, 2.8)), H)
