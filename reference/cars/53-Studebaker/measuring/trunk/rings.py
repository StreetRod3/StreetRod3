from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import numpy as np, cam
from PIL import Image,ImageDraw
def conic(P):
    c=P.mean(0); s=P.std(); x,y=((P-c)/s).T; D=np.c_[x*x,x*y,y*y,x,y,np.ones(len(x))]; v=np.linalg.svd(D)[2][-1]
    return v,c,s
def err(m,P):
    v,c,s=m; x,y=((P-c)/s).T; f=np.c_[x*x,x*y,y*y,x,y,np.ones(len(x))]@v; g=np.hypot(2*v[0]*x+v[1]*y+v[3],v[1]*x+2*v[2]*y+v[4]); return np.abs(f)/np.maximum(g,1e-9)*s
def clean(P,tol=2.5):
    r=np.random.default_rng(1); best=None
    for _ in range(4000):
        q=P[r.choice(len(P),6,False)]; m=conic(q); v=m[0]
        if v[1]**2-4*v[0]*v[2]>=0: continue
        k=err(m,P)<tol
        if best is None or k.sum()>best.sum(): best=k
    for _ in range(3): best=err(conic(P[best]),P)<tol
    return P[best]
if __name__=='__main__':
    A,B=cam.rings(); a,b=clean(A),clean(B); print(len(A),len(a),len(B),len(b)); np.save('ring_white.npy',a); np.save('ring_rim.npy',b)
    i=Image.open(str(ROOT)+'/reference/cars/53-Studebaker/photos/hyman-trunk-spare.png').convert('RGB'); d=ImageDraw.Draw(i)
    for P,c in ((A,'orange'),(a,'cyan'),(B,'orange'),(b,'lime')):
        for x,y in P: d.ellipse([x-3,y-3,x+3,y+3],fill=c)
    i.crop((640,260,1600,900)).save('rings.png')
