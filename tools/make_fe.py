#!/usr/bin/env python3
"""Build a Ford FE big-block V8 (the 352, 390, 427 or 428) in SolidCraft and export it as a game GLB.

    python3 tools/make_fe.py                            # the engine
    python3 tools/make_fe.py intake --intake single     # an aluminum intake for it: single, dualquad, tripower or weber
    python3 tools/make_fe.py headers --headers shorty   # a set of headers alone: long or shorty

The FE's sizes share one deck, 10.17 in from the crank, and one bore spacing, 4.63 in: they differ
in the bore and stroke, so one model stands for all of them. Its two banks are at 90 degrees with
the right one ahead. This is the late 1960s engine of the 390 GT and the 428 Cobra Jet: Ford blue,
stamped steel valve covers, a cast-iron dual-plane intake with one four-barrel, a round air
cleaner with a chrome lid, and the Cobra Jet's cast-iron exhaust manifolds.

The numbers are Ford's, read off its drawings (reference/parts/ford-fe/; notes.md there says which
one covers what): the block C7AE-6010-A, the medium-riser head C5AE-6049-G, the intake C6AE-9425-H,
the Cobra Jet's valve cover and pan, the timing cover, distributor, pulleys and thermostat housing.
The exhaust manifolds are traced from photos of a pair, set to scale by the head's bolt holes. It has:

  block         one outline across the engine, its skirts 2.67 in down past the crank; the valley
                with the oil gallery's ridge down its middle, the tappets' bosses leaning out along
                the banks and the slots the oil drains through; core plugs, the ribs down from
                the head bolts, the bellhousing flange
  heads         (the rocker gear on them is a part of its own, tools/valve_gear.py's)
                narrow, 5.56 in across: the FE's intake reaches out over them and carries the inner
                part of the valve cover's rail. The ports in tall bosses with a bolt over and under
                each and the Cobra Jet's pair at its sides; the plugs up between the bosses
  valve covers  stamped, painted, half on the head and half on the intake: five bolts, two on the
                head and three on the intake; the filler cap on the left one, the PCV valve on the right
  intake        cast iron, painted, as wide as the engine: a lug to the head round each port under
                the covers with the pushrods coming up through it, the rail along them, the eight
                runners in two levels, 1, 4, 6 and 7 on the upper one, the water
                crossover, the distributor's seat and the breather's hole
  carburetor    a four-barrel (make_slant6.py's) under a closed air cleaner with a snorkel
  distributor   upright at the left front, through the intake; the coil on the left head's front
  front         the aluminum timing cover, the water pump on its two arms, the damper and pulleys,
                the seven-blade clutch fan, the alternator at the right, the fuel pump at the left
  bottom        the Cobra Jet's front-sump pan, the oil filter hanging off its adapter at the left
                front, the starter at the right rear, the flywheel
  manifolds     the Cobra Jet's: the front three ports into a log, the back one into the outlet; the
                right one carried back over the starter, the left one down behind its last port

The aluminum intakes are the 428 Police Interceptor's for one four-barrel, the 427 low-riser's for
two and the tri-power's for three two-barrels, after photos of each (reference/parts/ford-fe/
intakes). They sit on the heads and the block as the stock one does, without carburetors. The
fourth is for four Weber 48 IDAs, with their linkage and fuel line; the carburetor is a part of
its own, weber.py's.

The headers are long tubes or shorties, after photos of a set of each (reference/parts/ford-fe/
headers): one flange over a head's four ports, four primaries, a collector with a three-bolt
outlet.

The intakes and the valley are blended solids (castings.py), put into the design as meshes, with
their machined faces drawn on them. Every part is a body of its own, drawn from numbers in this
script; to change the engine, change the numbers and run it again. The helpers are make_wedge.py's, make_bbc.py's, make_slant6.py's,
make_sbf.py's, make_sbc.py's and make_flathead.py's.

Writes resources/engines/engine-fe.sc, the SolidCraft design, and assets/parts/engine-fe.glb.
Needs SolidCraft's command line and Blender, as tools/make_flathead.py does.

The design is in inches with the crank on the X axis: +X toward the back of the car, +Y to its
right, +Z up, the block's middle on X = 0. The GLB is in the frame of the other engine models
(engine_assembly.gd): engine units of 0.22 m, the crank at Z -0.36. Node names follow
make_sbf.py's, +1 the right bank and -1 the left.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_flathead import (  # noqa: E402
    BLACK, CAST_ALUMINUM, CAST_IRON, MACHINED, MM, PORCELAIN, RUBBER, S45, SATIN_ALUMINUM, STEEL, ZINC,
    crease_normals, hull_outline, inch, outline_commands, read_tris, skp)
from make_sbc import BLENDER_REDUCE, CHROME, FILTER_CAN, HEADER, SBC, ccw, hose_neck, p3, unit, v3  # noqa: E402
from make_sbf import FORD_BLUE, grooves, shrunk  # noqa: E402
from make_bbc import pan_section  # noqa: E402
from make_slant6 import FOUR_BARREL_BORES, four_barrel, four_barrel_throats  # noqa: E402
from make_wedge import GLOSS_BLACK, ccw_outline, cut_corners, inset, limb_sections, rounded_section  # noqa: E402
import make_wedge  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import castings as ca  # noqa: E402
import engine_meshes as em  # noqa: E402
import weber  # noqa: E402
from make_vw import BRASS, POLISHED, mat  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Ford's: crank to deck; each size's bore, stroke and rod. The model's insides are the 390's.
DECK = 10.17
SIZES = {"352": (4.00, 3.50, 6.540), "390": (4.05, 3.78, 6.488), "427": (4.23, 3.78, 6.488),
         "428": (4.13, 3.98, 6.488)}
SIZE = "390"

# The block. Bores, ports and bolts are along each bank from the bank's middle.
BLOCK_FRONT = -10.75
BLOCK_BACK = 10.87
DECK_OUT = 2.78         # bank axis out to the deck's outer edge
HEAD_W = 5.56           # the deck and the head across, from there in
BANK_SHIFT = -0.44      # the right bank sits this far ahead of the block's middle, the left back
BORE_X = [-6.945, -2.315, 2.315, 6.945]     # 4.63 in apart
RAIL_Z = -2.67          # the pan rail
# The right half's outline up from the pan rail to the foot of the outer wall (|y|, z).
SKIRT = [(4.9, RAIL_Z), (4.9, 0.55), (5.2, 1.27)]
# The valley's side down from the deck's inner edge, in the head's frame (a, h), then the block's
# own floor (|y|, z), which the valley's casting covers.
VALLEY_SIDE = [(5.56, -1.0), (5.15, -1.7), (5.15, -3.4)]
VALLEY_FLOOR = [(2.75, 5.6), (1.6, 5.6), (0.5, 6.6)]
# The casting over it, off the block drawing's sections: the main oil gallery's ridge down the
# middle, the floor falling from it, the tappets' bosses along both sides, the columns under the
# heads' inner bolts, the oval holes the oil goes down through (x, y).
RIDGE = (7.6, 0.46)
VALLEY_LINE = [(3.4, 5.95), (2.7, 5.9), (1.75, 6.05), (0.75, 7.0)]
TAPPET_BOSS = 0.66
COLUMN = ((5.2, 4.82), 0.5, 2.6)        # a at its top and foot, radius, how far down
DRAINS = [(-3.1, 0.95), (1.88, 0.95), (6.5, 0.95), (-3.97, -0.95), (-2.17, -0.95), (2.82, -0.95)]
DRAIN_FOOT = 5.95
VALLEY_TRIANGLES = 6000
END_WALLS = [(BLOCK_FRONT + 0.01, -10.05), (10.1, BLOCK_BACK - 0.01)]
BELL_FLANGE = [(7.75, RAIL_Z), (8.15, 0.8), (7.8, 3.9), (5.7, 7.4), (2.5, 8.75)]
BELL_BOSSES = [(7.27, -1.16), (7.1, 3.4), (4.87, 7.1), (1.89, 8.2)]
CORE_PLUG_X = [-4.63, 0.0, 4.63]    # along the bank, between the cylinders
CORE_PLUG_DOWN = 3.15   # how far down the outer wall from the deck's edge
MOUNT_X = [-2.75, 1.55]     # the mounts' bosses, along the block, and how far down the wall
MOUNT_DOWN = 4.75

# What shows with the heads and intake off.
THROWS = [0, 90, 270, 180]
DECK_PLATE = 0.012
HEAD_BOLT_X = [-9.26, -4.63, 0.0, 4.63, 9.26]
HEAD_BOLT_A = (0.46, 5.10)
DECK_HOLES = ([(x, a, 0.27) for x in HEAD_BOLT_X for a in HEAD_BOLT_A] +
              [(x, 1.15, 0.24) for x in (-4.63, 0.0, 4.63)] + [(x, 4.4, 0.2) for x in (-4.63, 0.0, 4.63)] +
              [(x, 4.3, 0.36) for x in (-9.5, 9.5)])      # (x, a, radius)
LIFTER = (1.875, 6.775, 0.44, 0.35)     # |y|, z on its boss, radius, standing out
VALVE_X = [-7.95, -6.0, -3.35, -1.4, 1.4, 3.35, 6.0, 7.95]     # E I E I I E I E
PUSHROD_R = 0.16
PUSHROD_TOP = (3.74, 0.55)      # the ball in the rocker's adjuster, on the cover's rail (c, lift)

# The head, in its own frame: a in from the deck's outer edge, h up off the deck. The ledge the
# outer bolts are on, the wall over it back behind the ports' bosses, the cover's rail leaning 13
# degrees down toward the valley, the intake's face square to the deck.
HEAD_HALF = 10.23
RAIL_TILT = math.radians(13)
RAIL_O = (2.334, 4.42)      # the cover's outer bolts' line on the rail


def rail_ah(c, lift=0.0):
    """(a, h) of a point c in across the valve cover's rail from its outer bolts, lift off it."""
    s, k = math.sin(RAIL_TILT), math.cos(RAIL_TILT)
    return RAIL_O[0] + c * k + lift * s, RAIL_O[1] - c * s + lift * k


HEAD = [(0.0, 0.0), (HEAD_W, 0.0), (HEAD_W, 3.675), rail_ah(-0.42), (1.92, 4.15), (1.3, 3.3), (1.15, 1.8), (0.0, 1.8)]
HEAD_END_BEVEL = 0.2
HEAD_BOLT_LEDGE = 1.8
# The exhaust ports, in the face at a = 0: each one's boss (x from its middle, h), how far it
# runs back to the wall and stands proud, the opening (across, h from, to, corner).
EXHAUST_X = [-7.52, -2.89, 2.89, 7.52]
PORT_BOSS = [(-1.0, 0.12), (1.0, 0.12), (0.92, 2.2), (0.8, 3.2), (0.31, 4.41), (-0.31, 4.41), (-0.8, 3.2), (-0.92, 2.2)]
PORT_BOSS_BACK = 1.75
PORT_PROUD = 0.06
PORT_OPENING = (1.32, 1.35, 3.0, 0.3)
PORT_H = 2.2
# The manifolds' bolts: over and under each port, and the Cobra Jet's at its sides (x, h).
PORT_BOLTS_MID = [(x, h) for x in EXHAUST_X for h in (0.448, 4.008)]
PORT_BOLTS_SIDE = [(side * x, h) for side in (-1, 1) for x, h in ((1.75, 2.06), (6.38, 2.06), (4.14, 1.30), (8.77, 1.30))]
# The spark plugs: x where each comes out of the ledge, there (a, h), its way out, leaning 15
# degrees toward the head's middle.
PLUG_X = [-6.4, -1.8, 1.8, 6.4]
PLUG = (0.95, 1.95)
PLUG_WAY = (-0.5, 0.866)
PLUG_LEAN = math.tan(math.radians(15))
# The pocket under the cover, open toward the intake: c from and to, half long, corner, deep.
ROCKER_POCKET = (0.45, 4.0, 9.8, 0.45, 1.11)

# The intake's face on the head: the ports, the bolts.
INTAKE_X = [-7.115, -2.485, 2.485, 7.115]
INTAKE_PORT = (0.67, 0.965, 0.25, 1.765)     # half long, half high, corner, middle's h
INTAKE_BOLT_H = 1.908
INTAKE_O = -10.24
INTAKE_BOLTS = {1: [0.0, 4.51, 10.46, 15.09, 19.60], -1: [0.88, 5.39, 10.02, 15.97, 20.48]}

# Valve covers, in the rail's frame: x along the bank from its middle, c across the rail from
# the outer bolts toward the valley, lift up off it.
COVER_FLANGE = (-0.42, 5.05, 10.5, 1.3, 0.1)    # c from, to, half long, corner, thick
COVER_BOLTS = [(-4.28, 0.0), (4.28, 0.0), (-9.765, 3.78), (9.765, 3.78), (0.0, 4.48)]
COVER_SECTION = [(4.72, 0.0), (4.68, 0.7), (4.5, 1.9), (4.2, 2.75), (3.55, 3.0), (1.75, 3.0), (1.2, 2.75), (0.85, 1.75),
                 (0.62, 1.15), (0.33, 0.95), (0.3, 0.0)]
COVER_TOP = 3.0
COVER_HALF = 9.95       # the body, less room for the end bolts at its inner corners
COVER_END = 1.5
COVER_ROLL = (2.4, 0.06)
COVER_MID = 2.5
COVER_NOTCH = (0.62, 0.55)      # round the inner middle bolt: how deep, how far along
FILLER = (-5.4, 2.55)       # on the left cover, toward its front (x, c)
PCV = (6.6, 2.5)            # on the right one, toward its back

# The intake, in the car's frame.
INTAKE_ENDS = (-10.72, 10.84)
INTAKE_FOOT = 9.175         # on the block's end walls
SKIN_Z = 10.7               # its deck between the runners
TROUGH_H = 2.95             # the floor of the trough the pushrods come through, h off the deck
RAIL_A = (6.55, 7.15)       # the rail along it, a from and to
WALL_Y = 6.4
WALL_FOOT_Z = 12.0
TROUGH_END = 9.45           # the trough is closed past here, along the bank
RAIL_HALF = 10.2            # and the rail round it ends
LUG = (1.6, 2.4)            # round each port: half long, its top between the pushrods' tubes, h
# Each runner from above, from its port's end at the wall in to the plenum: (x, y), and whether it
# is on the upper level: 1, 4, 6 and 7 are, as on the Police Interceptor's and the Cobra Jet's.
RUNNERS = [
    ([(-7.555, 6.6), (-7.5, 4.6), (-6.5, 2.5), (-4.6, 1.2), (-2.0, 0.9)], 1),
    ([(-2.925, 6.6), (-2.95, 4.6), (-2.6, 2.9), (-1.6, 1.2)], 0),
    ([(2.045, 6.6), (2.3, 4.6), (2.35, 2.9), (1.6, 1.2)], 0),
    ([(6.675, 6.6), (6.6, 4.6), (5.8, 2.6), (4.2, 1.3), (2.0, 0.9)], 1),
    ([(-6.675, -6.6), (-6.75, -4.6), (-5.9, -2.5), (-4.3, -1.2), (-2.0, -0.9)], 0),
    ([(-2.045, -6.6), (-2.1, -4.6), (-1.9, -3.0), (-1.3, -1.2)], 1),
    ([(2.925, -6.6), (2.75, -4.6), (2.3, -3.0), (1.4, -1.2)], 1),
    ([(7.555, -6.6), (7.4, -4.6), (6.4, -2.4), (4.6, -1.2), (2.0, -0.9)], 0),
]
# Their tops along them, low and upper level, how wide, and how round their shoulders.
RUNNER_TOPS = ([(0.0, 11.95), (0.12, 12.15), (0.5, 12.3), (1.0, 12.2)], [(0.0, 11.95), (0.12, 12.3), (0.45, 13.05), (1.0, 13.2)])
RUNNER_WIDTHS = ([(0.0, 1.6), (1.0, 1.7)], [(0.0, 1.65), (0.4, 1.8), (1.0, 1.9)])
RUNNER_ROUND = 0.4
INTAKE_TRIANGLES = 12000
PAD_X = 0.09
PAD = (2.2, 1.95, 0.4)      # half long, half wide between its ears, thick
PAD_TOP = 13.8
PAD_EAR = 0.52              # round each of the carburetor's studs
PLENUM = (2.25, 2.0)
BORE_FOOT = 11.9            # the bores are dark from there down
CROSSOVER = [(0.3, 11.0), (0.9, 12.1), (4.6, 12.1), (5.9, 11.6)]    # over the front's right (y, z)
CROSSOVER_BACK = -8.75
DIST = (-9.455, -1.57)
DIST_SEAT = 10.95
DIST_BOSS_TOP = 7.5     # the block's own boss under it
BOLT_BOSS = 1.95            # the intake's bolts' bosses, in from the head's face
HOLE_FOOT = 1.7             # the pushrods' holes are dark from there down, h
# Bosses on it: (x, y), top, radius. The first two have plugs in them, the rest are for brackets.
INTAKE_BOSSES = [((-9.25, 2.1), 12.25, 0.62), ((-7.28, -0.2), 11.1, 0.62), ((-8.35, -4.35), 12.1, 0.42), ((6.0, -4.9), 12.0, 0.4),
                 ((-0.2, 3.0), 12.35, 0.42), ((9.6, 4.1), 11.9, 0.42), ((9.75, -3.6), 11.9, 0.42)]
BREATHER = (8.3, 0.0, 11.55)
BREATHER_R = 1.8            # its seat's boss
STUDS = [(x, y) for x, y, r in FOUR_BARREL_BORES if r < 0.4]
ROUND_BORES = [(x, y, r, r) for x, y, r in FOUR_BARREL_BORES if r > 0.4]     # (x, y) on the pad's middle, half long, half wide
TWO_STUDS = [(x, y) for x in (-1.81, 1.81) for y in (-2.58, 2.58)]
TWO_BORES = [(0.12, y, 0.84, 0.84) for y in (-0.97, 0.97)]
# The intakes: each carburetor's pad (x, half long and half wide between its ears), the bores and
# studs in it, its ears' radius at the stud and at the root, how thick it is, the runners, the bosses, the breather. The iron one's is the Cobra Jet's plain cap; the
# others' own tube is after the photos.
INTAKES = {
    "iron": {"pads": [(PAD_X, *PAD[:2])], "bores": ROUND_BORES, "studs": STUDS, "runners": RUNNERS, "tops": RUNNER_TOPS,
             "ear": (PAD_EAR, PAD_EAR), "thick": PAD[2], "bosses": INTAKE_BOSSES, "breather": BREATHER, "breather_r": BREATHER_R},
    "single": {"pads": [(PAD_X, *PAD[:2])], "bores": [(0.0, y, 1.72, 0.8) for y in (-0.9, 0.9)], "studs": STUDS, "runners": RUNNERS,
               "tops": RUNNER_TOPS,
               "ear": (0.48, 0.8), "thick": 0.36, "bosses": INTAKE_BOSSES[:4] + INTAKE_BOSSES[5:] + [((4.1, 3.4), 12.0, 0.42), ((6.35, -2.75), 12.9, 0.36), ((5.45, -3.2), 12.9, 0.36), ((-4.35, -2.75), 12.95, 0.42)],
               "breather": BREATHER, "breather_r": BREATHER_R},
    "dualquad": {"pads": [(-3.75, 2.15, 1.95), (3.85, 2.15, 1.95)], "ear": (0.48, 0.95), "thick": 0.12, "bores": ROUND_BORES, "studs": STUDS, "runners": [
        ([(-7.555, 6.6), (-7.35, 4.6), (-6.3, 2.9), (-4.8, 1.3)], 1),
        ([(-2.925, 6.6), (-2.95, 4.6), (-3.1, 2.8), (-3.3, 1.0)], 0),
        ([(2.045, 6.6), (2.3, 4.6), (2.8, 2.8), (3.3, 1.0)], 0),
        ([(6.675, 6.6), (6.6, 4.6), (5.9, 2.9), (4.8, 1.3)], 1),
        ([(-6.675, -6.6), (-6.65, -4.6), (-5.9, -2.9), (-4.6, -1.3)], 0),
        ([(-2.045, -6.6), (-2.15, -4.6), (-2.6, -2.8), (-3.2, -1.0)], 0),
        ([(2.925, -6.6), (2.95, -4.6), (3.1, -2.8), (3.4, -1.0)], 0),
        ([(7.555, -6.6), (7.2, -4.6), (6.1, -2.9), (4.7, -1.3)], 1)],
        "tops": ([(0.0, 11.95), (0.15, 12.1), (1.0, 12.3)], [(0.0, 11.95), (0.15, 12.25), (0.6, 12.9), (1.0, 13.0)]),
        "bosses": INTAKE_BOSSES[:3] + INTAKE_BOSSES[5:] + [((0.05, 2.9), 11.05, 0.36), ((0.05, -2.9), 11.05, 0.36)],
        "breather": (8.55, 0.0, 11.55), "breather_r": 1.4, "tube": True},
    "tripower": {"pads": [(-4.05, 1.17, 2.1), (1.1, 1.45, 2.2), (6.25, 1.17, 2.1)], "ear": (0.44, 0.85), "thick": 0.12, "bores": TWO_BORES, "studs": TWO_STUDS, "runners": [
        ([(-7.555, 6.6), (-7.45, 4.6), (-6.5, 2.9), (-4.6, 1.5)], 0),
        ([(-2.925, 6.6), (-2.95, 4.6), (-2.5, 2.6), (-1.6, 0.8)], 0),
        ([(2.045, 6.6), (2.2, 4.6), (2.7, 2.6), (3.4, 0.8)], 0),
        ([(6.675, 6.6), (6.7, 4.6), (6.5, 2.8), (6.1, 1.2)], 0),
        ([(-6.675, -6.6), (-6.6, -4.6), (-5.8, -2.9), (-4.4, -1.5)], 0),
        ([(-2.045, -6.6), (-2.1, -4.6), (-1.8, -2.6), (-1.2, -0.8)], 0),
        ([(2.925, -6.6), (3.0, -4.6), (3.2, -2.6), (3.7, -0.8)], 0),
        ([(7.555, -6.6), (7.4, -4.6), (6.9, -2.8), (6.2, -1.2)], 0)],
        "tops": ([(0.0, 11.95), (0.15, 12.15), (0.6, 12.45), (1.0, 12.5)],) * 2,
        "bosses": INTAKE_BOSSES[:3] + INTAKE_BOSSES[5:] + [((0.0, 3.6), 11.05, 0.36), ((0.2, -3.6), 11.05, 0.36)],
        "breather": (8.75, 0.0, 11.55), "breather_r": 1.35, "tube": True, "log": (1.3, 12.6)},
    "weber": {"pads": [], "bores": [], "studs": [], "webers": True, "bosses": INTAKE_BOSSES[:2] + INTAKE_BOSSES[5:],
              "breather": BREATHER, "breather_r": BREATHER_R},
    # tools/make_blower.py's, which has its own design: a box (front and back along x, half wide at
    # its foot and top) up to the blower's case, a runner bulging out of its side to each port.
    "blower": {"pads": [], "bores": [], "studs": [], "bosses": INTAKE_BOSSES[:3], "top": 16.2, "triangles": 8000, "box": (-4.6, 10.8, 4.45, 5.25)},
}
# Four upright Webers (weber.py), a barrel to a cylinder: each runner turned up out of the head to
# a pad of its own. The carburetors' middles from their bank's, their y, the pads' tops.
WEBER_X = (-4.8, 4.8)
WEBER_Y = 4.6
WEBER_PAD = 13.5
WEBER_BASE = WEBER_PAD + 0.06       # on their gaskets
RISER_R = (0.86, 1.22)              # each runner's radius at the port and at the pad
FINS = (-6.3, 6.1, 11.42)           # the deck's fins between the banks, from and to, their tops
FIN_Y = [0.46 * k for k in range(-4, 5)]
FIN_W = 0.3
LINK_X = 0.0                        # the rod across from bank to bank
LINK_ARM = 1.55
# The line from the left front Weber: round behind the distributor and down between it and the
# thermostat's housing, under the vacuum advance, behind the coil to the pump's fitting.
FUEL_LINE = [(-6.4, -2.2, 17.93), (-7.2, -0.9, 17.0), (-7.6, 0.5, 15.2), (-8.6, 1.2, 13.6), (-9.9, 1.2, 13.15), (-11.35, 0.2, 12.75), (-12.0, -1.6, 11.6), (-11.75, -4.0, 10.9),
             (-11.3, -5.3, 9.9), (-10.98, -5.74, 8.5), (-10.98, -5.76, 5.5), (-10.98, -5.8, 2.9), (-10.8, -6.3, 1.5), (-10.35, -7.5, 1.3), (-10.2, -8.35, 1.5),
             (-10.55, -8.55, 1.6), (-10.95, -8.24, 1.6)]
BREATHER_TUBE = [(0.0, 0.0), (0.0, 0.8), (0.35, 1.5), (0.85, 2.1), (1.05, 2.8), (1.05, 3.1)]     # back and up from its seat, to the cap's foot
BREATHER_CAP = (1.3, 1.0)       # radius, tall
THERMOSTAT = (1.95, 10.95)      # on the front face (y, z)

# The air cleaner: radius, the tub's height, the snorkel's way, how far out it reaches, its size.
CLEANER = (8.4, 2.5)
SNORKEL = ((-0.8, 0.6), 13.2, 3.6, 1.9)

DIST_VACUUM = (-0.62, -0.78, 0.0)
CLAMP_WAY = (0.35, 0.94)
COIL = ((-12.05, -6.6, 6.0), (0.0, -0.28, 0.96))

# The front: the timing cover's bolts (y, z), up the right side and down the left.
TIMING_BOLTS = [(4.33, -1.80), (4.18, 1.80), (4.0, 5.58), (1.82, 8.66), (-2.44, 8.26), (-4.67, 4.61), (-4.30, 1.06),
                (-4.13, -1.58)]
TIMING_FACE = -12.0
COVER_SEAL_X = -12.75
PUMP = (0.0, 7.9)
PUMP_ARMS = [((4.5, 8.65), 0.5), ((5.0, 5.58), 0.5)]
PUMP_FLANGE = -11.15
PUMP_ARM = [(-11.0, 4.45, 7.15), (-11.95, 4.1, 7.2), (-12.6, 2.8, 7.5), (-12.75, 1.0, 7.8)]    # each arm's middle, foot to body
PUMP_FACE = -13.6
DAMPER = (-13.1, -14.75)
DAMPER_R = 3.75
BELT_BACK = -15.55
CRANK_PULLEY_R = 3.41
PUMP_PULLEY_R = 3.66
PUMP_HUB = -17.95
FAN_X = -19.9
FAN_R = 9.0
ALTERNATOR = (8.6, 9.3)
ALT_PULLEY_R = 1.45
FUEL_PUMP = (-12.4, -7.15, 2.35)

# The bottom.
FLYWHEEL = (11.6, 0.9, 7.1)
STARTER = (8.1, 0.3)
PAN_FLANGE = (-12.05, 11.05)
PAN_FLANGE_Y = 5.1
PAN_TRAY = (-11.85, 10.9, 4.5, -3.35)
PAN_SECTIONS = [(-11.75, 3.85, -7.0, 0.6), (-11.15, 3.95, -7.77, 0.9), (-1.75, 3.95, -8.47, 0.9), (0.6, 3.95, -6.9, 0.9),
                (2.9, 3.95, -4.95, 0.8), (10.3, 3.95, -4.8, 0.8), (10.8, 3.8, -4.3, 0.6)]
PAN_DRAIN = (-3.4, -8.36)
OIL_FILTER = (-7.6, -7.7, -0.35)


# The exhaust manifolds, in the exhaust face's frame: x along the bank, v up the face from the
# deck, out from it. The outlines were traced in the pixels of two straight-on photos, and are set
# to scale and level by two of the head's bolt holes in each.
def from_photo(p0, at0, px_per_in, lean, forward):
    """A photo's pixels to (x, v): the pixel p0 is the bolt hole at0; forward is +1 where the
    photo's right is toward the engine's back."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))

    def to_face(p):
        dx, dy = (p[0] - p0[0]) / px_per_in, (p0[1] - p[1]) / px_per_in
        return at0[0] + forward * (dx * c + dy * s), at0[1] - dx * s + dy * c
    return to_face


# exhaust-manifolds/428-cj-left-late-c8oe-9431-b.jpg and 428-cj-right-late-c9oe-9430-d.jpg.
LEFT_PHOTO = from_photo((419, 179), (1.75, 2.06), 32.6, 4.0, 1)
RIGHT_PHOTO = from_photo((594, 202), (-6.38, 2.06), 22.4, 2.8, -1)
MANIFOLD_OUTLINE = {
    -1: [LEFT_PHOTO(p) for p in (
        (84, 165), (94, 155), (143, 155), (151, 166), (154, 190), (170, 208), (200, 216), (226, 214), (237, 198),
        (236, 160), (246, 147), (290, 145), (300, 156), (305, 180), (325, 205), (350, 219), (385, 220), (408, 206),
        (420, 178), (421, 145), (440, 136), (478, 134), (500, 138), (515, 160), (535, 158), (560, 134), (590, 126),
        (620, 135), (631, 165), (630, 200), (612, 230), (594, 262), (572, 300), (560, 335), (545, 385), (505, 412),
        (470, 392), (440, 358), (410, 333), (380, 315), (330, 306), (280, 306), (230, 300), (150, 285), (108, 270),
        (92, 250), (88, 225), (85, 195))],
    1: [RIGHT_PHOTO(p) for p in (
        (596, 178), (603, 165), (640, 165), (650, 178), (652, 225), (648, 245), (630, 264), (590, 280), (540, 296),
        (480, 309), (440, 312), (400, 306), (360, 292), (325, 285), (290, 286), (262, 275), (250, 250), (255, 215),
        (262, 186), (272, 176), (300, 178), (308, 195), (318, 215), (345, 228), (362, 228), (364, 190), (371, 178),
        (404, 178), (412, 190), (415, 222), (427, 238), (470, 238), (489, 224), (495, 182), (501, 170), (532, 170),
        (540, 185), (543, 210), (560, 222), (585, 212))],
}
# The body's faces from back to front: how far out, how far inside the outline.
MANIFOLD_DEPTH = [(0.35, 0.3), (0.55, 0.1), (0.9, 0.0), (1.4, 0.0), (1.75, 0.1), (2.0, 0.23), (2.17, 0.38), (2.25, 0.5)]
# The outlet's limb: middles (x, v, out), its size across the face and through.
MANIFOLD_NECK = {
    1: [(5.4, -0.1, 1.35, 2.2, 1.7), (7.4, 0.75, 1.55, 3.0, 2.3), (9.3, 0.65, 2.3, 3.05, 2.6), (11.2, -0.45, 3.25, 3.0, 2.7),
        (12.9, -1.55, 4.0, 2.9, 2.7), (13.9, -2.15, 4.3, 2.9, 2.7)],
    -1: [(*LEFT_PHOTO(p), out, w, h) for p, out, w, h in (
        ((408, 262), 1.3, 2.7, 1.7), ((455, 315), 1.4, 3.0, 2.0), ((508, 365), 1.75, 3.1, 2.4), ((560, 388), 2.2, 3.0, 2.6),
        ((598, 380), 2.5, 2.85, 2.7), ((620, 370), 2.65, 2.8, 2.7))],
}
MANIFOLD_FLANGE_T = 0.45
MANIFOLD_BORE = 1.1

# The headers: where the collector's mouth is on the right bank (x along it, y, z) and its axis, the
# primaries' diameter, how far each stands out of its port before it turns, how far ahead of the
# mouth each turns into it, the bends' radius; how long the collector narrows, how much pipe follows
# it and that pipe's radius, how deep the flutes between the primaries run.
HEADERS = {
    "shorty": {"mouth": (4.8, 12.7, -0.2), "axis": (0.48, 0.0, -0.877), "dia": 1.75, "out": (3.1, 2.18, 3.0, 2.18), "run": (1.3, 2.4, 1.4, 1.4), "radius": 1.8, "merge": (2.1, 0.35, 1.5), "fluted": 0.0},
    "long": {"mouth": (9.5, 12.5, -6.6), "axis": (0.9, 0.0, -0.42), "dia": 2.0, "out": (2.6, 2.0, 2.6, 2.0), "run": (14.0, 11.0, 7.0, 3.0), "radius": 2.0, "merge": (3.4, 5.6, 1.75), "fluted": 1.0}}
HEADER_PORT_H = 2.175
# Which of the collector's four mouths each primary goes to, front to back: out (1) or in, back (1) or front.
HEADER_MOUTHS = [(1, -1), (-1, -1), (1, 1), (-1, 1)]
HEADER_SPREAD = 1.02        # between the mouths, of the tubes' diameter
HEADER_FLANGE_T = 0.375
HEADER_NECK = 0.5           # out of the flange, from the port's shape to round
# The flange: a plate at each port (x from its middle, h, corner), an ear up round one bolt and one
# down round the other, joined by a bar along their feet (h from and to).
HEADER_PLATE = [(-0.95, 2.85, 0.2), (0.95, 2.85, 0.2), (0.95, 1.5, 0.2), (-0.95, 1.5, 0.2), (0.0, 4.008, 0.42), (0.0, 0.448, 0.42)]
HEADER_BAR = (0.2, 1.2)
HEADER_BORE = (1.32, 1.65, 0.3)     # the port in it: across, tall, corner
COLLECTOR_FLANGE = (0.375, 2.05, 0.42)  # the outlet's: thick; the three bolts, out from its bore's middle; round each
HEAT_VALVE = 1.1        # the right one's outlet: the heat valve's body, this thick


def bank(s):
    """Unit vectors of bank s (+1 right, -1 left) in (y, z): up its axis, out across its
    deck, and in across it toward the valley."""
    return np.array([s * S45, S45]), np.array([s * S45, -S45]), np.array([-s * S45, S45])


def deck_edge(s):
    u, out, _ = bank(s)
    return DECK * u + DECK_OUT * out


def on_head(s, a, h):
    """(y, z) of a point a in from bank s's deck's outer edge and h up off it."""
    u, _, inn = bank(s)
    return deck_edge(s) + a * inn + h * u


def bank_x(s, x):
    return x + s * BANK_SHIFT


def both(right):
    """The right half's outline points (y, z), low to high, and the left half's mirrored."""
    return ccw([tuple(map(float, p)) for p in right] + [(-float(y), float(z)) for y, z in reversed(right)])


def wrap(circles):
    """The circles [(center, r)] that lie on the outline round them all, in order round it,
    counterclockwise, for hull_outline()."""
    pts = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t), k) for k, (c, r) in enumerate(circles)
           for t in np.linspace(0, 2 * math.pi, 180, endpoint=False)]
    pts.sort()
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    chains = []
    for run in (pts, pts[::-1]):
        chain = []
        for q in run:
            while len(chain) > 1 and turn(chain[-2], chain[-1], q) <= 1e-9:
                chain.pop()
            chain.append(q)
        chains += chain[:-1]
    order = [q[2] for q in chains]
    return [circles[k] for i, k in enumerate(order) if k not in order[:i]]


def wrapped(circles, first=1):
    """Sketch commands for the outline round circles, whichever of them lie on it."""
    return outline_commands(*hull_outline(wrap(circles)), first=first)


# The block.

def outer_wall(s, down):
    """A point `down` inches down bank s's outer wall from the deck's edge, the way down it
    and its outward normal, as (y, z)."""
    a, b = deck_edge(s), np.array([s * SKIRT[-1][0], SKIRT[-1][1]])
    along = unit(b - a)
    n = np.array([along[1], -along[0]])
    if n[0] * s < 0:
        n = -n
    return a + down * along, along, n


def block(d):
    side = [on_head(1, *q) for q in VALLEY_SIDE]
    sk = d.sketch("YZ", "Block", offset=BLOCK_FRONT)
    d.poly(both(SKIRT + [deck_edge(1), on_head(1, HEAD_W, 0.0)] + side + VALLEY_FLOOR))
    d.finish()
    d.extrude(sk, "engine_block", BLOCK_BACK - BLOCK_FRONT)
    # The valley's end walls, which the intake's ends sit on.
    for k, (x0, x1) in enumerate(END_WALLS):
        sk = d.sketch("YZ", f"Valley end {k}", offset=x0)
        d.poly(both([(2.7, 5.9)] + side[::-1] + [on_head(1, HEAD_W, -0.02)]))
        d.finish()
        d.extrude(sk, f"engine_block_end_{k}", x1 - x0)

    sk = d.sketch("YZ", "Bell flange", offset=BLOCK_BACK - 0.5)
    d.poly(both(BELL_FLANGE))
    d.finish()
    d.extrude(sk, "engine_block_bell_flange", 0.52)     # a little past the block's back, not flush with it
    sk = d.sketch("YZ", "Bell bosses", offset=BLOCK_BACK - 0.5)
    for y, z in BELL_BOSSES:
        for side_ in (1, -1):
            d.circle((side_ * y, z), 0.45)
    d.finish()
    d.extrude(sk, "engine_block_bell_bosses", 0.25, "negative")

    for s in (1, -1):
        # The core plugs set in raised rings, the ribs down from the head bolts.
        c, along, n = outer_wall(s, CORE_PLUG_DOWN)
        sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), f"Core plug rings {s}")
        for x in CORE_PLUG_X:
            d.circle(to2d(p3(bank_x(s, x), c)), 1.12)
            d.circle(to2d(p3(bank_x(s, x), c)), 0.89)
        d.finish()
        d.extrude(sk, f"engine_block_plug_rings_{s}", 0.14)
        sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), f"Core plugs {s}")
        for x in CORE_PLUG_X:
            d.circle(to2d(p3(bank_x(s, x), c)), 0.88)
        d.finish()
        d.extrude(sk, f"freeze_plug_{s}", 0.05)
        top = outer_wall(s, 0.02)[0]
        for k, x in enumerate(HEAD_BOLT_X):
            d.cylinder(f"engine_block_ribs_{s} ({10 + k})", p3(bank_x(s, x), top - 0.12 * n), v3(along), 0.8,
                       CORE_PLUG_DOWN - 1.1)
        # The mounts' bosses low between the plugs.
        c, _, n = outer_wall(s, MOUNT_DOWN)
        for k, x in enumerate(MOUNT_X):
            d.cylinder(f"engine_block_mount_{s} ({10 + k})", p3(x, c - 0.3 * n), v3(n), 1.15, 0.75)


def valley_field(p):
    """The tappets' valley, standing just proud of the block's own walls below their tops."""
    x, y, z = p.T
    ay = np.abs(y)
    fx0, fx1 = END_WALLS[0][1], END_WALLS[1][0]
    solid = ca.outline(ay, z, [(-1, 4.0), (9, 4.0), (9, 5.9)] + VALLEY_LINE + [(-1, 7.0)])
    solid = ca.smin(solid, ca.rod(p, (-14, 0, RIDGE[0] - RIDGE[1]), (14, 0, RIDGE[0] - RIDGE[1]), RIDGE[1]), 0.4)
    ly, lz, _, _ = LIFTER
    for s in (1, -1):
        u = v3(bank(s)[0])
        more, less = z / S45 - 7.39, 12.95 - s * y / S45
        a, h = (more + less) / 2, (more - less) / 2
        # The side wall: under the block's own at its top, over it from a little way down.
        wall = ca.outline(a, h, [(5.60, 0.5), (5.60, -0.45), (5.5, -0.55), (5.5, -1.0), (5.09, -1.7), (5.09, -6.0), (-9.0, -6.0), (-9.0, 0.5)])
        q = np.stack([x - bank_x(s, 0.0), a, h], axis=1)
        for bolt in HEAD_BOLT_X[1:4]:
            wall = ca.smin(wall, ca.rod(q, (bolt, COLUMN[0][0], 0.4), (bolt, COLUMN[0][1], -COLUMN[2]), COLUMN[1], 0.25), 0.25)
        solid = ca.smin(solid, wall, 0.7)
        for v in VALVE_X:
            seat = np.array([bank_x(s, v), s * ly, lz])
            solid = ca.smin(solid, ca.post(p, seat - 1.6 * u, u, TAPPET_BOSS, 1.59, 0.05, 0.05), 0.28)
        for bore in BORE_X:     # a cylinder's pair in one lump
            seat = np.array([bank_x(s, bore), s * ly, lz])
            solid = ca.smin(solid, ca.rod(p, seat - np.array([0.8, 0, 0]) - 0.85 * u, seat + np.array([0.8, 0, 0]) - 0.85 * u, 0.6), 0.3)
    solid = ca.smin(solid, ca.post(p, (*DIST, 4.5), (0, 0, 1), 1.22, DIST_BOSS_TOP - 4.5, 0.05), 0.35)
    ends = np.minimum(x - fx0 - 0.04, fx1 - 0.04 - x)
    solid = ca.smin(solid, ca.smax(ends, z - INTAKE_FOOT + 0.35, 0.3), 0.5)
    for x_, y_ in DRAINS:
        solid = ca.smax(solid, -ca.box(p, (x_ - 0.42, y_ - 0.23, DRAIN_FOOT), (x_ + 0.42, y_ + 0.23, 12.0), 0.22), 0.06)
    # Nothing over the decks, nor up through the end walls' tops.
    for s in (1, -1):
        h = (z / S45 - 7.39 - 12.95 + s * y / S45) / 2
        solid = ca.smax(solid, h + 0.05, 0.03)
    return solid


def in_valley(p):
    """Which points are on the valley's side of the decks' inner edges, the bores' side being left out."""
    a, h = (12.95 - np.abs(p[:, 1]) / S45 + p[:, 2] / S45 - 7.39) / 2, (p[:, 2] / S45 - 7.39 - 12.95 + np.abs(p[:, 1]) / S45) / 2
    return (h < -0.1) | (a > 5.0)


# The insides.

def throw_angle(s, i):
    return THROWS[i] - s * 45


def bore_cut(stroke, rod):
    return max(em.piston_depth(throw_angle(s, i), stroke, rod) for s in (1, -1) for i in range(4)) + 1.0


def deck(d):
    """The bores cut down each bank, and the machined deck plate round them with its holes."""
    bore, stroke, rod = SIZES[SIZE]
    cut = bore_cut(stroke, rod)
    for s in (1, -1):
        u = bank(s)[0]
        # The cut starts a little above the deck: from on it, the kernel fails imprinting.
        lift = 0.05
        sk, to2d = d.plane(p3(0.0, deck_edge(s) + lift * u), (1, 0, 0), v3(u), f"Bores {s}")
        for x in BORE_X:
            c = to2d(p3(bank_x(s, x), on_head(s, DECK_OUT, lift)))
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*c), radius=round(bore / 2 * MM, 4), sides=36))
        d.finish()
        d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(cut + lift), direction="negative",
                       operation="cut", targets=["engine_block"], name=f"Bores cut {s}"))
        sk, to2d = d.plane(p3(0.0, deck_edge(s)), (1, 0, 0), v3(u), f"Deck {s}")
        c0 = to2d(p3(bank_x(s, -HEAD_HALF), on_head(s, 0.0, 0.0)))
        c1 = to2d(p3(bank_x(s, HEAD_HALF), on_head(s, HEAD_W, 0.0)))
        d.c.append(cmd("sketch.rectangle.two_point", p0=skp(min(c0[0], c1[0]), min(c0[1], c1[1])),
                       p1=skp(max(c0[0], c1[0]), max(c0[1], c1[1]))))
        for x in BORE_X:
            c = to2d(p3(bank_x(s, x), on_head(s, DECK_OUT, 0.0)))
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*c), radius=round(bore / 2 * MM, 4), sides=36))
        for x, a, r in DECK_HOLES:
            c = to2d(p3(bank_x(s, x), on_head(s, a, 0.0)))
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*c), radius=round(r * MM, 4), sides=10))
        d.finish()
        d.extrude(sk, f"engine_block_deck_{s}", DECK_PLATE)


# The heads.

def head_outline(s):
    return [tuple(on_head(s, a, h)) for a, h in HEAD]


def face_frame(s):
    """Bank s's exhaust face at the deck's edge, out on the ports' bosses (y, z), and the way up it
    and out of it in 3D."""
    u, out, _ = bank(s)
    return deck_edge(s) + PORT_PROUD * out, v3(u), v3(out)


def plug_exits(s):
    """Where each of bank s's plugs comes out of the head and its way out, both in 3D."""
    u, _, inn = bank(s)
    way = v3(PLUG_WAY[0] * inn + PLUG_WAY[1] * u)
    return [(p3(bank_x(s, x), on_head(s, *PLUG)), unit(way - np.array([math.copysign(PLUG_LEAN, x), 0, 0]))) for x in PLUG_X]


def heads(d):
    bevel = HEAD_END_BEVEL
    for s in (1, -1):
        nm = f"cylinder_head_{s}"
        x0, x1 = bank_x(s, -HEAD_HALF), bank_x(s, HEAD_HALF)
        u, out, _ = bank(s)
        sk = d.sketch("YZ", f"Head {s}", offset=x0 + bevel)
        d.poly(ccw(head_outline(s)))
        d.finish()
        d.extrude(sk, nm, x1 - x0 - 2 * bevel)
        small = shrunk(head_outline(s), bevel * 0.5)
        for k, (xf, xb) in enumerate(((x0, x0 + bevel), (x1, x1 - bevel))):
            sks = []
            for x, outline in ((xf, small), (xb, head_outline(s))):
                sk = d.sketch("YZ", f"Head {s} end {k} at {x:.3f}", offset=x)
                d.poly(ccw(outline))
                d.finish()
                sks.append(sk)
            d.loft(f"{nm} ({10 + 10 * k})", sks)

        # The ports' bosses, the ears for the bolts at their sides, the dark openings and holes.
        o, up, n = face_frame(s)
        at = lambda x, h, out_=0.0: p3(bank_x(s, x), o) + h * up + out_ * n
        sk, to2d = d.plane(at(0, 0), (1, 0, 0), n, f"Port bosses {s}")
        for x in EXHAUST_X:
            d.poly(ccw([to2d(at(x + px, h)) for px, h in PORT_BOSS]))
        d.finish()
        d.extrude(sk, f"{nm}_port_bosses", PORT_BOSS_BACK, "negative")
        for k, (x, h) in enumerate(PORT_BOLTS_SIDE):
            d.cylinder(f"{nm}_port_ears ({10 + k})", at(x, h, -1.5), n, 0.84, 1.49)
        w, h0, h1, r = PORT_OPENING
        sk, to2d = d.plane(at(0, 0, -0.01), (1, 0, 0), n, f"Port openings {s}")
        for x in EXHAUST_X:
            d.rounded(to2d(at(x - w / 2, h0, -0.01)), to2d(at(x + w / 2, h1, -0.01)), r)
        for x, h in PORT_BOLTS_MID + PORT_BOLTS_SIDE:
            d.circle(to2d(at(x, h, -0.01)), 0.19)
        d.finish()
        d.extrude(sk, f"{nm}_exhaust_ports", 0.02)

        # The head bolts' outer row, on the ledge; the inner one is with the rocker gear (valve_gear.py).
        a, h = HEAD_BOLT_A[0], HEAD_BOLT_LEDGE
        for top, name, thick in ((h, "head_bolt_washers", 0.12), (h + 0.12, "head_bolts", 0.4)):
            sk, to2d = d.plane(p3(0.0, on_head(s, a, top)), (1, 0, 0), v3(u), f"{name} {s}")
            for x in HEAD_BOLT_X:
                at_ = to2d(p3(bank_x(s, x), on_head(s, a, top)))
                d.hexagon(at_, 0.72) if name == "head_bolts" else d.circle(at_, 0.42)
            d.finish()
            d.extrude(sk, f"{name}_{s}", thick)

        # The spark plugs up between the bosses.
        for k, (exit_, way) in enumerate(plug_exits(s)):
            d.cylinder(f"{nm}_plug_seats ({10 + k})", exit_ - 0.7 * way, way, 1.2, 0.75)
            sk, to2d = d.plane(exit_, (1, 0, 0), way, f"Spark plug hex {s} {k}")
            d.hexagon(to2d(exit_), 0.81)
            d.finish()
            d.extrude(sk, f"spark_plug_base_{s}_{k}", 0.45, start_offset=inch(0.05))
            d.cylinder(f"spark_plug_{s}_{k}", exit_ + 0.45 * way, way, 0.5, 1.0)
            d.cylinder(f"spark_plug_tip_{s}_{k}", exit_ + 1.45 * way, way, 0.25, 0.32)


# Valve covers.

def rail_frame(s):
    """Bank s's valve cover rail: its outer bolts' line (y, z), across it toward the valley, and
    up off it, as (y, z)."""
    o = on_head(s, *RAIL_O)
    return o, on_head(s, *rail_ah(1.0)) - o, on_head(s, *rail_ah(0.0, 1.0)) - o


def rocker_pockets(d):
    """The pocket down in each head for the rocker gear, open on the intake's side."""
    c0, c1, half, corner, deep = ROCKER_POCKET
    for s in (1, -1):
        o, across, up = rail_frame(s)
        origin = p3(bank_x(s, 0.0), o)
        sk, to2d = d.plane(origin, (1, 0, 0), v3(up), f"Rocker pocket {s}")
        pts = [(-half, c1), (-half, c0 + corner), (-half + corner, c0), (half - corner, c0), (half, c0 + corner), (half, c1)]
        d.poly(ccw([to2d(origin + np.array([x, 0, 0]) + c * v3(across)) for x, c in pts]))
        d.finish()
        d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(deep + 0.05), direction="negative",
                       start_offset=inch(0.05), operation="cut", targets=[f"cylinder_head_{s}"], name=f"Rocker pocket cut {s}"))


def cover_section(x):
    """The cover's section at x along the bank as (c, lift): its corners rounded off, let in round
    the inner middle bolt, drawn in and down to the flange where an end rolls over."""
    sec = np.array(COVER_SECTION)
    for _ in range(2):
        cut = [sec[0]]
        for p0, p1 in zip(sec, sec[1:]):
            cut += [p0 * 0.75 + p1 * 0.25, p0 * 0.25 + p1 * 0.75]
        sec = np.array(cut + [sec[-1]])
    deep, along = COVER_NOTCH
    notch = deep * math.exp(-(x / along) ** 4) * (1 - 0.8 * sec[:, 1] / COVER_TOP)
    sec[:, 0] = np.minimum(sec[:, 0], COVER_SECTION[0][0] - notch)
    n, draw = COVER_ROLL
    t = float(np.clip((abs(x) - COVER_HALF + COVER_END) / COVER_END, 0.0, 1.0))
    sec[:, 0] = COVER_MID + (sec[:, 0] - COVER_MID) * (1 - draw * t ** n)
    # The inner corners round back further, clear of the end bolts.
    sec[:, 0] = np.minimum(sec[:, 0], COVER_SECTION[0][0] - 1.75 * t ** 4)
    sec[:, 1] *= max(1 - t ** n, 0.0) ** (1 / n)
    return sec


def cover_body(s):
    """A stamped cover's body on bank s: a skin through its sections along the bank."""
    end = COVER_HALF - COVER_END
    roll = [end + COVER_END * math.sin(t) for t in np.linspace(0, math.pi / 2, 13)]
    half = [0.0, *np.linspace(0.12, 0.96, 8), 3.0, *roll]
    xs = np.array([-x for x in half[:0:-1]] + half)
    o, across, up = rail_frame(s)
    rows = np.array([[p3(bank_x(s, x), o + c * across + (COVER_FLANGE[4] + lift - 0.01) * up) for c, lift in cover_section(x)]
                     for x in xs])
    m = rows.shape[1]
    tris = [t for i in range(len(rows) - 1) for k in range(m - 1)
            for t in ([i * m + k, i * m + k + 1, i * m + m + k + 1], [i * m + k, i * m + m + k + 1, i * m + m + k])]
    p, tris = rows.reshape(-1, 3), np.array(tris)
    n = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    if n.sum(axis=0) @ v3(up) < 0:
        tris = tris[:, ::-1]
    return crease_normals(p, tris, 50.0)


def cover_top(s, x, c):
    """A point on bank s's cover's flat top, and the way up off it, both in 3D."""
    o, across, up = rail_frame(s)
    return p3(bank_x(s, x), o + c * across + (COVER_FLANGE[4] + COVER_TOP) * up), v3(up)


def valve_covers(d):
    c0, c1, half, corner, thick = COVER_FLANGE
    for s in (1, -1):
        o, across, up = rail_frame(s)
        origin = p3(bank_x(s, 0.0), o)
        sk, to2d = d.plane(origin, (1, 0, 0), v3(up), f"Cover flange {s}")
        d.rounded(to2d(origin + np.array([-half, 0, 0]) + c0 * v3(across)),
                  to2d(origin + np.array([half, 0, 0]) + c1 * v3(across)), corner)
        d.finish()
        d.extrude(sk, f"valve_cover_{s}", thick)
        top = origin + thick * v3(up)
        for i, (x, c) in enumerate(COVER_BOLTS):
            sk, to2d = d.plane(top, (1, 0, 0), v3(up), f"Cover bolt {s} {i}")
            d.hexagon(to2d(top + np.array([x, 0, 0]) + c * v3(across)), 0.44)
            d.finish()
            d.extrude(sk, f"valve_bolt_{s}_{i}", 0.28)
    # The filler's neck and its tall cap, the PCV valve in its grommet.
    p, n = cover_top(-1, *FILLER)
    d.cylinder("valve_cover_filler_neck", p - 0.2 * n, n, 1.9, 0.5)
    d.revolve("oil_filler_cap", p, n, (1, 0, 0),
              [(0.25, 0.0), (0.25, 1.18), (0.4, 1.25), (1.2, 1.25), (1.42, 1.12), (1.48, 0.9), (1.48, 0.0)])
    p, n = cover_top(1, *PCV)
    d.cylinder("valve_cover_pcv_grommet", p - 0.1 * n, n, 1.25, 0.25)
    d.cylinder("valve_cover_pcv", p + 0.1 * n, n, 0.7, 0.9)
    d.cylinder("valve_cover_pcv_nipple", p + 0.8 * n, unit([-0.9, -0.1, 0.3]), 0.42, 1.0)


# The intake.

def rod_line(s):
    """Bank s's pushrods seen along the crank: from the lifter's top to the rocker's adjuster, as (a, h)."""
    ly, lz, _, lh = LIFTER
    foot = np.array([s * ly, lz]) + lh * bank(s)[0] - deck_edge(s)
    return np.array([foot @ bank(s)[2], foot @ bank(s)[0]]), np.array(rail_ah(*PUSHROD_TOP))


def rail_h(a):
    """How high the valve cover's rail is over the deck, a in from its outer edge."""
    return RAIL_O[1] - (a - RAIL_O[0]) * math.tan(RAIL_TILT)


def rail_outline(grow=0.0):
    """The machined rail round an FE intake's trough, in the cover rail's frame (x, c): along the
    intake's side and round both ends to the head's face, its corners rounded."""
    from shapely.geometry import box
    c = [(a - RAIL_O[0]) / math.cos(RAIL_TILT) for a in (HEAD_W - 1.0, HEAD_W + 0.02, *RAIL_A)]
    outer = box(-RAIL_HALF, c[0] - 1, RAIL_HALF, c[3]).buffer(-0.5).buffer(0.5, quad_segs=6)
    inner = box(-TROUGH_END, c[0] - 1, TROUGH_END, c[2]).buffer(-0.4).buffer(0.4, quad_segs=5)
    ring = outer.difference(inner).intersection(box(-20, c[1], 20, 20)).buffer(grow, join_style=2)
    return list(ring.exterior.coords)[:-1]


def sides_field(p):
    """What of an FE's intake sits on the heads, as a field (castings.py): on each side the wall
    under the valve cover's rail, and past it under the cover a lug round every port to the
    head's face, the pushrods in tubes through it. Any intake for these heads needs them."""
    a1 = RAIL_A[1]
    out = np.abs(p[:, 1]) > 4.4
    if not out.all():
        solid = np.maximum(4.8 - np.abs(p[:, 1]), 0.4)
        if out.any():
            solid[out] = sides_field(p[out])
        return solid
    solid, ring = np.full(len(p), 9.0), rail_outline(-0.03)
    for s in (1, -1):
        less, more = 12.95 - s * p[:, 1] / S45, p[:, 2] / S45 - 7.39      # a - h, a + h
        a, h = (more + less) / 2, (more - less) / 2
        x = p[:, 0] - bank_x(s, 0.0)
        q = np.stack([x, a, h], axis=1)
        c = (a - RAIL_O[0]) * math.cos(RAIL_TILT) - (h - RAIL_O[1]) * math.sin(RAIL_TILT)
        wall = ca.smax(ca.outline(x, c, ring), np.maximum(h - rail_h(a) + 0.1, 0.8 - h), 0.05)
        lugs = np.full(len(p), 9.0)
        half, top = LUG
        for port in INTAKE_X:
            lugs = np.minimum(lugs, ca.smin(ca.box(q, (port - half, 5.575, 0.1), (port + half, 5.92, 2.96), 0.12),
                                            ca.box(q, (port - half + 0.1, 5.65, 0.1), (port + half - 0.1, a1, top), 0.15), 0.2))
        for along in INTAKE_BOLTS[s]:
            bolt = INTAKE_O + along - bank_x(s, 0.0)
            lugs = np.minimum(lugs, ca.rod(q, (bolt, 5.98, INTAKE_BOLT_H), (bolt, a1, INTAKE_BOLT_H), 0.42))
        foot, head = rod_line(s)
        way = np.array([0.0, *unit(head - foot)])
        tubes, holes = np.full(len(p), 9.0), np.full(len(p), 9.0)
        for v in VALVE_X:
            at = lambda up: np.array([v, *(foot + (head - foot) * (up - foot[1]) / (head - foot)[1])])
            tubes = np.minimum(tubes, ca.post(q, at(0.6), way, 0.47, TROUGH_H - 0.63, 0.03))
            holes = np.minimum(holes, ca.post(q, at(HOLE_FOOT), way, 0.33, 4.0, 0.02))
        side = ca.smin(ca.smin(lugs, tubes, 0.18), wall, 0.25)
        solid = np.minimum(solid, ca.smax(ca.smax(side, -holes, 0.05), HEAD_W + 0.015 - a, 0.12))
    return solid


def intake_rails(d, name="intake_manifold"):
    """The machined parts of the sides: the rail the valve cover's inner side bolts to, closed at
    both ends, and the bolts through the casting to the head."""
    for s in (1, -1):
        o, across, up = rail_frame(s)
        at = lambda x, c, lift=0.0: p3(bank_x(s, x), o) + c * v3(across) + lift * v3(up)
        sk, to2d = d.plane(at(0, 0, -0.25), (1, 0, 0), v3(up), f"Intake rail {s}")
        d.poly(ccw([to2d(at(x, c, -0.25)) for x, c in rail_outline()]))
        d.finish()
        d.extrude(sk, f"{name}_rail_{s}", 0.25)
        # The pushrods' holes, spot-faced.
        foot, head = rod_line(s)
        at = foot + (head - foot) * (TROUGH_H - 0.17 - foot[1]) / (head - foot)[1]
        way = unit(p3(0.0, on_head(s, *head)) - p3(0.0, on_head(s, *foot)))
        sk, to2d = d.plane(p3(0.0, on_head(s, *at)), (1, 0, 0), way, f"Pushrod holes {s}")
        for x in VALVE_X:
            for r in (0.49, 0.29):
                d.circle(to2d(p3(bank_x(s, x), on_head(s, *at))), r)
        d.finish()
        d.extrude(sk, f"{name}_pushrod_seats_{s}", 0.18)
        inn = v3(bank(s)[2])
        for k, along in enumerate(INTAKE_BOLTS[s]):
            top = p3(INTAKE_O + along, on_head(s, HEAD_W + BOLT_BOSS, INTAKE_BOLT_H))
            sk, to2d = d.plane(top, (1, 0, 0), inn, f"Intake bolt {s} {k}")
            d.hexagon(to2d(top), 0.56)
            d.finish()
            d.extrude(sk, f"intake_bolts_{s} ({10 + k})", 0.36)
            d.cylinder(f"intake_bolt_washers_{s} ({10 + k})", top - 0.01 * inn, inn, 0.76, 0.07)


def smooth(points, step=0.55):
    """A smooth curve through the points (Catmull-Rom), a point about every step, as (point, way)."""
    k = [np.array(q, float) for q in points]
    k = [2 * k[0] - k[1]] + k + [2 * k[-1] - k[-2]]
    out = []
    for a, b, c, e in zip(k, k[1:], k[2:], k[3:]):
        n = max(1, round(float(np.linalg.norm(c - b)) / step))
        for i in range(n):
            t = i / n
            out.append((0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3),
                        unit((c - a) + 2 * (2 * a - 5 * b + 4 * c - e) * t + 3 * (3 * b - a - 3 * c + e) * t * t)))
    return out + [(k[-2], unit(k[-1] - k[-3]))]


def pad_ring(style, k):
    """Carburetor pad k's outline from above: a square with an ear out at each of its studs."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    cx, hx, hy = style["pads"][k]
    r, root = style["ear"]
    ears = [unary_union([Point(x, y).buffer(r), Point(x * 0.6, y * 0.6).buffer(root)]).convex_hull for x, y in style["studs"]]
    ring = unary_union([box(-hx, -hy, hx, hy), *ears]).buffer(0.5).buffer(-0.5).simplify(0.012)
    return [(cx + x, y) for x, y in list(ring.exterior.coords)[:-1]]


def weber_places():
    """Each Weber's (middle, side): the left bank's are turned half round."""
    return [(np.array([bank_x(s, x), s * WEBER_Y, WEBER_BASE]), s) for s in (1, -1) for x in WEBER_X]


def weber_pads():
    """Each barrel's pad, its outline from above."""
    return [[(at[0] + s * e * (weber.BORE + a), at[1] + s * b) for a, b in weber.flange_ring()]
            for at, s in weber_places() for e in (1, -1)]


def riser_field(p):
    """The Webers' eight runners, each out of the wall in line with its port and up to its pad."""
    solid = np.full(len(p), 9.0)
    rings = iter(weber_pads())
    for at, s in weber_places():
        y0, z0 = on_head(s, HEAD_W, INTAKE_PORT[3])
        for e in (1, -1):
            x1, ring = at[0] + s * e * weber.BORE, next(rings)
            x0 = min((bank_x(s, x) for x in INTAKE_X), key=lambda x: abs(x - x1))
            ends = [np.array(q) for q in ((x0, y0, z0), (x0, y0 - s * 1.5, z0 + 1.5), (x1, at[1], WEBER_PAD - 1.5), (x1, at[1], WEBER_PAD - 0.2))]
            t = np.linspace(0, 1, 11)[:, None]
            path = (1 - t) ** 3 * ends[0] + 3 * t * (1 - t) ** 2 * ends[1] + 3 * t * t * (1 - t) * ends[2] + t ** 3 * ends[3]
            r = np.interp(t[:, 0], [0, 0.65, 1], [RISER_R[0], RISER_R[1], RISER_R[1]])
            near = (np.abs(p[:, 0] - x1) < 2.6) & (p[:, 1] * s > 1.5)
            q, one = p[near], np.maximum(np.abs(p[:, 0] - x1) - 1.7, 0.6)
            pipe = np.min([ca.rod(q, *k) for k in zip(path, path[1:], r, r[1:])], axis=0)
            pad = ca.outline(q[:, 0], q[:, 1], ring) - 0.02 * np.maximum(WEBER_PAD - q[:, 2], 0)
            pad = ca.smax(pad + 0.04, np.maximum(q[:, 2] - WEBER_PAD + 0.1, WEBER_PAD - 0.5 - q[:, 2]), 0.04)
            one[near] = ca.smax(ca.smin(pipe, pad, 0.3), q[:, 2] - WEBER_PAD + 0.1, 0.03)
            solid = np.minimum(solid, one)
    return solid


def blower_box(p, style):
    """The box under a blower: flaring up to the case's footprint, its shoulders rounded down to
    the deck ahead of it, and a runner out of its side to each port."""
    (x0, x1, foot, head), top = style["box"], style["top"] - 0.5
    x, y, z = p.T
    t = np.clip((z - 11.0) / (top - 11.0), 0, 1)
    wide = foot + (head - foot) * t ** 1.5
    front = x0 - 0.9 * (1 - t) ** 2
    q = np.stack([np.maximum(front - x, x - x1), np.abs(y) - wide], axis=1) + 0.6
    solid = np.hypot(*np.maximum(q, 0).T) + np.minimum(q.max(axis=1), 0) - 0.6
    # A dome from the deck up to the box's front.
    dome = ca.smax(ca.rod(p, (x0 + 0.6, -3.0, 11.0), (x0 + 0.6, 3.0, 11.0), 2.0), z - 12.8, 0.3)
    solid = ca.smin(solid, dome, 0.5)
    for s in (1, -1):
        for port in INTAKE_X:
            at = bank_x(s, port)
            inner = float(np.clip(at, x0 + 0.8, x1 - 0.9))
            path = [q for q, _ in smooth([(at, s * 6.6), (at, s * 5.6), (inner, s * 4.2), (inner, s * 3.4)], 0.1)]
            solid = ca.smin(solid, ca.runner(p, path, [(0.0, 11.95), (0.15, 12.25), (0.45, 13.1), (1.0, 13.6)], [(0.0, 1.65), (0.5, 1.9), (1.0, 2.1)], 0.5), 0.45)
    return ca.smax(solid, z - top - 0.05, 0.04)


def intake_field(p, style):
    """An intake's casting, less its machined faces."""
    x0, x1 = INTAKE_ENDS
    x, y, z = p.T
    # Its deck over the valley, rising to the walls over the pushrods.
    ends = np.maximum(x0 - x, x - x1)
    solid = ca.outline(y, z, both([(5.15, INTAKE_FOOT), (5.75, INTAKE_FOOT + 0.6), (5.75, SKIN_Z)]))
    foot = [(5.15, INTAKE_FOOT), (WALL_Y - 0.3, INTAKE_FOOT + 0.85), (WALL_Y + 0.05, WALL_FOOT_Z), (WALL_Y - 0.1, WALL_FOOT_Z), (4.55, SKIN_Z - 0.4), (4.55, INTAKE_FOOT)]
    solid = ca.smin(solid, ca.outline(np.abs(y), z, foot), 0.8)
    # The water crossover over to the outlet at the front, the raised back round the breather.
    line = [(CROSSOVER[0][0] + 0.25, 9.5), (CROSSOVER[0][0] + 0.2, 10.9), (CROSSOVER[1][0] + 0.13, 11.85), (4.5, 11.85), (5.65, 11.4), (5.65, 9.5)]
    water = ca.smax(ca.outline(y, z, line) - 0.25, x - CROSSOVER_BACK, 0.3)
    solid = ca.smin(solid, water, 0.5)
    if "breather" in style:
        bx, by, bz = style["breather"]
        solid = ca.smin(solid, ca.box(p, (bx - style["breather_r"] - 0.15, -2.6, 9.5), (x1 + 1, 2.5, bz - 0.25), 0.35), 0.5)
        solid = ca.smin(solid, ca.post(p, (bx, by, 9.5), (0, 0, 1), style["breather_r"], bz - 0.04 - 9.5), 0.3)
    solid = ca.smin(solid, ca.post(p, (*DIST, 9.5), (0, 0, 1), 1.4, DIST_SEAT - 0.04 - 9.5), 0.35)
    under = PAD_TOP - style.get("thick", 0.0)
    if len(style["pads"]) == 1:
        # The plenum, a post under each of the carburetor's studs.
        wx, wy = PLENUM
        box = ca.box(p, (PAD_X - wx, -wy, 9.5), (PAD_X + wx, wy, under + 0.05), 0.35)
        for hx, hy in style["studs"]:
            box = ca.smin(box, ca.post(p, (PAD_X + hx, hy, 9.5), (0, 0, 1), 0.46, under + 0.05 - 9.5, 0.03, 0.03), 0.3)
    else:
        # A tower under each pad to its shape, its sides drafted, on the log between them.
        box = np.full(len(p), 9.0)
        for k in range(len(style["pads"])):
            tower = ca.outline(x, y, pad_ring(style, k)) + 0.015 - 0.05 * np.maximum(under - z, 0)
            box = np.minimum(box, ca.smax(tower, z - under - 0.05, 0.04))
        if "log" in style:
            wide, top_ = style["log"]
            box = ca.smin(box, ca.box(p, (style["pads"][0][0], -wide, 9.5), (style["pads"][-1][0], wide, top_), 0.4), 0.4)
    runners = [np.full(len(p), 9.0)] * 2
    for path, upper in style.get("runners", ()):
        one = ca.runner(p, [q for q, _ in smooth(path, 0.1)], style["tops"][upper], RUNNER_WIDTHS[upper], RUNNER_ROUND)
        runners[upper] = ca.smin(runners[upper], one, 0.3)
    top = ca.smin(ca.smin(runners[0], runners[1], 0.3), box, 0.4)
    if "webers" in style:       # and the fins' base
        top = np.minimum(riser_field(p), ca.box(p, (FINS[0] - 0.15, FIN_Y[0] - 0.3, 9.5), (FINS[1] + 0.15, FIN_Y[-1] + 0.3, FINS[2] - 0.3), 0.12))
    if "box" in style:
        top = blower_box(p, style)
    # No runner goes on past the wall.
    for s in (1, -1):
        a = (12.95 - s * y / S45 + z / S45 - 7.39) / 2
        top = ca.smax(top, RAIL_A[0] + 0.1 - a, 0.05)
    solid = ca.smin(solid, top, 0.55)
    # The bolts' bosses, a rib in from each, and the odd bosses for brackets and plugs.
    for s in (1, -1):
        inn, u = v3(bank(s)[2]), v3(bank(s)[0])
        for along in INTAKE_BOLTS[s]:
            foot = p3(INTAKE_O + along, on_head(s, HEAD_W + 0.7, INTAKE_BOLT_H))
            solid = ca.smin(solid, ca.post(p, foot, inn, 0.46, BOLT_BOSS - 0.7, 0.05, 0.08), 0.3)
            if "webers" in style:       # the runners are cut back round the bolts' heads
                solid = ca.smax(solid, -ca.post(p, foot + (BOLT_BOSS - 0.7) * inn, inn, 0.46, 3.0, 0.05, 0.02), 0.08)
            if abs(along - 10.24) < 9:
                top_ = foot + (BOLT_BOSS - 0.85) * inn - 0.3 * u
                solid = ca.smin(solid, ca.rod(p, top_, (top_[0], s * 2.6, 10.8), 0.17), 0.25)
    for q, z1, r in style["bosses"]:
        solid = ca.smin(solid, ca.post(p, (*q, 9.8), (0, 0, 1), r, z1 - 9.8, 0.06, 0.05), 0.25)
    solid = ca.smin(solid, sides_field(p), 0.2)
    for cx, _, _ in style["pads"]:
        for bx, by, hx, hy in style["bores"]:
            if hx == hy:
                bore = ca.post(p, (cx + bx, by, BORE_FOOT), (0, 0, 1), hx + 0.02, 3.0, 0.02)
            else:
                bore = np.maximum(np.hypot(np.maximum(np.abs(x - cx - bx) - (hx - hy), 0), y - by) - hy - 0.02, BORE_FOOT - z)
            solid = ca.smax(solid, -bore, 0.03)
        for sx, sy in style["studs"]:
            solid = ca.smax(solid, -ca.post(p, (cx + sx, sy, under - 0.5), (0, 0, 1), 0.19, 3.0, 0.02), 0.03)
    # Clear of the heads' faces and the block it sits on.
    a = (12.95 - np.abs(y) / S45 + z / S45 - 7.39) / 2
    solid = np.maximum(solid, np.maximum(HEAD_W + 0.012 - a, INTAKE_FOOT + 0.012 - z))
    return ca.smax(solid, ends, 0.12)


def intake(d, kind="iron"):
    """An intake's machined faces, and what is screwed into it."""
    nm, style = "intake_manifold", INTAKES[kind]
    intake_rails(d)
    if "breather" in style:
        bx, by, bz = style["breather"]
        seat = style["breather_r"] - 0.1
        d.cylinder(f"{nm}_breather_seat", (bx, by, bz - 0.1), (0, 0, 1), 2 * seat, 0.1)
    if "tube" in style:
        d.cylinder("intake_breather_flange", (bx, by, bz), (0, 0, 1), 2 * seat - 0.3, 0.14)
        for k in range(2):
            sk = d.sketch("XY", f"Breather bolt {k}", offset=bz + 0.14)
            d.hexagon((bx, by + (2 * k - 1) * (seat - 0.42)), 0.4)
            d.finish()
            d.extrude(sk, f"intake_bolts_breather ({10 + k})", 0.18)
    elif "breather" in style:
        d.cylinder("intake_breather", (bx, by, bz), (0, 0, 1), 2.9, 0.16)
        d.cylinder("intake_breather (10)", (bx, by, bz + 0.1), (0, 0, 1), 1.5, 0.55)
        d.cylinder("intake_breather (20)", (bx, by, bz + 0.42), unit([-0.5, 0.85, 0.0]), 0.55, 1.5)
    d.cylinder(f"{nm}_distributor_seat", (*DIST, DIST_SEAT - 0.1), (0, 0, 1), 2.6, 0.1)
    way = 1.75 * unit(CLAMP_WAY)      # the boss its clamp's bolt goes in
    d.cylinder(f"{nm}_distributor_seat (10)", (DIST[0] + way[0], DIST[1] + way[1], SKIN_Z - 0.4), (0, 0, 1), 0.75, DIST_SEAT + 0.6 - SKIN_Z)
    for k, ((x, y), z, _) in enumerate(INTAKE_BOSSES[:2]):
        sk = d.sketch("XY", f"Intake plug {k}", offset=z - 0.01)
        d.hexagon((x, y), 0.75)
        d.finish()
        d.extrude(sk, f"intake_plugs_{k}", 0.3)
    if "webers" in style:
        for k, ring in enumerate(weber_pads()):
            sk = d.sketch("XY", f"Weber pad {k}", offset=WEBER_PAD - 0.12)
            d.poly(ccw(ring))
            d.finish()
            d.extrude(sk, f"{nm}_pad ({10 + k})", 0.12)
        x0, x1, top = FINS
        for k, y in enumerate(FIN_Y):       # drawn a little into the base, round-topped
            sk = d.sketch("YZ", f"Fin {k}", offset=x0)
            w = FIN_W / 2
            d.poly(ccw([(y - w, top - 0.4), (y + w, top - 0.4), (y + w, top - 0.07), (y + w - 0.07, top), (y - w + 0.07, top), (y - w, top - 0.07)]))
            d.finish()
            d.extrude(sk, f"{nm}_fins ({10 + k})", x1 - x0)
    (x, y), z, _ = INTAKE_BOSSES[0]
    d.cylinder("intake_plugs_sender", (x, y, z + 0.25), (0, 0, 1), 0.4, 0.5)
    for k, (cx, _, _) in enumerate(style["pads"]):
        sk = d.sketch("XY", f"Carb pad {k}", offset=PAD_TOP - style["thick"])
        d.poly(ccw(pad_ring(style, k)))
        for x, y, hx, hy in style["bores"]:
            if hx == hy:
                d.circle((cx + x, y), hx)
            else:
                d.rounded((cx + x - hx, y - hy), (cx + x + hx, y + hy), hy - 0.005)
        for x, y in style["studs"]:
            d.circle((cx + x, y), 0.17)
        d.finish()
        d.extrude(sk, f"{nm}_pad" + (f" ({10 * k})" if k else ""), style["thick"])


def intake_meshes(kind):
    """{name: mesh} in inches: an intake's casting, the dark down its bores, the breather's tube."""
    style, (x0, x1) = INTAKES[kind], INTAKE_ENDS
    out = {"intake_manifold_casting": ca.skin(lambda p: intake_field(p, style), (x0 - 0.3, -9.0, 8.9), (x1 + 0.3, 9.0, style.get("top", 13.8)), 0.1, style.get("triangles", INTAKE_TRIANGLES))}
    if style["pads"]:
        out["intake_manifold_plenum_floor"] = em.merge([
            em.disc((cx + x, y, BORE_FOOT + 0.03), (0, 0, 1), hx, 20) if hx == hy else em.rounded_rect((cx + x, y, BORE_FOOT + 0.03), (0, 0, 1), (1, 0, 0), hx, hy, hy - 0.005, 8)
            for cx, _, _ in style["pads"] for x, y, hx, hy in style["bores"]])
    out["intake_manifold_distributor_hole"] = em.disc((*DIST, DIST_SEAT + 0.004), (0, 0, 1), 0.98, 24)
    holes = []
    for s in (1, -1):
        foot, head = rod_line(s)
        way = unit(p3(0.0, on_head(s, *head)) - p3(0.0, on_head(s, *foot)))
        at = foot + (head - foot) * (HOLE_FOOT + 0.03 - foot[1]) / (head - foot)[1]
        holes += [em.disc(p3(bank_x(s, x), on_head(s, *at)), way, 0.31, 12) for x in VALVE_X]
    out["intake_manifold_pushrod_holes"] = em.merge(holes)
    if "tube" in style:
        bx, by, bz = style["breather"]
        line = [np.array([bx + a, by, bz + u]) for a, u in BREATHER_TUBE]
        line = [q for q, _ in smooth(line, 0.15)]
        cap_r, tall = BREATHER_CAP

        def tube(p):
            bent = np.min([ca.rod(p, a, b, 0.6) for a, b in zip(line, line[1:])], axis=0)
            cap = ca.post(p, line[-1] - (0, 0, 0.1), (0, 0, 1), cap_r, tall, 0.45)
            return ca.smax(ca.smin(bent, cap, 0.12), bz + 0.1 - p[:, 2], 0.02)
        out["intake_breather_tube"] = ca.skin(tube, (bx - 0.8, by - 1.5, bz), (line[-1][0] + 1.5, by + 1.5, bz + 4.4), 0.07, 1500)
    if "webers" in style:
        out["intake_manifold_bores"] = em.merge([em.disc((at[0] + e * weber.BORE, at[1], WEBER_PAD + 0.004), (0, 0, 1), 0.95, 20)
                                                 for at, _ in weber_places() for e in (1, -1)])
        out.update(weber_linkage())
    return out


def weber_linkage():
    """{name: mesh}: the linkage that works the four Webers and their fuel line. The carburetors
    are a part of their own, weber.py's, one to a place of weber_places()."""
    out, places = {}, weber_places()
    X, Y, Z = np.eye(3)
    steel, brass, rod_ends = [], [], []
    zs = WEBER_BASE + weber.SHAFT_Z
    for s in (1, -1):
        # The two shafts of a bank meet between its carburetors: a lever on each, a screw and its
        # spring from one to the other to set them together, the arm up to the rod across.
        front, back = sorted(at[0] for at, side in places if side == s)
        a, b = front + weber.SHAFT_END, back - weber.SHAFT_END
        c = np.array([0.0, s * WEBER_Y, zs])
        for x, way in ((a, 1), (b, -1)):
            brass.append(weber.plate([(0, 0, 0.36), (0.0, -s * 0.95, 0.2)], c + X * (x - 0.05), X, Y, 0.1, 0.01))
            steel.append(weber.nut(c + X * (x + (0.05 if way > 0 else -0.05)), X * way, 0.5, 0.2, 0.08))
        low = c - Z * 0.95
        steel.append(weber.bar(low + X * (a - 0.2), X, 0.075, b - a + 0.4, 10))
        brass.append(weber.spring(low + X * (a + 0.1), low + X * (b - 0.1), 0.14, 0.024, 6))
        x = b if s > 0 else a
        tip = c + X * x + Z * LINK_ARM
        brass.append(weber.plate([(0, 0, 0.36), (LINK_ARM, 0, 0.2)], c + X * (x - 0.05), X, Z, 0.1, 0.01))
        steel += [weber.bar(tip, X * np.sign(LINK_X - x), 0.09, abs(x - LINK_X) + 0.2, 10),
                  weber.hexagon(tip, X * np.sign(x - LINK_X), 0.32, 0.18)]
        end = np.array([LINK_X, tip[1], tip[2]])
        steel += [weber.lathe(end - X * 0.13, X, [(0, 0), (0, 0.2), (0.05, 0.26), (0.21, 0.26), (0.26, 0.2), (0.26, 0)], 14),
                  weber.bar(end - Y * s * 0.15, -Y * s, 0.11, 0.75, 10), weber.hexagon(end - Y * s * 0.62, -Y * s, 0.36, 0.14)]
    half, zl = WEBER_Y - 0.76, zs + LINK_ARM
    rod_ends.append(weber.hexagon((LINK_X, -half, zl), Y, 0.36, 2 * half))
    out["linkage"] = em.merge(steel)
    out["linkage_levers"] = em.merge(brass)
    out["linkage_rod"] = em.merge(rod_ends)
    # The fuel: a block on each carburetor's inlet held by its bolt, a braided hose from the front
    # one to the back, round behind to the other bank; the gauge on the right front one.
    blocks, bolts, blue, red, hoses = [], [], [], [], []
    y1, zf = WEBER_Y + weber.INLET[0], WEBER_BASE + weber.INLET[1]
    ym, half = y1 - 0.49, 0.55
    at = {}
    for (c, s) in places:
        k = (s, 1 if c[0] > 0 else -1)
        o = np.array([c[0], s * ym, zf])
        bolts.append(weber.bar(o + Y * s * 0.29, Y * s, 0.33, 0.22, 16))      # the banjo's washers
        blocks.append(weber.slab(weber.rect(-half, half, -0.33, 0.33, 0.05, 1), o, X, Z, -0.31, 0.31, 0.04, 0.04, 1))
        bolts += [weber.lathe(o - Y * s * 0.31, -Y * s, [(0, 0.3), (0.05, 0.3), (0.05, 0)], 16), weber.hexagon(o - Y * s * 0.36, -Y * s, 0.52, 0.24)]
        at[k] = o

    def fitting(o, way):
        """A hose's end on a block: the blue nut, the red socket; where the hose starts."""
        blue.extend([weber.hexagon(o, way, 0.5, 0.2), weber.lathe(o + 0.2 * way, way, [(0, 0.2), (0.14, 0.2)], 12), weber.hexagon(o + 0.32 * way, way, 0.56, 0.34)])
        red.extend([weber.lathe(o + 0.66 * way, way, [(0, 0.29), (0.1, 0.33)], 14), weber.hexagon(o + 0.76 * way, way, 0.62, 0.42),
                    weber.lathe(o + 1.18 * way, way, [(0, 0.31), (0.12, 0.27), (0.12, 0.2)], 14)])
        return o + 1.2 * way
    for s in (1, -1):
        a, b = fitting(at[s, -1] + X * half, X), fitting(at[s, 1] - X * half, -X)
        hoses.append(weber.pipe([a, (a + b) / 2, b], 0.27, 14, False))
    a, b = (fitting(at[s, 1] + X * half, X) for s in (1, -1))
    far = max(a[0], b[0]) + 1.0
    hoses.append(weber.pipe([a, *weber.fillet_path([a + X * 0.1, np.array([far + 1.2, a[1], zf]), np.array([far + 1.2, b[1], zf]), b + X * 0.1], 2.0, 9), b], 0.27, 14, False))
    # The line up from the pump at the left front, round the distributor, to the left front one.
    o = at[-1, -1] - X * half
    blue.append(weber.hexagon(o, -X, 0.5, 0.45))
    line = [q for q, _ in smooth([o - X * 0.4, *FUEL_LINE], 0.3)]
    out["fuel_line"] = weber.pipe([*line[:-1:2], line[-1]], 0.16, 8)
    # The gauge, facing forward.
    g = at[1, -1] - X * half - Y * 0.24        # to the block's inner edge, clear of the cover's screws
    bolts.append(weber.hexagon(g, -X, 0.4, 0.25))
    g = g - X * 0.25
    out["fuel_gauge"] = weber.lathe(g, -X, [(0, 0), (0, 0.48), (0.08, 0.58), (0.62, 0.58), (0.62, 0.62), (0.72, 0.62), (0.74, 0.54), (0.68, 0.52)], 28)
    out["fuel_gauge_face"] = em.disc(g - X * 0.68, -X, 0.53, 28)
    marks = [em.rounded_rect(g - X * 0.686 + 0.41 * w, -X, w, 0.07, 0.014, 0.001, 1)
             for w in (np.array([0.0, math.sin(t), math.cos(t)]) for t in np.linspace(-2.3, 2.3, 9))]
    way = unit([0, 0.6, 0.55])
    out["fuel_gauge_marks"] = em.merge([*marks, em.rounded_rect(g - X * 0.69 + 0.17 * way, -X, way, 0.24, 0.018, 0.001, 1), em.disc(g - X * 0.692, -X, 0.07, 10)])
    out.update({"fuel_blocks": em.merge(blocks), "fuel_bolts": em.merge(bolts), "fuel_fittings_blue": em.merge(blue),
                "fuel_fittings_red": em.merge(red), "fuel_hoses": em.merge(hoses)})
    return out


# The carburetor and the air cleaner.

def carb_and_cleaner(d):
    """The four-barrel, and the closed air cleaner on it: the black tub with its snorkel, the
    chrome lid, its ribs and wing nut."""
    z = four_barrel(d, PAD_TOP, PAD_X, 0.0)
    r, h = CLEANER
    o = (PAD_X, 0.0, 0.0)
    d.revolve("air_cleaner_base", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.05, 0.0), (z - 0.05, 2.7), (z + 0.35, 3.4), (z + 0.35, r - 1.5), (z + 0.55, r - 0.75), (z + 1.0, r - 0.4),
               (z + 0.35 + h, r - 0.3), (z + 0.35 + h, 0.0)])
    zl = z + 0.35 + h
    d.revolve("air_cleaner_lid", o, (0, 0, 1), (1, 0, 0),
              [(zl - 0.3, r - 0.12), (zl - 0.32, r), (zl - 0.1, r + 0.06), (zl + 0.12, r - 0.08), (zl + 0.24, r - 0.4),
               (zl + 0.24, r - 2.2), (zl + 0.12, r - 2.45), (zl + 0.16, r - 2.7), (zl + 0.42, 1.2), (zl + 0.42, 0.0),
               (zl - 0.05, 0.0), (zl - 0.05, r - 0.12)])
    # The ribs pressed in its middle, rising with it.
    r1, r0 = r - 2.75, 1.0
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8
        way = np.array([math.cos(t), math.sin(t), 0.0])
        a = np.array([PAD_X, 0, zl + 0.44]) + r0 * way
        b = np.array([PAD_X, 0, zl + 0.2]) + r1 * way
        d.cylinder(f"air_cleaner_lid_ribs ({10 + k})", a, unit(b - a), 0.22, float(np.linalg.norm(b - a)))
    d.cylinder("air_cleaner_stud", (PAD_X, 0, zl + 0.3), (0, 0, 1), 0.28, 0.75)
    d.cylinder("air_cleaner_wingnut", (PAD_X, 0, zl + 0.4), (0, 0, 1), 0.75, 0.32)
    sk = d.sketch("XZ", "Wing nut", offset=0.0)
    for side in (1, -1):
        d.poly([(PAD_X + side * 0.25, -(zl + 0.45)), (PAD_X + side * 0.95, -(zl + 0.65)),
                (PAD_X + side * 1.0, -(zl + 1.05)), (PAD_X + side * 0.7, -(zl + 1.08)),
                (PAD_X + side * 0.25, -(zl + 0.7))])
    d.finish()
    d.extrude(sk, "air_cleaner_wingnut_wings", 0.12, "symmetric")
    (wx, wy), reach, w, t = SNORKEL
    way = unit([wx, wy, 0.0])
    zs = z + 0.75 + t / 2
    across = np.cross(way, [0, 0, 1.0])
    sks = []
    for j, (at, k) in enumerate(((r - 1.6, 1.15), (r + 0.6, 1.05), (r + 1.8, 0.95), (reach, 0.95))):
        c = np.array([PAD_X, 0, zs]) + at * way
        sk, _ = d.plane(c, across, way, f"Snorkel section {j}")
        d.poly([(float(a), float(b)) for a, b in rounded_section(w * k, t, 0.6)])
        d.finish()
        sks.append(sk)
    d.loft("air_cleaner_snorkel", sks)
    # Its open mouth: a ring round the end, dark inside.
    c = np.array([PAD_X, 0, zs]) + (reach - 0.05) * way
    ring_ = lambda grow, r_: [(float(p), float(q)) for p, q in rounded_section(w * 0.95 + grow, t + grow, r_)]
    sk, _ = d.plane(c, across, way, "Snorkel lip")
    d.poly(ring_(0.14, 0.6))
    d.poly(ring_(-0.25, 0.48))
    d.finish()
    d.extrude(sk, "air_cleaner_snorkel_lip", 0.7)
    sk, _ = d.plane(c + 0.06 * way, across, way, "Snorkel mouth")
    d.poly(ring_(-0.26, 0.47))
    d.finish()
    d.extrude(sk, "air_cleaner_mouth", 0.02)


# The distributor and coil.

def distributor(d):
    """Upright through the intake at the left front: the housing, the black cap and its towers, the
    vacuum advance out ahead and to the left, the hold-down clamp."""
    x, y = DIST
    z = DIST_SEAT
    o = np.array([x, y, 0.0])
    d.revolve("distributor_body", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.2, 0.0), (z - 0.2, 0.92), (z + 0.2, 0.92), (z + 0.2, 0.78), (z + 1.6, 0.85), (z + 1.95, 1.7),
               (z + 3.1, 1.74), (z + 3.1, 0.0)])
    d.revolve("distributor_cap", o, (0, 0, 1), (1, 0, 0),
              [(z + 3.05, 0.0), (z + 3.05, 1.84), (z + 3.4, 1.84), (z + 4.5, 1.7), (z + 4.85, 1.5), (z + 5.0, 1.3), (z + 5.0, 0.0)])
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8
        d.cylinder(f"distributor_cap_tower_{k}", o + np.array([1.12 * math.cos(t), 1.12 * math.sin(t), z + 4.7]), (0, 0, 1),
                   0.62, 1.2)
    d.cylinder("distributor_cap_coil_tower", o + np.array([0, 0, z + 4.9]), (0, 0, 1), 0.72, 1.05)
    arm = unit(DIST_VACUUM)
    c = o + np.array([0, 0, z + 2.33])
    d.cylinder("distributor_vacuum_arm", c + 1.5 * arm, arm, 0.8, 1.4)
    d.revolve("distributor_vacuum", c, arm, (0, 0, 1),
              [(2.75, 0.0), (2.75, 0.9), (3.1, 1.26), (3.45, 1.26), (3.8, 1.0), (4.0, 0.5), (4.05, 0.3), (4.7, 0.3), (4.7, 0.0)])
    way = np.array([*unit(CLAMP_WAY), 0.0])
    bolt = o + 1.75 * way
    sk = d.sketch("XY", "Distributor clamp", offset=z + 0.2)
    d.c += wrapped([(tuple((o + 0.75 * way)[:2]), 0.4), (tuple(bolt[:2]), 0.36)])
    d.finish()
    d.extrude(sk, "distributor_clamp", 0.2)
    d.cylinder("distributor_clamp_bolt", bolt + np.array([0, 0, z + 0.4]), (0, 0, 1), 0.55, 0.3)


def coil(d):
    """Off the left head's front, leaning out, strapped to it."""
    base, axis = np.array(COIL[0]), unit(COIL[1])
    radial = np.array([1.0, 0.0, 0.0])
    d.revolve("ignition_coil", base, axis, radial,
              [(0.0, 0.0), (0.0, 1.05), (4.9, 1.05), (5.1, 1.15), (5.45, 1.15), (5.55, 0.95), (5.55, 0.0)])
    d.revolve("ignition_coil_tower", base, axis, radial,
              [(5.5, 0.0), (5.5, 0.42), (6.05, 0.38), (6.15, 0.25), (6.15, 0.0)])
    d.revolve("ignition_coil_bracket", base, axis, radial, [(1.8, 1.0), (1.8, 1.17), (3.0, 1.17), (3.0, 1.0)])
    for k, side in enumerate((1, -1)):
        d.cylinder(f"ignition_coil_post_{k}", base + 5.5 * axis + side * 0.72 * np.cross(axis, radial), axis, 0.3, 0.3)
    c = base + 2.4 * axis
    head = bank_x(-1, -HEAD_HALF)
    d.box("ignition_coil_strap", (base[0] + 0.95, c[1] - 0.45, c[2] - 0.45), (head + 0.05, c[1] + 0.45, c[2] + 0.45))


# The exhaust manifolds.

def limb(d, name, s, points):
    """The outlet's limb on bank s, lofted through rounded sections square to its curve. Returns
    its end and the way it points there."""
    o, up, n = face_frame(s)
    secs = [(p3(bank_x(s, q[0]), o) + q[1] * up + q[2] * n, q[3], q[4]) for q in limb_sections(points)]
    mids = [c for c, _, _ in secs]
    across, sks, way = up, [], None
    for j, (c, w, h) in enumerate(secs):
        way = unit(mids[min(j + 1, len(mids) - 1)] - mids[max(j - 1, 0)])
        across = unit(across - way * (across @ way))
        sk, _ = d.plane(c, across, way, f"{name} section {j}")
        d.poly([(float(a), float(b)) for a, b in rounded_section(w, h, 0.42 * min(w, h), 5)])
        d.finish()
        sks.append(sk)
    d.loft(name, sks)
    return mids[-1], way


def iron_manifolds(d):
    """The Cobra Jet's pair: a flange on each port with the front three's bolts at their sides and
    the back one's over and under it, the log with its hoods over the ports, the outlet's limb."""
    nm = "exhaust_manifold"
    for s in (1, -1):
        o, up, n = face_frame(s)
        at = lambda x, v=0.0, out=0.0: p3(bank_x(s, x), o) + v * up + out * n
        first = 1
        sk, to2d = d.plane(at(0.0), (1, 0, 0), n, f"Manifold flanges {s}")
        for x in EXHAUST_X:
            ears = [(x, 0.448), (x, 4.008)] if x == EXHAUST_X[-1] else [b for b in PORT_BOLTS_SIDE if abs(b[0] - x) < 1.6]
            pts = [((x + i * 0.72, PORT_H + j * 0.88), 0.2) for i in (-1, 1) for j in (-1, 1)]
            pts = [(np.array(to2d(at(*q))), r) for q, r in pts + [(b, 0.38) for b in ears]]
            c = sum(q for q, _ in pts) / len(pts)
            pts.sort(key=lambda qr: math.atan2(*(qr[0] - c)[::-1]))
            d.c += wrapped([(tuple(q), r) for q, r in pts], first=first)
            first += len(wrap(pts))
        d.finish()
        d.extrude(sk, f"{nm}_{s}", MANIFOLD_FLANGE_T)

        pts = ccw_outline(MANIFOLD_OUTLINE[s])
        sks = []
        for k, (out, t) in enumerate(MANIFOLD_DEPTH):
            sk, to2d = d.plane(at(0.0, 0.0, out), (1, 0, 0), n, f"Manifold body {s} face {k}")
            d.poly([to2d(at(x, v, out)) for x, v in cut_corners(inset(pts, t))])
            d.finish()
            sks.append(sk)
        d.loft(f"{nm}_body_{s}", sks)
        end, way = limb(d, f"{nm}_neck_{s}", s, MANIFOLD_NECK[s])

        for k, (x, h) in enumerate([b for b in PORT_BOLTS_SIDE if b[0] < 5] +
                                   [(EXHAUST_X[-1], 0.448), (EXHAUST_X[-1], 4.008)]):
            reach = MANIFOLD_FLANGE_T
            sk, to2d = d.plane(at(x, h, reach), (1, 0, 0), n, f"Manifold bolt {s} {k}")
            d.hexagon(to2d(at(x, h, reach)), 0.56)
            d.finish()
            d.extrude(sk, f"{nm}_nuts_{s} ({20 + k})", 0.34)

        # The outlet's flange with its two studs, and the dark bore.
        thick = HEAT_VALVE if s == 1 else 0.7
        side = unit(np.cross(way, up))
        sk, to2d = d.plane(end, side, way, f"Manifold outlet {s}")
        c = to2d(end)
        d.c += wrapped([((c[0], c[1] - 0.25), 1.5), ((c[0] + 1.75, c[1]), 0.5),
                        ((c[0], c[1] + 0.25), 1.5), ((c[0] - 1.75, c[1]), 0.5)])
        d.circle(c, MANIFOLD_BORE)
        d.finish()
        d.extrude(sk, f"{nm}_outlet_{s}", thick, start_offset=inch(-0.15))
        d.cylinder(f"{nm}_bore_{s}", end + 0.03 * way, way, 2 * MANIFOLD_BORE - 0.02, 0.02)
        for k, i in enumerate((1, -1)):
            d.cylinder(f"{nm}_studs_{s} ({10 + k})", end + (thick - 0.2) * way + i * 1.75 * side, way, 0.4, 1.4)


# The headers.

def header_routes(style, s):
    """The way bank s's four primaries run, front to back: each one's corners in 3D, from the port's
    middle on the head's face to inside the collector, and the collector's mouth and axis."""
    h = HEADERS[style]
    o, up, n = face_frame(s)
    x, y, z = h["mouth"]
    mouth, axis = np.array([bank_x(s, x), s * y, z]), unit(h["axis"])
    across = np.array([0.0, s, 0.0])
    over = unit(np.cross(axis, across)) * s
    over = over if over[0] > 0 else -over       # the mouths' back pair
    routes = []
    for k, (i, j) in enumerate(HEADER_MOUTHS):
        p0 = p3(bank_x(s, EXHAUST_X[k]), o) + HEADER_PORT_H * up
        end = mouth + HEADER_SPREAD * h["dia"] / 2 * (i * across + j * over)
        routes.append([p0, p0 + h["out"][k] * n, end - h["run"][k] * axis, end + 0.4 * axis])
    return routes, mouth, axis


def bent(points, radius):
    """A tube's path through its corners, each turned at a radius: for each corner the piece from
    halfway along the leg before it to halfway along the one after, as (start, bend's start, its
    middle, its end, end), all in one plane. The first and last pieces run to the path's ends."""
    pts = [np.asarray(p, float) for p in points]
    out = []
    for k in range(1, len(pts) - 1):
        a, b, c = pts[k - 1:k + 2]
        u, v = unit(b - a), unit(c - b)
        t = radius * math.tan(math.acos(np.clip(u @ v, -1, 1)) / 2)
        q0, q1 = b - t * u, b + t * v
        out.append((a if k == 1 else (a + b) / 2, q0, q0 + radius * unit(v - (v @ u) * u), q1, c if k == len(pts) - 2 else (b + c) / 2))
        for leg, room in ((q0, (out[-1][0] - b) @ -u), (q1, (out[-1][-1] - b) @ v)):
            if t > room + 1e-6:
                raise ValueError(f"no room for the bend at corner {k}: {t:.2f} in {room:.2f}")
    return out


def header_flange():
    """The flange on the head's face, (x from the bank's middle, h), as shapely's shape without its holes."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    plates = [unary_union([Point(EXHAUST_X[k] + x, h).buffer(r, 12) for x, h, r in HEADER_PLATE]).convex_hull for k in range(4)]
    whole = unary_union([*plates, box(EXHAUST_X[0], HEADER_BAR[0], EXHAUST_X[-1], HEADER_BAR[1])])
    return whole.buffer(0.2, 6).buffer(-0.2, 6).simplify(0.004)      # the inside corners rounded


def collector_section(a, r, t, fluted, n=48):
    """The collector's outline a share t of the way down from the four primaries' mouths, as (across,
    over): round tubes of radius a, two by two, in a skin that sinks between them as much as fluted
    says, turning into a pipe of radius r."""
    pts = []
    for q in np.linspace(0, 2 * math.pi, n, endpoint=False):
        p = abs((q % (math.pi / 2)) - math.pi / 4)          # from the nearest tube's middle
        lobe = a * math.sqrt(2) * math.cos(p) + math.sqrt(max(a * a - 2 * a * a * math.sin(p) ** 2, 0.0))
        side = math.pi / 4 - p                              # from the seam between two
        flat = 2 * a / math.cos(side)
        if side <= math.atan(0.5):
            sunk = max(min(lobe, flat), 1.5 * a)
            lobe = flat + (sunk - flat) * fluted * (1 - t) ** 0.5
        k = t * t * (3 - 2 * t) if fluted else t * t     # without flutes, full width longer
        out = lobe + 0.05 + (r - lobe - 0.05) * k
        pts.append((out * math.cos(q), out * math.sin(q)))
    return pts


def header_meshes(style, sides=20):
    """{name: mesh} in inches: the primaries, each one skin from its port's shape at the flange, round
    before its first bend, to inside the collector."""
    h, (bw, bh, _) = HEADERS[style], HEADER_BORE
    ra, start = h["dia"] / 2, HEADER_FLANGE_T - 0.01
    turn = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    port = (np.abs(np.cos(turn) / (bw / 2 + 0.08)) ** 6 + np.abs(np.sin(turn) / (bh / 2 + 0.08)) ** 6) ** (-1 / 6)
    out = {}
    for s in (1, -1):
        _, up, n = face_frame(s)
        for k, route in enumerate(header_routes(style, s)[0]):
            # Down its middle: (point, way, how round it is), the neck first, then a ring each 14 degrees of a bend.
            line = [(route[0] + (start + HEADER_NECK * t) * n, n, t * t * (3 - 2 * t)) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            for a, q0, c, q1, b in bent([line[-1][0], *route[1:]], h["radius"]):
                v0, v1 = (q0 - c) / h["radius"], (q1 - c) / h["radius"]
                w = math.acos(np.clip(v0 @ v1, -1, 1))
                steps = max(2, math.ceil(math.degrees(w) / 14))
                for t in np.linspace(0, 1, steps + 1):
                    v = (math.sin((1 - t) * w) * v0 + math.sin(t * w) * v1) / math.sin(w)
                    line.append((c + h["radius"] * v, unit(np.cross(np.cross(v0, v1), v)), 1.0))
            line.append((route[-1], line[-1][1], 1.0))
            e1, rings = np.array([1.0, 0.0, 0.0]), []
            for p, way, t in line:
                e1 = unit(e1 - (e1 @ way) * way)
                e2 = np.cross(way, e1)
                r = (port + (ra - port) * t)[:, None]
                rings.append(p + r * (np.cos(turn)[:, None] * e1 + np.sin(turn)[:, None] * e2))
            tris = []
            for i in range(len(rings) - 1):
                for j in range(sides):
                    a, b = i * sides + j, i * sides + (j + 1) % sides
                    tris += [[a, b, b + sides], [a, b + sides, a + sides]]
            p, nr, i = crease_normals(np.vstack(rings), np.array(tris), 45.0)
            out[f"exhaust_runner_{s}_{k}"] = (p, nr, np.asarray(i, dtype=np.uint32).ravel())
    return out


def headers(d, style):
    """A set of headers alone: on each head one flange over the four ports, the collector and its
    flange. The primaries between them are header_meshes()."""
    h = HEADERS[style]
    flange, (bw, bh, bc) = header_flange(), HEADER_BORE
    for s in (1, -1):
        o, up, n = face_frame(s)
        at = lambda x, v=0.0, out=0.0: p3(bank_x(s, x), o) + v * up + out * n
        sk, to2d = d.plane(at(0.0), (1, 0, 0), n, f"Header flange {s}")
        d.poly(ccw([to2d(at(x, v)) for x, v in list(flange.exterior.coords)[:-1]]))
        for x, v in PORT_BOLTS_MID:
            d.circle(to2d(at(x, v)), 0.2)
        for x in EXHAUST_X:
            d.rounded(to2d(at(x - bw / 2, HEADER_PORT_H - bh / 2)), to2d(at(x + bw / 2, HEADER_PORT_H + bh / 2)), bc)
        d.finish()
        d.extrude(sk, f"exhaust_flange_{s}", HEADER_FLANGE_T)
        sk, to2d = d.plane(at(0.0, 0.0, HEADER_FLANGE_T - 0.03), (1, 0, 0), n, f"Header bores {s}")
        for x in EXHAUST_X:
            d.rounded(to2d(at(x - bw / 2, HEADER_PORT_H - bh / 2, 0.0)), to2d(at(x + bw / 2, HEADER_PORT_H + bh / 2, 0.0)), bc)
        d.finish()
        d.extrude(sk, f"exhaust_bore_{s}", 0.02)

        _, mouth, axis = header_routes(style, s)
        ra = h["dia"] / 2
        # The collector, over the primaries' ends, its pipe and the three-bolt flange.
        length, pipe, r = h["merge"]
        across = np.array([0.0, 1.0, 0.0])
        sks = []
        for j, t in enumerate(np.linspace(0, 1, 6)):
            sk, _ = d.plane(mouth + length * t * axis, across, axis, f"Collector {s} {j}")
            d.poly(collector_section(HEADER_SPREAD * ra, r, float(t), h["fluted"]))
            d.finish()
            sks.append(sk)
        d.loft(f"exhaust_collector_{s}", sks)
        end = mouth + (length + pipe) * axis
        d.cylinder(f"exhaust_collector_{s} (10)", mouth + (length - 0.01) * axis, axis, 2 * r, pipe + 0.02)
        thick, bolt, ear = COLLECTOR_FLANGE
        out = bolt + r - 1.5
        spots = [(out * math.cos(q), out * math.sin(q)) for q in (math.pi / 2 + 2 * math.pi * k / 3 for k in range(3))]
        sk, _ = d.plane(end, across, axis, f"Collector flange {s}")
        d.c += wrapped([((0.0, 0.0), r + 0.22), *[(q, ear) for q in spots]])
        for q in spots:
            d.circle(q, 0.2)
        d.circle((0.0, 0.0), r - 0.07)
        d.finish()
        d.extrude(sk, f"exhaust_collector_flange_{s}", thick)
        d.cylinder(f"exhaust_bore_{s} (10)", end + 0.01 * axis, axis, 2 * r - 0.16, 0.02)


# The front of the engine.

def front(d):
    def turned(name, yz, profile):
        d.revolve(name, p3(0.0, yz), (1, 0, 0), (0, 0, 1), profile)

    # The timing cover on its bolts, the box over the gears, the seal's boss round the crank.
    sk = d.sketch("YZ", "Timing cover flange", offset=BLOCK_FRONT)
    d.c += wrapped([(q, 0.45) for q in TIMING_BOLTS])
    d.finish()
    d.extrude(sk, "timing_cover", 0.35, "negative")
    sk = d.sketch("YZ", "Timing cover", offset=BLOCK_FRONT - 0.3)
    d.c += wrapped([((3.1, -1.7), 0.55), ((3.2, 1.8), 0.6), ((2.95, 5.4), 0.7), ((1.3, 7.6), 0.7),
                        ((-1.8, 7.3), 0.7), ((-3.3, 4.6), 0.7), ((-3.2, 1.1), 0.6), ((-3.0, -1.6), 0.55)])
    d.finish()
    d.extrude(sk, "timing_cover (10)", BLOCK_FRONT - 0.3 - TIMING_FACE, "negative")
    d.cylinder("timing_cover (20)", (TIMING_FACE + 0.05, 0, 0), (-1, 0, 0), 3.5, TIMING_FACE - COVER_SEAL_X + 0.05)
    sk = d.sketch("YZ", "timing_cover_bolts", offset=BLOCK_FRONT - 0.35)
    for q in TIMING_BOLTS:
        d.hexagon(q, 0.5)
    d.finish()
    d.extrude(sk, "timing_cover_bolts", 0.25, "negative")

    # The water pump: on each side a foot over the block's water hole with its two bolts, an arm
    # from it in to the body; the snout, the hub, the inlet low on the left, the heater's nipple.
    py, pz = PUMP
    for s in (1, -1):
        sk = d.sketch("YZ", f"Pump foot {s}", offset=BLOCK_FRONT)
        feet = [((s * y, z), r) for (y, z), r in PUMP_ARMS] + [((s * 3.75, 7.2), 0.7)]
        mid = np.mean([c for c, _ in feet], axis=0)
        feet.sort(key=lambda cr: math.atan2(cr[0][1] - mid[1], cr[0][0] - mid[0]))
        d.c += wrapped(feet)
        d.finish()
        d.extrude(sk, f"water_pump_foot_{s}", BLOCK_FRONT - PUMP_FLANGE, "negative")
        sk = d.sketch("YZ", f"Pump bolts {s}", offset=PUMP_FLANGE)
        for (y, z), _ in PUMP_ARMS:
            d.hexagon((s * y, z), 0.56)
        d.finish()
        d.extrude(sk, f"water_pump_bolts_{s}", 0.3, "negative")
        # The arm, lofted from the foot in and forward to the body.
        path = smooth([(x, s * y, z) for x, y, z in PUMP_ARM], 0.8)
        sks, across = [], np.array([0.0, 0.0, 1.0])
        for j, (c, way) in enumerate(path):
            t = j / (len(path) - 1)
            across = unit(across - way * (across @ way))
            sk, _ = d.plane(c, across, way, f"Pump arm {s} {j}")
            w, h = 1.9 + 0.8 * t, 1.6 + 0.3 * t
            d.poly([(float(p), float(q)) for p, q in rounded_section(w, h, 0.42 * h)])
            d.finish()
            sks.append(sk)
        d.loft(f"water_pump_arm_{s}", sks)
    turned("water_pump", PUMP, [(-12.05, 0.0), (-12.05, 2.3), (-12.3, 2.6), (-13.2, 2.6), (PUMP_FACE, 2.35), (PUMP_FACE - 0.25, 1.6),
                                (PUMP_FACE - 0.6, 1.1), (PUMP_HUB + 1.5, 0.95), (PUMP_HUB + 1.5, 0.0)])
    d.cylinder("water_pump_hub", (PUMP_HUB + 1.55, py, pz), (-1, 0, 0), 1.1, 1.5)
    hose_neck(d, "water_pump_inlet", np.array([-12.75, -1.6, 6.3]), unit([-0.55, -0.72, -0.4]), 1.0, 0.82, 2.7, 1.5)
    hose_neck(d, "water_pump_heater", np.array([-12.7, 1.5, 9.5]), unit([0.0, 0.35, 0.94]), 0.38, 0.25, 1.9, 0.9)

    # The thermostat's housing on the intake's front face: its ears on a slant, the elbow turned up.
    ty, tz = THERMOSTAT
    face = INTAKE_ENDS[0] - 0.02
    c55, s55 = math.cos(math.radians(35)), math.sin(math.radians(35))
    ears = [((ty + 1.5 * c55, tz - 1.5 * s55), 0.38), ((ty + 0.1, tz + 0.1), 1.12), ((ty - 1.5 * c55, tz + 1.5 * s55), 0.38),
            ((ty - 0.1, tz - 0.1), 1.12)]
    sk = d.sketch("YZ", "Thermostat housing", offset=face)
    d.c += wrapped(ears)
    d.finish()
    d.extrude(sk, "thermostat_housing", 0.35, "negative")
    elbow = np.array([face - 1.55, ty, tz + 0.05])
    d.cylinder("thermostat_elbow", (face - 0.2, ty, tz + 0.05), (-1, 0, 0), 1.75, 1.4)
    d.sphere("thermostat_elbow (10)", elbow, 1.76)
    hose_neck(d, "thermostat_neck", elbow, np.array([0.0, 0.0, 1.0]), 0.87, 0.7, 2.1, 1.4)
    for k in (0, 2):
        (y, z), _ = ears[k]
        d.cylinder(f"thermostat_bolts_{k // 2}", (face - 0.33, y, z), (-1, 0, 0), 0.56, 0.3)

    # The damper, its rubber ring, the crank's pulley dished over its hub.
    d0, d1 = DAMPER
    turned("harmonic_balancer", (0.0, 0.0),
           [(COVER_SEAL_X, 0.0), (COVER_SEAL_X, 1.1), (d0 - 0.3, 1.1), (d0 - 0.3, 2.7), (d0, 2.95), (d0, DAMPER_R), (d1 + 0.05, DAMPER_R),
            (d1, DAMPER_R - 0.05), (d1, 2.95), (d1 + 0.35, 2.7), (d1 + 0.35, 0.0)])
    turned("harmonic_balancer_ring", (0.0, 0.0), [(d1 + 0.02, 2.75), (d1 + 0.02, 2.96), (d1 - 0.02, 2.96), (d1 - 0.02, 2.75)])
    rim, x_front = grooves(BELT_BACK, 1, CRANK_PULLEY_R, CRANK_PULLEY_R - 0.42)
    r = CRANK_PULLEY_R
    turned("crank_pulley", (0.0, 0.0), [(d1 + 0.3, 0.0), (d1 + 0.3, 2.25), (BELT_BACK + 0.1, 2.35), (BELT_BACK, 2.6)] + rim
           + [(x_front, r - 0.55), (x_front + 0.15, r - 0.7), (BELT_BACK - 0.1, 2.3), (d1 + 0.1, 2.1), (d1 + 0.1, 0.0)])
    turned("crank_bolt", (0.0, 0.0), [(d1 + 0.12, 0.0), (d1 + 0.12, 1.0), (d1 - 0.1, 1.0), (d1 - 0.1, 0.55), (d1 - 0.6, 0.55),
                                      (d1 - 0.6, 0.0)])

    # The pump's pulley, its middle carried forward to the hub, and the clutch fan.
    rim, x_front = grooves(BELT_BACK, 1, PUMP_PULLEY_R, PUMP_PULLEY_R - 0.42)
    r = PUMP_PULLEY_R
    hub = PUMP_HUB
    turned("upper_pulley", PUMP, [(BELT_BACK, r - 0.6)] + rim
           + [(x_front, r - 0.5), (x_front - 0.25, r - 0.75), (hub + 0.35, 1.75), (hub - 0.05, 1.6), (hub - 0.05, 0.0), (hub + 0.05, 0.0),
              (hub + 0.05, 1.5), (hub + 0.45, 1.65), (x_front - 0.2, r - 0.95)])
    sk = d.sketch("YZ", "upper_pulley_bolts", offset=hub - 0.05)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        d.hexagon((py + 0.95 * math.cos(t), pz + 0.95 * math.sin(t)), 0.5)
    d.finish()
    d.extrude(sk, "upper_pulley_bolts", 0.25, "negative")
    d.cylinder("fan_spacer", (hub, py, pz), (-1, 0, 0), 2.6, 0.12)
    turned("fan_clutch", PUMP, [(hub - 0.1, 0.0), (hub - 0.1, 0.7), (FAN_X + 1.2, 0.8), (FAN_X + 0.95, 2.6), (FAN_X + 0.35, 2.75),
                                (FAN_X - 0.35, 2.75), (FAN_X - 0.55, 2.55), (FAN_X - 0.65, 1.0), (FAN_X - 0.95, 0.85), (FAN_X - 0.95, 0.0)])
    sk = d.sketch("YZ", "Clutch fins", offset=FAN_X - 0.45)
    for k in range(36):
        t = 2 * math.pi * k / 36
        c, s_ = math.cos(t), math.sin(t)
        d.poly(ccw([(py + r_ * c - w * s_, pz + r_ * s_ + w * c) for r_, w in ((1.7, -0.05), (2.65, -0.07), (2.65, 0.07), (1.7, 0.05))]))
    d.finish()
    d.extrude(sk, "fan_clutch_fins", 0.3, "negative")
    d.cylinder("fan_hub", (FAN_X + 0.45, py, pz), (-1, 0, 0), 6.4, 0.12)
    center = np.array([FAN_X + 0.39, py, pz])
    sections = [(2.6, 0.85, 34), (5.2, 1.4, 30), (7.6, 1.75, 26), (FAN_R, 1.6, 23)]
    for k in range(7):
        t = math.radians(90 + 360 * k / 7)
        radial = np.array([0.0, math.cos(t), math.sin(t)])
        tangent = np.array([0.0, -math.sin(t), math.cos(t)])
        sketches = []
        for j, (r, half, pitch) in enumerate(sections):
            p = math.radians(pitch)
            chord = math.cos(p) * tangent + math.sin(p) * np.array([-1.0, 0, 0])
            across = np.cross(radial, chord)
            mid = center + r * radial
            sk, to2d = d.plane(mid, tangent, radial, f"Fan blade {k} section {j}")
            pts = [mid + half * chord, mid + 0.4 * half * chord + 0.09 * across,
                   mid - 0.4 * half * chord + 0.09 * across, mid - half * chord,
                   mid - 0.4 * half * chord - 0.04 * across, mid + 0.4 * half * chord - 0.04 * across]
            d.poly([to2d(q) for q in pts])
            d.finish()
            sketches.append(sk)
        d.loft(f"fan_blades_{k}", sketches)

    # make_wedge.py's alternator, on this belt and bracketed to the pump's right foot.
    for key, value in (("BELT_BACK", BELT_BACK), ("ALTERNATOR", ALTERNATOR), ("ALT_PULLEY_R", ALT_PULLEY_R),
                       ("HOUSING_FLANGE", PUMP_FLANGE - 0.25), ("HOUSING_BOLTS", [PUMP_ARMS[1][0]])):
        setattr(make_wedge, key, value)
    make_wedge.alternator(d)
    fuel_pump(d)

    belt_x = BELT_BACK - 0.1 - 0.3
    belt = [((0.0, 0.0), CRANK_PULLEY_R - 0.2), (ALTERNATOR, ALT_PULLEY_R - 0.2), (PUMP, PUMP_PULLEY_R - 0.2)]
    sk = d.sketch("YZ", "Belt", offset=belt_x)
    d.c += wrapped(belt)
    d.c += wrapped([(c, r + 0.33) for c, r in belt], first=len(wrap(belt)) + 1)
    d.finish()
    d.extrude(sk, "belt", 0.5, "symmetric")


def fuel_pump(d):
    """The mechanical fuel pump off the timing cover's left side: its arm out of the cover, the
    domed top, the crimped rim round the diaphragm, the valve body and its fittings under it."""
    x, y, z = FUEL_PUMP
    top = z + 1.9
    foot = np.array([x, -3.7, top - 0.8])
    head = np.array([x, y, top - 0.45])
    way = unit(head - foot)
    d.cylinder("fuel_pump_mount", foot + 0.2 * way, way, 2.1, 0.75)
    d.cylinder("fuel_pump_arm", foot + 0.5 * way, way, 1.2, float(np.linalg.norm(head - foot)) - 0.5)
    d.revolve("fuel_pump", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z, 0.0), (z, 1.55), (z + 0.25, 1.55), (z + 0.4, 1.3), (z + 0.75, 1.15), (z + 0.8, 0.85), (z + 1.3, 0.7),
               (top, 0.6), (top + 0.12, 0.4), (top + 0.12, 0.0)])
    d.revolve("fuel_pump_bowl", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z + 0.05, 0.0), (z + 0.05, 1.5), (z - 0.2, 1.5), (z - 0.3, 1.15), (z - 1.1, 1.05), (z - 1.25, 0.8),
               (z - 1.25, 0.0)])
    for k, way_ in enumerate(((-0.8, -0.6, 0.0), (0.8, -0.6, 0.0))):
        d.cylinder(f"fuel_pump_fitting_{k}", (x, y, z - 0.75), unit(way_), 0.4, 1.9)


# The bottom.

def bottom(d):
    fx, ft, fr = FLYWHEEL
    d.cylinder("flywheel", (fx, 0, 0), (1, 0, 0), 2 * fr, ft)
    d.cylinder("flywheel_crank_flange", (BLOCK_BACK, 0, 0), (1, 0, 0), 3.6, fx - BLOCK_BACK)
    d.cylinder("flywheel_hub", (fx + ft, 0, 0), (1, 0, 0), 3.2, 0.3)

    # The starter at the right rear: the motor, its end cap, the nose back to the bellhousing, the
    # hump over its drive shoe.
    sy, sz = STARTER
    d.cylinder("starter", (3.3, sy, sz), (1, 0, 0), 4.5, 6.4)
    d.cylinder("starter_end", (3.0, sy, sz), (1, 0, 0), 3.7, 0.3)
    d.cone("starter_nose", (9.7, sy, sz), (1, 0, 0), 1.9, 1.5, fx - 9.7)
    d.box("starter_nose_mount", (BLOCK_BACK - 0.95, sy - 1.8, sz - 1.7), (BLOCK_BACK - 0.45, sy + 1.2, sz + 1.8))
    sk = d.sketch("YZ", "Starter hump", offset=5.2)
    d.c += wrapped([((sy - 1.3, sz + 0.6), 0.6), ((sy + 1.3, sz + 0.6), 0.6),
                        ((sy + 0.5, sz + 1.75), 0.7), ((sy - 0.5, sz + 1.75), 0.7)])
    d.finish()
    d.extrude(sk, "starter_hump", 3.4)
    d.cylinder("starter_post", (5.6, sy + 1.5, sz + 1.1), (0.0, 0.7, 0.7), 0.45, 0.6)

    # The oil pan: the flange on the rail, the tray under it, the sump at the front lofted through
    # its sections, the drain plug.
    x0, x1 = PAN_FLANGE
    sk = d.sketch("XY", "Pan flange", offset=RAIL_Z)
    d.rounded((x0, -PAN_FLANGE_Y), (x1, PAN_FLANGE_Y), 0.6)
    d.finish()
    d.extrude(sk, "oil_pan", 0.16, "negative")
    tx0, tx1, ty, tz = PAN_TRAY
    sk = d.sketch("XY", "Pan tray", offset=RAIL_Z - 0.16)
    d.rounded((tx0, -ty), (tx1, ty), 0.7)
    d.finish()
    d.extrude(sk, "oil_pan_tray", RAIL_Z - 0.16 - tz, "negative")
    for k, (a, b) in enumerate(zip(PAN_SECTIONS, PAN_SECTIONS[1:])):
        sks = []
        for j, (x, w, bz, r) in enumerate((a, b)):
            sk = d.sketch("YZ", f"Pan section {k} {j}", offset=x)
            d.poly(ccw(pan_section(w, tz + 0.15, bz, r)))
            d.finish()
            sks.append(sk)
        d.loft(f"oil_pan_body ({10 + 10 * k})", sks)
    bx, bz = PAN_DRAIN
    d.cylinder("oil_pan_drain", (bx, 0.0, bz + 0.1), (0, 0, -1), 0.9, 0.35)

    # The oil filter's adapter on the block at the left front, the filter hanging straight down
    # off it, the oil pressure sender on top.
    ox, oy, oz = OIL_FILTER
    d.cylinder("oil_filter_adapter_foot", (ox, -4.85, oz + 0.2), (0, -1, 0), 3.3, 0.4)
    sk = d.sketch("YZ", "Filter adapter", offset=ox)
    d.c += wrapped([((-5.1, oz - 0.5), 0.5), ((oy, oz + 0.5), 0.55), ((oy + 0.3, oz + 1.3), 0.55),
                        ((-5.1, oz + 1.0), 0.5)])
    d.finish()
    d.extrude(sk, "oil_filter_adapter", 1.9, "symmetric")
    d.revolve("oil_filter_adapter_cap", (ox, oy, 0.0), (0, 0, 1), (1, 0, 0),
              [(oz, 0.0), (oz, 1.75), (oz + 0.25, 1.75), (oz + 0.7, 1.1), (oz + 1.6, 0.9), (oz + 1.6, 0.0)])
    d.cylinder("oil_filter_sender", (ox, oy, oz + 1.55), (0, 0, 1), 0.7, 0.9)
    d.revolve("oil_filter", (ox, oy, oz), (0, 0, -1), (1, 0, 0),
              [(0.0, 0.0), (0.0, 1.68), (0.15, 1.83), (4.9, 1.83), (5.13, 1.62), (5.2, 0.0)])


# Run inside Blender: thin each body to about so many triangles ("n300"), to a share of its own
# ("r0.2"), or by its size (a number; 0 leaves it whole), as make_sbc.py does.
SMALL = "r0.05"
REDUCE_FACTORS = [
    ("cylinder_head_1_plug_seats", "n64"), ("cylinder_head_-1_plug_seats", "n64"),
    ("cylinder_head_1_exhaust_ports", "r0.06"), ("cylinder_head_-1_exhaust_ports", "r0.06"),
    ("cylinder_head_1_port_ears", "n100"), ("cylinder_head_-1_port_ears", "n100"),
    ("head_bolt_washers", SMALL), ("valve_cover_body", "r0.45"), ("valve_cover_pcv_nipple", "n160"), ("valve_cover_pcv_grommet", "n96"),
    ("valve_cover_pcv", "n200"), ("valve_cover_filler", SMALL),
    ("oil_filler", "r0.12"), ("air_cleaner_lid_ribs", "n160"),
    ("air_cleaner_stud", "n80"), ("air_cleaner_wingnut_wings", 0), ("air_cleaner_wingnut", "n100"),
    ("air_cleaner_snorkel", "r0.5"), ("air_cleaner", "r0.35"),
    ("engine_block_distributor", SMALL), ("engine_block_ribs", "n120"), ("engine_block_mount", SMALL),
    ("engine_block_deck", "n1200"), ("engine_block_bell_bosses", "n60"), ("engine_block_plug_rings", "n80"),
    ("engine_block_", 1), ("engine_block", 0), ("freeze_plug", "n80"),
    ("intake_manifold_distributor_seat (", "n60"), ("intake_manifold_distributor", "n92"),
    ("intake_manifold_breather", "r0.2"), ("intake_manifold_pushrod_seats", "n72"), ("intake_manifold_rail", 0),
    ("intake_manifold_pad", "r0.1"), ("intake_manifold", 0),
    ("intake_breather", "n220"), ("intake_plugs_sender", "n60"), ("intake_bolt_washers", SMALL), ("intake", 0),
    ("fuel_pump_fitting", "n80"), ("fuel_pump_arm", "n700"), ("fuel_pump_bowl", "n400"), ("fuel_pump_mount", "n200"), ("fuel_pump", "n800"),
    ("thermostat_neck_bore", "n50"), ("thermostat_neck", "n600"), ("thermostat_bolts", "n80"), ("thermostat_elbow", "n700"), ("thermostat", "r0.12"),
    ("water_pump_heater_bore", "n24"), ("water_pump_heater", "n200"), ("water_pump_inlet_bore", "n50"), ("water_pump_inlet", "n600"), ("water_pump_bolts", 0), ("water_pump_hub", "n280"),
    ("water_pump_arm", "n900"), ("water_pump_foot", "n200"), ("water_pump", "n1100"), ("timing_cover_bolts", 0), ("timing_cover", "r0.2"),
    ("distributor_cap_tower", "n160"), ("distributor_cap_coil", "n160"), ("distributor_vacuum_arm", "n200"), ("distributor_vacuum", "n500"),
    ("distributor_clamp_", "n80"), ("distributor_clamp", 1), ("distributor", "n800"),
    ("carburetor_base", 0), ("carburetor_choke", SMALL), ("carburetor_bowl", "n1100"), ("carburetor", "r0.4"),
    ("oil_filter_sender", "n200"), ("oil_filter_adapter_cap", "n400"), ("oil_filter_adapter_foot", "n212"), ("oil_filter_adapter", "n420"), ("oil_filter", "n900"),
    ("ignition_coil_post", "n80"), ("ignition_coil_strap", 1), ("ignition_coil_bracket", "n260"), ("ignition_coil_tower", "n180"),
    ("ignition_coil", "n560"), ("spark_plug_base", 0), ("spark_plug_tip", "n100"), ("spark_plug", "n220"),
    ("exhaust_manifold_nuts", 0), ("exhaust_manifold_studs", "n100"), ("exhaust_manifold_bore", "r0.2"),
    ("exhaust_manifold_outlet", "n700"), ("exhaust_manifold_body", "n4200"), ("exhaust_manifold_neck", "n640"),
    ("exhaust_manifold", "n280"),
    ("exhaust_flange", "n700"), ("exhaust_collector_1 (", "n160"), ("exhaust_collector_-1 (", "n160"), ("exhaust_collector_flange", "n300"), ("exhaust_collector", "n700"), ("exhaust_bore", "n40"),
    ("cylinder_head", 0), ("head_bolts", 0), ("alternator_fan_vanes", 0), ("alternator_nut", "n100"), ("alternator_pulley", "n480"),
    ("alternator_ear", "n260"), ("alternator", "r0.2"), ("crank_pulley", "n1600"), ("upper_pulley_bolts", 0), ("upper_pulley", "n2380"),
    ("harmonic_balancer_ring", "n300"), ("harmonic_balancer", "n800"), ("crank_bolt", "n100"),
    ("starter_nose_mount", 1), ("starter_post", "n240"), ("starter_hump", "n560"), ("starter_end", "n122"), ("starter_nose", "n396"), ("starter", "n900"),
    ("flywheel_crank_flange", "n240"), ("flywheel", "r0.2"), ("fan_spacer", SMALL), ("fan_clutch_fins", 0), ("fan_clutch", "r0.15"), ("fan_hub", "r0.2"),
    ("fan_blades", "n460"), ("belt", 3), ("oil_pan_body", 0), ("oil_pan_tray", 0), ("oil_pan_drain", "n80"),
]

# Body name prefixes to finishes, first match wins; anything else is the block's paint.
FINISHES = [
    ("engine_block_deck_holes", BLACK), ("engine_block_deck", MACHINED), ("engine_block_lifters", STEEL),
    ("engine_block_tappet_seats", MACHINED), ("engine_block_drains", BLACK),
    ("cylinder_bores", MACHINED), ("piston", CAST_ALUMINUM),
    ("cylinder_head_1_ports", BLACK), ("cylinder_head_-1_ports", BLACK),
    ("cylinder_head_1_exhaust_ports", BLACK), ("cylinder_head_-1_exhaust_ports", BLACK),
    ("cylinder_head_1_pushrods", STEEL), ("cylinder_head_-1_pushrods", STEEL),
    ("spark_plug_base", STEEL), ("spark_plug_tip", STEEL), ("spark_plug", PORCELAIN),
    ("valve_cover_pcv_grommet", RUBBER), ("valve_cover_pcv", BLACK), ("oil_filler", CHROME),
    ("engine_block_distributor_hole", BLACK), ("intake_manifold_distributor_hole", BLACK),
    ("intake_manifold_plenum_floor", BLACK), ("intake_manifold_pushrod_holes", BLACK),
    ("intake_breather", BLACK), ("intake_plugs", ZINC),
    ("thermostat_neck_bore", BLACK), ("thermostat_bolts", STEEL),
    ("water_pump_inlet_bore", BLACK), ("water_pump_heater_bore", BLACK), ("water_pump_hub", STEEL),
    ("timing_cover_bolts", STEEL), ("timing_cover", CAST_ALUMINUM),
    ("exhaust_manifold_bore", BLACK), ("exhaust_manifold_nuts", STEEL), ("exhaust_manifold_studs", STEEL),
    ("exhaust_manifold", CAST_IRON), ("exhaust_bore", BLACK), ("exhaust", HEADER),
    ("ignition_coil_bracket", STEEL), ("ignition_coil_strap", STEEL), ("ignition_coil_post", STEEL), ("ignition_coil", BLACK),
    ("carb_throat", BLACK), ("carburetor", CAST_ALUMINUM),
    ("air_cleaner_lid", CHROME), ("air_cleaner_wingnut", CHROME), ("air_cleaner_stud", STEEL), ("air_cleaner_mouth", BLACK),
    ("air_cleaner", GLOSS_BLACK),
    ("distributor_cap", BLACK), ("distributor_clamp", STEEL), ("distributor_vacuum", ZINC), ("distributor", CAST_ALUMINUM),
    ("harmonic_balancer_ring", RUBBER), ("harmonic_balancer", BLACK), ("crank_pulley", GLOSS_BLACK), ("crank_bolt", STEEL),
    ("upper_pulley_bolts", STEEL), ("upper_pulley", GLOSS_BLACK), ("alternator_pulley", STEEL),
    ("fan_clutch", CAST_ALUMINUM), ("fan_spacer", STEEL), ("fan", BLACK), ("belt", RUBBER),
    ("alternator_stator", STEEL), ("alternator_fan", STEEL), ("alternator_vents", BLACK),
    ("alternator", CAST_ALUMINUM), ("accessory_bracket", BLACK),
    ("fuel_pump_fitting", STEEL), ("fuel_pump_bowl", ZINC), ("fuel_pump", CAST_ALUMINUM),
    ("starter_nose", CAST_ALUMINUM), ("starter_post", STEEL), ("starter", BLACK),
    ("flywheel", STEEL), ("oil_filter_adapter", FORD_BLUE), ("oil_filter_sender", ZINC), ("oil_filter", FILTER_CAN),
    ("oil_pan_drain", STEEL),
]


def internals_meshes(want=lambda name: True):
    """{name: mesh} in inches: the stock valve covers' bodies, and what shows with parts off: the
    bores and pistons, the deck's holes, the lifters and pushrods, the ports and bolt holes in the
    heads' intake faces, the holes the pushrods come up through, the carburetor's throats."""
    bore, stroke, rod = SIZES[SIZE]
    out, walls, floors, lifters = {}, [], [], []
    cut = bore_cut(stroke, rod)
    ly, lz, lr, lh = LIFTER
    for s in (1, -1):
        u = v3(bank(s)[0])
        inn = v3(bank(s)[2])
        for i, x in enumerate(BORE_X):
            depth = em.piston_depth(throw_angle(s, i), stroke, rod)
            wall, piston = em.bore_and_piston(p3(bank_x(s, x), on_head(s, DECK_OUT, 0.0)), u, bore, depth, cut)
            walls.append(wall)
            out[f"piston_{s}_{i + 1}"] = piston
        for x, a, r in DECK_HOLES:
            floors.append(em.disc(p3(bank_x(s, x), on_head(s, a, 0.004)), u, r * 0.95, 10))
        rods = []
        for x in VALVE_X:
            base = np.array([bank_x(s, x), s * ly, lz]) - u * 0.2
            lifters.append(em.cylinder(base, u, lr, lh + 0.2, 20))
            top = base + u * (lh + 0.2)
            foot, head = rod_line(s)
            way = p3(0.0, on_head(s, *head)) - p3(0.0, on_head(s, *foot))
            rods.append(em.cylinder(top, unit(way), PUSHROD_R, float(np.linalg.norm(way)), 8))
        out[f"cylinder_head_{s}_pushrods"] = em.merge(rods)
        hl, hh, cr, ph = INTAKE_PORT
        ports = [em.rounded_rect(p3(bank_x(s, x), on_head(s, HEAD_W + 0.004, ph)), inn, (1, 0, 0), hl, hh, cr)
                 for x in INTAKE_X]
        ports += [em.rounded_rect(p3(bank_x(s, x), on_head(s, HEAD_W + 0.004, 0.72)), inn, (1, 0, 0), 0.3, 0.4, 0.25)
                  for x in (-9.0, 9.0)]
        ports += [em.disc(p3(INTAKE_O + x, on_head(s, HEAD_W + 0.004, INTAKE_BOLT_H)), inn, 0.2, 8) for x in INTAKE_BOLTS[s]]
        out[f"cylinder_head_{s}_ports"] = em.merge(ports)
        out[f"valve_cover_body_{s}"] = cover_body(s)
    if want("engine_block_valley"):
        out["engine_block_valley"] = ca.skin(valley_field, (END_WALLS[0][1] - 0.12, -6.5, 5.3), (END_WALLS[1][0] + 0.12, 6.5, 9.4), 0.1, VALLEY_TRIANGLES, in_valley)
    seats = [em.annulus(np.array([bank_x(s, x), s * ly, lz]) + 0.004 * v3(bank(s)[0]), v3(bank(s)[0]), lr, TAPPET_BOSS - 0.05, 24)
             for s in (1, -1) for x in VALVE_X]
    out["engine_block_tappet_seats"] = em.merge(seats)
    drains = [em.rounded_rect((x, y, DRAIN_FOOT + 0.02), (0, 0, 1), (1, 0, 0), 0.4, 0.21, 0.2) for x, y in DRAINS]
    out["engine_block_drains"] = em.merge(drains)
    if want("intake_manifold"):
        out.update(intake_meshes("iron"))
    out.update({"cylinder_bores": em.merge(walls), "engine_block_deck_holes": em.merge(floors),
                "engine_block_distributor_hole": em.disc((*DIST, DIST_BOSS_TOP + 0.004), (0, 0, 1), 0.89, 24),
                "engine_block_lifters": em.merge(lifters), "carb_throat": four_barrel_throats(PAD_X, 0.0, PAD_TOP)})
    return out


def reduce_obj(src, dst, blender, first=()):
    r = subprocess.run([blender, "-b", "--factory-startup", "--python-expr", BLENDER_REDUCE,
                        "--", src, dst, json.dumps([*first, *REDUCE_FACTORS])], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst):
        sys.exit(f"blender: {r.stderr.strip() or r.stdout.strip()}")


INTAKE_FINISHES = [("intake_manifold_rail", MACHINED), ("intake_manifold_pad", MACHINED), ("intake_manifold_pushrod_seats", MACHINED),
                   ("intake_manifold_distributor_seat", MACHINED), ("intake_manifold_breather_seat", MACHINED),
                   *(f for f in FINISHES if f[0].startswith("intake_manifold")), ("intake_manifold", CAST_ALUMINUM),
                   ("intake_breather_tube", CHROME), ("intake_breather_flange", CHROME), ("intake_breather", BLACK), ("intake_plugs", ZINC), ("intake", STEEL)]


# The Webers' manifold is polished; their linkage and fuel line.
WEBER_FINISHES = [("intake_manifold_bores", BLACK), ("intake_manifold_casting", POLISHED), ("intake_manifold_fins", POLISHED), ("intake_manifold_pad", POLISHED),
                  ("linkage_levers", BRASS), ("linkage_rod", SATIN_ALUMINUM), ("linkage", STEEL),
                  ("fuel_blocks", SATIN_ALUMINUM), ("fuel_bolts", BRASS), ("fuel_line", mat("fuel_tube", (0.62, 0.62, 0.58), 0.4, 0.45)),
                  ("fuel_fittings_blue", mat("anodized_blue", (0.02, 0.10, 0.42), 0.7, 0.3)),
                  ("fuel_fittings_red", mat("anodized_red", (0.50, 0.02, 0.03), 0.7, 0.3)),
                  ("fuel_hoses", mat("braided_steel", (0.50, 0.49, 0.47), 0.75, 0.5)),
                  ("fuel_gauge_face", mat("gauge_white", (0.85, 0.85, 0.82), 0.0, 0.5)), ("fuel_gauge", BLACK)]


def finish_for(name, what="engine"):
    first = {"intake": INTAKE_FINISHES, "weber": WEBER_FINISHES + INTAKE_FINISHES}.get(what, [])
    for prefix, finish in first + FINISHES:
        if name.startswith(prefix):
            return finish
    return FORD_BLUE


ENGINE_STEPS = {
    "block": block, "deck": deck, "heads": heads, "pockets": rocker_pockets, "covers": valve_covers, "intake": intake,
    "carb": carb_and_cleaner, "distributor": distributor, "coil": coil, "manifolds": iron_manifolds, "front": front,
    "bottom": bottom,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="engine", choices=("engine", "headers", "intake"),
                    help="the whole engine (default); or alone: a set of headers, an intake")
    ap.add_argument("--headers", default="long", choices=sorted(HEADERS), help="which headers: long tubes (default) or shorties")
    ap.add_argument("--intake", default="single", choices=sorted(k for k in INTAKES if k not in ("iron", "blower")),
                    help="which intake: one four-barrel's (default), two four-barrels', three two-barrels' or four Webers'")
    ap.add_argument("--steps", help="build only these of the engine's steps, comma-separated, to try them "
                                    f"({', '.join(ENGINE_STEPS)}); give --sc and --glb with it")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--obj", help="also keep SolidCraft's unthinned OBJ here")
    ap.add_argument("--obj-in", help="thin this OBJ, kept with --obj from an earlier run, instead of building "
                                     "in SolidCraft again (to try budgets; the .sc is left as it is)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    if args.steps and not (args.sc and args.glb):
        ap.error("--steps needs --sc and --glb, so a part of the engine never replaces the whole one")
    if args.steps and args.what != "engine":
        ap.error("--steps is for the engine")
    stem = {"engine": "engine-fe", "headers": f"fe-headers-{args.headers}", "intake": f"fe-intake-{args.intake}"}[args.what]
    sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", stem + ".glb"))
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    blender = shutil.which(args.blender) or args.blender
    if not os.path.exists(blender):
        sys.exit(f"no Blender at {args.blender}")

    d = SBC()
    if args.what == "intake":
        intake(d, args.intake)
    elif args.what == "headers":
        headers(d, args.headers)
    else:
        for step in args.steps.split(",") if args.steps else ENGINE_STEPS:
            ENGINE_STEPS[step](d)

    only = None
    if args.steps:      # only what goes with the steps being tried
        keep = {"covers": "valve_cover", "block": "engine_block", "deck": ("piston", "cylinder_bores", "engine_block"), "heads": "cylinder_head",
                "intake": "intake", "carb": "carb"}
        only = tuple(p for st in args.steps.split(",") if st in keep
                     for p in (keep[st] if isinstance(keep[st], tuple) else (keep[st],)))
    want = lambda name: only is None or bool(only) and name.startswith(only)
    meshes = header_meshes(args.headers) if args.what == "headers" else intake_meshes(args.intake) if args.what == "intake" else {n: m for n, m in internals_meshes(want).items() if want(n)}
    with tempfile.TemporaryDirectory() as tmp:
        obj = os.path.join(tmp, "engine.obj")
        d.c.append(cmd("file.export_obj", path=obj))
        script = os.path.join(tmp, "engine.json")
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        os.makedirs(os.path.dirname(sc), exist_ok=True)
        if args.obj_in:
            obj = args.obj_in
        else:
            print(f"building {stem}")
            SolidCraft(tool).run(script, "--save", sc)
            em.insert_meshes(SolidCraft(tool).run, sc, meshes, tmp)
        if args.obj and not args.obj_in:
            shutil.copy(obj, args.obj)
        print("thinning the mesh")
        thin = os.path.join(tmp, "thin.obj")
        # The aluminum intakes' pads are thin, and lose their round bores to a small budget.
        reduce_obj(obj, thin, blender, [("intake_manifold_pad", "r0.4")] if args.what == "intake" else ())
        bodies = read_tris(thin)
    # SolidCraft can skip a body it cannot make without failing the run: name any missing.
    made = {n.replace(" ", "_") for n in bodies}
    wanted = {c["params"]["body_name"] for c in d.c if "body_name" in c.get("params", {})}
    missing = sorted(w for w in wanted if w.replace(" ", "_") not in made)
    if missing:
        print("missing bodies: " + ", ".join(missing))

    merged = {}
    for name, (p, t) in bodies.items():
        p, nr, i = crease_normals(p, t)
        base = re.sub(r"([ _]\(\d+\))+$", "", name)
        if base in merged:
            mp, mn, mi = merged[base]
            merged[base] = (np.vstack([mp, p]), np.vstack([mn, nr]), np.concatenate([mi, i + len(mp)]))
        else:
            merged[base] = (p, nr, i)
    clash = sorted(set(merged) & set(meshes))
    if clash:
        sys.exit("a mesh would replace a body of the same name: " + ", ".join(clash))
    merged.update(em.to_mm(meshes))
    parts = []
    for name, (p, nr, i) in merged.items():
        p = p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36])
        parts.append((name, p, nr, i, finish_for(name, "weber" if args.what == "intake" and args.intake == "weber" else args.what)))
    write_glb(glb, parts)
    allp = np.concatenate([p for _, p, *_ in parts])
    print(f"{os.path.relpath(sc, ROOT)}\n{os.path.relpath(glb, ROOT)}: {len(parts)} bodies, "
          f"{sum(len(i) for *_, i, _ in parts) // 3} triangles, extent "
          f"{np.round(allp.min(axis=0), 2).tolist()} to {np.round(allp.max(axis=0), 2).tolist()}")


if __name__ == "__main__":
    main()
