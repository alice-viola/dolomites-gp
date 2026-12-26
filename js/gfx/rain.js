// Rain: falling drops, splashes, and the table of street lamps that mirror in the wet road
import * as THREE from 'three';
import { G, MAPUV } from './lib.js'; import { scheme, PAL } from './night.js';

// For every metre of the lap up to six lamps: the two nearest and the next ones ahead. xyz = lamp head, w = strength
export function lampTable(T, lamps) {
  const n = T.n, H = 6, list = []; for (const [x, y, z, yaw, dist] of lamps) { const old = x > -800 && x < -180 && z > -1560 && z < -1120, sy = Math.sin(yaw), cy = Math.cos(yaw), f = old ? 0 : 1.78; list.push({ x: x + sy * f, y: y + (old ? 3.82 : 8.05), z: z - cy * f, old, dist, w: old ? 26 : 95 }); } list.forEach((l, i) => { l.c = scheme(l.x, l.z)[i % 5 < 3 ? 0 : i % 5 === 3 ? 1 : 2]; });
  const near = list.filter(l => l.dist < 16).map(l => { let b = 1e9, s = 0; for (let i = 0; i < n; i += 4) { const d = (T.x[i] - l.x) ** 2 + (T.z[i] - l.z) ** 2 + ((T.y[i] - l.y + 6) ** 2) * 4; if (d < b) { b = d; s = i; } } return { ...l, s, off: Math.sqrt(b) }; }).filter(l => l.off < 16).sort((a, b) => a.s - b.s), D = new Float32Array(n * H * 4);
  for (let i = 0; i < n; i++) { const c = []; for (const l of near) { const d = T.delta(i, l.s); if (d > -16 && d < 150) c.push([d < 14 ? Math.abs(d) - 50 : d, l]); } c.sort((a, b) => a[0] - b[0]); for (let k = 0; k < Math.min(H, c.length); k++) { const l = c[k][1]; D.set([l.x, l.y, l.z, l.w + 1000 * l.c], (k * n + i) * 4); } }
  // rows of 4096 metres, six lines each: the long road has more metres than a picture may be wide
  const LW = 4096, LH = Math.ceil(n / LW), R = new Float32Array(LW * LH * H * 4); for (let k = 0; k < H; k++) for (let q = 0; q < LH; q++) R.set(D.subarray((k * n + q * LW) * 4, (k * n + Math.min(n, (q + 1) * LW)) * 4), (q * H + k) * LW * 4);
  const tex = new THREE.DataTexture(R, LW, LH * H, THREE.RGBAFormat, THREE.FloatType); tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true; return { tex, list, near };
}

const VS = /* glsl */`
precision highp float; attribute vec4 iR; uniform vec3 uC,uO,uV,uB; uniform vec4 uP; uniform vec2 uPx; uniform sampler2D tZ,tBg,tE,uLA,tNL; uniform vec4 uLM,uNight; uniform float uEx,uA; varying vec2 vU; varying vec4 vC; ${MAPUV('uBlkW')}
vec3 tone(vec3 c){ return 1.-exp(-c*1.45); }
void main(){ vU=position.xy; gl_Position=vec4(2.,2.,2.,1.); vec3 c=mod(iR.xyz*uB+uO-uC,uB)-uB*.5; float d=length(c), edge=1.-smoothstep(.36,.5,max(max(abs(c.x)/uB.x,abs(c.z)/uB.z),abs(c.y)/uB.y)); if(edge<=0.) return; vec3 w=c+cameraPosition;
  if(w.y<textureLod(uLA,tvUV(w.xz),0.).z-1.4) return;                              // inside a tunnel
  vec3 v=uV*(.85+.3*iR.w), a=(viewMatrix*vec4(w-v*uEx*.5,1.)).xyz, b=(viewMatrix*vec4(w+v*uEx*.5,1.)).xyz; float nz=-.12; if(a.z>nz&&b.z>nz) return; if(a.z>nz) a=mix(b,a,(nz-b.z)/(a.z-b.z)); if(b.z>nz) b=mix(a,b,(nz-a.z)/(b.z-a.z));
  vec4 pa=projectionMatrix*vec4(a,1.), pb=projectionMatrix*vec4(b,1.); vec2 sa=pa.xy/pa.w, sb=pb.xy/pb.w, m=(sa+sb)*.5; if(abs(m.x)>1.2||abs(m.y)>1.2) return; vec2 uv=clamp(m*.5+.5,.002,.998); float z=-(a.z+b.z)*.5; if(textureLod(tZ,uv,0.).r<z) return;
  vec2 q=(sb-sa)*uP.xy; float L=length(q); vec2 t=L>1e-5?q/L:vec2(0.,1.), s=vec2(-t.y,t.x); float zv=position.y>0.?-b.z:-a.z, rw=.0011*(.7+.9*iR.w), px=uPx.y*zv, hw=max(rw,px*.62); vec4 p=position.y>0.?pb:pa; p.xy+=s*position.x*hw/zv/uPx.x/uP.xy*p.w; 
  float ev=.21/max(texelFetch(tE,ivec2(0),0).r,.02); vec3 bg=tone(textureLod(tBg,uv,0.).rgb*.306*ev), sk=tone(vec3(.62,.68,.74)*.9); if(uNight.x>.5){ vec3 nl=textureLod(tNL,tvUV(w.xz),0.).rgb; float hh=max(w.y-textureLod(uLA,tvUV(w.xz),0.).z,0.); sk=tone(vec3(.10,.11,.17)+nl*2.6*exp(-hh*hh*.012)); } vC=vec4(mix(bg*1.15,sk,.42),uA*edge*min(1.,rw/hw*2.2)*smoothstep(.35,1.6,z)*(.5+.5*iR.w)); gl_Position=vec4(p.xy/p.w,.5,1.); }`;
const FS = 'precision highp float; varying vec2 vU; varying vec4 vC; void main(){ float a=(1.-vU.x*vU.x)*smoothstep(0.,.25,1.-abs(vU.y)); gl_FragColor=vec4(vC.rgb,vC.a*a); }';

export class Rain {
  constructor(P, W) {
    this.P = P; this.on = false; this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.last = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.wind = new THREE.Vector3(1.6, 0, 1.1); this.sets = [];
    const quad = new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), rnd = (() => { let a = 77; return () => { a = Math.imul(a ^ a >>> 15, 0x2c1b3c6d) + 0x9e3779b9 | 0; let t = Math.imul(a ^ a >>> 12, 0x297a2d39); return ((t ^ t >>> 15) >>> 0) / 4294967296; }; })();
    for (const [n, x, y, z, a] of [[5200, 13, 9, 13, .62], [7000, 34, 20, 34, .55]]) {
      const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(quad, 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iR', new THREE.InstancedBufferAttribute(Float32Array.from({ length: n * 4 }, rnd), 4)); g.instanceCount = n;
      const u = { uC: { value: new THREE.Vector3() }, uO: { value: new THREE.Vector3() }, uV: { value: new THREE.Vector3() }, uB: { value: new THREE.Vector3(x, y, z) }, uP: { value: new THREE.Vector4() }, uPx: { value: new THREE.Vector2() }, tZ: { value: null }, tBg: { value: null }, tE: { value: null }, uLA: G.uLA, uLM: G.uLM, tBlk: G.tBlk, uBlkW: G.uBlkW, uCell: G.uCell, tNL: G.tNL, uNight: G.uNight, uEx: { value: 1 / 90 }, uA: { value: a } };
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: FS, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide })); m.frustumCulled = false; m.matrixAutoUpdate = false; this.scene.add(m); this.sets.push({ u, B: [x, y, z], m });
    }
    this.out = 1; this.extra(P, W);
  }
  // after the finished picture: P.cam is back on its exact place
  draw(r, P, dt) {
    const c = P.cam, p = c.position, v = this.vel, jump = P.wasCut || this.last.distanceTo(p) > 12; if (!jump && dt > 0) v.lerp(new THREE.Vector3().subVectors(p, this.last).divideScalar(dt), .35); else v.set(0, 0, 0); this.last.copy(p);
    const fall = new THREE.Vector3(this.wind.x, -8.6, this.wind.z), mod = (a, b) => ((a % b) + b) % b, ex = 1 / 80;
    for (const { u, B } of this.sets) { u.uO.value.set(mod(u.uO.value.x + fall.x * dt, B[0]), mod(u.uO.value.y + fall.y * dt, B[1]), mod(u.uO.value.z + fall.z * dt, B[2])); u.uC.value.set(mod(p.x, B[0]), mod(p.y, B[1]), mod(p.z, B[2])); u.uV.value.subVectors(fall, v); u.uEx.value = ex; const e = c.projectionMatrix.elements; u.uP.value.set(1 / e[0], 1 / e[5], 0, 0); u.uPx.value.set(1, 2 / e[5] / P.H); u.tZ.value = P.aoZ.texture; u.tBg.value = P.bl[0].texture; u.tE.value = P.U.tE.value; }
    { const S = this.su, f = new THREE.Vector3(); c.getWorldDirection(f); f.y = 0; f.normalize(); const e = c.projectionMatrix.elements; S.uS.value.set(p.x + f.x * 7, p.z + f.z * 7, 15, 0); S.uPx.value.set(0, 2 / e[5] / P.H); S.tZ.value = P.aoZ.texture; S.tE.value = P.U.tE.value; const q = v.length(); S.uA.value = .85 * this.out * Math.max(0, Math.min(1, (16 - q) / 11)); this.sm.visible = S.uA.value > .02; }
    r.setRenderTarget(null); r.render(this.scene, c);
  }
}

// ---- soft light around every street lamp: hidden when last frame's distances say that something is in front of it
const HV = `precision highp float; attribute vec4 iP; attribute vec4 iC; uniform mat4 uVP; uniform vec3 uOrg; uniform sampler2D tRZ; uniform vec4 uNight,uWet; varying vec2 vU; varying vec3 vC; void main(){ vU=position.xy; gl_Position=vec4(2.,2.,2.,1.); vec4 v=viewMatrix*vec4(iP.xyz,1.); float z=-v.z; if(z<1.||z>420.) return; vec4 q=uVP*vec4(iP.xyz-uOrg,1.); vec2 u=q.xy/q.w*.5+.5; if(u.x<-.1||u.y<-.1||u.x>1.1||u.y>1.1) return; float a=0.; for(int i=0;i<9;i++){ vec2 o=vec2(i%3-1,i/3-1)*.0035; a+=step(z-1.2,textureLod(tRZ,clamp(u+o,.001,.999),0.).r); } a/=9.; if(a<=0.) return; float s=iP.w*(.62+z*.0065); v.xy+=position.xy*s; v.z+=.6; vC=(uNight.x>.5?iC.rgb:vec3(1.,.72,.42)*.30)*a*smoothstep(2.,16.,z)*exp(-z*.0045)*iC.a*.62; gl_Position=projectionMatrix*v; }`;
const HF = 'precision highp float; varying vec2 vU; varying vec3 vC; void main(){ float r=length(vU); if(r>1.) discard; float g=exp(-r*r*42.)*1.6+exp(-r*r*7.)*.26+.075*(1.-r)*(1.-r); gl_FragColor=vec4(vC*g*(1.-r*r),0.); }';

// ---- splashes: small crowns where drops hit the ground, set on the surface that the camera really sees
const SV = `precision highp float; attribute vec4 iR; uniform vec4 uS,uLM,uNight; uniform vec2 uPx; uniform sampler2D tZ,uLA,tNL,tE; uniform float uT,uA,uTn; varying vec2 vU; varying vec4 vC; varying float vA; ${MAPUV('uBlkW')}
float H(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){ gl_Position=vec4(2.,2.,2.,1.); vU=vec2(position.x,position.y*.5+.5); float a=uT*(4.6+2.2*iR.w)+iR.w*50.,n=floor(a); a-=n; vA=a; vec2 r=vec2(H(iR.xy*97.+n),H(iR.yz*89.+n*1.3)); vec2 o=mod(r*uS.z-uS.xy,uS.z)-uS.z*.5; vec3 w=vec3(uS.x+o.x,0.,uS.y+o.y); w.y=textureLod(uLA,tvUV(w.xz),0.).z; vec4 v=viewMatrix*vec4(w,1.); float z=-v.z; if(z<.5) return; vec4 q=projectionMatrix*v; vec2 u=q.xy/q.w*.5+.5; if(u.x<0.||u.y<0.||u.x>1.||u.y>1.) return; float b=textureLod(tZ,u,0.).r; if(abs(b-z)>.30+.035*z) return; v.xyz*=b/z; z=b; float s=(.012+.020*iR.w)*(.45+a); s=max(s,uPx.y*z*1.3); v.xyz+=vec3(position.x*s,0.,0.)+(viewMatrix*vec4(0.,(position.y*.5+.5)*s*1.35*(1.-.35*a),0.,0.)).xyz; float ev=.21/max(texelFetch(tE,ivec2(0),0).r,.02); vec3 nl=textureLod(tNL,tvUV(w.xz),0.).rgb; vC=vec4(uNight.x>.5?1.-exp(-1.45*(vec3(.12,.13,.20)+nl*2.6)):vec3(.72,.77,.82),uA*(1.-a)*smoothstep(14.,5.,z)); gl_Position=projectionMatrix*v; }`;
const SF = 'precision highp float; varying vec2 vU; varying vec4 vC; varying float vA; void main(){ float y=vU.y,x=abs(vU.x),w=.22+.62*y*(.5+.5*vA); float c=smoothstep(.34,.0,abs(x-w))*(1.-y)*(1.-y), g=.55*exp(-(x*x*3.+y*y*9.)); float a=min(1.,c*.8+g)*vC.a; if(a<.01) discard; gl_FragColor=vec4(vC.rgb,a); }';
const quadGeo = () => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; };
Object.assign(Rain.prototype, {
  extra(P, W) {
    this.T = W.track;
    const L = W.lamps.list.filter(l => l.dist < 220), g = quadGeo(), a = new Float32Array(L.length * 4), b = new Float32Array(L.length * 4); L.forEach((l, i) => { a.set([l.x, l.y - .05, l.z, l.old ? 2.2 : 3.6], i * 4); b.set([...PAL[l.c], l.old ? 1.5 : 2.2], i * 4); }); g.setAttribute('iP', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('iC', new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = L.length;
    const add = { transparent: true, depthWrite: false, toneMapped: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor }, h = this.halo = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...add, uniforms: { uVP: G.uVP, uOrg: G.uOrg, tRZ: G.tRZ, uNight: G.uNight, uWet: G.uWet }, vertexShader: HV, fragmentShader: HF })); h.frustumCulled = false; h.matrixAutoUpdate = false; h.renderOrder = 21; P.scene.add(h);
    const s = quadGeo(), n = 900; let q = 5; const rnd = () => { q = Math.imul(q ^ q >>> 15, 0x2c1b3c6d) + 0x9e3779b9 | 0; return ((q ^ q >>> 13) >>> 0) / 4294967296; }; s.setAttribute('iR', new THREE.InstancedBufferAttribute(Float32Array.from({ length: n * 4 }, rnd), 4)); s.instanceCount = n;
    this.su = { uS: { value: new THREE.Vector4() }, uLM: G.uLM, tBlk: G.tBlk, uBlkW: G.uBlkW, uCell: G.uCell, uNight: G.uNight, uPx: { value: new THREE.Vector2() }, tZ: { value: null }, uLA: G.uLA, tNL: G.tNL, tE: { value: null }, uT: G.uTime, uA: { value: 0 }, uTn: { value: 0 } }; this.sm = new THREE.Mesh(s, new THREE.ShaderMaterial({ uniforms: this.su, vertexShader: SV, fragmentShader: SF, transparent: true, depthTest: false, depthWrite: false, toneMapped: false })); this.sm.frustumCulled = false; this.sm.matrixAutoUpdate = false; this.scene.add(this.sm);
  },
  set(on) { this.on = on; if (this.halo) this.halo.visible = on; },
});
