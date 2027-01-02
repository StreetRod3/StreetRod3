# wheel and tire by themselves, under a plain outdoor sky and dark ground: wv.py OUT VIEW...
import bpy,sys,math,os; from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; out,names=A[0],A[1:]; R='../../../../assets/parts/'; I=.0254
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
for f in ('wheel-starliner-15x5.glb','tire-710-15.glb'): bpy.ops.import_scene.gltf(filepath=R+f)
s.render.engine='CYCLES'; s.cycles.samples=int(os.environ.get('SPP','32')); s.cycles.use_denoising=False; s.render.resolution_x,s.render.resolution_y=900,900; s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; bg=n['Background']; bg.inputs[1].default_value=1
tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); mp=n.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; mp.inputs[2].default_value=1; cr=n.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements
e[0].position=0; e[0].color=(.05,.05,.055,1); e[1].position=1; e[1].color=(.12,.28,.62,1)
for p,c in ((.497,(.10,.10,.105)),(.5,(.20,.13,.08)),(.56,(.22,.14,.09)),(.565,(.75,.82,.9)),(.75,(.28,.48,.8))): q=e.new(p); q.color=(*c,1)
l.new(tc.outputs['Generated'],sx.inputs[0]); l.new(sx.outputs[2],mp.inputs[0]); l.new(mp.outputs[0],cr.inputs[0]); l.new(cr.outputs[0],bg.inputs[0])
L=bpy.data.lights.new('l','SUN'); L.energy=2.5; L.angle=.02; o=bpy.data.objects.new('l',L); o.rotation_euler=(math.radians(40),math.radians(-35),0); s.collection.objects.link(o)
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera=c
# game frame: outboard -x, y up; Blender: (x,-z,y)
g=lambda p:Vector((p[0]*I,-p[2]*I,p[1]*I))
V={'front':((-110,-1,0),(0,0,0),135),'angle':((-62,14,72),(0,0,0),110),'steep':((-38,22,-80),(0,0,0),100),'shoulder':((-40,26,26),(-1,9,6),110),'back':((70,20,60),(0,0,0),110),'hub':((-60,10,35),(-4,0,0),190)}
for k in names:
    p,t,f=V[k]; c.location=g(p); c.rotation_euler=(g(t)-g(p)).to_track_quat('-Z','Y').to_euler(); c.data.lens=f; s.render.filepath=f'{out}_{k}.png'; bpy.ops.render.render(write_still=True)
