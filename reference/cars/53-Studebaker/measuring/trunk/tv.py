# blender -b --factory-startup -P tv.py -- CAR.glb OUT cam|open ; the trunk from the photo's camera with the lid off, or the lid up
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import bpy,sys,json,os,math,numpy as np
from mathutils import Matrix,Vector
from scipy.spatial.transform import Rotation as Ro
a=sys.argv[sys.argv.index('--')+1:]; E=os.environ.get; I=.0254
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def load(f):
    old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); return [o for o in bpy.data.objects if o not in old]
load(a[0])
if E('TRUNK'):
    load(E('TRUNK')); old=bpy.data.objects.get('oldlid'); nt=bpy.data.objects['trunk']; bpy.context.view_layer.update(); m=old.matrix_world.copy(); old.parent=nt; old.matrix_world=m
if E('TRUNK'):
    import bmesh
    for q in bpy.data.objects:        # the base build's own floor there
        if q.type!='MESH' or not q.name.startswith('body'): continue
        k=[i for i,m in enumerate(q.material_slots) if m.material and m.material.name.split('.')[0]=='undercoat']
        if not k or len(q.data.polygons)<300000: continue
        b=bmesh.new(); b.from_mesh(q.data); M=q.matrix_world; bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in k and (lambda c:c.y/I>57 and c.z/I>19.9 and abs(c.x)/I<22.5)(M@f.calc_center_median())],context='FACES'); b.to_mesh(q.data); b.free()
top=lambda n:bpy.data.objects.get(n)
if E('SPARE')=='1':
    sp=top('spare')
    for f in ('wheel-starliner-15x5','tire-710-15'):
        for o in load(str(ROOT)+'/assets/parts/'+f+'.glb'):
            if f[0]=='w' and o.name.split('-')[-1].split('.')[0] in ('cap','center'): bpy.data.objects.remove(o); continue
            if o.parent is None: o.parent=sp; o.matrix_parent_inverse=Matrix.Identity(4)
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=int(E('SPP','16')); s.cycles.use_denoising=True; W=int(E('W','900')); s.render.resolution_x=W; s.render.resolution_y=round(W*1067/1600)
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.9,.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=float(E('EX','0.9')); s.view_settings.view_transform='Standard'
f=lambda v:Vector((v[0],-v[2],v[1]))
cam=bpy.data.cameras.new('c'); cam.sensor_width=36; cam.clip_start=.01; o=bpy.data.objects.new('c',cam); s.collection.objects.link(o); s.camera=o
lid=top('trunk')
for n in a[2:]:
    if n=='cam':
        for q in list(lid.children)+[lid]: q.hide_render=True
        p=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cam.json')))['p']; R=Ro.from_rotvec(p[:3]).as_matrix(); cam.lens=p[6]*1000/1600*36
        r,d,z=[f(v) for v in R]; M=Matrix((r,-d,-z)).transposed().to_4x4(); M.translation=f(p[3:6])*I; o.matrix_world=M
    else:
        for q in list(lid.children)+[lid]: q.hide_render=False
        lid.rotation_mode='XYZ'; lid.rotation_euler=(math.radians(float(E('UP','52'))) if n!='shut' else 0,0,0)
        c,t,l={'open':((58,58,-175),(0,38,-82),42),'under':((-25,30,-190),(0,48,-75),45),'shut':((55,60,-165),(0,30,-85),40),'hinge':((8,52,-112),(21,35,-66),60)}[n]
        cam.lens=l; o.location=f(c)*I; o.rotation_euler=(f(t)-f(c)).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=os.path.abspath(a[1]+n+'.png'); bpy.ops.render.render(write_still=True)
