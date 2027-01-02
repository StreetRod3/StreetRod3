# black.sh NAME CROP|- RES OUT : photo | model from a solved camera. CUT as in ren.py
n=$1; d=bk_$4; rm -rf $d $4.png; mkdir $d; [ "$2" != - ] && export CROP=$2
CUT=${CUT:--99,24.6} CABIN=1 STUDIO=1 SPP=${SPP:-16} timeout 100 blender -b --python ren.py -- car.glb $d p$n $3 > $d.log 2>&1
python3 - "$n" "$2" $d $4 <<'P'
import sys,glob; from PIL import Image; n,c,d,o=sys.argv[1:]
b=Image.open(glob.glob(d+'/*.png')[0]).convert('RGB'); a=Image.open(f'../photos/{n}.png').convert('RGB')
if c!='-': a=a.crop([int(v) for v in c.split(',')])
a=a.resize(b.size,3); S=Image.new('RGB',(b.size[0]*2+6,b.size[1])); S.paste(a,(0,0)); S.paste(b,(b.size[0]+6,0)); S.save(o+'.png')
P
