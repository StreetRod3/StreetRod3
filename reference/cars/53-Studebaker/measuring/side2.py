import sys,re,numpy as np
from scipy.optimize import least_squares
from side import L,P,sh
Y=np.array([36,40,44,49,53,57.]); Z=np.array([-40,-32,-10,8,20.]); Zall=np.array([-64,-57,-48,-40,-32,-10,8,20.]); IN0=np.array([6.24,4.37,2.31,1.01,.83,.99,.12,.3])
def ap(p):
    sh.GLASS_SIDE=sh.line(*zip(Y,p[:6])); i=IN0.copy(); i[3:]=p[6:]; sh.PILLAR_IN=sh.line(*zip(Zall,i))
gy=np.linspace(37.5,55,36); 
def W(zs):
    y,z=np.meshgrid(gy,zs); lo=np.full(y.shape,14.); hi=np.full(y.shape,40.)
    ok=sh.field(lo.ravel(),y.ravel(),z.ravel()).reshape(y.shape)<0
    for _ in range(16):
        m=(lo+hi)/2; n=sh.field(m.ravel(),y.ravel(),z.ravel()).reshape(y.shape)<0; lo=np.where(n,m,lo); hi=np.where(n,hi,m)
    return np.where(ok,lo,0),y,z
def sil(n,side,zs,lip):
    w,y,z=W(zs); q=P[n]; X=np.stack([side*(w+lip),y,z],-1); d=(X-q['c'])@np.array(q['R']).T; u=800+q['f']*d[...,0]/d[...,2]; v=533.5+q['f']*d[...,1]/d[...,2]
    left = (u.mean()<800); return u,v,left
def res(p,full=False):
    ap(p); r=[]
    for k,q in L.items():
        n=k[:2]; side={'34L':-1,'34R':1,'35L':1}[k]
        u,v,left=sil(n,side,np.arange(-30,17,3.) if n=='34' else np.arange(-34,1,3.),0 if n=='34' else .45)
        for a,b in (q[1:] if n=='34' else q):
            c=[np.interp(b,v[i][::-1],u[i][::-1]) for i in range(len(u))]; e=min(c) if left else max(c); r.append((e-a)*(1 if left else -1))
    r=np.array(r)
    if full: return r
    g=p[:6]; s=np.diff(g)/np.diff(Y); return np.r_[r,np.diff(s)*60,np.maximum(np.diff(s),0)*200,(p[6:]-IN0[3:])*1.0,np.diff(p[6:],2)*.5]
p0=np.r_[29.6,28.9,28.0,26.8,25.8,24.8,IN0[3:]]
print('now ',res(np.r_[29.49,28.6,27.87,26.74,27.39,27.82,IN0[3:]],True).round(1))
r=least_squares(res,p0,max_nfev=25); print('after',res(r.x,True).round(1)); print(r.x.round(2))
if 'go' in sys.argv:
    T='../../../../tools/starliner_shape.py'; s=open(T).read(); f=lambda k,v:'line('+', '.join('(%g, %.2f)'%q for q in zip(k,v))+')'
    s=re.sub(r'^GLASS_SIDE = .*$','GLASS_SIDE = '+f(Y,r.x[:6])+'      # one even lean from the belt to the gutter',s,flags=re.M); i=IN0.copy(); i[3:]=r.x[6:]
    s=re.sub(r'^PILLAR_IN = .*$','PILLAR_IN = '+f(Zall,i),s,flags=re.M); open(T,'w').write(s); print('written')
