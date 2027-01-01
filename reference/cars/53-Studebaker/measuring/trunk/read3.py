from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys; sys.argv=['x']; sys.path.insert(0,str(ROOT)+'/tools')
from ray import *; import cam, starliner_to_glb as g, starliner_under as u
f=lambda p:np.array(p).round(1).tolist(); K=cam.back(np.linspace(-23,23,93)); e=lambda P:[round(float(q[2]-np.interp(q[0],K[:,0],K[:,2])),2) for q in P]
rows=dict(sealout=[(0,1046),(100,1062),(1425,1065),(1600,1027)],lip=[(0,994),(200,1035),(500,1063),(1200,1048),(1600,982)],inner=[(0,946),(200,975),(500,1010),(700,1027),(900,1023),(1200,990),(1600,932)])
for y in (22.2,22.8,23.4,24.0,24.6): print(y,{k:e([at(*q,y=y) for q in v]) for k,v in rows.items()})
def foot(q):
    d=way(*q); t=np.linspace(40,140,20001); P=C+d*t[:,None]; k=np.flatnonzero(np.abs(P[:,0])>u.RAIL_IN(P[:,2])-.45); return f(P[k[0]]) if len(k) else None
print('wall foot at the rail L',[foot(q) for q in ((130,565),(165,530),(185,480),(200,440),(215,385),(230,330),(255,275),(290,210),(338,150))]); print('R',[foot(q) for q in ((1222,160),(1245,190),(1275,230),(1300,290),(1310,330))])
print('behind, at 20.4',[f(at(*q,y=20.4)) for q in ((0,665),(50,630),(100,590),(130,565),(165,530))])
print('board foot',[f(at(780,158,z=z)) for z in (-58,-60,-62)],'post',f(at(745,80,z=-60)),f(at(812,80,z=-60)))
print('crease',[f(at(*q,y=20.4)) for q in ((430,455),(600,490),(400,500),(250,700),(440,470))],'valley',[f(at(a,b,x=x)) for (a,b),x in (((380,360),15.5),((330,265),17))])
print('hump',[f(at(*q,y=20.4)) for q in ((335,830),(300,860),(150,870),(0,872),(250,780),(150,735),(0,702))])
print('lap edge',[f(at(*q,y=20.5)) for q in ((335,805),(420,822),(520,831),(620,832),(700,815))])
print('jack base',[f(at(*q,y=20.6)) for q in ((765,960),(850,958),(752,1010),(870,1000))],'black end',f(at(685,530,y=21.2)))
for z in (-66,-68,-70): print('hinge z',z,'bar',f(at(148,27,z=z)),f(at(217,30,z=z)),'legtop',f(at(215,45,z=z)),'bolt',f(at(247,163,z=z)),'R bar',f(at(1398,27,z=z)),f(at(1328,30,z=z)),'bolt',f(at(1304,160,z=z)))
print('jack',[f(at(a,b,x=x)) for (a,b),x in (((1465,45),-23.6),((1465,45),-24.5),((1585,330),-25.7),((1585,330),-26.5))])
print('hose',[f(at(a,b,x=x)) for (a,b),x in (((143,0),22.6),((110,55),23.9),((68,85),24.2),((40,85),24.3))])
print('housing silhouette',[f(at(a,b,z=-63)) for a,b in ((332,140),(322,103),(299,51),(261,9))],[f(at(a,b,z=-63)) for a,b in ((1225,150),(1232,105),(1250,60),(1290,10))])
