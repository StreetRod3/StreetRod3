# Measuring the bay in body inches (x driver, y up, z ahead) from the solved photos
import numpy as np, json
from scipy.optimize import least_squares
C=json.load(open('cams.json'))['cams']
def proj(n,X):
    c=C[n]; q=(np.atleast_2d(np.asarray(X,float))-c['c'])@np.array(c['R']).T; return np.c_[800+c['f']*q[:,0]/q[:,2],533.5+c['f']*q[:,1]/q[:,2]]
def ray(n,uv):
    c=C[n]; u=np.atleast_2d(np.asarray(uv,float)); d=np.c_[(u[:,0]-800)/c['f'],(u[:,1]-533.5)/c['f'],np.ones(len(u))]@np.array(c['R']); return np.array(c['c']),d/np.linalg.norm(d,axis=1)[:,None]
def tri(ob):
    A=np.zeros((3,3)); b=np.zeros(3)
    for n,u in ob.items():
        o,d=ray(n,u); P=np.eye(3)-np.outer(d[0],d[0]); A+=P; b+=P@o
    x=np.linalg.solve(A,b); r=least_squares(lambda x:np.concatenate([proj(n,x)[0]-u for n,u in ob.items()]),x); return r.x,np.abs(r.fun).max()
def on(n,uv,plane):
    "where the pixels' rays meet the plane (point, normal)"
    o,d=ray(n,uv); p,m=map(np.asarray,plane); return o+d*(((p-o)@m)/(d@m))[:,None]
def stereo(a,A,b,B,step=40):
    "two traces of one line: 3D points along A"
    A=np.array(A,float); B=np.array(B,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(A,axis=0).T))]; s=np.arange(0,t[-1]+1,step); out=[]
    t2=np.r_[0,np.cumsum(np.hypot(*np.diff(B,axis=0).T))]; s2=np.linspace(0,t2[-1],400); D=np.c_[np.interp(s2,t2,B[:,0]),np.interp(s2,t2,B[:,1])]
    for q in s:
        u=(np.interp(q,t,A[:,0]),np.interp(q,t,A[:,1])); o,d=ray(a,u); k=np.linspace(15,90,300); L=proj(b,o+k[:,None]*d); e=np.hypot(*(L[:,None]-D[None]).transpose(2,0,1)); i,j=np.unravel_index(e.argmin(),e.shape)
        if e[i,j]<3: x,_=tri({a:u,b:D[j]}); out.append(x)
    return np.array(out)
