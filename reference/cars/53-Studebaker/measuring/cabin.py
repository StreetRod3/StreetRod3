import sys,numpy as np,json
sys.path.insert(0,'../../../../tools'); import starliner_to_glb as s
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
S=np.array([1,1])
# shared, unknown points: pixel in A (front-seat-dash) and B (front-seat); 'mirror' ones are the driver's door in A, the passenger's in B
P={'hub':((510,325),(412,312)),'lock':((869,284),(128,212)),'sw4':((778,262),(62,250)),'sw5':((803,268),(82,238)),'sw6':((832,273),(103,228)),'knobL':((893,288),(163,195)),'knobM':((1020,318),(219,162)),'knobR':((1068,328),(238,152)),
'crank':((355,370),(556,190)),'handle':((475,348),(441,212)),'corner':((212,272),(645,85)),'armF':((255,432),(655,218)),'armR':((60,510),(790,235))}
MIR={'crank','handle','corner','armF','armR'}
N=list(P); foot=lambda z:np.array([27.6,float(s.BELT(z))+0.6,z])
sc=np.array(s.SCREEN[:6]); x=np.linspace(-25,25,61); y=np.interp(np.abs(x),sc[:,0],sc[:,1]); g,_=s.on(2,1,np.abs(x),y); W=np.c_[x,g[:,1],g[:,2]-0.3]
CA=np.array([(545,137),(650,136),(750,140),(880,147),(1000,158),(1100,173),(1200,196),(1300,219),(1400,243),(1500,268),(1590,294)],float)
VP=float(sys.argv[1]) if len(sys.argv)>1 else 6.0
def pr(c,X):
    q=(np.atleast_2d(X)-c[3:6])@Ro.from_rotvec(c[:3]).as_matrix().T; return np.c_[q[:,0]/q[:,2]*c[6]*1000+800,q[:,1]/q[:,2]*c[6]*1000+533.5],q[:,2]
def look(c,t):  # rows: right, down, forward; the driver's side is +x and forward +z, so right is -x when looking forward
    f=np.array(t,float)-c; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); return np.r_[Ro.from_matrix(np.array([r,np.cross(f,r),f])).as_rotvec(),c,1.5]
def res(q,raw=False):
    a,b=q[:7],q[7:14]; vp=q[14]; X=q[15:].reshape(-1,3); r=[]; names=[]
    for i,n in enumerate(N):
        for c,k,m in ((a,0,1),(b,1,-1 if n in MIR else 1)): r.append((pr(c,X[i]*[m,1,1])[0][0]-P[n][k])); names.append(n+'AB'[k])
    for c,sd,z,px,n in ((a,1,vp,(278,235),'ventA'),(b,-1,vp,(598,68),'ventB'),(b,-1,-31.6,(1232,80),'quarterB')): r.append(pr(c,foot(z)*[sd,1,1])[0][0]-px); names.append(n)
    w=pr(a,W)[0]; d=CA[:,None]-w[None]; k=(d**2).sum(2).argmin(1); r+=list(d[np.arange(len(CA)),k]); names+=['screen']*len(CA)
    if raw: return names,np.array(r)
    D=X[[N.index(k) for k in('lock','sw4','sw5','sw6','knobL','knobM','knobR')]]; pri=np.r_[(D[:,1]-D[:,1].mean())*8,(D[:,2]-D[:,2].mean())*8,(X[[N.index(k) for k in MIR],0]-26.5)*3,(vp-VP)*1.5,(a[6]-b[6])*3]
    return np.r_[np.concatenate(r)/3,pri]
best=None
for ca in ((-18,48,-12),(-22,46,-6),(-14,50,-20)):
    for cb in ((22,46,2),(26,48,-6),(18,50,6)):
        X0=np.array([(14.5,33,8),(3,34,20),(8,34,20),(6.8,34,20),(5.5,34,20),(1.5,34,20),(-3,34,20),(-5,34,20),(26.5,30,10),(26.5,30,15),(26.5,36,6),(26.5,27,1),(26.5,26,-7)],float)
        try: r=least_squares(res,np.r_[look(np.array(ca,float),(8,30,18)),look(np.array(cb,float),(-10,30,-4)),VP,X0.ravel()],loss='soft_l1',max_nfev=300)
        except Exception as e: continue
        if best is None or r.cost<best.cost: best=r; print(ca,cb,round(r.cost,1))
q=best.x; n,e=res(q,True); print('px',{a:round(float(np.linalg.norm(b)),1) for a,b in zip(n,e)}); print('screen',np.linalg.norm(e[-11:],axis=1).round(1))
print('A at',q[3:6].round(1),'f',round(q[6]*1000),'B at',q[10:13].round(1),'f',round(q[13]*1000),'vent post z',q[14].round(2))
for a,X in zip(N,q[15:].reshape(-1,3)): print(a,X.round(2))
np.save('cabin.npy',q)
