# who.py: which parts lie under a photo's pixel, nearest first, straight from the built file
import json,struct,sys,numpy as np
exec(open('cabmeas.py').read())
d=open('car.glb','rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); b=d[28+n:]
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; t={5126:np.float32,5125:np.uint32}[a['componentType']]; k={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
    return np.frombuffer(b,t,a['count']*k,v['byteOffset']).reshape(-1,k)
T=[]
for nd in j['nodes']:
    if 'mesh' in nd and nd['name'] in('body','door','interior','hood','trunk'):
        for p in j['meshes'][nd['mesh']]['primitives']: T.append((nd['name']+':'+j['materials'][p['material']]['name'],acc(p['attributes']['POSITION'])[acc(p['indices']).ravel()].reshape(-1,3,3).astype(float)/.0254))
def who(c,u,k=6,clip=0):
    o,r=ray(c,*u); out=[]
    for name,t in T:
        e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0]; h=np.cross(r,e2); a=(e1*h).sum(1); a=np.where(np.abs(a)<1e-12,1e-12,a); s=o-t[:,0]; uu=(s*h).sum(1)/a; q=np.cross(s,e1); vv=(q@r)/a; w=(e2*q).sum(1)/a
        for i in np.flatnonzero((uu>=0)&(vv>=0)&(uu+vv<=1)&(w>clip)): out.append((round(w[i],1),name,(o+w[i]*r).round(1).tolist(),np.ptp(t[i],0).round(1).tolist()))
    return sorted(out)[:k]
