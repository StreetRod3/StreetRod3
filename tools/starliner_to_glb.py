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
import shapely
import shapely.affinity
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, Polygon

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
    'white': ((0.86, 0.86, 0.83), 0.0, 0.4, 1.0),
    'red': ((0.42, 0.006, 0.010), 0.0, 0.12, 1.0),
}

## Openings, drawn in the view named; y is up in all of them.
SCREEN = [(27.4, 40.7), (25.0, 52.6), (12, 53.7), (0, 54.0)]                    # front (x, y), right half mirrored
SCREEN_LOW = [(0, 42.3), (10, 42.2), (19, 41.7)]
WINDOW = [(18.0, 39.7), (12.8, 45.3), (7.0, 51.9), (0, 52.5), (-10, 52.3), (-20, 51.5), (-28, 50.5), (-33.5, 49.3),
          (-35.4, 47.2), (-34.4, 43.6), (-31.4, 37.6), (-22, 37.8), (-10, 38.35), (6, 39.15)]  # side (z, y)
BACK_EDGE = line((0, -46.8), (10, -46.4), (16, -45.4), (21, -43.9), (24.5, -42.5), (27, -41.4), (28.5, -40.8), (30, -40.4))
BACK_SILL = line((0, 40.7), (10, 40.6), (18, 40.1), (23, 39.4), (26.5, 38.8), (28.5, 38.55), (30, 38.5))
BELT = line((20, 39.2), (12, 39.0), (-5, 38.1), (-22, 37.3), (-34, 37.0))     # it falls toward the back
DOOR = [(25.3, 12.2), (25.3, 32.0), (24.7, 34.6), (23.2, 36.6), (20.6, 38.2), (17.5, 39.6), (17.5, 46), (-21.5, 46), (-21.5, 12.2)]
VENT = (33.3, 22.2, 4.3, 9.9)      # side: middle z, y, width, height
FUEL = (-87.8, 25.3, 6.8, 5.9)
GRILLE = [(30.6, 19.9), (31.9, 20.4), (32.0, 21.4), (31.2, 22.5), (27, 23.5), (20, 24.2), (13.5, 24.7), (8.3, 24.9), (6.6, 24.1), (3.6, 20.9), (3.6, 19.9), (4.8, 19.5), (18, 19.7)]
ROCKER = 10.9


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
    belt = np.where(v[:, 2] > -33, BELT(v[:, 2]), np.interp(v[:, 2], [-44.0, -36.0, -33.0], [38.4, 37.9, 37.0]))
    d = np.minimum(np.minimum(v[:, 1] - belt, 19.6 - v[:, 2]), np.maximum(v[:, 2] + 45.0, v[:, 1] - 43))
    top, rest = cut(v, t, d)
    # The windshield pillars are bright metal, the rest is painted.
    v, t = top
    pillar, top = cut(v, t, np.minimum(v[:, 2] - np.interp(v[:, 1], [38.6, 52.2], [16.0, 5.6]), 52.6 - v[:, 1]))
    car.skin('roof', *top)
    car.skin('chrome', *pillar)
    v, t = rest
    # The bottom edge, and the wheel arches.
    z, x = v[:, 2], v[:, 0]
    low = np.where(z > 70, 8.4 + 4.4 * (x / 31) ** 2, np.where(z < -70, np.interp(z, [-101.5, -98, -93.5, -85.5, -75], [15.8, 15.3, 14.6, 13.4, 12.1]), ROCKER))
    v, t = cut(v, t, v[:, 1] - low)[0]
    for arch in shape.ARCHES:
        ring = np.vstack([arch, [[arch[-1, 0], -2], [arch[0, 0], -2]]])
        _, (v, t) = split(v, t, inside(v[:, 2], v[:, 1], ring), v[:, 0] - 12)
    # The grille openings.
    _, (v, t) = split(v, t, inside(v[:, 0], v[:, 1], grille_shape()), v[:, 2] - 60)
    # A hole for each headlight.
    _, (v, t) = split(v, t, shape.LAMP_R - 0.35 - np.hypot(v[:, 0] - shape.LAMP[0], v[:, 1] - shape.LAMP[1]), v[:, 2] - 78)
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
    for p, n, closed in car.openings(v, t, lambda q: q[:, 1] < np.where(q[:, 2] < -70, 16.5, 13.0)):
        car.add('paint', wall(p, -1.2 * n * [1, 0, 1] + [0, 0.1, 0], closed), both=True)


def hood(q):
    x, y, z = q.T
    back = 31.2 - 2.6 * (x / 28.0) ** 2
    return -smax(-np.minimum(shape.SEAM_X(z) - x, y - 20.6), -(z - back), 1.2)


def trunk(q):
    x, y, z = q.T
    edge = np.interp(z, [-106, -101, -66], [23.4, 23.7, 25.4])
    front = -66.3 + 1.2 * (x / 25.4) ** 2
    return -smax(-(edge - x), -np.minimum(front - z, y - 21.4), 2.4)


# --------------------------------------------------------------------------- the trim

def side_trim(car):
    # The bar between the door's glass and the quarter window, and the vent window's.
    for a, b, w in (((-21.6, 37.6), (-22.4, 51.4), 0.55), ((8.6, 39.1), (0.9, 52.4), 0.8)):
        q = np.linspace(a, b, 24)
        p, n = on(0, 1, q[:, 1], q[:, 0])
        car.add('chrome', molding(p - 0.28 * n, n, w, 0.30), both=True)
    # The belt molding, windshield pillar to rear pillar.
    z = np.linspace(20.2, -30.8, 90)
    p, n = on(0, 1, BELT(z), z)
    car.add('chrome', molding(p, n, 0.85, 0.26, taper=0.8), both=True)
    # The blade along the rear fender's top.
    z = np.linspace(-36.6, -101.4, 110)
    p, n = on(1, 1, shape.CREST_X(z) + 0.1, z)
    n = n + [0.55, 0.4, 0]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    car.add('chrome', molding(evenly(smoothed(p, False, 20), False, 0.6), np.broadcast_to(np.array([0.45, 0.89, 0.0]), (len(evenly(p, False, 0.6)), 3)),
                              1.55, 0.36, taper=1.6), both=True)
    # The door handle and its lock.
    p, n = on(0, 1, [33.6, 33.6, 33.6], [-14.2, -17.6, -21.0])
    ex, ey, en = basis(n[1])
    car.add('chrome', blob((3.5, 0.42, 0.30), p[1] + 1.05 * en, np.stack([ex, ey, en], 1), e=(0.7, 0.5), nu=28, nv=14), both=True)
    for i, r in ((0, 0.42), (2, 0.55)):
        car.add('chrome', revolve([(r * 1.5, -0.05), (r * 1.4, 0.12), (r, 0.3), (r, 1.1)], (p[i] * [1, 1, 1] + (0.4 if i == 0 else -0.4) * np.array([0, 0, -1.0]), en, ey), 20), both=True)
    p, n = on(0, 1, [29.4], [-19.6])
    car.add('chrome', revolve([(0.0, 0.16), (0.3, 0.15), (0.42, 0.08), (0.46, -0.05)], (p[0], n[0], (0, 1, 0)), 20), both=True)
    # The V-8 behind the door, all chrome, and flat faced.
    crotch, tips = (27.8, -30.5), [(29.5, -27.5), (29.5, -33.5)]
    for y, z in tips:
        spike(car, 'chrome', 0, np.linspace(crotch, (y, z), 14), 1.15, 0.12, 0.42, both=True)
    p, n = on(0, 1, [28.6], [-30.5])
    eight(car, 'chrome', p[0] + 0.05 * n[0] + [0, 0.75, 0], basis(n[0]), 2.0, both=True, deep=0.34)
    # The name on its gold plate at the foot of the rear pillar.
    for side in (1, -1):
        place = laid(0, side, (38.0, -38.9), 1.0)
        car.add('gold', raised(Polygon([(-4.7, -0.05), (-4.3, 0.5), (4.3, 0.5), (4.7, -0.05), (4.4, -0.5), (-4.4, -0.5)]), -0.1, 0.10, place))
        for y in np.linspace(-0.36, 0.36, 7):
            car.add('gold', raised(shapely.box(-4.3, y - 0.03, 4.3, y + 0.03), 0.05, 0.13, place))
        name = shapely.affinity.translate(script('Studebaker', 0.5, 8.5, 0.12, wide=1.0), 0, -0.3)
        car.add('gold', raised(name.buffer(0.05), 0.05, 0.17, place))
        car.add('white', raised(name, 0.1, 0.21, place))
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


def spike(car, key, axis, path, wide, tip, tall, side=1, both=False, lift=0.0):
    """One arm of a V: ridged, laid along the body, `wide` and `tall` at its root and running to a point.
    The path is in the two coordinates other than `axis`."""
    path = np.asarray(path, float)
    p, n = on(axis, side, np.abs(path[:, 0]) if axis else path[:, 0], path[:, 1])
    flip = np.where(path[:, :1] < 0, -1.0, 1.0) * [1, 0, 0] + [0, 1, 1] if axis else np.ones(3)
    p, n = p * flip, n * flip
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    k = np.linspace(0, 1, len(p))[:, None]
    w, h = wide + (tip - wide) * k, tall + (0.06 - tall) * k ** 1.2
    out = np.cross(t, n)
    prof = [(-0.5, -0.12), (-0.5, 0.0), (-0.27, 0.72), (0.0, 1.0), (0.27, 0.72), (0.5, 0.0), (0.5, -0.12)]
    grid = np.stack([p + lift * k * n + a * w * out + np.where(b < 0, b, b * h) * n for a, b in prof], 1)
    car.add(key, grid_tris(grid), *(grid_tris(np.stack([np.broadcast_to(g.mean(0), g.shape), g])) for g in (grid[0], grid[-1])), both=both)


def eight(car, key, at, axes, tall, both=False, deep=0.0):
    ex, ey, en = axes
    for y, r in ((0.27 * tall, 0.19 * tall), (-0.19 * tall, 0.25 * tall)):
        a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
        ring = at + r * np.cos(a)[:, None] * ex * 0.82 + (y + r * np.sin(a)[:, None]) * ey
        car.add(key, molding(ring, np.broadcast_to(en, ring.shape), 0.12 * tall, deep or 0.10 * tall, closed=True, rows=7), both=both)


def raised(poly, low, high, place, step=0.35):
    """A flat outline, holes and all, stood up from `low` to `high`; place(u, v, h) puts it on the car."""
    import mapbox_earcut
    tris = []
    for g in getattr(poly, 'geoms', [poly]):
        g = shapely.segmentize(shapely.geometry.polygon.orient(g.simplify(0.004)), step)
        rings = [np.array(r.coords)[:-1] for r in (g.exterior, *g.interiors)]
        flat = np.vstack(rings)
        idx = mapbox_earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        a, b, c = flat[idx].transpose(1, 0, 2)
        turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        idx = np.where(turn[:, None] > 0, idx, idx[:, ::-1])
        tris.append(place(flat[:, 0], flat[:, 1], high)[idx])
        for r in rings:
            tris.append(grid_tris(np.stack([place(r[:, 0], r[:, 1], high), place(r[:, 0], r[:, 1], low)]), closed_u=True))
    return np.concatenate(tris)


def laid(axis, side, at, end=1, turn=0.0):
    """A place() for something lying on the body and following its curve, centered `at` in the
    two coordinates other than `axis`. It reads left to right from outside the car."""
    def surface(a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        if axis == 0:
            p, n = on(0, 1, a, b)
            return p * [side, 1, 1], n * [side, 1, 1]
        s = np.where(a < 0, -1.0, 1.0)[..., None] * [1, 0, 0] + [0, 1, 1]
        p, n = on(axis, end if axis != 0 else 1, np.abs(a), b)
        return p * s, n * s
    p, n = surface([at[0]], [at[1]])
    ex, ey, en = basis(n[0])
    ex, ey = ex * math.cos(turn) + ey * math.sin(turn), ey * math.cos(turn) - ex * math.sin(turn)
    keep = [i for i in range(3) if i != axis]

    def place(u, v, h):
        q = p[0] + np.outer(u, ex) + np.outer(v, ey)
        return surface(q[:, keep[0]], q[:, keep[1]])[0] + h * en
    return place


## The factory's lettering, drawn from photos as pen strokes: x to the right, 1 high to the top of
## the small letters. Each is (strokes, where the next letter starts).
PEN = {
    'S': ([[(-0.95, 0), (-0.1, 0), (0.12, 0.15), (0.1, 0.5), (-0.28, 1.1), (-0.25, 1.42), (0.1, 1.64), (1.0, 1.8)]], 1.15),
    'C': ([[(1.5, 1.7), (0.6, 1.62), (0.18, 1.3), (0.0, 0.6), (0.06, 0.15), (0.3, 0)]], 1.75),
    't': ([[(0, 0), (0, 1.9)], [(-0.5, 1.15), (0.5, 1.15)]], 1.0),
    'u': ([[(0, 1), (0, 0)], [(0.68, 1), (0.68, 0)]], 1.55),
    'd': ([[(0.7, 0.95), (0.18, 0.95), (0, 0.75), (0, 0)], [(0.7, 0), (0.7, 2.0)]], 1.6),
    'e': ([[(-0.25, 0), (0.55, 0.5), (0.5, 0.92), (0.25, 1.0), (0.02, 0.8), (0.02, 0.2), (0.2, 0)]], 1.45),
    'b': ([[(0, 2.0), (0, 0)], [(0, 0.95), (0.5, 0.95), (0.68, 0.75), (0.68, 0)]], 1.6),
    'a': ([[(0.7, 0), (0.7, 0.95), (0.18, 0.95), (0, 0.75), (0, 0)]], 1.55),
    'k': ([[(0, 0), (0, 2.0)], [(0.0, 0.42), (0.68, 1.0)], [(0.2, 0.58), (0.68, 0)]], 1.5),
    'r': ([[(0, 0), (0, 1)], [(0, 0.7), (0.22, 0.98), (0.6, 0.92)]], 1.3),
    'o': ([[(0, 0), (0, 0.75), (0.18, 0.97), (0.55, 0.97), (0.7, 0.75), (0.7, 0)]], 1.55),
    'm': ([[(0, 0), (0, 1)], [(0, 0.95), (0.5, 0.95), (0.62, 0.8), (0.62, 0)], [(0.62, 0.95), (1.12, 0.95), (1.24, 0.8), (1.24, 0)]], 2.05),
    'n': ([[(0, 0), (0, 1)], [(0, 0.95), (0.55, 0.95), (0.7, 0.8), (0.7, 0)]], 1.55),
}


def stroke(points, wide):
    return LineString(points).buffer(wide / 2, quad_segs=3, join_style='round')


def script(word, tall, long, pen, slant=0.3, wide=1.25, tail=0.9):
    """A word joined along its foot: small letters `tall` high and set `wide` times as wide, spaced out
    to be `long`, centered."""
    starts = np.cumsum([0.0] + [PEN[ch][1] for ch in word])
    ends = lambda gap: (starts[-1] - 1.3 + tail + gap * (len(word) - 1) + (0.95 if word[0] == 'S' else 0)) * tall * wide
    gap = max(0.0, (long - ends(0)) / ((len(word) - 1) * tall * wide))
    lines = [[(px + x + i * gap, py) for px, py in q] for i, (ch, x) in enumerate(zip(word, starts)) for q in PEN[ch][0]]
    lines.append([(0.0, 0.0), (starts[-1] - 1.3 + tail + gap * (len(word) - 1), 0.0)])
    made = shapely.union_all([stroke([((px + slant * py) * tall * wide, py * tall) for px, py in q], pen) for q in lines])
    return shapely.affinity.translate(made, -(made.bounds[0] + made.bounds[2]) / 2, 0)


def commander():
    """The trunk lid's "Commander", traced from a photo square on to it: a long swept C whose foot runs
    on under the other letters, with two barbs below. In inches, its foot on y = 0."""
    sweep = [(484, 100, 15), (440, 124, 24), (380, 158, 31), (300, 206, 38), (235, 254, 45), (180, 306, 53), (146, 354, 59), (133, 394, 61), (152, 428, 58), (200, 440, 50),
             (330, 438, 44), (500, 427, 40), (700, 414, 38), (850, 404, 36), (1000, 395, 31), (1150, 386, 26), (1260, 378, 21), (1354, 368, 11)]
    c = np.array(sweep, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]
    c = np.stack([PchipInterpolator(s, c[:, i])(np.linspace(0, s[-1], 90)) for i in range(3)], 1)
    made = [shapely.MultiPoint([a[:2], b[:2]]).convex_hull.buffer((a[2] + b[2]) / 4, 8) for a, b in zip(c[:-1], c[1:])]
    made += [Polygon([(808, 398), (872, 436), (884, 498), (910, 500), (920, 440), (962, 392)]), Polygon([(1095, 384), (1158, 424), (1170, 482), (1195, 482), (1204, 422), (1244, 374)])]
    letters = [(312, 'o'), (432, 'm'), (602, 'm'), (778, 'a'), (884, 'n'), (985, 'd'), (1094, 'e'), (1190, 'r')]
    for x0, ch in letters:
        for q in PEN[ch][0]:
            foot = lambda x: np.interp(x, c[:, 0][30:], c[:, 1][30:])
            made.append(stroke([(x0 + 88 * (px + 0.10 * py), foot(x0 + 88 * px) - 100 * py) for px, py in q], 25))
    whole = shapely.union_all(made)
    k = 1 / 189.0
    return shapely.affinity.affine_transform(whole, [k, 0, 0, -k, -722 * k, 440 * k])


def facing_out(tris, axis):
    """Turns triangles to face away from a line of points."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    c = tris.mean(1)
    near = axis[np.argmin(((c[:, None] - axis[None]) ** 2).sum(2), 1)]
    return np.where(((c - near) * n).sum(1)[:, None, None] > 0, tris, tris[:, ::-1])


def emblem(car, node, end, crotch, tip, foot, wide, tall):
    """The V-8 on the hood and the trunk lid."""
    for s in (1, -1):
        spike(car, node + 'chrome', 2, np.linspace(crotch, (s * tip[0], tip[1]), 16), wide, 0.14, 0.42, side=end)
    spike(car, node + 'chrome', 2, np.linspace((0, crotch[1] + 0.12), (0, foot), 16), wide * 0.86, 0.08, 0.44, side=end)
    place = laid(2, 1, (0.0, crotch[1]), end=end)
    car.add(node + 'gold', raised(shapely.affinity.scale(Polygon([(-0.78, 0.66), (-0.7, 0.34), (-0.35, 0.18), (0, 0.13), (0.35, 0.18), (0.7, 0.34), (0.78, 0.66), (0.35, 0.56), (0, 0.42), (-0.35, 0.56)]), wide / 1.3, wide / 1.3, origin=(0, 0)), 0.2, 0.52, place, step=9))
    foot_of_8 = crotch[1] + (0.85 if end > 0 else 0.6)
    p, n = on(2, end, [0.0], [foot_of_8 + 0.45 * tall * (1.0 if end > 0 else 0.8)])
    eight(car, node + 'gold', p[0] + 0.03 * n[0], basis(n[0]), tall, deep=0.16)


def nose(car):
    # A grille opening: its frame, the well behind it, the bar with the name, the parking lamp.
    ring = evenly(np.c_[grille_shape(), np.zeros(len(grille_shape()))], True, 0.35)
    p, n = on(2, 1, ring[:, 0], ring[:, 1])
    p, n = smoothed(p, True, 4), smoothed(n, True, 8)
    middle = p.mean(0)
    car.add('chrome', molding(p, n, 1.15, 0.42, closed=True, rows=11), both=True)
    lip = p + 0.10 * (middle - p) * [1, 1, 0] / np.linalg.norm((middle - p)[:, :2], axis=1, keepdims=True) * 5
    car.add('chrome', grid_tris(np.stack([p + 0.1 * n, lip + [0, 0, -0.9]]), closed_u=True), both=True)
    car.add('dark', wall(lip + [0, 0, -0.9], np.array([0, 0, -2.6]), True), both=True)
    u, w = np.meshgrid(np.linspace(2.5, 34.5, 60), np.linspace(18.6, 25.6, 12))
    g, _ = on(2, 1, u, w)
    car.add('dark', grid_tris(g + [0, 0, -2.6]), both=True)
    # The bar: round nosed at its inner end, swelling at the outer one to hold the parking lamp. The
    # name stands along its top.
    x = np.r_[6.2 + 0.5 * (1 - np.cos(np.linspace(0, math.pi / 2, 12))), np.linspace(6.9, 25.9, 80)]
    q, _ = on(2, 1, x, np.full(92, 21.4))
    q = np.c_[x, 21.32 + 0.012 * (x - 6), np.polyval(np.polyfit(x, q[:, 2], 3), x) - 1.15]
    swell = np.clip((x - 23.2) / 1.3, 0, 1)
    r = (0.47 + 0.45 * swell * swell * (3 - 2 * swell)) * np.sqrt(1 - np.clip(1 - (x - 6.2) / 0.5, 0, 0.9999) ** 2)
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    ring = lambda q, r, deep=1.15: q[:, None] + np.multiply.outer(r, np.stack([0 * a, np.sin(a), deep * np.cos(a)], 1))
    car.add('chrome', facing_out(grid_tris(ring(q, r), closed_u=True), q), both=True)
    for sign, word in ((-1, 'Studebaker'), (1, 'Commander')):
        name = script(word, 0.46, 15.2, 0.125, slant=0.35, wide=1.5, tail=1.2)
        ex = np.array([1.0, 0, 0])
        mid = 15.4

        def place(u, v, h, sign=sign, mid=mid):
            at = mid + sign * u
            y, z = np.interp(at, x, q[:, 1]), np.interp(at, x, q[:, 2])
            return np.stack([sign * at, y + 0.30 + v, z + 0.38 + h], 1)
        car.add('chrome', raised(name, -0.12, 0.16, place))
    # The parking lamp, a ribbed bullet in the bar's end.
    x = 25.9 + 4.9 * (1 - np.cos(np.linspace(0, math.pi / 2, 26)) ** 1.0)
    far, _ = on(2, 1, np.minimum(x, 31.2), np.full(26, 21.4))
    r = 0.93 * np.sqrt(np.clip(1 - ((x - 25.9) / 4.9) ** 2.4, 0, 1)) * (1 + 0.012 * np.cos(np.arange(26) * math.pi))
    c = np.c_[x, 21.55 - 0.03 * (x - 25.9), np.minimum(far[:, 2] - 0.95, far[0, 2] - 0.95)]
    car.add('lens', facing_out(grid_tris(ring(c, r), closed_u=True), c), both=True)
    car.add('chrome', blob((0.9, 0.42, 0.42), c[9] * 1.0, e=(1, 1), nu=16, nv=10), both=True)

    # Headlights: a deep rim that reaches further forward at its top, lens and bowl.
    o = np.array([*shape.LAMP, shape.LAMP_Z])
    lean = lambda m: m + (m[..., 1:2] - o[1]) * np.array([0, 0, 0.13]) * np.clip((m[..., 2:] - o[2] + 1.5) / 1.5, 0, 1)
    rim = [(3.52, -0.6), (3.56, 0.0), (3.72, 0.55), (4.02, 0.82), (4.38, 0.74), (4.64, 0.35), (4.76, -0.3), (4.78, -1.4)]
    car.add('chrome', lean(revolve(rim, (o, (0, 0, 1), (1, 0, 0)), 64)), both=True)
    a = np.linspace(0, 1, 9)
    car.add('lens', lean(revolve([(3.55 * math.sin(s * math.pi / 2), -0.35 + 0.95 * math.cos(s * math.pi / 2)) for s in a], (o, (0, 0, 1), (1, 0, 0)), 48)), both=True)
    car.add('chrome', revolve([(3.55 * math.sin(s * math.pi / 2), -2.6 + 2.2 * (1 - math.cos(s * math.pi / 2))) for s in a], (o, (0, 0, 1), (1, 0, 0)), 48), both=True)
    car.add('chrome', blob((0.5, 0.5, 0.6), o + [0, 0, -1.6], e=(1, 1), nu=16, nv=10), both=True)

    # The V-8 on the nose: a V with a long foot, a gold 8 over it and a gold inset in its crotch.
    crotch = (0.0, 27.5)
    emblem(car, 'hood:', 1, crotch, (4.6, 29.5), 24.8, 1.3, 2.0)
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


def bumper_bar(path, top, low, bulge, prof):
    """A pressed bar along a plan path [(x, z)], its edges' heights given along it. The profile is
    (out, up): out in bulges ahead of the path, or inches behind it; up from its bottom to its top."""
    d = np.gradient(path, axis=0)
    out = np.stack([-d[:, 1], d[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    rows = []
    for o, h in shape.dense(prof, 45):
        q = path + out * (np.where(o > 0, o * bulge, o)[:, None])
        rows.append(np.stack([q[:, 0], low + (top - low) * h, q[:, 1]], 1))
    return np.array(rows).transpose(1, 0, 2)


def swept(path, wide, deep, power=2.4, n=24):
    """A bar of rounded-square section along a path in a plane of constant z: `wide` in that plane,
    `deep` along z."""
    t = np.gradient(path, axis=0)
    t[:, 2] = 0
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = (np.sign(f(a)) * np.abs(f(a)) ** (2 / power) for f in (np.cos, np.sin))
    grid = path[:, None] + c[None, :, None] * side[:, None] * wide[:, None, None] / 2 + s[None, :, None] * np.array([0, 0, 1.0]) * deep[:, None, None] / 2
    return facing_out(grid_tris(grid, closed_u=True), path)


def bolts(car, key, grid, spots):
    """Oval bolt heads on a bumper's face, each at (how far along, how far up its section)."""
    n = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
    for u, v in spots:
        i, j = int(u * (len(grid) - 1)), int(v * (grid.shape[1] - 1))
        m = n[i, j] / np.linalg.norm(n[i, j])
        along = np.gradient(grid[:, j], axis=0)[i]
        along /= np.linalg.norm(along)
        m = m if m @ (grid[i, j] - [0, 0, 0]) * 1 > 0 else -m
        car.add(key, blob((0.62, 0.36, 0.26), grid[i, j], np.stack([along, np.cross(m, along), m], 1), e=(1, 1), nu=20, nv=10))


def bumpers(car):
    # Front: a bar with a V in plan to match the nose, round to the wheel arches.
    half = spline([(0, 91.0), (5, 90.4), (12, 88.9), (20, 87.3), (27, 85.2), (31.2, 83.2), (33.7, 80.9), (34.5, 78.6), (34.8, 76.2)], 70)
    full = np.vstack([half[::-1] * [-1, 1], half[1:]])
    s = np.abs(np.linspace(-1, 1, len(full)))
    prof = [(-1.05, 1.0), (-0.12, 1.0), (0.34, 0.955), (0.72, 0.82), (0.93, 0.66), (1.0, 0.50), (1.0, 0.24), (0.86, 0.08), (0.42, 0.0), (-0.9, 0.0)]
    g = bumper_bar(full, 19.1 + 0.6 * s ** 5, 13.8 + 1.0 * s ** 4, np.full(len(full), 1.3), prof)
    g[..., 2] += 0.45 * np.clip((s - 0.9) / 0.1, 0, 1)[:, None] * (15.5 - g[..., 1]) * 0.5       # its ends lean
    car.add('bumper_front:chrome', facing_out(grid_tris(g), np.c_[full[:, 0], np.full(len(full), 16.4), full[:, 1] - 0.6]))
    bolts(car, 'bumper_front:chrome', g, [(0.09, 0.62), (0.91, 0.62), (0.22, 0.62), (0.78, 0.62)])
    # The two guards: narrow from the front, deep from the side.
    at = np.interp(10.0, half[:, 0], half[:, 1])
    rows = [(19.5, 0.05, 0.6, 0.8), (19.4, 0.40, 0.0, 1.7), (19.0, 0.72, -0.4, 2.8), (18.2, 0.95, -0.7, 3.8), (16.8, 1.08, -0.8, 4.5), (15.4, 1.10, -0.7, 4.7),
            (14.2, 1.05, -0.4, 4.3), (13.2, 0.88, 0.1, 3.5), (12.5, 0.55, 0.8, 2.7), (12.2, 0.05, 1.4, 1.9)]
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    c, k = (np.sign(f(a)) * np.abs(f(a)) ** 0.82 for f in (np.sin, np.cos))
    guard = shape.dense(rows, 34)
    guard = np.stack([np.stack([10.0 + w * c, np.full(28, y), at + (b + f) / 2 + (f - b) / 2 * k], 1) for y, w, b, f in guard])
    car.add('bumper_front:chrome', facing_out(grid_tris(guard, closed_u=True), guard.mean(1)), both=True)

    # Rear: a flat slanting face over a rolled lip, dipping under the lamps where it turns the corner.
    half = spline([(0, -103.9), (8, -103.8), (16, -103.5), (23, -103.2), (27.5, -103.3), (30.4, -102.9), (32.1, -101.6), (32.7, -100.2), (32.8, -98.8)], 70)
    full = np.vstack([half[1:][::-1], half * [-1, 1]])
    x = np.abs(full[:, 0])
    k = np.clip((x - 24) / 6, 0, 1)
    k = k * k * (3 - 2 * k)
    prof = [(-0.9, 1.0), (0.05, 1.0), (0.34, 0.965), (0.50, 0.87), (0.70, 0.55), (0.84, 0.34), (0.98, 0.21), (1.0, 0.13), (0.84, 0.04), (0.45, 0.0), (-0.9, 0.02)]
    g = bumper_bar(full, 21.2 + 0.6 * np.clip(x / 24, 0, 1) ** 2 - 0.5 * k, 16.5 + 0.3 * np.clip(x / 20, 0, 1) - 0.7 * k, np.full(len(full), 1.35), prof)
    car.add('bumper_rear:chrome', facing_out(grid_tris(g), np.c_[full[:, 0], np.full(len(full), 18.8), full[:, 1] + 0.6]))
    bolts(car, 'bumper_rear:chrome', g, [(0.035, 0.68), (0.965, 0.68), (0.2, 0.68), (0.8, 0.68)])
    # Its guards are the ends of one bar that runs over the plate and turns down either side of it.
    path = np.array([(0, 20.75, -105.15, 1.15, 1.7), (4.6, 20.75, -105.15, 1.2, 1.8), (6.8, 20.65, -105.2, 1.5, 2.1), (8.3, 19.9, -105.3, 2.2, 2.6), (9.0, 18.5, -105.35, 2.7, 3.0),
                     (9.15, 16.9, -105.25, 2.85, 3.2), (9.1, 15.4, -104.9, 2.6, 3.0), (9.0, 14.3, -104.4, 1.9, 2.2), (8.95, 13.75, -104.1, 1.0, 1.2), (8.93, 13.55, -104.0, 0.1, 0.1)])
    path = shape.dense(path, 60)
    path = np.vstack([path[1:][::-1] * [-1, 1, 1, 1, 1], path])
    car.add('bumper_rear:chrome', swept(path[:, :3], path[:, 3], path[:, 4]))
    # The plate's lamps, inside the guards.
    car.add('bumper_rear:chrome', revolve([(0.0, 1.5), (0.35, 1.42), (0.62, 1.15), (0.74, 0.7), (0.76, 0.0)], (np.array([7.9, 16.3, -105.2]), (-1, 0, 0), (0, 1, 0)), 20), both=True)


def tail(car):
    # The red lens in the end of each fender, in three panes, with a chrome rim and three screws.
    lens = rounded([(28.72, 22.4), (30.65, 22.4), (31.1, 25.0), (31.12, 27.6), (30.8, 29.0), (30.15, 29.7), (29.5, 29.0), (29.0, 27.6), (28.8, 25.0)], 0.38)
    ring = evenly(smoothed(evenly(np.c_[lens, np.zeros(len(lens))], True, 0.15), True, 12), True, 0.25)
    flat = np.polyfit(ring[:, 1], on(2, -1, ring[:, 0], ring[:, 1])[0][:, 2], 1)      # it is flat, whatever the fender does
    back = lambda y: np.polyval(flat, y)
    p = np.c_[ring[:, 0], ring[:, 1], back(ring[:, 1])]
    c = p.mean(0)
    rows = [p + [0, 0, 0.5], p + [0, 0, -0.12]] + [p * [1 - k, 1 - k, 1 - k] + c * k + [0, 0, h] for k, h in ((0.12, -0.20), (0.45, -0.27), (1.0, -0.30))]
    car.add('red', facing(grid_tris(np.array(rows), closed_u=True), (0, 0, -1)), both=True)
    # Its housing slips over the fender's end: round the lens, then forward along the fender, furthest
    # at its foot and hardly at all on the inner side.
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    way = np.c_[t[:, 1], -t[:, 0]] / np.hypot(t[:, 0], t[:, 1])[:, None]
    way = smoothed(np.c_[way, 0 * way[:, :1]], True, 10)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    way = way * np.sign((way * (p - c)).sum())
    thick = 1 + 0.75 * np.clip(way[:, 1:2], 0, 1) ** 2
    rows = [p + way * d * thick + [0, 0, h] for d, h in ((-0.02, 0.4), (0.0, -0.10), (0.08, -0.25), (0.22, -0.32), (0.38, -0.28), (0.52, -0.12), (0.58, 0.12))]
    front = np.interp(rows[-1][:, 1], [21.9, 26.8, 30.4], [-99.0, -100.7, -101.9])
    side = np.clip((way[:, 0] + 0.5) / 0.7, 0, 1)
    front = np.where(side < 1, rows[-1][:, 2] + 1.0, front) * (1 - side) + front * side
    push = np.where(way[:, 1:2] < 0, [1.0, 0, 0], way) * np.clip((way[:, 0:1] + 0.25) / 0.5, 0, 1) * np.clip((way[:, 1:2] + 0.85) / 0.3, 0, 1)
    for k in np.linspace(0.08, 1, 12):
        q = rows[6].copy()
        q[:, 2] += (front - q[:, 2]) * k
        for _ in range(10):
            q += push * np.clip(0.12 - field(*q.T), 0, 0.3)[:, None]
        rows.append(q)
    rows.append(rows[-1] - push * 0.3)
    car.add('chrome', grid_tris(np.array(rows), closed_u=True), both=True)
    for y, x0, x1 in ((24.8, 28.95, 30.9), (27.4, 29.1, 30.95)):
        car.add('red', tube(np.array([[x0, y, back(y) - 0.24], [(x0 + x1) / 2, y, back(y) - 0.31], [x1, y, back(y) - 0.24]]), 0.09, 8), both=True)
    for x, y in ((30.13, 29.1), (29.12, 22.85), (30.4, 22.85)):
        car.add('chrome', blob((0.15, 0.15, 0.1), np.array([x, y, back(y) - 0.21]), e=(1, 1), nu=12, nv=8), both=True)
    # The V on the trunk lid, the lock, and the names.
    emblem(car, 'trunk:', -1, (0.0, 30.9), (3.35, 32.4), 29.3, 0.95, 1.75)
    car.add('trunk:chrome', raised(commander(), -0.15, 0.24, laid(2, 1, (-19.1, 29.1), end=-1, turn=math.radians(-2.5))))
    p, n = on(2, -1, [0.0], [26.4])
    car.add('trunk:chrome', revolve([(0.0, 0.62), (0.34, 0.6), (0.42, 0.5), (0.44, 0.2), (0.62, 0.16), (0.9, 0.12), (1.0, 0.02), (1.02, -0.1)], (p[0], n[0], (1, 0, 0)), 32))
    ex, ey, en = basis(n[0])
    for s in (1, -1):       # its thumb wings
        car.add('trunk:chrome', blob((0.42, 0.13, 0.16), p[0] + 0.36 * en + s * (0.78 * ex + 0.12 * ey), np.stack([ex, ey, en], 1), e=(0.8, 0.8), nu=16, nv=10))
    place = laid(2, 1, (0.0, 23.75), end=-1)
    frame = Polygon([(-9.75, -0.42), (-9.3, 0.42), (-9.0, 0.62), (9.0, 0.62), (9.3, 0.42), (9.75, -0.42), (9.55, -0.66), (0, -0.78), (-9.55, -0.66)])
    field_ = Polygon([(-9.45, -0.40), (-9.08, 0.32), (9.08, 0.32), (9.45, -0.40), (0, -0.54)])
    car.add('trunk:chrome', raised(frame.difference(field_), -0.2, 0.42, place), raised(frame, -0.2, 0.2, place))
    car.add('trunk:dark', raised(field_, 0.1, 0.33, place))
    car.add('trunk:chrome', raised(Polygon([(-9.1, 0.5), (-8.8, 0.95), (8.8, 0.95), (9.1, 0.5)]), -0.3, 0.34, place))
    face = FontProperties(family='DejaVu Sans', weight='bold')
    for i, ch in enumerate('STUDEBAKER'):
        loops = [Polygon(q) for q in TextPath((0, 0), ch, size=10, prop=face).to_polygons() if len(q) > 3]
        letter = loops[0]
        for q in loops[1:]:
            letter = letter.symmetric_difference(q)
        lo, base, hi, tall = letter.bounds
        letter = shapely.affinity.affine_transform(letter, [0.62 / 7.3, 0, 0, 0.62 / 7.3, -(lo + hi) / 2 * 0.62 / 7.3 + 8.1 * (2 * i / 9 - 1), -(base + tall) / 2 * 0.62 / 7.3 - 0.05])
        car.add('trunk:white', raised(letter, 0.25, 0.37, place, step=9))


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
