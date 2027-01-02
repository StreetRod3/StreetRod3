# The fold along each fender and the hood's rear seal, as traced in the photos
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import numpy as np
from PIL import Image
P=str(ROOT)+'/reference/cars/53-Studebaker/photos/hyman-engine-'
def edge(n,guess,w=16,sign=1,step=12):
    "strongest light-to-dark step (green channel) across a guessed polyline"
    im=np.asarray(Image.open(P+n+'.png').convert('RGB'),float)[:,:,1]
    g=np.array(guess,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(g,axis=0).T))]; s=np.arange(0,t[-1],step)
    c=np.c_[np.interp(s,t,g[:,0]),np.interp(s,t,g[:,1])]; d=np.gradient(c,axis=0); d/=np.hypot(*d.T)[:,None]; m=np.c_[-d[:,1],d[:,0]]
    k=np.arange(-w,w+1); out=[]
    for a,b in zip(c,m):
        q=a+k[:,None]*b; i=np.round(q).astype(int)
        if (i<2).any() or (i[:,0]>1597).any() or (i[:,1]>1064).any(): continue
        v=im[i[:,1],i[:,0]]; v=np.convolve(v,[.25,.5,.25],'same'); h=sign*(v[6:]-v[:-6]); j=h[1:-1].argmax()+1
        if h[j]>25: out.append(a+(k[j]+3)*b)
    return np.array(out)
LINES={('right','D'):edge('right',[(1170,0),(1250,38),(1395,118),(1500,180),(1597,245)],sign=-1),
 ('left','P'):edge('left',[(5,352),(100,290),(200,215),(300,155),(400,97),(545,5)],sign=-1),
 ('front','P'):edge('front',[(3,262),(30,190),(75,95),(118,20)],sign=-1)}
if __name__=='__main__':
    from PIL import ImageDraw
    S=Image.new('RGB',(1640,1120)); 
    for (n,s),b,at in ((('right','D'),(1150,0,1600,280),(0,0)),(('left','P'),(0,0,560,370),(0,570)),(('front','P'),(0,0,160,280),(1160,570))):
        i=Image.open(P+n+'.png').convert('RGB'); d=ImageDraw.Draw(i)
        for x,y in LINES[n,s]: d.point([(x,y),(x+1,y),(x,y+1)],fill=(0,255,255))
        S.paste(i.crop(b).resize(((b[2]-b[0])*2,(b[3]-b[1])*2),0),at); print(n,len(LINES[n,s]),LINES[n,s][::6].round().tolist())
    S.save('fold.png')
