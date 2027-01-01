"""Where hyman-trunk-spare.png was taken from, with the spare's place: the lid opening's edge as the body has it, and the spare's two rings. -> cam.json"""
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys,json; sys.path.insert(0,str(ROOT)+'/tools')
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
import starliner_shape as shape, starliner_to_glb as g
im=np.asarray(Image.open(str(ROOT)+'/reference/cars/53-Studebaker/photos/hyman-trunk-spare.png').convert('RGB'),float)
def rings():
    "whitewall to black, and whitewall to red, along rays from the middle of the spare"
    c=np.array([1178.,572.]); A=[];B=[]
    cream=lambda p:(p[:,0]>150)&(p[:,1]>130)&(p[:,2]>90)
    for a in np.radians(np.arange(0,360,3)):
        r=np.arange(120,520,.5); q=c+np.c_[np.cos(a)*r,np.sin(a)*r]; ok=(q[:,0]<1597)&(q[:,1]<1060)&(q[:,1]>3); q=q[ok]; p=im[q[:,1].astype(int),q[:,0].astype(int)]; m=cream(p)
        run=np.convolve(m,np.ones(41),'same')>34
        if run.any():
            i=np.flatnonzero(run); w=np.flatnonzero(m[:i[0]+1]); s=i[0]
            while s>0 and m[max(0,s-4):s].any(): s-=1
            e=i[-1]
            while e<len(m)-5 and m[e+1:e+5].any(): e+=1
            B.append(q[s]);
            if e<len(m)-6: A.append(q[e])
    return np.array(A),np.array(B)
SKIN={'L':[(0,91),(29,44),(53,6)],'R':[(1600,178),(1549,90),(1508,34)],'B':[(0,1046),(100,1062.5),(1600,1027.5),(1500,1050),(1425,1065)]}
def edge():
    "the opening's edge on the skin: driver's side, and across the back"
    z=np.linspace(-66,-99.5,80); x=g.LID_SIDE(z)+g.GAP; side=np.c_[x,shape.top(x,z),z]
    return side
def back(x,y=22.2-g.GAP):
    z=np.full(len(x),-95.0)
    lo,hi=np.full(len(x),-108.),np.full(len(x),-90.)
    for _ in range(30):
        m=(lo+hi)/2; i=shape.field(np.abs(x),np.full(len(x),y),m)<0; hi=np.where(i,m,hi); lo=np.where(i,lo,m)
    return np.c_[x,np.full(len(x),y),hi]
def proj(p,X):
    R=Ro.from_rotvec(p[:3]).as_matrix(); q=(X-p[3:6])@R.T; return np.c_[800+p[6]*1000*q[:,0]/q[:,2],533.5+p[6]*1000*q[:,1]/q[:,2]]
def circle(s,r,h,n=180):
    "s: middle of the wheel (3), lean (2); h up along its axle"
    N=np.array([s[3],1,s[4]]); N/=np.linalg.norm(N); u=np.cross(N,[0,0,1]); u/=np.linalg.norm(u); v=np.cross(N,u); a=np.linspace(0,2*np.pi,n,endpoint=False)[:,None]
    return s[:3]+N*h+r*(np.cos(a)*u+np.sin(a)*v)
def near(pts,poly,shut=False):
    "signed-ish distance from points to a polyline"
    a=poly; b=np.roll(poly,-1,0)
    if not shut: a,b=a[:-1],b[:-1]
    d=b-a; t=np.clip(((pts[:,None]-a)*d).sum(2)/np.maximum((d*d).sum(1),1e-9),0,1); e=pts[:,None]-(a+t[...,None]*d); l=np.hypot(*e.T).T; i=l.argmin(1); k=np.arange(len(pts)); return np.sign(e[k,i,0]*d[i,1]-e[k,i,1]*d[i,0])*l[k,i]
if __name__=='__main__':
    A,B=np.load('ring_white.npy'),np.load('ring_rim.npy'); print('ring points',len(A),len(B)); S=edge(); M=S*[-1,1,1]; K=back(np.linspace(-23.5,23.5,90))
    def res(p,raw=False):
        c,s=p[:7],p[7:12]
        o=[near(np.array(SKIN['L'],float),proj(c,S)),near(np.array(SKIN['R'],float),proj(c,M)),near(np.array(SKIN['B'],float),proj(c,K)),near(A,proj(c,circle(s,11.40,2.86)),True),near(B,proj(c,circle(s,8.21,3.05)),True)]
        if raw: return o
        return np.r_[o[0]*2,o[1]*2,o[2]*2,o[3]/3,o[4]/3,(p[6]-1.9)*2, p[10:12]*10]
    def look(c,t):
        f=np.array(t,float)-c; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); return np.array([r,np.cross(f,r),f])
    best=None
    for d in (1,1.5):
        for h in (35,):
            c=np.array([0,30+h*d,-100-28*d]); p=np.r_[Ro.from_matrix(look(c,(0,24,-82))).as_rotvec(),c,1.4*d,-8,26,-85,0,0]
            r=least_squares(res,p,loss='soft_l1',x_scale='jac',max_nfev=150); print(d,h,round(r.cost,1),r.x[3:].round(2))
            if best is None or r.cost<best.cost: best=r
    for n,e in zip(('left','right','back','whitewall','rim'),res(best.x,True)): print('%-10s rms %.1f worst %.1f px'%(n,np.sqrt((e**2).mean()),np.abs(e).max()))
    json.dump(dict(p=best.x.tolist()),open('cam.json','w'))
