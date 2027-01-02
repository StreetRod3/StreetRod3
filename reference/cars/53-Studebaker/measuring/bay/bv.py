# blender -b --factory-startup -P bv.py -- CAR.glb OUT_ front left right ; the car from the engine bay photos, hood off, the 232 in
from pathlib import Path as _P; ROOT=_P(__file__).resolve().parents[5]
import bpy,sys,json,os,numpy as np
from mathutils import Matrix,Vector
a=sys.argv[sys.argv.index('--')+1:]; E=os.environ.get
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
J=json.load(open('cams.json')); I=.0254
bpy.ops.import_scene.gltf(filepath=a[0])
for o in list(bpy.data.objects):
    if o.name.split(':')[0].split('.')[0] in ('hood','bumper_front') and E('HOOD','')=='': bpy.data.objects.remove(o)
if E('BAY'):
    import bmesh
    for o in list(bpy.data.objects):        # the old front wheel housings
        if o.type!='MESH' or not o.name.startswith('body'): continue
        k=[i for i,m in enumerate(o.material_slots) if m.material and m.material.name.split('.')[0]=='undercoat']
        b=bmesh.new(); b.from_mesh(o.data); M=o.matrix_world
        bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in k and (lambda c:-c.y/I>40.35 and c.z/I>11.8 and abs(c.x)/I>18)(M@f.calc_center_median())],context='FACES'); b.to_mesh(o.data); b.free()
    bpy.ops.import_scene.gltf(filepath=E('BAY'))
if E('NOCLEAN')!='1':
    pass
if E('ENGINE','1')=='1':
    P=str(ROOT)+'/assets/parts/'
    def put(f,at):
        old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=P+f+'.glb')
        M=np.array(J['engine']['M']); M*=4.5/.5193/np.linalg.norm(M[:,0]); t=np.array(J['engine']['t'])*[0,1,1]+M@np.array(at)
        # the importer turned glTF's y up into z up; put raw file coordinates back first
        raw=Matrix(((1,0,0),(0,0,1),(0,-1,0))).to_4x4()
        W=Matrix([[*(M[i]*I),t[i]*I] for i in range(3)]+[[0,0,0,1]]); up=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
        for o in set(bpy.data.objects)-old:
            if o.parent is None: o.matrix_world=up@W@raw@o.matrix_world
    put('engine-studebaker-232',(0,0,0)); put('carb-stromberg-ww',(-.046,0,1.152))
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=int(E('SPP','12')); s.cycles.use_denoising=E('DN','1')=='1'; s.render.resolution_x=int(E('W','800')); s.render.resolution_y=round(int(E('W','800'))*1067/1600)
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.9,.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=float(E('EX','0.9'))
s.view_settings.view_transform='Standard'
l=bpy.data.lights.new('k','AREA'); l.energy=60; l.size=1.5; lo=bpy.data.objects.new('k',l); s.collection.objects.link(lo); lo.location=(0,-1.5,3.2)
for n in a[2:]:
    c=J['cams'][n]; cam=bpy.data.cameras.new(n); cam.sensor_width=36; cam.lens=c['f']/1600*36; cam.clip_start=.01; o=bpy.data.objects.new(n,cam); s.collection.objects.link(o)
    f=lambda v:Vector((v[0],-v[2],v[1]))
    r,d,z=[f(v) for v in c['R']]; M=Matrix((r,-d,-z)).transposed().to_4x4(); M.translation=f(c['c'])*I; o.matrix_world=M; s.camera=o
    s.render.filepath=os.path.abspath(a[1]+n+'.png'); bpy.ops.render.render(write_still=True)
