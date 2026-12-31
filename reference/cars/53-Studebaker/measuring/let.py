import json,numpy as np
from scipy.optimize import least_squares
C=json.load(open('frcam.json')); print({k:(np.round(v['c'],0).tolist(),round(v['f'])) for k,v in C.items()})
def proj(n,P):
    q=C[n]; d=(np.asarray(P)-q['c'])@np.array(q['R']).T; return np.array([800+q['o'][0]+q['f']*d[0]/d[2],533.5+q['o'][1]+q['f']*d[1]/d[2]])
L={'C tip':[(1028,553),(410,619),(912,719)],'C left':[(988,564),(382,619),(890,722)],'o L':[(1050,557),(414,626),(923,721)],'o R':[(1064,558),(423,628),(930,721)],'m1 L':[(1096,552),(442,631),(948,720.5)],'m1 R':[(1120,553),(454,634),(962,721)],
'm2 L':[(1152,548),(472,639),(979,720)],'m2 R':[(1176,549),(484,643),(992,721)],'a L':[(1203,546),(498,647),(1007,721)],'a R':[(1218,543),(510,648),(1015,719.5)],'n L':[(1255,541),(530,654),(1035.5,720)],'n R':[(1268,542),(535.5,657),(1042,721)],
'd L':[(1294,541),(551,661),(1057,721)],'d R':[(1309,533),(566,661),(1066,718.5)],'e L':[(1333,539),(574,667),(1079,721)],'e R':[(1346,537),(582,669),(1086,721)],'r pk':[(1372,532),(600,672),(1101,720)],'r end':[(1409,535.5),(617,680),(1121,721.5)],
'foot C':[(992,568),(386,623),(892,725.5)],'foot e':[(1330,547),(570,671),(1077,725)],'foot r':[(1400,541),(610,683),(1112,724.5)]}
import sys; sys.path.insert(0,'../../../../tools'); import make_starliner_grille as g
def bar(x):
    X=np.linspace(6.5,27.7,500); p=g.on_car(np.stack([X,g.BAR['top'](X),g.BAR['mid'](X)],1)); return np.interp(x,p[:,0],p[:,1]),np.interp(x,p[:,0],p[:,2])
for k,o in L.items():
    f=lambda P:np.concatenate([proj(n,P)-q for n,q in zip(('22','23','34'),o)])
    r=least_squares(f,[15,23,87]); y,z=bar(r.x[0]); print('%-7s x %.2f y %.2f z %.2f | over bar top %.2f, before its middle %.2f | err %s'%(k,*r.x,r.x[1]-y,r.x[2]-z,np.abs(r.fun).round(1).tolist()))
# the other side's word, from 34 alone, on the bar
S={'foot L':450,'S L':467,'S R':484,'t L':492,'t R':504,'u L':512,'u R':520,'d L':532,'d R':544,'e L':553,'e R':561,'b L':573,'b R':582,'a L':593,'a R':603,'k L':611,'k R':621,'e2 L':632,'e2 R':640}
X=np.linspace(6.5,26,800)
u=np.array([proj('34',(-x,bar(x)[0]+.2,bar(x)[1]+.3))[0] for x in X])
print({k:round(float(np.interp(v,u[::-1] if u[0]>u[-1] else u,X[::-1] if u[0]>u[-1] else X)),2) for k,v in S.items()})
