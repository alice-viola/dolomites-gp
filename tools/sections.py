import numpy as np, json, sys
sys.path.insert(0,'tools')
from lap3 import W,ND
from collections import Counter
d=np.load('data/centerline.npz'); p=d['p']; t=d['t']; n=len(p)
best=np.full(n,9e9); nm=np.full(n,'',dtype=object); sf=np.full(n,'',dtype=object)
for i,e in W.items():
    T=e['tags']
    if T['highway'] in('footway','cycleway','path','steps','service','track','construction','proposed') or not T.get('name'): continue
    P=np.array([ND[k] for k in e['nodes']])
    for a,b in zip(P,P[1:]):
        lo=np.minimum(a,b)-14; hi=np.maximum(a,b)+14; k=np.where((p>lo).all(1)&(p<hi).all(1))[0]
        if not len(k): continue
        ab=b-a; L=np.hypot(*ab); 
        if L<.1: continue
        u=np.clip(((p[k]-a)@ab)/L**2,0,1); D=np.hypot(*(p[k]-a-u[:,None]*ab).T)+9*(1-np.abs(t[k]@(ab/L))); m=D<best[k]; best[k[m]]=D[m]; nm[k[m]]=T['name']; sf[k[m]]=T.get('surface','asphalt')
# majority filter
out=[]
for s in range(n):
    c=Counter(nm[(np.arange(s-18,s+19))%n]); out.append(c.most_common(1)[0][0])
sec=[];
for s,a in enumerate(out):
    if not sec or sec[-1][2]!=a: sec.append([s,s,a])
    sec[-1][1]=s
sec=[x for x in sec if x[1]-x[0]>25]
w=d['fl']+d['fr']
for a,b,c in sec: print(a,b,c,'| surface',Counter(sf[a:b+1]).most_common(2),'| free width min/med',w[a:b+1].min(),np.median(w[a:b+1]))
json.dump(sec,open('raw/sections.json','w'))
