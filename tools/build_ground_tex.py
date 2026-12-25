# Ground materials: class map (1 m, R8) and macro albedo (8192, BC1) -> assets/ground_class.bin, assets/ground_albedo.bc1
import sys,json; sys.path.insert(0,'tools'); import numpy as np, geo, bld, bc1
from PIL import Image,ImageDraw; from scipy import ndimage as nd
X0,Z0,SZ=-2048,-2560,4608; ASPH,SETT,SLAB,GRASS,DIRT,GRAV,CONC,BALL,FOREST,ROCK,VINE=range(11)
O=np.zeros((8192,8192,3),np.uint8)
for i in range(4):
    for j in range(4): O[j*2048:(j+1)*2048,i*2048:(i+1)*2048]=np.asarray(Image.open(f'raw/ortho/{i}_{j}.jpg').convert('RGB'))
small=np.asarray(Image.fromarray(O).resize((SZ,SZ),Image.BOX)); np.save('data/ortho_small.npy',small); small=small.astype(np.float32); lum=small.mean(-1); veg=(2*small[...,1]-small[...,0]-small[...,2])/(lum+12); veg=nd.gaussian_filter(veg,1.0)
dens=nd.gaussian_filter((bld.raster(bld.load(),X0,Z0,SZ,1.)>0).astype(np.float32),45); vt=np.interp(dens,[.08,.25],[.06,.135]); C=np.where(veg>vt,GRASS,ASPH).astype(np.uint8); im=Image.fromarray(C); dr=ImageDraw.Draw(im); E=json.load(open('raw/osm3.json'))['elements']; R=json.load(open('raw/roads.json'))['elements']
P=lambda g:[(x-X0,z-Z0) for x,z in bld.xz([(p['lat'],p['lon']) for p in g])]
def polys(e):
    if e['type']=='way': return [P(e['geometry'])] if len(e.get('geometry',[]))>2 else []
    return [[(x-X0,z-Z0) for x,z in bld.xz(r)] for r in bld.rings(e.get('members',[]),'outer')]
AREA=[('landuse',('residential','retail','industrial','commercial'),None),('landuse',('farmland','farmyard','greenhouse_horticulture'),DIRT),('landuse',('grass','meadow','village_green','recreation_ground','cemetery','flowerbed','allotments'),GRASS),('leisure',('park','garden','golf_course','dog_park'),GRASS),('natural',('grassland','scrub'),GRASS),('landuse',('orchard',),GRASS),('landuse',('vineyard',),VINE),('landuse',('forest',),FOREST),('natural',('wood',),FOREST),('natural',('bare_rock','scree','cliff'),ROCK),('landuse',('construction','brownfield'),DIRT),('amenity',('parking',),ASPH),('leisure',('pitch','track'),GRASS),('leisure',('playground',),GRASS)]
for key,vals,cl in AREA:
    for e in E:
        t=e.get('tags',{})
        if t.get(key) in vals and cl is not None:
            c=cl
            if key=='leisure' and t.get('leisure') in('pitch','track'): c=GRASS if t.get('surface','grass')=='grass' and t.get('sport','soccer') in('soccer','rugby') else CONC
            for q in polys(e): dr.polygon(q,fill=int(c))
C=np.array(im); keep=(C==DIRT)&(veg>.05); C[keep]=GRASS; C[(C==GRASS)&(veg<-.015)&(lum>95)]=DIRT  # farmland and paths by what the photo shows
C[(C==ROCK)&(veg>.03)]=FOREST; im=Image.fromarray(C); dr=ImageDraw.Draw(im)
WID=dict(motorway=11,trunk=9,primary=8.5,secondary=8,tertiary=7,unclassified=6,residential=6,living_street=5.5,service=4,pedestrian=6,footway=2,cycleway=2.5,path=1.5,steps=2,track=2.8,motorway_link=6,trunk_link=6,primary_link=6,secondary_link=6,tertiary_link=6)
def surf(t):
    s=t.get('surface',''); 
    return SETT if s in('sett','cobblestone','unhewn_cobblestone') else SLAB if s in('paving_stones','stone','paved_stone','porphyry') else GRAV if s in('gravel','fine_gravel','pebblestone','compacted') else DIRT if s in('dirt','ground','earth','unpaved') else GRASS if s=='grass' else CONC if s.startswith('concrete') else ASPH
W=[e for e in R if e['type']=='way' and 'geometry' in e]; W.sort(key=lambda e:WID.get(e['tags'].get('highway'),3))
for e in W:
    t=e['tags']; h=t.get('highway')
    if t.get('tunnel') in('yes','building_passage') or t.get('bridge')=='yes': continue
    c=surf(t)
    if c==ASPH and not t.get('surface') and h in('path','track'): c=DIRT
    q=P(e['geometry']); w=float(WID.get(h,3))
    if t.get('area')=='yes' and len(q)>3: dr.polygon(q,fill=int(c)); continue
    dr.line(q,fill=int(c),width=max(1,int(round(w)))); r=w/2-.5
    if w>4: [dr.ellipse([x-r,y-r,x+r,y+r],fill=int(c)) for x,y in q]
for e in E+R:
    t=e.get('tags',{})
    if t.get('highway')=='pedestrian' and (t.get('area')=='yes' or e['type']=='relation'): [dr.polygon(q,fill=int(surf(t))) for q in polys(e)]
for e in E:
    if e.get('tags',{}).get('railway') in('rail','narrow_gauge') and e['type']=='way' and e['tags'].get('tunnel')!='yes': dr.line(P(e['geometry']),fill=BALL,width=4)
C=np.array(im)
# the old town is paved wall to wall: unknown ground there is porphyry, not grass
from scipy.spatial import cKDTree as _T
_t=np.load('data/track.npz')['p']; _q=_T(np.r_[_t[0:432:3],_t[13018::3]]); _j,_i=np.where((C==GRASS)|(C==DIRT)); _m=(_i>1200)&(_i<1900)&(_j>880)&(_j<1500); _j,_i=_j[_m],_i[_m]; _k=_q.query(np.c_[_i-2048+.5,_j-2560+.5])[0]<48; C[_j[_k],_i[_k]]=SETT
_r=C[1290:1372,1575:1655]; _r[(_r==GRASS)|(_r==DIRT)|(_r==ASPH)]=SETT # Piazza Duomo
# banks are never paved: hard ground steeper than 35 % (patches at least 3 m wide, grown to 20 %) is grass, or concrete between dense houses
_G=np.hypot(*np.gradient(nd.gaussian_filter(np.load('data/ground_s.npy').astype(np.float32),1.5)))[:SZ,:SZ]; _hd=np.isin(C,[ASPH,SETT,SLAB,CONC]); _s=nd.binary_opening(_hd&(_G>.35),np.ones((3,3))); _s=nd.binary_dilation(_s,iterations=3,mask=_hd&(_G>.20))
C[_s]=np.where(dens[_s]>.27,CONC,GRASS); print('steep paved cells repainted',int(_s.sum()))
# river and streams: gravel beds
wat=Image.new('L',(SZ,SZ)); dw=ImageDraw.Draw(wat)
for e in E:
    if e.get('tags',{}).get('natural')=='water' or e.get('tags',{}).get('waterway')=='riverbank': [dw.polygon(q,fill=1) for q in polys(e)]
wat=np.asarray(wat)>0; C[wat]=GRAV; np.save('data/water.npy',wat); C.tofile('assets/ground_class.bin'); np.save('data/class.npy',C)
# macro albedo: hue and local contrast from the photo, average level from the material
L=(O.astype(np.float32)/255)**2.2; Y=L@np.array([.3,.6,.1],np.float32); base=nd.zoom(nd.gaussian_filter(Y[::4,::4],5),4,order=1); rel=np.clip((Y+.02)/(base+.02),.45,1.9); mean=nd.zoom(np.stack([nd.gaussian_filter(L[::4,::4,k],3) for k in range(3)],-1),(4,4,1),order=1); chroma=mean/((mean*np.array([.3,.6,.1],np.float32)).sum(-1,keepdims=True)+.015)
#         level, colour, photo contrast, photo hue
TB={ASPH:(.105,(1.02,1,.97),.30,.25),SETT:(.17,(1.12,.97,.93),.25,.25),SLAB:(.20,(1.1,.98,.94),.25,.25),GRASS:(.085,(.92,1.12,.42),.65,.55),DIRT:(.15,(1.2,.98,.68),.6,.6),GRAV:(.22,(1.04,1,.92),.5,.4),CONC:(.22,(1.02,1,.96),.35,.3),BALL:(.12,(1.08,1,.92),.4,.3),FOREST:(.045,(.92,1.1,.5),.8,.6),ROCK:(.24,(1.05,1,.9),.6,.5),VINE:(.085,(1.0,1.08,.5),.95,.6)}
idx=np.asarray(Image.fromarray(C).resize((8192,8192),Image.NEAREST)); lv=np.array([TB[k][0] for k in range(11)],np.float32); co=np.array([TB[k][1] for k in range(11)],np.float32); kc=np.array([TB[k][2] for k in range(11)],np.float32); kh=np.array([TB[k][3] for k in range(11)],np.float32)
soft=lambda a:nd.uniform_filter(a,3); out=np.zeros_like(L)
r=1+(rel-1)*soft(kc[idx]); lev=soft(lv[idx])
for k in range(3): out[...,k]=lev*r*(soft(co[:,k][idx])*(1-soft(kh[idx]))+np.clip(chroma[...,k],0,2.5)*soft(kh[idx]))
S=np.clip(np.sqrt(np.clip(out*2.0,0,1))*255,0,255).astype(np.uint8)   # stored as sqrt(albedo * 2)
open('assets/ground_albedo.bc1','wb').write(bc1.chain(S)); Image.fromarray(np.clip((out*2.2)**(1/2.2)*255,0,255).astype(np.uint8)).resize((1600,1600),Image.BOX).save(sys.argv[1] if len(sys.argv)>1 else '/tmp/x.png')
import os; print('classes',{k:round(float((C==k).mean()*100),1) for k in range(11)},'albedo MB',round(os.path.getsize('assets/ground_albedo.bc1')/1e6,1))
