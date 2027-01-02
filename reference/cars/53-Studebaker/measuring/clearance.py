# What is inside the tires' room (straight, steered, lifted), and what of the underbody is above the carpet
import json,struct,numpy as np,sys
b=open('car.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=28+n
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; c={'SCALAR':1,'VEC3':3}[a['type']]; t={5126:'<f4',5125:'<u4'}[a['componentType']]
    return np.frombuffer(b,t,a['count']*c,o+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
P={}
for q in j['nodes']:
    if 'mesh' not in q or 'rotation' in q: continue
    for p in j['meshes'][q['mesh']]['primitives']:
        v=acc(p['attributes']['POSITION'])*39.3701; t=v[acc(p['indices']).reshape(-1,3)]
        w=np.array([[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[.5,0,.5],[0,.5,.5],[1/3]*3]); P[(q['name'],j['materials'][p['material']]['name'])]=np.einsum('ij,kjl->kil',w,t).reshape(-1,3)
SIDE=np.array([(7.5,2.5),(8.1,2.8),(9.2,3.3),(10.8,3.56),(11.9,3.4),(12.9,3.01),(13.7,2.5),(14.1,0.1)])
def room(name,c,deg,lift,pad=0.0):
    for k,p in P.items():
        q=p-[c[0],c[1]+lift,c[2]]; a=np.radians(deg); x=q[:,0]*np.cos(a)-q[:,2]*np.sin(a); z=q[:,0]*np.sin(a)+q[:,2]*np.cos(a); r=np.hypot(z,q[:,1])
        hit=(r>7.5)&(r<14.1+pad)&(np.abs(x)<np.interp(r,SIDE[:,0],SIDE[:,1])+pad)
        if hit.any(): h=p[hit]; print(f'  {name:22s}',k,hit.sum(),'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%tuple(np.c_[h.min(0),h.max(0)].ravel()))
for n,c,d,l in (('front',(28.3,14.05,60.25),0,0),('front steered in',(28.3,14.05,60.25),25,0),('front steered out',(28.3,14.05,60.25),-25,0),('front up 2',(28.3,14.05,60.25),0,2),('rear',(27.8,14.05,-60.25),0,0),('rear up 2',(27.8,14.05,-60.25),0,2)):
    print(n); room(n,c,d,l)
print('cabin: underbody above the carpet where it can be seen (z -36..38)')
import sys; sys.path.insert(0,'../../../../tools'); import starliner_interior as I
for k in P:
    if k[1] in ('undercoat','chassis','steel','tank') and not k[0].startswith('bumper'):
        p=P[k]; m=(p[:,2]>-36)&(p[:,2]<38)&(np.abs(p[:,0])<27.4); low=np.interp(p[:,2],[-44,24,27,38],[I.FLOOR,I.FLOOR,12.6,22.5]); top,kk=I.tunnel(p[:,0],p[:,2]); y=low+np.maximum(top-low,0)*kk
        h=p[m&(p[:,1]>y-0.05)]; print(' ',k,len(h),h[:3].round(1).tolist())
    if k[1] in ('undercoat','chassis','steel','tank'):
        p=P[k]; print('   lowest',k,p[:,1].min().round(1), 'widest',np.abs(p[:,0]).max().round(1))
