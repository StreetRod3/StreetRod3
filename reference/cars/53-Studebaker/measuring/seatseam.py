exec(open('cabmeas.py').read())
import starliner_interior as I
for x in (-.25,-.5):
    print('passenger inboard stitch at x',x)
    for u in ((1062,124),(1040,150),(1026,180),(1012,212),(990,255),(960,312),(935,365),(905,430),(880,490),(868,515)):
        p=on_plane(B,u,(x,0,0),(1,0,0)); print('  ',u,'y %.1f z %.1f'%(p[1],p[2]),'| door-side line %.1f lag %.1f'%(I.BACK_SIDE(p[1]),I.BACK_SIDE(p[1])-p[2]))
print('driver door stitch, x 24.7:')
for u in ((1160,580),(1130,640),(1105,700),(1085,750),(1068,800),(1050,850),(1240,450),(1262,350),(1270,312),(1290,287),(1320,287),(1340,293)):
    p=on_plane(B,u,(24.7,0,0),(1,0,0)); print('  ',u,'y %.1f z %.1f'%(p[1],p[2]),'line %.1f'%I.BACK_SIDE(p[1]))
