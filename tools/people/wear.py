# Garments: a loose start shape around the body is cut open and draped by the cloth solver. Every function returns a part: dict(V, F, mat, chart ...).
from core import *; from body import Body; from cloth import sheet, drape, Skin
UP = lambda P: np.tile([0., 1., 0.], (len(P), 1))
BOX = lambda b, y0, y1, x=.62, z=.34: ((-x, y0, -z), (x, y1, z))

class Dress:
    """Dresses one body: keeps the stack of layers that the next garment collides with."""
    def __init__(s, b, h=.0075):
        s.b, s.h, s.parts = b, h, []; m = mirror; s.shoe = lambda P: np.minimum(b.sole_(m(P)), b.upper_(m(P))); s.field = lambda P: np.minimum(b.skin(P), s.shoe(P)); s.grid()
    def grid(s): s.G = Grid(s.field, (-.78, -.02, -.36), (.78, s.b.H + .08, .36), .0085)
    def over(s, f, gap=.002): # following garments lie on top of f
        g = s.field; s.field = lambda P: np.minimum(g(P), f(P) - f32(gap)); s.grid()
    def add(s, name, V, F, mat, **k): q = dict(name=name, V=V, F=F, mat=mat, **k); s.parts.append(q); return q

    # ---- tops. fit: extra width; hem, neck in stature fractions; sleeve: share of the arm (1 = elbow, 2 = wrist)
    def top(s, name='top', mat='top', ease=.0, hem=.505, sleeve=.62, sw=0., neck=(.0745, .0715), nz=.004, flare=0., wide=1.02, long=1.02, bend=.16, gap=.0045, open_=None, steps=110, taper=1., tuck=0., straps=None, seed=1, over=True, **kw):
        b, J_ = s.b, s.b.J; g, w = b.g, b.w; H = b.H; k = b.kind; S, E, W_ = J_['shoulder'], J_['elbow'], J_['wrist']; y = b.y; T = np.array(b.torso_loft.T); y0, y1 = y(hem - .03), y(.872 if k != 'k' else .852)
        # sections: the body's own outline, but below the chest the cloth hangs from the widest part above it
        n = len(T); a0, L = b.torso_loft.a[1], b.torso_loft.L; ys = np.linspace(y0, y1, 40); chest = y(.735 if k != 'k' else .71); yh = y(.528 if k != 'k' else .505); tt = lambda v, c: np.interp((max(v, yh) - a0) / L, np.linspace(0, 1, n), T[:, c]); keys = []; bel = b.belly * .062 * g; bu = b.bust * .030 * g
        for v in ys:
            q = [tt(v, c) for c in range(7)]; f = v / H; hang = float(ss(chest + .06, chest - .10, v)) * taper; cx, cf, cb = [tt(chest, c) for c in (2, 4, 5)]; bf = bel * math.exp(-((v - y(.60)) / (.13 * g)) ** 2) + bu * math.exp(-((v - y(.712)) / (.06 * g)) ** 2) + (bu * .8 * float(ss(y(.72), y(.66), v)))
            e = .012 * g + ease * (.35 + .65 * float(ss(y(.84), y(.74), v))) + flare * max(0., (y(.62) - v)) ; ax = max(q[2], cx * hang); af = max(q[4] + bf, cf * hang * (1.02 if not b.bust else 1)); ab = max(q[5], cb * hang * .98)
            if tuck: u = float(ss(y(hem) + .004, y(hem) + .075, v)); m_ = .017 - e; ax, af, ab = [i_ + m_ + (o_ - i_ - m_) * u for i_, o_ in ((q[2], ax), (q[4] + bf, af), (q[5], ab))]
            keys.append(((v - y0) / (y1 - y0), 0, q[1], ax + e, ax + e, af + e, ab + e, 2.35))
        tor = Loft((0, y0, 0), (0, y1, 0), keys); ar = g * b.arm; tz = lambda Q: cap(Q, J_['neck'] + A(.030 * g, .024 * g, -.004), S + A(-.026 * g, .016 * g, .002), .030 * g + .010, .034 * g + .012 + ease * .4)
        su = Loft(S + (E - S) * -.10, E, [(0, 0, 0, .030 * ar, .030 * ar, .034 * ar, .034 * ar, 2), (.25, 0, 0, .049 * ar + .010 + sw * .5, .051 * ar + .010 + sw * .5, .055 * ar + .010 + sw * .5, .055 * ar + .010 + sw * .5, 2), (.6, 0, 0, .045 * ar + .012 + sw, .046 * ar + .012 + sw, .050 * ar + .012 + sw, .050 * ar + .012 + sw, 2), (1, 0, 0, .040 * ar + .012 + sw, .040 * ar + .012 + sw, .044 * ar + .012 + sw, .044 * ar + .012 + sw, 2)], b.pn)
        sf = Loft(E, W_, [(0, 0, 0, .040 * ar + .012 + sw, .040 * ar + .012 + sw, .044 * ar + .012 + sw, .044 * ar + .012 + sw, 2), (.5, 0, 0, .034 * ar + .010 + sw * .8, .034 * ar + .010 + sw * .8, .040 * ar + .010 + sw * .8, .038 * ar + .010 + sw * .8, 2), (1, 0, 0, .026 * ar + .006 + sw * .35, .026 * ar + .006 + sw * .35, .031 * ar + .006 + sw * .35, .031 * ar + .006 + sw * .35, 2)], b.pn)
        def f0(P):
            Q = mirror(P); d = smin(tor(P), tz(Q), .035 * g)
            if sleeve > 0: q = su(Q); q = smin(smin(q, sf(Q), .006), ell(Q, E, A(1, 1, 1) * (.043 * ar + .011 + sw)), .01) if sleeve > 1 else q; d = smin(d, q, .028)
            return d
        a0_, a1_ = unit(E - S), b.a1; N = J_['neck']; ax = unit(J_['eyes'] + A(0, -.05, .02) - N); rx, rz = neck[0] * g, neck[1] * g
        def cneck(P): q = P - (N + A(0, 0, -nz)); t = q @ ax; r = q - t[:, None] * ax; return np.minimum((1 - np.sqrt((r[:, 0] / rx) ** 2 + (r[:, 2] / rz) ** 2)) * min(rx, rz), t + .075 * g)
        def cslv(P):
            Q = mirror(P)
            if sleeve <= 0: q = Q - (S + A(-.012 * g if straps is None else straps, 0, 0)); return np.minimum(q @ unit([1, .10, 0]), P[:, 1] - y(.742 if k != 'k' else .72))
            a, d, l = (S, a0_, np.linalg.norm(E - S) * sleeve) if sleeve <= 1 else (E, a1_, np.linalg.norm(W_ - E) * (sleeve - 1)); q = Q - a; t = q @ d; r = np.linalg.norm(q - t[:, None] * d, axis=1); return np.minimum(np.minimum(t - l, .13 - r), Q[:, 0] - S[0] - .002)
        cuts = [lambda P: y(hem) - P[:, 1] + (0 if not kw.get('tail') else kw['tail'] * (np.abs(P[:, 0]) / .19) ** 2 - kw['tail'] * .5), cneck, cslv]
        if open_: cuts.append(lambda P: np.where(P[:, 2] < 0, open_[0] + open_[1] * ss(y(.70), y(.83), P[:, 1]) + open_[2] * ss(y(.62), y(hem), P[:, 1]) - np.abs(P[:, 0]), -1).astype(f32))
        V, F = sheet(f0, cuts, *BOX(b, y(hem) - .05, y(.93), .60), s.h)
        def grain(P): Q = np.abs(P[:, 0]); k1 = ss(S[0] - .01, S[0] + .05, Q)[:, None] * (1 if sleeve > 0 else 0); t = ss(E[0] - .03, E[0] + .03, Q)[:, None]; d = a0_ * (1 - t) + a1_ * t; d = d * np.stack([np.sign(P[:, 0]), np.ones(len(P)), np.ones(len(P))], 1); q = UP(P) * (1 - k1) + d * k1; return q / np.linalg.norm(q, axis=1)[:, None]
        yk = (cneck(V) > -.020 * g) | ((np.abs(V[:, 0]) < S[0] - .02 * g) & (V[:, 1] > y(.80)) & (sleeve <= 0)); hold = np.zeros(len(V))
        if open_: hold = ss(y(.80), y(.83), V[:, 1]) * 1.
        if tuck: # tucked in at the belt
            hold = np.maximum(hold, ss(y(hem) + .045, y(hem) + .015, V[:, 1]))
        W = drape(V, F, s.G, grain, wide, long, np.where(yk)[0], hold, kh=.25, gap=gap, bend=bend, steps=steps, seed=seed)
        if over: s.over(Skin(W, F))
        r = s.add(name, W, F, mat, V0=V, f0=f0, chart='torso', cneck=cneck, hem=y(hem), sleeve=sleeve, layer=1); return r

    # ---- trousers, shorts, leggings. rows: (share of the leg from hip to sole, extra radius)
    def trousers(s, name='bottom', mat='bottom', waist=.590, hem=.038, ease=((.0, .010), (.12, .011), (.30, .011), (.46, .015), (.60, .015), (.75, .021), (1, .024)), wide=1.0, long=1.002, bend=.35, gap=.004, steps=120, seed=2, seat=.010, over=True, stack=1., crease=0.):
        b, J_ = s.b, s.b.J; g, y = b.g, b.y; r = g * b.leg; H_, K, An = J_['hip'], J_['knee'], J_['ankle'] * A(1, 0, 1); e = lambda t: np.interp(t, *np.array(ease).T); B = dict([(0., (.054, .054, .054, .054)), (.12, (.077, .083, .083, .088)), (.30, (.071, .081, .084, .086)), (.46, (.055, .059, .064, .058)), (.60, (.054, .055, .049, .064)), (.75, (.042, .043, .040, .052)), (.89, (.034, .034, .039, .043)), (1., (.034, .034, .040, .044))])
        top = H_ + A(0, .03, 0); L = Loft(top, An, [(t, 0, 0, *[q * r + e(t) for q in v], 2.1) for t, v in B.items()])
        def f0(P): Q = mirror(P); d = smin(b.torso(P) - f32(seat), L(Q), .032 * g); return d
        cr = b.y(.470 if b.kind != 'k' else .445); hm = hem * b.H
        cuts = [lambda P: P[:, 1] - y(waist) + .10 * P[:, 2] * 0, lambda P: hm - P[:, 1]]; V, F = sheet(f0, cuts, *BOX(b, max(hm - .03, .0), y(waist) + .05, .34), s.h)
        lg = 1 + (long - 1) * (ss(cr, cr - .12, V[:, 1]) * (1 + stack * .5 * ss(.32 * g, .12 * g, V[:, 1]))); W = drape(V, F, s.G, UP, wide, lg, np.where(V[:, 1] > y(waist) - .03)[0], None, gap=gap, bend=bend, steps=steps, seed=seed, floor=.012)
        if over: s.over(Skin(W, F))
        return s.add(name, W, F, mat, V0=V, f0=f0, chart='legs', hem=hm, waist=y(waist), layer=0, long=hem < .2)

    # ---- skirts: a cone that hangs in folds from the waist
    def skirt(s, name='bottom', mat='bottom', waist=.60, hem=.30, flare=.22, wide=1.0, bend=.04, gap=.005, steps=130, seed=3, over=True, a=None):
        b, y, g = s.b, s.b.y, s.b.g; T = b.torso_loft; hip = y(.520 if b.kind != 'k' else .49); y1, y0 = y(waist) + .03, hem * b.H - .03; keys = []
        for v in np.linspace(y0, y1, 24):
            q = [np.interp(min(max((max(v, hip) - T.a[1]) / T.L, 0), 1), np.linspace(0, 1, len(T.T)), T.T[:, c]) for c in range(7)]; e = .009 + flare * max(0, hip + .03 - v) ; bl = b.belly * .055 * g * math.exp(-((v - y(.60)) / (.13 * g)) ** 2); keys.append(((v - y0) / (y1 - y0), 0, q[1], q[2] + e, q[2] + e, q[4] + e + bl, q[5] + e, 2.2))
        L = Loft((0, y0, 0), (0, y1, 0), keys); f0 = lambda P: smin(L(P), b.torso(P) - f32(.008), .02); f1 = lambda P: np.maximum(f0(P), hem * b.H - .02 - P[:, 1]).astype(f32); V, F = sheet(f1, [lambda P: P[:, 1] - y(waist), lambda P: hem * b.H - P[:, 1]], *BOX(b, hem * b.H - .05, y(waist) + .05, .5, .5), s.h)
        W = drape(V, F, s.G, UP, wide, 1.0, np.where(V[:, 1] > y(waist) - .025)[0], None, gap=gap, bend=bend, steps=steps, seed=seed)
        if over: s.over(Skin(W, F))
        return s.add(name, W, F, mat, V0=V, f0=f0, chart='torso', hem=hem * b.H, layer=0)

    # ---- things that lie on the clothes
    def nrm(s, P, e=.004): n = grad(s.field, P, e); l = np.linalg.norm(n, axis=1)[:, None]; r = P * A(1, 0, 1); r /= np.linalg.norm(r, axis=1)[:, None] + 1e-9; return np.where(l > .25, n / np.maximum(l, 1e-9), r)
    def project(s, P, off, lo=-.03, hi=.03, it=8):
        for _ in range(it): n = s.nrm(P); P = P - np.clip(s.field(P.astype(f32)) - off, lo, hi)[:, None] * n
        return P, n
    def strip(s, path, width, t=.004, off=.003, loop=False, n=48, nv=4, tight=30): # band along a path, pulled tight over the clothes
        from scipy.interpolate import CubicSpline; K = np.array(path, float); K = np.concatenate([K, K[:1]]) if loop else K; l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]); C = CubicSpline(l, K, bc_type='periodic' if loop else 'natural')(np.linspace(0, l[-1], n))
        for i in range(tight):
            q = C.copy(); q[1:-1] = .5 * C[1:-1] + .25 * (C[2:] + C[:-2]); 
            if loop: q[0] = q[-1] = .5 * C[0] + .25 * (C[1] + C[-2])
            f = s.field(q.astype(f32)) - off; n_ = s.nrm(q); m = f < 0 if not loop else f < 9; C = np.where((m & (np.arange(n) > 0) & (np.arange(n) < n - 1) | (m & loop))[:, None], q - np.clip(f, -.03, .03)[:, None] * n_, q); 
            if loop: C[0] = C[-1]
        T = np.gradient(C, axis=0); 
        if loop: T[0] = T[-1] = C[1] - C[-2]
        T /= np.linalg.norm(T, axis=1)[:, None]; n_ = smooth_line(s.nrm(C, .008), loop); S = np.cross(T, n_); S /= np.linalg.norm(S, axis=1)[:, None]; v = np.linspace(-.5, .5, nv); P = (C[:, None] + S[:, None] * (v * width)[None, :, None]).reshape(-1, 3); f = s.field(P.astype(f32)) - off * .7; g = np.repeat(n_, nv, 0); P = P - np.clip(f, -.02, .004)[:, None] * g; V, F = slab(lambda a, b: P, n, nv, t, loop)
        if (normals(P, np.stack([[i * nv, (i + 1) * nv, i * nv + 1] for i in range(n - 1)]))[:-nv:nv] * n_[:-1]).sum() < 0: F = F[:, ::-1]
        return V, F
    def neckline(s, neck, nz=.004): J_, g = s.b.J, s.b.g; N = J_['neck'] + A(0, 0, -nz); ax = unit(J_['eyes'] + A(0, -.05, .02) - J_['neck']); Z = unit(A(0, 0, 1) - ax * ax[2]); X = A(1, 0, 0); r = lambda f: 1 / np.sqrt((np.sin(f) / (neck[0] * g)) ** 2 + (np.cos(f) / (neck[1] * g)) ** 2); D = lambda f: np.sin(f)[:, None] * X + np.cos(f)[:, None] * Z; return N, ax, r, D
    def rim(s, f, neck, nz, f0): # height of the garment along the neck cylinder
        N, ax, r, D = s.neckline(neck, nz); t = np.linspace(.09, -.10, 96); P = N + D(f)[:, None] * r(f)[:, None, None] + t[None, :, None] * ax; d = f0(P.reshape(-1, 3).astype(f32)).reshape(len(f), -1); i = np.argmax(d < .004, 1); return t[i]
    def collar(s, top, neck=(.070, .070), nz=.004, stand=.026, back=.042, front=.066, gap=24, spread=.10, t=.0022, name='collar', flat=.008): # stand and fall of a shirt or polo collar
        g = s.b.g; u0 = np.linspace(-1, 1, 49); f_ = u0 * math.radians(180 - gap); h = nd1(s.rim(f_, neck, nz, top['f0'])); N, ax, r, D = s.neckline(neck, nz)
        def fn(u, v):
            u = u * 2 - 1; w = np.clip((v - .48) / .52, 0, 1); a = u * math.radians(180 - gap) + np.sign(u) * spread * w * np.abs(u) ** 6; k = np.abs(u) ** 2.2; b0 = np.interp(u, u0, h); hs = stand * g * (1 - .25 * k); hf = (back + (front - back) * np.abs(u) ** 5) * g; q = np.clip(v / .40, 0, 1); fo = ss(.36, .52, v); tt = b0 - .004 + hs * q - hf * w + .0025 * np.sin(np.clip((v - .36) / .16, 0, 1) * math.pi); rr = r(a) - .003 + fo * flat * g + w * (.010 + .018 * k) * g; return N + D(a) * rr[:, None] + ax * tt[:, None]
        P = fn(*[q.ravel() for q in np.meshgrid(np.linspace(0, 1, 49), np.linspace(0, 1, 13), indexing='ij')]).reshape(49, 13, 3); Q = P[:, 5:].reshape(-1, 3); 
        kw_ = np.tile(ss(5, 12, np.arange(5, 13)), 49)
        for _ in range(6): d = s.field(Q.astype(f32)); n = s.nrm(Q); Q = Q - np.clip(d - .0075, -.014, .012 * kw_)[:, None] * n
        P[:, 5:] = Q.reshape(49, 8, 3); V, F = slab(lambda u, v: P.reshape(-1, 3), 49, 13, t); c = V.mean(0); 
        if (normals(V, F)[:49 * 13] * (V[:49 * 13] - N)).sum() < 0: F = F[:, ::-1]
        return s.add(name, V, F, top['mat'], chart=None, hem=0)
    def hood(s, top, neck=(.088, .086), nz=.006, mat='top'):
        b, g = s.b, s.b.g; f_ = np.radians(np.linspace(-168, 168, 29)); h = nd1(s.rim(f_, neck, nz, top['f0'])); N, ax, r, D = s.neckline(neck, nz); k = (1 + np.cos(f_)) / 2; R = (.013 + .015 * k) * g; P = N + D(f_) * (r(f_) + .010 * g + .010 * k * g)[:, None] + ax * (h + .012 * g + .010 * k * g)[:, None]
        def f(Q):
            d = cap(Q, P[0], P[1], R[0], R[1])
            for i in range(1, 28): d = smin(d, cap(Q, P[i], P[i + 1], R[i], R[i + 1]), .006)
            q = local(Q, N + A(0, -.040, .098) * g, rot(x=-22)); e = ell(q, A(0, 0, 0), A(.098, .075, .040) * g); d = smin(d, e, .035 * g); t = (Q - N) @ ax.astype(f32); rad = np.linalg.norm(Q - N - t[:, None] * ax, axis=1); d = smax(d, (neck[0] * g * .90 - rad).astype(f32), .012); return d - .0035 * noise((Q * A(1, .7, 1)).astype(f32), A(26, 26, 26), 4) - .0018 * noise(Q, A(60, 40, 60), 7)
        V, F = mesh(f, N + A(-.17, -.17, -.17), N + A(.17, .12, .20), .005); s.over(f); return s.add('hood', V, F, mat, chart='neck', hem=0)
    def belt(s, y, width=.034, mat='leather', buckle=True):
        g = s.b.g; a = np.linspace(0, 2 * math.pi, 25)[:-1]; q = np.stack([np.sin(a) * .20 * s.b.w * g, np.full(24, y), -np.cos(a) * .16 * s.b.w * g], 1)
        for _ in range(12): d = s.field(q.astype(f32)); n = s.nrm(q); n[:, 1] = 0; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; q = q - np.clip(d - .004, -.03, .03)[:, None] * n
        s.add('belt', *s.strip(q, width, .004, .0035, True, 49, 3, 0), mat, chart=None, hem=0)
        if buckle: z = q[0]; f = lambda P: smax(box(P, z + A(0, 0, -.003), (.021, .021, .0035), .003), -box(P, z + A(.003, 0, -.003), (.012, .013, .01), .002), .001); s.add('buckle', *mesh(f, z - .04, z + .04, .0022), 'light', chart=None, hem=0)
    def backpack(s, mat='hat'):
        b, g, y = s.b, s.b.g, s.b.y; bz = -s.field(np.array([[0, y(.74), .5]], f32))[0] + .5; 
        for z in np.linspace(.35, .05, 61):
            if s.field(np.array([[0, y(.73), z]], f32))[0] < .008: bz = z; break
        c = A(0, y(.715), bz + .072 * g); f = lambda P: smin(smin(box(P, c, (.140 * g, .205 * g, .068 * g), .05 * g), box(P, c + A(0, -.075, .070) * g, (.112 * g, .100 * g, .032 * g), .024 * g), .012), ell(P, c + A(0, .12, .01) * g, A(.125, .10, .066) * g), .03) - .0040 * noise(P, A(18, 22, 18), 3) - .0018 * noise(P, A(48, 40, 48), 5); s.add('pack', *mesh(f, c - A(.18, .27, .10), c + A(.18, .27, .14), .006), mat, chart='pack', hem=0)
        k = A(1, 0, 1); 
        for sg in (1, -1): s.add('strap' + 'RL'[sg < 0], *s.strip([A(.070 * g * sg, y(.840), bz + .020), A(.082 * g * sg, y(.862), .015), A(.092 * g * sg, y(.800), -.125 * g), A(.118 * g * sg, y(.720), -.140 * g), A(.165 * g * sg, y(.660), -.060 * g), A(.160 * g * sg, y(.630), .070 * g), A(.110 * g * sg, y(.615), bz + .030)], .048 * g, .007, .004, False, 44, 4, 26), mat, chart=None, hem=0)
    def bag(s, side=-1, mat='leather', size=(.115, .085, .036), y0=.545): # strap across the body, bag on the hip
        b, g, y = s.b, s.b.g, s.b.y; w = b.w; c = A(.218 * w * g * side, y(y0), -.035 * g); 
        for _ in range(10): d = s.field(c[None].astype(f32))[0]; c = c + A(side, 0, 0) * (size[2] + .010 - d) * .7
        R = rot(y=-12 * side); f = lambda P: smin(box(P, c, (size[2], size[1], size[0]), .020, R), box(P, c + A(side * .012, .030, 0), (size[2], size[1] * .62, size[0] * 1.02), .018, R), .006) - .0022 * noise(P, A(30, 30, 30), 3); s.add('bag', *mesh(f, c - .16, c + .16, .0055), mat, chart='bag', hem=0, c=c)
        o = R @ A(0, 0, 1); t = c + A(0, size[1] * .72, 0); q = [t - o * size[0] * .9, A(.12 * side * w * g, y(.66), -.14 * g), A(-.02 * side * g, y(.745), -.15 * g), A(-.075 * side * g, y(.812), -.09 * g), A(-.088 * side * g, y(.850), .012), A(-.055 * side * g, y(.79), .13 * g), A(.06 * side * g, y(.68), .14 * g), A(.16 * side * w * g, y(.59), .10 * g), t + o * size[0] * .9]; s.add('bagstrap', *s.strip(q, .016, .0035, .003, False, 60, 3, 40), mat, chart=None, hem=0)
    def cuffs(s, share, width=.034, t=.007, n=14): # rolled sleeve end, right arm: a smooth ring over the cloth, few triangles
        J_ = s.b.J; S, E, W_ = J_['shoulder'], J_['elbow'], J_['wrist']; d = unit(E - S) if share <= 1 else s.b.a1; c = S + (E - S) * share if share <= 1 else E + (W_ - E) * (share - 1); X = unit(np.cross(d, [0, 0, 1])); Y = np.cross(d, X); a = np.linspace(0, 2 * math.pi, n + 1)[:-1]; e = np.cos(a)[:, None] * X + np.sin(a)[:, None] * Y; R = []
        for w in (-.9, -.5, -.1):
            r = np.full(n, .13)
            for _ in range(60): q = c + d * w * width + e * r[:, None]; r = r - np.clip(s.field(q.astype(f32)) - .003, -.02, .02) * .7
            R.append(r)
        r = np.median(R, 0); r = np.minimum(r, np.median(r) * 1.12)
        for _ in range(4): r = .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1))
        rows = [(.02, -.004), (.05, t * .8), (-.12, t * 1.25), (-.86, t * 1.1), (-1.02, t * .5), (-1.0, -.004)]; V = np.concatenate([c + d * w * width + e * (r + o + .0012 * np.sin(a * 3 + 1))[:, None] for w, o in rows]); i = np.arange(n); k = (i + 1) % n; F = np.concatenate([np.concatenate([np.stack([m * n + i, m * n + k, m * n + n + i], 1), np.stack([m * n + k, m * n + n + k, m * n + n + i], 1)]) for m in range(len(rows) - 1)]); N = normals(V, F)
        if (N[2 * n:3 * n] * e).sum() < 0: F = F[:, ::-1]
        return V, F.astype(np.int32)
def nd1(h, k=5): p = np.pad(h, k, 'edge'); return np.convolve(p, np.ones(2 * k + 1) / (2 * k + 1), 'valid')
def smooth_line(n, loop, it=6):
    for _ in range(it): q = n.copy(); q[1:-1] = .5 * n[1:-1] + .25 * (n[2:] + n[:-2]); n = q / np.linalg.norm(q, axis=1)[:, None]
    return n
