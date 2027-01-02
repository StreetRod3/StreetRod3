# The modeled frame's edges drawn over plate 15-2 -> frameover.png
import sys; sys.path[:0]=['../../../../tools','.']
import numpy as np, frame_nodes as f, starliner_to_glb as g, starliner_under as u
from PIL import Image,ImageDraw
im=Image.open('../photos/plate-15-2-frame.png').convert('RGB'); K=2; im=im.resize((im.width*K,im.height*K),3); d=ImageDraw.Draw(im)
u.LET_IN=False; car=g.Car(); u.frame(car)
T=np.concatenate([m for m in car.parts['chassis:chassis']])
T=T+[0,0.5-2.9,0]
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
E={}
q=np.round(T,3)
for t,m in zip(q,n):
    for a,b in ((0,1),(1,2),(2,0)):
        E.setdefault(tuple(sorted((tuple(t[a]),tuple(t[b])))),[]).append(m)
for (a,b),m in E.items():
    if len(m)==1 or m[0]@m[1]<.8:
        p=f.put(np.array([a,b])*[-1,1,1])*K; d.line([tuple(p[0]),tuple(p[1])],fill=(230,30,30),width=1)
im.crop((400,280,3400,2340)).resize((2000,1373),1).save('frameover.png')
