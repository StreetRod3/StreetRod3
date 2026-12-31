# crop.sh N x0,y0,x1,y1 OUT : photo and render of the same window side by side
SPP=${SPP:-24} CROP=$2 nice timeout 80 blender -b --python ren.py -- out/star.glb out p$1 ${RES:-1600} > crop_$1_$2.log 2>&1
python3 - "$@" <<'P'
import sys; from PIL import Image
n,c,o=sys.argv[1:4]; b=tuple(map(int,c.split(',')))
A=Image.open(f'user2/{n}.png').convert('RGB').crop(b); B=Image.open(f'out/p{n}_{c.replace(",","_")}.png').convert('RGB'); k=900/max(A.size[0],A.size[1]*.9)
A=A.resize((int(A.size[0]*k),int(A.size[1]*k)),3); B=B.resize(A.size,3); S=Image.new('RGB',(A.size[0]*2+10,A.size[1])); S.paste(A,(0,0)); S.paste(B,(A.size[0]+10,0)); S.save(o)
P
