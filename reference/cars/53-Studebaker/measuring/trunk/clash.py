"""The trunk in a built car: python3 clash.py car.glb"""
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys,json,struct,numpy as np
sys.path.insert(0,str(ROOT)+'/tools'); F=sys.argv[1]; sys.argv=['x']
import starliner_under as u, starliner_trunk as t, starliner_shape as shape
from scipy.spatial.transform import Rotation as Ro
b=open(F,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]; N=J['nodes']; up={c:i for i,x in enumerate(N) for c in x.get('children',[])}
def pts(name):
    o={}
    for i,x in enumerate(N):
        if 'mesh' not in x or x['name'].replace('_mesh','')!=name: continue
        for p in J['meshes'][x['mesh']]['primitives']:
            a=J['accessors'][p['attributes']['POSITION']]; v=np.frombuffer(B,'<f4',a['count']*3,J['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1,3).astype(float)
            if i in up: q=N[up[i]]; v=Ro.from_quat(q.get('rotation',[0,0,0,1])).apply(v)+q.get('translation',[0,0,0])
            o[J['materials'][p['material']]['name']]=v/.0254
    return o
for m,v in pts('spare').items():
    d=v[:,1]-u.basin(v[:,0],v[:,2])-t.MAT_UP; i=d.argmin(); print('spare',m,'lowest over the mat %.2f'%d[i],v[i].round(1),'| most outside the skin %.2f'%shape.field(np.abs(v[:,0]),v[:,1],v[:,2]).max())
for k in ('chassis','running_gear'):
    for m,v in pts(k).items():
        q=v[(v[:,2]<-57.5)&(np.abs(v[:,0])<u.BASIN_X(v[:,2]))&(v[:,1]>15)]
        if len(q): d=q[:,1]-u.pan_y(q[:,0],q[:,2]); i=d.argmax(); print(k,m,'highest against the pan %.2f'%d[i],q[i].round(1),(d>0).sum(),'points through')
S=pts('spare')['rubber']; L=pts('trunk')['paint']; print('lid shut: lowest inside over the spare %.1f'%L[(np.abs(L[:,0]+10)<12)&(L[:,2]>-96)][:,1].min(),'spare top %.1f'%S[:,1].max())
