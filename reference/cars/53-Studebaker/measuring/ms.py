from fr2 import *
x,O,I,S=pickle.load(open('fr.pkl','rb')); C=cams(x)
m=lambda n:[-1,1,1] if n in('21','7','34m') else [1,1,1]; cc=lambda n:C[n[:2] if n[0]=='3' else n]
def tri(ob,p0=(27,22,85.)):
    f=lambda p:np.concatenate([proj(cc(n),(p*m(n))[None])[0]-q for n,q in ob.items()]); s=least_squares(f,p0,loss='soft_l1'); return s.x.round(2),{n:f(s.x)[2*i:2*i+2].round(1).tolist() for i,n in enumerate(ob)}
def ray(n,q):
    c=cc(n); from scipy.optimize import fsolve
    a=np.array([20,22,86.]); R=Ro.from_rotvec(c[:3]).as_matrix(); u=(q-[800+c[8],533.5+c[9]])/c[6]
    for _ in range(3): r2=(u*u).sum()*c[6]**2; u=((q-[800+c[8],533.5+c[9]])/c[6])/(1+c[7]*r2/8e5)
    d=R.T@np.r_[u,1]; d=d*m(n); return c[3:6]*m(n),d
def at_y(n,q,y): c,d=ray(n,q); return (c+d*(y-c[1])/d[1]).round(2)
def at_x(n,q,X): c,d=ray(n,q); return (c+d*(X-c[0])/d[0]).round(2)
print('lens top at joint',tri({'22':G22(1522,66),'34':G34(1161,100),'34m':G34m(481,447),'6':G6(1335,1000),'23':G23(1500,580)}))
print('lens tip',tri({'22':G22(1845,128),'34':G34(1388,152),'34m':G34m(257,502),'6':G6(1625,1100),'7':G7(18,1890)},(32,22,83)))
print('lens low end',tri({'22':G22(1785,190),'34':G34(1370,187),'34m':G34m(274,543)},(32,21,83)))
print('strip start',tri({'23':G23(340,335),'22':G22(330,222),'34':G34(347,143),'6':G6(382,880)},(8,23,88)))
print('strip end',tri({'23':G23(1322,600),'22':G22(1412,150),'34':G34(1078,137),'6':G6(1218,1028)},(25,23,85)))
print('strip start pass',tri({'21':G21(650,372),'34m':G34m(570,497),'7':G7(475,1862)},(25,23,85))); print('strip end pass',tri({'21':G21(1350,155),'34m':G34m(1298,497),'7':G7(1385,1745)},(8,23,88)))
print('floor of the shelf, back edge (assume y=inner edge +.1)')
yb=lambda X:I[(I[:,1]<22)][np.argmin(np.abs(I[I[:,1]<22][:,0]-X))]
for n,L in (('23',[(300,430),(430,490),(700,575),(1000,660),(1400,745),(1750,805)]),('22',[(200,320),(400,322),(560,318),(850,302),(1200,270),(1500,245)]),('21',[(1380,215),(1250,265),(1000,340),(700,425),(450,495)])):
    for q in L:
        g=dict(G23=G23,G22=G22,G21=G21)['G'+n](*q); p=at_y(n,g,21.2); e=yb(p[0]); print(n,q,'x %.1f z %.1f depth %.2f'%(p[0],p[2],e[2]-p[2]),end=' | ')
    print()
print('left end of the opening', tri({'23':G23(262,385),'22':G22(155,310),'21':G21(1390,190),'6':G6(293,945)},(6,22,88)))
print('opening upper left', tri({'23':G23(400,205),'21':G21(1290,50),'6':G6(415,785)},(9,25,86)))
# bar outline at fixed x: section extents in y seen by each camera
for X in (10,16,22):
    for n,top,bot in (('23',None,None),):
        pass
Ks=1/1.018; print('scaled pts',[(np.r_[p[0]*Ks,16.8+(p[1]-16.8)*Ks,83+(p[2]-83)*Ks-.3]).round(2).tolist() for p in x[N0:].reshape(-1,3)])
w=[]
