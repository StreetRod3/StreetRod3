#!/usr/bin/env python3
"""Draw what an engine's valve covers hide, and finned covers for it.

    python3 tools/valve_gear.py sbc --out DIR     # DIR/sbc-valve-gear.glb and both kinds of covers
    python3 tools/valve_gear.py bbc-454 --out DIR # the big-block's
    python3 tools/valve_gear.py sbf-302 --out DIR # the small-block Ford's, and sbf-351 on its tall deck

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
right, its covers on the Windsor's slant-ended outline: fins the whole length, or open COBRA
letters between short ones, as on the covers of the 1965 Shelby GT350.
"""
import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_meshes as em  # noqa: E402
import make_bbc as bbc  # noqa: E402
import make_sbc as sbc  # noqa: E402
import make_sbf as sbf  # noqa: E402
from make_flathead import STEEL  # noqa: E402
from make_vw import CORK, CRINKLE, POLISHED, bar, between, hexagon, lathe  # noqa: E402
from make_wheels import write_glb  # noqa: E402

SPRING_STEEL = {"name": "spring steel", "pbrMetallicRoughness": {
    "baseColorFactor": [0.2, 0.21, 0.23, 1], "metallicFactor": 0.7, "roughnessFactor": 0.4}}
ROCKER_STEEL = {"name": "rocker steel", "pbrMetallicRoughness": {
    "baseColorFactor": [0.5, 0.49, 0.47, 1], "metallicFactor": 0.8, "roughnessFactor": 0.36}}
BARE_IRON = {"name": "bare iron", "pbrMetallicRoughness": {
    "baseColorFactor": [0.3, 0.28, 0.26, 1], "metallicFactor": 0.5, "roughnessFactor": 0.6}}
FINISHES = [("rocker_casting", BARE_IRON), ("rocker_springs", SPRING_STEEL), ("rocker_arms", ROCKER_STEEL), ("rocker_holes", sbc.BLACK),
            ("rocker", STEEL), ("valve_cover_recess", CRINKLE), ("valve_cover_finned", POLISHED),
            ("valve_cover_gasket", CORK), ("valve_cover_breather", sbc.BLACK), ("valve_cover_filler_neck", sbc.CHROME),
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


def valve_stack(seat, lean, springs, steel, wide=1.0, extra=0.0):
    """A valve's spring on its seat, the stem up through its retainer and keepers, the seal
    under it. The small-block's, or wide times that across and extra taller."""
    springs.append(spring(seat + lean * 0.04, lean, 0.545 * wide, 0.17 * wide, 1.66 + extra, 5.2))
    steel.append(lathe(seat, lean, [(0, 0.63 * wide), (0.05, 0.63 * wide), (0.05, 0.3)], 24))
    steel.append(bar(seat, lean, 0.17, 1.955 + extra, 14, 0.02))
    steel.append(lathe(seat + lean * 0.05, lean, [(0, 0.33), (0.62, 0.33), (0.72, 0.2)], 16))
    steel.append(lathe(seat + lean * (1.42 + extra), lean, [(u, r * wide if r > 0.3 else r) for u, r in (
        (0, 0.4), (0.2, 0.44), (0.24, 0.625), (0.32, 0.625), (0.38, 0.59), (0.4, 0.42), (0.5, 0.36), (0.5, 0.27), (0.44, 0.17))], 24))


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
    face, rnd = spec["face"], spec["round"]

    def ring(u, grow=0.0, notch=0.0):
        h = u - ft
        return cover_ring(fh - spec["inset"] - de * h + grow, fc0 + spec["inset"] + d0 * h - grow,
                          fc1 - spec["inset"] - d1 * h + grow, 0.75 + 0.05 * h + min(grow, 0), bolts, notch)

    def flange_ring(grow=0.0):
        return cover_ring(fh + grow, fc0 - grow, fc1 + grow, 0.75, bolts, 0.0)

    rows = [(g, flange_ring()), (g + ft - 0.05, flange_ring()), (g + ft, flange_ring(-0.05)), (g + ft + 0.001, ring(ft, 0.12, 0.36)),
            (g + ft + 0.04, ring(ft, 0.05, 0.36)), (g + ft + 0.14, ring(ft + 0.14, 0.0, 0.35))]
    top = face - rnd
    for u in np.linspace(ft + 0.4, top, 7):
        # The bolts' bites run out going up the side.
        q = (u - ft) / 1.9
        rows.append((g + u, ring(u, 0.0, 0.35 * math.sqrt(max(1 - q * q, 0.0)))))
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
SBF_FLAT = (6.35, 3.5, 1.0)         # the oil filler's on the left cover, the breather's on the right
# The open-letter Cobra covers': the letters' height, width, stroke and gap, and how far out
# from the middle the fins beside them start.
COBRA = (1.2, 0.98, 0.24, 0.3)
COBRA_FINS = {-2: 3.35, -1: 3.35, 0: 3.35, 1: 3.35, 2: 3.35}


def cobra_shape():
    """COBRA in block letters as one shape in inches, its middle on 0, 0."""
    from shapely import affinity
    from shapely.geometry import LineString, box
    from shapely.ops import unary_union
    h, w, t, gap = COBRA

    def block(x0, y0, x1, y1, r=0.3):
        return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=6)

    def ring(x0, y0, x1, y1, r=0.3):
        return block(x0, y0, x1, y1, r).difference(block(x0 + t, y0 + t, x1 - t, y1 - t, max(r - t, 0.06)))

    def bowl(y0, y1, x1):
        # Square on the left, where it stands against the letter's back.
        outer = unary_union([block(0, y0, x1, y1, 0.26), box(0, y0, x1 / 2, y1)])
        return outer.difference(unary_union([block(t, y0 + t * 0.9, x1 - t, y1 - t * 0.9, 0.08), box(t, y0 + t * 0.9, x1 / 2, y1 - t * 0.9)]))

    o = ring(0, 0, w, h)
    c = o.difference(box(w - t - 0.02, h * 0.36, w + 1, h * 0.64))
    b = unary_union([bowl(0, h * 0.5 + t * 0.45, w), bowl(h * 0.5 - t * 0.45, h, w * 0.95)])
    leg = LineString([(w * 0.42, h * 0.5), (w - t * 0.62, -0.2)]).buffer(t * 0.55, cap_style=2).intersection(box(0, 0, w + 0.1, h * 0.5))
    r = unary_union([bowl(h * 0.42, h, w), box(0, 0, t, h), leg])
    a = LineString([(t * 0.35, -0.3), (w / 2, h * 1.02), (w - t * 0.35, -0.3)]).buffer(t * 0.52, cap_style=2, join_style=2).intersection(box(-0.2, 0, w + 0.2, h))
    a = unary_union([a, box(w * 0.22, h * 0.2, w * 0.78, h * 0.2 + t * 0.85)])
    word = unary_union([affinity.translate(g, k * (w + gap)) for k, g in enumerate((c, o, b, r, a))])
    return affinity.translate(word, -(5 * w + 4 * gap) / 2, -h / 2).simplify(0.004)


def sbf_cover(rail, name=0):
    """One of the Ford's finned covers: {part: mesh}. With name, 1 or -1 for which way along x
    it reads, COBRA stands between short fins."""
    from shapely.geometry import LineString, Polygon
    spec = SBF_FINNED
    g, ft, face, rnd = spec["gasket"], spec["flange"], spec["face"], spec["round"]
    lifts = np.array([lift for lift, _ in sbf.COVER_SECTIONS]) * (face - ft - rnd) / sbf.COVER_SECTIONS[-1][0]
    shapes = np.array([sec for _, sec in sbf.COVER_SECTIONS])
    curve = [np.polyfit(lifts, shapes[:, k], 3) for k in range(shapes.shape[1])]

    def section(u, inside=0.0):
        co, ci, tip, big, kx, small = (np.polyval(c, u - ft) for c in curve)
        return sbf.cover_outline((co + inside, ci - inside, tip - inside, big - inside, kx, small - inside))

    def flange(grow=0.0):
        co, ci, tip, big, kx, small = sbf.COVER_FLANGE
        return sbf.cover_outline((co - grow, ci + grow, tip + grow, big + grow, kx, small + grow), notched=False)

    def skin(rows):
        pts = np.array([[rail.at(x, c, g + u) for x, c in ring] for u, ring in rows])
        m = pts.shape[1]
        tris = []
        for i in range(len(pts) - 1):
            for k in range(m):
                a, b = i * m + k, i * m + (k + 1) % m
                tris += [[a, b, b + m], [a, b + m, a + m]]
        p, tris = pts.reshape(-1, 3), np.array(tris)
        # The outlines run clockwise from above in x and c.
        q = p[tris]
        if np.einsum("ij,ij->i", q.mean(axis=1) - p.mean(axis=0), np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])).sum() < 0:
            tris = tris[:, ::-1]
        return creased(p, tris)

    top = face - rnd
    rows = [(ft - 0.02, section(ft, -0.14)), (ft + 0.04, section(ft, -0.05)), (ft + 0.14, section(ft + 0.14))]
    rows += [(u, section(u)) for u in np.linspace(ft + 0.4, top, 9)]
    rows += [(top + rnd * math.sin(t), section(top, rnd * (1 - math.cos(t)))) for t in (math.pi / 8, math.pi / 4, 3 * math.pi / 8, math.pi / 2)]
    bright = [skin([(0.0, flange()), (ft - 0.05, flange()), (ft, flange(-0.05))]), skin(rows)]
    bright.append(placed(rail, Polygon(flange(-0.05)).difference(Polygon(section(ft, 0.1))), g + ft))
    flat = Polygon(rows[-1][1])
    black = [placed(rail, flat, g + face), placed(rail, Polygon(flange()), g, -1.0)]
    room = flat.buffer(-0.14)
    bars = []
    for k, c in enumerate(SBF_FINS):
        run = room.intersection(LineString([(-20, c), (20, c)]))
        x0, _, x1, _ = run.bounds
        out = COBRA_FINS.get(k - len(SBF_FINS) // 2) if name else None
        bars += [(c, x0, x1)] if out is None else [(c, x0, -out), (c, out, x1)]
    bars = cut_round(bars, SBF_FLAT)
    fx, fc, fr = SBF_FLAT
    rise = spec["fin"] - face
    bright.append(lathe(rail.at(fx, fc, g + face - 0.05), rail.u, [(0, fr), (rise, fr), (rise + 0.05, fr - 0.06), (rise + 0.05, 0)], 36))
    if name:
        bright.append(raised(cobra_shape(), lambda x, y, u: rail.at(x * name, SBF_FINS[len(SBF_FINS) // 2] + y, g + u), rail.u, face - 0.02, spec["fin"] - 0.012))
    fin_bars(rail, bars, g, face, spec["fin"], black, bright)
    edge = flange(0.02)
    ring = np.array([[rail.at(x, c, u) for x, c in edge] for u in (0.0, g)])
    way = np.array([em.unit(rail.way(x / 10.1 if abs(x) > 8.4 else 0.0, (c - 2.6) / 2.7, 0.0)) for x, c in edge])
    out = {"finned": em.merge(bright), "recess": em.merge(black), "gasket": between(ring[0], ring[1], way)}
    for i, (x, c) in enumerate(sbf.COVER_BOLTS):
        out[f"bolt_{i}"] = em.merge([lathe(rail.at(x, c, g + ft), rail.u, [(0, 0.24), (0.04, 0.24), (0.05, 0.22), (0.05, 0)], 18),
                                     hexagon(rail.at(x, c, g + ft + 0.05), rail.u, 0.44, 0.22)])
    return out


def sbf_meshes(deck):
    """The Ford's gear, its finned covers and the Cobra ones on one of its decks:
    {stem: {name: mesh}}."""
    from shapely.geometry import Polygon, box
    sbf.DECK = sbf.DECKS[deck]
    gear, plain, cobra = {}, {}, {}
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
        for covers, reads in ((plain, 0), (cobra, -1)):
            for part, mesh in sbf_cover(rail, reads).items():
                covers[f"valve_bolt_{s}_{part[5:]}" if part.startswith("bolt_") else f"valve_cover_{part}_{s}"] = mesh
            covers.update(filler_cap(top, rail.u) if s < 0 else breather(top, rail.u))
    return {"valve-gear": gear, "valve-covers-finned": plain, "valve-covers-cobra": cobra}


ENGINES = {"sbc": sbc_meshes, "bbc-454": bbc_meshes, "sbf-302": lambda: sbf_meshes("302"), "sbf-351": lambda: sbf_meshes("351")}


def finish_for(name):
    short = name.split("_", 3)[-1] if name.startswith("cylinder_head") else name
    return next(m for prefix, m in FINISHES if short.startswith(prefix))


def to_game(meshes):
    """In engine units, as the engine scripts' main() puts them."""
    return [(n, p * 0.0254 / 0.22 + np.array([0.0, 0.0, -0.36]), nr, i, finish_for(n)) for n, (p, nr, i) in meshes.items()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("engine", choices=sorted(ENGINES))
    ap.add_argument("--out", required=True, help="folder for the GLBs")
    args = ap.parse_args()
    for stem, meshes in ENGINES[args.engine]().items():
        path = os.path.join(args.out, f"{args.engine}-{stem}.glb")
        parts = to_game(meshes)
        write_glb(path, parts)
        print(f"{path}: {sum(len(i) for *_, i, _ in parts) // 3} triangles")


if __name__ == "__main__":
    main()
