# Solves both front seat backs as one construction (same sides, rear, roll, groove and top, each its own width and face)
# against every trace in hyman-front-seat.png, starting from what the module has. About 20 s. Prints the numbers for it.
import sys,os; QUIET=1; exec(open('seatshape.py').read()); from scipy.optimize import least_squares
RY=np.array([17,22,26,30,34,37,40.3]); SY=np.array([17,22,26,30,34,37,40.3]); ks=np.r_[np.linspace(0,.85,60),.85+.15*np.sin(np.linspace(0,np.pi/2,26))[1:]]
ln=lambda y,v:I.line(*zip(y,v))
p0=np.r_[4.45,2.7,I.BACK_TOP,*I.BACK_CORNERS,I.DRIVER_FRONT(RY),I.BACK_FRONT(RY),I.BACK_SIDE(SY),I.BACK_REAR(SY),I.BACK_WELT(np.array([20,30,40])),I.ROLL]
idx={}; i=0
for n,k in (('dx',1),('px',1),('top',1),('cin',1),('cdoor',1),('fd',7),('fp',7),('side',7),('rear',7),('welt',3),('roll',9)): idx[n]=slice(i,i+k); i+=k
ARCHP=np.array([(I.PANEL_X+u,y) for u,y in I.ARCH]+[(I.PANEL_X-u,y) for u,y in I.ARCH[:0:-1]])
def build(p,n):
    g=lambda k:p[idx[k]]; d=n=='driver'; x0,x1=(g('dx')[0],24.7) if d else (-24.7,g('px')[0]); c=(g('cin')[0],g('cdoor')[0]); c=c if d else c[::-1]
    t=4*(1-np.cos(np.linspace(0,np.pi/2,20))); xs=np.unique(np.r_[np.linspace(x0,x1,40),x0+t,x1-t])
    x,y,a,b,_,xb=I.plump(xs,ks,x0,x1,g('top')[0],ln(RY,g('fd' if d else 'fp')),ln(SY,g('side')),ln(SY,g('rear')),c,tuple(g('roll')))
    if d: a=I.hollowed(a,I.inside(x,y,ARCHP),I.PANEL_DEPTH(y))
    f,r=np.stack([x,y,a],2),np.stack([xb,y,b],2); ra,rb=rim(f),rim(r); w=ln(np.array([20,30,40]),g('welt'))(ra[:,1]); return f,r,ra,rb,w,I.puffed(ra,rb,w,x0,x1,1.0)
def signed(pts,L,c,w): return outline(pts,L,c,w)
def errs(p):
    o={}
    for n in TRACE:
        T=TRACE[n]; f,r,ra,rb,w,st=build(p,n); h=len(ra)//2; pts=np.concatenate([P(f),P(r)]+[P(st(q)) for q in np.linspace(0,1,9)]); s0=P(st(np.zeros(len(ra)))); s1=P(st(w))
        H=slice(h,None) if n=='driver' else slice(h,None)
        o[n+' edge']=outline(pts,T['edge'],T['middle'],T['wide']); o[n+' stitch']=near(s0[H],T['stitch']); o[n+' groove']=near(s1[H],T['groove'])
        if n=='driver': o['driver inboard']=outline(pts,TRACE['driver']['inboard'],(1100,430),12)
    return o
S=np.r_[.4,.4,.3,.6,.6,np.array([.25,.25,.5,.9,.9,.9,.9]),np.full(7,.9),np.full(7,.35),np.full(7,.35),np.full(3,.06),np.full(9,.25)]
def res(p):
    e=errs(p); g=lambda k:p[idx[k]]; sm=lambda k,w:np.diff(g(k),2)*w
    return np.r_[np.concatenate([np.clip(v,-40,40)*.15 for v in e.values()]),(p-p0)/S*.35,sm('fd',1.),sm('fp',1.),sm('side',2.),sm('rear',2.)]
def show(p):
    for k,v in errs(p).items(): print('  %-17s %s'%(k,v.round().astype(int).tolist()))
if __name__=='__main__':
    show(p0); lo,hi=p0-S*3,p0+S*3; lo[idx['roll']]=np.maximum(lo[idx['roll']],[1.8,1.5,.5,.8,.8,.5,.8,0,0]); p0=np.clip(p0,lo+1e-3,hi-1e-3)
    s=least_squares(res,p0,bounds=(lo,hi),diff_step=1e-3,x_scale=S,max_nfev=14); print('cost',s.cost)
    show(s.x)
    for k,v in idx.items(): print(k,s.x[v].round(2).tolist())
