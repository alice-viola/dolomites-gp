# Hair, beards, hats, glasses. Everything lives in head coordinates (origin between the eyes at mid skull, metres at head scale 1).
from core import *; from body import Body, head, HEAD
ang = lambda P: np.degrees(np.arctan2(np.abs(P[:, 0]), -P[:, 2] - .0))  # 0 = face, 180 = back of the head
LINE = dict( # hairline height over the angle
    man=((0, .070), (18, .071), (33, .066), (46, .052), (56, .044), (64, .030), (72, .004), (79, -.018), (88, -.016), (93, .012), (100, .026), (112, .018), (124, -.020), (140, -.060), (180, -.078)),
    receding=((0, .083), (14, .084), (30, .096), (42, .090), (54, .058), (64, .032), (72, .004), (79, -.012), (88, -.010), (93, .012), (100, .026), (112, .018), (124, -.020), (140, -.058), (180, -.074)),
    bald=((0, .30), (60, .30), (74, .050), (80, .030), (88, .034), (100, .034), (112, .024), (124, -.018), (140, -.056), (180, -.072)),
    woman=((0, .068), (18, .069), (34, .064), (48, .050), (58, .040), (68, .016), (76, -.010), (86, -.014), (94, .010), (102, .022), (114, .012), (126, -.030), (140, -.066), (180, -.086)))
class Hair:
    def __init__(s, b): s.b, s.o, s.k = b, b.J['eyes'], {**HEAD, **b.hp}['s']; s.low = {**HEAD, **b.hp}['low']; s.hd = lambda Q: head(Q, **{**b.hp, 's': 1., 'ear': 0, 'nose': .5})
    def loc(s, P): return ((P - s.o.astype(f32)) / f32(s.k)).astype(f32)
    def mesh(s, f, lo, hi, h=.0024): V, F = mesh(f, lo, hi, h, 2); L = components(len(V), F); c = np.bincount(L); V, F = compact(V, F[(c[L] > 60)[F[:, 0]]]); return V * s.k + s.o, F
    def line(s, P, kind, jag=.004): a = ang(P); y = np.interp(a, *np.array(LINE[kind]).T); return (y + jag * noise(np.stack([a * np.sign(P[:, 0]) / 7., P[:, 1] * 12, P[:, 2] * 0], 1).astype(f32), A(1, 1, 1)) - P[:, 1]).astype(f32) # > 0 below the hairline
    def root(s, Q, kind, lo=.18, w=.038): return (lo + (1 - lo) * np.maximum(ss(0, w, -s.line(Q, kind, 0)), ss(50, 78, ang(Q)))).astype(f32)
    def strands(s, P, amp=.0016, wave=0., crown=(0, .105, .040), fine=1.): # grooves that run away from the crown
        c = A(*crown); ax = unit([0, .92, .40]); q = P - c; t = q @ ax; r = q - t[:, None] * ax; e2 = np.cross(ax, [1, 0, 0]); th = np.arctan2(r[:, 0], r @ e2); l = np.linalg.norm(q, axis=1); th = th + wave * np.sin(l * 42 + th * 3); R = .075
        a = noise(np.stack([np.cos(th) * R, np.sin(th) * R, l * .10], 1).astype(f32), A(1, 1, 1) * 135 * fine, 3); b = noise(np.stack([np.cos(th) * R, np.sin(th) * R, l * .07], 1).astype(f32), A(1, 1, 1) * 300 * fine, 5); return (amp * (a * .75 + b * .5)).astype(f32)
    # ---- caps of hair that follow the skull. top, side = thickness; lift = fringe that rises above the forehead
    def short(s, kind='man', top=.022, side=.0065, back=.009, lift=.010, part=0., tex=1., curl=0., box_=((-.115, -.12, -.135), (.115, .165, .135))):
        def f(Q):
            d = s.hd(Q); a = ang(Q); y = Q[:, 1]; up = ss(.045, .090, y); sd = np.where(a < 118, side, back) ; t = sd * (1 - up) + top * up + lift * ss(.05, .085, y) * ss(-.045, -.095, Q[:, 2]) * (1 - .5 * ss(.02, .06, np.abs(Q[:, 0]))); t = t * ss(-.085, -.040, y + .0 * a) + .0015
            if part: t = t - .006 * np.exp(-((Q[:, 0] - part) / .004) ** 2) * ss(.06, .09, y)
            if curl: q = Q + .004 * np.stack([noise(Q, A(1, 1, 1) * 60, k) for k in (1, 2, 3)], 1); t = t + curl * (.6 * noise(q.astype(f32), A(1, 1, 1) * 72, 7) + .5 * np.abs(noise(q.astype(f32), A(1, 1, 1) * 115, 8)))
            d = d - (t.astype(f32) + s.strands(Q, .0021 * tex, .10) * ss(.0, .05, y + .06).astype(f32)) * s.root(Q, kind, .14, .034); return smax(d, s.line(Q, kind), .005)
        return s.mesh(f, *box_)
    def long(s, length=.30, vol=.012, wave=.12, front=1., kind='woman', part=.012, width=1.): # loose hair to the shoulders or below
        N = s.b.J['neck']; nk = (N - s.o) / s.k; L = length
        def f(Q):
            M = mirror(Q); y = Q[:, 1]; d = s.hd(Q); a = ang(Q); t = vol * (.8 + .5 * ss(.03, .09, y)) - .007 * np.exp(-((Q[:, 0] - part) / .0045) ** 2) * ss(.05, .09, y); c = smax(d - (t * s.root(Q, kind)).astype(f32), s.line(Q, kind, .002), .010)
            w = width; back = Loft((0, .045, .034), (0, -L, .050), [(0, 0, 0, .074, .074, .040, .070, 2.2), (.25, 0, .002, .086 * w, .086 * w, .034, .070, 2.3), (.50, 0, .006, .094 * w, .094 * w, .020, .062, 2.4), (.75, 0, .016, .098 * w, .098 * w, .014, .046, 2.5), (1, 0, .024, .070 * w, .070 * w, .008, .022, 2.4)])(Q)
            lock = smin(cap(M, A(.066, .040, -.036), A(.082, -.050, -.022), .015, .021), cap(M, A(.082, -.050, -.022), A(.088, -.14, -.030), .021, .024), .02); lock = smin(lock, cap(M, A(.080, -.035, .006), A(.090, -.150, .022), .020, .027), .02); lock = smin(lock, cap(M, A(.072, .035, .014), A(.088, -.060, .028), .017, .022), .02); lock = smin(lock, cap(M, A(.088, -.14, -.030), A(.084, -.03 - L * .80, -.040), .027, .012), .024) if front else smin(lock, cap(M, A(.082, -.050, -.022), A(.078, -.12, .010), .021, .018), .02)
            d = smin(smin(c, back, .022), lock, .018); g = noise(np.stack([Q[:, 0] + .006 * np.sin(y * 45 + Q[:, 0] * 30) * wave * 8, y * .10, Q[:, 2]], 1).astype(f32), A(1, 1, 1) * 120, 3) * .0030 + noise(np.stack([Q[:, 0] + .005 * np.sin(y * 45 + Q[:, 0] * 30) * wave * 8, y * .07, Q[:, 2]], 1).astype(f32), A(1, 1, 1) * 260, 4) * .0014
            k = ss(.05, .0, y).astype(f32); d = d - g.astype(f32) * k - s.strands(Q, .0020, .05) * (1 - k); d = d + (.010 * ss(-L * .72, -L, y) * (1 + noise(np.stack([Q[:, 0] * 90, y * 0, Q[:, 2] * 60], 1).astype(f32), A(1, 1, 1), 9))).astype(f32)
            face = Loft((0, -.13, -.10), (0, .062, -.10), [(0, 0, 0, .058, .058, .08, .062, 2.4), (.5, 0, 0, .062, .062, .08, .058, 2.4), (.85, 0, 0, .054, .054, .08, .040, 2.3), (1, 0, 0, .030, .030, .08, .022, 2.2)])(Q); return smax(d, -face, .008)
        return s.mesh(f, (-.135, -L - .03, -.13), (.135, .155, .155), .0028)
    def bob(s, L=.115, vol=.015, kind='woman', fringe=0., part=-.02): 
        def f(Q):
            M = mirror(Q); y = Q[:, 1]; d = s.hd(Q); t = vol * (.85 + .4 * ss(.03, .09, y)) - .007 * np.exp(-((Q[:, 0] - part) / .0045) ** 2) * ss(.05, .09, y); c = smax(d - (t * s.root(Q, kind)).astype(f32), s.line(Q, kind, .002), .010)
            sh = Loft((0, .055, .012), (0, -L, .010), [(0, 0, 0, .078, .078, .050, .088, 2.3), (.35, 0, 0, .092, .092, .056, .094, 2.4), (.75, 0, 0, .096, .096, .062, .088, 2.5), (1, 0, 0, .086, .086, .060, .074, 2.5)])(Q); d = smin(c, sh, .016); g = noise(np.stack([Q[:, 0], y * .08 + 0, Q[:, 2]], 1).astype(f32), A(1, 1, 1) * 120, 3) * .0030 + noise(np.stack([Q[:, 0], y * .05, Q[:, 2]], 1).astype(f32), A(1, 1, 1) * 260, 4) * .0014; k = ss(.05, .0, y).astype(f32); d = d - g.astype(f32) * k - s.strands(Q, .0020, .03) * (1 - k)
            face = Loft((0, -.15, -.10), (0, .062 - fringe, -.10), [(0, 0, 0, .066, .066, .08, .078, 2.4), (.5, 0, 0, .062, .062, .08, .058, 2.4), (.85, 0, 0, .054, .054, .08, .040, 2.3), (1, 0, 0, .036, .036, .08, .022, 2.2)])(Q); nk = cap(Q, A(0, -.02, .03), A(0, -.2, .04), .062, .062); return smax(smax(d, -face, .008), -nk, .01)
        return s.mesh(f, (-.125, -L - .03, -.13), (.125, .155, .135), .0026)
    def pony(s, L=.20, vol=.0065, at=(0, .045, .105), kind='woman', two=0, r=.022):
        def f(Q):
            y = Q[:, 1]; M = mirror(Q); a = A(*at); d = s.hd(Q); c = smax(d - (f32(vol) + f32(.004) * ss(.05, .1, y).astype(f32) + s.strands(Q, .0017, 0, at if not two else (0, .10, .03))) * s.root(Q, kind), s.line(Q, kind, .002), .007); T = M if two else Q; b = a + A(.012 if two else 0, -.010, .030); m = b + A(.012 if two else .004, -L * .45, .010 if not two else -.004); e = b + A(.004 if two else .010, -L, .000)
            t = smin(cap(T, a, b, r * .55, r * .80), smin(cap(T, b, m, r * .80, r), cap(T, m, e, r, r * .30), .012), .010); g = noise(np.stack([Q[:, 0], y * .08, Q[:, 2]], 1).astype(f32), A(1, 1, 1) * 170, 3) * .0030; return smin(c, t - g.astype(f32), .006)
        return s.mesh(f, (-.135, min(-.13, at[1] - L - .04), -.12), (.135, .150, .185), .0026)
    def bun(s, at=(0, .060, .110), r=.034, vol=.0065, kind='woman'):
        def f(Q): c = smax(s.hd(Q) - (f32(vol) + s.strands(Q, .0017, 0, at)) * s.root(Q, kind), s.line(Q, kind, .002), .007); q = Q - A(*at); th = np.arctan2(q[:, 0], q[:, 1]); return smin(c, ell(Q, A(*at) + A(0, 0, .008), A(r, r, r * .85)) - (.0025 * np.sin(th * 5 + np.linalg.norm(q, axis=1) * 160)).astype(f32), .006)
        return s.mesh(f, (-.115, -.13, -.12), (.115, .150, .170), .0026)
    def beard(s, t=.0055, full=1.): # follows jaw and chin, leaves the lips free
        hd = lambda Q: head(Q, **{**s.b.hp, 's': 1.})
        def f(Q): M = mirror(Q); x, y, z = M.T; y = y / np.where(y < 0, s.low, 1); d = hd(Q); m = np.interp(x, (0, .012, .022, .030, .045, .060, .072, .09), (-.0515, -.052, -.056, -.054, -.047, -.034, -.010, .0)); c = np.maximum(y - m, -.142 - y + z * -.25); q = np.sqrt((x / .0275) ** 2 + ((y + .0715) / .0125) ** 2); c = np.maximum(c, (1 - q) * .012 * (z < -.05)); c = np.maximum(c, z - .012 - .25 * (y + .02)); g = .0012 * noise(np.stack([x, y * .35, z], 1).astype(f32), A(1, 1, 1) * 260, 3); return smax(d - f32(t) * (.6 + .4 * ss(-.05, -.09, y)).astype(f32) - g.astype(f32), c.astype(f32), .005)
        return s.mesh(f, (-.09, -.155, -.125), (.09, .01, .04), .0024)
    # ---- hats
    def cap_(s, tilt=8, back=False): # baseball cap
        def dome(Q): y0 = .030 + .10 * (-Q[:, 2]); d = s.hd(Q) - .0105 - .012 * ss(.05, .11, Q[:, 1]).astype(f32); d = smin(d, ell(Q, A(0, .050, -.004), A(.082, .078, .096)), .02); th = np.arctan2(Q[:, 0], Q[:, 2]); seam = .0011 * np.exp(-((th / math.pi * 3 + .5) % 1 - .5) ** 2 * 900); return smax(d + seam.astype(f32), (y0 - Q[:, 1]).astype(f32), .003)
        V, F = s.mesh(dome, (-.12, -.01, -.13), (.12, .16, .13), .0028); btn = A(0, .1335, -.002)
        def brim(u, v): a = (u - .5) * 2.5; r0 = np.stack([np.sin(a) * .081, 0 * a, -np.cos(a) * .096 + .0], 1); out = v * (.072 * np.cos(a * .62) ** .7 + .004); x = r0[:, 0] * (1 + v * .02); z = r0[:, 2] - out; y = .0405 + .012 * (1 - v) * 0 - 3.4 * x * x - out * .16; return np.stack([x, y, z], 1)
        B, Fb = slab(brim, 40, 16, .0032); return (V, F), (B * s.k + s.o, Fb)
    def coppola(s): # flat cap
        def f(Q): t = local(Q, (0, .078, -.004), rot(x=-9)); d = ell(t, A(0, .004, -.004), A(.099, .044, .122)); d = smin(d, ell(t, A(0, -.014, .010), A(.090, .046, .100)), .02); d = smin(d, smax(s.hd(Q) - f32(.013), (.052 - Q[:, 1]).astype(f32), .006), .018); d = smax(d, -(t[:, 1] + .032).astype(f32), .006); v = ell(t, A(0, -.035, -.074), A(.074, .0070, .060)); return smin(d, v, .006) - .0012 * noise(Q, A(1, 1, 1) * 45, 2)
        return s.mesh(f, (-.12, .0, -.17), (.12, .16, .13), .0028)
    def sunhat(s, r=.178, n=22): # straw hat with a soft wide brim, built directly: outside, underside, ribbon
        a = np.arange(n) / n * 2 * math.pi; ring = lambda R, y, w=0.: np.stack([-np.sin(a) * R * .95, y + w * (.016 * np.sin(a * 2 + .6) + .009 * np.sin(a * 3 + 2) - .012 * np.cos(a)), -np.cos(a) * R * 1.10 + .008], 1); i = np.arange(n); k = (i + 1) % n
        def rows(L): V = np.concatenate([ring(*q) for q in L]); F = np.concatenate([np.concatenate([np.stack([m * n + i, m * n + k, m * n + n + i], 1), np.stack([m * n + k, m * n + n + k, m * n + n + i], 1)]) for m in range(len(L) - 1)]); return V * s.k + s.o, F[:, ::-1].astype(np.int32)
        out = [(.002, .147), (.034, .150), (.062, .148), (.077, .139), (.084, .112), (.0885, .080), (.092, .054), (.100, .047), (.128, .043, .4), (.156, .037, .8), (r, .031, 1.)]; return rows(out), rows([(r, .031, 1.), (r - .001, .027, 1.), (.128, .038, .4), (.094, .043), (.080, .060)]), rows([(.0885, .084), (.0905, .083), (.0940, .056), (.0925, .054)])
    # ---- glasses, built directly with few triangles
    def glasses(s, lens=True, w=.0265, h=.0215, r=.010, y=-.001, n=12):
        V, F = [], []; R = rot(y=-11, x=4); c = A(.0330, y, -.0925); a = (np.arange(n) + .5) / n * 2 * math.pi; e = 2 / (2 + 2.6 * (1 - r / .022)); o = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e * w, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e * h - .0015 * np.cos(a), .0 * a], 1); ring = lambda k, z: (o * A(k, k, 1) + A(0, 0, z)) @ R.T + c
        def add(v, f): F.extend([[i + len(V) for i in q] for q in f]); V.extend(list(v))
        q = [(i, (i + 1) % n) for i in range(n)]
        if lens: add(np.concatenate([ring(1, -.0012), ring(1, .0014), ring(0, -.0030)[:1]]), [[i, j, 2 * n] for i, j in q] + [[j, i, n + i] for i, j in q] + [[j, n + i, n + j] for i, j in q] + [[n + j, n + i, 2 * n] for i, j in q])
        else: k = 1 - .0036 / w; add(np.concatenate([ring(1, -.0012), ring(k, -.0012), ring(1, .0016), ring(k, .0016)]), sum([[[i, j, n + i], [j, n + j, n + i], [j, i, 2 * n + i], [j, 2 * n + i, 2 * n + j], [n + i, n + j, 3 * n + i], [n + j, 3 * n + j, 3 * n + i], [2 * n + j, 2 * n + i, 3 * n + i], [2 * n + j, 3 * n + i, 3 * n + j]] for i, j in q], []))
        def bar(P, r_, cap_=False):
            P = np.array(P); m = len(P); v = []; 
            for i, p in enumerate(P): t = unit(P[min(i + 1, m - 1)] - P[max(i - 1, 0)]); u = unit(np.cross(t, [0, 1, .05])); b = np.cross(u, t); v += [p + (u * math.cos(k) + b * math.sin(k)) * r_ for k in (math.pi / 2, math.pi / 2 + 2.094, math.pi / 2 + 4.189)]
            add(v, [f for i in range(m - 1) for k in range(3) for f in ([3 * i + k, 3 * i + (k + 1) % 3, 3 * i + 3 + k], [3 * i + (k + 1) % 3, 3 * i + 3 + (k + 1) % 3, 3 * i + 3 + k])])
        bar([(.0330 + w * .93, y + .009, -.0875), (.0700, y + .0085, -.0740), (.0805, y + .006, .010), (.0800, y - .012, .028)], .0021); V, F = np.array(V), np.array(F); m = len(V); V = np.concatenate([V, V * A(-1, 1, 1)]); F = np.concatenate([F, F[:, ::-1] + m]); b = []; V0, F0 = V, F; V, F = [], []; bar([(-.0085, y + .005, -.0955), (0, y + .0065, -.0975), (.0085, y + .005, -.0955)], .0020); V = np.concatenate([V0, np.array(V)]); F = np.concatenate([F0, np.array(F) + len(V0)]); return V * s.k + s.o, F.astype(np.int32)
