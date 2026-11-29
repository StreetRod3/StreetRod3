"""Step two of bringing Leartes' Stylescape kit into the game: builds every model scenery kind
(scripts/scenery_models.gd) from what tools/stylescape_extract.py wrote, and the catalog the game
and the track maker read.

    blender -b --factory-startup --python tools/stylescape_to_gltf.py -- \
        ~/.cache/stylescape/work assets/scenery/stylescape

Each kind is <id>.gltf with its <id>.bin, and its textures are shared in textures/, so a kind
costs only the textures it uses and two kinds with the same bark share it. catalog.json lists
the sets and kinds: see scripts/scenery_models.gd.

How the models are made:
- Unreal's centimeters, Z up and left-handed axes become meters with +Y up; the root is the
  model's own, at the foot of a tree or the middle of a rock's base.
- Faces with a cut-out material (leaves, fronds, grass cards, scatter) are doubled, the copy
  facing the other way with the same normals: drawn two-sided, Godot turns a back face's normal
  away from the light, which blacked out the far side of every tree.
- A cut-out material has no normal map: the leaves are lit by the mesh's normals. A tree's or a
  bush's (`CROWNS`) are bent to point out from the middle of its crown, so the crown is lit as one
  rounded mass; with the cards' own normals, those turned from the sun came out black.
- The snowy branches' all-snow material is split by which way each face looks (`SNOW_LOG`).
- What is solid, and how (see `SOLID`), comes from the kind's name; a trunk's radius is measured
  from the bark just above the ground.
"""
import json
import os
import re
import shutil
import sys

import bpy
import numpy as np

# Meshes left out: the demo's own props, and things the game has its own of.
SKIP = ('SM_Platform_Showcase', 'SM_JumpPad', 'SM_SSHD_Logo', 'SM_SSHD_Skysphere', 'SM_WaterPlane',
        # The islands' underwater base: all of it below the waterline.
        'SM_Island_BG_01')

# Each set: its id, its name in the track maker, and the kit folders it takes.
SETS = [
    ('grassland', 'Grassland', ('Foliage/Grassland',)),
    ('forest', 'Forest', ('Foliage/Forest',)),
    ('alpine', 'Alpine', ('Foliage/Alpine',)),
    ('alpine_snow', 'Alpine, snowy', ('Foliage/Alpine_Snow',)),
    ('desert', 'Desert', ('Foliage/Desert',)),
    ('tropical', 'Tropical', ('Foliage/Tropical',)),
    ('paths', 'Paths and fences', ('Misc/Paths', 'Misc/StoneFence')),
    ('backdrop', 'Backdrop', ('Misc/Background', 'Misc/HotAirBalloon')),
]

# What a car hits, by the mesh's name: a trunk's cylinder (trees at least TRUNK_MIN_M tall), the
# convex hull of the model's solid parts, or their own triangles (cliffs, arches, a tree lying
# with its branches). Anything else is driven through, as are rocks under HIT_MIN_M tall.
SOLID = [
    (r'^SM_(Oak|Maple|Pine|Pine_Dead|Pine_Snow|Pine_Dead_Snow|Palm|TropicalTree)_\d+$', 'trunk'),
    (r'^SM_Dead_Tree$', 'trunk'),
    (r'^SM_(Cliff|Canyon_(Arch|Butte|Mesa|Cliff)|Island_BG)', 'mesh'),
    (r'^SM_Fallen_Pine(_Snow)?_02$', 'mesh'),
    (r'^SM_(Rock|ForestRock|ForestRock_Snow|Granite_Rocks|Granite_Rock_Small|Canyon_Rock)_\d+$', 'hull'),
    (r'^SM_(Stump_Cut|Stump_Old|FallenLog|Fallen_Pine|Fallen_Pine_Snow|Cactus)_\d+$', 'hull'),
    (r'^SM_(Driftwood_Log|AnimalSkull_02|Stone_Fence_\d+|AirBalloon_\d+|AirBalloon_Basket)$', 'hull'),
]
TRUNK_MIN_M = 2.0
# How hard a hit snaps a tree's trunk, in m/s, and what going through costs the car, by the tree's
# height, on the drawn trees' scale (scripts/tree_grove.gd): the 5.5 m tree snaps at 9 and the
# 7.5 m big tree at 16; smaller ones go down to the bare tree's 5. A dead tree snaps as the bare
# tree does, whatever its size. The kit's trunks are drawn slender, so their thickness says little.
SNAP_BY_HEIGHT = [(3.5, 5.0, 3.0), (5.5, 9.0, 5.5), (7.5, 16.0, 9.5)]
DEAD_SNAP = (5.0, 3.0)
# Kinds that hang in the air, and what is built with each at the same spot and turn: a hot air
# balloon's envelope floats over its root, and its basket hangs under it. A track lifts them by
# their `elevation`.
FLOATING = r'^SM_AirBalloon_\d+$'
CARRIES = {r'^SM_AirBalloon_\d+$': ['air_balloon_basket']}
# Trees and bushes whose leaves are lit as one rounded crown: each leaf's normal is bent this far
# (0 none, 1 all the way) toward pointing out from the middle of the crown, and lifted a little.
CROWNS = r'^SM_(Oak|Maple|Pine|Pine_Dead|Pine_Snow|Pine_Dead_Snow|Palm|TropicalTree|Bush|ForestBush|Pine_Shrub|Pine_Shrub_Snow|Banana_Plant|Desert_Bush)_\d+$'
CROWN_BEND = 0.75
CROWN_LIFT = 0.35
# The kit snows its branches with a material that is all snow (MI_Snow_Log), laid over the bark in
# Unreal by which way a face looks. Here its faces looking up more than this stay snow and the
# rest take the bare branches' bark.
SNOW_LOG = ('MI_Snow_Log', 'MI_Snow', 'MI_Branches')
SNOW_UP = 0.6
HIT_MIN_M = 0.4
# Things this low cast no shadow worth its cost.
SHADOW_MIN_M = 0.5


def kind_id(mesh_name):
    """SM_ForestRock_Snow_01 -> forest_rock_snow_01."""
    words = mesh_name[3:].replace('__', '_')
    words = re.sub(r'(?<=[a-z])(?=[A-Z])', '_', words)
    return words.lower()


def kind_name(kind):
    """forest_rock_snow_01 -> Forest rock, snowy 1."""
    words = kind.split('_')
    number = ''
    if words[-1].isdigit():
        number = ' %d' % int(words.pop())
    snow = 'snow' in words
    words = [w for w in words if w != 'snow']
    fixes = {'bg': 'island', 'tropicaltree': 'tropical tree', 'not': None, 'tileable': None, 'air': 'hot air'}
    words = [fixes.get(w, w) for w in words if fixes.get(w, w) is not None]
    text = ' '.join(words).capitalize()
    if snow:
        text += ', snowy'
    return text + number


def snap_of(mesh_name, height):
    if 'Dead' in mesh_name:
        return list(DEAD_SNAP)
    points = SNAP_BY_HEIGHT
    if height <= points[0][0]:
        return [points[0][1], points[0][2]]
    for (h0, s0, c0), (h1, s1, c1) in zip(points, points[1:]):
        if height <= h1:
            t = (height - h0) / (h1 - h0)
            return [round(s0 + (s1 - s0) * t, 2), round(c0 + (c1 - c0) * t, 2)]
    return [points[-1][1], points[-1][2]]


def solid_of(mesh_name, height):
    for pattern, solid in SOLID:
        if re.match(pattern, mesh_name):
            if solid == 'trunk' and height < TRUNK_MIN_M:
                return ''
            if solid == 'hull' and height < HIT_MIN_M:
                return ''
            return solid
    return ''


def to_blender(v):
    """Unreal (cm, X forward, Y right, Z up, left-handed) to Blender (m, right-handed). Swapping X
    and Y mirrors, which turns the winding round to Blender's."""
    return np.stack([v[:, 1], v[:, 0], v[:, 2]], axis=1)


def occlusion_group():
    group = bpy.data.node_groups.get('glTF Material Output')
    if group is None:
        group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        group.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return group


IMAGES = {}


def image(tex_dir, name, non_color):
    if name not in IMAGES:
        img = bpy.data.images.load(os.path.join(tex_dir, name))
        if non_color:
            img.colorspace_settings.name = 'Non-Color'
        IMAGES[name] = img
    return IMAGES[name]


MATERIALS = {}


def material(name, spec, tex_dir):
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.9
    if 'color' in spec:
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = image(tex_dir, spec['color'], False)
        links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        if spec.get('cutout'):
            links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    if 'normal' in spec:
        ntex = nodes.new('ShaderNodeTexImage')
        ntex.image = image(tex_dir, spec['normal'], True)
        nmap = nodes.new('ShaderNodeNormalMap')
        links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    if 'ao' in spec:
        otex = nodes.new('ShaderNodeTexImage')
        otex.image = image(tex_dir, spec['ao'], True)
        sep = nodes.new('ShaderNodeSeparateColor')
        links.new(otex.outputs['Color'], sep.inputs['Color'])
        occ = nodes.new('ShaderNodeGroup')
        occ.node_tree = occlusion_group()
        links.new(sep.outputs['Red'], occ.inputs['Occlusion'])
    MATERIALS[name] = mat
    return mat


def build(mesh_name, work, materials, tex_dir):
    """The kind's Blender object, and what the catalog needs to know about it."""
    data = np.load(os.path.join(work, 'meshes', mesh_name + '.npz'))
    pos = to_blender(data['pos'].astype(np.float64)) * 0.01
    vert = data['vert'].reshape(-1, 3)
    normal = to_blender(data['normal'].astype(np.float64)).reshape(-1, 3, 3)
    uv = data['uv'].astype(np.float64).reshape(-1, 3, 2)
    mat = data['mat']
    names = [str(n) for n in data['materials']]
    # Faces whose material is missing (the impostor slots) are left out.
    keep = np.array([names[m] in materials for m in mat], dtype=bool)
    vert, normal, uv, mat = vert[keep], normal[keep], uv[keep], mat[keep]
    if SNOW_LOG[0] in names:
        for extra in SNOW_LOG[1:]:
            if extra not in names:
                names.append(extra)
        log = mat == names.index(SNOW_LOG[0])
        corners = pos[vert[log]]
        face_n = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        up = face_n[:, 2] / np.maximum(np.linalg.norm(face_n, axis=1), 1e-9)
        mat = mat.copy()
        mat[np.flatnonzero(log)] = np.where(up > SNOW_UP, names.index(SNOW_LOG[1]), names.index(SNOW_LOG[2]))
    cutout = np.array([bool(materials[names[m]].get('cutout')) for m in mat], dtype=bool)
    if re.match(CROWNS, mesh_name) and cutout.any():
        leaves = pos[vert[cutout]].reshape(-1, 3)
        middle = (leaves.min(0) + leaves.max(0)) * 0.5
        reach = np.maximum((leaves.max(0) - leaves.min(0)) * 0.5, 0.05)
        out = (leaves - middle) / reach
        out[:, 2] += CROWN_LIFT
        out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
        own = normal[cutout].reshape(-1, 3)
        own = own / np.maximum(np.linalg.norm(own, axis=1), 1e-6)[:, None]
        normal = normal.copy()
        normal[cutout] = (own * (1.0 - CROWN_BEND) + out * CROWN_BEND).reshape(-1, 3, 3)
    # The copies facing the other way: corners in reverse order, normals kept.
    vert = np.concatenate([vert, vert[cutout][:, ::-1]])
    normal = np.concatenate([normal, normal[cutout][:, ::-1]])
    uv = np.concatenate([uv, uv[cutout][:, ::-1]])
    mat = np.concatenate([mat, mat[cutout]])
    used = sorted(set(int(m) for m in mat))
    slot = {m: i for i, m in enumerate(used)}

    me = bpy.data.meshes.new(kind_id(mesh_name))
    me.from_pydata(pos.tolist(), [], vert.tolist())
    me.update()
    layer = me.uv_layers.new(name='UVMap')
    flat_uv = uv.reshape(-1, 2).copy()
    flat_uv[:, 1] = 1.0 - flat_uv[:, 1]
    layer.data.foreach_set('uv', flat_uv.ravel())
    for m in used:
        me.materials.append(material(names[m], materials[names[m]], tex_dir))
    me.polygons.foreach_set('material_index', np.array([slot[int(m)] for m in mat], dtype=np.int32))
    lens = np.linalg.norm(normal.reshape(-1, 3), axis=1)[:, None]
    me.normals_split_custom_set((normal.reshape(-1, 3) / np.maximum(lens, 1e-6)).tolist())
    me.validate(clean_customdata=False)
    obj = bpy.data.objects.new(kind_id(mesh_name), me)
    bpy.context.scene.collection.objects.link(obj)

    lo, hi = pos[np.unique(vert)].min(0), pos[np.unique(vert)].max(0)
    height = float(hi[2])
    info = {'box_blender': (lo, hi), 'height': height, 'tris': int(len(mat))}
    # The trunk: the solid (not cut-out) corners from 0.1 to 1 m up.
    solid_corners = vert[~np.concatenate([cutout, np.ones(int(cutout.sum()), dtype=bool)])].ravel()
    low = pos[np.unique(solid_corners)] if len(solid_corners) else pos[:0]
    low = low[(low[:, 2] > 0.1) & (low[:, 2] < 1.0)]
    if len(low):
        middle = np.median(low[:, :2], axis=0)
        reach = np.linalg.norm(low[:, :2] - middle, axis=1)
        info['trunk_center'] = middle
        info['trunk_radius'] = float(np.clip(np.percentile(reach, 80), 0.08, 1.2))
    return obj, info


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    work, out = argv[0], argv[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(os.path.join(work, 'materials.json')) as f:
        found = json.load(f)
    materials = found['materials']
    tex_out = os.path.join(out, 'textures')
    os.makedirs(tex_out, exist_ok=True)
    # The prepared textures go in as they are; Blender only points at them.
    tex_dir = os.path.join(work, 'textures')
    # Which materials are cut out by their alpha, by name: Blender's exporter marks some of them
    # opaque (the oak's leaves), so the game goes by this list.
    catalog = {'sets': [{'id': s[0], 'name': s[1]} for s in SETS],
               'cutout': sorted(n for n, m in materials.items() if m.get('cutout')), 'kinds': {}}
    for set_id, _set_name, folders in SETS:
        names = sorted(n for n, m in found['meshes'].items()
                       if n not in SKIP and os.path.dirname(m['path']).replace('StylescapeHD/', '') in folders)
        for mesh_name in names:
            obj, info = build(mesh_name, work, materials, tex_dir)
            kind = kind_id(mesh_name)
            for o in bpy.context.scene.objects:
                o.select_set(o == obj)
            bpy.context.view_layer.objects.active = obj
            path = os.path.join(out, kind + '.gltf')
            bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE',
                                      export_texture_dir='textures', use_selection=True,
                                      export_yup=True, export_apply=True,
                                      export_image_format='AUTO')
            lo, hi = info['box_blender']
            # Blender (x, y, z) is the game's (x, z, -y) with +Y up.
            box = [float(lo[0]), float(lo[2]), float(-hi[1]), float(hi[0]), float(hi[2]), float(-lo[1])]
            entry = {
                'set': set_id,
                'name': kind_name(kind),
                'model': 'res://%s/%s.gltf' % (out.rstrip('/'), kind),
                'solid': solid_of(mesh_name, info['height']),
                'box': [round(v, 3) for v in box],
                'shadows': info['height'] >= SHADOW_MIN_M,
                'source': mesh_name,
            }
            if re.match(FLOATING, mesh_name):
                entry['floats'] = True
            for pattern, carried in CARRIES.items():
                if re.match(pattern, mesh_name):
                    entry['carries'] = carried
            if entry['solid'] == 'trunk':
                c = info.get('trunk_center', np.zeros(2))
                entry['trunk'] = [round(info.get('trunk_radius', 0.3), 3),
                                  round(min(info['height'] * 0.5, 4.0), 2),
                                  round(float(c[0]), 3), round(float(-c[1]), 3)]
                entry['snap'] = snap_of(mesh_name, info['height'])
            catalog['kinds'][kind] = entry
            print('%s: %d triangles, %.1f m tall, solid %s' % (kind, info['tris'], info['height'], entry['solid'] or '-'))
            bpy.data.objects.remove(obj)
    with open(os.path.join(out, 'catalog.json'), 'w') as f:
        json.dump(catalog, f, indent='\t')
        f.write('\n')
    # Blender writes each texture again next to the models; check nothing else came along.
    for name in os.listdir(tex_out):
        if not name.endswith('.import') and not os.path.exists(os.path.join(tex_dir, name)):
            print('unexpected texture %s' % name)
    print('%d kinds' % len(catalog['kinds']))


main()
