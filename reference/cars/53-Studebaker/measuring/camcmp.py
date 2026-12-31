import json,sys,numpy as np
sys.path.insert(0,'../../../../tools'); import make_starliner_grille as g
F=json.load(open('frcam.json')); P=json.load(open('pose.json'))
def pr(q,X):
    o=q.get('o',[0,0]); d=(np.atleast_2d(X)-q['c'])@np.array(q['R']).T; return np.stack([800+o[0]+q['f']*d[:,0]/d[:,2],533.5+o[1]+q['f']*d[:,1]/d[:,2]],1)
E=g.on_car(g.O)
for n in ('23','22','21','34','6','7'):
    a,b=F[n],P.get(n)
    if not b: print(n,'no pose'); continue
    ang=np.degrees(np.arccos(np.clip((np.trace(np.array(a['R'])@np.array(b['R']).T)-1)/2,-1,1)))
    print(n,'fr c',np.round(a['c'],1),'f',round(a['f']),'| pose c',np.round(b['c'],1),'f',round(b['f']),'o',b.get('o'),'turn %.2f'%ang)
    s=-1 if a['c'][0]<-60 else 1
    X=np.vstack([E[[0,60,150,240,330]],[[29.95,29.65,84.0],[25,24.5,83.4],[0,30.3,88.0]]])*[s,1,1]
    print('   lamp middle / V: fr',pr(a,X[-3:]).round(0).tolist(),'pose',pr(b,X[-3:]).round(0).tolist())
    for q,k in ((a,'fr'),(b,'pose')): w=pr(q,E*[s,1,1]); print('   ',k,'frame box',w.min(0).round(0),w.max(0).round(0))
