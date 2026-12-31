import sys; k0=int(sys.argv[1]); RW=float(sys.argv[2]); sys.argv=['x']
exec(open('cabin.py').read().split("def res(")[0])
w=open('wheelfit.py').read(); exec(w[w.index("ra=np.array"):w.index("def miss(")])
nP=len(N); D_=[N.index(k) for k in('sw4','sw5','sw6','lock','knobL','knobM','knobR')]
# unknowns: camera A, camera B, door trim half width, belt trim half width, vent post z, points, wheel (x,y,z,lean,R), dash curve, front door edge heights
def un(q): return q[:7],q[7:14],q[14],q[15],q[16],q[17:17+3*nP].reshape(-1,3),q[17+3*nP:22+3*nP],q[22+3*nP],q[23+3*nP:25+3*nP]
def res(q,raw=False):
    a,b,dx,bx,vp,X,W_,cv,ys=un(q); r=[]; nm=[]
    for i,n in enumerate(N):
        for c,k,m in ((a,0,1),(b,1,-1 if n in MIR else 1)): r.append((pr(c,X[i]*[m,1,1])[0][0]-P[n][k])*(.1 if n=='handle' else 1)); nm.append(n+'AB'[k])
    ft=lambda z,sd:np.array([sd*bx,float(s.BELT(z))+0.6,z])
    for c,sd,z,px,n in ((a,1,vp,(278,235),'ventA'),(b,-1,vp,(598,68),'ventB'),(b,-1,-22.3,(1038,80),'doorRearB')): r.append(pr(c,ft(z,sd))[0][0]-px); nm.append(n)
    for c,sd,y,px,n in ((a,1,ys[0],(568,525),'doorFrontA'),(b,-1,ys[1],(366,225),'doorFrontB')): r.append((pr(c,np.array([sd*dx,y,23.6]))[0][0]-px)*[1,.0]*.4); nm.append(n+'(x .4)')
    w=pr(a,W)[0]; d=CA[:,None]-w[None]; i=(d**2).sum(2).argmin(1); r+=list(d[np.arange(len(CA)),i]*.6); nm+=['screen(x .6)']*len(CA)
    wv=np.r_[W_,0.]
    for c,e,n in ((a,ra,'rimA'),(b,rb,'rimB')):
        p=pr(c,ring(wv))[0]; d=e[:,None]-p[None]; i=(d**2).sum(2).argmin(1); r+=list(d[np.arange(len(e)),i]*.7); nm+=[n]*len(e)
    if raw: return nm,np.array(r)
    X7=X[D_]; zz=X7[:,2]+cv*X7[:,0]**2; n=np.array([0,np.sin(W_[3]),-np.cos(W_[3])]); h=X[N.index('hub')]-W_[:3]; off=h-n*(h@n)
    pri=np.r_[(X7[:,1]-X7[:,1].mean())*6,(zz-zz.mean())*6,(X[[N.index(k) for k in MIR],0]-dx)*5,(dx-26.8)*4,(bx-27.6)*4,(vp-7)*.7,(a[6]-b[6])*2,off*4,(W_[4]-8.6)*RW,cv*60,ys*.05-1.5]
    return np.r_[np.concatenate(r)/3,pri]
starts=[((-20,50,-16),(46,49,-2)),((-20,50,-12),(44,48,-6)),((-24,50,-16),(48,49,-4)),((-18,51,-20),(46,50,2)),((-22,49,-22),(50,48,-2)),((-16,50,-16),(42,50,-8))]
ca,cb=starts[k0]; X0=np.array([(13,38,5),(3,39,19),(8,39,19),(6.8,39,19),(5.5,39,19),(1.5,39,19),(-3,39,19),(-5,39,19),(26.5,32,10),(26.5,31,16),(26.5,37,3),(26.5,30,3),(26.5,29,-5)],float)
s0=np.r_[look(np.array(ca,float),(-1,30,14)),look(np.array(cb,float),(0,31,-2)),26.5,27.6,7,X0.ravel(),13,38.5,5.5,.4,8.6,0,28,32]
from time import time; t=time()
r=least_squares(res,s0,loss='soft_l1',max_nfev=90,x_scale='jac'); q=r.x; a,b,dx,bx,vp,X,W_,cv,ys=un(q); n,e=res(q,True); L=np.linalg.norm(e,axis=1)
g={}; [g.setdefault(m,[]).append(l) for l,m in zip(L,n)]
print(k0,RW,'cost',round(r.cost,1),'A',a[3:6].round(1),round(a[6]*1000),'B',b[3:6].round(1),round(b[6]*1000),'door x',round(dx,1),'belt x',round(bx,1),'vent z',round(vp,2),'wheel',W_[:3].round(1),'lean',np.degrees(W_[3]).round(1),'R',W_[4].round(2),'\n   ',sorted(((round(float(np.mean(v)),1),m) for m,v in g.items()),reverse=True)[:9])
np.save(f'cabin5_{k0}_{RW:g}.npy',q)
