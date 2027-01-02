# ba3.npy -> cams.json: each photo's camera and the engine's place, in body inches
import numpy as np, json, ba3, ba2
p=np.load('ba3.npy'); o,X=ba2.un(p[:ba3.n2]); q=p[ba3.n2:]
c={}
for n,(R,at,f) in o.items():
    C=body=ba3.body(at[None],q)[0]; ax=[]
    for r in R: ax.append((ba3.body((at+r)[None],q)[0]-C))
    A=np.array(ax); A/=np.linalg.norm(A,axis=1)[:,None]; c[n]=dict(c=C.tolist(),R=A.tolist(),f=float(f))
K=4.5/.5193; M=np.array([ba3.body(np.eye(3)[i:i+1]*K,q)[0]-ba3.body(np.zeros((1,3)),q)[0] for i in range(3)]).T
json.dump(dict(cams=c,engine=dict(M=M.tolist(),t=ba3.body(np.zeros((1,3)),q)[0].tolist())),open('cams.json','w'))
print(json.load(open('cams.json'))['engine'])
