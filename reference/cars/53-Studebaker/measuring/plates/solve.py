import sys; sys.path.insert(0,'..')
import numpy as np
from scipy.optimize import least_squares
import at
def corners(x,y,z,lean,end):
    n=np.array([0,np.sin(lean),end*np.cos(lean)]); r=np.cross([0,1.,0],n); r/=np.linalg.norm(r); u=np.cross(n,r)
    return np.array([np.array([x,y,z])+a*6*r+b*3*u for a,b in((-1,1),(1,1),(1,-1),(-1,-1))])
def proj(s,p):
    q=at.d[s]; v=(p-np.array(q['c']))@np.array(q['R']).T; return v[:,:2]/v[:,2:]*q['f']+[800,533.5]
# corners in the photo's pixels, as seen: top left, top right, bottom right, bottom left
F=np.array([(302,130),(823,136),(821,394),(300,387)])/3+[600,740]
B=np.array([(349,712-545),(933,712-545),(931,988-545),(349,983-545)])/3+[600,740]
for s,px,end,use,z0 in(('34',F,1,[0,1,2,3],97),('35',B,-1,[2,3],-103)):
    for z in np.arange(z0-3,z0+3.1,1.0):
        best=least_squares(lambda q:(proj(s,corners(q[0],q[1],z,q[2],end))-px)[use].ravel(),[0,16,0.0]) if len(use)>2 else least_squares(lambda q:(proj(s,corners(q[0],q[1],z,0,end))-px)[use].ravel(),[0,16])
        print(s,'z %.1f'%z,np.round(best.x,2),'miss px',round(float(np.sqrt((best.fun**2).mean())),2))
