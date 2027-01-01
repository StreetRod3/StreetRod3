# Everything together: cameras, engine, bay hardware, and where the finished body sits on the engine
import numpy as np, ba, ba2, fold, sys
from cams import proj,N
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
H=np.load('body.npz')['hood:paint'].reshape(-1,3)
zz=np.arange(28,80.1,1.); E=[]
for q in zz:
    v=H[np.abs(H[:,2]-q)<.7]; m=v[:,0].max(); k=v[v[:,0]>m-.5]; E.append((m+.1,k[:,1].max()-.05,q))
E=np.array(E); n2=len(ba2.p0)+ba2.X0.size
CORNER={'front':(118,18)}       # the back end of the passenger's fold
def eng(b,q):
    "body inches (x driver, y up, z ahead) -> engine inches"
    b=np.asarray(b,float); Yc,Ze,ti,xo,ro,sc=q; e=np.c_[Ze-b[:,2],-b[:,0]+xo,b[:,1]-Yc]*sc
    return e@Ro.from_euler('yx',[ti,ro],degrees=True).as_matrix().T
def body(e,q):
    Yc,Ze,ti,xo,ro,sc=q; u=np.asarray(e,float)@Ro.from_euler('yx',[ti,ro],degrees=True).as_matrix()/sc; return np.c_[xo-u[:,1],u[:,2]+Yc,Ze-u[:,0]]
def near(P,L):
    a,b=L[:-1],L[1:]; d=b-a; t=np.clip(((P[:,None]-a)*d).sum(-1)/(d*d).sum(-1),0,1); c=a+t[...,None]*d-P[:,None]; i=np.hypot(*c.transpose(2,0,1)).argmin(1); j=np.arange(len(P))
    m=np.c_[-d[i,1],d[i,0]]/np.hypot(*d[i].T)[:,None]; return (c[j,i]*m).sum(1)
def folds(o,q):
    r={}
    for (n,s),P in fold.LINES.items():
        b=E*[1 if s=='D' else -1,1,1]; r[n]=near(P,proj(o[n],eng(b,q)))
    return r
PR=np.array([20.,55,-4,0,0,1.]); SD=np.array([8,1.5,3,.4,.5,.03])
SEAL={'left':np.array([(1185,7),(1290,30),(1400,56),(1500,84),(1597,111)],float),'right':np.array([(2,102),(100,73),(200,43),(300,13),(340,1)],float)}
R=[]
for x in np.arange(0,28,2.):
    v=H[np.abs(H[:,0]-x)<.6]; i=v[:,2].argmin(); R.append((x,v[i,1]-.7,v[i,2]+.6))
R=np.array(R); R=np.vstack([R[:0:-1]*[-1,1,1],R])
def seal(o,q): return np.concatenate([near(SEAL[n],proj(o[n],eng(R,q))) for n in SEAL])
TZ=np.arange(34,91,3.); TY=np.array([H[(np.abs(H[:,2]-v)<1.5)&(np.abs(H[:,0])<3)][:,1].max() for v in TZ])
def room(X,q):
    "how far the radiator cap and the shroud stand above the closed hood's underside"
    b=body(X[[ba2.KB.index(k) for k in('radcap','ribtop','notch')]],q); return np.maximum(b[:,1]-(np.interp(b[:,2],TZ,TY)-np.array([.7,1.,1.])),0)
def res(p):
    o,X=ba2.un(p[:n2]); q=p[n2:]; f=folds(o,q)
    return np.r_[ba2.res(p[:n2]),np.concatenate([f[k] for k in f])/3,(q-PR)/SD,room(X,q)/.15]
if __name__=='__main__':
    best=None
    for Ze in (55,):
        s=PR.copy(); s[1]=Ze
        r=least_squares(res,np.r_[np.load('ba2.npy'),s],loss='soft_l1',x_scale='jac',max_nfev=60); print(Ze,round(r.cost,2),r.x[n2:].round(2))
        if best is None or r.cost<best.cost: best=r
    np.save('ba3.npy',best.x); p=best.x; o,X=ba2.un(p[:n2]); q=p[n2:]
    print('crank centre height %.1f, block middle z %.1f, tilt %.1f deg, aside %.2f, roll %.2f, scale %.3f'%tuple(q))
    for n in N: print(n,'f %.0f'%o[n][2],'fold px rms %.1f max %.1f'%((lambda e:(np.sqrt((e**2).mean()),np.abs(e).max()))(folds(o,q)[n])))
    for k,x,b in zip(ba2.KB,X,body(X,q)): print('%-9s'%k,'body x %.1f y %.1f z %.1f'%tuple(b),' '.join('%.0f'%(np.abs(proj(o[n],[x])[0]-np.array(u)).max()) for n,u in ba2.B[k].items()))
    _,A=ba.un(p[:21+3*ba2.nE]); print('engine moved',dict(zip(ba.KN,np.abs(A-ba.G).max(1).round(1))))
    print('seal px',seal(o,q).round(1))
    print('fold corner', proj(o['front'],eng(E[:1]*[-1,1,1],q)).round(), 'seen 118,18')
