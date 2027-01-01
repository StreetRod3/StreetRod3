# The front seat backs' outer edge, stitching and groove against their traces in hyman-front-seat.png, in photo pixels
# (40 to the inch or so at the driver's shoulder), just as the module builds them. seatfit.py solved their shape.
exec(open('cabmeas.py').read())
import starliner_interior as I
eye=np.array(B[3:6]); turned=Ro.from_rotvec(B[:3]).as_matrix()
def P(X): c=(X.reshape(-1,3)-eye)@turned.T; return np.c_[800+B[6]*1000*c[:,0]/c[:,2],533.5+B[6]*1000*c[:,1]/c[:,2]]
TRACE={'driver':dict(middle=(1200,430),wide=14,
  edge=[(975,300),(1000,242),(1030,200),(1062,175),(1100,161),(1125,160),(1152,167),(1180,181),(1215,205),(1260,232),(1305,257),(1345,281),(1380,302),(1408,332),(1424,372),(1426,415),(1412,465),(1408,480),(1400,500),(1381,542),(1360,586),(1340,626),(1320,668),(1300,706)],
  inboard=[(1100,161),(1062,175),(1030,200),(1000,242),(975,300),(950,345),(924,398),(902,455),(884,510),(870,545)],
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
if __name__=='__main__' and not globals().get('QUIET'):
    # the leather, and the lines on it, caught as seats() builds them
    soft,puff=I.softened,I.puffed; skins,sides=[],[]
    def caught(grids,*a): skins.append((soft(grids,*a))); return skins[-1]
    class Nothing:
        def add(self,*a,**k): pass
    I.softened=caught; I.puffed=lambda *a,**k:(sides.append((a,puff(*a,**k))),sides[-1][1])[1]
    try: I.seats(Nothing())
    except AttributeError: pass     # the parts after the backs want a real car
    for (n,T),(grids,carried),(a,side) in zip(TRACE.items(),skins,sides):
        h=len(a[0])//2; pts=np.concatenate([P(g) for g in grids]); q=I.BACK_WELT(a[0][:,1]); print(n)
        r=dict(edge=outline(pts,T['edge'],T['middle'],T['wide']),stitch=near(P(carried(side(0*q)))[h:],T['stitch']),groove=near(P(side(q))[h:],T['groove']))
        if 'inboard' in T: r['inboard']=outline(pts,T['inboard'],(1100,430),12)
        for k,v in r.items(): print('  %-8s %s'%(k,v.round().astype(int).tolist()))
