import sys,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_dilation
def ov(n,box=None,s=1,col=(0,255,60)):
    p=np.array(Image.open(f'user2/{n}.png').convert('RGB')).astype(float); i=np.array(Image.open(f'out/i{n}.png').convert('RGB')).astype(int)
    e=np.zeros(i.shape[:2],bool); e[:,1:]|=np.abs(np.diff(i,axis=1)).sum(2)>40; e[1:]|=np.abs(np.diff(i,axis=0)).sum(2)>40
    b=box or (0,0,1600,1067); P=Image.fromarray(p.astype('uint8')).crop(b); P=P.resize((int(P.size[0]*s),int(P.size[1]*s)),3); E=Image.fromarray((e*255).astype('uint8')).crop(b).resize(P.size,1 if s<1 else 2); a=np.array(P); m=np.array(E)>110; a[m]=col; return Image.fromarray(a)
if __name__=='__main__':
    n,o=sys.argv[1:3]; b=tuple(map(int,sys.argv[3:7])) if len(sys.argv)>4 else None; ov(n,b,float(sys.argv[7]) if len(sys.argv)>7 else 1).save(o)
