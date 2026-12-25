// Procedural surface library: every material of the city is painted on the GPU once at load, into two texture arrays.
//   A = albedo modulation (rgb, multiplied by a tint) + roughness (a)      B = normal xy, cavity, height
import * as THREE from 'three';

// name: [tile size in metres, normal strength (metres of relief per height unit)]
export const SURF = {
  plaster: [3, .008], plasterOld: [4, .013], ashlar: [4, .022], rubble: [3, .075], brick: [2, .014], coppi: [1.76, .085], roofFlat: [4, .012], seam: [4, .03],
  wood: [1.5, .010], concrete: [4, .008], stone: [2, .006], rock: [7, .85], bark: [1.2, .05], slate: [2, .03], shingle: [2, .02], paint: [2, .001], glass: [2, .0006], metal: [2, .004], leaded: [.6, .008], tile: [1.6, .006],
};
export const GROUND = { asphalt: [3, .0065], sett: [2.56, .022], slabs: [3.2, .012], grass: [3, .07], dirt: [3, .05], gravel: [2, .05], concrete: [4, .008], ballast: [2.5, .10], cliff: [7, .75], leaves: [3, .05] };
const ids = o => Object.fromEntries(Object.keys(o).map((k, i) => [k, i]));
export const S = ids(SURF), G = ids(GROUND);

const LIB = /* glsl */`
precision highp float; precision highp int;
uint uh(uint x){ x^=x>>16; x*=0x7feb352dU; x^=x>>15; x*=0x846ca68bU; x^=x>>16; return x; }
float h1(vec2 p){ ivec2 i=ivec2(floor(p)); return float(uh(uint(i.x)*1597334677U^uint(i.y)*3812015801U))/4294967295.; }
vec2 h2(vec2 p){ ivec2 i=ivec2(floor(p)); uint n=uh(uint(i.x)*1597334677U^uint(i.y)*3812015801U); return vec2(float(n&65535U),float(uh(n)&65535U))/65535.; }
vec3 h3(vec2 p){ vec2 a=h2(p); return vec3(a,h1(p+71.)); }
vec2 wr(vec2 p, vec2 per){ return p-per*floor(p/per); }
float vn(vec2 p, vec2 per){ vec2 i=floor(p),f=p-i; f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(h1(wr(i,per)),h1(wr(i+vec2(1,0),per)),f.x),mix(h1(wr(i+vec2(0,1),per)),h1(wr(i+vec2(1,1),per)),f.x),f.y); }
float fbm(vec2 p, vec2 per, int o){ float a=.5,s=0.,n=0.; for(int i=0;i<o;i++){ s+=a*vn(p+float(i)*17.,per); n+=a; a*=.5; p*=2.; per*=2.; } return s/n; }
float ridge(vec2 p, vec2 per, int o){ float a=.5,s=0.,n=0.; for(int i=0;i<o;i++){ s+=a*(1.-abs(vn(p+float(i)*13.,per)*2.-1.)); n+=a; a*=.5; p*=2.; per*=2.; } return s/n; }
// cellular: x = distance to nearest point, y = distance to border, zw = cell id
vec4 vor(vec2 p, vec2 per, float jit){ vec2 n=floor(p),f=p-n,mg,mr,id; float md=8.; for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 g=vec2(i,j),c=wr(n+g,per),o=(h2(c)-.5)*jit+.5,r=g+o-f; float d=dot(r,r); if(d<md){ md=d; mr=r; mg=g; id=c; } }
  float b=8.; for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++){ vec2 g=mg+vec2(i,j),o=(h2(wr(n+g,per))-.5)*jit+.5,r=g+o-f; if(dot(mr-r,mr-r)>1e-5) b=min(b,dot(.5*(mr+r),normalize(r-mr))); } return vec4(sqrt(md),b,id); }
float ss(float a,float b,float x){ return smoothstep(a,b,x); }
struct M { vec3 c; float r; float h; float ao; };
`;

// p = metres inside the tile, T = tile size
const DEF = {
  plaster: `vec2 q=p/T; float a=fbm(q*6.,vec2(6.),6), b=fbm(q*100.,vec2(100.),4), t=fbm(q*vec2(9.,22.)+a*2.,vec2(9.,22.),5), g=fbm(q*28.+9.,vec2(28.),4), tr=ridge(q*vec2(7.,5.)+vec2(a,t)*1.6,vec2(7.,5.),4); m.h=a*.40+b*.34+t*.30+.16*tr; m.c=vec3(.92+.17*(a-.5)+.09*(g-.5)+.07*(b-.5))-vec3(.030,.036,.045)*ss(.52,.78,t); m.r=.90-.06*b; m.ao=.94+.10*b;`,
  plasterOld: `vec2 q=p/T; float a=fbm(q*5.,vec2(5.),6), b=fbm(q*110.,vec2(110.),3), s=fbm(q*vec2(26.,3.)+a*1.5,vec2(26.,3.),4); vec4 v=vor(q*7.+(a-.5)*1.2,vec2(7.),.95); float cr=.45*ss(.010,.0,v.y)*ss(.60,.72,fbm(q*4.+9.,vec2(4.),4)); float pe=ss(.60,.66,fbm(q*6.+31.,vec2(6.),6));
    m.h=a*.5+b*.3-cr*.6-pe*.35; m.c=vec3(.90)+vec3(.16)*(a-.5)-vec3(.10,.115,.13)*ss(.45,.8,s)-cr*.18; m.c=mix(m.c,vec3(.80,.755,.69)*(.85+.3*b),pe*.75); m.r=.93; m.ao=1.-cr*.4;`,
  ashlar: `float H=.4, row=floor(p.y/H); float N=5., off=h1(vec2(row,3.))*T, x=wr(vec2(p.x+off,0.),vec2(T,1.)).x, ci=0., x0=0., x1=T; float acc=0.; for(int i=0;i<6;i++){ float w=(.52+.62*h1(vec2(row,float(i)+10.))); if(i==5) w=T-acc; if(acc+w>T-.42) w=T-acc; if(x>=acc&&x<acc+w){ x0=acc; x1=acc+w; ci=float(i);} acc+=w; if(acc>=T-.001) break; }
    float dx=min(x-x0,x1-x), dy=min(mod(p.y,H),H-mod(p.y,H)), d=min(dx,dy); vec2 q=p/T; float n=fbm(q*40.,vec2(40.),4), e=.006+.010*fbm(q*30.,vec2(30.),3); float j=ss(e,e+.012,d); vec3 id=h3(vec2(row*7.+ci,row)); float pit=ss(.72,.9,fbm(q*120.,vec2(120.),2));
    m.h=j*(.75+.35*id.x*.4+n*.22-pit*.18); vec3 st=mix(vec3(.90,.88,.84),mix(vec3(.93,.80,.74),vec3(.80,.79,.77),id.y),.55*id.z); m.c=mix(vec3(.62,.59,.54),st*(.90+.18*(n-.5)*1.4+.08*(id.x-.5)),j); m.c*=1.-.10*ss(.55,.8,fbm(q*vec2(14.,3.),vec2(14.,3.),4)); m.r=.82+.08*n; m.ao=.55+.45*j;`,
  rubble: `vec2 q=p/T; float n=fbm(q*46.,vec2(46.),5), n2=fbm(q*15.,vec2(15.),4), n3=fbm(q*130.+7.,vec2(130.),3); vec2 P=p+(vec2(fbm(q*11.,vec2(11.),4),fbm(q*11.+40.,vec2(11.),4))-.5)*.10+(vec2(n,n3)-.5)*.022;
    const float R=13.; float y=P.y/T*R, i=floor(y); float bA=i+(h1(vec2(wr(vec2(i),vec2(R)).x,3.))-.5)*.62, bB=i+1.+(h1(vec2(wr(vec2(i+1.),vec2(R)).x,3.))-.5)*.62; float row=i; if(y<bA){ row=i-1.; bB=bA; bA=row+(h1(vec2(wr(vec2(row),vec2(R)).x,3.))-.5)*.62; } else if(y>=bB){ row=i+1.; bA=bB; bB=row+1.+(h1(vec2(wr(vec2(row+1.),vec2(R)).x,3.))-.5)*.62; } float rk=wr(vec2(row),vec2(R)).x;
    float N=6.+floor(h1(vec2(rk,8.))*4.); float x=P.x/T*N+h1(vec2(rk,5.))*N, j=floor(x); float cA=j+(h1(vec2(wr(vec2(j),vec2(N)).x,rk+20.))-.5)*.7, cB=j+1.+(h1(vec2(wr(vec2(j+1.),vec2(N)).x,rk+20.))-.5)*.7; float col=j; if(x<cA){ col=j-1.; cB=cA; cA=col+(h1(vec2(wr(vec2(col),vec2(N)).x,rk+20.))-.5)*.7; } else if(x>=cB){ col=j+1.; cA=cB; cB=col+1.+(h1(vec2(wr(vec2(col+1.),vec2(N)).x,rk+20.))-.5)*.7; } float ck=wr(vec2(col),vec2(N)).x; vec3 id=h3(vec2(ck+rk*17.,rk+4.));
    float yk=0.; if(id.x>.72&&(bB-bA)*T/R>.21){ float ym=mix(bA,bB,.38+.24*id.y); if(y<ym) bB=ym; else { bA=ym; yk=1.; id=h3(vec2(ck+rk*17.+99.,rk+4.)); } }
    vec2 e=vec2(min(x-cA,cB-x)*T/N,min(y-bA,bB-y)*T/R), hs_=vec2((cB-cA)*T/N,(bB-bA)*T/R)*.5, u=vec2(x-(cA+cB)*.5,y-(bA+bB)*.5)*vec2(T/N,T/R)/hs_; float d=-log(exp(-e.x*38.)+exp(-e.y*38.))/38.; float jt=ss(.003+.006*n2,.019+.012*n2,d);
    float face=.50+.26*id.z+.17*(u.x*(id.x-.5)+u.y*(id.y-.5))*2.+.34*(n-.5)+.20*(n2-.5)+.12*(n3-.5)+.10*sqrt(clamp(d*16.,0.,1.)); float chip=ss(.58,.78,fbm(q*24.+31.,vec2(24.),4)); m.h=mix(.10+.12*n,face-.16*chip,jt);
    vec3 g1=vec3(.70,.68,.64),g2=vec3(.86,.78,.66),g3=vec3(.72,.55,.49),g4=vec3(.50,.49,.48); float k=id.y; vec3 st=k<.38?g1:k<.70?g2:k<.88?g3:g4; st=mix(st,g1,.28)*(.70+.42*id.z)*(.66+.68*n)*(.90+.20*n3); st*=1.-.16*chip; st=mix(st,st*vec3(1.10,.94,.74),.5*ss(.52,.74,fbm(q*7.+13.,vec2(7.),5)));
    vec3 mo=vec3(.62,.58,.51)*(.62+.6*n); m.c=mix(mo,st,jt); float dk=ss(.50,.80,fbm(q*vec2(17.,3.)+5.,vec2(17.,3.),5)); m.c*=1.-.26*dk; float ms=ss(.56,.74,fbm(q*5.+50.,vec2(5.),6))*(1.-.65*jt*ss(.3,.7,n)); m.c=mix(m.c,vec3(.36,.39,.25)*(.6+.7*n),ms*.5); m.r=.93-.05*n; m.ao=mix(.42,.80+.20*n,jt)*(1.-.12*chip);`,
  brick: `float H=.0667, W=.25, row=floor(p.y/H+1e-4), x=p.x+.5*W*mod(row,2.); float c=floor(x/W+1e-4), dx=min(mod(x,W),W-mod(x,W)), dy=min(mod(p.y,H),H-mod(p.y,H)); vec2 q=p/T; float n=fbm(q*60.,vec2(60.),3); vec3 id=h3(vec2(mod(c,T/W),row)); float j=ss(.004,.009,min(dx,dy)+(n-.5)*.004); m.h=j*(.8+.15*id.x+.25*n); m.c=mix(vec3(.72,.68,.62),mix(vec3(.80,.62,.54),vec3(.98,.84,.74),id.x)*(.72+.42*id.y)*(.85+.3*n),j); m.r=.9; m.ao=.6+.4*j;`,
  coppi: `float W=.22, L=.352; float cx=p.x/W; float col=floor(cx+1e-4), u=(cx-col)*2.-1.; float cv=sqrt(max(0.,1.-u*u*1.02)); vec2 q=p/T; float n=fbm(q*44.,vec2(44.),4);
    float yo=p.y+(h1(vec2(mod(col,T/W),9.))-.5)*.05; float row=floor(yo/L), v=yo/L-row; vec3 id=h3(vec2(mod(col,T/W),mod(row,T/L))); float gut=ss(.90,1.,abs(u)); float lip=ss(.0,.03,v); 
    m.h=cv*(.78-.0*v)+(1.-v)*.26*step(.02,cv)+.05*n+.05*id.x; vec3 t=mix(vec3(1.02,.80,.62),vec3(.78,.60,.50),id.y); t=mix(t,vec3(1.08,.95,.74),step(.80,id.z)*.65); t=mix(t,vec3(.55,.48,.43),step(.88,id.x)*.7); float li=ss(.56,.75,fbm(q*18.+7.,vec2(18.),4)); m.c=t*(.80+.36*n); m.c=mix(m.c,vec3(.66,.65,.54),li*.38); m.c*=mix(.22,1.,ss(.02,.45,cv))*mix(.45,1.,lip); m.r=.88; m.ao=mix(.28,1.,ss(0.,.6,cv))*mix(.55,1.,ss(0.,.12,v));`,
  roofFlat: `vec2 q=p/T; vec4 v=vor(q*150.,vec2(150.),1.); vec3 id=h3(v.zw); float a=fbm(q*4.,vec2(4.),5); float s=min(mod(p.x,1.),1.-mod(p.x,1.)); float sm=ss(.02,.0,s); m.h=.5+.35*(1.-v.x)+sm*.5; m.c=vec3(.80,.79,.77)*(.72+.35*id.x)*(.84+.32*a)-sm*.06; m.r=.95; m.ao=1.;`,
  seam: `float W=.5; float d=min(mod(p.x,W),W-mod(p.x,W)); vec2 q=p/T; float a=fbm(q*vec2(8.,2.),vec2(8.,2.),5), n=fbm(q*30.,vec2(30.),4); float rb=ss(.022,.012,d); float y=mod(p.y+floor(p.x/W)*.7,2.); float hz=ss(.012,.004,min(y,2.-y)); m.h=rb+.10*a+hz*.25; m.c=vec3(.86+.22*(a-.5)+.10*(n-.5))*(1.-.10*rb); m.r=.42+.25*n; m.ao=1.-.25*ss(.05,.02,d)*(1.-rb);`,
  wood: `float W=.125; float c=floor(p.x/W+1e-4), d=min(mod(p.x,W),W-mod(p.x,W)); vec2 q=p/T; vec3 id=h3(vec2(c,2.)); float g=fbm(vec2(q.x*70.,q.y*5.)+id.xy*0.+vec2(fbm(q*6.,vec2(6.),3)*3.,0.),vec2(70.,5.),4); float j=ss(.002,.007,d); m.h=j*(.8+.3*g+.1*id.x); m.c=vec3(.93,.88,.82)*(.62+.42*g+.20*(id.y-.5))*mix(.35,1.,j); m.r=.72+.15*g; m.ao=.6+.4*j;`,
  concrete: `vec2 q=p/T; float a=fbm(q*5.,vec2(5.),6), n=fbm(q*70.,vec2(70.),4), st=fbm(q*vec2(24.,2.),vec2(24.,2.),5), bl=fbm(q*11.+3.,vec2(11.),5); vec4 v=vor(q*64.,vec2(64.),1.); float po=ss(.13,.03,v.x)*step(.84,h1(v.zw)); vec2 g=min(mod(p,vec2(2.,1.)),vec2(2.,1.)-mod(p,vec2(2.,1.))); float l=ss(.007,.002,min(g.x,g.y)); float pn=h1(floor(p/vec2(2.,1.)));
    m.h=.6+.30*a+.22*n-po*.7-l*.4; m.c=vec3(.86,.85,.825)*(.80+.34*a+.12*(n-.5)+.10*(bl-.5)+.05*(pn-.5))-po*.16-l*.10; m.c*=1.-.24*ss(.48,.80,st); m.c=mix(m.c,m.c*vec3(1.06,.98,.86),ss(.55,.75,bl)*.6); m.r=.86-.08*a; m.ao=1.-po*.4-l*.2;`,
  stone: `vec2 q=p/T; float a=fbm(q*5.,vec2(5.),6), n=fbm(q*80.,vec2(80.),3), v=ridge(q*4.+a,vec2(4.),5); m.h=.6*a+.4*n; m.c=vec3(.92,.90,.87)*(.90+.20*(a-.5)+.10*(n-.5))-vec3(.07,.075,.08)*ss(.80,.95,v); m.r=.62+.2*n; m.ao=1.;`,
  rock: `vec2 q=p/T; vec2 w=vec2(fbm(q*3.,vec2(3.),6),fbm(q*3.+21.,vec2(3.),6))-.5; vec2 a=q+w*.20; vec4 v=vor(a*vec2(6.,11.)+w*1.2,vec2(6.,11.),1.), v2=vor(a*vec2(17.,27.)+w*2.,vec2(17.,27.),1.); vec3 i1=h3(v.zw+3.), i2=h3(v2.zw+8.);
    float bed=ridge(a*vec2(2.,9.),vec2(2.,9.),6), big=fbm(a*vec2(3.,4.)+4.,vec2(3.,4.),7), fi=fbm(q*55.,vec2(55.),5), mi=ridge(q*vec2(13.,18.)+w*3.,vec2(13.,18.),5);
    m.h=.30*big+.24*bed+.16*i1.x+.09*i2.x+.16*mi+.12*fi; float low=ss(.52,.34,m.h);
    vec3 c=mix(vec3(.60,.585,.555),vec3(.90,.875,.82),ss(.38,.66,m.h))*(.74+.52*fi)*(.90+.18*i1.y+.08*i2.y); c=mix(c,c*vec3(1.12,.93,.68),.75*ss(.50,.72,fbm(q*vec2(9.,3.)+17.,vec2(9.,3.),5))); c*=1.-.42*ss(.56,.80,fbm(q*vec2(15.,2.)+31.,vec2(15.,2.),5)); c*=1.-.45*low; float led=ss(.55,.75,fbm(q*vec2(5.,10.)+50.,vec2(5.,10.),5))*ss(.60,.42,mi); m.c=mix(c,vec3(.33,.39,.20)*(.5+.9*fi),led*.65); m.r=.94; m.ao=clamp(.35+m.h*1.05,0.,1.);`,
  bark: `vec2 q=p/T; float w=fbm(q*vec2(5.,3.),vec2(5.,3.),4); vec4 v=vor(vec2(q.x*12.+w*2.,q.y*3.+w),vec2(12.,3.),1.); float n=fbm(q*50.,vec2(50.),4); float g=ss(.0,.22,v.y); m.h=g*.8+.3*n; m.c=mix(vec3(.30,.26,.22),vec3(.86,.78,.68),g)*(.7+.5*n); m.r=.95; m.ao=.4+.6*g;`,
  slate: `float H=.2,W=.25,row=floor(p.y/H+1e-4),x=p.x+W*.5*mod(row,2.),c=floor(x/W+1e-4); float v=p.y/H-row,d=min(mod(x,W),W-mod(x,W)); vec3 id=h3(vec2(mod(c,T/W),row)); float n=fbm(p/T*50.,vec2(50.),4); float j=ss(.001,.006,d)*ss(0.,.05,v); m.h=j*(.4+.5*(1.-v)+.2*id.x+.12*n); m.c=vec3(.92,.94,.97)*(.66+.42*id.y)*(.85+.3*n)*mix(.4,1.,j); m.r=.6+.2*n; m.ao=.5+.5*j;`,
  shingle: `float H=.143,W=.333,row=floor(p.y/H+1e-3),x=p.x+W*.5*mod(row,2.),c=floor(x/W+1e-3); float v=p.y/H-row,d=min(mod(x,W),W-mod(x,W)); vec3 id=h3(vec2(mod(c,6.),row)); float n=fbm(p/T*110.,vec2(110.),2); float j=ss(.001,.008,d)*ss(0.,.08,v); m.h=j*(.4+.45*(1.-v)+.15*id.x+.25*n); m.c=vec3(.95,.92,.90)*(.68+.32*id.y)*(.72+.55*n)*mix(.5,1.,j); m.r=.94; m.ao=.6+.4*j;`,
  paint: `vec2 q=p/T; float a=fbm(q*6.,vec2(6.),5); m.h=.5+.2*a; m.c=vec3(.96+.06*(a-.5)); m.r=.5+.1*a; m.ao=1.;`,
  glass: `vec2 q=p/T; float a=fbm(q*3.,vec2(3.),4); m.h=a; m.c=vec3(.95); m.r=.04; m.ao=1.;`,
  metal: `vec2 q=p/T; float a=fbm(q*7.,vec2(7.),5), n=fbm(q*60.,vec2(60.),3); m.h=.4*a+.3*n; m.c=vec3(.92+.16*(a-.5)); m.r=.38+.22*a; m.ao=1.;`,
  leaded: `vec2 g=mat2(1.,1.,-1.,1.)*p/.2; vec2 f=abs(fract(g)-.5); float d=.5-max(f.x,f.y); vec3 id=h3(wr(floor(g)+.5,vec2(6.))); float l=ss(.07,.045,d); m.h=l*.8+.12*id.x+.25*(1.-dot(f,f)*2.)*(1.-l); m.c=mix(vec3(.80)+.4*(id-.5),vec3(.30),l); m.r=mix(.08+.1*id.y,.6,l); m.ao=1.;`,
  tile: `float W=.4; vec2 g=p/W, f=abs(fract(g)-.5); float d=(.5-max(f.x,f.y))*W; vec3 id=h3(floor(g)); float n=fbm(p/T*40.,vec2(40.),4), j=ss(.002,.006,d); m.h=j*(.85+.08*id.x+.06*n); m.c=vec3(.92)*(.88+.16*id.y)*(.92+.16*n)*mix(.55,1.,j); m.r=.45+.2*n; m.ao=.7+.3*j;`,
  // ground
  asphalt: `vec2 q=p/T; vec4 v=vor(q*250.,vec2(250.),1.), w=vor(q*430.+3.,vec2(430.),1.); vec3 i=h3(v.zw), k=h3(w.zw+9.); float a=fbm(q*4.,vec2(4.),6), n=fbm(q*26.,vec2(26.),4), n2=fbm(q*9.+5.,vec2(9.),5); float sz=.20+.34*i.x; float s=ss(sz+.12,sz-.06,v.x), f=ss(.52,.20,w.x); float pit=s*step(.93,i.y);
    vec4 cv=vor(q*3.+(vec2(n2,a)-.5)*1.1,vec2(3.),1.); float cr=ss(.0045,.0008,cv.y+(n-.5)*.004)*ss(.55,.66,fbm(q*5.+61.,vec2(5.),4));
    m.h=.32+.34*s*(.55+.45*i.z)+.16*f*(1.-s)+.12*a-.42*pit-.35*cr; vec3 st=mix(vec3(.60,.59,.575),mix(vec3(1.02,.99,.94),vec3(.70,.57,.53),step(.74,i.y)),i.z); vec3 bi=vec3(.46,.462,.475)*(.86+.30*f*k.x);
    m.c=mix(bi,st*(.78+.40*i.x),s*.88)*(.80+.30*a)*(.88+.24*n); m.c*=1.-.45*pit-.50*cr; m.c*=1.-.10*ss(.55,.75,n2); m.r=mix(.90,.62+.25*i.y,s*step(.45,i.z)); m.r=mix(m.r,.95,pit); m.ao=1.-.45*pit-.30*(1.-s)*(1.-f)-.4*cr;`,
  sett: `vec2 per=vec2(T); float R=1.28; float cx=mod(p.x,R)-R*.5, ci=floor(p.x/R); float yy=p.y+.42*(cx*cx)/(R*R*.25)*-1.+mod(ci,2.)*.0; // segmental arcs of small porphyry cubes
    float cs=.0948; float arc=p.y+(.62-sqrt(max(.0,.90*.90-cx*cx))+.28); float ro=arc/cs; float row=floor(ro); float vy=ro-row; float ang=asin(clamp(cx/.90,-1.,1.)); float al=ang*.90; float odd=mod(row,2.)*.5; float cc=al/cs+odd; float col=floor(cc); float vx=cc-col; vec2 id2=vec2(col+ci*37.,mod(row,T/cs)); vec3 id=h3(id2+vec2(60.,3.)); vec2 e=(vec2(vx,vy)-.5)+(id.xy-.5)*.07; float rr=max(abs(e.x),abs(e.y))+.12*length(e); float n=fbm(p/T*70.,vec2(70.),4); float edge=.46-.045*id.z+(n-.5)*.05; float k=ss(edge+.055,edge-.03,rr); k*=ss(.0,.025,R*.5-abs(cx));
    float dome=1.-.55*dot(e,e)*2.; m.h=k*(.70*dome+.16*id.x+.16*n); vec3 c1=vec3(.80,.60,.57),c2=vec3(.62,.52,.54),c3=vec3(.70,.66,.64),c4=vec3(.90,.70,.60); vec3 c=mix(mix(c1,c2,id.x),mix(c3,c4,id.y),ss(.35,.65,id.z)); m.c=mix(vec3(.46,.42,.38)*(.8+.4*n),c*(.80+.34*n)*(.84+.3*h1(id2+7.)),k); m.r=mix(.95,.50+.18*n,k); m.ao=.45+.55*k;`,
  slabs: `float H=.4, row=floor(p.y/H+1e-4); float N=4.; float off=h1(vec2(row,5.))*T; float x=wr(vec2(p.x+off,0.),vec2(T,1.)).x; float W=T/N*1.; float c=floor(x/W); float d=min(min(mod(x,W),W-mod(x,W)),min(mod(p.y,H),H-mod(p.y,H))); vec3 id=h3(vec2(c+row*5.,row)); vec2 q=p/T; float n=fbm(q*60.,vec2(60.),4), a=fbm(q*9.,vec2(9.),5); float j=ss(.003,.010,d); m.h=j*(.70+.18*id.x+.20*n+.12*a); vec3 k=mix(vec3(.74,.62,.60),mix(vec3(.66,.60,.60),vec3(.80,.72,.66),id.y),id.x); m.c=mix(vec3(.50,.47,.43),k*(.82+.3*n)*(.92+.2*(a-.5)),j); m.r=mix(.95,.62+.18*n,j); m.ao=.6+.4*j;`,
  grass: `vec2 q=p/T; float a=fbm(q*5.,vec2(5.),5), b=fbm(vec2(q.x*150.,q.y*46.),vec2(150.,46.),3), c=fbm(vec2(q.x*52.,q.y*160.)+4.,vec2(52.,160.),3), cl=fbm(q*16.,vec2(16.),4); float bl=max(b,c); m.h=.25+.55*bl+.35*cl; m.c=mix(vec3(.62,.70,.42),vec3(1.02,1.05,.66),ss(.40,.78,bl))*(.70+.5*a)*(.80+.35*cl); m.c=mix(m.c,vec3(1.05,.92,.62),.35*ss(.60,.78,fbm(q*9.+20.,vec2(9.),4))); m.r=.95; m.ao=.45+.55*ss(.25,.7,bl);`,
  dirt: `vec2 q=p/T; float a=fbm(q*5.,vec2(5.),6), n=fbm(q*50.,vec2(50.),4); vec4 v=vor(q*40.,vec2(40.),1.); vec3 id=h3(v.zw); float s=ss(.30,.12,v.x)*step(.72,id.x); m.h=.4*a+.35*n+.5*s; m.c=mix(vec3(.74,.62,.48),vec3(.98,.86,.70),a)*(.75+.4*n); m.c=mix(m.c,vec3(.80,.78,.74)*(.7+.5*id.y),s); m.r=.96; m.ao=.8+.2*n;`,
  gravel: `vec2 q=p/T; vec4 v=vor(q*64.,vec2(64.),.95), w=vor(q*130.+5.,vec2(130.),1.); vec3 id=h3(v.zw); float n=fbm(q*30.,vec2(30.),3); float k=ss(.0,.18,v.y); m.h=k*(.5+.5*(1.-v.x))+.15*w.x; m.c=mix(vec3(.55,.52,.48),mix(vec3(.96,.93,.87),vec3(.66,.62,.60),id.x)*(.75+.4*id.y),k); m.r=.95; m.ao=.45+.55*k;`,
  cliff: null, leaves: `vec2 q=p/T; vec4 v=vor(q*30.,vec2(30.),1.),w=vor(q*52.+7.,vec2(52.),1.); vec3 i=h3(v.zw),k=h3(w.zw+3.); float a=fbm(q*5.,vec2(5.),5); float l=ss(.55,.35,v.x),l2=ss(.55,.35,w.x); m.h=.3+.35*l*i.x+.35*l2*k.x; m.c=mix(vec3(.55,.45,.32),mix(vec3(1.05,.78,.48),vec3(.62,.62,.36),i.y),l*.8)*(.65+.55*k.y*l2)*(.75+.5*a); m.r=.95; m.ao=.5+.5*max(l*i.x,l2*k.x);`,
  ballast: `vec2 q=p/T; vec4 v=vor(q*38.,vec2(38.),1.); vec3 id=h3(v.zw); float k=ss(.0,.16,v.y); float n=fbm(q*60.,vec2(60.),3); m.h=k*(.4+.6*(1.-v.x)*id.z+.2*n); m.c=mix(vec3(.30,.28,.26),mix(vec3(.74,.70,.66),vec3(.62,.52,.46),id.x)*(.7+.4*id.y),k); m.r=.96; m.ao=.35+.65*k;`,
};

DEF.cliff = DEF.rock;
function bakeSet(renderer, set, res) {
  const names = Object.keys(set), n = names.length, mk = srgb => { const rt = new THREE.WebGLArrayRenderTarget(res, res, n, { depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8, type: THREE.UnsignedByteType }); return rt; };
  const A = mk(), B = mk(), scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); quad.frustumCulled = false; scene.add(quad);
  const old = renderer.getRenderTarget(), tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping;
  names.forEach((k, i) => {
    const [T, relief] = set[k], body = `${LIB}\nvarying vec2 vUv; uniform float mode;\nM mat(vec2 p){ const float T=${T.toFixed(4)}; p=mod(p,T); M m; m.c=vec3(1.); m.r=.9; m.h=0.; m.ao=1.; ${DEF[k]} return m; }
    void main(){ vec2 p=vUv*${T.toFixed(4)}; M m=mat(p); if(mode<.5){ gl_FragColor=vec4(sqrt(clamp(m.c*.8,0.,1.)),clamp(m.r,0.,1.)); return; }
      float e=${(T / res).toFixed(6)}; float dx=mat(p+vec2(e,0.)).h-mat(p-vec2(e,0.)).h, dy=mat(p+vec2(0.,e)).h-mat(p-vec2(0.,e)).h; vec3 n=normalize(vec3(-vec2(dx,dy)*${relief.toFixed(5)}/(2.*e),1.)); gl_FragColor=vec4(n.xy*.5+.5,clamp(m.ao,0.,1.),clamp(m.h,0.,1.)); }`;
    const m = new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: body, uniforms: { mode: { value: 0 } }, depthTest: false, depthWrite: false });
    quad.material = m; const last = i === n - 1; A.texture.generateMipmaps = B.texture.generateMipmaps = last;
    m.uniforms.mode.value = 0; renderer.setRenderTarget(A, i); renderer.render(scene, cam); m.uniforms.mode.value = 1; renderer.setRenderTarget(B, i); renderer.render(scene, cam); m.dispose();
  });
  renderer.setRenderTarget(old); renderer.toneMapping = tm; quad.geometry.dispose();
  return { A: A.texture, B: B.texture, size: names.map(k => set[k][0]), n, rtA: A, rtB: B };
}
// albedo is stored as sqrt(c*.8): decode with  c = a*a*1.25
let cache = null;
export function bakeSurfaces(renderer, { building = 1024, ground = 1024 } = {}) { return cache ||= { b: bakeSet(renderer, SURF, building), g: bakeSet(renderer, GROUND, ground) }; }
