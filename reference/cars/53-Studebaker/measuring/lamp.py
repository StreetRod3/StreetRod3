import json,sys,numpy as np
sys.path.insert(0,'../../../../tools'); import make_starliner_grille as g
from scipy.optimize import least_squares
F=json.load(open('frcam.json')); L=g.LENS
def pr(c,X,side):
    o=c.get('o') or (0,0); q=(g.on_car(np.atleast_2d(X))*[side,1,1]-np.array(c['c']))@np.array(c['R']).T; return np.c_[q[:,0]/q[:,2]*c['f']+800+o[0],q[:,1]/q[:,2]*c['f']+533.5+o[1]]
S={'23':1,'21':-1,'22':1,'34':1}
def front(x,y):
    t,b=L['top'](x),L['foot'](x); return L['mid'](x)+L['half'](x)*max(0,1-abs((2*y-t-b)/(t-b))**2.8)**(1/2.8)
# pixels (1600 wide) read from the sheet of close-ups
k=1.0957; B={'23':(600,640,0,5.625),'21':(920,640,623,7.5),'22':(1450,490,1247,6),'34':(1130,690,1802,900/130)}
px=lambda n,x,y:(B[n][0]+x*k/B[n][3],B[n][1]+(y-B[n][2])*k/B[n][3])
Q={'inner screw':{'23':(290,370),'21':(600,985),'22':(180,1613),'34':(203,2088)},'outer screw':{'23':(640,455),'21':(205,1050),'34':(518,2086)},'shelf screw':{'23':(525,555),'22':(598,1717),'21':(370,1160)}}
print('free points')
for m,q in Q.items():
    f=lambda X:np.concatenate([(pr(F[n],X,S[n])[0]-px(n,*p)) for n,p in q.items()])
    r=least_squares(f,(30,21.6,84.5)); print(m,r.x.round(2),'px off',dict(zip(q,np.linalg.norm(r.fun.reshape(-1,2),axis=1).round(1))),'lens front there',round(front(*r.x[:2]),2))
print('on the lens front')
Q={'ribs in, start':{'23':(240,330),'21':(660,920),'22':(110,1560),'34':(155,2060)},'ribs in, end':{'23':(370,360),'21':(520,950),'22':(310,1560)},'pad inner foot':{'23':(385,410),'21':(490,1030),'22':(330,1620),'34':(298,2105)},'pad inner top':{'23':(385,320),'21':(492,905),'22':(322,1495),'34':(298,2025)},
 'pad outer foot':{'23':(462,430),'21':(400,1052),'22':(465,1600),'34':(372,2105)},'pad outer top':{'23':(462,335),'21':(395,920),'22':(455,1490),'34':(372,2025)},'ribs out, start':{'23':(480,390),'21':(385,980),'22':(490,1540),'34':(385,2065)},'ribs out, end':{'23':(612,420),'21':(225,1000),'22':(670,1535),'34':(530,2060)},'steps top':{'22':(355,1385),'34':(345,1975),'23':(440,240),'21':(365,830)}}
for m,q in Q.items():
    r={}
    for n,p in q.items():
        s=least_squares(lambda X:pr(F[n],[X[0],X[1],front(*X)],S[n])[0]-px(n,*p),(30,22.1)); r[n]=tuple(s.x.round(2).tolist())
    print(m,np.mean(list(r.values()),0).round(2),r)
