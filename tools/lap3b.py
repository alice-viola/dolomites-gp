import sys; sys.path.insert(0,'tools')
from lap3 import *
def cut(P,a,b):
    """part of polyline P between the vertices nearest to points a and b"""
    P=np.array(P); i=np.hypot(*(P-a).T).argmin(); j=np.hypot(*(P-b).T).argmin(); return [tuple(p) for p in P[i:j+1]]
piazza=[(-452,-1231.5),(-443,-1225.5),(-432,-1223),(-421.5,-1227),(-417,-1236.5),(-418.5,-1247),(-425,-1257)]
lap=[('Piazza Duomo',piazza),
 ('Via Belenzani',way(23066966)+way(75417888)+way(34663493)[1:]),
 ('Via Roma',way(24917615)[1:]),
 ('Via Andrea Pozzo',way(689152193,True)[1:]),
 ('Via Torre Vanga',way(24771360)[1:]),
 ('drawn',cut(M,(-425,-1547),(-890,-1425))),
 ('Ponte San Lorenzo out',[(-866,-1457),(-868.5,-1472),(-876,-1484.5),(-887,-1492.8),(-982,-1526.6),(-1001,-1523),(-1016,-1525),(-1030,-1534),(-1043,-1541)]),
 ('Via Verruca',[(-1058,-1538.5)]+way(25468379)[1:]),
 ('Via Papiria',way(809914200)[1:]),
 ('Via Brescia',cut(way(775625754,True),(-1185,-1557),(-1060,-1577))+[(-1045,-1566),(-1025,-1556),(-1010,-1553.5),(-996,-1548),(-981,-1534.2)]),
 ('Ponte San Lorenzo back',[(-882,-1499.6),(-872,-1501.5),(-858,-1502.5),(-845,-1501),(-830,-1505.5),(-810,-1522)]),
 ('Via San Lorenzo',way(1194668726,True)+way(1486053766,True)[1:]+way(23795538,True)[1:]+way(1486053763,True)[1:]+way(48769827,True)[1:-1]+[(-614,-1556.5),(-600,-1556.5),(-588,-1552.5),(-581,-1543),(-579.8,-1532),(-584,-1522.5),(-594,-1517)]),
 ('Via Torre Vanga bassa',way(283010968)[2:]+way(141265570)[1:]),
 ('Via Prepositura',way(177180085)[1:]+way(23794856)[1:]+way(141265569)[1:]+way(110057082)[1:-1]),
 ('Piazza S. Maria Maggiore',[(-649,-1362),(-640,-1349.5),(-622,-1341.5),(-600,-1338.8),(-560,-1344),(-545,-1345)]),
 ('Via Cavour',way(23763977)[1:]+way(1391908268)[1:]+[(-463,-1242)])]
def s3(a): return [(640+x/4,-1250+y/4) for x,y in a]
def s9(a): return [(605+x/6,300+y/6) for x,y in a]
def splice(Q,new):
    """replace the part of Q between the ends of `new`"""
    A=np.array(Q); i=np.hypot(*(A-new[0]).T).argmin(); j=i+np.hypot(*(A[i:i+400]-new[-1]).T).argmin(); return list(Q[:i])+list(new)+list(Q[j+1:])
tv=[ND[n] for n in json.load(open('raw/venezia_mesiano.json'))]  # the normal road to Povo (Alice, 2026-12-25), instead of the footpath climb in the drawing
sb=s9([(548,900),(546,820),(540,760),(527,680),(524,610),(537,545),(556,495),(571,445),(562,396),(525,364),(440,346),(378,318),(337,265),(322,200),(335,110)])
k=[a for a,_ in lap].index('drawn'); nr=lambda f:[ND[n] for n in json.load(open(f'raw/{f}.json'))]
Q=lap[k][1]
c10=[(56,-252),(22,-289),(14,-300),(-4,-323),(-22,-347),(-35,-365),(-44,-376.4),(-52,-382),(-61,-382.4),(-70,-379),(-81,-371),(-97,-355)]  # Corso Tre Novembre carriageway instead of its pavement
for new in (tv,nr('pietrapiana'),nr('villazzano'),sb,c10): Q=splice(Q,new)
lap[k]=('drawn',Q)
P=[];tag=[]
for nm,p in lap:
    for q in p:
        if P and math.dist(P[-1],q)<.6: continue
        P.append(tuple(map(float,q))); tag.append(nm)
P=np.array(P)
if __name__=='__main__':
    L=np.hypot(*(np.roll(P,-1,0)-P).T); s=np.r_[0,np.cumsum(L)][:-1]; print('length',L.sum(),'pts',len(P),'bbox',P.min(0),P.max(0))
    last=None
    for t,a in zip(tag,s):
        if t!=last: print(round(a),t); last=t
    json.dump({'x':P[:,0].tolist(),'z':P[:,1].tolist()},open('raw/lap.json','w'))
