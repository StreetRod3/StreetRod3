# Where the three engine bay photos were taken from, in the engine's own frame (inches)
import numpy as np, json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
K=4.5/0.5193
CAP=(-1.08,.1615,1.648); RIM=(-1.08,.1615,1.44)
CD=[(-.299,-.55,1.108),(.186,-.55,1.108)]; CP=[(-.186,.55,1.108),(.299,.55,1.108)]
Y,Z=1.285,1.165
PT={'front':[('P0',(462,391)),('P1',(495,334)),('P2',(517,280)),('D0',(1245,395)),('D1',(1197,330)),('D2',(1161,280)),(CAP,(859,252)),(RIM,(859,317)),(CD[1],(950,252)),(CD[0],(968,300))],
 'left':[('D0',(1076,544)),('D1',(1150,484)),('D2',(1209,435)),(CAP,(707,272)),(RIM,(710,322)),(CD[0],(932,372)),(CD[1],(1001,336)),((-1.186,-1.185,.689),(992,657)),((-1.186,-.757,1.117),(880,545)),((1.073,-.757,1.117),(1157,362))],
 'right':[('P1',(540,500)),('P0',(642,557)),(CP[1],(646,325)),(CP[0],(733,357)),(CAP,(1015,250)),(RIM,(1014,300)),((-1.073,.757,1.117),(850,537)),((-1.073,1.185,.689),(725,675)),('D2',(960,215)),('D1',(1055,240)),('D0',(1165,267)),((-1.15,.767,1.029),(907,610)),((-1.15,.84,.744),(882,672))]}
N=['front','left','right']
def look(c,t):
    f=np.array(t,float)-c; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); return np.array([r,np.cross(f,r),f])   # right, down, forward; engine axes are left-handed-looking but consistent
# engine x back,y passenger,z up is right-handed seen from front? front camera: looking +x, right is -y
S={'front':(-55,0,60),'left':(-40,-45,55),'right':(-40,45,55)}
def unpack(p):
    o={}
    for i,n in enumerate(N):
        q=p[7*i:7*i+7]; o[n]=(Ro.from_rotvec(q[:3]).as_matrix(),q[3:6],q[6]*1000)
    return o,p[21:27]
def proj(cam,X):
    R,c,f=cam; q=(np.asarray(X,float)-c)@R.T; return np.c_[800+f*q[:,0]/q[:,2],533.5+f*q[:,1]/q[:,2]]
def world(k,nx):
    if isinstance(k,str):
        s=1 if k[0]=='P' else -1; return np.array([nx[int(k[1])+(0 if s>0 else 3)],s*Y*K,Z*K])
    return np.array(k)*K
def res(p,raw=False):
    o,nx=unpack(p); r=[]
    for n in N:
        X=np.array([world(k,nx) for k,_ in PT[n]]); r.append(proj(o[n],X)-np.array([u for _,u in PT[n]],float))
    if raw: return r
    return np.r_[np.concatenate(r).ravel()/3,(p[[6,13,20]]-2.0)/0.8]
if __name__=='__main__':
    best=None
    for d in (1.0,1.5,2.2):
        p=[]
        for n in N:
            c=np.array(S[n],float)*d; p+=[*Ro.from_matrix(look(c,(0,0,8))).as_rotvec(),*c,1.5*d]
        p+=[-5,1,6,-6,0,5]
        r=least_squares(res,p,loss='soft_l1',max_nfev=400); print(d,r.cost)
        if best is None or r.cost<best.cost: best=r
    np.save('cams.npy',best.x); o,nx=unpack(best.x); print('nuts',nx.round(2))
    for n,e in zip(N,res(best.x,True)):
        print(n,'f %.0f'%o[n][2],'at',o[n][1].round(1)); print('  ',' '.join(f"{k if isinstance(k,str) else '*'}:{a:.0f},{b:.0f}" for (k,_),(a,b) in zip(PT[n],e)))
