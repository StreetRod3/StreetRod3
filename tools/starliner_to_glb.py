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
import subprocess
import sys
import tempfile

import numpy as np
import shapely
import shapely.affinity
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from scipy.interpolate import CubicSpline, PchipInterpolator
from shapely.geometry import LineString, Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_starliner_grille as grille  # noqa: E402
import starliner_bay as bay  # noqa: E402
import starliner_interior as interior  # noqa: E402
import starliner_shape as shape  # noqa: E402
import starliner_trunk as boot  # noqa: E402
import starliner_under as under  # noqa: E402
from challenger_interior import blob, grid_tris, prism, revolve, rounded_rect, tube  # noqa: E402
from impala_dash import FACE_LIFT, NEEDLE_LIFT, face_mesh, pod_basis  # noqa: E402
from starliner_shape import cut, edges, field, gradient, inside, line, smax  # noqa: E402
from studebaker_dash import _needle, quaternion  # noqa: E402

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
    'silver': ((0.42, 0.42, 0.42), 0.35, 0.45, 1.0),
    'dark': ((0.012, 0.012, 0.012), 0.0, 0.85, 1.0),
    'fins': ((0.030, 0.030, 0.030), 0.4, 0.55, 1.0),
    'rubber': ((0.018, 0.018, 0.018), 0.0, 0.7, 1.0),
    'glass': ((0.80, 0.90, 0.88), 0.0, 0.03, 0.16),
    'lens': ((0.93, 0.95, 0.97), 0.0, 0.08, 0.35),
    'lamp': ((0.93, 0.92, 0.87), 0.0, 0.03, 0.25),
    'reflector': ((0.74, 0.69, 0.59), 1.0, 0.35, 1.0),
    'white': ((0.86, 0.86, 0.83), 0.0, 0.4, 1.0),
    'red': ((0.42, 0.006, 0.010), 0.0, 0.12, 1.0),
} | interior.MATERIALS | under.MATERIALS | bay.MATERIALS | boot.MATERIALS

## Openings, drawn in the view named; y is up in all of them.
SCREEN = [(0, 44.1), (6, 43.95), (12, 43.5), (18, 42.95), (24, 42.15), (25.9, 41.95), (26.3, 42.6), (25.8, 46.0), (24.95, 49.8), (24.35, 51.9), (23.5, 52.75),
          (21.8, 53.15), (17, 53.7), (10, 54.15), (0, 54.4)]                    # front (x, y), right half mirrored: the outside of its rubber
WINDOW = [(14.9, 39.3), (15.2, 40.9), (14.2, 42.5), (12.5, 44.5), (7.8, 48.8), (4.2, 51.7), (3.2, 52.15), (1.5, 52.25), (-8, 51.95), (-16, 51.35), (-25, 50.45),
          (-30.3, 49.55), (-33.2, 48.45), (-34.8, 47.1), (-35.2, 45.8), (-34.6, 43.5), (-32.9, 39.7), (-31.7, 36.95), (-20.6, 37.3), (-3.5, 38.3), (8, 38.9)]  # side (z, y)
GUTTER = [(4.6, 54.0), (-0.7, 53.75), (-8, 53.27), (-16, 52.55), (-25, 51.6), (-30.6, 50.7), (-34.0, 49.5), (-36.0, 48.1), (-36.7, 46.6), (-36.2, 44.3), (-34.4, 40.3), (-32.9, 36.9)]
HEADER = [(0, 55.4, 3.9), (8.9, 55.2, 3.6), (16, 54.85, 3.2), (21.5, 54.45, 2.8), (25.0, 54.05, 2.9)]      # the gutter over the windshield (x, y, z)
## The rear window, to the outside of its chrome: from behind (x, y) its top and bottom, and from the side (y, z) its front edge.
BACK_TOP = line((0, 51.9), (7.5, 51.9), (14.5, 51.6), (18.9, 51.1), (22.2, 50.0), (24.4, 48.3), (26, 46.0), (29, 41.0))
BACK_SILL = line((0, 41.6), (7, 41.5), (14, 41.1), (19, 40.4), (21.5, 39.7), (23.6, 38.7), (25.5, 38.0), (27.3, 37.75), (30, 37.7))
BACK_EDGE = line((37, -46.0), (37.9, -44.4), (38.4, -42.4), (39.3, -41.3), (40.5, -40.75), (42, -41.0), (43.5, -41.5), (46, -42.4), (48.3, -43.4), (50, -43.9), (53, -44.6))
BELT = line((19, 39.6), (12, 38.5), (-3.4, 37.5), (-20.5, 36.75), (-34, 36.45))     # it falls toward the back
BAND = line((0, 26.0), (7, 25.7), (12, 25.1), (17, 23.5), (23.5, 20.8), (27.1, 18.9), (28.3, 17.0), (29, 15.0))       # from above, the front of the chrome at the windshield's foot
DOOR = [(24.5, 12.6), (24.5, 34.0), (24.1, 35.9), (23.1, 37.1), (21.6, 38.1), (19.5, 38.9), (17.0, 39.7), (17.0, 46), (-22.3, 46), (-22.3, 12.6)]
VENT = (31.2, 21.95, 3.95, 8.4)      # side: middle z, y, width, height
FUEL = (-88.4, 26.45, 6.7, 5.7)
HOOD_SIDE = line((20, 28.6), (27, 28.3), (33.6, 27.5), (42, 26.4), (52, 25.2), (63, 24.0), (71, 23.1), (75, 22.65), (77.4, 22.32), (79, 22.07), (80.2, 21.88), (81.6, 21.72), (83.4, 21.54), (84.6, 21.45))
HOOD_BACK = line((0, 31.7), (6, 31.4), (14, 30.4), (20, 29.0), (24, 28.2), (28.5, 27.2))
LID_SIDE = line((-65, 25.55), (-76, 24.8), (-87, 24.0), (-97, 23.5), (-102, 23.35))
LID_FRONT = line((0, -65.9), (6, -65.8), (12, -65.6), (17, -65.1), (21, -64.8), (25.6, -65.0))
BLADE = line((-37, 30.2), (-55, 29.8), (-75, 29.3), (-101, 29.0))
ROCKER = 11.9
APRON = line((0, 10.4), (6, 10.55), (12.6, 10.8), (21, 11.15), (27, 11.4), (30.5, 11.6), (36, 11.8))      # from the front, the lower edge under the bumper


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
    width, height = (np.broadcast_to(q, k)[:, None, None] for q in (width, height))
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
        self.frames = {}        # a node that turns: its origin and axes
        self.pods = []
        self.prints = []        # meshes with a picture that repeats: name, triangles, normals, uv, PNG, roughness
        self.raised, self.script = raised, script

    def add(self, key, *meshes, both=False):
        for m in meshes:
            self.parts.setdefault(key, []).append(m)
            if both:
                self.parts[key].append(mirrored(m))

    def skin(self, key, v, t, off=0.0, both=True):
        """Part of the car's own surface, shaded by the shape itself, not its triangles."""
        # On the centerline the slope is taken just beside it, so the crease in the hood stays crisp.
        n = gradient(np.c_[np.maximum(v[:, 0], 0.06), v[:, 1:]])[0]
        self.add(key, ((v + off * n * np.where(v[:, :1] < 1e-4, [0, 1, 1], 1))[t], n[t]), both=both)

    def openings(self, v, t, test, gap=0.5, least=2.0, whole=False):
        """The mesh's open edges that pass `test`: even points and normals, closed or not."""
        for run, closed in edges(v, t):
            p = v[run]
            ok = test(p)
            if not ok.any():
                continue
            if whole:           # the ends on the centerline belong to it, so nothing is missing there
                ok |= (p[:, 0] < 1e-4) & (np.roll(ok, 1) | np.roll(ok, -1))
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


def panel(car, key, v, t, d_of, depth=0.7, way=None, gap=GAP, lined=True, dark=True):
    """Takes a panel out of a mesh, a gap all round it, and gives both sides an edge that
    turns in. d_of(points) is positive inside the panel. Returns what is left, which gets no dark
    lining when it is not `lined`, for where something else is behind its edge. Without `dark`
    neither side does."""
    d = d_of(v)
    piece, _ = cut(v, t, d - gap)
    _, rest = cut(v, t, d + gap)
    car.skin(key, *piece)
    for mesh, name in ((piece, key), (rest, 'paint')):
        for p, n, closed in car.openings(*mesh, lambda q: np.abs(d_of(q)) < gap * 1.6):
            car.add(name, wall(p, -depth * n, closed), both=True)
            if dark and (lined or name == key):
                car.add('dark', wall(p - depth * n, -0.5 * n, closed), both=True)
    return rest


def grille_shape(more=0.0):
    """The hole in the skin for a grille. Along the top and the inner end the hood's edge leaves a
    dark gap round the frame. The fender sits tight against it, with the hole's edge underneath."""
    edge, under = (grille.on_car(grille.across(t)) for t in (0.0, 0.3))
    o, under = edge[:, :2], under[:, :2]
    way = o - under
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    show = np.clip(1.4 * way[:, 1] - 0.9 * way[:, 0], 0, 1) * np.clip(hood(edge) / 0.12 + 0.5, 0, 1)
    return under + (o + (0.17 + more) * way - under) * show[:, None]


def shell(car):
    """The skin: glass, roof, doors, hood, trunk lid and what is left."""
    v, t = shape.surface(STEP)
    # The windshield, the rear window, and the door and quarter windows, one opening with a bar between.
    screen = rounded(SCREEN + [(-x, y) for x, y in SCREEN[-2:0:-1]], 0.5)
    windshield, (v, t) = split(v, t, inside(v[:, 0], v[:, 1], screen) - 0.2, v[:, 2] - 2.0)
    back, (v, t) = split(v, t, rear_glass(v) - 0.5, -36 - v[:, 2])
    side_window = rounded(WINDOW, 0.6)
    quarter, (v, t) = split(v, t, inside(v[:, 2], v[:, 1], side_window), v[:, 0] - 15)
    for pane, which in ((windshield, 'front'), (back, 'back'), (quarter, 'side')):
        car.skin('glass', *pane, off=-0.30)
        for p, n, closed in car.openings(*pane, lambda q: q[:, 0] > 1e-4, whole=True):
            both = p[:, 0].min() >= 0
            if which == 'back':
                car.add('chrome', molding(p, n, 1.0, 0.28, closed), both=both)
                car.add('rubber', molding(p - 0.34 * n, n, 1.7, 0.14, closed), both=both)
            else:
                car.add('rubber', molding(p, n, 0.62, 0.13, closed), both=both)
                car.add('rubber', molding(p - 0.34 * n, n, 1.2, 0.12, closed), both=both)
    # The rain gutter is one lip, from the foot of one side window over the windshield to the other,
    # with a tight corner over each pillar. A dark channel runs under it, and over the side windows
    # a bright strip below that.
    def lip(drop, side_drop):
        over = spline([(x, y - drop) for x, y, _ in HEADER], 60)
        a, m = on(2, 1, over[:, 0], over[:, 1])
        m = m * [1, 0.4, 1]
        side = spline(side_drop, 160)
        b, n = on(0, 1, side[:, 1], side[:, 0])
        a, m, b, n = a[a[:, 0] < 24.4], m[a[:, 0] < 24.4], b[b[:, 2] < 1.4], n[b[:, 2] < 1.4]
        k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([a, b]), axis=0), axis=1))]
        far = np.linspace(0, k[-1], int(k[-1] / 0.4))
        p, q = (np.stack([PchipInterpolator(k, c[:, i])(far) for i in range(3)], 1) for c in (np.vstack([a, b]), np.vstack([m, n])))
        # Carried round the corner on the skin itself.
        g = gradient(p)[0]
        p = p - field(*p.T)[:, None] * g
        p, q = (np.vstack([c[::-1] * [-1, 1, 1], c[1:]]) for c in (p, q))
        q = smoothed(q, False, 10)
        return smoothed(p, False, 4), q / np.linalg.norm(q, axis=1, keepdims=True)
    p, n = lip(0.0, GUTTER)
    front = np.clip((p[:, 2] - 0.5) / 4.0, 0, 1)
    car.add('roof', molding(p + (0.12 * (1 - front))[:, None] * n, n, 0.42, 0.42 + 0.20 * front, rows=11))
    p, n = lip(0.42, [(z - 0.2, y - 0.45) if z > -33 else (z + 0.55, y - 0.15) for z, y in GUTTER])
    car.add('dark', molding(p, n, 0.52, 0.055))
    ins = spline([(z - 0.3, y - 0.88) if z > -31 else (z + 0.75, y - 0.7) if z > -35 else (z + 0.95, y - 0.2) for z, y in GUTTER[1:]], 110)
    q, m = on(0, 1, ins[:, 1], ins[:, 0])
    car.add('chrome', molding(smoothed(q, False, 6), m, 0.36, 0.14), both=True)
    # The roof, down to the belt and to the chrome along the windshield's foot.
    belt = np.where(v[:, 2] > -33, BELT(v[:, 2]), np.interp(v[:, 2], [-43.0, -36.0, -33.0], [37.7, 37.2, 36.5]))
    d = np.minimum(np.minimum(v[:, 1] - belt, BAND(v[:, 0]) - 0.35 - v[:, 2]), np.maximum(v[:, 2] + 44.2, v[:, 1] - 43))
    top, rest = cut(v, t, d)
    car.skin('roof', *top)
    v, t = rest
    # The bottom edge, and the wheel arches.
    z, x = v[:, 2], v[:, 0]
    low = np.where(z > 70, np.maximum(APRON(x), line((72, 14.5), (76.6, 13.3), (80, 11.9), (82.5, 11.5), (92, 10))(z)), np.where(z < -70, np.interp(z, [-101.5, -98, -93.5, -85.5, -75], [17.6, 16.8, 15.7, 14.2, 12.9]), ROCKER))
    v, t = cut(v, t, v[:, 1] - low)[0]
    for arch in shape.ARCHES:
        ring = np.vstack([arch, [[arch[-1, 0], -2], [arch[0, 0], -2]]])
        _, (v, t) = split(v, t, inside(v[:, 2], v[:, 1], ring), v[:, 0] - 12)
    # The seam between the fender and the panel under the grille.
    patch = np.array([(31.0, 16.6), (33.6, 16.6), (33.6, 20.2), (31.0, 20.2)])
    corner, (v, t) = split(v, t, inside(v[:, 0], v[:, 1], patch), v[:, 2] - 70)
    car.skin('paint', *panel(car, 'paint', *corner, lambda q: q[:, 0] - 32.35))
    # Under the front bumper the apron is set back between its lower lip and the bumper.
    u = np.linspace(0, 26.6, 28)
    set_back = np.vstack([np.c_[u, APRON(u) + 0.6], [(27.9, 12.6), (27.9, 16.2)]])
    set_back = rounded(np.vstack([set_back, set_back[::-1] * [-1, 1]]), 0.5)
    _, (v, t) = split(v, t, inside(v[:, 0], v[:, 1], set_back), v[:, 2] - 70)
    for p, n, closed in car.openings(v, t, lambda q: (np.abs(inside(q[:, 0], q[:, 1], set_back)) < 0.1) & (q[:, 2] > 70)):
        car.add('paint', wall(p, np.array([0, 0, -2.4]), closed), both=True)
    u, w = np.meshgrid(np.linspace(0, 28.2, 50), np.linspace(0, 1, 6))
    g, m = on(2, 1, u, APRON(u) + 0.3 + (16.4 - APRON(u)) * w)
    car.add('paint', (grid_tris(g - [0, 0, 2.3]), grid_tris(m)), both=True)
    # A strip pressed out of it down the middle, with a rounded foot.
    k = np.linspace(0, 1, 24)
    y = 10.75 + 5.65 * k ** 1.6
    half = 0.54 * np.sqrt(1 - np.clip(1 - (y - 10.75) / 0.4, 0, 1) ** 2)
    rows = []
    for f, out in ((1, -0.02), (1, 0.16), (0.9, 0.25), (0, 0.27), (-0.9, 0.25), (-1, 0.16), (-1, -0.02)):
        g, _ = on(2, 1, half * f, y)
        rows.append(g + np.c_[0 * y, 0 * y, out - 2.3 + 0 * y])
    car.add('paint', grid_tris(np.array(rows)), both=True)
    # The chrome cap over each tail lamp: deep over the outer side and the top, a narrow edge inside.
    end = line((22.6, -99.3), (24.2, -99.75), (27.2, -100.45), (30.1, -101.15), (32, -101.8))(v[:, 1])
    edge = line((22.6, -101.4), (28, -102.0), (30, -102.2), (31, -101.9), (32, -101.8))(v[:, 1])
    out = shape.outward(v[:, 0], v[:, 1])
    cap, (v, t) = split(v, t, end * out + edge * (1 - out) - v[:, 2], v[:, 1] - shape.LAMP_FOOT + 0.02, v[:, 0] - 26.5)
    w = cap[0]          # the lens fills its middle
    _, cap = split(*cap, inside(w[:, 0], w[:, 1], rounded(shape.LENS, 0.12)) - 0.03, -100.5 - w[:, 2])
    car.skin('chrome', *cap, off=0.05)
    for p, n, closed in car.openings(*cap, lambda q: q[:, 1] > 0):
        car.add('chrome', wall(p + 0.05 * n, -0.25 * n, closed), both=True)
    # The grille openings.
    _, (v, t) = split(v, t, inside(v[:, 0], v[:, 1], grille_shape()), v[:, 2] - 60)
    # A hole for each headlight.
    _, (v, t) = split(v, t, shape.LAMP_R - 0.35 - np.hypot(v[:, 0] - shape.LAMP[0], v[:, 1] - shape.LAMP[1]), v[:, 2] - 78)
    door = rounded(DOOR, 0.5)
    rest = panel(car, 'door:paint', v, t, lambda q: np.minimum(inside(q[:, 2], q[:, 1], door), q[:, 0] - 18))
    rest = panel(car, 'hood:paint', *rest, hood, depth=0.2, gap=0.14, lined=False)
    rest = panel(car, 'trunk:paint', *rest, trunk, depth=0.3, dark=False)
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
    return -smax(-np.minimum(HOOD_SIDE(z) - x, y - 21.6), -(z - HOOD_BACK(x)), 0.5)


def trunk(q):
    x, y, z = q.T
    return -smax(-(LID_SIDE(z) - x), -np.minimum(LID_FRONT(x) - z, y - 22.2), 0.7)


# --------------------------------------------------------------------------- the trim

def side_trim(car):
    # The bar between the door's glass and the quarter window, and the vent window's.
    for a, b, w in (((-22.0, 37.0), (-24.4, 50.9), 0.6), ((7.2, 38.6), (-0.8, 52.3), 0.7)):
        q = np.linspace(a, b, 24)
        p, n = on(0, 1, q[:, 1], q[:, 0])
        car.add('chrome', molding(p - 0.28 * n, n, w, 0.30), both=True)
    # The bright band at the windshield's foot, which narrows into the belt molding.
    x = np.linspace(0, 27.4, 60)
    front, fn = on(1, 1, x, BAND(x) - 0.62)
    z = np.linspace(14.2, -32.6, 100)
    p, n = on(0, 1, BELT(z), z)
    run = np.vstack([front, p])
    normal = np.vstack([fn, n])
    run, k = evenly(run, False, 0.45), np.linspace(0, 1, len(run))
    old = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([front, p]), axis=0), axis=1))]
    now = np.linspace(0, old[-1], len(run))
    normal = np.stack([np.interp(now, old, normal[:, i]) for i in range(3)], 1)
    run, normal = np.vstack([run[:0:-1] * [-1, 1, 1], run]), np.vstack([normal[:0:-1] * [-1, 1, 1], normal])
    run, normal = smoothed(run, False, 14), smoothed(normal, False, 20)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    # Smoothing cuts the corner at the pillar's foot, so the run is brought back out on to the skin.
    for _ in range(8):
        half = np.c_[np.abs(run[:, 0]), run[:, 1:]]
        g, size = gradient(half)
        run = run - (field(*half.T) / np.maximum(size, 0.4)).clip(-0.4, 0.4)[:, None] * g * np.c_[np.where(run[:, 0] < 0, -1, 1), np.ones((len(run), 2))]
    run = smoothed(run, False, 2)
    along = np.abs(np.r_[-now[:0:-1], now])
    wide = np.interp(along, [0, 27, 36, 48, 62, 84], [1.45, 1.4, 1.25, 0.95, 0.75, 0.55])
    tall = np.interp(along, [0, 30, 45], [0.22, 0.24, 0.22])
    # The door's gap goes through it.
    door = np.flatnonzero(run[:, 2] > 17.0)
    a, b = door[0], door[-1]
    for part in (slice(0, a), slice(a, b + 1), slice(b + 1, None)):
        q, m, w, t = run[part].copy(), normal[part], wide[part], tall[part]
        for end, step in ((0, 1), (-1, -2)):
            if abs(q[end, 2] - 17.0) < 0.6:      # up to the gap, whichever side it is on
                k = q[end] - q[step]
                q[end] = q[step] + k * ((17.0 + (0.09 if q[step, 2] > 17 else -0.09) - q[step, 2]) / k[2])
        car.add('chrome', molding(q, m, w, t))
    # The blade along the rear fender's top.
    z = np.linspace(-37.6, -99.2, 110)
    p = evenly(smoothed(on(1, 1, BLADE(z), z)[0], False, 20), False, 0.6)
    car.add('chrome', molding(p, np.broadcast_to(np.array([0.45, 0.89, 0.0]), p.shape), 1.05, 0.34, taper=1.4), both=True)
    # The door handle and its lock.
    p, n = on(0, 1, [33.15, 33.15, 33.15], [-14.7, -18.2, -21.8])
    ex, ey, en = basis(n[1])
    car.add('chrome', blob((3.5, 0.42, 0.30), p[1] + 1.05 * en, np.stack([ex, ey, en], 1), e=(0.7, 0.5), nu=28, nv=14), both=True)
    for i, r in ((0, 0.42), (2, 0.55)):
        car.add('chrome', revolve([(r * 1.5, -0.05), (r * 1.4, 0.12), (r, 0.3), (r, 1.1)], (p[i] * [1, 1, 1] + (0.4 if i == 0 else -0.4) * np.array([0, 0, -1.0]), en, ey), 20), both=True)
    p, n = on(0, 1, [28.8], [-20.0])
    car.add('chrome', revolve([(0.0, 0.16), (0.3, 0.15), (0.42, 0.08), (0.46, -0.05)], (p[0], n[0], (0, 1, 0)), 20), both=True)
    # The V-8 behind the door, all chrome, and flat faced.
    crotch, tips = (28.2, -30.4), [(29.6, -27.4), (29.6, -33.3)]
    for y, z in tips:
        spike(car, 'chrome', 0, np.linspace(crotch, (y, z), 14), 1.15, 0.12, 0.42, both=True)
    p, n = on(0, 1, [28.9], [-30.4])
    eight(car, 'chrome', p[0] + 0.05 * n[0] + [0, 0.75, 0], basis(n[0]), 2.0, both=True, deep=0.34)
    # The name on its gold plate at the foot of the rear pillar.
    for side in (1, -1):
        place = laid(0, side, (38.05, -37.9), 1.0)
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
    head = p + np.array([2.5, 2.55, -1.6])
    car.add('chrome', tube(spline([p + [0, 0.1, 1.0], p + [1.2, 0.8, 0.4], p + [2.15, 1.75, -0.4], head + [0.2, -0.1, 0.6]], 14), 0.24, 10))
    look = np.array([-0.42, 0.05, -1.0])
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


def eight(car, key, at, axes, tall, both=False, deep=0.3):
    """An 8 of two loops drawn to a point where they cross. Its face is flat; its walls go down to
    the skin all the way round, however that curves away under it."""
    ex, ey, en = axes
    a = np.linspace(-1, 1, 49)
    for way, high, wide in ((1, 0.408 * tall, 0.355 * tall), (-1, 0.514 * tall, 0.478 * tall)):
        turn = a * math.radians(62)
        far = high * np.cos(a * math.pi / 2).clip(0) ** 0.5
        c = np.stack([far * np.sin(turn), way * far * np.cos(turn)], 1)
        c[:, 0] *= wide / 2 / c[:, 0].max()
        c = evenly(np.c_[c, 0 * a], False, tall / 40)[:, :2]
        t = np.gradient(c, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        out = np.stack([t[:, 1], -t[:, 0]], 1)
        out *= np.sign((out * (c - [0, way * high / 2])).sum())
        rows = []
        for off, h in ((0.062, None), (0.058, 0.35), (0.047, 0.74), (0.023, 0.96), (0.0, 1.0), (-0.016, 0.96), (-0.034, 0.6), (-0.040, None)):
            q = c + off * tall * out + [0, 0.0475 * tall]
            q = at + q[:, :1] * ex + q[:, 1:] * ey + (deep * h if h else 0) * en
            if h is None:
                for _ in range(10):
                    f, g = field(*q.T), 0.05
                    slope = (field(*(q + g * en).T) - f) / g
                    q = q - np.clip(f / np.maximum(slope, 0.3), -1.0, 1.0)[:, None] * en
                q = q - 0.05 * en
            rows.append(q)
        core = at + c[:, :1] * ex + (c[:, 1:] + 0.0475 * tall) * ey - 0.1 * en
        car.add(key, facing_out(grid_tris(np.array(rows)), core), both=both)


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


def laid(axis, side, at, end=1, turn=0.0, plumb=False):
    """A place() for something lying on the body and following its curve, centered `at` in the
    two coordinates other than `axis`. It reads left to right from outside the car. With `plumb` its
    upright strokes look upright from straight behind, however the body turns there."""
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
    if plumb:
        ey = np.array([0, en[2], -en[1]]) * (1 if en[2] > 0 else -1)
        ey /= np.linalg.norm(ey)
    ex, ey = ex * math.cos(turn) + ey * math.sin(turn), ey * math.cos(turn) - ex * math.sin(turn)
    def place(u, v, h):
        q = p[0] + np.outer(u, ex) + np.outer(v, ey)
        # Down on to the skin along the emblem's own normal, so that nothing is stretched.
        for _ in range(8):
            f, g = field(np.abs(q[:, 0]), q[:, 1], q[:, 2]), 0.05
            r = q + g * en
            slope = (field(np.abs(r[:, 0]), r[:, 1], r[:, 2]) - f) / g
            q = q - np.clip(f / np.maximum(slope, 0.3), -1.5, 1.5)[:, None] * en
        return q + h * en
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


# The V's outline, read off a closeup of the one on the hood: the arm's upper and lower edges, where
# the three ridges meet, and the foot's edge. (x, y) in inches; the trunk's is the same V, smaller.
V_UPPER = line((0, 29.73), (0.25, 29.73), (0.66, 29.86), (1.05, 30.01), (1.64, 30.16), (2.23, 30.29), (2.84, 30.38), (3.45, 30.45), (4.08, 30.50), (4.81, 30.53))
V_LOWER = line((0.6, 28.62), (0.72, 28.73), (1.05, 28.90), (1.63, 29.19), (2.22, 29.45), (2.82, 29.71), (3.44, 29.97), (4.06, 30.18), (4.81, 30.50))
V_FOOT = line((25.7, 0.02), (26.0, 0.13), (26.45, 0.23), (27.34, 0.42), (28.48, 0.58), (28.62, 0.60))
V_NODE, V_TIP, V_END = (0.0, 29.02), (4.81, 30.515), (0.0, 25.7)


def emblem(car, node, end, tip, foot, deep, low, high, thick, drop=0.0):
    """The V-8 on the hood and the trunk lid: its V from `foot` up to `tip`, `deep` where the ridges
    meet, and the 8 from `low` to `high`, `thick`. `drop` lowers the V's middle."""
    across, up = tip[0] / V_TIP[0], (tip[1] - foot) / (V_TIP[1] - V_END[1])
    u = np.linspace(0, 1, 30)
    k = u[:, None]
    x = 0.6 + (V_TIP[0] - 0.6) * u
    ridge = np.array(V_NODE) * (1 - k) + np.array(V_TIP) * k
    top, under = np.c_[V_TIP[0] * u, V_UPPER(V_TIP[0] * u)], np.c_[x, V_LOWER(x)]
    y = 28.62 + (V_END[1] - 28.62) * u
    keel, side = np.array(V_NODE) * (1 - k) + np.array(V_END) * k, np.c_[V_FOOT(y), y]
    rise = deep * (0.16 + 0.84 * (1 - u) ** 0.85)
    for edge, crest in ((top, ridge), (under, ridge), (side, keel)):
        edge, crest = (g - np.c_[0 * u, drop * np.clip(1 - g[:, 0] / V_TIP[0], 0, 1) * np.clip((g[:, 1] - V_END[1]) / 2.9, 0, 1)] for g in (edge, crest))
        rows = []
        for q, h in ((0, -0.12), (0, 0.10), (0.06, 0.38), (0.18, 0.62), (0.40, 0.83), (0.70, 0.96), (1, 1.0)):
            at = edge * (1 - q) + crest * q
            p, n = on(2, end, at[:, 0] * across, foot + (at[:, 1] - V_END[1]) * up)
            rows.append(p + n * (rise * h if h > 0 else 0 * rise + h)[:, None])
        rows = np.array(rows)
        car.add(node + 'chrome', facing_out(grid_tris(rows), rows[-1] - on(2, end, crest[:, 0] * across, foot + (crest[:, 1] - V_END[1]) * up)[1] * 0.9), both=True)
    a, b = on(2, end, [0.0, 0.0], [low, high])[0]
    ey = (b - a) / np.linalg.norm(b - a)
    ex = np.array([float(end), 0, 0])
    middle = on(2, end, [0.0], [(low + high) / 2])[0][0]
    eight(car, node + 'gold', middle, (ex, ey, np.cross(ex, ey)), np.linalg.norm(b - a), deep=thick)


def start_grille():
    """Has SolidCraft write out the grille's shapes, while the rest is made."""
    out = tempfile.NamedTemporaryFile(suffix='.obj')
    return out, subprocess.Popen(['solidcraft-cli', 'run', '--in', grille.DESIGN, '--out', out.name, '--chord', '0.15', '--flat-faces', 'compact', '--curved-faces', 'chord', '--quiet'], stdout=subprocess.DEVNULL)


def solidcraft_shapes(out, job):
    """Its bodies by name: triangles and their normals, in the car's inches."""
    if job.wait():
        sys.exit('SolidCraft could not write the grille out')
    v, n, faces = [], [], {}
    for row in open(out.name):
        kind, _, rest = row.partition(' ')
        if kind == 'v':
            v.append(rest.split()[:3])
        elif kind == 'vn':
            n.append(rest.split())
        elif kind == 'o':
            body = faces.setdefault(rest.strip(), [])
        elif kind == 'f':
            body.append([q.split('//') for q in rest.split()])
    turn = lambda q: np.array(q, float)[:, [0, 2, 1]] * [1, 1, -1]
    v, n = turn(v) / 25.4, turn(n)
    made = {}
    for name, f in faces.items():
        f = np.array(f, int) - 1
        made[name] = (v[f[..., 0]], n[f[..., 1]])
    return made


def nose(car):
    # The grilles: each opening's frame, the shelf inside it, the bar with its name and the parking
    # lamp in the bar's end. The driver's side and both names are drawn in SolidCraft.
    for name, mesh in solidcraft_shapes(*car.grille).items():
        kind = name.split()[0]
        key = {'Shelf': 'silver', 'Dark': 'dark', 'Well': 'dark', 'Lens': 'lamp', 'Reflector': 'reflector', 'Screw': 'reflector'}.get(kind, 'chrome')
        car.add(key, mesh, both=not any(q in name for q in grille.NAMES))
    hole = evenly(np.c_[grille_shape(-0.25), np.zeros(len(grille.O))], True, 0.3)
    wide = evenly(np.c_[grille_shape(0.25), np.zeros(len(grille.O))], True, 0.3)
    ring = [on(2, 1, q[np.linspace(0, len(q) - 1, 260).astype(int), 0], q[np.linspace(0, len(q) - 1, 260).astype(int), 1])[0] - [0, 0, 0.45] for q in (hole, wide)]
    car.add('dark', grid_tris(np.stack(ring), closed_u=True), both=True)
    # Behind it all, the radiator's fins.
    x = np.linspace(2.5, 33.6, 1400)
    fin = 0.11 * (np.arange(1400) % 14 < 5)
    back = line((2.5, 85.3), (12, 83.9), (22, 81.9), (33.6, 79.0))(x) + fin
    g = np.stack([np.stack([x, np.full(1400, y), back], 1) for y in (19.6, 26.4)])
    car.add('fins', facing(grid_tris(g), (0, 0, 1)), both=True)

    # Headlights: a deep rim from the fender out to a lip that overhangs at the top, with the lens
    # leaning back under it.
    o = np.array([30.6, 29.68, 84.35])
    LEAN = 0.20
    lean = lambda m: m + (m[..., 1:2] - o[1]) * np.array([0, 0, LEAN])
    a = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    ring = lambda rx, ry, x, y, z: np.stack([x + rx * np.cos(a), y + ry * np.sin(a), z(y + ry * np.sin(a))], 1)
    lip = line((24.5, 83.55), (25.5, 83.7), (27, 84.02), (29, 84.5), (32, 85.25), (35, 85.85))
    foot = line((24.5, 82.82), (28, 82.84), (30, 82.72), (33, 82.9), (35, 83.2))
    outer = ring(4.62, 4.88, 30.74, 29.78, foot)
    skin = on(2, 1, 30.6 + 1.02 * (outer[:, 0] - 30.6), 29.7 + 1.02 * (outer[:, 1] - 29.7))[0][:, 2]
    outer[:, 2] = np.maximum(outer[:, 2], np.where(skin > 80, skin + 0.12, 0))           # nowhere under the paint
    front = ring(4.30, 4.62, 30.68, 29.75, lip)
    front[:, 2] = np.maximum(front[:, 2], outer[:, 2] + 0.35)
    rows = [outer - [0, 0, 0.9], outer, 0.55 * outer + 0.45 * front + 0.10 * (outer - outer.mean(0)) / 4.9 * [1, 1, 0], front - [0, 0, 0.35]]
    for r, back in ((4.36, 0.0), (4.28, -0.12), (4.16, -0.16), (4.03, -0.08), (3.96, 0.15), (3.93, 0.7)):
        rows.append(ring(r - 0.08, r + 0.14, 30.63, 29.73, lambda y, back=back: np.maximum(lip(y) - back, o[2] + LEAN * (y - o[1]) - 0.22)))
    rows.append(ring(3.86, 3.88, 30.6, 29.68, lambda y: o[2] + LEAN * (y - o[1]) - 0.25))
    car.add('chrome', facing_out(grid_tris(np.array(rows), closed_u=True), np.array([o, o - [0, 0, 2.0]])), both=True)
    k = np.linspace(0, 1, 9)
    car.add('lens', lean(revolve([(3.86 * math.sin(s * math.pi / 2), -0.25 + 0.85 * math.cos(s * math.pi / 2)) for s in k], (o, (0, 0, 1), (1, 0, 0)), 48)), both=True)
    car.add('chrome', lean(revolve([(3.86 * math.sin(s * math.pi / 2), -2.7 + 2.45 * (1 - math.cos(s * math.pi / 2))) for s in k], (o, (0, 0, 1), (1, 0, 0)), 48)), both=True)
    car.add('chrome', blob((0.5, 0.5, 0.6), o + [0, 0, -1.6], e=(1, 1), nu=16, nv=10), both=True)

    # The V-8 on the nose: a V with a long foot and a gold 8 over it. (The gold in its crotch in some
    # photos is the 8's reflection.)
    emblem(car, 'hood:', 1, (4.81, 30.51), 25.7, 0.85, 29.98, 31.83, 0.36)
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
    # The wipers: each arm runs in from a post near the end of the cowl and holds its blade by the
    # middle, both blades lying low and nearly level across the glass.
    for s in (1, -1):
        glass = lambda x, y: tuple(q * [s, 1, 1] for q in on(2, 1, np.atleast_1d(x), np.atleast_1d(y)))
        foot = on(1, 1, [17.2], [BAND(17.2) - 0.75])[0][0] * [s, 1, 1]
        car.add('chrome', revolve([(0.0, 1.0), (0.28, 0.96), (0.40, 0.75), (0.40, 0.45), (0.55, 0.3), (0.62, -0.2)], (foot, (0, 0.8, 0.6), (1, 0, 0)), 18))
        x = np.linspace(0.85, 11.8, 18)
        g, n = glass(x, 44.55 - 0.04 * (x - 0.85) - 0.002 * (x - 0.85) ** 2)
        car.add('rubber', molding(g + 0.05 * n, n, 0.22, 0.42))
        car.add('dark', tube(g + 0.42 * n, 0.17, 8))
        car.add('chrome', tube((g + 0.58 * n)[4:15], 0.11, 6))
        hold = (g + 0.75 * n)[9]
        car.add('chrome', blob((0.42, 0.2, 0.2), hold, e=(0.8, 0.8), nu=14, nv=8))
        top = foot + np.array([0, 0.62, 0.46])
        path = spline([top, top + [-0.9 * s, 0.75, 0.05], top + [-3.6 * s, 1.35, -0.25], (top + [-3.6 * s, 1.35, -0.25] + hold) / 2 + [0, 0.18, 0.15], hold], 24)
        wide = np.interp(np.linspace(0, 1, 24), [0, 0.12, 0.35, 1], [0.42, 0.50, 0.34, 0.16])
        way = np.broadcast_to(np.array([0, 0.75, 0.66]), path.shape)
        car.add('chrome', molding(path, way, wide, 0.12), molding(path, -way, wide, 0.05))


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
    # Front: one sweep in plan, from a blunt V round to the wheel arches. A flat face leans back over a
    # lower one that turns under; the crease between them carries the bolts. The ends are cut on a slant.
    plan = [(0, 94.9), (5.1, 94.25), (11.5, 93.23), (18.3, 92.06), (25.24, 90.65), (30.8, 88.9), (34.4, 86.2), (35.8, 82.7), (36.1, 78.8), (35.9, 75.8), (35.7, 74.4)]
    ups = dict(top=(20.25, 20.09, 19.95, 19.89, 19.77, 19.47, 18.96, 18.54, 18.29, 18.14, 18.05), crease=(17.5, 17.42, 17.29, 17.17, 17.02, 16.98, 16.85, 16.6, 16.35, 16.15, 16.05),
               low=(15.35, 15.25, 15.15, 15.0, 14.8, 14.5, 14.25, 14.05, 13.9, 13.8, 13.75))
    knots = np.linspace(0, 1, len(plan))
    path = CubicSpline(knots, np.array(plan))
    up = {k: PchipInterpolator(knots, q) for k, q in ups.items()}
    ends = dict(top=75.2, crease=76.0, low=77.6)
    fine = np.linspace(0, 1, 2001)
    stop = {k: fine[np.argmax((path(fine)[:, 1] < z) & (fine > 0.6))] for k, z in ends.items()}
    rows = []
    for a, b, k, out, back in (('top', 'crease', 0.0, 0.0, 1.0), ('top', 'crease', 0.0, 0.0, 0.10), ('top', 'crease', 0.03, 0.04, 0), ('top', 'crease', 0.10, 0.04, 0), ('top', 'crease', 0.35, 0.03, 0),
                               ('top', 'crease', 0.70, 0.02, 0), ('top', 'crease', 0.93, 0.0, 0), ('crease', 'low', 0.0, 0.0, 0), ('crease', 'low', 0.08, 0.05, 0), ('crease', 'low', 0.30, 0.20, 0),
                               ('crease', 'low', 0.55, 0.26, 0), ('crease', 'low', 0.80, 0.18, 0), ('crease', 'low', 0.94, 0.07, 0), ('low', 'low', 0.0, 0.0, 0), ('low', 'low', 0.0, 0.0, 0.8)):
        u = np.linspace(0, stop[a] * (1 - k) + stop[b] * k, 100)
        way = path(u, 1)
        way = np.stack([-way[:, 1], way[:, 0]], 1) / np.linalg.norm(way, axis=1, keepdims=True)
        way[0] = (0, 1)
        inset = dict(top=1.42 - 1.29 * u, crease=0 * u, low=1.12 + 0.61 * u)
        q = path(u) + way * (out - back - inset[a] * (1 - k) - inset[b] * k)[:, None]
        rows.append(np.c_[q[:, 0], up[a](u) * (1 - k) + up[b](u) * k, q[:, 1]])
    g = np.array(rows).transpose(1, 0, 2)
    g[0, :, 0] = 0
    g = np.concatenate([g, g[-1:] - [0.9, 0, 0]])
    core = np.c_[path(knots)[:, 0] - 1.4 * knots, 0 * knots + 16.8, path(knots)[:, 1] - 1.6]
    car.add('bumper_front:chrome', facing_out(grid_tris(g), core), both=True)
    crease = g[:100, 7]
    at_ = [np.argmin(np.abs(crease[:, 0] - 27.5) + 9 * (crease[:, 2] < 87)), np.argmin(np.abs(crease[:, 2] - 82.95))]
    for flip in (1, -1):
        bolts(car, 'bumper_front:chrome', g[:100] * [flip, 1, 1], [(i / 99, 7 / 14 + 0.001) for i in at_])
    # The two guards: broad blades standing along the car, flat topped, their edges rounded.
    edge = [(91.4, 19.4), (93.2, 19.58), (94.6, 19.55), (95.8, 19.3), (96.4, 18.7), (96.62, 17.4), (96.3, 15.5), (95.6, 13.6), (95.1, 13.0), (94.3, 12.7), (93.3, 12.72), (92.2, 13.1), (91.1, 13.9), (91.1, 15.0)]
    edge = rounded(edge, 0.45)
    edge = evenly(np.c_[edge, 0 * edge[:, 0]], True, 0.35)[:, :2]
    heart = np.array([93.9, 16.3])
    wide = line((13, 0.98), (15.5, 0.98), (17.6, 0.86), (18.6, 0.92), (19.6, 0.96))
    rings = []
    inset = np.r_[0.36 * (1 - np.cos(np.linspace(0, math.pi / 2, 9))), 0.55, 0.8, 1.0]
    for a in np.r_[-inset[:0:-1], inset]:
        q = heart + (edge - heart) * (1 - abs(a))
        rings.append(np.c_[10.4 + np.sign(a) * wide(q[:, 1]) * np.sqrt(1 - (1 - min(abs(a) / 0.36, 1)) ** 2), q[:, 1], q[:, 0]])
    guard = np.array(rings)
    car.add('bumper_front:chrome', facing_out(grid_tris(guard, closed_u=True), np.array([[10.4, 16.3, 93.9]])), both=True)

    # Rear: a flat slanting face over a rolled lip, dipping under the lamps where it turns the corner.
    half = spline([(0, -101.9), (8, -101.7), (16, -101.4), (22, -101.4), (26.5, -102.0), (29.2, -102.2), (30.45, -101.2), (30.85, -99.8), (30.95, -98.3)], 70)
    for q in (7.25, 7.75):          # a column at either edge of the step into the plate's panel
        half[np.argmin(np.abs(half[:, 0] - q))] = (q, np.interp(q, half[:, 0], half[:, 1]))
    full = np.vstack([half[1:][::-1], half * [-1, 1]])
    x = np.abs(full[:, 0])
    k = np.clip((x - 24) / 6, 0, 1)
    k = k * k * (3 - 2 * k)
    prof = [(-0.9, 1.0), (0.05, 1.0), (0.34, 0.965), (0.50, 0.87), (0.70, 0.55), (0.84, 0.34), (0.98, 0.21), (1.0, 0.13), (0.84, 0.04), (0.45, 0.0), (-0.9, 0.02)]
    g = bumper_bar(full, 21.55 + 0.75 * np.clip(x / 26, 0, 1) ** 2 - 0.15 * k, 16.3 + 0.9 * np.clip(x / 22, 0, 1) - 0.3 * k, np.full(len(full), 1.35), prof)
    # Round the corners the lip fades out: the ends are plain and barreled, with rounded corners.
    barrel = [(-0.9, 1.0), (0.0, 1.0), (0.36, 0.965), (0.62, 0.87), (0.80, 0.68), (0.86, 0.50), (0.84, 0.30), (0.72, 0.13), (0.50, 0.04), (0.25, 0.0), (-0.9, 0.02)]
    low = 16.3 + 0.9 * np.clip(x / 22, 0, 1) - 0.3 * k
    high = 21.55 + 0.75 * np.clip(x / 26, 0, 1) ** 2 - 0.15 * k
    plain = bumper_bar(full, high, low, np.full(len(full), 1.15), barrel)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(full, axis=0), axis=1))]
    run = np.minimum(run, run[-1] - run)
    m = np.clip((7.5 - run) / 5, 0, 1)
    m = (m * m * (3 - 2 * m))[:, None, None]
    g = g * (1 - m) + plain * m
    corner = 0.7 * (1 - np.sqrt(1 - np.clip(1 - run / 0.7, 0, 1) ** 2))
    g[..., 1] = np.clip(g[..., 1], (low + corner)[:, None], (high - corner)[:, None])
    # Between the guards the face steps in, under its top edge, to a flat upright panel for the plate.
    way = np.clip((7.75 - np.abs(g[..., 0])) / 0.5, 0, 1) * np.clip((20.72 - g[..., 1]) / 0.12, 0, 1)
    g[..., 2] = np.where(g[..., 2] < -101.85, g[..., 2] * (1 - way) - 101.85 * way, g[..., 2])
    car.add('bumper_rear:chrome', facing_out(grid_tris(g), np.c_[full[:, 0], np.full(len(full), 18.8), full[:, 1] + 0.6]))
    bolts(car, 'bumper_rear:chrome', g, [(0.03, 0.50), (0.97, 0.50), (0.15, 0.50), (0.85, 0.50)])
    # Its guards are the ends of one bar that runs over the plate and turns down either side of it. They
    # are blades standing along the car: flat sided, round behind, and hooked forward under the bumper,
    # where the tail is cut off square. Each row is (x, y, how wide, its back, its front, how much of
    # each end is rounded), from photos 29 (the sides) and 35 (from behind).
    path = np.array([(0, 21.72, 1.12, -104.65, -102.95, 0.85, 0.85), (4.8, 21.72, 1.15, -104.68, -102.93, 0.87, 0.87), (6.6, 21.60, 1.50, -105.0, -102.7, 1.1, 0.8),
                     (7.75, 21.45, 2.15, -105.45, -102.55, 1.4, 0.5), (8.60, 21.02, 2.72, -105.85, -102.45, 1.7, 0.3), (8.90, 20.2, 2.35, -106.12, -102.1, 1.8, 0.2), (9.05, 19.25, 2.00, -106.15, -101.7, 1.8, 0.15),
                     (9.05, 18.3, 2.10, -105.95, -101.6, 1.8, 0.15), (9.08, 17.4, 2.30, -105.65, -101.5, 1.8, 0.15), (9.03, 16.6, 2.42, -105.3, -101.5, 1.7, 0.15), (9.0, 15.6, 2.02, -104.75, -101.75, 1.4, 0.15),
                     (9.0, 15.05, 1.45, -104.35, -101.9, 1.1, 0.15), (9.0, 14.78, 0.85, -104.05, -102.0, 0.9, 0.12), (9.0, 14.68, 0.10, -103.7, -102.1, 0.7, 0.1)])
    path = shape.dense(path, 90)
    path = np.vstack([path[1:][::-1] * [-1, 1, 1, 1, 1, 1, 1], path])
    way = np.gradient(path[:, :2], axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    a = np.linspace(0, math.pi / 2, 9)
    c, d = np.cos(a) ** (2 / 2.3), np.sin(a) ** (2 / 2.3)
    rows = []
    for (x, y, wide, back, front, r0, r1), (u, v) in zip(path, way):
        q = np.r_[np.c_[c, back + r0 - r0 * d], np.c_[-c[::-1], back + r0 - r0 * d[::-1]], np.c_[-c, front - r1 + r1 * d], np.c_[c[::-1], front - r1 + r1 * d[::-1]]]
        rows.append(np.c_[x - v * q[:, 0] * wide / 2, y + u * q[:, 0] * wide / 2, q[:, 1]])
    rows = np.array(rows)
    car.add('bumper_rear:chrome', facing_out(grid_tris(rows, closed_u=True), rows.mean(1)))
    # The plate's lamps, in the guards' inner sides: a dome of glass, its back half hooded in chrome.
    for side in (1, -1):
        o = np.array([side * 7.98, 17.85, -104.6])
        car.add('bumper_rear:chrome', revolve([(0.72, 0.04), (0.74, 0.09), (0.79, 0.10), (0.83, 0.07), (0.85, 0.0), (0.85, -0.3)], (o, (-side, 0, 0), (0, 1, 0)), 36), both=True)
        dome = revolve([(0.0, 0.80), (0.16, 0.785), (0.32, 0.73), (0.47, 0.64), (0.59, 0.52), (0.68, 0.37), (0.73, 0.2), (0.74, 0.0)], (o, (-side, 0, 0), (0, 1, 0)), 40)
        hood = dome[:, :, 2].mean(1) < o[2]
        car.add('bumper_rear:chrome', dome[hood], both=True)
        car.add('bumper_rear:lens', dome[~hood], both=True)
        car.add('bumper_rear:white', revolve([(0.0, 0.3), (0.12, 0.27), (0.19, 0.15), (0.19, -0.1)], (o, (-side, 0, 0), (0, 1, 0)), 16), both=True)


# The license plates: the middle of each one's face, in inches, and the way it faces, for the car's
# file. The game draws the plates themselves, 12 x 6 in, from there.
PLATES = {'bumper_front': ((0, 16.85, 95.2), (0, 0.230, 0.973)), 'bumper_rear': ((0, 17.9, -102.5), (0, -0.122, -0.9925))}


def plates(car):
    """What holds the license plates: a steel back just behind each, and two bolts through its top holes
    into the bumper, black at the front and plated behind, where it sits in the bumper's flat panel and
    rests on two rubber buttons (0622-11 in the parts catalog)."""
    for node, (at_, n) in PLATES.items():
        n = np.array(n) / np.linalg.norm(n)
        right = np.cross([0, 1.0, 0], n)
        up = np.cross(n, right)
        place = lambda x, y, out: np.array(at_) + np.multiply.outer(x, right) + np.multiply.outer(y, up) + np.multiply.outer(out, n)
        edge = rounded([(-5.96, -2.96), (5.96, -2.96), (5.96, 2.96), (-5.96, 2.96)], 0.42)
        car.add(node + ':silver', under.closed([place(edge[:, 0], edge[:, 1], np.full(len(edge), d)) for d in (-0.08, -0.03)]))
        front = node == 'bumper_front'
        for x in (-3.42, 3.42):
            bay.bolt(car, node + (':dark' if front else ':plated'), place(x, 2.54, 0.01), n, 0.20, 0.13, 0.30)
            car.add(node + ':dark', tube(np.array([place(x, 2.54, -0.05), place(x, 2.54, -1.1)]), 0.14, 12))
            if not front:
                car.add(node + ':rubber', tube(np.array([place(x, -0.9, -0.06), place(x, -0.9, -0.55)]), 0.32, 20))


def tail(car):
    # The lens stands in the end of the fender, in three panes, with a thin chrome edge. The cap
    # round it is a part of the skin itself (see `shell`).
    lens, back = rounded(shape.LENS, 0.12), shape.LENS_Z
    ring = evenly(smoothed(evenly(np.c_[lens, 0 * lens[:, 0]], True, 0.15), True, 3), True, 0.22)
    p = np.c_[ring[:, :2], back(ring[:, 1])]
    c = p.mean(0)
    rows = [p + [0, 0, 0.45], p + [0, 0, -0.05]] + [p * (1 - k) + c * k + [0, 0, h] for k, h in ((0.10, -0.15), (0.45, -0.22), (1.0, -0.25))]
    car.add('red', facing(grid_tris(np.array(rows), closed_u=True), (0, 0, -1)), both=True)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    way = np.c_[t[:, 1], -t[:, 0]] / np.hypot(t[:, 0], t[:, 1])[:, None]
    way = smoothed(np.c_[way, 0 * way[:, :1]], True, 6)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    way = way * np.sign((way * (p - c)).sum())
    rim = [p + way * d + [0, 0, h] for d, h in ((-0.03, 0.35), (0.0, -0.12), (0.05, -0.24), (0.12, -0.27), (0.20, -0.22), (0.26, 0.1))]
    car.add('chrome', facing_out(grid_tris(np.array(rim), closed_u=True), np.array([c + [0, h, z] for z in (0, 1.5) for h in (-3, -1.5, 0, 1.5, 2.8)])), both=True)
    for y, x0, x1 in ((25.75, 28.35, 30.36), (28.35, 28.5, 30.36)):
        car.add('red', tube(np.array([[x0, y, back(y) - 0.18], [(x0 + x1) / 2, y, back(y) - 0.25], [x1, y, back(y) - 0.18]]), 0.08, 8), both=True)
    for x, y in ((29.4, 30.65), (28.62, 23.9), (29.98, 23.9)):
        car.add('chrome', blob((0.14, 0.14, 0.1), np.array([x, y, back(y) - 0.17]), e=(1, 1), nu=12, nv=8), both=True)
    # The V on the trunk lid, the lock, and the names.
    emblem(car, 'trunk:', -1, (3.35, 33.5), 30.45, 0.36, 32.64, 33.68, 0.24, drop=0.75)
    car.add('trunk:chrome', raised(shapely.affinity.affine_transform(commander(), [1.2, 0, -0.165, 1.12, 0, 0]), -0.15, 0.2, laid(2, 1, (-19.1, 29.3), end=-1, plumb=True)))
    p, n = on(2, -1, [0.0], [27.4])
    car.add('trunk:chrome', revolve([(0.0, 0.62), (0.34, 0.6), (0.42, 0.5), (0.44, 0.2), (0.62, 0.16), (0.9, 0.12), (1.0, 0.02), (1.02, -0.1)], (p[0], n[0], (1, 0, 0)), 32))
    ex, ey, en = basis(n[0])
    for s in (1, -1):       # its thumb wings
        car.add('trunk:chrome', blob((0.42, 0.13, 0.16), p[0] + 0.36 * en + s * (0.78 * ex + 0.12 * ey), np.stack([ex, ey, en], 1), e=(0.8, 0.8), nu=16, nv=10))
    place = laid(2, 1, (0.0, 24.95), end=-1)
    frame = Polygon([(-9.6, -0.42), (-9.2, 0.42), (-8.9, 0.62), (8.9, 0.62), (9.2, 0.42), (9.6, -0.42), (9.4, -0.66), (0, -0.78), (-9.4, -0.66)])
    field_ = Polygon([(-9.3, -0.40), (-8.95, 0.32), (8.95, 0.32), (9.3, -0.40), (0, -0.54)])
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


def rear_glass(q):
    """Positive inside the rear window's opening."""
    return -smax(smax(BACK_EDGE(q[:, 1]) * -1 + q[:, 2], 1.2 * (q[:, 1] - BACK_TOP(q[:, 0])), 1.2), 1.1 * (BACK_SILL(q[:, 0]) - q[:, 1]), 1.0)


def cabin(car):
    front = line(*SCREEN[:6])
    screen = rounded(SCREEN + [(-x, y) for x, y in SCREEN[-2:0:-1]], 0.5)
    interior.build(car, screen, rounded(WINDOW, 0.6), lambda q: rear_glass(q) - 0.5, lambda x: on(2, 1, x, front(x))[0], lambda x: on(2, -1, x, BACK_SILL(x))[0])


def assemble():
    car = Car()
    car.grille = start_grille()
    shell(car)
    side_trim(car)
    nose(car)
    bumpers(car)
    plates(car)
    tail(car)
    cabin(car)
    under.build(car)
    bay.build(car, HOOD_SIDE)
    boot.build(car, trunk, GAP)
    return car


# --------------------------------------------------------------------------- the file

def write(dst, car):
    """A plain GLB: a node for each 'node', a primitive for each material in it, and the gauges."""
    parts = car.parts
    blobs, views, access, meshes, nodes, roots, images, extra = [], [], [], [], [], [], [], []
    names = list(MATERIALS)

    def raw_view(raw, target=None):
        views.append({'buffer': 0, 'byteOffset': sum(map(len, blobs)), 'byteLength': len(raw)} | ({'target': target} if target else {}))
        blobs.append(raw + b'\0' * (-len(raw) % 4))
        return len(views) - 1

    def put(data, kind, comp, target):
        a = {'bufferView': raw_view(data.tobytes(), target), 'componentType': comp, 'count': len(data), 'type': kind}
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
            if node in car.frames:
                o, axes = car.frames[node]
                p, n = ((p - np.asarray(o) * INCH) @ axes).astype(np.float32), (n @ axes).astype(np.float32)
            both, back = np.unique(np.round(np.c_[p * 1e5, n * 1e3]).astype(np.int64), axis=0, return_index=True, return_inverse=True)[1:]
            p, n = p[both], n[both]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            total += len(back.reshape(-1)) // 3
            prims.append({'attributes': {'POSITION': put(p, 'VEC3', 5126, 34962), 'NORMAL': put(n, 'VEC3', 5126, 34962)},
                          'indices': put(back.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, 34963), 'material': names.index(mat)})
        meshes.append({'name': node, 'primitives': prims})
        if node in car.frames:
            o, axes = car.frames[node]
            nodes.append({'name': node + '_mesh', 'mesh': len(meshes) - 1})
            nodes.append({'name': node, 'translation': (np.asarray(o) * INCH).tolist(), 'rotation': list(map(float, quaternion(axes))), 'children': [len(nodes) - 1]})
        else:
            nodes.append({'name': node, 'mesh': len(meshes) - 1})
        roots.append(len(nodes) - 1)
    # The gauges: a lit face, and its needles, in each pod.
    def flat(name, tris, nrm, uv, material):
        p, n, u = (np.asarray(q, np.float32).reshape(-1, k) for q, k in ((tris, 3), (nrm, 3), (uv, 2)))
        meshes.append({'name': name, 'primitives': [{'attributes': {'POSITION': put(p, 'VEC3', 5126, 34962), 'NORMAL': put(n, 'VEC3', 5126, 34962), 'TEXCOORD_0': put(u, 'VEC2', 5126, 34962)},
                                                     'indices': put(np.arange(len(p), dtype=np.uint32)[:, None], 'SCALAR', 5125, 34963), 'material': material}]})
        nodes.append({'name': name, 'mesh': len(meshes) - 1})
        return len(nodes) - 1
    needle = len(names)
    extra.append({'name': 'needle', 'doubleSided': True, 'emissiveFactor': [0.22, 0.17, 0.08], 'pbrMetallicRoughness': {'baseColorFactor': [0.83, 0.72, 0.42, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.4}})
    turned = quaternion(pod_basis(np.array([0.0, 0.0, 1.0])))
    for name, tris, nrm, uv, picture, dull in car.prints:
        images.append({'bufferView': raw_view(picture), 'mimeType': 'image/png', 'name': name})
        extra.append({'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': len(images) - 1}, 'metallicFactor': 0.0, 'roughnessFactor': dull}})
        roots.append(flat(name, np.asarray(tris) * INCH, nrm, uv, needle + len(extra) - 1))
    for pod, center, radius, picture, hands in car.pods:
        kids = []
        if picture:
            images.append({'bufferView': raw_view(picture), 'mimeType': 'image/png', 'name': pod})
            look = {'index': len(images) - 1}
            extra.append({'name': pod.split('_pod')[0] + '_mat', 'doubleSided': True, 'emissiveFactor': [0.2, 0.2, 0.2], 'emissiveTexture': look,
                          'pbrMetallicRoughness': {'baseColorTexture': look, 'metallicFactor': 0.0, 'roughnessFactor': 0.5}})
            kids.append(flat(pod + '_face', *face_mesh(radius * INCH), needle + len(extra) - 1))
        for i, (hand, rest, reach, start, wide) in enumerate(hands):
            tris, nrm = _needle(reach * INCH, -start * INCH, wide * INCH, rest, -FACE_LIFT - NEEDLE_LIFT * (1 + 0.4 * i))
            kids.append(flat(hand, tris, nrm, np.zeros((len(tris), 3, 2)), needle))
        nodes.append({'name': pod, 'translation': (np.asarray(center) * INCH).tolist(), 'rotation': list(map(float, turned)), 'children': kids})
        roots.append(len(nodes) - 1)
    materials = []
    for name, (color, metal, rough, alpha) in MATERIALS.items():
        materials.append({'name': name, 'doubleSided': True, 'alphaMode': 'BLEND' if alpha < 1 else 'OPAQUE',
                          'pbrMetallicRoughness': {'baseColorFactor': [*color, alpha], 'metallicFactor': metal, 'roughnessFactor': rough}})
    materials += extra
    data = b''.join(blobs)
    head = json.dumps({'asset': {'version': '2.0', 'generator': 'starliner_to_glb.py'}, 'scene': 0, 'scenes': [{'nodes': roots}],
                       'nodes': nodes, 'meshes': meshes, 'materials': materials, 'accessors': access, 'bufferViews': views,
                       'images': images, 'textures': [{'source': i} for i in range(len(images))], 'buffers': [{'byteLength': len(data)}]}).encode()
    head += b' ' * (-len(head) % 4)
    with open(dst, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(data)) + struct.pack('<II', len(head), 0x4E4F534A) + head
                + struct.pack('<II', len(data), 0x004E4942) + data)
    return total


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    built = assemble()
    every = np.concatenate([(m[0] if isinstance(m, tuple) else m).reshape(-1, 3) for ms in built.parts.values() for m in ms])
    size = every.max(0) - every.min(0)
    print('length %.1f, width %.1f, height %.1f inches' % (size[2], size[0], every[:, 1].max()), '| z', every[:, 2].min().round(1), every[:, 2].max().round(1))
    print(write(sys.argv[1], built), 'triangles')
