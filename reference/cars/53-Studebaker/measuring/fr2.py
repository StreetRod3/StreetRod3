exec(open('fr.py').read())
B=Ro.from_matrix(np.array(P['34']['R']))
def proj(c,p):
    d=(p-c[3:6])@Ro.from_rotvec(c[:3]).as_matrix().T; u=d[:,:2]/d[:,2:]*c[6]; return u*(1+c[7]*(u*u).sum(1,keepdims=True)/8e5)+[800+c[8],533.5+c[9]]
C22=np.r_[(Ro.from_rotvec(g2[:3])*B).as_rotvec(),g2[3:6],np.exp(g2[6]),0,0,0]
CS={n:camv(n) for n in ('23','6','7','34')}; CS['22']=C22
# ---- outline: 5 corners (x,y), a bow per side, a rounding length either side of each corner
V0=np.array([(2.6,20.6),(7.6,26.1),(34.3,23.5),(33.2,19.7)],float)
NS=10
def outline(v):
    V=V0+v[:8].reshape(4,2); bow=v[8:12]; cut=np.abs(v[12:20].reshape(4,2)).copy(); n=4
    def side(i,s):
        a,b=V[i],V[(i+1)%n]; d=b-a; m=np.array([-d[1],d[0]])/np.linalg.norm(d); s=np.asarray(s)[:,None]; return a+d*s+m*bow[i]*4*s*(1-s)
    L=[np.linalg.norm(V[(i+1)%n]-V[i]) for i in range(n)]; out=[]
    for i in range(n):
        t=cut[i,1]+cut[(i+1)%n,0]
        if t>.94*L[i]: cut[i,1]*=.94*L[i]/t; cut[(i+1)%n,0]*=.94*L[i]/t
    for i in range(n):
        s0,s1=cut[i,1]/L[i],1-cut[(i+1)%n,0]/L[i]
        out.append(side(i,np.linspace(s0,s1,NS)))
        j=(i+1)%n; p0=side(i,[s1])[0]; p2=side(j,[cut[j,1]/L[j]])[0]; e0=side(i,[s1+.02])[0]-p0; e2=side(j,[cut[j,1]/L[j]-.02])[0]-p2
        M=np.stack([e0,-e2],1); t=np.linalg.solve(M,p2-p0); p1=p0+e0*t[0]
        c=np.dot(p1-p0,p2-p1)/np.linalg.norm(p1-p0)/np.linalg.norm(p2-p1); w=np.sqrt((1+c)/2); u=np.linspace(0,1,14)[1:-1,None]; q=(1-u)**2*p0+2*w*u*(1-u)*p1+u*u*p2; out.append(q/((1-u)**2+2*w*u*(1-u)+u*u))
    return np.vstack(out)
def depth(z,xy):
    X=(xy[:,0]-18)/15; Y=xy[:,1]-22.5; return z[0]+z[1]*X+z[2]*X*X+z[3]*X**3-8*np.abs(z[4])*np.clip(X-.6,0,None)**2-(z[5]+z[6]*X)*Y
def near(p,Q):
    p=np.vstack([p,p[:1]]); a,b=p[:-1],p[1:]; d=b-a; t=np.clip(((Q[:,None]-a)*d).sum(2)/np.maximum((d*d).sum(1),1e-9),0,1); r=a+t[...,None]*d-Q[:,None]; m=(r*r).sum(2).argmin(1); return r[np.arange(len(Q)),m]
v0=np.r_[np.zeros(8),.1,.2,.2,.1, 1,1,3,3,1.5,1.5,1,1]
vi=v0.copy(); vi[:8]+=np.array([(1.6,.9),(.6,-1),(-1,-.6),(-.6,.8)]).ravel()
z0=np.array([87.6,-3.,-1.4,0,0,.8,0])
names=['23','22','21','6','7','34']
def curves(x):
    o=outline(x[:20]); i=outline(x[20:40]); z=x[40:47]; return np.c_[o,depth(z,o)],np.c_[i,depth(z,i)-x[47]]
def cams(x): return {n:x[48+10*k:58+10*k] for k,n in enumerate(names)}
for n in S:
    for e in S[n]: S[n][e]=S[n][e][::max(1,len(S[n][e])//75)]
def rcam(n,c,O,I,SC,rep=None):
    m=np.array([SGN.get(n,1),1,1]); w=1.; r=[]
    for e,p in (('o',O),('i',I)):
        if e in S[n]:
            d=near(proj(c,p*m),S[n][e]); r.append((d/np.sqrt(1+(d**2).sum(1,keepdims=True)/SC)*w).ravel())
            if n=='34':
                d2=near(proj(c,p*[-1,1,1]),S34M[e]); r.append((d2/np.sqrt(1+(d2**2).sum(1,keepdims=True)/SC)*w).ravel())
                if rep is not None: rep['34m'+e]=round(float(np.sqrt(np.median((d2**2).sum(1)))),2)
            if rep is not None: rep[n+e]=round(float(np.sqrt(np.median((d**2).sum(1)))),2)
    if n=='21': r.append((c-C21)/[.2,.2,.2,30,30,30,300,.002,8,8])
    elif n=='22': r.append((c-C22)/[.1,.1,.1,15,15,15,300,.002,8,8])
    else: r.append((c-CS[n])/([.01,.01,.01,2,2,3,30,.0005,1,1] if n=='34' else [.002,.002,.002,.8,.8,.8,12,.0003,.5,.5]))
    return np.concatenate(r)
def rpri(x): return np.r_[(x[8:12]-.15)/.3,(x[28:32]-.15)/.3,(x[12:20]-1.8)/2,(x[32:40]-1.4)/2,(x[40:47]-z0)/[3,3,3,2,2,.5,.3],(x[47]-.1)/.15,x[:8]/3,(x[20:28]-vi[:8])/3]
def resid(x,SC=36.):
    O,I=curves(x); C=cams(x); return np.concatenate([rcam(n,C[n],O,I,SC) for n in names]+[rpri(x),rpts(x,SC)])
def jac(x,SC=36.):
    f=resid(x,SC); J=np.zeros((len(f),len(x))); h=np.maximum(xs*1e-4,1e-7)
    for k in range(48): y=x.copy(); y[k]+=h[k]; J[:,k]=(resid(y,SC)-f)/h[k]
    O,I=curves(x); C=cams(x); a=0
    for i,n in enumerate(names):
        b=rcam(n,C[n],O,I,SC)
        for k in range(10): c=C[n].copy(); c[k]+=h[48+10*i+k]; J[a:a+len(b),48+10*i+k]=(rcam(n,c,O,I,SC)-b)/h[48+10*i+k]
        a+=len(b)
    b=rpts(x,SC); e=len(f)-len(b)
    for k in range(48,len(x)): y=x.copy(); y[k]+=h[k]; J[e:,k]=(rpts(y,SC)-b)/h[k]
    return J
g_=lambda x,y,o,k:np.array([x/k+o[0],y/k+o[1]])
G23=lambda x,y:g_(x,y,(300,540),1900/460); G22=lambda x,y:g_(x,y,(860,480),1900/740); G21=lambda x,y:g_(x,y,(850,560),1900/550); G34=lambda x,y:g_(x,y,(780,680),1800/550/D); G6=lambda x,y:g_(x,y-740/D,(320,685),1800/270/D); G7=lambda x,y:g_(x,y-1550/D,(970,690),1800/290/D); G34m=lambda x,y:g_(x,y-370/D,(270,680),1800/550/D)
# points seen in several photos: (start, spread of the start), photo -> pixel; 34m is the passenger's side in photo 34
PTS=[((6.3,22,89.),(3,3,3),{'23':G23(287,378),'22':G22(243,250),'34':G34(292,163),'21':G21(1386,190),'6':G6(328,905),'7':G7(1440,1775),'34m':G34m(1357,520)}),      # the bar's inner end
 ((27.2,22,85.),(3,3,3),{'23':G23(1465,592),'22':G22(1535,110),'34':G34(1167,125),'21':G21(562,355),'6':G6(1313,1018),'7':G7(362,1845),'34m':G34m(478,482)}),    # neck top at the lens
 ((27.2,20.7,85.5),(3,3,3),{'23':G23(1420,718),'22':G22(1545,216),'34':G34(1172,187),'21':G21(590,462),'6':G6(1290,1100),'7':G7(365,1935),'34m':G34m(474,545)}),   # neck foot at the lens
 ((25,21.8,85.4),(3,3,3),{'23':G23(1350,612),'22':G22(1418,163),'34':G34(1085,150),'21':G21(632,380),'6':G6(1228,1030),'7':G7(465,1865)}),       # where the neck starts to rise
 ((27.55,16.95,89.92),(.4,.3,.4),{'23':np.array([580.7,824.2]),'21':np.array([1096,786.4]),'6':np.array([490.8,796.4]),'34':np.array([1161.4,809.9]),'7':np.array([1064.2,819.])}),
 ((35.8,16.6,82.95),(.4,.3,.4),{'23':np.array([791.5,845]),'6':np.array([593.5,801.7]),'7':np.array([948.1,819.6])})]
N0=48+60
def rpts(x,SC):
    C=cams(x); r=[]
    for k,(p0,sd,ob) in enumerate(PTS):
        p=x[N0+3*k:N0+3*k+3]; r.append((p-p0)/sd)
        for n,q in ob.items():
            m=[-1,1,1] if n in('21','7','34m') else [1,1,1]; d=proj(C[n[:2] if n[0]=='3' else n],(p*m)[None])[0]-q; r.append(d/np.sqrt(1+(d@d)/36.)*2.)
    return np.concatenate(r)
# photo 21's camera from landmarks, starting from photo 7's side
L3=np.array([(3.4,21.1,91.3),(9,25.9,86.9),(33.6,22.6,83.0),(32.3,19.9,85.4),(27.5,16.95,89.9),(10.4,19.5,92),(10.4,12.7,94.4),(32.35,18.9,85.1)])*[-1,1,1]
L2=np.array([(1582,250),(1270,3),(258,420),(415,610),(850,782),(1440,425),(1500,829),(450,675)])/(1900/550)+[850,560]
best=None
for yaw in (0,.2,-.2):
    c=CS['7'].copy(); q=Ro.from_euler('y',yaw)*Ro.from_rotvec(c[:3]); c[:3]=q.as_rotvec(); c[3:6]=[-130,65,190]; c[6]=3000
    fn=lambda k:np.r_[((proj(np.r_[k,0,0,0],L3)-L2)/2).ravel(),(k[6]-3300)/400,(k[4]-67)/5]
    # point it at the grille first
    d=np.array([-18,22,88.])-c[3:6]; d/=np.linalg.norm(d); rx=np.cross(d,[0,1,0]); rx/=np.linalg.norm(rx); R=np.stack([rx,np.cross(d,rx),d]); c[:3]=Ro.from_matrix(R).as_rotvec()
    s=least_squares(fn,c[:7],x_scale=[.05]*3+[10]*3+[200],loss='soft_l1'); 
    if best is None or s.cost<best.cost: best=s
# photo 22 the same way: the hood's hard points and the grille
A3=np.vstack([[(4.81,30.51,85.18),(-4.81,30.51,85.18),(0,25.7,89.46),(0,31.36,86.3),(0,30.47,86.95)],L3[[0,1,4,7]]*[-1,1,1],L3[[0,1]]])
A2=np.vstack([np.array([(962,378),(708,380),(838,545),(835,370),(834,397)])/1.05,np.array([(66,415),(400,24)])/(1900/740)+[860,480],[(1498/1.0,648)],[(1590,612)],[(0,0),(0,0)]])
kp=[0,1,2,3,4,5,6]; f22=None
for h in (60,75,90):
    for zc in (190,230,280):
        c=np.array([0,h,zc],float); d=np.array([0,27,88.])-c; d/=np.linalg.norm(d); rx=np.cross(d,[0,1,0]); rx/=np.linalg.norm(rx); R=np.stack([rx,np.cross(d,rx),d]); k0=np.r_[Ro.from_matrix(R).as_rotvec(),c,3300.]
        fn2=lambda k:np.r_[((proj(np.r_[k,0,0,0],A3[kp])-A2[kp])/2).ravel(),(k[6]-3300)/600,k[3]/8]
        q=least_squares(fn2,k0,x_scale=[.05]*3+[10]*3+[200],loss='soft_l1')
        if f22 is None or q.cost<f22.cost: f22=q
C22=np.r_[f22.x,0,0,0]; CS['22']=C22; print('22 landmarks',(proj(C22,A3[kp])-A2[kp]).round(1).tolist(),C22.round(2))
C21=np.r_[best.x,0,0,0]; print('21 landmarks',(proj(C21,L3)-L2).round(1).tolist(),C21.round(2))
CS['21']=C21
x0=np.r_[v0,vi,z0,.1]; x0=np.r_[x0,np.concatenate([CS[n] for n in names]),np.concatenate([p[0] for p in PTS])]
xs=np.r_[np.ones(40),2,2,2,2,2,.3,.3,.1,np.tile([.02,.02,.02,5,5,5,60,.003,10,10],6),np.ones(3*len(PTS))]
if __name__=='__main__':
    t=time.time(); print({n:{e:len(p) for e,p in S[n].items()} for n in S})
    q=least_squares(resid,x0,jac=jac,x_scale=xs,max_nfev=15,kwargs=dict(SC=900.)); q=least_squares(resid,q.x,jac=jac,x_scale=xs,max_nfev=30,kwargs=dict(SC=9.))
    rep={}; O,I=curves(q.x); [rcam(n,cams(q.x)[n],O,I,9.,rep) for n in names]; print('%.0fs'%(time.time()-t),q.cost,rep); x=q.x
    [print(a,(V0+x[k:k+8].reshape(4,2)).round(2).tolist(),'bow',x[k+8:k+12].round(2),'cut',np.abs(x[k+12:k+20]).round(2)) for a,k in (('outer',0),('inner',20))]; print('z',x[40:48].round(3))
    for n in names: print(n,(cams(x)[n]-CS[n]).round(3))
    CC=cams(x)
    for k,(p0,_,ob) in enumerate(PTS):
        p=x[N0+3*k:N0+3*k+3]; print('pt',k,p.round(2),{n:(proj(CC[n[:2] if n[0]=='3' else n],(p*([-1,1,1] if n in('21','7','34m') else [1,1,1]))[None])[0]-q).round(1).tolist() for n,q in ob.items()})
    pickle.dump((x,O,I,S),open('fr.pkl','wb'))
