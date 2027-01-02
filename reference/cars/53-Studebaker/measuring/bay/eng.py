# The game's 232 in inches: x back, y to the passenger's side, z up from the crank
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import json,struct,numpy as np
A=str(ROOT)+'/assets/parts/'; K=4.5/0.5193
def load(f):
    b=open(A+f+'.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); D=b[28+n:]; out={}
    def acc(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0)
        t={5126:'f4',5125:'u4',5123:'u2'}[a['componentType']]; c={'VEC3':3,'SCALAR':1}[a['type']]
        return np.frombuffer(D,t,a['count']*c,o).reshape(-1,c)
    for nd in J['nodes']:
        if 'mesh' in nd:
            out[nd['name']]=np.concatenate([acc(p['attributes']['POSITION'])[acc(p['indices']).ravel()].reshape(-1,3,3) for p in J['meshes'][nd['mesh']]['primitives']]).astype(float)
    return out
def parts(T):
    "connected pieces"
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    _,i=np.unique(np.round(T.reshape(-1,3),4),axis=0,return_inverse=True); i=i.reshape(-1,3); n=i.max()+1
    l=cc(coo_matrix((np.ones(len(i)*2),(np.r_[i[:,0],i[:,1]],np.r_[i[:,1],i[:,2]])),(n,n)))[1][i[:,0]]
    return [T[l==k] for k in np.unique(l)]
