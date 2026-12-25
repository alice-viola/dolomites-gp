#!/usr/bin/env python3
"""Measures and draws the renders of render.mjs: python3 tools/audio/analyse.py <wav dir> <image dir> [name ...]
Prints LUFS, crest factor, spectral centroid, band levels and (for steady scenarios) engine-order levels, harmonic-to-noise ratio and roughness."""
import sys, os, re, subprocess, wave, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.signal import stft, get_window, butter, sosfilt, hilbert
STEADY = dict(idle=4500, full=18500, full_tcam=18500, full_cockpit=18500, zero=18500, part=12000, mid=12000, low=8000)
BANDS = [(40,150),(150,400),(400,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000)]
def load(p):
    w = wave.open(p); n = w.getnframes(); b = np.frombuffer(w.readframes(n), np.uint8).reshape(-1, 2, 3).astype(np.int32)
    x = (b[..., 0] | b[..., 1] << 8 | b[..., 2] << 16); x = np.where(x > 8388607, x - 16777216, x) / 8388608; return x, w.getframerate()
def dB(p): return 10 * np.log10(np.maximum(p, 1e-14))
def lufs(p):
    e = subprocess.run(['ffmpeg', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr[-900:]
    g = lambda k: float((re.findall(k + r':\s+(-?[\d.]+|-inf)', e) or ['nan'])[-1]); return g('I'), g('LRA'), g('Peak')
def psd(x, sr, n=8192):
    f, t, Z = stft(x, sr, nperseg=n, noverlap=n * 3 // 4, window='hann', scaling='spectrum'); return f, t, np.abs(Z) ** 2 * 2
def orders(x, sr, rpm):
    x = x[int(.8 * sr):]; w = get_window('blackmanharris', len(x)); X = np.abs(np.fft.rfft(x * w)) ** 2 / (w ** 2).sum() / len(x) * 2 * 1.0; f = np.fft.rfftfreq(len(x), 1 / sr); o = f / (rpm / 60)
    d = np.abs(o * 2 - np.round(o * 2)) / 2; on = d < .12; lev = {k: X[np.abs(o - k) < .12].sum() for k in np.arange(.5, 61, .5) if k * rpm / 60 < sr / 2 - 500}
    m = (f > 300) & (f < 12000); return lev, dB(X[m & on].sum()) - dB(X[m & ~on].sum() * (1 / .52))
def rough(x, sr):                                              # share of envelope modulation between 25 and 160 Hz, critical-band style
    r = []
    for a, b in ((300, 700), (700, 1400), (1400, 2800), (2800, 5600)):
        y = np.abs(hilbert(sosfilt(butter(3, (a, b), 'band', fs=sr, output='sos'), x))); e = y - y.mean(); r.append(np.sqrt((sosfilt(butter(2, (25, 160), 'band', fs=sr, output='sos'), e) ** 2).mean()) / y.mean())
    return np.mean(r)
def picture(x, sr, title, out, fmax=14000):
    m = x.mean(1); fig, ax = plt.subplots(3, 1, figsize=(16, 10), gridspec_kw=dict(height_ratios=[3, 1.6, 1])); n = 4096 if len(m) > 3 * sr else 2048
    f, t, P = psd(m, sr, n); S = dB(P); top = S.max(); ax[0].imshow(S[f <= fmax], origin='lower', aspect='auto', extent=[0, len(m) / sr, 0, fmax / 1000], vmin=top - 85, vmax=top - 5, cmap='magma'); ax[0].set_ylabel('kHz'); ax[0].set_title(title)
    f, t, P = psd(m, sr, 512); S = dB(P); ax[1].imshow(S[f <= 2 * fmax], origin='lower', aspect='auto', extent=[0, len(m) / sr, 0, 2 * fmax / 1000], vmin=S.max() - 80, vmax=S.max() - 5, cmap='magma'); ax[1].set_ylabel('kHz (short window)')
    k = max(1, len(m) // 6000); ax[2].fill_between(np.arange(len(m) // k) * k / sr, x[:len(m) // k * k].min(1).reshape(-1, k).min(1), x[:len(m) // k * k].max(1).reshape(-1, k).max(1), lw=0); ax[2].set_xlim(0, len(m) / sr); ax[2].set_ylim(-1, 1); ax[2].grid(alpha=.3)
    plt.tight_layout(); plt.savefig(out, dpi=62); plt.close(fig)
if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True); names = sys.argv[3:] or sorted(f[:-4] for f in os.listdir(src) if f.endswith('.wav'))
    print(f"{'scenario':15s} {'LUFS':>6s} {'LRA':>5s} {'TP':>5s} {'crest':>5s} {'centr':>5s}  " + ' '.join(f'{a}-{b}'.rjust(10) for a, b in BANDS))
    for n in names:
        p = os.path.join(src, n + '.wav'); x, sr = load(p); m = x.mean(1); I, lra, tp = lufs(p); f, t, P = psd(m, sr); q = P.mean(1); tot = q.sum()
        print(f"{n:15s} {I:6.1f} {lra:5.1f} {tp:5.1f} {20 * np.log10(np.abs(x).max() / np.sqrt((x ** 2).mean())):5.1f} {(q * f).sum() / tot:5.0f}  " + ' '.join(f'{dB(q[(f >= a) & (f < b)].sum() / tot):10.1f}' for a, b in BANDS))
        if n in STEADY:
            for lab, y in (('L', x[:, 0]), ('mono', m)):
                lev, hnr = orders(y, sr, STEADY[n]); ref = max(lev.values()); print(f"   {lab:5s} orders " + ' '.join(f'{k:g}:{dB(v / ref):.0f}' for k, v in lev.items() if k in (.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 7.5, 10, 12.5, 15, 20, 25, 30, 40)) + f'   HNR {hnr:.1f} dB  rough {rough(y[sr:], sr):.2f}')
        picture(x, sr, n, os.path.join(dst, n + '.png'))
