# Cameras, engine and bay hardware together, and the finished body laid over them
import numpy as np, ba, tri3
from cams import proj,N
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
B={k:dict(v) for k,v in tri3.B.items()}; B['plugD0'].pop('right'); B['plugD1']=dict(right=(1174,27)); B['plugD2']=dict(right=(1344,118))
B={k:v for k,v in B.items() if len(v)>1}
KB=list(B); nE=len(ba.KN)
p0=np.load('ba.npy'); o0,_=ba.un(p0); X0=np.array([tri3.tri(B[k])[0] for k in KB])
def un(p):
    o,_=ba.un(p[:21+3*nE]); return o,p[21+3*nE:].reshape(-1,3)
def res(p):
    o,X=un(p); e=[proj(o[n],[X[KB.index(k)]])[0]-np.array(B[k][n]) for k in KB for n in B[k]]
    f=p[[6,13,20]]
    return np.r_[ba.res(p[:21+3*nE]),np.concatenate(e)/3,(f-f.mean())/.01]
if __name__=='__main__':
    r=least_squares(res,np.r_[p0,X0.ravel()],loss='soft_l1',x_scale='jac',max_nfev=200); np.save('ba2.npy',r.x); o,X=un(r.x)
    for n in N: print(n,'f %.0f'%o[n][2],o[n][1].round(1))
    for k,x in zip(KB,X): print('%-9s'%k,x.round(1),' '.join('%s %.0f'%(n[0],np.abs(proj(o[n],[x])[0]-np.array(u)).max()) for n,u in B[k].items()))
    _,E=ba.un(r.x[:21+3*nE]); print('engine points moved',np.abs(E-ba.G).max(1).round(1))
