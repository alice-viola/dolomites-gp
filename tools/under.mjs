// The shade of every vehicle on the road under and around it: node tools/under.mjs   ->  assets/under.bin   (run it again after a vehicle has got another shape)
// The server must be running (GAME=http://localhost:8797/). For 256 directions of the sky the vehicle is drawn flat on the ground, as a shadow from there; the share of directions that stay free is the light a point gets.
import { writeFileSync } from 'node:fs'; import { browser } from './browser.mjs';
const U = process.env.GAME || 'http://localhost:8797/', OUT = new URL('../assets/under.bin', import.meta.url);

const bake = async N => {
  const THREE = await import('three'), { KIND } = await import('/js/game/vehicles.js'), { W, H, LONG, STEP, LEANS, LAYER, COUNT } = await import('/js/gfx/under.js'), g = window.game, r = g.P.r, K = 4, w = W * K, h = H * K, all = new Uint8Array(W * H * COUNT), log = [];
  const target = type => new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), one = target(THREE.UnsignedByteType), sum = target(THREE.FloatType), buf = new Float32Array(w * h * 4);
  const white = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, depthTest: false, depthWrite: false }), cam = new THREE.OrthographicCamera(); cam._reversedDepth = true; cam.matrixWorldAutoUpdate = false;
  const add = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { t: { value: one.texture } }, vertexShader: 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: `uniform sampler2D t; varying vec2 v; void main(){ gl_FragColor=vec4(texture2D(t,v).r/${N}.,0.,0.,1.); }`, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false })), flat = new THREE.Scene(); add.frustumCulled = false; flat.add(add); r.setClearColor(0, 1);
  for (const kind of ['car', 'lm', 'gt', 'bike', 'gp', 'tremalzo', 'pasubio', 'zugna']) { const [first, X, two] = LAYER[kind], Z = X * LONG, m = await KIND[kind].make({ livery: KIND[kind].list[0].id, lod: 0 }), px = m.proxy(white), sc = new THREE.Scene(); px.traverse(o => { o.frustumCulled = false; }); sc.add(px);
    for (let l = 0; l < (two ? LEANS : 1); l++) { const lean = l * STEP, hang = Math.min(1, lean * 1.25), p = m.group.position; if (two) g.poseBike(m.group, 0, 0, 0, 0, 0, lean); else { p.set(0, 0, 0); m.group.quaternion.identity(); } m.update({ steer: 0, spin: [0, 0, 0, 0], travel: [0, 0, 0, 0], lean, hang, tuck: Math.min(1, Math.max(.35, 1.1 - hang)), foot: 0 });
      px.position.set(0, p.y, 0); px.quaternion.copy(m.group.quaternion); px.updateMatrixWorld(true); r.setRenderTarget(sum); r.clear();
      for (let i = 0; i < N; i++) { const u = (i + .5) / N, f = i * 2.399963, y = Math.sqrt(1 - u), x = Math.sqrt(u) * Math.cos(f) / y, z = Math.sqrt(u) * Math.sin(f) / y; cam.projectionMatrix.set(1 / X, -x / X, 0, 0, 0, -z / Z, 1 / Z, 0, 0, 0, 0, .5, 0, 0, 0, 1); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); r.setRenderTarget(one); r.clear(); r.render(sc, cam); r.setRenderTarget(sum); r.render(flat, cam); }
      r.readRenderTargetPixels(sum, 0, 0, w, h, buf); let low = 1;
      for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { let v = 0; for (let b = 0; b < K; b++) for (let a = 0; a < K; a++) v += buf[((j * K + b) * w + i * K + a) * 4]; const e = Math.max(Math.abs((i + .5) / W * 2 - 1), Math.abs((j + .5) / H * 2 - 1)), t = Math.min(1, Math.max(0, (e - .75) / .22)), q = 1 - v / K / K * (1 - t * t * (3 - 2 * t)); low = Math.min(low, q); all[((first + l) * H + j) * W + i] = Math.round(q * 255); }
      log.push(kind + (two ? ' ' + l * 20 : '') + ' ' + low.toFixed(2)); }
    m.dispose?.(); }
  r.setRenderTarget(null); let s = ''; for (let i = 0; i < all.length; i += 8192) s += String.fromCharCode(...all.subarray(i, i + 8192)); return [btoa(s), log.join(', ')]; };

const B = await browser('under', U + '?manual=1&noprep=1&nohud=1'); if (!await B.until('window.ready', 60)) { console.log('the game did not start', B.errors); process.exit(1); }
const [data, log] = await B.js(`await (${bake})(256)`); writeFileSync(OUT, Buffer.from(data, 'base64')); console.log('darkest point of each: ' + log); if (B.errors.length) console.log(B.errors); B.end(); setTimeout(() => process.exit(0), 400);
