import numpy as np, ba
from cams import proj
from scipy.optimize import least_squares
o,X=ba.un(np.load('ba.npy'))
B={'radcap':dict(front=(943,947),left=(174,731)),
'plugP0':dict(front=(138,44),left=(570,16)),'plugP1':dict(front=(79,159),left=(445,82)),'plugP2':dict(front=(9,336),left=(295,177)),
'plugD0':dict(front=(1531,54),right=(1174,27)),
'hookP':dict(front=(114,236),left=(447,140)),
'termP':dict(front=(808,757),left=(317,603),right=(1403,640)),'termD':dict(front=(1030,757),left=(435,680),right=(1490,548)),
'ribtop':dict(front=(916,507),left=(462,447),right=(1363,394)),'notch':dict(front=(940,466),left=(490,419),right=(1357,361)),
'batFI':dict(front=(1297,200),left=(1315,377),right=(1077,107)),'batFO':dict(front=(1520,192),right=(1165,50)),'batRI':dict(front=(1214,80),left=(1410,250),right=(882,42)),
'wiperbolt':dict(left=(1030,64),right=(435,59)),'grommet':dict(left=(1022,26),right=(390,26)),
'clipO':dict(left=(772,60),right=(120,220),front=(440,44)),'clipI':dict(left=(895,90),right=(342,156),front=(620,48)),
'fwbolt':dict(front=(964,144),left=(1187,258)),'bracket':dict(front=(1010,203),left=(1256,346)),'loomclip':dict(front=(1090,90),left=(1332,227)),
'solenoid':dict(front=(1477,377),right=(1192,210))}
def tri(ob):
    f=lambda x:np.concatenate([(proj(o[n],[x])[0]-np.array(u)) for n,u in ob.items()])
    r=min((least_squares(f,s) for s in ([0,0,10.],[-10,10,10.],[-10,-10,10.],[10,0,12.])),key=lambda r:r.cost); return r.x,np.abs(f(r.x)).max()
if __name__=='__main__':
    for k,v in B.items():
        x,e=tri(v); print('%-9s'%k,'back %.1f  passenger %.1f  up %.1f'%tuple(x),' err px %.1f'%e, len(v))
