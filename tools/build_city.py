# Every ordinary building: real outline (OSM), real eaves/ridge/roof type (LiDAR 50 cm), roof colour (aerial photo). -> assets/city.bin + assets/city.json
import sys,json,math; sys.path.insert(0,'tools'); import numpy as np, bld
from multiprocessing import Pool; from PIL import Image,ImageDraw; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from skeleton import faces
C=.5; X0,Z0=-2000,-2500; NI=NJ=9000; Y0=190.; DEEP=lambda dist: 1.4; TR=np.load('data/track.npz'); P,NR,TT,bl,br=[TR[k] for k in('p','nr','t','bl','br')]; tree=cKDTree(P); RW=np.load('data/retain.npz')
G=np.load('data/ground.npy',mmap_mode='r'); dsm=np.load('raw/dsmf.npy',mmap_mode='r'); ortho=np.load('data/ortho_small.npy',mmap_mode='r')
roofrgb=lambda X,Z: np.median(ortho[np.clip(((Z+2560)).astype(int),0,4607),np.clip(((X+2048)).astype(int),0,4607)],0)
gnd=lambda x,z: float(G[min(max(int(round(z+2560)),0),4608),min(max(int(round(x+2048)),0),4608)])
ar=lambda r: sum(r[j][0]*r[(j+1)%len(r)][1]-r[(j+1)%len(r)][0]*r[j][1] for j in range(len(r)))/2
CENTRO=[(-715,-1500),(-560,-1590),(-330,-1660),(-150,-1560),(-55,-1440),(-60,-1250),(-150,-1040),(-480,-1010),(-650,-1190),(-725,-1380)]; OLD=[((-1160,-1525),130),((1890,-960),210),((1395,740),190),((845,1490),90),((-560,-1560),60)]
isold=lambda c,id: bld.inside(c,np.array(CENTRO)) or any(math.dist(c,o)<R for o,R in OLD)
def clean(r,eps=.12):
    q=[]
    for p in r:
        if not q or math.dist(p,q[-1])>eps: q.append((float(p[0]),float(p[1])))
    while len(q)>3 and math.dist(q[0],q[-1])<eps: q.pop()
    # drop points on straight lines
    i=0
    while len(q)>3 and i<len(q):
        a,b,c=q[i-1],q[i],q[(i+1)%len(q)]; L=math.dist(a,c)
        if L>1e-6 and abs((c[0]-a[0])*(b[1]-a[1])-(c[1]-a[1])*(b[0]-a[0]))/L<.07 and math.dist(a,b)+math.dist(b,c)<L+.05: q.pop(i)
        else: i+=1
    return q
def push(r):
    """keep every wall outside the barriers"""
    D,_=tree.query(np.array(r)); 
    if D.min()>30: return r,0.
    q=[]
    for i,a in enumerate(r):
        b=r[(i+1)%len(r)]; n=max(1,int(math.ceil(math.dist(a,b)/1.5))) if min(tree.query([((a[0]+b[0])/2,(a[1]+b[1])/2)])[0][0],D[i],D[(i+1)%len(r)])<14 else 1
        q+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n)]
    q=np.array(q); mv=0.
    for _ in range(2):
        D,K=tree.query(q); d=((q-P[K])*NR[K]).sum(1); sg=np.sign(d+1e-9); near=D<12
        if near.any() and np.ptp(sg[near])>0: sg[near]=1 if np.median(d[near])>0 else -1 # one house, one side: a corner over the middle line goes back, not across
        lim=np.where(sg<0,bl[K]+np.where(RW['l'][K]>0,.75,.18),br[K]+np.where(RW['r'][K]>0,.75,.18)); al=np.abs(((q-P[K])*TT[K]).sum(1)); bad=(sg*d<lim)&(al<2)
        if not bad.any(): break
        mv=max(mv,float((lim-sg*d)[bad].max())); q[bad]+=(NR[K]*(sg*(lim-sg*d))[:,None])[bad]
    q=clean([tuple(p) for p in q],.25)
    # a straight wall along a bend: its middle may reach over the barrier although both corners are behind it
    for _ in range(3):
        again=False
        for i in range(len(q)):
            j=(i+1)%len(q); a,b=np.array(q[i]),np.array(q[j]); L=math.dist(a,b)
            if L<4: continue
            m=a+(b-a)*np.linspace(0,1,int(L/1.5)+2)[:,None]; D,K=tree.query(m)
            if D.min()>14: continue
            d=((m-P[K])*NR[K]).sum(1); s=1 if np.median(d)>0 else -1; e=np.where(np.abs(((m-P[K])*TT[K]).sum(1))<2,(br[K] if s>0 else bl[K])+.05-s*d,-9); k=int(e.argmax())
            if e[k]>.1: v=NR[K[k]]*s*float(e[k]); q[i]=tuple(a+v); q[j]=tuple(b+v); mv=max(mv,float(e[k])); again=True
        if not again: break
    return q,mv
def one(b):
    try: return _one(b)
    except Exception as e: return ('err',b['id'],repr(e)[:120])
def _one(b):
    t=b['t']; out=dict(id=b['id'],walls=[],V=[],F=[]); kind=t.get('building',''); rings=[]
    for ro in b['o']:
        r=clean(ro.tolist()); 
        if len(r)<3 or abs(ar(r))<6: continue
        r,mv=push(r); 
        if len(r)<3 or abs(ar(r))<5: continue
        r=r if ar(r)>0 else r[::-1]; hs=[clean(h.tolist()) for h in b['h']]; hs=[h if ar(h)<0 else h[::-1] for h in hs if len(h)>2 and abs(ar(h))>4 and bld.inside(h[0],ro)]; rings.append((r,hs,mv))
    for r,hs,mv in rings: part(b,t,kind,r,hs,mv,out)
    trim(out['V']); return out if out['walls'] or out['V'] else None
def part(b,t,kind,r,hs,mv,out):
    A=ar(r)+sum(ar(h) for h in hs); xy=np.array(r); lo,hi=xy.min(0)-1,xy.max(0)+1; j0,i0=int((lo[0]-X0)/C),int((lo[1]-Z0)/C); w,h=int((hi[0]-lo[0])/C)+3,int((hi[1]-lo[1])/C)+3; c=xy.mean(0); dist=float(tree.query(xy)[0].min()); rng=np.random.default_rng(abs(b['id'])%2**31)
    g=[gnd(*p) for p in r]; gmin,gmax=min(g),max(g); ref=float(np.percentile(g,70)); inside=0<=i0 and 0<=j0 and i0+h<NI and j0+w<NJ
    f=None
    for s in range(5):
        try: f=faces([r]+hs,s)
        except (ZeroDivisionError,OverflowError): f=None
        if f: break
    q=lambda p:((p[0]-X0)/C-j0,(p[1]-Z0)/C-i0); S=None
    if inside: S=dsm[i0:i0+h,j0:j0+w].astype(np.float32)/100-Y0; S=np.where(S<-Y0+1,np.nan,S)
    lev=t.get('building:levels'); 
    try: lev=float(str(lev).split(';')[0].replace(',','.')) if lev else None
    except ValueError: lev=None
    he=None; slope=0.; gab=set(); boxes=[]; N=[]; roofcol=None
    E=[];  # edge frames
    if f:
        for ri,ei,poly in f:
            a,bb=poly[0],poly[1]; L=math.hypot(bb[0]-a[0],bb[1]-a[1]); dx,dz=(bb[0]-a[0])/L,(bb[1]-a[1])/L; E.append((-dz,dx,-dz*a[0]+dx*a[1],dx,dz,L))
    if S is not None and np.isfinite(S).mean()>.6:
        im=Image.new('I',(w,h)); d=ImageDraw.Draw(im)
        if f: [d.polygon([q(p) for p in poly],fill=k+1) for k,(ri,ei,poly) in enumerate(f)]
        else:
            d.polygon([q(p) for p in r],fill=1); [d.polygon([q(p) for p in x],fill=0) for x in hs]
        M=np.asarray(im); m=nd.binary_erosion(M>0,iterations=1); m=m if m.sum()>12 else M>0; m&=np.isfinite(S)
        if m.sum()>6:
            s=S[m]; ii,jj=np.where(m); X=(jj+j0+.5)*C+X0; Z=(ii+i0+.5)*C+Z0; med=float(np.median(s)); 
            # flat: main level, taller parts become boxes
            hist=np.sort(s); lowq=float(np.percentile(s,30)); lvl=med if med-lowq<2.5 else float(np.median(s[s<lowq+1])); eflat=float(np.sqrt(np.mean(np.clip(np.abs(s-lvl),0,2)**2)))
            best=('flat',lvl,0.,eflat)
            if f and A>14:
                k=M[m]-1; EA=np.array([e[:3] for e in E]); dd=EA[k,0]*X+EA[k,1]*Z-EA[k,2]; ok=np.abs(s-med)<6
                for _ in range(4):
                    if ok.sum()<8: break
                    a_=np.c_[np.ones(ok.sum()),dd[ok]]; co=np.linalg.lstsq(a_,s[ok],rcond=None)[0]; e=s-(co[0]+co[1]*dd); ok=np.abs(e)<max(.6,1.8*np.median(np.abs(e)))
                e=float(np.sqrt(np.mean(np.clip(np.abs(s-(co[0]+co[1]*dd)),0,2)**2)))
                if .13<co[1]<1.4 and e<eflat*.93: best=('hip',float(co[0]),float(co[1]),e)
                if best[0]=='hip':
                    for fi,(ri,ei,poly) in enumerate(f):
                        if len(poly)!=3: continue
                        n=len(r) if ri==0 else len(hs[ri-1]); base=0 if ri==0 else len(r)+sum(len(x) for x in hs[:ri-1]); pv,nx=base+(ei-1)%n,base+(ei+1)%n; z=k==fi
                        if z.sum()<4: continue
                        d2=np.minimum(EA[pv,0]*X[z]+EA[pv,1]*Z[z]-EA[pv,2],EA[nx,0]*X[z]+EA[nx,1]*Z[z]-EA[nx,2]); e1=np.abs(s[z]-(best[1]+best[2]*dd[z])); e2=np.abs(s[z]-(best[1]+best[2]*d2)); 
                        if np.median(e2)<np.median(e1): gab.add(fi)
            typ,he,slope,err=best
            fitted=np.full(M.shape,np.nan); 
            if typ=='hip': fitted[m]=he+slope*dd
            else: fitted[m]=he
            res=np.nan_to_num(S-fitted); lab,nl=nd.label(nd.binary_opening(res>(1.7 if typ=='flat' else 1.2),np.ones((2,2)))); 
            for q_ in range(1,min(nl,12)+1):
                zz=lab==q_; cnt=zz.sum()*C*C
                if cnt<.9: continue
                yy,xx=np.where(zz); hgt=float(np.percentile(res[zz],70)); 
                if typ=='flat' and cnt>5 and hgt<30: boxes.append(('unit',yy,xx,he+hgt))
                elif typ=='hip' and cnt<7 and hgt<5: boxes.append(('chim',(xx.mean()+j0+.5)*C+X0,(yy.mean()+i0+.5)*C+Z0,min(hgt,2.2),float(fitted[int(yy.mean()),int(xx.mean())]) if np.isfinite(fitted[int(yy.mean()),int(xx.mean())]) else he))
            roofcol=roofrgb(X,Z)
    typ='flat' if slope==0 else 'hip'
    if he is None:
        lev=lev or {'house':2,'detached':2,'garage':1,'garages':1,'shed':1,'apartments':4,'church':4,'industrial':2}.get(kind,2.5 if A<350 else 3); he=ref+lev*3.1+.6
        if A<700 and f: slope,typ=.42,'hip'
        else: slope,typ=0.,'flat'
    if he-gmin<1.6: return      # nothing standing there in 2014
    if kind=='roof' or kind=='greenhouse' or kind=='parking' and he-ref<2.5: typ='flat'; slope=0
    he=float(he); old=isold(c,b['id']); H=he-ref; red=roofcol is not None and roofcol[0]>roofcol[2]*1.18+4
    # ---- style: 0 old town, 1 house, 2 condominium, 3 modern/office, 4 industrial, 5 church, 6 shed/garage, 7 canopy, 8 greenhouse
    st=2
    if kind=='roof': st=7
    elif kind=='greenhouse': st=8
    elif kind in('church','chapel','cathedral','monastery') or 'Chiesa' in t.get('name',''): st=5
    elif kind in('industrial','warehouse','retail','commercial','parking','transportation','grandstand') and A>400: st=4 if kind!='commercial' else 3
    elif A<45 or H<2.9 or kind in('shed','garage','garages','service') and A<160: st=6
    elif old and H<24: st=0
    elif kind in('school','university','hospital','office','public','kindergarten','government','hotel') or A>1500: st=3
    elif (H<10.5 and A<420) or kind in('house','detached'): st=1
    if st==0 and H<5 and A<90: st=6
    PAL={0:['#e3bf77','#dca968','#e9d3a0','#d99a72','#e6c9b0','#d8cdb8','#c9b48e','#e7dcc0','#cf8f6a','#dfb98f','#cfd0b4','#e2c4a4'],1:['#ece5d4','#efe0b8','#f1ece0','#e6cda0','#e9d6c0','#dfc08a','#e8e4da','#d9b491','#f0e6cf','#dcd3bd'],2:['#ddd6c6','#d9c7a3','#cfc3b0','#e5dfd2','#c9a97e','#d5b48c','#bfb8aa','#e0cfae','#c98f6b','#d8d8d0','#cbb79a'],3:['#d9d8d3','#c8c6c0','#e4e2dc','#b9b4a8','#cfc5b2','#bfc2c4'],4:['#c9ccce','#b7b9b8','#d5d2c8','#a9b2b8','#cfc8b8'],5:['#d9ccb2','#cfc6b4','#e2d8c4'],6:['#d2cabb','#c2b8a4','#dcd2ba','#b9b2a6'],7:['#8d8f90'],8:['#c8d4d4']}
    tint=PAL[st][int(rng.integers(len(PAL[st])))]; near=dist<75; seed=int(rng.integers(256))
    # ---- walls
    base=0
    for ri,ring in enumerate([r]+hs):
        n=len(ring)
        for i in range(n):
            a,bb=ring[i],ring[(i+1)%n]; L=math.dist(a,bb); 
            if L<.05: continue
            nx,nz=(bb[1]-a[1])/L,-(bb[0]-a[0])/L   # outward for the orientation used here
            ga,gb=gnd(a[0]+nx*.8,a[1]+nz*.8),gnd(bb[0]+nx*.8,bb[1]+nz*.8); apex=None; fi=base+i
            if fi in gab:
                p=f[fi][2][2]; e0,e1=E[base+(i-1)%n],E[base+(i+1)%n]; ddx,ddz=e1[0]-e0[0],e1[1]-e0[1]; dirx,dirz=ddz,-ddx; me=E[fi]; den=dirx*me[0]+dirz*me[1]
                if abs(den)<1e-4: gab.discard(fi)
                else:
                    tt=-(me[0]*p[0]+me[1]*p[1]-me[2])/den; px,pz=p[0]+dirx*tt,p[1]+dirz*tt; u=(px-a[0])*me[3]+(pz-a[1])*me[4]; dp=e0[0]*px+e0[1]*pz-e0[2]
                    if u<.12*L or u>.88*L or dp<=0: gab.discard(fi)
                    else: apex=(u/L,he+slope*dp,(px,pz))
            out['walls'].append((a[0],a[1],bb[0],bb[1],min(ga,gb,gmin if dist>400 else 99)-DEEP(dist),he,ref,apex[1] if apex else he,apex[0] if apex else .5,st,seed,tint,(ga+gb)/2,nx,nz,near,ri,L,typ,b['id']))
            if apex: out.setdefault('apex',{})[(ri,i)]=apex
        base+=n
    roof(out,r,hs,f,E,he,slope,typ,gab,st,seed,rng,near,dist,red,roofcol,boxes,(j0,i0),A,H,kind,ref)
srgb=lambda c:[int(round(math.sqrt(max(0,min(1,(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4))))*255)) for v in c]
hexrgb=lambda s:[int(s[i:i+2],16)/255 for i in(1,3,5)]
from bake_layers import layers; LAY=layers()
def roof(out,r,hs,f,E,he,slope,typ,gab,st,seed,rng,near,dist,red,rc,boxes,org,A,H,kind,ref):
    V,F=out['V'],out['F']
    def poly(pts,layer,tint,ao=255):
        a=np.array(pts,float); nn=np.zeros(3); m=len(a)
        for i in range(m): u,w=a[i],a[(i+1)%m]; nn+=[(u[1]-w[1])*(u[2]+w[2]),(u[2]-w[2])*(u[0]+w[0]),(u[0]-w[0])*(u[1]+w[1])]
        L=np.linalg.norm(nn)
        if L<1e-7: return
        nn/=L; o=len(V); T=tri(a,nn); 
        for p in a: V.append((p[0],p[1],p[2],nn[0],nn[1],nn[2],LAY[layer],tint[0],tint[1],tint[2],ao))
        F.extend([(o+x,o+y,o+z) for x,y,z in T])
    c=np.array(rc if rc is not None else [150,110,90],float)/255; lum=c.mean()
    if typ=='hip':
        if red or st in(0,1,5) and rng.random()<.9: k=.86+.28*rng.random(); base=np.array(hexrgb(['#b9653f','#a85a3a','#c07a52','#9d5f45','#b06a4a'][seed%5])); tint=srgb(np.clip(base*k*(.8+.45*min(lum,.7)),0,1)); lay='coppi'
        else: tint=srgb(np.clip(np.array(hexrgb(['#7d7a76','#6b6660','#8a8278'][seed%3])),0,1)); lay=['shingle','slate','seam'][seed%3]
        ov={0:.75,1:.85,2:.7}.get(st,.45); allr=[r]+hs; base=0
        wood=srgb(hexrgb(['#5a3d28','#6d4c34','#4a3222','#8a6a4c'][seed%4])) if st<2 or seed%3 else srgb(hexrgb('#cfc6b6')); sl='wood' if st<2 or seed%3 else 'plaster'
        for ri,ring in enumerate(allr):
            n=len(ring); free=[]
            for i in range(n):
                a,b=ring[i],ring[(i+1)%n]; L=math.dist(a,b); nx,nz=(b[1]-a[1])/L,-(b[0]-a[0])/L; free.append(0. if NB(( a[0]+b[0])/2+nx*.7,(a[1]+b[1])/2+nz*.7,out['id'],he) or L<.3 else (.4 if (base+i) in gab else ov))
            def corner(i,ring=ring,base=base,n=n,free=free):   # vertex i moved out by the overhangs of its two edges
                e0,e1=E[base+(i-1)%n],E[base+i%n]; o0,o1=free[(i-1)%n],free[i%n]; D=e0[0]*e1[1]-e0[1]*e1[0]; p=ring[i%n]
                if abs(D)<.12: m=max(o0,o1); return p[0]-e1[0]*m,p[1]-e1[1]*m
                x=(-o0*e1[1]+o1*e0[1])/D; z=(-o1*e0[0]+o0*e1[0])/D; l=math.hypot(x,z); k=min(1,2.2*max(o0,o1,.01)/max(l,1e-6)); return p[0]+x*k,p[1]+z*k
            CR=[corner(i) for i in range(n)]
            for i in range(n):
                fi=base+i; e=E[fi]
                if fi in gab: 
                    ap=out['apex'][(ri,i)]; o=free[i]; pg=(ap[2][0]-e[0]*o,ap[2][1]-e[1]*o); y=ap[1]
                    for s0,s1 in((CR[i],pg),(pg,CR[(i+1)%n])):   # verge board + soffit under the gable overhang
                        q0,q1=(E[base+(i-1)%n],E[base+(i+1)%n]); eq=q0 if s0 is not pg else q1; h_=lambda p:he+slope*(eq[0]*p[0]+eq[1]*p[1]-eq[2]); y0,y1=h_(s0),h_(s1); 
                        if near and o>0:
                            poly([(s1[0],y1-.2,s1[1]),(s0[0],y0-.2,s0[1]),(s0[0],y0,s0[1]),(s1[0],y1,s1[1])],sl,wood); w0=(s0[0]+e[0]*o,s0[1]+e[1]*o); w1=(s1[0]+e[0]*o,s1[1]+e[1]*o); poly([(s0[0],y0-.2,s0[1]),(s1[0],y1-.2,s1[1]),(w1[0],y1-.2,w1[1]),(w0[0],y0-.2,w0[1])],sl,wood,140)
                    continue
                pts=[]; h_=lambda x,z:he+slope*(e[0]*x+e[1]*z-e[2])
                for k,p in enumerate(f[fi][2]):
                    if k==0: p=CR[i]
                    elif k==1: p=CR[(i+1)%n]
                    else:
                        for gi in(base+(i-1)%n,base+(i+1)%n):
                            if gi in gab and math.dist(p[:2],f[gi][2][2][:2])<.02: ap=out['apex'][(ri,gi-base)]; o=free[gi-base]; ge=E[gi]; p=(ap[2][0]-ge[0]*o,ap[2][1]-ge[1]*o)
                    pts.append((p[0],h_(p[0],p[1]),p[1]))
                poly(pts[::-1],lay,tint)
                if free[i]>0:
                    a,b=CR[i],CR[(i+1)%n]; ya,yb=h_(*a),h_(*b); th=.17
                    poly([(a[0],ya-th,a[1]),(b[0],yb-th,b[1]),(b[0],yb,b[1]),(a[0],ya,a[1])][::-1],sl,wood)
                    p,q=ring[i],ring[(i+1)%n]; poly([(a[0],ya-th,a[1]),(p[0],he-th*.6,p[1]),(q[0],he-th*.6,q[1]),(b[0],yb-th,b[1])],sl,wood,130)
                    if near and math.dist(a,b)>1: # gutter
                        g=srgb(hexrgb(['#6b4a35','#7a7672','#55504a'][seed%3])); x,z=-e[0]*.13,-e[1]*.13; yq=min(ya,yb)-.02; poly([(b[0]+x,yq-.1,b[1]+z),(a[0]+x,yq-.1,a[1]+z),(a[0]+x,yq+.01,a[1]+z),(b[0]+x,yq+.01,b[1]+z)],'metal',g); poly([(b[0],yq-.13,b[1]),(a[0],yq-.13,a[1]),(a[0]+x,yq-.1,a[1]+z),(b[0]+x,yq-.1,b[1]+z)],'metal',g,150)
            base+=n
        for q in boxes:
            if q[0]!='chim' or dist>420: continue
            _,x,z,h,y=q; w,d=(.32,.32) if h<1.6 else (.34,.5); ang=math.atan2(E[0][4],E[0][3]); box(poly,x,z,y-1.,y+max(h,.9),w,d,ang,'plasterOld' if seed%3 else 'brick',srgb(hexrgb('#cbb59a' if seed%3 else '#a45d43'))); box(poly,x,z,y+max(h,.9)+.12,y+max(h,.9)+.24,w+.1,d+.1,ang,'coppi' if seed%2 else 'concrete',tint if seed%2 else srgb(hexrgb('#a9a39a')))
    else:
        lay,tint=('roofFlat',srgb(np.clip(np.array([.42,.41,.39])*(.6+.8*lum),0,1))) if st not in(7,8) else ('seam',srgb(hexrgb('#9aa0a2'))) if st==7 else ('glass',srgb(hexrgb('#7d9494')))
        if red and st!=7: tint=srgb(np.clip(c*np.array([.95,.8,.7]),0,1))
        rr=[r]+hs; pt=lambda p,y:(p[0],y,p[1]); y=he-(.45 if st in(2,3,4,0,5) else .0)
        flat(V,F,rr,y,LAY[lay],tint)
        if y<he-.1:
            co=srgb(hexrgb('#b5b0a6')); ins=[inset(q,.28) for q in rr]
            for q,s in zip(rr,ins):
                for i in range(len(q)):
                    j=(i+1)%len(q); a,b,c_,d=q[i],q[j],s[j],s[i]
                    if math.dist(a,b)<.3: continue
                    poly([pt(a,he),pt(d,he),pt(c_,he),pt(b,he)],'concrete',co); poly([pt(d,y),pt(c_,y),pt(c_,he),pt(d,he)],'plaster',co,190)
        if st in(7,8): 
            for q in rr:
                for i in range(len(q)): a,b=q[i],q[(i+1)%len(q)]; poly([pt(b,he-.35),pt(a,he-.35),pt(a,he),pt(b,he)],'seam',tint)
            flat(V,F,rr,he-.35,LAY['seam'],tint,True)
        for q in boxes:
            if q[0]!='unit' or st in(7,8): continue
            _,yy,xx,top=q; X=(xx+org[0]+.5)*C+X0; Z=(yy+org[1]+.5)*C+Z0; ang=math.atan2(E[0][4],E[0][3]) if E else 0.; ca,sa=math.cos(ang),math.sin(ang); u=X*ca+Z*sa; v=-X*sa+Z*ca; u0,u1,v0,v1=[float(np.percentile(k,p)) for k,p in((u,4),(u,96),(v,4),(v,96))]; uc,vc=(u0+u1)/2,(v0+v1)/2
            cx,cz,hw,hd=uc*ca-vc*sa,uc*sa+vc*ca,(u1-u0)/2+.25,(v1-v0)/2+.25
            # a roof box never leaves the outline of its house: shrink it until it fits, else leave it out
            fit=lambda: all(inside(r,cx+a*hw*ca-b*hd*sa,cz+a*hw*sa+b*hd*ca) for a in(-1,-.5,0,.5,1) for b in(-1,-.5,0,.5,1))
            for _ in range(9):
                if fit(): break
                hw*=.86; hd*=.86
            else: continue
            if len(X)*C*C<=.45*max((u1-u0)*(v1-v0),1e-3): continue
            wt=out['walls'][-1][11] if out['walls'] else '#c9c5bb'
            if top-he<2.5 or hw*hd*4<22 or min(hw,hd)<2: box(poly,cx,cz,he-1,top,hw,hd,ang,'plaster',srgb(np.clip(np.array(hexrgb(wt))*.94,0,1)),lay,tint); continue
            # a taller part of the house: real storeys with windows and a roof of its own
            rc4=lambda w,d:[(cx+a*ca-b*sa,cz+a*sa+b*ca) for a,b in((-w,-d),(w,-d),(w,d),(-w,d))]; q4=rc4(hw,hd); s2=1 if st in(0,1) else 2; sd=seed
            while s2==2 and (math.sin(sd*12.9898+6*78.233+1.7)*43758.5453)%1<.3: sd=(sd+37)%256
            for i in range(4): a,b=q4[i],q4[(i+1)%4]; L=math.dist(a,b); out['walls'].append((a[0],a[1],b[0],b[1],he-.6,top,he,top,.5,s2,sd,wt,he,(b[1]-a[1])/L,-(b[0]-a[0])/L,near,0,L,'unit',out['id']))
            if st in(0,1) or red and st==2:
                k=np.array(hexrgb(['#b9653f','#a85a3a','#c07a52','#9d5f45','#b06a4a'][seed%5])); rt=srgb(np.clip(k*(.82+.45*min(lum,.7)),0,1)); wd=srgb(hexrgb('#5a3d28')); o4=rc4(hw+.6,hd+.6); m=min(hw,hd)+.6; rz=top+.40*m; e4=rc4(max(hw-hd,0),max(hd-hw,0)); up=lambda p,y:(p[0],y,p[1])
                for i in range(4):
                    j=(i+1)%4; poly([up(o4[j],top),up(o4[i],top),up(e4[i],rz)]+([up(e4[j],rz)] if math.dist(e4[i],e4[j])>.05 else []),'coppi',rt); poly([up(o4[i],top-.17),up(o4[j],top-.17),up(o4[j],top),up(o4[i],top)][::-1],'wood',wd); poly([up(o4[i],top-.17),up(q4[i],top-.1),up(q4[j],top-.1),up(o4[j],top-.17)],'wood',wd,130)
            else: # flat roof with a low parapet
                poly([(p_[0],top-.35,p_[1]) for p_ in q4[::-1]],lay,tint); i4=rc4(hw-.25,hd-.25); co=srgb(hexrgb('#b5b0a6'))
                for i in range(4): j=(i+1)%4; poly([(q4[j][0],top,q4[j][1]),(q4[i][0],top,q4[i][1]),(i4[i][0],top,i4[i][1]),(i4[j][0],top,i4[j][1])],'concrete',co); poly([(i4[i][0],top-.35,i4[i][1]),(i4[j][0],top-.35,i4[j][1]),(i4[j][0],top,i4[j][1]),(i4[i][0],top,i4[i][1])],'plaster',co,190)
def inside(r,x,z):
    c=False
    for i in range(len(r)):
        (x0,z0),(x1,z1)=r[i-1],r[i]
        if (z0>z)!=(z1>z) and x<(x1-x0)*(z-z0)/(z1-z0)+x0: c=not c
    return c
def box(poly,x,z,y0,y1,hw,hd,ang,lay,tint,tl=None,tt=None):
    ca,sa=math.cos(ang),math.sin(ang); q=[(x+u*ca-v*sa,z+u*sa+v*ca) for u,v in((-hw,-hd),(hw,-hd),(hw,hd),(-hw,hd))]
    for i in range(4): a,b=q[i],q[(i+1)%4]; poly([(b[0],y0,b[1]),(a[0],y0,a[1]),(a[0],y1,a[1]),(b[0],y1,b[1])],lay,tint)
    poly([(p[0],y1,p[1]) for p in q[::-1]],tl or lay,tt or tint)
def inset(r,d):
    n=len(r); o=[]
    for i in range(n):
        a,p,b=r[i-1],r[i],r[(i+1)%n]; l0,l1=math.dist(a,p) or 1,math.dist(p,b) or 1; n0=(-(p[1]-a[1])/l0,(p[0]-a[0])/l0); n1=(-(b[1]-p[1])/l1,(b[0]-p[0])/l1); k=d/max(.35,1+n0[0]*n1[0]+n0[1]*n1[1]); o.append((p[0]+(n0[0]+n1[0])*k,p[1]+(n0[1]+n1[1])*k))
    return o
def ear(P2,H2=()):
    """ear clipping of a simple polygon with bridged holes; returns index triples into the concatenated points"""
    pts=[tuple(p) for p in P2]; idx=list(range(len(pts))); sgn=1 if ar(pts)>0 else -1
    for h in sorted(H2,key=lambda h:-max(p[0] for p in h)):
        o=len(pts); pts+= [tuple(p) for p in h]; k=max(range(len(h)),key=lambda i:h[i][0]); hp=h[k]; best=None
        for q in range(len(idx)):
            a=pts[idx[q]]; 
            if a[0]<hp[0]-1e-9: continue
            ok=True
            for w in range(len(idx)):
                b,c=pts[idx[w]],pts[idx[(w+1)%len(idx)]]
                if idx[w]==idx[q] or idx[(w+1)%len(idx)]==idx[q]: continue
                if cross(hp,a,b,c): ok=False; break
            if ok:
                d=math.dist(a,hp)
                if best is None or d<best[0]: best=(d,q)
        if best is None: continue
        q=best[1]; hh=[o+(k+i)%len(h) for i in range(len(h))]; idx=idx[:q+1]+hh+[hh[0],idx[q]]+idx[q+1:]
    T=[]; g=0
    while len(idx)>3 and g<4000:
        g+=1; done=False
        for i in range(len(idx)):
            a,b,c=idx[i-1],idx[i],idx[(i+1)%len(idx)]; A_,B_,C_=pts[a],pts[b],pts[c]; cr=((B_[0]-A_[0])*(C_[1]-A_[1])-(B_[1]-A_[1])*(C_[0]-A_[0]))*sgn
            if cr<=1e-10: 
                if abs(cr)<=1e-10: idx.pop(i); done=True; break
                continue
            if any(k not in(a,b,c) and pts[k] not in(A_,B_,C_) and ptin(pts[k],A_,B_,C_,sgn) for k in idx): continue
            T.append((a,b,c)); idx.pop(i); done=True; break
        if not done: break
    if len(idx)==3: T.append(tuple(idx))
    return pts,T,sgn
def ptin(p,a,b,c,s): f=lambda u,v:((v[0]-u[0])*(p[1]-u[1])-(v[1]-u[1])*(p[0]-u[0]))*s; return f(a,b)>=-1e-12 and f(b,c)>=-1e-12 and f(c,a)>=-1e-12
def cross(p,q,a,b): o=lambda u,v,w:(v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0]); return o(p,q,a)*o(p,q,b)<0 and o(a,b,p)*o(a,b,q)<0
def tri(a,n):
    m=len(a)
    if m==3: return [(0,1,2)]
    k=int(np.argmax(np.abs(n))); u,v=[(1,2),(2,0),(0,1)][k]; p=[(float(q[u]),float(q[v])) for q in a]; _,T,s=ear(p); return [(x,y,z) if (s>0)==(n[k]>0) else (x,z,y) for x,y,z in T]
TY=TR['y']; ST=np.zeros(len(P),bool)
for a_,b_,k_ in json.load(open('assets/track.json'))['structures']: ST[max(0,a_-4):b_+5]=True
def trim(V):
    """roof edges stay outside the barriers too"""
    if not V: return
    a=np.array([(v[0],v[2],v[1]) for v in V]); D,i=tree.query(a[:,:2]); d=((a[:,:2]-P[i])*NR[i]).sum(1); lim=np.where(d<0,bl[i],br[i])+.22; h=a[:,2]-TY[i]; m=(D<16)&(np.abs(d)<lim)&(h>-1.2)&(h<6)&~ST[i]
    for k in np.where(m)[0]: s=(lim[k]-abs(d[k]))*(1 if d[k]>0 else -1); V[k]=(V[k][0]+NR[i[k]][0]*s,V[k][1],V[k][2]+NR[i[k]][1]*s)+tuple(V[k][3:])
def flat(V,F,rings,y,layer,tint,down=False):
    pts,T,s=ear(rings[0],rings[1:]); o=len(V); ny=-1 if down else 1
    for p in pts: V.append((p[0],y,p[1],0,ny,0,layer,*tint,150 if down else 255))
    for a,b,c in T: F.append((o+a,o+c,o+b) if (s>0)!=down else (o+a,o+b,o+c))
IDR=HER=None
def NB(x,z,me,he):
    """does another building at least as tall stand at this point?"""
    j,i=int((x-X0)/C),int((z-Z0)/C)
    if not(0<=i<NI and 0<=j<NJ): return False
    k=IDR[i,j]; return k>0 and IDS[k-1]!=me and HER[k-1]>he-1.2
def init(ids,her): 
    global IDR,HER,IDS; IDR=np.load('data/idraster.npy',mmap_mode='r'); HER=her; IDS=ids
if __name__=='__main__':
    pass
    import time; t0=time.time(); LM={e['id'] for e in json.load(open('data/landmarks.json'))}|set(json.load(open('data/replaces.json'))); B=[]
    for b in bld.load():
        c=b['o'][0].mean(0)
        if b['id'] in LM or not(-2040<c[0]<2550 and -2550<c[1]<2040) or b['t'].get('layer','0').startswith('-') or b['t'].get('location')=='underground' or b['id']==1382400012: continue
        B.append(b)
    # raster of building ids and a first height estimate, to find shared walls
    im=Image.new('I',(9000,9000)); d=ImageDraw.Draw(im); her=np.zeros(len(B)); ids=[b['id'] for b in B]
    for k,b in enumerate(B):
        for r in b['o']: d.polygon([((x-X0)/C,(z-Z0)/C) for x,z in r],fill=k+1)
        for r in b['h']: d.polygon([((x-X0)/C,(z-Z0)/C) for x,z in r],fill=0)
    I=np.asarray(im).astype(np.int32).copy(); np.save('data/idraster.npy',I)
    for b in bld.load(): # the same raster with the landmarks: everything solid, for placing cars, cameras and echoes
        if b['id'] in LM: [d.polygon([((x-X0)/C,(z-Z0)/C) for x,z in r],fill=1) for r in b['o']]
    np.save('data/solidraster.npy',(np.asarray(im)>0).astype(np.uint8)); m=I>0; s=np.asarray(dsm)[m]/100.-Y0; o=np.argsort(I[m],kind='stable'); kk=I[m][o]; ss=s[o]; cut=np.searchsorted(kk,np.arange(1,len(B)+2)); her=np.array([np.percentile(ss[cut[k]:cut[k+1]],35) if cut[k+1]-cut[k]>3 else -99 for k in range(len(B))])
    print('prepared',len(B),'buildings',round(time.time()-t0,1),'s')
    with Pool(5,init,(ids,her)) as pool: R=pool.map(one,B,chunksize=40)
    er=[r for r in R if isinstance(r,tuple)]; print('errors',len(er),er[:5]); R=[r for r in R if isinstance(r,dict)]; import pickle; pickle.dump(R,open('data/city.pkl','wb')); init(ids,her)
    write(R,I,ids,her,'assets',t0)
def write(R,I,ids,her,out_,t0):
    # ---- walls: hide shared ones, find the height below which a neighbour covers the wall
    import time; stats={}; W=[]; 
    for q in R:
        for w in q['walls']:
            ax,az,bx,bz,y0,y1,ref,ya,ua,st,seed,tint,g,nx,nz,near,ri,L,typ,bid=w; cov=0; hh=[]
            for u in(.12,.37,.63,.88):
                x,z=ax+(bx-ax)*u+nx*.55,az+(bz-az)*u+nz*.55; j,i=int((x-X0)/C),int((z-Z0)/C)
                if 0<=i<NI and 0<=j<NJ and I[i,j]>0 and ids[I[i,j]-1]!=bid: cov+=1; hh.append(her[I[i,j]-1])
            blind=-99.
            if cov>=3: blind=float(np.median(hh)); 
            if cov==4 and blind>ya+.3: continue
            W.append((ax,az,bx,bz,y0,y1,ref,ya,g,blind if cov>=2 else -99.,ua,st,seed,tint,near,typ,L)); stats[st]=stats.get(st,0)+1
    key=lambda x,z:(int((x+2048)//256),int((z+2560)//256)); ch={}
    for w in W: ch.setdefault(key((w[0]+w[2])/2,(w[1]+w[3])/2),[[],[],[]])[0].append(w)
    for q in R:
        if q['V']: v=q['V'][0]; c=ch.setdefault(key(v[0],v[2]),[[],[],[]]); o=len(c[1]); c[1].extend(q['V']); c[2].extend([(a+o,b+o,c_+o) for a,b,c_ in q['F']])
    buf=bytearray(); meta=[]
    for (i,j),(w,v,f) in sorted(ch.items()):
        o0=len(buf); 
        for q in w: buf+=np.array([*q[:10]],'<f4').tobytes()+bytes([int(q[10]*255),q[11],q[12],(1 if q[14] else 0)|(2 if q[15]=='hip' else 0)|(4 if q[15]=='unit' else 0)])+bytes(srgb(hexrgb(q[13]))+[255])
        o1=len(buf); v=np.array(v,float).reshape(-1,11); buf+=v[:,:3].astype('<f4').tobytes(); buf+=np.c_[np.round(v[:,3:6]*127).astype(np.int8).view(np.uint8),v[:,6].astype(np.uint8)].tobytes(); buf+=v[:,7:11].astype(np.uint8).tobytes(); o2=len(buf); f=np.array(f,int).reshape(-1,3); buf+=f.astype('<u4').tobytes()
        ys=[q[4] for q in w]+[q[7] for q in w]+(v[:,1].tolist() if len(v) else []); meta.append([i,j,len(w),o0,len(v),o1,len(f)*3,o2,round(min(ys),1),round(max(ys),1)])
    open(out_+'/city.bin','wb').write(buf); json.dump(dict(stride=48,chunks=meta),open(out_+'/city.json','w')); print('buildings',len(R),'walls',len(W),'styles',stats,'roof tris',sum(m[6]//3 for m in meta),'chunks',len(meta),'MB',round(len(buf)/1e6,1),'time',round(time.time()-t0,1),'s')
    import subprocess; subprocess.run(['node','tools/fix_double_walls.mjs',out_],check=True) # double walls flicker, open roofs need posts
