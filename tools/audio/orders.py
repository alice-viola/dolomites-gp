#!/usr/bin/env python3
"""What a listener recognises in a V10: python3 tools/audio/orders.py <wav> <kind> ...   kind: sweep | off | fly | reg
sweep: level of the engine orders while the revs rise, plus the fixed colour (resonances) that stays while the orders move
fly: spectrum before, while and after passing; reg: how alike neighbouring engine cycles are"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import analyse as A
dB = A.dB; ORD = (.5, 1, 1.5, 2, 2.5, 3, 3.5, 5, 7.5, 10, 12.5, 15, 20, 25, 30)
def orders_at(m, sr, t, rpm, rate, orders=ORD, L=2600):
    """demodulates a piece around t with the swept order itself; the exact revs are searched within +-0.8 % because sound and state are a few ms apart"""
    i = np.arange(-L, L) + int(t * sr); i = i[(i >= 0) & (i < len(m))]; tt = i / sr - t; x = m[i]; w = np.blackman(len(i)); w = w / w.sum(); out = {}; lev = lambda o, ph: 2 * abs((x * w * np.exp(-2j * np.pi * o * ph)).sum())
    k = max(np.linspace(-.008, .008, 33), key=lambda k: sum(lev(o, rpm * (1 + k) / 60 * tt + rate / 120 * tt ** 2) ** 2 * o for o in (5, 7.5, 10, 15, 20))); ph = rpm * (1 + k) / 60 * tt + rate / 120 * tt ** 2
    for o in orders: out[o] = lev(o, ph)
    for o in orders:
        near = [2 * abs((x * w * np.exp(-2j * np.pi * (o + q) * ph)).sum()) for q in (-.22, -.16, .16, .22)]; out[('n', o)] = np.sqrt(np.mean(np.square(near)))
    return out
def sweep(path, r0=4500, r1=19100, t0=.5, t1=9.5):
    x, sr = A.load(path); m = x.mean(1); rate = (r1 - r0) / (t1 - t0); print(os.path.basename(path)); print('   rpm    ' + ' '.join(f'{o:5g}' for o in ORD) + '   level  noise/order5')
    rows = []
    for rpm in range(5000, 19001, 1000) if r1 > r0 else range(18500, 5400, -1000):
        t = t0 + (rpm - r0) / rate; o = orders_at(m, sr, t, rpm, rate); top = max(o[k] for k in ORD); q = m[int((t - .1) * sr):int((t + .1) * sr)]; rows.append([rpm] + [o[k] for k in ORD])
        print(f'   {rpm:6d} ' + ' '.join(f'{20 * np.log10(o[k] / top + 1e-6):5.0f}' for k in ORD) + f'   {20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9):5.1f}  {20 * np.log10(o[("n", 5)] / o[5]):5.1f}')
    return rows
def colour(path, r0=4500, r1=19100, t0=.5, t1=9.5):
    """level of all orders against absolute frequency, after removing each order's own mean level: peaks here are resonances that stay put"""
    x, sr = A.load(path); m = x.mean(1); rate = (r1 - r0) / (t1 - t0); P = {}; own = {}
    for rpm in range(5000, 19000, 250):
        t = t0 + (rpm - r0) / rate; o = orders_at(m, sr, t, rpm, rate, (2.5, 5, 7.5, 10, 12.5, 15, 20, 25, 30, 35, 40)); 
        for k, v in o.items():
            if isinstance(k, tuple): continue
            f = k * rpm / 60
            if f < 16000: P.setdefault(k, []).append((f, 20 * np.log10(v + 1e-7)))
    edges = np.geomspace(250, 14000, 30); acc = [[] for _ in edges]
    for k, L in P.items():
        L = np.array(L); fit = np.polyval(np.polyfit(np.log2(L[:, 0]), L[:, 1], 1), np.log2(L[:, 0]))
        for (f, l), b in zip(L, fit):
            j = np.searchsorted(edges, f) - 1
            if 0 <= j < len(edges): acc[j].append(l - b)
    print('   fixed colour (dB around a straight line): ' + ' '.join(f'{int(e)}:{np.mean(a):+.0f}' for e, a in zip(edges, acc) if len(a) > 2))
def fly(path, v=84, close=4.0, rpm=lambda t: 17200 + 260 * t):
    x, sr = A.load(path); m = x.mean(1); print(os.path.basename(path))
    for lab, t in (('coming, 1.4 s before', close - 1.4), ('coming, .5 s before', close - .5), ('passing', close + .06), ('going, .5 s after', close + .55), ('going, 1.5 s after', close + 1.5)):
        n = int(.12 * sr); q = m[int(t * sr) - n // 2:int(t * sr) + n // 2]; X = np.abs(np.fft.rfft(q * np.hanning(len(q)), 1 << 16)); f = np.fft.rfftfreq(1 << 16, 1 / sr); r = rpm(t) / 60; g = (f > 200) & (f < 12000); c = 343 
        d = 1 / (1 - v / c) if t < close - .2 else 1 / (1 + v / c) if t > close + .3 else 1
        lev = {}
        for o in (2.5, 5, 7.5, 10, 15, 20): z = np.abs(f - o * r * d) < max(60, .06 * o * r * d); lev[o] = X[z].max()
        top = max(lev.values()); k = np.argmax(np.where(g, X, 0)); print(f'   {lab:22s} peak {f[k]:5.0f} Hz | order levels ' + '  '.join(f'{o:g}:{lev[o] / top:.2f}' for o in lev) + f' | level {20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9):.1f} dB')
def reg(path, rpm, a=1., b=3.5):
    """cycle to cycle likeness: correlation of each engine cycle with the next one (1 = a machine loop) and with the one 20 cycles later"""
    x, sr = A.load(path); m = x[int(a * sr):int(b * sr)].mean(1); p = sr * 120 / rpm; n = int(len(m) / p) - 25; idx = np.arange(int(p)); C = np.array([np.interp(idx + i * p, np.arange(len(m)), m) for i in range(n)]); C -= C.mean(1, keepdims=True); N = np.linalg.norm(C, axis=1); f = lambda k: np.mean([(C[i] * C[i + k]).sum() / N[i] / N[i + k] for i in range(n - k)])
    print(f'{os.path.basename(path):20s} next cycle {f(1):.3f}, 5 later {f(5):.3f}, 20 later {f(20):.3f}; level spread between cycles {20 * np.std(np.log10(N)):.2f} dB')
if __name__ == '__main__':
    a = sys.argv[1:]
    for p, k in zip(a[::2], a[1::2]):
        if k == 'sweep': sweep(p); colour(p)
        elif k == 'off': sweep(p, 19000, 5000); colour(p, 19000, 5000)
        elif k == 'fly': fly(p)
        else: reg(p, float(k))
