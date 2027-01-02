#!/usr/bin/env python3
"""The game's 1953 Starliner: the same car in about a sixteenth of the triangles.

    python3 tools/starliner_light.py GAME.glb [FULL.glb]

starliner_to_glb.py draws the car; this leaves out what the game never shows, which is the trunk's
inside and whatever no camera around, under or in the closed car can see, and makes the rest lighter
with syrena_light.py. Each piece keeps within its area's allowance (ALLOWED) of the full one, and
keeps its shading. The seats' stitches become flat dashes. starliner_paint.py then readies it for the
game's paint. FULL.glb is the car as drawn. Needs
Blender and takes about four minutes.
"""
import os
import subprocess
import sys
import tempfile
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
INCH = 0.0254
# How far a piece may come from the full one, in meters, by what drew it.
ALLOWED = {'body': 0.8e-3, 'trim': 1.2e-3, 'cabin': 2.2e-3, 'dash': 0.5e-3, 'under': 5e-3, 'bay': 6e-3}
SKINS = ('paint', 'roof')
SMALL_TRIM = 5.0                # inches; scripts and emblems smaller than this stay as close as the body
CLEAR = ('glass', 'lens', 'lamp')


def drawn():
    """The car, and which module drew each piece: {(key, number): name}."""
    import starliner_to_glb as full
    who = {}

    def noted(module, name):
        build = module.build

        def run(car, *args, **more):
            before = {k: len(v) for k, v in car.parts.items()}
            got = build(car, *args, **more)
            who.update({(k, i): name for k, v in car.parts.items() for i in range(before.get(k, 0), len(v))})
            return got
        module.build = run
    for module, name in ((full.under, 'under'), (full.bay, 'bay'), (full.boot, 'trunk'), (full.interior, 'cabin')):
        noted(module, name)
    return full, full.assemble(), who


def ahead(m):
    """Whether a piece of the running gear is all in front of the firewall, so it is seen with the hood up."""
    return np.asarray(m[0] if isinstance(m, tuple) else m)[..., 2].min() > 36


def part_of(full, which, tris):
    """The node of a piece of the running gear the game can take off, by the car's side for a pair."""
    name = full.under.PARTS.get(which, '')
    if name.startswith(('springs', 'shocks')):
        name += '_left' if tris[..., 0].mean() > 0 else '_right'
    return name


def beneath(key, drew):
    """Whether a piece is the car's underside. The bumpers' arms go with the bumpers."""
    return drew == 'under' and not key.startswith('bumper_')


def looks(pieces, clear):
    """How many of a few points on each piece a camera can see, up to two."""
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, 'car.npz'), os.path.join(tmp, 'seen.npy')
        np.savez(src, tris=np.concatenate(pieces).astype(np.float32), own=np.repeat(np.arange(len(pieces)), [len(p) for p in pieces]).astype(np.int32), clear=np.array(clear))
        job = subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', src, dst], capture_output=True, text=True)
        if job.returncode:
            sys.exit(job.stdout + job.stderr)
        return np.load(dst)


def inside_blender(src, dst):
    import bpy
    from mathutils import Vector
    data = np.load(src)
    tris, own, clear = data['tris'], data['own'], data['clear']
    solid = tris[~clear[own]]
    mesh = bpy.data.meshes.new('car')
    count = len(solid) * 3
    mesh.vertices.add(count)
    mesh.vertices.foreach_set('co', solid.reshape(-1))
    mesh.loops.add(count)
    mesh.loops.foreach_set('vertex_index', np.arange(count, dtype=np.int32))
    mesh.polygons.add(len(solid))
    mesh.polygons.foreach_set('loop_start', np.arange(0, count, 3, dtype=np.int32))
    mesh.update()
    car = bpy.data.objects.new('car', mesh)
    bpy.context.scene.collection.objects.link(car)
    car = car.evaluated_get(bpy.context.evaluated_depsgraph_get())
    # Around it at four heights, up close, below it as on the lift and from the ground, and in the cabin.
    eyes = [(r * np.sin(a), h, 1.15 * r * np.cos(a)) for r, h in ((170, 12), (170, 45), (170, 90), (230, 160), (130, 30), (130, 65)) for a in np.radians(np.arange(0, 360, 18))]
    eyes += [(x, y, z) for x in (-45, -20, 0, 20, 45) for z in range(-110, 111, 22) for y in (-25, 3)]
    cabin = [(14.8, 47, -8), (14.8, 45, 0), (14.8, 49, -14), (-14.8, 46, -8), (0, 48, -20), (0, 50, 5), (14, 45, -38), (-14, 45, -38), (20, 42, 2), (0, 44, -28)]
    eyes, cabin = np.array(eyes, np.float32), np.array(cabin, np.float32)
    first = np.r_[0, np.cumsum(np.bincount(own, minlength=len(clear)))]
    seen = np.zeros(len(clear), int)
    for i in range(len(clear)):
        mine = tris[first[i]:first[i + 1]]
        if not len(mine):
            continue
        # Dice of its own, so that a change to one piece does not change what is seen of another.
        rng = np.random.default_rng(zlib.crc32(np.round(mine, 2).tobytes()))
        area = np.linalg.norm(np.cross(mine[:, 1] - mine[:, 0], mine[:, 2] - mine[:, 0]), axis=1) + 1e-9
        some = min(60, max(12, len(mine) // 4))
        spots = (mine[rng.choice(len(mine), some, p=area / area.sum())] * rng.dirichlet((1, 1, 1), some)[..., None]).sum(1)
        for p in spots:
            for eye in np.r_[eyes[rng.permutation(len(eyes))], cabin]:
                way = eye - p
                far = float(np.linalg.norm(way))
                way /= far
                if not car.ray_cast(Vector(p + way * 0.06), Vector(way), distance=far - 0.06)[0]:
                    seen[i] += 1
                    break
            if seen[i] >= 2:
                break
    np.save(dst, seen)


def dash(tris, full):
    """A stitch as a flat dash, a little proud of the leather."""
    p = tris.reshape(-1, 3)
    mid = p.mean(0)
    ways = np.linalg.svd(p - mid, full_matrices=False)[2]
    along = ways[0] * np.abs((p - mid) @ ways[0]).max()
    up = ways[2] if abs(ways[2][1]) > 0.01 else ways[1]
    up = up * (1 if up @ (mid - [np.sign(mid[0]) * 15, 18, -14]) > 0 else -1)
    side = np.cross(up, along)
    side *= 0.02 / np.linalg.norm(side)
    mid = mid + up * 0.015
    q = np.array([mid - along - side, mid + along - side, mid + along + side, mid - along + side])
    return q[[[0, 1, 2], [0, 2, 3]]], np.broadcast_to(up, (2, 3, 3)).copy()


def main(out, whole=None):
    import syrena_light
    full, car, who = drawn()
    if whole:
        print(whole, full.write(whole, car), 'triangles')
    pieces = []
    for key, several in car.parts.items():
        for i, m in enumerate(several):
            tris, nrm = m if isinstance(m, tuple) else (m, None)
            area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) > 1e-7
            if area.any() and who.get((key, i)) != 'trunk':
                tris = np.asarray(tris, float)[area]
                # What makes way for starliner_bay_game.py's on the hood screen, and for
                # starliner_under_game.py's under the car, has a node of its own.
                moves = who.get((key, i)) == 'bay' or who.get((key, i)) == 'under' and ahead(tris)
                home = 'engine_bay:' if moves else 'underside:' if beneath(key, who.get((key, i))) else ''
                pieces.append((home + key.rpartition(':')[2] if home else key, who.get((key, i), 'body'), tris, full.corner_normals(tris) if nrm is None else np.asarray(nrm, float)[area]))
    hidden = [np.concatenate([m[0] if isinstance(m, tuple) else m for m in several]) for key, several in car.parts.items() for several in [[q for i, q in enumerate(several) if who.get((key, i)) == 'trunk']] if several]
    seen = looks([p[2] for p in pieces] + hidden, [p[0].rpartition(':')[2] in CLEAR for p in pieces] + [False] * len(hidden))
    car.parts, car.prints, jobs, homes = {}, [], [], []
    for (key, area, tris, nrm), times in zip(pieces, seen):
        p = tris.reshape(-1, 3)
        size = np.sort(p.max(0) - p.min(0))
        mat = key.rpartition(':')[2]
        if not times or area == 'bay' and (times < 2 or size[1] < 0.6):
            continue
        if area == 'cabin' and len(tris) < 400 and size[2] < 0.3 and key in ('interior:trim_main', 'interior:thread'):
            if mat == 'thread':
                car.parts.setdefault(key, []).append(dash(tris, full))
            continue
        if area == 'cabin' and (key.startswith('driving_wheel') or p[:, 2].min() > 8 and p[:, 1].min() > 27 and mat not in ('headliner', 'trim_main')):
            area = 'dash'
        if area == 'body' and mat not in SKINS and size[2] > SMALL_TRIM:
            area = 'trim'
        homes.append(key)
        jobs.append((tris * INCH, nrm, ALLOWED[area] / 1e-3, area == 'body' and mat in SKINS and len(tris) > 300))
    for key, (tris, nrm) in zip(homes, syrena_light.lighten([j[:3] for j in jobs], 1e-3, [j[3] for j in jobs])):
        car.parts.setdefault(key, []).append((tris / INCH, nrm))
    print(out, full.write(out, car), 'triangles')
    import starliner_paint
    starliner_paint.main(out)


if __name__ == '__main__':
    if '--' in sys.argv:
        inside_blender(*sys.argv[sys.argv.index('--') + 1:])
    elif len(sys.argv) in (2, 3):
        sys.path.insert(0, HERE)
        main(*sys.argv[1:])
    else:
        sys.exit(__doc__)
