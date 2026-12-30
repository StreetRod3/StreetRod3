#!/usr/bin/env python3
"""Build a Stromberg WW two-barrel in SolidCraft and export it as a game GLB, a part of its own.

    python3 tools/stromberg.py

The Studebaker V8s' two-barrel from 1951 on, drawn by eye from photos of one (reference/parts/
stromberg-ww/) and scaled by its flange: the iron throttle body, the bowl with the power valve's
boss on its front, the cover with the fuel inlet and the air horn in one casting, the choke's round
housing on the left, the throttle's lever and the pump's rod on the right.

The model stands on its base's middle at the origin, +X toward the back of the car, +Y to its
right, +Z up, in the engine models' units of 0.22 m, as afb.py's does. Writes
resources/engines/carb-stromberg-ww.sc and assets/parts/carb-stromberg-ww.glb.
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_flathead import BLACK, CAST_IRON, STEEL, crease_normals, read_tris  # noqa: E402
from make_sbc import SBC, unit  # noqa: E402
from make_vw import BRASS, mat  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import castings as ca  # noqa: E402
import engine_meshes as em  # noqa: E402

STEM = "carb-stromberg-ww"
HEIGHT = 6.1        # its base to its air horn's top
FLANGE = (1.4, 2.25)
STUDS = [(x, y) for x in (-0.98, 0.98) for y in (-1.83, 1.83)]
BORES = [(0.0, -0.8, 0.75), (0.0, 0.8, 0.75)]
SHAFT_Z = 0.88
COVER_Z = 3.85      # where the cover sits on the bowl
CHOKE = (0.15, 5.25, 1.16)      # its housing's middle (x, z) and size
CHOKE_Y = (-2.0, -3.45)
SCREWS = [(x, y) for x in (-1.5, 1.5) for y in (-2.6, -0.95, 0.95, 2.6)]
HORN_R = 1.58
BOWL = mat("carb_zinc", (0.40, 0.38, 0.27), 0.5, 0.5)
COVER = mat("carb_bronze", (0.42, 0.30, 0.14), 0.55, 0.48)
CHOKE_PLATE = mat("carb_choke_plate", (0.22, 0.22, 0.23), 0.6, 0.5)


def throttle_body(p):
    y = p[:, 1]
    solid = ca.box(p, (-1.0, -1.75, 0.3), (1.0, 1.75, 1.45), 0.3)
    solid = ca.smin(solid, ca.box(p, (-1.45, -2.2, 1.15), (1.45, 2.2, 1.45), 0.12), 0.25)
    solid = ca.smin(solid, ca.rod(p, (0.0, -2.0, SHAFT_Z), (0.0, 2.6, SHAFT_Z), 0.3), 0.15)
    for s in (1, -1):       # the idle screws' bosses
        solid = ca.smin(solid, ca.post(p, (-0.9, s * 0.75, 0.85), (-1, 0, 0), 0.24, 0.3, 0.05), 0.12)
    solid = ca.smax(solid, 0.3 - p[:, 2], 0.02)
    return ca.smax(solid, np.abs(y) - 2.75, 0.03)


def bowl(p):
    x, y, z = p.T
    solid = ca.box(p, (-1.5, -2.7, 1.75), (1.5, 2.7, COVER_Z), 0.28)
    solid = ca.smin(solid, ca.box(p, (-1.35, -2.0, 1.45), (1.35, 2.0, 2.2), 0.2), 0.3)
    # A shallow panel in the front and the back between the ribs; the power valve's boss down the front.
    for s in (1, -1):
        solid = ca.smax(solid, -ca.box(p, (s * 1.62 - 0.2, -1.5, 1.9), (s * 1.62 + 0.2, 1.5, 3.6), 0.08), 0.1)
        for e in (1, -1):
            solid = ca.smin(solid, ca.rod(p, (s * 1.46, e * 1.62, 1.7), (s * 1.46, e * 1.62, 3.8), 0.17), 0.08)
            solid = ca.smin(solid, ca.post(p, (s * 1.45, e * 1.62, 1.45), (0, 0, 1), 0.34, 0.7, 0.06), 0.12)
    solid = ca.smin(solid, ca.box(p, (-2.05, -0.68, 2.3), (-1.2, 0.68, COVER_Z), 0.2), 0.12)
    for bx, by in SCREWS:
        solid = ca.smin(solid, ca.rod(p, (bx, by, 3.3), (bx, by, COVER_Z), 0.24), 0.12)
    return ca.smax(ca.smax(solid, z - COVER_Z, 0.02), 1.45 - z, 0.02)


def cover(p):
    x, y, z = p.T
    top = COVER_Z + 0.3
    solid = ca.box(p, (-1.55, -2.78, COVER_Z - 0.3), (1.55, 2.78, top), 0.1)
    solid = ca.smin(solid, ca.box(p, (-2.1, -0.75, COVER_Z - 0.3), (-1.0, 0.75, top + 0.05), 0.12), 0.12)
    for bx, by in SCREWS:
        solid = ca.smin(solid, ca.post(p, (bx, by, COVER_Z - 0.3), (0, 0, 1), 0.27, 0.62, 0.04), 0.08)
    # The horn, widening down into the cover; the inlet's boss on its front.
    r = np.hypot(x, y)
    wall = np.interp(z, [top, 4.9, HEIGHT], [1.8, HORN_R - 0.02, HORN_R - 0.02])
    solid = ca.smin(solid, np.maximum(r - wall, np.maximum(COVER_Z - z, z - HEIGHT)), 0.3)
    for zr, out in ((5.2, 0.1), (5.55, 0.06), (6.0, 0.08)):
        solid = ca.smin(solid, np.hypot(np.maximum(np.abs(r - HORN_R + 0.02) - 0.02, 0), np.maximum(np.abs(z - zr) - 0.03, 0)) - out, 0.04)
    solid = ca.smin(solid, ca.post(p, (-1.0, 0.0, 4.62), (-1, 0, 0), 0.42, 1.25, 0.06), 0.2)
    solid = ca.smin(solid, ca.box(p, (-1.9, -0.5, 4.0), (-1.0, 0.5, 4.7), 0.15), 0.15)
    solid = ca.smax(solid, -ca.post(p, (-1.9, 0.0, 4.62), (-1, 0, 0), 0.2, 1.0, 0.02), 0.02)
    # The choke's shaft across it, its housing on the left with the heat's inlet turned to the back.
    cx, cz, cr = CHOKE
    solid = ca.smin(solid, ca.rod(p, (0.0, 1.3, 5.1), (0.0, 2.0, 5.1), 0.22), 0.1)
    solid = ca.smin(solid, ca.rod(p, (0.0, -1.3, 5.1), (0.0, -2.2, 5.1), 0.24), 0.1)
    solid = ca.smin(solid, ca.post(p, (cx, CHOKE_Y[0], cz), (0, -1, 0), cr, CHOKE_Y[0] - CHOKE_Y[1], 0.12), 0.1)
    solid = ca.smin(solid, ca.post(p, (cx + 0.3, CHOKE_Y[0] - 0.55, cz - 0.55), (1, 0, 0), 0.36, 1.35, 0.05), 0.12)
    solid = ca.smax(solid, -np.maximum(r - HORN_R + 0.14, 4.5 - z), 0.03)
    return ca.smax(solid, z - HEIGHT, 0.02)


def drawn(d):
    """The flange, screws, choke's cap and levers."""
    sk = d.sketch("XY", "Flange", offset=0.0)
    d.rounded((-FLANGE[0], -FLANGE[1]), FLANGE, 0.4)
    for x, y, r in BORES:
        d.circle((x, y), r)
    d.finish()
    d.extrude(sk, "carburetor_base", 0.38)
    for k, (x, y) in enumerate(STUDS):
        sk = d.sketch("XY", f"Nut {k}", offset=0.38)
        d.hexagon((x, y), 0.5)
        d.finish()
        # The hood screen turns two at opposite corners, and draws those itself.
        d.extrude(sk, "carburetor_nuts_turned" + (" (10)" if k else "") if k in (0, 3) else f"carburetor_nuts ({10 + k})", 0.25)
    for k, (x, y) in enumerate(SCREWS):
        d.cylinder(f"carburetor_screws ({10 + k})", (x, y, COVER_Z + 0.3), (0, 0, 1), 0.32, 0.2)
    for k, (s, e) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        d.cylinder(f"carburetor_screws ({30 + k})", (s * 1.45, e * 1.62, 2.13), (0, 0, 1), 0.36, 0.22)
    cx, cz, cr = CHOKE
    d.revolve("carburetor_choke_cap", (cx, CHOKE_Y[1], cz), (0, -1, 0), (0, 0, 1),
              [(-0.02, 0.0), (-0.02, cr + 0.1), (0.16, cr + 0.1), (0.2, cr - 0.08), (0.34, cr - 0.2), (0.38, cr - 0.4), (0.38, 0.28), (0.6, 0.24), (0.6, 0.0)])
    for k in range(3):
        t = math.radians(90 + 120 * k)
        out = np.array([math.cos(t), 0.0, math.sin(t)])
        o = np.array([cx, CHOKE_Y[1] - 0.17, cz])
        sk, to2d = d.plane(o, (1, 0, 0), (0, -1, 0), f"Choke clamp {k}")
        side = np.array([-math.sin(t), 0.0, math.cos(t)])
        ring = [to2d(o + (cr + a) * out + b * side) for a, b in ((-0.3, 0.12), (-0.1, 0.34), (0.2, 0.2), (0.2, -0.2), (-0.1, -0.34), (-0.3, -0.12))]
        if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) < 0:
            ring = ring[::-1]
        d.poly(ring)
        d.finish()
        d.extrude(sk, f"carburetor_clamps ({10 + k})", 0.07)
        d.cylinder(f"carburetor_screws ({40 + k})", o + (cr + 0.02) * out + [0, -0.07, 0], (0, -1, 0), 0.26, 0.12)
    # The choke's plate in the horn, nearly shut, on its shaft.
    t = math.radians(14)
    way = np.array([math.sin(t), 0.0, math.cos(t)])
    d.cylinder("carburetor_choke_plate", np.array([0.0, 0.0, 5.1]) - 0.03 * way, way, 2 * (HORN_R - 0.17), 0.06)
    d.cylinder("carburetor_choke_shaft", (0.0, -HORN_R + 0.05, 5.1), (0, 1, 0), 0.2, 2 * HORN_R - 0.1)
    # The right side: the throttle's lever, the pump's rod up to its lever, the fast idle's rod.
    d.cylinder("carburetor_shaft", (0.0, 2.55, SHAFT_Z), (0, 1, 0), 0.3, 0.6)
    d.box("carburetor_lever", (-0.75, 2.92, SHAFT_Z - 0.35), (0.35, 3.02, SHAFT_Z + 0.35))
    d.box("carburetor_lever (10)", (-0.9, 1.75, 4.62), (-0.6, 3.1, 4.7))
    d.box("carburetor_lever (20)", (-0.25, 2.0, 4.95), (0.2, 2.08, 5.55))

    def rod(name, a, b):
        a, b = np.array(a, float), np.array(b, float)
        d.cylinder(name, a, unit(b - a), 0.12, float(np.linalg.norm(b - a)))
    rod("carburetor_rods", (-0.68, 3.08, SHAFT_Z), (-0.75, 3.02, 4.85))
    rod("carburetor_rods (10)", (0.2, 3.08, SHAFT_Z), (0.12, 2.15, 5.4))
    d.cylinder("carburetor_idle_screws", (-1.15, 0.75, 0.85), (-1, 0, 0), 0.26, 0.45)
    d.cylinder("carburetor_idle_screws (10)", (-1.15, -0.75, 0.85), (-1, 0, 0), 0.26, 0.45)


def meshes():
    jobs = {
        "carburetor_throttle_body": lambda: ca.skin(throttle_body, (-1.8, -3.1, 0.1), (1.8, 3.1, 1.7), 0.07, 1800),
        "carburetor": lambda: ca.skin(bowl, (-2.4, -3.1, 1.2), (2.0, 3.1, COVER_Z + 0.2), 0.07, 3800),
        "carburetor_air_horn": lambda: ca.skin(cover, (-2.7, -3.8, COVER_Z - 0.5), (2.4, 3.1, HEIGHT + 0.2), 0.07, 6500),
    }
    with ThreadPoolExecutor(3) as pool:
        out = dict(zip(jobs, pool.map(lambda f: f(), jobs.values())))
    out["carb_throat"] = em.disc((0, 0, 4.53), (0, 0, 1), HORN_R - 0.16, 24)
    return out


FINISHES = [("carb_throat", BLACK), ("carburetor_base", CAST_IRON), ("carburetor_throttle_body", CAST_IRON), ("carburetor_air_horn", COVER), ("carburetor_choke_cap", COVER),
            ("carburetor_choke_plate", CHOKE_PLATE), ("carburetor_choke_shaft", BRASS),
            ("carburetor_idle_screws", BRASS), ("carburetor_", STEEL), ("carburetor", BOWL)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    import make_fe
    sc = os.path.abspath(args.sc or os.path.join(make_fe.ROOT, "resources", "engines", STEM + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(make_fe.ROOT, "assets", "parts", STEM + ".glb"))
    tool, blender = (shutil.which(t) or t for t in (args.solidcraft, args.blender))
    d = SBC()
    drawn(d)
    with tempfile.TemporaryDirectory() as tmp:
        obj, script, thin = (os.path.join(tmp, f) for f in ("carb.obj", "carb.json", "thin.obj"))
        d.c.append(cmd("file.export_obj", path=obj))
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        SolidCraft(tool).run(script, "--save", sc)
        cast = meshes()
        em.insert_meshes(SolidCraft(tool).run, sc, cast, tmp)
        make_fe.reduce_obj(obj, thin, blender, [("carburetor_screws", "n40"), ("carburetor_base", "n400"), ("carburetor_rods", "n24"), ("carburetor_clamps", 0), ("carburetor_nuts", 0), ("carburetor_lever", 0), ("carburetor_idle_screws", "n40"), ("carburetor_shaft", "n40"), ("carburetor_choke_cap", "n400"), ("carburetor_choke_plate", "n180"), ("carburetor_choke_shaft", "n40")])
        import re
        bodies = {}
        for name, (p, t) in read_tris(thin).items():
            p, n, i = crease_normals(p, t)
            base = re.sub(r"([ _]\(-?\d+\))+$", "", name)
            if base in bodies:
                q, m, j = bodies[base]
                p, n, i = np.vstack([q, p]), np.vstack([m, n]), np.concatenate([j, i + len(q)])
            bodies[base] = (p, n, i)
    bodies.update(em.to_mm(cast))
    finish = lambda name: next(f for prefix, f in FINISHES if name.startswith(prefix))
    write_glb(glb, [(name, p * 0.001 / 0.22, n, i, finish(name)) for name, (p, n, i) in bodies.items()])
    print(f"{sc}\n{glb}: {len(bodies)} bodies, {sum(len(i) for *_, i in bodies.values()) // 3} triangles")


if __name__ == "__main__":
    main()
