"""Builds the grass tuft GLB from Leartes' "PAD SV Grass Set", Grass01b.

    blender -b --factory-startup --python tools/grass_to_glb.py -- \
        reference/tracks/grass_obj assets/scenery/grass.glb

The source is reference/tracks/grass_obj: Meshes/SM_PAD_SV_Grass01b_c0_LOD2.fbx (one tuft, 488
triangles, in centimeters and turned for Unreal's Z up) and Textures/T_PAD_GrassSet_1024_*.png,
the set's shared atlas. The tuft uses only the grass blades across the atlas's top half (the
ferns are the bottom half), so the maps are cut to that half and the UVs stretched to match.

What goes into the GLB:
- Color: `_B`, its alpha the blades' outline, 1024 x 512. Round the blades the pack leaves the
  color almost black, which the smaller mipmaps would blend into the blades' edges, so the
  blades' color is spread out over it here (`bleed()`).
- Occlusion: `_AO`, 512 x 256.
- Fully rough, not metal, and no normal map. The pack's `_ORM` isn't used: its blue channel is
  white, which reads as all metal.

How it is lit: every face is doubled, the copy facing the other way, and every normal points
straight up, so a tuft takes the light the ground under it takes, from any side and at any turn.
With the blades' own normals, which face every way, the race's light reached few of them and the
grass came out almost black. Drawn two-sided instead of doubled, Godot turns a back face's normal
down, which blacked out the half of each tuft seen from behind. The pack's normal map, against up
normals, lit each tuft half white and half black by which way it was turned, so it is left out.
Godot's generated LODs collapse a mesh whose normals are all the same, so
assets/scenery/grass.glb.import has `meshes/generate_lods=false`; at the default the tufts all
but vanished a few meters off.

The mesh's vertex colors (black at the roots, white at the tips, for the pack's wind) are left
out: Godot would multiply the color by them.

glTF's frame: +Y up, the tuft's root at the origin, real size in meters (about 0.94 by 1.04 m
across, 0.25 m tall), 976 triangles with the back faces. The game makes the material
alpha-scissored with no specular (scripts/grass_tufts.gd), so the GLB's alpha mode doesn't
matter.
"""
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

MESH = 'SM_PAD_SV_Grass01b_c0_LOD2.fbx'
ATLAS = 'T_PAD_GrassSet_1024_%s.png'
COLOR_SIZE = (1024, 512)
AO_SIZE = (512, 256)
# The atlas's top half, in UV's V (0 at the bottom).
V_FROM = 0.5


def atlas_pixels(path, non_color):
    """The atlas's top half as a float array of rows bottom-up, RGBA, at full size."""
    img = bpy.data.images.load(path)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px[int(h * V_FROM):]


def bleed(px, passes=64):
    """Spreads the color of the blades (alpha 0.5 and up) out over the clear pixels round them, a
    pixel a pass, each clear pixel taking the mean of its filled neighbors. What is still clear
    after that takes the blades' mean color. The alpha is left as it was."""
    filled = px[..., 3] >= 0.5
    rgb = np.where(filled[..., None], px[..., :3], 0.0)
    for _ in range(passes):
        total = np.zeros_like(rgb)
        count = np.zeros(filled.shape, dtype=np.float32)
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            total += np.roll(rgb * filled[..., None], step, axis)
            count += np.roll(filled, step, axis)
        grow = ~filled & (count > 0)
        if not grow.any():
            break
        rgb[grow] = total[grow] / count[grow][:, None]
        filled = filled | grow
    rgb[~filled] = px[..., :3][px[..., 3] >= 0.5].mean(0)
    out = px.copy()
    out[..., :3] = rgb
    return out


def new_image(name, px, size, non_color):
    h, w = px.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(px.ravel())
    if (w, h) != size:
        img.scale(*size)
    img.pack()
    return img


def occlusion_group():
    """The node group the glTF exporter reads the occlusion map from."""
    group = bpy.data.node_groups.get('glTF Material Output')
    if group is None:
        group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        group.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return group


def make_material(color, occlusion):
    mat = bpy.data.materials.new('Grass')
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = color
    links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = 1.0
    bsdf.inputs['Metallic'].default_value = 0.0
    otex = nodes.new('ShaderNodeTexImage')
    otex.image = occlusion
    sep = nodes.new('ShaderNodeSeparateColor')
    links.new(otex.outputs['Color'], sep.inputs['Color'])
    occ = nodes.new('ShaderNodeGroup')
    occ.node_tree = occlusion_group()
    links.new(sep.outputs['Red'], occ.inputs['Occlusion'])
    return mat


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    src, out = argv[0], argv[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(src, 'Meshes', MESH))
    obj = next(o for o in bpy.data.objects if o.type == 'MESH')
    me = obj.data
    # Centimeters to meters and Unreal's turn taken out, into Blender's Z up.
    me.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    uv = me.uv_layers[0].data
    co = np.empty(len(uv) * 2, dtype=np.float32)
    uv.foreach_get('uv', co)
    co[1::2] = (co[1::2] - V_FROM) / (1.0 - V_FROM)
    uv.foreach_set('uv', co)
    bm = bmesh.new()
    bm.from_mesh(me)
    backs = bmesh.ops.duplicate(bm, geom=list(bm.faces))['geom']
    bmesh.ops.reverse_faces(bm, faces=[f for f in backs if isinstance(f, bmesh.types.BMFace)])
    bm.to_mesh(me)
    bm.free()
    me.normals_split_custom_set([(0.0, 0.0, 1.0)] * len(me.loops))
    obj.name = me.name = 'grass'

    tex = os.path.join(src, 'Textures')
    color = bleed(atlas_pixels(os.path.join(tex, ATLAS % 'B'), False))
    occlusion = atlas_pixels(os.path.join(tex, ATLAS % 'AO'), True)
    occlusion[..., 3] = 1.0
    me.materials.clear()
    me.materials.append(make_material(
        new_image('grass_color', color, COLOR_SIZE, False),
        new_image('grass_occlusion', occlusion, AO_SIZE, True)))

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)
    pts = np.array([v.co for v in me.vertices])
    lo, hi = pts.min(0), pts.max(0)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print('wrote %s: %d triangles, %.2f by %.2f m across, %.2f m tall (root at %.3f)'
          % (out, tris, hi[0] - lo[0], hi[1] - lo[1], hi[2], lo[2]))


main()
