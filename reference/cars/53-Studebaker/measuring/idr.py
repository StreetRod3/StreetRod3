# flat colors, one per part, from the photo cameras: blender -b --python idr.py -- glb out p34,p23
import bpy,sys,json,colorsys
from mathutils import Vector,Matrix
src,out,views=sys.argv[sys.argv.index('--')+1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=4; s.cycles.use_denoising=False; s.cycles.max_bounces=0; s.render.threads_mode='FIXED'; s.render.threads=6
s.cycles.pixel_filter_type='BOX'; s.view_settings.view_transform='Raw'; s.render.resolution_x,s.render.resolution_y=1600,1067; s.render.image_settings.file_format='PNG'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
k=0; I=.0254
for o in [o for o in s.objects if o.type=='MESH']:
    for sl in o.material_slots:
        n=sl.material.name.split('.')[0]; k+=1; m=bpy.data.materials.new('id'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); u=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],u.inputs[0])
        e.inputs[0].default_value=(*colorsys.hsv_to_rgb((k*.381)%1,.55+.4*(k%2),.35+.5*((k*.27)%1)),1); sl.material=m
PO=json.load(open('pose.json')); PO.update(json.load(open('frcam.json'))); cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); s.collection.objects.link(c); s.camera=c
G=lambda v:Vector((v[0],-v[2],v[1]))
for n in views.split(','):
    q=PO[n]; x,y,z=[G(r) for r in q['R']]; M=Matrix((x,-y,-z)).transposed().to_4x4(); M.translation=G(q['c'])*I; c.matrix_world=M
    cd.sensor_width=36; cd.lens=q['f']/1600*36; cd.clip_end=500; O_=q.get('o') or (0,0); cd.shift_x=-O_[0]/1600; cd.shift_y=O_[1]/1600; s.render.filepath=f'{out}/i{n}.png'; bpy.ops.render.render(write_still=True)
