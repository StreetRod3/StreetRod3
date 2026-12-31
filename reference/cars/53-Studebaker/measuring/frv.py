import sys; from fr2 import *; from PIL import ImageDraw
x,O,I,S=pickle.load(open('fr.pkl','rb')); C=cams(x); T_=[]
for n,b in {'23':(300,550,760,780),'22':(870,470,1600,670),'21':(915,555,1315,745),'6':(325,785-690+595,590,875),'7':(965,690,1255,800),'34':(780,675,1330,790)}.items():
    k=900/(b[2]-b[0]); a=Image.open(f'user2/{n}.png').convert('RGB').crop(b); a=a.resize((900,int(a.size[1]*k)),1); d=ImageDraw.Draw(a); m=np.array([SGN.get(n,1),1,1])
    for p,c in ((O,(0,255,0)),(I,(0,255,255))):
        u=(proj(C[n],p*m)-b[:2]+.5)*k; d.line([tuple(q) for q in np.vstack([u,u[:1]])],fill=c,width=1)
    for e,c in (('o',(255,255,0)),('i',(255,0,255))):
        for q in (S[n].get(e,np.zeros((0,2)))-b[:2]+.5)*k: d.point(tuple(q),fill=c)
    T_.append(a)
h=[max(T_[2*i].size[1],T_[2*i+1].size[1]) for i in range(3)]; Z=Image.new('RGB',(1810,sum(h)+20)); y=0
for i in range(3): Z.paste(T_[2*i],(0,y)); Z.paste(T_[2*i+1],(910,y)); y+=h[i]+10
Z.save('fr.png')
