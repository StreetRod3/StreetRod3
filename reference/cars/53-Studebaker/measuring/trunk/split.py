import numpy as np, sys
from cam import *
A,B=np.load('ring_white.npy'),np.load('ring_rim.npy'); S=edge(); M=S*[-1,1,1]; K=back(np.linspace(-23.5,23.5,90))
def look(c,t):
    f=np.array(t,float)-c; f/=np.linalg.norm(f); q=np.cross(f,[0,1,0]); q/=np.linalg.norm(q); return np.array([q,np.cross(f,q),f])
rms=lambda e:np.sqrt((e**2).mean()).round(1)
def go(use,f=None,rw=11.40,hw=2.86,free=False):
    best=None
    for d in (1.0,1.5):
        c=np.array([0,30+35*d,-100-28*d]); p=np.r_[Ro.from_matrix(look(c,(0,24,-82))).as_rotvec(),c,1.4*d,-9,25,-86,0,0]
        def R(p):
            q=p.copy()
            if f: q[6]=f
            o=[near(np.array(SKIN['L'],float),proj(q,S)),near(np.array(SKIN['R'],float),proj(q,M)),near(np.array(SKIN['B'],float),proj(q,K)),near(A,proj(q,circle(q[7:],rw,hw)),True),near(B,proj(q,circle(q[7:],8.21,3.05)),True)]
            return o
        def res(p):
            o=R(p); e=[]
            if 'o' in use: e+=[np.r_[o[0],o[1],o[2]]*2]
            if 's' in use: e+=[np.r_[o[3],o[4]]/2]
            e+=[(p-np.r_[p[:0],P0])*W]; return np.concatenate(e)
        P0=p.copy(); W=np.r_[np.full(6,1e-4),.3,np.full(5,1e-4)] if 's' in use and 'o' in use else np.r_[np.full(6,1e-3),.3,np.full(3,1e-3 if 's' in use else 1),np.full(2,1e-3)]
        if use=='s': W[3:6]=1e-3; W[7:10]=[.5,.5,.5]; W[10:12]=3
        x=least_squares(res,p,x_scale='jac',max_nfev=200)
        if best is None or x.cost<best[0]: best=(x.cost,x.x,[rms(e) for e in R(x.x)])
    print(use,f,rw,hw,'cost %.0f'%best[0],'rms L R B white rim',best[2],'cam',best[1][3:7].round(2),'spare',best[1][7:].round(2)); return best
if __name__=='__main__':
    go('s'); go('o'); go('os')
    for f in (1.6,2.0,2.6): go('os',f)
