#!/usr/bin/env python3
"""Draw what an engine's valve covers hide, and finned covers for it.

    python3 tools/valve_gear.py sbc --out DIR     # DIR/sbc-valve-gear.glb and its covers
    python3 tools/valve_gear.py bbc-454 --out DIR # the big-block's
    python3 tools/valve_gear.py sbf-302 --out DIR # the small-block Ford's, and sbf-351 on its tall deck
    python3 tools/valve_gear.py hemi-426 --out DIR # the 426 Hemi's
    python3 tools/valve_gear.py wedge-440 --out DIR # the big-block Chrysler wedges', and wedge-383 on the low deck
    python3 tools/valve_gear.py slant6 --out DIR # the slant six's
    python3 tools/valve_gear.py chevy-235 --out DIR # the Stovebolt's
    python3 tools/valve_gear.py fe --out DIR # the Ford FE's
    python3 tools/valve_gear.py studebaker --out DIR # the Studebaker V8's

Each GLB's meshes are written as a SolidCraft design too, resources/engines/STEM.sc, with every
piece a mesh body of its own: --sc DIR puts them elsewhere, --sc none skips them.

The covers are a part of their own, so the heads show without them: the springs under their
retainers, the rockers, the pushrods up to them. Each engine's gear is drawn from numbers in
the frame of its cover rail: x along the bank from its middle, c across the rail from its outer
edge toward the valley, u up off it. The meshes are exact, in inches, as engine_meshes.py's are.

The small-block Chevy's numbers are measured from the CAD of a 1965 L79 327 (tools/l79_to_glb.py),
which has the whole valve train: stamped rockers on studs, each a trough with a cup pressed in
its end for the pushrod, on a ball under a nut. Its finned covers follow the dimension sheet in
reference/parts/chevy-sbc/valve-covers: with plain fins the whole way across, or with the
sheet's Chevrolet script between short fins. The script needs shapely and mapbox_earcut.

The big-block Chevy's valves are canted: the intakes' stems lean 26 degrees off the bores
toward the valley and the exhausts' 17, each 4 degrees along the bank away from the other, so
the rockers stand in two rows. They alternate along the bank, exhaust first on the left. The
rockers are the small-block's drawn out to the big-block's 1.7 to 1, a guide plate under each
cylinder's two studs, and its covers are the small-block's to its own rail, with a flat for
the oil filler or the breather.

The small-block Ford's gear is the small-block Chevy's on its own valves, intake first on the
right, its covers on the Windsor's slant-ended outline: plain fins the whole length, or the Cobra
covers, black castings with a crowned face, COBRA over POWERED BY FORD in a panel among their
fins and a riveted plate, measured and traced from a photo of a set.

The 426 Hemi's is measured from Chrysler's 1963 layout of the head (reference/parts/426): two
shafts the length of it, the exhausts' long forged rockers on the outer one and the intakes'
short ones on the other, all slanting along the bank to their valves in line with the bores,
adjusters on their near ends, and the plugs' tubes up between the shafts. Both heads are the
one casting, turned round. Its finned covers are the stock ones' shape (make_hemi.py) in
polished aluminum with fins on both slopes and black between them.

The big-block Chrysler wedges' has one shaft a head, on five stands cast in it at the head bolts
inside the cover, with all the valves in a row on its outer side. The rockers are stamped shells
over the shaft, their outline and 1.5 to 1 arms from the drawing in Chrysler's B-RB racing manual
(reference/parts/mopar-big-block), scaled to fit between the stands; the valves lean 15 degrees
off the bores toward the valley. Heights and the head's floor are by proportion. Its finned
covers have a flat top with fins the length of it. There are two more kinds, after photos in
reference/parts/mopar-big-block/valve-covers: the stock shape in chrome with the Direct
Connection name (tools/mopar_lettering.py) pressed in a wider top between two ribs, and black
castings with thick fins that run out over their ends, after Edelbrock's but without the name.

The slant six's is measured off Chrysler's 1963 section of the 170 (reference/parts/slant-6),
straightened to the bank: one shaft the length of the head on seven stands cast in it, twelve
rockers with their adjusters on the pushrods' end, the valves leaning 13 degrees off the bores
and the head bolts beside the stands. Its finned cover is measured off a photo of Offenhauser's,
without the name: nine tall fins along the top, smooth sides and a smooth rear end.

The Stovebolt's is measured off the figures in the 1960 truck shop manual (reference/parts/
chevy-235/manual, pages 8-3 and 8-10 to 8-12): two shafts end to end on six stands with an oil
sleeve between them, a rocker each side of every stand, slanting along the shaft to its valve
and its pushrod, and the valves leaning 14.5 degrees off the bores toward the manifolds. Its
finned cover is after photos of two (its valve-cover-finned): eight fins on a crowned top, the
grooves between them running out over its ends.

The Ford FE's is off Ford's own drawings (reference/parts/ford-fe): the head's C5AE-F for where the
stands, springs and bolts are, the stand's C5AE-6531-A and the adjustable rocker's EDC-6529-C. Its
shaft stands on four iron supports bolted to the head, the valves leaning 13 degrees off the bores,
square to the rail. The pushrods come up through the intake, so they are make_fe.py's. The head's
floor between the drawings' heights is by eye, after a photo of a pair of heads without the shafts.

The Ford FE's covers are drawn in a frame of their own and turned to each side, the same part for
both. Their bodies are fields skinned by castings.py, with everything on top draped over them: the
Cobra Jet's fins, set out from Ford's drawing of the cover, and the Power by Ford name.

The Studebaker V8's is off the 1956 shop manual (reference/parts/studebaker-v8/rocker-gear): its
section of the engine squared to the bank and scaled by the head bolts, with a plan of the late
rocker for its widths and the photos of the R3's heads for the floor. One shaft on four stands, a
rocker straight out each side of each, springs between the pairs; the inner head bolts go down
through the stands, and the outer two stands' screws run on up as the cover's studs.
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import castings as ca  # noqa: E402
import engine_meshes as em  # noqa: E402
import make_bbc as bbc  # noqa: E402
import make_fe as fe  # noqa: E402
import make_hemi as hemi  # noqa: E402
import make_sbc as sbc  # noqa: E402
import make_sbf as sbf  # noqa: E402
import make_slant6 as slant  # noqa: E402
import make_stude as stude  # noqa: E402
import make_235 as stove  # noqa: E402
import make_wedge as wedge  # noqa: E402
import mopar_lettering  # noqa: E402
from make_flathead import RUBBER, STEEL  # noqa: E402
from make_vw import CORK, CRINKLE, POLISHED, bar, between, hexagon, lathe  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SPRING_STEEL = {"name": "spring steel", "pbrMetallicRoughness": {
    "baseColorFactor": [0.2, 0.21, 0.23, 1], "metallicFactor": 0.7, "roughnessFactor": 0.4}}
ROCKER_STEEL = {"name": "rocker steel", "pbrMetallicRoughness": {
    "baseColorFactor": [0.5, 0.49, 0.47, 1], "metallicFactor": 0.8, "roughnessFactor": 0.36}}
BARE_IRON = {"name": "bare iron", "pbrMetallicRoughness": {
    "baseColorFactor": [0.3, 0.28, 0.26, 1], "metallicFactor": 0.5, "roughnessFactor": 0.6}}
COVER_CHROME = {"name": "cover chrome", "pbrMetallicRoughness": {
    "baseColorFactor": [0.9, 0.9, 0.92, 1], "metallicFactor": 0.87, "roughnessFactor": 0.12}}     # as finish_covers()'s in the game
CAST_GROOVE = {"name": "cast aluminum", "pbrMetallicRoughness": {
    "baseColorFactor": [0.14, 0.14, 0.145, 1], "metallicFactor": 0.5, "roughnessFactor": 0.6}}       # between the FE covers' fins
FINISHES = [("valve_cover_chrome", COVER_CHROME), ("valve_cover_power", COVER_CHROME), ("rocker_casting", BARE_IRON), ("rocker_springs", SPRING_STEEL), ("rocker_arms", ROCKER_STEEL), ("rocker_holes", sbc.BLACK),
            ("rocker", STEEL), ("valve_cover_recess", CRINKLE), ("valve_cover_finned", POLISHED), ("valve_cover_groove", CAST_GROOVE), ("valve_cover_plate", STEEL), ("valve_cover_well", RUBBER),
            ("valve_cover_gasket", CORK), ("valve_cover_grommet", RUBBER), ("valve_cover_breather", sbc.BLACK), ("valve_cover_filler", sbc.CHROME),
            ("oil_filler", sbc.BLACK), ("valve_bolt", STEEL)]


class Rail:
    """A bank's cover rail: origin at the bank's middle on its outer edge."""

    def __init__(self, origin, across, up):
        self.o = np.asarray(origin, float)
        self.x, self.c, self.u = np.array([1.0, 0, 0]), em.unit(across), em.unit(up)

    def at(self, x, c, u):
        return self.o + x * self.x + c * self.c + u * self.u

    def way(self, x, c, u):
        return x * self.x + c * self.c + u * self.u


def spring(base, axis, r, wire, length, turns, sides=5, steps=13):
    """A coil spring standing on base, its first and last turns closed down on each other."""
    a = em.unit(axis)
    e1, e2 = em.frame(a)
    base = np.asarray(base, float)
    n = int(round(turns * steps))
    close = 0.75 * wire * 1.2           # how far the closed turns climb at each end
    p, nrm, tris = [], [], []
    for k in range(n + 1):
        q = k / steps
        open_ = np.clip((q - 0.75) / (turns - 1.5), 0, 1)
        h = wire / 2 + close * (min(q, 0.75) + max(q - turns + 0.75, 0)) / 0.75 + open_ * (length - wire - 2 * close)
        out = math.cos(2 * math.pi * q) * e1 + math.sin(2 * math.pi * q) * e2
        for m in range(sides):
            t = 2 * math.pi * m / sides
            w = math.cos(t) * out + math.sin(t) * a
            p.append(base + a * h + out * r + w * wire / 2)
            nrm.append(w)
    for k in range(n):
        for m in range(sides):
            b, c = k * sides + m, k * sides + (m + 1) % sides
            tris += [[b, c, c + sides], [b, c + sides, b + sides]]
    return em.orient(p, nrm, tris)


def loft(rows, closed=True):
    """A skin through rows of as many points, its normals from its shape; ends capped."""
    rows = np.asarray(rows, float)
    m = rows.shape[1]
    p = rows.reshape(-1, 3)
    tris = []
    for i in range(len(rows) - 1):
        for k in range(m if closed else m - 1):
            a, b = i * m + k, i * m + (k + 1) % m
            tris += [[a, b, b + m], [a, b + m, a + m]]
    for row, flip in ((0, True), (len(rows) - 1, False)):
        for k in range(1, m // 2):
            q = [row * m + v for v in (k - 1, k, m - k - 1)] , [row * m + v for v in (k - 1, m - k - 1, m - k)]
            tris += [t[::-1] if flip else t for t in q]
    return p, np.array(tris)


def creased(p, tris, degrees=38.0):
    """Normals for a skin wound outward: smooth but for its edges."""
    pp, nn, ii = sbc.crease_normals(p, np.asarray(tris), degrees)
    return pp, nn, np.asarray(ii, dtype=np.uint32).ravel()


# A stamped rocker's sections from the valve's end to the pushrod's: across c, half its width,
# its sides' top, its floor beside and at the middle, its underside beside and at the middle.
STAMPED = [
    (1.74, 0.16, 1.47, 1.45, 1.45, 1.22, 1.22), (1.80, 0.23, 1.50, 1.24, 1.24, 1.13, 1.13),
    (1.90, 0.27, 1.54, 1.15, 1.15, 1.08, 1.07), (2.05, 0.32, 1.59, 1.10, 1.09, 1.04, 1.03),
    (2.30, 0.38, 1.65, 1.12, 1.11, 1.07, 1.06), (2.50, 0.42, 1.68, 1.14, 1.12, 1.09, 1.07),
    (2.65, 0.45, 1.69, 1.10, 1.06, 1.02, 0.98), (2.76, 0.48, 1.69, 1.00, 0.88, 0.75, 0.62),
    (2.86, 0.50, 1.69, 0.88, 0.60, 0.48, 0.32), (3.00, 0.51, 1.69, 0.82, 0.36, 0.36, 0.13),
    (3.24, 0.52, 1.65, 0.80, 0.26, 0.33, 0.04), (3.45, 0.53, 1.60, 0.78, 0.36, 0.33, 0.09),
    (3.60, 0.53, 1.55, 0.74, 0.44, 0.33, 0.17), (3.75, 0.53, 1.49, 0.74, 0.67, 0.46, 0.42),
    (3.85, 0.52, 1.45, 0.86, 0.84, 0.74, 0.74), (3.95, 0.50, 1.42, 0.89, 0.89, 0.83, 0.83),
    (4.10, 0.46, 1.33, 0.93, 0.93, 0.86, 0.86), (4.22, 0.37, 1.24, 0.95, 0.95, 0.86, 0.86),
    (4.31, 0.26, 1.18, 1.10, 1.10, 0.88, 0.88)]


def stamped_rocker(rail, valve_x, stud, rod_x, size=(1.0, 1.0, 1.0), lift=0.0, pivot=3.21):
    """A stamped rocker over the valve at valve_x, its middle on the stud (x, c), out to the
    pushrod at rod_x: a trough, with the pushrod's cup standing in its far end. The sections are
    the small-block's, its stud at pivot; size stretches them out to the valve, out to the
    pushrod and in width for another engine's, and lift raises them."""
    kv, kr, kw = size

    def at_c(c):
        return stud[1] - 0.08 + (c - pivot) * (kv if c < pivot else kr)

    turn = pivot + 0.08
    rows = []
    c0, c1 = STAMPED[0][0], 4.0
    wall = 0.055
    for c, w, top, f0, f1, b0, b1 in STAMPED:
        if c <= turn:
            x = valve_x + (stud[0] - valve_x) * (c - c0) / (turn - c0)
        else:
            x = stud[0] + (rod_x - stud[0]) * (c - turn) / (c1 - turn)
        w *= kw
        rc = min(0.11, w * 0.45)
        half = [(w, top)]
        for k in range(4):
            t = math.pi / 2 * k / 3
            half.append((w - rc + rc * math.cos(t), b0 + rc - rc * math.sin(t)))
        flat = w - rc
        half += [(flat * q, b1 + (b0 - b1) * q * q) for q in (0.66, 0.33)]
        under = half + [(0.0, b1)] + [(-a, b) for a, b in half[::-1]]
        wi, ri = w - wall, min(0.08, w * 0.4)
        inner = [(wi, top)]
        for k in range(4):
            t = math.pi / 2 * k / 3
            inner.append((wi - ri + ri * math.cos(t), min(f0 + ri - ri * math.sin(t), top - 0.01)))
        inner += [((wi - ri) * q, f1 + (f0 - f1) * q * q) for q in (0.66, 0.33)]
        over = [(-a, b) for a, b in inner] + [(0.0, f1)] + inner[::-1]
        rows.append([rail.at(x + a, at_c(c), b + lift) for a, b in under + over])
    p, tris = loft(rows)
    # The way round is told by the skin's own volume.
    q = p[tris]
    if np.einsum("ij,ij->i", q[:, 0] - p.mean(axis=0), np.cross(q[:, 1] - p.mean(axis=0), q[:, 2] - p.mean(axis=0))).sum() < 0:
        tris = tris[:, ::-1]
    skin = creased(p, tris)
    dome = lathe(rail.at(rod_x, at_c(4.0), 0.86 + lift), rail.way(0, -0.16, 0.987),
                 [(0, 0.21), (0.05, 0.205)] + [(0.05 + 0.205 * math.sin(t), 0.205 * math.cos(t)) for t in np.linspace(0.25, math.pi / 2, 5)], 14, True)
    return em.merge([skin, dome])


def valve_stack(seat, lean, springs, steel, wide=1.0, extra=0.0, fine=1.0, coil=(5, 13)):
    """A valve's spring on its seat, the stem up through its retainer and keepers, the seal
    under it. The small-block's, or wide times that across and extra taller. fine scales how many
    sides its round pieces have; coil is the spring's: round its wire, and to a turn."""
    sides = lambda n: max(8, round(n * fine))
    springs.append(spring(seat + lean * 0.04, lean, 0.545 * wide, 0.17 * wide, 1.66 + extra, 5.2, *coil))
    steel.append(lathe(seat, lean, [(0, 0.63 * wide), (0.05, 0.63 * wide), (0.05, 0.3)], sides(24)))
    steel.append(bar(seat, lean, 0.17, 1.955 + extra, sides(14), 0.02))
    steel.append(lathe(seat + lean * 0.05, lean, [(0, 0.33), (0.62, 0.33), (0.72, 0.2)], sides(16)))
    steel.append(lathe(seat + lean * (1.42 + extra), lean, [(u, r * wide if r > 0.3 else r) for u, r in (
        (0, 0.4), (0.2, 0.44), (0.24, 0.625), (0.32, 0.625), (0.38, 0.59), (0.4, 0.42), (0.5, 0.36), (0.5, 0.27), (0.44, 0.17))], sides(24)))


def stud_stack(foot, up, steel):
    """A rocker's stud screwed into the head at foot, with the ball it turns on and the nut."""
    steel += [hexagon(foot, up, 0.62, 0.36), lathe(foot + up * 0.36, up, [(0, 0.3), (0.12, 0.21), (1.92, 0.2), (1.98, 0.17), (1.98, 0)], 14)]
    steel.append(lathe(foot + up * 0.92, up, [(0, 0.2), (0.07, 0.31), (0.2, 0.345), (0.43, 0.345), (0.43, 0.2)], 20))
    steel += [hexagon(foot + up * 1.36, up, 0.61, 0.4), lathe(foot + up * 1.76, up, [(0, 0.29), (0.07, 0.26), (0.07, 0.2)], 14)]


def stud_gear(rail, valves, studs, rods, spec):
    """A bank's gear with a stamped rocker on a stud for each valve: {part: mesh}."""
    lean = rail.way(0, *em.unit(spec["valve_lean"]))
    rod_way = rail.way(0, *em.unit(spec["rod_lean"]))
    springs, arms, steel, holes = [], [], [], []
    floor = spec["floor"]
    for vx, sx, rx in zip(valves, studs, rods):
        c0, u0 = spec["seat"]
        valve_stack(rail.at(vx, c0, u0), lean, springs, steel)
        sc = spec["stud_c"]
        up = rail.way(0, *em.unit(spec["stud_lean"]))
        stud_stack(rail.at(sx, sc - 0.16 * 0.95, floor), up, steel)
        arms.append(stamped_rocker(rail, vx, (sx, sc + 0.08), rx))
        top = rail.at(rx, 4.0, 0.9)
        run = (0.9 - floor) / em.unit(spec["rod_lean"])[1]
        base = top - rod_way * run
        steel.append(bar(base, rod_way, 0.155, run + 0.06, 10))
        holes.append(em.disc(base + rail.u * 0.005, rail.u, 0.29, 14))
    return {"springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


# The small-block Chevy.

# Along the left bank, from the bank's middle; the right bank's are the same turned round.
SBC_VALVES = (-7.61, -5.76, -3.07, -1.21, 1.17, 3.03, 5.72, 7.58)
SBC_STUDS = (-7.63, -5.95, -3.06, -1.38, 1.17, 2.84, 5.79, 7.47)
SBC_RODS = (-7.59, -6.09, -3.03, -1.49, 1.20, 2.73, 5.86, 7.40)
SBC_GEAR = {"floor": -0.86, "seat": (1.74, -0.86), "valve_lean": (0.158, 0.987), "stud_c": 3.21, "stud_lean": (0.159, 0.987),
            "rod_lean": (-0.16, 0.987)}

# The finned covers: the flange's thickness, the height of the face between the fins and of
# the fins, how far the sides stand in from the flange at the foot, the draft of the outer and
# inner sides and the ends, the rounding of the top edge.
FINNED = {"flange": 0.36, "face": 3.14, "fin": 3.35, "inset": 0.4, "draft": (0.15, 0.05, 0.17), "round": 0.62, "gasket": 0.09}
# The covers' bolts and flange stand a little further in than the stamped covers' on the
# exhaust side, clear of the cast manifolds' arms, which come right up beside the thicker flange.
SBC_FINNED_FLANGE = (0.05, 4.8, 9.81, 0.1)
SBC_FINNED_BOLTS = [(x, 0.36 if c < 2 else c) for x, c in sbc.COVER_BOLTS]
SBC_FINS = [2.47 + 0.345 * k for k in range(-3, 4)]    # across, from the flange's outer edge


# The Chevrolet script, traced from the dimension sheet as strokes with round ends, in its
# pixels (y down): (points, half the stroke's width). Its scale, its middle and baseline.
SCRIPT_SCALE = 192.7
SCRIPT_MID = (1347.0, 196.0)
_E = [([(770, 194), (806, 156), (834, 126), (864, 126)], 13), ([(812, 160), (838, 160), (846, 144)], 11), ([(800, 180), (826, 180)], 13)]
SCRIPT = [
    ([(344, 80), (322, 60), (285, 52), (225, 61), (150, 83), (85, 112), (52, 140), (44, 166), (60, 188), (94, 196), (506, 196)], 15),
    ([(506, 196), (560, 68)], 14), ([(542, 128), (566, 124), (573, 150), (560, 190)], 13),
    ([(564, 196), (1284, 196)], 15), *_E,
    ([(1034, 190), (1060, 124)], 13), ([(1082, 188), (1128, 124)], 14),
    ([(1284, 196), (1342, 122), (1378, 122), (1390, 138), (1370, 188)], 14), ([(1374, 196), (2660, 196)], 15),
    ([(1572, 172), (1572, 148), (1588, 126), (1612, 124), (1632, 142), (1634, 168), (1636, 190)], 12), ([(1572, 168), (1548, 192)], 12),
    ([(1862, 190), (1918, 68)], 14), *[([(x + 1328, y) for x, y in pts], w) for pts, w in _E],
    ([(2388, 188), (2440, 68)], 14), ([(2388, 116), (2466, 116)], 13)]
# The short fins beside it: the row, and how far out from the middle each starts.
SCRIPT_FINS = {1: 7.1, 0: 7.3, -1: 7.5}


def script_shape():
    """The script as one shape in inches, its baseline on y = 0 and its middle on x = 0."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    ink = unary_union([LineString([((x - SCRIPT_MID[0]) / SCRIPT_SCALE, (SCRIPT_MID[1] - y) / SCRIPT_SCALE) for x, y in pts])
                       .buffer(w / SCRIPT_SCALE, quad_segs=4) for pts, w in SCRIPT])
    return ink.simplify(0.005)


def raised(shape, at, up, u0, u1, bevel=0.02):
    """A flat shape standing up from u0 to u1, its top edge bevelled; at(x, y, u) places it."""
    import mapbox_earcut
    from shapely.geometry import MultiPolygon, Point
    pieces = []
    top = shape.buffer(-bevel, join_style=2).simplify(0.003)

    def each(sh):
        return [g for g in (sh.geoms if isinstance(sh, MultiPolygon) else [sh]) if g.area > 1e-4]

    for poly in each(shape):
        for ring in [poly.exterior, *poly.interiors]:
            xy = np.array(ring.coords)
            for (a, b) in zip(xy, xy[1:]):
                n2 = np.array([b[1] - a[1], a[0] - b[0]]) / max(np.linalg.norm(b - a), 1e-9)
                if poly.buffer(1e-6).contains(Point(*((a + b) / 2 + n2 * 0.002))):
                    n2 = -n2
                n = em.unit(at(*n2, 0.0) - at(0.0, 0.0, 0.0))
                pieces.append(em.orient([at(*a, u0), at(*b, u0), at(*b, u1), at(*a, u1)], [n] * 4, [[0, 1, 2], [0, 2, 3]]))
    for poly in each(top):
        rings = [np.array(q.coords)[:-1] for q in [poly.exterior, *poly.interiors]]
        flat = np.vstack(rings)
        idx = mapbox_earcut.triangulate_float64(flat, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)
        pieces.append(em.orient([at(x, y, u1 + bevel * 0.6) for x, y in flat], [up] * len(flat), idx.tolist()))
    # The bevel between the two outlines, as a skirt under the top's edge.
    for poly in each(top):
        for ring in [poly.exterior, *poly.interiors]:
            xy = np.array(ring.coords)
            for a, b in zip(xy, xy[1:]):
                e = np.array([b[1] - a[1], a[0] - b[0]]) / max(np.linalg.norm(b - a), 1e-9)
                if poly.contains(Point(*((a + b) / 2 + e * 0.002))):
                    e = -e
                n = em.unit(em.unit(at(*e, 0.0) - at(0.0, 0.0, 0.0)) + up)
                pieces.append(em.orient([at(*a, u1 + bevel * 0.6), at(*b, u1 + bevel * 0.6), at(*(b + e * bevel), u1), at(*(a + e * bevel), u1)],
                                        [n] * 4, [[0, 1, 2], [0, 2, 3]]))
    return em.merge(pieces)


def cover_ring(half, c0, c1, r, bolts, notch, seg=8):
    """A cover's outline at one height: a rounded rectangle, pressed in round each bolt."""
    pts, nrm = [], []
    r = max(min(r, half * 0.9, (c1 - c0) * 0.45), 0.02)

    def side(xa, xb, c, out):
        xs = np.linspace(xa, xb, 97)[1:-1]
        for x in xs:
            push = 0.0
            for bx, bc in bolts:
                if (bc < 2) == (out < 0) and abs(x - bx) < notch:
                    # A round bite, its middle on the bolt.
                    push = max(push, (bc - out * math.sqrt(notch ** 2 - (x - bx) ** 2) - c) * -out)
            pts.append((x, c - out * max(push, 0.0)))

    def corner(cx, cc, a0):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cc + r * math.sin(a)))

    corner(-half + r, c0 + r, 180)
    side(-half + r, half - r, c0, -1)
    corner(half - r, c0 + r, 270)
    corner(half - r, c1 - r, 0)
    side(half - r, -half + r, c1, 1)
    corner(-half + r, c1 - r, 90)
    return pts


def cut_round(bars, flat, least=0.8):
    """The fins (c, from, to) stopped short of a round flat (x, c, radius), less the stubs."""
    fx, fc, fr = flat
    out = []
    for c, x0, x1 in bars:
        reach = math.sqrt(max((fr + 0.17) ** 2 - (c - fc) ** 2, 0.0))
        out += [(c, x0, x1)] if not reach else [(c, a, b) for a, b in ((x0, min(x1, fx - reach)), (max(x0, fx + reach), x1)) if b - a > least]
    return out


def fin_bars(rail, bars, g, face, fin, black, bright):
    """Fins (c, from, to) from a cover's face up to fin, both over the gasket's top g: their
    sides go in black, their tops in bright."""
    for c, x0, x1 in bars:
        # Each a bar of trapezoid section with its ends rounded over, its top polished.
        foot, tip = 0.105, 0.065
        rings, ways = [], []
        for w, u, inset in ((foot, face - 0.06, 0.0), (tip + 0.012, fin - 0.012, 0.07), (tip, fin, 0.085)):
            ts = np.linspace(-math.pi / 2, math.pi / 2, 7)
            line = [(x1 - inset - w + w * math.cos(a), w * math.sin(a), math.cos(a), math.sin(a)) for a in ts]
            line += [(x0 + inset + w - w * math.cos(a), -w * math.sin(a), -math.cos(a), -math.sin(a)) for a in ts]
            rings.append(np.array([rail.at(x, c + y, g + u) for x, y, _, _ in line]))
            ways = np.array([em.unit(rail.way(a, b, 0.25)) for _, _, a, b in line])
        black.append(between(rings[0], rings[1], ways))
        bright.append(between(rings[1], rings[2], np.array([em.unit(w + rail.u) for w in ways])))
        n = len(rings[2])
        bright.append(em.orient(np.vstack([rings[2].mean(axis=0), rings[2]]), np.tile(rail.u, (n + 1, 1)), [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)]))


def finned_cover(rail, flange, bolts, fins, spec, script=0, flat=None):
    """One finned cover: {part: mesh}. With script, 1 or -1 for which way along x it reads,
    the Chevrolet script stands between short fins in the middle rows. The fins stop short of
    a round flat (x, c, radius) as high as they are."""
    fc0, fc1, fh, _ = flange
    g, ft = spec["gasket"], spec["flange"]
    d0, d1, de = spec["draft"]
    i0, i1 = spec.get("insets", (spec["inset"], spec["inset"]))
    bite = spec.get("bite", 0.35)
    face, rnd = spec["face"], spec["round"]

    def ring(u, grow=0.0, notch=0.0):
        h = u - ft
        return cover_ring(fh - spec["inset"] - de * h + grow, fc0 + i0 + d0 * h - grow,
                          fc1 - i1 - d1 * h + grow, 0.75 + 0.05 * h + min(grow, 0), bolts, notch)

    def flange_ring(grow=0.0):
        return cover_ring(fh + grow, fc0 - grow, fc1 + grow, 0.75, bolts, 0.0)

    rows = [(g, flange_ring()), (g + ft - 0.05, flange_ring()), (g + ft, flange_ring(-0.05)), (g + ft + 0.001, ring(ft, 0.12, bite + 0.01)),
            (g + ft + 0.04, ring(ft, 0.05, bite + 0.01)), (g + ft + 0.14, ring(ft + 0.14, 0.0, bite))]
    top = face - rnd
    for u in np.linspace(ft + 0.4, top, 7):
        # The bolts' bites run out going up the side.
        q = (u - ft) / 1.9
        rows.append((g + u, ring(u, 0.0, bite * math.sqrt(max(1 - q * q, 0.0)))))
    for k in range(1, 7):
        t = math.pi / 2 * k / 6
        rows.append((g + top + rnd * math.sin(t), ring(top, -rnd * (1 - math.cos(t)))))
    pts = np.array([[rail.at(x, c, u) for x, c in ring_] for u, ring_ in rows])
    m = pts.shape[1]
    tris = []
    for i in range(len(pts) - 1):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            tris += [[a, b, b + m], [a, b + m, a + m]]
    p = pts.reshape(-1, 3)
    tris = np.array(tris)
    if np.linalg.det(np.array([rail.x, rail.c, rail.u])) < 0:
        tris = tris[:, ::-1]
    bright = [creased(p, tris)]
    # The face, flat across the top: what the fins stand on.
    last = pts[-1]
    black = [em.orient(np.vstack([last.mean(axis=0), last]), np.tile(rail.u, (m + 1, 1)), [[0, 1 + k, 1 + (k + 1) % m] for k in range(m)])]
    under = pts[0]
    black.append(em.orient(np.vstack([under.mean(axis=0), under]), np.tile(-rail.u, (m + 1, 1)), [[0, 1 + k, 1 + (k + 1) % m] for k in range(m)]))
    half = fh - spec["inset"] - de * (top - ft) - rnd + 0.05
    bars = [(c, -half, half) for c in fins]
    if script:
        rows_ = {round(k - (len(fins) - 1) / 2): c for k, c in enumerate(fins)}
        bars = [(c, -half, half) for k, c in rows_.items() if k not in SCRIPT_FINS]
        for k, x in SCRIPT_FINS.items():
            bars += [(rows_[k], -half, -x), (rows_[k], x, half)]
        base = rows_[-1]
        bright.append(raised(script_shape(), lambda x, y, u: rail.at(x * script, base + y, g + u), rail.u, face - 0.02, spec["fin"] - 0.012))
    if flat:
        fx, fc, fr = flat
        bars = cut_round(bars, flat)
        bright.append(lathe(rail.at(fx, fc, g + face - 0.05), rail.u, [(0, fr), (spec["fin"] - face, fr), (spec["fin"] - face + 0.05, fr - 0.06), (spec["fin"] - face + 0.05, 0)], 36))
    fin_bars(rail, bars, g, face, spec["fin"], black, bright)
    gasket = np.array([[rail.at(x, c, u) for x, c in flange_ring(0.02)] for u in (0.0, g)])
    gn = np.array([rail.way(*em.unit([x / fh, (c - (fc0 + fc1) / 2) / ((fc1 - fc0) / 2), 0]))
                   if abs(x) > fh - 0.8 else rail.way(0, math.copysign(1, c - 2), 0) for x, c in flange_ring(0.02)])
    out = {"finned": em.merge(bright), "recess": em.merge(black), "gasket": between(gasket[0], gasket[1], gn)}
    for i, (x, c) in enumerate(bolts):
        out[f"bolt_{i}"] = em.merge([lathe(rail.at(x, c, g + ft), rail.u, [(0, 0.2), (0.04, 0.2), (0.05, 0.18), (0.05, 0)], 18),
                 hexagon(rail.at(x, c, g + ft + 0.05), rail.u, 0.34, 0.2)])
    return out


def sbc_rail(s):
    o, across, up = sbc.rail_frame(s)
    return Rail(sbc.p3(sbc.bank_x(s, 0.0), o), sbc.v3(across), sbc.v3(up))


def sbc_meshes():
    """The small-block's gear, its finned covers and those with the script: {stem: {name: mesh}}."""
    gear, plain, script = {}, {}, {}
    for s in (1, -1):
        rail = sbc_rail(s)
        rows = [[v * -s for v in row][::-s] for row in (SBC_VALVES, SBC_STUDS, SBC_RODS)]
        for part, mesh in stud_gear(rail, *rows, SBC_GEAR).items():
            gear[f"cylinder_head_{s}_rocker_{part}"] = mesh
        for covers, reads in ((plain, 0), (script, -s)):
            for part, mesh in finned_cover(rail, SBC_FINNED_FLANGE, SBC_FINNED_BOLTS, SBC_FINS, FINNED, reads).items():
                covers[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
    return {"valve-gear": gear, "valve-covers-finned": plain, "valve-covers-script": script}


# The big-block Chevy.

# For the two kinds of valve, in the rail's frame: how far along from the bore the stem's top is,
# where across and how high; its lean; how far along the stud and the pushrod's top are; the
# pushrod's lean. The rail falls 20 degrees toward the valley, so the intakes' stems lean 6
# degrees that way off its up and the exhausts' 3 the other.
BBC_VALVES = {"in": {"top": (1.35, 2.9, 0.9), "lean": (0.07, 0.103, 0.992), "stud": 1.19, "rod": 1.1, "rod_lean": (0.0, -0.25, 0.968)},
              "ex": {"top": (1.35, 1.6, 0.9), "lean": (0.07, -0.054, 0.996), "stud": 1.19, "rod": 1.1, "rod_lean": (0.0, -0.45, 0.893)}}
BBC_STEM = 2.1          # the seat to the stem's top
BBC_ROCKER = (1.2, 1.1, 1.08)       # against the small-block's: out to the valve, to the pushrod, across
BBC_PIVOT = 1.43        # the stem's top to the stud, across
BBC_STUD_FOOT = -1.04   # on the guide plates
BBC_PLATE_T = 0.09
BBC_FINNED_FLANGE = (0.05, 6.34, 10.6, 0.1)
BBC_FINS = [3.2 + 0.375 * k for k in range(-5, 6)]
BBC_FLAT = (8.4, 3.2, 1.0)          # the oil filler's on the left cover, the breather's on the right


def filler_cap(at, up):
    """The oil filler's cap on its neck."""
    return {"valve_cover_filler_neck": lathe(at, up, [(0, 0.72), (0.25, 0.72)], 32),
            "oil_filler_cap": lathe(at + up * 0.22, up, [(0, 0.7), (0, 0.92), (0.05, 0.95), (0.4, 0.95), (0.5, 0.86), (0.5, 0)], 40)}


def breather(at, up):
    """The breather on its neck."""
    return {"valve_cover_breather_neck": lathe(at, up, [(0, 0.6), (0.3, 0.6)], 32),
            "valve_cover_breather": lathe(at + up * 0.25, up, [(0, 0.6), (0, 0.92), (0.05, 0.95), (0.65, 0.95), (0.75, 0.86), (0.75, 0)], 40)}


def placed(rail, shape, u, up=1.0):
    """A flat shape in the rail's frame at height u, facing up (or down)."""
    import mapbox_earcut
    pieces = []
    for poly in (shape.geoms if hasattr(shape, "geoms") else [shape]):
        rings = [np.array(q.coords)[:-1, :2] for q in [poly.exterior, *poly.interiors]]
        flat = np.vstack(rings)
        idx = mapbox_earcut.triangulate_float64(flat, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)
        pieces.append(em.orient([rail.at(x, c, u) for x, c in flat], [rail.u * up] * len(flat), idx.tolist()))
    return em.merge(pieces)


def pocket_casting(rail, cut, depth, rail_top):
    """The bare iron the paint does not reach: the pocket's floor and walls, just inside the cut
    in the head (its outline, x and c), and the rail's top round it, a shape over the cut's."""
    from shapely.geometry import Polygon
    inside = Polygon(cut).buffer(-0.015, join_style=2)
    xy = np.array(inside.exterior.coords)
    floor = -depth + 0.015
    walls = []
    way = 1 if inside.exterior.is_ccw else -1
    p, t = [], []
    for k, (x, c) in enumerate(xy):
        p += [rail.at(x, c, floor), rail.at(x, c, 0.012)]
    for k in range(len(xy) - 1):
        t += [[2 * k, 2 * k + 1, 2 * k + 3], [2 * k, 2 * k + 3, 2 * k + 2]]
    p, t = np.array(p), np.array(t)
    a = xy[1] - xy[0]
    inward = rail.way(-a[1] * way, a[0] * way, 0.0)
    if np.cross(p[t[0][1]] - p[t[0][0]], p[t[0][2]] - p[t[0][0]]) @ inward < 0:
        t = t[:, ::-1]
    walls.append(creased(p, t))
    return em.merge([placed(rail, inside, floor), placed(rail, rail_top.difference(inside), 0.012), *walls])


def bbc_gear(rail, turn):
    """A bank's gear: {part: mesh}. turn is 1 on the left bank, -1 on the right, whose head is
    the same one turned round."""
    from shapely.geometry import LineString, box
    from shapely.ops import unary_union
    springs, arms, steel, holes = [], [], [], []
    casting = [pocket_casting(rail, sbc.rocker_pocket_outline(bbc.ROCKER_POCKET, bbc.COVER_BOLTS), bbc.ROCKER_POCKET[5], box(-10.2, 0.03, 10.2, 6.36))]
    floor = -bbc.ROCKER_POCKET[5] + 0.015
    boss = BBC_STUD_FOOT - BBC_PLATE_T
    for bore in bbc.BORE_X:
        plate, slots = [], []
        studs = []
        for kind, along in (("ex", -1), ("in", 1)):
            v = BBC_VALVES[kind]
            k = along * turn
            x = bore + v["top"][0] * k
            lean = em.unit(rail.way(v["lean"][0] * k, *v["lean"][1:]))
            top = rail.at(x, *v["top"][1:])
            seat = top - lean * BBC_STEM
            valve_stack(seat, lean, springs, steel, 1.2, BBC_STEM - 1.955)
            low = (seat - rail.o) @ rail.u
            casting.append(lathe(seat - lean * (low - floor + 0.1), lean, [(0, 0.86), (low - floor + 0.06, 0.86), (low - floor + 0.1, 0.8), (low - floor + 0.1, 0)], 28))
            pivot = (bore + v["stud"] * k, v["top"][1] + BBC_PIVOT)
            rod_x = bore + v["rod"] * k
            lift = v["top"][2] - 1.07
            arms.append(stamped_rocker(rail, x, (pivot[0], pivot[1] + 0.08), rod_x, BBC_ROCKER, lift))
            stud_stack(rail.at(*pivot, BBC_STUD_FOOT), rail.u, steel)
            casting.append(lathe(rail.at(*pivot, floor), rail.u, [(0, 0.5), (0.06, 0.44), (boss - floor, 0.42), (boss - floor, 0)], 24))
            studs.append(pivot)
            rl = np.array(v["rod_lean"][1:])
            cup = np.array([pivot[1] + (4.0 - 3.21) * BBC_ROCKER[1], 0.9 + lift])
            foot = cup - rl * (cup[1] - floor) / rl[1]
            way = em.unit(rail.way(0.0, *rl))
            steel.append(bar(rail.at(rod_x, *foot), way, 0.19, (cup[1] - floor) / em.unit(rl)[1] + 0.06, 12))
            holes.append(em.disc(rail.at(rod_x, foot[0], floor + 0.006), rail.u, 0.27, 16))
            at_plate = cup - rl * (cup[1] - BBC_STUD_FOOT) / rl[1]
            plate.append(LineString([pivot, (rod_x, at_plate[0] + 0.1)]).buffer(0.34))
            slots.append(LineString([(rod_x, at_plate[0] - 0.12), (rod_x, at_plate[0] + 1.0)]).buffer(0.13))
        shape = unary_union(plate + [LineString(studs).buffer(0.4)]).difference(unary_union(slots)).simplify(0.01)
        steel.append(raised(shape, lambda x, y, u: rail.at(x, y, u), rail.u, boss, BBC_STUD_FOOT - 0.012))
        steel.append(placed(rail, shape, boss, -1.0))
    # Where the oil runs back down, at each end.
    for x in (-9.35, 9.35):
        holes.append(em.disc(rail.at(x, 4.6, floor + 0.006), rail.u, 0.32, 20))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


def bbc_meshes():
    """The big-block's gear, its finned covers and those with the script: {stem: {name: mesh}}."""
    gear, plain, script = {}, {}, {}
    for s in (1, -1):
        o, across, up = bbc.rail_frame(s)
        rail = Rail(bbc.p3(bbc.bank_x(s, 0.0), o), bbc.v3(across), bbc.v3(up))
        for part, mesh in bbc_gear(rail, -s).items():
            gear[f"cylinder_head_{s}_rocker_{part}"] = mesh
        flat = (BBC_FLAT[0] * s, *BBC_FLAT[1:])
        top = rail.at(flat[0], flat[1], FINNED["gasket"] + FINNED["fin"] - 0.01)
        for covers, reads in ((plain, 0), (script, -s)):
            for part, mesh in finned_cover(rail, BBC_FINNED_FLANGE, bbc.COVER_BOLTS, BBC_FINS, FINNED, reads, flat).items():
                covers[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
            covers.update(filler_cap(top, rail.u) if s < 0 else breather(top, rail.u))
    return {"valve-gear": gear, "valve-covers-finned": plain, "valve-covers-script": script}


# The small-block Ford (the Windsor).

# Along the right bank from its bores: its intakes ahead of its exhausts, as the exhaust ports
# are. The left bank's head is the same one turned round, so its frame is too. The gear is the
# small-block Chevy's: the valves lean as far off the rail, and it is about the same size.
SBF_INTAKE, SBF_EXHAUST = -0.9, 0.95
# The finned covers, on the stamped ones' outline: the gasket, the flange, the face's and the
# fins' heights over the gasket, the rounding of the top edge, the fins' rows across.
SBF_FINNED = {"gasket": 0.06, "flange": 0.25, "face": 2.9, "fin": 3.1, "round": 0.14}
SBF_FINS = [3.5 + 0.345 * k for k in range(-3, 4)]
SBF_FLAT = (6.75, 3.5, 1.0)         # the oil filler's on the left cover, the breather's on the right, both clear of the plug wires

# The Cobra covers, measured from the photo in reference/parts/ford-windsor/valve-covers: the
# face is crowned, level at the valley's edge and rolling over toward the exhaust side. t is
# the distance along that curve from the first fin's row, h the height off it.
COBRA_PITCH = 0.5                   # between the fins' rows
COBRA_FALL = [-2, 1, 4.5, 8.5, 13, 18, 24, 31, 40, 53, 58]  # the face's slope at each row, in degrees
COBRA_C0, COBRA_TOP = 4.78, 3.0     # the first row across, the face's highest over the gasket
COBRA_RISE, COBRA_FIN = 0.17, 0.215     # the fins' height and width
# Half the face's length, along the curve.
COBRA_HALF = [(-0.16, 7.1), (0, 7.22), (0.5, 7.47), (1, 7.68), (1.5, 7.88), (2, 8.07), (2.5, 8.24), (3, 8.37), (3.5, 8.47), (4, 8.52), (4.3, 8.46), (4.5, 8.3), (4.62, 8.05), (4.68, 7.7)]
COBRA_BITE = 0.47                   # the grooves over the outer bolts
COBRA_NOTCH = (0.6, 0.98, 0.62)     # the valley bolt's: half as wide, how deep at the face and at the flange
COBRA_HOLE = (4.4, 2.35, 1.02)      # the filler's or breather's pad: x, t, radius
COBRA_PANEL = (1.28, -6.72, 1.14, 3.36)     # the panel the name stands in: x from and to, t from and to
COBRA_PLATE = [(-0.95, 3.4), (0.98, 3.4), (0.98, 3.86), (0.82, 3.86), (0.82, 4.07), (-0.82, 4.07), (-0.82, 3.86), (-0.95, 3.86)]
COBRA_RIVETS = [(-0.72, 3.56), (0.75, 3.56)]
# The name, traced from the photo flattened out, in pixels (y down): each line's top, bottom,
# uprights and bars, then its letters from and to. The scale, and where the middle bolt is.
COBRA_SCALE, COBRA_MID = 200.0, (280.0, -220.0)
COBRA_NAME = [
    ((42, 290, 60, 57), [("C", 83, 338), ("O", 377, 648), ("B", 690, 945), ("R", 993, 1245), ("A", 1270, 1567)]),
    ((340, 434, 26, 22), [("P", 87, 177), ("O", 186, 290), ("W", 298, 463), ("E", 470, 552), ("R", 567, 662), ("E", 677, 758), ("D", 777, 877), ("B", 922, 1022),
                          ("Y", 1027, 1131), ("F", 1166, 1248), ("O", 1256, 1358), ("R", 1370, 1468), ("D", 1485, 1588)])]


def rounded(x0, y0, x1, y1, r, corners="nesw"):
    """A box with the named corners rounded: n top left, e top right, s bottom right, w bottom left (y down)."""
    from shapely.geometry import Point, box
    shape = box(x0, y0, x1, y1)
    for corner, x, y, cx, cy in (("n", x0, y0, x0 + r, y0 + r), ("e", x1, y0, x1 - r, y0 + r), ("s", x1, y1, x1 - r, y1 - r), ("w", x0, y1, x0 + r, y1 - r)):
        if corner in corners:
            shape = shape.difference(box(min(x, cx), min(y, cy), max(x, cx), max(y, cy)).difference(Point(cx, cy).buffer(r, quad_segs=6)))
    return shape


def letter(ch, x0, x1, y0, y1, stem, arm):
    """One wide square-shouldered capital in the box given (y down), its uprights stem wide and
    its bars arm deep."""
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    h, w = y1 - y0, x1 - x0
    big, small = 0.29 * h, 0.12 * h
    mid = (y0 + y1) / 2
    if ch in "OCD":
        cut = "es" if ch == "D" else "nesw"
        shape = rounded(x0, y0, x1, y1, big, cut).difference(rounded(x0 + stem, y0 + arm, x1 - stem, y1 - arm, small, cut))
        return shape.difference(box(x1 - stem * 1.02, y0 + 0.355 * h, x1 + 1, y0 + 0.625 * h)) if ch == "C" else shape
    if ch in "EF":
        bars = [box(x0, y0, x0 + stem, y1), box(x0, y0, x1, y0 + arm), box(x0, mid - arm / 2, x1 - 0.03 * w, mid + arm / 2)]
        return unary_union(bars + ([box(x0, y1 - arm, x1, y1)] if ch == "E" else []))
    if ch == "B":
        waist = y0 + 0.51 * h
        outer = unary_union([rounded(x0, y0, x1 - 0.03 * w, waist + 0.03 * h, 0.2 * h, "es"), rounded(x0, waist - 0.03 * h, x1, y1, 0.22 * h, "es")])
        return outer.difference(unary_union([rounded(x0 + stem, y0 + arm, x1 - 0.03 * w - stem, waist - arm / 2, 0.07 * h, "es"),
                                             rounded(x0 + stem, waist + arm / 2 - 0.01 * h, x1 - stem, y1 - arm, 0.07 * h, "es")]))
    if ch in "PR":
        foot = y0 + (0.75 if ch == "R" else 0.7) * h
        if ch == "P":
            shape = unary_union([rounded(x0, y0, x1, foot, 0.24 * h, "es"), box(x0, y0, x0 + stem, y1)])
        else:
            # Nipped in at the waist, between the bowl and the leg.
            shape = unary_union([rounded(x0, y0, x1, y0 + 0.65 * h, 0.22 * h, "es"), box(x0, y0, x0 + stem, y1), box(x0, y0 + 0.5 * h, x1 - 0.14 * w, foot),
                                 rounded(x1 - stem - 0.02 * w, y0 + 0.6 * h, x1, y1, 0.17 * h, "e")])
        return shape.difference(rounded(x0 + stem, y0 + arm, x1 - stem, foot - arm, 0.09 * h, "es"))
    if ch == "A":
        c, top, leg = (x0 + x1) / 2, 0.145 * w, 0.225 * w
        full = Polygon([(x0, y1), (c - top, y0), (c + top, y0), (x1, y1)])
        lean = (c - top - x0) / h

        def inner(y):
            return x0 + leg + (y1 - y) * lean * 0.93
        hole = Polygon([(c, y0 + 0.22 * h), (inner(y0 + 0.61 * h), y0 + 0.61 * h), (2 * c - inner(y0 + 0.61 * h), y0 + 0.61 * h)])
        foot = Polygon([(x0 + leg, y1 + 1), (inner(y0 + 0.82 * h), y0 + 0.82 * h), (2 * c - inner(y0 + 0.82 * h), y0 + 0.82 * h), (x1 - leg, y1 + 1)])
        return full.difference(unary_union([hole, foot]))
    if ch == "W":
        half = [(0, 0), (0.18, 0), (0.29, 0.79), (0.4, 0), (0.6, 0), (0.71, 0.79), (0.82, 0), (1, 0), (0.825, 1), (0.63, 1), (0.5, 0.29), (0.37, 1), (0.175, 1)]
        return Polygon([(x0 + a * w, y0 + b * h) for a, b in half])
    if ch == "Y":
        c, s, fork = (x0 + x1) / 2, stem * 1.2, y0 + 0.6 * h
        return unary_union([box(c - stem / 2, fork - 0.05 * h, c + stem / 2, y1),
                            Polygon([(x0, y0), (x0 + s, y0), (c, fork - 0.13 * h), (x1 - s, y0), (x1, y0), (c + stem / 2, fork), (c - stem / 2, fork)])])
    raise ValueError(ch)


def cobra_name():
    """COBRA over POWERED BY FORD, each letter a shape in inches (x to the reader's right, t)."""
    from shapely import affinity
    return [affinity.affine_transform(letter(ch, x0, x1, *line), [1 / COBRA_SCALE, 0, 0, 1 / COBRA_SCALE, -COBRA_MID[0] / COBRA_SCALE, -COBRA_MID[1] / COBRA_SCALE])
            for line, letters in COBRA_NAME for ch, x0, x1 in letters]


class Crown:
    """The Cobra covers' curved face on a rail: points by x along, t down the curve, h off it."""

    def __init__(self, rail, base):
        self.rail = rail
        self.t = np.linspace(-0.5, 5.0, 551)
        fall = np.radians(np.interp(self.t, np.arange(len(COBRA_FALL)) * COBRA_PITCH, COBRA_FALL))
        fall = np.convolve(np.pad(fall, 20, mode="edge"), np.ones(41) / 41, "valid")
        step = np.diff(self.t, prepend=self.t[0])
        self.fall, self.c, self.u = fall, -np.cumsum(np.cos(fall) * step), -np.cumsum(np.sin(fall) * step)
        self.c += COBRA_C0 - np.interp(0.0, self.t, self.c)
        self.u += base - self.u.max()

    def across(self, t):
        return np.interp(t, self.t, self.c)

    def height(self, t):
        return np.interp(t, self.t, self.u)

    def way(self, x, t, h, at):
        """A direction x along, t down the curve and h off it, at the place at down the curve."""
        a = np.interp(at, self.t, self.fall)
        return self.rail.way(x, -t * math.cos(a) - h * math.sin(a), -t * math.sin(a) + h * math.cos(a))

    def at(self, x, t, h):
        a = np.interp(t, self.t, self.fall)
        return self.rail.at(x, self.across(t) - h * math.sin(a), self.height(t) + h * math.cos(a))

    def cap(self, shape, h, step=0.25):
        """A shape (x, t) laid on the curve at height h."""
        import mapbox_earcut
        from shapely.geometry import box
        _, t0, _, t1 = shape.bounds
        pieces = []
        for k in range(math.floor(t0 / step), math.ceil(t1 / step)):
            strip = shape.intersection(box(-20, k * step, 20, (k + 1) * step))
            for poly in getattr(strip, "geoms", [strip]):
                if poly.geom_type != "Polygon" or poly.area < 1e-6:
                    continue
                rings = [np.array(q.coords)[:-1] for q in [poly.exterior, *poly.interiors]]
                flat = np.vstack(rings)
                idx = mapbox_earcut.triangulate_float64(flat, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)
                pieces.append(em.orient([self.at(x, t, h) for x, t in flat], [self.way(0, 0, 1, t) for _, t in flat], idx.tolist()))
        return em.merge(pieces)

    def wall(self, shape, h0, h1, grow=0.0, lean=0.0, step=0.25):
        """The sides of a shape (x, t) from h0 up to h1, its foot wider by grow."""
        from shapely.geometry import Point
        from shapely.prepared import prep
        pieces = []
        for poly in getattr(shape, "geoms", [shape]):
            inside = prep(poly.buffer(1e-6))
            for ring in [poly.exterior, *poly.interiors]:
                xy = np.array(ring.coords)
                for a, b in zip(xy, xy[1:]):
                    long = np.linalg.norm(b - a)
                    if long < 1e-6:
                        continue
                    n = np.array([b[1] - a[1], a[0] - b[0]]) / long
                    if inside.contains(Point(*((a + b) / 2 + n * 0.002))):
                        n = -n
                    m = max(1, math.ceil(abs(b[1] - a[1]) / step))
                    for j in range(m):
                        p, q = a + (b - a) * j / m, a + (b - a) * (j + 1) / m
                        way = em.unit(self.way(n[0], n[1], lean, (p[1] + q[1]) / 2))
                        pieces.append(em.orient([self.at(*(p + n * grow), h0), self.at(*(q + n * grow), h0), self.at(*q, h1), self.at(*p, h1)], [way] * 4, [[0, 1, 2], [0, 2, 3]]))
        return em.merge(pieces)

    def raised(self, shape, h0, h1, black, bright, bevel=0.012):
        """A shape standing on the face: its sides go in black, its top in bright."""
        top = shape.buffer(-bevel, join_style=2)
        black.append(self.wall(shape, h0, h1 - bevel, 0.012))
        bright += [self.wall(top, h1 - bevel, h1, bevel, 1.0), self.cap(top, h1)]


def sbf_flange(grow=0.0):
    """The Ford covers' flange's outline, (x, c)."""
    co, ci, tip, big, kx, small = sbf.COVER_FLANGE
    return sbf.cover_outline((co - grow, ci + grow, tip + grow, big + grow, kx, small + grow), notched=False)


def skin(rows):
    """A skin round an engine's cover through rows of points, turned to face out."""
    pts = np.array(rows)
    m = pts.shape[1]
    tris = []
    for i in range(len(pts) - 1):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            tris += [[a, b, b + m], [a, b + m, a + m]]
    p, tris = pts.reshape(-1, 3), np.array(tris)
    q = p[tris]
    if np.einsum("ij,ij->i", q.mean(axis=1) - p.mean(axis=0), np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])).sum() < 0:
        tris = tris[:, ::-1]
    return creased(p, tris)


def cobra_outline(crown, u):
    """The Cobra covers' side as (x, c), at u from 0 at the flange to 1 at the face's edge, with
    the grooves over the bolts in it."""
    ts, half = np.array(COBRA_HALF).T
    outer, inner = 7.4, 6.9         # where the straight edges end and the ends begin
    co, ci, tip, big, kx, small = sbf.COVER_SECTIONS[0][1]
    foot = np.array(sbf.cover_outline((co, ci, tip, big, kx, small), notched=False))
    foot = foot[foot[:, 0] > outer]
    foot = np.vstack([(outer, co), foot[np.argsort(np.arctan2(foot[:, 1] - 2.6, foot[:, 0] - 5.0))], (inner, ci)])
    face = np.array([(outer, crown.across(ts[-1])), *zip(half[::-1], crown.across(ts[::-1])), (inner, crown.across(ts[0]))])

    def even(line, n=30):
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        return np.column_stack([np.interp(np.linspace(0, far[-1], n), far, line[:, k]) for k in (0, 1)])

    q = 0.75 * u + 0.25 * u * u
    end = even(foot) * (1 - q) + even(face) * q
    turn = np.sin(np.linspace(-math.pi / 2, math.pi / 2, 15))
    bolts = [(x, c) for x, c in sbf.COVER_BOLTS if c < 2.5]
    wide, deep, foot_deep = COBRA_NOTCH
    out = []
    for bx, bc in sorted(bolts):
        out += [(bx - COBRA_BITE - 0.001, end[0, 1]), *[(bx + COBRA_BITE * w, bc + COBRA_BITE * math.sqrt(1 - w * w)) for w in turn], (bx + COBRA_BITE + 0.001, end[0, 1])]
    reach = foot_deep + (deep - foot_deep) * u
    back = [(wide + 0.001, end[-1, 1]), *[(-wide * w, end[-1, 1] - reach * math.sqrt(1 - w * w)) for w in turn], (-wide - 0.001, end[-1, 1])]
    return np.array(out + end.tolist() + back + [(-x, c) for x, c in end[::-1]])


def outward(ring):
    """The way out from each point of a counterclockwise outline."""
    d = np.roll(ring, -1, axis=0) - np.roll(ring, 1, axis=0)
    return np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]


def cobra_cover(rail):
    """One of the Ford's Cobra covers, all of it black but the tops of the fins and the name:
    {part: mesh}, then where its cap or breather stands and which way it points."""
    from shapely import affinity
    from shapely.geometry import LineString, Point, Polygon, box
    from shapely.ops import unary_union
    g, ft, rnd = SBF_FINNED["gasket"], SBF_FINNED["flange"], 0.07
    crown = Crown(rail, g + COBRA_TOP)
    edge = cobra_outline(crown, 1.0)
    rim = np.column_stack([edge[:, 0], np.interp(edge[:, 1], crown.c[::-1], crown.t[::-1])])
    out_t = outward(edge) * (1, -1)         # t runs the other way from c
    lip = crown.height(rim[:, 1]) - rnd - g - ft
    rows = []
    for u, grow in ((-0.02, 0.13), (0.015, 0.05), *[(k / 8, 0.0) for k in range(9)][1:]):
        ring = cobra_outline(crown, max(u, 0.0))
        ring = ring + outward(ring) * grow
        rows.append([rail.at(x, c, g + ft + u * high) for (x, c), high in zip(ring, lip)])
    for a in (math.pi / 6, math.pi / 3, math.pi / 2):
        rows.append([crown.at(*(p - w * rnd * (1 - math.cos(a))), -rnd * (1 - math.sin(a))) for p, w in zip(rim, out_t)])
    floor = Polygon(rim - out_t * rnd).buffer(0)
    black, bright = [skin(rows), crown.cap(floor, 0.0)], []
    base = Polygon(sbf_flange(-0.05))
    black += [skin([[rail.at(x, c, g + u) for x, c in sbf_flange(grow)] for u, grow in ((0.0, 0.0), (ft - 0.05, 0.0), (ft, -0.05))]),
              placed(rail, base.difference(Polygon(cobra_outline(crown, 0.0)).buffer(-0.1)), g + ft), placed(rail, Polygon(sbf_flange()), g, -1.0)]
    # The fins, cut square at the face's edge, round the pad, beside the panel and at the plate.
    px, pt, pr = COBRA_HOLE
    x0, x1, t0, t1 = COBRA_PANEL
    plate = Polygon(COBRA_PLATE)
    keep = floor.buffer(-0.015).difference(unary_union([Point(px, pt).buffer(pr, quad_segs=12), box(x1, t0, x0, t1), plate.buffer(0.01, join_style=2)]))
    for k in range(10):
        fin = LineString([(-20, k * COBRA_PITCH), (20, k * COBRA_PITCH)]).buffer(COBRA_FIN / 2, cap_style=2).intersection(keep)
        for piece in getattr(fin, "geoms", [fin]):
            if piece.area > 0.03:
                crown.raised(piece.simplify(0.002), 0.0, COBRA_RISE, black, bright)
    for shape in cobra_name():
        # The name reads against x, from the exhaust side.
        crown.raised(affinity.scale(shape, -1, 1, origin=(0, 0)).simplify(0.002), 0.0, COBRA_RISE, black, bright)
    up = crown.way(0, 0, 1, pt)
    black.append(lathe(crown.at(px, pt, -0.1), up, [(0, pr - 0.08), (0.18, pr - 0.08), (0.2, pr - 0.1), (0.2, 0)], 40))
    metal = []
    crown.raised(plate, COBRA_RISE - 0.02, COBRA_RISE + 0.035, metal, metal, 0.008)
    metal += [lathe(crown.at(x, t, COBRA_RISE + 0.03), crown.way(0, 0, 1, t), [(0, 0.085), (0.03, 0.08), (0.055, 0.055), (0.065, 0)], 14) for x, t in COBRA_RIVETS]
    out = {"finned": em.merge(bright), "recess": em.merge(black), "plate": em.merge(metal)}
    return out, crown.at(px, pt, 0.09), up


def sbf_cover(rail):
    """One of the Ford's plain finned covers: {part: mesh}."""
    from shapely.geometry import LineString, Polygon
    spec = SBF_FINNED
    g, ft, face, rnd = spec["gasket"], spec["flange"], spec["face"], spec["round"]
    lifts = np.array([lift for lift, _ in sbf.COVER_SECTIONS]) * (face - ft - rnd) / sbf.COVER_SECTIONS[-1][0]
    shapes = np.array([sec for _, sec in sbf.COVER_SECTIONS])
    curve = [np.polyfit(lifts, shapes[:, k], 3) for k in range(shapes.shape[1])]

    def section(u, inside=0.0):
        co, ci, tip, big, kx, small = (np.polyval(c, u - ft) for c in curve)
        return sbf.cover_outline((co + inside, ci - inside, tip - inside, big - inside, kx, small - inside))

    def wrap(rows):
        return skin([[rail.at(x, c, g + u) for x, c in ring] for u, ring in rows])

    top = face - rnd
    rows = [(ft - 0.02, section(ft, -0.14)), (ft + 0.04, section(ft, -0.05)), (ft + 0.14, section(ft + 0.14))]
    rows += [(u, section(u)) for u in np.linspace(ft + 0.4, top, 9)]
    rows += [(top + rnd * math.sin(t), section(top, rnd * (1 - math.cos(t)))) for t in (math.pi / 8, math.pi / 4, 3 * math.pi / 8, math.pi / 2)]
    bright = [wrap([(0.0, sbf_flange()), (ft - 0.05, sbf_flange()), (ft, sbf_flange(-0.05))]), wrap(rows)]
    bright.append(placed(rail, Polygon(sbf_flange(-0.05)).difference(Polygon(section(ft, 0.1))), g + ft))
    flat = Polygon(rows[-1][1])
    black = [placed(rail, flat, g + face), placed(rail, Polygon(sbf_flange()), g, -1.0)]
    room = flat.buffer(-0.14)
    bars = []
    for c in SBF_FINS:
        x0, _, x1, _ = room.intersection(LineString([(-20, c), (20, c)])).bounds
        bars.append((c, x0, x1))
    bars = cut_round(bars, SBF_FLAT)
    fx, fc, fr = SBF_FLAT
    rise = spec["fin"] - face
    bright.append(lathe(rail.at(fx, fc, g + face - 0.05), rail.u, [(0, fr), (rise, fr), (rise + 0.05, fr - 0.06), (rise + 0.05, 0)], 36))
    fin_bars(rail, bars, g, face, spec["fin"], black, bright)
    return {"finned": em.merge(bright), "recess": em.merge(black)}


# The chrome Power by Ford covers, stamped steel, from the photos and measurements in
# reference/parts/ford-windsor. x runs to the reader's right (against the rail's), c in from the
# exhaust edge, u up off the flange. The top is a plane falling toward the valley.
POWER_FLANGE = 0.1
POWER_TOP = (3.78, -0.3)            # the top's height at c 0, its fall for each inch across
# Half way round from the exhaust side's middle to the valley's: the wall's foot, where it would
# meet the top, where the top's flat begins, each (x, c), and how far down the wall the shoulder
# between them starts.
POWER_ROUND = [
    ((0.0, 0.55), (0.0, 1.73), (0.0, 2.48), 1.55), ((7.2, 0.55), (7.1, 1.73), (6.9, 2.48), 1.55), ((8.0, 0.58), (7.65, 1.77), (7.3, 2.52), 1.5),
    ((8.5, 0.69), (8.12, 1.88), (7.6, 2.61), 1.4), ((8.85, 0.88), (8.42, 2.08), (7.8, 2.74), 1.4), ((9.15, 1.18), (8.61, 2.35), (7.93, 2.89), 1.35),
    ((9.36, 1.6), (8.68, 2.63), (7.98, 3.06), 1.25), ((9.45, 2.1), (8.68, 2.88), (7.97, 3.25), 1.1), ((9.42, 2.6), (8.6, 3.18), (7.93, 3.43), 0.9),
    ((9.33, 3.05), (8.49, 3.5), (7.87, 3.66), 0.8), ((9.1, 3.55), (8.32, 3.85), (7.8, 3.92), 0.75), ((8.74, 3.93), (8.24, 4.15), (7.73, 4.17), 0.7),
    ((8.6, 4.2), (8.2, 4.47), (7.67, 4.4), 0.65), ((8.5, 4.5), (8.07, 4.78), (7.6, 4.65), 0.6), ((8.2, 4.76), (7.95, 5.08), (7.53, 4.85), 0.5),
    ((7.85, 4.87), (7.72, 5.32), (7.42, 4.97), 0.45), ((7.4, 4.88), (7.4, 5.43), (7.25, 5.0), 0.45), ((6.9, 4.88), (6.9, 5.44), (6.9, 4.97), 0.55), ((0.0, 4.88), (0.0, 5.44), (0.0, 4.97), 0.55)]
POWER_GROOVE = (0.27, 0.6)          # over the exhaust side's bolts: how deep, half how wide
# The valley's bolt's notch: from its middle, how deep at the foot, at the top's edge, and in the flat.
POWER_NOTCH = [(0.0, 0.68, 1.03, 0.92), (0.2, 0.62, 0.95, 0.85), (0.4, 0.43, 0.75, 0.68), (0.6, 0.24, 0.5, 0.45), (0.8, 0.09, 0.26, 0.24), (1.0, 0.02, 0.1, 0.09), (1.3, 0.0, 0.0, 0.0)]
# Past the bolt at the reader's right the shoulder is fuller: from x, how far in and down it goes.
POWER_FULL = (6.2, 7.5, 3.15, 1.75)
# The name, traced from the photos flattened out: t is the distance down the top from c 5.2. Its
# upright letters lean by POWER_LEAN, about the capitals' tops.
POWER_T0, POWER_LEAN, POWER_CAPS = 5.2, 0.31, 1.27
POWER_RISE = [(-0.035, 0.001), (-0.015, 0.008), (0.005, 0.032), (0.025, 0.057), (0.045, 0.071), (0.062, 0.075)]     # in from a letter's edge, up
POWER_HOLES = {-1: (-6.55, 3.6), 1: (-4.55, 3.6)}       # the left cover's filler, the right one's breather
POWER_PLATE = (-0.95, 0.77, 2.53, 2.88, 0.62)       # the wires' bracket: x and t from and to, how far its lip stands up


def power_name():
    """POWER BY Ford and its line, each piece a shape in inches (x to the reader's right, t)."""
    from shapely import affinity
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union

    def arc(p, q, r, n=7):
        return [tuple((1 - t) ** 2 * np.array(p) + 2 * t * (1 - t) * np.array(q) + t * t * np.array(r)) for t in np.linspace(0, 1, n)]
    top, foot = POWER_CAPS, 2.34
    upright = [
        unary_union([rounded(-2.52, top, -1.98, 1.88, 0.14, "es"), box(-2.52, top, -2.3, foot)]).difference(rounded(-2.3, 1.42, -2.14, 1.73, 0.06)),
        rounded(-1.82, 1.25, -1.29, 2.36, 0.17).difference(rounded(-1.64, 1.42, -1.47, 2.19, 0.08)),
        unary_union([box(-0.07, top, 0.15, foot), box(-0.07, top, 0.36, 1.43), box(-0.07, 1.71, 0.35, 1.86), box(-0.07, 2.19, 0.39, foot)]),
        unary_union([rounded(0.52, top, 1.05, 1.82, 0.14, "es"), box(0.52, top, 0.75, foot), box(0.52, 1.7, 1.0, 1.9), rounded(0.87, 1.77, 1.08, foot, 0.1, "e")]).difference(rounded(0.72, 1.43, 0.87, 1.68, 0.06)),
        unary_union([rounded(1.45, top, 1.95, 1.81, 0.14, "es"), rounded(1.45, 1.74, 2.0, foot, 0.14, "es")]).difference(unary_union([rounded(1.66, 1.42, 1.79, 1.68, 0.05), rounded(1.67, 1.85, 1.81, 2.18, 0.05)])),
        rounded(3.72, 1.66, 4.44, 2.81, 0.27).difference(rounded(3.9, 1.86, 4.235, 2.63, 0.15)),
        unary_union([box(4.68, 1.64, 4.89, 2.81), rounded(4.75, 1.64, 5.25, 2.14, 0.17, "e")]).difference(rounded(4.89, 1.86, 5.05, 3.2, 0.07, "ne")),
        unary_union([rounded(5.36, 1.66, 5.98, 2.77, 0.25, "nw"), box(5.89, 1.36, 6.1, 2.77)]).difference(rounded(5.58, 1.87, 5.89, 2.58, 0.14))]
    out = [affinity.affine_transform(q, [1, -POWER_LEAN, 0, 1, POWER_LEAN * POWER_CAPS, 0]) for q in upright]
    out += [Polygon(q) for q in (
        [(-1.175, top), (-0.985, top), (-1.068, 1.78), (-0.995, 1.78), (-0.8, top), (-0.59, top), (-0.695, 1.775), (-0.605, 1.775), (-0.42, top), (-0.215, top),
         (-0.62, foot), (-0.9, foot), (-0.835, 1.92), (-0.9, 1.92), (-1.1, foot), (-1.35, foot)],
        [(2.185, top), (2.375, top), (2.325, 1.63), (2.36, 1.63), (2.53, top), (2.725, top), (2.37, 1.97), (2.265, foot), (2.05, foot), (2.14, 1.97)],
        [(-2.925, 2.54), (-1.325, 2.54), (-1.425, 2.81), (-3.0, 2.81)],
        # The line under it, up and round into the F and over the rest.
        [(0.82, 2.81), (0.91, 2.54), *arc((2.4, 2.54), (2.63, 2.54), (2.7, 2.28)), *arc((2.98, 1.27), (3.07, 0.92), (3.38, 0.92)), (6.22, 0.92), (6.14, 1.2),
         *arc((3.5, 1.2), (3.27, 1.2), (3.22, 1.36)), (3.13, 1.65), (3.47, 1.65), (3.4, 1.94), (3.04, 1.94), *arc((2.87, 2.52), (2.78, 2.81), (2.48, 2.81))])]
    return [q.simplify(0.003) for q in out]


def stepped_in(q, insets):
    """A ring (its inside on its left) stepped in by each of insets, a point for each of its own: every
    side moves in square to itself, and one that has shrunk to nothing takes its ends to one point."""
    side = np.roll(q, -1, axis=0) - q
    way = np.column_stack([-side[:, 1], side[:, 0]]) / np.linalg.norm(side, axis=1)[:, None]
    m = len(q)

    def ring(inset, live):
        out = np.empty_like(q)
        for k in range(m):
            a = next(i % m for i in range(k - 1 + m, k - 1, -1) if live[i % m])
            b = next(i % m for i in range(k, k + m) if live[i % m])
            lines = np.array([way[a], way[b]])
            if abs(np.linalg.det(lines)) > 0.02:
                out[k] = np.linalg.solve(lines, [way[a] @ q[a] + inset, way[b] @ q[b] + inset])
            else:
                out[k] = q[k] + em.unit(way[a] + way[b]) * inset
        return out
    loops = {}
    for order in (sorted(i for i in insets if i >= 0), sorted((i for i in insets if i < 0), reverse=True)):
        live = np.ones(m, bool)
        for inset in order:
            while True:
                loop = ring(inset, live)
                gone = live & (((np.roll(loop, -1, axis=0) - loop) * side).sum(axis=1) < -1e-9)
                if not gone.any():
                    break
                live[np.argmin(np.where(gone, ((np.roll(loop, -1, axis=0) - loop) * side).sum(axis=1) / np.linalg.norm(side, axis=1), np.inf))] = False
            loops[inset] = loop
    return [loops[i] for i in insets]


def power_cover(rail, hole):
    """One of the Ford's Power by Ford covers: {part: mesh}, then where its cap or breather
    stands and which way it points."""
    import mapbox_earcut
    from scipy.interpolate import PchipInterpolator
    from shapely.geometry import Polygon
    g, ft = SBF_FINNED["gasket"], POWER_FLANGE
    high, fall = POWER_TOP
    slope = math.hypot(1.0, fall)

    def at(x, c, u):
        return rail.at(-x, c, g + ft + u)
    normal = em.unit(rail.way(0, -fall, 1))

    def top(x, t, h):
        c = POWER_T0 - t / slope
        return at(x, c, high + fall * c) + normal * h

    # Round the cover: the long sides close enough for the grooves, the ends' corners smooth.
    knots = np.array([[*a, *b, *c, d] for a, b, c, d in POWER_ROUND])
    curve = PchipInterpolator(np.arange(len(knots)), knots)
    far = len(knots) - 1
    steps = np.concatenate([np.linspace(0, 1, 73)[:-1], np.linspace(1, far - 1, 5 * (far - 2) + 1)[:-1], far - 1 + np.linspace(0, 1, 58)])
    half = curve(steps)
    for k, along in ((slice(0, 72), np.linspace(0, 1, 73)[:-1]), (slice(-58, None), np.linspace(0, 1, 58))):
        a, b = (knots[0], knots[1]) if k.start == 0 else (knots[-2], knots[-1])
        half[k] = a + (b - a) * along[:, None]
    other = half[-2:0:-1].copy()
    other[:, [0, 2, 4]] *= -1
    way = np.vstack([half, other])
    foot, edge, flat, down = way[:, 0:2].copy(), way[:, 2:4].copy(), way[:, 4:6].copy(), way[:, 6].copy()
    exhaust = foot[:, 1] < 0.7
    x0, x1, deep, long_ = POWER_FULL
    full = np.clip((edge[:, 0] - x0) / (x1 - x0), 0, 1)
    full = full * full * (3 - 2 * full) * np.clip((3.3 - edge[:, 1]) / 0.6, 0, 1)
    flat[:, 1] += full * np.maximum(deep - flat[:, 1], 0.0)
    down += full * np.maximum(long_ - down, 0.0)
    size, wide = POWER_GROOVE
    for bx, bc in sbf.COVER_BOLTS:
        if bc < 2.5:
            for line in (foot, edge):
                d = np.abs(foot[:, 0] - bx)
                line[:, 1] += np.where(exhaust & (d < wide), size * np.cos(math.pi * d / (2 * wide)) ** 2, 0.0)
    valley = (foot[:, 1] > 4.87) & (np.abs(foot[:, 0]) < 1.4)
    notch = np.array(POWER_NOTCH)
    for k, line in enumerate((foot, edge, flat)):
        line[valley, 1] -= PchipInterpolator(notch[:, 0], notch[:, k + 1])(np.minimum(np.abs(foot[valley, 0]), 1.3))
    lift = high + fall * edge[:, 1]
    low = np.column_stack([foot, np.zeros(len(foot))])
    peak = np.column_stack([edge, lift])
    level = np.column_stack([flat, high + fall * flat[:, 1]])
    wall = peak - low
    start = peak - wall * (down / np.linalg.norm(wall, axis=1))[:, None]
    out_ = np.roll(foot, -1, axis=0) - np.roll(foot, 1, axis=0)
    out_ = np.column_stack([out_[:, 1], -out_[:, 0], np.zeros(len(foot))]) / np.linalg.norm(out_, axis=1)[:, None]
    rows = [low + out_ * 0.1 + (0, 0, -0.01), low + out_ * 0.045 + (0, 0, 0.02), low + (start - low) * 0.07]
    rows += [low + (start - low) * t for t in (0.35, 0.7, 1.0)]
    rows += [(1 - t) ** 2 * start + 2 * t * (1 - t) * peak + t * t * level for t in np.linspace(0, 1, 11)[1:]]
    body = skin([[at(*q) for q in row] for row in rows])

    def sheet(shape, lay, up):
        rings = [np.array(q.coords)[:-1] for q in (shape.exterior, *shape.interiors)]
        pts = np.vstack(rings)
        idx = mapbox_earcut.triangulate_float64(pts, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)
        return em.orient([lay(*q) for q in pts], [up] * len(pts), idx.tolist())
    chrome = [body, sheet(Polygon(flat), lambda x, c: at(x, c, high + fall * c), normal)]
    # The name stands up off the top with soft edges, each piece's sides stepping in from its edge.
    for shape in power_name():
        loops = []
        for k, ring in enumerate((shape.exterior, *shape.interiors)):
            q = np.array(ring.coords)[:-1]
            if (k == 0) != ring.is_ccw:
                q = q[::-1]
            ins = stepped_in(q, [inset for inset, _ in POWER_RISE])
            p = np.array([[top(*a, h) for a in loop] for loop, (_, h) in zip(ins, POWER_RISE)])
            m = len(q)
            tris = [t for i in range(len(POWER_RISE) - 1) for k in range(m) for t in ([i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m], [i * m + k, (i + 1) * m + (k + 1) % m, (i + 1) * m + k])]
            pts, tris = p.reshape(-1, 3), np.array(tris)
            sides = pts[tris]
            tris = tris[np.linalg.norm(np.cross(sides[:, 1] - sides[:, 0], sides[:, 2] - sides[:, 0]), axis=1) > 1e-9]
            if np.einsum("ij,j->i", np.cross(pts[tris[:, 1]] - pts[tris[:, 0]], pts[tris[:, 2]] - pts[tris[:, 0]]), normal).sum() < 0:
                tris = tris[:, ::-1]
            pp, nn, ii = creased(pts, tris, 60.0)
            # It runs out into the top round it and its own face without an edge.
            level_ = (pp - at(0.0, POWER_T0, high + fall * POWER_T0)) @ normal
            nn = np.where(((level_ < POWER_RISE[0][1] + 1e-4) | (level_ > POWER_RISE[-1][1] - 1e-4))[:, None], normal, nn)
            chrome.append((pp, nn, ii))
            loops.append(ins[-1][np.linalg.norm(ins[-1] - np.roll(ins[-1], 1, axis=0), axis=1) > 1e-7])
        chrome.append(sheet(Polygon(loops[0], loops[1:]), lambda x, t: top(x, t, POWER_RISE[-1][1]), normal))
    base = Polygon(sbf_flange(-0.03))
    inside = Polygon(low[:, :2] + out_[:, :2] * 0.06).buffer(0).simplify(0.004)       # under the foot, so its points need not meet
    chrome += [skin([[rail.at(x, c, g + u) for x, c in sbf_flange(grow)] for u, grow in ((0.0, 0.0), (ft - 0.03, 0.0), (ft, -0.03))]),
               sheet(base.difference(inside), lambda x, c: at(x, c, 0.0), rail.u), placed(rail, Polygon(sbf_flange()), g, -1.0)]
    # The bracket for the plug wires: a plate on the top, its edge turned up with a gap in it.
    px0, px1, t0, t1, tall = POWER_PLATE
    across, along, thick = em.unit(rail.way(0, 1, fall)), rail.way(-1, 0, 0), 0.035
    fold = at(0, POWER_T0 - t1 / slope, high + fall * (POWER_T0 - t1 / slope))
    metal = [box_on(fold + along * (px0 + px1) / 2 + across * (t1 - t0) / 2, along, across, normal, (px1 - px0) / 2, (t1 - t0) / 2, thick)]
    back = em.unit(np.cross(along, rail.u))
    mid, gap, w = (px0 + px1) / 2, 0.11, (px1 - px0) / 2 - 0.03
    for a, b, h in ((mid - w, mid - gap, tall), (mid - gap, mid + gap, tall - 0.12), (mid + gap, mid + w, tall)):
        metal.append(box_on(fold + along * (a + b) / 2, along, back, rail.u, (b - a) / 2, thick / 2, h))
    hx, hc = hole
    return {"power": em.merge(chrome + metal)}, at(hx, hc, high + fall * hc) - normal * 0.02, normal


def box_on(foot, a, b, up, ha, hb, h):
    """A box standing on foot along up, half as long as ha and hb along a and b."""
    out = []
    for way, p, q, hp, hq, mid, reach in ((a, b, up, hb, h / 2, h / 2, ha), (b, a, up, ha, h / 2, h / 2, hb), (up, a, b, ha, hb, h / 2, h / 2)):
        for s in (-1, 1):
            c = foot + up * mid + way * reach * s
            out.append(em.orient([c + p * i * hp + q * j * hq for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [way * s] * 4, [[0, 1, 2], [0, 2, 3]]))
    return em.merge(out)


def sbf_fixings(rail, ft=SBF_FINNED["flange"]):
    """What holds the Ford's covers down, over a flange ft thick: the gasket and bolts."""
    g = SBF_FINNED["gasket"]
    edge = sbf_flange(0.02)
    ring = np.array([[rail.at(x, c, u) for x, c in edge] for u in (0.0, g)])
    way = np.array([em.unit(rail.way(x / 10.1 if abs(x) > 8.4 else 0.0, (c - 2.6) / 2.7, 0.0)) for x, c in edge])
    out = {"gasket": between(ring[0], ring[1], way)}
    for i, (x, c) in enumerate(sbf.COVER_BOLTS):
        out[f"bolt_{i}"] = em.merge([lathe(rail.at(x, c, g + ft), rail.u, [(0, 0.24), (0.04, 0.24), (0.05, 0.22), (0.05, 0)], 18),
                                     hexagon(rail.at(x, c, g + ft + 0.05), rail.u, 0.44, 0.22)])
    return out


def sbf_meshes(deck):
    """The Ford's gear, its finned covers, the Cobra ones and the Power by Ford ones on one of its decks:
    {stem: {name: mesh}}."""
    from shapely.geometry import Polygon, box
    sbf.DECK = sbf.DECKS[deck]
    gear, plain, cobra, power = {}, {}, {}, {}
    # The exhaust valves' rockers and pushrods stand straight in from them, as the intakes' do.
    along = sorted(b + o for b in sbf.BORE_X for o in (SBF_INTAKE, SBF_EXHAUST))
    machined = Polygon(sbf.cover_outline(sbf.COVER_FLANGE, notched=False)).buffer(-0.1).intersection(box(-20, 0.03, 20, 4.95))
    for s in (1, -1):
        o, across, up = sbf.rail_frame(s)
        rail = Rail(sbf.p3(sbf.bank_x(s, 0.0), o), sbf.v3(across), sbf.v3(up))
        rail.x = rail.x * s
        parts = stud_gear(rail, along, along, along, SBC_GEAR)
        parts["casting"] = pocket_casting(rail, sbf.rocker_pocket_outline(), sbf.ROCKER_POCKET_DEPTH, machined)
        for part, mesh in parts.items():
            gear[f"cylinder_head_{s}_rocker_{part}"] = mesh
        top = rail.at(SBF_FLAT[0], SBF_FLAT[1], SBF_FINNED["gasket"] + SBF_FINNED["fin"] - 0.01)
        named, pad, up = cobra_cover(rail)
        chrome, seat, off = power_cover(rail, POWER_HOLES[s])
        flange = SBF_FINNED["flange"]
        for covers, meshes, at, way, ft in ((plain, sbf_cover(rail), top, rail.u, flange), (cobra, named, pad, up, flange), (power, chrome, seat, off, POWER_FLANGE)):
            for part, mesh in {**meshes, **sbf_fixings(rail, ft)}.items():
                covers[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
            covers.update(filler_cap(at, way) if s < 0 else breather(at, way))
    return {"valve-gear": gear, "valve-covers-finned": plain, "valve-covers-cobra": cobra, "valve-covers-power": power}


# The 426 Hemi.

# In the rail's frame, x from each bore toward the back on the right bank: for the exhausts (on
# the outer shaft) and the intakes, the shaft (c, u) and where its stands are; the rocker's hub
# from and to along it; the adjuster (x, c, u) with its lean and the pushrod's; the stem's tip
# (x, c, u) and lean; the rocker's middle line from the adjuster to the tip as (c, u, half its height).
HEMI_VALVES = {
    "ex": {"shaft": (2.7, 1.55), "stands": (-9.3, -4.89, -0.09, 4.7, 9.46), "hub": (-1.93, 0.3), "adjuster": (-1.59, 4.0, 2.13),
           "rod_lean": (-0.238, 0.971), "tip": (0.03, 0.86, 0.68), "lean": (-0.449, 0.893),
           "arm": [(4.0, 2.13, 0.2), (3.4, 2.05, 0.24), (2.7, 1.9, 0.3), (1.9, 1.62, 0.26), (1.25, 1.24, 0.2), (0.86, 0.98, 0.16)], "spacer": (0.36, 1.84)},
    "in": {"shaft": (6.15, 1.4), "stands": (-8.6, -4.38, 0.42, 5.2, 9.5), "hub": (-0.37, 2.05), "adjuster": (1.86, 5.2, 1.6),
           "rod_lean": (-0.187, 0.982), "tip": (-0.06, 7.3, 0.62), "lean": (0.483, 0.875),
           "arm": [(5.2, 1.6, 0.2), (5.6, 1.72, 0.25), (6.15, 1.72, 0.3), (6.7, 1.4, 0.25), (7.05, 1.1, 0.2), (7.3, 0.92, 0.16)], "spacer": (-1.5, -0.43)},
}
HEMI_STEM = 2.2                 # the seat to the stem's tip
HEMI_SHAFT_R = 0.42
HEMI_HUB_R = 0.56
HEMI_STAND = (0.42, 0.46)       # half along the shaft and across it
HEMI_END_STAND = 0.22           # and along it at its ends
HEMI_TUBE = ((3.72, 4.19), 3.08, 0.6)       # a plug's tube: c at the pocket's floor and at its top, its top, radius
HEMI_NUTS = [(b + d, 0.98) for b in (-7.2, -2.4, 2.4, 7.2) for d in (-1.5, 1.5)]
HEMI_BOLTS = [(x, 4.55) for x in (-9.33, -4.8, 0.0, 4.8, 9.33)]
HEMI_PANELS = [(0.3, 2.52), (5.98, 7.72)]       # between c and c: the slopes the fins stand on
HEMI_FINS = [0.5 + 0.365 * k for k in range(6)] + [6.17 + 0.34 * k for k in range(5)]
HEMI_FIN_H = 0.27
HEMI_FINNED = (0.06, 0.28)      # the gasket, the flange


def turned_out(p, tris):
    """Triangles of a closed skin turned to face out, told by its volume."""
    q = p[tris] - p.mean(axis=0)
    return tris[:, ::-1] if np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() < 0 else tris


def rocker_shaft(rail, x0, x1, c, u, r):
    """A shaft for rockers from x0 to x1, hollow, plugged at its ends."""
    n = x1 - x0
    return lathe(rail.at(x0, c, u), rail.x, [(0.03, 0), (0.03, 0.26), (0, 0.26), (0, r - 0.03), (0.03, r), (n - 0.03, r), (n, r - 0.03), (n, 0.26), (n - 0.03, 0.26), (n - 0.03, 0)], 28)


def forged_rocker(rail, bore, v, arms, steel):
    """A forged rocker on its shaft: the hub, the arm slanting over it from the adjuster to the
    valve, the adjuster's screw and locknut."""
    c, u = v["shaft"]
    # Between its stands, the end ones a little nearer than Chrysler's.
    h0, h1 = max(bore + v["hub"][0], v["stands"][0] + HEMI_END_STAND + 0.02), min(bore + v["hub"][1], v["stands"][-1] - HEMI_END_STAND - 0.02)
    r, rs = HEMI_HUB_R, HEMI_SHAFT_R - 0.01
    arms.append(lathe(rail.at(h0, c, u), rail.x, [(0, rs), (0, r - 0.04), (0.04, r), (h1 - h0 - 0.04, r), (h1 - h0, r - 0.04), (h1 - h0, rs)], 28))
    ax, ac, au = v["adjuster"]
    tx, tc, _ = v["tip"]
    arm = np.array(v["arm"])
    fine = np.linspace(0, len(arm) - 1, 16)
    at = np.array([[np.interp(q, range(len(arm)), arm[:, k]) for k in range(3)] for q in fine])
    rows = []
    for ci, ui, hi in at:
        x = bore + ax + (tx - ax) * (ci - ac) / (tc - ac)
        k = (ci - ac) / (tc - ac)
        w = 0.24 - 0.05 * k
        e = 0.07
        rows.append([rail.at(x + dx, ci, ui + du) for dx, du in (
            (w, -hi + e), (w, hi - e), (w - e, hi), (-w + e, hi), (-w, hi - e), (-w, -hi + e), (-w + e, -hi), (w - e, -hi))])
    p, tris = loft(rows)
    arms.append(creased(p, turned_out(p, tris)))
    # The pad on the stem, a round nose across it.
    arms.append(lathe(rail.at(bore + tx - 0.2, tc, v["tip"][2] + 0.2), rail.x, [(0, 0), (0, 0.17), (0.03, 0.2), (0.37, 0.2), (0.4, 0.17), (0.4, 0)], 16))
    way = em.unit(rail.way(0, *v["rod_lean"]))
    mid = rail.at(bore + ax, ac, au)
    arms.append(lathe(mid - way * 0.3, way, [(0, 0), (0, 0.3), (0.04, 0.34), (0.56, 0.34), (0.6, 0.3), (0.6, 0)], 22))
    steel += [hexagon(mid + way * 0.3, way, 0.5, 0.2), bar(mid + way * 0.5, way, 0.16, 0.12, 12, 0.03),
              lathe(mid - way * 0.62, way, [(0, 0.12), (0.06, 0.2), (0.2, 0.2), (0.24, 0.16), (0.32, 0.16)], 14)]


def hemi_gear(rail):
    """A head's gear: {part: mesh}."""
    from shapely.geometry import Polygon
    springs, arms, steel, holes = [], [], [], []
    machined = hemi.cover_outline(0.06, 0.12).intersection(Polygon([(-20, 0.03), (20, 0.03), (20, 8.44), (-20, 8.44)]))
    casting = [pocket_casting(rail, hemi.rocker_pocket_outline(), hemi.ROCKER_POCKET[0], machined)]
    floor = -hemi.ROCKER_POCKET[0] + 0.015
    for kind, v in HEMI_VALVES.items():
        c, u = v["shaft"]
        ends = v["stands"][0] - HEMI_END_STAND - 0.05, v["stands"][-1] + HEMI_END_STAND + 0.05
        steel.append(rocker_shaft(rail, *ends, c, u, HEMI_SHAFT_R))
        hc = HEMI_STAND[1]
        for x in v["stands"]:
            hx = HEMI_END_STAND if x in (v["stands"][0], v["stands"][-1]) else HEMI_STAND[0]
            # A stand up to the shaft, rounded over it, the bolt down through both.
            line = [(hc + 0.14, floor), (hc, floor + 0.45), (hc, u)] + [(hc * math.cos(t), u + hc * math.sin(t)) for t in np.linspace(0.2, math.pi - 0.2, 7)] + [(-hc, u), (-hc, floor + 0.45), (-hc - 0.14, floor)]
            rows = [[rail.at(x + dx * hx, c + a * k, floor + (b - floor) * kk) for a, b in line] for dx, k, kk in ((-1, 0.93, 0.985), (-0.88, 1, 1), (0.88, 1, 1), (1, 0.93, 0.985))]
            p, tris = loft(rows)
            casting.append(creased(p, turned_out(p, tris), 30.0))
            top = u + hc
            steel += [lathe(rail.at(x, c, top - 0.05), rail.u, [(0, min(0.36, hx + 0.03)), (0.08, min(0.36, hx + 0.03)), (0.1, 0.28), (0.1, 0)], 20), hexagon(rail.at(x, c, top + 0.05), rail.u, *((0.5, 0.27) if hx > 0.3 else (0.42, 0.2)))]
        for bore in hemi.BORE_X:
            tx, tc, tu = v["tip"]
            lean = em.unit(rail.way(0, *v["lean"]))
            seat = rail.at(bore + tx, tc, tu) - lean * HEMI_STEM
            valve_stack(seat, lean, springs, steel, 1.17, HEMI_STEM - 1.955)
            low = (seat - rail.o) @ rail.u - floor
            casting.append(lathe(seat - lean * (low + 0.75), lean, [(0, 0.86), (low + 0.71, 0.86), (low + 0.75, 0.82), (low + 0.75, 0)], 28))
            forged_rocker(rail, bore, v, arms, steel)
            # The spring on the shaft that keeps the rocker against its stand.
            a, b = v["spacer"]
            springs.append(spring(rail.at(bore + a, c, u), rail.x, HEMI_SHAFT_R + 0.09, 0.09, b - a, 5.0, 5, 12))
            ax, ac, au = v["adjuster"]
            way = np.array(em.unit(v["rod_lean"]))
            top = np.array([ac, au]) - way * 0.6
            foot = top - way * (top[1] - floor) / way[1]
            steel.append(bar(rail.at(bore + ax, *foot), rail.way(0, *way), 0.17, float(np.linalg.norm(top - foot)) + 0.06, 12))
            holes.append(em.disc(rail.at(bore + ax, foot[0], floor + 0.006), rail.u, 0.3, 18))
    (c0, c1), top, r = HEMI_TUBE
    for bore in hemi.BORE_X:
        x = bore + hemi.PLUG_ALONG
        way = em.unit(rail.way(0, c1 - c0, top - floor))
        base, long_ = rail.at(x, c0, floor), float(np.linalg.norm([c1 - c0, top - floor]))
        steel.append(lathe(base, way, [(0, r), (long_ - 0.03, r), (long_, r - 0.03), (long_, r - 0.07), (0.1, r - 0.07)], 28))
        casting.append(lathe(base, way, [(-0.05, r + 0.16), (0.22, r + 0.14), (0.26, r + 0.1), (0.26, r - 0.02)], 28))
        holes.append(em.disc(base + way * 0.12, way, r - 0.06, 20))
        # The roof of the intake port, a hump under the intakes' rockers.
        ts = np.linspace(0, math.pi / 2, 6)
        casting.append(lathe(rail.at(bore + 0.05, 5.3, floor - 0.02), rail.u, [(0.72 * math.sin(t), 0.98 * math.cos(t)) for t in ts], 26, True))
    for x, c in HEMI_BOLTS:
        casting.append(lathe(rail.at(x, c, floor - 0.02), rail.u, [(0, 0.55), (0.16, 0.5), (0.2, 0.46), (0.2, 0)], 24))
        steel += [lathe(rail.at(x, c, floor + 0.18), rail.u, [(0, 0.37), (0.09, 0.37), (0.1, 0.35), (0.1, 0)], 22), hexagon(rail.at(x, c, floor + 0.28), rail.u, 0.62, 0.42)]
    for x, c in HEMI_NUTS:
        steel += [lathe(rail.at(x, c, floor), rail.u, [(0, 0.38), (0.08, 0.38), (0.09, 0.36), (0.09, 0)], 20), hexagon(rail.at(x, c, floor + 0.09), rail.u, 0.6, 0.38)]
    for x in (-9.3, 9.3):
        holes.append(em.disc(rail.at(x, 3.4, floor + 0.006), rail.u, 0.3, 20))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


def slope_fins(rail, foot, panel, vent, black, bright):
    """Fins along the covers' slopes, as fin_bars() draws them but each following the skin
    under it, inside the panel and clear of the round pad at vent (x, c, radius)."""
    from shapely.geometry import LineString
    for c in HEMI_FINS:
        line = LineString([(-12, c), (12, c)]).intersection(panel.buffer(-0.1))
        bars = [(c, g.bounds[0], g.bounds[2]) for g in getattr(line, "geoms", [line]) if g.length > 0.8]
        for _, x0, x1 in cut_round(bars, vent):
            top = foot + float(hemi.cover_height(0.0, c, False))
            low = foot + float(min(hemi.cover_height(0.0, c - 0.11, False), hemi.cover_height(0.0, c + 0.11, False))) - 0.02
            fin_bars(rail, [(c, x0, x1)], 0.0, low + 0.06, top + HEMI_FIN_H, black, bright)


def hemi_finned(s, rail):
    """One finned cover: {name: mesh}."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    g, ft = HEMI_FINNED
    foot = g + ft
    # The fins stop where the ends start to roll down.
    inside = hemi.cover_body_outline(hemi.COVER_NOSE).buffer(-0.3).intersection(hemi.cover_ends().buffer(-0.8))
    x, c = hemi.VENT
    vent = (x, c, 1.0)
    pad = Point(x, c).buffer(vent[2], quad_segs=10)
    panel = unary_union([inside.intersection(box(-12, a, 12, b)) for a, b in HEMI_PANELS]).difference(pad)
    skin, recess = hemi.cover_shell(s, foot, False, panel)
    outline = hemi.cover_outline()
    bright, black = [skin, hemi.plate(s, outline, g, foot)], [recess]
    slope_fins(rail, foot, panel, vent, black, bright)
    lift = foot + float(hemi.cover_height(0.0, c, False))
    bright.append(lathe(rail.at(x, c, lift - 0.75), rail.u, [(0, vent[2]), (1.05, vent[2]), (1.1, vent[2] - 0.05), (1.1, 0)], 40))
    out = {f"valve_cover_finned_{s}": None, f"valve_cover_recess_{s}": em.merge(black), f"valve_cover_gasket_{s}": hemi.plate(s, hemi.cover_outline(-0.02), 0.0, g)}
    for i, (p, n) in enumerate(hemi.plug_seats(s, foot)):
        # A cast ring round each plug's seal.
        r = hemi.PLUG_SEAL_R
        bright.append(lathe(p, n, [(-0.06, r + 0.13), (0.1, r + 0.13), (0.14, r + 0.09), (0.14, r + 0.02), (0.0, r)], 32))
        out[f"valve_cover_well_{s}_{i}"] = hemi.plug_seal(p, n)
    out[f"valve_cover_finned_{s}"] = em.merge(bright)
    for i, (bx, bc) in enumerate(hemi.COVER_BOLTS):
        out[f"valve_bolt_{s}_{i}"] = hemi.cover_bolt(rail.at(bx, bc, foot), rail.u)
    out.update(hemi.cover_vent(s, rail.at(x, c, lift + 0.33), rail.u, 0.25))
    return out


def hemi_meshes():
    """The Hemi's gear and its finned covers: {stem: {name: mesh}}."""
    gear, finned = {}, {}
    for s in (1, -1):
        at, way = hemi.cover_frame(s)
        rail = Rail(at(0, 0, 0), way(0, 1, 0), way(0, 0, 1))
        rail.x = rail.x * s
        for part, mesh in hemi_gear(rail).items():
            gear[f"cylinder_head_{s}_rocker_{part}"] = mesh
        finned.update(hemi_finned(s, rail))
    return {"valve-gear": gear, "valve-covers-finned": finned}


# The big-block Chrysler wedges, both decks.

# In the rail's frame, x the same way along both banks.
WEDGE_SHAFT = (4.21, 0.55, 0.436)               # c, u, radius
WEDGE_STANDS = (-9.45, -4.8, 0.0, 4.8, 9.45)
WEDGE_STAND = (0.3, 0.46)                       # half along the shaft and across it
WEDGE_END_STAND = 0.2                           # and along it at its ends
WEDGE_BORES = (-7.2, -2.4, 2.4, 7.2)
WEDGE_EXHAUST = (1, -1, 1, -1)                  # which side of its bore each exhaust valve is: E I I E E I I E from the front
WEDGE_VALVE = (0.97, 0.725)                     # the stem's tip along from the bore, and up
WEDGE_LEAN = (0.066, 0.998)                     # the stems': 15 degrees off the bores
WEDGE_STEM = 2.025                              # the seat to the stem's tip
WEDGE_ROD_LEAN = (-0.25, 0.968)
WEDGE_HEAD_BOLTS = (-9.6, -4.8, 0.0, 4.8, 9.6)  # beside the stands
WEDGE_HEAD_BOLT = (5.22, (-0.195, 0.981))       # c on the floor, square to the deck
# The rocker from its pushrod's end to the valve's, in inches from the shaft, off the manual's
# drawing: across the shaft; its middle and half its width along it, both on a rocker whose tip is
# to the right of its middle; its skirts' foot; its top at its sides and in its middle.
WEDGE_ROCKER = [
    (-1.39, 0.0, 0.27, 0.12, 0.24, 0.26), (-1.36, 0.0, 0.36, 0.07, 0.3, 0.33), (-1.24, 0.0, 0.46, 0.02, 0.39, 0.44),
    (-1.08, 0.0, 0.55, 0.0, 0.53, 0.59), (-0.89, 0.0, 0.64, -0.02, 0.68, 0.75), (-0.7, 0.0, 0.74, -0.02, 0.83, 0.88),
    (-0.52, 0.0, 0.83, -0.02, 0.96, 0.95), (-0.3, 0.0, 0.835, -0.02, 1.08, 1.05), (0.0, 0.0, 0.835, -0.02, 1.13, 1.09),
    (0.25, 0.0, 0.835, -0.02, 1.1, 1.07), (0.43, 0.0, 0.835, 0.08, 1.03, 1.02), (0.5, 0.01, 0.81, 0.4, 0.98, 0.98),
    (0.57, 0.02, 0.77, 0.6, 0.95, 0.95), (0.75, 0.04, 0.68, 0.66, 0.93, 0.94), (1.0, 0.08, 0.54, 0.71, 0.92, 0.94),
    (1.25, 0.11, 0.41, 0.725, 0.91, 0.93), (1.42, 0.13, 0.33, 0.725, 0.88, 0.9), (1.53, 0.13, 0.27, 0.75, 0.83, 0.85),
    (1.57, 0.13, 0.22, 0.78, 0.8, 0.81)]
WEDGE_RODS = (-0.89, 0.08)                      # the pushrod's socket: across from the shaft, along from the rocker's middle
WEDGE_FINNED = {"gasket": 0.06, "flange": 0.28, "face": 2.85, "fin": 3.07, "inset": 0.35, "insets": (0.5, 0.65), "draft": (0.22, 0.22, 0.14),
                "round": 0.42, "bite": 0.42}
WEDGE_FINS = [3.1 + 0.36 * k for k in range(-4, 5)]
WEDGE_FLAT = (-5.9, 3.1, 1.0)                   # the oil filler's on the right cover, the breather's on the left, at the front


def shell_rocker(rail, body, hand):
    """A stamped rocker over the shaft, its middle at body along it and its tip to hand's side:
    a shell with its skirts down round the shaft, a groove along its top, the pushrod's cup."""
    c, _, _ = WEDGE_SHAFT
    rows = []
    for dc, mid, half, low, side, top in WEDGE_ROCKER:
        e = min(0.17, (side - low) * 0.45, half * 0.5)
        right = [(half, low)] + [(half - e + e * math.cos(t), side - e + e * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5)]
        right += [((half - e) * 0.5, side + (0.02 if top > side else 0.0)), (0.09, side + (0.02 if top > side else 0.0))]
        line = right + [(0.0, top)] + [(-a, b) for a, b in right[::-1]]
        rows.append([rail.at(body + hand * (mid + a), c - dc, b) for a, b in line])
    p, tris = loft(rows)
    # The ends, each fanned from its foot's middle.
    m = len(rows[0])
    body_tris = [t for t in tris if len({v // m for v in t}) > 1]
    ends = [[r * m, r * m + k, r * m + k + 1][:: 1 if r else -1] for r in (0, len(rows) - 1) for k in range(1, m - 1)]
    p, tris = p, np.array(body_tris + ends)
    dc, along = WEDGE_RODS
    cup = lathe(rail.at(body + hand * along, c - dc, 0.55), rail.u, [(0.34 * math.sin(t), 0.33 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 7)], 20, True)
    return em.merge([creased(p, turned_out(p, tris), 50.0), cup])


def wedge_gear(rail):
    """A head's gear: {part: mesh}."""
    from shapely.geometry import box
    springs, arms, steel, holes = [], [], [], []
    depth = wedge.ROCKER_POCKET[4]
    casting = [pocket_casting(rail, wedge.rocker_pocket_outline(), depth, box(-10.05, 0.03, 10.05, 6.39))]
    floor = -depth + 0.015
    c, u, r = WEDGE_SHAFT
    steel.append(rocker_shaft(rail, WEDGE_STANDS[0] - 0.24, WEDGE_STANDS[-1] + 0.24, c, u, r))
    hc = WEDGE_STAND[1]
    for x, bolt in zip(WEDGE_STANDS, WEDGE_HEAD_BOLTS):
        hx = WEDGE_END_STAND if abs(x) > 9 else WEDGE_STAND[0]
        # A stand cast up to the shaft's middle, a steel strap over it, the bolt through all three.
        line = [(hc + 0.12, floor), (hc, floor + 0.4), (hc, u), (-hc, u), (-hc, floor + 0.4), (-hc - 0.12, floor)]
        rows = [[rail.at(x + dx * hx, c + a * k, b) for a, b in line] for dx, k in ((-1, 0.94), (-0.88, 1), (0.88, 1), (1, 0.94))]
        p, tris = loft(rows)
        casting.append(creased(p, turned_out(p, tris), 30.0))
        steel.append(lathe(rail.at(x - hx + 0.05, c, u), rail.x, [(0, r - 0.01), (0, r + 0.06), (2 * hx - 0.1, r + 0.06), (2 * hx - 0.1, r - 0.01)], 28))
        top = u + r
        steel += [lathe(rail.at(x, c, top - 0.04), rail.u, [(0, 0.3), (0.14, 0.3), (0.16, 0.27), (0.16, 0)], 20), hexagon(rail.at(x, c, top + 0.12), rail.u, 0.56, 0.3)]
        # The head bolt beside it, square to the deck.
        way = em.unit(rail.way(0, *WEDGE_HEAD_BOLT[1]))
        foot = rail.at(bolt, WEDGE_HEAD_BOLT[0], floor)
        casting.append(lathe(foot - way * 0.1, way, [(0, 0.42), (0.22, 0.4), (0.24, 0.37), (0.24, 0)], 22))
        steel += [lathe(foot + way * 0.13, way, [(0, 0.35), (0.08, 0.35), (0.09, 0.33), (0.09, 0)], 20), hexagon(foot + way * 0.21, way, 0.62, 0.4)]
    lean = em.unit(rail.way(0, *WEDGE_LEAN))
    rod = np.array(em.unit(WEDGE_ROD_LEAN))
    dx, tip = WEDGE_VALVE
    tip_c = c - 1.33
    for bore, ex in zip(WEDGE_BORES, WEDGE_EXHAUST):
        for way in (-1, 1):
            seat = rail.at(bore + way * dx, tip_c, tip) - lean * WEDGE_STEM
            valve_stack(seat, lean, springs, steel, 1.17, WEDGE_STEM - 1.955)
            casting.append(lathe(seat - lean * 0.4, lean, [(0, 0.8), (0.36, 0.78), (0.4, 0.74), (0.4, 0)], 26))
            # The rocker's tip is toward the bore from its middle.
            body = bore + way * (dx + 0.12)
            arms.append(shell_rocker(rail, body, -way))
            x = body - way * WEDGE_RODS[1]
            top = np.array([c - WEDGE_RODS[0], 0.6])
            foot = top - rod * (top[1] - floor) / rod[1]
            steel.append(bar(rail.at(x, *foot), rail.way(0, *rod), 0.155, float(np.linalg.norm(top - foot)), 12))
            holes.append(em.disc(rail.at(x, foot[0], floor + 0.006), rail.u, 0.29, 16))
    # The oil's way back down, at each end on the outer side.
    for x in (-9.2, 9.2):
        holes.append(em.disc(rail.at(x, 1.75, floor + 0.006), rail.u, 0.32, 20))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


# The Direct Connection covers: sections as make_wedge.py's stock ones, with a wider flat top for the
# name; the name's middle across and along, the ribs' across, how far out the ribs run, and the oil
# filler's hole, at the end on the reader's right.
WEDGE_DC_TOP = [(4.2, 2.78), (3.95, 2.78), (1.6, 2.78), (1.35, 2.78), (0.9, 2.62), (0.56, 1.95), (0.42, 0.45), (0.4, 0.0)]
WEDGE_DC_FULL = [(5.75, 0.0), (5.72, 0.45), (5.62, 1.7), (5.4, 2.4), (4.95, 2.7), *WEDGE_DC_TOP]
WEDGE_DC_WAIST = [(5.75, 0.0), (5.7, 0.4), (5.56, 1.1), (5.25, 1.85), (4.8, 2.48), *WEDGE_DC_TOP]
WEDGE_DC = {"name": 2.72, "shift": -0.5, "ribs": (1.58, 3.86), "half": 8.2, "rib": (0.07, 0.065), "stands": 0.11, "hole": 7.5, "neck": 0.5}

# The black castings with thick fins, after a front-on photo of Edelbrock's: the sides' top u, with
# a lip along it at each side (c), the face between them, the fins on it; the filler's hole, on the
# reader's left (x, c, radius).
CAST = {"gasket": 0.06, "flange": 0.28, "side": 2.38, "face": 2.5, "fin": 3.06, "lips": (0.8, 4.5), "lip": 2.7, "round": 0.1}
CAST_FINS = [1.35 + 0.6 * k for k in range(5)]
CAST_HOLE = (4.7, 2.55, 0.86)
CAST_ENDS = 10.24               # the fins', out past the casting's
CAST_POCKET = 0.5               # over each bolt in the sides
CAST_FIN = (0.32, 0.19)         # thick at the foot and at the top


def small_cap(at, up, name, neck):
    """A push-in cap or breather in a rubber grommet: {name: mesh}."""
    return {"valve_cover_grommet": lathe(at, up, [(0, neck + 0.16), (0.07, neck + 0.16), (0.11, neck + 0.1), (0.11, neck - 0.05)], 32),
            name: lathe(at + up * 0.1, up, [(0, neck - 0.02), (0.1, neck - 0.02), (0.12, neck + 0.22), (0.17, neck + 0.26), (0.5, neck + 0.26), (0.58, neck + 0.18), (0.6, 0)], 36)}


def wedge_flange(rail, g, ft, bright):
    """The flange both of these stand on, a rounded plate from g up ft, and its gasket under it."""
    from shapely.geometry import Polygon
    c0, c1, half, corner, _ = wedge.COVER_FLANGE

    def ring(grow):
        return cover_ring(half + grow, c0 - grow, c1 + grow, corner, [], 0.0)

    soft = min(0.04, ft / 3)
    bright += [skin([[rail.at(x, c, u) for x, c in ring(k)] for u, k in ((g, 0.0), (g + ft - soft, 0.0), (g + ft, -soft))]),
               placed(rail, Polygon(ring(-soft)), g + ft), placed(rail, Polygon(ring(0.0)), g, -1.0)]
    return skin([[rail.at(x, c, u) for x, c in ring(0.02)] for u in (0.0, g)])


def wedge_bolts(rail, u):
    """The six bolts on a flange whose top is at u: {part: mesh}."""
    return {f"bolt_{i}": em.merge([lathe(rail.at(x, c, u), rail.u, [(0, 0.24), (0.04, 0.24), (0.05, 0.22), (0.05, 0)], 18), hexagon(rail.at(x, c, u + 0.05), rail.u, 0.44, 0.22)])
            for i, (x, c) in enumerate(wedge.COVER_BOLTS)}


def connection_cover(s, rail):
    """One chrome Direct Connection cover: {part: mesh}, and where its cap stands."""
    from shapely.geometry import LineString
    spec = WEDGE_DC
    g, ft = WEDGE_FINNED["gasket"], wedge.COVER_FLANGE[4]
    p, n, i = wedge.cover_body(s, WEDGE_DC_FULL, WEDGE_DC_WAIST)
    bright = [(p + rail.u * g, n, i)]
    gasket = wedge_flange(rail, g, ft, bright)

    def top(c, x=0.0):
        """The cover's top at c, under the ribs and the name."""
        sec = wedge.cover_section(x, WEDGE_DC_FULL, WEDGE_DC_WAIST)
        sec = sec[np.argsort(sec[:, 0])]
        return g + ft - 0.01 + float(np.interp(c, *sec.T))

    w, h = spec["rib"]
    for c in spec["ribs"]:
        half = spec["half"]
        rows = []
        for x in [*(-half + 0.35 * (1 - np.cos(np.linspace(0, math.pi / 2, 6)))), *np.linspace(-4.8, -3.7, 9), *np.linspace(3.7, 4.8, 9), *(half - 0.35 * (1 - np.cos(np.linspace(math.pi / 2, 0, 6))))]:
            k = math.sqrt(max(1 - ((abs(x) - half + 0.35) / 0.35) ** 2, 0.0004)) if abs(x) > half - 0.35 else 1.0
            rows.append([rail.at(x, c + w * k * math.cos(t), top(c + w * k * math.cos(t), x) - 0.01 + (h + 0.01) * k * math.sin(t)) for t in np.linspace(0, math.pi, 9)])
        q, tris = loft(rows)
        bright.append(creased(q, turned_out(q, tris), 60.0))
    reads = -s
    lift = top(spec["name"])
    across = np.linspace(1.5, 4.0, 51)
    dip = np.array([top(c) - lift for c in across])     # the name follows the top's crown
    for shape in mopar_lettering.direct_connection():
        bright.append(raised(shape.simplify(0.003), lambda x, y, u: rail.at((x + spec["shift"]) * reads, spec["name"] + y, u + float(np.interp(spec["name"] + y, across, dip))), rail.u, lift - 0.06, lift + spec["stands"] - 0.012, 0.02))
    return {"chrome": em.merge(bright), "gasket": gasket, **wedge_bolts(rail, g + ft)}, rail.at(spec["hole"] * reads, spec["name"], top(spec["name"]) - 0.02)


def cast_fin(rail, c, x0, x1, low0, low1, top, black, bright, turn):
    """A fin at c from x0 to x1, standing from low0 and low1 at its ends up to top, its corners
    rounded: its sides go in black, its edge in bright."""
    wide, thin = CAST_FIN
    r0, r1 = (min(turn, top - low) for low in (low0, low1))
    line = [(x0, low0)] + [(x0 + r0 - r0 * math.cos(t), top - r0 + r0 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 7)]
    line += [(x1 - r1 + r1 * math.sin(t), top - r1 + r1 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 7)] + [(x1, low1)]
    line = np.array(line)
    d = np.gradient(line, axis=0)
    way = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    e = 0.02
    n = len(line)
    for side in (-1, 1):
        inner = line - way * e
        # The side, from the edge in to a line down its middle, thicker toward the foot.
        foot = np.column_stack([np.clip(line[:, 0], x0 + 0.5, x1 - 0.5), np.full(n, min(low0, low1))])
        foot[0], foot[-1] = (x0, low0), (x1, low1)
        half = np.interp(foot[:, 1], [top - 0.6, top], [wide / 2, thin / 2])
        a = np.array([rail.at(x, c + side * thin / 2, u) for x, u in inner])
        b = np.array([rail.at(x, c + side * h, u) for (x, u), h in zip(foot, half)])
        black.append(em.orient(np.vstack([a, b]), [em.unit(rail.way(0, side, 0.08))] * (2 * n), [t for k in range(n - 1) for t in ([k, k + 1, n + k + 1], [k, n + k + 1, n + k])]))
        lip = np.array([rail.at(x, c + side * (thin / 2 - e * 0.7), u) for x, u in line])
        turned = [em.unit(rail.way(w[0], side, w[1])) for w in way]
        bright.append(em.orient(np.vstack([a, lip]), np.vstack([turned, turned]), [t for k in range(n - 1) for t in ([k, k + 1, n + k + 1], [k, n + k + 1, n + k])]))
    rows = [np.array([rail.at(x, c + side * (thin / 2 - e * 0.7), u) for x, u in line]) for side in (-1, 1)]
    ways = [rail.way(w[0], 0, w[1]) for w in way]
    bright.append(em.orient(np.vstack(rows), np.vstack([ways, ways]), [t for k in range(n - 1) for t in ([k, k + 1, n + k + 1], [k, n + k + 1, n + k])]))


def cast_cover(s, rail):
    """One black cover with thick fins: {part: mesh}, and where its cap stands."""
    from shapely.geometry import Polygon
    spec = CAST
    g, ft, side, face = (spec[k] for k in ("gasket", "flange", "side", "face"))
    black, bright = [], []
    gasket = wedge_flange(rail, g, ft, black)
    half = 10.04

    def ring(u, grow=0.0):
        """The sides at u: the outer one leaning in, the valley's bowed, a pocket over each bolt."""
        q = min(max((u - ft) / (side - ft), 0.0), 1.0)
        c0, c1 = 0.32 + 0.38 * q, 5.75 - 1.13 * q ** 1.6
        pockets = [(x, (c0 if c < 2 else c1)) for x, c in wedge.COVER_BOLTS if abs(x) < 9]
        return cover_ring(half - 0.1 * q + grow, c0 - grow, c1 + grow, 1.0, pockets, CAST_POCKET * (1 - 0.12 * q) - grow)

    rnd = spec["round"]
    rows = [(ft - 0.01, ring(ft, 0.1)), (ft + 0.03, ring(ft, 0.04)), (ft + 0.1, ring(ft + 0.1))]
    rows += [(u, ring(u)) for u in np.linspace(ft + 0.35, side - rnd, 8)]
    rows += [(side - rnd + rnd * math.sin(t), ring(side - rnd, -rnd * (1 - math.cos(t)))) for t in (math.pi / 6, math.pi / 3, math.pi / 2)]
    black.append(skin([[rail.at(x, c, g + u) for x, c in line] for u, line in rows]))
    black.append(placed(rail, Polygon(rows[-1][1]).buffer(0), g + side))
    # The block the fins stand on.
    lo, hi = CAST_FINS[0] - 0.24, CAST_FINS[-1] + 0.24
    block = [(side - 0.05, 0.1), (face - 0.1, 0.02)] + [(face - 0.1 + 0.1 * math.sin(t), 0.02 - 0.1 * (1 - math.cos(t))) for t in (math.pi / 6, math.pi / 3, math.pi / 2)]
    lines = [cover_ring(9.65 + k, lo - k, hi + k, 0.4, [], 0.0) for _, k in block]
    black += [skin([[rail.at(x, c, g + u) for x, c in line] for (u, _), line in zip(block, lines)]), placed(rail, Polygon(lines[-1]), g + face)]
    reads = -s
    hx, hc, hr = CAST_HOLE
    hole = -hx * reads
    deep, end = side - 0.95, CAST_ENDS
    for c in CAST_FINS:
        runs = [(-end, end)]
        if abs(c - hc) < hr - 0.06:
            reach = math.sqrt((hr - 0.06) ** 2 - (c - hc) ** 2)
            runs = [(-end, hole - reach), (hole + reach, end)]
        for a, b in runs:
            lows = [deep if abs(x) == end else face - 0.05 for x in (a, b)]
            cast_fin(rail, c, a, b, g + lows[0], g + lows[1], g + spec["fin"], black, bright, 0.45)
    for k, c in enumerate(spec["lips"]):
        x = 4.4 if k == 0 else 4.8
        r = CAST_POCKET + 0.06
        for a, b in ((-9.5, -x - r), (-x + r, x - r), (x + r, 9.5)):
            cast_fin(rail, c, a, b, g + side - 0.14, g + side - 0.14, g + spec["lip"], black, bright, 0.32)
    # The ring round the filler's hole, bright on top.
    at = rail.at(hole, hc, g + face - 0.05)
    rise = spec["fin"] - face + 0.07
    black.append(lathe(at, rail.u, [(0, hr + 0.03), (rise - 0.03, hr)], 40))
    bright.append(lathe(at, rail.u, [(rise - 0.03, hr), (rise, hr - 0.04), (rise, 0.6), (rise - 0.06, 0.56)], 40))
    black.append(lathe(at, rail.u, [(rise - 0.06, 0.56), (rise - 0.06, 0)], 40))
    return {"finned": em.merge(bright), "recess": em.merge(black), "gasket": gasket, **wedge_bolts(rail, g + ft)}, rail.at(hole, hc, g + spec["fin"] + 0.01)


def wedge_meshes(deck):
    """The wedge's gear and its three kinds of cover on one of its decks: {stem: {name: mesh}}."""
    wedge.DECK = wedge.DECKS[deck]
    gear, finned, chrome, cast = {}, {}, {}, {}
    c0, c1, half, _, _ = wedge.COVER_FLANGE
    for s in (1, -1):
        o, across, up = wedge.rail_frame(s)
        rail = Rail(wedge.p3(wedge.bank_x(s, 0.0), o), wedge.v3(across), wedge.v3(up))
        for part, mesh in wedge_gear(rail).items():
            gear[f"cylinder_head_{s}_rocker_{part}"] = mesh
        for part, mesh in finned_cover(rail, (c0, c1, half, None), wedge.COVER_BOLTS, WEDGE_FINS, WEDGE_FINNED, flat=WEDGE_FLAT).items():
            finned[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
        at = rail.at(*WEDGE_FLAT[:2], WEDGE_FINNED["gasket"] + WEDGE_FINNED["fin"] - 0.01)
        finned.update(filler_cap(at, rail.u) if s > 0 else breather(at, rail.u))
        for covers, (parts, at), neck in ((chrome, connection_cover(s, rail), WEDGE_DC["neck"]), (cast, cast_cover(s, rail), 0.55)):
            for part, mesh in parts.items():
                covers[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
            for name, mesh in small_cap(at, rail.u, f"valve_cover_chrome_cap_{s}" if covers is chrome else "oil_filler_cap" if s > 0 else "valve_cover_breather", neck).items():
                covers[f"{name}_{s}" if name.endswith("grommet") else name] = mesh
    return {"valve-gear": gear, "valve-covers-finned": finned, "valve-covers-connection": chrome, "valve-covers-cast": cast}


# The slant six. Its rail's frame is the bank's: c across from the bores toward the plugs, so
# its manifold side is less than nothing.
SLANT_SHAFT = (0.53, 1.62, 0.436)       # c, u, radius
SLANT_STANDS = (-11.26, -8.0, -4.0, 0.0, 4.0, 8.0, 11.26)
SLANT_STAND = (0.36, 0.56)              # half along the shaft and across it
SLANT_END_STAND = 0.13
SLANT_STRAPS = {0.0: 0.44}              # the straps' half width: the middle one's is wider
SLANT_TIP = (-1.27, 1.45)               # the valve stem's top
SLANT_LEAN = (-0.229, 0.973)
SLANT_STEM = 2.0
SLANT_ROCKER_X = 0.75                   # the rockers', out from their bores
# The rocker from the side (c, u), round from its nose, off the section.
SLANT_ROCKER = [
    (-1.42, 1.49), (-1.53, 1.6), (-1.56, 1.85), (-1.5, 2.08), (-1.35, 2.17), (-0.95, 2.22), (-0.55, 2.29), (-0.2, 2.39), (0.1, 2.47),
    (0.5, 2.52), (0.9, 2.5), (1.3, 2.43), (1.5, 2.4), (1.9, 2.4), (2.0, 2.3), (2.0, 1.98), (1.93, 1.9), (1.6, 1.87), (1.44, 1.76),
    (1.36, 1.55), (1.31, 1.28), (1.15, 1.0), (0.9, 0.83), (0.55, 0.75), (0.2, 0.83), (-0.05, 0.97), (-0.28, 1.3), (-0.48, 1.53),
    (-0.72, 1.65), (-0.95, 1.63), (-1.07, 1.52), (-1.25, 1.45)]
SLANT_WEB = 0.2                         # half its thickness
SLANT_HUB = (0.66, 0.36)                # round the shaft: radius, half along
SLANT_ADJUSTER = 1.7                    # c
SLANT_ROD = (-0.165, 0.986)
# The finned cover, after Offenhauser's 5284: measured off its photo with a camera fitted to its
# bolts, its height the stock cover's, without the name on it. Its fins are nine ridges with
# scooped valleys between.
SLANT_COVER = {"gasket": 0.06, "flange": 0.28, "half": 11.85, "left": -2.75, "right": 2.42, "lean": (0.03, 0.04), "rolls": (0.7, 0.45), "ends": (0.8, 0.45)}
SLANT_CREST = [(-3.2, 1.55), (0.28, 3.56), (0.52, 3.68), (0.76, 3.82), (1.24, 3.92), (1.72, 3.91), (2.6, 3.85)]     # their tops (c, u), over the gasket
SLANT_RIDGES = [-2.08, -1.63, -1.15, -0.67, -0.18, 0.28, 0.76, 1.24, 1.72]
SLANT_VALLEY = 0.32                     # how deep
SLANT_RIDGE = 0.035                     # half a ridge's top
SLANT_FINS_END = (7.55, 7.8, 7.95)      # where they round over, end, and the plain end starts
SLANT_PLAIN = -0.14                     # its height from the ridges' tops
# The pockets round the bolts of the manifold side and the plug side: height over the rail, half
# as wide, how far in from the bolts.
SLANT_POCKET = ([(0.3, 0.74, 0.59), (1.35, 0.6, 0.6), (2.05, 0.5, 0.86), (4.0, 0.5, 0.86)], [(0.3, 0.64, 0.52), (2.4, 0.5, 0.45), (3.6, 0.36, 0.3)])
SLANT_TUBE = (-9.0, -0.12, 0.82, 0.68, 0.95)    # the filler's tube: x, c, its foot's radius, its own, how tall


def side_plate(rail, line, x0, x1, bevel=0.035):
    """A flat piece across the bank, its outline (c, u), from x0 to x1 along it."""
    from shapely.geometry import Polygon
    mid, shape = (x0 + x1) / 2, Polygon(line)
    return em.merge([raised(shape, lambda c, u, h, way=way: rail.at(mid + way * h, c, u), rail.x * way, 0.0, (x1 - x0) / 2, bevel) for way in (-1, 1)])


def slant_gear(rail):
    """The head's gear: {part: mesh}."""
    from shapely.geometry import Polygon
    springs, arms, steel, holes = [], [], [], []
    depth = slant.ROCKER_POCKET[4]
    casting = [pocket_casting(rail, slant.rocker_pocket_outline(), depth, Polygon(slant.flange_ring(-0.02)))]
    floor = -depth + 0.015
    c, u, r = SLANT_SHAFT
    steel.append(rocker_shaft(rail, SLANT_STANDS[0] - 0.17, SLANT_STANDS[-1] + 0.17, c, u, r))
    hc = SLANT_STAND[1]
    for x in SLANT_STANDS:
        end = abs(x) > 11
        hx = SLANT_END_STAND if end else SLANT_STAND[0]
        line = [(hc + 0.1, floor), (hc, floor + 0.35), (hc, u - 0.1), (hc - 0.08, u), (-hc + 0.08, u), (-hc, u - 0.1), (-hc, floor + 0.35), (-hc - 0.1, floor)]
        rows = [[rail.at(x + dx * hx, c + a * k, b) for a, b in line] for dx, k in ((-1, 0.95), (-0.88, 1), (0.88, 1), (1, 0.95))]
        p, tris = loft(rows)
        casting.append(creased(p, turned_out(p, tris), 30.0))
        w = SLANT_STRAPS.get(x, 0.3) if not end else SLANT_END_STAND
        steel.append(lathe(rail.at(x - w, c, u), rail.x, [(0, r - 0.01), (0, r + 0.07), (2 * w, r + 0.07), (2 * w, r - 0.01)], 28))
        top = u + r + 0.05
        steel += [lathe(rail.at(x, c, top - 0.05), rail.u, [(0, min(w, 0.28)), (0.1, min(w, 0.28)), (0.12, min(w, 0.28) - 0.03), (0.12, 0)], 20),
                  hexagon(rail.at(x, c, top + 0.07), rail.u, 0.5 if not end else 0.44, 0.3)]
    for x, a in slant.HEAD_BOLTS:
        h = -slant.HEAD_BOLT_FOOT - floor
        casting.append(lathe(rail.at(x, a, floor - 0.02), rail.u, [(0, 0.4), (0.05, 0.37), (h - 0.05, 0.36), (h - 0.03, 0.34), (h - 0.03, 0)], 22))
        steel.append(lathe(rail.at(x, a, floor + h - 0.07), rail.u, [(0, 0.35), (0.08, 0.35), (0.09, 0.33), (0.09, 0)], 22))
    lean = em.unit(rail.way(0, *SLANT_LEAN))
    rod = np.array(em.unit(SLANT_ROD))
    for bore in slant.BORE_X:
        for way in (-1, 1):
            seat = rail.at(bore + way * slant.VALVE_OFF, *SLANT_TIP) - lean * SLANT_STEM
            valve_stack(seat, lean, springs, steel, 1.08, SLANT_STEM - 1.955)
            low = (seat - rail.o) @ rail.u - floor
            casting.append(lathe(seat - lean * (low + 0.3), lean, [(0, 0.78), (low + 0.26, 0.76), (low + 0.3, 0.72), (low + 0.3, 0)], 26))
            x = bore + way * SLANT_ROCKER_X
            hr, hx = SLANT_HUB
            arms.append(side_plate(rail, SLANT_ROCKER, x - SLANT_WEB, x + SLANT_WEB))
            arms.append(lathe(rail.at(x - hx, c, u), rail.x, [(0, r), (0, hr - 0.05), (0.05, hr), (2 * hx - 0.05, hr), (2 * hx, hr - 0.05), (2 * hx, r)], 32))
            # The adjuster in its boss, its ball in the pushrod's cup.
            arms.append(lathe(rail.at(x, SLANT_ADJUSTER, 1.86), rail.u, [(0, 0), (0, 0.29), (0.03, 0.31), (0.53, 0.31), (0.56, 0.28), (0.56, 0)], 20))
            steel += [lathe(rail.at(x, SLANT_ADJUSTER, 2.4), rail.u, [(0, 0.2), (0.12, 0.2), (0.12, 0)], 16), hexagon(rail.at(x, SLANT_ADJUSTER, 2.5), rail.u, 0.5, 0.26),
                      lathe(rail.at(x, SLANT_ADJUSTER, 1.62), rail.u, [(0, 0), (0.05, 0.12), (0.26, 0.14)], 16)]
            top = np.array([SLANT_ADJUSTER + 0.02, 1.74])
            foot = top - rod * (top[1] - floor) / rod[1]
            long_ = float(np.linalg.norm(top - foot))
            steel.append(lathe(rail.at(x, *foot), rail.way(0, *rod), [(0, 0.155), (long_ - 0.36, 0.155), (long_ - 0.26, 0.23), (long_ - 0.02, 0.24), (long_, 0.22), (long_ - 0.08, 0)], 14))
            holes.append(em.disc(rail.at(x, foot[0] - 0.02, floor + 0.006), rail.u, 0.22, 16))
        # Between a cylinder's rockers a spring on the shaft keeps them on their stands' sides,
        # a sleeve between each and its stand.
        gap = SLANT_ROCKER_X - SLANT_HUB[1]
        springs.append(spring(rail.at(bore - gap, c, u), rail.x, r + 0.07, 0.08, 2 * gap, 5.0, 5, 12))
        for way in (-1, 1):
            a = bore + way * (SLANT_ROCKER_X + SLANT_HUB[1])
            stand = min(SLANT_STANDS, key=lambda s: abs(s - a) if (s - bore) * way > 0 else 99)
            b = stand - way * (SLANT_END_STAND if abs(stand) > 11 else SLANT_STAND[0])
            if (b - a) * way > 0.03:
                x0, long_ = min(a, b), abs(b - a)
                steel.append(lathe(rail.at(x0, c, u), rail.x, [(0, r), (0, r + 0.09), (long_, r + 0.09), (long_, r)], 28))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


def smooth_max(a, b, r):
    """The larger of two, the corner between them rounded over r."""
    return np.maximum(a, b) + np.maximum(r - np.abs(a - b), 0) ** 2 / (4 * r)


def slant_skin(foot, g):
    """The finned cover's skin: its patches as (points by x and across, whether each cell is black)."""
    spec = SLANT_COVER
    half, (end, side) = spec["half"], spec["ends"]
    crest_c = np.linspace(-3.2, 2.6, 291)
    crest_u = np.interp(crest_c, *np.array(SLANT_CREST).T)
    crest_u[12:-12] = np.convolve(crest_u, np.ones(25) / 25, "valid")       # its bends eased
    ridge, depth, w = SLANT_RIDGES, SLANT_VALLEY, SLANT_RIDGE
    round_, stop, plain = SLANT_FINS_END

    def section(x, down, into):
        """The section at x: its top let down and its sides brought in by the ends' roll."""
        def top(c):
            return g + np.interp(c, crest_c, crest_u) - down
        ll, lr = spec["lean"]
        left, right = spec["left"] + into, spec["right"] - into

        def corner(way):
            c = left if way < 0 else right
            for _ in range(20):
                c = left + ll * (top(c) - foot) if way < 0 else right - lr * (top(c) - foot)
            return np.array([c, top(c)])
        k0, k1 = corner(-1), corner(1)
        first, last = np.array([ridge[0] - w, top(ridge[0] - w)]), np.array([ridge[-1] + w, top(ridge[-1] + w)])

        def roll(a, k, b, r):
            most = 0.96 * min(np.linalg.norm(a - k), np.linalg.norm(b - k))
            turn = math.acos(np.clip(em.unit(a - k) @ em.unit(b - k), -1, 1))
            return slant.rounded_corner(a, k, b, min(r, most * math.tan(turn / 2)), 7)
        f0, f1 = np.array([left, foot]), np.array([right, foot])
        arc0, arc1 = np.array(roll(f0, k0, first, spec["rolls"][0])), np.array(roll(last, k1, f1, spec["rolls"][1]))
        # How far under the ridges' tops the surface is: across the fins, then over the rolls.
        fins = x < stop
        env = 1.0 if x <= round_ else math.sqrt(max(1 - ((x - round_) / (stop - round_)) ** 2, 0)) if fins else 0.0
        base = -depth if x < plain - 1e-6 else SLANT_PLAIN - 0.05 * max(0.0, 1 - (x - plain) / 0.06)
        pts, off = [], []
        for i, c in enumerate(ridge):
            pts += [c - w, c + w]
            off += [base * (1 - env)] * 2
            if i < len(ridge) - 1:
                a, b = c + w, ridge[i + 1] - w
                for t in (0.06, 0.2, 0.5, 0.8, 0.94):
                    pts.append(a + (b - a) * t)
                    dip = -depth * (1 - (2 * abs(t - 0.5)) ** 2.6) if fins else base
                    off.append(dip * env + base * (1 - env))
        pts = np.array(pts)
        sec = np.column_stack([pts, top(pts)])
        n = np.gradient(sec, axis=0)
        n = np.column_stack([-n[:, 1], n[:, 0]]) / np.linalg.norm(n, axis=1)[:, None]
        sec = sec + n * np.array(off)[:, None]
        # The rolls and the sides, the groove and the plain end running out over the rolls.
        drop = base * (1 - env)

        def eased(arc, flip):
            arc = arc[::-1] if flip else arc
            e = np.gradient(arc, axis=0)
            e = np.column_stack([-e[:, 1], e[:, 0]]) / np.linalg.norm(e, axis=1)[:, None]
            out = arc + e * (drop * np.linspace(0, 1, len(arc)) if not flip else -drop * np.linspace(0, 1, len(arc)))[:, None]
            return out[::-1] if flip else out
        arc0, arc1 = eased(arc0, False), eased(arc1, True)
        one = [f0 + (arc0[0] - f0) * t for t in np.linspace(0, 1, 9)[:-1]] + list(arc0)
        two = list(arc1) + [arc1[-1] + (f1 - arc1[-1]) * t for t in np.linspace(0, 1, 11)[1:]]
        sec = np.vstack([one, sec, two])
        # Pressed in round the bolts.
        for way, bolts, cb, pocket in zip((1, -1), slant.COVER_BOLT_X, slant.COVER_BOLT_A, SLANT_POCKET):
            d, r = min(abs(x - b) for b in bolts), pocket[0][1]
            if d < r + 0.25:
                deep = np.interp(sec[:, 1], *np.array(pocket).T[[0, 2]])
                back = deep * math.sqrt(1 - (d / r) ** 2) if d < r else -8 * (d - r)
                sec[:, 0] = way * smooth_max(sec[:, 0] * way, cb * way + back, 0.16)
        return sec

    def drawn_in(x, u, bolts, pocket):
        """x along at the height u, drawn in toward a near bolt as its pocket narrows going up."""
        b = min(bolts, key=lambda b: abs(x - b))
        d, r, out = abs(x - b), pocket[0][1], 0.95
        if d >= out:
            return x
        now = np.interp(u, *np.array(pocket).T[:2])
        return b + math.copysign(d * now / r if d < r else out - (out - d) * (out - now) / (out - r), x - b)

    ts = np.linspace(math.pi / 2, 0, 8)
    ends = [(-half + end * (1 - math.sin(t)), 1 - math.cos(t)) for t in ts]
    flat = lambda a, b, step: list(np.linspace(a, b, max(2, int(round((b - a) / step)) + 1)))
    marks = [-half + end, round_, *(round_ + (stop - round_) * math.sin(a) for a in np.linspace(0, math.pi / 2, 5)), stop + 0.02, plain - 0.02, plain, plain + 0.03, plain + 0.06, half - end]

    def stations(bolts, r):
        xs = set(marks) | {b + s * k for b in bolts for s in (-1, 1) for k in (0, 0.13, 0.26, 0.38, 0.48, 0.56, 0.64, 0.68, 0.71, 0.74, 0.78, 0.86, 0.95) if k <= r + 0.25}
        xs = sorted(x for x in xs if -half + end - 1e-9 <= x <= half - end + 1e-9)
        xs = [x for i, x in enumerate(xs) if i == 0 or x - xs[i - 1] > 0.005]
        more = [q for a, b in zip(xs, xs[1:]) if b - a > 2.5 for q in flat(a, b, 2.0)[1:-1]]
        beyond = [(b + s * k) for b in bolts for s in (-1, 1) for k in (0, 0.24, 0.46, r) if abs(b + s * k) > half - end]
        rows = [(x, 0.0) for x in sorted(xs + more)]
        rolled = ends + [(x, 1 - math.sqrt(1 - ((abs(x) - half + end) / end) ** 2)) for x in beyond if x < 0]
        back = [(-x, k) for x, k in ends] + [(x, 1 - math.sqrt(1 - ((abs(x) - half + end) / end) ** 2)) for x in beyond if x > 0]
        rows = sorted(set(rolled + rows + back))
        return [q for i, q in enumerate(rows) if i == 0 or q[0] - rows[i - 1][0] > 1e-6]

    n0 = 8 + 8                          # points before the first ridge
    cut = (n0 + 7 * 2, n0 + 7 * 8)      # the third ridge's and the last's first points
    total = len(section(0.0, 0.0, 0.0))
    patches = []
    for lo, hi, bolts, pocket in ((0, cut[0], slant.COVER_BOLT_X[0], SLANT_POCKET[0]), (cut[0], cut[1], [], None), (cut[1], total - 1, slant.COVER_BOLT_X[1], SLANT_POCKET[1])):
        rows = stations(bolts, pocket[0][1] if pocket else 0.5)
        p = np.array([[(drawn_in(x, u, bolts, pocket) if pocket and k == 0 else x, c, u) for c, u in section(x, end * k, side * k)[lo:hi + 1]] for x, k in rows])
        dark = np.zeros((len(rows) - 1, hi - lo), bool)
        for i in range(len(rows) - 1):
            x = (rows[i][0] + rows[i + 1][0]) / 2
            for j in range(hi - lo):
                q, m = divmod(lo + j - n0, 7)
                if 0 <= q < 8 and x < plain - 0.02:
                    dark[i, j] = m not in (0, 1, 6) or x > stop
        patches.append((p, dark))
    caps = [np.array([(x, c, u) for c, u in section(x, end, side)]) for x in (-half, half)]
    return patches, caps


def slant_finned(rail):
    """The finned cover, with its bolts and what stands on it: {name: mesh}."""
    spec = SLANT_COVER
    g = spec["gasket"]
    foot = g + spec["flange"]

    def skin_to_car(mesh):
        p, n, i = mesh
        return slant.lean(p), slant.lean(n), i
    patches, caps = slant_skin(foot - 0.01, g)
    # The whole skin's normals are taken together, then its cells sorted by finish.
    pts, tris, dark = [], [], []
    count = 0
    for p, black in patches:
        n, m = p.shape[:2]
        pts.append(p.reshape(-1, 3))
        for i in range(n - 1):
            for j in range(m - 1):
                a = count + i * m + j
                tris += [[a, a + m + 1, a + 1], [a, a + m, a + m + 1]]
                dark += [black[i, j]] * 2
        count += n * m
    for k, cap in enumerate(caps):
        import mapbox_earcut
        idx = mapbox_earcut.triangulate_float64(cap[:, 1:], np.array([len(cap)], dtype=np.uint32)).reshape(-1, 3)
        q = cap[idx]
        flip = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 0] * (-1 if k == 0 else 1) < 0
        idx = np.where(flip[:, None], idx[:, ::-1], idx)
        pts.append(cap)
        tris += (idx + count).tolist()
        dark += [False] * len(idx)
        count += len(cap)
    pts, tris, dark = np.vstack(pts), np.array(tris), np.array(dark)
    pts[:, 2] += slant.HEAD_TOP
    area = np.linalg.norm(np.cross(pts[tris[:, 1]] - pts[tris[:, 0]], pts[tris[:, 2]] - pts[tris[:, 0]]), axis=1)
    tris, dark = tris[area > 1e-7], dark[area > 1e-7]
    p, nr, corners = creased(pts, tris, 32.0)
    skins = []
    for want in (False, True):
        used, idx = np.unique(corners.reshape(-1, 3)[dark == want], return_inverse=True)
        skins.append((slant.lean(p[used]), slant.lean(nr[used]), idx.ravel().astype(np.uint32)))
    bright = [skins[0], skin_to_car(slant.cover_plate(g, foot))]
    crest_c, crest_u = np.array(SLANT_CREST).T
    tilt = math.atan2(crest_u[1] - crest_u[0], crest_c[1] - crest_c[0])
    top = Rail(rail.at(0, 0, 0), rail.way(0, math.cos(tilt), math.sin(tilt)), rail.way(0, -math.sin(tilt), math.cos(tilt)))

    def on_top(c):
        """A place on the ridges' tops at c across, as (across, up) in the top's frame."""
        q = rail.at(0, c, g + float(np.interp(c, crest_c, crest_u))) - rail.o
        return float(q @ top.c), float(q @ top.u)
    out = {"valve_cover_finned": em.merge(bright), "valve_cover_recess": skins[1], "valve_cover_gasket": skin_to_car(slant.cover_plate(0.0, g + 0.005, 0.02, 0.002))}
    out.update({n: skin_to_car(m) for n, m in slant.cover_bolts(foot).items()})
    # The filler's tube on its foot, a breather pushed on it.
    x, c, r_foot, r, high = SLANT_TUBE
    b, u = on_top(c)
    out["valve_cover_filler_neck"] = lathe(top.at(x, b, u - 0.3), top.u, [(0, r_foot), (0.3, r_foot), (0.36, r_foot - 0.05), (0.38, r + 0.03), (0.44, r), (0.3 + high, r)], 36)
    out["valve_cover_breather"] = lathe(top.at(x, b, u + 0.45), top.u, [(0, r), (0, 0.92), (0.05, 0.96), (0.85, 0.96), (0.97, 0.86), (0.97, 0)], 40)
    return out


def slant_meshes():
    """The slant six's gear and its finned cover: {stem: {name: mesh}}."""
    rail = Rail(slant.W3(0, 0, slant.HEAD_TOP), slant.Wdir(1, 0), slant.Wdir(0, 1))
    return {"valve-gear": {f"cylinder_head_rocker_{part}": mesh for part, mesh in slant_gear(rail).items()}, "valve-cover-finned": slant_finned(rail)}


# The Stovebolt six. Its rail's frame is the block's: c across from the middle toward the plug
# side, so its manifold side is less than nothing.
STOVE_SHAFT = (1.06, 2.21, 0.4)         # c, u, radius
STOVE_STAND = 0.33                      # half along the shaft
# A stand from the side (c, u), its round head on the shaft.
STOVE_STAND_LINE = [(0.36, -0.6), (0.42, 0.1), (0.56, 0.95), (0.5, 1.35)] + [
    (1.06 + 0.84 * math.cos(math.radians(a)), 2.21 + 0.84 * math.sin(math.radians(a))) for a in range(215, 109, -15)] + [
    (0.78, 3.02), (1.34, 3.02)] + [(1.06 + 0.84 * math.cos(math.radians(a)), 2.21 + 0.84 * math.sin(math.radians(a))) for a in range(70, -36, -15)] + [
    (1.62, 1.35), (1.56, 0.95), (1.7, 0.1), (1.76, -0.6)]
STOVE_TIP = (-0.9, 1.85)                # the valve stem's top
STOVE_LEAN = (-0.25, 0.968)
STOVE_STEM = 2.0
# Each cylinder's two rockers, outer and inner, from the engine's middle: the valve, the hub, the pushrod.
STOVE_ROCKERS = [((10.36, 10.32, 10.25), (9.02, 8.86, 8.5)), ((6.35, 6.5, 6.62), (4.92, 5.02, 4.78)), ((2.7, 2.66, 2.71), (1.38, 1.18, 0.92))]
STOVE_HUB = (0.58, 0.32)                # round the shaft: radius, half along
STOVE_ADJUSTER = (2.55, 2.32)           # c, u of its boss's middle
STOVE_ROD_FOOT = 2.27                   # c of the pushrod's hole in the channel
# The two arms' middle lines and half their depth (c, u, half): to the valve, its nose turned
# down on the stem, and to the pushrod.
STOVE_ARM = [(1.06, 2.3, 0.44), (0.62, 2.56, 0.38), (0.12, 2.76, 0.31), (-0.38, 2.77, 0.27), (-0.76, 2.55, 0.24), (-0.89, 2.24, 0.2), (-0.9, 1.98, 0.15)]
STOVE_FAR_ARM = [(1.06, 2.25, 0.44), (1.5, 2.29, 0.35), (2.0, 2.33, 0.26), (2.55, 2.32, 0.2)]
STOVE_CONNECTOR = (0.6, 0.56)           # the oil sleeve between the two shafts: half long, radius
# The finned cover, after the photos in reference/parts/chevy-235/valve-cover-finned, its layout
# measured off the first with a camera fitted to it: eight fins on a crowned top, the grooves
# between them run over its ends and out on their faces, and a molding down each long side.
STOVE_COVER = {"gasket": 0.06, "flange": (11.94, 2.66, 0.95, 0.24), "mid": 0.51, "ends": (11.46, 11.72), "roll": 0.42}
STOVE_TOP = (4.0, 0.36)                 # the fins' tops at the middle, how much lower the outer ones are
STOVE_FINS = [0.51 + 0.6 * k for k in (-3.5, -2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5)]
STOVE_FIN = 0.066                       # half a fin's top
STOVE_GROOVE = ([0.0, 0.02, 0.05, 0.1, 0.234], [0.0, 0.16, 0.32, 0.38, 0.4])      # from a fin's edge: how deep
STOVE_TURN = (0.3, 0.2)                 # a groove floor's turn down over the end: how far out, how far down
STOVE_GROOVE_END = (0.1, 0.25)          # down the end from its roll: a groove's sides, and its round tip past them
# A long side from the outer fin's edge down (out from the middle, u): the fin's own straight
# face, a round shoulder at its foot, the wall straight down flush below
# it. Nothing stands out past the wall.
STOVE_FACE = 3.1                        # where the fin's face ends
STOVE_SIDE = [(2.166, None), (2.176, 3.55), (2.18, 3.3), (2.184, 3.13), (2.2, STOVE_FACE), (2.243, 3.092), (2.29, 3.07), (2.328, 3.035), (2.353, 2.99), (2.366, 2.935),
              (2.37, 2.87), (2.37, 2.78), (2.37, 2.67), (2.37, 2.0), (2.37, 1.4), (2.37, 0.8), (2.37, 0.4), (2.4, 0.31), (2.46, 0.28)]
STOVE_CORNER = 0.196                    # how far the sides come in round the ends' corners
STOVE_STUDS = [(-5.76, 1.08), (5.76, 1.08)]     # over the second and fifth stands
STOVE_PAD = (0.7, 0.6, 0.12)           # the square pads under the nuts: half along and across, corner radius
STOVE_FILLER = (-9.95, 1.08, 0.9)


def stove_gear(rail):
    """The head's gear: {part: mesh}."""
    from shapely.geometry import Polygon
    springs, arms, steel, holes = [], [], [], []
    depth, deep = stove.ROCKER_POCKET[4], stove.PUSHROD_CHANNEL[4]
    pocket, channel = Polygon(stove.pocket_outline(stove.ROCKER_POCKET)), stove.pocket_outline(stove.PUSHROD_CHANNEL)
    floor, low = -depth + 0.015, -deep + 0.015
    # The casting's bare floor and walls, the channel's down from the pocket's.
    rim = Polygon(cover_ring(11.9, stove.COVER_Y - 2.62, stove.COVER_Y + 2.62, 0.9, [], 0.0))
    casting = [pocket_casting(rail, pocket.exterior.coords[:-1], depth, rim)]
    p, n, i = casting[0]
    # The pocket's floor is open over the channel.
    tris = i.reshape(-1, 3)
    flat = np.all(np.abs((p[tris] - rail.o) @ rail.u - floor) < 1e-6, axis=1)
    casting = [(p, n, tris[~flat].ravel()), placed(rail, pocket.buffer(-0.015, join_style=2).difference(Polygon(channel).buffer(-0.015, join_style=2)), floor)]
    under = Rail(rail.at(0, 0, floor), rail.c, rail.u)
    casting.append(pocket_casting(under, channel, deep - depth, Polygon(channel).buffer(-0.01)))
    c, u, r = STOVE_SHAFT
    hub_r, hub = STOVE_HUB
    outline = np.array(STOVE_STAND_LINE)
    outward = np.gradient(outline, axis=0)
    outward = np.column_stack([-outward[:, 1], outward[:, 0]]) / np.linalg.norm(outward, axis=1)[:, None]
    for x in stove.BORE_X:
        p, tris = loft([[rail.at(x + dx, *(q - w * inset)) for q, w in zip(outline, outward)] for dx, inset in (
            (-STOVE_STAND, 0.07), (-STOVE_STAND + 0.02, 0.02), (-STOVE_STAND + 0.07, 0.0), (STOVE_STAND - 0.07, 0.0), (STOVE_STAND - 0.02, 0.02), (STOVE_STAND, 0.07))])
        casting.append(creased(p, turned_out(p, tris), 50.0))
        steel += [lathe(rail.at(x, c, 3.03), rail.u, [(0, 0.3), (0.06, 0.3), (0.07, 0.28), (0.07, 0)], 20), hexagon(rail.at(x, c, 3.1), rail.u, 0.56, 0.24)]
    # The head bolts, all but the heads of the two at the ends, which the hood screen turns.
    for bolts, foot, top in ((stove.ROCKER_HEAD_BOLTS, low, -0.1), (stove.MIDDLE_HEAD_BOLTS, floor, -0.3)):
        for x, a in bolts:
            h = top - foot
            casting.append(lathe(rail.at(x, a, foot - 0.02), rail.u, [(0, 0.46), (h, 0.42), (h + 0.02, 0.4), (h + 0.02, 0)], 22))
            steel += [lathe(rail.at(x, a, top), rail.u, [(0, 0.4), (0.07, 0.4), (0.08, 0.38), (0.08, 0)], 22), *([] if abs(x) > 11 else [hexagon(rail.at(x, a, top + 0.08), rail.u, 0.68, 0.34)])]
    lean = em.unit(rail.way(0, *STOVE_LEAN))
    ac, au = STOVE_ADJUSTER

    def arm(line, x0, x1, c1, half):
        """An arm from x0 at the shaft to x1 at c1, its edges rounded."""
        q = np.array(line)
        for _ in range(2):          # its corners cut twice, the ends kept
            q = np.vstack([q[:1], *[np.array([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]) for a, b in zip(q, q[1:])], q[-1:]])
        way = np.gradient(q[:, :2], axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        rows = []
        for (a, b, h), (dc, du) in zip(q, way):
            x = x0 + (x1 - x0) * (a - c) / (c1 - c)
            w, e = half * (0.75 + 0.6 * h), 0.06
            rows.append([rail.at(x + dx, a - du * t, b + dc * t) for dx, t in (
                (w, -h + e), (w, h - e), (w - 0.4 * e, h - 0.3 * e), (w - e, h), (-w + e, h), (-w + 0.4 * e, h - 0.3 * e), (-w, h - e), (-w, -h + e), (-w + e, -h), (w - e, -h))])
        p, tris = loft(rows)
        return creased(p, turned_out(p, tris), 50.0)
    for side in (-1, 1):
        for bore, pair in zip((9.6, 5.76, 1.92), STOVE_ROCKERS):
            for vx, hx, px in pair:
                vx, hx, px = side * vx, side * hx, side * px
                seat = rail.at(vx, *STOVE_TIP) - lean * STOVE_STEM
                valve_stack(seat, lean, springs, steel, 0.98, STOVE_STEM - 1.955)
                h = float((seat - rail.o) @ rail.u) - floor
                casting.append(lathe(seat - lean * (h + 0.3), lean, [(0, 0.68), (h + 0.26, 0.66), (h + 0.3, 0.63), (h + 0.3, 0)], 26))
                arms.append(lathe(rail.at(hx - hub, c, u), rail.x, [(0, r), (0, hub_r - 0.05), (0.05, hub_r), (2 * hub - 0.05, hub_r), (2 * hub, hub_r - 0.05), (2 * hub, r)], 30))
                arms += [arm(STOVE_ARM, hx, vx, STOVE_TIP[0], 0.15), arm(STOVE_FAR_ARM, hx, px, ac, 0.15)]
                # The nose on the stem, and the adjuster in its boss with its ball in the pushrod's cup.
                arms.append(lathe(rail.at(vx - 0.2, STOVE_TIP[0], STOVE_TIP[1] + 0.17), rail.x, [(0, 0), (0, 0.13), (0.04, 0.17), (0.36, 0.17), (0.4, 0.13), (0.4, 0)], 16))
                arms.append(lathe(rail.at(px, ac, au - 0.21), rail.u, [(0, 0), (0, 0.25), (0.03, 0.28), (0.39, 0.28), (0.42, 0.25), (0.42, 0)], 20))
                steel += [hexagon(rail.at(px, ac, au + 0.21), rail.u, 0.48, 0.24), lathe(rail.at(px, ac, au + 0.45), rail.u, [(0, 0.17), (0.13, 0.17), (0.17, 0.13), (0.17, 0)], 14),
                          lathe(rail.at(px, ac, au - 0.42), rail.u, [(0, 0), (0.04, 0.12), (0.22, 0.14)], 14)]
                top, foot = np.array([ac, au - 0.3]), np.array([STOVE_ROD_FOOT, low])
                rod, long_ = em.unit(top - foot), float(np.linalg.norm(top - foot))
                steel.append(lathe(rail.at(px, *foot), rail.way(0, *rod), [(0, 0.135), (long_ - 0.42, 0.135), (long_ - 0.26, 0.21), (long_ - 0.02, 0.22), (long_, 0.2), (long_ - 0.08, 0)], 14))
                holes.append(em.disc(rail.at(px, STOVE_ROD_FOOT, low + 0.006), rail.u, 0.24, 16))
                # A washer or a sleeve between the hub and its stand.
                way = math.copysign(1, hx - side * bore)
                a, b = side * bore + way * STOVE_STAND, hx - way * hub
                if (b - a) * way > 0.02:
                    steel.append(lathe(rail.at(min(a, b), c, u), rail.x, [(0, r), (0, r + 0.08), (abs(b - a), r + 0.08), (abs(b - a), r)], 24))
        # The shaft, a cup washer and a cotter on its outer end, and springs between the cylinders.
        x0, x1 = sorted((side * 0.45, side * 10.98))
        steel.append(rocker_shaft(rail, x0, x1, c, u, r))
        end = side * (STOVE_ROCKERS[0][0][1] + hub)
        steel += [lathe(rail.at(end, c, u), rail.x * side, [(0, r), (0, r + 0.1), (0.04, r + 0.12), (0.13, r + 0.05), (0.13, r)], 24),
                  bar(rail.at(side * 10.86, c, u - r - 0.16), rail.u, 0.05, 2 * r + 0.32, 8, 0.02)]
        for (_, near), (far, _) in zip(STOVE_ROCKERS, STOVE_ROCKERS[1:]):
            a, b = far[1] + hub, near[1] - hub
            springs.append(spring(rail.at(side * a, c, u), rail.x * side, r + 0.07, 0.085, b - a, 6.5, 5, 12))
    # The oil: a sleeve over the shafts' inner ends, its tube down to the pad beside the middle bolt.
    half, cr = STOVE_CONNECTOR
    steel.append(lathe(rail.at(-half, c, u), rail.x, [(0, r), (0, cr - 0.03), (0.03, cr), (2 * half - 0.03, cr), (2 * half, cr - 0.03), (2 * half, r)], 30))
    foot, top = np.array([1.46, -0.1]), np.array([1.12, u - 0.4])
    way = em.unit(rail.way(0, *(top - foot)))
    steel += [bar(rail.at(0, *foot), way, 0.14, float(np.linalg.norm(top - foot)), 14), lathe(rail.at(0, *foot), way, [(0, 0.2), (0.12, 0.2), (0.14, 0.18), (0.14, 0.14)], 16)]
    casting.append(side_plate(rail, [(1.2, floor - 0.02), (1.2, -0.12), (2.3, -0.12), (2.3, floor - 0.02)], -0.27, 0.27, 0.03))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


def stove_crest(c):
    """How high the finned cover's fins are at c."""
    top, drop = STOVE_TOP
    return top - drop * (abs(c - STOVE_COVER["mid"]) / 2.1) ** 3


def stove_finned(rail):
    """The finned cover, with its nuts and what stands on it: {name: mesh}."""
    import mapbox_earcut
    from shapely.geometry import Polygon
    spec = STOVE_COVER
    g, mid, roll = spec["gasket"], spec["mid"], spec["roll"]
    fh, fw, fr, ft = spec["flange"]
    foot = g + ft
    bright, black = [], []

    def end_x(u):
        """The end's face, leaning out going up."""
        return spec["ends"][0] + (spec["ends"][1] - spec["ends"][0]) * u / STOVE_TOP[0]

    # The flange, its edge round.
    def ring(grow=0.0):
        return cover_ring(fh + grow, mid - fw - grow, mid + fw + grow, fr + grow, [], 0.0)
    walls = np.array([em.unit(rail.way(*q, 0.0)) for q in _ring_ways(ring())])
    edge = [(g, -0.03, -0.6)] + [(g + 0.09 + (ft - 0.09) * math.sin(t), -0.15 * (1 - math.cos(t)), math.tan(min(t, 1.35))) for t in np.linspace(0, math.pi / 2, 6)]
    rings = [(np.array([rail.at(x, c, u) for x, c in ring(w)]), np.array([em.unit(n + rail.u * k) for n in walls])) for u, w, k in edge]
    for (a, na), (b, nb) in zip(rings, rings[1:]):
        p, _, i = between(a, b, (na + nb) / 2)
        bright.append((p, np.vstack([na, nb]), i))
    bright += [placed(rail, Polygon(ring(-0.15)), foot), placed(rail, Polygon(ring(-0.03)), g, -1.0)]

    # Across the top: each fin's two edges and the points of the groove after it.
    w = STOVE_FIN
    half = STOVE_FINS[1] - STOVE_FINS[0] - 2 * w
    across = []         # c, depth, fin, how far from its groove's middle
    for k, c in enumerate(STOVE_FINS):
        across += [(c - w, 0.0, k, None), (c + w, 0.0, k, None)]
        if k < len(STOVE_FINS) - 1:
            off, dep = STOVE_GROOVE
            for a, d in [*zip(off[1:], dep[1:]), *zip([half - q for q in off[-2:0:-1]], dep[-2:0:-1])]:
                across.append((c + w + a, d, None, abs(a - half / 2) / (half / 2)))
    full = STOVE_GROOVE[1][-1]
    # The fins that stop short of the pads, and where along them.
    px, pc, _ = STOVE_PAD
    broken = {k for k, c in enumerate(STOVE_FINS) if abs(c - STOVE_STUDS[0][1]) < pc}
    steps = [(0.0, 1.0), (0.1, 1.0), (0.12, 0.75), (0.16, 0.4), (0.22, 0.14), (0.3, 0.0)]     # out from the pad: how much of the fin is gone
    xs = {}
    for sx, _ in STOVE_STUDS:
        for d, gone in steps:
            for way in (-1, 1):
                xs[round(sx + way * (px + d), 4)] = gone
    rows = []           # way, x or None, turn over the end, down the face (0 to 1 over the groove's end), fin gone
    turns = np.linspace(0, math.pi / 2, 10)
    face = [0.25, 0.48, 0.68, 0.84, 0.95, 1.0, 2.0]
    rows += [(-1, None, math.pi / 2, q, 0.0) for q in face[::-1]] + [(-1, None, t, 0.0, 0.0) for t in turns[::-1]]
    rows += [(1, x, 0.0, 0.0, gone) for x, gone in sorted(xs.items())]
    rows += [(1, None, t, 0.0, 0.0) for t in turns] + [(1, None, math.pi / 2, q, 0.0) for q in face]
    sides_end, tip = STOVE_GROOVE_END
    bottom = roll + sides_end + tip + 0.08
    pts = []
    for way, x, turn, q, gone in rows:
        row = []
        for c, d, fin, off in across:
            crest = stove_crest(c)
            if fin in broken:
                d = full * gone
            if x is not None:
                row.append((x, c, crest - d))
                continue
            # A groove's floor turns down inside the end's own roll, a curve of its own, and
            # comes out to the face at its round tip.
            f = d / full
            x0, u0 = roll * math.sin(turn), roll * (1 - math.cos(turn))
            x1, u1 = STOVE_TURN[0] * math.sin(turn), full + STOVE_TURN[1] * (1 - math.cos(turn))
            out_, down = x0 + (x1 - x0) * f, u0 + (u1 - u0) * f
            into = roll - out_
            if q > 0:
                end = roll + sides_end + tip * math.sqrt(max(1 - (off if off is not None else 1.0) ** 2, 0.0))
                into *= math.sqrt(max(1 - min(q, 1.0) ** 2, 0.0))
                down = down + (end - down) * q if q <= 1 else bottom
            u = crest - down
            row.append((way * (end_x(u) - into), c, u))
        pts.append(row)
    pts = np.array(pts)
    n, m = pts.shape[:2]
    p, tris, dark = [pts.reshape(-1, 3)], [], []
    for i in range(n - 1):
        lost = max(rows[i][4], rows[i + 1][4]) > 0
        past = rows[i][3] > 1 or rows[i + 1][3] > 1
        for j in range(m - 1):
            q = i * m + j
            tris += [[q, q + m + 1, q + 1], [q, q + m, q + m + 1]]
            groove = across[j][2] is None or across[j + 1][2] is None or (lost and across[j][2] in broken)
            dark += [groove and not past] * 2
    count = n * m
    # The long sides, their ends round the corners into the faces.
    loops = {-1: [], 1: []}
    top_u = stove_crest(STOVE_FINS[-1] + w)
    line = [(o, top_u if u is None else u) for o, u in STOVE_SIDE]
    for side in (-1, 1):
        stations = [(-1, t) for t in turns[::-1]] + [(1, t) for t in turns]
        block = []
        for way, t in stations:
            row = []
            for o, u in line:
                k = min(max((u - STOVE_FACE) / (top_u - STOVE_FACE), 0.0), 1.0)
                tuck = STOVE_CORNER * (1 - math.cos(t)) if u <= STOVE_FACE else 0.0
                over = u - roll * (1 - math.cos(t)) * k
                row.append((way * (end_x(over) - roll + roll * math.sin(t)), mid + side * max(o - tuck, STOVE_SIDE[0][0]), over))
            block.append(row)
        for way, row in ((-1, block[0]), (1, block[-1])):
            loops[way].append(row)
        block = np.array(block)
        a, b = block.shape[:2]
        for i in range(a - 1):
            for j in range(b - 1):
                q = count + i * b + j
                two = [[q, q + 1, q + b + 1], [q, q + b + 1, q + b]]
                tris += two if side < 0 else [t[::-1] for t in two]
                dark += [False] * 2
        p.append(block.reshape(-1, 3))
        count += a * b
    # The ends' faces, under the grooves' tips.
    for way, row in ((-1, pts[0]), (1, pts[-1])):
        left, right = loops[way]
        cap = np.array([*left[::-1], *row, *right])
        idx = mapbox_earcut.triangulate_float64(cap[:, 1:], np.array([len(cap)], dtype=np.uint32)).reshape(-1, 3)
        q = cap[idx]
        flip = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 0] * way < 0
        tris += (np.where(flip[:, None], idx[:, ::-1], idx) + count).tolist()
        dark += [False] * len(idx)
        p.append(cap)
        count += len(cap)
    p, tris, dark = np.vstack(p), np.array(tris), np.array(dark)
    p = np.array([rail.at(*q) for q in p])
    area = np.linalg.norm(np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]]), axis=1)
    tris, dark = tris[area > 1e-7], dark[area > 1e-7]
    _split(p, tris, dark, 34.0, bright, black)

    top = STOVE_TOP[0]
    for x, c in STOVE_STUDS:
        pad = Polygon([(x + a, c + b) for a, b in ((-px, -pc), (px, -pc), (px, pc), (-px, pc))]).buffer(-STOVE_PAD[2]).buffer(STOVE_PAD[2])
        bright.append(raised(pad, lambda a, b, u: rail.at(a, b, u), rail.u, top - full - 0.1, top - 0.02, 0.03))
    x, c, r = STOVE_FILLER
    bright.append(lathe(rail.at(x, c, top - full - 0.1), rail.u, [(0, r + 0.05), (0.2, r), (full + 0.1, r), (full + 0.14, r - 0.04), (full + 0.14, 0)], 40))
    ways = np.array([em.unit(rail.way(*q, 0.0)) for q in _ring_ways(ring(0.02))])
    cork = [np.array([rail.at(x_, c_, u) for x_, c_ in ring(0.02)]) for u in (0.0, g + 0.004)]
    out = {"valve_cover_finned": em.merge(bright), "valve_cover_recess": em.merge(black), "valve_cover_gasket": between(cork[0], cork[1], ways)}
    for k, (sx, sc) in enumerate(STOVE_STUDS):
        out[f"valve_bolt_{k}"] = em.merge([
            lathe(rail.at(sx, sc, top), rail.u, [(0, 0.34), (0.05, 0.34), (0.06, 0.32), (0.06, 0)], 24), hexagon(rail.at(sx, sc, top + 0.06), rail.u, 0.46, 0.25),
            lathe(rail.at(sx, sc, top + 0.31), rail.u, [(0, 0.2)] + [(0.05 + 0.2 * math.sin(t), 0.2 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 6)], 20, True)])
    # The filler's cap, as the stock one: a ring round its sunk middle, two ears to turn it by.
    out["valve_cover_filler_cap"] = em.merge([
        lathe(rail.at(x, c, top + 0.03), rail.u, [(0, 0.62), (0.1, 0.62), (0.1, 0.8), (0.13, 0.83), (0.4, 0.83), (0.43, 0.8), (0.43, 0.66), (0.2, 0.62), (0.2, 0)], 36),
        *[bar(rail.at(x + k * 0.98, c, top + 0.15), rail.u, 0.27, 0.22, 18, 0.04) for k in (-1, 1)],
        side_plate(rail, [(c - 0.13, top + 0.21), (c - 0.13, top + 0.37), (c + 0.13, top + 0.37), (c + 0.13, top + 0.21)], x - 0.64, x + 0.64, 0.02)])
    return out


def _ring_ways(ring):
    """The way out from each point of a closed outline (x, c), wound with its inside on the left."""
    q = np.asarray(ring, float)
    d = np.roll(q, -1, axis=0) - np.roll(q, 1, axis=0)
    return np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]


def _split(p, tris, dark, degrees, bright, black):
    """A skin's normals taken together, then its triangles put in the finish each is in."""
    pp, nn, corners = creased(p, tris, degrees)
    for want, into in ((False, bright), (True, black)):
        if (dark == want).any():
            used, idx = np.unique(corners.reshape(-1, 3)[dark == want], return_inverse=True)
            into.append((pp[used], nn[used], idx.ravel().astype(np.uint32)))


def stove_meshes():
    """The Stovebolt's gear and its finned cover: {stem: {name: mesh}}."""
    rail = Rail((0.0, -stove.CRANK_Y, stove.HEAD_TOP), (0, 1, 0), (0, 0, 1))
    return {"valve-gear": {f"cylinder_head_rocker_{part}": mesh for part, mesh in stove_gear(rail).items()}, "valve-cover-finned": stove_finned(rail)}


# The Ford FE. Its rail's frame: x along the bank, c across from the cover's outer bolts toward the
# valley, u up off the rail.
FE_SHAFT = (2.94, 0.757, 0.42)      # c, u, radius
FE_STANDS = (-7.095, -2.465, 2.465, 7.095)
FE_STAND = (0.69, 0.55, 2.19, 0.46)     # its radius, half along the shaft, tall, half across its top
FE_PAD = -0.625                     # the stands' feet
FE_BENCH = -0.75                    # the head between the springs and the intake
FE_VALVE_C = 1.43
FE_STEM = 2.09                      # a spring's seat to the stem's tip
FE_SHAFT_END = 8.95
FE_HUB = (0.58, 0.49)               # round the shaft: radius, half along
# The rocker's arm side on, across from the shaft (+ toward the pushrod) and up from it, off the drawing.
FE_ARM = [(0.8, 0.79), (0.42, 0.77), (0.0, 0.85), (-0.35, 0.86), (-0.75, 0.83), (-1.1, 0.78), (-1.42, 0.76), (-1.55, 0.4), (-1.5, 0.27),
          (-1.3, 0.25), (-1.08, 0.36), (-0.85, 0.36), (-0.62, 0.12), (-0.4, 0.0), (0.4, 0.2), (0.6, 0.42), (0.8, 0.41)]
FE_ADJUSTER = 0.8                   # across from the shaft
FE_TRIANGLES = {"floor": 3200, "stand": 420, "rocker": 520}     # about how many each casting is thinned to


def fe_floor(q):
    """The top of the head inside the cover, in the rail's frame: a bench along the intake's side,
    let in round the springs, the stands' pads and the bolts' bosses standing on it."""
    x, c, u = q.T
    solid = ca.box(q, (-9.95, 2.0, -3), (9.95, 5, FE_BENCH), 0.1)
    for v in (0.0, -4.68, 4.68):
        solid = ca.smin(solid, ca.post(q, (v, 1.75, -3), (0, 0, 1), 0.5, 3 + FE_BENCH - 0.1, 0.08, 0.05), 0.25)
    wells = np.full(len(q), 9.0)
    for v in fe.VALVE_X:
        wells = np.minimum(wells, np.hypot(x - v, c - FE_VALVE_C) - 0.82)
    solid = ca.smax(solid, -wells, 0.12)
    solid = ca.smin(solid, u + fe.ROCKER_POCKET[4] - 0.02, 0.15)
    for v in FE_STANDS:
        solid = ca.smin(solid, ca.post(q, (v, FE_SHAFT[0], -3), (0, 0, 1), 0.74, 3 + FE_PAD, 0.03, 0.05), 0.12)
    bolt_c, way = fe_head_bolt()
    for v in fe.HEAD_BOLT_X:
        solid = ca.smin(solid, ca.post(q, np.array([v, bolt_c, FE_BENCH]) - 0.6 * way, way, 0.47, 0.64, 0.03, 0.05), 0.1)
    # To the face the intake is on, and the walls round it.
    a = fe.RAIL_O[0] + c * math.cos(fe.RAIL_TILT) + u * math.sin(fe.RAIL_TILT)
    return ca.smax(solid, a - fe.HEAD_W + 0.012, 0.03)


def fe_head_bolt():
    """The inner head bolts: c where they come through the bench, and their way, square to the deck."""
    k, t = math.cos(fe.RAIL_TILT), math.sin(fe.RAIL_TILT)
    return (fe.HEAD_BOLT_A[1] - fe.RAIL_O[0] - FE_BENCH * t) / k, np.array([0.0, -t, k])


def fe_rocker(tip):
    """A forged rocker about its shaft's middle, its valve's tip and its pushrod tip along from its hub's."""
    def solid(q):
        x, c, u = q.T
        r, half = FE_HUB
        hub = ca.post(q, (-half, 0, 0), (1, 0, 0), r, 2 * half, 0.04)
        edge = ca.outline(c, u, FE_ARM)
        web = ca.smax(edge, np.abs(x - tip) - 0.17, 0.1)
        rim = ca.smax(np.maximum(edge, -edge - 0.13), np.abs(x - tip) - 0.24, 0.06)
        pad = ca.box(q, (tip - 0.27, -1.58, 0.25), (tip + 0.27, -1.24, 0.55), 0.09)
        boss = ca.post(q, (tip, FE_ADJUSTER, 0.41), (0, 0, 1), 0.36, 0.38, 0.03)
        arm = ca.smin(ca.smin(np.minimum(web, rim), pad, 0.12), boss, 0.1)
        return ca.smin(hub, ca.smax(arm, r - 0.1 - np.hypot(c, u), 0.03), 0.14)
    return ca.skin(solid, (-0.75, -1.75, -0.7), (0.75, 1.3, 1.05), 0.05, FE_TRIANGLES["rocker"])


def fe_stand(q):
    r, half, tall, top = FE_STAND
    x, c, u = q.T
    k = FE_SHAFT[1] - FE_PAD
    side = ca.outline(c, u, [(r, 0), (r, k), (top, tall), (-top, tall), (-r, k), (-r, 0)])
    solid = ca.smax(ca.smax(ca.smax(np.hypot(x, c) - r, np.abs(x) - half, 0.06), side, 0.05), -u, 0.02)
    # Split along the shaft's middle, as they are cast in one and broken apart.
    return ca.smax(solid, 0.03 - np.maximum(np.abs(u - k), r - 0.1 - np.abs(c)), 0.02)


def fe_gear():
    """One head's gear in the rail's frame, the same for both heads: {part: mesh}."""
    from shapely.geometry import Polygon, box
    flat = Rail((0, 0, 0), (0, 1, 0), (0, 0, 1))
    springs, arms, steel, holes = [], [], [], []
    moved = lambda mesh, by, turn=1: (mesh[0] * (turn, 1, 1) + by, mesh[1] * (turn, 1, 1), mesh[2].reshape(-1, 3)[:, ::turn].ravel())
    c, u, r = FE_SHAFT
    c0, _, half, corner, deep = fe.ROCKER_POCKET
    casting = [ca.skin(fe_floor, (-half + 0.01, c0 + 0.01, -1.4), (half - 0.01, 3.8, -0.4), 0.08, FE_TRIANGLES["floor"])]
    # The pocket's other three walls and the rail's top round them.
    end = 3.3
    line = np.array([(-half, end), (-half, c0 + corner), (-half + corner, c0), (half - corner, c0), (half, c0 + corner), (half, end)])
    line = line * (1 - 0.015 / half, 1) + (0, 0.015)
    p = np.array([(x, y, z) for x, y in line for z in (-deep, 0.012)])
    t = np.array([q for k in range(0, 2 * len(line) - 2, 2) for q in ((k, k + 1, k + 3), (k, k + 3, k + 2))])
    casting.append(creased(p, t))
    casting.append(placed(flat, box(-10.0, -0.36, 10.0, end).difference(Polygon(line)), 0.012))
    stand = ca.skin(fe_stand, (-0.8, -0.9, -0.2), (0.8, 0.9, 2.4), 0.06, FE_TRIANGLES["stand"])
    top = FE_PAD + FE_STAND[2]
    steel.append(rocker_shaft(flat, -FE_SHAFT_END, FE_SHAFT_END, c, u, r))
    for x in FE_STANDS:
        casting.append(moved(stand, (x, c, FE_PAD)))
        steel += [lathe((x, c, top - 0.01), flat.u, [(0, 0.34), (0.08, 0.34), (0.08, 0.0)], 14), hexagon(np.array([x, c, top + 0.07]), flat.u, 0.56, 0.32)]
    bolt_c, way = fe_head_bolt()
    for x in fe.HEAD_BOLT_X:
        foot = np.array([x, bolt_c, FE_BENCH]) + 0.03 * way
        steel += [lathe(foot, way, [(0, 0.42), (0.12, 0.42), (0.12, 0.0)], 16), hexagon(foot + 0.12 * way, way, 0.72, 0.4)]
    hubs = []
    for v in (1.4, 3.35, 6.0, 7.95):
        near = min((q for q in FE_STANDS if q > 0), key=lambda q: abs(q - v))
        hub = near + math.copysign(FE_STAND[1] + 0.015 + FE_HUB[1], v - near)
        hubs.append(hub)
        rocker = fe_rocker(v - hub)
        for turn in (1, -1):
            arms.append(moved(rocker, (turn * hub, c, u), turn))
            seat = flat.at(turn * v, FE_VALVE_C, u + 0.245 - FE_STEM)
            valve_stack(seat, flat.u, springs, steel, 1.12, FE_STEM - 1.955, 0.67, (4, 13))
            # The adjuster: its head, the thread through the boss, the ball in the pushrod's cup.
            ball = u - 0.206
            steel += [hexagon(flat.at(turn * v, c + FE_ADJUSTER, u + 0.9), flat.u, 0.54, 0.24),
                      lathe(flat.at(turn * v, c + FE_ADJUSTER, ball), flat.u,
                            [(0, 0), (0.05, 0.13), (0.13, 0.19), (0.22, 0.2), (0.32, 0.17), (0.38, 0.14), (0.43, 0.2), (1.12, 0.2)], 10),
                      lathe(flat.at(turn * v, c + FE_ADJUSTER, ball - 0.12), flat.u, [(0, 0.17), (0.08, 0.215), (0.25, 0.215), (0.25, 0.0)], 10)]
    # The springs that hold the rockers against their stands, between each two and at the ends.
    for a, b in ((-hubs[0], hubs[0]), (hubs[1], hubs[2]), (-hubs[2], -hubs[1])):
        a, b = a + FE_HUB[1] + 0.02, b - FE_HUB[1] - 0.02
        springs.append(spring(flat.at(a, c, u), flat.x, r + 0.07, 0.1, b - a, 7.0, 4, 11))
    for turn in (1, -1):
        out = turn * flat.x
        for k in range(3):
            steel.append(lathe(flat.at(turn * (hubs[3] + FE_HUB[1] + 0.02 + 0.07 * k), c, u), out, [(0, r - 0.01), (0, r + 0.13 + 0.03 * (k % 2)), (0.055, r + 0.13 + 0.03 * (k % 2)), (0.055, r - 0.01)], 18))
        steel.append(bar(flat.at(turn * (hubs[3] + FE_HUB[1] + 0.29), c, u - r - 0.12), flat.u, 0.05, 2 * r + 0.2, 8))
        holes.append(em.disc(flat.at(turn * 9.2, 1.15, -deep + 0.03), flat.u, 0.3, 20))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


# The covers' own frame: x to the right of somebody looking at them from the exhausts' side, c across
# toward the valley, u up off the flange. Both sides' are one part turned end for end, so each has its
# filler's hole at x's low end: at the front on the left and at the back on the right.
FE_FLANGE = (-0.42, 5.05, 10.5, 1.3)                # c from, to, half long, corner
FE_CJ = {"gasket": 0.06, "flange": 0.26, "face": 3.2, "rise": 0.14, "triangles": 5600}
FE_CJ_SLOPE = (3.2, 36.0)           # c where the face starts down to the valley, and how steeply
# Ford's drawing: a fin's c, where it ends at the front and at the back, and where it stops short of the filler's boss
FE_CJ_FINS = [(4.24, -8.98, 9.0, None), (3.98, -8.9, 8.83, (-5.35, -4.2)), (3.72, -8.78, 8.69, (-5.71, -3.82)), (3.44, -8.68, 8.58, (-5.92, -3.68)),
              (3.14, -8.6, 8.53, (-5.99, -3.63)), (2.82, -8.55, 8.53, (-5.98, -3.62)), (2.5, -8.54, 8.53, (-5.9, -3.7)), (2.18, -8.54, 8.53, (-5.63, -4.0)),
              (1.84, -8.54, 8.34, (-5.08, -4.55)), (1.51, -8.54, 7.87, None), (1.19, -8.54, 7.41, None), (0.9, -8.54, 6.98, None)]
FE_CJ_FIN = (0.115, 0.085)             # half its foot and half its top
FE_CJ_PAD = (4, 5, -0.2, 1.95)      # the plate's pad: the fins it breaks, from and to
FE_CJ_BOSS = ((-4.79, 3.27, 3.37), 28.0, 1.0)       # the middle of its rim, how far it leans to the valley, its radius
FE_POWER = {"gasket": 0.06, "flange": 0.1, "top": 3.4, "triangles": 5200}
FE_POWER_NAME = (3.29, 0.92, 1.62, 0.885)           # its middle and size along, the line's lower edge and its size across
FE_POWER_HOLE = (-4.5, 2.75)
FE_POWER_CLIP = (-0.1, 1.65, 0.8, 1.42, 0.36)       # the wires' bracket: x and c from and to, how far its lip stands up
FE_POWER_TABS = [(-4.75, 1), (4.9, 1), (-8.45, -1), (0.2, -1), (8.55, -1)]      # the gasket's, bent out of the edge


def fe_side(q, nx, nc, foot, top, high):
    """A flat side facing (nx, nc), foot out from the middle at the flange and top at high up."""
    lean = (foot - top) / high
    return (nx * q[:, 0] + nc * q[:, 1] - foot + lean * q[:, 2]) / np.sqrt(nx * nx + nc * nc + lean * lean)


def fe_bites(solid, q, sizes, k=0.16):
    """The covers' sides let in round their bolts, by sizes: over the exhausts, at the ends, at the valley."""
    for i, (x, c) in enumerate(fe.COVER_BOLTS):
        size = sizes[min(i // 2, 2)] - (0.07 * np.maximum(q[:, 2], 0.0) if i < 2 else 0.0)
        solid = ca.smax(solid, size - np.hypot(q[:, 0] - x, q[:, 1] - c), k)
    return solid


def fe_cj_body(q):
    """The finned covers' casting without its flange and boss."""
    c, u = q[:, 1], q[:, 2]
    long_ = ca.smax(fe_side(q, 0, -1, -0.04, -0.62, 3.2), fe_side(q, 0, 1, 4.56, 4.36, 2.4), 0.05)
    ends = np.maximum(fe_side(q, -1, 0, 9.87, 8.75, 3.2), fe_side(q, 1, 0, 9.87, 8.75, 3.2))
    side = ca.smax(ca.smax(long_, ends, np.clip(0.95 - 0.2 * u, 0.3, 0.95)), fe_side(q, 0.574, -0.819, 5.99, 3.35, 3.2), 0.22)
    at, fall = FE_CJ_SLOPE
    a = math.radians(fall)
    face = ca.smax(u - FE_CJ["face"], (c - at) * math.sin(a) + (u - FE_CJ["face"]) * math.cos(a), 0.4)
    return fe_bites(ca.smax(side, face, 0.2), q, (0.54, 0.5, 0.55))


def fe_plate(q, thick, grow=0.0, r=0.04):
    """The flange: a rounded plate thick down from u 0."""
    c0, c1, half, corner = FE_FLANGE
    d = np.abs(np.column_stack([q[:, 0], q[:, 1] - (c0 + c1) / 2])) - (half + grow - corner, (c1 - c0) / 2 + grow - corner)
    edge = np.hypot(*np.maximum(d, 0).T) + np.minimum(d.max(axis=1), 0) - corner
    return ca.smax(edge, np.abs(q[:, 2] + thick / 2) - thick / 2, r)


def fe_edge(grow=0.0):
    """The flange's outline."""
    c0, c1, half, r = FE_FLANGE
    return np.array([(sx * (half - r) + (r + grow) * math.cos(a), (c1 - r if sc > 0 else c0 + r) + (r + grow) * math.sin(a))
                     for k, (sx, sc) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in np.radians(np.linspace(90 * k, 90 * k + 90, 9))])


def fe_power_body(q):
    """The Power by Ford covers' stamping: a sharp-edged roof round the filler, let down and
    rounded over where the name is, a corner cut off each end over the exhausts."""
    x, c, u = q.T
    t = np.clip((x + 2.9) / 1.5, 0, 1)
    t = t * t * (3 - 2 * t)
    top = FE_POWER["top"]
    roof = (c - 2.6) * 0.07 + (u - top)
    k = 0.3 + 0.75 * t
    solid = ca.smax(fe_side(q, 0, -1, -0.08, -1.52, top), roof, k)
    # The valley's side stands up past the adjusters, then rolls over to the roof.
    a = math.radians(50)
    over = (c - 3.8 + 0.3 * t) * math.sin(a) + (u - top) * math.cos(a)
    solid = ca.smax(ca.smax(solid, over, 0.3 + 0.3 * t), fe_side(q, 0, 1, 4.56, 4.32, top), 0.35)
    solid = ca.smax(solid, np.maximum(fe_side(q, -1, 0, 9.85, 8.8, top), fe_side(q, 1, 0, 9.85, 8.8, top)), 0.55)
    solid = ca.smax(ca.smax(solid, fe_side(q, -0.49, -0.87, 4.61, 1.65, top), 0.4), fe_side(q, 0.72, -0.69, 6.7, 4.05, top), 0.22)
    return fe_bites(solid, q, (0.6, 0.52, 0.55), 0.22)


class Draped:
    """The top of a cover given as a field, to lay things on: points by x and c, h off it."""

    def __init__(self, solid, high):
        self.solid, self.high = solid, high

    def foot(self, xc):
        xc = np.atleast_2d(xc)
        lo, hi = np.full(len(xc), 0.8), np.full(len(xc), self.high)
        for _ in range(24):
            mid = (lo + hi) / 2
            inside = self.solid(np.column_stack([xc, mid])) < 0
            lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
        p = np.column_stack([xc, lo])
        return p, ca._slope(self.solid, p)

    def at(self, xc, h):
        p, n = self.foot(xc)
        return p + n * np.reshape(h, (-1, 1))

    def sheet(self, shape, h, xs=(), step=0.2):
        """A flat shape laid on it at height h, cut at each x in xs and every step across."""
        import mapbox_earcut
        from shapely.geometry import box
        x0, c0, x1, c1 = shape.bounds
        cuts = [x0 - 1, *[x for x in xs if x0 < x < x1], x1 + 1]
        out = []
        for a, b in zip(cuts, cuts[1:]):
            for k in range(math.floor(c0 / step), math.ceil(c1 / step)):
                piece = shape.intersection(box(a, k * step, b, (k + 1) * step))
                for poly in getattr(piece, "geoms", [piece]):
                    if poly.geom_type != "Polygon" or poly.area < 1e-6:
                        continue
                    rings = [np.array(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
                    flat = np.vstack(rings)
                    idx = mapbox_earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                    p, n = self.foot(flat)
                    out.append(em.orient(p + n * h, n, idx.tolist()))
        return em.merge(out)


def fe_fin(top, c, x0, x1, square):
    """A fin along x laid on a cover: it runs out into the face at each end that is not square."""
    foot, tip = FE_CJ_FIN
    rise, nose = FE_CJ["rise"], 0.42
    ways = [(a, math.sqrt(max(1 - (1 - a / nose) ** 2, 0.0))) for a in (0.0, 0.03, 0.09, 0.18, 0.3, 0.42)]
    line = [(x0 + (0.0 if square[0] else a), 1.0 if square[0] else h) for a, h in (ways[:1] if square[0] else ways)]
    line += [(x1 - (0.0 if square[1] else a), 1.0 if square[1] else h) for a, h in (ways[:1] if square[1] else ways[::-1])]
    across = [(-foot, 0.0), (-tip - 0.012, 1.0), (-tip, 1.0), (tip, 1.0), (tip + 0.012, 1.0), (foot, 0.0)]
    down = [-0.03, -0.014, 0.0, 0.0, -0.014, -0.03]
    rows = []
    for x, h in line:
        p, _ = top.foot([(x, c + a) for a, _ in across])
        n = top.foot([(x, c)])[1][0]
        rows.append(p + n * np.array([[(rise * h if up else 0.0) + d * (1.0 if not up else h)] for (_, up), d in zip(across, down)]))
    p = np.array(rows).reshape(-1, 3)
    m = len(across)
    tris = [t for i in range(len(rows) - 1) for k in range(m - 1) for t in ([i * m + k, i * m + m + k, i * m + m + k + 1], [i * m + k, i * m + m + k + 1, i * m + k + 1])]
    for i, end in ((0, square[0]), (len(rows) - 1, square[1])):
        if end:
            tris += [[i * m + v for v in (q if i else q[::-1])] for q in ([0, 5, 4], [0, 4, 1], [1, 4, 3], [1, 3, 2])]
    tris = np.array(tris)
    if np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])[:, 2].sum() < 0:
        tris = tris[:, ::-1]
    return creased(p, tris, 35.0)


def fe_finned():
    """The Cobra Jet's finned cover in its own frame: {part: mesh}, then its cap's place and way up."""
    from shapely import affinity
    from shapely.geometry import Point, Polygon, box
    ft = FE_CJ["flange"]
    rim, lean, r = FE_CJ_BOSS
    a = math.radians(lean)
    way = np.array([0.0, math.sin(a), math.cos(a)])

    def solid(q):
        cover = ca.smax(ca.smin(fe_cj_body(q), fe_plate(q, ft), 0.22), -ft - q[:, 2], 0.03)
        return ca.smin(cover, ca.post(q, np.array(rim) - 1.3 * way, way, r, 1.3, 0.05), 0.07)
    c0, c1, half, _ = FE_FLANGE
    bright = [ca.skin(solid, (-half - 0.15, c0 - 0.15, -ft - 0.1), (half + 0.15, c1 + 0.15, 4.2), 0.07, FE_CJ["triangles"])]
    top = Draped(fe_cj_body, 4.5)
    first, last, p0, p1 = FE_CJ_PAD
    for k, (c, x0, x1, gap) in enumerate(FE_CJ_FINS):
        cuts = [gap] if gap else []
        if first <= k <= last:
            cuts.append((p0, p1))
        if k < 2:       # the valley's bolt
            cuts.append((-0.62, 0.62) if k == 0 else (-0.4, 0.4))
        ends = [x0, *[v for cut in sorted(cuts) for v in cut], x1]
        for i in range(0, len(ends), 2):
            bright.append(fe_fin(top, c, ends[i], ends[i + 1], (i > 0, i + 2 < len(ends))))
    lo, hi = FE_CJ_FINS[last + 1][0] + FE_CJ_FIN[1], FE_CJ_FINS[first - 1][0] - FE_CJ_FIN[1]
    pad = box(p0, lo, p1, hi)
    bright.append(top.sheet(pad, FE_CJ["rise"] - 0.004))
    for x, s in ((p0, -1), (p1, 1)):
        cs = np.linspace(lo, hi, 7)
        feet, n = top.foot([(x, c) for c in cs])
        wall = np.vstack([feet - n * 0.03, feet + n * (FE_CJ["rise"] - 0.004)])
        bright.append(em.orient(wall, [(s, 0, 0)] * 14, [t for k in range(6) for t in ([k, k + 1, k + 8], [k, k + 8, k + 7])]))
    # The floors of the grooves, left as they were cast.
    floors = Polygon([(x0 + 0.12, c) for c, x0, _, _ in FE_CJ_FINS] + [(x1 - 0.12, c) for c, _, x1, _ in FE_CJ_FINS[::-1]])
    floors = floors.difference(Point(0.0, 4.48).buffer(0.68)).difference(box(p0, lo, p1, hi))
    floors = floors.difference(affinity.scale(Point(rim[0], 3.0).buffer(1.16), 1.0, 0.97))
    out = {"finned": em.merge(bright), "groove": top.sheet(floors, 0.012, (-8.75, -8.6, -8.4, 7.0, 8.0, 8.4, 8.6, 8.75), 0.16)}
    return out, np.array(rim) - 0.02 * way, way


def fe_power():
    """The chrome Power by Ford cover in its own frame, as fe_finned() is."""
    from shapely import affinity
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    ft = FE_POWER["flange"]
    c0, c1, half, _ = FE_FLANGE
    flat = Rail((0, 0, 0), (0, 1, 0), (0, 0, 1))
    chrome = [ca.skin(lambda q: ca.smin(fe_power_body(q), q[:, 2], 0.2), (-half, c0, -0.1), (half, c1, 3.8), 0.07, FE_POWER["triangles"],
                      keep=lambda p: p[:, 2] > 0.004)]
    rows = [[(x, c, u) for x, c in fe_edge(grow)] for u, grow in ((-ft, 0.0), (-0.03, 0.0), (0.0, -0.03))]
    chrome += [skin(rows), placed(flat, Polygon(fe_edge(-0.03)), 0.0), placed(flat, Polygon(fe_edge()), -ft, -1.0)]
    top = Draped(fe_power_body, 4.5)
    mid, wide, foot, deep = FE_POWER_NAME
    # The name is the small-block's, but the line under it runs on where that one has its bracket.
    *name, left, right = power_name()
    name.append(unary_union([left, right, box(-1.45, 2.54, 0.95, 2.81)]).simplify(0.003))
    for shape in name:
        shape = affinity.affine_transform(shape, [wide, 0, 0, -deep, mid - 1.61 * wide, foot + 2.81 * deep])
        loops = []
        for k, ring in enumerate((shape.exterior, *shape.interiors)):
            q = np.array(ring.coords)[:-1]
            if (k == 0) != ring.is_ccw:
                q = q[::-1]
            q = np.vstack([a + (b - a) * np.arange(n)[:, None] / n for a, b in zip(q, np.roll(q, -1, axis=0)) for n in [max(1, math.ceil(abs(b[1] - a[1]) / 0.3))]])
            ins = stepped_in(q, [inset for inset, _ in POWER_RISE])
            p = np.vstack([top.at(loop, h if i else -0.012) for i, (loop, (_, h)) in enumerate(zip(ins, POWER_RISE))])
            m = len(q)
            tris = np.array([t for i in range(len(POWER_RISE) - 1) for j in range(m) for t in ([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m], [i * m + j, (i + 1) * m + (j + 1) % m, (i + 1) * m + j])])
            size = np.linalg.norm(np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]]), axis=1)
            chrome.append(creased(p, tris[size > 1e-9], 60.0))
            loops.append(ins[-1][np.linalg.norm(ins[-1] - np.roll(ins[-1], 1, axis=0), axis=1) > 1e-7])
        chrome.append(top.sheet(Polygon(loops[0], loops[1:]), POWER_RISE[-1][1], step=0.3))
    # The bracket for the plug wires: a plate on the side under the name, its upper edge turned out with a gap in it.
    x0, x1, a, b, tall = FE_POWER_CLIP
    p, n = top.foot([((x0 + x1) / 2, a), ((x0 + x1) / 2, b)])
    up, along = em.unit(p[1] - p[0]), np.array([1.0, 0, 0])
    out_ = em.unit(np.cross(along, up))
    lift = max((top.foot([(x, c)])[0][0] - p[0]) @ out_ for x in (x0, x1) for c in np.linspace(a, b, 5))
    long_ = np.linalg.norm(p[1] - p[0])
    chrome.append(box_on((p[0] + p[1]) / 2 + out_ * (lift - 0.02), along, up, out_, (x1 - x0) / 2, long_ / 2, 0.055))
    for u, v, h in ((x0, x0 + 0.72, tall), (x0 + 0.72, x1 - 0.72, tall - 0.12), (x1 - 0.72, x1, tall)):
        chrome.append(box_on(np.array([(u + v) / 2, *p[1][1:]]) + out_ * (lift + 0.03), along, up, out_, (v - u) / 2, 0.018, h))
    for x, s in FE_POWER_TABS:
        edge = c1 if s > 0 else c0
        chrome.append(box_on(np.array([x, edge + s * 0.1, -ft]), along, np.array([0.0, 1, 0]), flat.u, 0.1, 0.12, 0.04))
    at, way = (v[0] for v in top.foot([FE_POWER_HOLE]))
    return {"power": em.merge(chrome)}, at - 0.03 * way, way


def fe_fixings(rail, g, ft):
    """What holds the FE's covers down, over a flange ft thick: the gasket and bolts."""
    edge = fe_edge(0.02)
    ring = np.array([[rail.at(x, c, u) for x, c in edge] for u in (0.0, g)])
    out_ = np.array([em.unit(rail.way(x / 10.5 if abs(x) > 9.2 else 0.0, (c - 2.3) / 2.7, 0.0)) for x, c in edge])
    out = {"gasket": between(ring[0], ring[1], out_)}
    for i, (x, c) in enumerate(fe.COVER_BOLTS):
        out[f"bolt_{i}"] = em.merge([lathe(rail.at(x, c, g + ft), rail.u, [(0, 0.27), (0.04, 0.27), (0.05, 0.25), (0.05, 0)], 18),
                                     hexagon(rail.at(x, c, g + ft + 0.05), rail.u, 0.44, 0.22)])
    return out


def fe_meshes():
    """The FE's gear, its finned covers and its Power by Ford ones: {stem: {name: mesh}}."""
    gear, one = {}, fe_gear()
    kinds = {"valve-covers-finned": (FE_CJ, *fe_finned()), "valve-covers-power": (FE_POWER, *fe_power())}
    covers = {stem: {} for stem in kinds}
    for s in (1, -1):
        o, across, up = fe.rail_frame(s)
        rail = Rail(fe.p3(fe.bank_x(s, 0.0), o), fe.v3(across), fe.v3(up))
        turn = np.stack([rail.x, rail.c, rail.u])
        for part, (p, n, i) in one.items():
            i = np.asarray(i, dtype=np.uint32)
            if np.linalg.det(turn) < 0:
                i = i.reshape(-1, 3)[:, ::-1].ravel()
            gear[f"cylinder_head_{s}_rocker_{part}"] = (p @ turn + rail.o, n @ turn, i)
        rail.x = -s * rail.x
        turn = np.stack([rail.x, rail.c, rail.u])
        for stem, (spec, parts, at, way) in kinds.items():
            g, ft = spec["gasket"], spec["flange"]
            foot, put = rail.at(0, 0, g + ft), covers[stem]
            for part, (p, n, i) in parts.items():
                put[f"valve_cover_{part}_{s}"] = (np.asarray(p) @ turn + foot, np.asarray(n) @ turn, i)
            for part, mesh in fe_fixings(rail, g, ft).items():
                put[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
            put.update((filler_cap if s < 0 else breather)(at @ turn + foot, way @ turn))
    return {"valve-gear": gear, **covers}


# The Studebaker V8. In its heads' own frame, make_stude.py's: x along the bank from its middle, a in
# across the deck, h up off it.
STUDE_SHAFT = (5.0, 4.73, 0.41)         # a, h, radius
STUDE_STANDS = (-6.75, -2.25, 2.25, 6.75)
STUDE_STAND = (3.5, 5.42, 0.5)          # its foot and its top, half along the shaft
STUDE_POSTS = ((4.22, 0.31), (5.57, 0.4))       # round its screw and round the head bolt: a, radius
STUDE_SEAT = (3.32, 3.15)               # a spring's
STUDE_LEAN = (0.0, 0.115, 0.9934)
STUDE_STEM = 1.98                       # from there to the stem's tip
STUDE_HUB = (0.575, 0.415)              # a rocker's, round the shaft: radius, half along
STUDE_ADJUSTER = 0.98                   # across from the shaft; the valve's end is 1.5 times that
# The arm side on, across from the shaft (+ toward the pushrod) and up from it.
STUDE_ARM = [(0.0, 0.57), (-0.4, 0.66), (-0.8, 0.8), (-1.15, 0.83), (-1.45, 0.76), (-1.64, 0.6), (-1.68, 0.47), (-1.5, 0.4), (-1.3, 0.42),
             (-1.08, 0.47), (-0.8, 0.36), (-0.5, 0.05), (0.0, -0.2), (0.7, 0.0), (0.7, 0.4)]
STUDE_PADS = [(-3.5, 4.95), (3.5, 4.95)]        # the machined flats over the intake ports
STUDE_STUD = 7.04                       # how high the cover's studs reach
STUDE_TRIANGLES = {"floor": 6000, "stand": 520, "rocker": 520}


def stude_floor(q):
    """The top of a head inside its cover: the springs' ledge, a flat down the middle, the trough the
    pushrods come up in, the bolts' bosses and the flats at the rail's height, the walls round it."""
    x, a, h = q.T
    a0, a1, half, deep = stude.POCKET
    foot, top = stude.RAIL_H - deep + 0.01, stude.RAIL_H - 0.008
    solid = -ca.box(q, (-half + 0.08, a0 + 0.08, 2.76), (half - 0.08, a1 - 0.08, 9), 0.28)
    ledge = ca.box(q, (-half, a0 - 1, 1), (half, 4.1, STUDE_SEAT[1]), 0.1)
    # The oil's ways down at the ends of the ledge.
    for side in (1, -1):
        ledge = ca.smax(ledge, -ca.box(q, np.minimum((side * 8.55, 2.7, 2.76), (side * 9.6, 3.5, 5)), np.maximum((side * 8.55, 2.7, 2.76), (side * 9.6, 3.5, 5)), 0.2), 0.1)
    solid = ca.smin(solid, ledge, 0.12)
    solid = ca.smin(solid, ca.box(q, (-half - 1, 3.92, 1), (half + 1, 5.0, 3.4), 0.08), 0.15)
    solid = ca.smin(solid, np.maximum(0.72 * (a - 5.0) + 0.69 * (h - 3.3), h - 3.4), 0.2)       # down into the trough
    for bx, ba in [b for b in stude.HEAD_BOLTS_IN if b[1] < 5] + STUDE_PADS + [(v, p[0]) for v in STUDE_STANDS for p in STUDE_POSTS]:
        r = 0.95 if (bx, ba) in STUDE_PADS else 0.32 if ba == STUDE_POSTS[0][0] else 0.42
        solid = ca.smin(solid, ca.post(q, (bx, ba, 1), (0, 0, 1), r, STUDE_STAND[0] - 1, 0.02, 0.05), 0.12)
        if ba == STUDE_POSTS[1][0]:     # a web ties it to the rail
            solid = ca.smin(solid, ca.box(q, (bx - 0.1, ba, 1), (bx + 0.1, a1 + 0.5, STUDE_STAND[0]), 0.03), 0.15)
    # The springs' own seats, let in where the flat runs over them.
    lean = np.array(STUDE_LEAN)
    for v in stude.VALVE_X:
        solid = ca.smax(solid, -ca.post(q, np.array([v, *STUDE_SEAT]) + 0.0 * lean, lean, 0.74, 3, 0.04), 0.05)
    return ca.smax(solid, ca.box(q, (-half + 0.015, a0 + 0.015, foot), (half - 0.015, a1 - 0.015, top), 0.3), 0.01)


def stude_stand(q):
    """A stand about its middle on the shaft, in the head's own a and h."""
    x, a, h = q.T
    sa, sh, _ = STUDE_SHAFT
    foot, top, half = STUDE_STAND
    solid = ca.post(q, (-half, sa, sh), (1, 0, 0), 0.6, 2 * half, 0.04)
    for (pa, r), high in zip(STUDE_POSTS, (top, top + 0.03)):
        solid = ca.smin(solid, ca.post(q, (0, pa, foot), (0, 0, 1), r, high - foot, 0.03), 0.12)
    solid = ca.smin(solid, ca.box(q, (-0.2, STUDE_POSTS[0][0], foot), (0.2, STUDE_POSTS[1][0], top - 0.06), 0.05), 0.12)
    # The arch cored under it, and its feet flat.
    solid = ca.smax(solid, -ca.post(q, (-1, 4.86, foot - 0.02), (1, 0, 0), 0.24, 2, 0.02), 0.06)
    return ca.smax(solid, foot + 0.005 - h, 0.01)


def stude_rocker(q):
    """A rocker about its shaft's middle: x along it, across toward the pushrod, up."""
    x, c, u = q.T
    r, half = STUDE_HUB
    hub = ca.post(q, (-half, 0, 0), (1, 0, 0), r, 2 * half, 0.04)
    edge = ca.outline(c, u, STUDE_ARM)
    arm = np.minimum(ca.smax(edge, np.abs(x) - 0.1, 0.06), ca.smax(edge + 0.11, np.abs(x) - 0.19, 0.08))
    pad = ca.smax(ca.post(q, (0, -1.5 * STUDE_ADJUSTER, 0.39), (0, 0, 1), 0.27, 0.3, 0.12), edge - 0.02, 0.03)
    solid = ca.smin(ca.smin(hub, arm, 0.16), pad, 0.08)
    return ca.smin(solid, ca.post(q, (0, STUDE_ADJUSTER, -0.18), (0, 0, 1), 0.385, 0.83, 0.05), 0.2)


def stude_gear():
    """One head's gear in the head's frame, the same for both heads: {part: mesh}."""
    flat = Rail((0, 0, 0), (0, 1, 0), (0, 0, 1))
    springs, arms, steel, holes = [], [], [], []
    moved = lambda mesh, by: (mesh[0] + np.asarray(by, float), mesh[1], mesh[2])
    a0, a1, half, deep = stude.POCKET
    a, h, r = STUDE_SHAFT
    foot, top, _ = STUDE_STAND
    casting = [ca.skin(stude_floor, (-half - 0.1, a0 - 0.1, 2.3), (half + 0.1, a1 + 0.1, 3.7), 0.07, STUDE_TRIANGLES["floor"])]
    stand = ca.skin(stude_stand, (-0.7, 3.7, 3.4), (0.7, 6.15, 5.6), 0.06, STUDE_TRIANGLES["stand"])
    rocker = ca.skin(stude_rocker, (-0.6, -1.85, -0.75), (0.6, 1.5, 1.0), 0.05, STUDE_TRIANGLES["rocker"])
    end = stude.VALVE_X[-1] + STUDE_HUB[1]
    steel.append(rocker_shaft(flat, -end - 0.36, end + 0.36, a, h, r))
    washer = lambda at, way, wide, thick: lathe(at, way, [(0, 0), (0, wide), (thick, wide), (thick, 0)], 18)
    for x in STUDE_STANDS:
        casting.append(moved(stand, (x, 0, 0)))
        (sa, _), (ba, _) = STUDE_POSTS
        steel += [washer(flat.at(x, sa, top - 0.01), flat.u, 0.28, 0.06), hexagon(flat.at(x, sa, top + 0.05), flat.u, 0.5, 0.22)]
        if abs(x) > 5:      # the cover's stud
            steel.append(bar(flat.at(x, sa, top + 0.2), flat.u, 0.155, STUDE_STUD - top - 0.2, 12, 0.03))
        steel += [washer(flat.at(x, ba, top + 0.02), flat.u, 0.4, 0.06), hexagon(flat.at(x, ba, top + 0.08), flat.u, 0.62, 0.3)]
    for x, ba in stude.HEAD_BOLTS_IN:
        if ba < 5:
            steel += [washer(flat.at(x, ba, foot - 0.01), flat.u, 0.39, 0.07), hexagon(flat.at(x, ba, foot + 0.06), flat.u, 0.62, 0.3)]
    lean = np.array(STUDE_LEAN)
    for x, rod in zip(stude.VALVE_X, stude.PUSHROD_X):
        valve_stack(flat.at(x, *STUDE_SEAT), lean, springs, steel, 1.12, STUDE_STEM - 1.955, 0.75, (5, 13))
        arms.append(moved(rocker, (x, a, h)))
        # The adjuster up into its boss from below, its hex head cupped over the pushrod's end.
        c = a + STUDE_ADJUSTER
        steel += [hexagon(flat.at(x, c, h - 0.5), flat.u, 0.5625, 0.24), lathe(flat.at(x, c, h - 0.27), flat.u, [(0, 0.2), (0.12, 0.2)], 12),
                  lathe(flat.at(x, c, h + 0.64), flat.u, [(0, 0.2), (0.04, 0.2), (0.04, 0.09), (0.0, 0.09)], 14)]
        cup, low = flat.at(x, c, h - 0.45), flat.at(rod, stude.PUSHROD_A, 2.78)
        steel.append(bar(low, em.unit(cup - low), 0.155, float(np.linalg.norm(cup - low)), 12))
        holes.append(em.disc(low + 0.008 * flat.u, flat.u, 0.29, 18))
    # The springs that hold the rockers out against their stands, and the washers and pins at the ends.
    for i in (1, 3, 5):
        x0, x1 = stude.VALVE_X[i] + STUDE_HUB[1] + 0.02, stude.VALVE_X[i + 1] - STUDE_HUB[1] - 0.02
        for x in (x0, x1 - 0.05):
            steel.append(lathe(flat.at(x, a, h), flat.x, [(0, r - 0.01), (0, r + 0.13), (0.05, r + 0.13), (0.05, r - 0.01)], 20))
        springs.append(spring(flat.at(x0 + 0.05, a, h), flat.x, r + 0.06, 0.085, x1 - x0 - 0.1, 11.0, 4, 12))
    for turn in (1, -1):
        for k in range(3):
            wide = r + 0.13 + 0.03 * (k % 2)
            steel.append(lathe(flat.at(turn * (end + 0.02 + 0.06 * k), a, h), turn * flat.x, [(0, r - 0.01), (0, wide), (0.05, wide), (0.05, r - 0.01)], 20))
        steel.append(bar(flat.at(turn * (end + 0.25), a, h - r - 0.12), flat.u, 0.045, 2 * r + 0.2, 8))
        holes.append(em.disc(flat.at(turn * 8.95, 3.08, 2.772), flat.u, 0.2, 16))
    return {"casting": em.merge(casting), "springs": em.merge(springs), "arms": em.merge(arms), "steel": em.merge(steel), "holes": em.merge(holes)}


def stude_meshes():
    """The Studebaker's gear: {stem: {name: mesh}}."""
    one = stude_gear()
    return {"valve-gear": {f"cylinder_head_{s}_rocker_{part}": stude.placed(s, mesh) for s in (1, -1) for part, mesh in one.items()}}


ENGINES = {"sbc": sbc_meshes, "fe": fe_meshes, "studebaker": stude_meshes, "bbc-454": bbc_meshes, "sbf-302": lambda: sbf_meshes("302"), "sbf-351": lambda: sbf_meshes("351"),
           "hemi-426": hemi_meshes, "wedge-383": lambda: wedge_meshes("383"), "wedge-440": lambda: wedge_meshes("440"),
           "slant6": slant_meshes, "chevy-235": stove_meshes}


def finish_for(name):
    short = name[name.index("rocker"):] if name.startswith("cylinder_head") else name
    return next(m for prefix, m in FINISHES if short.startswith(prefix))


def to_game(meshes):
    """In engine units, as the engine scripts' main() puts them."""
    return [(n, p * 0.0254 / 0.22 + np.array([0.0, 0.0, -0.36]), nr, i, finish_for(n)) for n, (p, nr, i) in meshes.items()]


def write_design(tool, sc, meshes):
    """The meshes ({name: mesh in inches}) as the bodies of a new SolidCraft design."""
    with tempfile.TemporaryDirectory() as tmp:
        script, new = os.path.join(tmp, "empty.json"), os.path.join(tmp, os.path.basename(sc))
        with open(script, "w") as f:
            json.dump({"commands": [cmd("document.units", units="mm")]}, f)
        SolidCraft(tool).run(script, "--save", new)
        em.insert_meshes(SolidCraft(tool).run, new, meshes, tmp)
        shutil.copyfile(new, sc)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("engine", choices=sorted(ENGINES))
    ap.add_argument("--out", required=True, help="folder for the GLBs")
    ap.add_argument("--sc", default=os.path.join(ROOT, "resources", "engines"),
                    help="folder for the design files (default resources/engines); 'none' skips them")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    args = ap.parse_args()
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if args.sc != "none" and not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    for stem, meshes in ENGINES[args.engine]().items():
        path = os.path.join(args.out, f"{args.engine}-{stem}.glb")
        parts = to_game(meshes)
        write_glb(path, parts)
        print(f"{path}: {sum(len(i) for *_, i, _ in parts) // 3} triangles")
        if args.sc != "none":
            sc = os.path.join(args.sc, f"{args.engine}-{stem}.sc")
            write_design(tool, sc, meshes)
            print(sc)


if __name__ == "__main__":
    main()
