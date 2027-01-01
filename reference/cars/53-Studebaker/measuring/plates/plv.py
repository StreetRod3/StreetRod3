# blender -b --factory-startup -P plv.py -- CAR.glb OUT pose[:x0,y0,x1,y1] ... ; the plates from a photo's camera, cropped to part of its 1600x1067, or 'low'/'back'
import bpy,sys,json,os,math,numpy as np
from mathutils import Matrix,Vector
a=sys.argv[sys.argv.index('--')+1:]; I=.0254; E=os.environ.get
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=a[0])
f=lambda v:Vector((v[0],-v[2],v[1]))
P={'front':((0,16.85,95.2),(0,.230,.973)),'rear':((0,17.9,-102.5),(0,-.122,-.9925))}
for k,(c,n) in P.items():
    n=np.array(n)/np.linalg.norm(n); r=np.cross([0,1,0],n); r/=np.linalg.norm(r); u=np.cross(n,r); c=np.array(c)
    m=bpy.data.meshes.new(k); m.from_pydata([f(c+x*6*r+y*3*u)*I for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],[],[(0,1,2,3)]); l=m.uv_layers.new()
    for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))): l.data[i].uv=q
    t=bpy.data.materials.new(k); t.use_nodes=True; N=t.node_tree; im=N.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load('/home/hellmark/Code/StreetRod3/assets/cars/plates/ca-1972-%s.png'%k); b=N.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.35
    N.links.new(im.outputs[0],b.inputs['Base Color']); N.links.new(im.outputs[1],b.inputs['Alpha']); m.materials.append(t); bpy.context.scene.collection.objects.link(bpy.data.objects.new(k,m))
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=int(E('SPP','24')); s.cycles.use_denoising=True
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; g=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(g.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
e=cr.color_ramp.elements; e[0].position=0; e[0].color=(.62,.62,.64,1); e[1].position=1; e[1].color=(1.2,1.2,1.22,1)
for q,c in((.40,.55),(.455,.30),(.475,.02),(.53,.02),(.55,.55),(.66,.95),(.80,.35),(.9,1.1)): k=e.new(q); k.color=(c,c,c*1.02,1)
lp=nt.nodes.new('ShaderNodeLightPath'); mx=nt.nodes.new('ShaderNodeMixShader'); b2=nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value=(.045,.047,.055,1)
nt.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); nt.links.new(bg.outputs[0],mx.inputs[1]); nt.links.new(b2.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],nt.nodes['World Output'].inputs[0]); bg.inputs[1].default_value=1.15
cam=bpy.data.cameras.new('c'); cam.sensor_width=36; cam.clip_start=.01; o=bpy.data.objects.new('c',cam); s.collection.objects.link(o); s.camera=o
J=json.load(open(os.path.expanduser('~/.cache/sr3-starliner/pose.json')))
for n in a[2:]:
    n,_,box=n.partition(':'); s.render.resolution_x=int(E('W','900'))
    if n in J:
        q=J[n]; R=np.array(q['R']); x0,y0,x1,y1=map(float,box.split(',')); r,d,z=[f(v) for v in R]; M=Matrix((r,-d,-z)).transposed().to_4x4(); M.translation=f(q['c'])*I; o.matrix_world=M
        wd,ht=x1-x0,y1-y0; s.render.resolution_y=round(s.render.resolution_x*ht/wd); cam.sensor_fit='HORIZONTAL'; cam.lens=q['f']/wd*36; cam.shift_x=((x0+x1)/2-800)/wd; cam.shift_y=-((y0+y1)/2-533.5)/wd
    else:
        cam.shift_x=cam.shift_y=0; s.render.resolution_y=600; c,t,l={'low':((-16,6,-122),(0,18,-102),40),'frontlow':((20,5,118),(0,16,93),40),'recess':((-3,13,-118),(5,18.5,-102),45)}[n]
        cam.lens=l; o.location=f(c)*I; o.rotation_euler=(f(t)-f(c)).to_track_quat('-Z','Y').to_euler()
        if n=='recess': bpy.data.objects['rear'].hide_render=True
    s.render.filepath=os.path.abspath(a[1]+n+'.png'); bpy.ops.render.render(write_still=True)
