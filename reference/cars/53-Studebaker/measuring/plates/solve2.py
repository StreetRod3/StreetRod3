import sys; sys.path.insert(0,'..')
import numpy as np
from scipy.optimize import least_squares
from solve import proj
C=dict(TL=(-6,3),TR=(6,3),BR=(6,-3),BL=(-6,-3),tl=(-3.5,2.375),tr=(3.5,2.375),br=(3.5,-2.375),bl=(-3.5,-2.375))
front={'23':dict(TR=(705,127),BL=(222,375),tl=(347,12),tr=(607,138),bl=(300,372),br=(547,495)),'6':dict(TL=(297,110),TR=(575,178),BR=(531,420),BL=(247,345)),
 '7':dict(TL=(124,140),TR=(482,86),BR=(510,348),BL=(161,412)),'21':dict(TL=(70,115),BR=(486,385),tl=(165,122),tr=(380,28),bl=(228,482),br=(422,380))}
rear={'8':dict(BL=(290,342),tl=(325,143),tr=(488,168),bl=(338,331),br=(505,364)),'9':dict(BR=(482,325),TR=(497,108),tl=(262,166),tr=(438,126),bl=(239,361),br=(424,317))}
def px(s,p): b=np.load('box%s.npy'%s); return np.array(p)/b[2]+b[:2]
front={s:{k:px(s,p) for k,p in d.items()} for s,d in front.items()}; rear={s:{k:px(s,p) for k,p in d.items()} for s,d in rear.items()}
o=np.array([600,740]); f=lambda **d:{k:np.array(p)/3+o for k,p in d.items()}
front['34']=f(TL=(302,130),TR=(823,136),BR=(821,394),BL=(300,387),tl=(404,155),tr=(718,159),bl=(405,366),br=(713,371))
rear['35']=f(BR=(931,443),BL=(349,438),tl=(478,193),tr=(811,191),bl=(470,417),br=(810,415))
def pts(q,end,ks):
    x,y,z,l=q; n=np.array([0,np.sin(l),end*np.cos(l)]); r=np.cross([0,1.,0],n); r/=np.linalg.norm(r); u=np.cross(n,r)
    return np.array([[x,y,z]+C[k][0]*r+C[k][1]*u for k in ks])
for name,D,end,z0 in(('front',front,1,96),('rear',rear,-1,-103.5)):
    S=list(D)
    def miss(q,every=False):
        out=[]
        for i,s in enumerate(S):
            off=q[4+2*i:6+2*i]; e=proj(s,pts(q[:4],end,D[s]))+off-np.array(list(D[s].values())); out+=[e.ravel(),off*.4]
            if every: print('  ',s,'off',np.round(off,1),'rms px',round(float(np.sqrt((e**2).sum(1).mean())),2))
        return np.concatenate(out)
    b=least_squares(miss,np.r_[0,17.5,z0,0,np.zeros(2*len(S))],loss='soft_l1'); J=b.jac; sd=np.sqrt(np.diag(np.linalg.inv(J.T@J)))[:4]
    print(name,'x y z',np.round(b.x[:3],2),'lean',round(np.degrees(b.x[3]),1),'+-',np.round(sd*[1,1,1,57.3],2)); miss(b.x,True)
print('with the plate where it can stand:')
for name,D,end,z,l in(('front',front,1,95.2,np.radians(13.3)),('rear',rear,-1,-103.62,np.radians(-5.7)),('rear',rear,-1,-103.62,0)):
    S=list(D)
    def m2(q):
        out=[]
        for i,s in enumerate(S):
            off=q[2+2*i:4+2*i]; out+=[(proj(s,pts([q[0],q[1],z,l],end,D[s]))+off-np.array(list(D[s].values()))).ravel(),off*.4]
        return np.concatenate(out)
    b=least_squares(m2,np.r_[0,17.5,np.zeros(2*len(S))],loss='soft_l1'); print(name,z,np.round(b.x[:2],2),'offsets',np.round(b.x[2:],1),'cost',round(b.cost,1))
