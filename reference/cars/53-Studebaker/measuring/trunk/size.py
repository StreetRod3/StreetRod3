import numpy as np, json, s7, split
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull
import glob
q=np.array(json.load(open('cam.json'))['p'])
i=Image.open('/home/hellmark/Code/StreetRod3/reference/cars/53-Studebaker/photos/hyman-trunk-spare.png').convert('RGB'); d=ImageDraw.Draw(i)
S=q[7:10]; N=np.array([q[10],1,q[11]]); N/=np.linalg.norm(N); f=np.array([0,0,1.])-N*N[2]; f/=np.linalg.norm(f); l=np.cross(N,f)
V=s7.V; print('tire half width',np.abs(V[:,0]).max(),'radius',np.hypot(V[:,1],V[:,2]).max())
for k,c in((.96,'yellow'),(1.0,'cyan'),(1.04,'lime')):
    v=S+(V*[1,k,k])@np.stack([-N,f,-l]); p=split.proj(q,v); h=p[ConvexHull(p).vertices]; d.line([tuple(a) for a in np.r_[h,h[:1]]],fill=c,width=2); print(k,'left edge x',h[:,0].min().round(1))
i.save('size.png')
