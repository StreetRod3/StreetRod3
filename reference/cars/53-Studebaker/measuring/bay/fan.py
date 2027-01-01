"""How far every part of the 232 stays from the shroud's face, and what comes through it."""
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys; sys.path.insert(0,str(ROOT)+'/tools')
import numpy as np, json, eng, starliner_to_glb as g, starliner_bay as b
from matplotlib.path import Path
J=json.load(open('cams.json'))['engine']; M=np.array(J['M']); print('scale',np.linalg.norm(M[:,0]),eng.K); t=np.array(J['t'])*[0,1,1]
low,high=b.front([1,31.55,80.25]),b.front([1,38.05,73.4]); w=high-low; w[0]=0; w/=np.linalg.norm(w); o=np.array([0,-w[2],w[1]]); o*=np.sign(o[2])
F=Path(b.FACE); base=np.array([0,low[1],low[2]])
for s,MM in (("at the photos' size",M),("at the game's size",M*eng.K/np.linalg.norm(M[:,0]))):
    print(s)
    for k,v in eng.load('engine-studebaker-232').items():
        p=v.reshape(-1,3)@MM.T+t; d=(p-base)@o; q=np.c_[p[:,0],(p-base)@w]; m=F.contains_points(q)
        if m.any() and d[m].max()>-1.5: i=np.flatnonzero(m)[d[m].argmax()]; print('  %-28s in front of the face by %.2f'%(k,d[i]),p[i].round(1))
