"""Castings for the engine scripts: solids given as distance fields, melted into one another with
fillets as cast iron is, and skinned as a mesh.

A field is a function from points (n, 3) in inches to how far each is outside the solid, negative
inside. smin() joins two of them with a fillet, smax(a, -b) cuts one out of the other with a
rounded edge. skin() makes the mesh: (points, normals, indices), as engine_meshes.py's are.
"""
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree


def smin(a, b, k):
    """The two solids as one, a fillet about k wide where they meet."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def box(p, lo, hi, r=0.1):
    """A box from lo to hi, its edges rounded to r."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    q = np.abs(p - (lo + hi) / 2) - (hi - lo) / 2 + r
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - r


def post(p, base, way, radius, height, r=0.08, taper=0.0):
    """A round post on base standing height along way, its edges rounded, taper wider for each inch down."""
    way = np.asarray(way, float) / np.linalg.norm(way)
    v = p - np.asarray(base, float)
    h = v @ way
    out = np.linalg.norm(v - h[:, None] * way, axis=-1)
    q0, q1 = out - radius - taper * (height - h) + r, np.abs(h - height / 2) - height / 2 + r
    return np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) + np.minimum(np.maximum(q0, q1), 0) - r


def rod(p, a, b, r0, r1=None):
    """A round bar between two points, its ends round, its radius going from r0 to r1."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * (b - a), axis=-1) - (r0 + ((r0 if r1 is None else r1) - r0) * t)


def tube(p, path, radii, step=0.05):
    """A tube bending smoothly through the points of path, its radius going from one of radii to the next."""
    path, radii = np.asarray(path, float), np.asarray(radii, float)
    start = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    s = np.linspace(0, start[-1], max(2, int(start[-1] / step)))
    fine = CubicSpline(start, path)(s)
    far, k = cKDTree(fine).query(p)
    way = np.gradient(fine, s, axis=0)[k]
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    on = np.clip(((p - fine[k]) * way).sum(axis=1), -step, step)
    return np.sqrt(np.maximum(far * far - on * on, 0)) - np.interp(s[k] + on, start, radii)


def outline(u, v, ring):
    """Distance from (u, v) to a closed outline, negative inside."""
    ring = np.asarray(ring, float)
    best, inside = np.full(len(u), np.inf), np.zeros(len(u), bool)
    for (x0, y0), (x1, y1) in zip(ring, np.roll(ring, -1, axis=0)):
        ex, ey = x1 - x0, y1 - y0
        t = np.clip(((u - x0) * ex + (v - y0) * ey) / (ex * ex + ey * ey), 0, 1)
        best = np.minimum(best, (u - x0 - t * ex) ** 2 + (v - y0 - t * ey) ** 2)
        if y0 != y1:
            inside ^= ((y0 > v) != (y1 > v)) & (u < (v - y0) * ex / (y1 - y0) + x0)
    return np.where(inside, -1, 1) * np.sqrt(best)


def along(p, path, step=0.04):
    """How far each point is from a path seen from above, and how far along it (0 to 1) it is there."""
    path = np.asarray(path, float)[:, :2]
    start = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    s = np.linspace(0, start[-1], max(2, int(start[-1] / step)))
    fine = np.stack([np.interp(s, start, path[:, 0]), np.interp(s, start, path[:, 1])], axis=1)
    far, k = cKDTree(fine).query(p[:, :2])
    way = np.gradient(fine, s, axis=0)[k]
    on = np.clip(((p[:, :2] - fine[k]) * way).sum(axis=1), -step, step)
    return np.sqrt(np.maximum(far * far - on * on, 0)), np.clip((s[k] + on) / start[-1], 0, 1)


def runner(p, path, tops, widths, r, draft=0.16):
    """A runner standing on whatever it is joined to: along path seen from above, flat across its
    top with shoulders rounded to r, its sides drafted. tops and widths are (along, value) pairs."""
    far, t = along(p, path)
    top = np.interp(t, *zip(*tops))
    q0 = far - np.interp(t, *zip(*widths)) / 2 - draft * np.maximum(top - p[:, 2], 0) + r
    q1 = p[:, 2] - top + r
    return np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) + np.minimum(np.maximum(q0, q1), 0) - r


def _field(solid, p, chunk=60000):
    parts = [p[i:i + chunk] for i in range(0, len(p), chunk)]
    with ThreadPoolExecutor(6) as pool:
        return np.concatenate(list(pool.map(solid, parts)))


def _grid(solid, axes, step, skip=4):
    """The field on the grid: worked out on every skip-th point first, then only near the surface."""
    shape = tuple(len(a) for a in axes)
    coarse = [np.append(a[::skip], a[-1] + skip * step) for a in axes]
    rough = _field(solid, np.stack(np.meshgrid(*coarse, indexing="ij"), axis=-1).reshape(-1, 3)).reshape([len(a) for a in coarse])
    near = [np.minimum((np.arange(n) + skip // 2) // skip, len(c) - 1) for n, c in zip(shape, coarse)]
    f = rough[np.ix_(*near)]
    # No point is further from its rough one than this, and a field climbs no faster than about 1.
    close = np.abs(f) < 1.3 * skip * step * 0.5 * 3 ** 0.5 + step
    f[close] = _field(solid, np.stack([a[i] for a, i in zip(axes, np.nonzero(close))], axis=1))
    return f


def _slope(solid, p, e=0.01):
    way = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]])       # four points round it do for a slope
    g = sum(_field(solid, p + e * w)[:, None] * w for w in way)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


THIN = """
import bpy, sys, json
src, dst, ratio = sys.argv[-3], sys.argv[-2], float(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
o = bpy.context.selected_objects[0]
bpy.context.view_layer.objects.active = o
m = o.modifiers.new('thin', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='thin')
json.dump([[list(v.co) for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons]], open(dst, 'w'))
"""


def skin(solid, lo, hi, step, triangles, keep=None, blender="blender"):
    """The solid's surface between lo and hi, found on a grid step apart, thinned to about that many
    triangles. It is left open where the solid runs out of the bounds, and where keep(points) is
    false for all of a face's corners."""
    axes = [np.arange(a, b + step, step) for a, b in zip(lo, hi)]
    shape = tuple(len(a) for a in axes)
    f = _grid(solid, axes, step)
    inside = f < 0
    # One point in every cell the surface passes through, at the middle of where it cuts the edges.
    cells = tuple(n - 1 for n in shape)
    total, count = np.zeros(cells + (3,)), np.zeros(cells)
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    at = lambda g, c: g[tuple(slice(o, o + n) for o, n in zip(c, cells))]
    for a in corners:
        for ax in range(3):
            if a[ax]:
                continue
            b = tuple(1 if i == ax else o for i, o in enumerate(a))
            fa, fb = at(f, a), at(f, b)
            cut = at(inside, a) != at(inside, b)
            t = np.where(cut, fa / np.where(cut, fa - fb, 1), 0)
            for i in range(3):
                total[..., i] += np.where(cut, t if i == ax else a[i], 0)
            count += cut
    used = count > 0
    number = np.full(cells, -1)
    number[used] = np.arange(used.sum())
    p = np.argwhere(used) + total[used] / count[used][:, None]
    p = np.array([a[0] for a in axes]) + p * step
    quads = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        first, second = [slice(None)] * 3, [slice(None)] * 3
        first[ax], second[ax] = slice(0, -1), slice(1, None)
        a, b = inside[tuple(first)], inside[tuple(second)]
        e = np.argwhere(a != b)
        e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < cells[u]) & (e[:, v] < cells[v])]
        out = a[tuple(e.T)]
        ring = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = e.copy()
            q[:, u] -= du
            q[:, v] -= dv
            ring.append(number[tuple(q.T)])
        ring = np.stack(ring, axis=1)
        ring[~out] = ring[~out][:, ::-1]
        quads.append(ring)
    quads = np.concatenate(quads)
    for _ in range(2):      # onto the surface itself
        d = np.clip(_field(solid, p), -step / 2, step / 2)
        p = p - _slope(solid, p) * d[:, None]
    tris = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    if keep is not None:
        tris = tris[keep(p)[tris].any(axis=1)]
        used = np.unique(tris)
        p, tris = p[used], np.searchsorted(used, tris)
    if triangles < len(tris):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = os.path.join(tmp, "skin.obj"), os.path.join(tmp, "thin.json")
            with open(src, "w") as out:
                out.write("o skin\n" + "".join("v %.5f %.5f %.5f\n" % tuple(q) for q in p) +
                          "".join("f %d %d %d\n" % tuple(t + 1) for t in tris))
            run = subprocess.run([blender, "-b", "--factory-startup", "--python-expr", THIN, "--", src, dst,
                                  str(triangles / len(tris))], capture_output=True, text=True)
            if not os.path.exists(dst):
                raise SystemExit(f"blender: {run.stderr.strip() or run.stdout.strip()}")
            with open(dst) as fp:
                p, tris = (np.array(a) for a in json.load(fp))
    n = _slope(solid, p)
    # Turned to face out.
    face = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    wrong = (face * n[tris].sum(axis=1)).sum(axis=1) < 0
    if wrong.mean() > 0.5:
        tris = tris[:, ::-1]
    return p, n, tris.astype(np.uint32).ravel()
