// Ground: adaptive LiDAR mesh, aerial-photo macro colour, procedural close-up materials chosen by the land-use map.
import * as THREE from 'three';
import { bakeSurfaces, G as GL } from '../gfx/bake.js'; import { adopt } from '../gfx/lib.js'; import { SURF_PARS } from '../gfx/surface.js'; import { GARDA, ROAD } from './place.js';
export const X0 = -2048, Z0 = -2560, SIZE = 4608;
export async function loadTerrain(renderer, load) {
  const [meta, buf, bc, cls] = await Promise.all([load('assets/terrain.json', 'json'), load('assets/terrain.bin', 'arrayBuffer'), load('assets/ground_albedo.bc1', 'arrayBuffer'), load('assets/ground_class.bin', 'arrayBuffer')]);
  // the lap: one picture of the whole square. The long road: a stack of pictures, one for each block of 512 m, all of one size after the other
  const mips = [], nb = ROAD ? (await load('assets/blocks.json')).list.length : 1, PX = ROAD ? 768 : 8192; let o = 0; for (let s = PX; s >= (ROAD ? 12 : 4); s >>= 1) { const n = s * s / 2 * nb; mips.push({ data: new Uint8Array(bc, o, n), width: s, height: s }); o += n; }
  const macro = ROAD ? new THREE.CompressedArrayTexture(mips, PX, PX, nb, THREE.RGB_S3TC_DXT1_Format) : new THREE.CompressedTexture(mips, PX, PX, THREE.RGB_S3TC_DXT1_Format), CS = ROAD ? Math.ceil(Math.sqrt(nb)) * 512 : SIZE; macro.minFilter = THREE.LinearMipmapLinearFilter; macro.magFilter = THREE.LinearFilter; macro.anisotropy = 8; macro.needsUpdate = true;
  const klass = new THREE.DataTexture(new Uint8Array(cls), CS, CS, THREE.RedFormat, THREE.UnsignedByteType); klass.minFilter = klass.magFilter = THREE.NearestFilter; klass.unpackAlignment = 1; klass.needsUpdate = true;
  const T = bakeSurfaces(renderer).g, m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
  m.customProgramCacheKey = () => 'terrain'; m.onBeforeCompile = sh => { Object.assign(sh.uniforms, { tMacro: { value: macro }, tClass: { value: klass }, surfA: { value: T.A }, surfB: { value: T.B } });
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nuniform ${ROAD ? 'sampler2DArray' : 'sampler2D'} tMacro; uniform sampler2D tClass; ${SURF_PARS(T.size)}
      const int LAY[11]=int[11](${GL.asphalt},${GL.sett},${GL.slabs},${GL.grass},${GL.dirt},${GL.gravel},${GL.concrete},${GL.ballast},${GL.leaves},${GL.cliff},${GL.grass});`)
      .replace('#include <map_fragment>', `vec3 wp=tvWorld(-vViewPosition), wa=wp+uOrg; float dist=length(vViewPosition); vec3 wn=tvDirW(normalize(vNormal)); vec2 jit=(vec2(sNoise(wa.xz*1.7),sNoise(wa.xz*1.7+40.))-.5)*.55+(tvIGN(gl_FragCoord.xy)-.5)*.10;
        ${ROAD ? 'vec2 gf,cf; vec4 gb=tvBlk(wp.xz,gf); if(gb.a<.5) gb=tvBlk(wp.xz-normalize(wn.xz+1e-4)*1.5,gf); vec4 cb=tvBlk(wp.xz+jit,cf); if(cb.a<.5){ cb=gb; cf=gf; } const float gk=760./512./768.; vec3 mc=textureGrad(tMacro,vec3((gf*760.+4.)/768.,gb.z),dFdx(wp.xz)*gk,dFdy(wp.xz)*gk).rgb; int cl=int(texelFetch(tClass,ivec2(cb.xy*512.+min(floor(cf*512.),511.)),0).r*255.+.5);' : `vec2 gu=(wp.xz-vec2(${X0}.,${Z0}.))/${SIZE}.; vec3 mc=texture2D(tMacro,gu).rgb; int cl=int(texelFetch(tClass,ivec2(clamp(floor(wp.xz-vec2(${X0}.,${Z0}.)+jit),vec2(0.),vec2(${SIZE - 1}.))),0).r*255.+.5);`} mc=mc*mc*.5; int ly=LAY[min(cl,10)]; ${GARDA ? 'vec3 gx=dFdx(wp), gy=dFdy(wp), gn=cross(gx,gy); gn=normalize(mix(gn/max(length(gn),1e-9)*(dot(gn,wn)<0.?-1.:1.),wn,.3)); if(gn.y<.80)' : 'if(wn.y<.62)'} ly=${GL.cliff};
        vec2 mu=ly==${GL.cliff}?(abs(wn.x)>abs(wn.z)?wp.zy:wp.xy):wp.xz, ma=ly==${GL.cliff}?(abs(wn.x)>abs(wn.z)?wa.zy:wa.xy):wa.xz; vec2 sdx=dFdx(mu),sdy=dFdy(mu); Surf sf=surfTex(mu,float(ly),sdx,sdy);
        ${GARDA ? `if(ly==${GL.cliff}){ vec2 q=abs(gn.xz); q*=q*q; float k=q.x/max(q.x+q.y,1e-6); k=smoothstep(.25,.75,k); mu=wp.zy; ma=wa.zy; sf=surfTex(mu,${GL.cliff}.,gx.zy,gy.zy); Surf sg=surfTex(wp.xy,${GL.cliff}.,gx.xy,gy.xy); sf.c=mix(sg.c,sf.c,k); sf.h=mix(sg.h,sf.h,k); if(k<.5){ mu=wp.xy; ma=wa.xy; } sdx=k<.5?gx.xy:gx.zy; sdy=k<.5?gy.xy:gy.zy; }` : ''} float nearF=smoothstep(170.,25.,dist); float big=sNoise(wa.xz*.13)*.6+sNoise(wa.xz*.6)*.4;
        vec3 dc=sf.c/.8; if(cl==3||cl==10||cl==8){ mc*=.80+.4*big; } diffuseColor.rgb=mc*mix(vec3(1.),dc,nearF); float isC=ly==${GL.cliff}?1.:0.; Surf s2; if(isC>.5){ vec2 m2=mat2(.956,.292,-.292,.956)*ma*.205+3.3; s2=surfTex(m2,${GL.cliff}.,mat2(.956,.292,-.292,.956)*sdx*.205,mat2(.956,.292,-.292,.956)*sdy*.205); float st=sNoise(vec2(ma.x*.55,ma.y*.045)+9.), pa=sNoise(ma*.032+2.), ld=smoothstep(.50,.70,wn.y+(s2.h-.5)*.5+(pa-.5)*.35); vec3 rc=vec3(.225,.212,.190)*mix(vec3(1.),dc,.25+.75*nearF)*(s2.c/.8)*(.72+.62*pa); rc=mix(rc,rc*vec3(1.18,.90,.62),smoothstep(.52,.80,sNoise(ma*vec2(.09,.05)+30.))*.8); rc*=1.-.42*smoothstep(.55,.85,st); rc=mix(rc,vec3(.050,.066,.026)*(.6+.8*s2.h),ld*.85); diffuseColor.rgb=mix(diffuseColor.rgb,rc,.88); }
        float gAO=mix(1.,sf.ao,nearF); if(isC>.5) gAO*=mix(1.,s2.ao,smoothstep(1200.,300.,dist));`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.95,clamp(sf.r+.05,.3,1.),nearF);')
      .replace('#include <normal_fragment_maps>', 'sf.n.xy*=mix(.0,1.,nearF); if(isC>.5){ sf.n.xy+=vec2(.956*s2.n.x+.292*s2.n.y,-.292*s2.n.x+.956*s2.n.y)*1.1*smoothstep(1200.,300.,dist); } normal=surfNormal(normalize(sf.n),normal,dFdx(-vViewPosition),dFdy(-vViewPosition),sdx,sdy);')
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n{ float nt=(cl==3||cl==4||cl==8||cl==10||isC>.5)?mix(.0,.35,nearF):1.; material.specularColor*=nt; material.specularColorBlended*=nt; material.specularF90*=nt; }') // grass, soil and rock have no sheen
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse*=gAO; reflectedLight.indirectSpecular*=gAO*.6;'); };
  adopt(m); const group = new THREE.Group(), shadow = [];
  for (const [x, z, nv, ni, off, y0, y1, big] of meta.tiles) { if (!ni) continue; const xz = new Uint16Array(buf, off, nv * 2), y = new Float32Array(buf, off + nv * 4, nv), n = new Int8Array(buf, off + nv * 8, nv * 4), I = new (big ? Uint32Array : Uint16Array)(buf, off + nv * 12, ni), p = new Float32Array(nv * 3);
    for (let i = 0; i < nv; i++) { p[i * 3] = xz[i * 2]; p[i * 3 + 1] = y[i]; p[i * 3 + 2] = xz[i * 2 + 1]; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(128, (y0 + y1) / 2, 128), Math.hypot(181, (y1 - y0) / 2)); g.boundingBox = new THREE.Box3(new THREE.Vector3(0, y0, 0), new THREE.Vector3(256, y1, 256));
    const k = new THREE.Mesh(g, m); k.position.set(x, 0, z); k.updateMatrixWorld(); k.matrixAutoUpdate = false; k.layers.enable(1); group.add(k); }
  return { group, material: m, klass: new Uint8Array(cls) };
}

// The ground is one closed surface, so the hill runs down through the mouth of a tunnel: cut out what lies inside the tube.
// Runs after the light map is made, because the map needs the closed hill.
export function cutTunnels(group, T) {
  const M = .42, H0 = -.35, H1 = 4.88; let cut = 0;
  for (const [a, b, kind] of T.meta.structures) if (kind === 'tunnel') {
    const W = (T.meta.windows || []).filter(([u, v]) => u >= a && v <= b), wide = s => W.some(([u, v]) => s > u && s < v) ? 2.7 : M, F = T.meta.windows ? 5 : 1, s0 = a - F, s1 = b + F, A = a - 6, N = b + 12 - a, X = [], Z = []; for (let k = 0; k <= N; k++) { X.push(T.x[T.ix(A + k)]); Z.push(T.z[T.ix(A + k)]); } const bx = [Math.min(...X) - 60, Math.max(...X) + 60, Math.min(...Z) - 60, Math.max(...Z) + 60]; // on a cliff one triangle can be 50 m long
    for (const m of group.children) {
      const { x: ox, z: oz } = m.position; if (ox > bx[1] || ox + 256 < bx[0] || oz > bx[3] || oz + 256 < bx[2]) continue;
      const g = m.geometry, P = g.attributes.position.array, Q = g.attributes.normal.array, I = g.index.array, nv = P.length / 3, C = new Array(nv), p = [], q = [], out = [];
      // how far a point is outside each of the six sides of the tube (all negative = inside)
      const sides = v => { if (C[v] !== undefined) return C[v]; const x = P[v * 3] + ox, z = P[v * 3 + 2] + oz; if (x < bx[0] || x > bx[1] || z < bx[2] || z > bx[3]) return C[v] = null; let e = 1e9, k = 0; const near = (u, v, q) => { for (let i = Math.max(0, u); i <= Math.min(N, v); i += q) { const w = (X[i] - x) ** 2 + (Z[i] - z) ** 2; if (w < e) { e = w; k = i; } } }; near(0, N, 12); near(N, N, 1); near(k - 12, k + 12, 1); const i = T.ix(A + k), c = Math.cos(T.yaw[i]), f = Math.sin(T.yaw[i]), dx = x - X[k], dz = z - Z[k], along = dx * f - dz * c, d = dx * c + dz * f, s = A + k + along, h = P[v * 3 + 1] - T.y[i] - T.slope[i] * along - T.cross[i] * d; return C[v] = [s0 - s, s - s1, -T.bl[i] - M - d, d - T.br[i] - wide(s), H0 - h, h - H1]; };
      const mix = (u, v, t) => ({ p: u.p.map((w, j) => w + (v.p[j] - w) * t), n: u.n.map((w, j) => w + (v.n[j] - w) * t), g: u.g.map((w, j) => w + (v.g[j] - w) * t) }), id = v => { if (v.i !== undefined) return v.i; p.push(...v.p); q.push(...v.n.map(Math.round), 0); return v.i = nv + p.length / 3 - 1; }, emit = L => { for (let k = 1; k + 1 < L.length; k++) out.push(id(L[0]), id(L[k]), id(L[k + 1])); };
      let hit = false; for (let t = 0; t < I.length; t += 3) {
        const v = [I[t], I[t + 1], I[t + 2]], G = v.map(sides); if (G.some(e => !e) || [0, 1, 2, 3, 4, 5].some(j => G.every(e => e[j] >= 0))) { out.push(...v); continue; }
        let L = v.map((i, k) => ({ i, p: [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], n: [Q[i * 4], Q[i * 4 + 1], Q[i * 4 + 2]], g: G[k] })); hit = true; cut++;
        for (let j = 0; j < 6 && L.length; j++) { const inn = [], ex = []; L.forEach((u, k) => { const w = L[(k + 1) % L.length], a = u.g[j], b = w.g[j]; (a < 0 ? inn : ex).push(u); if (a < 0 !== b < 0) { const c = mix(u, w, a / (a - b)); inn.push(c); ex.push(c); } }); if (ex.length > 2) emit(ex); L = inn.length > 2 ? inn : []; }
      }
      if (!hit) continue; const np = new Float32Array(P.length + p.length), nq = new Int8Array(Q.length + q.length); np.set(P); np.set(p, P.length); nq.set(Q); nq.set(q, Q.length);
      const e = new THREE.BufferGeometry(); e.setAttribute('position', new THREE.BufferAttribute(np, 3)); e.setAttribute('normal', new THREE.BufferAttribute(nq, 4, true)); e.setIndex(new THREE.BufferAttribute(new Uint32Array(out), 1)); e.boundingSphere = g.boundingSphere; e.boundingBox = g.boundingBox; m.geometry = e;
    }
  }
  return cut;
}
