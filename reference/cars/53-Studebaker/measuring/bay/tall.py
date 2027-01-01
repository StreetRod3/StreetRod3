"""What of the engine stands above the closed hood."""
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys; sys.path.insert(0,str(ROOT)+'/tools')
import numpy as np, json, eng, starliner_to_glb as g, starliner_bay as b
b.HOOD_SIDE=g.HOOD_SIDE
J=json.load(open('cams.json'))['engine']; M=np.array(J['M']); M*=eng.K/np.linalg.norm(M[:,0]); t=np.array(J['t'])*[0,1,1]
for f,at in (('engine-studebaker-232',(0,0,0)),('carb-stromberg-ww',(-.046,0,1.152))):
    for k,v in eng.load(f).items():
        p=(v.reshape(-1,3)+at)@M.T+t; m=(np.abs(p[:,0])<24)&(p[:,2]>31)&(p[:,2]<88); 
        if not m.any(): continue
        h=p[m,1]-b.lid(p[m,0],p[m,2]); i=h.argmax()
        if h[i]>-.6: print('%-28s above the closed hood by %.2f'%(k,h[i]),p[m][i].round(1))
