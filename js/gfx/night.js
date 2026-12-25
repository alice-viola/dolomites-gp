// Night: colours of the neon city and the map of the light that lamps and signs throw on streets and walls
import * as THREE from 'three';
import { G } from './lib.js'; import { Pass } from './fsq.js';

// the same eight colours are used by the shaders (wPal in lib.js): 0 warm, 1 cyan, 2 magenta, 3 violet, 4 amber, 5 green, 6 red, 7 cold white
export const PAL = [[1, .60, .27], [.06, .80, 1], [1, .07, .55], [.40, .15, 1], [1, .36, .03], [.18, 1, .38], [1, .05, .07], [.70, .86, 1]];
// every quarter of the city (260 m) has its own three colours, the first one is the most common
export const SCHEMES = [[1, 2, 7], [2, 1, 4], [3, 2, 1], [4, 2, 3], [1, 3, 5], [2, 4, 7]];
const f = Math.fround, fr = v => f(v - Math.floor(v)); // same hash as wH in lib.js
const hash = (x, y) => { let a = fr(f(x) * f(.1031)), b = fr(f(y) * f(.1031)), c = fr(f(x) * f(.1031)); const d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33); a += d; b += d; c += d; return fr((a + b) * c); };
export const scheme = (x, z) => SCHEMES[Math.min(5, Math.floor(hash(Math.floor(x / 260), Math.floor(z / 260)) * 6))];

// lights: { x, y, z, c: palette index or [r, g, b], w: strength, r: reach in metres }. Drawn from above into one picture of the city, hidden parts behind houses stay dark
export function bakeNight(P, lights) {
  const r = P.r, L = P.lm; if (!L) return; const N = 1536, n = lights.length, a = new Float32Array(n * 4), b = new Float32Array(n * 3);
  lights.forEach((l, i) => { const c = Array.isArray(l.c) ? l.c : PAL[l.c]; a.set([l.x, l.y, l.z, l.r], i * 4); b.set([c[0] * l.w, c[1] * l.w, c[2] * l.w], i * 3); });
  const mk = () => new THREE.WebGLRenderTarget(N, N, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }), T = mk(), O = P.nl ||= mk();
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iP', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('iC', new THREE.InstancedBufferAttribute(b, 3)); g.instanceCount = n;
  const m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, toneMapped: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { tG: { value: L.G.texture }, tS: { value: L.S.texture }, k: { value: new THREE.Vector4(L.x, L.z, 1 / L.size, L.size) } },
    vertexShader: 'attribute vec4 iP; attribute vec3 iC; uniform vec4 k; varying vec2 vW; flat varying vec4 vP; flat varying vec3 vC; void main(){ vP=iP; vC=iC; vW=iP.xz+position.xy*iP.w; gl_Position=vec4((vW-k.xy)*k.z*2.-1.,.5,1.); }',
    fragmentShader: 'precision highp float; uniform sampler2D tG,tS; uniform vec4 k; varying vec2 vW; flat varying vec4 vP; flat varying vec3 vC; void main(){ vec2 u=(vW-k.xy)*k.z; float g=textureLod(tG,u,0.).r; vec3 p=vec3(vW.x,g+1.,vW.y), d=vP.xyz-p; float r=length(d.xz), f=max(1.-r*r/(vP.w*vP.w),0.); if(f<=0.) discard; float v=1.; for(int i=1;i<14;i++){ float t=float(i)/14.; if(r*t<2.4||r*(1.-t)<2.) continue; v*=1.-smoothstep(.2,1.6,textureLod(tS,u+d.xz*t*k.z,0.).r-p.y-d.y*t); } gl_FragColor=vec4(vC*f*f*v/(dot(d,d)*.6+7.),1.); }' });
  const s = new THREE.Scene(), q = new THREE.Mesh(g, m), c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); q.frustumCulled = false; s.add(q); const cc = r.getClearColor(new THREE.Color()), ca = r.getClearAlpha(); r.setRenderTarget(T); r.setClearColor(0, 0); r.clear(); r.render(s, c); r.setRenderTarget(null); r.setClearColor(cc, ca); g.dispose(); m.dispose();
  // places with something above them (the first metres of a tunnel, the edge under a house wall) take the light of the open places beside them, else a dark strip stays there
  const mask = new Uint8Array(N * N), px = L.size / N; for (const [x, z] of P.under ?? []) mask[Math.floor((z - L.z) / px) * N + Math.floor((x - L.x) / px)] = 255; const tM = new THREE.DataTexture(mask, N, N, THREE.RedFormat); tM.needsUpdate = true;
  new Pass('uniform sampler2D tT,tG,tS,tM; float cov(vec2 u){ return max(step(1.8,textureLod(tS,u,0.).r-textureLod(tG,u,0.).r),step(.5,textureLod(tM,u,0.).r)); } void main(){ ivec2 c=ivec2(gl_FragCoord.xy), M=textureSize(tT,0)-1; vec4 o=texelFetch(tT,c,0); vec2 d=1./vec2(textureSize(tT,0)); if(cov(vUv)>.5){ vec4 s=vec4(0.); float w=0.; for(int j=-3;j<=3;j++) for(int i=-3;i<=3;i++){ vec2 q=vec2(i,j); if(cov(vUv+q*d)>.5) continue; float k=exp(-.3*dot(q,q)); s+=k*texelFetch(tT,clamp(c+ivec2(i,j),ivec2(0),M),0); w+=k; } if(w>0.) o=s/w; } gl_FragColor=o; }', { tT: { value: T.texture }, tG: { value: L.G.texture }, tS: { value: L.S.texture }, tM: { value: tM } }).render(r, O); r.setRenderTarget(null); T.dispose(); tM.dispose(); G.tNL.value = O.texture;
}
