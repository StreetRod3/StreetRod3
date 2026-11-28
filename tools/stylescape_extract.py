"""Step one of bringing Leartes' Stylescape kit into the game: reads its meshes and materials out of
the Unreal files and makes the textures the game uses. Step two, tools/stylescape_to_gltf.py in
Blender, builds the models.

Needs the unreal-assets-to-glb fork (https://github.com/Hellmark/unreal-assets-to-glb, branch 5.5)
and its venv, and its PNG export of the kit's textures:

    ~/Code/unreal-assets-to-glb/.venv/bin/python ~/Code/unreal-assets-to-glb/main.py \
        reference/tracks/landscape --export-dir ~/.cache/stylescape/export
    ~/Code/unreal-assets-to-glb/.venv/bin/python tools/stylescape_extract.py \
        reference/tracks/landscape ~/.cache/stylescape/export/Textures ~/.cache/stylescape/work

The kit is Unreal 5.6; the fork reads it although it says 5.0 to 5.5. Its sky (a float texture)
and the trees' impostor textures don't decode, and aren't used.

What it writes in the work folder:
- meshes/<SM name>.npz: the mesh as Unreal has it (centimeters, Z up, Unreal's left-handed
  axes): `pos` per vertex, and per corner of each triangle `vert` (index into `pos`), `normal`
  and `uv`, and `mat` per triangle, an index into `materials` (the material instance names).
- materials.json: each material instance the meshes use, with the textures it ends up with
  after its parents' defaults: `color`, `normal` and `ao` (file names in textures/, or absent),
  `cutout` when the color's alpha is the leaves' outline, and its parameters, for reference.
- textures/: `<MI>_color.png` (the diffuse, its alpha the opacity mask of a foliage material's
  R_SS_AO_OM map), `<MI>_normal.png` (not for cut-out materials: the game lights leaves by the
  mesh's normals) and `<MI>_ao.png` (the occlusion channel). At most COLOR_PX, NORMAL_PX and
  AO_PX across.

Two textures share names in the kit (T_Grass_D and T_Grass_N, the grass blades' and the
landscape's); the fork's export keeps the grass blades' ones, which is what the meshes need.
"""
import difflib
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.expanduser('~/Code/unreal-assets-to-glb'))
from uasset.mesh import StaticMesh  # noqa: E402
from uasset.package import Package  # noqa: E402
from uasset import scene as S  # noqa: E402

COLOR_PX = 1024
NORMAL_PX = 512
AO_PX = 512

# Which of a material's texture parameters is which.
COLOR_PARAMS = ('Diffuse', 'Base Color', 'BaseColor', 'DIFF', 'Rock Diffuse', 'Grass Diffuse')
NORMAL_PARAMS = ('Normal', 'NormalMap', 'Rock Normal')
MASK_PARAMS = ('R_SS_AO_Mask', 'Rock R_H_AO Mask', 'AO', 'Rock AO ')


def vector_params(pkg):
    """`VectorParameterValues` of a material instance: {name: [r, g, b, a]}."""
    reader = pkg.get_export_data(0)
    if reader is None:
        return {}
    off = S._find_property_offset(reader.data, pkg.name_map, 'VectorParameterValues')
    if off < 0:
        return {}
    ver = pkg.file_version_ue5
    reader.seek(off)
    hdr = S._read_property_header(reader, pkg.name_map, ver)
    if hdr is None or 'ArrayProperty' not in hdr[1]:
        return {}
    count = reader.read_int32()
    if ver < S._UE5_PROPERTY_TAG_COMPLETE_TYPE_NAME:
        S._read_property_header(reader, pkg.name_map, ver)
    out = {}
    for _ in range(count):
        name = value = None
        while True:
            h = S._read_property_header(reader, pkg.name_map, ver)
            if h is None:
                break
            p_name, p_types, p_size, _ = h
            start = reader.position()
            if p_name == 'ParameterInfo' and p_types[0] == 'StructProperty':
                while True:
                    ih = S._read_property_header(reader, pkg.name_map, ver)
                    if ih is None:
                        break
                    if ih[1][0] == 'NameProperty' and ih[2] >= 8:
                        v = S._read_fname(reader, pkg.name_map)
                        if ih[0] == 'Name':
                            name = v
                    else:
                        reader.skip(ih[2])
            elif p_name == 'ParameterValue' and p_size == 16:
                value = [round(reader.read_float(), 4) for _ in range(4)]
            else:
                reader.skip(p_size)
            rest = p_size - (reader.position() - start)
            if rest > 0:
                reader.skip(rest)
        if name is not None and value is not None:
            out[name] = value
    return out


def read_material(path):
    pkg = Package(path)
    return {
        'parents': [i.object_name for i in pkg.imports
                    if i.class_name in ('Material', 'MaterialInstanceConstant')],
        'imports': [i.object_name for i in pkg.imports if i.class_name == 'Texture2D'],
        'textures': S._parse_texture_parameter_values(pkg),
        'scalars': {k: round(v, 4) for k, v in S._parse_scalar_parameter_values(pkg).items()},
        'vectors': vector_params(pkg),
    }


def resolve(name, materials, role_params, suffixes):
    """The texture a material instance uses for one role: its own parameter, else its parents',
    else the master material's default, found by the texture's name ending."""
    seen = set()
    while name in materials and name not in seen:
        seen.add(name)
        mat = materials[name]
        for param in role_params:
            if param in mat['textures']:
                return mat['textures'][param]
        if not mat['parents']:
            for tex in mat['imports']:
                if any(tex.endswith(s) for s in suffixes):
                    return tex
            return None
        name = mat['parents'][0]
    return None


def fit(img, px):
    if max(img.size) <= px:
        return img
    scale = px / max(img.size)
    return img.resize((max(1, round(img.size[0] * scale)), max(1, round(img.size[1] * scale))),
                      Image.LANCZOS)


def bleed(rgba):
    """Spreads the color of the opaque pixels (alpha 0.5 and up) out over the clear ones, so the
    smaller mipmaps don't blend a dark fringe into the leaves' edges. Alpha stays."""
    px = np.asarray(rgba, dtype=np.float32) / 255.0
    filled = px[..., 3] >= 0.5
    if filled.all() or not filled.any():
        return rgba
    rgb = np.where(filled[..., None], px[..., :3], 0.0)
    for _ in range(48):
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
    px[..., :3] = rgb
    return Image.fromarray((px * 255.0 + 0.5).astype(np.uint8), 'RGBA')


def make_textures(name, mat, tex_dir, out_dir):
    """Writes the material's textures and returns their file names."""
    out = {}
    color_name = resolve(name, MATS, COLOR_PARAMS, ('_D',))
    normal_name = resolve(name, MATS, NORMAL_PARAMS, ('_N',))
    mask_name = resolve(name, MATS, MASK_PARAMS, ('_R_SS_AO_OM', '_R_H_AO', '_R_AO'))
    mat['sources'] = {'color': color_name, 'normal': normal_name, 'mask': mask_name}

    def load(tex):
        path = os.path.join(tex_dir, tex + '.png') if tex else None
        if path and os.path.exists(path):
            return Image.open(path)
        return None

    # A normal or occlusion map from another texture set than the color (a master material's
    # default, as the forest rocks' moss occlusion) doesn't fit its UVs.
    # The opacity mask always counts (the oak's leaves' is T_OakBranchAtlas_*, its color
    # T_OakBranch_D).
    stem = color_name.rsplit('_', 1)[0] if color_name else ''
    mask = load(mask_name)
    cutout = bool(mask_name and mask_name.endswith('_OM') and mask is not None)
    if mask_name and not mask_name.startswith(stem + '_') and not cutout:
        mask_name = None
        mask = None
    if normal_name and not normal_name.startswith(stem + '_'):
        normal_name = None
    color = load(color_name)
    if color is not None:
        color = fit(color.convert('RGB'), COLOR_PX)
        if cutout:
            alpha = mask.getchannel('A').resize(color.size, Image.LANCZOS)
            color = color.convert('RGBA')
            color.putalpha(alpha)
            color = bleed(color)
        out['color'] = name + '_color.png'
        color.save(os.path.join(out_dir, out['color']), optimize=True)
    if mask is not None:
        # Every packed map (R_AO, R_H_AO, R_SS_AO_OM, R_AO_OM, R_M_AO) keeps occlusion in
        # blue; a lone AO map is grey.
        channel = 'B' if '_R_' in mask_name else 'R'
        ao = fit(mask.convert('RGBA').getchannel(channel), AO_PX)
        out['ao'] = name + '_ao.png'
        ao.save(os.path.join(out_dir, out['ao']), optimize=True)
    normal = load(normal_name)
    if normal is not None and not cutout:
        out['normal'] = name + '_normal.png'
        fit(normal.convert('RGB'), NORMAL_PX).save(os.path.join(out_dir, out['normal']), optimize=True)
    out['cutout'] = cutout
    return out


KEYWORDS = ('branch', 'bark', 'snow', 'dead', 'log', 'grass', 'rock', 'stump', 'cliff', 'butte', 'moss', 'leaf', 'leaves')


def _squash(name):
    return ''.join(sorted(name.lower().replace('mi_', '').replace('_inst', '').replace('_', ' ').split()))


def slot_material(slot_name, imported, taken):
    """The material instance behind a slot. Most slots are named after theirs; the rest carry the
    name the material had when the mesh was imported (`Cliffs_Inst`, `MI_Pine_Branch`, or a real
    instance the mesh no longer uses, as the snowy rocks' `MI_ForestRock`), so they take the
    closest of the mesh's own imported instances that no other slot has."""
    if slot_name in imported:
        return slot_name
    left = [m for m in imported if m not in taken and 'Impostor' not in m]
    if len(left) == 1:
        return left[0]
    if not left:
        return slot_name
    # What the material is for counts first (the snowy pines' `MI_Pine_Snow_Branch` is closer,
    # letter for letter, to MI_Pine_Bark_Snow than to MI_PineBranches_Snow), then the spelling.
    def score(m):
        shared = sum(1 for w in KEYWORDS if w in slot_name.lower() and w in m.lower())
        return shared + difflib.SequenceMatcher(None, _squash(slot_name), _squash(m)).ratio()
    return max(left, key=score)


def dump_mesh(path, out_path):
    pkg = Package(path)
    mesh = StaticMesh.from_package(pkg)
    if mesh is None or not mesh.vertices:
        return None
    imported = [i.object_name for i in pkg.imports if i.class_name == 'MaterialInstanceConstant']
    taken = [n for n in (mesh.material_slot_names or []) if n in imported]
    names = []
    pg_material = {}
    slots = mesh.material_slots or []
    section_map = getattr(mesh, 'section_info_map', None)
    for pg, slot_name in enumerate(mesh.material_slot_names or []):
        slot = section_map[pg] if section_map and pg < len(section_map) else pg
        # The fork can't read the 5.6 kit's StaticMaterials; its slots are named after their
        # material instances, so the name stands in.
        material = slots[slot][1] if slot < len(slots) else slot_material(slot_name, imported, taken)
        taken.append(material)
        if material not in names:
            names.append(material)
        pg_material[pg] = names.index(material)
    pos = np.array(mesh.vertices, dtype=np.float32)
    corners = []
    mats = []
    for tri in mesh.triangles:
        corners.extend(tri[:3])
        mats.append(pg_material.get(tri[3] if len(tri) >= 4 else 0, 0))
    corners = np.array(corners, dtype=np.int64)
    vert = np.array([mesh.vi_to_vertex[c] if c < len(mesh.vi_to_vertex) else c for c in corners])
    normals = np.array(mesh.normals, dtype=np.float32) if mesh.normals else np.zeros((0, 3))
    uvs = np.array(mesh.uvs[0], dtype=np.float32) if mesh.uvs else np.zeros((0, 2))
    normal = normals[corners] if len(normals) else np.tile([0.0, 0.0, 1.0], (len(corners), 1))
    uv = uvs[corners] if len(uvs) else np.zeros((len(corners), 2))
    np.savez_compressed(out_path, pos=pos, vert=vert, normal=normal, uv=uv,
                        mat=np.array(mats, dtype=np.int32),
                        materials=np.array([str(n) for n in names]))
    return [str(n) for n in names]


MATS = {}


def main():
    src, tex_dir, work = sys.argv[1], sys.argv[2], sys.argv[3]
    content = os.path.join(src, 'Content')
    os.makedirs(os.path.join(work, 'meshes'), exist_ok=True)
    os.makedirs(os.path.join(work, 'textures'), exist_ok=True)
    files = sorted(glob.glob(os.path.join(content, '**', '*.uasset'), recursive=True))
    for path in files:
        name = os.path.basename(path)[:-7]
        if name.startswith(('MI_', 'M_')):
            try:
                MATS[name] = read_material(path)
            except Exception as e:
                print('material %s: %s' % (name, e))
    used = set()
    meshes = {}
    for path in files:
        name = os.path.basename(path)[:-7]
        if not name.startswith('SM_'):
            continue
        out_path = os.path.join(work, 'meshes', name + '.npz')
        try:
            names = dump_mesh(path, out_path)
        except Exception as e:
            print('mesh %s: %s' % (name, e))
            continue
        if names is None:
            print('mesh %s: no geometry' % name)
            continue
        meshes[name] = {'path': os.path.relpath(path, content), 'materials': names}
        used.update(names)
        print('mesh %s: %s' % (name, ', '.join(names)))
    materials = {}
    for name in sorted(n for n in used if n in MATS):
        mat = dict(MATS[name])
        mat.update(make_textures(name, mat, tex_dir, os.path.join(work, 'textures')))
        materials[name] = mat
    with open(os.path.join(work, 'materials.json'), 'w') as f:
        json.dump({'materials': materials, 'meshes': meshes}, f, indent=1)
    print('%d meshes, %d materials' % (len(meshes), len(materials)))


main()
