import json,sys,numpy as np
sys.path.insert(0,'../../../../tools'); import make_starliner_grille as g
from scipy.optimize import least_squares
F=json.load(open('frcam.json')); S={'23':1,'21':-1,'22':1}
# the lens's inner end, its outer edge from the top down, in photo pixels
E={'23':[(674.1,675.9),(667.7,678),(660.6,681.2),(653.4,684.8),(647.7,689.4),(643.1,694.8),(640.2,700.1),(639.1,705.1),(640,710.9),(642.7,714.4),(646.3,717.3)],
'21':[(991.6,656.4),(998,659.3),(1003.7,662.1),(1008.7,665.4),(1013.7,669.3),(1018,674.3),(1020.1,679.3),(1021,684.3),(1020.5,688.6),(1018,692.1),(1014.4,695.7)],
'22':[(1451.1,505.5),(1454.3,511.6),(1457.5,518),(1460,524.4),(1461.8,530.9),(1462.9,535.9),(1463.7,542.3),(1463.7,548.7),(1462.5,553.7)]}
def cast(n,X):  # design points -> pixels
    c=F[n]; o=c.get('o') or (0,0); q=(g.on_car(X)*[S[n],1,1]-np.array(c['c']))@np.array(c['R']).T; return np.c_[q[:,0]/q[:,2]*c['f']+800+o[0],q[:,1]/q[:,2]*c['f']+533.5+o[1]]
E['34']=[((v[0]*k*130/900+1130),(690+(v[1]-1802)*k*130/900)) for k in (1.0957,) for v in ((113,1941),(122,1980),(130,2020),(134,2060),(136,2095))]; S['34']=1
def curve(q,m=160,a0=1.75,a1=-1.5):
    x0,tz,ty,cy,cz,a,b,p,ph=q[:9]; t=np.linspace(a0,a1,m); pw=lambda v:np.sign(v)*np.abs(v)**(2/p); u=a*pw(np.sin(t)); w=b*pw(np.cos(t))
    y=cy+u*np.cos(ph)+w*np.sin(ph); z=cz-u*np.sin(ph)+w*np.cos(ph); return np.c_[x0+tz*(z-85)+ty*(y-22.4),y,z]
N=list(E)
def res(q,raw=False):
    C=curve(q); out=[]
    for i,n in enumerate(N):
        p=cast(n,C)+q[9+2*i:11+2*i]; e=np.array(E[n]); d=e[:,None]-p[None]; k=(d**2).sum(2).argmin(1); out.append(d[np.arange(len(e)),k].ravel())
    if raw: return [np.linalg.norm(o.reshape(-1,2),axis=1) for o in out]
    return np.concatenate(out+[q[9:]*.8,[q[1]*.5,q[2]*.5,(q[7]-2.2)*.5,q[8]*.5]])
R=[]
for tz in (0,.35):
    for ph in (0,.4):
        r=least_squares(res,np.r_[27.75,tz,0,22.4,84.75,1.1,1.05,2.3,ph,np.zeros(2*len(N))],loss='soft_l1'); R.append(r); w=res(r.x,True)
        print('cost',round(r.cost,1),'plane',r.x[:3].round(2),'cy cz a b p ph',r.x[3:9].round(2),'off',r.x[9:].round(1).tolist(),'px',{n:(v.mean().round(2),v.max().round(1)) for n,v in zip(N,w)})
b=min(R,key=lambda r:r.cost); print(curve(b.x,13).round(2).tolist())
from PIL import Image,ImageDraw
L=g.LAMP; me=g.lamp_front(27.75,np.linspace(L['foot'](27.75),L['top'](27.75),200))[0]; T=[]
for i,n in enumerate(N):
    e=np.array(E[n]); c0=e.mean(0); B=[int(c0[0]-28),int(c0[1]-28),int(c0[0]+28),int(c0[1]+28)]; im=Image.open(f'user2/{n}.png').convert('RGB').crop(B).resize((840,840),3); d=ImageDraw.Draw(im); k=15
    for C,col,o in ((curve(b.x),(0,255,0),b.x[9+2*i:11+2*i]),(me,(255,0,255),0)): d.line([tuple((q-B[:2])*k) for q in cast(n,C)+o],fill=col,width=3)
    T.append(im)
S_=Image.new('RGB',(1690,1690)); [S_.paste(t,((i%2)*848,(i//2)*848)) for i,t in enumerate(T)]; S_.save('lampend.png')
