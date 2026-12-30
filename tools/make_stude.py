#!/usr/bin/env python3
"""Build a Studebaker V8 (the R4, 304.5 cubic inches, a plain 289 or the 232) in SolidCraft and export it as a game GLB.

    python3 tools/make_stude.py
    python3 tools/make_stude.py --engine 289
    python3 tools/make_stude.py --engine 232

The 232, 259, 289 and the R4 share one deck, 10.06 in from the crank, and one bore spacing, 4.5 in:
they differ in the bore and stroke, so one block and one pair of heads stand for all of them. This
is the R4 of 1964, the 289 bored out to 304.5 with two four-barrels and no supercharger: red block,
heads and pan, chrome valve covers and valley cover, an aluminum intake, one round polished air
cleaner over both carburetors.

The 289 is the four-barrel one of the 1963-64 Lark and Hawk: all black, one filler cap on each valve
cover, an iron intake for one carburetor under a closed air cleaner with a snout, short exhaust
manifolds, a vacuum advance on the distributor, a four-blade fan with no clutch, the hose from the
valley cover to the carburetor. The 232 is the first of them, as the 1951 Commander had it: olive
drab with black valve covers, a Stromberg two-barrel (stromberg.py) under an oil bath air cleaner
that stands behind it on the right, a generator, the oil filler at the front of the valley, a road
draft tube down the back, no oil filter. use() changes the numbers and parts that differ.

The numbers are Studebaker's where it gives them; the heads and intake are scaled by the bore
spacing from straight-on photos (reference/parts/studebaker-v8/; notes.md there says which one
covers what). It has:

  block         one outline across the engine, the deck with its 18 head bolts a side, six round
                each bore; core plugs, mounts, the bellhousing flange, the chrome cover that shuts
                the valley
  heads         one casting for both sides, turned end for end: the ledge with the plugs, three
                exhaust ports (the middle two cylinders share one), the intake's faces leaning out,
                the pocket for the rocker gear
  valve covers  chrome, two breather caps and two bolts on each
  intake        aluminum: a pair of ports at each end and the heat crossover between, two pads
  distributor   upright at the back of the valley, with two breaker points and no vacuum advance
  front         the round gear cover (the camshaft is driven by gears), the cast water manifold
                across both heads with the pump in it, three-groove pulleys, the five-blade fan on
                its clutch, the alternator at the right, the fuel pump at the left
  bottom        the pan with its sump behind the middle, the oil filter and filler tube at the
                right rear, the starter at the left rear, the flywheel
  manifolds     cast, three flanges into one two-bolt outlet pointing down

The carburetors are a part of their own, afb.py's; carb_places() has where the two stand.

The castings are blended solids (castings.py) put into the design as meshes; the machined faces,
bolts and turned parts are drawn. To change the engine, change the numbers and run it again. Writes
resources/engines/engine-studebaker.sc and assets/parts/engine-studebaker.glb, or
engine-studebaker-289 and engine-studebaker-232. Needs SolidCraft's
command line and Blender.

The design is in inches with the crank on the X axis: +X toward the back of the car, +Y to its
right, +Z up, the block's middle on X = 0. The GLB is in the frame of the other engine models
(engine_assembly.gd): engine units of 0.22 m, the crank at Z -0.36. Node names follow
make_fe.py's, +1 the right bank and -1 the left.
"""
import argparse
import json
import math
import os
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_flathead import (  # noqa: E402
    BLACK, CAST_ALUMINUM, CAST_IRON, MACHINED, MM, PORCELAIN, RUBBER, S45, STEEL, ZINC, crease_normals, inch,
    read_tris, skp)
from make_sbc import CHROME, FILTER_CAN, SBC, ccw, hose_neck, p3, unit, v3  # noqa: E402
from make_sbf import grooves  # noqa: E402
from make_bbc import pan_section  # noqa: E402
from make_wedge import GLOSS_BLACK  # noqa: E402
from make_vw import BRASS, POLISHED, mat  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
from headers import wrap, wrapped  # noqa: E402
import castings as ca  # noqa: E402
import engine_meshes as em  # noqa: E402
import make_fe  # noqa: E402
import make_wedge  # noqa: E402
import afb  # noqa: E402
import stromberg  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Studebaker's: crank to deck and to the camshaft; each size's bore, stroke and rod.
DECK = 10.06
CAM_Z = 4.6287
SIZES = {"232": (3.375, 3.25, 6.625), "259": (3.5625, 3.25, 6.625), "289": (3.5625, 3.625, 6.625),
         "304": (3.65625, 3.625, 6.625)}
SIZE = "304"

# The deck and head. x is along a bank from its middle, a in across the deck from its outer edge,
# h up off it. The bolts and holes are off the head gasket's photo, 81 pixels to the inch.
BORE_X = [-6.75, -2.25, 2.25, 6.75]
BORE_A = 2.79
HEAD_W = 6.95
HEAD_HALF = 9.72
BANK_SHIFT = 0.49       # number 1, on the left, is ahead: the right bank sits this far back, the left ahead
HEAD_BOLTS_OUT = [(x, 0.24) for x in (-7.35, -1.65, 1.65, 7.35)]     # (x, a), in the bosses by the ports
HEAD_BOLTS_LEDGE = [(x, 1.39) for x in (-9.03, -4.54, 0.0, 4.54, 9.03)]
HEAD_BOLTS_IN = [(x, 4.17) for x in (-8.9, -4.57, 0.0, 4.57, 8.9)] + [(x, 5.57) for x in (-6.89, -2.25, 2.25, 6.89)]
PUSHROD_X = [-7.7, -6.09, -3.1, -1.41, 1.41, 3.1, 6.09, 7.7]
PUSHROD_A = 6.07
DECK_HOLES = ([(x, a, 0.22) for x, a in HEAD_BOLTS_OUT + HEAD_BOLTS_LEDGE + HEAD_BOLTS_IN] +
              [(x, PUSHROD_A, 0.29) for x in PUSHROD_X] +
              [(x, a, r) for sx in (-1, 1) for x, a, r in ((sx * 8.25, 0.78, 0.17), (sx * 5.63, 0.67, 0.18), (sx * 3.41, 0.64, 0.18), (sx * 9.2, 3.27, 0.17), (sx * 8.32, 4.84, 0.17))])
DECK_PLATE = 0.012
THROWS = [0, 90, 270, 180]

LEDGE_H = 2.1           # the head's outer ledge, its bolts' bosses and the valve cover's rail over it
BOSS_H = 2.875
RAIL_H = 3.5625
RAIL_A = (2.2, 6.95)
POCKET = (2.62, 6.55, 9.3, 1.15)     # under the cover: a from and to, half long, deep
VALVE_X = [-7.7, -5.8, -3.2, -1.3, 1.3, 3.2, 5.8, 7.7]     # E I I E E I I E
VALVE_A = 2.95
PLUG_X = [-6.5, -2.6, 2.6, 6.5]
PLUG = (1.05, 2.0)      # where each comes out (a, h), and its way
PLUG_WAY = (-0.62, 0.785)

# The exhaust: the ports' face stands this far out past the deck's edge; each port's middle x, how
# wide its flange and opening are; h of their middle.
EX_FACE = -0.75
EX_H = 1.72
EX_PORTS = [(-7.85, 1.3, 1.2), (0.0, 1.72, 1.6), (7.85, 1.3, 1.2)]     # (x, the flange's half width, the opening)
EX_HIGH = 1.25          # the openings' height
EX_BOLT = (1.0, 0.56)  # an end flange's two bolts, off its middle: the outer one down, the inner one up; the middle one's are level
EX_MID_BOLT = 1.27

# The intake's face on the head leans out toward its foot. w is down it from the ports' middle.
IN_TOP, IN_FOOT = (7.0, 3.2), (7.72, 0.5)     # (a, h)
IN_MID = (7.36, 1.85)
IN_PORTS = [-5.15, -3.85, 3.85, 5.15]
IN_PORT = (0.5, 0.92)   # half wide, half high
IN_BOLTS = [-6.3, -2.1, 2.1, 6.3]
IN_END = [(2.9, -0.95), (3.2, -1.22), (5.6, -1.22), (6.65, -0.25), (6.65, 0.25), (5.6, 1.22), (3.2, 1.22), (2.9, 0.95)]     # an end flange (x, w)
IN_CENTER = [(-1.62, -0.28), (-0.9, -0.98), (0.9, -0.98), (1.62, -0.28), (1.62, 0.28), (0.9, 0.98), (-0.9, 0.98), (-1.62, 0.28)]
IN_THICK = 0.5

# The block.
BLOCK_FRONT, BLOCK_BACK = -10.4, 10.7
RAIL_Z = -1.6
SKIRT = [(4.55, RAIL_Z), (4.55, 0.7), (5.0, 1.4)]
VALLEY_Z = 8.84
CORE_PLUG_X = [-4.5, 0.0, 4.5]
CORE_PLUG_DOWN = 2.9
MOUNT_X = [-6.6, -4.4]
MOUNT_DOWN = 4.3
BELL_FLANGE = [(7.0, RAIL_Z), (7.5, 0.8), (7.1, 3.7), (5.2, 6.4), (2.4, 7.75)]
BELL_BOSSES = [(6.7, -0.6), (6.55, 3.2), (4.6, 6.0), (1.8, 7.25)]
WATER_PORT = (4.55, 6.2)        # on the block's front (y, z)
HEAD_WATER = (5.45, 2.35)       # and on the heads' ends (a, h)
VALLEY_COVER = (-9.2, 7.35, 3.1)       # from, to, half wide

# Valve covers.
# Its section is off the shop manual's (reference/parts/studebaker-v8/rocker-gear). The bands pressed
# across it are over the rocker gear's four stands, its nuts on the outer two, its caps between.
COVER_SECTION = [(0.02, 0.0), (0.06, 0.6), (0.14, 1.3), (0.24, 2.0), (0.42, 2.5), (0.95, 2.78), (1.9, 2.9), (2.9, 2.88), (3.65, 2.72), (4.2, 2.35), (4.42, 1.7), (4.54, 0.6), (4.6, 0.0)]     # (c, lift)
COVER_HALF = 9.45
COVER_END = 1.15
COVER_BANDS = [-6.75, -2.25, 2.25, 6.75]
CAP_X = {1: (-4.5, 4.5), -1: (-4.5, 4.5)}      # the filler caps on each side
CAP_C = 2.95
COVER_BOLT_X = (-6.75, 6.75)
COVER_BOLT_C = 1.98

# The intake, in the car's frame.
CARB = afb
CARB_X = (-3.85, 3.85)
PAD_TOP = 14.6
PAD_HALF = (3.2, 2.7)
UNDER = 10.55           # the plenum's underside
RUNNER_TOP = [(0.0, 12.15), (0.15, 12.55), (0.5, 13.3), (1.0, 13.7)]
BORE_FOOT = 12.4
DIST = (9.0, 0.0)
DIST_SEAT = 8.95
CLEANER_R = 8.45
# The exhaust manifold, scaled off a photo taken square to its ports, 25.2 pixels to the inch: x, v up
# the ports' face from their middle, out from it. Half the outline of the two arms and the trunk they
# run into, from an arm's end down to the outlet and back up to the crotch between them.
EX_OUTLINE = [(8.45, 0.75), (8.62, -1.0), (8.1, -1.72), (6.6, -1.82), (4.6, -1.84), (3.55, -2.05), (2.75, -2.65), (2.08, -3.75), (1.6, -5.2), (1.33, -6.6),
              (1.27, -9.3), (0.0, -9.3), (0.0, -3.5), (0.5, -2.2), (1.2, -0.95), (1.95, -0.32), (3.0, -0.06), (5.0, 0.0), (6.9, 0.1)]
EX_MID = 1.38           # the arms' middle, out from the face, half as thick as EX_THICK; the trunk leans out below EX_LEAN
EX_THICK = 0.92
EX_LEAN = (-2.5, 0.0276)
EX_FOOT = -8.3
# The middle port's own duct down the outside of them, square, standing proud: (out, v), half wide, half deep.
EX_DUCT = [(0.1, 0.0), (1.15, -0.02), (1.72, -0.4), (1.95, -1.2), (1.98, -3.2), (2.15, -5.2), (2.48, -7.2), (2.75, -8.4)]
EX_DUCT_SIZE = (1.04, 0.82)

# The front.
PUMP = (0.0, 7.7)
FRONT_FACE = -11.05
GEAR_R = 3.9            # the gear cover's, its middle between the crank and the camshaft
GEAR_Z = 2.35
BELT_BACK = -14.7
CRANK_PULLEY_R = 4.0
PUMP_PULLEY_R = 3.35
PUMP_HUB = -17.5
FAN_X = -18.9
FAN_R = 8.6
ALTERNATOR = (9.3, 6.6)
ALT_PULLEY_R = 1.4
FUEL_PUMP = (-11.45, -7.0, 2.2)

# The bottom.
FLYWHEEL = (11.4, 0.9, 6.6)
STARTER = (-7.0, 0.4)
PAN_SECTIONS = [(-10.3, 3.7, -3.2, 0.7), (-9.6, 3.8, -3.6, 0.8), (-4.0, 3.9, -4.0, 0.9), (-2.9, 3.9, -4.9, 1.0), (-1.9, 3.9, -6.5, 1.1), (-0.9, 3.9, -7.2, 1.2), (4.9, 3.9, -7.6, 1.2), (6.6, 3.9, -7.3, 1.2), (7.6, 3.9, -6.2, 1.1), (8.6, 3.9, -4.4, 0.9), (10.2, 3.7, -3.4, 0.8)]
OIL_FILTER = (8.2, 7.6, 1.3)
FILLER_TUBE = [(3.4, 4.7, -0.4), (5.0, 7.6, -0.4), (7.6, 11.0, 0.4), (9.9, 12.7, 3.0), (10.3, 12.8, 6.6), (10.3, 12.8, 9.8), (10.3, 12.8, 12.8)]

# What the 289 has in place of the R4's.
PLAIN = dict(
    ENGINE="289", SIZE="289",
    CAP_X={1: (4.5,), -1: (-4.5,)},     # one stamping turned end for end, so the caps are at opposite ends
    CARB_X=(0.0,), PAD_TOP=13.1, UNDER=9.95, BORE_FOOT=11.2,
    EX_FOOT=-3.75,
)
# Its exhaust manifold, off the factory's photo: (x, out from the ports' face, v up it), and how thick.
EX_ARM = [(7.85, 0.05, 0.0), (7.8, 0.7, -0.05), (7.15, 1.2, -0.35), (5.6, 1.3, -0.55), (3.9, 1.3, -0.7), (2.3, 1.3, -1.2), (1.1, 1.3, -1.95), (0.25, 1.3, -2.95), (0.0, 1.3, -4.1)]
EX_ARM_R = [0.8, 0.8, 0.8, 0.78, 0.84, 0.88, 0.92, 0.98, 1.0]
EX_DROP = [(0.0, 0.05, 0.0), (0.0, 0.7, -0.05), (0.0, 1.4, -0.55), (0.0, 1.7, -1.5), (0.0, 1.55, -2.7), (0.0, 1.3, -4.1)]
EX_DROP_R = [0.84, 0.82, 0.78, 0.76, 0.84, 0.98]
# Its intake: a runner across the engine at each end, a tube curving into it out of the carburetor's pad.
LEG_TOP = [(0.0, 12.15), (0.12, 12.3), (0.28, 12.55), (0.5, 12.6), (0.72, 12.55), (0.88, 12.3), (1.0, 12.15)]
LEG_WIDE = [(0.0, 3.0), (0.5, 2.7), (1.0, 3.0)]
PAD_CASTING = None      # half the size of the casting's own boss where the machined pad is smaller than it
SNOUT = (math.radians(140), 11.4, 1.3)       # the air cleaner's: its way (0 is back), how far out, half thick
PLAIN_CLEANER_R = 6.3
PCV = (6.85, -2.1)      # the vent's elbow on the valley cover

# What the 232 has. Its exhaust manifolds run nearly level.
EARLY = dict(
    ENGINE="232", SIZE="232",
    COVER_BANDS=[], CAP_X={1: (), -1: ()}, COVER_BOLT_X=(-6.75, -2.25, 2.25, 6.75), VALLEY_COVER=(-8.25, 7.35, 3.1),
    CARB=stromberg, CARB_X=(-0.4,), PAD_TOP=13.1, PAD_HALF=(1.3, 2.2), PAD_CASTING=(2.8, 2.6), UNDER=9.95, BORE_FOOT=11.2,
    EX_FOOT=-3.75,
    EX_ARM=[(7.85, 0.05, 0.0), (7.75, 0.7, -0.02), (7.0, 1.15, -0.12), (5.4, 1.22, -0.2), (3.6, 1.22, -0.3), (2.1, 1.22, -0.6), (0.95, 1.25, -1.35), (0.2, 1.3, -2.6), (0.0, 1.3, -4.1)],
    EX_ARM_R=[0.82, 0.8, 0.8, 0.82, 0.88, 0.95, 1.0, 1.05, 1.05],
    EX_DROP=[(0.0, 0.05, 0.0), (0.0, 0.7, -0.02), (0.0, 1.35, -0.45), (0.0, 1.55, -1.4), (0.0, 1.45, -2.7), (0.0, 1.3, -4.1)],
    EX_DROP_R=[0.95, 0.95, 0.95, 0.95, 1.0, 1.05],
    ALTERNATOR=(14.0, 9.4), ALT_PULLEY_R=1.7,
)
OIL_BATH = (3.8, 5.8, 3.7)     # the air cleaner's can: its middle, how big round
OIL_BATH_Z = (13.9, 14.9, 22.0)     # its bottom, where its side starts, its lid
FILLER = (-9.35, 1.4)
DRAFT = (6.9, 1.7)      # the road draft tube's seat on the valley cover
DRAFT_TUBE = [(6.9, 1.7, 9.5), (6.95, 1.95, 9.85), (7.6, 2.85, 10.0), (9.0, 3.3, 10.15), (10.2, 3.4, 11.0), (11.3, 4.5, 11.35), (11.5, 6.8, 11.2), (11.4, 9.4, 10.4), (11.35, 11.2, 7.8), (11.1, 11.5, 4.9), (10.2, 10.4, 1.9), (9.5, 9.2, -1.6), (8.9, 8.6, -7.3)]
CHOKE_TUBE = [(-0.4, -4.0, 18.35), (-0.4, -5.6, 18.5), (-0.4, -8.0, 17.4), (-0.42, -10.7, 15.2), (-0.45, -12.6, 12.6), (-0.49, -13.0, 9.8), (-0.49, -12.6, 7.2), (-0.49, -11.9, 5.6)]

ENGINE = "r4"


def use(engine):
    """Dress the engine as "r4" (as this file stands), "289" or "232"."""
    globals().update({"r4": {}, "289": PLAIN, "232": EARLY}[engine])


RED = mat("studebaker_red", (0.46, 0.012, 0.016), 0.15, 0.36)
FAN_ORANGE = mat("fan_orange", (0.72, 0.12, 0.015), 0.1, 0.4)
STEP = 0.1


# Where things are.

def bank(s):
    """Unit vectors of bank s (+1 right, -1 left) in (y, z): up its axis, out across its deck, in
    across it toward the valley."""
    return np.array([s * S45, S45]), np.array([s * S45, -S45]), np.array([-s * S45, S45])


def deck_edge(s):
    u, out, _ = bank(s)
    return DECK * u + BORE_A * out


def on_head(s, a, h):
    u, _, inn = bank(s)
    return deck_edge(s) + a * inn + h * u


def bank_x(s, x):
    return x + s * BANK_SHIFT


def at_head(s, x, a, h):
    """A point on bank s's head in 3D."""
    return p3(bank_x(s, x), on_head(s, a, h))


IN_DOWN = unit(np.array(IN_FOOT) - np.array(IN_TOP))           # (a, h) down the intake's face
IN_OUT = np.array([-IN_DOWN[1], IN_DOWN[0]])                  # and square out of it


def at_intake(s, x, w, out=0.0):
    """A point on bank s's intake face: x along it, w down it from the ports' middle, out from it."""
    a, h = np.array(IN_MID) + w * IN_DOWN + out * IN_OUT
    return at_head(s, x, a, h)


def head_way(s, da, dh):
    """A direction on bank s's head in 3D."""
    u, _, inn = bank(s)
    return unit(v3(da * inn + dh * u))


def placed(s, mesh):
    """A mesh in the head's own (x, a, h) put on bank s."""
    p, n, i = mesh
    u, inn = v3(bank(s)[0]), v3(bank(s)[2])
    o = p3(bank_x(s, 0.0), deck_edge(s))
    turn = lambda q: q[:, :1] * np.array([1.0, 0, 0]) + q[:, 1:2] * inn + q[:, 2:] * u
    i = np.asarray(i)
    return o + turn(p), turn(n), i.reshape(-1, 3)[:, ::-1].ravel() if s > 0 else i


def carb_places():
    """Where each carburetor's base sits, front to back."""
    return [np.array([x, 0.0, PAD_TOP]) for x in CARB_X]


def both(right):
    return ccw([tuple(map(float, p)) for p in right] + [(-float(y), float(z)) for y, z in reversed(right)])


def grow(ring, by):
    from shapely.geometry import Polygon
    return list(Polygon(ring).buffer(by, join_style=2).exterior.coords)[:-1]


def rounded(ring, r, seg=4):
    from shapely.geometry import Polygon
    return list(Polygon(ring).buffer(-r).buffer(r, quad_segs=seg).simplify(0.004).exterior.coords)[:-1]


# The block.

def outer_wall(s, down):
    a, b = deck_edge(s), np.array([s * SKIRT[-1][0], SKIRT[-1][1]])
    along = unit(b - a)
    n = np.array([along[1], -along[0]])
    return a + down * along, along, n if n[0] * s > 0 else -n


def block(d):
    sk = d.sketch("YZ", "Block", offset=BLOCK_FRONT)
    d.poly(both(SKIRT + [deck_edge(1), on_head(1, HEAD_W, 0.0), (2.95, VALLEY_Z)]))
    d.finish()
    d.extrude(sk, "engine_block", BLOCK_BACK - BLOCK_FRONT)
    sk = d.sketch("YZ", "Bell flange", offset=BLOCK_BACK - 0.5)
    d.poly(both(BELL_FLANGE))
    d.finish()
    d.extrude(sk, "engine_block_bell_flange", 0.52)
    sk = d.sketch("YZ", "Bell bosses", offset=BLOCK_BACK - 0.5)
    for y, z in BELL_BOSSES:
        for side in (1, -1):
            d.circle((side * y, z), 0.42)
    d.finish()
    d.extrude(sk, "engine_block_bell_bosses", 0.3, "negative")
    for s in (1, -1):
        c, along, n = outer_wall(s, CORE_PLUG_DOWN)
        for name, r1, r0, thick in ((f"engine_block_plug_rings_{s}", 1.08, 0.86, 0.13), (f"freeze_plug_{s}", 0.85, 0.0, 0.05)):
            sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), name)
            for x in CORE_PLUG_X:
                d.circle(to2d(p3(bank_x(s, x), c)), r1)
                if r0:
                    d.circle(to2d(p3(bank_x(s, x), c)), r0)
            d.finish()
            d.extrude(sk, name, thick)
        top = outer_wall(s, 0.02)[0]
        for k, x in enumerate((-9.0, -6.75, -2.25, 2.25, 6.75, 9.0)):
            d.cylinder(f"engine_block_ribs_{s} ({10 + k})", p3(bank_x(s, x), top - 0.14 * n), v3(along), 0.75, 1.5)
        c, _, n = outer_wall(s, MOUNT_DOWN)
        for k, x in enumerate(MOUNT_X):
            d.cylinder(f"engine_block_mount_{s} ({10 + k})", p3(x, c - 0.3 * n), v3(n), 1.2, 0.75)
    d.cylinder("engine_block_distributor_boss", (*DIST, VALLEY_Z - 0.05), (0, 0, 1), 2.1, DIST_SEAT - VALLEY_Z + 0.05)
    # The water ports on the front, two bolts to each.
    y, z = WATER_PORT
    for s in (1, -1):
        sk = d.sketch("YZ", f"Water port {s}", offset=BLOCK_FRONT)
        d.c += wrapped([((s * (y + 0.55), z - 0.95), 0.4), ((s * y, z), 0.95), ((s * (y - 0.55), z + 0.95), 0.4)])
        d.finish()
        d.extrude(sk, f"engine_block_water_port_{s}", 0.2, "negative")


def valley_cover(d):
    """The chrome stamping that shuts the valley, raised in its middle, its bolts down the center."""
    x0, x1, half = VALLEY_COVER
    for name, grow_, z0, thick in (("valley_cover", 0.0, VALLEY_Z, 0.09), ("valley_cover_raised", -0.55, VALLEY_Z + 0.05, 0.24)):
        sk = d.sketch("XY", name, offset=z0)
        d.rounded((x0 - grow_, -half - grow_), (x1 + grow_, half + grow_), 0.6 + 0.3 * grow_)
        d.finish()
        d.extrude(sk, name, thick)
    for k, x in enumerate((-7.4, 5.6)):
        sk = d.sketch("XY", f"Valley bolt {k}", offset=VALLEY_Z + 0.29)
        d.hexagon((x, 0.0), 0.56)
        d.finish()
        d.extrude(sk, f"valley_cover_bolts ({10 + k})", 0.28)


def throw_angle(s, i):
    return THROWS[i] - s * 45


def bore_cut():
    _, stroke, rod = SIZES[SIZE]
    return max(em.piston_depth(throw_angle(s, i), stroke, rod) for s in (1, -1) for i in range(4)) + 1.0


def deck(d):
    """The bores cut down each bank, and the machined deck round them with its holes."""
    bore = SIZES[SIZE][0]
    for s in (1, -1):
        u, lift = bank(s)[0], 0.05
        sk, to2d = d.plane(p3(0.0, deck_edge(s) + lift * u), (1, 0, 0), v3(u), f"Bores {s}")
        for x in BORE_X:
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*to2d(at_head(s, x, BORE_A, lift))), radius=round(bore / 2 * MM, 4), sides=36))
        d.finish()
        d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(bore_cut() + lift), direction="negative",
                       operation="cut", targets=["engine_block"], name=f"Bores cut {s}"))
        sk, to2d = d.plane(p3(0.0, deck_edge(s)), (1, 0, 0), v3(u), f"Deck {s}")
        c0, c1 = to2d(at_head(s, -HEAD_HALF, 0.0, 0.0)), to2d(at_head(s, HEAD_HALF, HEAD_W, 0.0))
        d.c.append(cmd("sketch.rectangle.two_point", p0=skp(min(c0[0], c1[0]), min(c0[1], c1[1])), p1=skp(max(c0[0], c1[0]), max(c0[1], c1[1]))))
        for x in BORE_X:
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*to2d(at_head(s, x, BORE_A, 0.0))), radius=round(bore / 2 * MM, 4), sides=36))
        for x, a, r in DECK_HOLES:
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*to2d(at_head(s, x, a, 0.0))), radius=round(r * MM, 4), sides=10))
        d.finish()
        d.extrude(sk, f"engine_block_deck_{s}", DECK_PLATE)


# The heads.

def in_flange(ring, sx=1):
    return [(sx * x, w) for x, w in ring]


def head_field(q):
    """One head in its own frame (x, a, h), without its machined faces."""
    x, a, h = q.T
    ax = np.abs(x)
    body = ca.box(q, (-HEAD_HALF, 0.05, 0.0), (HEAD_HALF, HEAD_W, LEDGE_H), 0.18)
    upper = ca.box(q, (-HEAD_HALF, RAIL_A[0], 0.3), (HEAD_HALF, RAIL_A[1], RAIL_H - 0.03), 0.3)
    solid = ca.smin(body, upper, 0.35)
    # The exhaust ports out past the deck's edge, humped over the ledge.
    for px, half, _ in EX_PORTS:
        solid = ca.smin(solid, ca.box(q, (px - half, EX_FACE + 0.02, 0.35), (px + half, 1.6, 2.72), 0.28), 0.4)
    # The bolts' bosses on the ledge and by the ports.
    for bx, ba in HEAD_BOLTS_OUT + HEAD_BOLTS_LEDGE:
        solid = ca.smin(solid, ca.post(q, (bx, ba, 0.6), (0, 0, 1), 0.5, BOSS_H - 0.62, 0.06, 0.06), 0.3)
    # The plugs' wells, let into the ledge.
    way = unit([0.0, *PLUG_WAY])
    for px in PLUG_X:
        o = np.array([px, *PLUG])
        solid = ca.smin(solid, ca.post(q, o - 1.0 * way, way, 0.72, 1.0, 0.08), 0.3)
        solid = ca.smax(solid, -ca.post(q, o, way, 0.56, 2.0, 0.05, -0.12), 0.1)
    # The intake's faces, leaning out from under the rail.
    w = (a - IN_MID[0]) * IN_DOWN[0] + (h - IN_MID[1]) * IN_DOWN[1]
    out = (a - IN_MID[0]) * IN_OUT[0] + (h - IN_MID[1]) * IN_OUT[1]
    near = np.maximum(out + 0.02, -1.4 - out)
    strip = np.maximum(np.hypot(np.maximum(ax - 6.2, 0), np.maximum(np.abs(w) - 0.05, 0)) - 0.45, near)
    faces = strip
    for ring in (IN_CENTER, IN_END):
        faces = np.minimum(faces, np.maximum(ca.outline(x if ring is IN_CENTER else ax, w, ring), near))
    solid = ca.smin(solid, faces, 0.22)
    # The rocker gear's pocket.
    a0, a1, half, deep = POCKET
    solid = ca.smax(solid, -ca.box(q, (-half, a0, RAIL_H - deep), (half, a1, RAIL_H + 2), 0.35), 0.05)
    return ca.smax(solid, 0.004 - h, 0.02)


def heads(d):
    for s in (1, -1):
        nm, u = f"cylinder_head_{s}", v3(bank(s)[0])
        # The rail the cover sits on.
        o = at_head(s, 0.0, 0.0, RAIL_H - 0.12)
        sk, to2d = d.plane(o, (1, 0, 0), u, f"Rail {s}")
        a0, a1, half, _ = POCKET
        d.rounded(to2d(at_head(s, -HEAD_HALF + 0.08, RAIL_A[0] + 0.05, RAIL_H)), to2d(at_head(s, HEAD_HALF - 0.08, RAIL_A[1] - 0.05, RAIL_H)), 0.6)
        d.rounded(to2d(at_head(s, -half, a0, RAIL_H)), to2d(at_head(s, half, a1, RAIL_H)), 0.4)
        d.finish()
        d.extrude(sk, f"{nm}_rail", 0.12)
        # The faces the manifolds bolt to, their dark ports and holes.
        n = head_way(s, *IN_OUT)
        for k, ring in enumerate((IN_CENTER, IN_END, [(-x, w) for x, w in IN_END])):
            sk, to2d = d.plane(at_intake(s, 0, 0, -0.1), (1, 0, 0), n, f"Intake face {s} {k}")
            d.poly(ccw([to2d(at_intake(s, x, w, -0.1)) for x, w in grow(ring, -0.03)]))
            d.finish()
            d.extrude(sk, f"{nm}_intake_faces ({10 + k})", 0.1)
        n = head_way(s, -1, 0)
        for k, (px, half, _) in enumerate(EX_PORTS):
            sk, to2d = d.plane(at_head(s, px, EX_FACE + 0.1, 0.0), (1, 0, 0), n, f"Exhaust face {s} {k}")
            d.rounded(to2d(at_head(s, px - half + 0.04, EX_FACE + 0.1, 0.42)), to2d(at_head(s, px + half - 0.04, EX_FACE + 0.1, 2.66)), 0.25)
            d.finish()
            d.extrude(sk, f"{nm}_exhaust_faces ({10 + k})", 0.1)
        # The outer head bolts; those under the cover go with the rocker gear.
        turned = [HEAD_BOLTS_LEDGE[0], HEAD_BOLTS_LEDGE[-1]]       # what the hood screen turns
        for name, bolts in ((f"head_bolts_{s}", [b for b in HEAD_BOLTS_OUT + HEAD_BOLTS_LEDGE if b not in turned]), (f"head_bolts_turned_{s}", turned)):
            sk, to2d = d.plane(at_head(s, 0, 0, BOSS_H + 0.08), (1, 0, 0), u, name)
            for x, a in bolts:
                d.hexagon(to2d(at_head(s, x, a, BOSS_H + 0.08)), 0.75)
            d.finish()
            d.extrude(sk, name, 0.36)
        sk, to2d = d.plane(at_head(s, 0, 0, BOSS_H - 0.03), (1, 0, 0), u, f"Washers {s}")
        for x, a in HEAD_BOLTS_OUT + HEAD_BOLTS_LEDGE:
            d.circle(to2d(at_head(s, x, a, BOSS_H)), 0.44)
        d.finish()
        d.extrude(sk, f"head_bolt_washers_{s}", 0.11)
        way = head_way(s, *PLUG_WAY)
        for k, x in enumerate(PLUG_X):
            o = at_head(s, x, *PLUG)
            sk, to2d = d.plane(o, (1, 0, 0), way, f"Plug hex {s} {k}")
            d.hexagon(to2d(o), 0.81)
            d.finish()
            d.extrude(sk, f"spark_plug_base_{s}_{k}", 0.5)
            d.cylinder(f"spark_plug_{s}_{k}", o + 0.5 * way, way, 0.5, 0.95)
            d.cylinder(f"spark_plug_tip_{s}_{k}", o + 1.45 * way, way, 0.25, 0.32)
        # The water ports' plates on both ends; the back ones are shut with a cover.
        for end in (-1, 1):
            c = np.array([*HEAD_WATER])
            sk = d.sketch("YZ", f"Head end {s} {end}", offset=bank_x(s, end * HEAD_HALF) - end * 0.05)
            d.c += wrapped([(tuple(on_head(s, *(c + (0.95, 0.6)))), 0.36), (tuple(on_head(s, *c)), 0.85), (tuple(on_head(s, *(c - (0.95, 0.6)))), 0.36)])
            d.finish()
            d.extrude(sk, f"{nm}_end_plates ({10 + end})", 0.2 if end > 0 else 0.1, "positive" if end > 0 else "negative")
            if end > 0:
                for k, q in enumerate(((0.95, 0.6), (-0.95, -0.6))):
                    d.cylinder(f"{nm}_end_bolts ({10 + k})", p3(bank_x(s, HEAD_HALF) + 0.15, on_head(s, *(c + q))), (1, 0, 0), 0.5, 0.25)


# Valve covers.

def cover_point(s, x, c, lift):
    return at_head(s, x, RAIL_A[0] + 0.04 + c, RAIL_H + 0.1 + lift)


def cover_section(x):
    sec = np.array(COVER_SECTION)
    for _ in range(2):
        cut = [sec[0]]
        for p0, p1 in zip(sec, sec[1:]):
            cut += [p0 * 0.75 + p1 * 0.25, p0 * 0.25 + p1 * 0.75]
        sec = np.array(cut + [sec[-1]])
    mid, high = 2.34, 1.36
    band = sum(math.exp(-((x - b) / 0.2) ** 4) for b in COVER_BANDS)      # the bands pressed across it
    sec = np.array([mid, 0.0]) + (sec - [mid, 0.0]) * (1 + 0.028 * band * np.clip(sec[:, 1:] / high, 0, 1))
    t = float(np.clip((abs(x) - COVER_HALF + COVER_END) / COVER_END, 0.0, 1.0))
    sec[:, 0] = mid + (sec[:, 0] - mid) * (1 - 0.06 * t ** 3)
    sec[:, 1] *= max(1 - t ** 2.6, 0.0) ** (1 / 2.6)
    return sec


def cover_body(s):
    end = COVER_HALF - COVER_END
    roll = [end + COVER_END * math.sin(t) for t in np.linspace(0, math.pi / 2, 12)]
    band = [b + e for b in COVER_BANDS for e in (-0.32, -0.24, -0.17, 0.0, 0.17, 0.24, 0.32)]
    xs = np.unique(np.round([-end, 0.0, *band, *roll, *[-r for r in roll]], 4))
    rows = np.array([[cover_point(s, x, c, lift - 0.01) for c, lift in cover_section(x)] for x in xs])
    m = rows.shape[1]
    tris = np.array([t for i in range(len(rows) - 1) for k in range(m - 1)
                     for t in ([i * m + k, i * m + k + 1, i * m + m + k + 1], [i * m + k, i * m + m + k + 1, i * m + m + k])])
    p = rows.reshape(-1, 3)
    n = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    if n.sum(axis=0) @ v3(bank(s)[0]) < 0:
        tris = tris[:, ::-1]
    return crease_normals(p, tris, 50.0)


def pcv(d):
    """The 289's crankcase vent: an elbow on the valley cover and a valve, a hose up to the carburetor's base (in meshes())."""
    x, y = PCV
    d.cylinder("pcv_seat", (x, y, VALLEY_Z + 0.02), (0, 0, 1), 1.0, 0.32)
    d.cylinder("pcv_elbow", (x, y, VALLEY_Z + 0.3), (0, 0, 1), 0.56, 0.6)
    sk = d.sketch("XY", "PCV valve", offset=VALLEY_Z + 0.9)
    d.hexagon((x, y), 0.72)
    d.finish()
    d.extrude(sk, "pcv_valve", 0.55)
    d.cylinder("pcv_valve (10)", (x, y, VALLEY_Z + 1.45), (0, 0, 1), 0.44, 0.7)


def pcv_hose():
    x, y = PCV
    z = PAD_TOP + 0.38
    path = [(x, y, VALLEY_Z + 1.7), (x + 0.02, y, VALLEY_Z + 2.9), (x - 0.35, y + 0.1, z - 0.35), (x - 1.5, y + 0.6, z + 0.2), (x - 3.0, y + 1.1, z + 0.02), (2.72, -0.85, z)]
    lo, hi = np.min(path, axis=0) - 0.6, np.max(path, axis=0) + 0.6
    return ca.skin(lambda p: ca.tube(p, path, [0.3] * len(path)), lo, hi, 0.07, 700)


def filler_and_draft(d):
    """The 232's oil filler standing at the front of the valley, and the seat its road draft tube
    comes out of at the back, a bolt down through it."""
    x, y = FILLER
    z = VALLEY_Z
    sk = d.sketch("XY", "Filler flange", offset=z)
    d.c += wrapped([((x, y - 1.35), 0.38), ((x, y), 0.98), ((x, y + 1.35), 0.38)])
    d.finish()
    d.extrude(sk, "oil_filler_stand", 0.3)
    o = (x, y, 0.0)
    d.revolve("oil_filler_stand (10)", o, (0, 0, 1), (1, 0, 0), [(z + 0.25, 0.0), (z + 0.25, 0.9), (z + 0.5, 0.78), (z + 5.9, 0.74), (z + 5.95, 0.98), (z + 6.15, 0.98), (z + 6.2, 0.74), (z + 6.9, 0.74), (z + 6.9, 0.0)])
    d.revolve("oil_filler_cap", o, (0, 0, 1), (1, 0, 0), [(z + 6.75, 0.0), (z + 6.75, 1.25), (z + 6.85, 1.32), (z + 8.2, 1.3), (z + 8.42, 1.18), (z + 8.52, 0.95), (z + 8.55, 0.0)])
    for k, e in enumerate((1, -1)):
        sk = d.sketch("XY", f"Filler bolt {k}", offset=z + 0.3)
        d.hexagon((x, y + e * 1.35), 0.5)
        d.finish()
        d.extrude(sk, f"oil_filler_bolts ({10 + k})", 0.25)
    x, y = DRAFT
    d.revolve("draft_seat", (x, y, 0.0), (0, 0, 1), (1, 0, 0), [(z + 0.02, 0.0), (z + 0.02, 0.75), (z + 0.12, 0.75), (z + 0.15, 0.58), (z + 0.75, 0.55), (z + 0.75, 0.0)])


def valve_covers(d):
    for s in (1, -1):
        u = v3(bank(s)[0])
        sk, to2d = d.plane(cover_point(s, 0, 0, -0.1), (1, 0, 0), u, f"Cover flange {s}")
        d.rounded(to2d(cover_point(s, -9.78, -0.22, -0.1)), to2d(cover_point(s, 9.78, 4.9, -0.1)), 0.75)
        d.finish()
        d.extrude(sk, f"valve_cover_{s}", 0.12)
        for i, x in enumerate(COVER_BOLT_X):
            o = cover_point(s, x, COVER_BOLT_C, 2.82)
            d.cylinder(f"valve_cover_bolt_seats_{s} ({10 + i})", o - 0.15 * u, u, 1.0, 0.3)
            sk, to2d = d.plane(o + 0.15 * u, (1, 0, 0), u, f"Cover bolt {s} {i}")
            d.hexagon(to2d(o), 0.5)
            d.finish()
            d.extrude(sk, f"valve_bolt_{s}_{i}", 0.3)
        for k, x in enumerate(CAP_X[s]):
            o = cover_point(s, x, CAP_C, 2.72)
            for name, prof in ((f"oil_filler_cap_{s}_{k}", [(0.05, 0.0), (0.05, 0.85), (0.3, 0.9), (0.3, 1.2), (0.78, 1.22), (0.78, 0.0)]),
                               (f"oil_filler_top_{s}_{k}", [(0.8, 0.0), (0.8, 1.24), (1.45, 1.24), (1.62, 1.14), (1.68, 0.95), (1.68, 0.0)])):
                d.revolve(name, o, u, (1, 0, 0), prof)


# The intake.

def pad_ring(cx, by=0.0, half=None):
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    hx, hy = half or PAD_HALF
    ears = [Point(math.copysign(hx - 0.3, x), math.copysign(hy - 0.2, y)).buffer(0.42) for x, y in CARB.STUDS]
    ring = unary_union([box(-hx, -hy, hx, hy), *ears]).buffer(0.3).buffer(-0.3 + by).simplify(0.01)
    return [(cx + x, y) for x, y in list(ring.exterior.coords)[:-1]]


def head_faces(solid, s, p):
    """An intake cut off at bank s's face, its flanges on it."""
    x, y, z = p.T
    a = ((DECK * S45 + BORE_A * S45 - s * y) * S45 + (z - DECK * S45 + BORE_A * S45) * S45)
    h = (s * y - DECK * S45 - BORE_A * S45) * S45 + (z - DECK * S45 + BORE_A * S45) * S45
    xb = x - bank_x(s, 0.0)
    w = (a - IN_MID[0]) * IN_DOWN[0] + (h - IN_MID[1]) * IN_DOWN[1]
    out = (a - IN_MID[0]) * IN_OUT[0] + (h - IN_MID[1]) * IN_OUT[1]
    side = s * y > 2.2
    solid = np.where(side, ca.smax(solid, 0.012 - out, 0.03), solid)
    solid = np.where(side, ca.smax(solid, np.abs(w) - 1.2 - 0.9 * np.maximum(out - 0.45, 0), 0.15), solid)
    slab = np.maximum(out - IN_THICK, 0.012 - out)
    flange = np.minimum(ca.outline(xb, w, IN_CENTER), ca.outline(np.abs(xb), w, IN_END))
    solid = np.where(side, ca.smin(solid, ca.smax(flange, slab, 0.06), 0.2), solid)
    for bx in (IN_BOLTS[0], IN_BOLTS[-1]):
        o = at_intake(s, bx, 0.0, IN_THICK)
        solid = ca.smax(solid, -ca.post(p, o, head_way(s, *IN_OUT), 0.42, 2.0, 0.05), 0.08)
    return solid


def intake_field(p):
    x, y, z = p.T
    # The plenum: tapering in to its underside, a trough across it between the carburetors.
    taper = np.clip((z - UNDER) / (PAD_TOP - UNDER), 0, 1)
    solid = np.stack([np.abs(x) - (5.2 + 1.6 * taper), np.abs(y) - (1.8 + 0.8 * taper), UNDER - z, z - PAD_TOP + 0.5], axis=1) + 0.5
    solid = np.linalg.norm(np.maximum(solid, 0), axis=1) + np.minimum(solid.max(axis=1), 0) - 0.5
    for cx in CARB_X:
        tower = ca.outline(x, y, pad_ring(cx)) - 0.04 * np.maximum(PAD_TOP - z, 0) + 0.02
        solid = ca.smin(solid, ca.smax(tower, np.maximum(z - PAD_TOP + 0.1, PAD_TOP - 0.75 - z), 0.12), 0.35)
    solid = ca.smax(solid, -ca.box(p, (-0.42, -9, 12.85), (0.42, 9, 18), 0.2), 0.25)
    for (bx, by), top, r in (((0.0, 1.95), 14.0, 0.45), ((0.0, -0.75), 13.45, 0.6)):
        solid = ca.smin(solid, ca.post(p, (bx, by, 12.0), (0, 0, 1), r, top - 12.0, 0.06, 0.05), 0.25)
    for s in (1, -1):
        shift = bank_x(s, 0.0)
        # A pair of ports to each end in one runner, the heat crossover's narrow one between.
        for ex in (-1, 1):
            to = CARB_X[0 if ex < 0 else 1]
            line = [(shift + ex * 4.5, s * 6.2), (0.6 * shift + ex * 4.45, s * 4.0), (to + ex * 0.3, s * 1.2)]
            one = ca.runner(p, [q for q, _ in make_fe.smooth(line, 0.1)],
                            RUNNER_TOP, [(0.0, 2.55), (0.5, 2.9), (1.0, 3.7)], 0.5, 0.1)
            solid = ca.smin(solid, ca.smax(one, UNDER + 0.15 - z, 0.4), 0.45)
        heat = ca.runner(p, [(shift, s * 6.0), (0.4 * shift, s * 3.4), (0.0, s * 1.4)], [(0.0, 11.95), (0.3, 12.3), (1.0, 12.85)], [(0.0, 1.35), (1.0, 1.35)], 0.45, 0.1)
        solid = ca.smin(solid, ca.smax(heat, UNDER + 0.15 - z, 0.4), 0.4)
    for s in (1, -1):
        solid = head_faces(solid, s, p)
    # The brackets' bosses on the left front and right rear runners.
    for bx, by in ((-5.4, -3.3), (-3.3, -3.3), (5.4, 3.3)):
        solid = ca.smin(solid, ca.post(p, (bx, by, 12.4), (0, 0, 1), 0.36, 1.25, 0.05, 0.06), 0.25)
    for cx in CARB_X:
        for bx, by, r in CARB.BORES:
            solid = ca.smax(solid, -ca.post(p, (cx + bx, by, BORE_FOOT), (0, 0, 1), r + 0.02, 4.0, 0.02), 0.03)
    return solid


def plain_intake_field(p):
    """The 289's iron intake: a leg across from head to head at each end and the heat crossover's
    neck between them, the pad standing on all three."""
    x, y, z = p.T
    taper = np.clip((z - UNDER) / (PAD_TOP - UNDER), 0, 1)
    solid = slab(np.maximum(np.abs(x) - (2.9 + 0.3 * taper), np.abs(y) - (2.1 + 0.45 * taper)), np.maximum(UNDER - z, z - PAD_TOP + 0.6), 0.4)
    tower = ca.outline(x, y, pad_ring(CARB_X[0])) - 0.12 * np.maximum(PAD_TOP - z - 0.5, 0) + 0.02
    solid = ca.smin(solid, ca.smax(tower, np.maximum(z - PAD_TOP + 0.1, PAD_TOP - 1.0 - z), 0.12), 0.35)
    if PAD_CASTING:
        boss = ca.outline(x, y, pad_ring(0.0, half=PAD_CASTING)) - 0.12 * np.maximum(PAD_TOP - z - 0.5, 0)
        solid = ca.smin(solid, ca.smax(boss, np.maximum(z - PAD_TOP + 0.28, PAD_TOP - 1.0 - z), 0.15), 0.2)
    for e in (1, -1):
        line = [(BANK_SHIFT + e * 4.75, 6.3), (BANK_SHIFT * 0.7 + e * 4.6, 3.6), (e * 4.35, 0.0), (-BANK_SHIFT * 0.7 + e * 4.6, -3.6), (-BANK_SHIFT + e * 4.75, -6.3)]
        leg = ca.runner(p, [q for q, _ in make_fe.smooth(line, 0.1)], LEG_TOP, LEG_WIDE, 0.75, 0.1)
        # The other pair of ports' own way in, a fat tube from the pad round the outside of the leg; both go to the right bank.
        way = [(e * 2.3, -1.3, 12.0), (e * 3.9, -0.75, 12.05), (e * 5.05, 0.9, 12.0), (0.2 + e * 5.2, 2.9, 11.85), (0.35 + e * 4.85, 4.9, 11.45)]
        leg = ca.smin(leg, ca.tube(p, way, [0.85, 0.95, 1.0, 0.95, 0.8]), 0.3)
        solid = ca.smin(solid, ca.smax(leg, UNDER + 0.1 - z, 0.4), 0.45)
    for s in (1, -1):
        shift = bank_x(s, 0.0)
        heat = ca.runner(p, [(shift, s * 6.0), (0.5 * shift, s * 3.7), (0.0, s * 1.6)], [(0.0, 11.9), (0.4, 12.15), (1.0, 12.5)], [(0.0, 1.5), (0.4, 1.7), (1.0, 3.6)], 0.5, 0.12)
        solid = ca.smin(solid, ca.smax(heat, UNDER + 0.1 - z, 0.4), 0.4)
        solid = head_faces(solid, s, p)
    # The heat passage's plug on the left, the front leg's two bosses and its round seat.
    solid = ca.smin(solid, ca.post(p, at_intake(-1, 0.0, -0.1, 0.45), head_way(-1, *IN_OUT), 0.36, 0.3, 0.05), 0.1)
    for bx, by, r, top in ((-6.0, -3.9, 0.42, 12.45), (-3.5, -3.9, 0.42, 12.45), (-5.1, 2.5, 0.5, 13.0)):
        solid = ca.smin(solid, ca.post(p, (bx, by, 11.2), (0, 0, 1), r, top - 11.2, 0.05, 0.06), 0.25)
    for bx, by, r in CARB.BORES:
        solid = ca.smax(solid, -ca.post(p, (CARB_X[0] + bx, by, BORE_FOOT), (0, 0, 1), r + 0.02, 4.0, 0.02), 0.03)
    return solid


def intake(d):
    nm = "intake_manifold"
    for k, cx in enumerate(CARB_X):
        sk = d.sketch("XY", f"Carb pad {k}", offset=PAD_TOP - 0.12)
        d.poly(ccw(pad_ring(cx)))
        for x, y, r in CARB.BORES:
            d.circle((cx + x, y), r)
        for x, y in CARB.STUDS:
            d.circle((cx + x, y), 0.16)
        d.finish()
        d.extrude(sk, f"{nm}_pad" + (f" ({10 * k})" if k else ""), 0.12)
    if ENGINE == "r4":
        d.cylinder(f"{nm}_boss_seats", (0.0, -0.75, 13.44), (0, 0, 1), 1.0, 0.03)
        d.cylinder(f"{nm}_boss_seats (10)", (0.0, 1.95, 13.99), (0, 0, 1), 0.8, 0.03)
    for s in (1, -1):
        n = head_way(s, *IN_OUT)
        for k, x in enumerate(IN_BOLTS):
            o = at_intake(s, x, 0.0, IN_THICK)
            if abs(x) < 3:      # the inner bolts hold two flanges down with a clamp across them
                sk, to2d = d.plane(o, (1, 0, 0), n, f"Intake clamp {s} {k}")
                d.rounded(to2d(at_intake(s, x - 1.05, -0.38, IN_THICK)), to2d(at_intake(s, x + 1.05, 0.38, IN_THICK)), 0.3)
                d.finish()
                d.extrude(sk, f"intake_clamps_{s} ({10 + k})", 0.22)
                o = o + 0.22 * n
            sk, to2d = d.plane(o, (1, 0, 0), n, f"Intake bolt {s} {k}")
            d.hexagon(to2d(o), 0.56)
            d.finish()
            turned = k == (0 if s > 0 else len(IN_BOLTS) - 1)
            d.extrude(sk, f"intake_bolts_turned_{s}" if turned else f"intake_bolts_{s} ({10 + k})", 0.34)


# What stands on the carburetors.

def plain_cleaner(d):
    """The 289's closed black air cleaner: the tub, the deep lid stepped up to its middle, the snout
    out to the right front with its end flared."""
    z, r = PAD_TOP + CARB.HEIGHT, PLAIN_CLEANER_R
    o = (0.0, 0.0, 0.0)
    d.revolve("air_cleaner_base", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.04, 0.0), (z - 0.04, 2.5), (z + 0.08, 3.2), (z + 0.14, r - 1.1), (z + 0.3, r - 0.55), (z + 0.65, r - 0.18), (z + 1.05, r - 0.04), (z + 1.12, r + 0.1), (z + 1.2, r + 0.1), (z + 1.2, 0.0)])
    d.revolve("air_cleaner_lid", o, (0, 0, 1), (1, 0, 0),
              [(z + 1.2, 0.0), (z + 1.2, r + 0.1), (z + 1.27, r + 0.08), (z + 1.3, r - 0.03), (z + 3.2, r - 0.08), (z + 3.5, r - 0.2), (z + 3.7, r - 0.45), (z + 3.76, r - 0.8), (z + 3.76, r - 1.35), (z + 3.94, r - 1.5), (z + 3.98, r - 1.8),
               (z + 4.0, 3.1), (z + 4.15, 2.7), (z + 4.2, 2.4), (z + 4.2, 0.0)])
    sk = d.sketch("XY", "Cleaner nut", offset=z + 4.2)
    d.hexagon((0.0, 0.0), 0.5)
    d.finish()
    d.extrude(sk, "air_cleaner_wingnut", 0.25)
    t, far, half = SNOUT
    way, foot = np.array([math.cos(t), math.sin(t), 0.0]), np.array([0.0, 0.0, z + 2.4])
    d.revolve("air_cleaner_snout", foot, way, (0, 0, 1),
              [(r - 0.6, 0.0), (r - 0.6, half), (far - 0.3, half), (far - 0.12, half + 0.2), (far, half + 0.22), (far, half + 0.1), (far - 0.2, half - 0.06), (far - 1.6, half - 0.08), (far - 1.6, 0.0)])


def oil_bath_cleaner(d):
    """The 232's oil bath air cleaner: the can behind the carburetor on the right, the ring of holes
    the air goes in by round its bottom, the flat duct over to the carburetor's horn."""
    from shapely.geometry import MultiPoint, Point
    from shapely.ops import unary_union
    x, y, r = OIL_BATH
    low, side, top = OIL_BATH_Z
    o = (x, y, 0.0)
    d.revolve("air_cleaner_base", o, (0, 0, 1), (1, 0, 0),
              [(low, 0.0), (low, 1.9), (low + 0.25, 2.7), (low + 0.8, r - 0.45), (side, r - 0.12), (side + 1.95, r - 0.12), (side + 1.95, 0.0)])
    d.revolve("air_cleaner_can", o, (0, 0, 1), (1, 0, 0),
              [(side + 1.95, 0.0), (side + 1.95, r + 0.03), (side + 2.05, r + 0.03), (side + 2.1, r - 0.03), (top - 0.35, r - 0.03), (top - 0.3, r + 0.05), (top - 0.18, r + 0.05), (top, r - 0.25), (top, 0.0)])
    cx, neck = CARB_X[0], PAD_TOP + CARB.HEIGHT
    d.revolve("air_cleaner_neck", (cx, 0.0, 0.0), (0, 0, 1), (1, 0, 0),
              [(neck - 0.35, 1.62), (neck - 0.35, 1.78), (neck + 0.1, 1.78), (neck + 0.16, 1.6), (neck + 0.6, 1.4), (top + 0.02, 1.4), (top + 0.02, 1.28), (neck + 0.55, 1.28), (neck + 0.02, 1.45), (neck + 0.02, 1.62)])
    # The duct: round at the carburetor's end, square across at the can's.
    way = unit([x - cx, y, 0.0])[:2]
    across = np.array([-way[1], way[0]])
    end = np.array([x, y])
    ring = unary_union([Point(cx - 0.7 * way[0], -0.7 * way[1]).buffer(2.75, quad_segs=14), MultiPoint([tuple(end + a * way + b * across) for a, b in ((-0.5, 3.35), (2.3, 3.35), (3.3, 2.0), (3.3, -2.0), (2.3, -3.35), (-0.5, -3.35))])]).convex_hull
    for k, (z, by, thick) in enumerate(((top, 0.0, 1.35), (top + 1.35, -0.22, 0.2), (top + 1.55, -0.5, 0.13))):
        sk = d.sketch("XY", f"Cleaner duct {k}", offset=z)
        d.poly(ccw(list(ring.buffer(by).simplify(0.01).exterior.coords)[:-1]))
        d.finish()
        d.extrude(sk, "air_cleaner_lid" + (f" ({10 * k})" if k else ""), thick)
    sk = d.sketch("XY", "Cleaner nut", offset=top + 1.68)
    d.hexagon((x, y), 0.6)
    d.finish()
    d.extrude(sk, "air_cleaner_wingnut", 0.35)


def oil_bath_holes():
    x, y, r = OIL_BATH
    out = []
    for row in range(6):
        for k in range(44):
            t = 2 * math.pi * (k + 0.5 * (row % 2)) / 44
            way = np.array([math.cos(t), math.sin(t), 0.0])
            out.append(em.disc(np.array([x, y, OIL_BATH_Z[1] + 0.22 + 0.3 * row]) + (r - 0.112) * way, way, 0.17, 6))
    return em.merge(out)


def cleaner(d):
    """One round cleaner over both carburetors: the pan, the element, the polished lid with the
    ribbed band round it."""
    z, r = PAD_TOP + CARB.HEIGHT, CLEANER_R
    o = (0.0, 0.0, 0.0)
    d.revolve("air_cleaner_base", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.03, 0.0), (z - 0.03, r - 1.0), (z + 0.12, r - 0.35), (z + 0.12, r + 0.02), (z + 0.32, r + 0.08), (z + 0.42, r - 0.05), (z + 0.42, r - 0.4), (z + 0.1, r - 0.9), (z + 0.1, 0.0)])
    d.revolve("air_cleaner_element", o, (0, 0, 1), (1, 0, 0), [(z + 0.3, r - 0.35), (z + 1.9, r - 0.35), (z + 1.9, r - 1.4), (z + 0.3, r - 1.4)])
    side = [(z + 0.62, r + 0.0), (z + 0.6, r + 0.16)]
    for k in range(4):
        zb = z + 0.72 + 0.24 * k
        side += [(zb, r + 0.15 - 0.03 * k), (zb + 0.08, r + 0.07 - 0.03 * k), (zb + 0.16, r + 0.13 - 0.03 * k)]
    d.revolve("air_cleaner_lid", o, (0, 0, 1), (1, 0, 0),
              side + [(z + 1.8, r - 0.02), (z + 1.98, r - 0.16), (z + 2.06, r - 0.45), (z + 2.12, r - 1.6), (z + 2.16, 0.0), (z + 2.0, 0.0), (z + 1.9, r - 0.3)])
    for k, x in enumerate((-2.6, 0.0, 2.6)):      # let into the lid, a nut in the outer two
        d.revolve(f"air_cleaner_lid_dimples ({10 + k})", (x, 0.0, 0.0), (0, 0, 1), (1, 0, 0),
                  [(z + 2.1, 0.0), (z + 2.1, 0.75), (z + 2.17, 0.72), (z + 2.2, 0.6), (z + 2.13, 0.5), (z + 2.13, 0.0)])
        if x:
            sk = d.sketch("XY", f"Cleaner nut {k}", offset=z + 2.12)
            d.hexagon((x, 0.0), 0.5)
            d.finish()
            d.extrude(sk, f"air_cleaner_wingnut ({10 + k})", 0.22)


def linkage(d):
    """The throttle's rod along the left side from the rear carburetor's lever to the front one's,
    and the fuel line between them."""
    y, z = -2.95, PAD_TOP + 0.95
    if ENGINE == "232":     # the Stromberg's lever is on its right, under the air cleaner
        return
    if ENGINE != "r4":      # one carburetor: just the rod back from its lever
        x0 = CARB_X[0] - 0.3
        d.cylinder("linkage", (x0, y - 0.14, z), (0, 1, 0), 0.4, 0.45)
        d.cylinder("linkage_rod", (x0, y - 0.05, z), unit([0.99, -0.06, 0.04]), 0.19, 8.6)
        return
    x0, x1 = CARB_X[0] - 0.3, CARB_X[1] - 0.3
    d.cylinder("linkage_rod", (x0, y, z), (1, 0, 0), 0.19, x1 - x0)
    for k, x in enumerate((x0, x1)):
        d.cylinder(f"linkage ({10 + k})", (x, y - 0.14, z), (0, 1, 0), 0.4, 0.45)
    d.cylinder("linkage_rod (10)", (x1, y - 0.05, z), unit([0.93, -0.1, -0.12]), 0.19, 4.6)


def distributor(d):
    """Upright at the back of the valley: the long shank, the housing for its two sets of points,
    the black cap and its towers. The R4's has no vacuum advance, the 289's has."""
    o, z = np.array([*DIST, 0.0]), DIST_SEAT
    d.revolve("distributor_body", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.1, 0.0), (z - 0.1, 0.95), (z + 0.2, 0.95), (z + 0.2, 0.66), (z + 1.9, 0.66), (z + 2.2, 1.55), (z + 2.45, 1.72), (z + 3.35, 1.72), (z + 3.35, 0.0)])
    d.revolve("distributor_cap", o, (0, 0, 1), (1, 0, 0),
              [(z + 3.3, 0.0), (z + 3.3, 1.8), (z + 3.6, 1.8), (z + 4.5, 1.62), (z + 4.8, 1.4), (z + 4.9, 1.2), (z + 4.9, 0.0)])
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8
        d.cylinder(f"distributor_cap_tower_{k}", o + [1.1 * math.cos(t), 1.1 * math.sin(t), z + 4.6], (0, 0, 1), 0.6, 1.1)
    d.cylinder("distributor_cap_coil_tower", o + [0, 0, z + 4.8], (0, 0, 1), 0.7, 1.0)
    if ENGINE != "r4":
        arm = unit([-0.25, 0.97, 0.0])
        zv = np.array([0, 0, z + 2.75])
        d.cylinder("distributor_vacuum_arm", o + zv + 1.5 * arm, arm, 0.6, 0.9)
        d.cylinder("distributor_vacuum", o + zv + 2.2 * arm, arm, 1.9, 0.8)
        d.cone("distributor_vacuum_end", o + zv + 3.0 * arm, arm, 0.95, 0.4, 0.3)
        d.cylinder("distributor_vacuum_nipple", o + zv + 3.25 * arm, arm, 0.25, 0.45)
    sk = d.sketch("XY", "Distributor clamp", offset=z + 0.2)
    d.c += wrapped([((DIST[0], DIST[1] + 0.55), 0.55), ((DIST[0], DIST[1] + 1.7), 0.34)])
    d.finish()
    d.extrude(sk, "distributor_clamp", 0.18)
    d.cylinder("distributor_clamp_bolt", (DIST[0], DIST[1] + 1.7, VALLEY_Z), (0, 0, 1), 0.52, 0.6)


# The exhaust manifolds.

def ex_flange(px, half):
    """A flange's outline (x, h): round its port and out to its two bolts."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    wide = 0.86 if px else 1.08
    core = box(px - wide, EX_H - 0.93, px + wide, EX_H + 0.93).buffer(-0.2).buffer(0.2)
    return list(unary_union([core, *[Point(b).buffer(0.46 if px else 0.4) for b in ex_bolts(px, half)]]).convex_hull.simplify(0.006).exterior.coords)[:-1]


def ex_bolts(px, half):
    if px == 0:
        return [(-EX_MID_BOLT, EX_H), (EX_MID_BOLT, EX_H)]
    side, (dx, dh) = math.copysign(1, px), EX_BOLT
    return [(px + side * dx, EX_H - dh), (px - side * dx, EX_H + dh)]


def ex_middle(v):
    """How far out from the ports' face the middle of the arms and the trunk is."""
    return EX_MID + EX_LEAN[1] * np.maximum(EX_LEAN[0] - v, 0) ** 2


def slab(across, deep, r):
    """A solid from how far a point is outside it across and through, its edges rounded to r."""
    q0, q1 = across + r, deep + r
    return np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) + np.minimum(np.maximum(q0, q1), 0) - r


def ex_outline():
    from shapely.geometry import Polygon
    foot = EX_OUTLINE.index((0.0, -9.3))
    low, high = EX_OUTLINE[:foot], EX_OUTLINE[foot + 1:]
    flip = lambda half: [(-x, v) for x, v in half[::-1]]
    ring = Polygon(low + flip(low) + flip(high[1:]) + high)
    pts = np.array(ring.exterior.coords)[:-1]
    for _ in range(3):      # its corners cut off, again and again, into curves
        after = np.roll(pts, -1, axis=0)
        pts = np.stack([pts * 0.75 + after * 0.25, pts * 0.25 + after * 0.75], axis=1).reshape(-1, 2)
    return list(Polygon(pts).simplify(0.004).exterior.coords)[:-1]


def manifold_field(q):
    """One exhaust manifold in the head's frame (x, a, h)."""
    x, a, h = q.T
    out, v = EX_FACE - a, h - EX_H
    m = np.stack([x, out, v], axis=1)
    # The two arms, square with rounded edges, run together into the trunk; the crotch between them open.
    solid = slab(ca.outline(x, v, ex_outline()), np.abs(out - ex_middle(v)) - EX_THICK, 0.62)
    # Between them on the head's side the middle port widens down into the trunk.
    funnel = slab(ca.outline(x, v, [(-1.0, 0.0), (1.0, 0.0), (1.08, -1.25), (0.7, -2.1), (0.0, -3.7), (-0.7, -2.1), (-1.08, -1.25)]), np.abs(out - 1.4) - 0.58, 0.06)
    solid = ca.smin(solid, funnel, 0.08)
    # A web carries each arm's top edge on in to the middle flange, a small window left under it.
    for side in (1, -1):
        solid = ca.smin(solid, ca.rod(m, (side * 3.3, 1.0, -0.26), (side * 1.3, 0.42, -0.14), 0.27, 0.2), 0.15)
    # The middle port's duct over the outside.
    far, t = ca.along(np.stack([out, v], axis=1), [p for p, _ in make_fe.smooth([(*p, 0.0) for p in EX_DUCT], 0.15)])
    solid = ca.smin(solid, slab(np.abs(x) - (EX_DUCT_SIZE[0] - 0.06 * t), far - EX_DUCT_SIZE[1], 0.36), 0.2)
    for px, half, wide in EX_PORTS:
        # An end's elbow is as wide as its arm, right down to the flange.
        stub = ca.box(m, (px - 0.92, 0.0, -0.98), (px + 0.88, 1.6, 0.74), 0.32) if px < 0 else ca.box(m, (px - 0.88, 0.0, -0.98), (px + 0.92, 1.6, 0.74), 0.32)
        if px == 0:
            stub = ca.box(m, (-wide / 2 - 0.2, 0.0, -EX_HIGH / 2 - 0.2), (wide / 2 + 0.2, 0.95, EX_HIGH / 2 + 0.2), 0.3)
        solid = ca.smin(solid, stub, 0.35 if px else 0.25)
        solid = ca.smin(solid, slab(ca.outline(x, h, ex_flange(px, half)), np.abs(out - 0.235) - 0.215, 0.05), 0.12)
        for bx, bh in ex_bolts(px, half):       # room for the bolts' heads
            solid = ca.smax(solid, -ca.post(m, (bx, 0.45, bh - EX_H), (0, 1, 0), 0.36, 3.0, 0.05), 0.08)
        # Open where it meets the head.
        port = ca.box(m, (px - wide / 2, -1.0, -EX_HIGH / 2), (px + wide / 2, 1.3 if px == 0 else 0.36, EX_HIGH / 2), 0.15)
        if px:      # narrower behind the flange, clear of the bolts' heads
            port = np.minimum(port, ca.box(m, (px - 0.36, -1.0, -EX_HIGH / 2), (px + 0.36, 1.5, EX_HIGH / 2), 0.15))
        solid = ca.smax(solid, -port, 0.03)
    end, way = neck_end()
    solid = ca.smax(solid, (np.stack([x, out, h], axis=1) - end) @ way, 0.02)
    return ca.smax(solid, 0.02 - out, 0.02)


def plain_manifold_field(q):
    """One of the 289's exhaust manifolds in the head's frame: an arm from each end port curving in and
    down to the outlet below the middle, the middle port's own neck dropping into it from outside."""
    x, a, h = q.T
    out, v = EX_FACE - a, h - EX_H
    m = np.stack([x, out, v], axis=1)
    solid = np.minimum(*[ca.tube(m, [(e * px, o, w) for px, o, w in EX_ARM], EX_ARM_R) for e in (1, -1)])
    solid = ca.smin(solid, ca.tube(m, EX_DROP, EX_DROP_R), 0.3)
    for px, half, wide in EX_PORTS:
        w, deep = (wide / 2 + 0.2, 0.62) if px == 0 else (0.86, 0.75)
        solid = ca.smin(solid, ca.box(m, (px - w, 0.0, -EX_HIGH / 2 - 0.2), (px + w, deep, EX_HIGH / 2 + 0.18), 0.3), 0.3)
        solid = ca.smin(solid, slab(ca.outline(x, h, ex_flange(px, half)), np.abs(out - 0.235) - 0.215, 0.05), 0.12)
        for bx, bh in ex_bolts(px, half):       # room for the bolts' heads
            solid = ca.smax(solid, -ca.post(m, (bx, 0.45, bh - EX_H), (0, 1, 0), 0.36, 3.0, 0.05), 0.08)
        port = ca.box(m, (px - wide / 2, -1.0, -EX_HIGH / 2), (px + wide / 2, 0.36, EX_HIGH / 2), 0.15)
        port = np.minimum(port, ca.box(m, (px - 0.4, -1.0, -0.45), (px + 0.4, 0.95, 0.45), 0.15))
        solid = ca.smax(solid, -port, 0.03)
    end, way = neck_end()
    solid = ca.smax(solid, (np.stack([x, out, h], axis=1) - end) @ way, 0.02)
    return ca.smax(solid, 0.02 - out, 0.02)


def neck_end():
    """The middle of the trunk's end and the way out of it, in (x, out, h)."""
    if ENGINE != "r4":
        return np.array([0.0, EX_ARM[-1][1], EX_H + EX_FOOT]), np.array([0.0, 0.0, -1.0])
    slope = -2 * EX_LEAN[1] * (EX_LEAN[0] - EX_FOOT)
    way = unit([0.0, -slope, -1.0])
    return np.array([0.0, float(ex_middle(EX_FOOT)) + 0.1, EX_H + EX_FOOT + 0.3]), way


def manifolds(d):
    nm = "exhaust_manifold"
    for s in (1, -1):
        n = head_way(s, -1, 0)
        for k, (px, half, _) in enumerate(EX_PORTS):
            for j, (bx, bh) in enumerate(ex_bolts(px, half)):
                o = at_head(s, bx, EX_FACE - 0.45, bh)
                sk, to2d = d.plane(o, (1, 0, 0), n, f"Manifold bolt {s} {k} {j}")
                d.hexagon(to2d(o), 0.56)
                d.finish()
                d.extrude(sk, f"{nm}_nuts_{s} ({20 + 2 * k + j})", 0.34)
        (x, out, h), (_, wo, wh) = neck_end()
        end, way = at_head(s, x, EX_FACE - out, h), head_way(s, -wo, wh)
        side = np.cross(way, [1.0, 0, 0])       # out from the engine across the outlet
        side = side if side[1] * s > 0 else -side
        # One casting does for both sides, so its two lugs are not mirrored.
        ears = [end + e * (np.array([-1.42 * s, 0, 0]) + 0.78 * side) for e in (1, -1)]
        sk, to2d = d.plane(end, (1, 0, 0), way, f"Manifold outlet {s}")
        c = to2d(end)
        d.c += wrapped([(c, 1.36), (to2d(ears[0]), 0.5), (to2d(ears[1]), 0.5)])
        d.circle(c, 0.95)
        d.finish()
        d.extrude(sk, f"{nm}_outlet_{s}", 0.65)
        d.cylinder(f"{nm}_bore_{s}", end + 0.02 * way, way, 1.88, 0.02)
        for k, ear in enumerate(ears):
            d.cylinder(f"{nm}_studs_{s} ({10 + k})", ear - 0.12 * way, way, 0.4, 1.4)


# The front.

def water_field(p):
    """The cast water manifold: a pipe across from head to head, the pump under its middle with an
    arm down to each side of the block, the thermostat's seat on top."""
    x, y, z = p.T
    yh, zh = on_head(1, *HEAD_WATER)
    solid = np.full(len(p), 9.0)
    for s in (1, -1):
        face = bank_x(s, -HEAD_HALF) - 0.15
        solid = np.minimum(solid, ca.tube(p, [(face + 0.05, s * yh, zh), (face - 0.75, s * (yh - 0.3), zh - 0.02), (-11.9, s * 4.9, zh - 0.15), (-12.1, s * 2.4, zh - 0.1), (-12.1, 0.0, zh - 0.05)], [0.8, 0.85, 0.85, 0.9, 1.0]))
        ear = np.minimum(*[ca.post(p, p3(face, on_head(s, HEAD_WATER[0] + e * 0.95, HEAD_WATER[1] + e * 0.6)), (-1, 0, 0), 0.42, 0.5, 0.05) for e in (1, -1)])
        solid = ca.smin(solid, ear, 0.45)
        wy, wz = WATER_PORT
        solid = ca.smin(solid, ca.tube(p, [(BLOCK_FRONT - 0.25, s * wy, wz), (BLOCK_FRONT - 1.0, s * (wy - 0.2), wz + 0.05), (-12.1, s * 3.0, 6.9), (-12.4, s * 1.2, 7.5)], [0.85, 0.85, 0.85, 1.0]), 0.4)
        ear = np.minimum(*[ca.post(p, (BLOCK_FRONT - 0.2, s * (wy + e * 0.55), wz - e * 0.95), (-1, 0, 0), 0.42, 0.45, 0.05) for e in (1, -1)])
        solid = ca.smin(solid, ear, 0.4)
    solid = ca.smin(solid, ca.post(p, (-11.35, *PUMP), (-1, 0, 0), 2.35, 1.9, 0.35), 0.5)
    solid = ca.smin(solid, ca.rod(p, (-12.1, 0, 8.0), (-12.1, 0, zh), 1.05), 0.6)
    solid = ca.smin(solid, ca.post(p, (-12.1, 0.0, zh), (0, 0, 1), 1.2, 1.55, 0.05), 0.4)
    solid = ca.smin(solid, ca.box(p, (-12.75, -1.95, zh + 1.1), (-11.45, 1.95, zh + 1.55), 0.3), 0.3)
    face = np.where(np.abs(y) > 5.65, bank_x(np.sign(y), -HEAD_HALF) - 0.15, BLOCK_FRONT - 0.2)      # each head's, the block's
    return ca.smax(solid, x - face, 0.02)


def front(d):
    def turned(name, yz, profile):
        d.revolve(name, p3(0.0, yz), (1, 0, 0), (0, 0, 1), profile)

    # The gear cover: a round plate on its bolts, the box over the two gears, the seal's boss.
    sk = d.sketch("YZ", "Gear cover flange", offset=BLOCK_FRONT)
    d.c += wrapped([((0.0, GEAR_Z), GEAR_R + 0.45), ((3.6, RAIL_Z + 0.5), 0.5), ((-3.6, RAIL_Z + 0.5), 0.5)])
    d.finish()
    d.extrude(sk, "timing_cover", 0.35, "negative")
    sk = d.sketch("YZ", "Gear cover", offset=BLOCK_FRONT - 0.3)
    d.c += wrapped([((0.0, CAM_Z - 0.4), 2.75), ((0.0, 0.2), 2.3)])
    d.finish()
    d.extrude(sk, "timing_cover (10)", BLOCK_FRONT - 0.3 - FRONT_FACE, "negative")
    sk = d.sketch("YZ", "Gear cover step", offset=FRONT_FACE + 0.02)
    d.c += wrapped([((0.0, CAM_Z - 0.4), 1.9), ((0.0, 0.2), 1.9)])
    d.finish()
    d.extrude(sk, "timing_cover (20)", 0.35, "negative")
    # The boss the fuel pump bolts to, out from the box to the pump's mount.
    way = unit([0.0, -3.3, 0.35])       # the mount's own way out, in make_fe.py's fuel_pump()
    foot = np.array([FUEL_PUMP[0], -3.7, FUEL_PUMP[2] + 1.1])
    d.cylinder("timing_cover (30)", foot - 1.9 * way, way, 2.1, 2.12)
    sk = d.sketch("YZ", "timing_cover_bolts", offset=BLOCK_FRONT - 0.35)
    for k in range(10):
        t = math.radians(-35 + 250 * k / 9)
        d.hexagon(((GEAR_R + 0.05) * math.cos(t), GEAR_Z + (GEAR_R + 0.05) * math.sin(t)), 0.44)
    d.finish()
    d.extrude(sk, "timing_cover_bolts", 0.25, "negative")

    # The water manifold's bolts, the thermostat's elbow turned to the right, the pump's inlet.
    yh, zh = on_head(1, *HEAD_WATER)
    for s in (1, -1):
        for k, e in enumerate((1, -1)):
            d.cylinder(f"water_pump_bolts_{s} ({10 + k})", p3(bank_x(s, -HEAD_HALF) - 0.6, on_head(s, HEAD_WATER[0] + e * 0.95, HEAD_WATER[1] + e * 0.6)), (-1, 0, 0), 0.56, 0.3)
            d.cylinder(f"water_pump_bolts_{s} ({20 + k})", (BLOCK_FRONT - 0.6, s * (WATER_PORT[0] + e * 0.55), WATER_PORT[1] - e * 0.95), (-1, 0, 0), 0.56, 0.3)
    zt = zh + 1.55
    sk = d.sketch("XY", "Thermostat housing", offset=zt)
    d.c += wrapped([((-12.1, 1.55), 0.42), ((-12.1, 0.0), 1.2), ((-12.1, -1.55), 0.42)])
    d.finish()
    d.extrude(sk, "thermostat_housing", 0.32)
    for k, side in enumerate((1, -1)):
        d.cylinder(f"thermostat_bolts_{k}", (-12.1, side * 1.55, zt + 0.3), (0, 0, 1), 0.52, 0.28)
    if ENGINE == "232":     # its water outlet goes straight up, shouldered like a bottle
        d.revolve("thermostat_elbow", (-12.1, 0.0, 0.0), (0, 0, 1), (1, 0, 0),
                  [(zt + 0.25, 0.0), (zt + 0.25, 1.12), (zt + 1.1, 1.12), (zt + 1.45, 1.0), (zt + 1.75, 0.82), (zt + 2.1, 0.78), (zt + 2.9, 0.78), (zt + 2.95, 0.86), (zt + 3.1, 0.86), (zt + 3.15, 0.78), (zt + 3.15, 0.66), (zt + 2.6, 0.66), (zt + 2.6, 0.0)])
    else:
        d.cylinder("thermostat_elbow", (-12.1, 0, zt + 0.25), (0, 0, 1), 1.9, 0.85)
        d.sphere("thermostat_elbow (10)", (-12.1, 0, zt + 1.05), 1.92)
        hose_neck(d, "thermostat_neck", np.array([-12.1, 0, zt + 1.05]), unit([-0.6, 0.72, 0.32]), 0.86, 0.7, 2.2, 1.4)
    hose_neck(d, "water_pump_inlet", np.array([-12.5, -1.5, 6.6]), unit([-0.35, -0.75, -0.5]), 0.98, 0.8, 2.7, 1.5)
    turned("water_pump", PUMP, [(-13.15, 0.0), (-13.15, 2.1), (-13.45, 1.95), (-13.75, 1.2), (-14.2, 0.95), (PUMP_HUB + 1.5, 0.9), (PUMP_HUB + 1.5, 0.0)])
    d.cylinder("water_pump_hub", (PUMP_HUB + 1.55, *PUMP), (-1, 0, 0), 1.1, 1.5)

    # The damper, the crank's three-groove pulley, the pump's pulley.
    d0 = -11.95
    turned("harmonic_balancer", (0.0, 0.0), [(FRONT_FACE - 0.3, 0.0), (FRONT_FACE - 0.3, 1.1), (d0 - 0.3, 1.1), (d0 - 0.3, 2.9), (d0, 3.0), (d0, 3.85), (d0 - 1.6, 3.85), (d0 - 1.65, 3.8), (d0 - 1.65, 3.05), (d0 - 1.4, 2.8), (d0 - 1.4, 0.0)])
    turned("harmonic_balancer_ring", (0.0, 0.0), [(d0 - 1.6, 2.85), (d0 - 1.6, 3.08), (d0 - 1.67, 3.08), (d0 - 1.67, 2.85)])
    r = CRANK_PULLEY_R
    rim, xf = grooves(BELT_BACK + 0.55, 3, r, r - 0.45)
    turned("crank_pulley", (0.0, 0.0), [(d0 - 1.35, 0.0), (d0 - 1.35, 2.5), (BELT_BACK + 0.6, 2.7)] + rim + [(xf, r - 0.55), (xf + 0.3, r - 0.75), (BELT_BACK + 0.2, 2.45), (d0 - 1.65, 2.3), (d0 - 1.65, 0.0)])
    turned("crank_bolt", (0.0, 0.0), [(d0 - 1.6, 0.0), (d0 - 1.6, 1.0), (d0 - 1.85, 1.0), (d0 - 1.85, 0.6), (d0 - 2.4, 0.6), (d0 - 2.4, 0.0)])
    r, hub = PUMP_PULLEY_R, PUMP_HUB
    rim, xf = grooves(BELT_BACK + 0.55, 2, r, r - 0.42)
    turned("upper_pulley", PUMP, [(BELT_BACK + 0.55, r - 0.6)] + rim + [(xf, r - 0.5), (xf - 0.25, r - 0.75), (hub + 0.35, 1.75), (hub - 0.05, 1.6), (hub - 0.05, 0.0), (hub + 0.05, 0.0), (hub + 0.05, 1.5), (hub + 0.45, 1.65), (xf - 0.2, r - 0.95)])
    sk = d.sketch("YZ", "upper_pulley_bolts", offset=hub - 0.05)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        d.hexagon((PUMP[0] + 0.95 * math.cos(t), PUMP[1] + 0.95 * math.sin(t)), 0.5)
    d.finish()
    d.extrude(sk, "upper_pulley_bolts", 0.25, "negative")
    fan(d)

    # make_wedge.py's alternator on this belt, bracketed to the right head's front.
    for key, value in (("BELT_BACK", BELT_BACK), ("ALTERNATOR", ALTERNATOR), ("ALT_PULLEY_R", ALT_PULLEY_R),
                       ("HOUSING_FLANGE", BLOCK_FRONT - 0.6), ("HOUSING_BOLTS", [(WATER_PORT[0] + 0.55, WATER_PORT[1] - 0.95)])):
        setattr(make_wedge, key, value)
    if ENGINE == "232":
        generator(d)
    else:
        make_wedge.alternator(d)
    make_fe.FUEL_PUMP = FUEL_PUMP
    make_fe.fuel_pump(d)

    belt = [((0.0, 0.0), CRANK_PULLEY_R - 0.2), (ALTERNATOR, ALT_PULLEY_R - 0.2), (PUMP, PUMP_PULLEY_R - 0.2)]
    sk = d.sketch("YZ", "Belt", offset=BELT_BACK - 0.4)
    d.c += wrapped(belt)
    d.c += wrapped([(c, r_ + 0.33) for c, r_ in belt], first=len(wrap(belt)) + 1)
    d.finish()
    d.extrude(sk, "belt", 0.5, "symmetric")


def generator(d):
    """The 232's generator along the right side over the front two cylinders, on a cradle off the head."""
    gy, gz = ALTERNATOR
    r = ALT_PULLEY_R

    def turned(name, profile):
        d.revolve(name, p3(0.0, ALTERNATOR), (1, 0, 0), (0, 0, 1), profile)
    turned("generator", [(-13.0, 0.0), (-13.0, 2.28), (-4.4, 2.28), (-4.4, 0.0)])
    turned("generator_end", [(-13.55, 0.0), (-13.55, 1.5), (-13.4, 2.05), (-13.0, 2.2), (-13.0, 0.0)])
    turned("generator_end (10)", [(-4.4, 0.0), (-4.4, 2.2), (-4.0, 2.1), (-3.85, 1.6), (-3.85, 0.8), (-3.5, 0.7), (-3.5, 0.0)])
    turned("generator_band", [(-6.6, 2.27), (-6.6, 2.35), (-5.1, 2.35), (-5.1, 2.27)])
    turned("generator_fan", [(-13.95, 0.0), (-13.95, 2.2), (-13.87, 2.2), (-13.87, 0.0)])
    sk = d.sketch("YZ", "Generator fan vanes", offset=-13.87)
    for k in range(10):
        t = 2 * math.pi * k / 10
        c, s = math.cos(t), math.sin(t)
        d.poly(ccw([(gy + a * c - b * s, gz + a * s + b * c) for a, b in ((1.2, -0.05), (2.15, 0.35), (2.15, 0.45), (1.2, 0.05))]))
    d.finish()
    d.extrude(sk, "generator_fan_vanes", 0.28)
    b = BELT_BACK
    turned("generator_pulley", [(-13.95, 0.0), (-13.95, r - 0.5), (b + 0.42, r), (b + 0.3, r), (b + 0.02, r - 0.42), (b - 0.12, r - 0.42), (b - 0.4, r), (b - 0.52, r), (b - 0.56, r - 0.3), (b - 0.3, r - 0.8), (b - 0.3, 0.0)])
    turned("generator_nut", [(b - 0.3, 0.0), (b - 0.3, 0.45), (b - 0.7, 0.45), (b - 0.7, 0.0)])
    d.cylinder("generator_post", (-7.6, gy + 0.6, gz + 2.1), (0, 0.27, 0.96), 0.5, 0.6)
    d.box("generator_bracket", (-12.9, gy - 0.75, gz - 2.45), (-4.5, gy + 0.55, gz - 2.24))
    for k, x in enumerate((-9.6, -4.9)):
        sk = d.sketch("YZ", f"Generator leg {k}", offset=x)
        d.poly(ccw([(10.2, 6.75), (10.7, 6.2), (gy - 0.8, gz - 2.95), (gy + 0.4, gz - 2.45), (gy - 0.75, gz - 2.45), (11.3, 7.2)]))
        d.finish()
        d.extrude(sk, f"generator_bracket ({10 + 10 * k})", 0.2)
    # The strap it is swung out on to tighten the belt, over to the water manifold.
    sk = d.sketch("YZ", "Generator strap", offset=-12.95)
    d.c += wrapped([((gy - 0.9, gz + 2.2), 0.42), ((6.0, on_head(1, *HEAD_WATER)[1] + 0.75), 0.42)])
    d.finish()
    d.extrude(sk, "generator_strap", 0.16)


def fan(d):
    """The orange five-blade fan, each blade riveted to an arm of its spider, on the finned clutch; the
    289's black one has four blades and is bolted to the pump."""
    py, pz = PUMP
    hub = PUMP_HUB
    if ENGINE != "r4":
        d.cylinder("fan_spacer", (hub, py, pz), (-1, 0, 0), 2.6, hub - FAN_X - 0.35)
        d.cylinder("fan_hub", (FAN_X + 0.35, py, pz), (-1, 0, 0), 5.3, 0.13)
        d.cylinder("fan_hub (10)", (FAN_X + 0.22, py, pz), (-1, 0, 0), 1.0, 0.16)
        sk = d.sketch("YZ", "Fan bolts", offset=FAN_X + 0.22)
        for k in range(4):
            t = math.radians(90 * k)
            d.hexagon((py + 0.95 * math.cos(t), pz + 0.95 * math.sin(t)), 0.5)
        d.finish()
        d.extrude(sk, "fan_bolts", 0.25, "negative")
        fan_blades(d, 4, 45, 0.78)
        return
    d.cylinder("fan_spacer", (hub, py, pz), (-1, 0, 0), 2.6, 0.12)
    d.revolve("fan_clutch", p3(0.0, PUMP), (1, 0, 0), (0, 0, 1),
              [(hub - 0.1, 0.0), (hub - 0.1, 0.8), (FAN_X + 0.7, 0.9), (FAN_X + 0.5, 2.5), (FAN_X + 0.1, 2.7), (FAN_X - 0.5, 2.7), (FAN_X - 0.6, 2.5), (FAN_X - 0.62, 0.0)])
    sk = d.sketch("YZ", "Clutch fins", offset=FAN_X - 0.58)
    for k in range(40):
        t = 2 * math.pi * k / 40
        c, s_ = math.cos(t), math.sin(t)
        d.poly(ccw([(py + r * c - w * s_, pz + r * s_ + w * c) for r, w in ((1.0, -0.035), (2.62, -0.07), (2.62, 0.07), (1.0, 0.035))]))
    d.finish()
    d.extrude(sk, "fan_clutch_fins", 0.28, "negative")
    d.box("fan_clutch_strip", (FAN_X - 0.95, py - 0.22, pz - 1.4), (FAN_X - 0.85, py + 0.22, pz + 1.4))
    d.cylinder("fan_hub", (FAN_X + 0.35, py, pz), (-1, 0, 0), 6.2, 0.13)
    fan_blades(d, 5, 90)


def fan_blades(d, count, first, wide=1.0):
    """The blades and their rivets: how many, where the first is, how wide against the R4's."""
    py, pz = PUMP
    center = np.array([FAN_X + 0.29, py, pz])
    for k in range(count):
        t = math.radians(first + 360 / count * k)
        radial, tangent = np.array([0.0, math.cos(t), math.sin(t)]), np.array([0.0, -math.sin(t), math.cos(t)])
        sks = []
        for j, (r, half, pitch) in enumerate(((2.5, 1.0, 24), (4.4, 1.75, 28), (7.0, 2.15, 27), (FAN_R - 0.4, 2.05, 25), (FAN_R, 1.5, 25))):
            g = math.radians(pitch)
            chord = math.cos(g) * tangent + math.sin(g) * np.array([-1.0, 0, 0])
            across = np.cross(radial, chord)
            mid = center + r * radial
            sk, to2d = d.plane(mid, tangent, radial, f"Fan blade {k} section {j}")
            d.poly([to2d(mid + e * half * wide * chord + lift * across) for e, lift in ((1, 0), (0.45, 0.2), (-0.45, 0.2), (-1, 0), (-0.45, 0.1), (0.45, 0.1))])
            d.finish()
            sks.append(sk)
        d.loft(f"fan_blades_{k}", sks)
        g = math.radians(27)
        across = np.cross(radial, math.cos(g) * tangent + math.sin(g) * np.array([-1.0, 0, 0]))
        chord = math.cos(g) * tangent + math.sin(g) * np.array([-1.0, 0, 0])
        for j, (r, e) in enumerate(((3.6, -0.45), (3.6, 0.45), (4.9, -0.45), (4.9, 0.45))):
            d.cylinder(f"fan_rivets ({10 + 4 * k + j})", center + r * radial + e * chord + 0.1 * across, across, 0.3, 0.17)


# The bottom.

def bottom(d):
    fx, ft, fr = FLYWHEEL
    d.cylinder("flywheel", (fx, 0, 0), (1, 0, 0), 2 * fr, ft)
    d.cylinder("flywheel_crank_flange", (BLOCK_BACK, 0, 0), (1, 0, 0), 3.6, fx - BLOCK_BACK)
    d.cylinder("flywheel_hub", (fx + ft, 0, 0), (1, 0, 0), 3.2, 0.3)

    sy, sz = STARTER
    d.cylinder("starter", (3.0, sy, sz), (1, 0, 0), 4.2, 6.4)
    d.cylinder("starter_end", (2.7, sy, sz), (1, 0, 0), 3.5, 0.3)
    d.cylinder("starter_band", (3.5, sy, sz), (1, 0, 0), 4.3, 1.1)
    d.cone("starter_nose", (9.4, sy, sz), (1, 0, 0), 1.8, 1.45, fx - 9.4)
    d.box("starter_nose_mount", (BLOCK_BACK - 0.95, sy - 1.3, sz - 1.7), (BLOCK_BACK - 0.45, sy + 1.9, sz + 1.8))
    d.cylinder("starter_post", (4.0, sy - 1.3, sz + 1.5), (0.0, -0.6, 0.8), 0.45, 0.8)

    sk = d.sketch("XY", "Pan flange", offset=RAIL_Z)
    d.rounded((-11.0, -4.95), (10.6, 4.95), 0.6)
    d.finish()
    d.extrude(sk, "oil_pan", 0.16, "negative")
    sk = d.sketch("XY", "Pan bolts", offset=RAIL_Z - 0.16)
    for x in np.linspace(-9.6, 9.4, 8):
        for side in (1, -1):
            d.hexagon((float(x), side * 4.55), 0.44)
    d.finish()
    d.extrude(sk, "oil_pan_bolts", 0.2, "negative")
    sk = d.sketch("XY", "Pan tray", offset=RAIL_Z - 0.16)
    d.rounded((-10.6, -4.1), (10.3, 4.1), 0.7)
    d.finish()
    d.extrude(sk, "oil_pan_tray", 0.75, "negative")
    for k, (a, b) in enumerate(zip(PAN_SECTIONS, PAN_SECTIONS[1:])):
        sks = []
        for j, (x, w, bz, r) in enumerate((a, b)):
            sk = d.sketch("YZ", f"Pan section {k} {j}", offset=x)
            d.poly(ccw(pan_section(w, RAIL_Z - 0.75, bz, r)))
            d.finish()
            sks.append(sk)
        d.loft(f"oil_pan_body ({10 + 10 * k})", sks)
    d.cylinder("oil_pan_drain", (3.0, 0.0, -7.45), (0, 0, -1), 0.9, 0.4)

    # The oil filter hanging off its adapter at the right rear, the filler tube up past the head.
    if ENGINE == "232":
        return
    ox, oy, oz = OIL_FILTER
    d.cylinder("oil_filter_adapter", (ox, 4.6, oz + 0.75), unit([0, 1, 0]), 2.0, oy - 4.6)
    d.revolve("oil_filter_adapter_cap", (ox, oy, 0.0), (0, 0, 1), (1, 0, 0),
              [(oz, 0.0), (oz, 1.75), (oz + 0.25, 1.75), (oz + 0.8, 1.25), (oz + 1.65, 1.05), (oz + 1.75, 0.8), (oz + 1.75, 0.0)])
    d.cylinder("oil_filter_sender", (ox, oy, oz + 1.7), (0, 0, 1), 0.6, 0.5)
    d.revolve("oil_filter", (ox, oy, oz), (0, 0, -1), (1, 0, 0), [(0.0, 0.0), (0.0, 1.68), (0.15, 1.83), (4.4, 1.83), (4.62, 1.62), (4.7, 0.0)])
    if ENGINE != "r4":      # filled through the valve covers' caps
        return
    top = np.array(FILLER_TUBE[-1])
    d.revolve("oil_filler_tube_cap", top, (0, 0, 1), (1, 0, 0), [(-0.35, 0.72), (-0.35, 1.0), (0.45, 1.0), (0.62, 0.85), (0.62, 0.0), (0.0, 0.0), (0.0, 0.72)])


# Everything that is a mesh.

def meshes():
    """{name: mesh} in inches: the castings, and what shows with parts off."""
    bore, stroke, rod = SIZES[SIZE]
    out, walls, floors = {}, [], []
    cut = bore_cut()
    zh = on_head(1, *HEAD_WATER)[1]
    exhaust_field, inlet_field = (manifold_field, intake_field) if ENGINE == "r4" else (plain_manifold_field, plain_intake_field)
    jobs = {
        "head": lambda: ca.skin(head_field, (-HEAD_HALF - 0.3, EX_FACE - 0.3, -0.25), (HEAD_HALF + 0.3, 8.2, RAIL_H + 0.3), STEP, 10000),
        "exhaust": lambda: ca.skin(exhaust_field, (-9.6, EX_FACE - 4.6, EX_H + EX_FOOT - 0.4), (9.6, EX_FACE + 0.2, 3.3), STEP, 6500),
        "intake": lambda: ca.skin(inlet_field, (-8.0, -7.4, UNDER - 0.9), (8.0, 7.4, PAD_TOP + 0.3), STEP, 13000),
        "water": lambda: ca.skin(water_field, (-14.0, -8.8, 4.3), (-9.0, 8.8, zh + 2.0), STEP, 6500),
    }
    with ThreadPoolExecutor(4) as pool:
        skins = dict(zip(jobs, pool.map(lambda f: f(), jobs.values())))
    out["intake_manifold_casting"], out["water_pump_manifold"] = skins["intake"], skins["water"]
    out["intake_manifold_plenum_floor"] = em.merge([em.disc((cx + x, y, BORE_FOOT + 0.03), (0, 0, 1), r, 20) for cx in CARB_X for x, y, r in CARB.BORES])
    for s in (1, -1):
        u, inn = v3(bank(s)[0]), v3(bank(s)[2])
        out[f"cylinder_head_{s}"], out[f"exhaust_manifold_{s}"] = placed(s, skins["head"]), placed(s, skins["exhaust"])
        out[f"valve_cover_body_{s}"] = cover_body(s)
        for i, x in enumerate(BORE_X):
            wall, piston = em.bore_and_piston(at_head(s, x, BORE_A, 0.0), u, bore, em.piston_depth(throw_angle(s, i), stroke, rod), cut)
            walls.append(wall)
            out[f"piston_{s}_{i + 1}"] = piston
        floors += [em.disc(at_head(s, x, a, 0.004), u, r * 0.95, 10) for x, a, r in DECK_HOLES]
        n, down = head_way(s, *IN_OUT), head_way(s, *IN_DOWN)
        ports = [em.rounded_rect(at_intake(s, x, 0.0, 0.004), n, down, IN_PORT[1], IN_PORT[0], 0.14) for x in IN_PORTS]
        ports += [em.rounded_rect(at_intake(s, 0.0, 0.0, 0.004), n, down, 0.68, 0.52, 0.14)]
        ports += [em.disc(at_intake(s, x, 0.0, 0.004 if abs(x) > 3 else -0.014), n, 0.19, 10) for x in IN_BOLTS]
        out[f"cylinder_head_{s}_ports"] = em.merge(ports)
        ports = [em.rounded_rect(at_head(s, px, EX_FACE - 0.004, EX_H), -inn, (1, 0, 0), wide / 2, EX_HIGH / 2, 0.25) for px, _, wide in EX_PORTS]
        ports += [em.disc(at_head(s, bx, EX_FACE - 0.004, bh), -inn, 0.17, 8) for px, half, _ in EX_PORTS for bx, bh in ex_bolts(px, half)]
        out[f"cylinder_head_{s}_exhaust_ports"] = em.merge(ports)
        out[f"cylinder_head_{s}_water"] = em.disc(p3(bank_x(s, -HEAD_HALF) - 0.056, on_head(s, *HEAD_WATER)), (-1, 0, 0), 0.55, 20)
    out["engine_block_water_holes"] = em.merge([em.disc((BLOCK_FRONT - 0.204, s * WATER_PORT[0], WATER_PORT[1]), (-1, 0, 0), 0.6, 20) for s in (1, -1)])
    out["engine_block_distributor_hole"] = em.disc((*DIST, DIST_SEAT + 0.004), (0, 0, 1), 0.7, 24)
    if ENGINE == "r4":
        line = np.array(FILLER_TUBE)
        out["oil_filler_tube"] = ca.skin(lambda p: ca.smax(ca.tube(p, line, [0.68] * len(line)), p[:, 2] - line[-1][2] + 0.1, 0.02),
                                         line.min(axis=0) - 1.1, line.max(axis=0) + 1.1, 0.09, 900)
    elif ENGINE == "289":
        out["pcv_hose"] = pcv_hose()
    else:
        for name, line, r_, n in (("draft_tube", DRAFT_TUBE, 0.42, 1700), ("choke_tube", CHOKE_TUBE, 0.17, 700)):
            line = np.array(line)
            out[name] = ca.skin(lambda p: ca.tube(p, line, [r_] * len(line)), line.min(axis=0) - 1.0, line.max(axis=0) + 1.0, 0.09 if r_ > 0.3 else 0.06, n)
        out["air_cleaner_holes"] = oil_bath_holes()
    out.update({"cylinder_bores": em.merge(walls), "engine_block_deck_holes": em.merge(floors)})
    return out


# make_fe.py's budgets, after this engine's own.
REDUCE = [
    *((f"cylinder_head_{s}_exhaust_faces", "n160") for s in (1, -1)), ("engine_block_ribs", "n72"),
    ("timing_cover_bolts", 0), ("timing_cover", "n640"), ("engine_block_water_port", "n100"), ("engine_block_distributor_boss", "n80"),
    ("valley_cover_bolts", 0), ("valley_cover", "n300"), ("valve_cover_bolt_seats", "n96"), ("oil_filler_cap", "n260"), ("oil_filler_top", "n260"), ("oil_filler_tube_cap", "n240"),
    ("cylinder_head_1_end_bolts", "n60"), ("cylinder_head_-1_end_bolts", "n60"), ("cylinder_head_1_end_plates", "n120"), ("cylinder_head_-1_end_plates", "n120"),
    ("intake_manifold_boss_seats", "n60"), ("intake_manifold_pad", "n700"), ("intake_clamps", "n120"), ("air_cleaner_lid_dimples", "n160"), ("air_cleaner_lid", "n2600"), ("air_cleaner_base", "n900"), ("air_cleaner_element", "n256"), ("air_cleaner_wingnut", 0),
    ("air_cleaner_snout", "n500"), ("air_cleaner_can", "n700"), ("air_cleaner_neck", "n300"), ("generator_fan_vanes", 0), ("generator_bracket", 0), ("generator_strap", "n80"), ("generator", "n500"), ("oil_filler_stand", "n400"), ("oil_filler_bolts", 0), ("draft_seat", "n200"), ("pcv", "n120"), ("distributor_vacuum", "n160"), ("linkage", "n80"), ("exhaust_manifold_outlet", "n400"), ("water_pump_bolts", "n60"), ("fan_clutch_strip", 0), ("fan_rivets", "n40"), ("oil_pan_bolts", 0),
    ("starter_band", "n200"), ("oil_filter_adapter", "n400"),
]
FINISHES = [
    ("engine_block_water_holes", BLACK), ("cylinder_head_1_water", BLACK), ("cylinder_head_-1_water", BLACK),
    *((f"cylinder_head_{s}_{k}", MACHINED) for s in (1, -1) for k in ("rail", "intake_faces", "exhaust_faces")),
    ("head_bolt", RED), ("valley_cover", CHROME), ("valve_cover", CHROME), ("valve_bolt", CHROME),
    ("oil_filler_cap", mat("breather_blue", (0.02, 0.12, 0.42), 0.1, 0.4)), ("oil_filler_top", CHROME), ("oil_filler_tube_cap", CHROME), ("oil_filler_tube", GLOSS_BLACK),
    ("intake_manifold_pad", MACHINED), ("intake_manifold_boss", MACHINED), ("intake_manifold_plenum_floor", BLACK), ("intake_manifold", CAST_ALUMINUM), ("intake", STEEL),
    ("linkage", STEEL), ("timing_cover_bolts", RED), ("timing_cover", RED), ("water_pump_bolts", STEEL),
    ("exhaust_manifold_bore", BLACK), ("exhaust_manifold_nuts", STEEL), ("exhaust_manifold_studs", STEEL), ("exhaust_manifold", CAST_IRON),
    ("air_cleaner_element", mat("filter_paper", (0.62, 0.45, 0.2), 0.0, 0.9)), ("air_cleaner_wingnut", CHROME), ("air_cleaner_lid", POLISHED), ("air_cleaner", GLOSS_BLACK),
    ("distributor_cap", BLACK), ("distributor_clamp", STEEL), ("distributor", BLACK),
    ("fan_rivets", STEEL), ("fan_blades", FAN_ORANGE), ("fan_hub", FAN_ORANGE),
    ("oil_filter_adapter", CAST_ALUMINUM), ("oil_pan_bolts", STEEL),
    *(f for f in make_fe.FINISHES if f[0] not in ("timing_cover", "distributor", "oil_filter_adapter")),
]


PLAIN_BLACK = mat("studebaker_black", (0.018, 0.018, 0.02), 0.15, 0.42)
PLAIN_FINISHES = [      # the 289's, ahead of the R4's
    ("head_bolt", PLAIN_BLACK), ("valley_cover", PLAIN_BLACK), ("valve_cover", GLOSS_BLACK), ("valve_bolt", STEEL),
    ("intake_manifold_pad", MACHINED), ("intake_manifold_plenum_floor", BLACK), ("intake_manifold", PLAIN_BLACK),
    ("timing_cover", PLAIN_BLACK), ("air_cleaner_lid", GLOSS_BLACK), ("fan_bolts", STEEL), ("fan_spacer", STEEL), ("fan", GLOSS_BLACK),
    ("pcv_hose", RUBBER), ("pcv", BRASS), ("distributor_vacuum", STEEL),
]


OLIVE = mat("studebaker_olive", (0.085, 0.092, 0.035), 0.1, 0.45)
EARLY_FINISHES = [      # the 232's; the fan, pulleys and filler are olive too
    ("head_bolt", OLIVE), ("valley_cover", OLIVE), ("valve_cover", GLOSS_BLACK), ("valve_bolt", STEEL),
    ("intake_manifold_pad", MACHINED), ("intake_manifold_plenum_floor", BLACK), ("intake_manifold", OLIVE), ("timing_cover", OLIVE),
    ("air_cleaner_holes", BLACK), ("air_cleaner_wingnut", STEEL), ("air_cleaner", GLOSS_BLACK),
    ("fan_bolts", STEEL), ("fan_spacer", STEEL), ("fan", OLIVE), ("crank_pulley", OLIVE), ("upper_pulley_bolts", STEEL), ("upper_pulley", OLIVE),
    ("oil_filler_stand", OLIVE), ("oil_filler_bolts", STEEL), ("oil_filler", GLOSS_BLACK), ("draft_seat", OLIVE), ("draft", BLACK), ("choke_tube", STEEL),
    ("generator_nut", STEEL), ("generator_post", STEEL), ("generator_end", GLOSS_BLACK), ("generator", GLOSS_BLACK), ("distributor_vacuum", STEEL),
]


def finish_for(name):
    mine, paint = {"r4": (FINISHES, RED), "289": (PLAIN_FINISHES + FINISHES, PLAIN_BLACK), "232": (EARLY_FINISHES + FINISHES, OLIVE)}[ENGINE]
    return next((finish for prefix, finish in mine if name.startswith(prefix)), paint)


def dressed_cleaner(d):
    {"r4": cleaner, "289": plain_cleaner, "232": oil_bath_cleaner}[ENGINE](d)


def vent(d):
    if ENGINE == "289":
        pcv(d)
    if ENGINE == "232":
        filler_and_draft(d)


STEPS = {"block": block, "valley": valley_cover, "deck": deck, "heads": heads, "covers": valve_covers, "intake": intake, "cleaner": dressed_cleaner,
         "linkage": linkage, "distributor": distributor, "manifolds": manifolds, "front": front, "bottom": bottom, "vent": vent}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--engine", default="r4", choices=("r4", "289", "232"), help="the R4, the plain 289 of 1963-64 or the 232 of 1951")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    use(args.engine)
    stem = "engine-studebaker" + ("" if ENGINE == "r4" else f"-{ENGINE}")
    sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", stem + ".glb"))
    tool, blender = (shutil.which(t) or t for t in (args.solidcraft, args.blender))
    for t in (tool, blender):
        if not os.path.exists(t):
            sys.exit(f"no {t}")
    d = SBC()
    for step in STEPS.values():
        step(d)
    with tempfile.TemporaryDirectory() as tmp:
        obj, script, thin = (os.path.join(tmp, f) for f in ("engine.obj", "engine.json", "thin.obj"))
        d.c.append(cmd("file.export_obj", path=obj))
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        print(f"building {stem}, skinning the castings", flush=True)
        with ThreadPoolExecutor(1) as pool:
            built = pool.submit(SolidCraft(tool).run, script, "--save", sc)
            cast = meshes()
            built.result()
        em.insert_meshes(SolidCraft(tool).run, sc, cast, tmp)
        make_fe.reduce_obj(obj, thin, blender, REDUCE)
        bodies = read_tris(thin)
    made = {n.replace(" ", "_") for n in bodies}
    missing = sorted(w for w in {c["params"]["body_name"] for c in d.c if "body_name" in c.get("params", {})} if w.replace(" ", "_") not in made)
    if missing:
        print("missing bodies: " + ", ".join(missing))
    merged = {}
    for name, (p, t) in bodies.items():
        p, nr, i = crease_normals(p, t)
        base = re.sub(r"([ _]\(-?\d+\))+$", "", name)
        if base in merged:
            mp, mn, mi = merged[base]
            merged[base] = (np.vstack([mp, p]), np.vstack([mn, nr]), np.concatenate([mi, i + len(mp)]))
        else:
            merged[base] = (p, nr, i)
    clash = sorted(set(merged) & set(cast))
    if clash:
        sys.exit("a mesh would replace a body of the same name: " + ", ".join(clash))
    merged.update(em.to_mm(cast))
    parts = [(name, p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36]), nr, i, finish_for(name)) for name, (p, nr, i) in merged.items()]
    write_glb(glb, parts)
    allp = np.concatenate([p for _, p, *_ in parts])
    print(f"{sc}\n{glb}: {len(parts)} bodies, {sum(len(i) for *_, i, _ in parts) // 3} triangles, extent "
          f"{np.round(allp.min(axis=0), 2).tolist()} to {np.round(allp.max(axis=0), 2).tolist()}")


if __name__ == "__main__":
    main()
