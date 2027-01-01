"""The dam of Pra da Stua beside the finish. The ground model has no walls and the surface model only the air side of this one, so it is measured across every 3 m: crest, slope towards the valley, foot -> assets/stua/dam.json, drawn by js/world/landmarks/diga.js. line() and off() tell the other scripts where the wall stands"""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/stua']; import grid, bld
ID, TOP0, TOP1 = 1358473, -1.6, 1.6 # relation of the street map; the crest lies between these metres from its middle, + is towards the valley
def line(step=3.):
    """points on the middle of the crest, direction towards the valley"""
    e = next(e for e in json.load(open('raw/stua/land.json'))['elements'] if e['id'] == ID); u = bld.xz(bld.rings(e['members'], 'outer')[0])[5:16]
    c = u.mean(0) + np.array([40., 0])
    def curve(u, deg, s=None):
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(u, axis=0).T))]; f = [np.polyfit(L, u[:, k], deg) for k in (0, 1)]; s = np.linspace(-6, L[-1] + 5, int(L[-1] // step) + 5) if s is None else s; p = np.c_[np.polyval(f[0], s), np.polyval(f[1], s)]; t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; return p, n * np.sign(((c - p) * n).sum(1))[:, None]
    # the map is off by a metre or two: the crest is where the surface model has its height
    p, n = curve(u, 5, np.arange(6, 150, 1.5)); o = np.arange(-6, 6.01, .25); q = p[:, None] + n[:, None] * o[:, None]; h = grid.sample(grid.arr('dsm', np.uint32, .5), q[..., 0], q[..., 1], .5) / 100 - grid.Y0; on = np.abs(h - 913.7) < .8; w = on.sum(1) * .25; ok = (w > 1.5) & (w < 5); m = (on * o).sum(1) / np.maximum(on.sum(1), 1)
    if __name__ == '__main__': print('crest found on', int(ok.sum()), 'of', len(ok), 'places, width', np.median(w[ok]), 'm, off the map by', np.percentile(m[ok], [5, 50, 95]).round(1))
    return curve(p[ok] + n[ok] * m[ok][:, None], 6)
def off(q):
    """metres from the wall's line, + towards the valley, and whether the nearest part is not one of its ends"""
    p, n = line(1.); d = ((q[:, None] - p[None]) ** 2).sum(2); k = d.argmin(1); return ((q - p[k]) * n[k]).sum(1), (k > 8) & (k < len(p) - 9) & (d.min(1) < 45 ** 2), p[k]
if __name__ == '__main__':
    p, n = line(); H = lambda k, o: grid.sample(grid.arr(k, np.uint32, .5), p[:, 0] + n[:, 0] * o, p[:, 1] + n[:, 1] * o, .5) / 100 - grid.Y0
    crest = np.median([H('dsm', o) for o in (-.5, 0, .5)]); O = [2.6, 4, 6, 8, 10, 12, 14, 16, 18]; top = np.full(len(p), crest); R = []
    for o in O: s, g = H('dsm', o), H('dtm', o); top = np.minimum(top, np.where(s - g < 14, s, g)); R.append(np.c_[top, g])
    R = np.array(R); top, g = R[:, :, 0].T, R[:, :, 1].T; fall = -np.diff(np.c_[np.full(len(p), crest), top], axis=1) / np.diff([TOP1, *O]); face = np.logical_and.accumulate((top - g > .4) | (fall > 1.1), 1) # the ground model has the lower part of the wall: steeper than 1:1 is wall, and it is drawn in front of that ground
    R = np.where(face, top + .7, np.minimum(top, g) - .8); err = np.abs(np.array([H('dsm', o) for o in (-.8, .8)]).T - crest); print('crest', round(float(crest), 1), 'm, length', round(float(np.hypot(*np.diff(p, axis=0).T).sum())), 'm, height over the foot', round(float(crest - R.min()), 1), 'crest measured within 1 m on', f'{(err.max(1) < 1).mean():.0%}')
    json.dump(dict(top=round(float(crest), 2), at=[TOP0, TOP1], off=O, p=p.round(2).tolist(), n=n.round(4).tolist(), h=R.round(2).tolist()), open('assets/stua/dam.json', 'w'), separators=(',', ':'))
