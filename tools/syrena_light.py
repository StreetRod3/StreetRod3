"""Fewer triangles for the Syrena Sport in the game, for tools/syrena_to_glb.py --game.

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


def lighten(pieces, tolerance):
    """[(triangles, corner normals, scale)] the same way, lighter; scale times tolerance is a
    piece's own allowance."""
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
            np.savez(src, **{f'{a}{i}': pieces[i][j] for i in mine for j, a in enumerate('tns')})
            jobs.append((mine, dst, subprocess.Popen(
                ['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-t', '4', '-P', os.path.abspath(__file__), '--', src, dst, str(tolerance)],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        for mine, dst, job in jobs:
            said = job.communicate()[0]
            if job.returncode:
                sys.exit(said)
            with np.load(dst) as got:
                for i in mine:
                    done[i] = got[f't{i}'], got[f'n{i}']
    return done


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
        limit = tolerance * float(data['s' + i])
        if len(full) > SMALL:
            ob = bpy.data.objects.new('piece', weld(full))
            bpy.context.scene.collection.objects.link(ob)
            less = ob.modifiers.new('less', 'DECIMATE')
            less.use_collapse_triangulate = True
            surface, there = tree(full), points(full)
            low, high = 0.0, 1.0
            for _ in range(7):
                ratio = (low + high) / 2
                tris = collapse(ob, ratio)
                if len(tris) < 4 or off(points(tris), surface, limit) or off(there, tree(tris), limit):
                    low = ratio
                else:
                    high = ratio
                    if len(tris) < len(best):
                        best = tris
            bpy.data.objects.remove(ob)
        if best is not full:
            # Each corner's normal, from the nearest full triangle that faces the same way.
            face = np.cross(best[:, 1] - best[:, 0], best[:, 2] - best[:, 0])
            face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-15)
            whole = np.cross(full[:, 1] - full[:, 0], full[:, 2] - full[:, 0])
            whole /= np.maximum(np.linalg.norm(whole, axis=1, keepdims=True), 1e-15)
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
            nrm = took
        out['t' + i], out['n' + i] = best, nrm
    np.savez(dst, **out)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    inside_blender(a[0], a[1], float(a[2]))
