import json,sys,numpy as np
sys.path.insert(0,'../../../../tools'); import starliner_shape as sh, starliner_to_glb as s
P=json.load(open('pose.json')); F=json.load(open('frcam.json'))
O={('34',1):[(1103,443),(1099,460),(1095,480),(1092,497),(1089.5,515),(1086.5,535),(1084,560),(1082,580),(1081,600),(1080,620),(1079,640),(1078.5,660),(1078,680)],
('34',-1):[(461,440),(467,455),(470,466),(473.5,480),(477.5,497),(481,515),(484,530),(487,550),(489.5,570),(491.5,590),(493,610),(494.5,630),(495.5,650),(496.5,670)],
('23',1):[(645,564),(636,574),(626,583),(616,592),(606,602),(597,611)],('21',-1):[(1020,567),(1030,576),(1040,585),(1050,593),(1055,598)],('6',1):[(518,678),(508,688),(500,697)]}
for (n,side),q in O.items():
    c=P[n] if n=='34' else F[n]; o=c.get('o') or (0,0); r=[]
    for u,v in q:
        d=np.array([(u-800-o[0])/c['f'],(v-533.5-o[1])/c['f'],1])@np.array(c['R']); t=np.linspace(60,460,8000); X=np.array(c['c'])+t[:,None]*d
        k=np.argmax(sh.field(np.abs(X[:,0]),X[:,1],X[:,2])<0); x,y,z=X[k]; r.append((round(float(z),1),round(float(abs(x)),2),round(float(y),1),'now',round(float(s.HOOD_SIDE(z)),2)))
    print(n,side,r)
print('--- depth at the seam')
fy=[25.9,27.2,28.5,29.9,31.3,32.6,33.8]; fx=[21.52,21.66,21.8,21.95,22.1,22.32,22.67]
z=np.arange(60,95,.01)
for (n,side),q in O.items():
    if n=='34': continue
    c=F[n]; o=c.get('o') or (0,0); r=[]
    for u,v in q:
        d=np.array([(u-800-o[0])/c['f'],(v-533.5-o[1])/c['f'],1])@np.array(c['R']); y=27.
        for _ in range(8):
            X=np.array(c['c'])+d*(side*np.interp(y,fy,fx)-c['c'][0])/d[0]; y=X[1]
        x=np.interp(y,fy,fx); f=sh.field(np.full(len(z),x),np.full(len(z),y),z); r.append((round(float(y),2),'photo z',round(float(X[2]),2),'body',round(float(z[np.where(f<0)[0][-1]]),2)))
    print(n,r)
