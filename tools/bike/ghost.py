"""Ghost and distant bike: the bodywork strongly simplified, everything else rebuilt from a few plain shapes, one vertex coloured skinned mesh."""
from mech import *
from coarse import shrink, creased as smooth42
MATS = []            # (sRGB hex, roughness, metalness)
def mat(*k):
    if k not in MATS: MATS.append(k)
    return MATS.index(k)
paint_mat = lambda i: (lambda h, m: mat(h, .22 if h not in ('#0d0d0f', '#101012') else .6, m))(*list(SLOT.values())[i]); S_W = lambda n: mat(*trim.SW[n])
def body(skins):
    out = []
    for k, (m, _) in skins.items():
        q = m.copy(); q.fa['part'] = np.zeros(len(q.f), np.int64); r = shrink(q, np.array([paint_mat(i) for i in m.fa['col']]), dict(fair=2.6e-3, tank=2.6e-3, tail=2.4e-3, guard=2.6e-3)[k], .35, 2., sym=True); out += [(r, LEG if k == 'guard' else FRAME, True)]
    return out
def tint(m, name): m = Mesh(m.v[m.f.ravel()], np.arange(3 * len(m.f)).reshape(-1, 3), smooth42(m.v, m.f)) if name is None else m.copy(); return m
def flat(m, name): r = Mesh(m.v, m.f, m.n); r.set('ci', S_W(name)); return r
def less(m, name, err): r = shrink(Mesh(m.v, m.f, m.n), np.full(len(m.f), S_W(name)), err, .5, 2.); return r
def build(skins):
    out = body(skins); add = lambda m, b, two=False: out.append((m, b, two)); R = lambda a, b, r, name, bn, two=False, seg=7: add(flat(sweep(np.array([a, b], float), ring(r, seg), up=(.2, .3, 1)), name), bn, two)
    R(tube(.32), tube(.665), .0268, 'gold', FORK, True); R(tube(-.02), tube(.33), .0215, 'steel', LEG, True); R(bar(-.17), bar(.066), .0135, 'black', FORK, True); R(bar(-.060) + FWD * .045, bar(.070) + FWD * .062, .0055, 'alu', FORK, True, 5); R((.150, .410, .265), (.254, .410, .265), .0105, 'alu', FRAME, True, 6); R((-.14, RR, ZR), (.14, RR, ZR), .016, 'nut', ARM)
    add(flat(box(.17, .024, .070, .004, 1).xf(frame(stem(.876), x=(1, 0, 0), y=AX)), 'alu'), FORK)
    P = np.array([(.034, .782, -.392), (.134, .720, -.205), (.152, .580, .030), (.125, .415, .130), (.118, .33, .142)]); t = np.gradient(P, axis=0); add(flat(sweep(P, superring(.015, .040, 8, 5), np.stack([np.zeros(5), t[:, 2], -t[:, 1]], 1)), 'alu'), FRAME, True)
    add(flat(box(.25, .19, .33, .03, 1).xf(T4((0, .375, -.07))), 'darkmetal'), FRAME); add(flat(box(.33, .25, .15, .02, 1).xf(T4((0, .58, -.20), rx=.4)), 'darkmetal'), FRAME); add(flat(box(.32, .30, .03, .004, 1).xf(T4((0, .515, -.335), rx=.13)), 'radiator'), FRAME); add(flat(box(.17, .14, .62, .03, 1).xf(T4((0, .69, .08))), 'interior'), FRAME)
    for z0, y0, z1, y1, h0, h1 in ((.09, .425, ZR + .05, .315, .034, .024),): add(flat(loft([np.stack([np.where(q[:, 0] > 0, 1, -1) * .012 + x, y + q[:, 1] * h, np.full(8, z)], 1) for q in (superring(1, 1, 8, 6),) for x, y, z, h in ((.104, y0, z0, h0), (.124, .372, .42, .030), (.126, y1, z1, h1))], caps=(True, True)), 'alu'), ARM, True)
    R((.0, .204, -.10), (.09, .222, .215), .026, 'titanium', FRAME, False, 8); R((.09, .222, .215), (.17, .404, .47), .027, 'titanium', FRAME, False, 8); o, e = np.array([.1700, .4040, .4680]), np.array([.1870, .5480, .8250]); d = e - o; ln = np.linalg.norm(d); d /= ln; x = np.cross([0, 1, 0], d); x /= np.linalg.norm(x); y = np.cross(d, x); add(flat(loft([o + d * (q * ln) + x * s[:, :1] + y * s[:, 1:] for q, a, b in ((0, .030, .030), (.22, .050, .057), (.97, .052, .060)) for s in (superring(a, b, 12, 2.5),)], caps=(False, True), capbulge=.2), 'titanium'), FRAME)
    for f, zc, y0, b in ((True, ZF, RF, WF), (False, ZR, RR, WR)):
        add(flat(tyre(f, 30, 1), 'rubber'), b); W = .0505 if f else .0775; p = [(.2150, W), (.2030, W - .017), (.1965, W - .032)]; M = T4((0, y0, zc)); add(flat(lathe(p + [(r, -x_) for r, x_ in p[::-1]], 24).xf(M), 'gold'), b); add(flat(lathe([(0, -.05), (.036, -.05), (.036, -.05), (.036, .05), (.036, .05), (0, .05)], 10).xf(M), 'gold'), b)
        for i in range(5):
            for sg in (-1, 1): add(flat(sweep(np.array([(0, .030, 0), (0, .092, .002 * sg), (0, .200, .036 * sg)]) , np.array([(-.017, -.008), (.017, -.008), (.017, .008), (-.017, .008)]), up=(0, 0, 1), caps=False).xf(M @ T4(rx=i * 2 * math.pi / 5)), 'gold'), SF if f else SR)
        a_, b_, x_ = (.045, .160, .0725) if f else (.045, .110, .101); add(flat(lathe([(a_, -.003), (b_, -.003), (b_, -.003), (b_, .003), (b_, .003), (a_, .003)], 24).xf(T4((x_, y0, zc))), 'steel'), b, f)
    add(flat(lathe([(.03, -.003), (.105, -.003), (.105, -.003), (.105, .003), (.105, .003), (.03, .003)], 20).xf(T4((-.1045, RR, ZR))), 'alu'), WR); add(flat(box(.030, .115, .060, .008, 1).xf(T4((.0725, .379, -.572), rx=-.6)), 'alu'), LEG, True); add(flat(box(.150, .094, .02, .003, 1).xf(T4((0, .945, -.580), rx=-.72)), 'black'), FRAME)
    lamp = flat(box(.066, .018, .006, .002, 1).xf(T4((0, .974, .896), rx=.33)), 'lens'); lamp.set('ci', mat('#7a0a0e', 1., 0)); add(lamp, FRAME); return out
