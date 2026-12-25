// Page code for tools/build_cams.py: how much of the car is visible from a TV camera candidate. Draws the real scene with the car in flat magenta
// (left half: everything, right half: the car alone) and compares the two pixel counts. C = [[s, x, y, z], ...], off = car positions relative to s
window.camVis = (C, off) => {
  const G = game, P = G.P, r = P.r, T = G.T, H = G.THREE, cam = P.cam, W = 176, h = 99, rt = new H.WebGLRenderTarget(W * 2, h), buf = new Uint8Array(W * 2 * h * 4), mag = new H.MeshBasicMaterial({ color: 0xff00ff }), car = G.car3.group, sw = []; rt.scissorTest = true;
  document.querySelector('#menu').hidden = true; car.traverse(o => { if (o.isMesh) { sw.push([o, o.material]); o.material = Array.isArray(o.material) ? o.material.map(() => mag) : mag; } });
  const half = (x, f) => { rt.viewport.set(x, 0, W, h); rt.scissor.set(x, 0, W, h); r.setRenderTarget(rt); r.setClearColor(0, 1); r.clear(); f(); }, out = [];
  for (const [s, x, y, z] of C) { const row = []; for (const o of off) { const q = T.wrap(s + o), c = G.car; c.reset(q, T.line.d[Math.round(q)] ?? 0, 30); G.place(); car.updateMatrixWorld(true);
      const d = Math.hypot(c.x - x, c.z - z); cam.position.set(x, y, z); cam.up.set(0, 1, 0); cam.lookAt(c.x, c.y + .15, c.z); cam.aspect = 16 / 9; cam.near = .2; cam.fov = Math.min(62, Math.max(9, 2 * Math.atan(5.4 / Math.max(d, 3)) * 57.3)); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); G.W.update(1 / 60, cam.position, G);
      half(0, () => { P.cullSc.run(cam); r.render(P.scene, cam); P.cullSc.done(); }); half(W, () => r.render(car, cam)); r.readRenderTargetPixels(rt, 0, 0, W * 2, h, buf);
      let a = 0, b = 0; for (let j = 0, i = 0; j < h; j++) for (let k = 0; k < W * 2; k++, i += 4) if (buf[i] > 190 && buf[i + 1] < 70 && buf[i + 2] > 190) k < W ? a++ : b++; row.push(b < 12 ? 0 : Math.round(Math.min(1, a / b) * 99)); } out.push(row); }
  for (const [o, m] of sw) o.material = m; rt.dispose(); return JSON.stringify(out); };
