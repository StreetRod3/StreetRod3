import sys; sys.path[:0]=['..','../plates']
import numpy as np, at
def rd(n,s,P,sc,o,x):
    q=at.plane(s,np.array(P,float)/sc+o,0,x); print(n,'x=%.1f'%x,' '.join('(%.1f,%.1f)'%(p[2],p[1]) for p in q))
S=800/260; o=np.array([190,480])
# near guard (-x), outer side: where it meets the bumper, tail, bottom
near=[(655,180),(702,200),(697,300),(690,400),(683,450),(720,505),(790,548),(803,580),(785,640),(760,668),(700,677),(600,668),(560,640)]
for x in(-10.3,-10.9): rd('near outer z,y',"29",near,S,o,x)
far=[(165,112),(240,160),(262,300),(298,322),(290,370),(277,415),(240,430),(170,435),(125,425),(95,385)]
for x in(7.5,8.0): rd('far inner z,y',"29",far,S,o,x)
# rear silhouettes, with the middle of the guard
for x in(9.1,10.0): rd('far rear edge',"29",[(135,25),(60,55),(20,110),(5,170),(12,240),(40,310),(70,360),(100,405)],S,o,x)
for x in(-8.0,-9.1): rd('near rear edge',"29",[(560,230),(510,270),(480,320),(468,380),(478,440),(500,520),(530,590),(570,650)],S,o,x)
rd('lamp',"29",[(138,277)],S,o,7.6); rd('lamp',"29",[(95,277),(180,277),(138,232),(138,325)],S,o,7.6)
