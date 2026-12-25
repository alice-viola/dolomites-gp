import json, sys, math, numpy as np
sys.path.insert(0,'tools')
from lap import *
import geo
def ban(names): return {i for i,t in W.items() if t.get('name') in names}
jB=[n for n in full if any(W[q[3]].get('name')=='Via Rodolfo Belenzani' for q in adj[n])][-1]
r2=near(-687,-997,['Via Roma'])
tv=[n for n in full if any(W[q[3]].get('name')=='Via Torre Verde' for q in adj[n])]
a=dij(jB,r2)
# where Via Andrea Pozzo meets Via Torre Vanga
b=dij(r2,tv[3],ban=ban(['Via Vittorio Alfieri','Via Giannantonio Manci','Via Rodolfo Belenzani','Via San Pietro']))
iB=full.index(jB); iT=full.index(tv[3])
path=full[:iB]+a[:-1]+b[:-1]+full[iT:]
e=path[-1]; s=path[0]
c=dij(e,s,ban=ban(['Via Andrea Pozzo','Via delle Orfane','Via Rodolfo Belenzani','Via Roma']),pen=lambda i:1)
print('roma'); desc(a); desc(b); print('closing'); desc(c)
lap=path[:-1]+c[:-1]
# remove spikes
ch=True
while ch:
    ch=False
    for i in range(len(lap)):
        if lap[i-1]==lap[(i+1)%len(lap)]:
            for k in sorted({i,(i+1)%len(lap)},reverse=True): del lap[k]
            ch=True;break
ll={}
for w in d:
    if w['type']=='way' and 'geometry' in w and 'nodes' in w:
        for n,p in zip(w['nodes'],w['geometry']): ll[n]=(p['lat'],p['lon'])
P=np.array([ll[n] for n in lap]); X,Z=geo.ll2xz(P[:,0],P[:,1])
print('lap length',np.hypot(np.diff(np.r_[X,X[0]]),np.diff(np.r_[Z,Z[0]])).sum(),'bbox',X.min(),X.max(),Z.min(),Z.max())
from collections import Counter
rep=[n for n,k in Counter(lap).items() if k>1]; print('nodes visited twice',len(rep),[ (round(float(geo.ll2xz(*ll[n])[0])),round(float(geo.ll2xz(*ll[n])[1]))) for n in rep])
# per-vertex road attributes
wid=[min((q for q in adj[a_] if q[0]==b_),key=lambda q:q[1])[3] for a_,b_ in zip(lap,lap[1:]+lap[:1])]
json.dump({'x':X.tolist(),'z':Z.tolist(),'way':[int(i) for i in wid],'node':[int(n) for n in lap]},open('raw/lap.json','w'))
