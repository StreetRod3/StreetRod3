# The bay without rebuilding the slow body: -> bay.glb ; and everything of it that is outside the body's skin
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys,time; sys.path.insert(0,str(ROOT)+'/tools')
import numpy as np, starliner_to_glb as g, starliner_bay as b, starliner_shape as s
t=time.time(); car=g.Car(); b.build(car,g.HOOD_SIDE); n=0
for k,v in car.parts.items():
    for i,m in enumerate(v):
        T=m[0] if isinstance(m,tuple) else m; n+=len(T); p=np.unique(T.reshape(-1,3).round(2),axis=0); f=s.field(np.abs(p[:,0]),p[:,1],p[:,2]); q=f>-.12
        # the fender's fold is the skin's own edge
        if k=='paint': q&=np.abs(np.abs(p[:,0])-g.HOOD_SIDE(p[:,2])-.1)>.75
        if q.any(): w=p[q]; print('outside',k,i,q.sum(),'worst %.2f'%f[q].max(),w.min(0).round(1),w.max(0).round(1))
print(n,'triangles',g.write('bay.glb',car),'%.0f s'%(time.time()-t))
