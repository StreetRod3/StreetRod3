# where the black car's photos were taken from, by points already on the model -> blackcam.json for ren.py
import sys,os,json,numpy as np; sys.path.insert(0,'../../../../tools'); import starliner_interior as I
from scipy.optimize import least_squares; from scipy.spatial.transform import Rotation as Ro
TILT=.18; face=lambda u:np.array([u,38.46,20.12+I.bow(u)-.2]); pod={n:np.array([x,y,I.DIAL_Z+I.bow(x)]) for n,x,y in I.PODS}
far=lambda z,y,o:I.on_wall(z,y,o)*[-1,1,1]
K=dict(hub=I.WHEEL+I.AXIS*1.05,plate=np.array([1.2,I.tunnel(1.2,23.)[0]+.2,23.]),crank=far(8.75,31.5,.9),handle=far(16.2,31.,.9),armf=far(3.,29.6,1.6),armr=far(-6.,28.,1.6),knob=np.array([2.5,42.3,18.9]),sig=np.array([19.4,37.1,10.42]),lock=face(-17.9),ign=face(2.17),rad1=face(.37)-[0,0,1],rad2=face(-5.85)-[0,0,1],rad3=face(-8.)-[0,0,1],**pod)
for n,u in zip(('s1','s2','s3','s4','s5','s6'),(19.,17.4,15.8,7.56,6.,4.4)): K[n]=face(u)
SH={'black-front-seats-dash':((2048,1536),dict(hub=(735,415),plate=(462,672),crank=(1012,162),handle=(862,150),armf=(1128,242),armr=(1322,232),knob=(428,32),sig=(470,598),ammeter=(80,640),speedo=(212,545),clock=(343,415),oil=(425,330),s4=(277,235),s5=(314,213),s6=(350,196),ign=(387,173))),
'black-front-seats':((2048,1536),dict(hub=(434,473),plate=(180,767),crank=(723,165),handle=(567,168),armf=(857,245),armr=(1050,213),knob=(45,82),sig=(148,712))),
'black-cabin-driver-door':((1536,2048),dict(hub=(527,815),plate=(432,1003),crank=(912,680),handle=(807,668),armf=(1000,742),armr=(1160,735),ammeter=(157,895),speedo=(243,850),s2=(147,785),s3=(180,770),s4=(322,712),s5=(352,699),s6=(384,686),rad1=(445,662),rad2=(521,628),rad3=(545,620),lock=(642,582)))}
K.update(tray=np.array([0,20.0,-27.4]),qcrank=far(-30.2,31.,1.),qarmf=far(-34.6,27.4,1.6),qarmr=far(-42.4,26.3,1.6),padfl=np.array([3.9,26.6,-31.2]),padfr=np.array([-3.9,26.6,-31.2]),oval=np.array([0,38.9,-54.5]),
 darmf=far(3.,29.6,1.6)*[-1,1,1],darmr=far(-6.,28.,1.6)*[-1,1,1],pfoot=np.array([-24.6,17.6,-9.6]),pcf=np.array([-24.8,23.8,9.8]),archtop=np.array([14.5,35.6,-11.6]),archlow=np.array([8.0,22.,-7.5]),ptop=np.array([-23.,39.2,-15.2]),pin=np.array([-.6,38.6,-15.5]),pinlow=np.array([-.4,24.,-9.]))
SH.update({'black-back-seat-2':((2048,1536),dict(tray=(868,958),qcrank=(482,292),qarmf=(612,465),qarmr=(826,432),padfl=(985,835),padfr=(893,735),oval=(1790,172))),
'black-back-seat':((2048,1536),dict(tray=(697,842),qcrank=(224,158),qarmf=(385,345),qarmr=(610,300),padfl=(810,735),padfr=(700,615),oval=(1525,55))),
'white-front-seats':((1080,1080),dict(darmf=(1017,205),darmr=(886,172),pfoot=(290,800),pcf=(780,1035),archtop=(725,121),archlow=(722,372),ptop=(105,240),pin=(525,105),pinlow=(650,400)))})
G0={'black-back-seat':((26,50,-14),(-5,25,-45)),'black-back-seat-2':((26,50,-16),(-5,25,-45)),'white-front-seats':((-45,55,15),(0,25,-5))}
def proj(q,X,wh): c=(np.atleast_2d(X)-q[3:6])@Ro.from_rotvec(q[:3]).as_matrix().T; return np.c_[wh[0]/2+q[6]*1000*c[:,0]/c[:,2],wh[1]/2+q[6]*1000*c[:,1]/c[:,2]]
def look(p,t):
    z=np.subtract(t,p)/np.linalg.norm(np.subtract(t,p)); x=np.cross(z,[0,1.,0]); x/=np.linalg.norm(x); return Ro.from_matrix(np.array([x,np.cross(z,x),z])).as_rotvec()
OUT=json.load(open(os.path.expanduser('blackcam.json'))) if os.path.exists(os.path.expanduser('blackcam.json')) else {}
if __name__=='__main__':
    for n,(wh,pts) in SH.items():
        X=np.array([K[k] for k in pts]); uv=np.array(list(pts.values()),float); best=None
        for p in ([G0[n][0],np.add(G0[n][0],(10,4,8)),np.add(G0[n][0],(-6,-3,6))] if n in G0 else ((32,50,2),(40,52,-4),(28,48,8))):
            for f in ((.8,1.1) if wh[0]==1080 else (1.4,2.0)):
                q0=np.r_[look(p,G0[n][1] if n in G0 else (0,32,6)),p,f]
                s=least_squares(lambda q:(proj(q,X,wh)-uv).ravel(),q0,loss='soft_l1',f_scale=12,x_scale=[.05]*3+[2]*3+[.2],max_nfev=300)
                if best is None or s.cost<best.cost: best=s
        q=best.x; e=np.linalg.norm(proj(q,X,wh)-uv,axis=1); print(n,'at',q[3:6].round(1),'f %.0f'%(q[6]*1000),dict(zip(pts,e.round().astype(int).tolist())))
        OUT[n]=dict(R=Ro.from_rotvec(q[:3]).as_matrix().tolist(),c=q[3:6].tolist(),f=q[6]*1000,wh=wh)
    json.dump(OUT,open(os.path.expanduser('blackcam.json'),'w'))
