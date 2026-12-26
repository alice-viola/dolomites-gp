"""Ghost and distant bike: the bodywork strongly simplified, everything else rebuilt from a few plain shapes, one vertex coloured skinned mesh."""
from mech import *
import fittings as CP
from coarse import shrink, creased as smooth42
MATS = []            # (sRGB hex, roughness, metalness)
def mat(*k):
    if k not in MATS: MATS.append(k)
    return MATS.index(k)
paint_mat = lambda i: (lambda h, m: mat(h, .22 if m < .9 else .55, m if m < .9 else 0))(*list(SLOT.values())[i]); S_W = lambda n: mat(*trim.SW[n])
def body(skins, cov):
    out = [(less(cov[k], n, 3e-3), b, True) for k, n, b in (('pad', 'foam', FRAME), ('hug', 'carbonblack', ARM), ('rframe', 'satin', FRAME))]
    for k, (m, _) in skins.items():
        q = m.copy(); q.fa['part'] = np.zeros(len(q.f), np.int64); r = shrink(q, np.array([paint_mat(i) for i in m.fa['col']]), 2.4e-3, .35, 2., sym=True); out += [(r, LEG if k == 'guard' else FRAME, True)]
    return out
def tint(m, name): m = Mesh(m.v[m.f.ravel()], np.arange(3 * len(m.f)).reshape(-1, 3), smooth42(m.v, m.f)) if name is None else m.copy(); return m
def flat(m, name): r = Mesh(m.v, m.f, m.n); r.set('ci', S_W(name)); return r
def less(m, name, err): r = shrink(Mesh(m.v, m.f, m.n), np.full(len(m.f), S_W(name)), err, .5, 2.); return r
def build(skins, cov, glass, duct):
    out = body(skins, cov); add = lambda m, b, two=False: out.append((m, b, two)); add(less(glass, 'lcdframe', 3e-3), FRAME); add(flat(box(.10, .05, .004, .001, 1).xf(frame(duct, z=(.45, .25, -.86), y=(0, 1, 0))), 'interior'), FRAME, True); R = lambda a, b, r, name, bn, two=False, seg=7: add(flat(sweep(np.array([a, b], float), ring(r, seg), up=(.2, .3, 1)), name), bn, two)
    R(tube(.214), tube(.648), .0270, 'goldano', FORK, True); R(tube(.09), tube(.31), .0205, 'chrome', LEG, True); R(tube(-.01), tube(.10), .024, 'anod', LEG, True); R(bar(-.17), bar(.066), .0135, 'black', FORK, True); R(bar(-.060) + FWD * .045, bar(.070) + FWD * .062, .0055, 'alu', FORK, True, 5); R((.150, .410, .265), (.254, .410, .265), .0105, 'alu', FRAME, True, 6); R((-.14, RR, ZR), (.14, RR, ZR), .016, 'nut', ARM)
    add(flat(box(.17, .024, .070, .004, 1).xf(frame(stem(.876), x=(1, 0, 0), y=AX)), 'anod'), FORK)
    def beam(rows, name, bn, two=True):
        """Flat bar through rows of x, y, z, half height; 26 mm thick."""
        q = np.array(rows, float); t = np.gradient(q[:, 1:3], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); n *= np.where(n[:, :1] < 0, -1, 1); m = loft([np.stack([x + np.array([-.013, .013, .013, -.013]), y + k[0] * h * np.array([-1, -1, 1, 1]), z + k[1] * h * np.array([-1, -1, 1, 1])], 1) for (x, y, z, h), k in zip(q, n)], caps=(True, True)); c = m.v[m.f].mean(1); f = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); i = np.linalg.norm(c[:, None, 1:] - q[None, :, 1:3], axis=2).argmin(1); m = m if (f * (c - q[i, :3])).sum() > 0 else Mesh(m.v, m.f[:, ::-1], -m.n); m = Mesh(m.v[m.f.ravel()], np.arange(3 * len(m.f)).reshape(-1, 3), smooth42(m.v, m.f)); add(flat(m, name), bn, two)
    beam([(.034 + .0905 * sst(-.47, -.09, z), y, z, h) for y, z, h in SPAR[[0, 2, 4, 5, 6, 8]]], 'satin', FRAME); add(flat(box(.215, .072, .170, .008, 1).xf(T4((0, .438, .200))), 'anod'), ARM); beam([(.116, y, z, h) for y, z, h in BEAM[:6]], 'anod', ARM)
    add(flat(box(.25, .19, .33, .03, 1).xf(T4((0, .375, -.07))), 'darkmetal'), FRAME); add(flat(box(.33, .25, .15, .02, 1).xf(T4((0, .58, -.20), rx=.4)), 'darkmetal'), FRAME); add(flat(box(.32, .30, .03, .004, 1).xf(T4((0, .515, -.335), rx=.13)), 'radiator'), FRAME); add(flat(box(.17, .14, .62, .03, 1).xf(T4((0, .69, .08))), 'interior'), FRAME)
    R((.004, .196, 0), (.066, .212, .150), .0265, 'titan', FRAME, False, 8); d = CAN1 - CAN0; ln = np.linalg.norm(d); d /= ln; R((.066, .212, .150), CAN0, .0280, 'titan', FRAME, False, 8); x = np.cross([0, 1, 0], d); x /= np.linalg.norm(x); y = np.cross(d, x); tubes = lambda rows, name, c: add(flat(loft([CAN0 + d * (q * ln) + x * o[:, :1] + y * o[:, 1:] for q, r in rows for o in (superring(r, r, 12, 2.),)], caps=(False, c)), name), FRAME)
    tubes([(-.02, .034), (.04, .052), (.76, .055)], 'carbonblack', False); tubes([(.76, .056), (.98, .053)], 'titan', False); tubes([(.98, .053), (.985, .046), (.90, .040)], 'soot', True)
    for f, zc, y0, b in ((True, ZF, RF, WF), (False, ZR, RR, WR)):
        add(flat(tyre(f, 30, 1), 'rubber'), b); W = .0505 if f else .0775; p = [(.2150, W), (.2030, W - .017), (.1965, W - .032)]; M = T4((0, y0, zc)); add(flat(lathe(p + [(r, -x_) for r, x_ in p[::-1]], 24).xf(M), 'gloss'), b); [add(flat(lathe([(.2230, k * (W + .002)), (.2150, k * (W + .002))][::k], 24).xf(M), 'tape'), b) for k in (1, -1)]; add(flat(lathe([(0, -.05), (.036, -.05), (.036, -.05), (.036, .05), (.036, .05), (0, .05)], 10).xf(M), 'gloss'), b)
        for i in range(5):
            for sg in (-1, 1): add(flat(sweep(np.array([(0, .030, 0), (0, .092, .002 * sg), (0, .200, .036 * sg)]) , np.array([(-.017, -.008), (.017, -.008), (.017, .008), (-.017, .008)]), up=(0, 0, 1), caps=False).xf(M @ T4(rx=i * 2 * math.pi / 5)), 'gloss'), SF if f else SR)
        a_, b_, x_ = (.045, .160, .0725) if f else (.045, .110, .101); add(flat(lathe([(a_, -.003), (b_, -.003), (b_, -.003), (b_, .003), (b_, .003), (a_, .003)], 24).xf(T4((x_, y0, zc))), 'steel'), b, f)
    add(flat(lathe([(.03, -.003), (.105, -.003), (.105, -.003), (.105, .003), (.105, .003), (.03, .003)], 20).xf(T4((-.1045, RR, ZR))), 'alu'), WR); add(flat(box(.030, .115, .060, .008, 1).xf(T4((.0725, .379, -.572), rx=-.6)), 'alu'), LEG, True); add(flat(box(.150, .094, .02, .003, 1).xf(T4(CP.DASH, rx=-.62)), 'black'), FRAME)
    add(flat(box(.075, .041, .060, .005, 1).xf(T4(CP.LAMP - CP.LN * .0325)), 'black'), FRAME); lamp = flat(box(.064, .031, .006, .002, 1).xf(frame(CP.LAMP, z=CP.LN, y=(0, 1, 0))), 'lens'); lamp.set('ci', mat('#7a0a0e', 1., 0)); add(lamp, FRAME); return out
