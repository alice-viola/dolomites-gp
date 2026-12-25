# Full closed lap: drawn route (forced through the numbered markers) + return over the bridge to Piazza Duomo.
import json, sys, math, heapq, numpy as np
sys.path.insert(0,'tools')
from route import *
full=json.load(open('raw/matched.json'))
def dij(src,dst,ban=(),pen=None):
    dist={src:0};prev={};pq=[(0,src)]
    while pq:
        c,u=heapq.heappop(pq)
        if u==dst: break
        if c>dist[u]: continue
        for v,L,w,i in adj[u]:
            if i in ban: continue
            nc=c+L*w*(pen(i) if pen else 1)
            if nc<dist.get(v,1e18): dist[v]=nc;prev[v]=u;heapq.heappush(pq,(nc,v))
    p=[dst]
    while p[-1]!=src: p.append(prev[p[-1]])
    return p[::-1]
def near(x,z,names=None):
    best=None
    for w in W:
        pass
    c=[(math.dist(nodes[n],(x,z)),n) for n in adj if (names is None or any(W[q[3]].get('name') in names for q in adj[n]))]
    return min(c)[1]
def desc(path):
    last=None;acc=0
    for a,b in zip(path,path[1:]):
        w=min((q for q in adj[a] if q[0]==b),key=lambda q:q[1]); t=W[w[3]]; nm=(t.get('highway'),t.get('name'),t.get('lanes'),t.get('surface'),t.get('bridge'),t.get('tunnel'))
        if nm!=last: print('  ',round(acc),nm,w[3]); last=nm
        acc+=math.dist(nodes[a],nodes[b])
    print('   end',round(acc)); return acc
if __name__=='__main__':
    # 1) north end of Belenzani -> Via Roma -> Via Andrea Pozzo -> Torre Verde
    jB=[n for n in full if any(W[q[3]].get('name')=='Via Rodolfo Belenzani' for q in adj[n])][-1]
    r2=near(-687,-997,['Via Roma']); r3=near(-705,-1058,['Via Andrea Pozzo','Via Torre Vanga'])
    tv=[n for n in full if any(W[q[3]].get('name')=='Via Torre Verde' for q in adj[n])]
    print('Roma leg'); a=dij(jB,r2); desc(a); b=dij(r2,r3); desc(b); c=dij(r3,tv[3]); desc(c)
    # 2) closing leg
    print('closing'); e=full[-1]; s=full[0]; d2=dij(e,s); desc(d2)
