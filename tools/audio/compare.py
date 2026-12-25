#!/usr/bin/env python3
"""Engine clarity per second for launch.mjs renders: python3 tools/audio/compare.py <dir> <tag> [tag2 ...] [--png out.png seconds]
level, engine above tyres/road (dB), roughness (envelope modulation 25-160 Hz), clicks per second (short broadband bursts more than 9 dB above the running level)"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import analyse as A
from scipy.ndimage import median_filter
def clicks(m, sr):
    n = 96; k = len(m) // n; hp = np.diff(m, prepend=0); e = np.sqrt((hp[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-7; ref = median_filter(e, 101); hot = 20 * np.log10(e / ref) > 9; on = hot & ~np.r_[False, hot[:-1]]; return np.array([on[int(t * sr / n):int((t + 1) * sr / n)].sum() for t in range(int(len(m) / sr))])
def row(d, tag):
    x, sr = A.load(f'{d}/{tag}_mix.wav'); e = A.load(f'{d}/{tag}_engine.wav')[0]; c = A.load(f'{d}/{tag}_car.wav')[0]; m = x.mean(1); T = int(len(m) / sr); L = lambda y, t: 20 * np.log10(np.sqrt((y[int(t * sr):int((t + 1) * sr)] ** 2).mean()) + 1e-9); q = clicks(m, sr)
    print(tag); print('  second     ' + ' '.join(f'{t:5d}' for t in range(T))); print('  level dB   ' + ' '.join(f'{L(x, t):5.0f}' for t in range(T))); print('  eng/car dB ' + ' '.join(f'{L(e, t) - L(c, t):5.0f}' for t in range(T))); print('  roughness  ' + ' '.join(f'{A.rough(m[int(t * sr):int((t + 1) * sr)], sr):5.2f}' for t in range(T))); print('  clicks/s   ' + ' '.join(f'{v:5d}' for v in q)); return m, sr
if __name__ == '__main__':
    a = sys.argv[1:]; png = None
    if '--png' in a: i = a.index('--png'); png = a[i + 1], float(a[i + 2]); a = a[:i]
    d = a[0]; R = [(t, *row(d, t)) for t in a[1:]]
    if png:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; f, ax = plt.subplots(len(R), 1, figsize=(15, 4.3 * len(R)), squeeze=False)
        for (t, m, sr), x in zip(R, ax[:, 0]):
            m = m[:int(png[1] * sr)]; fr, tt, P = A.psd(m, sr, 2048); S = A.dB(P); x.imshow(S[fr <= 9000], origin='lower', aspect='auto', extent=[0, len(m) / sr, 0, 9], vmin=S.max() - 75, vmax=S.max() - 5, cmap='magma'); x.set_title(t); x.set_ylabel('kHz')
        plt.tight_layout(); plt.savefig(png[0], dpi=62)
