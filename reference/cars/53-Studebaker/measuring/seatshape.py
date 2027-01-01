# The front seat backs' outer edge, stitching and groove against their traces in hyman-front-seat.png, in photo pixels
# (40 to the inch or so at the driver's shoulder). As it stands it measures the seats just as the module builds them;
# FIT=driver or FIT=passenger solves that seat's corner and back again from there and prints what would change.
exec(open('cabmeas.py').read())
import os
import starliner_interior as I
from scipy.optimize import least_squares
eye=np.array(B[3:6]); turned=Ro.from_rotvec(B[:3]).as_matrix()
def P(X): c=(X.reshape(-1,3)-eye)@turned.T; return np.c_[800+B[6]*1000*c[:,0]/c[:,2],533.5+B[6]*1000*c[:,1]/c[:,2]]
TRACE={'driver':dict(middle=(1200,430),wide=14,
  edge=[(975,300),(1000,242),(1030,200),(1062,175),(1100,161),(1125,160),(1152,167),(1180,181),(1215,205),(1260,232),(1305,257),(1345,281),(1380,302),(1408,332),(1424,372),(1426,415),(1412,465),(1408,480),(1400,500),(1381,542),(1360,586),(1340,626),(1320,668),(1300,706)],
  stitch=[(1105,700),(1130,640),(1160,580),(1185,530),(1206,495),(1228,455),(1245,415),(1257,375),(1262,340),(1268,310),(1282,292),(1300,284),(1320,284),(1336,291)],
  groove=[(1346,298),(1362,320),(1374,345),(1381,375),(1380,410),(1368,452),(1357,480),(1340,520),(1320,562),(1301,600),(1281,640),(1261,680)]),
 'passenger':dict(middle=(985,250),wide=10,
  edge=[(865,145),(882,109),(900,81),(922,64),(947.5,58),(970,63),(995,75),(1025,89),(1060,106),(1090,122),(1110,136),(1119,147),(1122,159)],
  stitch=[(940,335),(975,265),(1000,220),(1015,187),(1025,155),(1037,136),(1060,125),(1085,129)],
  groove=[(1057,111),(1080,126),(1092,145),(1092,161)])}
rim=lambda g:np.concatenate([g[:,0],g[-1,1:],g[::-1,-1][1:]])
def outline(pts,L,c,w):         # how far the seat reaches past each traced point, along the outline's normal
    L=np.array(L,float); t=np.gradient(L,axis=0); n=np.c_[t[:,1],-t[:,0]]; n/=np.linalg.norm(n,axis=1)[:,None]; n*=np.sign(((L-c)*n).sum(1))[:,None]; r=[]
    for u,m in zip(L,n):
        d=pts-u; a=np.abs(d@[-m[1],m[0]])<w; r.append((d[a]@m).max() if a.any() else -40)
    return np.array(r)
def near(line,L):
    line=np.concatenate([line[:-1]+(line[1:]-line[:-1])*t for t in np.linspace(0,1,5)]); return np.array([np.linalg.norm(line-u,axis=1).min() for u in np.array(L,float)])
# the two backs' own arguments, caught as seats() builds them
plump,puffed=I.plump,I.puffed; plumps,puffs=[],[]
class Nothing:
    def __getattr__(self,n): return lambda *a,**k:None
I.plump=lambda *a,**k:(plumps.append(a),plump(*a,**k))[1]; I.puffed=lambda *a,**k:(puffs.append(a),puffed(*a,**k))[1]
try: I.seats(Nothing())
except (TypeError,AttributeError): pass     # the parts after the backs want a real car
assert len(plumps)>1 and len(puffs)>1
I.plump,I.puffed=plump,puffed
def errors(n,a,shift=0.0):
    k=list(TRACE).index(n); T=TRACE[n]; x,y,at,be,_,xb=plump(*a); f,t=np.stack([x,y,at],2),np.stack([xb,y,be],2); ra,rb=rim(f),rim(t)
    wl=(I.BACK_WELT if k==0 else I.PASSENGER_WELT)(ra[:,1])+shift; st=puffed(ra,rb,wl,a[2],a[3],1.0); h=len(ra)//2
    pts=np.concatenate([P(f),P(t)]+[P(st(q)) for q in np.linspace(0,1,9)])
    return outline(pts,T['edge'],T['middle'],T['wide']),near(P(st(np.zeros(len(ra))))[h:],T['stitch']),near(P(st(wl))[h:],T['groove'])
def show(n,a,shift=0.0): print(n,*('\n  %-7s %s'%(w,v.round().astype(int).tolist()) for w,v in zip(('edge','stitch','groove'),errors(n,a,shift))))
for n,a in zip(TRACE,plumps): show(n,a)
if os.environ.get('FIT'):
    # top, the corner that shows, the crest ahead of the back, its reach, then the back's own shift at four heights. The back must not wave: one good-looking fit to the edge alone did.
    n=os.environ['FIT']; k=list(TRACE).index(n); a0=plumps[k]; RY=np.array([14,22,28,34,40.3]); YS=np.linspace(18,40.3,24)
    def build(q):
        a=list(a0); a[4]=a0[4]+q[0]; a[9]=(a0[9][0],a0[9][1]+q[1]); a[10]=(*a0[10][:5],a0[10][5]+q[2],a0[10][6]+q[3]); s=I.line(*zip(RY,np.r_[0,q[4:8]])); a[8]=lambda y:a0[8](y)+s(y); return a
    def res(q): a=build(q); e,s,g=errors(n,a,q[8]); return np.r_[e*.15,s*.09,g*.09,np.diff(a[8](YS),2)*14,q/np.array([.6,.5,.4,.5,.4,.4,.4,.4,.05])*.35]
    s=least_squares(res,np.zeros(9),bounds=([-1,-.8,-.8,-.6]+[-.6]*4+[-.07],[1,2,1,2]+[.6]*4+[.07]),diff_step=1e-2,max_nfev=10)
    print('fit: top %+.2f corner %+.2f crest %+.2f reach %+.2f, back at 22 28 34 40 in: %s, groove %+.2f'%(*s.x[:4],np.round(s.x[4:8],2).tolist(),s.x[8])); show(n,build(s.x),s.x[8])
