// Atmosphere + raymarched cumulus, baked once per time of day into a panorama (rgb = radiance); gives ambient SH, fog colours and the reflection cube.
import * as THREE from 'three';
import { Pass, rt } from './fsq.js';

const NOISE = /* glsl */`
float h13(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float n3(vec3 p){ vec3 i=floor(p),f=p-i; f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm3(vec3 p,int o){ float a=.5,s=0.,n=0.; for(int i=0;i<o;i++){ s+=a*n3(p); n+=a; a*=.5; p=p*2.03+17.3; } return s/n; }`;
// panorama mapping: u = azimuth (0 = north, clockwise), v = sqrt-spaced elevation
export const SKY_MAP = /* glsl */`
vec2 skyUV(vec3 d){ float e=asin(clamp(d.y,-1.,1.)); return vec2(atan(d.x,-d.z)*.15915494+.5, .06+.94*sqrt(clamp(e*.63661977,0.,1.))); }
vec3 skyDir(vec2 uv){ float a=(uv.x-.5)*6.2831853, k=max(0.,(uv.y-.06)/.94), e=k*k*1.57079633; return vec3(sin(a)*cos(e),sin(e),-cos(a)*cos(e)); }`;
const ATMO = /* glsl */`
const float RE=6360e3, RA=6440e3; const vec3 BR=vec3(5.8,13.5,33.1)*1e-6, BO=vec3(.65,1.88,.085)*1e-6; uniform float turb;
vec2 sph(vec3 o,vec3 d,float R){ float b=dot(o,d),c=dot(o,o)-R*R,h=b*b-c; if(h<0.) return vec2(-1.); h=sqrt(h); return vec2(-b-h,-b+h); }
vec3 dens(float h){ return vec3(exp(-h/8000.),exp(-h/1200.),max(0.,1.-abs(h-25000.)/15000.)); }
vec3 depth2(vec3 p,vec3 d){ float L=sph(p,d,RA).y,s=L/8.; vec3 a=vec3(0.); for(int i=0;i<8;i++) a+=dens(length(p+d*(float(i)+.5)*s)-RE)*s; return a; }
vec3 trans(vec3 a){ return exp(-(BR*a.x+vec3(4.4e-6*turb)*a.y*1.1+BO*a.z)); }
vec3 atmosphere(vec3 d,vec3 s,out vec3 T){ vec3 o=vec3(0.,RE+300.,0.); float L=sph(o,d,RA).y; vec2 g=sph(o,d,RE); if(g.x>0.) L=min(L,g.x); float mu=dot(d,s),pr=.0596831*(1.+mu*mu),G=.78,pm=.1193662*(1.-G*G)*(1.+mu*mu)/((2.+G*G)*pow(1.+G*G-2.*G*mu,1.5)); vec3 od=vec3(0.),R=vec3(0.),Mi=vec3(0.),Mu=vec3(0.); float prev=0.;
  for(int i=0;i<28;i++){ float x=(float(i)+1.)/28.,t=L*x*x,st=t-prev; vec3 p=o+d*(prev+st*.5); prev=t; float h=length(p)-RE; vec3 k=dens(h)*st; od+=k; vec3 Tr=trans(od+depth2(p,s)); R+=Tr*k.x; Mi+=Tr*k.y; Mu+=trans(od)*(BR*k.x+4.4e-6*turb*k.y); }
  T=trans(od); return 22.*(R*BR*pr+Mi*4.4e-6*turb*pm)+Mu*vec3(.30,.42,.60)*.55*smoothstep(-.12,.35,s.y); }`;

// tiling 3D noise for the clouds: r = Perlin-Worley (soft body), g b a = billows of three sizes
let noiseTex = null;
function cloudNoise(renderer) {
  if (noiseTex) return noiseTex; const N = 128, T = new THREE.WebGL3DRenderTarget(N, N, N, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, depthBuffer: false, generateMipmaps: false }); T.texture.wrapR = THREE.RepeatWrapping;
  const P = new Pass(`uniform float z; uint uh(uint x){ x^=x>>16; x*=0x7feb352dU; x^=x>>15; x*=0x846ca68bU; x^=x>>16; return x; } uint hs(ivec3 p){ return uh(uint(p.x)*1597334677U^uh(uint(p.y)*3812015801U^uint(p.z)*2798796415U)); } vec3 h3(ivec3 p){ uint n=hs(p); return vec3(float(n&1023U),float((n>>10)&1023U),float((n>>20)&1023U))/1023.; }
    float worley(vec3 p,int f){ p*=float(f); ivec3 i=ivec3(floor(p)); vec3 q=fract(p); float d=9.; for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) for(int k=-1;k<=1;k++){ ivec3 g=ivec3(x,y,k),c=((i+g)%f+f)%f; vec3 r=vec3(g)+h3(c+ivec3(f*7))-q; d=min(d,dot(r,r)); } return 1.-sqrt(d); }
    float gr(ivec3 c,vec3 q){ return dot(normalize(h3(c)*2.-1.+1e-4),q); } float perlin(vec3 p,int f){ p*=float(f); ivec3 i=ivec3(floor(p)); vec3 q=fract(p),u=q*q*q*(q*(q*6.-15.)+10.); float s=0.; for(int k=0;k<8;k++){ ivec3 g=ivec3(k&1,(k>>1)&1,(k>>2)&1),c=((i+g)%f+f)%f+ivec3(f*13); vec3 w=mix(1.-u,u,vec3(g)); s+=w.x*w.y*w.z*gr(c,q-vec3(g)); } return s; }
    void main(){ vec3 p=vec3(vUv,z); float a=1.,s=0.,n=0.; int f=4; for(int o=0;o<5;o++){ s+=a*perlin(p,f); n+=a; a*=.55; f*=2; } float pf=clamp(s/n*1.5+.5,0.,1.); float w4=worley(p,4),w8=worley(p,8),w16=worley(p,16),w32=worley(p,32),w56=worley(p,56); float wf=clamp(w4*.6+w8*.28+w16*.12,0.,1.);
      gl_FragColor=vec4(clamp(wf+(1.-wf)*pf*1.0-.02,0.,1.)*.55+pf*.45,clamp(w8*.62+w16*.26+w32*.12,0.,1.),clamp(w16*.62+w32*.26+w56*.12,0.,1.),clamp(w32*.65+w56*.35,0.,1.)); }`, { z: { value: 0 } });
  for (let i = 0; i < N; i++) { P.u.z.value = (i + .5) / N; P.render(renderer, T, i); } renderer.setRenderTarget(null); return noiseTex = T.texture;
}
// closed rain clouds: heavy folds lit from above, brighter where they are thin and towards the hidden sun, rain curtains above the horizon. alpha 0 = the sun is covered
const STORM = `${NOISE}\n${SKY_MAP}\nuniform vec3 sun; uniform float seed,ps,night; void main(){ vec3 d=skyDir(vUv); vec2 p=d.xz/(d.y+.13)*1.35+seed; vec2 w=vec2(fbm3(vec3(p*.7,1.),5),fbm3(vec3(p*.7+5.2,7.),5))-.5; vec2 q=p+w*2.1; float a=fbm3(vec3(q*.8,3.),7), b=fbm3(vec3(q*2.7+w*3.,9.),6), r=1.-abs(fbm3(vec3(q*1.5,21.),5)*2.-1.); float D=smoothstep(.28,.74,a*.62+b*.24+r*.14); float mu=max(dot(normalize(vec3(d.x,d.y*.7,d.z)),normalize(vec3(sun.x,sun.y*.7,sun.z))),0.), low=smoothstep(.55,.12,sun.y);
    float L=mix(1.55,.34,D)*(.80+.45*b); vec3 c=mix(vec3(.50,.58,.70),vec3(.66,.70,.75),1.-D)*L; vec3 gl=mix(vec3(1.04,1.02,.98),vec3(1.55,1.02,.62),low); c*=mix(vec3(1.),gl*(1.+.9*(1.-D)),.75*pow(mu,5.)+.22*mu*mu);
    float ho=exp(-d.y*8.5); vec3 h=mix(vec3(.60,.67,.76),gl*vec3(.72,.70,.68),.65*mu*mu)*1.12; vec2 az=normalize(d.xz+1e-5); float cur=fbm3(vec3(az*7.+vec2(d.y*2.2,0.),d.y*1.1+seed),5); c=mix(c,h,ho*.86); c*=1.-.34*smoothstep(.46,.74,cur)*smoothstep(.02,.07,d.y)*smoothstep(.42,.10,d.y);
    if(night>.5){ // clouds lit from below by the neon city: folds glow violet and pink, holes are deep blue
      float side=.5+.5*dot(az,normalize(vec2(.8,-.6))), fold=smoothstep(.30,.80,D)*(.55+.9*b); vec3 lo_=mix(vec3(.10,.42,.95),vec3(1.,.16,.66),smoothstep(.25,.75,side+.25*(cur-.5))), hi_=mix(vec3(.10,.17,.44),vec3(.30,.13,.46),side); c=mix(vec3(.022,.030,.075),hi_*vec3(.55,.62,.80),fold*.8)*(.50+.6*b)+lo_*.42*exp(-d.y*7.)*(.45+.9*fold)+lo_*.50*exp(-d.y*24.); c*=1.-.45*smoothstep(.46,.74,cur)*smoothstep(.02,.07,d.y)*smoothstep(.42,.10,d.y); }
    gl_FragColor=vec4(c,0.); }`;
export function bakeSky(renderer, sun, { cover = .37, turbidity = 1.6, seed = 7, skyK = .155, rain = 0, night = false } = {}) {
  const W = 4096, H = 1024, tex = rt(W, H, { wrapS: THREE.RepeatWrapping }), PASSES = rain ? 1 : 3;
  const p = rain ? new Pass(STORM, { sun: { value: sun }, seed: { value: seed }, ps: { value: 0 }, night: { value: +night } }) : new Pass(`precision highp sampler3D; uniform sampler3D tN; uniform float ps;\n${NOISE}\n${SKY_MAP}\n${ATMO}\nuniform vec3 sun; uniform float cover, seed; const float Z0=2150., DZ=1750.;
  float rm(float v,float a,float b){ return clamp((v-a)/(b-a),0.,1.); }
  float cloud(vec3 p,bool fine){ float h=(p.y-Z0)/DZ; if(h<=0.||h>=1.) return 0.; vec3 o=vec3(seed*.137,0.,seed*.291); float cl=textureLod(tN,vec3(p.xz/31000.+seed*.173,.31+seed*.07),0.).r, cv=clamp(cover+(cl-.60)*1.15,0.,1.); if(cv<.02) return 0.;
    float gr=smoothstep(0.,.06,h)*(1.-smoothstep(.16+.62*cv,.30+.80*cv,h)); if(gr<=0.) return 0.; vec4 n=textureLod(tN,p/vec3(8200.,7200.,8200.)+o,0.); float b=n.r*.72+n.g*.28, d=rm(b*gr,1.-cv*.86-.06,1.-cv*.30); if(d<=0.) return 0.;
    if(fine){ vec4 f=textureLod(tN,p/2300.+o.zyx,0.),g=textureLod(tN,p/760.+o,0.); float e=f.g*.52+f.b*.28+g.b*.20; e=mix(1.-e,e,.0)*.0+(1.-e); d=rm(d,e*mix(.30,.62,smoothstep(.0,.5,h)),1.); } return d; }
  void main(){ vec3 d=skyDir(vUv); d.y=max(d.y,.0008); d=normalize(d); vec3 T; vec3 sky=atmosphere(d,sun,T); vec3 sunC=trans(depth2(vec3(0.,RE+1500.,0.),sun))*22.*.055; vec3 amb=vec3(.30,.40,.56)*.32*smoothstep(-.1,.4,sun.y);
    // cirrus: long fibres
    if(d.y>.02){ vec2 c=d.xz/d.y*8000.; c=mat2(.86,.5,-.5,.86)*c; vec2 w=vec2(fbm3(vec3(c*.00004+3.,5.),3),fbm3(vec3(c*.00004+31.,5.),3))-.5; c+=w*5200.; float m1=smoothstep(.50,.74,fbm3(vec3(c*vec2(.000028,.00005)+9.+seed,3.),4)), s=fbm3(vec3(c*vec2(.00007,.0009)+seed,1.),7)*.65+fbm3(vec3(c*vec2(.0004,.0042),2.),4)*.35; sky+=vec3(1.,.98,.95)*sunC*.115*m1*smoothstep(.34,.80,s)*smoothstep(.03,.3,d.y); }
    vec2 r=vec2(Z0,Z0+DZ)/max(d.y,.012); r=min(r,vec2(52000.)); const float n=84.; float st=(r.y-r.x)/n,j=fract(h13(vec3(gl_FragCoord.xy,3.))+ps),A=1.; vec3 C=vec3(0.); float mu=dot(d,sun),dist=0.,wsum=0.; // two-lobe phase, three orders of scattering
    float g1=.76,g2=-.18; vec3 PH; for(int o=0;o<3;o++){ float q=pow(.5,float(o)),a=g1*q,b=g2*q; PH[o]=mix((1.-a*a)/pow(1.+a*a-2.*a*mu,1.5),(1.-b*b)/pow(1.+b*b-2.*b*mu,1.5),.42); }
    if(st>0.) for(float i=0.;i<n;i++){ vec3 p=d*(r.x+(i+j)*st); if(cloud(p,false)<=0.) continue; float D=cloud(p,true); if(D>.003){ float l=0.; for(float k=1.;k<=6.;k++) l+=cloud(p+sun*k*k*17.,k<4.)*(k*34.-17.); float a=1.-exp(-D*.030*st), hh=clamp((p.y-Z0)/DZ,0.,1.); vec3 be=vec3(exp(-l*.026),.42*exp(-l*.0082),.20*exp(-l*.0024)); float s=dot(be,PH)*mix(1.-.55*exp(-D*9.),1.,.5+.5*mu*step(0.,mu)); vec3 L=sunC*s*2.05+amb*(.50+1.15*hh)*(.75+.25*exp(-D*4.)); C+=A*a*L; dist+=A*a*(r.x+(i+j)*st); wsum+=A*a; A*=1.-a; if(A<.015) break; } }
    float far=wsum>0.?dist/wsum:0.; float hz=1.-exp(-far*.000042*(1.+turb*.25)); C=mix(C,sky*(1.-A),hz); gl_FragColor=vec4(sky*A+C,A)/${PASSES}.; }`, { sun: { value: sun }, cover: { value: cover }, turb: { value: turbidity * 3 }, seed: { value: seed }, tN: { value: cloudNoise(renderer) }, ps: { value: 0 } });
  p.m.blending = THREE.CustomBlending; p.m.blendSrc = p.m.blendDst = p.m.blendSrcAlpha = p.m.blendDstAlpha = THREE.OneFactor; p.m.transparent = true; const ac = renderer.autoClear; renderer.autoClear = false; const cc = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha(); renderer.setRenderTarget(tex); renderer.setClearColor(0, 0); renderer.clear(); renderer.setClearColor(cc, ca); for (let i = 0; i < PASSES; i++) { p.u.ps.value = i / PASSES; p.render(renderer, tex); } renderer.autoClear = ac; p.m.dispose();
  // low resolution copy on the CPU for SH and fog colours
  const lo = rt(64, 32, { type: THREE.FloatType }), cp = new Pass(`uniform sampler2D t; ${SKY_MAP} void main(){ vec2 u=vUv; vec4 s=vec4(0.); for(int j=0;j<6;j++) for(int i=0;i<6;i++){ float e=((float(j)+.5)/6.+floor(vUv.y*32.))/32.*1.5707963; float a=((float(i)+.5)/6.+floor(vUv.x*64.))/64.*6.2831853-3.14159265; s+=texture2D(t,skyUV(vec3(sin(a)*cos(e),sin(e),-cos(a)*cos(e)))); } gl_FragColor=s/36.; }`, { t: { value: tex.texture } });
  cp.render(renderer, lo); const px = new Float32Array(64 * 32 * 4); renderer.readRenderTargetPixels(lo, 0, 0, 64, 32, px); renderer.setRenderTarget(null); lo.dispose();
  // sun colour through the atmosphere
  const s = Math.max(sun.y, .02), am = 1 / (s + .15 * Math.pow(93.885 - Math.acos(s) * 57.29578, -1.253)), sunC = new THREE.Vector3(Math.exp(-.075 * am * (1 + turbidity * .1)), Math.exp(-.135 * am * (1 + turbidity * .1)), Math.exp(-.27 * am * (1 + turbidity * .1))), m = Math.max(sunC.x, sunC.y, sunC.z); sunC.multiplyScalar(1 / m * Math.min(1, .55 + s * 1.6));
  const E = [0, 0, 0], dirs = []; for (let j = 0; j < 32; j++) { const e0 = j / 32 * Math.PI / 2, e1 = (j + 1) / 32 * Math.PI / 2, dw = (Math.sin(e1) - Math.sin(e0)) * Math.PI * 2 / 64, e = (e0 + e1) / 2; for (let i = 0; i < 64; i++) { const a = (i + .5) / 64 * 2 * Math.PI - Math.PI, k = (j * 64 + i) * 4; dirs.push([Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e), dw, px[k], px[k + 1], px[k + 2]]); for (let c = 0; c < 3; c++) E[c] += px[k + c] * Math.sin(e) * dw; } }
  if (rain) sunC.set(0, 0, 0); const SUN = 10.5, lum = E[0] * .3 + E[1] * .6 + E[2] * .1, scale = (night ? rain : rain ? rain * (.22 + .78 * Math.min(1, s * 1.7)) : SUN * skyK * (.35 + .65 * Math.min(1, s * 2))) / lum, ground = [.20, .185, .155].map((g, c) => g / Math.PI * (E[c] * scale + SUN * sunC.getComponent(c) * s));
  const sh = Array.from({ length: 9 }, () => new THREE.Vector3()), B = (x, y, z) => [.282095, .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * z * z - 1), 1.092548 * x * z, .546274 * (x * x - y * y)];
  for (const d of dirs) { const b = B(d[0], d[1], d[2]); for (let k = 0; k < 9; k++) { sh[k].x += b[k] * d[4] * scale * d[3]; sh[k].y += b[k] * d[5] * scale * d[3]; sh[k].z += b[k] * d[6] * scale * d[3]; } }
  // horizon colours: away from the sun and towards it
  const hz = (sign) => { const c = new THREE.Vector3(); let w = 0; for (const d of dirs) { const k = Math.max(0, sign * (d[0] * sun.x + d[2] * sun.z)) * Math.exp(-Math.pow((d[1] - .10) / .07, 2)); c.x += d[4] * k; c.y += d[5] * k; c.z += d[6] * k; w += k; } return c.multiplyScalar(scale / w); };
  return { tex: tex.texture, target: tex, scale, sh, sunCol: sunC.clone().multiplyScalar(SUN), fog0: hz(-1), fog1: hz(1), ground: new THREE.Vector3(...ground), esky: new THREE.Vector3(...E).multiplyScalar(scale), dispose() { tex.dispose(); } };
}
