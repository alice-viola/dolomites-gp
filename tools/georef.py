import json, math, numpy as np
d=json.load(open('raw/roads.json'))['elements']
def merc(lat,lon):
    return (lon+180)/360, (1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
ra=[]
for e in d:
    if e['type']=='way' and e.get('tags',{}).get('junction') in('roundabout','circular'):
        g=e['geometry']; ra.append((e['id'],e['tags'].get('name'),np.mean([p['lat'] for p in g]),np.mean([p['lon'] for p in g]),len(g)))
print(len(ra))
px=[(1032,124),(65,355),(137,1057),(478,1082),(611,1247),(731,1120),(729,1508),(267,1014),(92,1473),(1430,184)]
M=np.array([merc(a[2],a[3]) for a in ra])
# initial guess from Piazza Duomo and scale: fit by RANSAC over pairs (uniform scale, no rotation)
P=np.array(px,float); best=(0,)
for i in range(len(P)):
    for j in range(len(P)):
        if i==j: continue
        dp=P[j]-P[i]
        for a in range(len(M)):
            for b in range(len(M)):
                if a==b: continue
                dm=M[b]-M[a]
                s=np.hypot(*dp)/np.hypot(*dm) if np.hypot(*dm)>0 else 0
                if s<1.0e7 or s>3e7: continue
                if np.hypot(*(dm*s-dp))>6: continue
                t=P[i]-M[a]*s
                Q=M*s+t; D=np.hypot(P[:,None,0]-Q[None,:,0],P[:,None,1]-Q[None,:,1])
                inl=(D.min(1)<8).sum(); err=D.min(1)[D.min(1)<8].sum()
                if (inl,-err)>best[:2] if len(best)>1 else True: best=(inl,-err,s,t,D.argmin(1),D.min(1))
print(best[:4]); print(best[5].round(1))
s,t=best[2],best[3]
# refine least squares
idx=best[4]; ok=best[5]<8
A=[];B=[]
for k in np.where(ok)[0]:
    A+= [[M[idx[k]][0],1,0],[M[idx[k]][1],0,1]]; B+=[P[k][0],P[k][1]]
A=np.array(A);c=A.mean(0)
sol=np.linalg.lstsq(A,np.array(B),rcond=None)[0]; print(sol, 'zoom px', math.log2(sol[0]/256))
json.dump({'s':sol[0],'tx':sol[1],'ty':sol[2]},open('raw/georef.json','w'))
for k in np.where(ok)[0]: print(px[k], ra[idx[k]][:4])
