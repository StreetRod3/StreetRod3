# blender -b --factory-startup -P arch.py ; run beside car.glb: what shows when looking up into the driver's front wheel arch (undercoat only, if the housing is whole)
import bpy,numpy as np,math
from mathutils import Vector
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath='car.glb'); s=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get(); I=.0254
f=lambda v:Vector((v[0],-v[2],v[1]))
c,t=f((84,14,44))*I,f((24,19,62))*I; w=(t-c).normalized(); r=w.cross(Vector((0,0,1))).normalized(); u=r.cross(w); k=math.tan(math.radians(25))
from collections import defaultdict
ex=defaultdict(list)
for a in np.linspace(.35,.85,260):
    for b in np.linspace(.06,.30,120):
        d=(w+r*(2*a-1)*k-u*(2*b-1)*k*.62).normalized(); h=s.ray_cast(dg,c,d,distance=4)
        if h[0]: ob=h[4]; m=ob.data.materials[ob.data.polygons[h[3]].material_index].name; p=h[1]/I; ex[ob.name+':'+m].append((p.x,p.z,-p.y,a,b))
for q,v in ex.items():
    v=np.array(v); v=v[v[:,0]<33]
    if len(v): print('HIT',q,len(v),v.min(0).round(2),v.max(0).round(2))
