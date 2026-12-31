import sys; sys.argv=['x']
exec(open('cabin.py').read().split("best=None")[0])
q=np.load('cabin.npy'); A,B=q[:7],q[7:14]
def ray(c,u,v):
    R=Ro.from_rotvec(c[:3]).as_matrix(); d=np.array([(u-800)/(c[6]*1000),(v-533.5)/(c[6]*1000),1])@R; return c[3:6],d/np.linalg.norm(d)
def on_plane(c,uv,p,n):
    o,d=ray(c,*uv); return o+d*(np.dot(np.array(p)-o,n)/np.dot(d,n))
def both(a,b,m=1):
    R=[ray(A,*a),ray(B,*b)]; R[1]=(R[1][0]*[m,1,1],R[1][1]*[m,1,1]); M=sum(np.eye(3)-np.outer(d,d) for _,d in R); X=np.linalg.solve(M,sum((np.eye(3)-np.outer(d,d))@o for o,d in R)); return X,[float(np.linalg.norm(np.cross(X-o,d))) for o,d in R]
if __name__=='__main__':
    # steering wheel: the rim's center line in both photos, one circle
    ra=np.array([(512,104),(560,120),(590,165),(604,250),(600,340),(575,430),(530,495),(470,522),(425,497),(392,440),(374,350),(376,270),(398,190),(440,130)],float)
    rb=np.array([(300,28),(350,48),(410,115),(470,205),(520,290),(552,380),(567,470),(560,530),(530,549),(480,535),(430,480),(380,420),(330,330),(290,230),(262,130),(265,55)],float)
    def ring(w,m=180):
        c,n,r=w[:3],np.r_[0,np.sin(w[3]),-np.cos(w[3])],w[4]; e1=np.array([1.,0,0]); e2=np.cross(n,e1); t=np.linspace(0,2*np.pi,m); return c+r*(np.cos(t)[:,None]*e1+np.sin(t)[:,None]*e2)
    def f(w):
        o=[]
        for c,e in ((A,ra),(B,rb)):
            p=pr(c,ring(w))[0]; d=e[:,None]-p[None]; k=(d**2).sum(2).argmin(1); o.append(np.linalg.norm(d[np.arange(len(e)),k],axis=1))
        return np.concatenate(o)
    r=least_squares(f,(12,38,4,.5,8.5),loss='soft_l1'); e=f(r.x); print('wheel center',r.x[:3].round(2),'lean deg',np.degrees(r.x[3]).round(1),'radius',r.x[4].round(2),'px A',e[:14].mean().round(1),'B',e[14:].mean().round(1),'max',e.max().round(1))
    # dash on the plane of its switches, z = 17.85
    pl=((0,39.2,17.85),(0,0,1))
    for n,uv in {'panel top left':(618,212),'panel foot left':(620,247),'panel/lock seam top':(852,262),'panel foot at lock':(852,292),'glove door top left':(1185,330),'glove foot left':(1172,380),'glove top right':(1568,425),'panel foot right':(1550,488),'glove lock':(1346,400),'radio left':(905,290),'radio right':(1003,322),'grille L top':(912,340),'grille R foot':(1078,432),'lower panel foot':(1550,588),'lower foot mid':(1200,480)}.items(): print(n,on_plane(A,uv,*pl).round(1))
    for n,a,b in (('oil gauge face',(812,345),(172,315)),('clock face',(742,332),(130,340)),('speedo face',(650,300),(38,435)),('defrost knob on top',(835,205),(150,120)),('shift knob',(710,255),(315,155)),('ashtray/ floor vent',(903,626),(207,580))):
        X,e=both(a,b); print(n,X.round(2),'miss',np.round(e,2))
    # seats, matching points in A (driver's side) and B
    for n,uv,c in (('cushion front edge mid','A',(1000,790)),): pass
    for y in (24,25,26,27): print('cushion plane y',y,'A front edge',[on_plane(A,p,(0,y,0),(0,1,0)).round(1).tolist() for p in ((450,520),(700,640),(1000,790),(1300,990))],'B front edge',[on_plane(B,p,(0,y,0),(0,1,0)).round(1).tolist() for p in ((545,312),(440,480),(350,730),(332,870))])
