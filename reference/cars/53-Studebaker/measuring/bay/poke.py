"""Cabin and door points outside the body's skin: python3 poke.py car.glb"""
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys,json,struct,numpy as np
sys.path.insert(0,str(ROOT)+'/tools'); f=sys.argv[1]; sys.argv=['x']
import starliner_shape as shape
b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; k={'VEC3':3,'SCALAR':1,'VEC2':2}[a['type']]
    return np.frombuffer(B,{5126:'<f4',5125:'<u4'}[a['componentType']],a['count']*k,v['byteOffset']).reshape(-1,k)
for nd in J['nodes']:
    if 'mesh' not in nd or nd['name'] not in ('interior','door'): continue
    for p in J['meshes'][nd['mesh']]['primitives']:
        v=acc(p['attributes']['POSITION'])/.0254; m=J['materials'][p['material']]['name']
        v=v[(v[:,1]>20)]
        if not len(v): continue
        q=shape.field(np.abs(v[:,0]),v[:,1],v[:,2]); w=v[q>-.02]; 
        if len(w): print(nd['name'],m,len(w),'worst %.2f'%q.max(),w.min(0).round(1),w.max(0).round(1))
x=np.array([26.4,27,28,29,29.7]); 
for z in (20.5,22.5,23.45):
    y=np.linspace(36,41,501); print(z,[float(y[shape.field(np.full(501,a),y,np.full(501,z))<0].max().round(2)) for a in x])
