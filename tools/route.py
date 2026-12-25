# Snap the dashed line of the route image onto the OSM road graph and close the loop.
import json, math, heapq, numpy as np
d=json.load(open('raw/roads.json'))['elements']; G=json.load(open('raw/georef.json'))
def merc(lat,lon): return (lon+180)/360, (1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
def px2ll(x,y):
    mx=(x-G['tx'])/G['s']; my=(y-G['ty'])/G['s']; return math.degrees(math.atan(math.sinh(math.pi*(1-2*my)))), mx*360-180
LAT0,LON0=46.0605,11.1290
MX=111320.0*math.cos(math.radians(LAT0)); MZ=111180.0
def ll2xz(lat,lon): return (lon-LON0)*MX, -(lat-LAT0)*MZ
DRIVE={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','service','living_street','pedestrian','track','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
SOFT={'footway','path','cycleway','steps'}
nodes={};adj={}
for e in d:
    if e['type']!='way' or 'geometry' not in e: continue
    t=e.get('tags',{}); h=t.get('highway')
    if h not in DRIVE and h not in SOFT: continue
    w={'steps':8,'footway':3.5,'path':3.5,'cycleway':2.2,'service':1.25,'track':1.6}.get(h,1.0)
    ns=e['nodes']; g=e['geometry']
    for n,p in zip(ns,g): nodes[n]=ll2xz(p['lat'],p['lon'])
    for a,b in zip(ns,ns[1:]):
        L=math.dist(nodes[a],nodes[b]); adj.setdefault(a,[]).append((b,L,w,e['id'])); adj.setdefault(b,[]).append((a,L,w,e['id']))
W={e['id']:e.get('tags',{}) for e in d if e['type']=='way'}
ids=np.array(list(adj)); XY=np.array([nodes[i] for i in ids])
print('nodes',len(ids))
if __name__=='__main__':
    # ordered dash centres following the route, including numbered waypoints hidden under their badges
    seq=[(430,252),(403.1,215.2),(397.3,176.5),(396,140),(399.2,121.1),(436.8,108.6),(470.8,87.1),(501.9,62.3),(519,40),(561.4,35.9),(571,68.5),(590,108),(613.3,135.2),(645.8,148.2),(661.1,185.1),(674.8,222.3),(696.1,255.6),(726.1,281.6),(760.4,301.6),(798.4,306.8),(825.5,332.5),(858.2,338.3),(881,334),(910.1,325.3),(931.1,297.3),(960.7,285.6),(960.2,259.7),(989,263),(1024.5,262.1),(1058.7,277.5),(1062.7,317.4),(1070.1,356.5),(1107.6,372.6),(1146.2,382.5),(1186.9,392.6),(1216,394),(1230.1,382.7),(1252.5,354.6),(1279,322.1),(1315.3,311.1),(1341.1,342.9),(1343.7,383.4),(1341.3,422.8),(1387,432),(1407.4,474.8),(1415.2,515.5),(1418.5,556.6),(1416.1,598.8),(1413.9,640.7),(1409.7,682.2),(1395.6,721.3),(1379.4,760),(1368.4,800.5),(1363.9,841.7),(1358.8,883.1),(1353.5,924.2),(1339.9,963.1),(1311.6,993.6),(1280.9,1021.9),(1250.4,1050.2),(1220.6,1079.2),(1202.2,1115.7),(1187,1153.6),(1174.8,1192.3),(1156.1,1228),(1128.7,1258.4),(1114.8,1296.2),(1097.9,1332.5),(1082.1,1369.8),(1075.3,1409.3),(1063.2,1437.5),(1042,1445),(1031,1403),(1027.5,1363.2),(1000.6,1332.8),(985.8,1295.7),(963.8,1262.4),(955.2,1222.2),(934.6,1186.3),(911.2,1151.6),(886.8,1126.3),(890,1086.5),(885.8,1046.4),(884.9,999.1),(872,973),(877.5,924),(850.8,906.5),(814.3,900.6),(797.3,864.6),(768,837.9),(738.2,814.2),(714.2,792),(683.3,765.8),(654.3,741),(623.8,712.4),(597.1,688.3),(576.4,661.3),(559,644),(522.4,672.3),(490,689.4),(452.2,702.6),(414.2,712.2),(376.4,723.4),(338.3,734.4),(304.3,743.9),(272.4,751.6),(233,758.1),(193.2,764.4),(156,772.4),(110,782),(99.1,737),(101.1,697.7),(101.8,658.3),(91,627.7),(93,588),(95,548.2),(100.2,508.9),(107.5,469.3),(114.4,429.3),(123.5,390.4),(137.1,352.3),(150.5,314.8),(164.1,277),(176.7,239),(188.2,201.7),(204.9,167.1),(223,146),(184.9,124.6),(152.7,117.1),(121.1,118),(86.7,126.9),(93,100)]
    P=np.array([ll2xz(*px2ll(*p)) for p in seq])
    print('polyline length',np.hypot(*np.diff(P,axis=0).T).sum())
    print('gap end->start',math.dist(P[0],P[-1]))
    for i in (0,-1): print(px2ll(*seq[i]))
    # Viterbi map matching on graph nodes near each dash
    cand=[]
    for p in P:
        D=np.hypot(*(XY-p).T); k=np.argsort(D)[:14]; cand.append([(ids[j],D[j]) for j in k])
    def dij(src,tgts,maxd):
        dist={src:0};prev={};pq=[(0,src)];T=set(tgts)
        while pq and T:
            c,u=heapq.heappop(pq)
            if c>dist[u] or c>maxd: continue
            T.discard(u)
            for v,L,w,_ in adj[u]:
                nc=c+L*w
                if nc<dist.get(v,1e18): dist[v]=nc;prev[v]=u;heapq.heappush(pq,(nc,v))
        return dist,prev
    cost={n:dd**2/60 for n,dd in cand[0]}; back=[]
    for k in range(1,len(P)):
        step=math.dist(P[k],P[k-1]); new={};bk={}
        for n0,c0 in cost.items():
            dist,prev=dij(n0,[n for n,_ in cand[k]],step*4+150)
            for n,dd in cand[k]:
                if n not in dist: continue
                c=c0+dd**2/60+abs(dist[n]-step)*.5
                if c<new.get(n,1e18):
                    path=[n]
                    while path[-1]!=n0: path.append(prev[path[-1]])
                    new[n]=c;bk[n]=(n0,path[::-1])
        assert new,k
        cost=new;back.append(bk)
    n=min(cost,key=cost.get);print('cost',cost[n]);full=[]
    for bk in back[::-1]:
        n0,path=bk[n]; full=path[:-1]+full if not full else path[:-1]+full; n=n0
    full.append(min(cost,key=cost.get))
    # drop there-and-back spikes
    ch=True
    while ch:
        ch=False
        for i in range(1,len(full)-1):
            if full[i-1]==full[i+1]: del full[i:i+2]; ch=True; break
    L=sum(math.dist(nodes[a],nodes[b]) for a,b in zip(full,full[1:])); print('matched length',L,len(full))
    last=None;acc=0
    for a,b in zip(full,full[1:]):
        w=[q for q in adj[a] if q[0]==b][0]; t=W[w[3]]; nm=(w[3],t.get('highway'),t.get('name'),t.get('lanes'),t.get('surface'),t.get('width'),t.get('bridge'),t.get('tunnel'),t.get('oneway'),t.get('layer'),t.get('junction'))
        if nm!=last: print(round(acc),nm); last=nm
        acc+=math.dist(nodes[a],nodes[b])
    json.dump([int(x) for x in full],open('raw/matched.json','w'))
