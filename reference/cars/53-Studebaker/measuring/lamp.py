import json,sys,numpy as np
sys.path.insert(0,'../../../../tools'); import make_starliner_grille as g
F=json.load(open('frcam.json')); L=g.LENS
def inside(X):
    x=np.abs(X[:,0]); t,f,m,h=(np.asarray(L[k](x)) for k in ('top','foot','mid','half'))
    a=np.abs((X[:,1]-(t+f)/2)/((t-f)/2)); b=np.abs((X[:,2]-m)/h); return (a**2.8+b**2.8<1)&(x>27.7)&(x<33.3)
Q={'23':dict(frame=[(671,703),(690,703),(690,726),(671,718)],window=[(676,704),(683,705),(683,719),(675,718)],ribsL=[(646,698),(669,700),(648,713),(669,718)],ribsR=[(692,708),(716,711),(692,724),(716,729)]),
'21':dict(frame=[(993,681),(978,682),(979,703),(993,698)],window=[(991,684),(986,684),(986,697),(991,696)],ribsL=[(1016,677),(996,681),(1016,690),(996,697)],ribsR=[(976,685),(953,690),(976,701),(955,705)])}
for n,q in Q.items():
    c=F[n]; o=c.get('o') or (0,0)
    for k,ps in q.items():
        r=[]
        for u,v in ps:
            d=np.array([(u-800-o[0])/c['f'],(v-533.5-o[1])/c['f'],1])@np.array(c['R']); X=np.array(c['c'])+np.linspace(60,460,40000)[:,None]*d
            w=np.where(inside(X))[0]; r.append(tuple(np.abs(X[w[0]]).round(2).tolist()) if len(w) else None)
        print(n,k,r)
for x in (28,29,30,31,32): print(x,[round(float(L[k](x)),2) for k in ('top','foot','mid','half')])
