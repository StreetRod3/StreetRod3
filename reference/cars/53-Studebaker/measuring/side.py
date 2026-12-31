import json,sys,numpy as np
sys.path.insert(0,'../../../../tools'); import starliner_shape as sh
P=json.load(open('pose.json'))
def ray(n,u,v):
    q=P[n]; o=q.get('o') or (0,0); R=np.array(q['R']); d=np.array([(u-800-o[0])/q['f'],(v-533.5-o[1])/q['f'],1])@R; return np.array(q['c']),d
L={'34L':[(502.4,249.6),(506.4,257),(494.6,301.5),(481.5,356.6),(469.7,402.5)],'34R':[(1059.7,255),(1054.5,260.9),(1069.4,312),(1083.3,361.8),(1094.6,407.7)],'35L':[(487.8,256.3),(468.7,307.2),(453.2,372),(444,427.5)]}
if __name__=='__main__':
    for k,q in L.items():
        print(k)
        for u,v in q:
            c,d=ray(k[:2],u,v); r=[]
            for z in ((0,5,10,15,20) if k[:2]=='34' else (-34,-25,-15,-5,5)):
                p=c+d*(z-c[2])/d[2]; r.append((z,round(float(abs(p[0])),2),round(float(p[1]),2)))
            print('  ',(u,v),r)
