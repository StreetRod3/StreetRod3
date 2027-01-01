import json,struct,numpy as np,sys
sys.path.insert(0,'..')
from solve import proj
b=open('../car.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i,t,w):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; return np.frombuffer(B,t,a['count']*w,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
T=[];K=[]
for N in J['nodes']:
    if 'mesh' not in N: continue
    for p in J['meshes'][N['mesh']]['primitives']:
        q=acc(p['attributes']['POSITION'],'<f4',3)/.0254+np.array(N.get('translation',[0,0,0]))/.0254; c=J['accessors'][p['indices']]['componentType']; f=acc(p['indices'],'<u4' if c==5125 else '<u2',1).reshape(-1,3); t=q[f]; t=t[(t[:,:,2].max(1)<-60)&(t[:,:,1].min(1)<20)]
        T.append(t); K+=[N['name']+':'+J['materials'][p['material']]['name']]*len(t)
T=np.concatenate(T); K=np.array(K); q=json.load(open('../pose.json'))['35']; R=np.array(q['R']); c=np.array(q['c'])
for x in (690,713,915,930):
    out=[]
    for y in np.arange(850,892,3):
        d=np.array([(x-800)/q['f'],(y-533.5)/q['f'],1])@R; a,e,g=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0]; h=np.cross(d,g); det=(e*h).sum(1); det=np.where(abs(det)<1e-12,1e-12,det); s=c-a; u=(s*h).sum(1)/det; w=np.cross(s,e); v=(w@d)/det; t=(g*w).sum(1)/det
        k=(u>=0)&(v>=0)&(u+v<=1)&(t>1); 
        if k.any(): i=np.where(k)[0][t[k].argmin()]; P=c+d*t[i]; out.append('%d %s (y%.1f z%.1f)'%(y,K[i],P[1],P[2]))
        else: out.append('%d -'%y)
    print(x,' | '.join(out))
