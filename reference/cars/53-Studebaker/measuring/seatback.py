# The driver's seat back: its face, the arch and the pleats, from their pixels in hyman-front-seat.png. W is how hard the arch is pulled toward the seat's middle.
exec(open('cabmeas.py').read())
import starliner_interior as I
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
PL=[[(1042,331),(1020,360),(1000,395),(975,440)],[(1057,349),(1030,385),(1000,430),(980,475),(960,530)],[(1078,371),(1050,405),(1020,450),(1000,490),(975,560)],
    [(1095,400),(1065,440),(1035,490),(1010,550),(985,615)],[(1105,449),(1080,480),(1055,525),(1030,575),(1000,640),(975,700)]]
EDGE=[(965,395),(978,378),(995,352),(1010,335),(1030,326),(1045,333),(1060,350),(1080,375),(1097,400),(1105,440),(1102,475),(1090,510),(1070,555),(1052,600),(1030,650),(1008,700),(985,750),(970,790),(957,850)]
FOOT=[(870,590),(880,650),(895,700),(910,750),(930,810),(955,860)]
SIL=[(868,560),(880,510),(905,440),(940,370),(975,300),(1010,230),(1055,180)]        # its left outline, against the seat beyond
X=np.arange(24.88,0.2,-.04); KY=np.array([17,21,25,29,33,36.5,39.8]); xc,h=12.475,12.225
o=B[3:6]; rays={}
import os
W=float(os.environ.get('W','2')); PAD=0
def path(u):
    if u not in rays: _,d=ray(B,*u); t=(X-o[0])/d[0]; rays[u]=(o[1]+t*d[1],o[2]+t*d[2])
    return rays[u]
def surf(q):
    F=PchipInterpolator(KY,q[:7],extrapolate=True); roll=(q[7],q[14],q[9],q[8],1.4)
    return lambda x,y:I.rolled(x,np.clip(y,14,41.1),TOP(x),REAR(x,TOP(x))+1.7,xc-h,xc+h,F,I.BACK_SIDE,lambda y:I.BACK_INNER(y)-.4,roll)
def hit(Z,u):
    y,z=path(u); g=z-Z(X,y); g=np.where(y>40.3,9,g); s=np.flatnonzero((g[:-1]>0)&(g[1:]<=0))
    if len(s): i=s[0]; k=g[i]/(g[i]-g[i+1]); return X[i]+k*(X[i+1]-X[i]),y[i]+k*(y[i+1]-y[i]),z[i],0.
    i=int(np.argmin(g)); return X[i],y[i],z[i],float(max(g[i],0))
TOP=lambda x:40.5-1.2*(1-np.clip(x/9,0,1))**2
REAR=lambda x,y:I.BACK_REAR(np.clip(y,14,40.3))
CT=lambda z:np.interp(z,[-12,-10,-8,-3,2],[20.6,21.3,22.4,24.3,25.9])
def res(q,raw=False):
    Z=surf(q); r=[]; xs=[]
    for i,p in enumerate(PL):
        H=[hit(Z,u) for u in p]; m=q[10]+i*q[11]; xs.append([round(float(a[0]),1) for a in H]); r+=[(a[0]-m)*.8 for a in H]+[a[3]*4 for a in H]
    for u in SIL:
        y,z=path(u); g=z-Z(X,y); g=np.where((y<40.2)&(X>1),g,9); r.append(g.min()*5)
    F_=[]
    for u in FOOT: a=hit(Z,u); r.append((a[1]-CT(a[2]))*.8); r.append(a[3]*3); F_.append([round(float(v),1) for v in a[:3]])
    if raw: return xs,F_
    c=[hit(Z,u)[0] for u in ((1010,335),(1080,375),(995,352),(1090,392))]; r+=[(c[0]+c[1]-25)*W,(c[2]+c[3]-25)*W]
    f=q[:7]; r+=list((np.diff(np.diff(f)/np.diff(KY))/2.)*6)+[(q[7]-2.3)*.5,(q[8]-2.2)*.5,(q[11]-1.7)*3]
    return np.array(r)
if __name__=='__main__':
    best=None
    for off in (0,):
        q0=np.r_[I.BACK_FRONT(np.clip(KY,14,40.3))+off,2.3,5.,1.2,14,1.9,5.,0,2.5]; s=least_squares(res,q0,loss='soft_l1',max_nfev=40,bounds=(np.r_[np.full(7,-22),1.6,3.,1.0,5,1.4,3,-1,1.8],np.r_[np.full(7,-3),4,7,1.9,16,2.4,6.5,1,3.2]),diff_step=2e-3,x_scale=np.r_[np.ones(7),.5,1,.5,3,.3,1,1,1]); print(off,round(s.cost,2))
        if best is None or s.cost<best.cost: best=s
    q=best.x; xs,F_=res(q,True); print('face z',dict(zip(KY,q[:7].round(1))),'full,wide,deep,over,crest',q[[7,14,9,8,12]].round(2),'first pleat',q[10].round(1),'pitch',q[11].round(2))
    for a in xs: print('pleat x',a)
    print('foot',F_); Z=surf(q); print('edge',[[round(float(v),1) for v in hit(Z,u)] for u in EDGE]); r=res(q); print('outline gaps',(r[2*sum(map(len,PL)):][:len(SIL)]/5).round(2)); np.save('seatback_%s.npy'%os.environ.get('W','2'),q)
