# the dials' figures out of the square-on photos: each dial's ellipse made a circle, the cream figures thresholded, outlines in dial radii
import numpy as np, json, sys
from PIL import Image, ImageFilter
from scipy import ndimage as nd
P='../photos/'; S=1200
D={'speedo':('black-gauge-speedometer',(681,956,609,598)),'ammeter':('black-gauge-ammeter-gas',(1172,767,485,483)),'oil':('black-gauge-clock-oil',(1427,868,303,303)),'clock':('black-gauge-clock-oil',(644,842,322,313))}
for n,(f,(cx,cy,rx,ry)) in D.items():
    im=Image.open(P+f+'.png').convert('RGB'); k=1.0
    I=im.transform((S,S),Image.AFFINE,(2*rx/S,0,cx-rx,0,2*ry/S,cy-ry),Image.BICUBIC); a=np.asarray(I,float); g=a.min(2)
    base=nd.minimum_filter(nd.gaussian_filter(g,3),61); base=nd.gaussian_filter(base,25); t=g-base; m=t>float(70)
    y,x=np.mgrid[:S,:S]; r=np.hypot(x-S/2,y-S/2)/(S/2); m&=r<.985
    lab,c=nd.label(m); s=nd.sum(m,lab,range(1,c+1)); m=np.isin(lab,1+np.flatnonzero(s>150)); np.save(f'out/dial_{n}.npy',m)
    o=Image.new('RGB',(2*S,S)); o.paste(I,(0,0)); o.paste(Image.fromarray((m*255).astype('uint8')).convert('RGB'),(S,0)); o.resize((1000,500)).save(f'out/dial_{n}.png')
o=Image.new('RGB',(2000,1000))
for i,n in enumerate(D): o.paste(Image.open(f'out/dial_{n}.png'),(1000*(i%2),500*(i//2)))
o.save('out/dials.png')
