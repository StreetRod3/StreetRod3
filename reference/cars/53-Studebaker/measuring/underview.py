# uv.py GLB OUT VIEW...: the underside, lit from below on a dark ground
import bpy,sys,math,os; from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; glb,out,names=A[0],A[1],A[2:]; I=.0254
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=glb)
if os.environ.get('WHEELS'):
    from mathutils import Matrix
    for n in ('wheel-starliner-15x5','tire-710-15'):
        old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='../../../../assets/parts/'+n+'.glb'); new=[o for o in bpy.data.objects if o not in old and o.type=='MESH']
        for o in new:
            base=o.matrix_world.copy()
            for x in (1,-1):
                for z,t in ((60.25,28.3),(-60.25,27.8)):
                    c=o.copy(); s.collection.objects.link(c); c.matrix_world=Matrix.Translation((x*t*I,-z*I,14.05*I))@Matrix.Rotation(math.pi if x>0 else 0,4,'Z')@base
            bpy.data.objects.remove(o)
for n in [n for n in os.environ.get('HIDE','').split(',') if n]:
    for o in list(bpy.data.objects):
        if o.type!='MESH': continue
        if o.name.startswith(n): bpy.data.objects.remove(o); continue
        k=[i for i,m in enumerate(o.material_slots) if m.material and m.material.name.split('.')[0]==n]
        if k:
            import bmesh
            b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in k],context='FACES'); b.to_mesh(o.data); b.free()
if os.environ.get('COLOR'):        # parts told apart
    for n,c in (('undercoat',(.20,.17,.14)),('chassis',(.45,.05,.03)),('steel',(.45,.45,.47)),('tank',(.5,.42,.2))):
        m=bpy.data.materials.get(n)
        if m: m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1); m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=0
s.render.engine='CYCLES'; s.cycles.samples=int(os.environ.get('SPP','16')); s.cycles.use_denoising=False; s.render.resolution_x,s.render.resolution_y=int(os.environ.get('W','1100')),int(os.environ.get('H','700')); s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.055,.065,1); w.node_tree.nodes['Background'].inputs[1].default_value=float(os.environ.get('SKY','3'))
g=lambda p:Vector((p[0]*I,-p[2]*I,p[1]*I))
def area(p,t,size,e):
    L=bpy.data.lights.new('l','AREA'); L.size=size; L.energy=e; o=bpy.data.objects.new('l',L); o.location=g(p); o.rotation_euler=(g(t)-g(p)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o)
E=float(os.environ.get('E','1'))
area((-90,-70,70),(0,12,10),1.5,120*E); area((90,-60,-90),(0,12,-20),1.5,90*E); area((0,120,60),(0,10,0),3,120*E); area((130,30,70),(20,15,50),1.5,60*E); area((130,30,-90),(20,15,-60),1.5,60*E)
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera=c; c.data.clip_end=100
V={'below':((0,-190,-8),(0,10,-8),35,(0,0,1)),'bq':((-110,-75,120),(0,10,5),34,None),'rq':((95,-70,-150),(0,12,-30),34,None),'front':((62,-22,104),(8,13,52),40,None),'rear':((58,-26,-20),(6,13,-62),40,None),'top':((150,150,150),(0,10,-8),40,None),
   'fw':((92,20,88),(24,20,58),60,None),'rw':((92,20,-84),(24,20,-60),60,None),'fw2':((84,14,44),(24,19,62),50,None),'rw2':((84,10,-38),(24,20,-64),50,None),'tailv':((30,9,-190),(0,15,-80),50,None),'broch':((-118,62,178),(-2,14,2),43,None),'sidelow':((260,14,0),(0,18,0),50,None)}
for k in names:
    p,t,f,up=V[k]; c.location=g(p); d=g(t)-g(p); c.rotation_euler=(d.to_track_quat('-Z','Y').to_euler() if up is None else (math.pi,0,math.pi/2)); c.data.lens=f; s.render.filepath=f'{out}_{k}.png'; bpy.ops.render.render(write_still=True)
