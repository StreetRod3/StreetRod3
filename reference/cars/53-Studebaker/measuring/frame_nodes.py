import frame15 as f, numpy as np
PHI=float(__import__('os').environ.get('PHI','50.5')); k=f.K.mean(); st=np.radians(PHI); sx=f.WB/120.5; cx=sx/(k/np.sin(st)); cy=np.hypot(sx,cx)*np.cos(st); zv=cx*np.sin(st)
IN,OUT=f.solve(f.RI,f.LI,PHI),f.solve(f.RO,f.LO,PHI)
g=lambda a,z,c:np.interp(z,a[::-1,0],a[::-1,c])
flat=np.arange(-34,30,4.)
TOP=10.7
base=[np.mean(g(a,flat,2)) for a in (IN,OUT)]
# picture = V0 + back*zv - across*... - up*cy
V0=-np.mean(base)*cy*-1 if 0 else None
def put(p):
    "x right positive here, y, z -> plate pixels"
    x,y,z=np.asarray(p,float).T; return np.c_[f.U0+(60.25-z)*sx+x*cx, C0+(60.25-z)*zv-x*cx*k-(y-TOP)*cy]
C0=-np.mean(base)*cy
def lift(u,v,x):
    "the height and z of a picture point known to be x right of the middle"
    z=60.25-(u-f.U0-x*cx)/sx; return z,TOP+(C0+(60.25-z)*zv-x*cx*k-v)/cy
if __name__=='__main__':
    print('px/in across %.2f along %.2f,%.2f up %.2f'%(cx,sx,zv,cy), 'bases',base)
    for z in (74,71,68,64,60,56,52,48,45,42,38,34,30,24,16,8,2,-4,-10,-20,-30,-35,-39,-43,-47,-51,-55,-59,-63,-67,-71,-76,-82,-88,-93,-95.8):
        print(z,'in %.1f out %.1f top %.1f/%.1f'%(g(IN,z,1),g(OUT,z,1),TOP+g(IN,z,2)-base[0],TOP+g(OUT,z,2)-base[1]))
    for n,u,v,x in (('7 front edge mid',435,308,0),('7 rear edge mid',455,339,0),('7 rear at x11',512,305,11),('7 rear at -11',402,390,-11),('tower top R',550,199,18.5),('tower top L outer front',342,378,-17),('tower L rear inner',373,390,-14),
      ('8 mid',632,508,0),('8 padR top',680,440,8),('8 padL top',575,540,-8),('8 endR',710,395,14.5),('8 endL',548,567,-14.5),('9 end R',1025,548,20),('9 hump',908,633,0),('9 beside',960,600,7.5),('9 L beside',860,690,-7.5),('10 endR',1341,690,18.5),('10 endL',1126,887,-18.5),('10 mid',1233,771,0),('10 mid rear',1247,780,0),('10 x9',1290,722,9),
      ('15 endR',1632,886,21.5),('15 endL',1382,1114,-21.5),('15 bendR',1605,932,17),('15 mid',1507,1020,0),('15 bendL',1430,1093,-14),('shackle R',1553,857,21.5),('shackle L',1305,1083,-21.5)):
        z,y=lift(u,v,x); print('%-22s z %.1f y %.1f'%(n,z,y))
