# The hood opening's edge, from the finished body, in body inches
import json,struct,numpy as np
b=open('../car.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); D=b[28+n:]
def acc(i):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0)
    t={5126:'f4',5125:'u4',5123:'u2'}[a['componentType']]; c={'VEC3':3,'SCALAR':1}[a['type']]
    return np.frombuffer(D,t,a['count']*c,o).reshape(-1,c)
out={}
for nd in J['nodes']:
    if 'mesh' not in nd: continue
    for p in J['meshes'][nd['mesh']]['primitives']:
        T=acc(p['attributes']['POSITION'])[acc(p['indices']).ravel()].reshape(-1,3,3)*39.3700787
        out[nd['name']+':'+J['materials'][p['material']]['name']]=T.astype(float)
np.savez('body.npz',**{k.replace('/','_'):v for k,v in out.items()})
for k,v in out.items():
    if k.split(':')[0] in('hood','body','grille'): print(k,len(v),v.reshape(-1,3).min(0).round(1),v.reshape(-1,3).max(0).round(1))
