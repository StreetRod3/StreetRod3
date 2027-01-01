"""The trunk photo's camera, and points on it read where they meet a known plane."""
import json,numpy as np
from scipy.spatial.transform import Rotation as Ro
P=np.array(json.load(open('cam.json'))['p']); R=Ro.from_rotvec(P[:3]).as_matrix(); C=P[3:6]; F=P[6]*1000
def way(u,v): d=np.array([(u-800)/F,(v-533.5)/F,1])@R; return d
def at(u,v,**k):
    "where the ray meets x=, y= or z="
    (a,val),=k.items(); i='xyz'.index(a); d=way(u,v); return C+d*(val-C[i])/d[i]
def px(X): q=(np.atleast_2d(X)-C)@R.T; return np.c_[800+F*q[:,0]/q[:,2],533.5+F*q[:,1]/q[:,2]]
def mirror(a,b):
    "a point on the left and its twin on the right: (x,y,z), and how far the two rays miss"
    m=np.array([-1,1,1]); d1=way(*a); d2=way(*b)*m; c2=C*m; A=np.c_[d1,-d2]; s=np.linalg.lstsq(A,c2-C,rcond=None)[0]; p,q=C+d1*s[0],c2+d2*s[1]; return ((p+q)/2).round(2),round(float(np.linalg.norm(p-q)),2)
