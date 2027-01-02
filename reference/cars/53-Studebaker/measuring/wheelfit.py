exec(open('cabin2.py').read().split("if __name__")[0])
from PIL import Image,ImageDraw
ra=np.array([(310,80),(400,115),(455,190),(484,300),(484,420),(462,560),(420,680),(340,790),(240,835),(150,785),(100,690),(76,580),(72,430),(88,320),(115,240),(165,165),(230,103)],float)/1.8+[340,60]
rb=(np.array([(720,38),(790,75),(860,150),(930,250),(990,350),(1045,460),(1090,580),(1118,700),(1118,790),(1075,850),(1000,840),(920,770),(850,690),(785,590),(725,480),(680,380),(650,270),(636,160),(655,75)],float)-[582,0])/1.5517+[220,0]
def ring(w,m=200):
    n=np.array([w[5],np.sin(w[3]),-np.cos(w[3])]); n/=np.linalg.norm(n); e1=np.cross([0,1,0],n); e1/=np.linalg.norm(e1); e2=np.cross(n,e1); t=np.linspace(0,2*np.pi,m); return w[:3]+w[4]*(np.cos(t)[:,None]*e1+np.sin(t)[:,None]*e2)
def miss(w,c,e):
    p=pr(c,ring(w))[0]; d=e[:,None]-p[None]; k=(d**2).sum(2).argmin(1); return d[np.arange(len(e)),k].ravel()
f=lambda w:np.r_[miss(w,A,ra),miss(w,B,rb)]
best=min((least_squares(f,(12,38,4,l,R,0.),loss='soft_l1',f_scale=3) for l in (.2,.5,.8) for R in (7.5,9)),key=lambda r:r.cost)
w=best.x; e=np.linalg.norm(f(w).reshape(-1,2),axis=1); k=len(ra)
print('center',w[:3].round(2),'lean',np.degrees(w[3]).round(1),'R',w[4].round(2),'side',w[5].round(3),'px A',e[:k].mean().round(1),'B',e[k:].mean().round(1),'max',e.max().round(1))
R='../photos/'; O=[]
for n,c,pts,b in (('hyman-front-seat-dash',A,ra,(340,60,660,560)),('hyman-front-seat',B,rb,(220,0,620,580))):
    im=Image.open(R+n+'.png').convert('RGB'); d=ImageDraw.Draw(im); d.line([tuple(p) for p in pr(c,ring(w))[0]],fill=(0,255,0),width=2)
    for p in pts: d.ellipse([p[0]-3,p[1]-3,p[0]+3,p[1]+3],outline=(255,0,255),width=2)
    im=im.crop(b); O.append(im.resize((im.size[0]*900//im.size[1],900)))
S=Image.new('RGB',(sum(o.size[0] for o in O)+6,900)); S.paste(O[0],(0,0)); S.paste(O[1],(O[0].size[0]+6,0)); S.save('wheelfit.png')
