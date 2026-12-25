// Drawn emblems, in the mask colours of the decal sheet.
const W = '#f00', Y = '#0f0';
/** Flame / feather: cubic centre line p0..p3 with a tapering width. */
export function flame(g, p, w, col, { gap = 0, tip = .9, root = .35, n = 26 } = {}) {
  const L = [], R = []; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t, b = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t], d = [-3 * u * u, 3 * u * u - 6 * u * t, 6 * u * t - 3 * t * t, 3 * t * t]; let x = 0, y = 0, dx = 0, dy = 0; for (let k = 0; k < 4; k++) { x += b[k] * p[k * 2]; y += b[k] * p[k * 2 + 1]; dx += d[k] * p[k * 2]; dy += d[k] * p[k * 2 + 1]; } const l = Math.hypot(dx, dy) || 1, q = w * (root + (1 - root) * Math.sin(Math.min(1, t * 2.2) * Math.PI / 2)) * Math.pow(1 - t, tip); L.push([x - dy / l * q, y + dx / l * q]); R.push([x + dy / l * q, y - dx / l * q]); }
  g.beginPath(); [...L, ...R.reverse()].forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); if (gap) { g.strokeStyle = '#000'; g.lineWidth = gap * 2; g.lineJoin = 'round'; g.stroke(); } g.fillStyle = col; g.fill();
}
/** Original drawing: an eagle made of flames, beak to the right, box 1024 x 640. */
export function eagle(g) {
  const f = (p, w, c = Y, o) => flame(g, p, w, c, { gap: 6, ...o }), both = (p, w, o) => { f(p, w, Y, o); flame(g, p.map((v, i) => v + (i < 2 ? (i ? 2 : -14) : 0)), w * .30, W, { root: .1, tip: 1.1 }); };
  // tail
  both([470, 470, 330, 520, 190, 500, 30, 590], 30); both([480, 490, 360, 560, 250, 560, 120, 632], 26); both([440, 455, 300, 470, 170, 440, 10, 505], 26);
  // wing feathers, back to front
  const F = [[560, 420, 400, 440, 210, 370, 20, 420], [575, 395, 410, 390, 220, 300, 14, 330], [595, 365, 440, 335, 250, 225, 24, 236], [615, 335, 480, 280, 300, 150, 62, 142], [640, 305, 520, 230, 370, 85, 130, 60], [668, 285, 575, 190, 450, 45, 225, 8], [700, 275, 640, 170, 545, 40, 350, 0]];
  F.forEach((p, i) => both(p, 34 - Math.abs(i - 3) * 1.5));
  // body, breast plumes
  f([905, 205, 800, 300, 700, 430, 420, 478], 66, Y, { root: .55, tip: .75 }); flame(g, [846, 262, 775, 340, 690, 410, 500, 452], 20, W, { root: .2 }); flame(g, [800, 330, 735, 400, 660, 440, 540, 462], 11, '#000', { root: .2 });
  // talons
  both([610, 470, 650, 520, 700, 545, 770, 530], 17); both([590, 480, 625, 545, 670, 585, 740, 588], 17); both([565, 485, 585, 555, 620, 610, 680, 632], 16);
  // neck plumes and head
  both([850, 200, 770, 190, 720, 150, 640, 170], 20); both([865, 165, 800, 130, 750, 90, 670, 92], 18); both([885, 140, 840, 95, 800, 50, 730, 34], 16);
  g.beginPath(); g.moveTo(850, 205); g.bezierCurveTo(840, 130, 890, 95, 940, 108); g.bezierCurveTo(985, 118, 1012, 150, 1018, 205); g.bezierCurveTo(1004, 186, 982, 180, 962, 188); g.bezierCurveTo(975, 205, 972, 222, 955, 236); g.bezierCurveTo(945, 215, 925, 214, 905, 236); g.bezierCurveTo(890, 250, 860, 240, 850, 205); g.closePath(); g.strokeStyle = '#000'; g.lineWidth = 10; g.stroke(); g.fillStyle = W; g.fill();
  g.beginPath(); g.moveTo(950, 122); g.bezierCurveTo(990, 126, 1012, 152, 1018, 205); g.bezierCurveTo(1002, 184, 980, 176, 952, 186); g.closePath(); g.fillStyle = Y; g.fill(); g.beginPath(); g.moveTo(900, 146); g.lineTo(942, 152); g.lineTo(922, 164); g.closePath(); g.fillStyle = '#000'; g.fill();
}
