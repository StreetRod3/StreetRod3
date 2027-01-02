#!/usr/bin/env python3
"""The game's 1956 Corvette in about a twenty-fourth of the triangles.

    python3 tools/c56_light.py FULL.glb GAME.glb

FULL.glb is the car as converted from Street Rod 1's (reference/cars/corvette-1956/full). Its body
is one skin of a million triangles, with a texture that still has the tires cut off it long ago.
The body is collapsed to BODY triangles and laid out afresh on a smaller texture, and the old
texture is painted across, each texel from the nearest point of the full body that faces the same
way. What the collapse smoothed over goes into a normal map. The cabin, glass and steering wheel
are collapsed by syrena_light.py, each color of the cabin on its own. The gauges and the node names
stay as they are. Needs Blender.

The turn signals were discs cut out of the front fenders and patches out of the back ones. Those go
back into the body, and the signals are made anew to fit the lamps the body has: the orange lens
under each headlamp and the red of each tail lamp. They are clear until the game lights them, for a car file with turn_signals.lit_only.
"""
import heapq
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')        # the workers share the work out themselves
import numpy as np

if '--' not in sys.argv:           # Blender runs this file too, and has none of these
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
BODY = 25000                    # triangles
TEXTURE = 2048                  # texels a side
HIDDEN = 300                    # square model units; black parts smaller than this are not plain
SCRAP = 1 / 1500                # of the body's area; a piece of the layout smaller than this joins a neighbor
PLAIN = 0.3                     # how big the plain black parts (underside, wheel wells) are in the layout, beside the rest
UNIT = 1.157 / 62.49            # meters to a model unit
# How far each of the others may come from the full one, in millimeters.
ALLOWED = {'vette-1956-interior': 1.0, 'vette-1956-glass': 1.0, 'driving_wheel_mesh': 0.4}
# The front lenses, low and high, across and up, and the back-up lamps in the red of the tail lamps:
# the middle, and how far their black rings reach. Measured on the full body, in model units.
LENSES = {'indicator_front_left': ((38.55, 15.15), (41.95, 18.9)), 'indicator_front_right': ((-44.7, 15.15), (-41.2, 18.9))}
BACKUPS = {'indicator_rear_left': (37.35, 30.65), 'indicator_rear_right': (-35.0, 30.65)}
RING = 2.35
PROUD = 0.1                     # how far the signals stand off the body, in model units
SIGNAL = 0.3                    # how far the signals may come from their full outlines, in millimeters
NEAR = 12                       # of the full body's triangles tried for each texel
SQUEEZED = 0.45                 # a triangle that comes out of the unfolding narrower than this is laid out anew
FOLD = 6                        # texels a piece may lie over itself
USUAL = 7.0                     # texels to a model unit, about
MARK = 1.5                      # model units; bigger triangles are found by several points
WORKERS = max(2, min(12, (os.cpu_count() or 4) - 4))


def read_glb(path):
    data = open(path, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + size]), data[28 + size:]


def view(gltf, blob, i):
    v = gltf['bufferViews'][i]
    at = v.get('byteOffset', 0)
    return blob[at:at + v['byteLength']]


def accessor(gltf, blob, i):
    a = gltf['accessors'][i]
    wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    kind = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
    return np.frombuffer(view(gltf, blob, a['bufferView']), kind, a['count'] * wide, a.get('byteOffset', 0)).reshape(-1, wide)


def corners(gltf, blob, name):
    """Each triangle's corners: where they are, their normals and their places in the texture."""
    mesh = gltf['meshes'][next(n['mesh'] for n in gltf['nodes'] if n.get('name') == name)]
    prim = mesh['primitives'][0]
    index = accessor(gltf, blob, prim['indices']).reshape(-1, 3)
    return [accessor(gltf, blob, prim['attributes'][k])[index].astype(float) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0')]


def whole_body(gltf, blob):
    """The body's corners with the old turn signals, which were cut out of it, back in their holes."""
    parts = [corners(gltf, blob, name) for name in ('vette-1956', *LENSES, *BACKUPS)]
    return [np.concatenate(a) for a in zip(*parts)]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def nearest_on(p, a, b, c):
    """The weights of the point nearest p on each triangle abc."""
    def edge(q, r):
        d = r - q
        t = np.clip(((p - q) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0, 1)
        return t, np.linalg.norm(q + t[..., None] * d - p, axis=-1)
    u, v, w = b - a, c - a, p - a
    uu, uv, vv, wu, wv = (u * u).sum(-1), (u * v).sum(-1), (v * v).sum(-1), (w * u).sum(-1), (w * v).sum(-1)
    det = np.maximum(uu * vv - uv * uv, 1e-18)
    s, t = (vv * wu - uv * wv) / det, (uu * wv - uv * wu) / det
    inside = (s >= 0) & (t >= 0) & (s + t <= 1)
    off = np.linalg.norm(a + s[..., None] * u + t[..., None] * v - p, axis=-1)
    out = np.stack([1 - s - t, s, t], -1)
    sides = [edge(a, b), edge(b, c), edge(c, a)]
    way = np.argmin([d for _, d in sides], 0)
    zero = np.zeros_like(s)
    at = [np.stack([1 - sides[0][0], sides[0][0], zero], -1), np.stack([zero, 1 - sides[1][0], sides[1][0]], -1), np.stack([sides[2][0], zero, 1 - sides[2][0]], -1)]
    least = np.min([d for _, d in sides], 0)
    for k in range(3):
        pick = ~inside & (way == k)
        out[pick] = at[k][pick]
    return out, np.where(inside, off, least)


def seek(job):
    """For some points of the light body: the full body's texture place, normal and distance there."""
    p, n = job
    tris, nrm, uv, tree, whose = FULL
    near = whose[tree.query(p, NEAR)[1]]
    w, off = nearest_on(p[:, None], tris[near, 0], tris[near, 1], tris[near, 2])
    m = unit((w[..., None] * nrm[near]).sum(2))
    best = np.argmin(off + 10 * ((m * n[:, None]).sum(-1) < 0.2), 1)
    row = np.arange(len(p))
    w, near = w[row, best], near[row, best]
    return (w[..., None] * uv[near]).sum(1), m[row, best], off[row, best]


def marks(tris):
    """Points to find the triangles by: the middle of each, and of its parts where it is big (the
    wheel wells are fans of a few long ones, whose middles are far from most of them)."""
    spots, whose = [], []
    left, mine = tris, np.arange(len(tris))
    while len(left):
        long = np.linalg.norm(left - np.roll(left, -1, 1), axis=2)
        small = long.max(1) < MARK
        spots.append(left[small].mean(1))
        whose.append(mine[small])
        left, mine, side = left[~small], mine[~small], long[~small].argmax(1)
        row = np.arange(len(left))
        a, b, c = left[row, side], left[row, (side + 1) % 3], left[row, (side + 2) % 3]
        half = (a + b) / 2
        left, mine = np.concatenate([np.stack([a, half, c], 1), np.stack([half, b, c], 1)]), np.tile(mine, 2)
    return cKDTree(np.concatenate(spots)), np.concatenate(whose)


def seeker(full):
    """A look-up in the full body, by workers forked with it in hand."""
    global FULL
    FULL = (*full, *marks(full[0]))
    pool = get_context('fork').Pool(WORKERS)

    def look_up(p, n):
        parts = np.array_split(np.arange(len(p)), max(1, len(p) // 3000))
        return [np.concatenate(g) for g in zip(*pool.map(seek, [(p[k], n[k]) for k in parts], 4))]
    return look_up


def sample(image, uv):
    """The image between its texels."""
    high, wide = image.shape[:2]
    x, y = uv[:, 0] * wide - 0.5, uv[:, 1] * high - 0.5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    s, t = (x - i)[:, None], (y - j)[:, None]
    get = lambda a, b: image[b % high, a % wide]
    return (get(i, j) * (1 - s) + get(i + 1, j) * s) * (1 - t) + (get(i, j + 1) * (1 - s) + get(i + 1, j + 1) * s) * t


def texels(uv, size, scale=None):
    """Which triangle each texel's middle is in, and its weights there."""
    face, weight = np.full((size, size), -1), np.zeros((size, size, 3))
    for k, tri in enumerate(uv * (scale or size) - 0.5):
        low, high = np.maximum(np.ceil(tri.min(0)).astype(int), 0), np.minimum(np.floor(tri.max(0)).astype(int), size - 1)
        if (low > high).any():
            continue
        x, y = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
        (ax, ay), (bx, by), (cx, cy) = tri
        det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(det) < 1e-12:
            continue
        s = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det
        t = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det
        w = np.stack([s, t, 1 - s - t], -1)
        on = (w >= -1e-6).all(-1)
        face[y[on], x[on]], weight[y[on], x[on]] = k, w[on]
    return face, weight


def rims(uv, face, weight):
    """The empty texels that touch a triangle made its own, at its nearest point. Without it a
    triangle too small to hold a texel's middle would show its neighbors in the texture."""
    size = len(face)
    empty, far = face < 0, np.full(face.shape, 1.0)
    for k, tri in enumerate(uv * size - 0.5):
        low, high = np.maximum(np.floor(tri.min(0)).astype(int), 0), np.minimum(np.ceil(tri.max(0)).astype(int), size - 1)
        spot = (slice(low[1], high[1] + 1), slice(low[0], high[0] + 1))
        y, x = np.nonzero(empty[spot])
        if not len(y):
            continue
        y, x = y + low[1], x + low[0]
        p = np.stack([x, y, np.zeros(len(x))], 1).astype(float)
        a, b, c = (np.array([*q, 0.0]) for q in tri)
        w, off = nearest_on(p, a[None], b[None], c[None])
        on = off < far[y, x]
        y, x = y[on], x[on]
        face[y, x], weight[y, x], far[y, x] = k, w[on], off[on]
    return face, weight


def spread(image, filled):
    """The image with its empty texels taken from the nearest full one, so nothing bleeds in at a seam."""
    at = distance_transform_edt(~filled, return_distances=False, return_indices=True)
    return image[tuple(at)]


def blender(stage, **arrays):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, 'in.npz'), os.path.join(tmp, 'out.npz')
        np.savez(src, **arrays)
        job = subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-t', str(WORKERS), '-P', os.path.abspath(__file__), '--', stage, src, dst], capture_output=True, text=True)
        if job.returncode:
            sys.exit(job.stdout + job.stderr)
        with np.load(dst) as got:
            return {k: got[k] for k in got.files}


def inside_blender(stage, src, dst):
    import bpy
    data = np.load(src)
    scene = bpy.context.scene.collection

    def made(points, faces):
        mesh = bpy.data.meshes.new('body')
        mesh.from_pydata(points.tolist(), [], faces.tolist(), shade_flat=False)
        ob = bpy.data.objects.new('body', mesh)
        scene.objects.link(ob)
        return ob

    if stage == 'collapse':
        points, index = np.unique(data['tris'].reshape(-1, 3).round(4), axis=0, return_inverse=True)
        faces = index.reshape(-1, 3)
        faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
        ob = made(points, faces)
        less = ob.modifiers.new('less', 'DECIMATE')
        less.ratio = BODY / len(faces)
        less.use_collapse_triangulate = True
        mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        mesh.calc_loop_triangles()
        np.savez(dst, points=np.array([v.co for v in mesh.vertices]), faces=np.array([t.vertices for t in mesh.loop_triangles]))
        return
    ob = made(data['points'], data['faces'])
    mesh = ob.data
    mesh.normals_split_custom_set_from_vertices(data['normals'].tolist())
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    mesh.uv_layers.new(name='UVMap')
    if stage == 'pack':
        mesh.uv_layers['UVMap'].data.foreach_set('uv', data['uv'].reshape(-1) * 0.01)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=2.5 / TEXTURE, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
        got = np.empty(len(mesh.loops) * 2)
        mesh.uv_layers['UVMap'].data.foreach_get('uv', got)
        got = got.reshape(-1, 2)
        got[:, 1] = 1 - got[:, 1]
        # Tangents for the normal map.
        mesh.calc_tangents(uvmap='UVMap')
        n, t, s = np.empty(len(mesh.loops) * 3), np.empty(len(mesh.loops) * 3), np.empty(len(mesh.loops))
        mesh.loops.foreach_get('normal', n)
        mesh.loops.foreach_get('tangent', t)
        mesh.loops.foreach_get('bitangent_sign', s)
        np.savez(dst, uv=got, normals=n.reshape(-1, 3), tangents=np.c_[t.reshape(-1, 3), s])
        return
    # Unfold: cut between the pieces.
    piece = data['piece']
    of = {}
    for k, tri in enumerate(data['faces'].tolist()):
        for i in range(3):
            of.setdefault(frozenset((tri[i], tri[i - 1])), set()).add(piece[k])
    mesh.edges.foreach_set('use_seam', [len(of.get(frozenset(e.vertices), ())) > 1 for e in mesh.edges])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=0.001)
    bpy.ops.object.mode_set(mode='OBJECT')
    layer = mesh.uv_layers['UVMap']          # found again after each change of mode, which moves it
    uv = np.empty(len(mesh.loops) * 2)
    layer.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 3, 2)
    # Every piece at its true size.
    at = data['points'][data['faces']]
    area = np.linalg.norm(np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0]), axis=1)
    for k in range(piece.max() + 1):
        mine = np.flatnonzero(piece == k)
        d, e = uv[mine, 1] - uv[mine, 0], uv[mine, 2] - uv[mine, 0]
        flat = np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]).sum()
        uv[mine] *= np.sqrt(area[mine].sum() / max(flat, 1e-15))
        if np.ptp(uv[mine].reshape(-1, 2), axis=0).max() > 3 * np.ptp(at[mine].reshape(-1, 3), axis=0).max():
            uv[mine] = straight_on(at[mine])        # the unfolding failed
    np.savez(dst, uv=uv)


def pieces(points, faces, plain):
    """Which piece of the layout each triangle is in: those side by side that face about the same
    way, the scraps among them joined to the neighbor they share the most edge with. Also which way
    each triangle faces, of six, and the pairs side by side."""
    at = points[faces]
    face = np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0])
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1)
    whose = np.tile(np.arange(len(faces)), 3)
    order = np.lexsort(edges.T)
    edges, whose = edges[order], whose[order]
    same = np.flatnonzero((edges[1:] == edges[:-1]).all(1))
    a, b = whose[same], whose[same + 1]
    long = np.linalg.norm(points[edges[same, 0]] - points[edges[same, 1]], axis=1)
    side = face.copy()
    for _ in range(3):                      # a little smoother, so that one odd triangle is no piece
        more = side.copy()
        np.add.at(more, a, 0.3 * side[b])
        np.add.at(more, b, 0.3 * side[a])
        side = more
    way = np.abs(side).argmax(1)
    kind = way * 2 + (side[np.arange(len(side)), way] > 0) + 6 * plain
    like = kind[a] == kind[b]
    count, piece = connected_components(coo_matrix((np.ones(like.sum()), (a[like], b[like])), (len(faces),) * 2), False)
    area = np.bincount(piece, np.linalg.norm(face, axis=1), count)
    faced = np.stack([np.bincount(piece, face[:, k], count) for k in range(3)], 1)
    dull = np.bincount(piece, plain, count) > 0
    beside = [{} for _ in range(count)]
    for p, q, much in zip(piece[a], piece[b], long):
        if p != q and dull[p] == dull[q]:
            beside[p][q] = beside[p].get(q, 0) + much
            beside[q][p] = beside[q].get(p, 0) + much
    into, small = np.arange(count), SCRAP * area.sum()
    queue = [(area[i], i) for i in range(count) if area[i] < small]
    heapq.heapify(queue)
    while queue:
        size, p = heapq.heappop(queue)
        if into[p] != p or size != area[p]:
            continue
        # Not one that faces well away, which would fold over in the layout.
        fit = [(much, q) for q, much in beside[p].items() if unit(faced[p]) @ unit(faced[q]) > 0.1]
        if not fit:
            continue
        q = max(fit)[1]
        into[p] = q
        area[q] += area[p]
        faced[q] += faced[p]
        for other, much in beside[p].items():
            del beside[other][p]
            if other != q:
                beside[q][other] = beside[q].get(other, 0) + much
                beside[other][q] = beside[other].get(q, 0) + much
        beside[p] = {}
        if area[q] < small:
            heapq.heappush(queue, (area[q], q))
    while (into[into] != into).any():
        into = into[into]
    return np.unique(into[piece], return_inverse=True)[1].reshape(-1), kind, (a, b)


def stretch(at, uv):
    """How long a unit on each triangle comes out in the layout, at most and at least."""
    e, f = at[:, 1] - at[:, 0], at[:, 2] - at[:, 0]
    long = np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
    x = (f * e).sum(1)[:, None] / long
    y = np.sqrt(np.maximum((f * f).sum(1)[:, None] - x * x, 1e-12))
    u = (uv[:, 1] - uv[:, 0]) / long
    v = (uv[:, 2] - uv[:, 0] - u * x) / y
    return np.linalg.svd(np.stack([u, v], -1), compute_uv=False).T


def straight_on(at):
    """Triangles as seen from the way they face on the whole."""
    ahead = unit(np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0]).sum(0))
    across = unit(np.cross(ahead, np.eye(3)[np.abs(ahead).argmin()]))
    return np.stack([at @ across, at @ np.cross(ahead, across)], -1)


def covers(tri):
    """The texels a triangle covers."""
    low = np.floor(tri.min(0)).astype(int)
    which, _ = texels((tri - low)[None], int(np.ptp(tri, axis=0).max()) + 3, 1)
    y, x = np.nonzero(which == 0)
    return y + low[1], x + low[0]


def unfold(points, faces, normals, plain):
    """The triangles' corners in a layout where no piece lies over itself, each piece at its true
    size but for the plain ones, and the pieces' numbers."""
    piece, kind, (a, b) = pieces(points, faces, plain)
    uv = blender('unfold', points=points, faces=faces, normals=normals, piece=piece)['uv']
    at = points[faces]
    # What came out squeezed, stretched or turned over is laid out straight on instead.
    d, e = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    turned = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
    turned = turned * np.sign(np.bincount(piece, turned))[piece] < 0
    most, least = stretch(at, uv)
    bad = turned | (least < SQUEEZED) | (most > 1 / SQUEEZED)
    join = bad[a] & bad[b] & (kind[a] == kind[b])
    _, loose = connected_components(coo_matrix((np.ones(join.sum()), (a[join], b[join])), (len(faces),) * 2), False)
    fresh = piece.max() + 1
    for k in np.unique(loose[bad]):
        mine = np.flatnonzero(bad & (loose == k))
        uv[mine], piece[mine] = straight_on(at[mine]), fresh
        fresh += 1
    # A piece that lies over itself is grown again a triangle at a time from its biggest, leaving
    # out what would cover it, and then the same with what was left out.
    beside = [[] for _ in faces]
    for p, q in zip(a.tolist(), b.tolist()):
        beside[p].append(q)
        beside[q].append(p)
    area = np.linalg.norm(np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0]), axis=1)
    cut = 0
    for k in range(fresh):
        mine = np.flatnonzero(piece == k)
        if not len(mine):
            continue
        spot = uv[mine] * USUAL
        spot = spot - spot.reshape(-1, 2).min(0) + 1
        there = dict(zip(mine.tolist(), (covers(t) for t in spot)))
        size = int(spot.max()) + 4
        hits = np.zeros((size, size), np.int32)
        for y, x in there.values():
            hits[y, x] += 1
        if (hits > 1).sum() <= FOLD:
            continue
        left, first = set(mine.tolist()), True
        while left:
            taken = np.zeros((size, size), bool)
            queue = [max(left, key=lambda f: area[f])]
            seen = set(queue)
            while queue:
                f = queue.pop(0)
                y, x = there[f]
                if taken[y, x].any():
                    continue
                taken[y, x] = True
                left.discard(f)
                piece[f] = k if first else fresh
                for g in beside[f]:
                    if g in left and g not in seen:
                        seen.add(g)
                        queue.append(g)
            if not first:
                fresh += 1
                cut += 1
            first = False
    piece = np.unique(piece, return_inverse=True)[1].reshape(-1)
    uv = uv * np.where(plain, PLAIN, 1)[:, None, None]
    print(f'layout: {piece.max() + 1} pieces, {bad.sum()} triangles laid straight on, {cut} pieces cut off where they lay over others')
    return uv, piece


def layout(points, faces, normals, plain):
    """The corners' places in the new texture, normals and tangents."""
    uv, piece = unfold(points, faces, normals, plain)
    # Each in a place of its own, so that Blender sees them apart.
    wide = np.ceil(np.ptp(uv.reshape(-1, 2), axis=0).max()) + 1
    for k in range(piece.max() + 1):
        mine = piece == k
        uv[mine] += wide * np.array([k % 30, k // 30]) - uv[mine].reshape(-1, 2).min(0)
    laid = blender('pack', points=points, faces=faces, normals=normals, uv=uv)
    # Where the skin folds back on itself a corner's normal can come to nothing: its triangle's then.
    at = points[faces]
    face = np.repeat(unit(np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0])), 3, 0)
    n, t = laid['normals'], laid['tangents']
    n = unit(np.where(np.linalg.norm(n, axis=1)[:, None] > 0.9, n, face))
    along = t[:, :3] - n * (n * t[:, :3]).sum(1)[:, None]
    other = np.cross(n, np.eye(3)[np.abs(n).argmin(1)])
    along = unit(np.where(np.linalg.norm(along, axis=1)[:, None] > 0.1, along, other))
    return {'uv': laid['uv'], 'normals': n, 'tangents': np.c_[along, np.where(t[:, 3] < 0, -1.0, 1.0)]}


def body(gltf, blob):
    """The light body's corners and its two textures."""
    full = whole_body(gltf, blob)
    old = np.asarray(Image.open(io.BytesIO(view(gltf, blob, gltf['images'][0]['bufferView']))).convert('RGBA')).astype(np.float32)
    look_up = seeker(full)
    light = blender('collapse', tris=full[0])
    points, faces = light['points'], light['faces']
    face = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    smooth = np.zeros_like(points)
    for k in range(3):
        np.add.at(smooth, faces[:, k], face)
    smooth = unit(smooth)
    _, n, off = look_up(points, smooth)
    n = np.where(((n * smooth).sum(1) > 0.5)[:, None], n, smooth)
    # Plain: dark in the old texture at the middle and toward each corner.
    dark = np.ones(len(faces), bool)
    for w in ([1 / 3] * 3, [.8, .1, .1], [.1, .8, .1], [.1, .1, .8]):
        uv, _, _ = look_up((points[faces] * np.array(w)[:, None]).sum(1), unit(face))
        c = sample(old, uv)
        dark &= (c[:, :3].max(1) < 45) & (c[:, 3] < 20)
    # Only the big ones are out of sight; a small one is a black part of the trim.
    ends = np.concatenate([faces[dark][:, [0, 1]], faces[dark][:, [1, 2]]])
    _, part = connected_components(coo_matrix((np.ones(len(ends)), (ends[:, 0], ends[:, 1])), (len(points),) * 2), False)
    part = part[faces[:, 0]]
    size = np.bincount(part, np.linalg.norm(face, axis=1) / 2 * dark)
    dark &= size[part] > HIDDEN
    laid = layout(points, faces, n, dark)
    p, uv = points[faces].reshape(-1, 3), laid['uv']
    which, weight = rims(uv.reshape(-1, 3, 2), *texels(uv.reshape(-1, 3, 2), TEXTURE))
    on = which >= 0
    w, k = weight[on][..., None], which[on]
    mix = lambda a: (w * a.reshape(len(faces), 3, -1)[k]).sum(1)
    at, nn = mix(p), mix(laid['normals'])
    # Four looks within each texel, as the old texture is finer.
    step_u, step_v = steps(p.reshape(-1, 3, 3), uv.reshape(-1, 3, 2))
    color, bent = np.zeros((on.sum(), 4)), np.zeros((on.sum(), 3))
    for a, b in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)):
        there, m, far = look_up(at + (a * step_u[k] + b * step_v[k]) / TEXTURE, unit(nn))
        color += sample(old, there) / 4
        bent += m / 4
    t = mix(laid['tangents'][:, :3])
    s = mix(laid['tangents'][:, 3:])
    b = s * np.cross(nn, t)
    frame = np.stack([t, b, nn], -1)
    local = unit(np.linalg.solve(frame, unit(bent)[..., None])[..., 0])
    local = np.where(local[:, 2:] > 0.1, local, [0, 0, 1])
    paint, normal = np.zeros((TEXTURE, TEXTURE, 4)), np.zeros((TEXTURE, TEXTURE, 3))
    paint[on], normal[on] = color, local * 127.5 + 127.5
    print(f'body: {len(faces)} triangles, {dark.sum()} plain, {on.mean():.0%} of the texture used, painted from {np.percentile(far * UNIT * 1000, 99):.2f} mm off at most but for 1%')
    images = [Image.fromarray(np.clip(np.rint(spread(a, on)), 0, 255).astype(np.uint8)) for a in (paint, normal)]
    return (p, laid['normals'], uv, laid['tangents']), images


def steps(p, uv):
    """How far a point moves along each triangle as it goes across the texture, and down it."""
    d, e = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
    det = np.where(np.abs(det) < 1e-14, np.inf, det)[:, None]
    a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    return (a * e[:, 1:] - b * d[:, 1:]) / det, (b * d[:, :1] - a * e[:, :1]) / det


def inside(tris, nrm, depth):
    """The part of the triangles where depth, given at their corners, is over 0."""
    out, normals = [], []
    for p, n, d in zip(tris, nrm, depth):
        ring = []
        for i in range(3):
            j = (i + 1) % 3
            if d[i] > 0:
                ring.append((p[i], n[i]))
            if (d[i] > 0) != (d[j] > 0):
                t = d[i] / (d[i] - d[j])
                ring.append((p[i] + t * (p[j] - p[i]), n[i] + t * (n[j] - n[i])))
        for k in range(1, len(ring) - 1):
            out.append([ring[0][0], ring[k][0], ring[k + 1][0]])
            normals.append([ring[0][1], ring[k][1], ring[k + 1][1]])
    return np.array(out), unit(np.array(normals))


def signals(gltf, blob):
    """The turn signals, cut from the full body to the outlines of its lamps: [(node, triangles, normals)]."""
    tris, nrm, uv = whole_body(gltf, blob)
    old = np.asarray(Image.open(io.BytesIO(view(gltf, blob, gltf['images'][0]['bufferView']))).convert('RGBA')).astype(np.float32)
    mid, facing = tris.mean(1), unit(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]))
    out = []
    for name, (low, high) in LENSES.items():
        mine = (mid[:, 2] > 105) & (facing[:, 2] > 0.5) & (mid[:, :2] > np.array(low) - 1).all(1) & (mid[:, :2] < np.array(high) + 1).all(1)
        p = tris[mine]
        depth = np.minimum(p[..., :2] - low, high - p[..., :2]).min(-1)
        out.append((name, *inside(p, nrm[mine], depth)))
    for name, middle in BACKUPS.items():
        mine = (mid[:, 2] < -92) & (np.abs(mid[:, 0] - middle[0]) < 6) & (mid[:, 1] > 27) & (mid[:, 1] < 37)
        p = tris[mine]
        spots, index = np.unique(p.reshape(-1, 3).round(4), axis=0, return_inverse=True)
        index = index.reshape(-1, 3)
        color = np.zeros((len(spots), 4))
        color[index.reshape(-1)] = sample(old, uv[mine].reshape(-1, 2))
        # Red, or the dark line drawn across the red.
        away = np.linalg.norm(spots[:, :2] - middle, axis=1)
        red = color[:, 0] - color[:, 1:3].max(1) > 70
        line = (color[:, :3].max(1) < 90) & (away > RING) & (away < 4.0) & (spots[:, 1] > 32.2)
        depth = np.where(red | line, 1.0, -1.0)
        ends = np.concatenate([index[:, [0, 1]], index[:, [1, 2]], index[:, [2, 0]]])
        near = coo_matrix((np.ones(len(ends) * 2), (np.r_[ends[:, 0], ends[:, 1]], np.r_[ends[:, 1], ends[:, 0]])), (len(spots),) * 2).tocsr()
        for _ in range(6):                  # an even outline
            depth = (depth + near @ depth / np.maximum(near @ np.ones(len(spots)), 1)) / 2
        depth = np.minimum(depth, away - RING)
        cut, n = inside(p, nrm[mine], depth[index])
        # The biggest piece: not the specks.
        _, whose = np.unique(cut.reshape(-1, 3).round(4), axis=0, return_inverse=True)
        whose = whose.reshape(-1, 3)
        ends = np.concatenate([whose[:, [0, 1]], whose[:, [1, 2]]])
        _, part = connected_components(coo_matrix((np.ones(len(ends)), (ends[:, 0], ends[:, 1])), (whose.max() + 1,) * 2), False)
        part = part[whose[:, 0]]
        big = part == np.bincount(part, np.linalg.norm(np.cross(cut[:, 1] - cut[:, 0], cut[:, 2] - cut[:, 0]), axis=1)).argmax()
        out.append((name, cut[big], n[big]))
    return [(name, p + n * PROUD, n) for name, p, n in out]


def others(gltf, blob):
    """The rest, lighter: {node: corners}."""
    import syrena_light
    jobs = [(p * UNIT, n, SIGNAL) for _, p, n in signals(gltf, blob)]
    homes = [(name, np.zeros(2)) for name in (*LENSES, *BACKUPS)]
    for name in [n['name'] for n in gltf['nodes'] if n.get('name', '').startswith(tuple(ALLOWED))]:
        allowed = next(v for k, v in ALLOWED.items() if name.startswith(k))
        tris, nrm, uv = corners(gltf, blob, name)
        spots, which = np.unique(uv[:, 0].round(4), axis=0, return_inverse=True)
        for i, spot in enumerate(spots):
            mine = which.reshape(-1) == i
            jobs.append((tris[mine] * UNIT, nrm[mine], allowed))
            homes.append((name, spot))
    out = {}
    for (name, spot), (tris, nrm) in zip(homes, syrena_light.lighten(jobs, 1e-3)):
        out.setdefault(name, []).append((tris.reshape(-1, 3) / UNIT, nrm.reshape(-1, 3), np.tile(spot, (len(tris) * 3, 1))))
    return {k: tuple(np.concatenate(a) for a in zip(*v)) for k, v in out.items()}


def write(path, gltf, blob, meshes, images):
    """The same GLB with these meshes and images in place of its own."""
    out, views, accs = bytearray(), [], []

    def put(data, **more):
        while len(out) % 4:
            out.append(0)
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data), **more})
        out.extend(data)
        return len(views) - 1

    def add(a, kind, target):
        a = np.asarray(a, '<f4') if kind != 'SCALAR' else np.asarray(a, '<u4' if a.max() > 65534 else '<u2')
        acc = {'bufferView': put(a.tobytes(), target=target), 'componentType': {'f': 5126}.get(a.dtype.kind, 5125 if a.itemsize == 4 else 5123), 'count': len(a), 'type': kind}
        if kind == 'VEC3':
            acc.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(acc)
        return len(accs) - 1

    for node in gltf['nodes']:
        if 'mesh' not in node:
            continue
        for prim in gltf['meshes'][node['mesh']]['primitives']:
            if node['name'] not in meshes:
                for key, i in list(prim['attributes'].items()):
                    prim['attributes'][key] = add(accessor(gltf, blob, i), 'VEC2' if key == 'TEXCOORD_0' else 'VEC3', 34962)
                prim['indices'] = add(accessor(gltf, blob, prim['indices']).reshape(-1), 'SCALAR', 34963)
                continue
            kinds = (('POSITION', 'VEC3'), ('NORMAL', 'VEC3'), ('TEXCOORD_0', 'VEC2'), ('TANGENT', 'VEC4'))[:len(meshes[node['name']])]
            rows, index = np.unique(np.concatenate([np.round(a, 5) for a in meshes[node['name']]], 1).astype(np.float32), axis=0, return_inverse=True)
            index = index.reshape(-1, 3)
            index = index[(index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 0] != index[:, 2])]
            at, prim['attributes'] = 0, {}
            for key, kind in kinds:
                wide = int(kind[-1])
                prim['attributes'][key] = add(rows[:, at:at + wide], kind, 34962)
                at += wide
            prim['indices'] = add(index.reshape(-1), 'SCALAR', 34963)
    for i, image in enumerate(gltf['images']):
        data = view(gltf, blob, image['bufferView'])
        image['bufferView'] = put(images[0] if i == 0 else data)
    gltf['images'].append({'name': 'body_normal', 'mimeType': 'image/png', 'bufferView': put(images[1])})
    gltf['textures'].append({**gltf['textures'][0], 'source': len(gltf['images']) - 1})
    gltf['textures'][-1].pop('name', None)
    shell = gltf['meshes'][next(n['mesh'] for n in gltf['nodes'] if n.get('name') == 'vette-1956')]
    gltf['materials'][shell['primitives'][0]['material']]['normalTexture'] = {'index': len(gltf['textures']) - 1}
    for material in gltf['materials']:
        if material['name'].startswith('indicator'):
            material['alphaMode'] = 'BLEND'
            material['pbrMetallicRoughness']['baseColorFactor'][3] = 0.0
            material.pop('emissiveFactor', None)
    while len(out) % 4:
        out.append(0)
    gltf.update(bufferViews=views, accessors=accs, buffers=[{'byteLength': len(out)}])
    head = json.dumps(gltf, separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(out)) + struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(out), 0x004E4942) + out)
    return sum(accs[p['indices']]['count'] // 3 for m in gltf['meshes'] for p in m['primitives'])


def main(src, dst):
    gltf, blob = read_glb(src)
    with ThreadPoolExecutor() as pool:
        rest = pool.submit(others, gltf, blob)
        shell, images = body(gltf, blob)
        meshes = {**rest.result(), 'vette-1956': shell}
    packed = []
    for image in images:
        f = io.BytesIO()
        image.save(f, 'PNG', optimize=True)
        packed.append(f.getvalue())
    for name, m in meshes.items():
        print(f'{name}: {len(m[0]) // 3}')
    print(dst, write(dst, gltf, blob, meshes, packed), 'triangles')


if __name__ == '__main__':
    if '--' in sys.argv:
        inside_blender(*sys.argv[sys.argv.index('--') + 1:])
    elif len(sys.argv) == 3:
        sys.path.insert(0, HERE)
        main(*sys.argv[1:])
    else:
        sys.exit(__doc__)
