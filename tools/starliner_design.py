#!/usr/bin/env python3
"""The 1953 Starliner's SolidCraft design, from its GLB.

    python3 tools/starliner_to_glb.py CAR.glb
    python3 tools/starliner_design.py CAR.glb [OUT.sc] [--only NODE ...]

The design in the repository is of the complete car, the -complete.glb tools/starliner_complete.py writes.

Writes resources/cars/studebaker-starliner-1953.sc unless told otherwise: a mesh body for each part
and material in the GLB, named for both and in its color. The design is in millimeters, as the
grille's is: X out to the driver's side, Z up from the ground, -Y forward from the middle of the
wheelbase. Needs SolidCraft's command line.
"""
import argparse
import json
import os
import shutil
import struct
import sys
import tempfile

import numpy as np
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine_meshes as em  # noqa: E402
from make_wheels import SolidCraft  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'resources', 'cars', 'studebaker-starliner-1953.sc')


def bodies(path):
    """{name: (points and normals in the design's axes, inches; indices)}, {name: material}."""
    raw = open(path, 'rb').read()
    size = struct.unpack('<I', raw[12:16])[0]
    head, data = json.loads(raw[20:20 + size]), raw[28 + size:]

    def read(i):
        a = head['accessors'][i]
        v = head['bufferViews'][a['bufferView']]
        kind, wide = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        return np.frombuffer(data, kind, a['count'] * wide, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
    made, look = {}, {}

    def walk(i, turn, move):
        node = head['nodes'][i]
        own = Rotation.from_quat(node.get('rotation', [0, 0, 0, 1])).as_matrix()
        move = move + turn @ np.array(node.get('translation', [0, 0, 0]), float)
        turn = turn @ own
        for p in head['meshes'][node['mesh']]['primitives'] if 'mesh' in node else []:
            mat = head['materials'][p['material']]
            pos, nrm = (read(p['attributes'][k]) @ turn.T for k in ('POSITION', 'NORMAL'))
            name = node['name'].removesuffix('_mesh')
            name += '' if mat['name'] == name else ' ' + mat['name']
            axes = lambda q: np.c_[q[:, 0], -q[:, 2], q[:, 1]]
            made[name] = axes((pos + move) / 0.0254), axes(nrm), read(p['indices']).reshape(-1)
            look[name] = mat
        for k in node.get('children', []):
            walk(k, turn, move)
    for i in head['scenes'][0]['nodes']:
        walk(i, np.eye(3), np.zeros(3))
    return made, look


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('glb')
    ap.add_argument('out', nargs='?', default=OUT)
    ap.add_argument('--only', nargs='*', help='just these parts')
    args = ap.parse_args()
    made, look = bodies(args.glb)
    if args.only:
        made = {k: v for k, v in made.items() if k.split(' ')[0] in args.only}
    with tempfile.TemporaryDirectory() as tmp:
        obj, script, new = (os.path.join(tmp, f) for f in ('Starliner.obj', 'car.json', 'car.sc'))
        em.write_obj(obj, made)
        commands = [{'command': 'document.units', 'params': {'units': 'mm'}},
                    {'command': 'file.insert_mesh', 'params': {'path': obj, 'units': 'mm'}}]
        for name in made:
            m = look[name].get('pbrMetallicRoughness', {})
            color = np.array(m.get('baseColorFactor', [0.5, 0.5, 0.5, 1]))
            shown = np.round(255 * np.where(color[:3] < 0.0031308, color[:3] * 12.92, 1.055 * color[:3] ** (1 / 2.4) - 0.055)).astype(int)
            how = {'bodies': [name], 'color': '#%02x%02x%02x' % tuple(shown), 'opacity': float(color[3])}
            if color[3] == 1:       # a see-through body takes no more than these
                how['pbr'] = {'metallic': m.get('metallicFactor', 0.0), 'roughness': max(m.get('roughnessFactor', 0.5), 0.05), 'dielectric_ior': 1.5}
            commands.append({'command': 'appearance.assign', 'params': how})
        with open(script, 'w') as f:
            json.dump({'commands': commands}, f)
        SolidCraft('solidcraft-cli').run(script, '--save', new)
        shutil.copyfile(new, args.out)
    print(args.out, len(made), 'bodies', sum(len(i) // 3 for _, _, i in made.values()), 'triangles')


if __name__ == '__main__':
    main()
