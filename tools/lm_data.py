# Footprints + LiDAR statistics of the hand-modelled landmarks -> data/landmarks.json
import sys,json; sys.path.insert(0,'tools'); import numpy as np, bld, geo
SET={'centro':[30791982,1173236061,1173236062,1173236063,24785843,67214964,24573531,1173238394,72832332,86060260,72832406,-1159024,74502618,37458925,74199061,73917492,71520356,80767268],
 'castello':[-15861354,290532743,-15861353,-15861352,1150416695,1173222625,81993764,72225094,136026905,24875310,213521363,231323252,235635928,115884849,640794456,640794457,71520649,43956410,71520344,71520460,67027714,-1155540]}
B={b['id']:b for b in bld.load()}
for e in json.load(open('raw/osm3.json'))['elements']:
    if e['type']=='way' and e['id'] not in B and 'geometry' in e: B[e['id']]=dict(id=e['id'],t=e.get('tags',{}),o=[bld.xz([(p['lat'],p['lon']) for p in e['geometry']])],h=[])
D={k:np.load(f'raw/{k}.npy',mmap_mode='r') for k in('dtm','dsmf')}; out=[]
for grp,ids in SET.items():
    for i in ids:
        b=B.get(i)
        if not b: print('missing',grp,i); continue
        r=np.concatenate(b['o']); lo,hi=r.min(0)-1,r.max(0)+1; i0,i1,j0,j1=int((lo[1]+2500)*2),int((hi[1]+2500)*2)+1,int((lo[0]+2000)*2),int((hi[0]+2000)*2)+1; n=max(i1-i0,j1-j0)+2
        o0=np.array([j0/2-2000,i0/2-2500]); m=bld.raster([dict(o=[q-o0 for q in b['o']],h=[q-o0 for q in b['h']])],0,0,n,.5)[:i1-i0,:j1-j0]>0; s=D['dsmf'][i0:i1,j0:j1][m]/100; g=D['dtm'][i0:i1,j0:j1]/100; g=g[g>0]
        if len(s)<3: s=np.array([0.]); 
        out.append(dict(set=grp,id=i,name=b['t'].get('name',''),tags={k:v for k,v in b['t'].items() if k in('building','height','building:levels','roof:shape','historic','man_made','start_date','building:part','roof:levels')},ground_y=[round(float(v)-190,2) for v in np.percentile(g,[2,50,98])] if len(g) else None,top_y={p:round(float(np.percentile(s,p))-190,2) for p in(10,25,50,75,90,99)},outer=[np.round(q,2).tolist() for q in b['o']],holes=[np.round(q,2).tolist() for q in b['h']]))
json.dump(out,open('data/landmarks.json','w'),ensure_ascii=False,indent=0); print(len(out),'landmarks',[(e['id'],e['name'],e['top_y'][99]) for e in out])
