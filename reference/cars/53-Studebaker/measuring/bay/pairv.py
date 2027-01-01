from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import sys
from PIL import Image
P=str(ROOT)+'/reference/cars/53-Studebaker/photos/hyman-engine-'
t=sys.argv[1]; V=sys.argv[3:] or ['front','left','right']; W=900; h=600; S=Image.new('RGB',(W*3 if 0 else W*2+6,(h+6)*len(V)))
for i,n in enumerate(V):
    a=Image.open(P+n+'.png').convert('RGB').resize((W,h)); b=Image.open(t+n+'.png').convert('RGB').resize((W,h)); S.paste(a,(0,i*(h+6))); S.paste(b,(W+6,i*(h+6)))
S.save(sys.argv[2])
