// Words and numbers of the Marmolada 4 on a sheet of 2048 x 2048 with alpha, in its invented livery "Ghiacciaio", the glacier on the north side of the mountain; where the pictures go: pictures() in tools/marmolada/body.py. All names are invented: the Marmolada, 3,343 m, is the highest mountain of the Dolomites.
import * as TX from './textures.js';
import { tex } from './lm.js';
import { write } from './rally.js';
const NARROW = '"Avenir Next Condensed","DIN Condensed","Roboto Condensed","Arial Narrow",sans-serif', wh = '#f5f6f4', ink = '#0b0c0e', red = '#d8261c';
/** The colours of the glacier, as in tools/marmolada/body.py: the three lines above the ridge, the words on the body and on the mountain, the 4. */
const L = { dusk: '#1590c4', rose: '#62c6e6', sun: '#e5432c', word: '#0a4f78', on: '#eef6fa', hot: '#e5432c' }, NO = '43';
/** A ridge with its three lines, the sign of the car. */
const peak = (g, x, y, w, h) => { const P = [[0, 1], [.16, .62], [.24, .70], [.46, .08], [.54, .24], [.62, .14], [.80, .66], [.87, .58], [1, 1]], at = (k, d) => { g.beginPath(); P.forEach(([a, b], i) => g[i ? 'lineTo' : 'moveTo'](x + w * (.5 + (a - .5) * k), y + h * (1 - (1 - b) * k) - d)); }; g.lineJoin = 'miter'; [['sun', .30], ['rose', .20], ['dusk', .10]].forEach(([n, d]) => { g.strokeStyle = L[n]; g.lineWidth = h * .055; at(.94, h * d * .55); g.stroke(); }); g.fillStyle = L.word; at(.90, 0); g.closePath(); g.fill(); };
export const decals = A => {
  const c = TX.canvas(2048, 2048), g = c.getContext('2d'), rr = (x, y, w, h, r, k) => { g.fillStyle = k; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  const box = (n, d) => { const [x, y, w, h] = A[n]; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); d(w, h, (t, a, b, e, f, k, o) => write(g, t, x + a, y + b, e, f, k, o)); g.restore(); }, flag = (x, y, h) => ['#1f9a4a', wh, red].forEach((k, i) => { g.fillStyle = k; g.fillRect(x + i * h * .44, y, h * .44, h); });
  for (const s of ['L', 'R']) box('door' + s, (w, h, T) => { const l = s === 'L', x = l ? 20 : 500; // rally plate with the number, towards the front wheel
    rr(x, 20, 480, 300, 14, wh); g.fillStyle = L.word; g.beginPath(); g.roundRect(x, 20, 480, 66, [14, 14, 0, 0]); g.fill(); T('RALLY DEL BALDO', x + 24, 34, 432, 38, wh, { font: NARROW, sx: 1.7 }); T(NO, x + 60, 100, 360, 166, ink, { sx: 1.5, weight: 800 }); g.fillStyle = L.hot; g.fillRect(x + 24, 278, 432, 4); T('TRENTINO · PROVE SPECIALI', x + 24, 290, 432, 20, ink, { font: NARROW, sx: 1.6, weight: 600 }); });
  box('fend', (w, h, T) => { T('CANEDERLI', 20, 24, 600, 62, L.word, { font: NARROW, sx: 1.9 }); }); box('quarter', (w, h, T) => { T('MARMOLADA', 12, 26, 440, 58, L.word, { sx: 1.7, sk: .12 }); T('4', 492, 16, 110, 78, L.hot, { sx: 1.7, sk: .12 }); });
  box('sill', (w, h, T) => { T('SPECK SUBITO', 40, 18, 560, 48, L.on, { font: NARROW, sx: 1.9 }); T('POLENTA SOLE', 720, 18, 540, 48, L.sun, { font: NARROW, sx: 1.9 }); }); box('skirt', (w, h, T) => T('VIGOLANA', 14, 32, w - 28, 64, L.on, { sk: .15, sx: 1.8 }));
  box('stack', (w, h, T) => { rr(6, 6, w - 12, 122, 10, '#16389e'); T('SPECK', 36, 24, w - 72, 50, wh, { font: NARROW, sx: 2 }); T('SUBITO', 60, 88, w - 120, 26, '#ffc814', { font: NARROW, sx: 2, track: .1 }); T('Orso e Figli', 20, 152, w - 40, 74, ink, { weight: 700, sx: 1.2 }); rr(6, 252, w - 12, 112, 10, ink); T('VIGOLANA', 34, 280, w - 68, 56, wh, { sk: .15, sx: 1.7 }); });
  box('band', (w, h, T) => { T('MARMOLADA', 120, 26, 560, 68, wh, { track: .08, sx: 1.9 }); T('4', 720, 20, 90, 80, L.sun, { sk: .1, sx: 1.8 }); });
  box('hood', (w, h, T) => { peak(g, 300, 20, 400, 190); T('MARMOLADA 4', 90, 246, 820, 96, L.word, { sx: 1.7, track: .03 }); T('3343 m', 390, 366, 220, 38, L.hot, { font: NARROW, sx: 1.6 }); });
  box('roof', (w, h, T) => { rr(6, 6, w - 12, h - 12, 18, wh); T(NO, 110, 30, w - 220, 158, ink, { sx: 1.5 }); T('RALLY DEL BALDO', 40, 204, w - 80, 34, red, { font: NARROW, sx: 1.7 }); });
  box('lip', (w, h, T) => T('VIGOLANA', 60, 24, w - 120, 82, L.word, { sk: .15, sx: 1.7 })); box('tail', (w, h, T) => { T('MARMOLADA', 20, 24, 300, 48, L.word, { sx: 1.7 }); T('4', 334, 20, 48, 56, L.hot, { sx: 1.7 }); T('turbo · 20V', 700, 26, 280, 48, L.word, { sx: 1.2, weight: 600, sk: .15 }); });
  box('wing', (w, h, T) => { T('MARMOLADA', 260, 32, 850, h - 64, L.word, { sx: 1.8 }); T('4', 1150, 26, 110, h - 52, L.hot, { sx: 1.8 }); }); box('deck', (w, h, T) => T('CANEDERLI', 40, 34, w - 80, h - 68, L.word, { font: NARROW, sx: 1.9 }));
  box('fin', (w, h, T) => { peak(g, 40, 20, 260, 140); T('3343 m', 50, 176, 240, 44, L.word, { font: NARROW, sx: 1.6 }); }); box('plate', (w, h, T) => { rr(4, 4, w - 8, h - 8, 12, ink); rr(10, 10, w - 20, h - 20, 8, wh); T('TN·MR 3343', 36, 32, w - 72, h - 64, ink, { font: NARROW, sx: 1.6, weight: 700 }); });
  box('crew', (w, h, T) => { [['R. Ombretta', 18], ['L. Fedaia', 86]].forEach(([n, y]) => { flag(10, y, 46); T(n, 90, y, 440, 46, L.on, { weight: 600, sx: 1.1, align: 0 }); }); });
  box('perf', (w, h) => { g.fillStyle = '#16171a'; const d = 13; for (let j = 0; j * d * .87 < h; j++) for (let x = (j % 2) * d / 2; x < w; x += d) { g.beginPath(); g.arc(x, j * d * .87 + 5, 3.9, 0, 7); g.fill(); } g.strokeStyle = '#55585c'; g.lineWidth = 5; g.strokeRect(3, 3, w - 6, h - 6); });
  const t = tex(c, true); t.premultiplyAlpha = true; t.anisotropy = 16; return t;
};
