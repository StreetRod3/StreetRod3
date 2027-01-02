# every figure of the dials and the radio as outlines -> tools/starliner_dials.json; units: dial radii (radio: inches)
import json,math,numpy as np; exec(open('dials.py').read().split("for n,(f")[0])
import contourpy, shapely; from shapely.geometry import Polygon; from PIL import ImageDraw
def soft(a,ch=None):
    g=a.min(2) if ch is None else a[...,ch]; base=nd.gaussian_filter(nd.minimum_filter(nd.gaussian_filter(g,2),45),18); t=g-base; return t
def lift(a,k,lo=.5,least=60,mid=None,ch=None):       # soft picture -> polygons in units of k pixels, y up, centered
    t=soft(a,ch); top=np.percentile(t,98.5); u=nd.gaussian_filter(t/max(top,60),1.1); lab,c=nd.label(u>lo*.75)
    pk=nd.maximum(u,lab,range(1,c+1)) if c else []; ar=nd.sum(u>lo*.75,lab,range(1,c+1)) if c else []
    keep=[i+1 for i in range(c) if ar[i]>least and pk[i]>.8]
    if mid is not None:
        com=nd.center_of_mass(u,lab,keep); keep=[q for q,m in zip(keep,com) if abs(m[1]-a.shape[1]/2)<mid]
    u=np.where(np.isin(nd.grey_dilation(lab,size=3),keep),u,0); u=np.pad(u,2)
    made=Polygon()
    for q in contourpy.contour_generator(z=u).lines(lo):
        if len(q)>8: made=made.symmetric_difference(Polygon(q).buffer(0))
    made=made.simplify(.35); b=made.bounds; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
    parts=[made] if made.geom_type=='Polygon' else list(made.geoms)
    return dict(size=[round((b[2]-b[0])/k,4),round((b[3]-b[1])/k,4)],loops=[[[[round((x-cx)/k,4),round((cy-y)/k,4)] for x,y in r.coords[:-1]] for r in [p.exterior,*p.interiors]] for p in parts if p.area>25]),(cx,cy)

R={}; S=1200; ims={}
for n,(f,(cx,cy,rx,ry)) in D.items(): ims[n]=Image.open(P+f+'.png').convert('RGB').transform((S,S),Image.AFFINE,(2*rx/S,0,cx-rx,0,2*ry/S,cy-ry),Image.BICUBIC)
where={}
for i in range(12):
    deg=-160+320/11*i; I=ims['speedo'].rotate(deg,Image.BICUBIC,center=(603,612)); w=112 if i<10 else 128; y0=18 if i not in (0,1,10,11) else 24; im=I.crop((603-w,y0,603+w,246)); flip=i<3 or i>8
    if flip: im=im.rotate(180)
    g,c=lift(np.asarray(im,float),600,mid=95 if 0<i<10 else 30 if i==0 else 92,least=250); R[f'speedo {10*i}']=g; yy=c[1]-2 if not flip else 246-y0-c[1]+2; where[10*i]=(round((612-y0-yy)/600,3),round((c[0]-2-w)/600,3),g['size'])
G=lambda n,b:lift(np.asarray(ims[n].crop([int(v*2.4) for v in b]),float),600)[0]
for w,b in {'D':(94,88,146,176),'C':(374,88,420,184),'E':(88,346,136,428),'F':(348,348,398,428)}.items(): R['tall '+w]=G('ammeter',b)
for w,b in {'0':(106,86,138,166),'80':(370,94,436,180),'H':(342,344,390,426)}.items(): R['tall '+w]=G('oil',b)
for w,b in {'12':(240,104,278,158),'9':(130,218,156,272),'3':(364,226,388,280),'6':(244,332,272,386)}.items(): R['clock '+w]=G('clock',b)
def letters(n,b,word,pick):
    g=G(n,b); ps=[(min(x for x,_ in p[0]),p) for p in g['loops']]; ps.sort(key=lambda q:q[0]); print(word,len(ps),'pieces',g['size'])
    for i,ch in pick.items():
        q=np.array(ps[i][1][0]); lo,hi=q.min(0),q.max(0); m=(lo+hi)/2; R['wide '+ch]=dict(size=[round(float(v),4) for v in hi-lo],loops=[[[[round(float(x-m[0]),4),round(float(y-m[1]),4)] for x,y in l] for l in ps[i][1]]])
letters('ammeter',(128,214,386,250),'AMMETER',{0:'A',2:'M',3:'E',4:'T',6:'R'}); letters('ammeter',(126,284,378,318),'GASOLINE',{0:'G',2:'S',3:'O',4:'L',5:'I',6:'N'}); letters('oil',(240,204,388,244),'..SSURE',{-3:'U'}); letters('oil',(160,274,232,314),'..MPE',{-2:'P'})
I=Image.open(P+'black-radio.png').convert('RGB').rotate(1.6,Image.BICUBIC,center=(1330,430)).crop((860,320,1780,560)); I.save('out/radiocrop.png')
I=Image.open('out/radiocrop.png').convert('RGB')
for w,b in {'5':(150,56,188,168),'4':(188,106,222,166),'6':(262,58,300,166),'7':(338,56,378,162),'8':(424,58,464,160),'10':(500,56,552,160),'12':(584,58,634,160),'14':(666,60,720,160),'16':(748,60,796,160)}.items(): R['radio '+w]=lift(np.asarray(I.crop(b),float),182,ch=1)[0]

for ch,n in zip('0123456789',('0','10','20','30','40','50','60','70','80','90')):
    g=R['speedo '+n]; ps=sorted([p for p in g['loops'] if Polygon(p[0]).area>.004],key=lambda p:min(x for x,_ in p[0])); q=np.array(ps[0][0]); lo,hi=q.min(0),q.max(0); m=(lo+hi)/2
    R['mph '+ch]=dict(size=[round(float(v),4) for v in hi-lo],loops=[[[[round(float(x-m[0]),4),round(float(y-m[1]),4)] for x,y in l] for l in ps[0]]])
for n in [k for k in R if k.startswith('speedo')]: print(n,R[n]['size']); del R[n]
for k,v in where.items(): print(k,v)
json.dump(R,open('out/glyphs.json','w'),separators=(',',':')); print(len(open('out/glyphs.json').read())//1024,'KB',{n:g['size'] for n,g in R.items() if n[:3] in('tal','clo','rad','wid')})
W=Image.new('L',(1800,760),0); d=ImageDraw.Draw(W); x=10;y=10
for n,g in R.items():
    k=420 if n[0]!='r' else 260; w,h=g['size'][0]*k,g['size'][1]*k
    if x+w>1780: x=10;y+=180
    for p in g['loops']:
        for j,l in enumerate(p): d.polygon([(x+w/2+a*k,y+85-b*k) for a,b in l],fill=255 if j==0 else 0)
    x+=w+25
W.save('out/glyphs.png')
# straighter edges, and into the tools
for n,g in R.items():
    tol=.0038 if n in('wide S','wide G','wide E','wide R','wide A','wide P') else .0065 if n[0]=='w' else .0022
    g['loops']=[[[[round(x,4),round(y,4)] for x,y in Polygon(l).simplify(tol).exterior.coords[:-1]] for l in p] for p in g['loops']]
json.dump(R,open('../../../../tools/starliner_dials.json','w'),separators=(',',':'))
