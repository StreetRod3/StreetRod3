import numpy as np, sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from cams import look,proj,N,S,K
# name: (guess in engine units, how far it may stray in inches)
P={'P0':((-.62,Y:=1.285,1.165),(4,.6,.6)),'P1':((.05,Y,1.165),(4,.6,.6)),'P2':((.73,Y,1.165),(4,.6,.6)),
 'D0':((-.73,-Y,1.165),(4,.6,.6)),'D1':((-.05,-Y,1.165),(4,.6,.6)),'D2':((.62,-Y,1.165),(4,.6,.6)),
 'cap':((-1.08,.1,1.648),(3,2,1.5)),'rim':((-1.08,.1,1.44),(3,2,1.5)),
 'cd0':((-.3,-.5,1.1),(2.5,2,1)),'cd1':((.186,-.5,1.1),(2.5,2,1)),'cp0':((-.186,.5,1.1),(2.5,2,1)),'cp1':((.3,.5,1.1),(2.5,2,1)),
 'dfo':((-1.186,-1.185,.689),(.5,.5,.5)),'dfi':((-1.186,-.757,1.117),(.5,.5,.5)),'dri':((1.073,-.757,1.117),(.5,.5,.5)),
 'pfi':((-1.073,.757,1.117),(.5,.5,.5)),'pfo':((-1.073,1.185,.689),(.5,.5,.5)),'wt':((-1.15,.767,1.029),(1,1,1)),'wl':((-1.15,.84,.744),(1,1,1))}
OB={'front':dict(P0=(462,391),P1=(495,334),P2=(517,280),D0=(1245,395),D1=(1197,330),D2=(1161,280),cap=(859,252),rim=(859,317),cd1=(950,252),cd0=(968,300)),
 'left':dict(D0=(1076,544),D1=(1150,484),D2=(1209,435),cap=(707,272),rim=(710,322),cd0=(932,372),cd1=(1001,336),dfo=(992,657),dfi=(880,545),dri=(1157,362)),
 'right':dict(P1=(540,500),P0=(642,557),cp1=(646,325),cp0=(733,357),cap=(1015,250),rim=(1014,300),pfi=(850,537),pfo=(725,675),D2=(960,215),D1=(1055,240),D0=(1165,267),wt=(907,610),wl=(882,672))}
KN=list(P); IX={k:i for i,k in enumerate(KN)}; G=np.array([np.array(P[k][0])*K for k in KN]); SG=np.array([P[k][1] for k in KN],float)
SAMEF='same' in sys.argv
def un(p):
    o={n:(Ro.from_rotvec(p[7*i:7*i+3]).as_matrix(),p[7*i+3:7*i+6],p[(6 if SAMEF else 7*i+6)]*1000) for i,n in enumerate(N)}
    return o,p[21:].reshape(-1,3)
def err(o,X): return {n:proj(o[n],X[[IX[k] for k in OB[n]]])-np.array(list(OB[n].values()),float) for n in N}
def res(p):
    o,X=un(p); e=err(o,X)
    # the two covers are alike: same height and the same distance out
    sym=[X[IX['P%d'%i]][j]-s*X[IX['D%d'%i]][j] for i in range(3) for j,s in ((1,-1),(2,1))]+[X[IX['P%d'%i]][0]-X[IX['D%d'%(i)]][0]-0.98 for i in range(3)]
    return np.r_[np.concatenate([e[n] for n in N]).ravel()/2,((X-G)/SG).ravel(),np.array(sym)/.2]
if __name__=='__main__':
    best=None
    for d in (1.0,1.6):
        p=[]
        for n in N:
            c=np.array(S[n],float)*d; p+=[*Ro.from_matrix(look(c,(0,0,8))).as_rotvec(),*c,1.7*d]
        r=least_squares(res,np.r_[p,G.ravel()],loss='soft_l1',max_nfev=300,x_scale='jac'); print(d,round(r.cost,1))
        if best is None or r.cost<best.cost: best=r
    np.save('ba.npy',best.x); o,X=un(best.x); e=err(o,X)
    for n in N: print(n,'f %.0f'%o[n][2],'at',o[n][1].round(1),'rms px %.1f'%np.sqrt((e[n]**2).mean()),' '.join(f'{k}:{a:.0f},{b:.0f}' for k,(a,b) in zip(OB[n],e[n]) if abs(a)+abs(b)>4))
    for k in KN: print(k,X[IX[k]].round(1),'moved',(X[IX[k]]-G[IX[k]]).round(1))
