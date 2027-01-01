# The trunk by itself -> trunk.glb ; and anything of it that comes through the body's skin
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys,time; sys.path.insert(0,str(ROOT)+'/tools')
import numpy as np, starliner_to_glb as g, starliner_trunk as b, starliner_shape as s
t0=time.time(); car=g.Car(); gap=g.GAP
for f in ('channel','lid','hinges','housings','hump','mat','floor','jack','wiring','spare'):
    def w(h=getattr(b,f),f=f):
        def q(*a): t=time.time(); h(*a); print(f,round(time.time()-t,1),end=' ',flush=True)
        return q
    setattr(b,f,w())
b.build(car,g.trunk,gap); print()
def out(k,p):
    p=np.unique(p.reshape(-1,3).round(2),axis=0); f=s.field(np.abs(p[:,0]),p[:,1],p[:,2]); q=f>-.1
    if q.any(): w=p[q]; print('outside',k,q.sum(),'worst %.2f'%f[q].max(),w.min(0).round(1),w.max(0).round(1))
for k,v in car.parts.items():
    for i,m in enumerate(v): out(k+' %d'%i,m[0] if isinstance(m,tuple) else m)
for p in car.prints: out(p[0],p[1])
print(g.write('trunk.glb',car),'triangles + mat',sum(len(p[1]) for p in car.prints),'%.0f s'%(time.time()-t0))
