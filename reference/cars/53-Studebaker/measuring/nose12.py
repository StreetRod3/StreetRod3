import sys,re,pickle,numpy as np
from scipy.optimize import least_squares
T='../../../../tools/starliner_shape.py'; sys.path.insert(0,T.rsplit('/',1)[0]); import starliner_shape as sh
sys.argv=[a for a in sys.argv]; go='go' in sys.argv
from scipy.interpolate import CubicSpline
def dense(k,closed,n=60):
    if closed: k=np.vstack([k,k[:1]])
    s=np.r_[0,np.cumsum(np.sqrt(np.linalg.norm(np.diff(k,axis=0),axis=1)))]; return CubicSpline(s,k,bc_type='periodic' if closed else 'natural')(np.linspace(0,s[-1],n))
import make_starliner_grille as gr
F=gr.on_car(gr.O)[::7].copy(); A=dense(np.array([(0,10.6,89.0),(6,10.75,88.6),(12.6,11,87.8),(21,11.35,86.3),(27,11.6,84.7),(30.5,11.8,82.6)],float),False)
def skin(W):
    z=np.linspace(66,97,1241); o=[]
    for x,y in W[:,:2]:
        v=np.where(sh.field(np.full(1241,x),np.full(1241,y),z)<0)[0]; o.append(z[v[-1]] if len(v) else np.nan)
    return np.array(o)
print('frame z - skin z',(F[::4,2]-skin(F[::4])).round(1)); print('apron z - skin z',(A[::6,2]-skin(A[::6])).round(1),A[::6,0].round(0))
N0=sh.nose_sheet.values.copy(); G=[np.arange(12,22,.5)]
Tg=F-[0,0,.22]; Ta=A.copy()
# what must not move: the nose above the grilles and round the lamps, and the crest
keep=np.array([(x,y) for x in (0,2,5,9,14,19,24) for y in (28,29,31,33)]+[(0,24),(0,26)],float); kz=skin(keep); keep=np.c_[keep,kz]; keep=keep[~((keep[:,0]>15)&(keep[:,1]<30))]
Ts=np.array([(x+dx,y,z) for x,y,z in ((21.5,25.55,83.85),(21.56,26.2,82.85),(21.62,26.7,82.05),(21.68,27.4,81.1)) for dx in (-.7,.7)])
print('seam before',(Ts[:,2]-skin(Ts)).round(2))
from scipy.interpolate import CubicSpline as CS_
plan=np.array([(0, 94.9), (5.1, 94.25), (11.5, 93.23), (18.3, 92.06), (25.24, 90.65), (30.8, 88.9), (34.4, 86.2), (35.8, 82.7), (36.1, 78.8), (35.9, 75.8), (35.7, 74.4)])
pc=CS_(np.linspace(0,1,11),plan); u=np.linspace(.44,.86,16); w=pc(u,1); w=np.stack([-w[:,1],w[:,0]],1)/np.linalg.norm(w,axis=1,keepdims=True)
ins=np.maximum(1.42-1.29*u,.35)+.3
B=np.array([(q[0],y,q[1]) for y in (14.5,15.5,16.5,17.5,18.3) for q in pc(u)-w*0+(-w)*ins[:,None]*np.sign((w*[1,1]).sum(1))[:,None]])
T0=np.array([2.6,1.8,.55,0.0]); TY=np.array([13,15.5,18,19.6])
print('through the bumper before',(sh.field(*B.T).clip(None,0)).min().round(2))
def ap(p):
    sh.nose_sheet=sh.Sheet(sh.NOSE_X,sh.NOSE_Y,N0+p.reshape(N0.shape))
def res(p):
    ap(p); d=p.reshape(N0.shape); f=lambda W:sh.field(*W.T)
    return np.r_[f(Ts)*1.2,f(Tg)*1.5,f(Ta)*1.0,f(keep)*2,np.minimum(f(B),0)*2.5,(np.diff(d,2,axis=0)*.12).ravel(),(np.diff(d,2,axis=1)*.12).ravel(),p*.05]
r=least_squares(res,np.zeros(N0.size),max_nfev=12); ap(r.x)
print('after: frame',(Tg[::4,2]-skin(Tg[::4])).round(2)); print('bumper after',(sh.field(*B.T).clip(None,0)).min().round(2)); print('apron',(Ta[::6,2]-skin(Ta[::6])).round(2)); print('seam after',(Ts[:,2]-skin(Ts)).round(2)); print('kept',np.abs(sh.field(*keep.T)).max().round(2))
print((r.x.reshape(N0.shape)).round(1))
if go:
    s=open(T).read(); m=re.search(r'nose_sheet = Sheet\(NOSE_X, NOSE_Y, \[\n(.*?)\n\]\)',s,re.S)
    s=s[:m.start(1)]+'\n'.join('    ['+', '.join('%.2f'%q for q in row)+'],' for row in sh.nose_sheet.values)+s[m.end(1):]; open(T,'w').write(s); print('written')

