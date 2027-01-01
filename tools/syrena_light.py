"""Fewer triangles for a model in the game: the Syrena Sport's (tools/syrena_to_glb.py --game)
and the VW parts in it (LIGHT in tools/make_vw.py).

Each piece is collapsed as far as it goes with no point of either version farther than
`tolerance` from the other, and its shading is read off the full one, so the paint's
reflections stay smooth. The collapsing is Blender's: lighten() runs this file in it.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np

SMALL = 40                      # triangles; pieces this small are left alone
PARTS = 3                       # Blenders at a time
SAME = 15.0                     # degrees between corners' normals that may become one
# With shading: where that is off by more than BEND degrees, but for edges rounder than TIGHT
# meters, the full model's points are kept, in up to ROUNDS more tries.
BEND = 8.0
TIGHT = 0.002
ROUNDS = 4


def lighten(pieces, tolerance, shading=False):
    """[(triangles, corner normals, scale)] the same way, lighter; scale times tolerance is a
    piece's own allowance. With shading, True or one for each piece, it also keeps what shows: a dish or a step can be so
    shallow that losing it moves nothing far."""
    shading = np.broadcast_to(shading, len(pieces))
    order = sorted(range(len(pieces)), key=lambda i: -len(pieces[i][0]))
    share, load = [[] for _ in range(PARTS)], [0] * PARTS
    for i in order:
        k = load.index(min(load))
        share[k].append(i)
        load[k] += len(pieces[i][0])
    done = [None] * len(pieces)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for k, mine in enumerate(share):
            src, dst = os.path.join(tmp, f'{k}.npz'), os.path.join(tmp, f'{k}-out.npz')
            np.savez(src, **{f'{a}{i}': (*pieces[i], shading[i])[j] for i in mine for j, a in enumerate('tnsk')})
            jobs.append((mine, dst, subprocess.Popen(
                ['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-t', '4', '-P', os.path.abspath(__file__), '--', src, dst, str(tolerance)],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        for mine, dst, job in jobs:
            said = job.communicate()[0]
            if job.returncode:
                sys.exit(said)
            with np.load(dst) as got:
                for i in mine:
                    light = got[f't{i}']
                    done[i] = light, got[f'n{i}'] if len(light) == len(pieces[i][0]) else shared(light, got[f'n{i}'])
    return done


def shared(tris, nrm):
    """The normals with those of corners in the same place that are about alike made the same,
    so that they can share a vertex. Read off the full model, each comes out a little its own."""
    flat = nrm.reshape(-1, 3).copy()
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-12)
    _, place = np.unique(tris.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    place = place.reshape(-1)
    order = np.argsort(place, kind='stable')
    alike = np.cos(np.radians(SAME))
    for group in np.split(order, np.flatnonzero(np.diff(place[order])) + 1):
        while len(group):
            # The one most of the others are like, and those.
            like = flat[group] @ flat[group].T > alike
            take = like[like.sum(1).argmax()]
            if not take.any():          # only corners of triangles with no size, which face nowhere
                break
            mean = flat[group[take]].sum(0)
            flat[group[take]] = mean / np.linalg.norm(mean)
            group = group[~take]
    return flat.reshape(nrm.shape)


def inside_blender(src, dst, tolerance):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc

    def tree(tris):
        return BVHTree.FromPolygons(tris.reshape(-1, 3).tolist(), np.arange(len(tris) * 3).reshape(-1, 3).tolist())

    def off(points, surface, limit):
        """Whether any of the points is farther than limit from the surface."""
        return any(surface.find_nearest(p, limit)[0] is None for p in points)

    def points(tris):
        edges = (tris + np.roll(tris, -1, 1)) / 2
        p = np.concatenate([tris.reshape(-1, 3), tris.mean(1), edges.reshape(-1, 3)])
        return np.unique(p.round(6), axis=0).tolist()

    def weld(tris):
        keys, index = np.unique(np.round(tris.reshape(-1, 3), 5), axis=0, return_inverse=True)
        faces = index.reshape(-1, 3)
        good = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
        mesh = bpy.data.meshes.new('piece')
        mesh.from_pydata(keys.tolist(), [], faces[good].tolist())
        return mesh

    def unit(v):
        return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-15)

    def facing(tris):
        return unit(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]))

    def read_normals(best, full, nrm, surface, whole, limit):
        """Each corner's normal, from the nearest full triangle that faces the same way."""
        face = facing(best)
        took = np.repeat(face[:, None], 3, 1)
        for j, tri in enumerate(best):
            for c, corner in enumerate(tri):
                # A little way into the triangle, off the crease it may lie on.
                p = Vector(corner + 0.02 * (tri.mean(0) - corner))
                near = [h for h in surface.find_nearest_range(p, limit * 2) if whole[h[2]] @ face[j] > 0.6]
                if near:
                    at, _, h, _ = min(near, key=lambda h: h[3])
                    w = np.array(poly_3d_calc([Vector(q) for q in full[h]], at))
                    n = w @ nrm[h]
                    if np.linalg.norm(n) > 1e-6:
                        took[j, c] = n / np.linalg.norm(n)
        return took

    def bent(tris, took, full, nrm):
        """Which of the full triangles are shaded otherwise, tight edges apart."""
        n = unit(nrm)
        long = np.linalg.norm(full - np.roll(full, -1, 1), axis=2)
        turn = np.arccos(np.clip((n * np.roll(n, -1, 1)).sum(2), -1, 1))
        area = np.linalg.norm(np.cross(full[:, 1] - full[:, 0], full[:, 2] - full[:, 0]), axis=1)
        area[(turn * TIGHT > long).any(1)] = 0
        want, have, light = unit(n.sum(1)), np.zeros((len(full), 3)), tree(tris)
        for k, p in enumerate(full.mean(1)):
            if area[k] > 0:
                at, _, h, _ = light.find_nearest(Vector(p))
                have[k] = np.array(poly_3d_calc([Vector(q) for q in tris[h]], at)) @ took[h]
        return ((unit(have) * want).sum(1) < np.cos(np.radians(BEND))) & (area > 0)

    def collapse(ob, ratio):
        ob.modifiers['less'].ratio = ratio
        graph = bpy.context.evaluated_depsgraph_get()
        got = ob.evaluated_get(graph)
        mesh = got.to_mesh()
        mesh.calc_loop_triangles()
        at = np.array([v.co for v in mesh.vertices], float).reshape(-1, 3)
        tris = at[np.array([t.vertices for t in mesh.loop_triangles], int).reshape(-1, 3)]
        got.to_mesh_clear()
        return tris

    data = np.load(src)
    out = {}
    for key in data.files:
        if key[0] != 't':
            continue
        i = key[1:]
        full, nrm = data[key].astype(float), data['n' + i].astype(float)
        best = full
        limit, shading = tolerance * float(data['s' + i]), bool(data['k' + i])
        if len(full) > SMALL:
            mesh = weld(full)
            ob = bpy.data.objects.new('piece', mesh)
            bpy.context.scene.collection.objects.link(ob)
            less = ob.modifiers.new('less', 'DECIMATE')
            less.use_collapse_triangulate = True
            surface, there, whole = tree(full), points(full), facing(full)
            at = {tuple(v.co): v.index for v in mesh.vertices}
            if shading:
                corners = [[at.get(tuple(Vector(q))) for q in tri] for tri in np.round(full, 5)]
                free = ob.vertex_groups.new(name='free')
                free.add(range(len(mesh.vertices)), 1.0, 'REPLACE')
                less.vertex_group = 'free'
            low = 0.0
            for turn in range(ROUNDS + 1 if shading else 1):
                best, high = full, 1.0
                for _ in range(7 if turn == 0 else 5):
                    ratio = (low + high) / 2
                    tris = collapse(ob, ratio)
                    if len(tris) < 4 or off(points(tris), surface, limit) or off(there, tree(tris), limit):
                        low = ratio
                    else:
                        high = ratio
                        if len(tris) < len(best):
                            best = tris
                if best is full:
                    break
                took = read_normals(best, full, nrm, surface, whole, limit)
                if not shading or turn == ROUNDS:
                    break
                took = shared(best, took)
                bad = np.flatnonzero(bent(best, took, full, nrm))
                if not len(bad):
                    break
                free.add(sorted({v for k in bad for v in corners[k] if v is not None}), 0.0, 'REPLACE')
                low = max(0.0, low - 0.05)
            bpy.data.objects.remove(ob)
        if best is not full:
            nrm = took
        out['t' + i], out['n' + i] = best, nrm
    np.savez(dst, **out)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    inside_blender(a[0], a[1], float(a[2]))
