import sys,re
src=open('gb.py').read().replace('off=np.cumsum([0]+[k.size for k in K0]); nk=off[-1]\n',''); exec(src.split("I={'frame'")[0])
sys.path.insert(0,'../../../../tools'); import starliner_shape as sh
exec('PT='+src.split('\nPT=')[1].split('\ndef parts')[0])      # PT, LM, pr, dense, near
from scipy.interpolate import RectBivariateSpline
gx,gy=np.linspace(0,35,71),np.linspace(18,28,41); zs=np.linspace(60,96,1201); Z=np.full((71,41),np.nan)
for i,x in enumerate(gx):
    f=sh.field(np.full((41,1),x),gy[:,None],zs[None]); k=(f<0); Z[i]=np.where(k.any(1),zs[k.shape[1]-1-k[:,::-1].argmax(1)],np.nan)
for i in range(71):
    if np.isnan(Z[i]).any(): Z[i]=Z[i-1]-1.2
SK=RectBivariateSpline(gx,gy,Z,s=2)
F0=np.array([(3.6,20.8),(7,20.5),(13,20.4),(20,20.3),(27,20.2),(31.5,20.1),(33.2,20.6),(33.7,22),(33,23.2),(29,23.8),(22,24.6),(15,25.1),(9,25.4),(6.6,25.2),(5.2,23.8),(4,22)])
P0=np.array([(0,93.6),(6,93.3),(12,92.6),(18,91.5),(24,90.3),(29,88.8),(33,86.2),(35,82.5),(35.8,78.5),(36.1,74.5)]); M=len(P0)
Y0=dict(top=np.linspace(20,18.3,M),crease=np.linspace(17.2,16.5,M),bottom=np.linspace(15.3,13.8,M),apron=np.linspace(10.4,12.5,M))
PT['seam']=((20.3,24.9,86.5),{'23':(895,217),'6':(880,43),'34':(898.2,-22.8)})
nF,nP=32,2*M-1
def un(v):
    i=0; o={}
    def take(n): nonlocal i; q=v[i:i+n]; i+=n; return q
    o['F']=F0+take(32).reshape(16,2); o['a']=take(4); p=P0.copy(); q=take(nP); p[0,1]+=q[0]; p[1:]+=q[1:].reshape(-1,2); o['P']=p
    o['Y']={k:Y0[k]+take(M) for k in Y0}; o['d']=take(8); o['b']=take(9).reshape(3,3)+[q[0] for q in PT.values()]; o['c']=take(10); return o
def curves(o,n=70):
    xy=dense(np.c_[o['F'],np.zeros(16)],True)[:,:2]; x,y=xy.T; a=o['a']; F=np.c_[xy,SK.ev(np.clip(x,0,35),np.clip(y,18,28))+a[0]+a[1]*(x-18)/15+a[2]*(y-22.5)/2.5+a[3]*((x-18)/15)**2]
    t=np.linspace(0,1,M); u=np.linspace(0,1,n); PP=CubicSpline(t,o['P'],bc_type=((1,(o['P'][1,0]*(M-1),0.)),'natural'))(u) if 0 else CubicSpline(t,o['P'])(u)
    g_=np.gradient(PP,axis=0); inw=np.stack([g_[:,1],-g_[:,0]],1); inw/=np.linalg.norm(inw,axis=1,keepdims=True)   # toward the car
    d=o['d']; D={'top':d[0]+d[1]*u,'crease':0*u,'bottom':d[2]+d[3]*u,'apron':d[4]+d[5]*u+d[6]*u*u}; C={'frame':F}
    for k in Y0: q=PP+inw*D[k][:,None]; C[k]=np.c_[q[:,0],CubicSpline(t,o['Y'][k])(u),q[:,1]]
    return C
SC=2500.
def res(v,full=False):
    o=un(v); C=curves(o); r=[]; rep={}
    for n,D in C.items():
        for s,Q in O[n].items():
            e=near(pr(s,D,o['c']),Q); rep[n+s]=round(float(np.sqrt((e**2).sum(1).mean())),1); r.append((e/np.sqrt(1+(e**2).sum(1,keepdims=True)/SC)).ravel()/1.2)
    for (n,(x,q)),p in zip(PT.items(),o['b']):
        for s,w in q.items(): r.append((pr(s,p[None],o['c'])[0]-g(s,'%f,%f'%w)[0])/1.5)
        L=C['frame' if n=='seam' else 'crease']; r.append(near(L,p[None])[0]/.12)
    r.append((pr('22',LM[0],o['c'])-LM[1]).ravel()/2.5)
    r+=[(v[:32]/12),np.diff(np.vstack([v[:32].reshape(16,2)]*2)[:18],2,axis=0).ravel()/1.,(o['a']-[.3,0,0,0])/[.5,.5,.4,.4]]
    r+=[np.diff(o['P']-P0,2,axis=0).ravel()/.8,(o['P']-P0).ravel()/12]+[np.diff(o['Y'][k]-Y0[k],2)/.35 for k in Y0]
    r.append((o['d']-[.5,0,.6,0,2.5,0,0,0])/[.6,.6,.8,.8,2,2,2,1])
    c=o['c']; r.append([c[2]/.01,c[3]/1.5,c[7]/60,c[8]/120,c[9]/.01])
    return (rep,o,C) if full else np.concatenate(r)
c0=np.array([.331,-.035,-.02,.53,71.8,191.3,7.959,145.4,34.9,-.004]); v=np.r_[np.zeros(32),.3,0,0,0,np.zeros(nP+4*M),.5,0,.6,0,2.5,0,0,0,np.zeros(9),c0]
xs=np.r_[np.ones(len(v)-10),.1,.1,.1,10,10,20,1,50,50,.02]; t=time.time()
q=least_squares(res,v,x_scale=xs,max_nfev=12); SC=36.; q=least_squares(res,q.x,x_scale=xs,max_nfev=14); rep,o,C=res(q.x,True)
print('%.0fs cost %.0f'%(time.time()-t,q.cost)); print(rep); print('a',o['a'].round(2),'d',o['d'].round(2),'cam',o['c'].round(3)); print('plan',o['P'].round(2).tolist()); print({k:y.round(2).tolist() for k,y in o['Y'].items()}); print('frame',o['F'].round(2).tolist()); print('points',o['b'].round(2).tolist())
import pickle; pickle.dump((rep,o,C),open('gb2.pkl','wb'))
from PIL import ImageDraw
col=dict(frame=(0,255,0),top=(0,255,255),crease=(255,255,0),bottom=(255,0,255),apron=(80,160,255)); T=[]
for s,bx in {'23':(280,540,930,920),'22':(860,440,1600,820),'6':(290,690,680,860),'34':(780,690,1360,900)}.items():
    z=900/(bx[2]-bx[0]); a=Image.open(f'user2/{s}.png').convert('RGB').crop(bx); a=a.resize((900,int(a.size[1]*z)),3); d=ImageDraw.Draw(a); f_=lambda U:[((u[0]-bx[0])*z,(u[1]-bx[1])*z) for u in U]
    for n in C:
        d.line(f_(pr(s,C[n],o['c'])),fill=col[n],width=1)
        for u in f_(O[n].get(s,[])): d.ellipse((u[0]-2,u[1]-2,u[0]+2,u[1]+2),outline=(0,0,0),fill=col[n])
    T.append(a)
H=max(T[0].size[1],T[1].size[1]); S=Image.new('RGB',(1810,H+max(T[2].size[1],T[3].size[1])+10))
for i,a in enumerate(T): S.paste(a,((i%2)*910,(i//2)*(H+10)))
S.save('gb.png')
