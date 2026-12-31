from fr2 import *
x,O,I,S=pickle.load(open('fr.pkl','rb')); C=cams(x)
KK={'23':((300,540),1900/460),'22':((860,480),1900/740),'21':((850,560),1900/550),'34':((780,680),1800/550/D)}
L=dict(bar_tip=dict(a23=(285,378),a22=(240,250),a34=(290,162),a21=(1388,190)),strip_start=dict(a23=(338,335),a22=(328,220),a34=(347,138)),strip_end=dict(a23=(1322,600),a22=(1412,150),a34=(1078,137),a21=(652,368)),
neck_top=dict(a23=(1462,592),a22=(1535,110),a34=(1167,125),a21=(562,355)),joint_bot=dict(a23=(1418,718),a22=(1545,216),a34=(1172,187),a21=(585,468)),lens_top=dict(a23=(1535,565),a22=(1522,66),a34=(1161,100),a21=(485,330)),
lens_tip=dict(a23=(1830,730),a22=(1843,125),a34=(1385,152),a21=(312,440)),lens_low=dict(a23=(1790,800),a22=(1790,190),a34=(1368,187),a21=(350,512)),step=dict(a23=(1350,612),a22=(1418,165),a34=(1085,150),a21=(632,380)),
bar_low_mid=dict(a34=(700,182),a22=(800,262)),bar_low_a=dict(a34=(400,182),a22=(420,288)))
def tri(d):
    A_=[];
    def f(p): return np.concatenate([proj(C[k[1:]],(p*[SGN.get(k[1:],1),1,1])[None])[0]-(np.array(q)/KK[k[1:]][1]+KK[k[1:]][0]) for k,q in d.items()])
    s=least_squares(f,[18,22,84.],loss='soft_l1'); return s.x,f(s.x)
if __name__=='__main__':
    for n,d in L.items():
        p,r=tri(d); print('%-12s'%n,p.round(2),{k[1:]:tuple(r[2*i:2*i+2].round(1)) for i,k in enumerate(d)})
    for X in (8,12,18,24,28,32):
        k=np.argsort(np.abs(I[:,0]-X)); up=[i for i in k if I[i,1]>22.6][0]; dn=[i for i in k if I[i,1]<22][0]; print(X,'inner edge top',I[up].round(2),'bottom',I[dn].round(2))
