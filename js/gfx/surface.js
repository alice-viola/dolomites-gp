// One material for everything built from stone, plaster, tiles, metal and glass. Geometry attributes:
//   position, normal, uv (METRES: u along the surface, v up), tint (Uint8x4 normalized: sqrt(linear rgb), a = baked ambient occlusion), layer (Uint8, id from S)
import * as THREE from 'three';
import { bakeSurfaces, S, SURF } from './bake.js';

export const SURF_PARS = n => /* glsl */`
precision highp sampler2DArray; uniform sampler2DArray surfA, surfB; const float SURF_M[${n.length}]=float[${n.length}](${n.map(v => v.toFixed(3)).join(',')});
struct Surf { vec3 c; float r, ao, h; vec3 n; };
float sHash(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float sNoise(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); return mix(mix(sHash(i),sHash(i+vec2(1,0)),f.x),mix(sHash(i+vec2(0,1)),sHash(i+vec2(1,1)),f.x),f.y); }
Surf surfTex(vec2 m, float layer, vec2 dx, vec2 dy){ float k=1./SURF_M[int(layer+.5)]; vec4 a=textureGrad(surfA,vec3(m*k,layer),dx*k,dy*k), b=textureGrad(surfB,vec3(m*k,layer),dx*k,dy*k); Surf s; s.c=a.rgb*a.rgb*1.25; s.r=a.a; s.ao=b.z; s.h=b.w; s.n=vec3(b.xy*2.-1.,0.); s.n.z=sqrt(max(.05,1.-dot(s.n.xy,s.n.xy))); return s; }
// tangent-space normal -> view space, frame from screen derivatives of the metric uv
vec3 surfNormal(vec3 n, vec3 N, vec3 dpx, vec3 dpy, vec2 dx, vec2 dy){ vec3 a=cross(dpy,N), b=cross(N,dpx), T=a*dx.x+b*dy.x, B=a*dx.y+b*dy.y; float s=max(dot(T,T),dot(B,B)); if(s<1e-20) return N; float i=inversesqrt(s); return normalize(T*i*n.x+B*i*n.y+N*n.z); }
`;
export const packTint = (hex, ao = 1) => { const c = hex instanceof THREE.Color ? hex : new THREE.Color(hex); return [Math.sqrt(c.r) * 255, Math.sqrt(c.g) * 255, Math.sqrt(c.b) * 255, ao * 255].map(v => Math.max(0, Math.min(255, Math.round(v)))); };

export function surfaceMaterial(renderer, { side = THREE.FrontSide, auto = false } = {}) {
  const T = bakeSurfaces(renderer).b, m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1, side });
  m.customProgramCacheKey = () => 'surface' + auto;
  m.onBeforeCompile = sh => {
    sh.uniforms.surfA = { value: T.A }; sh.uniforms.surfB = { value: T.B };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tint; attribute float layer; varying vec4 vTint; varying vec2 vM; flat varying float vLayer; varying vec3 vWP;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvTint=tint; vLayer=layer;\n${auto ? 'vec3 aU=abs(normal.y)>.995?vec3(1.,0.,0.):normalize(vec3(normal.z,0.,-normal.x)); vM=vec2(dot(position,aU),dot(position,cross(normal,aU)));' : 'vM=uv;'}\n#ifdef USE_INSTANCING\nvWP=(modelMatrix*instanceMatrix*vec4(position,1.)).xyz;\n#else\nvWP=(modelMatrix*vec4(position,1.)).xyz;\n#endif`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec4 vTint; varying vec2 vM; flat varying float vLayer; varying vec3 vWP;\n${SURF_PARS(T.size)}`)
      .replace('#include <map_fragment>', `float sLay=vLayer; vec3 sTin=vTint.rgb*vTint.rgb; ${auto ? `if(!gl_FrontFacing){ sLay=${S.wood}.; sTin=vec3(.20,.125,.07); }` : ''} vec2 sdx=dFdx(vM), sdy=dFdy(vM); Surf sf=surfTex(vM,sLay,sdx,sdy); int sl=int(sLay+.5);
        float sbig=sNoise(vWP.xz*.23+vWP.y*.17)*.6+sNoise(vWP.zy*.9+vWP.x*.7)*.4; vec3 stint=sTin; diffuseColor.rgb=stint*sf.c*(sl==${S.glass}?1.:.88+.24*sbig)*mix(.55,1.,vTint.a);`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=clamp(sf.r+.10*(sbig-.5),.03,1.);`)
      .replace('#include <metalnessmap_fragment>', `float metalnessFactor=(sl==${S.metal})?1.:0.;`)
      .replace('#include <normal_fragment_maps>', `normal=surfNormal(sf.n,normal,dFdx(-vViewPosition),dFdy(-vViewPosition),sdx,sdy);`)
      .replace('#include <aomap_fragment>', `float sao=sf.ao*vTint.a; reflectedLight.indirectDiffuse*=sao; reflectedLight.indirectSpecular*=sao*sao; reflectedLight.directSpecular*=sf.ao;`);
  };
  return m;
}
export { S, SURF };
