# Foliage atlas (albedo + alpha, 4 x 4 cells): twigs with real-size leaves and denser "clumps" for distant trees -> assets/leaves.webp
# Uses photographed leaves from raw/scans/leaf when they are there (cut out by tools/cut_leaves.py), drawn ones otherwise.
import sys, os, math, glob, numpy as np; from PIL import Image, ImageDraw, ImageFilter
C=1024; N=4*C; rng=np.random.default_rng(4); out=Image.new('RGBA',(N,N),(0,0,0,0)); W=160
def drawn(shape,hue,n=6):
    """leaf sprites pointing up, stalk at the bottom"""
    L=[]; y,x=np.mgrid[0:W,0:W]/(W-1.); u=(x-.5)*2; v=1-y # v: 0 stalk, 1 tip
    for k in range(n):
        r=np.random.default_rng(k*7+len(shape)); sk=(r.random()-.5)*.12; uu=u-sk*np.sin(v*3.1); t=np.clip((v-.12)/.86,0,1)
        if shape=='heart': w=.78*np.power(np.sin(np.pi*np.power(t,.62)),.80)*(1-.25*t); w=np.where(v<.12,0,w); ser=.030*np.abs(np.sin(t*46+k)); lob=np.where((v>.05)&(v<.2),np.clip(.5-np.abs(np.abs(uu)-.30)*2.2,0,1)*(v-.05)*6,0); w=np.maximum(w-ser,lob*.5)
        elif shape=='maple':
            a=np.arctan2(uu*.5,v-.36); rr=np.hypot(uu*.5,v-.36); lob=np.abs(np.cos(a*2.5)); R=(.235+.36*np.power(lob,1.5)*(1-.16*np.abs(a)))*(1-.07*np.abs(np.sin(a*17+k))); R=np.minimum(R,.60); w=None; m=np.where(np.abs(a)<2.72,(R-rr)*1.6,-1)
        elif shape=='narrow': w=.34*np.power(np.sin(np.pi*np.power(t,.75)),.9)-.018*np.abs(np.sin(t*40+k)); w=np.where(v<.12,0,w)
        elif shape=='round': w=.60*np.power(np.clip(1-np.power(np.abs(t*2-1),2.4),0,1),.5); w=np.where(v<.12,0,w)
        if shape!='maple': m=w-np.abs(uu)
        al=np.clip(m*W*.5+.5,0,1); st=(np.abs(uu)<.018)&(v<.35); 
        # veins: midrib and side veins, light on the upper face; the two halves catch the light differently
        mid=np.exp(-(uu/.022)**2)*(v>.05)*(v<.95); 
        if shape=='maple': vn=sum(np.exp(-((uu*.5*math.cos(q)-(v-.36)*math.sin(q))/.010)**2)*((uu*.5*math.sin(q)+(v-.36)*math.cos(q))>0) for q in(-2.4,-1.22,0,1.22,2.4)); vn=np.clip(vn,0,1)
        else: vn=np.exp(-((((v-np.abs(uu)*.75)*9)%1-.5)/.10)**2)*.55*(np.abs(uu)>.02)
        tone=1+.16*np.sign(uu)*(1-np.exp(-np.abs(uu)*9))-.18*(1-np.clip(m*6,0,1))+.10*(r.random()-.5)+.05*np.sin(uu*9+v*11+k)
        h=hue+(r.random()-.5)*.05; base=np.array([.33+h,.425,.18-.3*h]); c=base[None,None]*tone[...,None]; c=c*(1-.0*vn[...,None])+np.array([.62,.66,.38])*np.clip(mid*.75+vn*.30,0,1)[...,None]*.35; c[st]=[.45,.42,.22]; al=np.maximum(al,st*.95)
        L.append(Image.fromarray((np.dstack([np.clip(c,0,1),al])*255).astype(np.uint8),'RGBA'))
    return L
def sprites(name,shape,hue):
    f=sorted(glob.glob(f'raw/scans/leaf/cut/{name}_*.png')); return [Image.open(p).convert('RGBA').resize((W,W),Image.LANCZOS) for p in f] or drawn(shape,hue)
def put(cell,sp,x,y,ang,size,tilt,light,tint):
    """x,y stalk position in cell pixels (y up), ang 0 = up, clockwise; tilt squeezes the leaf"""
    s=sp[rng.integers(len(sp))]; a=np.asarray(s).astype(np.float32); a[...,:3]*=np.array(tint)*light; s=Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'); w=max(3,int(size*tilt)); h=max(4,int(size)); s=s.resize((w,h),Image.LANCZOS); B=Image.new('RGBA',(2*h+4,2*h+4),(0,0,0,0)); B.paste(s,(h+2-w//2,2)); B=B.rotate(-math.degrees(ang),resample=Image.BICUBIC); X,Y=int(x-h-2),int(C-y-h-2); cell.alpha_composite(B,(max(X,0),max(Y,0)),(max(-X,0),max(-Y,0))) if X<C and Y<C and X>-B.width and Y>-B.height else None
def stem(d,p,w0,w1,col):
    for i in range(len(p)-1): w=w0+(w1-w0)*i/len(p); a,b=p[i],p[i+1]; d.line([a[0],C-a[1],b[0],C-b[1]],fill=col,width=max(1,int(round(w)))); d.ellipse([b[0]-w/2,C-b[1]-w/2,b[0]+w/2,C-b[1]+w/2],fill=col)
def path(x,y,a,L,bend,n=14):
    p=[(x,y)]
    for i in range(n): a+=bend/n; x+=math.sin(a)*L/n; y+=math.cos(a)*L/n; p.append((x,y))
    return p,a
def shoot(leaves,stems,x,y,a,L,leaf,gap,bend,order,px):
    """a twig: stem, alternate leaves, side shoots; collects leaves with a depth so that the front ones are drawn last and lighter"""
    p,ae=path(x,y,a,L,bend); stems.append((p,max(1.2,L*.011),1.)); n=int(L/gap); side=1 if rng.random()<.5 else -1
    for i in range(n+1):
        f=(i+.6)/(n+1); k=min(len(p)-2,int(f*(len(p)-1))); q=p[k]; an=math.atan2(p[k+1][0]-q[0],p[k+1][1]-q[1]); side=-side
        if order>0 and f>.12 and rng.random()<.62: shoot(leaves,stems,q[0],q[1],an+side*(.62+.35*rng.random()),L*(.62-.30*f)*(.75+.5*rng.random()),leaf,gap,(rng.random()-.5)*.6,order-1,px)
        if f>.18 or order==0:
            z=rng.random(); leaves.append((z,q[0],q[1],an+side*(.75+.75*rng.random())+(rng.random()-.5)*.5,leaf*(.72+.45*rng.random())*(1.05-.25*f),.42+.58*math.sqrt(rng.random()),))
    leaves.append((rng.random(),p[-1][0],p[-1][1],ae,leaf*.8,.8))
def compose(col,row,sp,span,leafm,gapm,order,L,starts,tints,bark=(74,60,44,255)):
    """span: width of the cell in metres; leafm: leaf length in metres"""
    cell=Image.new('RGBA',(C,C),(0,0,0,0)); d=ImageDraw.Draw(cell); px=C/span; lv=[]; st=[]
    for x,y,a,l in starts: shoot(lv,st,x*C,y*C,a,l*L*C,leafm*px,gapm*px,(rng.random()-.5)*.5,order,px)
    for p,w0,w1 in st: p=[q for q in p if .03*C<q[0]<.97*C and q[1]<.97*C]; stem(d,p,w0,w1,bark) if len(p)>1 else None
    mg=lambda s: s*.95/C+.012; lv=[q for q in lv if mg(q[4])<q[1]/C<1-mg(q[4]) and q[2]/C<1-mg(q[4]) and q[2]/C>.02+mg(q[4])*(math.cos(q[3])<.2)]; lv.sort(key=lambda q:q[0]); n=len(lv)
    for z,x,y,a,s,t in lv: g=.52+.58*z; put(cell,sp,x,y,a,s,t,g,tints[rng.integers(len(tints))])
    q=np.asarray(cell)[...,3]; print(f'cell {col},{row}: {n} leaves, covers {(q>110).mean()*100:.0f}%'); out.paste(cell,(col*C,row*C))
TW=[(.5,.02,0,1.)]; CL=[(.5,.02,0,1.),(.5,.10,-.75,.72),(.5,.10,.75,.72),(.5,.05,-1.25,.55),(.5,.05,1.25,.55)]
G1=[(1,1,1),(1.08,1.04,.9),(.92,1.0,.95),(1.02,.95,.85)]; lin=sprites('linden','heart',.0); mp=sprites('maple','maple',.03); na=sprites('ash','narrow',.01); ro=sprites('shrub','round',-.02)
def needles(col,row,span,kind):
    cell=Image.new('RGBA',(C,C),(0,0,0,0)); d=ImageDraw.Draw(cell); px=C/span; seg=[]
    def tw(x,y,a,L,ln,o,z):
        p,_=path(x,y,a,L,(rng.random()-.5)*.35,10); 
        for i in range(len(p)-1): seg.append((z-.02,p[i],p[i+1],(70,54,38),max(1.5,L*.010)))
        m=int(L/(.0042*px)) 
        for i in range(m):
            f=i/m; k=min(len(p)-2,int(f*(len(p)-1))); g=f*(len(p)-1)-k; q=(p[k][0]+(p[k+1][0]-p[k][0])*g,p[k][1]+(p[k+1][1]-p[k][1])*g); an=math.atan2(p[k+1][0]-p[k][0],p[k+1][1]-p[k][1])
            for s in(-1,1): b=an+s*(.55+.55*rng.random()); l=ln*px*(.7+.5*rng.random())*(1-.35*f); e=(q[0]+math.sin(b)*l,q[1]+math.cos(b)*l); g_=.55+.6*z+.15*(rng.random()-.5); seg.append((z+rng.random()*.05,q,e,tuple(int(v*g_) for v in((66,88,52) if kind!='cypress' else (74,92,46))),1.9))
        if o>0:
            for i in range(int(L/((.075 if kind!='cypress' else .05)*px))):
                f=(i+.8)/(L/((.075 if kind!='cypress' else .05)*px)+.8); k=min(len(p)-2,int(f*(len(p)-1))); q=p[k]; an=math.atan2(p[k+1][0]-q[0],p[k+1][1]-q[1]); s=1 if i%2 else -1; tw(q[0],q[1],an+s*((.80 if kind!='cypress' else .42)+.25*rng.random()),L*(.46 if kind!='cypress' else .55)*(1.08-f)*(.8+.4*rng.random()),ln,o-1,rng.random())
    if kind=='spray': tw(.5*C,.02*C,0,.92*C,.022,1,.6)
    elif kind=='big': [tw(.5*C,.02*C,a,l*C,.026,2,z) for a,l,z in((0,.9,.7),(-.5,.62,.4),(.5,.62,.5))]
    else: [tw((.5+x)*C,.02*C,a,l*C,.012,2,.4+.5*rng.random()) for x,a,l in((0,0,.9),(-.12,-.16,.75),(.12,.16,.75),(-.2,-.3,.5),(.2,.3,.5))]
    seg.sort(key=lambda s:s[0]); [d.line([a[0],C-a[1],b[0],C-b[1]],fill=c+(255,),width=max(1,int(round(w)))) for _,a,b,c,w in seg]; q=np.asarray(cell)[...,3]; print(f'cell {col},{row}: {len(seg)} strokes, covers {(q>110).mean()*100:.0f}%'); out.paste(cell,(col*C,row*C))
def row(r):
    global rng; rng=np.random.default_rng(40+r)
    if r<3:
        sp,leaf=((lin,.105),(mp,.125),(na,.115))[r]
        for c in(0,1): compose(c,r,sp,1.0,leaf,.055,1,.86,TW if c==0 else [(.5,.02,-.08,1.),(.5,.02,.5,.6)],G1)
        for c in(2,3): compose(c,r,sp,2.1,leaf*1.1,.085,2,.70,CL[:3+c-2],G1)
    else: needles(0,3,.95,'spray'); needles(1,3,1.7,'big'); needles(2,3,.9,'cypress'); compose(3,3,ro,.75,.046,.034,2,.70,CL,G1)
    return np.asarray(out)[r*C:(r+1)*C]
import warnings; warnings.filterwarnings('ignore'); from multiprocessing import get_context
with get_context('fork').Pool(4) as pool: out=Image.fromarray(np.vstack(pool.map(row,range(4),chunksize=1)))
# half size, then fill transparent pixels with the nearest leaf colour so that mip levels keep clean edges
a=np.asarray(out.resize((N//2,N//2),Image.BOX)).astype(np.float32)/255; al=a[...,3:]; rgb=np.asarray(out.resize((N//2,N//2),Image.BOX).convert('RGBa')).astype(np.float32)[...,:3]/255; k=al.copy(); acc=rgb.copy()
from scipy import ndimage as nd
H=C//2
for j in range(4):
    for i in range(4):
        s=np.s_[j*H:(j+1)*H,i*H:(i+1)*H]; c,w=acc[s],k[s][...,0]; col=np.zeros_like(c); ww=np.zeros_like(w)
        for sg in(1.2,4,14,60): g=nd.gaussian_filter(w,sg); q=np.dstack([nd.gaussian_filter(c[...,b],sg) for b in range(3)]); t=np.clip(g*20,0,1)*(1-ww); col+=q/np.maximum(g,1e-5)[...,None]*t[...,None]; ww+=t
        a[s][...,:3]=np.where(w[...,None]>.98,c,col/np.maximum(ww,1e-4)[...,None]*(1-w[...,None])+c)
im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),'RGBA'); im.save('assets/leaves.webp',quality=88,method=5,exact=True); print('leaves.webp',os.path.getsize('assets/leaves.webp')//1024,'KB'); bg=Image.new('RGBA',im.size,(150,170,200,255)); bg.alpha_composite(im); bg.convert('RGB').save(sys.argv[1],quality=90) if len(sys.argv)>1 else None
