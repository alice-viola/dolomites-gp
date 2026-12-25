# Parked cars, spectators, grandstands, flags, road signs, banner runs -> assets/street.json (positions checked against buildings, trees, lamps, slopes)
import json, sys, numpy as np; sys.path.insert(0,'tools'); from scipy.spatial import cKDTree; from scipy import ndimage as nd; import utm
T=np.load('data/track.npz'); p,nr,t,wl,wr,bl,br,y,cf=[T[k] for k in('p','nr','t','wl','wr','bl','br','y','cf')]; n=len(p); G=np.load('data/ground_s.npy'); C=np.load('data/class.npy'); B=np.load('data/solidraster.npy')>0; meta=json.load(open('assets/track.json')); P=json.load(open('assets/props.json')); L=json.load(open('assets/line.json')); lm=json.load(open('data/landmarks.json'))
WT=np.load('data/water.npy')>0; wet=lambda x,z: WT[np.clip(np.floor(np.atleast_1d(z)+2560).astype(int),0,4607),np.clip(np.floor(np.atleast_1d(x)+2048).astype(int),0,4607)].any()
rng=np.random.default_rng(5); kind=np.zeros(n,int)
for a,b,k in meta['structures']: kind[max(0,a-3):b+4]=1 if k=='bridge' else 2
g=lambda x,z: nd.map_coordinates(G,[np.atleast_1d(z)+2560,np.atleast_1d(x)+2048],order=1,mode='nearest'); cl=lambda x,z: C[np.clip(np.floor(np.atleast_1d(z)+2560).astype(int),0,4607),np.clip(np.floor(np.atleast_1d(x)+2048).astype(int),0,4607)]
Bd=nd.distance_transform_edt(~B[::1,::1][1000:8000,1000:8000]).astype(np.float32)*.5 # metres to the next building
def bd(x,z): 
    a=np.clip(((np.atleast_1d(z)+2500)*2).astype(int)-1000,0,6999); b=np.clip(((np.atleast_1d(x)+2000)*2).astype(int)-1000,0,6999); return Bd[a,b]
tr=np.frombuffer(open('assets/trees.bin','rb').read(),dtype=np.dtype([('p','<f4',3),('h','u1'),('r','u1'),('t','u1'),('s','u1')])); tk=cKDTree(tr['p'][:,[0,2]]); lk=cKDTree(np.array([[q[0],q[2]] for k in('lamps','signals','benches','bins','cabinets') for q in P[k]])); track=cKDTree(p)
def tdist(x,z): # distance to barrier, >0 = outside the circuit
    D,i=track.query(np.c_[x,z]); d=((np.c_[x,z]-p[i])*nr[i]).sum(1); return np.where(D>40,D-10,np.abs(d)-np.where(d<0,bl[i],br[i])),i
def free(x,z,yaw,hl,hw,paved=True,slope=.5,tree=1.1):
    s,c=np.sin(yaw),np.cos(yaw); X=np.array([x+s*a+c*b for a in(-hl,0,hl) for b in(-hw,0,hw)]); Z=np.array([z-c*a+s*b for a in(-hl,0,hl) for b in(-hw,0,hw)]); h=g(X,Z); k=cl(X,Z)
    return not wet(X,Z) and bd(X,Z).min()>.35 and (not paved or np.isin(k,[0,1,2,5,6]).all()) and h.max()-h.min()<slope and tk.query([x,z])[0]>tree and lk.query([x,z])[0]>.9 and tdist(X,Z)[0].min()>.32, h
cars=[]; used=[]
def put(x,z,yaw,hl=2.25,hw=.92):
    ok,h=free(x,z,yaw,hl+.15,hw+.1)
    if not ok or (used and np.hypot(np.array(used)[:,0]-x,np.array(used)[:,1]-z).min()<4.9): return False
    s,c=np.sin(yaw),np.cos(yaw); f,b_=g(x+s*1.3,z-c*1.3)[0],g(x-s*1.3,z+c*1.3)[0]; l,r=g(x-c*.8,z-s*.8)[0],g(x+c*.8,z+s*.8)[0]; ty=int(rng.choice(5,p=[.40,.27,.16,.12,.05])); used.append((x,z)); cars.append([round(float(x),2),round(float((f+b_)/2),2),round(float(z),2),round(float(yaw%(2*np.pi)),3),round(float(np.arctan2(f-b_,2.6)),3),round(float(np.arctan2(l-r,1.6)),3),ty,int(rng.integers(0,4096))]); return True
# beside the circuit
for sd in(-1,1):
    i=8
    while i<n-8:
        b=bl[i] if sd<0 else br[i]; q=p[i]+nr[i]*sd*(b+1.62); yaw=np.arctan2(t[i][0],-t[i][1])+(np.pi if (sd<0)!=(rng.random()<.12) else 0)
        if kind[i]==0 and abs(g(*q)[0]-(y[i]+cf[i]*sd*b))<1.4 and rng.random()<.72 and put(q[0],q[1],yaw+rng.normal(0,.015)): i+=int(rng.uniform(5.2,7.4))
        else: i+=2
near=len(cars)
# side streets
R=json.load(open('raw/roads.json')); els=R['elements']; nodes={e['id']:e for e in els if e['type']=='node'}; W=dict(primary=8.5,secondary=8,tertiary=7,unclassified=6,residential=6,living_street=5.5,service=4.2)
for e in els:
    k=e.get('tags',{}).get('highway'); 
    if e['type']!='way' or k not in W or e['tags'].get('tunnel') or e['tags'].get('bridge'): continue
    pts=e.get('geometry') or [nodes[i] for i in e['nodes'] if i in nodes]
    if len(pts)<2: continue
    E,N=utm.ll2utm(np.array([q['lat'] for q in pts]),np.array([q['lon'] for q in pts]))[:2]; X=np.c_[E-664500,-(N-5102500)]
    if track.query(X)[0].min()>85: continue
    for a,b in zip(X[:-1],X[1:]):
        l=np.hypot(*(b-a)); 
        if l<9: continue
        d=(b-a)/l; yaw=np.arctan2(d[0],-d[1]); 
        for sd in(-1,1):
            u=5+rng.uniform(0,3)
            while u<l-5:
                q=a+d*u+np.array([-d[1],d[0]])*sd*(W[k]/2-.35)
                if track.query(q)[0]<78 and rng.random()<.5 and put(q[0],q[1],yaw+(np.pi if sd<0 else 0)): u+=rng.uniform(5.3,7)
                else: u+=3
# free depth behind the barrier: stands and crowds
fd=np.zeros((2,n))
for j,sd in enumerate((-1,1)):
    b=bl if sd<0 else br; e=np.arange(.5,14,.5); X=p[:,0][:,None]+nr[:,0][:,None]*sd*(b[:,None]+e); Z=p[:,1][:,None]+nr[:,1][:,None]*sd*(b[:,None]+e); h=g(X.ravel(),Z.ravel()).reshape(X.shape); y0=(y+cf*sd*b)[:,None]; ok=(bd(X.ravel(),Z.ravel()).reshape(X.shape)>.4)&(np.abs(h-y0)<.25+.22*e); D,ii=track.query(np.c_[X.ravel(),Z.ravel()]); dd=np.abs(((np.c_[X.ravel(),Z.ravel()]-p[ii])*nr[ii]).sum(1))-np.where(((np.c_[X.ravel(),Z.ravel()]-p[ii])*nr[ii]).sum(1)<0,bl[ii],br[ii]); ok&=(dd>.3).reshape(X.shape)|(D.reshape(X.shape)>25); fd[j]=np.where(ok.all(1),14,np.argmin(ok,1)*.5)*(kind==0)
np.save('data/freedepth.npy',fd)
stands=[]; cand=[]
for j in(0,1):
    m=nd.minimum_filter1d(fd[j],27,mode='wrap')
    for i in range(0,n,3):
        if m[i]>=8.5:
            q=p[i]+nr[i]*(-1 if j==0 else 1)*((bl if j==0 else br)[i]+5); trees=len(tk.query_ball_point(q,9)); curv=min((abs((i-c[1]+n/2)%n-n/2) for c in L['corners'])); cand.append((trees*3+curv*.05-(12 if i<440 or i>12650 else 0)+rng.random(),i,j,trees,round(curv)))
for c in sorted(cand):
    if c[2]==0 and abs(c[1]-35)<20: continue  # the Neptune fountain stands there
    if all(abs((c[1]-s[0]+n/2)%n-n/2)>330 for s in stands) and len(stands)<9 and c[3]<=1: stands.append([c[1],c[2]])
near_st=lambda i,j,r=17: any(s[1]==j and abs((i-s[0]+n/2)%n-n/2)<r for s in stands)
cars=[c for c in cars if not any(np.hypot(c[0]-(p[s][0]+nr[s][0]*(-1 if j==0 else 1)*((bl if j==0 else br)[s]+4.5)),c[2]-(p[s][1]+nr[s][1]*(-1 if j==0 else 1)*((bl if j==0 else br)[s]+4.5)))<16 for s,j in stands)]
ck=cKDTree(np.array([[c[0],c[2]] for c in cars])); Z=[(4,430,1.),(560,700,.5),(860,1235,.8),(1262,1330,.6),(2820,2890,.6),(4300,4700,.6),(5850,5960,.35),(7560,7760,.5),(9150,9420,.8),(10380,10700,.5),(11800,11978,.7),(12690,12795,.9),(12870,13520,1.)]; ppl=[]
for i in range(0,n):
    w=max([k for a,b,k in Z if a<=i<b] or [.045 if (i//37*7919)%5==0 else 0]); 
    if not w or kind[i]: continue
    for j,sd in enumerate((-1,1)):
        if near_st(i,j): continue
        for row in range(3 if w>.4 else 2):
            e=.55+row*.72+rng.uniform(-.12,.12)
            if fd[j][i]<e+.35 or rng.random()>w*(.62,.42,.28)[row]: continue
            u=rng.uniform(-.4,.4); b=(bl if sd<0 else br)[i]; q=p[i]+t[i]*u+nr[i]*sd*(b+e); 
            if ck.query(q)[0]<2.1 or tk.query(q)[0]<.6 or lk.query(q)[0]<.45: continue
            yaw=np.arctan2(-nr[i][0]*sd,nr[i][1]*sd)+rng.normal(0,.35); ppl.append([round(float(q[0]),2),round(float(g(*q)[0]),2),round(float(q[1]),2),round(float(yaw%(2*np.pi)),2),int(rng.integers(0,65536)),i])
ppl=[q for q in ppl if np.hypot(q[0]+431.7,q[2]+1238.2)>5.4]  # nobody inside the Neptune fountain's steps
signs=[]; i=430
while i<n-300:
    for k in range(0,60,3):
        q=i+k; 
        if kind[q]==0 and fd[1][q]>.9: signs.append([q,1,int(rng.choice([50,50,30])) if 4000>q or q>4300 else 30]); break
    i+=int(rng.uniform(420,640))
flags=[[i,j] for i in list(range(8,430,14))+list(range(12880,13510,16))+list(range(870,1230,18)) for j in(0,1) if fd[j][i]>1.1 and kind[i]==0]
# banners: outside of the corners and along the fast parts
ads=[]; 
for a,m,b,sg,kmh in L['corners']:
    j=0 if sg>0 else 1; s0=m-6; s1=min(m+44,b+22); 
    if kmh<235 and not kind[max(0,s0):s1].any(): ads.append([int(s0),int(s1),j])
for a in range(1500,n-600,430):
    j=(a//430)%2; 
    if not kind[a:a+36].any() and all(abs(a-q[0])>90 for q in ads): ads.append([a,a+36,j])
out=dict(cars=cars,people=ppl,stands=[[int(a),int(b)] for a,b in stands],signs=signs,flags=flags,ads=ads); json.dump(out,open('assets/street.json','w'),separators=(',',':')); import os
print({k:len(v) for k,v in out.items()},'cars beside track',near,'KB',os.path.getsize('assets/street.json')//1024,'stands',stands)
print('now run: node tools/build_poles.mjs, then node tools/place_stands.mjs (moves the stands off the road)')
