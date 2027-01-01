#!/usr/bin/env python3
"""Ready the light 1953 Starliner for the game's paint:

    python3 tools/starliner_paint.py GAME.glb

starliner_light.py runs this on the car it writes. Every plain material becomes a cell in one
palette picture (shaders/car_paint_mask.gdshader), so the car is a few pieces to draw and not one
for each material. The palette's alpha marks what takes the car's paint: the body in white, the
roof, which is the car file's accent, in yellow, and the upholstery in magenta, darker where the
leather or carpet is darker than the paint. The body becomes one mesh, apart from what moves, comes
off, or lights: bumpers, steering wheel, gauges, the four lamps that are the turn signals, and what the
garage's screens swap for finer: the hood and engine bay (starliner_bay_game.py) and the underside
(starliner_under_game.py).
"""
import io
import json
import struct
import sys

import numpy as np
from PIL import Image

NAME = 'studebaker-starliner-1953'
CELL = 64                       # pixels to a color
# What takes the car's paint: how, and how light beside it.
PAINT = {'paint': ((1, 1, 1), 1.0), 'roof': ((1, 1, 0), 1.0), 'trim_main': ((1, 0, 1), 0.80), 'thread': ((1, 0, 1), 1.0),
         'groove': ((1, 0, 1), 0.06), 'carpet': ((1, 0, 1), 0.15)}
APART = ('bumper_front', 'bumper_rear', 'driving_wheel_mesh', 'hood', 'engine_bay', 'underside')
LAMPS = {'front': 'lamp', 'rear': 'red'}


def srgb(v):
    v = np.asarray(v, float)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def png(a):
    f = io.BytesIO()
    Image.fromarray(a).save(f, 'PNG')
    return f.getvalue()


def main(path, apart=APART, lamps=LAMPS):
    raw = open(path, 'rb').read()
    size = struct.unpack('<I', raw[12:16])[0]
    head, data = json.loads(raw[20:20 + size]), raw[28 + size:]
    if any(m['name'] == 'starliner_palette' for m in head['materials']):
        sys.exit(f'{path} has its palette already')

    def read(i):
        a = head['accessors'][i]
        v = head['bufferViews'][a['bufferView']]
        kind, wide = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        return np.frombuffer(data, kind, a['count'] * wide, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)

    mats = head['materials']
    plain = [i for i, m in enumerate(mats) if 'baseColorTexture' not in m['pbrMetallicRoughness'] and m.get('alphaMode') != 'BLEND' and m['name'] != 'needle']
    used = {p['material'] for m in head['meshes'] for p in m['primitives']}
    plain = [i for i in plain if i in used]
    wide = int(np.ceil(np.sqrt(len(plain))))
    color, orm = np.zeros((wide * CELL, wide * CELL, 4), np.uint8), np.zeros((wide * CELL, wide * CELL, 3), np.uint8)
    spot = {}
    for k, i in enumerate(plain):
        m = mats[i]['pbrMetallicRoughness']
        r, c = divmod(k, wide)
        cell = np.s_[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
        if mats[i]['name'] in PAINT:
            code, light = PAINT[mats[i]['name']]
            color[cell] = (*np.round(255 * np.array(code) * srgb(light)).astype(int), 255)
        else:
            color[cell] = (*np.round(255 * srgb(m['baseColorFactor'][:3])).astype(int), 0)
        orm[cell] = (255, round(255 * m['roughnessFactor']), round(255 * m['metallicFactor']))
        spot[i] = ((c + 0.5) / wide, (r + 0.5) / wide)

    blob, views, accessors = bytearray(), [], []

    def add(a, kind, target, bounds=False):
        blob.extend(b'\0' * (-len(blob) % 4))
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target})
        blob.extend(a.tobytes())
        accessors.append({'bufferView': len(views) - 1, 'componentType': 5126 if a.dtype == np.float32 else 5125, 'count': len(a), 'type': kind}
                         | ({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if bounds else {}))
        return len(accessors) - 1

    # What each node is made of, by the material it will have.
    made, kept = {}, {}
    for node in head['nodes']:
        if 'mesh' not in node:
            continue
        name = node['name']
        ours = name if name in apart or name.startswith('dash_') or 'needle' in name or name.startswith('clock_') else NAME
        if ours == NAME and node.keys() & {'translation', 'rotation'}:
            sys.exit(f'{name} is not where its points are')
        # The lid hangs on a hinge, which the game has no use for.
        shift = np.zeros(3)
        for top in head['nodes']:
            if ours == NAME and head['nodes'].index(node) in top.get('children', []):
                if not np.allclose(top.get('rotation', [0, 0, 0, 1]), [0, 0, 0, 1]):
                    sys.exit(f'{name} hangs at an angle')
                shift = np.array(top.get('translation', [0, 0, 0]), float)
        for p in head['meshes'][node['mesh']]['primitives']:
            i = p['material']
            pos, nrm = read(p['attributes']['POSITION']) + shift, read(p['attributes']['NORMAL'])
            idx = read(p['indices']).reshape(-1, 3)
            uv = read(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else None
            groups = [(ours, idx)]
            for end, lamp in lamps.items():
                if ours == NAME and mats[i]['name'] == lamp:
                    x = pos[idx][:, :, 0].mean(1)
                    groups = [(f'indicator_{end}_left', idx[x > 0]), (f'indicator_{end}_right', idx[x <= 0])]
            for home, tris in groups:
                if i in spot:
                    got = made.setdefault(home, {}).setdefault('palette', [])
                    u = np.tile(spot[i], (len(pos), 1))
                else:
                    got, u = made.setdefault(home, {}).setdefault(i, []), uv
                keep, tris = np.unique(tris, return_inverse=True)
                got.append((pos[keep], nrm[keep], None if u is None else np.asarray(u)[keep], tris.reshape(-1, 3)))

    left = sorted({i for parts in made.values() for i in parts if i != 'palette'})
    materials = [{'name': 'starliner_palette', 'doubleSided': True, 'alphaMode': 'OPAQUE',
                  'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 1}}}]
    images, textures = [png(color), png(orm)], [{'source': 0, 'sampler': 0}, {'source': 1, 'sampler': 0}]
    for i in left:
        m = json.loads(json.dumps(mats[i]))
        for slot in (m['pbrMetallicRoughness'].get('baseColorTexture'), m.get('emissiveTexture')):
            if slot:
                view = head['bufferViews'][head['images'][head['textures'][slot['index']]['source']]['bufferView']]
                picture = data[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]
                if picture not in images:
                    images.append(picture)
                    textures.append({'source': len(images) - 1, 'sampler': 0})
                slot['index'] = images.index(picture)
        materials.append(m)
    place = {i: k + 1 for k, i in enumerate(left)} | {'palette': 0}
    meshes, where = [], {}
    for home, parts in made.items():
        prims = []
        for i, several in parts.items():
            base, all_idx = 0, []
            for pos, _, _, tris in several:
                all_idx.append(tris + base)
                base += len(pos)
            attributes = {'POSITION': add(np.concatenate([s[0] for s in several]).astype(np.float32), 'VEC3', 34962, True),
                          'NORMAL': add(np.concatenate([s[1] for s in several]).astype(np.float32), 'VEC3', 34962)}
            if all(s[2] is not None for s in several):
                attributes['TEXCOORD_0'] = add(np.concatenate([s[2] for s in several]).astype(np.float32), 'VEC2', 34962)
            prims.append({'attributes': attributes, 'indices': add(np.concatenate(all_idx).reshape(-1).astype(np.uint32), 'SCALAR', 34963), 'material': place[i]})
        where[home] = len(meshes)
        meshes.append({'name': home, 'primitives': prims})

    nodes, roots = [], []

    def put(i):
        node = head['nodes'][i]
        kids = [put(k) for k in node.get('children', [])]
        kids = [k for k in kids if k is not None]
        if 'mesh' in node and node['name'] not in where or 'mesh' not in node and not kids:
            return None
        fresh = {k: v for k, v in node.items() if k not in ('mesh', 'children')}
        if 'mesh' in node:
            fresh['mesh'] = where[node['name']]
        if kids:
            fresh['children'] = kids
        nodes.append(fresh)
        return len(nodes) - 1

    for home in where:
        if home == NAME or home.startswith('indicator_'):
            nodes.append({'name': home, 'mesh': where[home]})
            roots.append(len(nodes) - 1)
    roots += [k for k in map(put, head['scenes'][0]['nodes']) if k is not None]
    shown = []
    for picture in images:
        blob.extend(b'\0' * (-len(blob) % 4))
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(picture)})
        shown.append({'bufferView': len(views) - 1, 'mimeType': 'image/png'})
        blob.extend(picture)
    out = {'asset': {'version': '2.0', 'generator': 'tools/starliner_light.py'}, 'scene': 0, 'scenes': [{'nodes': roots}], 'nodes': nodes, 'meshes': meshes, 'materials': materials,
           'images': shown, 'textures': textures, 'samplers': [{'magFilter': 9729, 'minFilter': 9987}], 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(out, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
    count = sum(accessors[p['indices']]['count'] // 3 for m in meshes for p in m['primitives'])
    print(path, count, 'triangles in', sum(len(m['primitives']) for m in meshes), 'pieces,', len(plain), 'colors')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
