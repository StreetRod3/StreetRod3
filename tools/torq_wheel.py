#!/usr/bin/env python3
"""A chrome Torq Thrust wheel, 15x7, as cast: five spokes that start as a ridge at the cap and
swell to a half round where they run into the barrel, with the lug pads low between them.

    python3 tools/torq_wheel.py                 # the full mesh, the light one and the design
    python3 tools/torq_wheel.py --light DIR     # the light one in another folder

The full one has the real wheel's hollow spokes. The game's has flat backs, which are hardly seen and take fewer triangles.

The spokes, hub and the barrel they meet are one smooth solid, worked out as distances to its
parts blended into each other (spider()), then meshed in a tenth of the wheel and turned round.
Each corner sits on the true surface and is shaded by its true slope, so chrome reflects as it
should in the light mesh too. The rim, cap, nuts and valve are turned shapes.

Everything is in inches: the axle along z, out toward +z, the hub's mounting face on z = 0, a
spoke along +x. Widths are traced from a square-on photo of the real 15x7 wheel, depths from an
angled one (reference/parts/wheel-torq/notes.md). The rim outside is make_wheels.py's, which the
game's tire is drawn for.

Writes resources/wheels/wheel-torq-15x7.sc and reference/parts/wheels/full/wheel-torq-15x7.glb, and
the light one to assets/parts.
"""
import argparse
import functools
import heapq
import math
import os
import shutil
import sys

import numpy as np
import shapely

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import bias_tire  # noqa: E402
import make_wheels as mw  # noqa: E402
import starliner_wheel_light as sl  # noqa: E402
import valve_gear  # noqa: E402

STEM = "wheel-torq-15x7"
SPOKES = 5
WEDGE = math.pi / SPOKES                # half a spoke's share, which mirrors into the rest

# The rim, from make_wheels.py: 7 inches between the flanges, 4 of backspacing.
OUT, IN = 4.1, -4.0                     # the flanges' faces
TIP, SEAT = 8.2, 7.5                    # flange tip and bead seat radius

RING_R, RING_Z = 6.18, 2.74             # the machined ring's inner edge
BAND_R, BAND_Z = 6.60, 0.70             # the flat cast band behind the spokes, its outer edge
BOLTS, HOLE = 4.75 / 2, 0.34            # bolt circle and hole radius
PAD = 1.10                              # the lug pads' face
NUT_END = 0.45                          # how far in the nuts' shanks end, in the holes
BORE, BOSS = 1.45, 1.68                 # center bore and the boss round it, under the cap
NUT_ANGLE = 36.0

# Along a spoke, by radius. Across, it is an arch: a ridge down the middle that falls away to the sides, peaked at
# the hub and fully round at the barrel, where its end is measured off two spokes of the angled photo.
WIDE = [(1.4, 0.44), (2.2, 0.70), (3.0, 0.99), (3.5, 1.09), (4.0, 1.135), (4.5, 1.165), (5.0, 1.23), (5.5, 1.38), (6.0, 1.64), (6.4, 1.84)]
CROWN = [(1.4, 2.12), (2.2, 2.10), (3.0, 2.08), (4.0, 2.08), (5.0, 2.11), (6.0, 2.18), (6.4, 2.20)]
SPRING = [(1.4, 0.70), (3.0, 0.70), (4.0, 0.74), (5.0, 0.80), (6.4, 0.86)]       # where the sides turn in
ARCH = [(1.4, 1.35), (2.2, 1.40), (3.0, 1.50), (4.0, 1.72), (5.0, 1.95), (6.4, 2.10)]       # 2 is an ellipse, 1 a gable
BACK = [(1.4, -0.3), (3.1, -0.12), (3.45, 0.02), (3.8, 0.13), (4.6, 0.34), (6.0, 0.67), (6.4, 0.70)]
BARREL = [(0.0, 6.06), (0.7, 6.06), (1.6, 6.09), (2.3, 6.14), (2.74, 6.18), (3.2, 6.23)]
# The hollow in a spoke's back: half its width, its roof, and how far the roof comes down at the sides.
HOLLOW_W = [(1.9, 0.27), (2.4, 0.38), (3.0, 0.58), (3.5, 0.74), (4.5, 0.84), (5.5, 1.02), (6.2, 1.20)]
HOLLOW_TOP = [(1.9, 0.40), (2.4, 0.78), (3.0, 1.18), (4.0, 1.56), (5.0, 1.72), (6.2, 1.84)]
HOLLOW_DROP = [(1.9, 0.10), (3.0, 0.55), (4.0, 0.78), (6.2, 1.00)]


def smooth(table):
    from scipy.interpolate import PchipInterpolator
    x, y = np.array(table, float).T
    f = PchipInterpolator(x, y)
    return lambda v: f(np.clip(v, x[0], x[-1]))


wide, crown, spring, arch, back, barrel = (smooth(t) for t in (WIDE, CROWN, SPRING, ARCH, BACK, BARREL))
hollow_w, hollow_top, hollow_drop = smooth(HOLLOW_W), smooth(HOLLOW_TOP), smooth(HOLLOW_DROP)


def both(a, b, k):
    """a and b joined, with a fillet of about k between them."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h ** 3 * k / 6


def cut(a, b, k):
    """b taken out of a, its edges rounded by k."""
    return -both(-a, b, k)


def box(x, y, r):
    """Distance into a corner made by two sides, rounded by r."""
    return np.minimum(np.maximum(x, y) + r, 0) + np.hypot(np.maximum(x + r, 0), np.maximum(y + r, 0)) - r


def spoke(x, y, z):
    a, b, e = wide(x), crown(x) - spring(x), arch(x)
    u = (np.sqrt(y * y + 0.0144) - 0.12 * np.exp(-(y / 0.5) ** 2)) / a      # the ridge rounded over
    v = np.maximum(z - spring(x), 0) / b
    k = (u ** e + v ** e + 1e-9) ** (1 / e)
    steep = np.hypot((u / k) ** (e - 1) / a, (v / k) ** (e - 1) / b)
    return cut((k - 1) / np.maximum(steep, 0.3), z - back(x), 0.36)


def hollow(x, y, z):
    w = hollow_w(x)
    roof = hollow_top(x) - hollow_drop(x) * (np.sqrt((y / w) ** 2 + 0.03) - 0.173)
    side = box(np.abs(y) - w, 1.90 - x, 0.26)
    return box(side, (z - roof) * 0.8, 0.14)


def spider(p, hollowed=True):
    """Below zero inside the casting. hollowed: with the hollows in the spokes' backs."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    r = np.hypot(x, y)
    d = box(r - 3.37, z - PAD, 0.14)
    boss = box(r - BOSS, z - 2.10, 0.05)
    arms = None
    for k in (-1, 0, 1):
        c, s = math.cos(2 * WEDGE * k), math.sin(2 * WEDGE * k)
        along = x * c + y * s
        arm = spoke(along, y * c - x * s, z) + np.maximum(1.2 - along, 0) + 3 * np.maximum(along - 5.85, 0) ** 2
        arms = arm if arms is None else both(arms, arm, 0.3)
    d = both(d, arms, 0.38)
    d = both(d, boss, 0.22)
    d = both(d, box(barrel(z) - r, BAND_Z - z, 0.10), 0.42)
    d = cut(d, r - BORE, 0.05)
    if hollowed:
        for k in (-1, 0, 1):
            c, s = math.cos(2 * WEDGE * k), math.sin(2 * WEDGE * k)
            d = cut(d, np.maximum(hollow(x * c + y * s, y * c - x * s, z), r - 6.02), 0.10)
        d = cut(d, np.maximum(r - 1.60, z - 0.10), 0.03)
    return d


def slope(solid, p, h=1e-4):
    g = np.stack([solid(p + e) - solid(p - e) for e in np.eye(3) * h], -1) / (2 * h)
    return g


def settle(solid, p, held):
    """Corners moved onto the surface; held has each one's planes it may not leave, as up to two normals."""
    for _ in range(12):
        g = slope(solid, p)
        for n in held:
            g = g - (g * n).sum(-1, keepdims=True) * n
        p = p - g * (solid(p) / np.maximum((g * g).sum(-1), 1e-3))[:, None] * 0.9
    return p


def surface(solid, dr, da, dz):
    """The casting's skin in half a spoke's share, by marching tetrahedra on a grid of radius, angle and height."""
    r = np.linspace(1.40, BAND_R, round((BAND_R - 1.40) / dr) + 1)
    a = np.linspace(0, WEDGE, round(math.degrees(WEDGE) / da) + 1)
    z = np.linspace(0, RING_Z, round(RING_Z / dz) + 1)
    R, A, Z = np.meshgrid(r, a, z, indexing="ij")
    grid = np.stack([R, A, Z], -1).reshape(-1, 3)
    place = lambda g: sl.place(g[:, 0], g[:, 1], g[:, 2])
    v = solid(place(grid))
    v[v == 0] = 1e-9
    n = np.array([len(r), len(a), len(z)])
    step = np.array([n[1] * n[2], n[2], 1])
    at = (np.indices(n - 1).reshape(3, -1).T @ step)
    tets = []
    for i, j, k in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
        o = np.cumsum([0, step[i], step[j], step[k]])
        tets.append(at[:, None] + o)
    t = np.concatenate(tets)
    inside = v[t] < 0
    t = t[inside.any(1) & ~inside.all(1)]
    inside = v[t] < 0
    edges = []
    for code in range(1, 15):
        want = np.array([(code >> b) & 1 for b in range(4)], bool)
        rows = t[(inside == want).all(1)]
        i, o = np.where(want)[0], np.where(~want)[0]
        if len(i) == 2:
            q = [(i[0], o[0]), (i[0], o[1]), (i[1], o[1]), (i[1], o[0])]
            faces = [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        else:
            one, rest = (i[0], o) if len(i) == 1 else (o[0], i)
            faces = [tuple((one, x) for x in rest)]
        for f in faces:
            edges.append(np.stack([np.sort(rows[:, list(e)], 1) for e in f], 1))
    edges = np.concatenate(edges)
    key = edges[..., 0] * len(v) + edges[..., 1]
    unique, index = np.unique(key, return_inverse=True)
    i, k = unique // len(v), unique % len(v)
    # Kept off the grid's own corners, where triangles would have no size; settle() puts them right.
    f = np.clip(v[i] / (v[i] - v[k]), 0.15, 0.85)[:, None]
    g = grid[i] + f * (grid[k] - grid[i])
    return place(g), index.reshape(-1, 3)


def planes(p):
    """The sides of the wedge each corner lies on, as settle() takes them."""
    zero = np.zeros_like(p)
    turn = np.arctan2(p[:, 1], p[:, 0])
    side, level = zero.copy(), zero.copy()
    side[np.abs(turn) < 1e-5] = [0, 1, 0]
    side[np.abs(turn - WEDGE) < 1e-5] = [-math.sin(WEDGE), math.cos(WEDGE), 0]
    level[(np.abs(p[:, 2]) < 1e-5) | (np.abs(p[:, 2] - RING_Z) < 1e-5)] = [0, 0, 1]
    out = np.abs(np.hypot(p[:, 0], p[:, 1]) - BAND_R) < 1e-5
    level[out] = np.c_[np.cos(turn), np.sin(turn), 0 * turn][out]
    return [side, level]


LEAN = 0.16                     # inches a whole unit of shading counts for, when thinning


def thinned(p, n, tri, want, longest):
    """Fewer triangles, by letting corners go where neither the surface nor its shading is missed (Garland and
    Heckbert's quadrics over place and slope together). The corners left stay where they were, on the surface."""
    # Turned to face as they are shaded, so that one turned over shows.
    face = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    tri = np.where(((face * n[tri].sum(1)).sum(1) < 0)[:, None], tri[:, ::-1], tri)
    q = np.c_[p, n * LEAN]
    a, b, c = (q[tri[:, k]] for k in range(3))
    e1 = b - a
    e1 /= np.linalg.norm(e1, axis=1)[:, None]
    e2 = c - a - ((c - a) * e1).sum(1)[:, None] * e1
    e2 /= np.linalg.norm(e2, axis=1)[:, None]
    area = np.linalg.norm(np.cross(b[:, :3] - a[:, :3], c[:, :3] - a[:, :3]), axis=1) / 2
    pa, pb = (a * e1).sum(1), (a * e2).sum(1)
    A = np.eye(6) - e1[:, :, None] * e1[:, None] - e2[:, :, None] * e2[:, None]
    B = pa[:, None] * e1 + pb[:, None] * e2 - a
    C = (a * a).sum(1) - pa ** 2 - pb ** 2
    Q = np.zeros((len(p), 7, 7))
    each = np.zeros((len(tri), 7, 7))
    each[:, :6, :6], each[:, :6, 6], each[:, 6, :6], each[:, 6, 6] = A, B, B, C
    for k in range(3):
        np.add.at(Q, tri[:, k], each * area[:, None, None])
    q = np.c_[q, np.ones(len(q))]
    side, level = planes(p)
    marks = [(1 if s.any() else 0) | (2 if h.any() else 0) for s, h in zip(side, level)]
    turn = np.arctan2(p[:, 1], p[:, 0])
    rim = np.hypot(p[:, 0], p[:, 1]) > 5
    near = [set() for _ in p]
    for t, x in enumerate(tri.tolist()):
        for v in x:
            near[v].add(t)
    tris = tri.tolist()
    around = lambda v: {w for t in near[v] for w in tris[t]} - {v}

    def cost(u, v):
        """Of u going to v, or None where it may not."""
        m = marks[u]
        if m and (m == 3 or marks[v] & m != m or len(near[u] & near[v]) != 1):
            return None
        if m == 2 and any(abs(turn[w] - turn[v]) > longest * (1 if rim[v] else 2.5) for w in around(u) if marks[w] & 2 and len(near[u] & near[w]) == 1):
            return None
        return float(q[v] @ (Q[u] + Q[v]) @ q[v])

    def folds(u, v):
        if len(around(u) & around(v)) != len(near[u] & near[v]):
            return True
        for t in near[u] - near[v]:
            x = [v if w == u else w for w in tris[t]]
            a, b, c = p[x[0]], p[x[1]], p[x[2]]
            d, e = b - a, c - a
            f = np.array([d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]])
            size = math.sqrt(f @ f)
            long = max(d @ d, e @ e, (c - b) @ (c - b))
            if size < 0.02 * long or min(f @ n[w] for w in x) < 0.35 * size:
                return True
        return False
    heap, stamp = [], [0] * len(p)

    def push(u):
        best = min(((k, v) for v in around(u) for k in [cost(u, v)] if k is not None), default=None)
        if best:
            heapq.heappush(heap, (best[0], u, best[1], stamp[u]))
    for u in range(len(p)):
        push(u)
    left = len(tris)
    while left > want and heap:
        _, u, v, when = heapq.heappop(heap)
        if when != stamp[u] or not near[u]:
            continue
        if folds(u, v):
            others = sorted((k, w) for w in around(u) - {v} for k in [cost(u, w)] if k is not None)
            v = next((w for _, w in others if not folds(u, w)), None)
            if v is None:
                continue
        ring = around(u)
        for t in list(near[u]):
            if v in tris[t]:
                for w in tris[t]:
                    near[w].discard(t)
                left -= 1
            else:
                tris[t] = [v if w == u else w for w in tris[t]]
                near[v].add(t)
        near[u] = set()
        Q[v] += Q[u]
        for w in ring:
            stamp[w] += 1
            push(w)
    alive = sorted({t for x in near for t in x})
    return np.array([tris[t] for t in alive])


def casting(want, fine):
    """The whole casting as loose triangles and normals, and the angles of its corners round the ring and the back."""
    solid = functools.partial(spider, hollowed=fine)
    p, tri = surface(solid, *((0.05, 1.0, 0.05) if fine else (0.075, 1.5, 0.075)))
    p = settle(solid, p, planes(p))
    n = slope(solid, p)
    side, _ = planes(p)
    n -= (n * side).sum(1)[:, None] * side
    n /= np.linalg.norm(n, axis=1)[:, None]
    tri = thinned(p, n, tri, want, math.radians(2.1 if fine else 6.1))
    used = np.unique(tri)
    p, n, tri = p[used], n[used], np.searchsorted(used, tri)
    t, q = p[tri], n[tri]
    flip = np.array([1, -1, 1])
    t, q = np.concatenate([t, t * flip]), np.concatenate([q, q * flip])
    rims = {}
    r = np.hypot(p[:, 0], p[:, 1])
    for name, on in (("ring", (np.abs(p[:, 2] - RING_Z) < 1e-5) & (r > 5)), ("band", np.abs(r - BAND_R) < 1e-5)):
        a = np.arctan2(p[on, 1], p[on, 0])
        a = np.concatenate([a, -a])
        rims[name] = np.unique(np.round(np.concatenate([a + 2 * WEDGE * k for k in range(SPOKES)]) % (2 * math.pi), 6))
        if rims[name][-1] > 2 * math.pi - 1e-4:
            rims[name] = rims[name][:-1]
    edge = np.sort(tri[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), 1)
    edge, count = np.unique(edge, axis=0, return_counts=True)
    edge = edge[(count == 1) & (np.abs(p[edge, 2]) < 1e-5).all(1)]
    turns, spun = [], []
    for k in range(SPOKES):
        c, s = math.cos(2 * WEDGE * k), math.sin(2 * WEDGE * k)
        m = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        spun.append(m)
        turns.append((t @ m, q @ m))
    lines = np.concatenate([q @ m for m in spun for q in (p[edge], p[edge] * flip)])[:, :, :2]
    hub, walls = face(lines, 40 if fine else 16)
    return [(np.concatenate([x for x, _ in turns]), np.concatenate([x for _, x in turns])), hub, walls], rims


def face(lines, sides):
    """The hub's machined back, flat inside those edges, with the lug holes through it, and the holes' walls."""
    loops = sorted(shapely.polygonize(shapely.linestrings(np.round(lines, 6))).geoms, key=lambda g: -shapely.hausdorff_distance(shapely.Point(0, 0), g))
    if len(loops) != 2:
        raise SystemExit(f"the hub's back has {len(loops)} edges, not its outline and the bore")
    b = np.arange(sides + 1) * 2 * math.pi / sides
    plate = shapely.Polygon(loops[0].exterior, [loops[1].exterior])
    tris, nrms = [], []
    for k in range(SPOKES):
        a = math.radians(NUT_ANGLE) + 2 * WEDGE * k
        at = np.array([BOLTS * math.cos(a), BOLTS * math.sin(a), 0])
        ring = at + HOLE * np.c_[np.cos(b), np.sin(b), 0 * b]
        ring[-1] = ring[0]
        plate = plate.difference(shapely.Polygon(ring[:, :2]))
        deep, n = ring + [0, 0, NUT_END + 0.02], -np.c_[np.cos(b), np.sin(b), 0 * b]
        tris += [np.stack([ring[:-1], ring[1:], deep[1:]], 1), np.stack([ring[:-1], deep[1:], deep[:-1]], 1)]
        nrms += [np.stack([n[:-1], n[1:], n[1:]], 1), np.stack([n[:-1], n[1:], n[:-1]], 1)]
    flat = np.array([g.exterior.coords[:3] for g in shapely.constrained_delaunay_triangles(plate).geoms])[:, :, :2]
    flat = np.dstack([flat, np.zeros(flat.shape[:2])])
    return (flat, np.broadcast_to([0.0, 0.0, -1.0], flat.shape)), (np.concatenate(tris), np.concatenate(nrms))


def outline(points, arc=12.0):
    """(radius, out) corners, each with how far it is rounded, as runs of (points, normals): a corner with no
    rounding is a sharp edge. The outside is on the left going along. arc is the degrees to a step."""
    q = np.array([c[:2] for c in points], float)
    round_by = [c[2] if len(c) > 2 else 0 for c in points]
    way = np.diff(q, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    left = np.c_[-way[:, 1], way[:, 0]]
    runs = [([q[0]], [left[0]])]
    for i in range(1, len(q) - 1):
        a, b, r = way[i - 1], way[i], round_by[i]
        turn = math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)
        if r == 0 or abs(turn) < 1e-3:
            runs[-1][0].append(q[i])
            runs[-1][1].append(left[i - 1])
            runs.append(([q[i]], [left[i]]))
            continue
        back = r * math.tan(abs(turn) / 2)
        start, sign = q[i] - a * back, 1 if turn > 0 else -1
        center = start + left[i - 1] * r * sign
        steps = max(1, math.ceil(abs(math.degrees(turn)) / (arc(*q[i]) if callable(arc) else arc)))
        for k in range(steps + 1):
            t = turn * k / steps
            n = left[i - 1] @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
            runs[-1][0].append(center - n * r * sign)
            runs[-1][1].append(n)
    runs[-1][0].append(q[-1])
    runs[-1][1].append(left[-1])
    return [(np.array(p), np.array(n)) for p, n in runs]


def turned(runs, sides, first=None, last=None):
    """An outline turned round the axle. sides is a number or a function of (radius, out); first and last are
    the angles of the rings it has to meet at its ends."""
    tris, nrms = [], []
    count = sides if callable(sides) else lambda r, z: sides
    for j, (p, n) in enumerate(runs):
        rings = []
        for i in range(len(p)):
            sides_here = count(*p[i])
            a = np.arange(sides_here) * 2 * math.pi / sides_here
            if j == 0 and i == 0 and first is not None:
                a = first
            if j == len(runs) - 1 and i == len(p) - 1 and last is not None:
                a = last
            rings.append((a, sl.place(p[i, 0], a, p[i, 1]), sl.place(n[i, 0], a, n[i, 1])))
        for a, b in zip(rings, rings[1:]):
            t, q = bias_tire.between(a, b)
            tris.append(t)
            nrms.append(q)
    return np.concatenate(tris), np.concatenate(nrms)


# Round the rim from the ring's inner edge: the ring, the wall up to the lip, the lip, the tire's side and
# the inside, back to the end of the cast barrel. The third number rounds the corner.
RIM = [(RING_R, RING_Z), (6.86, 2.88, 0.14), (7.30, 3.90, 0.12), (7.86, 3.97, 0.02), (7.91, 4.05, 0.03), (8.16, OUT, 0.06),
       (8.30, 3.99, 0.08), (TIP, 3.84, 0.05), (7.85, 3.70, 0.20), (SEAT, 3.52, 0.20), (SEAT, 2.55), (6.90, 1.95), (6.90, -0.05), (SEAT, -0.65),
       (SEAT, -3.42, 0.20), (7.85, -3.60, 0.20), (TIP, -3.74, 0.05), (8.30, -3.88, 0.08), (8.16, IN, 0.06), (7.80, -3.95, 0.15),
       (7.28, -3.66, 0.25), (7.28, -1.00, 0.20), (6.64, -0.38, 0.15), (BAND_R, BAND_Z)]
CAP = [(0.0, 3.64), (0.62, 3.64, 3.0), (1.16, 3.53, 0.18), (1.28, 2.36, 0.12), (1.74, 2.28, 0.07), (1.76, 2.04), (1.44, 2.04)]
CAP_INSIDE = [(1.18, 2.42), (1.07, 3.40, 0.1), (0.0, 3.50)]
NUT = [(0.0, 1.97), (0.15, 1.97, 0.2), (0.31, 1.84, 0.10), (0.335, 1.56)]
WASHER = [(0.335, 1.24), (0.49, 1.215, 0.03), (0.50, PAD - 0.01)]
VALVE = [(0.0, 1.02), (0.115, 1.02, 0.03), (0.115, 0.70), (0.085, 0.70), (0.085, 0.42), (0.16, 0.42, 0.03), (0.16, 0.24), (0.24, 0.20, 0.03), (0.24, -0.04)]


def hexagon(across, z0, z1):
    """A nut's six flats and their chamfered top."""
    r, a = across / 2 / math.cos(math.pi / 6), np.arange(6) * math.pi / 3
    tris, nrms = [], []
    for k in range(6):
        b, c = a[k], a[k] + math.pi / 3
        low = sl.place(np.array([r, r]), np.array([b, c]), z0)
        high = sl.place(np.array([r, r]), np.array([b, c]), z1)
        top = sl.place(np.array([0.335, 0.335]), np.array([b, c]), z1 + 0.05)
        out = np.array([math.cos(b + math.pi / 6), math.sin(b + math.pi / 6), 0])
        up = np.array([0, 0, 1]) * 0.95 + out * 0.3
        tris += [[low[0], low[1], high[1]], [low[0], high[1], high[0]], [high[0], high[1], top[1]], [high[0], top[1], top[0]]]
        nrms += [[out] * 3] * 2 + [[up / np.linalg.norm(up)] * 3] * 2
    return np.array(tris), np.array(nrms)


def threads(fine):
    """The dark of the nuts' own holes, seen from behind."""
    return [(t + at, n) for at in nut_places() for t, n in [turned(outline([(0.19, NUT_END + 0.004), (0.0, NUT_END + 0.004)]), 24 if fine else 10)]]


def nut_places():
    for k in range(SPOKES):
        a = math.radians(NUT_ANGLE) + 2 * WEDGE * k
        yield np.array([BOLTS * math.cos(a), BOLTS * math.sin(a), 0])


def nuts(fine):
    one = [turned(outline([(HOLE + 0.004, NUT_END), (0.19, NUT_END)]), 40 if fine else 16), turned(outline(NUT, 12 if fine else 30), 32 if fine else 12), turned(outline(WASHER, 30), 32 if fine else 16), hexagon(0.81, 1.20, 1.53)]
    t, n = (np.concatenate(x) for x in zip(*one))
    return [(t + at, n) for at in nut_places()]


def valve(fine):
    """Standing in from the barrel, midway between two spokes, just behind the ring."""
    t, n = turned(outline(VALVE, 15 if fine else 45), 24 if fine else 10)
    a = math.radians(NUT_ANGLE) + 4 * WEDGE
    m = np.array([[0, 0, 1], [-math.sin(a), math.cos(a), 0], [-math.cos(a), -math.sin(a), 0]])
    root = np.array([math.cos(a), math.sin(a), 0]) * (float(barrel(2.15)) + 0.0) + [0, 0, 2.15]
    return [(t @ np.array([m[0], m[1], m[2]]) + root, n @ np.array([m[0], m[1], m[2]]))]


def build(fine):
    """{name: (positions, normals, indices)} in inches."""
    body, rims = casting(6000 if fine else 680, fine)
    # The tire covers the rim's outside, so that is coarse in the light one.
    under = lambda r, z: z < 3.86 and (r > 7.4 or r > 6.85 - z)
    arc = 10 if fine else lambda r, z: 90 if under(r, z) else 40 if z < 0 else 30
    sides = 144 if fine else lambda r, z: 72 if z < -3.5 and r > 7.6 else 36 if under(r, z) else 48 if z < 0 else 72
    rim = turned(outline(RIM, arc), sides, rims["ring"], rims["band"])
    cap = turned(outline(CAP + (CAP_INSIDE if fine else [(0.0, 2.04)]), 6 if fine else 15), 96 if fine else lambda r, z: 40 if r > 0.9 else 20)
    return {"wheel": sl.join(*body, rim), "cap": sl.join(cap), "nuts": sl.join(*nuts(fine)), "threads": sl.join(*threads(fine)), "valve": sl.join(*valve(fine))}


def to_game(meshes):
    shift = np.array([-(OUT + IN) / 2, 0, 0])       # the game centers a wheel between its flanges
    parts = []
    for name, (p, n, i) in meshes.items():
        parts.append((f"{STEM}-{name}", (p @ mw.TO_GAME - shift) * 0.0254, n @ mw.TO_GAME, i, mw.BLACK_PAINT if name == "threads" else mw.CHROME))
    return parts


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--full", default=os.path.join(ROOT, "reference", "parts", "wheels", "full"), help="folder for the full mesh; 'none' skips it")
    ap.add_argument("--light", default=os.path.join(ROOT, "assets", "parts"), help="folder for the game's; 'none' skips it")
    ap.add_argument("--sc", default=os.path.join(ROOT, "resources", "wheels"), help="folder for the design; 'none' skips it")
    ap.add_argument("--solidcraft", default="solidcraft-cli")
    args = ap.parse_args()
    for folder, fine in ((args.full, True), (args.light, False)):
        if folder == "none":
            continue
        meshes = build(fine)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, STEM + ".glb")
        mw.write_glb(path, to_game(meshes))
        print(f"{path}: {sum(len(i) for _, _, i in meshes.values()) // 3} triangles", {k: len(i) // 3 for k, (_, _, i) in meshes.items()})
        if fine and args.sc != "none":
            path = os.path.join(args.sc, STEM + ".sc")
            valve_gear.write_design(shutil.which(args.solidcraft) or args.solidcraft, path, meshes)
            print(path)


if __name__ == "__main__":
    main()
