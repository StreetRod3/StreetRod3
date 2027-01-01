import json,numpy as np
q=json.load(open('cabcam.json'))['A']; R=np.array(q['R']); c=np.array(q['c']); bow=lambda x:-.00176*x*x
def hit(uv,s):
    d=R.T@np.array([(uv[0]-800)/q['f'],(uv[1]-533.5)/q['f'],1]); lo,hi=10.,90.
    f=lambda t:(lambda p:p[2]-(20.65+s*(37.5-p[1])+bow(p[0])))(c+t*d)
    for _ in range(60):
        m=(lo+hi)/2
        if f(m)>0: hi=m
        else: lo=m
    return (c+lo*d).round(2)
E={'speaker L':((910,347),(932,386)),'speaker R':((1052,380),(1080,433)),'ash L':((1080,390),(1098,430)),'ash R':((1157,412),(1177,450)),'glove L':((1171,386),(1208,476)),'glove R':((1548,490),(1552,588))}
for s in (.17,.5,.7,.85,1.0): print(s,{n:round(float(hit(a,s)[0]-hit(b,s)[0]),2) for n,(a,b) in E.items()})
for s in (.7,.85): print(s,{n:(hit(a,s).tolist(),hit(b,s).tolist()) for n,(a,b) in E.items()},'foot',[hit(u,s).tolist() for u in ((900,380),(1000,405),(1300,500),(1450,552))])
print('knob at z 23,24:',[ (c+(z-c[2])/(R.T@np.array([(1265-800)/q['f'],(515-533.5)/q['f'],1]))[2]*(R.T@np.array([(1265-800)/q['f'],(515-533.5)/q['f'],1]))).round(1).tolist() for z in (22,24,26)])
