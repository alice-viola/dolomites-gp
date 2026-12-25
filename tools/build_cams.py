# Trackside TV cameras -> assets/cams.json [[s_from, x, y, z], ...] (the camera is live from s_from until the next one starts)
# 1 candidates beside the lap that see it past buildings and tree crowns  2 the real scene is drawn from each (cams_vis.js, server running):
#   how much of the car is visible with spectators, banners, walls and fences in place  3 best sequence of shots over the whole lap
import json, os, subprocess, sys, numpy as np
from scipy import ndimage as nd
T=np.load('data/track.npz'); p,nr,y,cf,bl,br=[T[k] for k in('p','nr','y','cf','bl','br')]; n=len(p)
# 3 every 10 m one live camera; a cut costs as much as 45 m of clear view, 10 m of hidden car as much as 25 m; three laps in a row, the middle one counts
def choose(cand,vis,OFF):
    G=np.arange(0,n,10); L=len(G); V=np.zeros((len(cand),L),np.float32); vis=np.array(vis,np.float32)/99
    for i,c in enumerate(cand):
        o=(G-c[0]+n/2)%n-n/2; q=np.interp(o,OFF,vis[i],left=0,right=0); d=np.hypot(p[G%n,0]-c[1],p[G%n,1]-c[3]); V[i]=np.clip((q-.45)/.45,0,1)*np.interp(d,[4,9,120,170],[.55,1,1,.7])*(1.-.012*max(0,c[2]-y[c[0]]-3))-1.5*(q<.25)
    A=np.tile(V,(1,3)); sc=A[:,0].copy(); back=np.zeros(A.shape,np.int32); own=np.arange(len(cand))
    for g in range(1,3*L): m=int(sc.argmax()); cut=sc[m]-4.5; k=sc>=cut; back[:,g]=np.where(k,own,m); sc=np.where(k,sc,cut)+A[:,g]
    i=int(sc.argmax()); path=[i]
    for g in range(3*L-1,0,-1): i=int(back[i,g]); path.append(i)
    path=path[::-1][L:2*L]; out=[]
    for g,i in zip(G,path):
        if not out or out[-1][4]!=i: out.append([int(g)]+cand[i][1:]+[i])
    return G,V,path,out
def finish(D):
    cand,vis,OFF=D["cand"],D["vis"],D["off"]; G,V,path,out=choose(cand,vis,OFF)
    seen=np.array([V[i,g] for g,i in enumerate(path)]); json.dump([o[:4] for o in out],open('assets/cams.json','w')); L=np.diff([o[0] for o in out]+[n+(out[0][0] if out[0][4]!=out[-1][4] else out[1][0])])
    gaps=[int(G[g]) for g in range(len(G)) if seen[g]<.2]; print('cameras',len(out),'shot length min/median/max',L.min(),int(np.median(L)),L.max(),'car clearly visible',round(float((seen>.5).mean()*100)),'% of the lap; hidden at',gaps)
if '--pick' in sys.argv: finish(json.load(open('data/cams_vis.json'))); sys.exit() # only step 3, 2 s
dsm=np.load('raw/dsmf.npy').astype(np.float32)/100-190; B=np.load('data/solidraster.npy')>0; Bd=nd.binary_dilation(B,iterations=2); st=np.zeros(n,np.uint8)
for a,b,k in json.load(open('assets/track.json'))['structures']: st[a:b+1]=1 if k=='bridge' else 2
import numba as nb
R=np.frombuffer(open('assets/trees.bin','rb').read(),dtype=np.dtype([('p','<f4',3),('h','u1'),('r','u1'),('t','u1'),('s','u1')])); top=np.full((9000,9000),-999.,np.float32); base=np.full((9000,9000),9999.,np.float32)
@nb.njit
def crowns(P,h,r,top,base):
    for i in range(len(P)):
        x=(P[i,0]+2000)*2; z=(P[i,2]+2500)*2; R=r[i]*2+1.2
        for b in range(max(0,int(z-R)),min(8999,int(z+R)+1)):
            for a in range(max(0,int(x-R)),min(8999,int(x+R)+1)):
                if (a-x)**2+(b-z)**2<R*R: top[b,a]=max(top[b,a],P[i,1]+h[i]); base[b,a]=min(base[b,a],P[i,1]+h[i]*.22)
crowns(R['p'].astype(np.float64),R['h']/6.,R['r']/20.,top,base)
S=lambda a,x,z: a[np.clip(((z+2500)*2).astype(int),0,8999),np.clip(((x+2000)*2).astype(int),0,8999)]
GS=nd.maximum_filter(np.load('data/ground_s.npy').astype(np.float32),3); gnd=lambda q: float(GS[int(np.clip(round(q[1]+2560),0,4608)),int(np.clip(round(q[0]+2048),0,4608))])
ppl=np.array([[a[0],a[1],a[2]] for a in json.load(open('assets/street.json'))['people']]); cars=np.array([[a[0],a[2]] for a in json.load(open('assets/street.json'))['cars']]); from scipy.spatial import cKDTree
pt,ct=cKDTree(ppl[:,[0,2]]),cKDTree(cars); u=np.linspace(.06,.97,40)[None,:]; OFF=[-160,-125,-95,-70,-50,-34,-20,-8,6,20,36,55,80]; cand=[]
for c in range(0,n,60):
    r=[]
    for sd in(-1,1):
        b=bl[c] if sd<0 else br[c]
        for e in(1.0,2.4,4.2,6.5):
            q=p[c]+nr[c]*sd*(b+e)
            if S(Bd,q[:1],q[1:])[0] or st[c]==2 or (st[c]==1 and e>1.5): continue
            g=max(gnd(q),y[c]) if st[c]==0 else y[c]
            if g>y[c]+9: continue
            for h in(2.2,3.4,5.0,7.0):
                if h<3 and (pt.query(q)[0]<1.6 or ct.query(q)[0]<2.6): continue
                Y=g+h; k=(c+np.arange(-160,161,8))%n; X=q[0]+(p[k,0]-q[0])[:,None]*u; Z=q[1]+(p[k,1]-q[1])[:,None]*u; H=Y+(y[k]+.7-Y)[:,None]*u; tr=(S(top,X,Z)>H-.3)&(S(base,X,Z)<H+.5); near=u[0]<.22; clear=((S(Bd,X,Z)==0)|(S(dsm,X,Z)<H+.35)).all(1)&~tr[:,near].any(1)&(tr.sum(1)<3)&(st[k]!=2); run=int(clear.sum())
                if run>=5: r.append((run-.35*h,c,q[0],Y,q[1],sd,h))
    w=[]
    for sd in(-1,1): # on the wall or a lamp post, just inside the barrier: always free, the only choice in narrow streets and tunnels
        q=p[c]+nr[c]*sd*((bl[c] if sd<0 else br[c])-.15)
        for h in((2.8,) if st[c]==2 else(3.3,5.0,6.8)):
            Y=y[c]+h; k=(c+np.arange(-160,161,8))%n; X=q[0]+(p[k,0]-q[0])[:,None]*u; Z=q[1]+(p[k,1]-q[1])[:,None]*u; H=Y+(y[k]+.7-Y)[:,None]*u; w.append((int(((S(B,X,Z)==0)|(S(dsm,X,Z)<H+.35)).all(1).sum()) if st[c]!=2 else 20,c,q[0],Y,q[1],sd,h))
    w.sort(reverse=True); r.sort(reverse=True); pick=[]
    for a in r: # the best few, not all from the same side and height
        if len(pick)<4 and sum(b[5]==a[5] for b in pick)<3 and not any(b[5]==a[5] and b[6]==a[6] for b in pick): pick.append(a)
    pick+=[a for a in w if a[0]>=3][:2]; cand+=[[int(a[1]),round(float(a[2]),2),round(float(a[3]),2),round(float(a[4]),2)] for a in pick]
print('candidates',len(cand),flush=True); js=lambda f: ' '.join(l for l in open(f).read().split('\n') if not l.startswith('//')); N=3; part=[cand[i::N] for i in range(N)]
run=[subprocess.Popen(['node','tools/shot.mjs','http://localhost:8791/?manual=1&nohud=1&weather=0','--size','640x360','--dpr','1','--timeout','170','--wait','window.ready','eval:'+js('tools/cams_vis.js')+" game.cams.set('chase'); game.frame(1/60); 1",f'eval:camVis({json.dumps(q)},{OFF})'],stdout=subprocess.PIPE,text=True) for q in part]
vis=[None]*len(cand)
for i,r in enumerate(run):
    o=[l for l in r.communicate()[0].split('\n') if l.startswith('[[')]; assert o,'no answer from the browser'
    for j,v in enumerate(json.loads(o[0])): vis[i+j*N]=v
json.dump(dict(cand=cand,vis=vis,off=OFF),open('data/cams_vis.json','w'))
finish(dict(cand=cand,vis=vis,off=OFF))
