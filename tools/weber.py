"""A Weber 48 IDA for the engine scripts: the upright two-barrel, one barrel to a cylinder.

In inches, in a frame of its own: x along the engine with a barrel either way, +y the side its
mixture screws and float bowl are on, z up from its base's gasket. place() puts it on an engine.

The bores are Weber's 120 mm apart and the base's studs 45 by 64 mm apart round each, from its
drawing (reference/parts/vw-1600/notes.md). Weber's exploded view gives the shapes. Its height, and
the stacks', are measured off a photo of four on an FE (reference/parts/ford-fe/intakes/
weber-on-fe.jpg), set to scale by the bores.
"""
import math

import numpy as np

import castings as ca
import engine_meshes as em
from make_vw import bar, fillet_path, hexagon, lathe, nut, plate, rect, slab

BORE = 2.362                # each barrel, this far from the middle
STUD = (0.886, 1.26)        # the base's studs from a barrel's axis: outward on +y, inward on -y
SEAM = 4.25                 # the cover's gasket
TOP = 5.4                   # the stacks' seats
SHAFT_Z = 0.85              # the throttles' shaft
SHAFT_END = 4.12            # and its ends, this far from the middle
INLET = (-1.62, 4.72)       # the fuel's boss: its face's y, its z
STACK = 2.8                 # tall, over its seat
STACK_R = 1.33
LIP_R = 1.72
SCREEN_PITCH = 0.3
TRIANGLES = 5600

X, Y, Z = np.eye(3)


def flange_ring(grow=0.0):
    """The base's outline round one barrel: (along outward from its axis, y)."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    hull = unary_union([Point(0, 0).buffer(1.32), Point(*STUD).buffer(0.4), Point(-STUD[0], -STUD[1]).buffer(0.4)]).convex_hull
    return list(hull.buffer(grow).simplify(0.008).exterior.coords)[:-1]


# The cover's screws, for x and -x; each stack's two tabs, outward from its axis.
SCREWS = [(1.02, 1.62), (BORE + 1.12, 0.98), (0.98, -1.5), (BORE + 0.2, -1.52)]
TABS = [(-1.1, 1.1), (1.1, -1.1)]


def seam_ring(grow=0.0):
    """The outline of the joint between the body and its cover, (x, y)."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    parts = [box(-BORE, -1.28, BORE, 1.4)]
    for e in (1, -1):
        parts.append(Point(e * BORE, 0).buffer(1.47))
        parts += [Point(e * x, y).buffer(0.24) for x, y in SCREWS]
    ring = unary_union(parts).buffer(0.2).buffer(-0.2 + grow).simplify(0.01)
    return list(ring.exterior.coords)[:-1]


def body_field(p):
    """The body and its cover as one casting."""
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    x, y, z = q.T
    flange = ca.smax(ca.outline(x - BORE, y, flange_ring()), np.abs(z - 0.2) - 0.22, 0.05)
    solid = ca.smin(flange, ca.post(q, (BORE, 0, 0), Z, 1.25, SEAM, 0.03), 0.2)
    solid = ca.smin(solid, ca.post(q, (BORE, 0, 2.55), Z, 1.36, SEAM - 2.55, 0.05), 0.06)
    # Between the barrels: the float bowl, the wells either side of it, the web under it.
    mid = ca.box(q, (-1.0, -0.95, 0.95), (1.0, 1.5, SEAM), 0.26)
    for a, b, r, z0 in ((1.02, 1.2, 0.3, 0.8), (0.8, -1.02, 0.28, 0.6), (1.35, -0.55, 0.3, 0.5)):
        mid = ca.smin(mid, ca.post(q, (a, b, z0), Z, r, SEAM - z0, 0.12), 0.12)
    mid = ca.smin(mid, ca.box(q, (-1.6, -0.3, 0.12), (1.6, 0.35, 1.5), 0.1), 0.2)
    mid = ca.smin(mid, ca.rod(q, (0.42, 1.48, 1.6), (0.42, 1.48, 3.5), 0.07), 0.05)
    solid = ca.smin(solid, mid, 0.15)
    # The shaft's bearings at the ends, the mixture screws' and inspection plugs' bosses, a lug.
    solid = ca.smin(solid, ca.post(q, (BORE + 0.9, 0, SHAFT_Z), X, 0.42, 0.72, 0.05), 0.12)
    solid = ca.smin(solid, ca.rod(q, (BORE - 0.45, 0.9, 0.95), (BORE - 0.45, 1.55, 1.05), 0.21), 0.12)
    solid = ca.smin(solid, ca.post(q, (BORE + 0.8, 0.6, 3.3), (0.8, 0.6, 0), 0.26, 0.55, 0.04), 0.08)
    solid = ca.smin(solid, ca.box(q, (BORE + 0.9, 0.55, 2.55), (BORE + 1.42, 0.8, 2.95), 0.06), 0.08)
    # The cover: the joint's rim, a collar round each stack, the low middle, its bosses.
    solid = ca.smin(solid, ca.smax(ca.outline(p[:, 0], y, seam_ring()), np.abs(z - SEAM) - 0.2, 0.06), 0.1)
    cover = ca.post(q, (BORE, 0, SEAM), Z, 1.44, TOP - SEAM, 0.04)
    cover = ca.smin(cover, ca.box(q, (-1.5, -1.05, SEAM), (1.5, 1.2, 4.82), 0.14), 0.18)
    cover = ca.smin(cover, ca.box(q, (-1.0, -0.62, SEAM), (1.0, 0.66, TOP - 0.18), 0.1), 0.12)
    cover = ca.smin(cover, ca.post(q, (0, -1.12, SEAM), Z, 0.44, TOP - 0.2 - SEAM, 0.05), 0.1)
    cover = ca.smin(cover, ca.post(q, (0, -0.9, INLET[1]), -Y, 0.4, -INLET[0] - 0.9, 0.04), 0.1)
    for a, b in SCREWS:
        cover = ca.smin(cover, ca.post(q, (a, b, SEAM), Z, 0.19, 0.45, 0.03), 0.06)
    for a, b in TABS:
        cover = ca.smin(cover, ca.post(q, (BORE + a, b, SEAM + 0.1), Z, 0.23, TOP - SEAM - 0.1, 0.04), 0.1)
    return ca.smin(solid, cover, 0.08)


def screen(center, r, pitch=SCREEN_PITCH, web=0.075):
    """A flat hexagonal screen across a stack's mouth, seen from above."""
    from shapely.geometry import Point, Polygon
    round_ = Point(0, 0).buffer(r, 10)
    big, small = pitch / math.sqrt(3), (pitch - web) / math.sqrt(3)
    hexa = [(math.cos(math.radians(60 * k + 30)), math.sin(math.radians(60 * k + 30))) for k in range(6)]
    p, tris = [], []
    n = int(r / pitch) + 2
    for i in range(-2 * n, 2 * n + 1):
        for j in range(-n, n + 1):
            cx, cy = pitch * (i + j / 2), pitch * j * math.sqrt(3) / 2
            if math.hypot(cx, cy) > r + big:
                continue
            for a, b in zip(hexa, hexa[1:] + hexa[:1]):
                piece = Polygon([(cx + s * h[0], cy + s * h[1]) for s, h in ((small, a), (big, a), (big, b), (small, b))]).intersection(round_)
                if piece.area < 1e-5:
                    continue
                ring, m = list(piece.exterior.coords)[:-1], len(p)
                p += ring
                tris += [[m, m + k, m + k + 1] for k in range(1, len(ring) - 1)]
    p = np.array([(a, b, 0.0) for a, b in p]) + center
    return em.orient(p, np.tile(Z, (len(p), 1)), tris)


def ring_slab(ring, z0, z1):
    """An outline (x, y) as a sheet, its edge only."""
    q = np.array(ring, float)
    if ((q[:, 0] * np.roll(q[:, 1], -1)) - np.roll(q[:, 0], -1) * q[:, 1]).sum() < 0:
        q = q[::-1]
    d = np.roll(q, -1, axis=0) - np.roll(q, 1, axis=0)
    n = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    return slab((q, n), (0, 0, 0), X, Y, z0, z1, caps=(False, False))


def pipe(path, radius, sides=16, caps=True):
    """A round tube along a 3D path, its rings carried round the bends without a twist."""
    path = [np.asarray(q, float) for q in path]
    path = np.array([path[0]] + [b for a, b in zip(path, path[1:]) if np.linalg.norm(b - a) > 1e-3])
    d = np.diff(path, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    ways = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]])
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    e1, rims = em.frame(ways[0])[0], []
    turn = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    for w in ways:
        e1 = em.unit(e1 - (e1 @ w) * w)
        rims.append(np.cos(turn)[:, None] * e1 + np.sin(turn)[:, None] * np.cross(w, e1))
    n = np.vstack(rims)
    p = np.repeat(path, sides, axis=0) + radius * n
    tris = []
    for r in range(len(path) - 1):
        for k in range(sides):
            a, b = r * sides + k, r * sides + (k + 1) % sides
            tris += [[a, b, b + sides], [a, b + sides, a + sides]]
    parts = [em.orient(p, n, tris)]
    if caps:
        parts += [em.disc(path[0], -ways[0], radius, sides), em.disc(path[-1], ways[-1], radius, sides)]
    return em.merge(parts)


def spring(a, b, r, wire, turns):
    a, b = np.asarray(a, float), np.asarray(b, float)
    e1, e2 = em.frame(b - a)
    t = np.linspace(0, 1, turns * 6 + 1)
    path = [a + (b - a) * k + r * (math.cos(2 * math.pi * turns * k) * e1 + math.sin(2 * math.pi * turns * k) * e2) for k in t]
    return pipe(path, wire, 4, False)


def carburetor():
    """{name: mesh}: one carburetor with its stacks."""
    metal = ca.skin(body_field, (-4.4, -2.1, -0.15), (4.4, 2.2, TOP + 0.2), 0.055, TRIANGLES)
    steel, brass, gaskets, dark, stacks, lips, screens, throats = [], [], [], [], [], [], [], []
    gaskets.append(ring_slab(seam_ring(0.02), SEAM - 0.03, SEAM + 0.03))
    steel += [bar(-X * SHAFT_END + Z * SHAFT_Z, X, 0.155, 2 * SHAFT_END, 12)]
    for e in (1, -1):
        c = X * e * BORE
        gaskets.append(ring_slab([(e * (BORE + a), b) for a, b in flange_ring(0.02)], -0.06, 0.02))
        for a, b in (STUD, (-STUD[0], -STUD[1])):       # socket-head screws
            at = c + np.array([e * a, b, 0.41])
            steel += [lathe(at, Z, [(0, 0.34), (0.05, 0.34), (0.05, 0)], 16), bar(at + Z * 0.05, Z, 0.235, 0.32, 14, 0.03)]
            dark.append(em.disc(at + Z * 0.374, Z, 0.12, 6))
        steel.append(hexagon(X * e * (SHAFT_END - 0.3) + Z * SHAFT_Z, X * e, 0.5, 0.16))
        for a, b in SCREWS:                             # slotted, cheese-headed
            at = np.array([e * a, b, SEAM + 0.44])
            steel.append(bar(at, Z, 0.15, 0.13, 12, 0.02))
            dark.append(em.rounded_rect(at + Z * 0.134, Z, unit2(0.5 + a * 2.1 + b), 0.125, 0.018, 0.001, 1))
        for a, b in TABS:
            at, inn = c + np.array([e * a, b, TOP]), np.array([-e * a, -b, 0.0])
            brass += [plate([(0, 0, 0.2), (0.27, 0, 0.13)], at, Z, inn, 0.07, 0.01), nut(at + Z * 0.07, Z, 0.32, 0.17, 0.1)]
        # The plug over the progression holes; the mixture screw with its spring.
        way = np.array([e * 0.8, 0.6, 0.0])
        at = c + np.array([e * 0.8, 0.6, 3.3]) + way * 0.54
        brass.append(bar(at, way, 0.17, 0.05, 12))
        dark.append(em.rounded_rect(at + way * 0.054, way, (0.6 * e, -0.8, 0.5), 0.14, 0.02, 0.001, 1))
        a, way = np.array([e * (BORE - 0.45), 1.74, 1.08]), em.unit((0, 1, 0.15))
        brass += [spring(a, a + way * 0.42, 0.115, 0.022, 5), bar(a, way, 0.06, 0.44, 8), bar(a + way * 0.42, way, 0.15, 0.17, 12, 0.02)]
        # The stack, its band, the rubber round its mouth, the screen, the small venturi's top below.
        stacks.append(lathe(c, Z, [(TOP - 0.02, STACK_R + 0.07), (TOP + 0.1, STACK_R + 0.07), (TOP + 0.13, STACK_R), (TOP + STACK - 0.12, STACK_R)], 36))
        stacks.append(lathe(c, Z, [(TOP + STACK - 0.1, STACK_R - 0.05), (TOP - 0.3, STACK_R - 0.1)], 24))
        stacks.append(lathe(c, Z, [(TOP - 0.3, 0.42), (TOP + 1.3, 0.42), (TOP + 1.32, 0.35), (TOP + 0.6, 0.33)], 16))
        dark.append(em.disc(c + Z * (TOP + 0.62), Z, 0.34, 16))
        throats.append(em.disc(c + Z * (TOP - 0.28), Z, STACK_R - 0.09, 24))
        mid, half = TOP + STACK - 0.19, 0.2
        turn = [(mid + half * math.sin(t), LIP_R - 0.19 + 0.19 * math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 6)]
        lips.append(lathe(c, Z, [(mid - half, STACK_R - 0.02)] + turn + [(mid + half - 0.05, STACK_R - 0.07), (mid, STACK_R - 0.09)], 32, True))
        screens.append(screen(c + Z * (mid + 0.06), STACK_R - 0.06))
    # The brass lid over the bowl's vent on its gauze, the filter's plug by it.
    brass += [slab(rect(-1.02, 1.02, -0.62, 0.68, 0.3, 4), (0, 0, 0), X, Y, TOP - 0.19, TOP - 0.13),
              slab(rect(-0.92, 0.92, -0.5, 0.56, 0.28, 4), (0, 0, 0), X, Y, TOP - 0.14, TOP + 0.1, 0, 0.1),
              lathe((0, -1.12, TOP - 0.21), Z, [(0, 0.4), (0.07, 0.4), (0.07, 0)], 18), hexagon((0, -1.12, TOP - 0.14), Z, 0.66, 0.2)]
    return {"carburetor_weber": metal, "carburetor_hardware": em.merge(steel), "carburetor_brass": em.merge(brass),
            "carburetor_gaskets": em.merge(gaskets), "carburetor_slots": em.merge(dark), "carb_throat": em.merge(throats),
            "velocity_stack": em.merge(stacks), "velocity_stack_lip": em.merge(lips), "velocity_stack_screen": em.merge(screens)}


def unit2(t):
    return np.array([math.cos(t), math.sin(t), 0.0])


def place(mesh, at, side=1):
    """A mesh moved to at, for side -1 turned half round first, as the other bank's is."""
    p, n, i = mesh
    way = np.array([side, side, 1.0])
    return p * way + at, n * way, i
