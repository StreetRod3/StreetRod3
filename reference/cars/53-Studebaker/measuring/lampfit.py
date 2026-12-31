import numpy as np
from scipy.optimize import least_squares
from camcmp import pr,F,P
glass={'23':(647,742,None,637),'21':(949,1021,None,615),'34':(1147,1248,581,678),'22':(1471,None,None,449),'6':(527,576,None,705),'7':(975,1033,None,716)}   # left right top bottom
foot={'23':(None,780,455,656),'21':(914,None,442,631),'34':(1132,1259,559,686),'22':(1438,None,None,461),'6':(None,594,619,715),'7':(956,None,622,725)}
a=np.linspace(0,2*np.pi,240,endpoint=False)
def ring(p,n):
    x,y,z,rx,ry,lean,yaw=p; s=-1 if n in('21','7') else 1; u,v=rx*np.cos(a),ry*np.sin(a); return np.c_[x+u,y+v,z+lean*v+yaw*u]*[s,1,1]
def fit(obs,p0,cams,prior):
    def res(p):
        r=[]
        for n,o in obs.items():
            q=pr(cams[n],ring(p,n)); e=(q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()); r+=[(a-b) for a,b in zip(e,o) if b is not None]
        return np.r_[r,(p-p0)*prior]
    return least_squares(res,p0,loss='soft_l1',x_scale=[1,1,1,1,1,.1,.1]),res
for name,cams in (('frcam',F),):
    for t,obs,p0 in (('glass',glass,np.array([29.95,29.65,84,3.5,3.5,.155,0])),('foot',foot,np.array([30.05,29.82,82.9,4.58,4.97,.0,0]))):
        pr0=np.array([.01,.01,.01,.3,.3,1,3]); r,res=fit(obs,p0,cams,pr0); print(name,t,r.x.round(2),'err px',np.abs(res(r.x)[:-7]).round(1).tolist())
