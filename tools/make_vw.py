#!/usr/bin/env python3
"""Build a Volkswagen 1600 flat-four and export it as a game GLB.

    python3 tools/make_vw.py            # the engine in its stock dress
    python3 tools/make_vw.py --bare     # without the dress
    python3 tools/make_vw.py pancake    # with the Type 3's flat cooling (vw_pancake.py)
    python3 tools/make_vw.py kadrons    # the dual carburetors alone
    python3 tools/make_vw.py transaxle  # the gearbox and the swing axles alone
    python3 tools/make_vw.py transaxle-short  # the same with the axles 50 mm shorter a side
    python3 tools/make_vw.py PART       # a speed part alone: idas, covers, stinger, muffler,
                                        # distributor, bigbore88 or bigbore94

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
  cooling       the fan shroud and its fan on the generator's shaft, the oil cooler standing
                inside, the tin over the cylinders
  front         the generator on its stand with the oil filler, the crank and generator pulleys
                and their belt, the distributor, coil and wires, the fuel pump
  intake        the single-port manifold with its heat riser, the Solex, a round air cleaner
  exhaust       the muffler with its two tailpipes, the heat exchangers, the heater hoses
  transaxle     the swing-axle gearbox of 1961-68: the one-piece ribbed case with the clutch's
                housing, the gear carrier, the gearshift housing with the front mount, the final
                drive covers, the axle tubes in their boots out to the wheel bearings, the
                starter, the clutch's release bearing and cable, the strap it hangs in. Drawn
                after the parts book in reference/parts/vw-1600/notes.md

The speed parts bolt on in place of the stock ones:

  idas          manifolds for two Weber 48 IDAs (weber.py), each joining its two barrels at the head's
                one port, the bar across that works them
  covers        cast covers bolted to the rocker posts: polished fins, rim and sides, black
                between the fins
  stinger       a four-into-one header, the front ports' tubes crossing over behind the engine,
  muffler       with a megaphone or a muffler on its collector
  flat-stinger  the same two for the flat cooling, whose housing is where those tubes cross
  flat-muffler  (vw_pancake.py)
  distributor   centrifugal advance only: no vacuum can, the condenser on its side
  bigbore       four barrels and pistons of 88 mm (1,679 cc) or 94 mm (1,915 cc)

Every part is a mesh of its own, drawn from numbers in this script; to change the engine,
change the numbers and run it again.

The numbers are in millimeters: +X toward the flywheel, +Y to the car's left, +Z up, the crank
on the X axis. The other engines have their flywheels at +X too, so this one has the same
frame although it sits the other way round in its car. The GLB is in the frame of the other
engine models (engine_assembly.gd): engine units of 0.22 m, the crank on its X axis at Z -0.36.

Writes assets/parts/STEM.glb, and resources/engines/STEM.sc, the same meshes as a SolidCraft
design; STEM is engine-vw-1600 for the engine, and as in STEMS for the rest. The GLB of a part
in LIGHT has fewer triangles than its design (syrena_light.py, which needs Blender); --full
writes that one with all of them too.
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
from make_flathead import BLACK, CAST_ALUMINUM, CAST_IRON, MACHINED, PORCELAIN, RUBBER, SATIN_ALUMINUM, STEEL  # noqa: E402
from make_sbc import CHROME, HEADER  # noqa: E402
from make_slant6 import ELEMENT  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import engine_meshes as em  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEMS = {"engine": "engine-vw-1600", "pancake": "engine-vw-1600-pancake", "kadrons": "vw-1600-intake-kadron", "transaxle": "vw-transaxle", "transaxle-short": "vw-transaxle-short",
         "idas": "vw-1600-intake-ida", "covers": "vw-1600-valve-covers-finned", "stinger": "vw-1600-header-stinger",
         "muffler": "vw-1600-header-muffler", "flat-stinger": "vw-1600-flat-header-stinger", "flat-muffler": "vw-1600-flat-header-muffler", "distributor": "vw-1600-distributor-009",
         "bigbore88": "vw-1600-big-bore-88", "bigbore94": "vw-1600-big-bore-94"}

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
CAP = mat("distributor_cap", (0.10, 0.045, 0.03), 0.0, 0.35)        # brown Bakelite
PIPE = mat("manifold_paint", (0.33, 0.35, 0.33), 0.35, 0.5)         # the manifold's grey-green primer
SOLEX = mat("solex", (0.52, 0.50, 0.44), 0.75, 0.42)                # its zinc, gone dull
BRASS = mat("brass", (0.72, 0.53, 0.24), 0.9, 0.3)
POLISHED = mat("polished_aluminum", (0.82, 0.82, 0.81), 0.9, 0.26)
CRINKLE = mat("cover_black", (0.018, 0.018, 0.019), 0.0, 0.55)      # the paint between the fins
CORK = mat("cork", (0.20, 0.11, 0.06), 0.0, 0.9)
RED_CAP = mat("distributor_cap_red", (0.33, 0.045, 0.03), 0.0, 0.35)
WIRE = mat("condenser_wire", (0.02, 0.16, 0.10), 0.0, 0.5)
WEBER = mat("weber", (0.42, 0.42, 0.41), 0.6, 0.5)
HOSE = mat("hose", (0.17, 0.165, 0.155), 0.1, 0.85)
FINISHES = [
    ("intake_manifold_bores", BLACK),
    ("engine_block_hole", BLACK), ("engine_block_stud", STEEL), ("engine_block_bolt", STEEL),
    ("engine_block_cylinder_top", MACHINED), ("engine_block_cylinder", BARREL), ("engine_block", CASE),
    ("cylinder_bores", MACHINED), ("piston", CAST_ALUMINUM), ("cylinder_head_hole", BLACK),
    ("cylinder_head_stud", STEEL), ("cylinder_head_rockers", STEEL), ("cylinder_head_tube", TUBE), ("cylinder_head", CAST_ALUMINUM),
    ("valve_cover_bail", STEEL), ("valve_cover_bolts", STEEL), ("valve_cover_gasket", CORK), ("valve_cover_recess", CRINKLE), ("valve_cover_finned", POLISHED), ("valve_cover", COVER), ("spark_plug_base", STEEL), ("spark_plug_tip", STEEL),
    ("spark_plug", PORCELAIN), ("oil_pump", CASE), ("oil_strainer_bolt", STEEL), ("oil_strainer", STEEL),
    ("crank_snout", STEEL), ("flywheel", CAST_IRON),
    ("fan_shroud_screws", STEEL), ("fan_shroud_bolts", STEEL), ("fan_shroud_cast", CAST_ALUMINUM), ("fan_shroud", COVER), ("cooling_fan", SATIN_ALUMINUM), ("cooling_tin_seals", RUBBER),
    ("cooling_tin_screws", STEEL), ("cooling_tin", COVER), ("oil_cooler", STEEL),
    ("generator_slots", BLACK), ("generator_bolts", STEEL), ("generator_strap", STEEL), ("generator_stand", CAST_ALUMINUM), ("generator", COVER),
    ("oil_filler_cap", COVER), ("oil_filler_box", COVER), ("pulley_bolts", STEEL), ("pulley", STEEL), ("belt", RUBBER),
    ("distributor_cap_red", RED_CAP), ("distributor_cap", CAP), ("distributor_wire", WIRE), ("distributor_condenser", STEEL), ("distributor", SATIN_ALUMINUM), ("coil_hardware", STEEL), ("coil_lead", RUBBER), ("coil", BLACK),
    ("plug_wire", RUBBER), ("fuel_pump_nuts", STEEL), ("fuel_pump", CAST_ALUMINUM), ("fuel_line", STEEL), ("fuel_hoses", RUBBER), ("fuel_tee", BRASS), ("linkage_bar", SATIN_ALUMINUM), ("linkage", STEEL),
    ("intake_manifold_nuts", STEEL), ("intake_manifold_cast", CAST_ALUMINUM), ("intake_manifold", PIPE),
    ("carburetor_hardware", STEEL), ("carburetor_gaskets", ELEMENT), ("carburetor_body", SOLEX), ("carburetor_solenoid", BRASS), ("carburetor_choke", BLACK), ("carburetor_butterfly", BRASS),
    ("carburetor_weber", WEBER), ("carburetor_screen", BLACK), ("carburetor", SOLEX), ("carb_throat", BLACK), ("velocity_stack", POLISHED), ("air_cleaner_element", ELEMENT), ("air_cleaner_clamp", STEEL), ("air_cleaner_lid", CHROME), ("air_cleaner", COVER),
    ("exhaust_bore", BLACK), ("exhaust_hardware", STEEL), ("exhaust_tailpipes", CHROME), ("exhaust_stinger", POLISHED), ("exhaust_caps", COVER), ("exhaust", HEADER), ("heater_hoses", HOSE),
    ("transaxle_case", CASE), ("transaxle_carrier", CASE), ("transaxle_nose", CASE), ("transaxle_cover_nuts", STEEL), ("transaxle_cover_hole", BLACK), ("transaxle_cover", CASE),
    ("transaxle_mount_rubber", RUBBER), ("transaxle_mount_plates", COVER), ("transaxle_cradle_rubber", RUBBER), ("transaxle_cradle_strap", COVER),
    ("transaxle_clutch_lever", CAST_IRON), ("transaxle_clutch_conduit", COVER), ("transaxle_starter_nose", CASE), ("transaxle_starter_flange", CAST_ALUMINUM),
    ("transaxle_starter_motor", COVER), ("transaxle_starter_cap", CAP), ("transaxle", STEEL),
    ("axle_retainer_nuts", STEEL), ("axle_retainer", CAST_IRON), ("axle_boot", RUBBER), ("axle_tube", COVER), ("axle_housing", CAST_IRON), ("axle_bearing_cap", CAST_IRON), ("axle", STEEL),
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
    body.append(lathe(DIST_FOOT - DIST_AXIS * 14, DIST_AXIS, [(0, 24), (46, 21), (50, 19), (50, 14.5)], 28))
    holes.append(em.disc(DIST_FOOT + DIST_AXIS * 35, DIST_AXIS, 14.6, 28))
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


def cylinder(s, i, bore=BORE, barrel=BARREL_R):
    c = np.array([bore_x(s, i), 0.0, 0.0])
    out = Y * s
    v = np.cross(out, X)        # so the outline's (x, v) extrudes outward
    wall = lathe(c + out * CASE_Y, out, [(-1, 53), (3, 53), (3, barrel), (DECK_Y - CASE_Y, barrel)], 40)
    fins = []
    first, last = CASE_Y + 7.0, DECK_Y - 4.0
    for k in range(FINS):
        h = first + (last - first) * k / (FINS - 1)
        r = FIN_R - (6.0, 3.0, 1.0)[k] if k < 3 else FIN_R
        fins.append(slab(circle(r, 40, FIN_SIDE), c, X, v, h - 1.1, h + 1.1))
    top = em.annulus(c + out * DECK_Y, out, bore / 2, barrel, 40)
    return em.merge([wall] + fins), top


def pistons(bore=BORE):
    walls, crowns = [], []
    for (s, i), at_top in TDC.items():
        deck = np.array([bore_x(s, i), s * DECK_Y, 0.0]) / 25.4
        depth = em.piston_depth(0 if at_top else 180, STROKE / 25.4, ROD / 25.4, 0.05)
        wall, crown = em.bore_and_piston(deck, Y * s, bore / 25.4, depth, STROKE / 25.4 + 0.9)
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


def plug_foot(b, i):
    """Where a plug screws into its head, and the way it points: up and out through the tin."""
    return b.at(i * (PITCH / 2 + 15), 243, 42), em.unit(b.way(0, 0.8, 0.6))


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
    for i in (1, -1):
        foot, a = plug_foot(b, i)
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


# The dress: what bolts on round the bare engine.

def path2(pts, r, n=5):
    """A flat polyline with its corners rounded."""
    return np.array(fillet_path([(a, b, 0.0) for a, b in pts], r, n))[:, :2]


def sheet(path, origin, u, v, h0, h1, t=1.6):
    """Sheet metal: a polyline in (u, v), t thick, run along u x v from h0 to h1."""
    o, u, v = np.asarray(origin, float), np.asarray(u, float), np.asarray(v, float)
    w = np.cross(u, v)
    q = np.asarray(path, float)
    d = np.diff(q, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    tan = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]])
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    nrm = np.c_[-tan[:, 1], tan[:, 0]]
    m = len(q)

    def lift(p2, h):
        return o + p2[:, :1] * u + p2[:, 1:] * v + w * h

    def ways(n2):
        return n2[:, :1] * u + n2[:, 1:] * v

    def strip(a, b, n):
        tris = [x for k in range(m - 1) for x in ([k, k + 1, m + k + 1], [k, m + k + 1, m + k])]
        return em.orient(np.vstack([a, b]), np.vstack([n, n]), tris)

    left, right = q + nrm * t / 2, q - nrm * t / 2
    out = [strip(lift(left, h0), lift(left, h1), ways(nrm)), strip(lift(right, h0), lift(right, h1), -ways(nrm))]
    for h, k in ((h0, -1.0), (h1, 1.0)):
        out.append(strip(lift(left, h), lift(right, h), np.tile(w * k, (m, 1))))
    for i, k in ((0, -1.0), (-1, 1.0)):
        c = np.vstack([lift(left[[i]], h0), lift(right[[i]], h0), lift(right[[i]], h1), lift(left[[i]], h1)])
        out.append(em.orient(c, np.tile(ways(tan[[i]]) * k, (4, 1)), [[0, 1, 2], [0, 2, 3]]))
    return em.merge(out)


def dense(path, step):
    """A 3D path in pieces no longer than `step`."""
    out = [np.asarray(path[0], float)]
    for a, b in zip(path, path[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * (j + 1) / k for j in range(k)]
    return out


def pipe(path, radius, sides=16, caps=True):
    """A round tube along a 3D path; radius is a number or one for each point."""
    path = [np.asarray(q, float) for q in path]
    rs = np.broadcast_to(np.asarray(radius, float), (len(path),))
    keep = [0] + [k for k in range(1, len(path)) if np.linalg.norm(path[k] - path[k - 1]) > 0.05]
    path, rs = [path[k] for k in keep], rs[keep]
    p, n, i = tube3(path, 1.0, sides)
    c = np.repeat(np.array(path), sides, axis=0)
    p = c + (p - c) * np.repeat(rs, sides)[:, None]
    # Lean the normals where the tube widens or narrows.
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    slope = np.gradient(rs, run) if len(path) > 2 else np.zeros(len(path))
    tans = np.gradient(np.array(path), run, axis=0) if len(path) > 2 else np.tile(path[1] - path[0], (2, 1))
    n = n - np.repeat(tans, sides, axis=0) * np.repeat(slope, sides)[:, None] * 0.9
    n /= np.linalg.norm(n, axis=1)[:, None]
    parts = [(p, n, i)]
    if caps:
        for a, b, r in ((path[0], path[1], rs[0]), (path[-1], path[-2], rs[-1])):
            parts.append(em.disc(a, a - b, r, sides))
    return em.merge(parts)


def hose(path, r, pitch=5.0, deep=2.2):
    """A corrugated hose."""
    pts = dense(path, pitch / 2)
    return pipe(pts, [r - (deep if k % 2 else 0.0) for k in range(len(pts))], 20, False)


def plate(circles, center, normal, along, thick, edge=0.8):
    """A flat flange: the outline round circles (a, b, r), a along `along`, `thick` along normal."""
    n = em.unit(normal)
    u = em.unit(np.asarray(along, float) - n * (np.asarray(along, float) @ n))
    v = np.cross(n, u)
    pts = sorted({(round(a + r * math.cos(t), 4), round(b + r * math.sin(t), 4))
                  for a, b, r in circles for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)})

    def chain(ps):
        out = []
        for q in ps:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(q)
        return out[:-1]

    hull = np.array(chain(pts) + chain(pts[::-1]))
    d1, d2 = hull - np.roll(hull, 1, axis=0), np.roll(hull, -1, axis=0) - hull
    d = d1 / np.linalg.norm(d1, axis=1)[:, None] + d2 / np.linalg.norm(d2, axis=1)[:, None]
    nrm = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    return slab((hull, nrm), center, u, v, 0, thick, 0, edge, 2)


# The cooling: the shroud across the engine with the fan in it, turned by the generator.

SHROUD_X = (-13.0, 52.0)
FAN = (-78.0, 228.0)            # y, z of the fan's and generator's axis
FAN_INLET_R = 98.0
SPIGOT = (236.0, 188.0)         # y, z of the heater hoses' necks on the shroud's front


def divided(outline, step):
    """An outline with its straight runs cut into pieces no longer than `step`."""
    p, n = [], []
    for a, b, m, q in zip(outline[0], np.roll(outline[0], -1, axis=0), outline[1], np.roll(outline[1], -1, axis=0)):
        k = max(1, int(np.linalg.norm(b - a) // step))
        for j in range(k):
            p.append(a + (b - a) * j / k)
            n.append(em.unit(m + (q - m) * j / k))
    return np.array(p), np.array(n)


def shroud_outline():
    return divided(rounded([(276, 106, 9), (276, 140, 14), (304, 170, 24), (304, 432, 205), (-304, 432, 205), (-304, 170, 24),
                            (-276, 140, 14), (-276, 106, 9)], 14), 18)


def shroud():
    """The shroud, its back open round the fan; what bolts it down; its necks."""
    x0, x1 = SHROUD_X
    edge = 7.0
    outline = shroud_outline()
    body = [slab(outline, (0, 0, 0), Y, Z, x0, x1 - edge, edge * 0.4, 0, 3, caps=(True, False))]
    # Round the back edge, then in to the fan's opening and through it.
    pts, nrm = outline
    m = len(pts)
    rows = []
    for k in range(5):
        t = math.pi / 2 * k / 4
        q = pts - nrm * edge * (1 - math.cos(t))
        rows.append((np.c_[np.full(m, x1 - edge + edge * math.sin(t)), q],
                     np.c_[np.full(m, math.sin(t)), nrm * math.cos(t)]))
    away = rows[-1][0][:, 1:] - np.array(FAN)
    ring = away / np.linalg.norm(away, axis=1)[:, None]
    flat = np.tile(X, (m, 1))

    def at(r, x):
        return np.c_[np.full(m, x), np.array(FAN) + ring * r]

    lip = np.c_[np.zeros(m), ring]
    rows += [(rows[-1][0], flat), (at(FAN_INLET_R + 9, x1), flat), (at(FAN_INLET_R + 9, x1), flat),
             (at(FAN_INLET_R + 3, x1 + 3), em_unit(flat + lip)), (at(FAN_INLET_R, x1 + 2), em_unit(flat - lip)), (at(FAN_INLET_R, x1 - 6), -lip)]
    p, n = np.vstack([r[0] for r in rows]), np.vstack([r[1] for r in rows])
    tris = []
    for r in range(len(rows) - 1):
        for k in range(m):
            a, b = r * m + k, r * m + (k + 1) % m
            tris += [[a, b, b + m], [a, b + m, a + m]]
    body.append(em.orient(p, n, tris))
    # Beads pressed into the front, and the necks of the heater's hoses.
    for y in (120, 190):
        body.append(pipe([(x0, y, 330), (x0, y, 405 if y < 150 else 372)], 3.0, 8))
    for s in (1, -1):
        y, z = s * SPIGOT[0], SPIGOT[1]
        body.append(lathe((x0 - 1, y, z), -X, [(0, 34), (4, 30), (6, 27), (30, 27), (30, 25), (4, 25)], 28))
    screws = []
    for s in (1, -1):
        screws.append(hexagon((20, s * 276, 118), Y * s, 10, 5))
        screws.append(lathe((20, s * 276, 118), Y * s, [(0, 0), (0, 9), (1.5, 9), (1.5, 0)], 16))
    return em.merge(body), em.merge(screws)


def em_unit(rows):
    return rows / np.linalg.norm(rows, axis=1)[:, None]


def cooling_fan():
    """The fan: its dished disc, a ring of vanes, the rim that ties them."""
    c = np.array([0.0, *FAN])
    x0, x1 = SHROUD_X[0] + 8, SHROUD_X[1] - 9
    out = [lathe(c + X * x0, X, [(0, 0), (0, 111), (2, 111), (3, 76), (22, 40), (24, 0)], 48),
           lathe(c + X * (x1 - 3), X, [(0, 84), (0, 111), (3, 111), (3, 84), (0, 84)], 48),
           bar(c + X * (x0 + 22), X, 14, 14, 6), bar(c + X * (x0 + 22), X, 22, 5, 24)]
    vanes = 28
    for k in range(vanes):
        t0 = 2 * math.pi * k / vanes
        path = [(r * math.cos(t0 + a), r * math.sin(t0 + a)) for r, a in ((78, 0.0), (90, 0.035), (101, 0.10), (110, 0.19))]
        out.append(sheet(path, c, Y, Z, x0 + 1, x1 - 1, 1.6))
    return em.merge(out)


def generator():
    """{name: mesh} of the generator, its stand with the oil filler, its strap, the fan's plate."""
    c = np.array([0.0, *FAN])
    x0 = SHROUD_X[0]
    fan_plate = [lathe(c + X * x0, -X, [(0, 0), (0, 119), (2.5, 119), (4, 117), (4, 0)], 56)]
    fan_plate += [plate([(a * 88, b * 88, 13), (a * 66, b * 66, 26)], c + X * x0, -X, Y, 3, 1) for a in (1, -1) for b in (1, -1)]
    fan_plate += [
                 lathe(c + X * (x0 - 4), -X, [(0, 78), (4, 70), (6, 58), (6, 0)], 40)]
    bolts = [hexagon(c + np.array([x0 - 4, a * 88, b * 88]), -X, 10, 6) for a in (1, -1) for b in (1, -1)]
    body = [lathe(c + X * -22, -X, [(0, 0), (0, 44), (3, 50), (30, 50), (30, 48.5), (128, 48.5), (128, 50.5), (146, 50.5), (152, 46),
                                    (152, 20), (156, 18), (156, 0)], 40)]
    for deg in (52, 128):           # the terminals, and the through bolts' heads on the end
        t = math.radians(deg)
        d = np.array([0.0, math.cos(t), math.sin(t)])
        body.append(bar(c + X * -150 + d * 48, d, 6, 7, 12))
        bolts.append(nut(c + X * -150 + d * 55, d, 8, 4, 6))
    for deg in (0, 180):
        t = math.radians(deg)
        bolts.append(hexagon(c + np.array([-174, 38 * math.cos(t), 38 * math.sin(t)]), -X, 8, 4))
    slots = [em.rounded_rect(c + np.array([-174.2, 33 * math.cos(t), 33 * math.sin(t)]), -X,
                             (0, -math.sin(t), math.cos(t)), 11, 4, 4) for t in (math.pi / 2, -math.pi / 2)]
    # The stand: its foot on the case, a hollow leg, the saddle; the filler out of its side.
    y, z = FAN
    stand = [boxed(-140, -64, -98, -20, 97.0, 106.0, 9, 2),
             slab(rounded([(-90, 104, 6), (-34, 104, 6), (-40, 150, 20), (-34, 196, 4), (-122, 196, 4), (-108, 150, 20)]),
                  (0, 0, 0), Y, Z, -134, -72, 4, 4),
             pipe([(-102, -84, 122), (-102, -160, 190)], 21, 24), lathe((-102, -156, 186), em.unit((0, -76, 68)), [(0, 21), (4, 24), (14, 24), (14, 0)], 28)]
    top = np.array([-102.0, -166.4, 195.3])
    filler = [lathe(top, em.unit((0, -76, 68)), [(0, 0), (0, 27), (11, 27), (14, 24), (15, 10), (17, 8), (17, 0)], 28)]
    strap = [lathe(c + X * -92, -X, [(0, 50), (0, 52.5), (20, 52.5), (20, 50)], 40),
             slab(rect(-10, 10, -9, 9, 2, 2), c + np.array([-102, 0, 50]), X, Y, 0, 12, 0, 1.5, 2)]
    bolts += [nut(c + np.array([-102, 9, 56]), Y, 10, 6, 6), hexagon(c + np.array([-102, -9, 56]), -Y, 10, 5)]
    bolts += [nut((a, b, 106), Z, 13, 7, 5) for a in (-131, -73) for b in (-89, -29)]
    return {"generator_fan_plate": em.merge(fan_plate), "generator": em.merge(body), "generator_slots": em.merge(slots),
            "generator_stand": em.merge(stand), "oil_filler_cap": em.merge(filler), "generator_strap": em.merge(strap),
            "generator_bolts": em.merge(bolts)}


BELT_X = -203.0
CRANK_PULLEY_R = 88.0
GEN_PULLEY_R = 42.0


def pulleys():
    """The pressed crank pulley, the generator's split one, and the belt round them."""
    def groove(r, wide=8.0, deep=13.0):
        return [(-wide - 2.5, r - 4), (-wide - 1.5, r), (-wide, r), (-3.5, r - deep), (3.5, r - deep), (wide, r), (wide + 1.5, r), (wide + 2.5, r - 4)]

    c = np.array([BELT_X, 0, 0])
    r = CRANK_PULLEY_R
    crank = [lathe(c, -X, [(-10.5, 0), (-10.5, 40), (-10.5, r - 4)] + groove(r)[1:-1] + [(10.5, r - 4), (8.5, r - 14), (-3, r - 24), (-3, 46), (3, 36), (3, 0)], 64),
             lathe(c, X, [(5, 27), (22, 27)], 32)]
    gen = np.array([BELT_X, *FAN])
    r = GEN_PULLEY_R
    small = [lathe(gen, -X, [(-10.5, 0), (-10.5, r - 4)] + groove(r)[1:-1] + [(10.5, r - 4), (9, r - 8), (5, 24), (5, 0)], 44),
             bar(gen + X * 32, -X, 9, 34, 16)]
    crank_bolt = [hexagon(c - X * 3, -X, 30, 14), lathe(c - X * 3, -X, [(0, 0), (0, 25), (2.5, 25), (2.5, 0)], 28)]
    gen_nut = [hexagon(gen - X * 5, -X, 32, 9), bar(gen - X * 14, -X, 7, 5, 14)]
    # The belt, its outer face just proud of the rims.
    circles = [(np.zeros(2), CRANK_PULLEY_R + 0.6), (np.array(FAN), GEN_PULLEY_R + 0.6)]
    d = circles[1][0] - circles[0][0]
    dist = np.linalg.norm(d)
    base, lean = math.atan2(d[1], d[0]), math.acos((circles[0][1] - circles[1][1]) / dist)
    pts, nrm = [], []
    for (o, rad), a0, a1 in ((circles[0], base + lean, base + 2 * math.pi - lean), (circles[1], base - lean, base + lean)):
        for t in np.linspace(a0, a1, 40 if rad > 60 else 24):
            m = np.array([math.cos(t), math.sin(t)])
            pts.append(o + rad * m)
            nrm.append(m)
    pts, nrm = np.array(pts), np.array(nrm)
    k = len(pts)

    def lift(q, x):
        return np.c_[np.full(k, x), q]

    n3 = np.c_[np.zeros(k), nrm]
    inner = pts - nrm * 9
    a, b = lift(pts, BELT_X - 6.5), lift(pts, BELT_X + 6.5)
    e, f = lift(inner, BELT_X - 4), lift(inner, BELT_X + 4)
    belt = em.merge([between(a, b, n3), between(e, f, -n3), between(a, e, np.tile(-X, (k, 1))), between(b, f, np.tile(X, (k, 1)))])
    return em.merge(crank), em.merge(small), em.merge(crank_bolt), em.merge(gen_nut), belt


def oil_cooler():
    """The upright cooler on the case, inside the shroud."""
    x0, x1, y0, y1 = -2.0, 44.0, 50.0, 116.0
    out = [boxed(x0, x1, y0, y1, 93, 104, 4, 2), boxed(x0 + 3, x1 - 3, y0 + 4, y1 - 4, 104, 262, 6, 1), boxed(x0, x1, y0, y1, 262, 274, 4, 3)]
    out += [boxed(x0, x1, y0, y1, 110 + 9 * k, 112.4 + 9 * k, 3, 0) for k in range(17)]
    return em.merge(out)


TIN_Y = 274.0
TIN_TOP = 101.0
TIN_SHELF = 30.0
TIN_HALF = 132.0


def tin(s):
    """The tin over a bank: a deck over the cylinders and head, down outside the plugs, out in a
    shelf to the engine bay's seal, down round both ends; open round the intake port."""
    b = Bank(s)
    u = b.way(0, 1, 0)

    def run(pts, x0, x1, r=20):
        h = sorted((x0 * s, x1 * s))
        return sheet(path2(pts, r), b.o, u, Z, h[0], h[1])

    whole = [(104, TIN_TOP), (TIN_Y, TIN_TOP), (TIN_Y, TIN_SHELF), (334, TIN_SHELF)]
    short = [(150, TIN_TOP)] + whole[1:]
    hole = 57.0
    out = [run(whole, -TIN_HALF, -hole), run([(104, TIN_TOP), (TIN_Y, TIN_TOP), (TIN_Y, 90)], -hole, hole),
           run([(312, TIN_SHELF), (334, TIN_SHELF)], -hole, hole)]
    # The left bank's back corner clears the transaxle's flange.
    out += [run(whole, hole, 111), run(short, 111, TIN_HALF)] if s > 0 else [run(whole, hole, TIN_HALF)]
    for e in (1, -1):
        y0 = 151 if s > 0 and e > 0 else 105
        skirt = rounded([(y0, TIN_TOP - 1, 1), (TIN_Y - 8, TIN_TOP - 1, 12), (TIN_Y, TIN_TOP - 12, 8), (TIN_Y, 36, 2), (206, 36, 14), (190, 2, 6), (y0, 2, 2)], 4)
        out.append(slab(skirt, b.at(e * TIN_HALF, 0, 0), u, Z, -0.8, 0.8))
        # A stiffening bead over the deck.
        out.append(pipe([b.at(e * 95, y, TIN_TOP + 0.4) for y in (125, 252)], 3.0, 8))
    seals, screws = [], []
    for i in (1, -1):
        foot, a = plug_foot(b, i)
        k = (TIN_Y - foot[1] * s) / (a[1] * s)
        hub = foot + a * k
        seals.append(lathe(hub - u * 1, u, [(0, 20), (3, 20), (6, 15), (6, 9)], 20))
    for x in (-118, 118):
        screws.append(hexagon(b.at(x, 322, TIN_SHELF + 0.8), Z, 8, 4))
    return em.merge(out), em.merge(seals), em.merge(screws)


# Ignition.

DIST_FOOT = np.array([-126.0, 66.0, 58.0])
DIST_AXIS = np.array([0.0, 0.36, math.sqrt(1 - 0.36 ** 2)])


def dist_at(h, r=0.0, t=0.0):
    e2 = np.cross(DIST_AXIS, X)
    return DIST_FOOT + DIST_AXIS * h + r * (math.cos(t) * X + math.sin(t) * e2)


def distributor(vacuum=(-0.75, -0.66)):
    """Its body, cap, vacuum can, clamp and towers; `vacuum` is the way the can points, along the
    engine and to the right."""
    a = DIST_AXIS
    body = [lathe(dist_at(38), a, [(0, 13), (14, 13), (14, 16), (24, 16), (30, 22), (42, 30), (74, 31), (76, 33), (80, 33), (80, 0)], 28)]
    cap = [lathe(dist_at(118), a, [(0, 0), (0, 33.5), (8, 33.5), (12, 31), (30, 25), (32, 23), (32, 0)], 28)]
    towers = [dist_at(150)] + [dist_at(140, 21, math.radians(45 + 90 * k)) for k in range(4)]
    cap += [lathe(t, a, [(-4, 7.5), (19, 6.5), (19, 0)], 14) for t in towers]
    side = -np.cross(a, X)
    can = dist_at(92)
    away = em.unit(X * vacuum[0] + side * vacuum[1])
    vac = [bar(can + away * 20, away, 6, 26, 12), lathe(can + away * 44, away, [(0, 0), (0, 20), (4, 23), (8, 23), (14, 17), (16, 5), (26, 4), (26, 0)], 24)]
    clips = []
    for e in (1, -1):
        clips.append(pipe(fillet_path([dist_at(104, 32, math.pi / 2 * e), dist_at(110, 37, math.pi / 2 * e), dist_at(128, 36, math.pi / 2 * e), dist_at(132, 29, math.pi / 2 * e)], 4, 3), 2.0, 6))
    clamp = [plate([(0, 0, 21), (-30, 0, 8)], dist_at(44), a, X, 5), hexagon(dist_at(49, -30), a, 13, 6)]
    return em.merge(body), em.merge(cap), em.merge(vac), em.merge(clips + clamp), towers


COIL = ((-46.0, 176.0, 306.0), (0.0, 0.62, 0.785))      # its foot and its axis, on the shroud's front


def coil(at=COIL, strap=X):
    """The coil from its foot along its axis, its bracket on the `strap` side."""
    foot, a = np.array(at[0]), em.unit(at[1])
    can = [lathe(foot, a, [(0, 0), (0, 26), (2, 28), (104, 28), (104, 0)], 28)]
    top = [lathe(foot + a * 104, a, [(0, 28), (3, 28), (12, 17), (14, 10), (30, 8.5), (30, 0)], 24)]
    side = np.cross(a, strap)
    hard = [nut(foot + a * 110 + side * e * 18, a, 8, 4, 5) for e in (1, -1)]
    hard += [lathe(foot + a * 34, a, [(0, 28), (0, 30), (26, 30), (26, 28)], 28),
             slab(rect(-34, 34, -13, 13, 4, 3), foot + a * 47 + strap * 31, side, a, -4, 2) if np.cross(side, a) @ strap > 0 else
             slab(rect(-34, 34, -13, 13, 4, 3), foot + a * 47 + strap * 31, a, side, -4, 2)]
    return em.merge(can), em.merge(top), em.merge(hard), foot + a * 130


def droop(p0, d0, p1, d1, reach=60.0, n=18):
    """A wire leaving p0 along d0 and coming into p1 against d1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a, b = p0 + em.unit(d0) * reach, p1 + em.unit(d1) * reach
    return [(1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * a + 3 * t * t * (1 - t) * b + t ** 3 * p1 for t in np.linspace(0, 1, n)]


def wires(towers, coil_top):
    a = DIST_AXIS
    out, boots = [], []
    # They run along in front of the manifold and under the heater's hoses. Each bank's near plug
    # is right below there; the wire to its far one goes on round the outside of the shroud.
    order = sorted(towers[1:], key=lambda q: -q[1])
    for s, i, tower in ((1, 1, order[0]), (1, -1, order[1]), (-1, 1, order[2]), (-1, -1, order[3])):
        b = Bank(s)
        foot, d = plug_foot(b, i)
        tip = foot + d * 46
        end = tip + d * 10
        up = 9.0 if i > 0 else 0.0
        run = [tower + a * 14, tower + a * 34]
        run += ([np.array([-84.0, 172.0, 212.0 + up])] if s > 0 else
                [np.array([-76.0, 92.0, 196.0 + up]), np.array([-64.0, 88.0, 146.0 + up]), np.array([-64.0, 44.0, 121.0 + up]), np.array([-64.0, -150.0, 121.0 + up])])
        run += [np.array([-64.0, s * 205.0, 137.0 + up])]
        if i < 0:
            run += [np.array([-64.0, s * 286.0, 137.0]), end + d * 22, end]
        else:
            x = -64.0 if s > 0 else -76.0       # round the front of a Weber's manifold
            run += [np.array([x, s * 327.0, 128.0]), np.array([x + 4.0, s * 327.0, 44.0]), np.array([end[0] - 30, s * 327.0, 44.0]), end + d * 30, end]
        out.append(fillet_path(run, 20, 5))
        boots.append(lathe(tip - d * 14, d, [(0, 0), (0, 11), (14, 11), (18, 8.5), (32, 7.5), (32, 0)], 16))
    # The coil's lead is on its own: the coil comes off with the shroud.
    lead = droop(towers[0] + a * 14, a, coil_top, em.unit((-0.8, 0.35, 0.5)), 90, 18)
    boots += [lathe(t + a * 10, a, [(0, 8.5), (10, 8), (18, 5), (18, 0)], 12) for t in towers]
    return em.merge([pipe(w, 3.6, 8) for w in out]), em.merge(boots), pipe(lead, 3.6, 8)


# Fuel and air.

PUMP = np.array([-126.0, 28.0, 100.0])


def fuel_pump():
    body = [plate([(0, 0, 18), (21, 0, 8), (-21, 0, 8)], PUMP, Z, X, 9),
            lathe(PUMP + Z * 9, Z, [(0, 16), (18, 16), (30, 31), (36, 33.5), (44, 33.5), (47, 31), (62, 28), (70, 26), (74, 21), (75, 0)], 32),
            hexagon(PUMP + Z * 84, Z, 12, 5)]
    body += [hexagon(PUMP + Z * 45 + np.array([28 * math.cos(t), 28 * math.sin(t), 0]), Z, 6, 7) for t in np.radians(np.arange(30, 390, 60))]
    body += [bar(PUMP + Z * 70, em.unit((0.5, 0.86, 0)), 5, 40, 12), bar(PUMP + Z * 34, em.unit((-0.6, 0.8, 0)), 5, 44, 12)]
    nuts = [nut(PUMP + X * e * 21 + Z * 9, Z, 11, 6, 6) for e in (1, -1)]
    return em.merge(body), em.merge(nuts)


CARB = np.array([-92.0, 24.0, 206.0])   # the middle of its base
MANIFOLD = (-40.0, 138.0)               # x, z of the pipe across
RISER = (-49.0, 113.0)                  # and of the heat riser under it


def riser_port(s):
    """The top of the exhaust's flange where the heat riser bolts on."""
    return Bank(s).at(-HEAD_HALF - 24, 239, 34)


def intake():
    """The one-piece manifold: a pipe across in front of the shroud with an end bent down to each
    head, the carburetor's neck out of its middle, the heat riser under it."""
    mx, mz = MANIFOLD
    pipes, flanges, hard, sleeves = [], [], [], []
    for s in (1, -1):
        b = Bank(s)
        c, n, across = intake_frame(b)
        path = fillet_path([(mx, 0, mz), (mx, s * 299, mz - 2), (b.o[0], s * 304, 98), c + n * 5], 34, 7)
        pipes.append(pipe(path, 16.0, 20, False))
        flanges.append(plate([(0, 0, 25), (INTAKE_STUD_X, 0, 11), (-INTAKE_STUD_X, 0, 11)], c, n, X, 8))
        hard += [nut(c + X * e * INTAKE_STUD_X + n * 8, n, 13, 7, 8) for e in (1, -1)]
        sleeves.append(lathe((mx, s * 62, mz), Y * s, [(0, 16), (0, 19.5), (52, 19.5), (54, 16)], 24))
        top = riser_port(s)
        rx, rz = RISER
        riser = fillet_path([(rx, 0, rz + 4), (rx, s * 150, rz), (rx - 4, s * 205, rz + 2), top + Z * 84, top + Z * 4], 22, 6)
        pipes.append(pipe(riser, 9.0, 12, False))
        flanges.append(plate([(0, 0, 14), (0, 22, 9), (0, -22, 9)], top, Z, X, 6))
        hard += [hexagon(top + Y * e * 22 + Z * 6, Z, 11, 5) for e in (1, -1)]
    # The neck leans back past the fuel pump and still ends flat under the carburetor: a pipe
    # straight up, sheared over.
    foot = np.array([CARB[0], CARB[1], mz])
    p, n, i = pipe([foot, CARB - Z * 2], 17.0, 20, False)
    lean = (CARB[0] - mx) / (CARB[2] - 2 - mz)
    p = p + X * ((p[:, 2] - CARB[2] + 2) * lean)[:, None]
    n = n - Z * (n[:, 0] * lean)[:, None]
    pipes.append((p, n / np.linalg.norm(n, axis=1)[:, None], i))
    flanges.append(plate([(0, 0, 25), (39, 0, 11), (-39, 0, 11)], CARB - Z * 8, Z, X, 8))
    hard += [nut(CARB + X * e * 39 + Z * 9, Z, 13, 7, 6) for e in (1, -1)]
    return em.merge(pipes + sleeves), em.merge(flanges), em.merge(hard)


def solex():
    """The Solex PICT: base, waisted barrel and air horn, the float bowl on the shroud's side, the
    choke's round housing on the right, the pump's square cover and the idle solenoid on the left."""
    c = CARB
    out = [plate([(0, 0, 25), (39, 0, 11), (-39, 0, 11)], c, Z, X, 9),
           lathe(c, Z, [(9, 24), (14, 22), (30, 21), (44, 23), (56, 27), (62, 30), (66, 32), (72, 32), (72, 29), (98, 29), (100, 31), (104, 31), (104, 25), (76, 25)], 36, False)]
    # The bowl, its lid and the lid's screws.
    bx0, bx1, by = 14.0, 66.0, 31.0
    out += [boxed(c[0] + bx0, c[0] + bx1, c[1] - by, c[1] + by, c[2] + 16, c[2] + 66, 9, 5),
            boxed(c[0] - 26, c[0] + bx1 + 3, c[1] - by - 3, c[1] + by + 3, c[2] + 64, c[2] + 71, 8, 1.5),
            boxed(c[0] + bx0 + 10, c[0] + bx1 - 3, c[1] - by + 4, c[1] + by - 4, c[2] + 70, c[2] + 80, 7, 4)]
    hard = [bar((c[0] + x, c[1] + y, c[2] + 71), Z, 4.5, 4, 10, 1) for x in (bx1 - 3, -18) for y in (-by + 2, by - 2)]
    out.append(bar((c[0] + bx1 - 20, c[1] + 10, c[2] + 76), Y, 5, 38, 12))      # the fuel's inlet
    # The choke on the right.
    k = c + np.array([-4, -24, 86])
    out += [boxed(k[0] - 14, k[0] + 14, k[1] - 18, k[1] + 8, k[2] - 15, k[2] + 15, 5, 3), lathe(k - Y * 14, -Y, [(0, 0), (0, 24), (16, 24), (16, 0)], 28)]
    ceramic = [lathe(k - Y * 30, -Y, [(0, 0), (0, 25), (3, 25), (9, 21), (11, 9), (11, 0)], 28)]
    hard += [plate([(26 * math.cos(t), 26 * math.sin(t), 4) for t in np.radians((90, 210, 330))], k - Y * 30, -Y, X, 2.5)]
    hard += [bar(k - Y * 32.5 + np.array([26 * math.cos(t), 0, 26 * math.sin(t)]), -Y, 3.2, 3, 8) for t in np.radians((90, 210, 330))]
    hard += [slab(rect(-3, 3, -6, 6, 1, 1), k - Y * 41, X, np.cross(-Y, X), 0, 9)]
    # The accelerator pump on the bowl's left, the solenoid and mixture screw below.
    q = c + np.array([(bx0 + bx1) / 2 + 4, by, 40])
    out += [slab(rect(-17, 17, -17, 17, 5), q - Y * 3, Z, X, 0, 9, 0, 1.5), lathe(q + Y * 6, Y, [(0, 13), (4, 11), (6, 5), (12, 5), (12, 0)], 20)]
    hard += [bar(q + np.array([a * 13, 6, b * 13]), Y, 2.6, 2.5, 8) for a in (1, -1) for b in (1, -1)]
    v = c + np.array([-8, 20, 24])
    brass = [lathe(v, Y, [(0, 7), (14, 7), (14, 10), (40, 10), (42, 8), (42, 3), (50, 3), (50, 0)], 18), bar(c + np.array([-20, 8, 20]), em.unit((-1, .5, .1)), 4, 18, 10, 1)]
    # The throttle's shaft, lever, spring and fast-idle cam.
    t = c + np.array([-3, 0, 13.0])
    hard += [bar(t - Y * 36, Y, 3.5, 78, 10), plate([(0, 0, 7), (6, 26, 5)], t + Y * 34, Y, X, 3), plate([(0, 0, 8), (20, -14, 5)], t - Y * 37, Y, X, 3)]
    link = [pipe([t + np.array([26, 38, 6]), q + np.array([-8, 14, -14])], 1.8, 6), pipe([t + np.array([-14, -36, 20]), k + np.array([-12, -10, -8])], 1.8, 6)]
    butterfly = [em.disc(c + Z * 88, em.unit((0.35, 0, 1)), 24, 24), em.disc(c + Z * 87.9, em.unit((-0.35, 0, -1)), 24, 24), bar(c + np.array([0, -28, 88]), Y, 3, 56, 8)]
    line = [pipe(fillet_path([PUMP + Z * 70 + em.unit((0.5, 0.86, 0)) * 36, (-98, 66, 172), (c[0] + bx1 - 20, 80, 176), (c[0] + bx1 - 20, 80, c[2] + 76), (c[0] + bx1 - 20, c[1] + 44, c[2] + 76)], 14, 5), 4.2, 10)]
    return {"carburetor": em.merge(out), "carburetor_hardware": em.merge(hard + link), "carburetor_solenoid": em.merge(brass), "carburetor_choke": em.merge(ceramic),
            "carb_throat": em.disc(c + Z * 78, Z, 25, 24), "carburetor_butterfly": em.merge(butterfly), "fuel_line": em.merge(line)}


CLEANER_R = 74.0


def air_cleaner():
    """A plain round one: a pan clamped on the air horn, the paper, a lid and its wing nut."""
    c = CARB + Z * 98
    pan = lathe(c, Z, [(0, 32), (12, 32), (14, 40), (20, CLEANER_R - 4), (22, CLEANER_R), (29, CLEANER_R), (29, CLEANER_R - 3), (24, CLEANER_R - 4), (22, 30)], 48)
    lid = lathe(c + Z * 62, Z, [(-5, CLEANER_R - 3), (-5, CLEANER_R), (3, CLEANER_R), (7, CLEANER_R - 4), (9, 52), (13, 46), (13, 12), (11, 0)], 48)
    n = 72
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = CLEANER_R - 9 + 2.2 * np.cos(np.arange(n) * math.pi)
    d = np.c_[np.cos(t), np.sin(t)]
    paper = slab((d * r[:, None], d), c, X, Y, 23, 60, caps=(False, False))
    clamp = [lathe(c, Z, [(2, 32), (2, 34), (9, 34), (9, 32)], 32), nut(c + np.array([-4, 34, 5.5]), Y, 7, 4, 6)]
    top = c + Z * 73
    clamp += [bar(top, Z, 6, 8, 14, 1), plate([(-15, 0, 5), (-6, 0, 3)], top + Z * 9 + Y * 1.5, -Y, X, 3), plate([(15, 0, 5), (6, 0, 3)], top + Z * 9 + Y * 1.5, -Y, X, 3), bar(top, Z, 3, 14, 10)]
    return em.merge([pan, lid]), paper, em.merge(clamp)


# The dual Kadrons: a one-barrel Solex 40 EIS over each head, beside the shroud.

KADRON = (348.0, 158.0)     # y, z of the middle of a carburetor's base
KADRON_STUD = 28.0          # its studs, this far out along x and y both
CROSSBAR = (-100.0, 304.0)  # x, z of the bar that works both throttles
CROSSBAR_ARM = 20.0
FUEL_TEE = np.array([-51.0, 20.0, 146.0])     # against the shroud, behind the plugs' wires


def shifted(mesh, d):
    return mesh[0] + np.asarray(d, float), mesh[1], mesh[2]


def mirror(mesh):
    """A mesh on the car's other side."""
    p, n, i = mesh
    f = np.array([1.0, -1.0, 1.0])
    return p * f, n * f, np.asarray(i).reshape(-1, 3)[:, ::-1].reshape(np.asarray(i).shape)


def obround(half, r, n=16):
    """A round-ended outline, `half` from its middle to the middle of each end along a."""
    a = half + r
    return divided(rounded([(-a, -r, r - 0.01), (a, -r, r - 0.01), (a, r, r - 0.01), (-a, r, r - 0.01)], n), 12)


def kadron():
    """The left bank's carburetor, manifold and air cleaner, x from the bank's middle."""
    y, z = KADRON
    c = np.array([0.0, y, z])
    diamond = [(0, 0, 30), (KADRON_STUD, KADRON_STUD, 10), (-KADRON_STUD, -KADRON_STUD, 10)]
    studs = [c + np.array([e * KADRON_STUD, e * KADRON_STUD, 0]) for e in (1, -1)]
    out = {}
    # The cast manifold, from the head's flange out and up past the shroud.
    n = np.array([0, math.sin(INTAKE_LEAN), math.cos(INTAKE_LEAN)])
    port = np.array([0.0, *INTAKE])
    path = dense(fillet_path([port + n * 4, port + n * 20, c - Z * 44, c - Z * 4], 46, 8), 6)
    f = np.linspace(0, 1, len(path))
    out["intake_manifold_cast"] = em.merge([
        pipe(path, np.interp(f, [0, 0.12, 0.9, 1], [24, 21.5, 27, 29]), 28, False),
        plate([(0, 0, 25), (INTAKE_STUD_X, 0, 11), (-INTAKE_STUD_X, 0, 11)], port, n, X, 10, 1.5),
        plate(diamond, c - Z * 10, Z, X, 10, 1.5)])
    nuts = [nut(port + X * e * INTAKE_STUD_X + n * 10, n, 13, 7, 8) for e in (1, -1)]
    nuts += [nut(q + Z * 35, Z, 13, 7, 6) for q in studs]
    # Base gasket, throttle body, spacer, then the body's own foot.
    out["carburetor_gaskets"] = em.merge([plate(diamond, c + Z * h, Z, X, t, 0.2) for h, t in ((0, 1.2), (21, 1.2), (25.8, 1.2))])
    metal = [plate(diamond, c + Z * 1.2, Z, X, 19.8), plate(diamond, c + Z * 22.2, Z, X, 3.6, 0.3), plate(diamond, c + Z * 27, Z, X, 8)]
    metal.append(lathe(c, Z, [(34, 28), (42, 26), (66, 26), (74, 31), (80, 33)], 36, True))
    # The bowl on the flywheel's side, the top's flange, the gasket and the cover with its horn.
    metal += [boxed(20, 92, y - 31, y + 31, z + 40, z + 82, 10, 5), boxed(-37, 96, y - 35, y + 35, z + 74, z + 81, 9, 1.5),
              boxed(-37, 96, y - 35, y + 35, z + 82.4, z + 88, 9, 1.5), boxed(36, 90, y - 28, y + 28, z + 87, z + 101, 9, 5)]
    metal.append(lathe(c, Z, [(87, 34), (98, 33), (100, 31.5), (106, 31.5), (107, 33), (111, 33), (111, 29), (80, 29)], 40))
    for a in (-1, 1):       # webs from the foot up to the flange
        metal.append(slab(rounded([(26, 34, 1), (30, 34, 1), (34, 75, 1), (26, 75, 1)]), c + Y * 1.5 * a - X * 60 * (a < 0), X, Z, -2.5, 2.5))
    gasket = [boxed(-36.5, 95.5, y - 34.5, y + 34.5, z + 80.8, z + 82.6, 9, 0.2)]
    out["carburetor_gaskets"] = em.merge([out["carburetor_gaskets"]] + gasket)
    hard = [bar((x, y + b * 29, z + 88), Z, 4.5, 4, 10, 1) for x in (-31, 32, 90) for b in (1, -1)]
    # The accelerator pump on the outside, square, with its lever and the rod up from the throttle.
    q = np.array([14.0, y + 26, z + 58])
    metal.append(slab(rect(-17, 17, -21, 21, 5), q, Z, X, -8, 14))
    metal += [slab(rect(-18, 18, -18, 18, 5), q + Y * 14, Z, X, 0, 7, 0, 1.5), lathe(q + Y * 21, Y, [(0, 13), (3, 11), (5, 6), (9, 5), (9, 0)], 20)]
    hard += [bar(q + np.array([a * 13.5, 21, b * 13.5]), Y, 2.8, 2.5, 8) for a in (1, -1) for b in (1, -1)]
    hard += [plate([(0, -4, 5), (0, 36, 5)], q + Y * 29, Y, X, 2.5),
             pipe(fillet_path([c + np.array([-49, 24, 11]), c + np.array([-49, 50, 13]), q + np.array([-16, 35, -36]), q + np.array([0, 35, -36]), q + np.array([0, 28, -36])], 6, 4), 1.9, 8)]
    # The throttle: a shaft along the engine, its lever in front with a ball for the linkage.
    t = c + Z * 11
    hard += [bar(t - X * 54, X, 4, 100, 12), nut(t - X * 50.5, -X, 11, 5, 3)]
    hard += [plate([(0, 0, 8), (-26, 0, 6), (24, 0, 5)], t - X * 46, -X, Y, 3)]
    ball = t + np.array([-54.0, -26.0, 0.0])
    spring = [t + np.array([-31 - 0.7 * k, 8 * math.cos(k * 0.8), 8 * math.sin(k * 0.8)]) for k in range(20)]
    hard.append(pipe(spring, 1.0, 6))
    # The idle screw and the jets' plugs, brass.
    brass = [bar(np.array([-26.0, y + 14, z + 50]), em.unit((-0.8, 0.6, 0)), 4.5, 12, 10, 1), hexagon(np.array([60.0, y + 30, z + 52]), Y, 11, 6),
             hexagon(np.array([91.0, y - 14, z + 54]), X, 10, 5)]
    # The strainer's plug and the fuel's inlet at the bowl's end.
    inlet = np.array([90.0, y - 10, z + 94])
    brass += [hexagon(inlet - X * 1, X, 15, 8), bar(inlet + X * 6, X, 4.2, 24, 12, 1)]
    out["carburetor_body"] = em.merge(metal)
    out["carburetor_hardware"] = em.merge(hard)
    out["carburetor_solenoid"] = em.merge(brass)
    out["carb_throat"] = em.disc(c + Z * 82, Z, 29.5, 24)
    out["carburetor_butterfly"] = lathe(c + Z * 82, Z, [(0, 15), (14, 15), (18, 14), (18, 12), (0, 12)], 24)
    out["intake_manifold_nuts"] = em.merge(nuts)
    # The air cleaner: a round-ended pan, the paper, a chrome lid held by two wing nuts.
    a = c + Z * 104
    out["air_cleaner_base"] = em.merge([slab(obround(20, 47), a, X, Y, 6, 11, 1, 1), slab(obround(20, 49), a, X, Y, 9.5, 17, 1, 1),
                                        lathe(a, Z, [(-3, 33.2), (-3, 36), (7, 36)], 36)])
    pts, nrm = divided(obround(20, 42, 24), 3.2)
    wave = 1.8 * np.where(np.arange(len(pts)) % 2, 1.0, -1.0)[:, None]
    out["air_cleaner_element"] = slab((pts + nrm * wave, nrm), a, X, Y, 16.5, 56, caps=(False, False))
    out["air_cleaner_lid"] = em.merge([slab(obround(20, 49), a, X, Y, 55, 63, 1, 3), slab(obround(18, 38), a, X, Y, 62, 67, 0, 3)])
    wing = []
    for e in (1, -1):
        w = a + X * e * 27 + Z * 67
        wing += [bar(w, Z, 5, 7, 14, 1), bar(w, Z, 2.6, 12, 10)]
        wing += [plate([(k * 13, 0, 4), (k * 5, 0, 2.5)], w + Z * 8 + Y * 1.5, -Y, X, 3) for k in (1, -1)]
    out["air_cleaner_clamp"] = em.merge(wing)
    return out, ball, inlet + X * 14


def kadrons():
    """Both sides, the bar across that works them, the fuel's hoses and the plates over the ports
    the stock manifold's heat riser leaves open."""
    one, ball, inlet = kadron()
    out, steel, bars, hoses, plates = {}, [], [], [], []
    bx, bz = CROSSBAR
    for s, side in ((1, "left"), (-1, "right")):
        cx = Bank(s).o[0]

        def put(q):
            return np.array([q[0] + cx, q[1] * s, q[2]])

        for name, mesh in one.items():
            out[f"{name}_{side}"] = shifted(mesh if s > 0 else mirror(mesh), (cx, 0, 0))
        # A bracket off the cover's front screw to the bar's end, the arm and the rod down.
        y = KADRON[0] - 26.0
        top = KADRON[1] + 88.0
        foot = np.array([cx - 31.0, s * (KADRON[0] - 29.0), top])
        end = np.array([bx, s * y, bz])
        steel.append(slab(rect(-12, 12, -8, 8, 3), foot + X * 1, X, Y, 4, 6.5))
        steel.append(pipe(fillet_path([foot + Z * 5 - X * 6, foot + Z * 5 - X * 22, end + np.array([0, 0, -30]), end], 12, 6), 4.0, 10))
        steel.append(lathe(end - Y * s * 9, Y * s, [(0, 0), (0, 9), (18, 9), (18, 0)], 20))
        arm_y = s * (y - 22.0)
        tip = np.array([bx + CROSSBAR_ARM, arm_y, bz])
        steel.append(plate([(0, 0, 9), (CROSSBAR_ARM, 0, 5.5)], (bx, arm_y - 4, bz), Y, X, 8))
        low = put(ball)
        steel += [em.merge([lathe(q, d, [(-6, 0), (-6, 5), (6, 5), (6, 0)], 14) for q, d in ((low, X), (tip + Y * s * 8, Y))]), pipe([low, tip + Y * s * 8], 3.0, 10)]
        # The hose: along the shroud's foot, between it and the manifold, up to the bowl's end.
        e = put(inlet)
        hoses.append(pipe(fillet_path([FUEL_TEE + Y * s * 10, np.array([FUEL_TEE[0], s * 200.0, 146.0]), np.array([FUEL_TEE[0], s * 311.0, 134.0]),
                                       np.array([e[0] + 32, s * 311.0, 134.0]), np.array([e[0] + 32, e[1], e[2]]), e - X * 6], 20, 6), 5.5, 12))
        plates += [plate([(0, 0, 11), (0, 22, 9), (0, -22, 9)], riser_port(s), Z, X, 4)]
        plates += [hexagon(riser_port(s) + Y * k * 22 + Z * 4, Z, 11, 5) for k in (1, -1)]
    half = KADRON[0] - 26.0
    bars.append(slab(rounded([(6 * math.cos(math.radians(60 * k)), 6 * math.sin(math.radians(60 * k)), 0) for k in range(6)]), (bx, 0, bz), Z, X, -half + 6, half - 6))
    # The cable's arm in the middle, down from the bar.
    steel += [plate([(0, 0, 10)], (bx, 36, bz), Y, X, 8), slab(rect(-5, 5, -44, 0, 4), (bx, 40, bz), X, Z, -4, 4),
              bar((bx, 32, bz - 38), Y, 4, 16, 10)]
    tee = FUEL_TEE
    pump = PUMP + Z * 70 + em.unit((0.5, 0.86, 0)) * 34
    hoses.append(pipe(droop(pump, (0.5, 0.86, 0), tee - X * 8, -X, 24), 5.0, 12))
    out["fuel_tee"] = em.merge([bar(tee - Y * 14, Y, 5, 28, 12), bar(tee, -X, 5, 16, 12)])
    out["linkage_bar"] = em.merge(bars)
    out["linkage"] = em.merge(steel)
    out["fuel_hoses"] = em.merge(hoses)
    out["exhaust_hardware_riser_plates"] = em.merge(plates)
    return out


# The exhaust: the muffler across behind the engine, fed from the near ports through the heater's
# pods and from the far ports through the heat exchangers under the cylinders.

MUFFLER_X = -240.0
MUFFLER_Z = -152.0
MUFFLER = (336.0, 56.0, 50.0)   # half its length, height and depth
TAILS = (165.0, -186.0)
INLETS = (292.0, -166.0)


def exhaust():
    hl, hh, hd = MUFFLER
    zm = MUFFLER_Z
    body = [slab(rect(-hl, hl, zm - hh, zm + hh, 40, 6), (MUFFLER_X, 0, 0), Y, Z, -hd, hd, 34, 34, 6),
            slab(rect(-hl - 11, hl + 11, zm - hh - 6, zm + hh + 6, 10, 3), (MUFFLER_X, 0, 0), Y, Z, -1.6, 1.6)]
    flanges, bores, hard, tails, shells = [], [], [], [], []
    for s in (1, -1):
        b = Bank(s)
        # Out of the port nearest the muffler, into the pod and down into the muffler's top.
        port = b.at(-HEAD_HALF - 5, *EXHAUST)
        stud = [(y - EXHAUST[0], z - EXHAUST[1]) for y, z in EXHAUST_STUDS]
        u = b.way(0, 1, 0)
        for e in (1, -1):
            p = b.at(e * (HEAD_HALF + 5), *EXHAUST)
            k = X * e
            sd = 1.0 if np.cross(k, u) @ Z > 0 else -1.0
            flanges.append(plate([(0, 0, 25)] + [(a, c * sd, 11) for a, c in stud], p, k, u, 9, 1))
            hard += [nut(p + u * a + Z * c + k * 9, k, 13, 7, 8) for a, c in stud]
        top = riser_port(s)
        flanges.append(plate([(0, 0, 14), (0, 22, 9), (0, -22, 9)], top - Z * 6, Z, X, 6))
        body.append(pipe([top - Z * 4, (top[0], top[1], EXHAUST[1])], 12, 14, False))
        end = np.array([MUFFLER_X + 6, s * 226.0, zm + hh - 8])
        mid = np.array([(port[0] + MUFFLER_X) / 2 - 18, s * 232.0, -34.0])
        path = dense(fillet_path([port, port - X * 26, mid, end + Z * 16 + X * 2, end], 75, 7), 7)
        f = np.linspace(0, 1, len(path))
        swell = np.clip(np.interp(f, [0, 0.24, 0.36, 0.48, 0.64, 0.80, 0.9, 1], [19, 19, 33, 42, 42, 30, 20, 20]), 0, 99)
        body.append(pipe(path, swell, 24, False))
        # The pod's neck for the hose down from the shroud.
        heart = path[int(len(path) * 0.55)]
        up = em.unit((0.12, -s * 0.22, 1.0))
        body.append(lathe(heart, up, [(20, 33), (46, 27), (64, 27), (64, 25), (40, 25)], 24))
        ends = [np.array([SHROUD_X[0] - 12, s * SPIGOT[0], SPIGOT[1]]), heart + up * 50]
        run = fillet_path([ends[0], np.array([heart[0] + 2, ends[0][1], SPIGOT[1] - 2]), ends[1]], 56, 36)
        shells.append(hose(run, 30.0))
        # From the far port down under the cylinders, through the heat exchanger to the inlet.
        far = b.at(HEAD_HALF + 5, *EXHAUST)
        iy, iz = INLETS
        inlet = np.array([MUFFLER_X + hd - 6, s * iy, iz])
        path = fillet_path([far, far + X * 46, far + np.array([46, s * 12, -88]), np.array([far[0] - 26, s * (iy - 26), iz]), np.array([far[0] - 80, s * iy, iz]), inlet], 30, 6)
        body.append(pipe(path, 19.0, 16, False))
        x0, x1 = b.o[0] - 104, b.o[0] + 76
        body.append(slab(rect(-46, 46, -47, 40, 24, 5), (0, s * (iy - 8), iz + 2), Y, Z, x0, x1, 16, 16, 4))
        body.append(slab(rect(-55, 55, -2, 2, 1, 1), (0, s * (iy - 8), iz + 2), Y, Z, x0 + 10, x1 - 10))
        body.append(lathe((inlet[0], s * iy, iz), X, [(0, 26), (46, 26), (46, 22)], 24))
        hard.append(lathe((inlet[0] + 34, s * iy, iz), X, [(0, 26), (0, 31), (14, 31), (14, 26)], 24))
        hard.append(nut((inlet[0] + 41, s * iy + 5, iz - 34), Y, 11, 6, 8))
        # The tailpipes.
        ty, tz = TAILS
        at = np.array([MUFFLER_X - 20, s * ty, tz])
        body.append(lathe(at, -X, [(0, 23), (72, 23), (72, 20)], 24))
        body.append(sheet([(MUFFLER_X - hd + 2, zm + 34), (MUFFLER_X - hd - 8, zm + 8), (at[0] - 66, tz + 23)], (0, s * ty, 0), X, Z, -9, 9, 2.5))
        tails.append(lathe(at - X * 50, -X, [(0, 19.5), (190, 19.5), (191, 18.5), (190, 17.5), (120, 17.5)], 24))
        hard.append(lathe(at - X * 62, -X, [(0, 23), (0, 27), (12, 27), (12, 23)], 24))
        bores.append(em.disc(at - X * 180, -X, 17.6, 20))
    return {"exhaust_muffler": em.merge(body), "exhaust_flanges": em.merge(flanges), "exhaust_hardware": em.merge(hard),
            "exhaust_tailpipes": em.merge(tails), "exhaust_bore": em.merge(bores), "heater_hoses": em.merge(shells)}


# The speed parts.

# The dual Webers: a 48 IDA over each head. Their flanges are Weber's: bores 120 mm apart, the
# studs of each 45 mm apart along the engine and 64 across.

IDA = (364.0, 156.0)        # y, z of the middle of a carburetor's base
IDA_BORE = 60.0             # its barrels, this far either way along the engine
IDA_STUD = (22.5, 32.0)


def ida():
    """The left bank's manifold for a Weber (a part of its own, weber.py's), x from the bank's
    middle, the throttle's lever on its shaft and the banjo on its fuel inlet: (meshes, steel,
    brass, the lever's ball, where the hose goes on)."""
    import weber        # it takes its helpers from here
    y, z = IDA
    c = np.array([0.0, y, z])
    n = np.array([0, math.sin(INTAKE_LEAN), math.cos(INTAKE_LEAN)])
    port = np.array([0.0, *INTAKE])
    cast = [plate([(0, 0, 25), (INTAKE_STUD_X, 0, 11), (-INTAKE_STUD_X, 0, 11)], port, n, X, 11, 1.5)]
    nuts = [nut(port + X * e * INTAKE_STUD_X + n * 11, n, 13, 7, 8) for e in (1, -1)]
    for e in (1, -1):
        q = c + X * e * IDA_BORE
        ears = [(0, 0, 34), (e * IDA_STUD[0], IDA_STUD[1], 10), (-e * IDA_STUD[0], -IDA_STUD[1], 10)]
        # The runner, out of the head's port and over to its barrel, and its flange.
        path = droop(port + n * 4, n, q - Z * 5, -Z, 52, 24)
        f = np.linspace(0, 1, len(path))
        cast.append(pipe(path, np.interp(f, [0, 0.15, 0.7, 1], [23, 22.5, 26, 29]), 28, False))
        cast.append(plate(ears, q - Z * 11, Z, X, 11, 1.5))
    # The web where the runners part.
    crotch = rounded([(-40, z - 42, 3), (0, 84, 10), (40, z - 42, 3), (24, z - 58, 6), (0, 68, 6), (-24, z - 58, 6)][::-1], 4)
    lean = (y - port[1] - 26) / (z - 40 - 84)
    p, m, i = slab(crotch, (0, 0, 0), X, Z, -7, 7, 1.5, 1.5, 2)
    cast.append((p + Y * (port[1] + 26 + np.clip(p[:, 2] - 84, -20, 60) * lean)[:, None], m, i))
    base = c + Z * IDA_GASKET
    end = base + 25.4 * (Z * weber.SHAFT_Z - X * (weber.SHAFT_END - 0.05))
    steel = [plate([(0, 0, 9), (-26, 0, 6), (18, 0, 5)], end, -X, Y, 3), nut(end - X * 3, -X, 11, 5, 3)]
    ball = end + np.array([-9.0, -26.0, 0.0])
    inlet = base + 25.4 * (Y * weber.INLET[0] + Z * weber.INLET[1])
    brass = [lathe(inlet, -Y, [(0, 0), (0, 10), (15.5, 10), (15.5, 0)], 20), hexagon(inlet - Y * 15.5, -Y, 15, 4.5), bar(inlet - Y * 10 - X * 8, -X, 4.4, 20, 12, 1)]
    bores = em.merge([em.disc(c + X * e * IDA_BORE + Z * 0.15, Z, 25.0, 28) for e in (1, -1)])
    return {"intake_manifold_cast": em.merge(cast), "intake_manifold_nuts": em.merge(nuts), "intake_manifold_bores": bores}, steel, brass, ball, inlet - Y * 10 - X * 14


IDA_GASKET = 1.5            # the carburetors stand on it
IDA_HOSE_Y = 305.0          # the hoses, up between them and the shroud


def ida_places():
    """Where each Weber's base goes, and its bank: the right one is turned half round."""
    return [(np.array([Bank(s).o[0], s * IDA[0], IDA[1] + IDA_GASKET]), s) for s in (1, -1)]


def riser_plates():
    """The plates over the ports the stock manifold's heat riser leaves open."""
    out = [plate([(0, 0, 11), (0, 22, 9), (0, -22, 9)], riser_port(s), Z, X, 4) for s in (1, -1)]
    return out + [hexagon(riser_port(s) + Y * k * 22 + Z * 4, Z, 11, 5) for s in (1, -1) for k in (1, -1)]


def idas():
    """Both sides' manifolds, the round bar across that works the throttles, and the fuel's hoses."""
    one, levers, banjo, ball, inlet = ida()
    out, steel, hoses, brass = {}, [], [], []
    bx, bz = CROSSBAR
    half = IDA[0] - 46.0
    for s, side in ((1, "left"), (-1, "right")):
        cx = Bank(s).o[0]
        for name, mesh in one.items():
            out[f"{name}_{side}"] = shifted(mesh if s > 0 else mirror(mesh), (cx, 0, 0))
        side_of = (lambda mesh: shifted(mesh if s > 0 else mirror(mesh), (cx, 0, 0)))
        steel += [side_of(mesh) for mesh in levers]
        brass += [side_of(mesh) for mesh in banjo]
        # A bracket off the front of the carburetor to the bar's end, the arm and the rod down.
        foot = np.array([cx - IDA_BORE - 32.0, s * (IDA[0] - 12.0), IDA[1] + 84.0])
        end = np.array([bx, s * half, bz])
        steel += [bar(foot, -X, 10, 7, 18, 1), hexagon(foot - X * 7, -X, 11, 5)]
        steel.append(pipe(fillet_path([foot - X * 4, foot - X * 17, foot - X * 17 + Z * 26, end - Z * 22, end], 9, 6), 4.0, 10))
        steel.append(lathe(end - Y * s * 9, Y * s, [(0, 0), (0, 10), (18, 10), (18, 0)], 20))
        arm_y = s * (half - 22.0)
        tip = np.array([bx + CROSSBAR_ARM, arm_y, bz])
        steel.append(plate([(0, 0, 10), (CROSSBAR_ARM, 0, 5.5)], (bx, arm_y - 4, bz), Y, X, 8))
        low = np.array([ball[0] + cx, ball[1] * s, ball[2]])
        steel += [em.merge([lathe(q, d, [(-6, 0), (-6, 5), (6, 5), (6, 0)], 14) for q, d in ((low, X), (tip + Y * s * 8, Y))]), pipe([low, tip + Y * s * 8], 3.0, 10)]
        # The hose: along the shroud's foot, up between it and the carburetor, back to the banjo.
        e = np.array([inlet[0] + cx, inlet[1] * s, inlet[2]])
        hoses.append(pipe(fillet_path([FUEL_TEE + Y * s * 10, np.array([FUEL_TEE[0], s * IDA_HOSE_Y, FUEL_TEE[2]]), np.array([FUEL_TEE[0], s * IDA_HOSE_Y, e[2]]),
                                       np.array([e[0] - 14, e[1], e[2]]), e + X * 6], 16, 6), 5.5, 12))
    chrome = lathe((bx, -half + 6, bz), Y, [(0, 0), (0, 6.4), (2 * half - 12, 6.4), (2 * half - 12, 0)], 20)
    steel += [plate([(0, 0, 11)], (bx, 36, bz), Y, X, 8), slab(rect(-5, 5, -44, 0, 4), (bx, 40, bz), X, Z, -4, 4),
              bar((bx, 32, bz - 38), Y, 4, 16, 10)]
    tee = FUEL_TEE
    pump = PUMP + Z * 70 + em.unit((0.5, 0.86, 0)) * 34
    hoses.append(pipe(droop(pump, (0.5, 0.86, 0), tee - X * 8, -X, 24), 5.0, 12))
    out["fuel_tee"] = em.merge([bar(tee - Y * 14, Y, 5, 28, 12), bar(tee, -X, 5, 16, 12)])
    out["linkage_bar"] = chrome
    out["fuel_tee_banjos"] = em.merge(brass)
    out["linkage"] = em.merge(steel)
    out["fuel_hoses"] = em.merge(hoses)
    out["exhaust_hardware_riser_plates"] = em.merge(riser_plates())
    return out


# The finned covers, bolted through to the rocker shaft's posts instead of held by the bail.

FINNED_Y = 346.0            # the cover's rim
FINNED_FACE = 338.0         # the black face inside it
FIN_TOP = 353.0
FIN_Z = tuple(-44.0 + 9.0 * k for k in range(-3, 4))
COVER_BOLT = (56.0, -44.0)  # x, z: the rocker posts


def reach(outline, z):
    """How far an outline in (x, z) goes either way along x at a height."""
    pts = outline[0]
    a, b = pts, np.roll(pts, -1, axis=0)
    hit = (a[:, 1] - z) * (b[:, 1] - z) <= 0
    a, b = a[hit], b[hit]
    d = np.where(abs(b[:, 1] - a[:, 1]) < 1e-9, 1.0, b[:, 1] - a[:, 1])
    x = a[:, 0] + (b[:, 0] - a[:, 0]) * np.clip((z - a[:, 1]) / d, 0, 1)
    return x.min(), x.max()


def covers():
    out = {}
    wide = box_outline(1)
    rim = box_outline(-4)
    for s, side in ((1, "left"), (-1, "right")):
        b = Bank(s)

        def lift(q, y):
            return np.array([b.at(a, y, h) for a, h in q])

        up = b.way(0, 1, 0)
        m = len(rim[0])
        ways = np.array([b.way(a, 0, h) for a, h in rim[1]])
        # The side, its top edge eased, and the polished rim round the face.
        outer = lift(wide[0], BOX_Y + 6)
        side_n = np.array([b.way(a, 0, h) for a, h in wide[1]])
        edge = box_outline(-0.5)
        bright = [b.across(box_outline(5), BOX_Y + 2.4, BOX_Y + 8, 0, 2.5, 3), between(outer, lift(wide[0], FINNED_Y - 1.5), side_n),
                  between(lift(wide[0], FINNED_Y - 1.5), lift(edge[0], FINNED_Y), em_unit(side_n + up)),
                  between(lift(edge[0], FINNED_Y), lift(rim[0], FINNED_Y), np.tile(up, (m, 1)))]
        face = lift(rim[0], FINNED_FACE)
        black = [between(lift(rim[0], FINNED_Y), face, -ways),
                 em.orient(np.vstack([face.mean(axis=0), face]), np.tile(up, (m + 1, 1)), [[0, 1 + k, 1 + (k + 1) % m] for k in range(m)])]
        # The fins run past both ends of the cover and down them a little way.
        for z in FIN_Z:
            x0, x1 = reach(wide, z)
            x0, x1 = x0 - 5, x1 + 5
            pts, nrm = rounded([(x0, FIN_TOP - 26, 3), (x1, FIN_TOP - 26, 3), (x1, FIN_TOP, 5), (x0, FIN_TOP, 5)], 4)
            a = np.array([b.at(p, q, z - 2.1) for p, q in pts])
            d = np.array([b.at(p, q, z + 2.1) for p, q in pts])
            n3 = np.array([b.way(p, q, 0) for p, q in nrm])
            bright.append(between(a, d, n3))
            for row, k in ((a, -1.0), (d, 1.0)):
                black.append(em.orient(np.vstack([row.mean(axis=0), row]), np.tile(Z * k, (len(row) + 1, 1)),
                                       [[0, 1 + j, 1 + (j + 1) % len(row)] for j in range(len(row))]))
        bolts = []
        for e in (1, -1):
            at = b.at(e * COVER_BOLT[0], 0, COVER_BOLT[1])
            bright.append(lathe(at, up, [(FINNED_FACE - 1, 14.5), (FIN_TOP + 0.6, 14.5), (FIN_TOP + 1.4, 13.7), (FIN_TOP + 1.4, 9.6), (FIN_TOP - 5, 9.6)], 32))
            bolts += [lathe(at, up, [(FIN_TOP - 6, 9.8), (FIN_TOP - 3.5, 9.8), (FIN_TOP - 3.5, 0)], 24), hexagon(at + up * (FIN_TOP - 3.5), up, 13, 7)]
        out[f"valve_cover_finned_{side}"] = em.merge(bright)
        out[f"valve_cover_recess_{side}"] = em.merge(black)
        out[f"valve_cover_bolts_{side}"] = em.merge(bolts)
        out[f"valve_cover_gasket_{side}"] = b.across(box_outline(3), BOX_Y, BOX_Y + 2.4)
    return out


# The header: the ports by the pulley send their tubes across to the other side under the
# pulley, round and back; the far ports' come along under the cylinders. All four meet in the
# collector behind the pulley.

TUBE_R = 17.5
COLLECTOR = (-326.0, -178.0)    # x where the tubes go in, z of its middle
COLLECTOR_LONG = 62.0
COLLECTOR_R = 27.0
CROSS_Z = -112.0
RETURN_Z = COLLECTOR[1] + TUBE_R + 0.5
UNDER_Z = COLLECTOR[1] - TUBE_R - 0.5


def smooth(t):
    return t * t * (3 - 2 * t)


def header():
    """The tubes, their flanges, the collector and its flange; caps on the shroud's heater necks."""
    cx, cz = COLLECTOR
    tubes, flanges, hard, caps = [], [], [], []
    stud = [(y - EXHAUST[0], z - EXHAUST[1]) for y, z in EXHAUST_STUDS]
    for s in (1, -1):
        b = Bank(s)
        u = b.way(0, 1, 0)
        for e in (1, -1):
            p = b.at(e * (HEAD_HALF + 5), *EXHAUST)
            k = X * e
            sd = 1.0 if np.cross(k, u) @ Z > 0 else -1.0
            flanges.append(plate([(0, 0, 23)] + [(a, c * sd, 10) for a, c in stud], p, k, u, 8, 1))
            hard += [nut(p + u * a + Z * c + k * 8, k, 13, 7, 8) for a, c in stud]
        near = b.at(-HEAD_HALF - 5, *EXHAUST)
        # The left tube crosses in front of the right one and comes back in front of it too.
        cross_x, back_x = (-198.0, -240.0) if s > 0 else (-238.0, -278.0)
        tubes.append(pipe(fillet_path([near, near - X * (70 if s > 0 else 72), (cross_x, s * 128.0, CROSS_Z), (cross_x, -s * 196.0, CROSS_Z),
                                       (back_x, -s * 196.0, RETURN_Z), (back_x, -s * (TUBE_R + 0.5), RETURN_Z), (cx - 4, -s * (TUBE_R + 0.5), RETURN_Z)], 46, 10), TUBE_R, 22, False))
        far = b.at(HEAD_HALF + 5, *EXHAUST)
        y = 258.0
        tubes.append(pipe(fillet_path([far, far + X * 48, far + np.array([48, s * 14, -100]), (far[0] - 30, s * y, UNDER_Z), (-112.0, s * y, UNDER_Z),
                                       (-262.0, s * (TUBE_R + 0.5), UNDER_Z), (cx - 4, s * (TUBE_R + 0.5), UNDER_Z)], 52, 10), TUBE_R, 22, False))
        # Where the far tube slips together, with its clamp.
        x = -84.0
        tubes.append(lathe((x + 30, s * y, UNDER_Z), -X, [(0, TUBE_R), (0, TUBE_R + 2), (52, TUBE_R + 2), (54, TUBE_R)], 24))
        hard += [lathe((x + 24, s * y, UNDER_Z), -X, [(0, TUBE_R + 2), (0, TUBE_R + 4.5), (13, TUBE_R + 4.5), (13, TUBE_R + 2)], 24),
                 nut((x + 17.5, s * y + 5, UNDER_Z - 24), Y, 11, 6, 8), boxed(x + 12, x + 23, s * y - 8, s * y + 5, UNDER_Z - 29, UNDER_Z - 18, 2, 1)]
        # The port for the stock manifold's heat riser, on top of the near tube.
        top = riser_port(s)
        flanges.append(plate([(0, 0, 14), (0, 22, 9), (0, -22, 9)], top - Z * 6, Z, X, 6))
        tubes.append(pipe([top - Z * 4, (top[0], top[1], EXHAUST[1])], 11, 14, False))
        neck = np.array([SHROUD_X[0] - 31, s * SPIGOT[0], SPIGOT[1]])
        caps.append(lathe(neck + X * 16, -X, [(0, 27.4), (0, 29.5), (17, 29.5), (19, 27), (19, 20), (17, 18), (17, 0)], 32))
    body, ends, bolts, at = collector(cx, cz)
    return ({"exhaust_header": em.merge(tubes + body), "exhaust_flanges": em.merge(flanges + ends), "exhaust_hardware": em.merge(hard + bolts), "exhaust_caps": em.merge(caps)}, at)


def collector(cx, cz):
    """Where four tubes meet, going back from cx at height cz, with its flange's two halves and
    their bolts; and the point its pipe starts from."""
    tubes, flanges, hard = [], [], []
    # From square round the four to one round pipe.
    t = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    d = np.c_[np.cos(t), np.sin(t)]
    square = polar(rect(-37.5, 37.5, -37.5, 37.5, 19, 8))[np.round(t / (2 * math.pi) * len(RAYS)).astype(int) % len(RAYS)]
    rows = []
    for k in range(11):
        f = k / 10
        rows.append((cx + 6 - f * COLLECTOR_LONG, square * (1 - smooth(f)) + COLLECTOR_R * smooth(f)))
    p3 = np.array([[np.r_[x, d[j] * r[j] + (0, cz)] for j in range(64)] for x, r in rows])
    du = np.gradient(p3, axis=0)
    dv = (np.roll(p3, -1, axis=1) - np.roll(p3, 1, axis=1)) / 2
    n3 = np.cross(du, dv)
    n3 *= np.sign((n3[..., 1:] * d[None]).sum(-1))[..., None]
    n3 /= np.linalg.norm(n3, axis=-1)[..., None]
    tris = [q for r in range(10) for j in range(64) for q in ([r * 64 + j, r * 64 + (j + 1) % 64, (r + 1) * 64 + (j + 1) % 64],
                                                             [r * 64 + j, (r + 1) * 64 + (j + 1) % 64, (r + 1) * 64 + j])]
    tubes.append(em.orient(p3.reshape(-1, 3), n3.reshape(-1, 3), tris))
    lid = p3[0]
    tubes.append(em.orient(np.vstack([lid.mean(axis=0), lid]), np.tile(X, (65, 1)), [[0, 1 + j, 1 + (j + 1) % 64] for j in range(64)]))
    end = cx + 6 - COLLECTOR_LONG
    bolts = [(38 * math.cos(a), 38 * math.sin(a)) for a in np.radians((90, 210, 330))]
    ring = [(0, 0, 33)] + [(a, c, 8.5) for a, c in bolts]
    flanges += [plate(ring, (end, 0, cz), -X, Y, 6, 0.8), plate(ring, (end - 7, 0, cz), -X, Y, 6, 0.8)]
    # plate() draws b along (-X) x Y, which is -Z.
    for a, c in bolts:
        hard += [hexagon((end, a, cz - c), X, 13, 6), nut((end - 13, a, cz - c), -X, 13, 7, 5)]
    return tubes, flanges, hard, np.array([end - 13, 0.0, cz])


STINGER = (340.0, 49.0)         # its length and its mouth's radius


def stinger(header=header, size=STINGER, up=0.05):
    """A header with a megaphone on its collector, that `size` and rising by `up`."""
    out, at = header()
    long, r = size
    a = em.unit((-1.0, 0.0, up))
    out["exhaust_stinger"] = lathe(at + X * 2, a, [(0, COLLECTOR_R), (18, COLLECTOR_R), (long, r), (long + 2, r + 1.2), (long + 4, r), (long + 3, r - 1.6), (18, COLLECTOR_R - 1.8)], 48, True)
    out["exhaust_bore"] = em.disc(at + X * 2 + a * 60, a, COLLECTOR_R + 1.2, 32)
    return out


CANISTER = (-446.0, -186.0, -66.0, -330.0)      # x and z of its middle, y where it starts and ends


def muffler(header=header, canister=CANISTER):
    """A header with a muffler across the car behind it."""
    out, at = header()
    x, z, y0, y1 = canister
    pipes = [pipe(fillet_path([at + X * 2, (x, 0.0, z), (x, y0 - 10, z)], 42, 10), 25.0, 24, False),
             pipe(fillet_path([(x, y1 + 8, z), (x, y1 - 48, z), (x - 66, y1 - 48, z)], 32, 8), 22.0, 22, False)]
    can = []
    # An oval can across the car, its ends rolled over the shell.
    outline = divided(rounded([(-46, -54, 44), (46, -54, 44), (46, 54, 44), (-46, 54, 44)], 10), 14)      # z, x
    can.append(slab(outline, (x, 0, z), Z, X, y1, y0, caps=(False, False)))
    for y in (y0, y1 + 9):
        big = divided(rounded([(-48.5, -56.5, 46), (48.5, -56.5, 46), (48.5, 56.5, 46), (-48.5, 56.5, 46)], 10), 14)
        can.append(slab(big, (x, 0, z), Z, X, y - 9, y, 2.5, 2.5, 3))
    out["exhaust_muffler"] = em.merge(can + pipes)
    tip = np.array([x - 58.0, y1 - 48.0, z])
    out["exhaust_tailpipes"] = lathe(tip, -X, [(0, 22), (0, 25.5), (70, 25.5), (71.5, 24.5), (70, 23.5), (32, 23.5)], 32)
    out["exhaust_bore"] = em.disc(tip - X * 34, -X, 24, 28)
    # A strap from the collector's flange holds the can up.
    out["exhaust_hardware"] = em.merge([out["exhaust_hardware"], sheet([(at[0] + 6, at[2] + 40), (at[0] - 20, at[2] + 52), (x + 10, z + 48)], (0, -84.0, 0), X, Z, -10, 10, 3)])
    return out


# The distributor with centrifugal advance only.

def distributor_009():
    _, cap, _, clamp, _ = distributor()
    a = DIST_AXIS
    body = [lathe(dist_at(38), a, [(0, 13), (14, 13), (14, 16), (20, 16), (23, 20), (30, 26), (40, 30.5), (75, 31), (76, 33), (80, 33), (80, 0)], 32)]
    # The condenser on its side, held by a strap, its green lead round to the points' terminal.
    side = -np.cross(a, X)
    away = em.unit(-X * 0.75 + side * -0.66)
    along = em.unit(np.cross(a, away))
    mid = dist_at(98) + away * 42
    can = [lathe(mid - along * 17, along, [(0, 0), (0, 8.5), (1.5, 9.5), (30, 9.5), (31, 8.5), (31, 0)], 24)]
    strap = [lathe(mid - along * 6, along, [(0, 9.4), (0, 10.8), (12, 10.8), (12, 9.4)], 24),
             slab(rect(-6, 6, -9, 9, 2, 2), mid - away * 13, along, a, -2, 4) if np.cross(along, a) @ away > 0 else
             slab(rect(-9, 9, -6, 6, 2, 2), mid - away * 13, a, along, -2, 4)]
    tail = mid + along * 14
    end = dist_at(104) + em.unit(along * 0.8 + away * 0.6) * 31
    lead = pipe(droop(tail, along, end, em.unit(along * 0.8 + away * 0.6), 16, 14), 1.5, 8)
    strap.append(bar(tail, along, 3, 4, 10))
    strap.append(hexagon(end - em.unit(along * 0.8 + away * 0.6) * 2, em.unit(along * 0.8 + away * 0.6), 7, 4))
    return {"distributor": em.merge(body), "distributor_cap_red": cap, "distributor_clamp": clamp, "distributor_condenser": em.merge(can + strap), "distributor_wire": lead}


def big_bore(bore):
    """Four barrels and their pistons. The 94s are thicker, for a case and heads opened up to
    take them; the 88s slip into the stock ones."""
    barrel = BARREL_R if bore < 90 else 51.0
    out = {}
    out["cylinder_bores"], out["piston"] = pistons(bore)
    for s, side in ((1, "left"), (-1, "right")):
        for i, end in ((1, "back"), (-1, "front")):
            wall, top = cylinder(s, i, bore, barrel)
            out[f"engine_block_cylinder_{side}_{end}"] = wall
            out[f"engine_block_cylinder_top_{side}_{end}"] = top
    return out


def dress():
    out = {}
    out["fan_shroud"], out["fan_shroud_screws"] = shroud()
    out["cooling_fan"] = cooling_fan()
    out.update(generator())
    out["pulley_crank"], out["pulley_generator"], out["pulley_bolts_crank"], out["pulley_bolts_generator"], out["belt"] = pulleys()
    out["oil_cooler"] = oil_cooler()
    for s, side in ((1, "left"), (-1, "right")):
        out[f"cooling_tin_{side}"], out[f"cooling_tin_seals_{side}"], out[f"cooling_tin_screws_{side}"] = tin(s)
    out["distributor"], out["distributor_cap"], out["distributor_vacuum"], out["distributor_clamp"], towers = distributor()
    out["coil"], out["coil_top"], out["coil_hardware"], coil_top = coil()
    out["plug_wires"], out["plug_wire_boots"], out["coil_lead"] = wires(towers, coil_top)
    out["fuel_pump"], out["fuel_pump_nuts"] = fuel_pump()
    out["intake_manifold"], out["intake_manifold_flanges"], out["intake_manifold_nuts"] = intake()
    out.update(solex())
    out["air_cleaner"], out["air_cleaner_element"], out["air_cleaner_clamp"] = air_cleaner()
    out.update(exhaust())
    return out


# Building.

# The transaxle: the four-speed swing-axle gearbox with the clutch's housing in one with it.

SHORT = 50.0                    # what a narrow car's axles lose, each side
AXLE = (318.0, -55.0)           # x, z of the wheels' axis; the crank is above it and behind it
BELL_X = (168.0, 181.0)         # the housing's rim, against the engine's flange
CARRIER_X = 563.0               # the case's front end, where the gear carrier is bolted on
SHIFT_X = 607.0                 # the carrier's front, with the gearshift housing on it
MOUNT_X = 672.0                 # the front rubber mount's face
DRIVE_Y = 88.0                  # the seat of the final drive covers
DRIVE_R = 104.0
STARTER = (-130.0, 75.0)
RAYS = np.linspace(0, 2 * math.pi, 144, endpoint=False)
# Along the case: x, half its width, its top and bottom, the corners' radius.
TUNNEL = ((212, 72, 64, -138, 30), (318, 70, 60, -146, 28), (420, 80, 68, -140, 28), (CARRIER_X, 86, 74, -136, 28))
CARRIER_NUTS = ((40, 74), (84, 38), (90, -30), (84, -100), (38, -138))      # y, z; one of each side
CARRIER_CORNERS = ((60, 48, 28), (61, -111, 28))     # y, z, r: the flanges' corners, over the case's
SHIFT_NUTS = ((36, 66), (66, 22), (64, -46), (40, -104))


def polar(outline):
    """How far an outline round the origin reaches along each of RAYS."""
    pts = outline[0]
    a, b = pts, np.roll(pts, -1, axis=0)
    out = []
    for t in RAYS:
        d = np.array([math.cos(t), math.sin(t)])
        e = b - a
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            r = (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / den
            k = (a[:, 0] * d[1] - a[:, 1] * d[0]) / den
        out.append(r[(k >= -1e-6) & (k <= 1 + 1e-6) & (r > 0)].max())
    return np.array(out)


def round_x(x, r):
    """A ring of points r from the crank's axis along each of RAYS, at x (each a number or one a ray)."""
    x, r = np.broadcast_to(x, RAYS.shape), np.broadcast_to(r, RAYS.shape)
    return np.c_[x, r * np.cos(RAYS), r * np.sin(RAYS)]


def skin(rows, inward=False):
    """A smooth surface over closed rings of as many points, seen from outside, or from inside."""
    g = np.array(rows, float)
    k, m = g.shape[:2]
    n = np.cross(np.gradient(g, axis=0), np.roll(g, -1, axis=1) - np.roll(g, 1, axis=1))
    n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[:, :, None]
    if ((n * (g - g.mean(axis=(0, 1)))).sum() < 0) != inward:
        n = -n
    tris = []
    for a in range(k - 1):
        for b in range(m):
            c = (b + 1) % m
            tris += [[a * m + b, a * m + c, a * m + m + c], [a * m + b, a * m + m + c, a * m + m + b]]
    return em.orient(g.reshape(-1, 3), n.reshape(-1, 3), tris)


def ring(outer, inner, normal):
    """The flat face between two rings of as many points."""
    return between(np.asarray(outer), np.asarray(inner), np.tile(np.asarray(normal, float), (len(outer), 1)))


def rail(path, normals, width, height, root=3.0, closed=False):
    """A cast rib along a path on a surface with those normals."""
    p, n = np.asarray(path, float), np.asarray(normals, float)
    t = (np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)) if closed else np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    b = np.cross(t, n)
    b /= np.linalg.norm(b, axis=1)[:, None]
    lo0, hi0 = p - b * width / 2 - n * root, p - b * width * 0.32 + n * height
    hi1, lo1 = p + b * width * 0.32 + n * height, p + b * width / 2 - n * root
    m = len(p)
    parts = []
    for q0, q1, nr in ((lo0, hi0, -b), (hi0, hi1, n), (hi1, lo1, b)):
        tris = []
        for k in range(m if closed else m - 1):
            c = (k + 1) % m
            tris += [[k, c, m + c], [k, m + c, m + k]]
        parts.append(em.orient(np.vstack([q0, q1]), np.vstack([nr, nr]), tris))
    if not closed:
        for k, s in ((0, -1.0), (-1, 1.0)):
            parts.append(em.orient(np.array([lo0[k], hi0[k], hi1[k], lo1[k]]), np.tile(t[k] * s, (4, 1)), [[0, 1, 2], [0, 2, 3]]))
    return em.merge(parts)


def tunnel_r(x):
    """The gear case's reach along each of RAYS at x."""
    q = [np.interp(x, [s[0] for s in TUNNEL], [s[k] for s in TUNNEL]) for k in range(1, 5)]
    return polar(rounded([(q[0], q[1], q[3]), (q[0], q[2], q[3]), (-q[0], q[2], q[3]), (-q[0], q[1], q[3])], 8))


def housing():
    """The clutch's housing: the rim, its outside sweeping in to the gear case, and its hollow inside."""
    side = np.abs(np.cos(RAYS))
    up = np.clip(np.sin(RAYS), 0, None) ** 2
    down = np.clip(-np.sin(RAYS), 0, None) ** 2

    def flat(r, at):
        return np.minimum(r, at / np.maximum(side, 1e-6))

    x0, x1 = BELL_X
    rim, neck, mouth = flat(FLANGE_R, FLANGE_SIDE), flat(156, 141.5), flat(152, 139.5)
    parts = [skin([round_x(x0 + 1.5, rim), round_x(x1 - 2, rim)]),
             between(round_x(x0 + 1.5, rim), round_x(x0, rim - 1.5), round_x(-math.sqrt(0.5), math.sqrt(0.5))),
             between(round_x(x1 - 2, rim), round_x(x1, rim - 2), round_x(math.sqrt(0.5), math.sqrt(0.5))),
             ring(round_x(x0, rim - 1.5), round_x(x0, mouth), -X), ring(round_x(x1, rim - 2), round_x(x1, neck - 1), X)]
    rows, ends = [round_x(x1 - 1, neck)], tunnel_r(230.0) - 5
    for s in np.linspace(0, 1, 15):
        g = (1 - up) * (1 - math.cos(s * math.pi / 2)) + up * s
        rows.append(round_x(194 + (18 + 85 * up + 26 * down) * math.sin(s * math.pi / 2), neck + (ends - neck) * g))
    outside = rows
    parts.append(skin(rows))
    rows = [round_x(x0, mouth), round_x(192.0, mouth)]
    for s in np.linspace(0, 1, 13)[1:]:
        rows.append(round_x(192 + (11 + 14 * up + 10 * down) * math.sin(s * math.pi / 2),
                            mouth + (66 - mouth) * (1 - math.cos(s * math.pi / 2))))
    rows.append(round_x(209, 40))
    parts.append(skin(rows, inward=True))
    # Ribs over the outside, from the rim to the gear case.
    g = np.array(outside)
    for deg in (52, 76, 104, 142, 218, 246, 294, 322):
        k = int(np.argmin(abs(RAYS - math.radians(deg))))
        p = g[:, k]
        n = np.cross(np.gradient(p, axis=0), g[:, k + 1] - g[:, k - 1])
        n /= np.linalg.norm(n, axis=1)[:, None]
        parts.append(rail(p, n * np.sign((n[2] * p[2]).sum()), 7, 6))
    return parts


def bell_bolts():
    """The bosses on the rim and what holds the engine to them: two bolts above, two studs below."""
    bosses, nuts = [], {1: [], -1: []}
    for s in (1, -1):
        for y, z in ((99.0, 110.0), (95.0, -116.0)):
            bosses.append(bar((BELL_X[1] - 1, s * y, z), X, 14, 7, 24, 2))
            out = 6.0 + (15.0 if s < 0 < z else 0.0)         # the starter's ear is under this one
            nuts[s].append(nut((BELL_X[1] + out, s * y, z), X, 17, 8, 6))
    return bosses, nuts


def gear_case():
    """The gear case with the final drive across it, ribbed in squares."""
    xs = np.linspace(TUNNEL[0][0], CARRIER_X, 46)
    parts = [skin([round_x(x, tunnel_r(x)) for x in xs])]
    ax, az = AXLE
    for s in (1, -1):
        parts.append(lathe((ax, 0, az), s * Y, [(0, 94), (68, 94), (74, 99), (74, DRIVE_R - 1.5), (75.5, DRIVE_R), (DRIVE_Y - 1.2, DRIVE_R),
                                               (DRIVE_Y - 0.2, DRIVE_R - 1)], 72))
        # Bosses behind the rim for the covers' studs.
        for k in range(8):
            t = math.radians(22.5 + 45 * k)
            parts.append(bar((ax + 93 * math.cos(t), s * 62, az + 93 * math.sin(t)), s * Y, 10, 15, 16))
    # The ribs: rings round it, and rails along it.
    for x in (432.0, 477.0, 522.0):
        r = tunnel_r(x)
        p = round_x(x, r)
        t = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
        n = np.cross(t, X)
        n /= np.linalg.norm(n, axis=1)[:, None]
        parts.append(rail(p, n * np.sign((n * (p - [x, 0, -35])).sum()), 6, 6, closed=True))
    run = np.linspace(255, CARRIER_X, 16)
    rs = {float(x): tunnel_r(x) for x in run}
    for deg in (8, 62, 90, 118, 172, 218, 246, 270, 294, 322):
        k = int(np.argmin(abs(RAYS - math.radians(deg))))
        xx = run if 40 < deg < 140 else run[run > 400]
        p = np.array([round_x(x, rs[float(x)])[k] for x in xx])
        q = np.array([round_x(x, rs[float(x)])[(k + 1) % len(RAYS)] - round_x(x, rs[float(x)])[k - 1] for x in xx])
        n = np.cross(q, X)
        n /= np.linalg.norm(n, axis=1)[:, None]
        parts.append(rail(p, n * np.sign((n * p).sum()), 6, 6))
    # The front flange.
    parts.append(plate([(s * q[0], q[1], (*q, 11)[2]) for q in CARRIER_NUTS + CARRIER_CORNERS for s in (1, -1)], (CARRIER_X - 11, 0, 0), X, Y, 11))
    # Seats for the plugs: the filler on the left, a drain under each half.
    parts += [lathe((478, 74, -62), Y, [(0, 24), (16, 24), (18, 22), (18, 0)], 32),
              lathe((478, 0, -128), -Z, [(0, 23), (15, 23), (17, 21), (17, 0)], 32),
              lathe((ax, 0, az - 88), -Z, [(0, 23), (13, 23), (15, 21), (15, 0)], 32)]
    return parts


def plug(base, axis):
    """A drain or filler plug with its hexagon socket."""
    a = em.unit(axis)
    base = np.asarray(base, float)
    e1, e2 = em.frame(a)
    r = 17 / math.sqrt(3)
    face = lathe(base, a, [(0, 14), (3, 14), (4, 13), (4, 9.6)], 32)
    well = lathe(base + a * 4, -a, [(0, r), (7, r)], 6)
    n = well[1] * -1
    return em.merge([face, em.orient(well[0], n, np.asarray(well[2]).reshape(-1, 3)), em.disc(base - a * 3, a, r, 6)])


def carrier():
    """The gear carrier and the gearshift housing in front of it, with their nuts."""
    a, b = [], []
    x0, x1 = CARRIER_X, SHIFT_X
    lobes = [(s * q[0], q[1], (*q, 11)[2]) for q in CARRIER_NUTS + CARRIER_CORNERS for s in (1, -1)]
    a.append(plate(lobes, (x0 + 0.8, 0, 0), X, Y, 10.2, 1.2))
    small = [(s * y, z, 10) for y, z in SHIFT_NUTS for s in (1, -1)]
    big = polar(rounded([(82, 72, 26), (82, -132, 26), (-82, -132, 26), (-82, 72, 26)], 8))
    end = polar(rounded([(58, 62, 24), (58, -104, 24), (-58, -104, 24), (-58, 62, 24)], 8))
    a.append(skin([round_x(x0 + 8 + 30 * s, big + (end - big) * s ** 1.4) for s in np.linspace(0, 1, 9)]))
    a.append(ring(round_x(x0 + 38, end), round_x(x0 + 38, 2), X))
    a.append(plate(small, (x1 - 10, 0, 0), X, Y, 10))
    for y, z in ((0, 70), (0, -128), (76, -66), (-76, -66), (74, 6), (-74, 6)):
        d = em.unit([0.0, y, z])
        a.append(gusset([(x0 + 6, -16, 0), (x0 + 6, 8, 2), (x1 - 8, -4, 2), (x1 - 8, -22, 0)], X, d, (0, y, z), 6))
    b.append(plate(small, (x1 + 0.8, 0, 0), X, Y, 9.2, 1.2))
    nose = polar(rounded([(54, 58, 20), (54, -96, 20), (-54, -96, 20), (-54, 58, 20)], 8))
    tip = polar(rounded([(26, 50, 16), (30, -22, 16), (-30, -22, 16), (-26, 50, 16)], 8))
    rows = [round_x(x1 + 8 + 30 * s, nose + (tip - nose) * s ** 1.3) for s in np.linspace(0, 1, 11)]
    rows.append(round_x(x1 + 41, tip - 4))
    b += [skin(rows), em.merge([ring(rows[-1], round_x(x1 + 41, 2), X)])]
    # The shift rod's tube, stepped, with webs onto the housing.
    b.append(lathe((x1 + 30, 0, 22), X, [(0, 23), (62, 23), (65, 20), (65, 17), (106, 17), (108, 15.5), (108, 9.5), (90, 9.5)], 32))
    b.append(gusset([(x1 + 9, 54, 0), (x1 + 9, 62, 3), (x1 + 88, 41, 3), (x1 + 88, 30, 0)], X, Z, (0, 0, 0), 7))
    for s in (1, -1):
        b.append(gusset([(x1 + 9, 40, 0), (x1 + 9, 56, 3), (x1 + 80, 21, 3), (x1 + 80, 12, 0)], X, s * Y, (0, 0, 22), 7))
    # The web under the nose with the front mount's plate.
    b.append(gusset([(x1 + 6, -40, 0), (x1 + 6, -100, 4), (MOUNT_X - 32, -112, 4), (MOUNT_X - 32, -26, 4)], X, Z, (0, 0, 0), 12))
    b.append(slab(rect(-46, 46, -112, -36, 10), (0, 0, 0), Y, Z, MOUNT_X - 40, MOUNT_X - 30, 1.5, 1.5))
    for s in (1, -1):
        b.append(gusset([(x1 + 6, -52, 0), (x1 + 6, -92, 4), (MOUNT_X - 36, -98, 2), (MOUNT_X - 36, -48, 2)], X, Z, (0, s * 32, 0), 7))
    nuts = [nut((x0 + 11, s * y, z), X, 13, 6.5, 6) for y, z in CARRIER_NUTS for s in (1, -1)]
    nuts += [nut((x1 + 10, s * y, z), X, 11, 5.5, 5) for y, z in SHIFT_NUTS for s in (1, -1)]
    return a, b, nuts


def front_mount():
    """The front rubber mount: a block between two plates, and its nuts on the web."""
    x = MOUNT_X
    metal = [slab(rect(-50, 50, -116, -32, 14), (0, 0, 0), Y, Z, x - 29.5, x - 25, 1, 1),
             slab(rect(-62, 62, -108, -40, 32), (0, 0, 0), Y, Z, x - 4, x, 1, 1)]
    rubber = [slab(rect(-44, 44, -110, -38, 12), (0, 0, 0), Y, Z, x - 25.2, x - 3.8)]
    nuts = [nut((x - 40, s * 18, -98), -X, 15, 7, 6) for s in (1, -1)]
    nuts += [bar((x - 1, s * 51, -74), X, 5, 22, 14, 1) for s in (1, -1)]
    return metal, rubber, nuts


def final_drive_cover(s):
    """A ribbed cover over the final drive, with its eight nuts; the clutch cable's lug is on the left one."""
    ax, az = AXLE
    c = np.array([ax, 0.0, az])
    a = s * Y
    R = DRIVE_R
    body = [lathe(c, a, [(DRIVE_Y + 0.2, R - 1), (DRIVE_Y + 1.2, R), (95, R), (97, R - 2), (97, 88), (94, 84), (96, 74), (101, 68),
                         (109, 66), (111, 64), (111, 30)], 72)]
    nuts = []
    for k in range(8):
        t = math.radians(22.5 + 45 * k)
        d = np.array([math.cos(t), 0, math.sin(t)])
        body.append(lathe(c + d * 93, a, [(90, 11.5), (100, 11.5), (101.5, 10), (101.5, 0)], 20))
        nuts.append(nut(c + d * 93 + a * 101.5, a, 13, 6.5, 5))
    for k in range(16):
        t = math.radians(22.5 * k)
        d = np.array([math.cos(t), 0, math.sin(t)])
        far = 82 if k % 2 else 99
        body.append(gusset([(60, 92, 0), (60, 108, 1), (70, 107, 2), (far, 98.5 if k % 2 == 0 else 100, 2), (far, 92, 0)], d, a, c, 5.5))
    if s > 0:
        body.append(plate([(72, -78, 12), (96, -106, 12), (56, -84, 8)], c + a * 91, a, X, 9))
    return body, nuts


def axle_tube(s, short=0.0):
    """A swinging axle tube: its retainer on the cover, the boot, the tube, the wheel bearing's
    housing. `short` comes out of the tube and the shaft past the boot."""
    ax, az = AXLE
    c = np.array([ax, 0.0, az])
    a = s * Y
    e = c - a * short           # what the outer end is measured from
    out = {}
    six = [(56 * math.cos(math.radians(60 * k + 30)), 56 * math.sin(math.radians(60 * k + 30)), 10) for k in range(6)]
    out["retainer"] = [plate(six, c + a * 111.8, a, X, 6, 1),
                       lathe(c, a, [(116, 52), (120, 51), (126, 46), (131, 44), (152, 44), (152, 40), (140, 40)], 48)]
    out["retainer_nuts"] = [nut(c + a * 117.8 + np.array([p, 0, q]), a, 13, 6.5, 4) for p, q, _ in six]
    # The boot: a cuff on the retainer, three folds, a cuff on the tube, the seam it is split along.
    prof = [(136, 44.3), (136, 47.5), (156, 47.5), (160, 46), (164, 41), (168, 40), (174, 46), (180, 49), (186, 46), (191, 38.5), (196, 37.5),
            (202, 42), (208, 45), (214, 42), (219, 35.5), (224, 34.5), (229, 38), (235, 40), (241, 37), (246, 31.5), (250, 30.5), (270, 30.5), (270, 27.3)]
    out["boot"] = [lathe(c, a, prof, 40, smooth=True)]
    back = -X if s > 0 else -X
    seam = [(136, 40), (136, 56, 3), (176, 57, 3), (246, 41, 3), (270, 38, 3), (270, 28)]
    out["boot"].append(slab(rounded([(p[0], p[1], p[2] if len(p) > 2 else 0) for p in seam], 3), c, a, back, -5, 5, 1, 1, 2))
    screws = [bar(c + a * h + back * r - s * Z * 6 * 1.0, s * Z, 3.2, 12.4, 10) for h, r in ((166, 52.5), (188, 49.5), (210, 44.8), (232, 40), (254, 36))]
    out["clamps"] = [lathe(c, a, [(141, 47), (141, 48.6), (150, 48.6), (150, 47)], 40),
                     lathe(c, a, [(256, 30), (256, 31.8), (264, 31.8), (264, 30)], 40)] + screws
    for h, r in ((145.5, 48), (260, 31.5)):
        out["clamps"] += [bar(c + a * h + Z * (r + 3.5) - X * 9, X, 3.2, 18, 10), hexagon(c + a * h + Z * (r + 3.5) - X * 9, -X, 7, 4)]
    # The tube's inner end is a bell mouth that swings on the cover, the axle's flat end in it.
    out["tube"] = [lathe(c, a, [(121, 35), (124, 36), (128, 33), (136, 28.5), (146, 27), (505 - short, 27)], 32),
                   lathe(c, -a, [(-400 + short, 24), (-146, 24), (-136, 25.5), (-128, 30), (-121, 35)], 32), lathe(e, a, [(498, 27.5), (498, 33), (512, 35)], 32)]
    # The bearing's housing: square in front of the wheel, a flange for the spring plate, the shock absorber's lug.
    h = [lathe(e, a, [(500, 35), (524, 37), (536, 46), (572, 46)], 40),
         plate([(p * 42, q * 42, 13) for p in (1, -1) for q in (1, -1)], e + a * 560, a, X, 14, 1.5),
         plate([(34, 38, 14), (34, -38, 14), (62, 34, 12), (62, -34, 12), (0, 40, 8), (0, -40, 8)], e + a * 518, a, X, 11, 1.5)]
    for dy in (522.0, 552.0):
        h.append(plate([(-20, 30 * s, 14), (-34, 92 * s, 13)], e + a * dy, a, X, 9, 1.5))
    out["housing"] = h
    out["bearing_cap"] = [plate([(p * 42, q * 42, 13) for p in (1, -1) for q in (1, -1)], e + a * 574.8, a, X, 6, 1),
                          lathe(e, a, [(580, 46), (590, 45), (592, 43), (592, 27), (584, 26)], 40)]
    out["nuts"] = [hexagon(e + a * 580.8 + np.array([p * 42, 0, q * 42]), a, 14, 6) for p in (1, -1) for q in (1, -1)]
    out["shaft"] = [lathe(c, a, [(128, 0), (128, 14), (300, 14)], 24),
                    slab(rounded([(118.6, -17, 3), (118.6, 17, 3), (124, 17, 4), (134, 12, 4), (134, -12, 4), (124, -17, 4)], 3), c, a, X, -5, 5, 1, 1, 2),
                    lathe(e, a, [(560, 24), (598, 24), (600, 22), (600, 17), (640, 17), (640, 12), (662, 12), (664, 10.5), (664, 0)], 32)]
    for k in range(24):
        t = 2 * math.pi * k / 24
        d = np.array([math.cos(t), 0, math.sin(t)])
        out["shaft"].append(gusset([(601, 15, 0), (601, 18.6, 0.5), (639, 18.6, 0.5), (639, 15, 0)], a, d, e, 2.2))
    return out


def clutch_release():
    """In the housing the input shaft and the release bearing on its fork, the cross shaft over them;
    outside on the left the lever, the cable and its bracket."""
    x, z = 228.0, 54.0
    seat = lathe((217, 0, 0), -X, [(-6, 52), (0, 52), (2, 50), (2, 34), (6, 32), (6, 14)], 48)
    studs = [nut((215, 43 * math.cos(math.radians(d)), 43 * math.sin(math.radians(d))), -X, 11, 5, 4) for d in (215, 270, 325)]
    shaft = [lathe((222, 0, 0), -X, [(0, 13), (10, 13), (11, 11.5), (31, 11.5), (32, 8), (40.5, 8), (41.5, 7), (41.5, 0)], 28)]
    for k in range(22):
        t = 2 * math.pi * k / 22
        shaft.append(gusset([(191, 10, 0), (191, 12.8, 0.4), (210, 12.8, 0.4), (210, 10, 0)], X, (0, math.cos(t), math.sin(t)), (0, 0, 0), 1.7))
    bearing = [lathe((206, 0, 0), -X, [(0, 17), (0, 31), (4, 33), (10, 33), (11, 30), (11, 19), (10, 17), (0, 17)], 40)]
    fork = [bar((x - 9, -84, z), Y, 9, 202, 20, 1)]
    for s in (1, -1):
        fork.append(gusset([(z + 11, -6, 5), (z + 11, 6, 5), (0, 9, 4), (-9, 7, 4), (-9, -5, 4)], Z, X, (207, s * 36.5, 0), 5))
        fork.append(bar((205, s * 31, 0), s * Y, 5, 11, 14))
    lever = [lathe((x - 9, 112, z), Y, [(0, 0), (0, 13), (14, 13), (14, 0)], 24),
             plate([(0, 0, 13), (-6, 66, 9)], (x - 9, 122, z), -Y, X, 7, 1)]
    boss = [lathe((x - 9, 60, z), Y, [(0, 21), (44, 21), (47, 18), (47, 0)], 28)]
    tip, eye = np.array([x - 15, 118.5, z + 66]), np.array([AXLE[0] + 96, 118.5, AXLE[1] + 146])
    d = em.unit(eye - tip)
    cable = [pipe([tip - d * 26, eye], 2.6, 10), bar(tip - d * 26, d, 4.5, 16, 12), hexagon(tip - d * 12, d, 13, 7)]
    # The cable's tube bows down from its bracket and forward into the tunnel.
    path = droop(eye, d, np.array([760.0, 52.0, -20.0]), em.unit([-1.0, 0.45, 0.3]), 150)
    conduit = [pipe(path, 7.5, 14), bar(eye - d * 4, d, 10.5, 24, 20, 1)]
    k = np.array([AXLE[0] + 84, 100.0, AXLE[1] + 92])
    bracket = [gusset([(-24, -18, 7), (24, -4, 7), (22, 46, 8), (4, 50, 8)], X, Z, k + [0, 3, 0], 5),
               bar(eye + d * 2, d, 14, 10, 20, 1)]
    bolts = [hexagon((AXLE[0] + 72, 105.5, AXLE[1] + 84), Y, 13, 5), hexagon((AXLE[0] + 96, 105.5, AXLE[1] + 100), Y, 13, 5)]
    return {"input_seat": [seat], "input_studs": studs, "input_shaft": shaft, "release_bearing": bearing,
            "clutch_fork": fork, "clutch_lever": lever, "clutch_boss": boss, "clutch_cable": cable + bracket + bolts, "clutch_conduit": conduit}


def starter():
    """The starter up on the right, its solenoid over it."""
    y, z = STARTER
    sy, sz = y - 30.0, z + 59.0
    x = BELL_X[1] + 12
    # The housing's nose for it: outside the flywheel only its outer part shows.
    rim = [(y + 40 * math.cos(t), z + 40 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
    rim = [q if math.hypot(*q) > 154 else tuple(np.array(q) * 154 / math.hypot(*q)) for q in rim]
    d = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nose = [slab((np.array(rim), np.c_[d[:, 1], -d[:, 0]]), (0, 0, 0), Y, Z, BELL_X[1] - 1, x - 0.2, 0, 1, caps=(False, True))]
    teeth = [(r * math.cos(2 * math.pi * (k + q) / 9), r * math.sin(2 * math.pi * (k + q) / 9), 0.6)
             for k in range(9) for q, r in ((0.0, 8.5), (0.22, 11.5), (0.42, 11.5), (0.64, 8.5))]
    pinion = [slab(rounded(teeth, 2), (0, y, z), Y, Z, 182.5, 193, 1, 0, 2)]
    flange = [plate([(0, 0, 42), (-99.0 - y, 110 - z, 14), (-26, -40, 13)], (x, y, z), X, Y, 9, 1.2),
              lathe((x, y, z), X, [(8, 36), (28, 36), (34, 38.5)], 40)]
    flange.append(gusset([(0, -14, 0), (62, -14, 0), (62, 14, 0), (0, 14, 0)], em.unit([0, sy - y, sz - z]),
                         np.cross(X, em.unit([0, sy - y, sz - z])), (x + 23, y, z), 20))
    motor = [lathe((x, y, z), X, [(33, 37), (34, 38.5), (150, 38.5), (152, 37)], 40),
             lathe((x, y, z), X, [(151, 36), (152, 38), (172, 38), (177, 34), (178, 16), (184, 14), (185, 12), (185, 0)], 40),
             lathe((x + 11, sy, sz), X, [(0, 0), (0, 24), (2, 26.5), (20, 26.5), (21, 25), (89, 25), (89, 0)], 36)]
    cap = [lathe((x + 100, sy, sz), X, [(0, 25), (14, 23), (18, 19), (18, 0)], 28)]
    posts = [hexagon((x + 118, sy + dy, sz + dz), X, 11, 5) for dy, dz in ((-9, 7), (9, 7))]
    posts += [bar((x + 118, sy + dy, sz + dz), X, 3.2, 14, 12) for dy, dz in ((-9, 7), (9, 7))]
    for t in (0.6, 2.2):        # the through bolts' heads
        posts.append(hexagon((x + 177, y + 27 * math.cos(t), z + 27 * math.sin(t)), X, 8, 5))
    posts.append(nut((x + 9, y - 26, z - 40), X, 17, 8, 6))
    strap = pipe(fillet_path([(x + 128, sy + 9, sz + 7), (x + 134, sy + 9, sz + 7), (x + 140, y - 6, z + 48), (x + 150, y - 2, z + 36)], 6, 5), 3.2, 10)
    return {"starter_nose": nose, "starter_pinion": pinion, "starter_flange": flange, "starter_motor": motor, "starter_cap": cap, "starter_hardware": posts, "starter_lead": [strap]}


def cradle():
    """The rear mount: a strap under the housing between the frame's horns, on two rubber blocks."""
    x0, x1 = 205.0, 245.0
    path = path2([(-204, 2), (-204, -34), (-150, -128), (-74, -182), (74, -182), (150, -128), (204, -34), (204, 2)],
                 20, 8)
    strap = [sheet(path, (0, 0, 0), Y, Z, x0, x1, 5.0)]
    rubber, bolts, ears = [], [], []
    for s in (1, -1):
        u = em.unit(np.array([0, 54.0 * s, 94.0]))          # along the strap where the block lies on it
        w = np.cross(X, u) * s                              # in toward the housing
        w = w if w @ np.array([0, -s, 1.0]) > 0 else -w
        c = np.array([(x0 + x1) / 2, s * 169.5, -94.0]) + w * 3.0
        v = np.cross(w, X)
        rubber.append(slab(rect(-19, 19, -30, 30, 6), c, X, np.cross(w, X), 0, 24, 1, 1))
        strap.append(slab(rect(-19, 19, -33, 33, 5), c + w * 24, X, v, 0, 4, 0.8, 0.8))
        # The housing's ear it bolts to, out from the rim.
        ears.append(slab(rect(BELL_X[1] - 4 - c[0], 20, -30, 30, 6), c + w * 28.2, X, v, 0, 9, 1.5, 1.5))
        for k in (-20, 20):
            bolts.append(hexagon(c + v * k - w * 7, -w, 13, 6))
        bolts += [hexagon((x, s * 206.5, -14), s * Y, 17, 8) for x in ((x0 + x1) / 2,)]
    return strap, rubber, bolts, ears


def transaxle(short=0.0):
    """{name: mesh} in millimeters: the gearbox alone, in the engine's frame, bolted to its flange."""
    bosses, bell_nuts = bell_bolts()
    gears, shift, nuts = carrier()
    mount_metal, mount_rubber, mount_nuts = front_mount()
    strap, blocks, strap_bolts, ears = cradle()
    ax, az = AXLE
    clutch = clutch_release()
    out = {
        "transaxle_case": em.merge(housing() + bosses + ears + gear_case() + clutch.pop("clutch_boss") + clutch.pop("input_seat")),
        "transaxle_carrier": em.merge(gears),
        "transaxle_nose": em.merge(shift),
        "transaxle_nuts": em.merge(nuts + clutch.pop("input_studs")),
        "transaxle_bell_nuts_left": em.merge(bell_nuts[1]),
        "transaxle_bell_nuts_right": em.merge(bell_nuts[-1]),
        "transaxle_plugs": em.merge([plug((478, 92, -62), Y), plug((478, 0, -145), -Z), plug((ax, 0, az - 103), -Z)]),
        "transaxle_mount_plates": em.merge(mount_metal),
        "transaxle_mount_rubber": em.merge(mount_rubber),
        "transaxle_mount_nuts": em.merge(mount_nuts),
        "transaxle_cradle_strap": em.merge(strap),
        "transaxle_cradle_rubber": em.merge(blocks),
        "transaxle_cradle_bolts": em.merge(strap_bolts),
        "transaxle_shift_rod": em.merge([bar((SHIFT_X + 100, 0, 22), X, 9, 44, 20, 1.5)]),
    }
    for name, parts in {**clutch, **starter()}.items():
        out[f"transaxle_{name}"] = em.merge(parts)
    for s, side in ((1, "left"), (-1, "right")):
        body, cover_nuts = final_drive_cover(s)
        out[f"transaxle_cover_{side}"] = em.merge(body)
        out[f"transaxle_cover_nuts_{side}"] = em.merge(cover_nuts)
        out[f"transaxle_cover_hole_{side}"] = em.disc((ax, s * 110.0, az), s * Y, 30.5, 32)
        for name, parts in axle_tube(s, short).items():
            out[f"axle_{name}_{side}"] = em.merge(parts)
    return out


def build(bare=False, dressed=dress):
    """{name: mesh} in millimeters: the bare engine, and its dress unless `bare`."""
    out = {} if bare else dressed()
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


def pancake():
    """The engine with the Type 3's flat cooling."""
    import vw_pancake
    return build(dressed=vw_pancake.dress)


def flat_stinger():
    import vw_pancake
    return stinger(vw_pancake.header, vw_pancake.STINGER, 0.0)


def flat_muffler():
    import vw_pancake
    return muffler(vw_pancake.header, vw_pancake.CANISTER)


def finish_for(name):
    for prefix, material in FINISHES:
        if name.startswith(prefix):
            return material
    sys.exit(f"no finish for {name}")


# Parts whose GLB is lightened, and how far that may move a surface, in mm: a body this size
# or larger by all of it, a smaller one by as much less, down to a share of it.
LIGHT = ("pancake", "transaxle-short")
LIGHT_MM, LIGHT_SIZE, LIGHT_SHARE = 0.35, 120.0, 0.35


def lighter(meshes):
    """{name: mesh} the same, in fewer triangles."""
    from syrena_light import lighten
    pieces = [(p[i.reshape(-1, 3)] * 0.001, n[i.reshape(-1, 3)],
               float(np.clip(np.ptp(p, axis=0).max() / LIGHT_SIZE, LIGHT_SHARE, 1.0))) for p, n, i in meshes.values()]
    out = {}
    for name, (tris, nrm) in zip(meshes, lighten(pieces, LIGHT_MM * 0.001, shading=True)):
        # One vertex for the corners that share a place and a normal.
        corners = np.c_[tris.reshape(-1, 3) * 1000, nrm.reshape(-1, 3)]
        _, first, index = np.unique(corners.round(4), axis=0, return_index=True, return_inverse=True)
        out[name] = (corners[first, :3], corners[first, 3:], index.reshape(-1).astype(meshes[name][2].dtype))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="engine", choices=tuple(STEMS),
                    help="the engine in its stock dress (default), or one other part alone")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc); 'none' skips it")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--bare", action="store_true", help="only the bare engine")
    ap.add_argument("--full", action="store_true", help="every triangle in the mesh, for a part that is lightened")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    args = ap.parse_args()
    stem = STEMS[args.what]
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", stem + ".glb"))
    alone = {"pancake": pancake, "kadrons": kadrons, "transaxle": transaxle, "transaxle-short": lambda: transaxle(SHORT), "idas": idas, "covers": covers, "stinger": stinger, "muffler": muffler,
             "flat-stinger": flat_stinger, "flat-muffler": flat_muffler,
             "distributor": distributor_009, "bigbore88": lambda: big_bore(88.0), "bigbore94": lambda: big_bore(94.0)}
    meshes = alone.get(args.what, lambda: build(args.bare))()
    shown = lighter(meshes) if args.what in LIGHT and not args.full else meshes
    parts = [(name, p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36]), n, i, finish_for(name))
             for name, (p, n, i) in shown.items()]
    write_glb(glb, parts)
    allp = np.concatenate([p for p, *_ in meshes.values()])
    print(f"{glb}: {len(parts)} bodies, {sum(len(i) for *_, i, _ in parts) // 3} triangles, "
          f"{np.round(allp.min(axis=0)).tolist()} to {np.round(allp.max(axis=0)).tolist()} mm")
    if args.sc != "none":
        sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", stem + ".sc"))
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
