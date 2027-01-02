# The frame from plate 15-2, a parallel projection: both rails' top edges traced in pixels, each
# point paired with its mirror image along the cross members' direction. The front spring seats and
# the middle of the rear springs are a wheelbase apart.
import numpy as np, sys
from scipy.optimize import brentq
RI=[(417,173),(450,193),(480,213),(502,229),(556,262),(577,283),(607,300),(643,327),(703,377),(743,407),(800,450),(843,480),(900,503),(950,523),(1000,547),(1037,563),(1100,603),(1140,628),(1200,670),(1227,687),(1253,693),(1300,697),(1347,698),(1373,703),(1400,717),(1450,755),(1500,798),(1550,840),(1580,867),(1620,890),(1647,903)]
RO=[(427,162),(460,182),(485,196),(510,203),(535,202),(580,228),(590,245),(600,262),(625,290),(650,312),(680,337),(700,353),(750,397),(800,429),(850,462),(900,488),(950,507),(1000,524),(1020,533),(1050,550),(1100,583),(1140,610),(1200,652),(1250,677),(1300,682),(1350,684),(1380,689),(1400,700),(1450,740),(1500,781),(1550,824),(1600,864),(1625,880)]
LI=[(240,339),(300,370),(332,390),(373,425),(400,433),(427,453),(450,477),(500,528),(550,569),(600,606),(650,637),(700,672),(750,717),(797,757),(850,785),(900,814),(950,841),(1000,872),(1030,882),(1060,884),(1100,883),(1120,881),(1150,886),(1173,897),(1200,922),(1250,978),(1300,1031),(1333,1077),(1347,1095),(1370,1104),(1390,1115)]
LO=[(228,348),(250,361),(276,380),(296,403),(305,428),(310,450),(342,458),(370,461),(400,472),(430,487),(450,503),(500,553),(550,599),(600,629),(650,657),(700,696),(750,740),(800,780),(850,808),(900,833),(950,861),(1000,889),(1060,896),(1100,897),(1130,898),(1158,907),(1180,923),(1200,945),(1250,999),(1300,1053),(1348,1105),(1400,1137)]
# cross member ends, right then left: what direction 'across' is
X=[((1025,548),(795,764)),((1341,690),(1126,887)),((1632,886),(1382,1114)),((417,173),(228,348)),((427,162),(240,339)),((550,203),(342,405))]
K=np.array([(b[1]-a[1])/(a[0]-b[0]) for a,b in X]); WB=820.0; U0=446.0
def dense(p,n=900):
    p=np.array(p,float); k=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; t=np.linspace(0,k[-1],n); return np.c_[np.interp(t,k,p[:,0]),np.interp(t,k,p[:,1])]
def solve(R,L,phi,k=None):
    k=K.mean() if k is None else k; st=np.radians(phi); tan=k/np.sin(st); sx=WB/120.5; cx=sx/tan          # px an inch, along z and x, sideways in the picture
    s=np.hypot(sx,cx); R,L=dense(R),dense(L); d=np.array([-1,k]); out=[]
    # Each right point's mirror image: where the line across from it meets the left rail.
    c=lambda p:p[...,1]+k*p[...,0]
    cl=c(L)
    for p in R[::15]:
        h=np.flatnonzero(np.diff(np.sign(cl-c(p))))
        if len(h)==0: continue
        i=h[0]; f=(c(p)-cl[i])/(cl[i+1]-cl[i]); q=L[i]+f*(L[i+1]-L[i]); m=(p+q)/2
        z=60.25-(m[0]-U0)/sx; y=-(m[1]-(U0-m[0])*0)/(s*np.cos(st)); y+= (60.25-z)*(cx*np.sin(st))/(s*np.cos(st))
        out.append((z,(p[0]-q[0])/2/cx,y))
    return np.array(out)
if __name__=='__main__':
    print('across slopes',K.round(3))
    for phi in (35,40,45,50,55):
        a=solve(RI,LI,phi); y0=np.interp(-10,a[::-1,0],a[::-1,2]); g=lambda z,c:np.interp(z,a[::-1,0],a[::-1,c])
        print(phi,' z:',' '.join(f'{z:4d}:{g(z,1):.1f}/{g(z,2)-y0:+.1f}' for z in (76,70,40,30,20,10,0,-10,-20,-28,-36,-45,-55,-60,-70,-80,-90,-96)), 'ends',a[0,0].round(1),a[-1,0].round(1))
