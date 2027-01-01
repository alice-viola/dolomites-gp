// Lighting library shared by every material: patches three's chunks once, adds global uniforms to adopted materials.
import * as THREE from 'three';
import { SKY_MAP } from './sky.js'; import { ROAD, GARDA, CEI } from '../world/place.js';
const V3 = (x = 0, y = 0, z = 0) => ({ value: new THREE.Vector3(x, y, z) }), V4 = () => ({ value: new THREE.Vector4() }), T = () => ({ value: null }), M4 = () => ({ value: new THREE.Matrix4() });
// The light maps of the lap are one square. The long road has them in blocks of 512 m, packed into one picture: tvUV gives the place of a point in it, below zero = no map there.
// at = uniform with the corner of the first block: uBlk for the shaders of adopted materials, uBlkW where positions count from the real origin
export const MAPUV = (at = 'uBlk') => ROAD ? `uniform sampler2D tBlk; uniform vec4 ${at}, uCell; vec4 tvBlk(vec2 p,out vec2 f){ vec2 q=(p-${at}.xy)*.001953125,c=floor(q); f=q-c; return c.x<0.||c.y<0.||c.x>=${at}.z||c.y>=${at}.w?vec4(0.):floor(texelFetch(tBlk,ivec2(c),0)*255.+.5); } vec2 tvUV(vec2 p){ vec2 f; vec4 b=tvBlk(p,f); return b.a<.5?vec2(-1.):(b.xy*uCell.x+uCell.y+f*uCell.z)*uCell.w; }` : 'vec2 tvUV(vec2 p){ return (p-uLM.xy)*uLM.z; }';
export const G = { // global uniforms (same objects in every material)
  uSun: V3(0, 1, 0), uSunCol: V3(), uSH: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) }, uBounce: V3(), uFog0: V3(), uFog1: V3(), uFogB: V3(), uTime: { value: 0 }, uFrame: { value: 0 },
  uShadow: T(), uSM: { value: [new THREE.Matrix4(), new THREE.Matrix4()] }, uSMk: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uLA: T(), uLG: T(), uWallB: V3(), uWallA: V3(), uGndS: V3(), uGndA: V3(), uCubeP: V3(), uLM: V4(), uEnv: T(), uCarEnv: T(), uAO: T(), uPrevVP: M4(), uCarRe: M4(), uRes: V4(), uWind: V3(1, 0, .4), uEnvMips: { value: 6 },
  uWet: V4(), uNight: V4(), tNL: T(), // night: x on, y light in the windows, z neon
  uUnd: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) }, uUndD: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) }, uUndN: { value: 0 }, // vehicles that darken the road under them, mine first: place x z and direction (sine, cosine); how they moved since the last picture: x y z and the turn. uUndN = how many
  uBeam: V4(), // headlights of the endurance car: x strength (0 = no lamps), y their height, z half the distance between them, w how far in front of the car's middle
  uOrg: V3(), uCamR: V3(), tBlk: T(), uBlk: V4(), uBlkW: V4(), uCell: V4(), // long road: shaders count from uOrg, a point near the camera, because 18 km from the origin a number has steps of 2 mm. uCamR = camera seen from there
  uVP: M4(), uCarInv: M4(), uCarV: { value: 0 }, uFlow: { value: 0 }, uBL: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) }, tRC: T(), tRB: T(), tRZ: T(), // weather: x wetness, y rain, z lamps lit, w projection scale. Last frame's picture (sharp, soft) and distances for mirrored images
};
export const LIB = /* glsl */`
#ifndef TV_LIB
#define TV_LIB
precision highp sampler2DShadow; precision highp samplerCube; precision highp sampler2DArray;
uniform vec3 uSun, uSunCol, uSH[9], uBounce, uWallB, uWallA, uGndS, uGndA, uCubeP, uFog0, uFog1, uFogB; uniform float uTime, uFrame, uEnvMips; uniform sampler2DShadow uShadow; uniform mat4 uSM[2], uPrevVP, uCarRe; uniform vec4 uSMk[2], uLM, uRes; uniform sampler2D uLA, uAO; uniform sampler2DArray uLG; uniform samplerCube uEnv, uCarEnv; uniform vec4 uWet,uNight,uBeam; uniform sampler2D tNL; uniform mat4 uCarInv; uniform vec3 uOrg, uCamR; uniform vec4 uUnd[4], uUndD[4]; uniform float uUndN;
#define cameraPosition uCamR
${MAPUV()}
float tvIGN(vec2 p){ p+=5.588238*mod(uFrame,16.); return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
vec3 tvSH(vec3 n){ vec3 r=uSH[0]*.886227+uSH[1]*1.023328*n.y+uSH[2]*1.023328*n.z+uSH[3]*1.023328*n.x+uSH[4]*.858086*n.x*n.y+uSH[5]*.858086*n.y*n.z+uSH[6]*(.743125*n.z*n.z-.247708)+uSH[7]*.858086*n.x*n.z+uSH[8]*.429043*(n.x*n.x-n.y*n.y); return max(r,vec3(0.)); }
float tvPCF(int c,vec3 q,float r){ float a=tvIGN(gl_FragCoord.xy)*6.2831853; mat2 R=mat2(cos(a),sin(a),-sin(a),cos(a)); vec2 k=vec2(uSMk[c].x*.5,uSMk[c].x)*r; q.x=(q.x+float(c))*.5; float s=0.; 
  s+=texture(uShadow,vec3(q.xy+R*vec2(.0,.38)*k,q.z)); s+=texture(uShadow,vec3(q.xy+R*vec2(-.66,-.22)*k,q.z)); s+=texture(uShadow,vec3(q.xy+R*vec2(.80,-.30)*k,q.z)); s+=texture(uShadow,vec3(q.xy+R*vec2(.10,-.95)*k,q.z)); s+=texture(uShadow,vec3(q.xy+R*vec2(-.35,.90)*k,q.z)); return s*.2; }
struct TvEnv { float sun, vis, tun, lit, h; vec4 b, s; };   // sun visibility, sky visibility, tunnel factor, nearby sunlit share, height above ground; light bounced from walls and open sky towards +x -x +z -z
float tvDir4(vec4 v,vec3 n){ vec2 q=n.xz*n.xz; return ((n.x>0.?v.x:v.y)*q.x+(n.z>0.?v.z:v.w)*q.y)/max(q.x+q.y,1e-4); }
TvEnv tvEnvAt(vec3 w,vec3 N){ TvEnv e; vec2 uv=tvUV(w.xz); vec4 a=textureLod(uLA,uv+(N.xz*1.6+uSun.xz*1.2)*uLM.z,0.); ${GARDA || CEI ? 'float z_=textureLod(uLA,uv+N.xz*uLM.z*.8,0.).z, tn_=clamp((z_-2000.)*.00025,0.,1.); e.h=z_>' + (CEI ? 'w.y+150.' : '700.') + '?1.:max(w.y-z_,-1.); e.lit=a.w; e.tun=mix(tn_,z_>2000.?smoothstep(-.1,.3,tn_):0.,uNight.x);' /* the lake road and the climb to the Lago di Cei have their tunnels drawn into the map, see tunnelLight in world.js */ : 'e.h=w.y-textureLod(uLA,uv+N.xz*uLM.z*.8,0.).z; e.lit=a.w; e.tun=smoothstep(-1.3,-3.2,e.h);'} vec2 uw=uv+N.xz*2.1*uLM.z; vec4 v=textureLod(uLG,vec3(uw,0.),0.); float h=max(e.h,0.); e.vis=h<5.?mix(v.x,v.y,clamp((h-.5)/4.5,0.,1.)):h<12.?mix(v.y,v.z,(h-5.)/7.):mix(v.z,v.w,clamp((h-12.)/13.,0.,1.)); e.vis*=1.-e.tun;
  float hk=clamp((h-2.)/8.,0.,1.); e.b=mix(textureLod(uLG,vec3(uw,1.),0.),textureLod(uLG,vec3(uw,3.),0.),hk); e.s=mix(textureLod(uLG,vec3(uw,2.),0.),textureLod(uLG,vec3(uw,4.),0.),hk); float hh=smoothstep(11.,28.,h); e.s=mix(e.s,vec4(1.),hh*.7); e.b*=1.-.6*hh;
  float far=smoothstep(-.6-a.y,.6+a.y,w.y+max(0.,N.y)*.3-a.x+.25)*(1.-e.tun); bool inside=uv.x>0.&&uv.y>0.&&uv.x<1.&&uv.y<1.; if(!inside){ far=1.; e.vis=1.; e.tun=0.; e.lit=.8; e.h=5.; e.b=vec4(.06); e.s=vec4(.92); }
  float NoL=dot(N,uSun); vec3 o=w+N*mix(.02,.16,clamp(1.-NoL,0.,1.))*vec3(1.); vec4 q0=uSM[0]*vec4(w+N*mix(.012,.05,clamp(1.-NoL,0.,1.)),1.), q1=uSM[1]*vec4(o,1.); vec2 b0=abs(q0.xy-.5), b1=abs(q1.xy-.5); float m1=max(b1.x,b1.y), m0=max(b0.x,b0.y); e.sun=far;
  if(uSunCol.x>0.&&m1<.495&&q1.z>0.&&q1.z<1.){ float s=tvPCF(1,q1.xyz,1.9); if(m0<.49){ float s0=tvPCF(0,q0.xyz,2.6); s=mix(s0,s,smoothstep(.43,.49,m0)); } e.sun=mix(s,far,smoothstep(.42,.495,m1)); }
  return e; }
vec3 tvAmbient(vec3 N,TvEnv e){ float y2=N.y*N.y, hz=1.-y2, sv=mix(e.vis,tvDir4(e.s,N),hz), bw=tvDir4(e.b,N)*hz+dot(e.b,vec4(.25))*y2*.5; vec3 sky=tvSH(N)*sv, wall=uWallB*bw+uWallA*(1.-sv), gnd=(uGndS*e.lit+uGndA*e.vis)*clamp(.5-.5*N.y,0.,1.); return (sky+wall+gnd)*(1.-e.tun)+vec3(1.,.93,.80)*.30*e.tun; }
vec3 tvSpec(vec3 R,float rough,TvEnv e){ vec3 c=textureLod(uEnv,R,sqrt(rough)*uEnvMips).rgb; float x=1.-tvDir4(e.s,R), x3=x*x*x, hz=.79*x+.21*x3*x3, o=smoothstep(hz-.05-rough*.45,hz+.05+rough*.45,R.y); vec3 wall=(uWallB*tvDir4(e.b,R)/max(x,.22)+uWallA)*.637, gnd=(uGndS*e.lit+uGndA*e.vis)*.318, b=mix(wall,gnd,smoothstep(.03+rough*.2,-.06-rough*.3,R.y)); return mix(b,c,o)*(1.-e.tun)+vec3(1.,.72,.42)*.03*e.tun; }
vec3 tvFog(vec3 c,vec3 w){ vec3 v=w-cameraPosition; float d=length(v); v/=max(d,1e-3); const float H=1/**/300.; float dy=w.y-cameraPosition.y, a=exp(-max(cameraPosition.y,-20.)/H), b=exp(-max(w.y,-20.)/H), k=abs(dy)<1.?a:(a-b)*H/dy; vec3 tau=uFogB*d*k, t=exp(-tau); float m=max(dot(v,uSun),0.); vec3 L=mix(uFog0,uFog1,.5+.5*dot(normalize(v.xz+1e-5),normalize(uSun.xz))); L+=uSunCol*(.030*pow(m,10.)+.010*pow(m,2.)); return c*t+L*(1.-t); }
vec3 tvWorld(vec3 vp){ return (vec4(vp,0.)*viewMatrix).xyz+cameraPosition; }
vec3 tvDirW(vec3 v){ return normalize((vec4(v,0.)*viewMatrix).xyz); }
// the shading in corners and under things comes from the last picture: it is read where this point was then
float tvAO1(vec3 w){ vec4 q=uPrevVP*vec4(w,1.); vec2 u=q.xy/q.w*.5+.5; if(q.w<=0.||u.x<0.||u.y<0.||u.x>1.||u.y>1.) return 1.; return textureLod(uAO,u*uRes.zw,0.).r; }
float tvAO(vec3 w){
#ifdef TV_CAR
  return tvAO1((uCarRe*vec4(w,1.)).xyz);
#else
  float a=tvAO1(w); // the dark patch under a vehicle drives along with it: near a vehicle the road takes the shading of the point that lay there under the vehicle, not of the point of the road
  for(int i=0;i<4;i++){ if(float(i)>=uUndN) break; vec4 P=uUnd[i], D=uUndD[i]; vec2 d=w.xz-P.xy; float l=dot(d,d); if(l>64.) continue; vec2 e=d+D.w*vec2(-d.y,d.x); float b=tvAO1(vec3(P.x+e.x-D.x,w.y-D.y,P.y+e.y-D.z)); vec2 q=abs(vec2(d.x*P.z-d.y*P.w,d.x*P.w+d.y*P.z)); a=mix(mix(a,max(a,b),smoothstep(64.,30.,l)),b,smoothstep(1.4,.5,max(q.x-2.5,q.y-1.))); }
  return a;
#endif
}
float wH(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 wH2(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float wN(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); return mix(mix(wH(i),wH(i+vec2(1,0)),f.x),mix(wH(i+vec2(0,1)),wH(i+vec2(1,1)),f.x),f.y); }
vec3 wPal(float i){ return i<.5?vec3(1.,.60,.27):i<1.5?vec3(.06,.80,1.):i<2.5?vec3(1.,.07,.55):i<3.5?vec3(.40,.15,1.):i<4.5?vec3(1.,.36,.03):i<5.5?vec3(.18,1.,.38):i<6.5?vec3(1.,.05,.07):vec3(.70,.86,1.); }
// colours of a quarter of the city, as in night.js
vec3 wZone(vec2 p){ p+=uOrg.xz; int k=int(min(5.,floor(wH(floor(p/260.))*6.))); return k==0?vec3(1.,2.,7.):k==1?vec3(2.,1.,4.):k==2?vec3(3.,2.,1.):k==3?vec3(4.,2.,3.):k==4?vec3(1.,3.,5.):vec3(2.,4.,7.); }
#ifdef TV_WET
uniform mat4 uVP; uniform sampler2D tRC,tRB,tRZ;
// rings of falling drops: slope of the water surface. p in metres, k = how much is still visible at this distance
vec2 wRings(vec2 p,float k){ vec2 s=vec2(0.); if(k<=0.) return s; for(int l=0;l<3;l++){ float z=l==0?.42:l==1?.27:.18; vec2 q=p/z+float(l)*7.3, i=floor(q), f=q-i-.5; float h=wH(i+float(l)*31.), a=uTime*(1.05+.35*h)+h*17., n=floor(a), u=a-n; vec2 c=(wH2(i+n*1.7)-.5)*.42, d=f-c; float r=length(d), R=u*.46, e=(r-R)/.055; if(abs(e)<2.&&wH(i+n*3.1+5.)<uWet.y){ float w=cos(e*2.6)*exp(-e*e*1.1)*(1.-u)*(1.-u)*smoothstep(.0,.06,u)*smoothstep(.5,.40,r); s+=d/max(r,1e-3)*w; } } return s*k*.42; }
// follow the mirrored ray through last frame's distances; what it meets is read from last frame's picture, drawn out upwards like on real wet asphalt. a = found
vec4 wMirror(vec3 w,vec3 R,float al){ vec4 a=uVP*vec4(w,1.), b=uVP*vec4(R,0.); float t=.05+a.w*.012, p=0., pw=a.w, z=0., hit=0.; vec2 u=vec2(.5);
  for(int i=0;i<20;i++){ vec4 c=a+b*t; if(c.w<.05) break; vec2 v=c.xy/c.w*.5+.5; if(v.x<0.||v.y<0.||v.x>1.||v.y>1.){ z=0.; break; } u=v; z=textureLod(tRZ,u,0.).r; float d=c.w-z; if(d>0.&&d<abs(c.w-pw)*1.3+.25+.015*z){ hit=1.; break; } p=t; pw=c.w; t*=1.42; }
  vec2 g=smoothstep(vec2(0.),vec2(.07,.02),u)*smoothstep(vec2(1.),vec2(.93,.86),u); float e=g.x*g.y; if(hit<.5) return z>5e3?vec4(textureLod(uEnv,R,sqrt(sqrt(al))*uEnvMips*.8).rgb,e):vec4(0.);
  float q=t; vec4 c; for(int i=0;i<5;i++){ float m=(p+q)*.5; c=a+b*m; vec2 v=c.xy/c.w*.5+.5; if(c.w>textureLod(tRZ,v,0.).r) q=m; else p=m; } c=a+b*q; u=c.xy/c.w*.5+.5; vec3 s=min(textureLod(tRC,u,0.).rgb,vec3(60.)); float sp=min(.20,al*3.2*q/c.w*uWet.w);
  if(sp>.002){ vec3 m=vec3(0.); float n=0.; for(int i=-3;i<=3;i++){ float f=float(i)/3.,k=exp(-1.6*f*f); m+=min(textureLod(tRB,u+vec2(0.,f*sp),0.).rgb*.306,vec3(60.))*k; n+=k; } s=mix(s,m/n,smoothstep(.002,.016,sp)); } return vec4(s,e); }
#endif
#ifdef TV_CAR
uniform float uCarV,uFlow; uniform vec4 uBL[4];
// drops standing on the car; at speed they run backwards as streaks. returns slope in the two surface directions, amount
vec3 wBead(vec2 p,float cell,float along,float flow,float seed){ vec2 q=vec2(p.x/cell,(p.y+flow)/(cell*along))+seed, i=floor(q), f=q-i-.5; float h=wH(i), r=mix(.16,.40,fract(h*13.7))*step(.30,fract(h*91.7)); vec2 d=f-(vec2(h,fract(h*57.3))-.5)*.5; float l=length(d)/max(r,1e-3); return l<1.?vec3(d/r*vec2(1.,1./along),1.-l*l):vec3(0.); }
#endif
#endif
`.replace('1/**/300.', '1300.');

const LIGHTS = /* glsl */`
vec3 geometryPosition=-vViewPosition, geometryNormal=normal, geometryViewDir=normalize(vViewPosition), geometryClearcoatNormal=vec3(0.);
#ifdef USE_CLEARCOAT
geometryClearcoatNormal=clearcoatNormal;
#endif
#ifdef STANDARD
float dotNVms=saturate(dot(geometryNormal,geometryViewDir)); material.dfg=texture2D(dfgLUT,vec2(material.roughness,dotNVms)).rg; float EssMs=material.dfg.x+material.dfg.y; material.multiScatteringCompensation=1.+material.specularColorBlended*(1./EssMs-1.);
#endif
IncidentLight directLight; vec3 tvW=tvWorld(-vViewPosition), tvN=tvDirW(geometryNormal);
#ifdef TV_NOFLIP
vec3 tvNg=tvN;
#else
vec3 tvNg=tvDirW(normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition)))); if(dot(tvNg,tvDirW(geometryViewDir))<0.) tvNg=-tvNg;
#endif
TvEnv tvE=tvEnvAt(tvW,tvNg); 
#ifdef TV_ENV_HOOK
TV_ENV_HOOK
#endif
#ifndef TV_DRY
if(uWet.x>0.){
#ifdef TV_CAR
vec3 wp_=(uCarInv*vec4(tvW,1.)).xyz, wn_=mat3(uCarInv)*tvN, wa_=abs(wn_); vec2 wq_=wa_.y>.45?wp_.xz:wa_.x>wa_.z?vec2(wp_.y,wp_.z):wp_.xy; float wpx=length(max(abs(dFdx(wq_)),abs(dFdy(wq_)))), wst=1.+min(uCarV*.06,3.); vec3 wb_=wBead(wq_,.026,1.,0.,0.)*smoothstep(.013,.005,wpx)+wBead(wq_,.017,wst,-uFlow*.035,9.)*.8*smoothstep(.009,.003,wpx)+wBead(wq_+.7,.010,1.,0.,4.)*.6*smoothstep(.006,.002,wpx); vec3 wt_=wa_.y>.45?vec3(1.,0.,0.):wa_.x>wa_.z?vec3(0.,1.,0.):vec3(1.,0.,0.), wu_=wa_.y>.45||wa_.x>wa_.z?vec3(0.,0.,1.):vec3(0.,1.,0.); vec3 wo_=(viewMatrix*vec4(transpose(mat3(uCarInv))*(wt_*wb_.x+wu_*wb_.y),0.)).xyz*.55*uWet.x;
wo_*=step(.12,material.roughness+1.-material.metalness); geometryNormal=normalize(geometryNormal+wo_*.6); geometryClearcoatNormal=normalize(geometryClearcoatNormal+wo_); material.roughness=mix(material.roughness,min(material.roughness,.30),.55*uWet.x); material.diffuseContribution*=1.-.16*uWet.x;
#else
float wUp=smoothstep(-.05,.75,tvN.y), wK=uWet.x*(1.-tvE.tun)*(.30+.70*max(wUp,smoothstep(3.5,.2,tvE.h))); material.diffuseColor*=1.-.52*wK; material.diffuseContribution*=1.-.52*wK; material.roughness=mix(material.roughness,min(material.roughness,.34),wK*(.35+.55*wUp));
#endif
}
#endif
if(uNight.x>0.){ // light of lamps and neon signs from the map; a little in front of the surface, so sides that face the light are brighter
float nh_=max(tvE.h,0.); vec3 nl_=textureLod(tNL,tvUV(tvW.xz+tvN.xz*2.6),0.).rgb*(1.-tvE.tun)*exp(-nh_*nh_*.0045)*(.60+.40*abs(tvN.y));
#ifdef TV_CAR
if(uNight.w>0.){ vec3 cp_=(uCarInv*vec4(tvW,1.)).xyz; float px_=fwidth(cp_.y)+fwidth(cp_.x)*.3, w_=.008+px_*.5; vec3 cy_=vec3(.05,.75,1.),mg_=vec3(1.,.06,.60); float a_=smoothstep(w_,0.,abs(cp_.y-.062))*step(.50,abs(cp_.x))*smoothstep(1.35,1.25,abs(cp_.z-.05)); totalEmissiveRadiance+=mix(cy_,mg_,smoothstep(-1.,1.2,cp_.z))*a_*7.*min(1.,.016/(px_+.008)); }
#endif
reflectedLight.directDiffuse+=nl_*material.diffuseContribution*.318; reflectedLight.directSpecular+=nl_*material.specularColorBlended*.10*(1.-material.roughness); }
float tvAo=tvAO(tvW);
#ifndef TV_CAR
if(uBeam.x>0.){ // two headlights: each has a wide low part and a narrow far one, and little above the height of the lamp. Rough asphalt sends light back to where it came from, so the road gets more than its angle gives
vec3 b_=(uCarInv*vec4(tvW,1.)).xyz; float f_=-b_.z-uBeam.w; if(f_>.05&&f_<140.){ float y_=(b_.y-uBeam.y)/f_, r2_=f_*f_+b_.x*b_.x+(b_.y-uBeam.y)*(b_.y-uBeam.y); vec2 h_=vec2(b_.x-uBeam.z,b_.x+uBeam.z)/f_, w_=exp(-h_*h_*4.), n_=exp(-h_*h_*42.); float c_=smoothstep(.055,-.004,y_), k_=(w_.x+w_.y)*(.30*c_*exp(-y_*y_*55.)+.030)+(n_.x+n_.y)*exp(-(y_+.006)*(y_+.006)*900.);
vec3 l_=normalize(transpose(mat3(uCarInv))*vec3(-b_.x,uBeam.y-b_.y,f_)); float d_=max(dot(tvN,l_),0.), u_=smoothstep(.55,.9,tvN.y); reflectedLight.directDiffuse+=vec3(1.,.90,.70)*uBeam.x*k_*(d_*mix(.16,.8,u_)+mix(.012,.34,u_)*smoothstep(.0,.004,d_))/(r2_+90.)*smoothstep(140.,60.,f_)*mix(.45,1.,tvAo)*material.diffuseContribution*.318; } }
#endif
directLight.direction=normalize((viewMatrix*vec4(uSun,0.)).xyz); directLight.visible=true; directLight.color=uSunCol*tvE.sun;
RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);
#ifdef TV_LAMPS
TV_LAMPS
#endif
#if defined(RE_IndirectDiffuse)
vec3 iblIrradiance=vec3(0.), irradiance=tvAmbient(tvN,tvE)*tvAo;
#endif
#if defined(RE_IndirectSpecular)
vec3 radiance=vec3(0.), clearcoatRadiance=vec3(0.); { vec3 R=reflect(-geometryViewDir,geometryNormal); R=tvDirW(normalize(mix(R,geometryNormal,pow4(material.roughness)))); float so=mix(1.,tvAo,.75);
#ifdef TV_CAR
radiance=textureLod(uCarEnv,R,sqrt(material.roughness)*uEnvMips).rgb*so;
#ifdef USE_CLEARCOAT
clearcoatRadiance=textureLod(uCarEnv,tvDirW(reflect(-geometryViewDir,geometryClearcoatNormal)),sqrt(material.clearcoatRoughness)*uEnvMips).rgb*so;
#endif
#else
radiance=tvSpec(R,material.roughness,tvE)*so;
#ifdef TV_SPEC_HOOK
TV_SPEC_HOOK
#endif
#endif
iblIrradiance=irradiance*.31831; }
#endif
`;
// Street lamps on the motorbike and its rider: direct light of the four nearest ones (uBL: place, strength + 1000 x colour). For TV_LAMPS of adopt()
export const LAMPLIGHT = `if(uWet.z>0.&&tvE.tun<.95){ if(uNight.x>.5) reflectedLight.directDiffuse*=.55; for(int k=0;k<4;k++){ vec4 L=uBL[k]; if(L.w<=0.) break; float c_=floor(L.w*.001); vec3 l=L.xyz-uOrg-tvW; float r2=dot(l,l); l*=inversesqrt(r2); IncidentLight ll; ll.visible=true; ll.direction=normalize((viewMatrix*vec4(l,0.)).xyz); ll.color=(uNight.x>.5?wPal(c_):vec3(1.,.70,.40))*uWet.z*(L.w-1000.*c_)*mix(.30,1.,max(l.y,0.))/(r2+2.)*(1.-tvE.tun)*mix(.35,1.,tvAo); RE_Direct(ll,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight); } }`;
let patched = false;
export function patchChunks() {
  if (patched) return; patched = true; const C = THREE.ShaderChunk;
  C.tv_lib = LIB; C.lights_fragment_begin = LIGHTS; C.lights_fragment_maps = ''; C.fog_fragment = ''; C.tonemapping_fragment = ''; C.colorspace_fragment = '';
  C.opaque_fragment = C.opaque_fragment + /* glsl */`
#ifdef TV_WORLD
gl_FragColor.rgb=min(tvFog(gl_FragColor.rgb,tvWorld(-vViewPosition)),vec3(600.));
#if defined(TV_CAR)&&!defined(TV_GLASS) // glass one can look through (js/car/baldo.js) needs its alpha
gl_FragColor.a=0.;
#endif
#endif
`;
}
// give a MeshStandard/Physical material the game's lighting. opts: { car, defines }
export function adopt(m, { car = false, defines = {} } = {}) {
  if (m.userData.tv) return m; m.userData.tv = true; const old = m.onBeforeCompile, key = m.customProgramCacheKey.bind(m), D = { TV_WORLD: 1, ...(car ? { TV_CAR: 1 } : {}), ...defines }, ks = Object.entries(D).map(([k, v]) => `${k}=${v}`).join();
  m.customProgramCacheKey = () => key() + ks; m.fog = false; m.envMap = null;
  m.onBeforeCompile = (sh, r) => { old.call(m, sh, r); Object.assign(sh.uniforms, G); sh.fragmentShader = Object.entries(D).map(([k, v]) => `#define ${k} ${v}\n`).join('') + sh.fragmentShader.replace('#include <common>', '#include <common>\n#include <tv_lib>'); };
  if (m.transparent) { m.blending = THREE.CustomBlending; m.blendSrc = THREE.SrcAlphaFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.blendSrcAlpha = THREE.ZeroFactor; m.blendDstAlpha = THREE.OneFactor; }
  return m;
}
export const adoptTree = (o, opt) => { o.traverse(x => { if (x.material) (Array.isArray(x.material) ? x.material : [x.material]).forEach(m => adopt(m, opt)); }); return o; };
export { SKY_MAP };
