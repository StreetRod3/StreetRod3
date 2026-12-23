#!/usr/bin/env python3
"""Build a Volkswagen 1600 flat-four and export it as a game GLB.

    python3 tools/make_vw.py            # the bare engine

The Type 1 engine in its single-port 1600 form of 1968-70: 85.5 mm bore, 69 mm stroke, 137 mm
rods, bores 112 mm apart. The left bank sits nearer the flywheel (its rods run 3, 1, 4, 2 from
there). Reference: reference/parts/vw-1600/ (notes.md). The shapes are measured from a CAD
model of a big-bore engine; its bores are 127 mm apart, so everything along the crank that
follows the cylinders is closed up to Volkswagen's 112 here.

  case          magnesium, split down the middle: the crankcase, the gear case in front with
                the crank's nose and the oil pump's cover, the finned sump with the strainer's
                plate, the round flange the transaxle bolts to, the pads on top for the
                generator's stand, the oil cooler, the distributor and the fuel pump
  cylinders     four finned iron barrels, their fins cut flat where two stand side by side,
                the pistons in their bores, the long head studs
  heads         one finned aluminum head a side: the intake port on top in the middle, an
                exhaust port out of each end, the plugs on top, the rocker box
  covers        stamped steel, held on by a wire bail
  tubes         the pushrod tubes under the cylinders, a bellows at each end

Every part is a mesh of its own, drawn from numbers in this script; to change the engine,
change the numbers and run it again.

The numbers are in millimeters: +X toward the flywheel, +Y to the car's left, +Z up, the crank
on the X axis. The other engines have their flywheels at +X too, so this one has the same
frame although it sits the other way round in its car. The GLB is in the frame of the other
engine models (engine_assembly.gd): engine units of 0.22 m, the crank on its X axis at Z -0.36.

Writes assets/parts/engine-vw-1600.glb, and resources/engines/engine-vw-1600.sc, the same
meshes as a SolidCraft design.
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
from make_235 import fillet_path, tube3  # noqa: E402
from make_flathead import BLACK, CAST_ALUMINUM, CAST_IRON, MACHINED, PORCELAIN, STEEL  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import engine_meshes as em  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEM = "engine-vw-1600"

BORE = 85.5
STROKE = 69.0
ROD = 137.0
PITCH = 112.0           # between the bores of a bank
OFFSET = 37.0           # how far the left bank sits toward the flywheel of the right
BANK_X = {1: 40.0, -1: 40.0 - OFFSET}       # each bank's middle, +1 the left
TDC = {(1, 1): True, (1, -1): False, (-1, 1): True, (-1, -1): False}    # 3 and 1 out, 4 and 2 in

# Out from the crank along Y.
CASE_Y = 101.0          # the case's side, where the cylinders stand
DECK_Y = 200.0          # the top of the cylinders
HEAD_FIN_Y = (202.0, 232.0)
HEAD_Y = 262.0          # the rocker box's plate
FLOOR_Y = 268.0         # its floor
BOX_Y = 304.0           # its rim, under the cover
COVER_Y = 342.0

# The case.
CASE_X = (-90.0, 150.0)
GEAR_X = (-150.0, -88.0)
NOSE_X = -183.0
SUMP_X = (-86.0, 126.0)
SUMP_Y = 121.0
SUMP_Z = (-174.0, -106.0)
SUMP_FINS_Z = (-122.0, -134.0, -146.0, -158.0)
FLANGE_X = (154.0, 168.0)
FLANGE_R = 165.0
FLANGE_SIDE = 146.0     # the flange is cut off flat at the sides
TOP_Z = 94.0
SEAM_BOSS_X = (-76.0, -8.0, 70.0)

BARREL_R = 49.5
FIN_R = 66.0
FIN_SIDE = PITCH / 2 - 1.0
FINS = 15
STUD_X = 42.0
STUD_Z = 48.0

HEAD_HALF = 121.0       # half a head along the engine
# One cam works both banks, so the tubes line up; and the heads are one part turned round, so
# they are spaced evenly about the middle between the banks.
TUBE_X = tuple(40.0 - OFFSET / 2 + d for d in (-69.5, -31.5, 31.5, 69.5))
TUBE_CASE_Z = -93.0
TUBE_HEAD_Z = -74.0
EXHAUST = (239.0, -5.0)     # y, z of the port out of each end of a head
EXHAUST_STUDS = ((225.0, 25.0), (253.0, -35.0))
VALVE_X = (-75.0, -37.0, 37.0, 75.0)    # out from the bank's middle: exhaust, intake, intake, exhaust
VALVE_Z = -12.0
PUSHROD_Z = -74.0
INTAKE = (281.0, 47.0)      # y, z of the middle of the port's flange
INTAKE_LEAN = math.radians(22.0)        # its face tips outward
INTAKE_STUD_X = 37.5


def mat(name, color, metal, rough):
    return {"name": name, "pbrMetallicRoughness": {
        "baseColorFactor": [*color, 1], "metallicFactor": metal, "roughnessFactor": rough}}


CASE = mat("case", (0.47, 0.47, 0.44), 0.55, 0.62)          # magnesium, duller than the heads
BARREL = mat("barrel", (0.16, 0.16, 0.165), 0.5, 0.6)
TUBE = mat("pushrod_tube", (0.42, 0.42, 0.41), 0.7, 0.45)
COVER = mat("cover", (0.025, 0.025, 0.027), 0.2, 0.32)
FINISHES = [
    ("engine_block_hole", BLACK), ("engine_block_stud", STEEL), ("engine_block_bolt", STEEL),
    ("engine_block_cylinder_top", MACHINED), ("engine_block_cylinder", BARREL), ("engine_block", CASE),
    ("cylinder_bores", MACHINED), ("piston", CAST_ALUMINUM), ("cylinder_head_hole", BLACK),
    ("cylinder_head_stud", STEEL), ("cylinder_head_rockers", STEEL), ("cylinder_head_tube", TUBE), ("cylinder_head", CAST_ALUMINUM),
    ("valve_cover_bail", STEEL), ("valve_cover", COVER), ("spark_plug_base", STEEL), ("spark_plug_tip", STEEL),
    ("spark_plug", PORCELAIN), ("oil_pump", CASE), ("oil_strainer_bolt", STEEL), ("oil_strainer", STEEL),
    ("crank_snout", STEEL), ("flywheel", CAST_IRON),
]
X, Y, Z = np.eye(3)


# Meshes: (positions, normals, indices) in millimeters.

def rounded(corners, seg=5):
    """A closed outline with rounded corners from (a, b, radius) corners, counterclockwise:
    its points (a, b) and the outward normal at each. Corners may turn either way."""
    pts = [np.array(c[:2], float) for c in corners]
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        return rounded(corners[::-1], seg)
    p, n = [], []
    for i, (a, b, r) in enumerate(corners):
        c = pts[i]
        d1, d2 = em.unit(c - pts[i - 1]), em.unit(pts[(i + 1) % len(pts)] - c)
        n1 = np.array([d1[1], -d1[0]])
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1 @ d2)
        sign = 1.0 if turn > 0 else -1.0
        start = c - d1 * r * math.tan(abs(turn) / 2)
        mid = start - sign * r * n1
        steps = seg if r > 0 else 1
        for k in range(steps + 1):
            t = turn * k / steps
            m = np.array([n1[0] * math.cos(t) - n1[1] * math.sin(t), n1[0] * math.sin(t) + n1[1] * math.cos(t)])
            p.append(mid + sign * r * m)
            n.append(m)
    return np.array(p), np.array(n)


def rect(a0, a1, b0, b1, r, seg=5):
    return rounded([(a0, b0, r), (a1, b0, r), (a1, b1, r), (a0, b1, r)], seg)


def circle(r, n=32, side=None, flats=1):
    """A round outline; with `side`, cut off flat at a = +-side, the flats in `flats` pieces."""
    if side is None or side >= r:
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        m = np.c_[np.cos(t), np.sin(t)]
        return r * m, m
    t0 = math.acos(side / r)
    p, m = [], []
    for base in (t0, math.pi + t0):
        for t in np.linspace(base, base + math.pi - 2 * t0, n // 2):
            p.append((r * math.cos(t), r * math.sin(t)))
            m.append((math.cos(t), math.sin(t)))
        flat = (-1.0, 0.0) if base == t0 else (1.0, 0.0)
        a, b = p[-1]
        p += [(a, b * (1 - 2 * k / flats)) for k in range(flats + 1)]
        m += [flat] * (flats + 1)
    return np.array(p), np.array(m)


def slab(outline, origin, u, v, h0, h1, e0=0.0, e1=0.0, seg=3, caps=(True, True)):
    """An outline in (u, v) extruded along u x v from h0 to h1, its edges rounded by e0 and e1."""
    pts, nrm = outline
    o, u, v = np.asarray(origin, float), np.asarray(u, float), np.asarray(v, float)
    w = np.cross(u, v)
    out3 = nrm[:, :1] * u + nrm[:, 1:] * v
    base = o + pts[:, :1] * u + pts[:, 1:] * v
    rows = []
    for h, e, d in ((h0, e0, -1.0), (h1, e1, 1.0)):
        part = []
        if e > 0:
            for k in range(seg + 1):
                t = math.pi / 2 * k / seg
                part.append((base + out3 * (e * math.sin(t) - e) + w * (h - d * e + d * e * math.cos(t)),
                             out3 * math.sin(t) + w * d * math.cos(t)))
        else:
            part.append((base + w * h, out3))
        rows += part if d < 0 else part[::-1]
    m = len(pts)
    p, n = np.vstack([r[0] for r in rows]), np.vstack([r[1] for r in rows])
    tris = []
    for r in range(len(rows) - 1):
        for k in range(m):
            a, b = r * m + k, r * m + (k + 1) % m
            tris += [[a, b, b + m], [a, b + m, a + m]]
    pieces = [em.orient(p, n, tris)]
    for on, row, d in ((caps[0], rows[0], -1.0), (caps[1], rows[-1], 1.0)):
        if on:
            c = row[0].mean(axis=0)
            pieces.append(em.orient(np.vstack([c, row[0]]), np.tile(w * d, (m + 1, 1)),
                                    [[0, 1 + k, 1 + (k + 1) % m] for k in range(m)]))
    return em.merge(pieces)


def lathe(base, axis, profile, n=32, smooth=False):
    """A profile of (along, radius) points turned about the axis; its outside is on the left
    going along it with the radius up, so a body's profile runs from its base to its tip."""
    a = em.unit(axis)
    e1, e2 = em.frame(a)
    base = np.asarray(base, float)
    seg = []
    for (h0, r0), (h1, r1) in zip(profile, profile[1:]):
        d = np.array([h1 - h0, r1 - r0], float)
        seg.append(np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9))
    ts = [2 * math.pi * k / n for k in range(n)]
    rad = np.array([math.cos(t) * e1 + math.sin(t) * e2 for t in ts])
    pieces = []
    for i, ((h0, r0), (h1, r1)) in enumerate(zip(profile, profile[1:])):
        n0 = n1 = seg[i]
        if smooth:
            n0 = em.unit(seg[i] + seg[i - 1]) if i else n0
            n1 = em.unit(seg[i] + seg[i + 1]) if i + 1 < len(seg) else n1
        p = np.vstack([base + a * h0 + rad * r0, base + a * h1 + rad * r1])
        nr = np.vstack([a * n0[0] + rad * n0[1], a * n1[0] + rad * n1[1]])
        tris = []
        for k in range(n):
            k2 = (k + 1) % n
            tris += [[k, k2, n + k2], [k, n + k2, n + k]]
        pieces.append(em.orient(p, nr, tris))
    return em.merge(pieces)


def bar(base, axis, r, length, n=16, edge=0.0):
    """A round bar capped at both ends, its far edge rounded or chamfered by `edge`."""
    top = [(length - edge, r), (length - edge * 0.3, r - edge * 0.3), (length, r - edge)] if edge else [(length, r)]
    return lathe(base, axis, [(0, 0), (0, r)] + top + [(length, 0)], n)


def hexagon(base, axis, flats, length):
    """A hex head or nut standing on base."""
    e1, e2 = em.frame(axis)
    r = flats / math.sqrt(3)
    c = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k)), 0.0) for k in range(6)]
    if np.cross(e1, e2) @ em.unit(axis) < 0:
        e2 = -e2
    return slab(rounded(c), base, e1, e2, 0.0, length)


def nut(base, axis, flats=13.0, length=7.0, stud=5.0):
    """A nut on its stud's end."""
    return em.merge([hexagon(base, axis, flats, length),
                     bar(np.asarray(base, float) + em.unit(axis) * length, axis, flats * 0.29, stud, 10)])


def boxed(x0, x1, y0, y1, z0, z1, r=3.0, e=2.0):
    """An upright box, its corners rounded by r and its top and bottom edges by e."""
    return slab(rect(x0, x1, y0, y1, max(r, e), 3), (0, 0, 0), X, Y, z0, z1, e, e, 2)


# The case.

def case_section(outline, x0, x1, e0=3.0, e1=3.0):
    return slab(rounded([(y, z, max(r, e0, e1)) for y, z, r in outline]), (0, 0, 0), Y, Z, x0, x1, e0, e1)


def mirrored(half):
    """A whole outline from its left half, listed from the top down."""
    return half + [(-y, z, r) for y, z, r in half[::-1]]


def flange():
    """The transaxle's flange: a dished round plate, flat at the sides."""
    x0, x1 = FLANGE_X
    rim = [slab(circle(FLANGE_R, 64, FLANGE_SIDE, 10), (0, 0, 0), Y, Z, x0, x1, 3.0, 0.0, caps=(True, False))]
    # Its back: the machined rim, the dish, the hub round the main seal.
    outer, _ = circle(FLANGE_R, 64, FLANGE_SIDE, 10)
    inner = outer / np.linalg.norm(outer, axis=1)[:, None] * 138.0
    m = len(outer)
    p = np.vstack([np.c_[np.full(m, x1), q] for q in (outer, inner)])
    tris = []
    for k in range(m):
        k2 = (k + 1) % m
        tris += [[k, k2, m + k2], [k, m + k2, m + k]]
    rim.append(em.orient(p, np.tile(X, (2 * m, 1)), tris))
    x = 156.0
    dish = em.merge([em.tube_wall((x - 1, 0, 0), X, 138.0, x1 - x + 1, 64, inward=True),
                     em.annulus((x, 0, 0), X, 60.0, 138.5, 64)])
    hub = lathe((x - 1, 0, 0), X, [(0, 62), (9, 60), (9, 44), (-6, 42)], 48)
    ribs = []
    for deg in range(0, 360, 36):
        t = math.radians(deg + 18)
        d = np.array([0.0, math.cos(t), math.sin(t)])
        ribs.append(slab(rect(58, 137, -4, 4, 2, 2), (0, 0, 0), d, np.cross(X, d), x - 1, x + 6, 0, 2, 2,
                         caps=(False, True)))
    return em.merge(rim + [dish, hub] + ribs)


def gusset(points, u, v, at, thick):
    """A web: a flat outline in (u, v) at `at`, `thick` through."""
    return slab(rounded([(a, b, max(r, 1.5)) for a, b, r in points], 3), at, u, v, -thick / 2, thick / 2, 1.5, 1.5, 2)


def case():
    body = [
        case_section(mirrored([(40, TOP_Z, 10), (CASE_Y, 68, 10), (CASE_Y, -78, 6), (CASE_Y + 4, -80, 2),
                               (CASE_Y + 4, -106, 5), (70, -122, 10)]), *CASE_X),
        case_section(mirrored([(56, TOP_Z - 4, 14), (92, 70, 12), (96, 20, 20), (86, -58, 22), (74, -128, 20)]), *GEAR_X),
        # The gear case's face round the crank, and below it round the oil pump.
        case_section(mirrored([(30, 62, 16), (66, 30, 18), (66, -40, 18), (48, -150, 14)]), GEAR_X[0] - 8, GEAR_X[0] + 5),
        # The seam's flange over the top and down the front, its bolts' bosses.
        boxed(GEAR_X[0], CASE_X[1], -10, 10, TOP_Z - 6, TOP_Z + 8, 2, 3),
        slab(rounded(mirrored([(9, 72, 3), (9, -146, 3)])), (0, 0, 0), Y, Z, GEAR_X[0] - 14, GEAR_X[0], 3, 0),
        flange(),
    ]
    bolts = []
    for x in SEAM_BOSS_X:
        body.append(lathe((x, -23, TOP_Z + 1), Y, [(0, 0), (0, 8), (3, 10.5), (43, 10.5), (46, 8), (46, 0)], 20))
        bolts += [nut((x, 23, TOP_Z + 1), Y), hexagon((x, -23, TOP_Z + 1), -Y, 13, 6)]
    # The nose round the pulley's hub.
    body.append(lathe((GEAR_X[0], 0, 0), -X, [(0, 52), (10, 42), (NOSE_X * -1 - 158, 39), (30, 38.5), (33, 35.5),
                                              (33, 27), (26, 26)], 40))
    # Webs from the flange down to the case: over the seam, and out to the upper bolts.
    body.append(gusset([(118, TOP_Z - 4, 2), (155, TOP_Z - 4, 0), (155, 158, 0), (150, 158, 3)], X, Z, (0, 0, 0), 15))
    for s in (1, -1):
        body.append(bar((132, s * 99, 110), X, 11, 24, 18, 2))
        body.append(gusset([(100, 58, 2), (155, 58, 0), (155, 132, 0), (146, 128, 6)], X, Z, (0, s * 90, 0), 11))
        body.append(gusset([(112, -110, 2), (155, -110, 0), (155, -30, 0), (150, -30, 3)], X, Z, (0, s * 112, 0), 11))
        bolts.append(hexagon((132, s * 99, 110), -X, 17, 9))
    # Ribs across the crankcase's shoulders, between the pads.
    for x in (-28.0, 92.0, 126.0):
        for s in (1, -1):
            if s > 0 and x == -28.0:
                continue
            body.append(gusset([(34, TOP_Z - 12, 2), (100, 56, 2), (100, 72, 3), (34, TOP_Z + 4, 2)] if s > 0 else
                               [(-34, TOP_Z - 12, 2), (-100, 56, 2), (-100, 72, 3), (-34, TOP_Z + 4, 2)],
                               Y, Z, (x, 0, 0), 7))
    return body, bolts


def sump():
    z0, z1 = SUMP_Z
    x0, x1 = SUMP_X
    body = [slab(rounded(mirrored([(SUMP_Y, z1, 5), (SUMP_Y, z0 + 4, 4), (SUMP_Y - 8, z0, 3)])), (0, 0, 0), Y, Z, x0, x1, 4, 4),
            boxed(GEAR_X[0], SUMP_X[0] + 4, -46, 46, z0 + 14, -104, 10, 4),
            boxed(x1 - 4, FLANGE_X[0], -60, 60, z0 + 20, -96, 8, 4)]
    for s in (1, -1):
        for z in SUMP_FINS_Z:
            tip = [(s * (SUMP_Y - 1), z + 4, 0), (s * (SUMP_Y - 1), z - 4, 0), (s * (SUMP_Y + 11), z - 1, 1), (s * (SUMP_Y + 11), z + 1, 1)]
            body.append(slab(rounded(tip, 2), (0, 0, 0), Y, Z, x0 + 2, x1 - 2))
    # Fins along the bottom either side of the strainer's plate, and the seam.
    for y in (72, 86, 100, -72, -86, -100):
        body.append(boxed(x0 + 8, x1 - 8, y - 2, y + 2, z0 - 7, z0 + 1, 1.5, 1.2))
    body.append(boxed(x0, x1, -8, 8, z0 - 5, z0 + 2, 2, 2))
    mid = (18.0, 0.0)
    body.append(bar((*mid, z0 + 1), -Z, 58, 7, 40, 2))
    plate = [lathe((*mid, z0 - 6), -Z, [(0, 0), (0, 51), (2.5, 51), (3, 38), (7, 33), (7, 0)], 40)]
    bolts = [hexagon((*mid, z0 - 13), -Z, 19, 8)]
    for k in range(6):
        t = math.radians(60 * k + 30)
        at = (mid[0] + 44 * math.cos(t), mid[1] + 44 * math.sin(t), z0 - 8.5)
        bolts.append(hexagon(at, -Z, 10, 5))
        bolts.append(lathe(np.array(at) - Z * 5, -Z, [(0, 5), (3, 4), (5, 0)], 10, True))
    return body, plate, bolts


def pads():
    """The pads on top, with what bolts to them off: (castings, dark openings, studs)."""
    body, holes, studs = [], [], []
    # The generator's stand, on the right in front.
    x0, x1, y0, y1, top = -140.0, -64.0, -98.0, -20.0, 97.0
    body.append(boxed(x0, x1, y0, y1, 50, top, 9, 1.5))
    holes.append(em.rounded_rect(((x0 + x1) / 2, (y0 + y1) / 2, top + 0.1), Z, X, 25, 26, 10))
    for x in (x0 + 9, x1 - 9):
        for y in (y0 + 9, y1 - 9):
            studs.append(bar((x, y, top), Z, 4, 20, 10, 1))
    # The oil cooler, on the left over number 3.
    x0, x1, y0, y1, top = -6.0, 58.0, 47.0, 118.0, 93.0
    body.append(boxed(x0, x1, y0, y1, 70, top, 7, 1.5))
    body.append(gusset([(100, 56, 0), (116, 84, 2), (90, 84, 2)], Y, Z, ((x0 + x1) / 2, 0, 0), 50))
    for x in (x0 + 15, x1 - 15):
        holes.append(em.disc((x, y1 - 30, top + 0.1), Z, 7.5, 16))
        studs.append(bar((x, y1 - 10, top), Z, 4, 14, 10, 1))
    # The distributor's boss and the fuel pump's pad, on the left in front.
    body.append(lathe((-126, 70, 40), Z, [(0, 24), (46, 21), (50, 19), (50, 14.5)], 28))
    holes.append(em.disc((-126, 70, 89), Z, 14.6, 28))
    body.append(slab(rounded([(-158, 14, 12), (-94, 14, 12), (-104, 50, 10), (-148, 50, 10)]), (0, 0, 0), X, Y, 60, 100, 0, 1.5))
    holes.append(em.disc((-126, 28, 100.1), Z, 9, 20))
    for x in (-147, -105):
        studs.append(bar((x, 24, 100), Z, 4, 16, 10, 1))
    return body, holes, studs


def oil_pump():
    """The oil pump's cover, low on the front."""
    x = GEAR_X[0] - 8
    cover = slab(rect(-38, 38, -38, 38, 12), (0, 0, -110), -Y, Z, -1, 7, 0, 2)
    cover = (cover[0] + X * x, cover[1], cover[2])
    nuts = [nut((x - 7, s * 27, -110 + t * 27), -X, 13, 6, 4) for s in (1, -1) for t in (1, -1)]
    return cover, nuts


def crank_ends():
    """The crank's snout in the nose, and the flywheel on the other end."""
    snout = lathe((NOSE_X + 30, 0, 0), -X, [(0, 0), (0, 26), (22, 26), (22, 20), (40, 20), (41, 18), (41, 8), (32, 8), (32, 0)], 32)
    x0 = FLANGE_X[0] + 14
    wheel = lathe((x0, 0, 0), X, [(0, 0), (0, 30), (4, 30), (4, 131), (24, 131), (24, 118), (12, 112), (12, 58), (17, 52),
                                  (17, 24), (9, 24), (9, 0)], 64)
    teeth = 130
    p, n = [], []
    for k in range(teeth):
        for frac, r in ((0.0, 133.0), (0.25, 137.5), (0.5, 137.5), (0.75, 133.0)):
            t = 2 * math.pi * (k + frac) / teeth
            p.append((r * math.cos(t), r * math.sin(t)))
            n.append((math.cos(t), math.sin(t)))
    ring = slab((np.array(p), np.array(n)), (0, 0, 0), Y, Z, x0 + 1, x0 + 11)
    end = lathe((FLANGE_X[0] - 8, 0, 0), X, [(0, 0), (0, 41.5), (20, 41.5), (20, 14), (10, 14), (10, 0)], 40)
    return em.merge([snout, end]), em.merge([wheel, ring])


# The cylinders, on bank s (+1 left), i -1 toward the pulley and +1 toward the flywheel.

def bore_x(s, i):
    return BANK_X[s] + i * PITCH / 2


def cylinder(s, i):
    c = np.array([bore_x(s, i), 0.0, 0.0])
    out = Y * s
    v = np.cross(out, X)        # so the outline's (x, v) extrudes outward
    wall = lathe(c + out * CASE_Y, out, [(-1, 53), (3, 53), (3, BARREL_R), (DECK_Y - CASE_Y, BARREL_R)], 40)
    fins = []
    first, last = CASE_Y + 7.0, DECK_Y - 4.0
    for k in range(FINS):
        h = first + (last - first) * k / (FINS - 1)
        r = FIN_R - (6.0, 3.0, 1.0)[k] if k < 3 else FIN_R
        fins.append(slab(circle(r, 40, FIN_SIDE), c, X, v, h - 1.1, h + 1.1))
    top = em.annulus(c + out * DECK_Y, out, BORE / 2, BARREL_R, 40)
    return em.merge([wall] + fins), top


def pistons():
    walls, crowns = [], []
    for (s, i), at_top in TDC.items():
        deck = np.array([bore_x(s, i), s * DECK_Y, 0.0]) / 25.4
        depth = em.piston_depth(0 if at_top else 180, STROKE / 25.4, ROD / 25.4, 0.05)
        wall, crown = em.bore_and_piston(deck, Y * s, BORE / 25.4, depth, STROKE / 25.4 + 0.9)
        walls.append((wall[0] * 25.4, *wall[1:]))
        crowns.append((crown[0] * 25.4, *crown[1:]))
    return em.merge(walls), em.merge(crowns)


def studs(s):
    out = Y * s
    return em.merge([bar((bore_x(s, i) + a * STUD_X, s * (CASE_Y - 2), b * STUD_Z), out, 4.5, HEAD_Y - CASE_Y + 6, 10)
                     for i in (-1, 1) for a in (-1, 1) for b in (-1, 1)])


# A head, bank s: x along the engine from the bank's middle, y out, z up.

class Bank:
    def __init__(self, s):
        self.s = s
        self.o = np.array([BANK_X[s], 0.0, 0.0])

    def at(self, x, y, z):
        return self.o + np.array([x, self.s * y, z], float)

    def way(self, x, y, z):
        return np.array([x, self.s * y, z], float)

    def across(self, outline, y0, y1, e0=0.0, e1=0.0, seg=3):
        """An outline in (x, z) extruded out along y."""
        pts, nrm = outline
        if self.s > 0:      # X x Z is -Y, so the left bank's is drawn in (-x, z)
            flip = np.array([-1.0, 1.0])
            return slab((pts[::-1] * flip, nrm[::-1] * flip), self.o, -X, Z, y0, y1, e0, e1, seg)
        return slab(outline, self.o, X, Z, y0, y1, e0, e1, seg)


def box_outline(grow=0.0):
    """The rocker box's outline, narrower at the top."""
    h, g = HEAD_HALF, grow
    return rounded([(-h + 2 - g, -44, 34), (-h + 26 - g * 0.8, 16 + g, 24), (h - 26 + g * 0.8, 16 + g, 24), (h - 2 + g, -44, 34),
                    (h - 16 + g * 0.6, -96 - g, 24), (-h + 16 - g * 0.6, -96 - g, 24)], 6)


def between(p0, p1, normals):
    """A strip between two outlines of as many points, with the normals given."""
    m = len(p0)
    tris = []
    for k in range(m):
        k2 = (k + 1) % m
        tris += [[k, k2, m + k2], [k, m + k2, m + k]]
    return em.orient(np.vstack([p0, p1]), np.vstack([normals, normals]), tris)


def rocker_box(b):
    """The rocker box, open under its cover: its wall, its rim, its floor."""
    (pts, nrm), (inn, _) = box_outline(), box_outline(-7)

    def lift(q, y):
        return np.array([b.at(a, y, z) for a, z in q])

    n = np.array([b.way(a, 0, z) for a, z in nrm])
    floor = lift(inn, FLOOR_Y)
    m = len(inn)
    return em.merge([
        between(lift(pts, HEAD_Y), lift(pts, BOX_Y), n), between(floor, lift(inn, BOX_Y), -n),
        between(lift(pts, BOX_Y), lift(inn, BOX_Y), np.tile(b.way(0, 1, 0), (m, 1))),
        em.orient(np.vstack([floor.mean(axis=0), floor]), np.tile(b.way(0, 1, 0), (m + 1, 1)),
                  [[0, 1 + k, 1 + (k + 1) % m] for k in range(m)])])


def rockers(b):
    """What the cover hides: the rocker shaft on its two posts, a rocker over each valve and
    its spring, the pushrods' ends, the head nuts: (steel, dark)."""
    out, sy, sz = b.way(0, 1, 0), 298.0, -44.0
    steel = [bar(b.at(-100, sy, sz), X, 8.5, 200, 16, 1.5)]
    for x in (-56, 56):
        steel.append(slab(rect(-9, 9, -13, 13, 4), b.at(x, FLOOR_Y, sz), X, np.cross(out, X), 0, 36, 0, 3))
        steel.append(nut(b.at(x, FLOOR_Y + 36, sz), out, 15, 8, 5))
    for x in VALVE_X:
        spring = [(0, 15)] + [(q * 2.2, 15 if q % 2 else 12.5) for q in range(1, 9)] + [(19, 15), (22, 13), (22, 5), (27, 5), (27, 0)]
        steel.append(lathe(b.at(x, FLOOR_Y, VALVE_Z), out, spring, 16))
        steel.append(bar(b.at(x, FLOOR_Y, PUSHROD_Z), out, 4.5, 32, 10, 1))
        steel.append(bar(b.at(x - 11, sy, sz), X, 13, 22, 18, 1.5))
        # The arm, thick at the shaft, over the valve above and the pushrod below.
        arm = rounded([(VALVE_Z + 8, 296, 3), (sz + 14, 312, 6), (sz - 12, 311, 6), (PUSHROD_Z - 7, 300, 3), (PUSHROD_Z - 7, 292, 3),
                       (sz, 288, 4), (VALVE_Z + 8, 288, 3)], 3)
        steel.append(slab((arm[0], arm[1]), b.at(x, 0, 0), Z, out, -7, 7, 1.5, 1.5, 2))
        steel.append(nut(b.at(x, 304, PUSHROD_Z), out, 10, 5, 4))
    for x in (-92, -20, 20, 92):
        steel.append(nut(b.at(x, FLOOR_Y, -78), out, 15, 9, 5))
    return em.merge(steel)


def intake_frame(b):
    """The intake port's flange: its middle, its normal, and the direction out across it."""
    n = b.way(0, math.sin(INTAKE_LEAN), math.cos(INTAKE_LEAN))
    return b.at(0, *INTAKE), n, b.way(0, math.cos(INTAKE_LEAN), -math.sin(INTAKE_LEAN))


def head(s):
    b = Bank(s)
    h = HEAD_HALF
    body, holes, hard = [], [], []
    y0, y1 = HEAD_FIN_Y
    body.append(b.across(rect(-h + 12, h - 12, -50, 52, 30), DECK_Y + 0.5, y1 + 4))
    for k in range(7):
        y = y0 + 1.2 + (y1 - y0 - 3) * k / 6
        body.append(b.across(rect(-h, h, -68, 70, 34), y - 1.1, y + 1.1))
    # The ports' part, between the fins and the rocker box, its fins upright on top.
    body.append(b.across(rounded([(-h + 6, -72, 10), (h - 6, -72, 10), (h - 6, 24, 14), (h - 30, 44, 12), (-h + 30, 44, 12),
                                  (-h + 6, 24, 14)]), y1, HEAD_Y))
    for x in (-88, -76, -28, 28, 76, 88):
        web = slab(rounded([(y1, 30, 0), (HEAD_Y, 30, 0), (HEAD_Y, 56, 2), (y1, 66, 2)], 2), b.at(x, 0, 0), b.way(0, 1, 0), Z, -1.4, 1.4)
        body.append(web)
    # The plate the tin sits on, and the rocker box.
    body.append(b.across(rounded([(-h - 4, -92, 8), (h + 4, -92, 8), (h + 4, 34, 10), (h - 10, 56, 10), (-h + 10, 56, 10),
                                  (-h - 4, 34, 10)]), HEAD_Y - 3, HEAD_Y + 1))
    body.append(rocker_box(b))
    # The exhaust ports out of the ends.
    ey, ez = EXHAUST
    for e in (1, -1):
        out = X * e
        body.append(lathe(b.at(e * (h - 40), ey, ez), out, [(0, 30), (32, 25), (40, 25)], 28))
        ears = [((y - ey), (z - ez)) for y, z in EXHAUST_STUDS]
        u = b.way(0, 1, 0) if np.cross(b.way(0, 1, 0), Z) @ out > 0 else -b.way(0, 1, 0)
        flip = u @ b.way(0, 1, 0)
        plate = [(24, 8), (8, 24), (-8, 25)]
        a, c = np.array(ears[0]), np.array(ears[1])
        side = np.array([-(c - a)[1], (c - a)[0]]) / np.linalg.norm(c - a)
        tip = em.unit(a - c)
        pts = [a + tip * 10 + side * 8, a + tip * 10 - side * 8, -side * 28 + tip * 6, -side * 28 - tip * 6,
               c - tip * 10 - side * 8, c - tip * 10 + side * 8, side * 28 - tip * 6, side * 28 + tip * 6]
        body.append(slab(rounded([(p[0] * flip, p[1], 6) for p in pts], 4), b.at(e * (h + 5), ey, ez), u, Z, -9, 0, 0, 1))
        holes.append(em.disc(b.at(e * (h + 5.1), ey, ez), out, 17, 24))
        for y, z in EXHAUST_STUDS:
            hard.append(bar(b.at(e * (h + 4), y, z), out, 4, 24, 10, 1))
    # The intake port on top.
    c, n, across = intake_frame(b)
    u = X if np.cross(X, across) @ n > 0 else -X
    boss = rounded([(-50, -8, 8), (-30, -24, 10), (30, -24, 10), (50, -8, 8), (50, 8, 8), (30, 24, 10), (-30, 24, 10), (-50, 8, 8)], 4)
    body.append(slab(boss, c, u, across, -46, 0, 0, 1.2, 2, caps=(False, True)))
    holes.append(em.disc(c + n * 0.1, n, 16, 24))
    for e in (1, -1):
        hard.append(bar(c + X * e * INTAKE_STUD_X, n, 4, 22, 10, 1))
        # The upper head nuts beside it, on the plate.
    for x in (-h + 23, h - 23):
        hard.append(nut(b.at(x, HEAD_Y + 1, 40), b.way(0, 1, 0), 15, 9, 6))
    # The plugs, on top over the fins.
    base, ceramic, tip = [], [], []
    a = em.unit(b.way(0, 0.42, 0.9))
    for i in (1, -1):
        foot = b.at(i * (PITCH / 2 + 2), 243, 38)
        body.append(bar(foot - a * 14, a, 15, 18, 20, 2))
        base.append(hexagon(foot + a * 4, a, 20.8, 10))
        ceramic.append(lathe(foot + a * 14, a, [(0, 8), (6, 6.5), (32, 5.5), (33, 0)], 16))
        tip.append(bar(foot + a * 46, a, 3, 8, 10, 1))
    tubes = []
    for x in TUBE_X:
        p0 = np.array([x, s * (CASE_Y + 3), TUBE_CASE_Z])
        p1 = np.array([x, s * (HEAD_Y - 2), TUBE_HEAD_Z])
        length = np.linalg.norm(p1 - p0)
        rings = [(k * 2.2 + (0.0 if j == 0 else 1.1), 11.6 if j == 0 else 13.6) for k in range(8) for j in range(2)]
        profile = [(0, 13.6)] + rings[1:] + [(19, 11), (length - 19, 11)] + [(length - q, r) for q, r in rings[:0:-1]] + [(length, 13.6)]
        tubes.append(lathe(p0, p1 - p0, profile, 20))
    return {"cylinder_head": em.merge(body), "cylinder_head_hole": em.merge(holes), "cylinder_head_stud": em.merge(hard),
            "cylinder_head_tube": em.merge(tubes), "spark_plug_base": em.merge(base), "spark_plug": em.merge(ceramic),
            "spark_plug_tip": em.merge(tip), "cylinder_head_rockers": rockers(b)}


def cover(s):
    """The stamped cover: a lip, the pan, a raised panel across it, and the bail."""
    b = Bank(s)
    pts, nrm = box_outline()
    shell = [b.across(box_outline(5), BOX_Y - 1, BOX_Y + 4, 1, 2, 2),
             b.across(box_outline(-3), BOX_Y + 3, COVER_Y, 0, 15, 5),
             b.across(rounded([(-84, -64, 14), (84, -64, 14), (76, -14, 14), (-76, -14, 14)], 5), COVER_Y - 2, COVER_Y + 3, 0, 2.5, 3)]
    # The bail: hooked into the rocker box's ends, out round the cover and along its middle.
    z = -39.0
    path = [b.at(e * x, y, z + dz) for e, x, y, dz in (
        (-1, HEAD_HALF - 4, 284, 8), (-1, HEAD_HALF + 7, 284, 8), (-1, HEAD_HALF + 7, COVER_Y - 6, 2), (-1, 96, COVER_Y + 5.5, 0),
        (-1, 20, COVER_Y + 5.5, 0), (-1, 12, COVER_Y + 5.5, -8), (1, 12, COVER_Y + 5.5, -8), (1, 20, COVER_Y + 5.5, 0),
        (1, 96, COVER_Y + 5.5, 0), (1, HEAD_HALF + 7, COVER_Y - 6, 2), (1, HEAD_HALF + 7, 284, 8), (1, HEAD_HALF - 4, 284, 8))]
    return em.merge(shell), tube3(fillet_path(path, 9, 5), 2.6, 8)


# Building.

def build():
    """{name: mesh} in millimeters."""
    out = {}
    body, bolts = case()
    sump_body, strainer, sump_bolts = sump()
    pad_body, pad_holes, pad_studs = pads()
    pump, pump_nuts = oil_pump()
    out["engine_block"] = em.merge(body)
    out["engine_block_sump"] = em.merge(sump_body)
    out["engine_block_pads"] = em.merge(pad_body)
    out["engine_block_hole"] = em.merge(pad_holes)
    out["engine_block_stud"] = em.merge(pad_studs)
    out["engine_block_bolt"] = em.merge(bolts)
    out["oil_pump_cover"] = pump
    out["engine_block_bolt_pump"] = em.merge(pump_nuts)
    out["oil_strainer_plate"] = em.merge(strainer)
    out["oil_strainer_bolts"] = em.merge(sump_bolts)
    out["crank_snout"], out["flywheel"] = crank_ends()
    out["cylinder_bores"], out["piston"] = pistons()
    for s, side in ((1, "left"), (-1, "right")):
        out[f"engine_block_stud_{side}"] = studs(s)
        for i, end in ((1, "back"), (-1, "front")):
            barrel, top = cylinder(s, i)
            out[f"engine_block_cylinder_{side}_{end}"] = barrel
            out[f"engine_block_cylinder_top_{side}_{end}"] = top
        for name, mesh in head(s).items():
            out[f"{name}_{side}"] = mesh
        out[f"valve_cover_{side}"], out[f"valve_cover_bail_{side}"] = cover(s)
    return out


def finish_for(name):
    for prefix, material in FINISHES:
        if name.startswith(prefix):
            return material
    sys.exit(f"no finish for {name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc); 'none' skips it")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    args = ap.parse_args()
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", STEM + ".glb"))
    meshes = build()
    parts = [(name, p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36]), n, i, finish_for(name))
             for name, (p, n, i) in meshes.items()]
    write_glb(glb, parts)
    allp = np.concatenate([p for p, *_ in meshes.values()])
    print(f"{glb}: {len(parts)} bodies, {sum(len(i) for *_, i, _ in parts) // 3} triangles, "
          f"{np.round(allp.min(axis=0)).tolist()} to {np.round(allp.max(axis=0)).tolist()} mm")
    if args.sc != "none":
        sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", STEM + ".sc"))
        tool = shutil.which(args.solidcraft) or args.solidcraft
        if not os.path.exists(tool):
            sys.exit(f"no SolidCraft command line at {args.solidcraft}")
        with tempfile.TemporaryDirectory() as tmp:
            script = os.path.join(tmp, "empty.json")
            with open(script, "w") as f:
                json.dump({"commands": [cmd("document.units", units="mm")]}, f)
            SolidCraft(tool).run(script, "--save", sc)
            em.insert_meshes(SolidCraft(tool).run, sc, {k: (p / 25.4, n, i) for k, (p, n, i) in meshes.items()}, tmp)
        print(os.path.relpath(sc, ROOT))


if __name__ == "__main__":
    main()
