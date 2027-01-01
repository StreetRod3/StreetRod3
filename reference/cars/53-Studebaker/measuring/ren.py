import bpy,sys,math
from mathutils import Vector,Matrix
src,out,views,res=sys.argv[sys.argv.index('--')+1:][:4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
if not __import__('os').environ.get('PLAIN'):      # the lamp's lens as real glass, which bends what is behind it
    for m in bpy.data.materials:
        if m.name.split('.')[0].endswith('lamp'):
            b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); print('glass:',m.name)
            for k in ('Alpha',):
                for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
            b.inputs['Alpha'].default_value=1; b.inputs['Transmission Weight'].default_value=.95; b.inputs['IOR'].default_value=1.5; b.inputs['Roughness'].default_value=.02
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=int(__import__("os").environ.get("SPP","32")); s.cycles.use_denoising=True
s.render.threads_mode='FIXED'; s.render.threads=12
s.render.resolution_x=int(res); s.render.resolution_y=int(int(res)*.56); s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB'); bg=nt.nodes['Background']
nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs[0])
e=r.color_ramp.elements; e[0].position=.0; e[0].color=(.02,.022,.028,1); e[1].position=1; e[1].color=(.7,.75,.85,1); m=e.new(.3); m.color=(.10,.12,.16,1)
bg.inputs[1].default_value=.9
def mat(n,c,me,ro):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=me; b.inputs['Roughness'].default_value=ro; return m
rub=mat('t',(.015,.015,.015),0,.8); ww=mat('w',(.8,.79,.75),0,.6); ch=mat('h',(.8,.8,.82),1,.1); au=mat('g',(.8,.55,.2),1,.2); fl=mat('f',(.03,.034,.042),0,.6); dk=mat('d',(.006,.006,.006),0,1); red=mat('r',(.18,.02,.015),0,.6)
bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.data.materials.append(fl)
I=.0254
def rev(prof,at,sgn,material,n=72):   # stand-in wheels: profile (radius, outward)
    vs=[(at[0]+sgn*h*I,at[1]+r*I*math.cos(a*2*math.pi/n),at[2]+r*I*math.sin(a*2*math.pi/n)) for r,h in prof for a in range(n)]
    fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]
    me=bpy.data.meshes.new('w'); me.from_pydata(vs,[],fs); o=bpy.data.objects.new('w',me); s.collection.objects.link(o); me.materials.append(material); me.shade_smooth()
# the real wheels and tires, outboard toward -x in their files
for n in ('wheel-starliner-15x5','tire-710-15'):
    old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='../../../../assets/parts/'+n+'.glb'); new=[o for o in bpy.data.objects if o not in old and o.type=='MESH']
    for o in new:
        base=o.matrix_world.copy()
        for x in (1,-1):
            for z,t in ((60.25,28.3),(-60.25,27.8)):
                c=o.copy(); s.collection.objects.link(c); c.matrix_world=Matrix.Translation((x*t*I,-z*I,(14.1-.05)*I))@Matrix.Rotation(math.pi if x>0 else 0,4,'Z')@base
        bpy.data.objects.remove(o)
def box(loc,sz,m): bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=sz; o.data.materials.append(m)
for loc,sz,en in (((3,-5,5),3.5,330),((-5,-1,4),3.5,190),((2,6,4),3.5,260)):
    l=bpy.data.lights.new('a','AREA'); l.energy=en; l.size=sz; o=bpy.data.objects.new('a',l); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0,0,.5))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
if __import__('os').environ.get('CUT'):      # the near door was open in the photo
    import bmesh
    lo,hi=[float(v)*I for v in __import__('os').environ['CUT'].split(',')]
    for o in list(s.objects):
        kind=next((k for k in ('body','door','interior') if o.type=='MESH' and o.name.startswith(k)),None)
        if not kind: continue
        L,H={'body':(lo,hi),'door':(lo if lo>-1 else -9,.5 if hi<1 else 9),'interior':(-float(__import__('os').environ.get('INT','27.3'))*I if lo>-1 else -9,float(__import__('os').environ.get('INT','26.35'))*I if hi<1 else 9)}[kind]
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if not all(L<(o.matrix_world@v.co).x<H for v in f.verts)],context='FACES'); bm.to_mesh(o.data); bm.free()
if __import__('os').environ.get('CABIN'):      # inside: no glass in the way, and light through the roof as from a flash
    for m in bpy.data.materials:
        if m.name.split('.')[0]=='glass':
            b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
            b.inputs['Alpha'].default_value=.02
    for loc,sz,en in (((-1.3,.5,1.6),1.0,6),((1.6,.4,1.7),1.0,5),((0,.1,1.33),.7,2.5),((0,-1.2,1.75),1.2,6)):
        l=bpy.data.lights.new('i','AREA'); l.energy=en; l.size=sz; o=bpy.data.objects.new('i',l); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0,0,.75))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
if __import__('os').environ.get('CLAY'):      # leather in plain matte grey, lit hard from one side
    for m in bpy.data.materials:
        if m.name.split('.')[0]=='trim_main':
            b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.35,.35,.35,1); b.inputs['Roughness'].default_value=.45
if __import__('os').environ.get('STUDIO'):      # a white room like the photos' own, for side by sides
    for k in [k for k in nt.links if k.to_node.name=='Background']: nt.links.remove(k)
    bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=.85; fl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.8,.8,1)
    def slab(loc,sz):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=sz; o.data.materials.append(dk); o.visible_camera=False
    slab((0,-9,.12),(9,.05,.22)); slab((-9,-2,.12),(.05,6,.22)); slab((9,-2,.12),(.05,6,.22))
cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); s.collection.objects.link(c); s.camera=c
V={'t1':((-1.1,4.6,.95),(-.74,2.58,.66),150),'t2':((-2.3,3.9,1.0),(-.76,2.5,.62),120),'c1':((-1.75,3.95,.95),(-.72,2.55,.62),88),'c2':((.55,3.9,1.15),(-.0,2.5,.70),62),'c3':((.55,-3.7,.95),(.35,-2.2,.56),75),'c4':((2.6,1.4,1.15),(.75,.95,.95),95),'c5':((-.60,3.6,1.75),(-.485,2.47,.755),150),'c6':((0,-3.8,1.2),(0,-2.1,.68),95),'f34':((4.0,-6.6,1.75),(0.05,-.15,.60),56),'r34':((-4.2,6.6,2.3),(0,.15,.55),56),'side':((12,.1,.7),(0,.1,.7),0),'front':((0,-12,.7),(0,0,.7),0),'back':((0,12,.7),(0,0,.7),0),'top':((0,.001,12),(0,0,0),0),
'nose':((1.5,-4.4,1.25),(.25,-2.1,.62),62),'tail':((-1.7,4.7,1.35),(-.25,2.4,.62),62),'high':((3.4,-5.0,3.6),(0,-.2,.6),52),'lamp':((1.5,-3.6,.95),(.62,-2.1,.62),85),'lampr':((-1.7,3.7,1.1),(-.72,2.55,.66),80),'scr':((-.75,4.1,1.15),(-.25,2.5,.68),80),'u4':((1.35,5.3,1.42),(0,1.0,.86),58),'u1':((5.0,4.6,1.35),(-.1,.25,.65),58),'hf':((-.25,-5.2,1.62),(0,-1.2,.72),52),'hq':((1.55,-3.9,1.62),(.18,-1.75,.78),50),'emb':((.9,-3.4,1.5),(0,-1.95,.85),75),'door':((3.6,.8,1.2),(.8,.35,.8),60),'rq':((3.2,3.6,1.7),(.4,1.3,.85),55),'ph1':((2.55,-4.9,1.45),(.15,-.9,.62),40)}
import json
from mathutils import Matrix
g=lambda v:tuple(q*I for q in (v[0],-v[2],v[1]))
for k,(p_,t_,L_) in {'sf':((4,49,17),(1,30,-12),17),'sr':((14,47,-42),(3,33,-14),20),'gg':((13.2,42.0,8.0),(11.2,36.6,20),20),'gr':((2.5,42.5,6),(0.5,36.5,20.5),30),'bs':((22,46.5,-9),(-3,27,-41),24),'ds':((11.5,47.5,-9),(4,38.5,20),20),'dl':((-20,43,2),(27,29,1),24),'bq':((31,47,-12),(-2,23,-40),26),'s1':((46,34,1),(30,12.6,1),30),'s2':((-46,34,1),(-30,12.6,1),30),'sw':((11.5,50,-8),(11.5,37.5,7),24),'gf':((6.5,35.2,9.5),(6.5,35.3,20),30),'gl':((16.6,35.2,9.5),(16.6,35.3,20),30),'sl':((52,40,2),(27,14,1),24),'kp':((8,34,12),(-26,20,28),24),'ld':((-5,31,4),(-5,34.5,22),24),'sd':((60,27,-2),(20,24,-2),38),'up':((0,38,14),(0,47,-40),18)}.items(): V[k]=(g(p_),g(t_),L_)
PO=json.load(open('pose.json')); PO.update(json.load(open('cabcam.json'))); PO.update({} if __import__('os').environ.get('POSE') else json.load(open('frcam.json'))); PO.update(json.load(open('blackcam.json')))
for n in views.split(','):
    if n[0]=='p':
        q=PO[n[1:]]; W_,H_=q.get('wh',(1600,1067)); s.render.resolution_x=int(res); s.render.resolution_y=int(int(res)*H_/W_); G=lambda v:Vector((v[0],-v[2],v[1]))
        x,y,z=[G(r) for r in q['R']]; M=Matrix((x,-y,-z)).transposed().to_4x4(); M.translation=G(q['c'])*I; c.matrix_world=M
        cd.type='PERSP'; cd.sensor_fit='HORIZONTAL'; cd.sensor_width=36; cd.lens=q['f']/W_*36; cd.clip_end=500; cd.clip_start=q.get('clip',.05); O_=q.get('o') or (0,0); cd.shift_x=-O_[0]/1600; cd.shift_y=O_[1]/1600; s.render.filepath=f'{out}/{n}.png'
        C=__import__('os').environ.get('CROP')
        if C:
            a,b,e,g=[float(v) for v in C.split(',')]; s.render.use_border=True; s.render.use_crop_to_border=True
            s.render.border_min_x,s.render.border_max_x,s.render.border_min_y,s.render.border_max_y=a/W_,e/W_,1-g/H_,1-b/H_
            s.render.filepath=f'{out}/{n}_{C.replace(",","_")}.png'
        bpy.ops.render.render(write_still=True); continue
    p,t,L=V[n]; c.location=p; c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    if n=='top': c.rotation_euler=(0,0,math.pi/2)
    cd.type='PERSP' if L else 'ORTHO'; cd.lens=L or 50; cd.ortho_scale=5.8 if n in('side','top') else 2.8
    s.render.filepath=f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)
