#!/usr/bin/env python3
"""Build the 1953 Studebaker Commander Starliner's body as a GLB.

    python3 tools/starliner_to_glb.py OUT.glb

Nothing here starts from a downloaded model. The outer surface is in tools/starliner_shape.py;
this cuts the windows, wheel arches, doors, hood, trunk lid and grille out of it and adds the
glass and the bright work, from the drawings, the factory parts catalog and the photos listed
in reference/cars/53-Studebaker/notes.md. Written in inches as those are, and turned into the
game's frame at the end: Y up from the ground, nose along +Z, driver's side +X, meters.

Parts are kept by name, 'node:material'; one without a node belongs to the body.
"""
import json
import math
import os
import struct
import sys

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import starliner_shape as shape  # noqa: E402
from challenger_interior import blob, grid_tris, prism, revolve, rounded_rect, tube  # noqa: E402
from starliner_shape import cut, edges, field, gradient, inside, line, smax  # noqa: E402

INCH = 0.0254
STEP = 0.6                      # the surface mesh's size
GAP = 0.08                      # half the gap round a panel
CREASE = 40.0

## name: (color, metallic, roughness, alpha)
MATERIALS = {
    'paint': ((0.50, 0.018, 0.012), 0.0, 0.16, 1.0),
    'roof': ((0.80, 0.74, 0.60), 0.0, 0.16, 1.0),
    'chrome': ((0.84, 0.84, 0.86), 1.0, 0.07, 1.0),
    'gold': ((0.83, 0.58, 0.20), 1.0, 0.18, 1.0),
    'dark': ((0.012, 0.012, 0.012), 0.0, 0.85, 1.0),
    'rubber': ((0.018, 0.018, 0.018), 0.0, 0.7, 1.0),
    'glass': ((0.80, 0.90, 0.88), 0.0, 0.03, 0.16),
    'lens': ((0.93, 0.95, 0.97), 0.0, 0.08, 0.35),
    'red': ((0.42, 0.006, 0.010), 0.0, 0.12, 1.0),
}

## Openings, drawn in the view named; y is up in all of them.
SCREEN = [(27.4, 40.7), (25.0, 52.6), (12, 53.7), (0, 54.0)]                    # front (x, y), right half mirrored
SCREEN_LOW = [(0, 42.3), (10, 42.2), (19, 41.7)]
WINDOW = [(18.0, 39.1), (12.8, 45.3), (7.0, 51.9), (0, 52.5), (-10, 52.3), (-20, 51.5), (-28, 50.5), (-33.5, 49.3),
          (-35.4, 47.2), (-34.4, 44.2), (-31.0, 39.0), (-10, 38.95), (6, 39.0)]  # side (z, y)
BACK_EDGE = line((0, -46.8), (10, -46.4), (16, -45.4), (21, -43.9), (24.5, -42.5), (27, -41.4), (28.5, -40.8), (30, -40.4))
BACK_SILL = line((0, 40.7), (10, 40.6), (18, 40.1), (23, 39.4), (26.5, 38.8), (28.5, 38.55), (30, 38.5))
BELT = 38.45
DOOR = [(25.3, 11.4), (25.3, 32.0), (24.7, 34.6), (23.2, 36.6), (20.6, 38.2), (17.5, 39.6), (17.5, 46), (-21.5, 46), (-21.5, 11.4)]
VENT = (33.3, 22.2, 4.3, 9.9)      # side: middle z, y, width, height
FUEL = (-89.9, 24.0, 7.6, 6.6)
GRILLE = [(33.0, 18.9), (33.7, 20.4), (33.0, 21.9), (27, 23.2), (19, 24.1), (8.2, 24.6), (6.4, 23.9), (3.9, 20.7), (3.9, 19.0), (5, 18.6), (20, 18.5)]
ROCKER = 10.2


def rounded(outline, r):
    """An outline with its corners, both ways, rounded to radius r."""
    p = Polygon(outline).buffer(-r, 24).buffer(2 * r, 24).buffer(-r, 24)
    return np.array(p.exterior.coords)[:-1]


def spline(points, n=60):
    return shape.dense(points, n)


def on(axis, side, a, b):
    """The car's surface met coming in along `axis` from its `side` end, at the other two
    coordinates a, b (in x, y, z order): points and normals."""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    lo, hi = [(0, 40), (5, 60), (-112, 98)][axis]
    s = np.linspace(hi, lo, 260) if side > 0 else np.linspace(lo, hi, 260)

    def at(t):
        c = [a, b]
        c.insert(axis, t)
        return np.stack(np.broadcast_arrays(*c), -1)
    f = field(*np.moveaxis(at(s.reshape(-1, *[1] * a.ndim)), -1, 0))
    k = np.argmax(f < 0, 0)
    u, w = s[np.maximum(k - 1, 0)], s[k]
    for _ in range(18):
        m = (u + w) / 2
        neg = field(*np.moveaxis(at(m), -1, 0)) < 0
        u, w = np.where(neg, u, m), np.where(neg, m, w)
    p = at((u + w) / 2)
    return p, gradient(p.reshape(-1, 3))[0].reshape(p.shape)


# --------------------------------------------------------------------------- shapes

def corner_normals(tris, crease=CREASE):
    """Each corner's normal over the faces round it within `crease` degrees of its own."""
    fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    unit = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15)
    _, at = np.unique(np.round(tris.reshape(-1, 3) * 2e3).astype(np.int64), axis=0, return_inverse=True)
    at = at.reshape(-1)
    order = np.argsort(at, kind='stable')
    size = np.bincount(at)
    start = np.r_[0, np.cumsum(size)][:-1]
    mine = np.repeat(np.arange(len(at)), size[at])
    nth = np.arange(len(mine)) - np.repeat(np.r_[0, np.cumsum(size[at])][:-1], size[at])
    other = order[start[at[mine]] + nth]
    keep = (unit[mine // 3] * unit[other // 3]).sum(1) >= math.cos(math.radians(crease))
    out = np.stack([np.bincount(mine[keep], fn[other[keep] // 3, i], len(at)) for i in range(3)], 1)
    return (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-15)).reshape(-1, 3, 3)


def smoothed(p, closed, times=6):
    """A run of points with the mesh's jitter taken out, its ends left where they are."""
    for _ in range(times):
        q = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        if not closed:
            q[0], q[-1] = p[0], p[-1]
        p = q
    return p


def evenly(p, closed, gap=0.5):
    if closed:
        p = np.vstack([p, p[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(4, int(s[-1] / gap))
    q = np.stack([np.interp(np.linspace(0, s[-1], n + 1), s, p[:, i]) for i in range(3)], 1)
    return q[:-1] if closed else q


def molding(p, n, width, height, closed=False, taper=0.0, across=0.0, rows=9):
    """A half oval bead along points on the body, `width` wide and `height` high, moved
    `across` to its side; its ends narrow over `taper`."""
    k = len(p)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed:
        t[0], t[-1] = p[1] - p[0], p[-1] - p[-2]
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = n - (n * t).sum(1, keepdims=True) * t
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    out = np.cross(t, up)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    w = np.ones(k)
    if taper:
        w = np.sqrt(np.clip(np.minimum(s, s[-1] - s) / taper, 0.015, 1))
    a = np.linspace(-1, 1, rows) * math.pi / 2
    grid = (p[:, None] + across * out[:, None] - 0.06 * up[:, None]
            + w[:, None, None] * (np.sin(a)[None, :, None] * out[:, None] * width / 2 + (np.cos(a)[None, :, None] ** 0.8) * up[:, None] * (height + 0.06)))
    if closed:
        grid = np.concatenate([grid, grid[:1]])
    elif not taper:
        caps = [np.stack([np.broadcast_to(g.mean(0), g.shape), g]) for g in (grid[0], grid[-1])]
        return np.concatenate([grid_tris(grid), *(grid_tris(c) for c in caps)])
    return grid_tris(grid)


def wall(p, way, closed):
    """A strip from a run of points to the same moved by `way`."""
    g = np.stack([p, p + way])
    return grid_tris(g, closed_u=closed)


def facing(tris, way):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]).sum(0)
    return tris if n @ np.asarray(way, float) > 0 else tris[:, ::-1]


def mirrored(m):
    if isinstance(m, tuple):
        return (m[0] * [-1, 1, 1])[:, ::-1], (m[1] * [-1, 1, 1])[:, ::-1]
    return (m * [-1, 1, 1])[:, ::-1]


def basis(n, up=(0, 1, 0)):
    """Across, up and out for something lying on a surface with normal n."""
    n = np.asarray(n, float)
    across = np.cross(up, n)
    across /= np.linalg.norm(across)
    return across, np.cross(n, across), n


def lettering(text, height, depth, origin, axes, font='DejaVu Sans', weight='bold', gap=0.0, style='normal', fat=0.0):
    """Raised letters, centered on `origin`."""
    import mapbox_earcut
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    face = FontProperties(family=font, weight=weight, style=style)
    ex, ey, en = axes
    out, at = [], 0.0
    tris = []
    for part in (text if gap else [text]):
        path = TextPath((0, 0), part, size=10, prop=face)
        loops = [np.asarray(q)[:-1] for q in path.to_polygons() if len(q) > 3]
        out.append((loops, at))
        at += (max(q[:, 0].max() for q in loops) if loops else 0) + gap
    tall = TextPath((0, 0), 'E', size=10, prop=face).get_extents().height
    k = height / tall
    for loops, x0 in out:
        if fat:
            shape_ = Polygon()
            for q in sorted(loops, key=lambda q: -Polygon(q).area):
                shape_ = shape_.symmetric_difference(Polygon(q).buffer(0))
            shape_ = shape_.buffer(fat * tall, 6)
            loops = [np.array(h.coords)[:-1] for g in getattr(shape_, 'geoms', [shape_]) for h in (g.exterior, *g.interiors)]
        solids = [Polygon(q) for q in loops]
        for i, a in enumerate(solids):
            if any(j != i and b.contains(a) for j, b in enumerate(solids)):
                continue
            ring = [loops[i]] + [loops[j] for j, b in enumerate(solids) if j != i and a.contains(b)]
            pts = np.vstack(ring)
            idx = mapbox_earcut.triangulate_float64(pts, np.cumsum([len(q) for q in ring]).astype(np.uint32)).reshape(-1, 3)
            place = lambda q, h: origin + ((q[:, :1] + x0 - (at - gap) / 2) * k) * ex + ((q[:, 1:] - tall / 2) * k) * ey + h * en
            tris.append(facing(place(pts, depth)[idx], en))
            for q in ring:
                tris.append(grid_tris(np.stack([place(q, 0.0), place(q, depth)]), closed_u=True))
    return np.concatenate(tris)


def blade(root, tip, up, w0, w1, h0, h1):
    """A spike with a ridge along it, from `root` to `tip`: widths and heights at each."""
    root, tip, up = (np.asarray(q, float) for q in (root, tip, up))
    t = (tip - root) / np.linalg.norm(tip - root)
    up = up - (up @ t) * t
    up /= np.linalg.norm(up)
    side = np.cross(t, up)
    ring = lambda c, w, h: np.array([c - side * w / 2, c - side * w / 4 + up * h * 0.7, c + up * h, c + side * w / 4 + up * h * 0.7, c + side * w / 2, c - up * 0.08])
    a, b = ring(root, w0, h0), ring(tip, w1, h1)
    tris = grid_tris(np.stack([a, b]), closed_u=True)
    ends = [[root, a[i], a[(i + 1) % 6]] for i in range(6)] + [[tip, b[(i + 1) % 6], b[i]] for i in range(6)]
    return np.concatenate([tris, ends])


# ------------------------------------------------------------------------- the panels

class Car:
    def __init__(self):
        self.parts = {}

    def add(self, key, *meshes, both=False):
        for m in meshes:
            self.parts.setdefault(key, []).append(m)
            if both:
                self.parts[key].append(mirrored(m))

    def skin(self, key, v, t, off=0.0, both=True):
        """Part of the car's own surface, shaded by the shape itself, not its triangles."""
        n = gradient(v)[0]
        self.add(key, ((v + off * n)[t], n[t]), both=both)

    def openings(self, v, t, test, gap=0.5, least=2.0, whole=False):
        """The mesh's open edges that pass `test`: even points and normals, closed or not."""
        for run, closed in edges(v, t):
            p = v[run]
            ok = test(p)
            if not ok.any():
                continue
            if not ok.all():
                k = int(np.argmin(ok)) if closed else 0
                p, ok, closed = np.roll(p, -k, 0), np.roll(ok, -k), False
                step = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
                pieces = [p[a:b] for a, b in step.reshape(-1, 2) if b - a > 2]
            else:
                pieces = [p]
            for q in pieces:
                if np.linalg.norm(np.diff(q, axis=0), axis=1).sum() < least:
                    continue
                q = evenly(smoothed(evenly(q, closed, 0.3), closed, 8), closed, gap)
                n = gradient(q)[0]
                if not closed and whole and min(q[0, 0], q[-1, 0]) < 0.02:
                    # It ends on the centerline: carry it on over the other side.
                    if q[-1, 0] < q[0, 0]:
                        q, n = q[::-1], n[::-1]
                    if q[-1, 0] < 0.02:         # both ends do, so it is a ring
                        q, n, closed = q[:-1], n[:-1], True
                    q, n = (np.concatenate([(m * [-1, 1, 1])[:0 if closed else 0:-1], m]) for m in (q, n))
                yield q, n, closed


def split(v, t, *values):
    """Cuts a mesh by where the smallest of several values is above zero: (in, out)."""
    d = np.minimum.reduce(np.broadcast_arrays(*values))
    return cut(v, t, d)


def panel(car, key, v, t, d_of, depth=0.7, way=None):
    """Takes a panel out of a mesh, a gap all round it, and gives both sides an edge that
    turns in. d_of(points) is positive inside the panel. Returns what is left."""
    d = d_of(v)
    piece, _ = cut(v, t, d - GAP)
    _, rest = cut(v, t, d + GAP)
    car.skin(key, *piece)
    for mesh, name in ((piece, key), (rest, 'paint')):
        for p, n, closed in car.openings(*mesh, lambda q: np.abs(d_of(q)) < GAP * 1.6):
            car.add(name, wall(p, -depth * n, closed), both=True)
            car.add('dark', wall(p - depth * n, -0.5 * n, closed), both=True)
    return rest


def grille_shape():
    return rounded(GRILLE, 0.9)


def shell(car):
    """The skin: glass, roof, doors, hood, trunk lid and what is left."""
    v, t = shape.surface(STEP)
    # The windshield.
    right = rounded([(-x, y) for x, y in SCREEN] + [(x, y) for x, y in SCREEN[::-1]] + [(x, y) for x, y in SCREEN_LOW[::-1]]
                    + [(-x, y) for x, y in SCREEN_LOW], 1.8)
    pane, rest = split(v, t, inside(v[:, 0], v[:, 1], right), v[:, 2] - 2.0)
    panes = {'glass': [pane]}
    v, t = rest
    # The rear window.
    pane, rest = split(v, t, -smax(-(BACK_EDGE(v[:, 0]) - v[:, 2]), -(v[:, 1] - BACK_SILL(v[:, 0])), 4.0), 37 - np.abs(v[:, 1] - 50))
    panes['glass'].append(pane)
    v, t = rest
    # The door and quarter windows, one opening with a bar between.
    side_window = rounded(WINDOW, 1.0)
    pane, rest = split(v, t, inside(v[:, 2], v[:, 1], side_window), v[:, 0] - 15)
    panes['glass'].append(pane)
    v, t = rest
    for meshes in panes.values():
        for m in meshes:
            car.skin('glass', *m, off=-0.30)
            for p, n, closed in car.openings(*m, lambda q: q[:, 0] > 1e-4, whole=True):
                once = p[:, 0].min() < 0
                car.add('chrome', molding(p, n, 1.05, 0.30, closed), both=not once)
                car.add('rubber', molding(p - 0.34 * n, n, 1.5, 0.12, closed), both=not once)
    # The roof, down to the belt.
    belt = BELT + np.interp(v[:, 2], [-41.0, -35.0], [0.1, 0.0])
    d = np.minimum(np.minimum(v[:, 1] - belt, 19.6 - v[:, 2]), np.maximum(v[:, 2] + 45.0, v[:, 1] - 43))
    top, rest = cut(v, t, d)
    # The windshield pillars are bright metal, the rest is painted.
    v, t = top
    pillar, top = cut(v, t, np.minimum(v[:, 2] - np.interp(v[:, 1], [38, 52.2], [16.0, 5.6]), 52.6 - v[:, 1]))
    car.skin('roof', *top)
    car.skin('chrome', *pillar)
    v, t = rest
    # The bottom edge, and the wheel arches.
    z, x = v[:, 2], v[:, 0]
    low = np.where(z > 70, 8.4 + 4.4 * (x / 31) ** 2, np.where(z < -77, np.interp(z, [-98, -77], [12.4, 10.8]), ROCKER))
    v, t = cut(v, t, v[:, 1] - low)[0]
    for arch in shape.ARCHES:
        ring = np.vstack([arch, [[arch[-1, 0], -2], [arch[0, 0], -2]]])
        _, (v, t) = split(v, t, inside(v[:, 2], v[:, 1], ring), v[:, 0] - 12)
    # The grille openings.
    _, (v, t) = split(v, t, inside(v[:, 0], v[:, 1], grille_shape()), v[:, 2] - 60)
    # A hole for each headlight.
    _, (v, t) = split(v, t, shape.LAMP_R - 0.35 - np.hypot(v[:, 0] - shape.LAMP[0], v[:, 1] - shape.LAMP[1]), v[:, 2] - 78)
    # The tail lamps' chrome ends.
    ends, (v, t) = split(v, t, lamp_end(v))
    car.skin('chrome', *ends, off=0.10)
    for p, n, closed in car.openings(*ends, lambda q: q[:, 1] > 15):
        n = smoothed(n, closed, 30)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        car.add('chrome', molding(p, n, 0.34, 0.17, closed, rows=7), both=True)

    door = rounded(DOOR, 0.5)
    rest = panel(car, 'door:paint', v, t, lambda q: np.minimum(inside(q[:, 2], q[:, 1], door), q[:, 0] - 18))
    rest = panel(car, 'hood:paint', *rest, hood)
    rest = panel(car, 'trunk:paint', *rest, trunk)
    vent = rounded_rect(VENT[2], VENT[3], 1.0) + VENT[:2]
    rest = panel(car, 'paint', *rest, lambda q: np.minimum(inside(q[:, 2], q[:, 1], vent), q[:, 0] - 25))
    # The fuel door is on the driver's side only.
    fuel = rounded_rect(FUEL[2], FUEL[3], 1.0) + FUEL[:2]
    door_of = lambda q: np.minimum(inside(q[:, 2], q[:, 1], fuel), q[:, 0] - 25)
    v, t = rest
    plain = gradient(v)[0]
    car.add('paint', mirrored((v[t], plain[t])))
    piece, _ = cut(v, t, door_of(v) - GAP)
    _, left = cut(v, t, door_of(v) + GAP)
    car.skin('paint', *piece, both=False)
    car.skin('paint', *left, both=False)
    for mesh in (piece, left):
        for p, n, closed in car.openings(*mesh, lambda q: np.abs(door_of(q)) < GAP * 1.6):
            car.add('paint', wall(p, -0.5 * n, closed))
            car.add('dark', wall(p - 0.5 * n, -0.4 * n, closed))
    # Edges turned in along the arches and the bottom.
    for p, n, closed in car.openings(v, t, lambda q: (np.abs(shape.to_path(q[:, 2], q[:, 1], shape.ARCHES[0])) < 0.1) & (q[:, 0] > 12)):
        car.add('paint', wall(p, np.array([-1.3, 0, 0]), closed), both=True)
    for p, n, closed in car.openings(v, t, lambda q: (np.abs(shape.to_path(q[:, 2], q[:, 1], shape.ARCHES[1])) < 0.1) & (q[:, 0] > 12)):
        car.add('paint', wall(p, np.array([-1.3, 0, 0]), closed), both=True)
    for p, n, closed in car.openings(v, t, lambda q: q[:, 1] < 13.0):
        car.add('paint', wall(p, -1.2 * n * [1, 0, 1] + [0, 0.1, 0], closed), both=True)


def lamp_end(q):
    """Positive on the end of the rear fender that is the tail lamp's chrome housing."""
    front = np.interp(q[:, 1], [20, 33], [-97.6, -101.7])
    return -smax(-(front - q[:, 2]), -np.minimum(q[:, 1] - 21.4, q[:, 0] - np.interp(q[:, 1], [21, 27, 33], [26.2, 26.6, 28.6])), 1.0)


def hood(q):
    x, y, z = q.T
    back = 31.2 - 2.6 * (x / 28.0) ** 2
    return -smax(-np.minimum(shape.SEAM_X(z) - x, y - 19.9), -(z - back), 1.2)


def trunk(q):
    x, y, z = q.T
    edge = np.interp(z, [-106, -101, -66], [23.4, 23.7, 25.4])
    front = -66.3 + 1.2 * (x / 25.4) ** 2
    return -smax(-(edge - x), -np.minimum(front - z, y - 20.6), 2.4)


# --------------------------------------------------------------------------- the trim

def side_trim(car):
    # The bar between the door's glass and the quarter window, and the vent window's.
    for a, b, w in (((-21.6, 38.9), (-22.4, 51.4), 0.55), ((8.6, 38.9), (0.9, 52.4), 0.8)):
        q = np.linspace(a, b, 24)
        p, n = on(0, 1, q[:, 1], q[:, 0])
        car.add('chrome', molding(p - 0.28 * n, n, w, 0.30), both=True)
    # The belt molding, windshield pillar to rear pillar.
    z = np.linspace(20.2, -30.8, 90)
    p, n = on(0, 1, np.full(90, BELT), z)
    car.add('chrome', molding(p, n, 0.85, 0.26, taper=0.8), both=True)
    # The blade along the rear fender's top.
    z = np.linspace(-38.2, -102.0, 110)
    p, n = on(1, 1, shape.CREST_X(z) + 0.1, z)
    n = n + [0.55, 0.4, 0]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    car.add('chrome', molding(evenly(smoothed(p, False, 20), False, 0.6), np.broadcast_to(np.array([0.45, 0.89, 0.0]), (len(evenly(p, False, 0.6)), 3)),
                              1.55, 0.36, taper=1.6), both=True)
    # The door handle and its lock.
    p, n = on(0, 1, [34.2, 34.2, 34.2], [-13.6, -17.0, -20.4])
    ex, ey, en = basis(n[1])
    car.add('chrome', blob((3.5, 0.42, 0.30), p[1] + 1.05 * en, np.stack([ex, ey, en], 1), e=(0.7, 0.5), nu=28, nv=14), both=True)
    for i, r in ((0, 0.42), (2, 0.55)):
        car.add('chrome', revolve([(r * 1.5, -0.05), (r * 1.4, 0.12), (r, 0.3), (r, 1.1)], (p[i] * [1, 1, 1] + (0.4 if i == 0 else -0.4) * np.array([0, 0, -1.0]), en, ey), 20), both=True)
    p, n = on(0, 1, [29.4], [-19.6])
    car.add('chrome', revolve([(0.0, 0.16), (0.3, 0.15), (0.42, 0.08), (0.46, -0.05)], (p[0], n[0], (0, 1, 0)), 20), both=True)
    # The V-8 behind the door.
    p, n = on(0, 1, [29.2], [-29.6])
    vee(car, p[0], n[0], (0, 1, 0), 2.7, 1.3, tall=1.9, both=True, onto=0)
    # The driver's mirror.
    p, n = on(0, 1, [37.6], [15.2])
    p = p[0]
    car.add('chrome', blob((0.75, 0.25, 1.9), p + [0.0, 0.05, 0.0], e=(0.8, 0.8), nu=24, nv=12))
    head = p + np.array([3.9, 3.0, -1.6])
    car.add('chrome', tube(spline([p + [0, 0.1, 1.0], p + [1.9, 1.0, 0.3], p + [3.4, 2.4, -0.7], head + [0, 0, 0.6]], 14), 0.24, 10))
    look = np.array([-0.12, 0.05, -1.0])
    look /= np.linalg.norm(look)
    car.add('chrome', revolve([(0.0, -1.0), (1.1, -0.9), (1.95, -0.45), (2.3, 0.05), (2.3, 0.22), (2.12, 0.24)], (head, look, (0, 1, 0)), 40))
    car.add('chrome', revolve([(2.14, 0.18), (0.0, 0.18)], (head, look, (0, 1, 0)), 40))


def vee(car, at, n, up, span, rise, tall=0.0, both=False, onto=None, node=''):
    """The Studebaker V, its two blades lying along the body, with a gold 8 at its foot."""
    ex, ey, en = basis(n, up)
    for s in (1, -1):
        tip = at + s * span * ex + rise * ey
        if onto is not None:        # laid back onto the body
            q = np.delete(tip, onto)
            far = on(onto, 1, [abs(q[0]) if onto else q[0]], [q[1]])[0][0]
            tip = np.array([tip[0], far[1], far[2]]) if onto == 1 else far if onto == 0 else np.array([tip[0], tip[1], far[2]])
        car.add(node + 'chrome', blade(at + 0.18 * en - 0.15 * ey, tip + 0.10 * en, en, 0.36 * span * 0.55, 0.05, 0.30, 0.04), both=both)
    if tall:
        eight(car, node + 'gold', at + 0.42 * en, (ex, ey, en), tall, both)


def eight(car, key, at, axes, tall, both=False):
    ex, ey, en = axes
    for y, r in ((0.27 * tall, 0.19 * tall), (-0.20 * tall, 0.25 * tall)):
        a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
        ring = at + r * np.cos(a)[:, None] * ex * 0.82 + (y + r * np.sin(a)[:, None]) * ey
        car.add(key, molding(ring, np.broadcast_to(en, ring.shape), 0.17 * tall, 0.10 * tall, closed=True, rows=7), both=both)


def nose(car):
    # A grille opening: its frame, the well behind it, the bar with the name, the parking lamp.
    ring = evenly(np.c_[grille_shape(), np.zeros(len(grille_shape()))], True, 0.35)
    p, n = on(2, 1, ring[:, 0], ring[:, 1])
    p, n = smoothed(p, True, 4), smoothed(n, True, 8)
    middle = p.mean(0)
    car.add('chrome', molding(p, n, 1.5, 0.50, closed=True, rows=11), both=True)
    lip = p + 0.10 * (middle - p) * [1, 1, 0] / np.linalg.norm((middle - p)[:, :2], axis=1, keepdims=True) * 5
    car.add('chrome', grid_tris(np.stack([p + 0.1 * n, lip + [0, 0, -0.9]]), closed_u=True), both=True)
    car.add('dark', wall(lip + [0, 0, -0.9], np.array([0, 0, -2.6]), True), both=True)
    u, w = np.meshgrid(np.linspace(2.5, 34.5, 60), np.linspace(17.8, 25.2, 12))
    g, _ = on(2, 1, u, w)
    car.add('dark', grid_tris(g + [0, 0, -2.6]), both=True)
    # The bar, a long loop with rounded ends.
    x = np.linspace(9.0, 25.2, 60)
    y = np.interp(x, [9, 31], [21.45, 20.45])
    q, m = on(2, 1, x, y)
    q = q + [0, 0, -0.55]
    front = np.broadcast_to(np.array([0.12, 0.0, 0.99]), q.shape)
    car.add('chrome', molding(q, front, 1.7, 0.45, taper=0.9), both=True)
    car.add('dark', molding(q + [0, 0, 0.22], front, 1.05, 0.245, taper=0.8), both=True)
    for sign, word in ((-1, 'Studebaker'), (1, 'Commander')):
        at = (q[30] + [0, 0, 0.42]) * [sign, 1, 1]
        ex = (q[36] - q[24]) * [sign, 1, 1] * sign
        ex /= np.linalg.norm(ex)
        en = np.cross(ex, (0, 1, 0))
        car.add('chrome', lettering(word, 1.05, 0.26, at, (ex, np.cross(en, ex), en), font='Z003', weight='normal', style='italic', fat=0.045))
    # The parking lamp at the outer end.
    lamp = rounded([(25.6, 19.4), (25.6, 21.9), (30.6, 21.1), (32.3, 20.4), (31.6, 19.4)], 0.5)
    ring = evenly(np.c_[lamp, np.zeros(len(lamp))], True, 0.3)
    q, m = on(2, 1, ring[:, 0], ring[:, 1])
    c, _ = on(2, 1, [28.6], [20.4])
    rows = [q * (1 - k) + c[0] * k + [0, 0, h] for k, h in ((0, -1.6), (0, -0.55), (0.12, -0.2), (0.4, 0.05), (0.75, 0.18), (1.0, 0.2))]
    car.add('lens', facing(grid_tris(np.array(rows[1:]), closed_u=True), (0, 0, 1)), both=True)
    car.add('chrome', wall(rows[1], np.array([0, 0, -1.2]), True), both=True)
    car.add('chrome', facing(grid_tris(np.array([q + [0, 0, -1.2], np.broadcast_to(c[0] + [0, 0, -1.7], q.shape)]), closed_u=True), (0, 0, 1)), both=True)

    # Headlights: a deep rim that reaches further forward at its top, lens and bowl.
    o = np.array([*shape.LAMP, shape.LAMP_Z])
    lean = lambda m: m + (m[..., 1:2] - o[1]) * np.array([0, 0, 0.13]) * np.clip((m[..., 2:] - o[2] + 1.5) / 1.5, 0, 1)
    rim = [(3.52, -0.6), (3.56, 0.0), (3.72, 0.55), (4.02, 0.82), (4.38, 0.74), (4.64, 0.35), (4.76, -0.3), (4.78, -1.4)]
    car.add('chrome', lean(revolve(rim, (o, (0, 0, 1), (1, 0, 0)), 64)), both=True)
    a = np.linspace(0, 1, 9)
    car.add('lens', lean(revolve([(3.55 * math.sin(s * math.pi / 2), -0.35 + 0.95 * math.cos(s * math.pi / 2)) for s in a], (o, (0, 0, 1), (1, 0, 0)), 48)), both=True)
    car.add('chrome', revolve([(3.55 * math.sin(s * math.pi / 2), -2.6 + 2.2 * (1 - math.cos(s * math.pi / 2))) for s in a], (o, (0, 0, 1), (1, 0, 0)), 48), both=True)
    car.add('chrome', blob((0.5, 0.5, 0.6), o + [0, 0, -1.6], e=(1, 1), nu=16, nv=10), both=True)

    # The V-8 on the nose.
    p, n = on(2, 1, [0.0], [27.4])
    vee(car, p[0], n[0], (0, 1, 0), 4.9, 1.7, tall=4.4, onto=2, node='hood:')
    # The ornament on the hood: a long needle with a wing across it.
    z = np.array([79.0, 76.6, 74.0, 66.0, 58.5])
    p, n = on(1, 1, np.zeros(5), z)
    w = [0.1, 1.05, 1.25, 0.8, 0.08]
    lift, tall = [0.35, 0.75, 0.9, 0.95, 0.95], [0.1, 0.42, 0.5, 0.36, 0.06]
    a = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    s = np.linspace(0, 1, 40)
    zz = np.interp(s, [0, 1], [z[0], z[-1]])
    smooth_ = lambda c: line(*zip(z, c))(zz)
    core = np.stack([np.zeros(40), smooth_(p[:, 1]) + smooth_(lift), zz], 1)
    rows = core[:, None] + smooth_(w)[:, None, None] / 2 * np.cos(a)[None, :, None] * np.array([1, 0, 0]) \
        + smooth_(tall)[:, None, None] * np.sin(a)[None, :, None] * np.array([0, 1, 0])
    car.add('hood:chrome', grid_tris(rows, closed_u=True))
    car.add('hood:chrome', blob((0.55, 0.7, 2.6), np.array([0, np.interp(72.5, z[::-1], p[::-1, 1]) + 0.35, 72.5]), e=(0.6, 0.6), nu=20, nv=12))
    y = np.interp(73, z[::-1], p[::-1, 1]) + 1.45
    wing = []
    for x in np.linspace(-3.6, 3.6, 19):
        k = abs(x) / 3.6
        mid, half = 73.6 - 2.2 * k, 1.5 - 0.35 * k
        lead = np.array([x, y - 0.22 * k * k - 0.25, mid + half])
        wing.append([lead, lead + [0, 0.18, -0.35], [x, y + 0.12 - 0.2 * k * k, mid], [x, y + 0.05 - 0.2 * k * k, mid - half], [x, y - 0.08 - 0.2 * k * k, mid - half]])
    wing = np.array(wing)
    car.add('hood:chrome', grid_tris(wing, closed_u=True))
    for g in (wing[0], wing[-1]):
        car.add('hood:chrome', np.array([[g[0], g[i], g[i + 1]] for i in range(1, 4)]))
    # The wipers, parked low on the glass.
    for x0, x1 in ((-13.5, -0.5), (11.0, 23.0)):
        x1, x0 = (x1, x0)
        foot = on(1, 1, [abs(x0)], [25.2 - 3.4 * (abs(x0) / 27) ** 2])[0][0] * [math.copysign(1, x0), 1, 1]
        car.add('chrome', revolve([(0.0, 0.8), (0.3, 0.75), (0.42, 0.45), (0.5, -0.2)], (foot, (0, 0.85, 0.5), (1, 0, 0)), 16))
        xs = np.linspace(x0 - 5, x0 + 9, 16)
        yy = 43.6 + 0.10 * (xs - x0) - 0.7 * (np.abs(xs) / 27) ** 2
        g, gn = on(2, 1, np.abs(xs), yy)
        g, gn = g * np.c_[np.sign(xs), np.ones((16, 2))], gn * np.c_[np.sign(xs), np.ones((16, 2))]
        car.add('rubber', tube(g + 0.10 * gn, 0.13, 6))
        car.add('chrome', tube((g + 0.30 * gn)[1:-1], 0.09, 6))
        car.add('chrome', tube([foot + [0, 0.6, 0.35], (foot + g[9]) / 2 + [0, 0.7, 0.9], g[9] + 0.42 * gn[9]], 0.12, 8))


def bumper_bar(path, top, low, bulge, back=0.5):
    """A pressed bar along a plan path [(x, z)], its edges' heights given along it."""
    d = np.gradient(path, axis=0)
    out = np.stack([-d[:, 1], d[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    prof = [(-back - 0.55, 1.0), (-back * 0.3, 1.0), (0.30, 0.94), (0.72, 0.80), (0.94, 0.62), (1.0, 0.48), (0.90, 0.33), (0.62, 0.17), (0.18, 0.05), (-back * 0.5, 0.0), (-back - 0.55, 0.01)]
    fine = shape.dense(prof, 41)
    rows = []
    for (o, h) in fine:
        off = np.where(o > 0, o * bulge, o)
        q = path + out * off[:, None]
        rows.append(np.stack([q[:, 0], low + (top - low) * h, q[:, 1]], 1))
    return np.array(rows).transpose(1, 0, 2), out


def bumpers(car):
    # Front: a bar with a V in plan to match the nose, round to the wheel arches.
    half = spline([(0, 91.0), (5, 90.4), (12, 88.9), (20, 87.3), (27, 85.3), (31.5, 83.2), (34.4, 80.4), (35.7, 76.8), (36.1, 72.6)], 70)
    full = np.vstack([half[::-1] * [-1, 1], half[1:]])
    s = np.abs(np.linspace(-1, 1, len(full)))
    top, low = 18.1 - 0.35 * s ** 6, 13.0 + 0.5 * s ** 4
    g, out = bumper_bar(full, top, low, np.full(len(full), 1.35))
    car.add('bumper_front:chrome', facing(grid_tris(g), (0, 0, 1)))
    # The round-faced guards.
    at = np.interp(10.4, half[:, 0], half[:, 1])
    guard = []
    rows = [(20.6, 0.25, -0.6, 0.5), (20.3, 0.9, 0.1, 0.9), (19.4, 1.35, 0.9, 1.3), (18.2, 1.75, 1.7, 1.9), (17.0, 2.25, 2.1, 2.2), (15.6, 2.45, 2.3, 2.4),
            (14.2, 2.45, 2.2, 2.4), (13.0, 2.3, 1.9, 2.3), (12.0, 1.9, 1.3, 2.0), (11.3, 1.1, 0.5, 1.4), (11.1, 0.2, 0.0, 0.7)]
    a = np.linspace(-math.pi / 2, math.pi / 2, 21)
    for y, w, d, b in rows:
        guard.append(np.stack([10.4 + w * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.85, np.full(21, y), at + 0.2 - b * 0 + (d + 0.7) * np.cos(a) ** 0.7], 1))
    guard = np.array([spline_rows(np.array(guard)[:, i], 30) for i in range(21)]).transpose(1, 0, 2)
    car.add('bumper_front:chrome', facing(grid_tris(guard), (0, 0, 1)), both=True)
    o = np.array([10.4, 14.4, at + 2.7])
    way = np.array([0.04, 0.0, 1.0]) / np.linalg.norm([0.04, 0, 1.0])
    car.add('bumper_front:chrome', revolve([(2.25, -1.6), (2.25, 0.5), (2.12, 0.72), (1.95, 0.66)], (o, way, (1, 0, 0)), 40), both=True)
    disc = [(1.95, 0.66), (1.7, 0.62), (1.62, 0.74), (1.45, 0.74), (1.38, 0.62), (1.15, 0.62), (1.07, 0.76), (0.9, 0.76), (0.82, 0.64), (0.55, 0.66), (0.4, 0.9), (0.0, 0.98)]
    car.add('bumper_front:chrome', revolve(disc, (o, way, (1, 0, 0)), 40), both=True)
    # The wing guards on the corners: over the bar, and up and back to a point.
    wing_guard(car, 'bumper_front:chrome', half[:, 0], half[:, 1], 0.70, 1.0, lambda k: 19.0 + 4.2 * k ** 1.5, lambda k: 12.6 + 3.0 * k ** 2.0, 1.25)

    # Rear: the bar dips under the lamps, where it turns the corner.
    half = spline([(0, -107.2), (8, -107.1), (16, -106.7), (23, -106.2), (27, -106.2), (30.2, -105.4), (32.0, -103.2), (32.7, -99.5), (32.9, -95.8)], 70)
    full = np.vstack([half[1:][::-1], half * [-1, 1]])
    x = np.abs(full[:, 0])
    dip = np.clip((x - 20) / 7, 0, 1)
    dip = dip * dip * (3 - 2 * dip)
    top, low = 20.2 + 0.7 * dip, 14.4 - 1.6 * dip
    g, _ = bumper_bar(full, top, low, np.full(len(full), 1.2))
    car.add('bumper_rear:chrome', facing(grid_tris(g), (0, 0, -1)))
    # Its two guards, joined over the plate by the lamp's bar.
    for y0 in (0,):
        rows = [(21.7, 0.2, 0.2), (21.4, 0.9, 0.9), (20.2, 1.35, 1.6), (18.0, 1.5, 2.1), (15.5, 1.5, 2.2), (13.2, 1.4, 1.9), (11.6, 1.0, 1.1), (11.1, 0.2, 0.3)]
        gd = np.array([np.stack([8.6 + w * np.sin(a), np.full(21, y), -107.3 - (d + 0.4) * np.cos(a) ** 0.7], 1) for y, w, d in rows])
        gd = np.array([spline_rows(gd[:, i], 28) for i in range(21)]).transpose(1, 0, 2)
        car.add('bumper_rear:chrome', facing(grid_tris(gd), (0, 0, -1)), both=True)
    bar = np.stack([np.linspace(-8.0, 8.0, 20), np.full(20, 20.4), np.full(20, -108.6)], 1)
    car.add('bumper_rear:chrome', tube(bar, 0.62, 16))
    wing_guard(car, 'bumper_rear:chrome', half[:, 0], half[:, 1], 0.70, 1.0, lambda k: 21.3 + 1.2 * (2 * k - 1) ** 2, lambda k: 12.3 + 1.4 * k ** 2, -1.15)


def spline_rows(points, n):
    return shape.dense(points, n)


def wing_guard(car, key, px, pz, start, stop, top, low, out):
    """An accessory corner guard along the end of a bumper's plan path."""
    s = np.linspace(start, stop, 40)
    k = (s - start) / (stop - start)
    at = np.stack([np.interp(s, np.linspace(0, 1, len(px)), px), np.interp(s, np.linspace(0, 1, len(px)), pz)], 1)
    d = np.gradient(at, axis=0)
    n = np.stack([np.abs(d[:, 1]), np.sign(out) * np.abs(d[:, 0])], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    ease = np.sqrt(np.clip(k / 0.12, 0, 1))
    u = np.linspace(0, 1, 17)
    rows = []
    for i in range(40):
        mid = 0.5 * (15.6 + 15.6)
        hi, lo = mid + (top(k[i]) - mid) * (0.72 + 0.28 * ease[i]), mid + (low(k[i]) - mid) * (0.72 + 0.28 * ease[i])
        push = abs(out) * (0.86 + 0.32 * ease[i]) * np.sin(np.pi * np.clip(u, 0.0, 1)) ** 0.45 + 0.15
        rows.append(np.stack([at[i, 0] + n[i, 0] * push, lo + (hi - lo) * u, at[i, 1] + n[i, 1] * push], 1))
    car.add(key, facing(grid_tris(np.array(rows)), (1, 0, 0)), both=True)


def tail(car):
    # The red lens in the end of each fender.
    lens = rounded([(27.6, 22.5), (30.4, 22.5), (30.1, 31.5), (28.9, 31.8)], 0.35)
    ring = evenly(np.c_[lens, np.zeros(len(lens))], True, 0.3)
    p, n = on(2, -1, ring[:, 0], ring[:, 1])
    c = p.mean(0)
    rows = [p + [0, 0, 0.1], p + [0, 0, -0.45]]
    for k, h in ((0.15, -0.68), (0.45, -0.80), (1.0, -0.85)):
        q = p * [1 - k, 1 - k, 1] + c * [k, k, 0]
        q[:, 2], _ = on(2, -1, q[:, 0], q[:, 1])[0][:, 2], None
        rows.append(q + [0, 0, h])
    car.add('red', facing(grid_tris(np.array(rows), closed_u=True), (0, 0, -1)), both=True)
    car.add('chrome', molding(p + [0, 0, -0.16], np.broadcast_to(np.array([0, 0.25, -0.97]), p.shape), 0.42, 0.42, closed=True, rows=7), both=True)
    for y in (25.0, 27.2, 29.4):
        x = np.linspace(28.7, 29.8, 6)
        q, m = on(2, -1, x, np.full(6, y))
        car.add('dark', tube(q + [0, 0, -0.80], 0.05, 6), both=True)
    # The V on the trunk lid, the lock, and the name.
    p, n = on(2, -1, [0.0], [28.6])
    vee(car, p[0], n[0], (0, 1, 0), 3.9, 1.5, node='trunk:', onto=None)
    ex, ey, en = basis(n[0])
    car.add('trunk:chrome', blade(p[0] + 0.18 * en + 0.2 * ey, p[0] + 0.1 * en - 2.7 * ey, en, 0.95, 0.05, 0.32, 0.04))
    eight(car, 'trunk:gold', p[0] + 1.0 * ey + 0.12 * en, (ex, ey, en), 1.7)
    # The script, right of it, along the lid's curve.
    q, m = on(2, -1, [11.8, 15.6, 19.4], [27.2, 27.2, 27.2])
    flip = np.array([-1.0, 1, 1])
    q, m = q * flip, m * flip
    ex = (q[2] - q[0]) / np.linalg.norm(q[2] - q[0])
    en = m[1] - (m[1] @ ex) * ex
    en /= np.linalg.norm(en)
    low = max(0.0, max((q[i] - q[1]) @ en for i in (0, 2)))
    car.add('trunk:chrome', lettering('Commander', 1.25, 0.34, q[1] + (low - 0.12) * en, (ex, np.cross(en, ex), en), font='Z003', weight='normal',
                                      style='italic', fat=0.045))
    p, n = on(2, -1, [0.0], [25.2])
    car.add('trunk:chrome', revolve([(0.0, 0.5), (0.5, 0.46), (0.75, 0.3), (0.95, 0.05), (1.0, -0.1)], (p[0], n[0], (1, 0, 0)), 28))
    x = np.linspace(-9.0, 9.0, 40)
    q, m = on(2, -1, np.abs(x), np.full(40, 22.6))
    q = q * np.c_[np.sign(x), np.ones((40, 2))]
    n = m[20]
    car.add('trunk:chrome', molding(q, np.broadcast_to(n, q.shape), 1.7, 0.42, taper=0.5))
    car.add('trunk:dark', molding(q[1:-1] + 0.36 * n, np.broadcast_to(n, q[1:-1].shape), 1.25, 0.085, rows=5))
    for i, ch in enumerate('STUDEBAKER'):
        x0 = 8.0 * (1 - 2 * i / 9)       # read from behind, so it starts at +X
        w = on(2, -1, [abs(x0)], [22.6])[0][0] * [math.copysign(1, x0), 1, 1]
        ex, ey, en = basis(n)
        car.add('trunk:chrome', lettering(ch, 0.86, 0.09, w + 0.44 * en, (ex, ey, en)))


def assemble():
    car = Car()
    shell(car)
    side_trim(car)
    nose(car)
    bumpers(car)
    tail(car)
    return car.parts


# --------------------------------------------------------------------------- the file

def write(dst, parts):
    """A plain GLB: a node for each 'node', a primitive for each material in it."""
    blobs, views, access, meshes, nodes = [], [], [], [], []
    names = list(MATERIALS)

    def put(data, kind, comp, target):
        raw = data.tobytes()
        views.append({'buffer': 0, 'byteOffset': sum(map(len, blobs)), 'byteLength': len(raw), 'target': target})
        blobs.append(raw + b'\0' * (-len(raw) % 4))
        a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(data), 'type': kind}
        if kind == 'VEC3':
            a |= {'min': data.min(0).tolist(), 'max': data.max(0).tolist()}
        access.append(a)
        return len(access) - 1
    groups = {}
    for key, pieces in parts.items():
        node, _, mat = key.rpartition(':')
        groups.setdefault(node or 'body', {})[mat] = pieces
    total = 0
    for node, mats in groups.items():
        prims = []
        for mat, pieces in mats.items():
            loose = [m for m in pieces if not isinstance(m, tuple)]
            shaded = [m for m in pieces if isinstance(m, tuple)]
            if loose:
                tris = np.concatenate(loose)
                area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
                tris = tris[area > 1e-7]
                shaded.append((tris, corner_normals(tris)))
            p = (np.concatenate([m[0] for m in shaded]).reshape(-1, 3) * INCH).astype(np.float32)
            n = np.concatenate([m[1] for m in shaded]).reshape(-1, 3).astype(np.float32)
            both, back = np.unique(np.round(np.c_[p * 1e5, n * 1e3]).astype(np.int64), axis=0, return_index=True, return_inverse=True)[1:]
            p, n = p[both], n[both]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            total += len(back.reshape(-1)) // 3
            prims.append({'attributes': {'POSITION': put(p, 'VEC3', 5126, 34962), 'NORMAL': put(n, 'VEC3', 5126, 34962)},
                          'indices': put(back.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, 34963), 'material': names.index(mat)})
        meshes.append({'name': node, 'primitives': prims})
        nodes.append({'name': node, 'mesh': len(meshes) - 1})
    materials = []
    for name, (color, metal, rough, alpha) in MATERIALS.items():
        materials.append({'name': name, 'doubleSided': True, 'alphaMode': 'BLEND' if alpha < 1 else 'OPAQUE',
                          'pbrMetallicRoughness': {'baseColorFactor': [*color, alpha], 'metallicFactor': metal, 'roughnessFactor': rough}})
    data = b''.join(blobs)
    head = json.dumps({'asset': {'version': '2.0', 'generator': 'starliner_to_glb.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}],
                       'nodes': nodes, 'meshes': meshes, 'materials': materials, 'accessors': access, 'bufferViews': views,
                       'buffers': [{'byteLength': len(data)}]}).encode()
    head += b' ' * (-len(head) % 4)
    with open(dst, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(data)) + struct.pack('<II', len(head), 0x4E4F534A) + head
                + struct.pack('<II', len(data), 0x004E4942) + data)
    return total


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    built = assemble()
    every = np.concatenate([(m[0] if isinstance(m, tuple) else m).reshape(-1, 3) for ms in built.values() for m in ms])
    size = every.max(0) - every.min(0)
    print('length %.1f, width %.1f, height %.1f inches' % (size[2], size[0], every[:, 1].max()), '| z', every[:, 2].min().round(1), every[:, 2].max().round(1))
    print(write(sys.argv[1], built), 'triangles')
