#!/usr/bin/env python3
"""A Weber 48 IDA, the upright two-barrel with one barrel to a cylinder: a part of its own, for any
engine's manifold.

    python3 tools/weber.py                      # with straight stacks, screened
    python3 tools/weber.py --stacks flared      # with flared ones, open

Writes resources/engines/carb-weber-48ida.sc and assets/parts/carb-weber-48ida.glb, or the same
with -flared on the end. Its frame is its own: the origin under the middle of its base's gaskets, x
along the engine with a barrel either way, +y the side its mixture screws and float bowl are on, z
up. The design is in inches, the GLB in engine units of 0.22 m, so it stands on a manifold's pads by
moving it there; on the bank where +y should face the other way, turn it half round. The scripts of
the manifolds it goes on take the places of its shaft, its fuel inlet and its base from here.

The bores are Weber's 120 mm apart and the base's studs 45 by 64 mm apart round each, from its
drawing (reference/parts/vw-1600/notes.md). Weber's exploded view gives the shapes. The drawing
leaves out the height: 4.9 in is between the 5 in an owner gives and the 4.8 in that a photo of four
on an FE comes to (reference/parts/ford-fe/notes.md has the sources). The stacks are the stock size.
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile

import numpy as np

import castings as ca
import engine_meshes as em
from make_flathead import BLACK, RUBBER, SATIN_ALUMINUM, STEEL
from make_sbc import CHROME
from make_vw import BRASS, POLISHED, bar, fillet_path, hexagon, lathe, mat, nut, plate, rect, slab
from make_wheels import SolidCraft, cmd, write_glb

BORE = 2.362                # each barrel, this far from the middle
STUD = (0.886, 1.26)        # the base's studs from a barrel's axis: outward on +y, inward on -y
SEAM = 4.05                 # the cover's gasket
TOP = 4.9                   # the stacks' seats
SHAFT_Z = 0.85              # the throttles' shaft
SHAFT_END = 4.25            # and its ends, this far from the middle
INLET = (-1.62, 4.45)       # the fuel's boss: its face's y, its z
STACK = 2.26                # tall, over its seat
STACK_R = 1.1
BELL_R = 1.378              # the flared one's mouth, 70 mm across
LIP_R = 1.43                # the rubber round the screened one's
SCREEN_PITCH = 0.3
TRIANGLES = 4300

X, Y, Z = np.eye(3)


def flange_ring(grow=0.0):
    """The base's outline round one barrel: (along outward from its axis, y)."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    hull = unary_union([Point(0, 0).buffer(1.32), Point(*STUD).buffer(0.4), Point(-STUD[0], -STUD[1]).buffer(0.4)]).convex_hull
    return list(hull.buffer(grow).simplify(0.008).exterior.coords)[:-1]


# The cover's screws, for x and -x; each stack's two tabs, outward from its axis.
SCREWS = [(1.02, 1.62), (BORE + 1.12, 0.98), (0.98, -1.5), (BORE + 0.2, -1.52)]
TABS = [(-1.03, 1.03), (1.03, -1.03)]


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
    cover = ca.post(q, (BORE, 0, SEAM), Z, 1.36, TOP - SEAM, 0.05)
    cover = ca.smin(cover, ca.box(q, (-1.5, -1.05, SEAM), (1.5, 1.2, SEAM + 0.45), 0.14), 0.18)
    cover = ca.smin(cover, ca.box(q, (-1.0, -0.62, SEAM), (1.0, 0.66, TOP - 0.18), 0.1), 0.12)
    cover = ca.smin(cover, ca.post(q, (0, -1.12, SEAM), Z, 0.44, TOP - 0.2 - SEAM, 0.05), 0.1)
    cover = ca.smin(cover, ca.post(q, (0, -0.9, INLET[1]), -Y, 0.4, -INLET[0] - 0.9, 0.04), 0.1)
    for a, b in SCREWS:
        cover = ca.smin(cover, ca.post(q, (a, b, SEAM), Z, 0.19, 0.42, 0.03), 0.06)
    for a, b in TABS:
        cover = ca.smin(cover, ca.post(q, (BORE + a, b, SEAM + 0.1), Z, 0.23, TOP - SEAM - 0.1, 0.04), 0.1)
    return ca.smax(ca.smin(solid, cover, 0.08), -z, 0.06)      # flat on its gaskets


def screen(center, r, pitch=SCREEN_PITCH, web=0.075):
    """A flat hexagonal screen across a stack's mouth, seen from above: a strip along each side the
    holes share, a triangle where three meet."""
    from shapely.geometry import Point, Polygon
    round_ = Point(0, 0).buffer(r, 6)
    small = (pitch - web) / math.sqrt(3)
    corner = [small * np.array([math.cos(math.radians(60 * k + 30)), math.sin(math.radians(60 * k + 30))]) for k in range(6)]
    a, b = pitch * np.array([1.0, 0.0]), pitch * np.array([0.5, math.sqrt(3) / 2])      # to the next holes
    p, tris, n = [], [], int(r / pitch) + 2
    for i in range(-2 * n, 2 * n + 1):
        for j in range(-2 * n, 2 * n + 1):
            c = i * a + j * b
            if np.linalg.norm(c) > r + 2 * pitch:
                continue
            strips = [[c + corner[k], c + d + corner[(k + 4) % 6], c + d + corner[(k + 3) % 6], c + corner[(k + 1) % 6]] for k, d in ((5, a), (0, b), (1, b - a))]
            joints = [[c + corner[0], c + a + corner[2], c + b + corner[4]], [c + corner[1], c + b + corner[3], c + b - a + corner[5]]]
            for ring in strips + joints:
                piece = Polygon(ring).intersection(round_)
                if piece.area < 1e-4:
                    continue
                ring, m = list(piece.exterior.coords)[:-1], len(p)
                p += ring
                tris += [[m, m + k, m + k + 1] for k in range(1, len(ring) - 1)]
    p = np.array([(x, y, 0.0) for x, y in p]) + center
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
    t = np.linspace(0, 1, turns * 5 + 1)
    path = [a + (b - a) * k + r * (math.cos(2 * math.pi * turns * k) * e1 + math.sin(2 * math.pi * turns * k) * e2) for k in t]
    return pipe(path, wire, 3, False)


def band():
    """A stack's foot, where its two tabs hold it down: (height, radius)."""
    return [(TOP - 0.02, STACK_R + 0.14), (TOP + 0.06, STACK_R + 0.14), (TOP + 0.08, STACK_R)]


def straight_stack(c):
    """A plain stack with a rubber lip and a screen: (metal, lip, screen)."""
    metal = [lathe(c, Z, band() + [(TOP + STACK - 0.12, STACK_R)], 28),
             lathe(c, Z, [(TOP + STACK - 0.1, STACK_R - 0.05), (TOP - 0.3, STACK_R - 0.1)], 24)]
    mid, half = TOP + STACK - 0.13, 0.13
    turn = [(mid + half * math.sin(t), LIP_R - 0.13 + 0.13 * math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 5)]
    lip = lathe(c, Z, [(mid - half, STACK_R - 0.02)] + turn + [(mid + half - 0.04, STACK_R - 0.03), (mid, STACK_R - 0.07)], 28, True)
    return metal, [lip], [screen(c + Z * (mid + 0.03), STACK_R - 0.05)]


def flared_stack(c):
    """An open stack, its mouth flared out to a rolled lip."""
    foot, rise = TOP + STACK - 0.5, 0.45
    out = lambda t: (foot + rise * math.sin(t), STACK_R + (BELL_R - 0.05 - STACK_R) * (1 - math.cos(t)))    # noqa: E731
    flare = [out(t) for t in np.linspace(0, math.pi / 2, 6)]
    rim = [(foot + rise + 0.05 * math.sin(t), BELL_R - 0.05 + 0.05 * math.cos(t)) for t in np.linspace(-0.8, 2.2, 4)]
    inner = [(h + 0.03, r - 0.05) for h, r in (out(t) for t in np.linspace(1.25, 0, 4))]
    return [lathe(c, Z, band() + [(foot, STACK_R)], 32), lathe(c, Z, flare + rim + inner + [(TOP - 0.3, STACK_R - 0.1)], 32, True)], [], []


STACKS = {"screened": straight_stack, "flared": flared_stack}


def carburetor(style="screened"):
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
            steel += [lathe(at, Z, [(0, 0.34), (0.05, 0.34), (0.05, 0)], 12), bar(at + Z * 0.05, Z, 0.235, 0.32, 12, 0.03)]
            dark.append(em.disc(at + Z * 0.374, Z, 0.12, 6))
        steel.append(hexagon(X * e * (BORE + 1.61) + Z * SHAFT_Z, X * e, 0.5, 0.09))
        for a, b in SCREWS:                             # slotted, cheese-headed
            at = np.array([e * a, b, SEAM + 0.41])
            steel.append(bar(at, Z, 0.15, 0.13, 10, 0.02))
            dark.append(em.rounded_rect(at + Z * 0.134, Z, unit2(0.5 + a * 2.1 + b), 0.125, 0.018, 0.001, 1))
        for a, b in TABS:
            at, inn = c + np.array([e * a, b, TOP]), np.array([-e * a, -b, 0.0])
            brass += [plate([(0, 0, 0.2), (0.27, 0, 0.13)], at, Z, inn, 0.07, 0), hexagon(at + Z * 0.07, Z, 0.32, 0.17), bar(at + Z * 0.24, Z, 0.09, 0.1, 8)]
        # The plug over the progression holes; the mixture screw with its spring.
        way = np.array([e * 0.8, 0.6, 0.0])
        at = c + np.array([e * 0.8, 0.6, 3.3]) + way * 0.54
        brass.append(bar(at, way, 0.17, 0.05, 10))
        dark.append(em.rounded_rect(at + way * 0.054, way, (0.6 * e, -0.8, 0.5), 0.14, 0.02, 0.001, 1))
        a, way = np.array([e * (BORE - 0.45), 1.74, 1.08]), em.unit((0, 1, 0.15))
        brass += [spring(a, a + way * 0.42, 0.115, 0.026, 4), bar(a, way, 0.06, 0.44, 6), bar(a + way * 0.42, way, 0.15, 0.17, 10, 0.02)]
        # The stack, and down it the small venturi's top.
        for own, new in zip((stacks, lips, screens), STACKS[style](c)):
            own += new
        stacks.append(lathe(c, Z, [(TOP - 0.3, 0.42), (TOP + 1.3, 0.42), (TOP + 1.32, 0.35), (TOP + 0.6, 0.33)], 14))
        dark.append(em.disc(c + Z * (TOP + 0.62), Z, 0.34, 16))
        throats.append(em.disc(c + Z * (TOP - 0.28), Z, STACK_R - 0.09, 20))
    # The brass lid over the bowl's vent on its gauze, the filter's plug by it.
    brass += [slab(rect(-1.02, 1.02, -0.62, 0.68, 0.3, 3), (0, 0, 0), X, Y, TOP - 0.19, TOP - 0.13, caps=(False, True)),
              slab(rect(-0.92, 0.92, -0.5, 0.56, 0.28, 3), (0, 0, 0), X, Y, TOP - 0.14, TOP + 0.1, 0, 0.1, 2, (False, True)),
              lathe((0, -1.12, TOP - 0.21), Z, [(0, 0.4), (0.07, 0.4), (0.07, 0)], 14), hexagon((0, -1.12, TOP - 0.14), Z, 0.66, 0.2)]
    out = {"carburetor": [metal], "carburetor_hardware": steel, "carburetor_brass": brass, "carburetor_gaskets": gaskets,
           "carburetor_slots": dark, "carb_throat": throats, "velocity_stack": stacks, "velocity_stack_lip": lips, "velocity_stack_screen": screens}
    return {name: em.merge(pieces) for name, pieces in out.items() if pieces}


def unit2(t):
    return np.array([math.cos(t), math.sin(t), 0.0])


def place(mesh, at, side=1):
    """A mesh moved to at, for side -1 turned half round first, as the other bank's is."""
    p, n, i = mesh
    way = np.array([side, side, 1.0])
    return p * way + at, n * way, i


FINISHES = {"carburetor": mat("weber_grey", (0.40, 0.42, 0.44), 0.6, 0.45), "carburetor_hardware": STEEL, "carburetor_brass": BRASS,
            "carburetor_gaskets": mat("gasket", (0.30, 0.22, 0.12), 0.0, 0.8), "carburetor_slots": BLACK, "carb_throat": BLACK,
            "velocity_stack": SATIN_ALUMINUM, "velocity_stack_lip": RUBBER, "velocity_stack_screen": CHROME}


def main():
    ap = argparse.ArgumentParser(description="Build a Weber 48 IDA in SolidCraft and export it as a game GLB.")
    ap.add_argument("--stacks", default="screened", choices=sorted(STACKS), help="straight with screens (default), or flared and open")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    args = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    stem = "carb-weber-48ida" + ("" if args.stacks == "screened" else "-" + args.stacks)
    sc = os.path.abspath(args.sc or os.path.join(root, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(root, "assets", "parts", stem + ".glb"))
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    meshes = carburetor(args.stacks)
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "empty.json")
        with open(script, "w") as f:
            json.dump({"commands": [cmd("document.units", units="in")]}, f)
        SolidCraft(tool).run(script, "--save", sc)
        em.insert_meshes(SolidCraft(tool).run, sc, meshes, tmp)
    metal = {**FINISHES, **({"velocity_stack": POLISHED} if args.stacks == "flared" else {})}
    write_glb(glb, [(name, p * 0.0254 / 0.22, n, i, metal[name]) for name, (p, n, i) in meshes.items()])
    print(f"{os.path.relpath(sc, root)}\n{os.path.relpath(glb, root)}: {len(meshes)} bodies, {sum(len(i) for *_, i in meshes.values()) // 3} triangles")


if __name__ == "__main__":
    main()
