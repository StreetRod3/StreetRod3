from solve4 import *
from concurrent.futures import ProcessPoolExecutor
def go6(a,b,zc,yc):
    c=np.array([0,65,-128]); P0=np.r_[Ro.from_matrix(look(c,(0,24,-82))).as_rotvec(),c,1.6,-10.5,yc,zc,a,b,11.5,3.7,0.0]
    W=np.r_[np.full(6,1e-4),.1,1e-4,20,20,400,400,1.0,2.0,4]
    def R(p):
        q=p; return [near(np.array(SKIN['L'],float),proj(q,S)),near(np.array(SKIN['R'],float),proj(q,M)),near(np.array(SKIN['B'],float),proj(q,K0+[0,p[14],0])),near(A[::2],proj(q,circle(q[7:12],q[12],q[13],90)),True),near(B[::2],proj(q,circle(q[7:12],8.21,3.05,90)),True)]
    def res(p):
        o=R(p); return np.r_[np.r_[o[0],o[1],o[2]]*2,np.r_[o[3],o[4]]*.5,(p-P0)*W]
    x=least_squares(res,P0,x_scale='jac',max_nfev=70); return x.cost,x.x,[float(rms(e)) for e in R(x.x)]
jobs=[(a,b,-85.7,24.6) for a in (0.0,.04,.08) for b in (-.05,-.10)]
if __name__=='__main__':
    with ProcessPoolExecutor(6) as ex: out=list(ex.map(go6,*zip(*jobs)))
    for j,(c,x,r) in zip(jobs,out): print(j,'cost %.0f'%c,r,'cam',x[3:7].round(2),'spare',x[7:12].round(2),'ring',x[12:14].round(2),'sill %.2f'%x[14])
    np.save('s6.npy',np.array([o[1] for o in out]))
