# The cast: twelve people, their clothes, painted detail and texture charts.
from core import *; from body import *; from wear import Dress, UP; from hair import Hair, LINE, ang; from cloth import sheet; from bake import cyl, planar, sew
g_ = lambda d, w: np.exp(-(np.asarray(d) / w) ** 2)  # soft line of half width w
SKIN1 = .6  # stored value of plain skin; above it blends to white (eyes), below it darkens
FH = dict(s=.94, low=.95, brow=.25, nose=.72, nosew=.86, jaw=.90, chin=.9, cheek=.6, lips=1.18, eye=1.08); KH = dict(s=.97, low=.87, brow=.1, nose=.45, nosew=.82, jaw=.92, chin=.7, cheek=1.3, lips=1.0, crown=1.04, eye=1.14); OH = dict(s=.99, brow=1.1, nose=1.15, nosew=1.12, fat=.7, age=1., lips=.72, ear=1.1)

# ---------------------------------------------------------------- painted detail
def paint_head(b, line='man', brow=.36, browt=1., lips=.76, stubble=.0, scalp=.62, female=False, age=0., scalpw=.010, lid=1.):
    e, s, low = b.J['eyes'], b.hp.get('s', 1.), b.hp.get('low', 1.); H = Hair(b); ey = b.hp.get('eye', 1.); lp = b.hp.get('lips', 1.)
    def f(P, n, ao, P0):
        q = (P - e) / s; q[:, 1] = np.where(q[:, 1] < 0, q[:, 1] / low, q[:, 1]); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; fr = z < -.045; v = np.ones(len(P)); N3 = lambda k, a=1.: noise(q.astype(f32), A(k, k * a, k), 11)
        v *= 1 - .10 * fr * g_(np.hypot((x - .040) / .020, (y + .030) / .017), 1) - .07 * fr * g_(np.hypot(x / .013, (y + .036) / .014), 1) # cheeks and nose are redder
        v *= 1 - .10 * fr * g_(np.hypot((x - .032) / .018, (y + .0125) / .0055), 1)                                                # below the eyes
        if stubble: j = ss(-.040, -.062, y - .35 * np.maximum(x - .03, 0)) * ss(.020, -.02, z) * (1 - g_(np.hypot(x / .024, (y + .0715) / .010), 1) * .9) * ss(-.160, -.120, y); v *= 1 - stubble * j * (.85 + .4 * N3(420, .5))
        ln = H.line(q.astype(f32), line, .004) + .006; v = np.where(ln < 0, v * (1 - (1 - scalp) * ss(.0, .5, -ln / scalpw)), v * (1 - .28 * g_(ln, .0045) * (1 + .6 * N3(300, .3))))
        by = np.interp(x, (.0100, .018, .031, .040, .049), (.0200, .0222, .0262, .0255, .0205)) + (.002 if female else 0); bt = np.interp(x, (.009, .012, .020, .036, .050), (0, .0040, .0044, .0030, .0)) * browt; v *= 1 - (1 - brow) * fr * ss(1.25, .65, np.abs(y - by) / np.maximum(bt, 1e-5)) * (.9 + .25 * N3(520, .4)) * (x < .051)
        ex, ew = (x - .0315) / (.0152 * ey), .0056 * ey; up = ew * np.clip(1 - np.abs(ex) ** 2.2, 0, 1) ** .8; dn = .0045 * ey * np.clip(1 - np.abs(ex) ** 2.4, 0, 1) ** .9; op = fr & (np.abs(ex) < 1) & (y < up) & (y > -dn); r = np.hypot(x - .0312, y - .0006); ir = .0062 * ey
        v = np.where(op, np.where(r < ir, np.where(r < ir * .42, .10, .30 + .12 * ss(ir * .5, ir, r) * 0), 1.38 - .35 * ss(.4, 1., np.abs(ex))), v); v = np.where(op & (np.hypot(x - .0312 - .0018 * np.sign(q[:, 0]), y - .0024) < .0010 * ey), 1.9, v)
        lash = fr * (np.abs(ex) < 1.08) * g_(y - up - .0004, .0012 if not female else .0017); v *= 1 - (.72 if female else .60) * lash; v *= 1 - .25 * fr * (np.abs(ex) < 1.02) * g_(y + dn + .0004, .0009); v *= 1 - .22 * lid * fr * (np.abs(ex) < 1.15) * g_(y - up - .0045, .0012)
        lt = -.0628 - .0042 * lp * 0 - .0062 * (x / .0255) ** 1.6 + .0012 * g_(x - .006, .004) + (lp - 1) * .004; lb = -.0806 + .0098 * (x / .0255) ** 2.4 - (lp - 1) * .006; m = fr * ss(.0012, -.0006, y - lt) * ss(.0012, -.0006, lb - y) * (x < .026); v = v * (1 - m) + v * lips * m; v *= 1 - .62 * fr * (x < .0265) * g_(y + .0697 + .0010 * (x / .0255) ** 2, .0010); v *= 1 - .18 * fr * g_(np.hypot((x - .0275) / .004, (y + .0702) / .003), 1)
        v *= 1 - .70 * fr * (n[:, 1] < -.25) * g_(np.hypot((x - .0064) / .0040, (z + .1030) / .0060), 1) * (y > -.052) * (y < -.036)
        if age: v *= 1 - age * .16 * fr * (sum(g_(y - k - .002 * np.sin(x * 160 + k * 900), .0010) for k in (.040, .049, .058)) * (x < .045) + g_(y - .4 * x + .006 - .0, .0011) * (x > .050) * (x < .066) + g_(y + .4 * x - .034, .0011) * (x > .050) * (x < .066)); v *= 1 - age * .22 * fr * g_((x - (.0190 + (-.040 - y) * .46)), .0016) * (y < -.040) * (y > -.070)
        v *= 1 + .035 * N3(90); return dict(val=np.clip(np.where(v <= 1, v * SKIN1, SKIN1 + (v - 1) * (1 - SKIN1)), .02, 1))
    return f
def paint_skin(b): # arms and legs: redder elbows, knees, knuckles
    J_, g = b.J, b.g
    def f(P, n, ao, P0): Q = P * A(1, 1, 1); Q[:, 0] = np.abs(Q[:, 0]); v = 1 - .13 * g_(np.linalg.norm(Q - J_['elbow'] - A(.01, -.0, .035) * g, axis=1), .035) - .10 * g_(np.linalg.norm(Q - J_['knee'] - A(0, 0, -.05) * g, axis=1), .045) - .10 * g_(np.linalg.norm(Q - J_['knuckle'] - b.pn * .012, axis=1), .030); v *= 1 + .04 * noise(P.astype(f32), A(40, 40, 40), 5); return dict(val=np.clip(v * SKIN1, 0, 1))
    return f
def paint_hand(b):
    fr = b.handframe()
    def f(P, n, ao, P0):
        Q = P * A(1, 1, 1); Q[:, 0] = np.abs(Q[:, 0]); q = (Q - b.J['wrist']) @ fr / b.hs; x, y, z = q.T; v = np.ones(len(P)); tip = y > .085
        for k in (.0210, 0., -.0200): v *= 1 - .45 * tip * g_(x - k - (y - .09) * .02 * np.sign(k), .0016)
        nm = np.stack([np.where(P[:, 0] < 0, -n[:, 0], n[:, 0]), n[:, 1], n[:, 2]], 1) @ fr; v *= 1 - .12 * (nm[:, 2] > .2) * g_(y - .092, .008) + .05 * (nm[:, 2] < -.2); return dict(val=np.clip(v * SKIN1, 0, 1))
    return f
ARMHOLE = unit([1, -.16, 0])
def seams(b, p): # distances shared by the painters of tops
    J_, g = b.J, b.g; S, E = J_['shoulder'], J_['elbow']; ax = unit(E - S)
    def f(P):
        Q = P * A(1, 1, 1); Q[:, 0] = np.abs(Q[:, 0]); s = (Q - S) @ ax; h = (Q - S) @ ARMHOLE; near = (np.linalg.norm(Q - S - np.clip(s, 0, 1)[:, None] * ax, axis=1) < .13 * g + .01) & (Q[:, 1] > S[1] - .16 * g); return dict(Q=Q, s=s, h=h, near=near, neck=-p['cneck'](P.astype(f32)), hem=P[:, 1] - p['hem'])
    return f
def paint_top(b, p, collar=.018, rib=True, cuff=None, front=None, pocket=False, vary=.03, stitch=.08):
    D = seams(b, p); L = np.linalg.norm(b.J['elbow'] - b.J['shoulder']); L2 = np.linalg.norm(b.J['wrist'] - b.J['elbow']); sl = p['sleeve']
    def cuffd(q): t = (q['Q'] - b.J['elbow']) @ b.a1; on = (q['h'] > 0) & (np.linalg.norm(q['Q'] - b.J['shoulder'] - np.clip(q['s'], 0, 1)[:, None] * unit(b.J['elbow'] - b.J['shoulder']), axis=1) < .16); return np.where(on, (L * sl - q['s']) if 0 < sl <= 1 else (L2 * (sl - 1) - t), 1.) if sl > 0 else np.full(len(t), 1.)
    def h(P):
        q = D(P); o = -.0007 * g_(q['h'], .0034) * q['near'] * (sl > 0); 
        if collar: o = o - .0006 * g_(q['neck'] - collar, .0022) + .0006 * ss(collar + .001, collar - .002, q['neck'])
        o = o - .0005 * g_(q['hem'] - .020, .0018) - .0005 * g_(cuffd(q) - .018, .0018) * (sl > 0)
        if rib: a = np.arctan2(P[:, 0], -(P[:, 2])) ; o = o + .00016 * np.sin(a * 95) * (q['neck'] < collar) if collar else o
        if cuff: a = np.arctan2(*( (q['Q'] - b.J['wrist']) @ np.stack([b.pn, b.hx], 1)).T); o = o + (.0010 * np.sin(a * 34)) * (cuffd(q) < cuff) - .0016 * g_(cuffd(q) - cuff, .003) + (.0009 * np.sin(np.arctan2(P[:, 0], P[:, 2]) * 85)) * (q['hem'] < cuff) - .0016 * g_(q['hem'] - cuff, .003)
        if front: o = o + front(P, 1)
        return o
    def f(P, n, ao, P0):
        q = D(P); v = 1 + vary * noise(P.astype(f32), A(55, 55, 55), 5) + vary * .6 * noise(P.astype(f32), A(170, 170, 170), 6); v -= stitch * (g_(q['h'], .0030) * q['near'] * (sl > 0) + .6 * g_(q['hem'] - .020, .0014) + .6 * g_(cuffd(q) - .018, .0014) * (sl > 0) + (g_(q['neck'] - collar, .0018) if collar else 0)); v += .10 * (q['hem'] < .004)
        if front: v = v * front(P, 0)
        return dict(val=np.clip(v * .5, 0, 1), h=h)
    return f
def placket(b, y0, y1, w=.016, n=5, buttons=True, x0=0.): # button strip on the front; mode 1 = relief, 0 = colour factor
    ys = np.linspace(y0 + .02, y1 - .015, n)
    def f(P, m):
        x, y, z = P.T; x = x - x0; i = (z < -.0) & (y > y0) & (y < y1); e = g_(np.abs(x) - w, .0014) * i; bt = np.zeros(len(P)); 
        if buttons: bt = np.max([ss(.0058, .0046, np.hypot(x, y - k)) for k in ys], 0) * (z < 0)
        return -.0012 * e + .0014 * bt + .0008 * (np.abs(x) < w) * i if m else (1 - .22 * e) * (1 + .40 * bt)
    return f
def paint_denim(b, p, fade=.42, chino=False, pockets=True):
    J_, g, y = b.J, b.g, b.y; H_, K, An = J_['hip'], J_['knee'], J_['ankle']; W = p['waist']; cr = y(.472 if b.kind != 'k' else .445)
    def lines(P):
        x, Y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; front = z < 0; t = np.clip((H_[1] - Y) / (H_[1] - An[1]), 0, 1); cx = H_[0] + (An[0] - H_[0]) * t; th = np.arctan2(z - .0, x - cx); side = np.abs(th) * (.08 - .03 * t); inner = (np.pi - np.abs(th)) * (.08 - .03 * t); s = np.where(Y > cr - .1, 1., 1.)
        L = g_(side, .0022) * (Y < W - .03); L = np.maximum(L, g_(inner, .0022) * (Y < cr)); L = np.maximum(L, g_(P[:, 0] - (.018 * front * (Y > cr + .06) * 0), .0020) * (Y > cr - .02) * (Y < W - .035)); L = np.maximum(L, g_(Y - (W - .038), .0018)); L = np.maximum(L, g_(Y - p['hem'] - .022, .0016)) if p.get('long') else np.maximum(L, g_(Y - p['hem'] - .03, .0016))
        if pockets:
            if chino: L = np.maximum(L, g_((x - (.150 * g - (W - .04 - Y) * .22)), .0022) * front * (Y < W - .04) * (Y > W - .20)); L = np.maximum(L, g_(Y - (W - .125 * g), .0020) * ~front * (np.abs(x - .085 * g) < .060 * g))
            else:
                c = np.hypot((x - .165 * g) / (.075 * g), (Y - (W - .040)) / (.075 * g)); L = np.maximum(L, g_((c - 1) * .07, .0022) * front * (Y < W - .038)); L = np.maximum(L, g_(P[:, 0] - .016 - .035 * ss(cr + .085, cr + .045, Y) * 0, .0016) * front * (Y > cr + .06) * (Y < W - .04))
                px, py = (x - .088 * g) / (.062 * g), (Y - (W - .150 * g)) / (.070 * g); bx = np.maximum(np.abs(px), np.where(py > 0, py, -py - .22 * (1 - np.abs(px)))) ; L = np.maximum(L, g_((bx - 1) * .06, .0020) * ~front * (py > -1.4)); L = np.maximum(L, g_(Y - (W - .060 - .03 * (1 - x / .17)), .0018) * ~front)
        return L
    def f(P, n, ao, P0):
        x, Y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; t = np.clip((H_[1] - Y) / (H_[1] - An[1]), 0, 1); cx = H_[0] + (An[0] - H_[0]) * t; q = P.astype(f32); L = lines(P); nz = noise(q, A(60, 14, 60), 3) * .5 + noise(q, A(190, 30, 190), 4) * .5; v = 1 + (.10 if not chino else .025) * nz
        if fade: 
            v += fade * (z < 0) * g_(x - cx, .050 * g) * ss(K[1] - .20, K[1] - .02, Y) * ss(H_[1] + .03, H_[1] - .12, Y) * (.85 + .5 * noise(q, A(22, 9, 22), 8)) + fade * .45 * (z > 0) * g_(np.hypot(x - .085 * g, (Y - y(.515))), .085 * g) + fade * .3 * (z > 0) * g_(np.hypot(x - cx, Y - K[1] + .04), .06)
            v += fade * .35 * (z < 0) * sum(g_(Y - (cr + .075 + k * .022) - .30 * (x - .02), .0045) for k in range(3)) * ss(.02, .05, x) * ss(.16, .11, x); v += fade * .5 * g_(P[:, 1] - p['hem'], .007)
        v *= 1 - (.34 if not chino else .16) * L; v += (.16 if not chino else .0) * (g_(L - .35, .15)); return dict(val=np.clip(v * .5, 0, 1), h=lambda P: -.0010 * lines(P))
    return f
def paint_plain(b, p, vary=.04, band=None, hem=True):
    def f(P, n, ao, P0): v = 1 + vary * noise(P.astype(f32), A(55, 55, 55), 5) + vary * .6 * noise(P.astype(f32), A(170, 170, 170), 6); v -= .12 * g_(P[:, 1] - p['hem'] - .022, .0016) if hem and 'hem' in p else 0; v -= .2 * g_(P[:, 1] - band, .002) if band else 0; return dict(val=np.clip(v * .5, 0, 1))
    return f
def paint_shoe(b, kind='sneaker'):
    c, R = b.footframe(); k = b.H / 1.76 * (1 if b.kind == 'm' else .94 if b.kind == 'f' else .97)
    def loc(P): Q = P * A(1, 1, 1); Q[:, 0] = np.abs(Q[:, 0]); return (Q - c) @ R / k
    def h(P):
        x, y, z = loc(P).T
        if kind != 'sneaker': return -.0012 * g_(z + .135 + 2.2 * x * x, .0022) * (y > .025)
        o = .0022 * np.max([ss(.0040, .0022, np.abs(z - a + np.abs(x) * .10)) for a in (-.128, -.111, -.094, -.077, -.060, -.043)], 0) * (np.abs(x) < .021) * (y > .035); o += .0014 * ss(.0262, .0236, np.abs(x)) * (z > -.140) * (z < -.03) * (y > .035); return o - .0016 * g_(z + .150 + 2.5 * x * x, .0022) * (y > .025) - .0012 * g_(z - .018 + (y - .05) * .5, .0022) * (y < .085)
    def f(P, n, ao, P0):
        x, y, z = loc(P).T; v = np.ones(len(P)) * (1 + .04 * noise(P.astype(f32), A(90, 90, 90), 4))
        if kind == 'sneaker': lc = np.max([ss(.0040, .0026, np.abs(z - a + np.abs(x) * .10)) for a in (-.128, -.111, -.094, -.077, -.060, -.043)], 0) * (np.abs(x) < .021) * (y > .035); v = v * (1 - .35 * (np.abs(x) < .020) * (z > -.137) * (z < -.03) * (y > .035)) + .85 * lc; v *= 1 - .3 * g_(z + .150 + 2.5 * x * x, .0022) - .22 * g_(z - .018 + (y - .05) * .5, .002)
        else: v *= 1 - .35 * g_(z + .135 + 2.2 * x * x, .002)
        v *= 1 - .25 * ss(.034, .026, y); return dict(val=np.clip(v * .5, 0, 1), h=h)
    return f
def paint_hair(b, var=.22):
    def f(P, n, ao, P0): q = (P - b.J['eyes']); th = np.arctan2(q[:, 0], q[:, 2] - .02) * .09; v = 1 + var * noise(np.stack([th, q[:, 1] * .10, 0 * th], 1).astype(f32), A(1, 1, 1) * 190, 8) + var * .7 * noise(np.stack([th, q[:, 1] * .16, 0 * th], 1).astype(f32), A(1, 1, 1) * 420, 9); return dict(val=np.clip(v * .5 * (.78 + .22 * ss(.25, .9, ao)), 0, 1))
    return f

def paint_hat(b, n=6, depth=.16): # panels and stitching
    def f(P, n_, ao, P0): q = P - b.J['eyes']; a = np.arctan2(q[:, 0], q[:, 2]) / (2 * math.pi) * n + .5; d = np.abs(a - np.round(a)) * 2 * math.pi / n * np.hypot(q[:, 0], q[:, 2]); return dict(val=np.clip(.5 * (1 - depth * g_(d, .0013) + .03 * noise(P.astype(f32), A(120, 120, 120), 3)), 0, 1))
    return f

# ---------------------------------------------------------------- figures. options: 1 own hair, 2 hat or other hair, 3 glasses, 4 beard, 5 bag, 6 phone
def turned(f): q = lambda P: f(P * A(-1, 1, 1)); q.period = f.period; return q
class Figure:
    def __init__(s, name, b, **meta): s.name, s.b, s.meta, s.d, s.parts, s.H, s.barefoot = name, b, meta, Dress(b), [], Hair(b), False
    def add(s, name, VF, mat, skin, **k): p = dict(name=name, V=np.asarray(VF[0], float), F=np.asarray(VF[1], np.int32), mat=mat, skin=skin, **k); s.parts.append(p); return p
    def both(s, name, VF, mat, skin, **k): # right side and its mirror image
        s.add(name + 'R', VF, mat, skin, **k); V, F = VF; k = dict(k); M = A(-1, 1, 1)
        if 'charts' in k: k['charts'] = [(turned(f), d) for f, d in k['charts']]
        if 'pick' in k: pk = k['pick']; k['pick'] = lambda m, n: pk(m * M, n * M)
        if 'keep' in k: kp = k['keep']; k['keep'] = lambda v: kp(v * M)
        if 'wf' in k: wf = k['wf']; k['wf'] = lambda v: wf(v * M)
        if k.get('paint'): pt = k['paint']; k['paint'] = lambda P, n, ao, P0: (lambda r: {**r, 'h': (lambda Q: r['h'](Q * M))} if 'h' in r else r)(pt(P * M, n * M, ao, P0 * M))
        s.add(name + 'L', (V * M, F[:, ::-1]), mat, skin, **k)
    # bare skin in one piece: head at fine, body at coarse and hands at fine resolution, sewn together at the neck and above the wrists
    def skin(s, legs=False, neckline=.075, feet=False, **face):
        b, J_ = s.b, s.b.J; e, k, N, g = J_['eyes'], b.hp.get('s', 1.), J_['neck'], b.g; S, E, Wr, H_, An = J_['shoulder'], J_['elbow'], J_['wrist'], J_['hip'], J_['ankle']; cut = N + A(0, -.018 - 1.2 * max(neckline - .075, 0), 0) * g; nb = unit([0, .87, -.5]); wr = Wr - b.a1 * .030
        rn = b.nr * k * 1.42; up = lambda P: (lambda h: np.minimum(h, f32(rn) + f32(1.2) * np.maximum(h, 0) - np.hypot(P[:, 0], P[:, 2] - f32(N[2] - .004))))(plane(P, cut, nb));  out = lambda P: np.minimum(plane(mirror(P), wr, b.a1), np.abs(P[:, 0]) - f32(wr[0] - .10)); Mx = A(-1, 1, 1)
        arms = lambda P: smin(smin(b.torso(P), neck(P, e, N, b.nr * k, 0), .022), b.arm_(mirror(P)), .035 * g); hnd = lambda P: smin(arms(P), np.where((mirror(P) - Wr) @ b.a1 > -.06, b.hand(mirror(P)), 1).astype(f32), .012); body = (lambda P: smin(hnd(P), b.leg_(mirror(P)), .03)) if legs else hnd
        if feet and legs: bd0 = body; body = lambda P: smin(bd0(P), np.where(P[:, 1] < .16, b.upper_(mirror(P), None, .90) + f32(.0045), 1).astype(f32), .012)
        big = lambda VF: (lambda L: compact(VF[0], VF[1][L[VF[1][:, 0]] == np.bincount(L[VF[1][:, 0]]).argmax()]))(components(len(VF[0]), VF[1])); hd = big(sheet(b.skin, [lambda P: f32(.0022) - up(P)], e + A(-.16, -.34, -.17), e + A(.16, .16, .16), .0025)); y0 = .040 if legs else b.y(.475); bd = big(sheet(body, [up, out, lambda P: f32(y0) - P[:, 1]], (-.72, .03 if legs else b.y(.46), -.24), (.72, N[1] + .10, .26), .0055)); hr = big(sheet(lambda P: smin(b.hand(P), b.arm_(P, 2), .012), [lambda P: f32(.0022) - plane(P, wr, b.a1)], Wr - .07, Wr + A(.17, .06, .10), .0026)); hl = (hr[0] * Mx, hr[1][:, ::-1])
        V, F = sew(sew(sew(bd, hd, cut, nb, .15), hr, wr, b.a1, .06), hl, wr * Mx, b.a1 * Mx, .06); ax = unit(Wr - S); arm = cyl(S, Wr, (.8, .5, -.3), .040 * g * b.arm); leg = cyl(An * A(1, 0, 1), H_, (.4, 0, -1), .055 * g * b.leg); pr, pl = planar(b.hx, b.a1, Wr), planar(-b.hx, b.a1, Wr); low = b.hp.get('low', 1.); jaw = e[1] - .088 * k * low
        def reg(m): return np.where(up(m.astype(f32)) > 0, 1, np.where(out(m.astype(f32)) > 0, 2, 0)) # 0 body 1 head 2 hands
        def pick(m, n):
            Q = np.stack([np.abs(m[:, 0]), m[:, 1], m[:, 2]], 1); n1 = n * np.where(m[:, 0] < 0, -1, 1)[:, None] ** np.array([1, 0, 0]); q = Q - S; a = (q @ ARMHOLE > -.01) & (np.linalg.norm(q - np.clip(q @ ax, 0, 1)[:, None] * ax, axis=1) < .11); l = m[:, 1] < H_[1] - .04; R = m[:, 0] > 0; r = reg(m)
            hd_ = np.where((m[:, 1] < jaw - .022 * k) | (n[:, 1] < -.50) & (m[:, 1] < jaw + .02 * k) & (m[:, 2] > e[2] - .100 * k) | (m[:, 1] < e[1] - .045 * k) & (m[:, 2] > e[2] + .035 * k), 1, 0); return np.where(r == 1, hd_, np.where(r == 2, np.where(n1 @ b.pn > 0, 7, 8) + np.where(R, 0, 2), np.where(a, np.where(R, 2, 3), np.where(l & legs, np.where(R, 4, 5), 6))))
        ph, ps, pd = paint_head(b, **face), paint_skin(b), paint_hand(b)
        def paint(P, n, ao, P0):
            r = reg(P0); v = np.zeros(len(P))
            for q, f in ((0, ps), (1, ph), (2, pd)):
                m = r == q
                if m.any(): v[m] = f(P[m], n[m], ao[m], P0[m])['val']
            return dict(val=v)
        face_ = lambda v: 1 + 2.0 * ss(-.04, -.08, (v[:, 2] - e[2]) / k) * ss(-.13, -.10, (v[:, 1] - e[1]) / k) * ss(.09, .05, (v[:, 1] - e[1]) / k); n0 = N + A(0, -.03, .02) * g
        s.add('skin', (V, F), 'skin', 'skin', w=1., wf=lambda v: np.choose(reg(v), [np.ones(len(v)), 4.0 * face_(v), np.full(len(v), 13.)]), wf1=lambda v: np.choose(reg(v), [1., 13., 2.]), seen=.03, margin=.022, tuck=lambda v: np.choose(reg(v), [.014, .004, 0.]), keep=lambda v: (np.linalg.norm((v - N) * A(1, .8, 1), axis=1) < neckline * g - .008) & (reg(v) == 0),
              charts=[(cyl(e, e + A(0, 1, 0), (0, 0, -1), .084 * k, el=(.045 * k, .095 * k)), 1.9), (cyl(n0, e + A(0, -.05, .045) * k, (0, 0, -1), .058 * k, flare=.9), 1.0), (arm, .85), (turned(arm), .85), (leg, .5), (turned(leg), .5), (cyl((0, 0, .01), (0, 1, .01), (0, 0, -1), .12 * g), .8), (pr, 1.), (pl, .8), (turned(pr), 1.), (turned(pl), .8)], pick=pick, paint=paint, aomin=.25)
    def shoes(s, kind='sneaker', soles=1., k=None, top=1., low=0., sock=None):
        b = s.b; c, R = b.footframe(); z = R[:, 2]; o = c + A(0, .032, 0); f = lambda P: b.upper_(P, k, top, low); lo, hi = c + A(-.08, -.01, -.27), c + A(.08, .17, .12); ch = lambda d: [(cyl(o, o - z, (0, 1, 0), .046), d)]
        s.both('shoe', mesh(f, lo, hi, .0035), 'shoe', 'foot', w=1.5, w1=.5, seen=.03, charts=ch(.6), paint=paint_shoe(b, kind)); s.both('sole', mesh(lambda P: b.sole_(P, k, soles, 1.02), lo, hi, .0035), 'sole', 'foot', w=1.1, w1=.25, seen=.03)
        if low and not s.barefoot: s.both('instep', mesh(lambda P: np.maximum(b.upper_(P, k, .90) + f32(.0045), f32(.034) - P[:, 1]), lo, hi, .0040), 'skin', 'foot', w=.5, w1=.3, paint=None)
        if sock: An, K = b.J['ankle'], b.J['knee']; s.both('sock', mesh(lambda P: smax(b.leg_(P, 2) - f32(.0035), np.maximum(P[:, 1] - sock, .05 - P[:, 1]), .002), An + A(-.09, -.09, -.10), An + A(.09, sock + .02, .12), .0040), 'light', 'shin', w=.6)
    def wear(s, **over): # take the draped garments over as parts
        b, J_, g = s.b, s.b.J, s.b.g; S, E, Wr, H_, An = J_['shoulder'], J_['elbow'], J_['wrist'], J_['hip'], J_['ankle']; ax0 = unit(E - S)
        for p in s.d.parts:
            o = dict(over.get(p['name'], {})); ch = p['chart']; q = {k: v for k, v in p.items() if k not in ('chart',)}; n = p['name']; pt = o.pop('paint', None); d = o.pop('dens', dict(torso=1., legs=.62, neck=.6, pack=.55, bag=.7).get(ch, 1.)); q.update(skin='cloth', w=1.)
            if ch == 'legs': leg = cyl(An * A(1, 0, 1), H_, (.6, 0, -.8), .078 * g); q.update(charts=[(leg, d), (turned(leg), d)], pick=lambda m, n: np.where(m[:, 0] > 0, 0, 1), skin='legs', w=.5, w1=.22, aomin=.3, wf=lambda v, y0=p['hem']: 1 + 2.5 * ss(.035, .0, v[:, 1] - y0))
            elif ch == 'torso':
                sv = p.get('sleeve', 0); ax = unit((E if sv <= 1 else Wr) - S); tor = cyl((0, 0, 0), (0, 1, 0), (-.25, 0, -1), .172 * g * (1.15 if p.get('skirt') else 1)); sl = cyl(S, S + ax, (.75, .55, -.35), .062 * g + (.01 if p['mat'] == 'jacket' else 0))
                def pick(m, n, sv=sv, ax=ax): Q = np.stack([np.abs(m[:, 0]), m[:, 1], m[:, 2]], 1) - S; r = Q - np.clip(Q @ ax, 0, 1)[:, None] * ax; l = np.linalg.norm(r, axis=1); n1 = n * np.where(m[:, 0] < 0, -1, 1)[:, None] ** np.array([1, 0, 0]); near = (l < .135 * g + .02) & ((n1 * r).sum(1) > -.25 * l); return np.where((sv > 0) & near & (Q @ ARMHOLE > 0), np.where(m[:, 0] > 0, 1, 2), 0)
                q.update(charts=[(tor, d), (sl, d), (turned(sl), d)], pick=pick, skin='skirt' if p['mat'] == 'bottom' or p['hem'] < b.y(.42) else 'top0' if 0 < sv <= 1 else 'top')
            elif ch == 'neck': N = J_['neck']; q.update(charts=[(cyl(N, N + A(0, 1, -.3), (0, 0, 1), .10 * g), d)], skin='collar')
            elif ch == 'pack': c = p['V'].mean(0); q.update(charts=[(cyl(c, c + A(0, 1, 0), (0, 0, 1), .12 * g, el=(.14 * g, .12 * g)), d)], skin='chest')
            elif ch == 'bag': c = p['c']; q.update(charts=[(cyl(c, c + A(0, 1, 0), (np.sign(c[0]), 0, 0), .075), d)], skin='pelvis', occ=False)
            else: q.pop('charts', None); q.update(skin='collar' if 'collar' in n else 'trunk' if 'strap' in n or 'belt' in n or 'buckle' in n else 'cloth', w=2. if 'collar' in n else .8, hems=False)
            if pt == 'top': q['paint'] = paint_top(b, q, **o.pop('args', {}))
            elif pt == 'denim': q['paint'] = paint_denim(b, q, **o.pop('args', {}))
            elif callable(pt): q['paint'] = pt
            elif 'charts' in q: q['paint'] = paint_plain(b, q, hem=False)
            if n == 'cuffsR': q.pop('charts', None); q.update(raw=True, island=4, skin='top', tuck=0, seen=0.); s.parts.append(q); m = {**q, 'name': 'cuffsL', 'V': q['V'] * A(-1, 1, 1), 'F': q['F'][:, ::-1]}; s.parts.append(m); continue
            q.update(o); s.parts.append(q)
    def dome(s, r=.10): e, k = s.b.J['eyes'], s.b.hp.get('s', 1.); return cyl(e + A(0, 0, .014), e + A(0, 1, .014), (0, 0, -1), r * k, el=(.030 * k, r * k))
    def hair(s, VF, name='hair', opt=1, dens=.85, skin='rigidhead', **k): s.add(name, VF, 'hair', skin, opt=opt, charts=[(s.dome(), dens)], paint=paint_hair(s.b), **{'w': 1.1, 'w1': 9., 'aomin': .5, 't1': 90, **k})
    def cap(s, opt=2, under=None): (d, br) = s.H.cap_(); s.add('cap', d, 'hat', 'rigidhead', opt=opt, w=1.0, w1=9., t1=46, charts=[(s.dome(), .6)], paint=paint_hat(s.b), aomin=.5); s.add('brim', br, 'hat', 'rigidhead', opt=opt, w=1.6, w1=9., t1=18); s.hair(under or s.H.short(top=.004, side=.006, lift=0), 'caphair', opt, .6, t1=24)
    def shades(s, lens=True, opt=3, **k): s.add('glasses', s.H.glasses(lens, **k), 'black', 'rigidhead', opt=opt, t1=14, raw=True, tuck=0, keep=lambda v: v[:, 0] < 9)
    def beard(s, opt=4, **k): s.add('beard', s.H.beard(**k), 'hair', 'head', opt=opt, w=1.4, t1=26, charts=[(cyl(s.b.J['eyes'], s.b.J['eyes'] + A(0, 1, 0), (0, 0, -1), .084), .8)], paint=paint_hair(s.b), aomin=.35)
    def phone(s): # carried in the right hand while filming; hidden otherwise
        b = s.b; fr = b.handframe(); c = b.J['wrist'] + fr @ (A(-.004, .105, -.030) * b.hs); f = lambda P: box(P, c, (.0045, .076, .037), .003, np.stack([fr[:, 2], fr[:, 0], fr[:, 1]], 1)); s.add('phone', mesh(f, c - .10, c + .10, .0035), 'phone', 'handR', w=1.2, opt=6, t1=12, keep=lambda v: v[:, 0] > -9, tuck=0)
    def bagged(s): # bag parts of the wardrobe become option 5
        for p in s.parts:
            if p['name'] in ('bag', 'bagstrap', 'pack', 'strapR', 'strapL'): p.update(opt=5, t1=dict(bag=24, pack=44).get(p['name'], 14), w=.5)

def man_tee():
    s = Figure('man_tee', Body('m', 1.78)); d = s.d; d.trousers(); d.top(ease=.004); s.skin(stubble=.14); s.shoes(); s.wear(bottom=dict(paint='denim'), top=dict(paint='top')); s.hair(s.H.short()); s.cap(); s.shades(); s.phone(); return s
def man_polo():
    b = Body('m', 1.75, w=1.08, belly=.55, head=dict(s=1., fat=.6, nose=1.1, brow=1.05, age=.3, crown=.99), neckr=.0625); s = Figure('man_polo', b); d = s.d; d.trousers(ease=((0, .010), (.12, .012), (.30, .013), (.46, .017), (.60, .017), (.75, .022), (1, .026)), seat=.011); t = d.top(ease=.010, sleeve=.66, neck=(.074, .072), hem=.50); d.collar(t, (.071, .070), stand=.020, back=.038, front=.058, gap=20)
    s.skin(line='receding', stubble=.10, age=.45); s.shoes('plain'); pl = placket(b, b.y(.765), b.y(.838), n=3); s.wear(bottom=dict(paint='denim', args=dict(chino=True, fade=0)), top=dict(paint='top', args=dict(collar=0, front=pl))); s.hair(s.H.short('receding', top=.011, side=.0055, back=.007, lift=.004)); s.cap(); s.shades(w=.0275, h=.0205); s.phone(); return s
def man_jacket():
    b = Body('m', 1.81, w=.97, head=dict(s=.99, nose=1.05, jaw=.96, chin=1.1)); s = Figure('man_jacket', b); d = s.d; d.trousers(ease=((0, .008), (.12, .008), (.30, .008), (.46, .010), (.60, .010), (.75, .014), (1, .018)), hem=.038, long=1.004); d.top(ease=.002, hem=.515); j = d.top('jacket', 'jacket', ease=.012, hem=.500, sleeve=1.97, sw=.006, neck=(.083, .082), open_=(.026, .022, .038), long=1.05, wide=1.03, bend=.5, gap=.006, seed=5); d.collar(j, (.079, .078), stand=.022, back=.046, front=.070, gap=30, spread=.05, name='jcollar')
    s.skin(stubble=.18); s.shoes(); s.wear(bottom=dict(paint='denim', args=dict(fade=.25)), top=dict(paint='top'), jacket=dict(paint='top', args=dict(collar=0, rib=False, cuff=.045)), jcollar=dict(w=1.)); s.hair(s.H.short(top=.034, side=.012, back=.014, lift=.012, curl=.007, tex=.8)); s.cap(); s.shades(r=.016, w=.0245, h=.0235); s.beard(); s.phone(); return s
def man_shirt():
    b = Body('m', 1.84, w=1.03, head=dict(nose=.95, brow=1.1, jaw=1.04)); s = Figure('man_shirt', b); d = s.d; d.trousers(hem=.300, ease=((0, .012), (.12, .016), (.30, .020), (.46, .026), (.60, .028), (1, .028)), long=1.0); t = d.top(ease=.012, hem=.480, sleeve=1.22, sw=.008, neck=(.074, .072), long=1.035, wide=1.03, bend=.3, tail=.045); d.collar(t, (.071, .070), gap=26); d.add('cuffsR', *d.cuffs(1.20, .046, .008), 'top', chart=None, hem=0)
    s.skin(True, stubble=.20); s.shoes(sock=.15); pl = placket(b, b.y(.47), b.y(.838), n=8, w=.015); s.wear(bottom=dict(paint='denim', args=dict(chino=True, fade=0)), top=dict(paint='top', args=dict(collar=0, front=pl, rib=False))); s.hair(s.H.short(top=.026, side=.009, lift=.014, part=.03)); s.beard(); s.shades(); s.cap(); s.phone(); return s
def old_man():
    b = Body('m', 1.70, w=1.06, belly=.85, stoop=1., head=OH); s = Figure('old_man', b); d = s.d; d.trousers(waist=.622, seat=.013, ease=((0, .014), (.12, .018), (.30, .022), (.46, .026), (.60, .026), (.75, .030), (1, .032))); t = d.top(ease=.016, hem=.619, sleeve=.80, sw=.010, neck=(.074, .072), tuck=1, long=1.02, bend=.3); d.collar(t, (.071, .070), gap=24); d.belt(b.y(.608))
    s.skin(line='bald', stubble=.06, age=1., browt=1.25, brow=.62); s.shoes('plain'); pl = placket(b, b.y(.625), b.y(.838), n=6, w=.015); s.wear(bottom=dict(paint='denim', args=dict(chino=True, fade=0)), top=dict(paint='top', args=dict(collar=0, front=pl, rib=False))); H = s.H.short('bald', top=.004, side=.010, back=.012, lift=0); s.hair(H, opt=0, t1=60)
    s.add('coppola', s.H.coppola(), 'hat', 'rigidhead', opt=2, w=1.2, w1=1.6, t1=54, charts=[(s.dome(), .7)], paint=paint_plain(b, {}, .06)); s.shades(False, w=.0235, h=.0175, r=.008); s.phone(); return s
def teen():
    b = Body('m', 1.73, w=.93, arm=.92, leg=.94, head=dict(s=.97, brow=.6, nose=.85, jaw=.94, low=.95, chin=.95, eye=1.05), neckr=.055); s = Figure('teen', b); d = s.d; d.trousers(hem=.275, ease=((0, .012), (.12, .018), (.30, .024), (.46, .030), (.60, .032), (1, .032)), long=1.0); t = d.top(ease=.020, hem=.490, sleeve=1.98, sw=.012, neck=(.080, .078), long=1.06, wide=1.03, bend=.8, gap=.007); d.hood(t); d.backpack()
    s.skin(True); s.shoes(sock=.17, soles=1.25); s.wear(bottom=dict(paint='denim', args=dict(chino=True, fade=0, pockets=False)), top=dict(paint='top', args=dict(collar=0, rib=False, cuff=.050)), pack=dict(paint=paint_plain(b, {}, .05))); s.bagged(); s.hair(s.H.short(top=.036, side=.015, back=.016, lift=.004, curl=.008, tex=.7)); s.cap(); s.shades(r=.010); s.phone(); return s
def woman_tee():
    b = Body('f', 1.67, bust=.95, neckr=.0535, head=FH); s = Figure('woman_tee', b); d = s.d; d.trousers(ease=((0, .004), (.12, .004), (.30, .003), (.46, .003), (.75, .004), (1, .006)), hem=.052, long=1.012, bend=.3); d.top(ease=.0, hem=.535, sleeve=.40, neck=(.086, .092), nz=.012, long=1.04); d.bag()
    s.skin(female=True, line='woman', lips=.66, neckline=.10); s.shoes(); s.wear(bottom=dict(paint='denim', args=dict(fade=.22)), top=dict(paint='top', args=dict(collar=.010)), bag=dict(paint=paint_plain(b, {}, .06))); s.bagged(); s.hair(s.H.long(.27), skin='hair', t1=120); s.hair(s.H.pony(), 'pony', 2, .6, skin='hair', t1=100); s.shades(w=.0285, h=.0245, r=.014); s.phone(); return s
def woman_dress():
    b = Body('f', 1.69, w=.97, bust=.85, neckr=.0525, head={**FH, 'nose': .62, 'cheek': .9, 'jaw': .87}); s = Figure('woman_dress', b); d = s.d; t = d.top(hem=.300, flare=.26, ease=.002, sleeve=.30, sw=.010, neck=(.094, .100), nz=.022, taper=.55, bend=.06, long=1.0, wide=1.0, steps=140); 
    s.barefoot = True; s.skin(True, feet=True, female=True, line='woman', lips=.60, neckline=.12); s.shoes('plain', low=1., top=.86, soles=.6); s.wear(top=dict(paint='top', args=dict(collar=.008, rib=False))); s.hair(s.H.bun(), t1=96); s.hair(s.H.long(.22), 'hathair', 2, .6, skin='hair', t1=70); h = s.H.sunhat(); s.add('sunhat', h[0], 'light', 'rigidhead', opt=2, w1=1.5, t1=84, raw=True, tuck=0, island=4); s.add('hatunder', h[1], 'light', 'rigidhead', opt=2, w1=1.5, t1=0, raw=True, tuck=0, island=4, shade=1); s.add('ribbon', h[2], 'black', 'rigidhead', opt=2, w1=1.5, t1=0, raw=True, tuck=0, island=4); s.shades(w=.0290, h=.0250, r=.017); s.phone(); return s
def woman_cardi():
    b = Body('f', 1.64, w=1.07, bust=1.1, belly=.18, neckr=.0550, head={**FH, 'fat': .5, 'age': .15, 'nose': .85, 'jaw': .95}); s = Figure('woman_cardi', b); d = s.d; d.trousers(ease=((0, .008), (.12, .010), (.30, .012), (.46, .018), (.60, .020), (.75, .026), (1, .030))); d.top(ease=.004, hem=.520, sleeve=.35, neck=(.080, .092), nz=.012); d.top('jacket', 'jacket', ease=.012, hem=.470, sleeve=1.90, sw=.008, neck=(.088, .090), open_=(.040, .030, .030), long=1.05, wide=1.03, bend=.2, gap=.006, seed=6); d.bag(y0=.535)
    s.skin(female=True, line='woman', lips=.62, age=.3, neckline=.10); s.shoes('plain', low=.6); s.wear(bottom=dict(paint='denim', args=dict(chino=True, fade=0)), top=dict(paint='top', args=dict(collar=.010)), jacket=dict(paint='top', args=dict(collar=.016, cuff=.050)), bag=dict(paint=paint_plain(b, {}, .06))); s.bagged(); s.hair(s.H.bob(), t1=110); s.hair(s.H.short('woman', top=.026, side=.012, back=.014, lift=.012, part=-.03), 'pixie', 2, .6); s.shades(w=.0275, h=.0235, r=.012); s.phone(); return s
def old_woman():
    b = Body('f', 1.58, w=1.12, bust=1.1, belly=.45, stoop=.8, neckr=.0560, head={**FH, 's': .95, 'fat': .9, 'age': .9, 'nose': 1.0, 'nosew': 1., 'lips': .85, 'eye': 1.}); s = Figure('old_woman', b); d = s.d; d.skirt(waist=.62, hem=.265, flare=.10, bend=.12); d.top(ease=.008, hem=.545, sleeve=.62, neck=(.076, .078), nz=.006); d.top('jacket', 'jacket', ease=.014, hem=.495, sleeve=1.93, sw=.009, neck=(.084, .086), open_=(.020, .030, .024), long=1.03, wide=1.02, bend=.2, gap=.006, seed=7); d.bag(size=(.120, .095, .045), y0=.56)
    s.barefoot = True; s.skin(True, feet=True, female=True, line='woman', lips=.70, age=1., brow=.55); s.shoes('plain', low=.5); s.wear(bottom=dict(paint=paint_plain(b, dict(hem=.265 * 1.58))), top=dict(paint='top', args=dict(collar=.012)), jacket=dict(paint='top', args=dict(collar=.016, cuff=.045)), bag=dict(paint=paint_plain(b, {}, .06))); s.bagged(); s.hair(s.H.short('woman', top=.030, side=.022, back=.024, lift=.006, curl=.010, tex=.4)); s.shades(False, w=.0255, h=.0210, r=.012); s.phone(); return s
def boy():
    b = Body('k', 1.32, neckr=.043, head=KH); s = Figure('boy', b); d = s.d; d.trousers(hem=.270, waist=.565, ease=((0, .010), (.12, .014), (.30, .018), (.46, .022), (.60, .024), (1, .024)), long=1.0, seat=.009); d.top(ease=.010, hem=.470, sleeve=.72, sw=.006, neck=(.078, .078), long=1.03); s.skin(True, brow=.5, lips=.72, neckline=.085); s.shoes(sock=.12); s.wear(bottom=dict(paint='denim', args=dict(chino=True, fade=0)), top=dict(paint='top', args=dict(collar=.013))); s.hair(s.H.short(top=.022, side=.013, back=.014, lift=-.002)); s.cap(); s.phone(); return s
def girl():
    b = Body('k', 1.24, neckr=.041, head={**KH, 'jaw': .89, 'lips': 1.08, 'nose': .40}); s = Figure('girl', b); d = s.d; d.trousers(hem=.10, waist=.565, ease=((0, .004), (.3, .003), (.6, .003), (1, .004)), long=1.01, seat=.006); d.top(hem=.400, flare=.24, ease=.004, sleeve=.45, sw=.006, neck=(.080, .082), taper=.6, bend=.08); s.skin(True, female=True, brow=.5, lips=.64, line='woman', neckline=.09); s.shoes(sock=.10); s.wear(bottom=dict(paint=paint_plain(b, {})), top=dict(paint='top', args=dict(collar=.009))); s.hair(s.H.pony(.15, at=(.074, .010, .050), two=1, r=.018), t1=110); s.hair(s.H.long(.20), 'long', 2, .6, skin='hair', t1=90); s.phone(); return s
CAST = dict(man_tee=man_tee, man_polo=man_polo, man_jacket=man_jacket, man_shirt=man_shirt, old_man=old_man, teen=teen, woman_tee=woman_tee, woman_dress=woman_dress, woman_cardi=woman_cardi, old_woman=old_woman, boy=boy, girl=girl)
