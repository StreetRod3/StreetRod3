#!/usr/bin/env python3
"""Build a big-block Chrysler wedge V8 (the 383 or the 440) in SolidCraft and export it as a game GLB.

    python3 tools/make_wedge.py --deck 440                       # the 440, on the raised block
    python3 tools/make_wedge.py --deck 383                       # the 383, on the low one
    python3 tools/make_wedge.py headers --headers shorty         # a set of headers alone
    python3 tools/make_wedge.py cover                            # the finned aluminum valve covers alone
    python3 tools/make_wedge.py intake --intake dualquad         # an intake alone: single, dualquad or sixpack

Chrysler's B and RB engines are one design on two blocks: the low-deck B (361, 383, 400),
9.98 in from the crank to the deck, and the raised-deck RB (413, 426 Wedge, 440), 10.725 in.
Both have the bores 4.80 in apart, the banks at 90 degrees with the left one ahead, the same
heads, covers, water pump, timing cover and pan; so one script draws both, what sits on the
heads coming out where the deck puts it. What bolts to the heads across the valley (the
intakes) and the headers are built for each deck.
This is the 1968 to 1970 high-performance engine: Hemi Orange all over, stamped steel valve
covers, a cast-iron dual-plane intake with one Carter four-barrel under a round black air
cleaner, a tan distributor cap.

The numbers are Chrysler's: the deck heights, bore spacing, bores, strokes and rods from the
Direct Connection B-RB racing manual, the block's section, timing cover and water pump bolts
from the front face drawing (reference/parts/mopar-big-block/; notes.md there has what was
read off each). The shapes and places of the rest are from the photos there. It has:

  block         one outline across the engine: the outer walls at 45 degrees from the decks'
                edges, turning down into deep skirts 3 in under the crank; the valley with its
                lifters; the front and back rails the valley pan sits on; four mount lugs down
                each side; freeze plugs; the bellhousing flange
  heads         the wedge's: a ledge along the outer side with eight head bolts, the plugs
                out between them just under the exhaust ports, the ports one at each end and
                two close together in the middle, the valve cover rail about ten degrees
                flatter than the deck, the intake face square to the deck
  valve covers  stamped, painted: full at the ends, the inner side cut back along the middle;
                six bolts; the twist cap and the PCV valve on the right one, the breather
                nipple on the left
  valley pan    the sheet steel pan over the valley under the intake, held at each end by a
                bolted rail: the wedge's intake does not cover the valley itself
  intake        cast iron, painted: on each head a flange for the front pair of ports and one
                for the back pair, from each a broad low arm sweeping in to the plenum, the
                end cylinder's half of it the higher; the heat crossover in the middle
  carburetor    a Carter AFB (make_slant6.py's) under a 14.5 in open-element air cleaner
  distributor   at the right front, leaning 45 degrees to the right; the coil on the left
  front         the timing cover; the water pump housing across the block's front with the
                thermostat on top of it (not on the intake), its inlet low on the left; the
                balancer and pulleys, the seven-blade fan, the alternator on the right, the
                fuel pump hanging at the right front
  bottom        the oil pan, its sump in the middle; the oil pump on the outside at the left
                front with the filter on it; the starter on the left; the flywheel
  manifolds     the 1970-71 high-performance castings, arching up over the ports beside the
                valve covers and down into the outlet: between the back two ports on the right,
                with the heat valve and its counterweight, behind the last port on the left
  headers       (built alone) long tubes or shorties, as make_hemi.py's
  finned covers (built alone) cast aluminum, fins along a black top
  single intake (built alone) an open single-plane aluminum intake, the eight runners
                arching up into a tall plenum under one four-barrel
  dual quads    (built alone) a low aluminum intake with two four-barrels in tandem
  Six Pack      (built alone) Chrysler's cast-iron intake for three two-barrels, painted: three
                machined pads in a row, high arms and low ones out to one long flange a side

Every part is a body of its own, drawn from numbers in this script; to change the engine,
change the numbers and run it again. The helpers are make_bbc.py's, make_slant6.py's,
make_sbf.py's, make_sbc.py's and make_flathead.py's.

Writes resources/engines/STEM.sc, the SolidCraft design, and assets/parts/STEM.glb, STEM
being engine-wedge-DECK for the engine and wedge-DECK-headers-long, -headers-shorty,
-valve-covers-finned, -intake-single, -intake-dualquad and -intake-sixpack for the parts.
Needs SolidCraft's command line and Blender, as tools/make_flathead.py does.

The design is in inches with the crank on the X axis: +X toward the back of the car, +Y
to its right, +Z up, the block's middle on X = 0. The GLB is in the frame of the other
engine models (engine_assembly.gd): engine units of 0.22 m, the crank at Z -0.36. Node
names follow make_sbf.py's, +1 the right bank and -1 the left.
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
from make_sbc import (  # noqa: E402
    BLENDER_REDUCE, CHROME, FILTER_CAN, HEADER, SBC, ccw, hose_neck, lerp,
    p3, tube_path, unit, v3)
from make_sbf import grooves, shrunk  # noqa: E402
from make_hemi import HEMI_ORANGE  # noqa: E402
from make_bbc import pan_section, pleated, ring  # noqa: E402
from make_slant6 import ELEMENT, FOUR_BARREL_BORES, four_barrel, four_barrel_throats  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import engine_meshes as em  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Chrysler's: crank to deck; and what goes with each deck: bore, stroke, rod.
DECKS = {"383": 9.98, "440": 10.725}
DECK = DECKS["440"]
STROKES = {"383": (4.25, 3.38, 6.358), "440": (4.32, 3.75, 6.768)}

# The block. Bores, ports and bolts are along each bank from the bank's middle. The section
# is the front face drawing's.
BLOCK_FRONT = -11.35
BLOCK_BACK = 11.35
DECK_OUT = 2.81         # bank axis out to the deck's outer edge
DECK_IN = 4.66          # bank axis in to the deck's inner edge
VALLEY_DROP = 3.0       # the valley floor, this far under the decks' inner edges
# The right half's outline up from the pan rail to the foot of the outer wall (|y|, z).
SKIRT = [(5.1, -3.0), (5.1, -0.1), (5.35, 0.95), (6.1, 2.07)]
RAIL_Z = -3.0           # the pan rail
# The rails across the valley's front and back the pan bolts to (x from, to), up to the
# decks' inner corners, and the block's lower top outside them (its z under the rails').
END_RAILS = [(-9.35, -8.55), (9.0, 9.8)]
SHELF_DROP = 0.75
BORE_MID = -0.3         # the bores' middle along the crank, both banks
BANK_SHIFT = 0.47       # the left bank sits this far ahead of that, the right back
BORE_X = [-7.2, -2.4, 2.4, 7.2]     # 4.80 in apart
# The bellhousing flange across the back, (y, z) for the right half, and its bolt bosses.
BELL_FLANGE = [(9.2, RAIL_Z), (9.2, 3.6), (8.4, 6.2), (5.0, 9.4), (1.6, 10.2)]
BELL_BOSSES = [(8.6, -1.8), (8.9, 1.8), (7.4, 5.9), (3.8, 9.1)]
FREEZE_PLUG_X = [-4.8, 0.0, 4.8]    # along the bank, between the cylinders
FREEZE_PLUG_DOWN = 3.3  # how far down the outer wall from the deck's edge
# The mount lugs under each deck's edge: along the bank; how far down the wall from the
# edge they start and end, how far they stand out, thick along the block; the hole's radius.
LUG_X = [-7.3, -4.6, -0.9, 8.6]
LUG = (0.55, 2.0, 1.25, 0.75, 0.24)

# What shows with the heads and intake off. The outer row of head bolts is two between each
# pair of bores and one at each end; the inner row two and the middle ones between the bores.
THROWS = [0, 90, 270, 180]
DECK_PLATE = 0.012
HEAD_BOLT_X = [-8.68, -5.73, -3.87, -0.93, 0.93, 3.87, 5.73, 8.68]
DECK_HOLES = ([(x, 0.45, 0.23) for x in HEAD_BOLT_X] +
              [(x, 5.3, 0.23) for x in (-9.6, -4.8, 0.0, 4.8, 9.6)] +
              [(x, 6.75, 0.23) for x in (-7.2, -2.4, 2.4, 7.2)] +
              [(x, 4.35, 0.3) for x in (-4.8, 0.0, 4.8)] +
              [(x, 1.15, 0.27) for x in (-4.8, 0.0, 4.8)])       # (x, a, radius)
# The valves along each bank, E I I E E I I E, which the ports, lifters and pushrods follow.
EXHAUST_X = [-8.4, -1.2, 1.2, 8.4]
INTAKE_X = [-6.0, -3.6, 3.6, 6.0]
# The intake ports in the heads' faces close up in pairs, the pushrods either side of them.
INTAKE_PORT_X = [-5.52, -4.08, 4.08, 5.52]
LIFTER = (0.75, 0.45, 0.7)          # in from the valley's walls on its floor, radius, standing up
PUSHROD_R = 0.16

# The heads, in each deck's own frame: a in from the deck's outer edge, h up off it. The
# ledge the head bolts are on, the exhaust face over it, the rail falling toward the
# valley, the intake face square to the deck.
HEAD_HALF = 10.4
HEAD = [(0.0, 0.0), (7.3, 0.0), (7.3, 2.7), (6.75, 2.85), (0.45, 4.1), (0.45, 3.75), (0.95, 3.45),
        (1.1, 1.15), (0.0, 1.15)]
EXHAUST_FACE = ((1.1, 1.15), (0.95, 3.45))  # bottom and top, (a, h)
RAIL = ((0.45, 4.1), (6.75, 2.85))          # the valve cover rail, outer and inner, (a, h)
INTAKE_FACE_A = 7.3
HEAD_END_BEVEL = 0.3
HEAD_BOLT = (0.5, 1.15, 0.12, 0.45)         # a, the ledge's h, the washer and the bolt head on it
# The accessory pads on each end of the head: (a, h) from and to, how far they stand out.
END_PAD = ((1.6, 0.35), (5.4, 1.9), 0.35)
# The exhaust ports: how far up the face, the opening, the machined band round them all,
# the studs along the bank.
PORT_T = 0.68
PORT_OPENING = (1.35, 1.3, 0.3)             # across, up, corner
PORT_BAND = (0.8, 0.1)                     # half high, standing out
PORT_BOLT_X = [-10.0, -6.7, -2.75, 2.75, 6.7, 10.0]
# The spark plugs at each bore, between its two head bolts: where the axis passes (a, h) and
# its way out of the head: out from the engine and down, clear under the manifolds.
PLUG = (1.1, 1.38)
PLUG_DIR = (0.0, 0.74, -0.67)

# Valve covers, in the rail's frame: x along the bank from its middle, c across from the
# rail's outer edge toward the valley, lift up off it. Sections as (c, lift), inner foot to
# outer: full at the ends, the inner side cut back along the middle, changing from one to
# the other over COVER_STEP along the bank.
COVER_FULL = [(5.75, 0.0), (5.72, 0.45), (5.6, 1.7), (5.25, 2.35), (4.65, 2.65), (3.3, 2.75), (1.55, 2.75),
              (0.95, 2.5), (0.6, 1.9), (0.42, 0.45), (0.4, 0.0)]
COVER_WAIST = [(5.75, 0.0), (5.7, 0.4), (5.5, 1.05), (5.05, 1.7), (4.4, 2.25), (3.3, 2.75), (1.55, 2.75),
               (0.95, 2.5), (0.6, 1.9), (0.42, 0.45), (0.4, 0.0)]
COVER_STEP = (3.8, 4.7)
COVER_MID = 3.1         # the ends' sections shrink toward this c
COVER_HALF = 10.0
COVER_END = 1.3         # the body rounds off over this much at each end
COVER_END_SECTIONS = [(0.0, 1.0, 1.0), (0.55, 0.97, 0.88), (1.0, 0.86, 0.5)]   # along, across, up
COVER_FLANGE = (-0.2, 6.4, 10.35, 0.7, 0.1)     # c from, to, half long, corner, thick
COVER_BOLTS = [(x, 0.08) for x in (-9.7, -3.6, 3.6, 9.7)] + [(x, 6.1) for x in (-4.3, 4.3)]
FILLER = (-5.9, 2.4)        # on the right cover: the twist cap, the PCV valve's grommet; on the
PCV = (6.3, 2.4)            # left: the breather nipple (x, c)
NIPPLE = (6.3, 2.0)
# The finned covers: a thicker flange, a flatter section, the black panel on the top (c
# from, to; half long) and the fins on it.
FIN_SECTION = [(5.75, 0.0), (5.65, 0.6), (5.45, 2.0), (5.2, 2.55), (4.95, 2.8), (3.1, 2.8), (1.25, 2.8),
               (1.0, 2.55), (0.75, 2.0), (0.5, 0.6), (0.4, 0.0)]
FIN_FLANGE_T = 0.25
FIN_PANEL = (1.4, 4.8, 8.7)
FINS = 7
FIN_W = 0.16
FIN_H = 0.24

# The valley pan (thick), the rails holding its ends down (thick), their bolts (|y|).
PAN_T = 0.2
PAN_RAIL_T = 0.18
PAN_RAIL_BOLTS = [0.9, 2.7]

# Intake, in each head's frame where it sits on it: the flanges (up the face from, to;
# thick), each over a pair of ports (|x| from, to); the runners' ports up it, the bolts' line up it
# and along each bank; the heat crossover's flange (half long, up to) and its pipe's diameter.
INTAKE_FLANGE = (0.25, 2.6, 0.6)
INTAKE_PAIR = (1.95, 7.85)
INTAKE_PORT_H = 1.4
INTAKE_BOLT_T = 1.4
INTAKE_BOLT_X = [-7.1, -2.31, 2.31, 7.1]
HEAT = (0.95, 2.0, 1.3)
RUNNER_BURY = 0.3
# The iron intake's runners, broad low arms cast down to the pan: for each port of a bank,
# front to back, the arm's width at the port and at the plenum, where it ends (along from
# the pad's middle, |y|), its top over the ports at the flange and at the plenum. The end
# cylinders' stand over the middle ones'; each pair is one casting, side by side.
INTAKE_RUNNERS = [(2.35, 2.3, -3.1, 0.1, 0.75, 1.8), (2.35, 1.8, -1.6, 1.5, 0.75, 1.3),
                  (2.35, 1.8, 1.6, 1.5, 0.75, 1.3), (2.35, 2.3, 3.1, 0.1, 0.75, 1.8)]
RUNNER_CROWN = 0.55     # the corners of their tops
PAD_X = -0.2            # the carb pad's middle
PAD_RISE = 2.1          # its underside over the ports
PAD = (2.95, 2.65, 0.4)     # half long, half wide, thick
PLENUM = (2.7, 2.4)         # the plenum under it, half long and wide
PLENUM_DEEP = 1.0           # its dark floor, under the pad
INTAKE_PORT = (0.55, 1.0, 0.3)  # half long, half high, corner: the port in the head's face
CLEANER = (7.25, 2.6)       # the air cleaner's radius, its element's height

# The aluminum intakes: the pads' underside over the ports and their places; the plenum's
# foot and head (half long, half wide) and its foot's height over the ports; the runners: the
# section at the port and at the plenum (across, deep), the climb out of the port, where each
# meets the plenum (x from its middle as a share of the port's, |y|, z over the ports).
ALUMINUM = {
    "single": {"pads": [-0.2], "rise": 5.4, "foot": (2.2, 1.7), "head": (2.75, 2.45), "foot_z": 1.4,
               "port": (1.45, 2.0), "mouth": (1.25, 1.9), "climb": 58, "at": (0.31, 1.3, 3.1)},
    "dualquad": {"pads": [-4.4, 4.0], "rise": 3.3, "foot": (6.7, 1.7), "head": (6.9, 2.2), "foot_z": 0.5,
                 "port": (1.45, 2.0), "mouth": (1.6, 1.5), "climb": 50, "at": (0.92, 1.4, 1.75)},
}

# The Six Pack, Chrysler's cast-iron intake for three two-barrels (2946276), after the photos
# of one: the pads' places and height from four of them solved together for their cameras, the
# outlines from the one above at 79.5 pixels to the inch. The pads' face over the ports; each pad: the middle of its bolts along
# the crank, its sides fore and aft of that; the bolts and bores from the middle.
SIX_RISE = 3.95
SIX_PADS = [(-5.88, -1.1, 1.55), (-0.3, -1.57, 1.57), (4.62, -1.1, 1.6)]
SIX_BOLT = (1.81, 2.58)
SIX_BORE = (0.19, 0.95, 0.89)       # aft, |y|, radius
# The arms over the ports, (x along the bank from, to): on each bank one of each pair stands
# as high as the pads, the other runs in under them.
SIX_HIGH = {1: [(-6.2, -4.55), (4.6, 6.3)], -1: [(-4.95, -3.3), (3.45, 5.05)]}
SIX_LOW = {1: [(-4.75, -3.0), (3.2, 4.8)], -1: [(-6.35, -4.75), (4.85, 6.5)]}
# The flange: its outline on the head's face (x along the bank, up the face).
SIX_FLANGE = [(-8.92, 0.27), (8.92, 0.27), (8.92, 0.6), (6.7, 2.6), (3.5, 2.6), (2.7, 2.15), (-2.7, 2.15),
              (-3.5, 2.6), (-6.7, 2.6), (-8.92, 0.6)]
# The two pockets down between the pads, and the floor between them under the pads' face.
SIX_POCKETS = [[(-3.35, -2.15), (-2.1, -2.15), (-2.1, -0.75)], [(1.25, -2.15), (2.25, -2.15), (2.25, -0.2), (1.25, -0.2)]]
SIX_FLOOR = 0.8
# The choke's well on the right, over the heat crossover: its outline from above.
SIX_WELL = [(-1.75, 2.0), (2.0, 2.0), (2.0, 3.6), (0.95, 4.75), (-0.65, 4.75), (-1.75, 3.6)]

# The distributor leans to the right, square to the right bank's crown: the top of its boss
# (x, y, z on the 440's deck), its way up.
DIST = (-10.72, 1.66, 10.6)
DIST_AXIS = (0.0, S45, S45)
DIST_BOSS = (0.65, 2.6)         # radius, long
DIST_VACUUM = (0.0, -S45, S45)
CLAMP_WAY = (0.15, -S45, S45)
CLAMP_REACH = 1.35
COIL = (-9.62, -3.2)            # on the valley pan's front, on the left: on the 440, in with the
                                # heads on the 383

# The stock exhaust, the 1970-71 high-performance manifolds: traced from the photo of the pair
# (reference/parts/mopar-big-block/3018744108.jpg), which looks straight at the port faces, so
# all of it is in the exhaust face's own frame from the ports' line: (x along the bank, v up
# the face), and out from the face. Each is a deep casting that arches up over its ports beside
# the valve cover, its outlet between the back two ports on the right and behind the last on the
# left. The outline goes round its body; a third number rounds the edge there that much more.
MANIFOLD_OUTLINE = {
    1: [(9.37, -0.78), (9.6, -0.08), (9.51, 0.98), (9.17, 1.99), (8.64, 2.67), (7.91, 2.98),
        (7.04, 3.02), (6.31, 2.77), (5.65, 2.21), (5.18, 1.76), (4.81, 1.77), (4.51, 2.17),
        (4.05, 2.78), (3.32, 3.47), (2.25, 4.16), (1.05, 4.59), (-0.55, 4.85), (-2.28, 4.92),
        (-3.74, 4.77), (-5.21, 4.3), (-6.8, 3.85), (-8.0, 3.48), (-8.8, 2.97), (-9.4, 2.18),
        (-9.67, 1.19), (-9.63, 0.12), (-9.35, -0.78), (-7.5, -0.78),
        (-7.34, 0.3, 1.2), (-6.6, 0.95, 1.5), (-5.34, 1.55, 1.5), (-4.01, 1.98, 1.5), (-3.01, 2.29, 1.3),
        (-2.57, 2.01), (-2.7, 0.75), (-2.68, -0.31), (-2.34, -0.78), (-0.28, -0.78), (1.85, -0.78),
        (2.52, -0.57), (3.2, -0.45), (3.4, -1.1), (3.45, -2.3), (6.25, -2.3), (6.35, -1.1),
        (6.55, -0.45), (6.91, -0.75), (7.71, -0.78)],
    -1: [(-9.06, -0.8), (-9.49, -0.29), (-9.52, 0.58), (-9.32, 1.52), (-8.94, 2.25), (-8.55, 2.61),
        (-7.9, 2.83), (-6.88, 3.41), (-5.58, 3.99), (-3.99, 4.35), (-1.96, 4.61), (0.07, 4.68),
        (2.39, 4.57), (4.42, 4.38), (6.45, 3.99, 1.8), (8.48, 3.41, 1.8), (9.93, 2.83, 1.8),
        (11.09, 2.17, 1.8), (11.84, 1.52), (12.13, 0.72), (12.22, -0.58), (12.29, -1.88),
        (10.8, -2.03), (8.55, -1.96), (7.75, -0.78), (7.43, -0.29), (7.25, 0.65), (6.45, 1.23),
        (5.58, 1.59), (4.71, 1.81), (3.99, 1.67), (3.33, 1.23), (2.97, 0.65), (2.75, -0.07),
        (2.46, -0.61), (1.88, -0.78), (0.07, -0.78), (-1.67, -0.78), (-2.25, -0.51), (-2.22, 0.14),
        (-1.81, 0.8), (-1.3, 1.3), (-0.91, 1.86), (-0.94, 2.36), (-1.81, 2.46), (-2.83, 2.46),
        (-3.99, 2.32), (-4.86, 2.03), (-5.87, 1.45), (-6.74, 0.8), (-7.32, 0.22), (-7.54, -0.43),
        (-7.9, -0.8)],
}
# The body's faces from back to front: how far out, how far inside the outline.
MANIFOLD_DEPTH = [(1.2, 0.3), (1.35, 0.1), (1.6, 0.0), (2.15, 0.0), (2.5, 0.08), (2.78, 0.25), (2.94, 0.43), (3.0, 0.6)]
# The outlet's neck, out of the body: middles (x, v, out) and its size across and through.
MANIFOLD_NECK = {
    1: [(4.9, -0.5, 1.75, 2.6, 1.7), (4.85, -1.6, 2.25, 2.85, 2.0), (4.72, -2.8, 2.7, 2.85, 2.3),
        (4.65, -3.75, 2.95, 2.9, 2.5)],
    -1: [(10.1, -0.3, 1.75, 3.0, 1.7), (10.4, -1.4, 2.5, 3.3, 2.0), (10.7, -2.3, 3.6, 3.15, 2.2),
         (10.85, -3.05, 4.45, 2.9, 2.5)],
}
# The ports' stubs from the flanges into the body: (x from, to), v from, to.
MANIFOLD_STUBS = [(-9.45, -7.6), (-2.1, 2.1), (7.6, 9.45)]
MANIFOLD_STUB_V = (-0.75, 0.75)
# The thin webs between the limbs: outline (x, v), out from, to.
MANIFOLD_WEBS = {
    1: [([(6.2, 2.8), (3.5, 3.35), (3.7, 1.3), (5.6, 1.2)], 1.4, 1.75),
        ([(-2.1, 2.5), (-4.1, 1.95), (-3.35, 1.5), (-3.15, 0.35), (-2.1, 0.35)], 0.3, 1.5)],
    -1: [],
}
# What stands on the front: (x, v, radius, out to) the casting's pads and pegs; the left one's
# two drilled lugs on the arch's lower edge; its ribs over the middle ports, as the neck's.
MANIFOLD_PADS = {
    1: [(8.97, 0.53, 0.4, 3.2), (-9.2, 0.45, 0.33, 3.2), (6.38, 1.7, 0.38, 3.06), (-5.98, 3.1, 0.33, 3.06),
        (-8.3, 2.7, 0.35, 3.06)],
    -1: [(-8.95, -0.1, 0.36, 3.2), (4.03, 3.12, 0.5, 3.06), (8.7, -0.3, 0.4, 3.06)],
}
MANIFOLD_LUGS = [(-4.28, 2.15), (5.19, 1.95)]
MANIFOLD_RIBS = {
    1: [[(-0.3, -0.35, 2.55, 0.6, 0.6), (-0.3, 0.2, 2.85, 0.7, 0.6), (-0.3, 1.5, 2.6, 0.5, 0.6)]],
    -1: [[(-1.1, -0.15, 2.15, 1.7, 1.0), (-0.75, 0.5, 2.58, 1.9, 1.0), (0.0, 1.7, 2.58, 1.9, 1.0),
          (0.6, 2.8, 2.2, 1.6, 1.0)],
         [(0.95, -0.15, 2.15, 1.7, 1.0), (1.3, 0.5, 2.58, 1.9, 1.0), (2.05, 1.7, 2.58, 1.9, 1.0),
          (2.65, 2.8, 2.2, 1.6, 1.0)]],
}
MANIFOLD_FLANGE_T = 0.45
# The bolts that go through a long boss on the casting instead of a flange's ear (|x| as they
# are along each bank), how far out the boss stands.
MANIFOLD_BOSSES = {1: [2.75, 6.7], -1: [10.0]}
MANIFOLD_BOSS_OUT = 3.15
MANIFOLD_OUTLET_T = {1: 1.1, -1: 0.45}      # the outlet's flange; the right one is the heat valve's body
MANIFOLD_BORE = 1.05

# Headers: the collectors' front ends (x along the bank, |y|, z) and axis.
COLLECTOR = {"long": ((10.4, 11.9, -5.8), (0.75, 0.0, -0.66)),
             "shorty": ((4.4, 12.6, -1.4), (0.8, 0.0, -0.6))}
PRIMARY_D = 1.625
PRIMARY_OUT = (1.0, 1.8)
PRIMARY_MID_Z = 3.2
PRIMARY_LEAN = (-0.3, 0.0, 0.0, 0.3)

# Front, from the front face drawing: the timing cover's bolts (|y|, z), the water pump
# housing's; each part's faces along the crank.
TIMING_BOLTS = [(3.25, -2.31), (3.9, 1.62), (4.18, 5.62), (2.24, 8.73)]
TIMING_FACE = -12.05
COVER_SEAL_X = -12.3
HOUSING_BOLTS = [(5.08, 6.64), (5.08, 8.38), (3.44, 9.82)]
HOUSING_FLANGE = -12.0
HOUSING_FACE = -13.2
HOUSING_ARMS = [((3.9, 7.9), 0.95), ((0.0, 7.1), 2.75), ((-3.9, 7.9), 0.95)]
PUMP = (0.0, 7.1)
PUMP_BODY_R = 2.45
PUMP_FACE = -14.0
THERMOSTAT = (-12.6, 0.0, 10.55)    # its seat on top of the housing
BALANCER = (-12.6, -14.6)       # back and front
BALANCER_R = 3.6
BELT_BACK = -14.75
CRANK_PULLEY_R = 3.45
PUMP_PULLEY_R = 3.45
FAN_X = -19.0
FAN_R = 9.0
ALTERNATOR = (9.5, 7.0)
ALT_PULLEY_R = 1.45
FUEL_PUMP = (-10.1, 8.5, 1.5)       # the diaphragm's rim's middle

# Bottom: the flywheel (front face, thickness, radius), the starter's axis (y, z) on the
# left, the oil pan (make_bbc.py's way: the flange, a tray under it, the sump lofted through
# its sections (x, half width, bottom, corner)), the drain, the oil pump and filter.
FLYWHEEL = (12.25, 0.9, 7.2)
STARTER = (-7.6, -1.7)
PAN_FLANGE = (-12.0, 11.2)
PAN_FLANGE_Y = 5.35
PAN_TRAY = (-11.8, 11.0, 4.85, -3.9)
PAN_SECTIONS = [(-11.6, 4.0, -4.6, 0.5), (-11.0, 4.2, -5.0, 0.6), (-6.6, 4.3, -5.2, 0.6),
                (-3.6, 4.6, -8.9, 0.8), (4.6, 4.6, -8.9, 0.8), (6.8, 4.4, -5.6, 0.7), (10.6, 4.3, -5.1, 0.6),
                (11.0, 4.1, -4.6, 0.5)]
PAN_DRAIN = (3.2, -8.9)
OIL_PUMP = (-9.2, -6.9, -0.3)
OIL_FILTER_DIR = (-0.75, -0.3, -0.59)

TAN = {"name": "tan cap", "pbrMetallicRoughness": {
    "baseColorFactor": [0.42, 0.27, 0.09, 1], "metallicFactor": 0.0, "roughnessFactor": 0.5}}
GLOSS_BLACK = {"name": "gloss black", "pbrMetallicRoughness": {
    "baseColorFactor": [0.012, 0.012, 0.013, 1], "metallicFactor": 0.0, "roughnessFactor": 0.3}}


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


def head_dir(s, a, h):
    u, _, inn = bank(s)
    return a * inn + h * u


def bank_x(s, x):
    return x + BORE_MID + s * BANK_SHIFT


def deck_inner(s):
    return on_head(s, DECK_OUT + DECK_IN, 0.0)


def rail_z():
    """The valley's end rails' top, the decks' inner corners."""
    return float(deck_inner(1)[1])


def valley_z():
    return rail_z() - VALLEY_DROP


def valley_y():
    """|y| of the valley floor's edges: its walls run down square to the decks."""
    return float(deck_inner(1)[0]) - VALLEY_DROP + 0.6


def exhaust_face(s):
    """Bank s's exhaust face: its foot (y, z), the way up it, and its outward normal."""
    f0, f1 = (on_head(s, *p) for p in EXHAUST_FACE)
    up = unit(f1 - f0)
    n = np.array([up[1], -up[0]])
    if n[0] * s < 0:
        n = -n
    return f0, up, n


def port_center(s):
    return on_head(s, *lerp(*EXHAUST_FACE, PORT_T))


def port_xs(s):
    return [bank_x(s, x) for x in EXHAUST_X]


class Wedge(SBC):
    pass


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


def block_outline():
    """The block's outline across the engine (y, z), counterclockwise."""
    right = SKIRT + [tuple(deck_edge(1)), tuple(deck_inner(1)), (valley_y(), valley_z())]
    left = [(-y, z) for y, z in reversed(right)]
    return ccw(right + left)


def block(d):
    sk = d.sketch("YZ", "Block", offset=BLOCK_FRONT)
    d.poly(block_outline())
    d.finish()
    d.extrude(sk, "engine_block", BLOCK_BACK - BLOCK_FRONT)

    # The valley's ends: filled to a shelf outside the rails, the rails up to the decks'
    # inner corners.
    iy, iz = deck_inner(1)
    vy, vz = valley_y(), valley_z()
    at = lambda z: vy + (iy - vy) * (z - vz) / (iz - vz)
    (f0, f1), (b0, b1) = END_RAILS
    for k, (x0, x1, top) in enumerate(((BLOCK_FRONT, f0, iz - SHELF_DROP), (f0, f1, iz),
                                       (b0, b1, iz), (b1, BLOCK_BACK, iz - SHELF_DROP))):
        sk = d.sketch("YZ", f"Valley end {k}", offset=x0)
        right = [(vy, vz - 0.2), (vy, vz), (at(top), top)]
        d.poly(ccw(right + [(-y, z) for y, z in reversed(right)]))
        d.finish()
        d.extrude(sk, f"engine_block_end_{k}", x1 - x0)

    # The bellhousing flange across the back, bolt bosses round it on its front.
    pts = BELL_FLANGE + [(-y, z) for y, z in reversed(BELL_FLANGE)]
    sk = d.sketch("YZ", "Bell flange", offset=BLOCK_BACK - 0.5)
    d.poly(ccw(pts))
    d.finish()
    d.extrude(sk, "engine_block_bell_flange", 0.5)
    sk = d.sketch("YZ", "Bell bosses", offset=BLOCK_BACK - 0.5)
    for y, z in BELL_BOSSES:
        for side in (1, -1):
            d.circle((side * y, z), 0.45)
    d.finish()
    d.extrude(sk, "engine_block_bell_bosses", 0.4, "negative")

    t0, t1, out, lt, lr = LUG
    for s in (1, -1):
        # Freeze plugs set in raised rings in the outer wall.
        c, _, n = outer_wall(s, FREEZE_PLUG_DOWN)
        sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), f"Freeze plug rings {s}")
        for x in FREEZE_PLUG_X:
            d.circle(to2d(p3(bank_x(s, x), c)), 0.95)
            d.circle(to2d(p3(bank_x(s, x), c)), 0.74)
        d.finish()
        d.extrude(sk, f"engine_block_plug_rings_{s}", 0.12)
        sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), f"Freeze plugs {s}")
        for x in FREEZE_PLUG_X:
            d.circle(to2d(p3(bank_x(s, x), c)), 0.73)
        d.finish()
        d.extrude(sk, f"freeze_plug_{s}", 0.05)

        # The mount lugs under the deck's edge, a hole along the block through each.
        w0, along, n = outer_wall(s, t0)
        w1 = outer_wall(s, t1)[0]
        pts = [w0 - 0.1 * n, w0 + out * n, w0 + out * n + 0.75 * (t1 - t0) * along, w1 + 0.3 * out * n, w1 - 0.1 * n]
        hole = w0 + 0.68 * out * n + 0.42 * (t1 - t0) * along
        for k, x in enumerate(LUG_X):
            sk = d.sketch("YZ", f"Mount lug {s} {k}", offset=bank_x(s, x) - lt / 2)
            d.poly(ccw([tuple(map(float, q)) for q in pts]))
            d.circle(tuple(map(float, hole)), lr)
            d.finish()
            d.extrude(sk, f"engine_block_lug_{s} ({10 + k})", lt)


# The insides.

def throw_angle(s, i):
    return THROWS[i] - s * 45


def bore_cut(stroke, rod):
    return max(em.piston_depth(throw_angle(s, i), stroke, rod) for s in (1, -1) for i in range(4)) + 1.0


def deck(d, bore, stroke, rod):
    """The bores cut down each bank, and the machined deck plate round them with its holes."""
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
        c1 = to2d(p3(bank_x(s, HEAD_HALF), on_head(s, DECK_OUT + DECK_IN, 0.0)))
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

def head_outline(s, outline=HEAD):
    return [tuple(on_head(s, a, h)) for a, h in outline]


def plug_exits(s):
    """Where each of bank s's plugs leaves the exhaust face (3D), and its way out."""
    dirn = unit([PLUG_DIR[0], s * PLUG_DIR[1], PLUG_DIR[2]])
    return [p3(bank_x(s, x), on_head(s, *PLUG)) for x in BORE_X], dirn


def heads(d):
    bevel = HEAD_END_BEVEL
    for s in (1, -1):
        x0, x1 = bank_x(s, -HEAD_HALF), bank_x(s, HEAD_HALF)
        sk = d.sketch("YZ", f"Head {s}", offset=x0 + bevel)
        d.poly(ccw(head_outline(s)))
        d.finish()
        d.extrude(sk, f"cylinder_head_{s}", x1 - x0 - 2 * bevel)
        # Each end lofted from a smaller outline at the face out to the full one.
        small = shrunk(head_outline(s), bevel * 0.5)
        for k, (xf, xb) in enumerate(((x0, x0 + bevel), (x1, x1 - bevel))):
            sks = []
            for x, outline in ((xf, small), (xb, head_outline(s))):
                sk = d.sketch("YZ", f"Head {s} end {k} at {x:.3f}", offset=x)
                d.poly(ccw(outline))
                d.finish()
                sks.append(sk)
            d.loft(f"cylinder_head_{s} ({10 + 10 * k})", sks)
        # The accessory pads on the ends, two bolt holes in each.
        (a0, h0), (a1, h1), out = END_PAD
        for k, x in enumerate((x0 - out, x1 - 0.05)):
            sk = d.sketch("YZ", f"Head {s} end pad {k}", offset=x)
            d.poly(ccw([tuple(on_head(s, *q)) for q in ((a0, h0), (a1, h0), (a1, h1), (a0 + 0.5, h1))]))
            for a in (a0 + 0.75, a1 - 0.6):
                d.circle(tuple(on_head(s, a, (h0 + h1) / 2 - 0.1)), 0.2)
            d.finish()
            d.extrude(sk, f"cylinder_head_{s} ({30 + 10 * k})", out + 0.05)

        # The machined band the exhaust ports are in, the dark openings and the studs' nuts.
        f0, up, n = exhaust_face(s)
        pc = port_center(s)
        half, out = PORT_BAND
        sk, to2d = d.plane(p3(0.0, pc), (1, 0, 0), v3(n), f"Port band {s}")
        a, b = to2d(p3(x0 + 0.05, pc)), to2d(p3(x1 - 0.05, pc))
        d.rounded((a[0], a[1] - half), (b[0], b[1] + half), 0.2)
        d.finish()
        d.extrude(sk, f"cylinder_head_{s}_band", out + 0.1, start_offset=inch(-0.1))
        w, h, r = PORT_OPENING
        face = pc + (out - 0.01) * n
        sk, to2d = d.plane(p3(0.0, face), (1, 0, 0), v3(n), f"Port openings {s}")
        for x in port_xs(s):
            c = to2d(p3(x, face))
            d.rounded((c[0] - w / 2, c[1] - h / 2), (c[0] + w / 2, c[1] + h / 2), r)
        d.finish()
        d.extrude(sk, f"cylinder_head_{s}_exhaust_ports", 0.02)
        face = pc + out * n
        sk, to2d = d.plane(p3(0.0, face), (1, 0, 0), v3(n), f"Port bolts {s}")
        for x in PORT_BOLT_X:
            d.hexagon(to2d(p3(bank_x(s, x), face)), 0.5)
        d.finish()
        d.extrude(sk, f"exhaust_port_bolts_{s}", 0.3)

        # The head bolts along the ledge, each on its washer.
        u = bank(s)[0]
        a, h, wt, ht = HEAD_BOLT
        sk, to2d = d.plane(p3(0.0, on_head(s, a, h)), (1, 0, 0), v3(u), f"Head bolt washers {s}")
        for x in HEAD_BOLT_X:
            d.circle(to2d(p3(bank_x(s, x), on_head(s, a, h))), 0.44)
        d.finish()
        d.extrude(sk, f"head_bolt_washers_{s}", wt)
        sk, to2d = d.plane(p3(0.0, on_head(s, a, h + wt)), (1, 0, 0), v3(u), f"Head bolts {s}")
        for x in HEAD_BOLT_X:
            d.hexagon(to2d(p3(bank_x(s, x), on_head(s, a, h + wt))), 0.65)
        d.finish()
        d.extrude(sk, f"head_bolts_{s}", ht)

        # Spark plugs out between them: the seat's boss, the hex, the insulator, the terminal.
        exits, dirn = plug_exits(s)
        for k, exit_ in enumerate(exits):
            d.cylinder(f"cylinder_head_{s}_plug_seats ({10 + k})", exit_ - 0.5 * dirn, dirn, 1.15, 0.6)
            sk, to2d = d.plane(exit_, (1, 0, 0), dirn, f"Spark plug hex {s} {k}")
            d.hexagon(to2d(exit_), 0.81)
            d.finish()
            d.extrude(sk, f"spark_plug_base_{s}_{k}", 0.45, start_offset=inch(0.05))
            d.cylinder(f"spark_plug_{s}_{k}", exit_ + 0.45 * dirn, dirn, 0.5, 1.0)
            d.cylinder(f"spark_plug_tip_{s}_{k}", exit_ + 1.45 * dirn, dirn, 0.25, 0.32)


# Valve covers.

def rail_frame(s):
    """Bank s's valve cover rail: its outer edge (y, z), across it toward the valley, and
    up off it, as (y, z)."""
    r0, r1 = (np.array(p, float) for p in RAIL)
    across = unit(r1 - r0)
    upa = np.array([-across[1], across[0]])
    return on_head(s, *r0), head_dir(s, *across), head_dir(s, *upa)


def rail_point(s, c, lift):
    o, across, up = rail_frame(s)
    return o + c * across + lift * up


def cover_section(s, sec, flange_t, scale=(1.0, 1.0)):
    """A cover's section across (y, z) on top of the flange, scaled toward the middle of
    its foot (across, up) for the ends."""
    kc, kl = scale
    return [tuple(rail_point(s, COVER_MID + (c - COVER_MID) * kc, flange_t + lift * kl)) for c, lift in sec]


def cover_shell(d, s, flange_t, full, waist=None):
    """A cover on bank s: the flange, the body (the full section all along, or cut back to
    the waist's along the middle), its rounded ends, the bolts."""
    c0, c1, half, corner, _ = COVER_FLANGE
    o, across, up = rail_frame(s)
    origin = p3(bank_x(s, 0.0), o)
    sk, to2d = d.plane(origin, (1, 0, 0), v3(up), f"Cover flange {s}")
    d.rounded(to2d(origin + np.array([-half, 0, 0]) + c0 * v3(across)),
              to2d(origin + np.array([half, 0, 0]) + c1 * v3(across)), corner)
    d.finish()
    d.extrude(sk, f"valve_cover_{s}", flange_t)

    nm, count = f"valve_cover_body_{s}", [0]

    def named():
        count[0] += 1
        return nm if count[0] == 1 else f"{nm} ({10 * count[0]})"

    def straight(sec, xa, xb):
        sk = d.sketch("YZ", f"Cover {s} straight {count[0]}", offset=bank_x(s, xa))
        d.poly(ccw(cover_section(s, sec, flange_t)))
        d.finish()
        d.extrude(sk, named(), xb - xa)

    def lofted(sections):
        sks = []
        for j, (x, sec, scale) in enumerate(sections):
            sk = d.sketch("YZ", f"Cover {s} loft {count[0]} {j}", offset=bank_x(s, x))
            d.poly(ccw(cover_section(s, sec, flange_t, scale)))
            d.finish()
            sks.append(sk)
        d.loft(named(), sks)

    end = COVER_HALF - COVER_END
    if waist is None:
        straight(full, -end, end)
    else:
        a, b = COVER_STEP
        # The waist's section all along, so the outer side is one piece, and on its inner
        # side a lobe at each end: what the full section has over the waist's, down into it.
        straight(waist, -end, end)
        n = next(k for k, (p, q) in enumerate(zip(full[1:], waist[1:])) if p == q) + 2
        sunk = [(c - 0.12, lift - 0.12) for c, lift in reversed(waist[1:n - 1])]
        lobe = [(c, max(lift, 0.05)) for c, lift in full[:n]] + sunk
        start = [(c - 0.1, max(lift - 0.1, 0.03)) for c, lift in waist[:n]] + [(c - 0.1, lift - 0.1) for c, lift in sunk]
        for way in (-1, 1):
            lofted([(way * a, start, (1, 1)), (way * b, lobe, (1, 1))])
            straight(lobe, min(way * b, way * end), max(way * b, way * end))
    for way in (-1, 1):
        lofted([(way * (end + along * COVER_END), full, (kc, kl)) for along, kc, kl in COVER_END_SECTIONS])

    top = origin + flange_t * v3(up)
    sk, to2d = d.plane(top, (1, 0, 0), v3(up), f"Cover bolts {s}")
    for x, c in COVER_BOLTS:
        d.hexagon(to2d(top + np.array([x, 0, 0]) + c * v3(across)), 0.44)
    d.finish()
    d.extrude(sk, f"valve_bolt_{s}", 0.25)


def cover_top(s, x, c, flange_t, lift):
    """A point on bank s's cover's flat top at x along the bank and c across, and the way up
    off it, both in 3D."""
    return p3(bank_x(s, x), rail_point(s, c, flange_t + lift)), v3(rail_frame(s)[2])


def cover_fittings(d, flange_t, lift):
    """The twist cap and the PCV valve on the right cover, the breather's nipple on the left."""
    p, n = cover_top(1, *FILLER, flange_t, lift)
    d.cylinder("valve_cover_filler_neck", p - 0.1 * n, n, 1.7, 0.3)
    d.cylinder("oil_filler_cap", p + 0.15 * n, n, 2.1, 0.22)
    d.cylinder("oil_filler_cap_middle", p + 0.3 * n, n, 1.35, 0.2)
    sk, to2d = d.plane(p + 0.18 * n, (1, 0, 0), n, "Filler cap ears")
    o = to2d(p + 0.18 * n)
    d.c += outline_commands(*hull_outline([((o[0] - 1.15, o[1]), 0.28), ((o[0] + 1.15, o[1]), 0.28)]))
    d.finish()
    d.extrude(sk, "oil_filler_cap_ears", 0.15)
    p, n = cover_top(1, *PCV, flange_t, lift)
    d.cylinder("valve_cover_grommet", p - 0.05 * n, n, 1.25, 0.2)
    d.cylinder("valve_cover_breather", p + 0.1 * n, n, 0.7, 0.9)
    d.cylinder("valve_cover_breather_nipple", p + 0.95 * n, n, 0.42, 0.6)
    p, n = cover_top(-1, *NIPPLE, flange_t, lift)
    d.cylinder("valve_cover_vent", p - 0.1 * n, n, 1.0, 0.95)
    d.cylinder("valve_cover_vent_nipple", p + 0.55 * n, unit([-0.8, -0.6, 0.0]), 0.5, 1.1)


def valve_covers(d):
    for s in (1, -1):
        cover_shell(d, s, COVER_FLANGE[4], COVER_FULL, COVER_WAIST)
    cover_fittings(d, COVER_FLANGE[4], 2.75)


def finned_covers(d):
    """Cast aluminum covers: the thicker flange, a flat top with a black panel and the fins
    standing on it, stopping round the cap and the valve."""
    c0, c1, half = FIN_PANEL
    for s in (1, -1):
        cover_shell(d, s, FIN_FLANGE_T, FIN_SECTION)
        p, n = cover_top(s, 0.0, 0.0, FIN_FLANGE_T, 2.8)
        across = v3(rail_frame(s)[1])
        sk, to2d = d.plane(p, (1, 0, 0), n, f"Cover panel {s}")
        d.rounded(to2d(p + np.array([-half, 0, 0]) + c0 * across), to2d(p + np.array([half, 0, 0]) + c1 * across), 0.2)
        d.finish()
        d.extrude(sk, f"valve_cover_panel_{s}", 0.015)
        gaps = [(FILLER, 1.25), (PCV, 0.85)] if s == 1 else [(NIPPLE, 0.75)]
        sk, to2d = d.plane(p, (1, 0, 0), n, f"Cover fins {s}")
        for k in range(FINS):
            c = c0 + FIN_W / 2 + (c1 - c0 - FIN_W) * k / (FINS - 1)
            runs = [(-half, half)]
            for (gx, gc), r in gaps:
                if abs(c - gc) < r:
                    w = math.sqrt(r * r - (c - gc) ** 2)
                    runs = [q for a, b in runs for q in ((a, min(b, gx - w)), (max(a, gx + w), b)) if q[1] - q[0] > 0.2]
            for a, b in runs:
                q0 = to2d(p + np.array([a, 0, 0]) + (c - FIN_W / 2) * across)
                q1 = to2d(p + np.array([b, 0, 0]) + (c + FIN_W / 2) * across)
                d.c.append(cmd("sketch.rectangle.two_point", p0=skp(min(q0[0], q1[0]), min(q0[1], q1[1])),
                               p1=skp(max(q0[0], q1[0]), max(q0[1], q1[1]))))
        d.finish()
        d.extrude(sk, f"valve_cover_fins_{s}", FIN_H)
    cover_fittings(d, FIN_FLANGE_T, 2.8)


# The intakes.

def intake_face(s):
    """Bank s's head's intake face: its foot on the deck (y, z), the way up it, and its
    normal toward the valley."""
    return on_head(s, INTAKE_FACE_A, 0.0), bank(s)[0], bank(s)[2]


def runner_port():
    p = on_head(1, INTAKE_FACE_A + INTAKE_FLANGE[2], INTAKE_PORT_H)
    return float(p[0]), float(p[1]), 45.0


def flange_face_y():
    """|y| of the flanges' inner faces at their foot."""
    return on_head(1, INTAKE_FACE_A + INTAKE_FLANGE[2], INTAKE_FLANGE[0])[0]


def intake_levels():
    """The intake's heights: the valley pan's underside and top, the runners' port height,
    the carb pad's underside."""
    z0 = rail_z()
    _, zp, _ = runner_port()
    return z0, z0 + PAN_T, zp, zp + PAD_RISE


def pan_outline():
    """The valley pan from above, between the heads' intake faces and over the end rails."""
    y = flange_face_y() + 0.3
    return END_RAILS[0][0] + 0.03, END_RAILS[1][1] - 0.03, y


def valley_pan(d):
    """The sheet steel pan over the valley, a rail bolted down across each end of it."""
    z0, z1, _, _ = intake_levels()
    x0, x1, y = pan_outline()
    sk = d.sketch("XY", "Valley pan", offset=z0)
    d.rounded((x0, -y), (x1, y), 0.15)
    d.finish()
    d.extrude(sk, "intake_manifold_pan", z1 - z0)
    ry = float(deck_inner(1)[0]) - 0.55
    for k, (a, b) in enumerate(END_RAILS):
        sk = d.sketch("XY", f"Pan rail {k}", offset=z1)
        d.rounded((a + 0.08, -ry), (b - 0.08, ry), 0.2)
        d.finish()
        d.extrude(sk, f"intake_manifold_pan_rail_{k}", PAN_RAIL_T)
        sk = d.sketch("XY", f"Pan bolts {k}", offset=z1 + PAN_RAIL_T)
        for y_ in PAN_RAIL_BOLTS:
            for side in (1, -1):
                d.hexagon(((a + b) / 2, side * y_), 0.44)
        d.finish()
        d.extrude(sk, f"intake_pan_bolts_{k}", 0.25)


def intake_flanges(d, heat=True, outline=None):
    """On each head a flange for each pair of ports, its bolts at its ends; the heat
    crossover's flange between them. Or with an outline (x, up the face) one flange of that
    shape along the head."""
    nm = "intake_manifold"
    t0, t1, thick = INTAKE_FLANGE
    p0, p1 = INTAKE_PAIR
    for s in (1, -1):
        f0, up, n = intake_face(s)
        sk, to2d = d.plane(p3(0.0, f0), (1, 0, 0), v3(n), f"Intake flanges {s}")
        for way in () if outline else (-1, 1):
            d.rounded(to2d(p3(bank_x(s, way * p0), f0 + t0 * up)), to2d(p3(bank_x(s, way * p1), f0 + t1 * up)), 0.35)
        if outline:
            d.poly([to2d(p3(bank_x(s, x), f0 + t * up)) for x, t in outline])
        elif heat:
            half, top, _ = HEAT
            d.rounded(to2d(p3(bank_x(s, -half), f0 + t0 * up)), to2d(p3(bank_x(s, half), f0 + top * up)), 0.3)
        d.finish()
        d.extrude(sk, f"{nm}_flange_{s}", thick)
        bolt = f0 + INTAKE_BOLT_T * up + thick * n
        sk, to2d = d.plane(p3(0.0, bolt), (1, 0, 0), v3(n), f"Intake bolt bosses {s}")
        for x in INTAKE_BOLT_X:
            d.circle(to2d(p3(bank_x(s, x), bolt)), 0.42)
        d.finish()
        d.extrude(sk, f"{nm}_bolt_bosses_{s}", 0.15, start_offset=inch(-0.05))
        sk, to2d = d.plane(p3(0.0, bolt), (1, 0, 0), v3(n), f"Intake bolts {s}")
        for x in INTAKE_BOLT_X:
            d.hexagon(to2d(p3(bank_x(s, x), bolt)), 0.56)
        d.finish()
        d.extrude(sk, f"intake_bolts_{s}", 0.32, start_offset=inch(0.1))


def carb_pad(d, j, cx, pad_z, walls):
    """A square-flange four-barrel pad at cx: the plenum's walls under it round the barrels'
    bores down to a dark floor, the pad with its bores and stud holes."""
    nm = "intake_manifold"
    hx, hy, thick = PAD
    bores = [b for b in FOUR_BARREL_BORES if b[2] > 0.4]
    wx, wy = walls
    sk = d.sketch("XY", f"Plenum walls {j}", offset=pad_z - PLENUM_DEEP)
    d.rounded((cx - wx, -wy), (cx + wx, wy), 0.6)
    for x, y, r in bores:
        d.circle((cx + x, y), r)
    d.finish()
    d.extrude(sk, f"{nm}_plenum_walls ({10 + j})", PLENUM_DEEP)
    sk = d.sketch("XY", f"Plenum floor {j}", offset=pad_z - PLENUM_DEEP)
    for x, y, r in bores:
        d.circle((cx + x, y), r - 0.01)
    d.finish()
    d.extrude(sk, f"{nm}_plenum_floor ({10 + j})", 0.02)
    sk = d.sketch("XY", f"Carb pad {j}", offset=pad_z)
    d.rounded((cx - hx, -hy), (cx + hx, hy), 0.55)
    for x, y, r in FOUR_BARREL_BORES:
        d.circle((cx + x, y), r)
    d.finish()
    d.extrude(sk, f"{nm}_pad ({10 + j})", thick)


def cast_runner(d, name, s, k):
    """An arm of the iron intake from bank s's port k: upright sections across its path from
    above, straight in from the flange and curving along to the plenum, each from the pan (or
    the flange's leaning face) up to a crown, so no underside shows."""
    w0, w1, end_x, end_y, t0, t1 = INTAKE_RUNNERS[k]
    yp, zp, _ = runner_port()
    x = bank_x(s, INTAKE_X[k])
    floor = intake_levels()[1] - 0.05
    p0, p2 = np.array([x, s * (yp + 0.75)]), np.array([PAD_X + end_x, s * end_y])
    # The end cylinders' arms arrive straight across, so the two banks' meet in one arch.
    share, reach = (0.9, 0.45) if end_y < 1.0 else (0.25, 0.4)
    p1 = np.array([x + share * (p2[0] - x), s * (reach * yp + (1 - reach) * end_y)])
    sks = []
    for j, t in enumerate((0.0, 0.14, 0.32, 0.55, 0.78, 1.0)):
        c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * p2
        way = unit((1 - t) * (p1 - p0) + t * (p2 - p1))
        w = w0 + (w1 - w0) * t
        top = zp + t0 + (t1 - t0) * math.sin(math.pi / 2 * min(1.0, 1.3 * t))
        # Out at the flange its foot stands on the head's face, which leans at 45 degrees.
        foot = max(floor, zp + (abs(c[1]) - yp) - 0.4) if t == 0.0 else floor
        across = np.array([way[1], -way[0], 0.0])
        sk, _ = d.plane((c[0], c[1], 0.0), across, (way[0], way[1], 0.0), f"{name} section {j}")
        # The plane's second direction is up or down as its bank has it.
        up = float(np.cross([way[0], way[1], 0.0], across)[2])
        r = min(RUNNER_CROWN, 0.6 * (top - foot))
        pts = [(w / 2, foot)] + [(w / 2 - r + r * math.cos(a), top - r + r * math.sin(a)) for a in
                                 np.linspace(0, math.pi / 2, 5)]
        pts += [(-a, z) for a, z in reversed(pts)]
        d.poly([(float(a), float(z) * up) for a, z in pts])
        d.finish()
        sks.append(sk)
    d.loft(name, sks)


def intake(d):
    """The cast-iron dual plane on the valley pan: the flanges and bolts, the arms sweeping
    in to the plenum, the heat crossover's pipes, the plenum and pad."""
    _, z1, zp, pad_z = intake_levels()
    nm = "intake_manifold"
    valley_pan(d)
    intake_flanges(d)
    for s in (1, -1):
        for k in range(4):
            cast_runner(d, f"{nm}_runner_{s}_{k}", s, k)
    px, py = PLENUM
    sk = d.sketch("XY", "Plenum", offset=z1 - 0.05)
    d.rounded((PAD_X - px, -py), (PAD_X + px, py), 0.8)
    d.finish()
    d.extrude(sk, f"{nm}_plenum", pad_z - PLENUM_DEEP - z1 + 0.05)
    for s in (1, -1):
        f0, up, n = intake_face(s)
        start = p3(bank_x(s, 0.0), f0 + 1.1 * up + (INTAKE_FLANGE[2] - 0.1) * n)
        end = np.array([bank_x(s, 0.0), s * (py - 0.3), start[2] + 0.35])
        d.cylinder(f"{nm}_heat_{s}", start, unit(end - start), HEAT[2], float(np.linalg.norm(end - start)))
    carb_pad(d, 0, PAD_X, pad_z, (px, py))


def rounded_section(w, h, r, n=4):
    """A rounded rectangle's points (across, up) round its middle, counterclockwise."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90),
                       (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def arched_runner(d, name, s, k, style, cx):
    """An aluminum intake's runner: a rounded section carried from bank s's port k up out
    of it at the style's climb, arching over and down the middle into the plenum round cx."""
    yp, zp, _ = runner_port()
    share, my, mz = style["at"]
    th = math.radians(style["climb"])
    p0 = np.array([bank_x(s, INTAKE_PORT_X[k]), s * (yp + RUNNER_BURY * S45), zp - RUNNER_BURY * S45])
    out = np.array([0.0, -s * math.cos(th), math.sin(th)])
    p3_ = np.array([cx + (bank_x(s, INTAKE_X[k]) - cx) * share, s * my, zp + mz])
    span = float(np.linalg.norm(p3_ - p0))
    into = unit([0.55 * (p3_ - p0)[0], -s * abs((p3_ - p0)[1]), 0.12 * span])
    p1, p2 = p0 + 0.45 * span * out, p3_ - 0.35 * span * into
    sks = []
    for j, t in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
        c = (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3_
        tan = unit((1 - t) ** 2 * (p1 - p0) + 2 * t * (1 - t) * (p2 - p1) + t * t * (p3_ - p2))
        w, h = lerp(style["port"], style["mouth"], t)
        across = unit(np.cross(tan, [0.0, 0.0, 1.0]))
        sk, _ = d.plane(c, across, tan, f"{name} section {j}")
        d.poly([(float(a), float(b)) for a, b in rounded_section(w, h, 0.38)])
        d.finish()
        sks.append(sk)
    d.loft(name, sks)


def aluminum_intake(d, kind):
    """An aluminum intake: single, the open single-plane; dualquad, two four-barrels in
    tandem on a long low plenum. The valley pan shows under either's runners."""
    style = ALUMINUM[kind]
    _, _, zp, _ = intake_levels()
    pad_z = zp + style["rise"]
    nm = "intake_manifold"
    valley_pan(d)
    intake_flanges(d, heat=False)
    cx = sum(style["pads"]) / len(style["pads"])
    for s in (1, -1):
        for k in range(4):
            arched_runner(d, f"{nm}_runner_{s}_{k}", s, k, style, cx)
    (fx, fy), (hx, hy) = style["foot"], style["head"]
    top = pad_z - PLENUM_DEEP
    sks = []
    for z, x, y in ((zp + style["foot_z"], fx, fy), (top, hx, hy)):
        sks.append(d.sketch("XY", f"Plenum at {z:.2f}", offset=z))
        d.rounded((cx - x, -y), (cx + x, y), 0.7)
        d.finish()
    d.loft(f"{nm}_plenum", sks)
    if kind == "dualquad":
        # The plenum's top between the two pads.
        a, b = style["pads"]
        sk = d.sketch("XY", "Plenum top", offset=top)
        d.rounded((a + 2.4, -1.9), (b - 2.4, 1.9), 0.1)
        d.finish()
        d.extrude(sk, f"{nm}_plenum (10)", PLENUM_DEEP - 0.1)
    for j, x in enumerate(style["pads"]):
        carb_pad(d, j, x, pad_z, (PLENUM[0], PLENUM[1]))


def cast_slab(d, name, axis, a, b, outline, r0=0.0, r1=0.0, cuts=1):
    """A cast body: an outline carried from a to b along the crank (axis "x", the outline in
    (y, z)) or upright ("z", in (x, y)), its edges rounded off by r0 at a and r1 at b, its
    corners cut. A corner (.., .., 0) stays where it is as the ends round."""
    normal, across = ((1, 0, 0), (0, 1, 0)) if axis == "x" else ((0, 0, 1), (1, 0, 0))
    turn = [(1 - math.cos(t), 1 - math.sin(t)) for t in np.radians([0, 25, 50, 90])]
    levels = [(a + r0 * u, r0 * v) for u, v in turn] if r0 else [(a, 0.0)]
    # Plain sections along the straight, or the loft swings in and out between its ends.
    levels += [(a + r0 + (b - r1 - a - r0) * t, 0.0) for t in (0.12, 0.5, 0.88)]
    levels += [(b - r1 * u, r1 * v) for u, v in reversed(turn)] if r1 else [(b, 0.0)]
    pts, sks = ccw_outline(outline), []
    for j, (at, t) in enumerate(levels):
        ring = [tuple(q) for q in inset(pts, t)]
        for _ in range(cuts):
            ring = [q[:2] for q in cut_corners(ring)]
        sk, _ = d.plane(at * np.array(normal, float), across, normal, f"{name} section {j}")
        d.poly([(float(u), float(v)) for u, v in ring])
        d.finish()
        sks.append(sk)
    d.loft(name, sks)


def six_pad_outline(cx, x0, x1):
    """A two-barrel pad from above: its body between x0 and x1 of cx, an ear round each bolt."""
    bx, by = SIX_BOLT
    ear = [(bx + 0.45 * math.cos(t), by + 0.45 * math.sin(t)) for t in np.radians([-50, -10, 30, 70, 110, 150])]
    out = []
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        side = x1 if sx > 0 else -x0
        quad = [(side, 0.8), (side, by - 1.05), (max(side, bx - 0.2), by - 0.65)] + ear
        quad += [(0.95, by - 0.22), (0.45, by - 0.3)]
        out += [(cx + sx * x, sy * y) for x, y in (quad if sx * sy > 0 else quad[::-1])]
    return out


def six_pack(d):
    """The Six Pack intake: one long flange on each head, the high and low arms, the body
    under the three pads with the pockets between them, the walls across its ends, the
    choke's well on the right, the throttle bracket and the vacuum fittings on the left."""
    _, z1, zp, _ = intake_levels()
    nm, top, floor = "intake_manifold", zp + SIX_RISE, z1 - 0.05
    thick = INTAKE_FLANGE[2]
    f0, up, n = intake_face(1)
    on = lambda t, off: tuple(float(v) for v in f0 + t * up + off * n)
    valley_pan(d)
    intake_flanges(d, outline=SIX_FLANGE)

    # The arms, as seen from the end: level out of the body, then over and down to the flange.
    (ye, ze), foot = on(2.6, 0.12), on(0.4, thick - 0.1)
    for s in (1, -1):
        for kind, places, y0, z0 in (("high", SIX_HIGH, 2.7, top - 0.32), ("low", SIX_LOW, 2.5, zp + 1.75)):
            over = [(y0 + (ye - y0) * math.sin(t), ze + (z0 - ze) * math.cos(t)) for t in np.radians([18, 36, 54, 72])]
            side = [(1.95, floor, 0), (1.95, z0, 1), (y0, z0, 1), *[(*q, 1) for q in over], (ye, ze, 0.4),
                    (*on(2.0, thick - 0.1), 0), (*foot, 0), (foot[0] - 0.7, floor, 0)]
            for k, (a, b) in enumerate(places[s]):
                cast_slab(d, f"{nm}_runner_{s}_{kind}_{k}", "x", bank_x(s, a), bank_x(s, b),
                          [(s * y, z, w) for y, z, w in side], 0.42, 0.42)
        # The low floor between the pairs, out to the flange.
        edge = on(0.85, thick - 0.1)
        cast_slab(d, f"{nm}_cast_floor_{s}", "x", bank_x(s, -3.4), bank_x(s, 3.6),
                  [(s * y, z) for y, z in ((1.2, floor), (1.2, edge[1] + 0.7), (edge[0] - 1.0, edge[1] + 0.25),
                                           edge, foot, (foot[0] - 0.7, floor))])

    # The body: solid at the foot, the pockets in it above, the walls across its ends.
    x0, x1 = SIX_PADS[0][0] + SIX_PADS[0][1], SIX_PADS[2][0] + SIX_PADS[2][2]
    for k, (za, zb) in enumerate(((floor, top - 2.3), (top - 2.3, top - SIX_FLOOR))):
        sk = d.sketch("XY", f"Six Pack body {k}", offset=za)
        d.rounded((x0 + 0.1, -2.45), (x1 - 0.1, 2.45), 0.4)
        for pocket in SIX_POCKETS if k else []:
            d.poly([q[:2] for q in cut_corners(ccw_outline(pocket))])
        d.finish()
        d.extrude(sk, f"{nm}_cast_body ({10 + k})", zb - za)
    # Each end's wall runs out to the flanges, but for where a bolt is in the way: there it
    # stops short, and at the front steps out round it.
    out = [(2.3, top - 0.35), (2.95, top - 1.0), (3.25, zp + 1.3), on(1.9, thick - 0.1), foot, (foot[0] - 0.5, floor + 0.1)]
    short = [(2.3, top - 0.35), (2.95, top - 1.0), (3.1, zp + 1.3), on(1.4, 1.35), on(0.6, 1.1),
             (foot[0] - 0.7, floor + 0.1)]
    mirror = lambda half: [(-y, z) for y, z in reversed(half)]
    cast_slab(d, f"{nm}_cast_wall_0", "x", x0 - 0.33, x0 + 0.34, short + mirror(out), 0.1, 0.1)
    cast_slab(d, f"{nm}_cast_wall_1", "x", x1 - 0.36, x1, out + mirror(short), 0.1, 0.1)
    cast_slab(d, f"{nm}_cast_wall_2", "x", x0 - 0.75, x0 - 0.33,
              [(2.0, zp + 1.5), (2.7, zp + 1.7), (3.3, zp + 1.3), on(1.9, thick - 0.1), foot, (foot[0] - 0.5, floor + 0.1),
               (2.0, floor + 0.1)], 0.1, 0.0)
    cx = SIX_PADS[1][0]
    cast_slab(d, f"{nm}_cast_middle", "z", floor, top - 0.75,
              [(cx + x, y) for x, y in ((-1.3, -2.4), (-0.75, -3.1), (1.3, -3.1), (2.1, -2.4), (1.7, 2.5), (1.0, 2.8),
                                        (-0.8, 2.8), (-1.5, 2.5))], 0.0, 0.35)

    # The pads: each with its bores down to a dark floor, the machined face with its holes.
    aft, by, r = SIX_BORE
    for k, (cx, a, b) in enumerate(SIX_PADS):
        ring = six_pad_outline(cx, a, b)
        for _ in range(2):
            ring = [q[:2] for q in cut_corners(ring)]
        bores = [(cx + aft, by), (cx + aft, -by)]
        for name, za, zb in ((f"{nm}_cast_pad", top - 1.2, top - 0.08), (f"{nm}_face", top - 0.08, top)):
            sk = d.sketch("XY", f"{name} {k}", offset=za)
            d.poly([(float(x), float(y)) for x, y in ring])
            for c in bores:
                d.circle(c, r)
            if name.endswith("face"):
                for sx in (1, -1):
                    for sy in (1, -1):
                        d.circle((cx + sx * SIX_BOLT[0], sy * SIX_BOLT[1]), 0.14)
            d.finish()
            d.extrude(sk, f"{name} ({10 + k})", zb - za)
        sk = d.sketch("XY", f"Pad {k} floor", offset=top - 1.2)
        for c in bores:
            d.circle(c, r - 0.01)
        d.finish()
        d.extrude(sk, f"{nm}_plenum_floor ({10 + k})", 0.6)
        for j, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            d.cylinder(f"{nm}_hole ({10 + 4 * k + j})", (cx + sx * SIX_BOLT[0], sy * SIX_BOLT[1], top - 0.09), (0, 0, 1),
                       0.27, 0.03)

    # The choke's well, its cover with two bolts, the rod up to the carburetor.
    lid = top - 1.9
    well = [(bank_x(1, x), y - (DECKS["440"] - DECK) * S45 * (y > 3)) for x, y in SIX_WELL]
    cast_slab(d, f"{nm}_cast_well", "z", zp - 0.72, lid, well, 0.0, 0.15)
    wx, wy = bank_x(1, 0.15), well[2][1]
    sk = d.sketch("XY", "Choke cover", offset=lid - 0.02)
    d.c += outline_commands(*hull_outline([((wx - 1.15, wy - 0.1), 0.3), ((wx, wy - 0.25), 0.55),
                                          ((wx + 1.15, wy - 0.1), 0.3),
                                           ((wx + 0.3, wy + 0.25), 0.5), ((wx - 0.4, wy + 0.25), 0.5)]))
    d.finish()
    d.extrude(sk, f"{nm}_cast_cover", 0.12)
    sk = d.sketch("XY", "Choke cover bolts", offset=lid + 0.1)
    for side in (1, -1):
        d.hexagon((wx + side * 1.15, wy - 0.1), 0.42)
    d.finish()
    d.extrude(sk, f"{nm}_cast_cover_bolts", 0.2)
    d.cylinder(f"{nm}_cast_choke", (wx - 0.35, wy + 0.1, lid + 0.08), (0, 0, 1), 0.72, 0.12)
    d.cylinder(f"{nm}_cast_choke_rod", (wx - 0.35, wy + 0.1, lid + 0.15), (0.0, -0.08, 1.0), 0.1, 1.25)

    # The throttle bracket's plate, upright on the left; the two vacuum fittings behind.
    plate = [(-3.2, top - 0.4), (-0.75, top - 0.4), (-0.75, top - 2.25), (-1.6, top - 2.15), (-2.4, top - 1.75),
             (-2.95, top - 1.1), (-3.2, top - 0.55)]
    sk, to2d = d.plane((0.0, -2.4, 0.0), (1, 0, 0), (0, -1, 0), "Throttle bracket")
    d.poly([to2d((bank_x(-1, x), -2.4, z)) for x, z in plate])
    d.finish()
    d.extrude(sk, f"{nm}_cast_bracket", 0.95)
    for k, x in enumerate((-2.35, -1.2)):
        d.cylinder(f"{nm}_hole ({30 + k})", (bank_x(-1, x), -3.34, top - 0.72), (0, -1, 0), 0.24, 0.03)
    for k, (x, y) in enumerate(((6.0, on(1.4, thick)[0] - 1.05), (5.5, on(1.4, thick)[0] - 0.05))):
        d.cone(f"{nm}_cast_fitting ({10 + k})", (bank_x(-1, x), -y, zp + 0.25), (0, 0, 1), 0.85, 0.58, 1.95)
        d.cylinder(f"{nm}_hole ({40 + k})", (bank_x(-1, x), -y, zp + 2.19), (0, 0, 1), 0.24, 0.03)
    # The plug in the back wall.
    d.cylinder(f"{nm}_cast_plug", (x1 - 0.1, 0.4, top - 1.5), (1, 0, 0), 0.72, 0.45)
    d.cylinder(f"{nm}_hole (50)", (x1 + 0.34, 0.4, top - 1.5), (1, 0, 0), 0.36, 0.03)


def carb_and_cleaner(d):
    """The AFB on the stock intake's pad and the round open-element air cleaner on it: the
    pan, the pleated element, the lid with its lip, the wing nut."""
    z = four_barrel(d, intake_levels()[3] + PAD[2], PAD_X, 0.0)
    r, h = CLEANER
    o = (PAD_X, 0.0, 0.0)
    d.revolve("air_cleaner_base", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.05, 0.0), (z - 0.05, 2.7), (z + 0.1, r - 0.4), (z + 0.1, r), (z + 0.55, r), (z + 0.55, r - 0.12),
               (z + 0.22, r - 0.12), (z + 0.22, 0.0)])
    sk = d.sketch("XY", "Element", offset=z + 0.2)
    d.poly(ccw([(x, y) for x, y in pleated(PAD_X, r - 0.3, 0.22)]))
    d.poly(ccw(ring(PAD_X, r - 1.3)))
    d.finish()
    d.extrude(sk, "air_cleaner_element", h)
    zl = z + 0.2 + h
    d.revolve("air_cleaner_lid", o, (0, 0, 1), (1, 0, 0),
              [(zl - 0.35, r), (zl + 0.05, r), (zl + 0.17, r - 0.12), (zl + 0.17, r - 1.1), (zl + 0.32, r - 1.35),
               (zl + 0.32, 1.7), (zl + 0.2, 1.4), (zl + 0.2, 0.0), (zl, 0.0), (zl, r - 0.12), (zl - 0.35, r - 0.12)])
    d.cylinder("air_cleaner_stud", (PAD_X, 0, zl + 0.15), (0, 0, 1), 0.28, 0.6)
    d.cylinder("air_cleaner_wingnut", (PAD_X, 0, zl + 0.2), (0, 0, 1), 0.7, 0.3)
    sk = d.sketch("XZ", "Wing nut", offset=0.0)
    for side in (1, -1):
        d.poly([(PAD_X + side * 0.25, -(zl + 0.25)), (PAD_X + side * 0.95, -(zl + 0.45)),
                (PAD_X + side * 1.0, -(zl + 0.85)), (PAD_X + side * 0.7, -(zl + 0.88)),
                (PAD_X + side * 0.25, -(zl + 0.5))])
    d.finish()
    d.extrude(sk, "air_cleaner_wingnut_wings", 0.12, "symmetric")


# The distributor and coil.

def dist_foot():
    """The top of the distributor's boss on this deck, and its axis: on the lower block it
    is as much farther down its own axis as the deck is."""
    axis = unit(DIST_AXIS)
    return np.array(DIST, float) - (DECKS["440"] - DECK) * axis, axis


def distributor(d):
    """Leaning to the right out of its boss in the block's front: the housing, the tan cap
    with its towers, the vacuum advance toward the middle, the hold-down clamp."""
    o, ax = dist_foot()
    e1, e2 = np.array([1.0, 0.0, 0.0]), np.cross(ax, [1.0, 0.0, 0.0])
    r, long_ = DIST_BOSS
    d.cylinder("engine_block_distributor_boss", o - long_ * ax, ax, 2 * r, long_)
    way = unit(CLAMP_WAY)
    bolt = o + CLAMP_REACH * way
    d.cylinder("engine_block_distributor_boss (10)", bolt - 1.6 * ax, ax, 0.85, 1.6)
    d.revolve("distributor_body", o, ax, e1,
              [(-0.3, 0.0), (-0.3, 0.6), (0.2, 0.6), (0.2, 0.85), (0.38, 0.85), (0.38, 0.62), (1.35, 0.68),
               (1.6, 1.4), (2.1, 1.5), (2.35, 1.5), (2.35, 0.0)])
    d.revolve("distributor_cap", o, ax, e1,
              [(2.3, 0.0), (2.3, 1.65), (2.55, 1.65), (2.75, 1.6), (3.9, 1.5), (4.25, 1.4), (4.4, 1.1), (4.4, 0.0)])
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8
        radial = math.cos(t) * e1 + math.sin(t) * e2
        d.cylinder(f"distributor_cap_tower_{k}", o + 4.0 * ax + 1.08 * radial, ax, 0.6, 1.05)
    d.cylinder("distributor_cap_coil_tower", o + 4.3 * ax, ax, 0.68, 0.95)
    arm = unit(DIST_VACUUM)
    c = o + 1.95 * ax
    d.cylinder("distributor_vacuum_arm", c + 1.3 * arm, arm, 0.6, 0.6)
    d.cylinder("distributor_vacuum", c + 1.75 * arm, arm, 2.0, 0.95)
    d.cone("distributor_vacuum_end", c + 2.7 * arm, arm, 0.95, 0.5, 0.4)
    d.cylinder("distributor_vacuum_nipple", c + 3.05 * arm, arm, 0.25, 0.45)
    sk, to2d = d.plane(o + 0.38 * ax, (1, 0, 0), ax, "Distributor clamp")
    d.c += outline_commands(*hull_outline([(to2d(o + 0.5 * way + 0.38 * ax), 0.36), (to2d(bolt + 0.38 * ax), 0.36)]))
    d.finish()
    d.extrude(sk, "distributor_clamp", 0.18)
    d.cylinder("distributor_clamp_post", bolt - 0.05 * ax, ax, 0.6, 0.45)
    d.cylinder("distributor_clamp_bolt", bolt + 0.56 * ax, ax, 0.55, 0.3)


def coil(d):
    """make_sbc.py's coil, on its bracket on the pan's front at the left."""
    x, y = COIL
    y += (DECKS["440"] - DECK) * S45
    z = intake_levels()[1] + PAN_RAIL_T - 0.05
    sk = d.sketch("XY", "Coil bracket foot", offset=z)
    d.c += outline_commands(*hull_outline([((x, y), 0.75), ((-8.95, y - 0.1), 0.35), ((-8.95, y + 0.9), 0.35)]))
    d.finish()
    d.extrude(sk, "ignition_coil_foot", 0.5)
    z += 0.45
    d.revolve("ignition_coil", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z, 0.0), (z, 1.05), (z + 4.4, 1.05), (z + 4.6, 1.15), (z + 4.95, 1.15), (z + 5.05, 0.95), (z + 5.05, 0.0)])
    d.revolve("ignition_coil_tower", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z + 5.0, 0.0), (z + 5.0, 0.42), (z + 5.55, 0.38), (z + 5.65, 0.25), (z + 5.65, 0.0)])
    d.revolve("ignition_coil_bracket", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z + 1.4, 1.0), (z + 1.4, 1.17), (z + 2.1, 1.17), (z + 2.1, 1.0)])
    for k, side in enumerate((1, -1)):
        d.cylinder(f"ignition_coil_post_{k}", (x, y + side * 0.72, z + 5.0), (0, 0, 1), 0.3, 0.3)


# Exhaust manifolds and headers.

def face_frame(s):
    """Bank s's exhaust ports' line on the machined band (y, z), the way up the face and out of
    it, as 3D vectors but for the first."""
    _, up, n = exhaust_face(s)
    return port_center(s) + PORT_BAND[1] * n, v3(up), v3(n)


def limb_sections(points, step=0.9):
    """A limb's sections from its key points: a smooth curve through them (Catmull-Rom), about
    `step` apart, each (middle and sizes)."""
    k = [np.array(q, float) for q in points]
    k = [2 * k[0] - k[1]] + k + [2 * k[-1] - k[-2]]
    out = []
    for a, b, c, e in zip(k, k[1:], k[2:], k[3:]):
        n = max(1, round(float(np.linalg.norm(c[:3] - b[:3])) / step))
        for i in range(n):
            t = i / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
    return out + [k[-2]]


def limb(d, name, s, points):
    """One limb of bank s's manifold, lofted through rounded sections square to its curve.
    Returns its end and the way it points there."""
    o, up, n = face_frame(s)
    secs = [(p3(bank_x(s, q[0]), o) + q[1] * up + q[2] * n, q[3], q[4]) for q in limb_sections(points)]
    mids = [c for c, _, _ in secs]
    across, sks, way = np.array([1.0, 0.0, 0.0]), [], None
    for j, (c, w, h) in enumerate(secs):
        way = unit(mids[min(j + 1, len(mids) - 1)] - mids[max(j - 1, 0)])
        across = unit(across - way * (across @ way))
        sk, _ = d.plane(c, across, way, f"{name} section {j}")
        d.poly([(float(a), float(b)) for a, b in rounded_section(w, h, 0.34 * min(w, h))])
        d.finish()
        sks.append(sk)
    d.loft(name, sks)
    return mids[-1], way


def inset(pts, t):
    """The outline pts [(x, y)] or [(x, y, k)], counterclockwise, moved in by t (by k t at the
    corners that have a k), corner for corner."""
    p = np.array([q[:2] for q in pts], float)
    e = np.roll(p, -1, axis=0) - p
    n = np.stack([-e[:, 1], e[:, 0]], axis=1) / np.linalg.norm(e, axis=1)[:, None]
    m = np.roll(n, 1, axis=0) + n
    m /= (1 + (np.roll(n, 1, axis=0) * n).sum(1))[:, None]
    k = np.array([q[2] if len(q) > 2 else 1.0 for q in pts])
    return p + (t * k)[:, None] * m


def casting(d, name, s):
    """The body of bank s's manifold: its outline carried out from the port faces, the edges
    rounded by drawing it in at the back and front."""
    o, up, n = face_frame(s)
    pts = ccw_outline(MANIFOLD_OUTLINE[s])
    sks = []
    for k, (out, t) in enumerate(MANIFOLD_DEPTH):
        at = lambda x, v: p3(bank_x(s, x), o) + v * up + out * n
        sk, to2d = d.plane(at(0.0, 0.0), (1, 0, 0), n, f"{name} face {k}")
        plain = [q[:2] for q in pts] if out < 2.0 else pts
        d.poly([to2d(at(*q)) for q in cut_corners(inset(plain, t))])
        d.finish()
        sks.append(sk)
    d.loft(name, sks)


def cut_corners(pts):
    """The outline with every corner cut to two, a quarter of the way along its edges."""
    p = np.array(pts, float)
    q = np.roll(p, -1, axis=0)
    return [tuple(r) for a, b in zip(p, q) for r in (0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b)]


def ccw_outline(pts):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return pts if area > 0 else pts[::-1]


def iron_manifolds(d):
    """The high-performance cast-iron manifolds: a flange on each end port and one on the middle
    pair, the arched body over them, the outlet down at its place with a two-bolt flange; the right
    one's heat valve and its counterweight; the webs, pads and ribs; the nuts."""
    nm = "exhaust_manifold"
    for s in (1, -1):
        o, up, n = face_frame(s)
        at = lambda x, v=0.0, out=0.0: p3(bank_x(s, x), o) + v * up + out * n
        bosses = MANIFOLD_BOSSES[s]
        sk, to2d = d.plane(at(0.0), (1, 0, 0), n, f"Manifold flanges {s}")
        first = 1
        for a, b, half in ((-10.0, -6.7, 0.95), (-2.75, 2.75, 2.0), (6.7, 10.0, 0.95)):
            mid = 8.5 * np.sign(a + b)
            pts = [((a, 0.0), 0.36), ((b, 0.0), 0.36)] + [((mid + i * (half - 0.2), j * 0.62), 0.2)
                                                          for i in (-1, 1) for j in (-1, 1)]
            pts = [(np.array(to2d(at(*q))), r) for q, r in pts]
            c = sum(q for q, _ in pts) / len(pts)
            pts.sort(key=lambda qr: math.atan2(*(qr[0] - c)[::-1]))
            d.c += outline_commands(*hull_outline([(tuple(q), r) for q, r in pts]), first=first)
            first += len(pts)
        d.finish()
        d.extrude(sk, f"{nm}_{s}", MANIFOLD_FLANGE_T)

        casting(d, f"{nm}_body_{s}", s)
        end, way = limb(d, f"{nm}_neck_{s}", s, MANIFOLD_NECK[s])
        for k, rib in enumerate(MANIFOLD_RIBS[s]):
            limb(d, f"{nm}_rib_{s}_{k}", s, rib)
        v0, v1 = MANIFOLD_STUB_V
        pieces = [([(a, v0), (b, v0), (b, v1), (a, v1)], MANIFOLD_FLANGE_T - 0.1, 1.6) for a, b in MANIFOLD_STUBS]
        for k, (pts, a, b) in enumerate(pieces + MANIFOLD_WEBS[s]):
            sk, to2d = d.plane(at(0.0, 0.0, a), (1, 0, 0), n, f"Manifold web {s} {k}")
            d.poly([to2d(at(x, v, a)) for x, v in pts])
            d.finish()
            d.extrude(sk, f"{nm}_web_{s} ({10 + k})", b - a)
        for k, (x, v, r, out) in enumerate(MANIFOLD_PADS[s]):
            d.cylinder(f"{nm}_pad_{s} ({10 + k})", at(x, v, 2.3), n, 2 * r, out - 2.3)
        for k, (x, v) in enumerate(MANIFOLD_LUGS if s == -1 else []):
            d.cylinder(f"{nm}_pad_{s} ({20 + k})", at(x, v, 1.4), n, 0.84, 1.75)
            d.cylinder(f"{nm}_bore_{s} ({20 + k})", at(x, v, 3.15), n, 0.24, 0.02)

        for x in PORT_BOLT_X:
            out = MANIFOLD_FLANGE_T
            if x in bosses:
                out = MANIFOLD_BOSS_OUT
                d.cylinder(f"{nm}_boss_{s} ({10 + int(x)})", at(x, 0.0, 0.1), n, 1.2, out - 0.1)
            sk, to2d = d.plane(at(x, 0.0, out), (1, 0, 0), n, f"Manifold nut {s} {x}")
            d.hexagon(to2d(at(x, 0.0, out)), 0.56)
            d.finish()
            d.extrude(sk, f"{nm}_nuts_{s} ({20 + int(x)})", 0.32)

        # The outlet's flange, its ears fore and aft, and the dark bore.
        thick = MANIFOLD_OUTLET_T[s]
        sk, to2d = d.plane(end, (1, 0, 0), way, f"Manifold outlet {s}")
        c = to2d(end)
        d.c += outline_commands(*hull_outline([((c[0], c[1] - 0.3), 1.35), ((c[0] + 1.85, c[1]), 0.42),
                                               ((c[0], c[1] + 0.3), 1.35), ((c[0] - 1.85, c[1]), 0.42)]))
        d.circle(c, MANIFOLD_BORE)
        d.finish()
        d.extrude(sk, f"{nm}_outlet_{s}", thick, start_offset=inch(-0.15))
        d.cylinder(f"{nm}_bore_{s}", end + 0.03 * way, way, 2 * MANIFOLD_BORE - 0.02, 0.02)
        if s == 1:
            hub = end + 0.35 * way
            d.cylinder(f"{nm}_valve_shaft_{s}", hub - np.array([1.2, 0, 0]), (-1, 0, 0), 0.4, 2.0)
            sk = d.sketch("YZ", "Heat valve counterweight", offset=float(hub[0]) - 2.85)
            d.c += outline_commands(*hull_outline([((hub[1], hub[2] + 0.2), 0.45), ((hub[1] + 0.25, hub[2] - 0.8), 1.0)]))
            d.finish()
            d.extrude(sk, f"{nm}_valve_weight_{s}", 0.4, "negative")


def primaries(d, s, front, axis, name, dia, out, mid_z, spread, lean=PRIMARY_LEAN, direct=()):
    """make_bbc.py's: four tubes from bank s's ports, each out of its port, bent down to mid_z and then
    one bend back into a mouth at front, the four mouths two by two, spread apart, round
    the collector's axis. Those in direct (counted front to back) bend once out of their
    port and run straight to their mouth instead."""
    n = v3(exhaust_face(s)[2])
    pc = port_center(s)
    xs = port_xs(s)
    across = unit(np.cross(axis, [0, 0, 1])) if abs(axis[2]) < 0.99 else np.array([0, 1, 0])
    upv = np.cross(across, axis)
    mouths = [front + spread * (i * across + j * upv) for i, j in ((-1, 1), (1, 1), (-1, -1), (1, -1))]
    ports = [p3(x, pc) for x in xs]
    order = sorted(range(4), key=lambda k: ports[k][0])
    mouth_order = sorted(range(4), key=lambda k: (mouths[k][0], -s * mouths[k][1]))
    for k_port, k_mouth in zip(order, mouth_order):
        p0, target = ports[k_port], mouths[k_mouth]
        if order.index(k_port) in direct:
            e1, e2, (a0, a1, c, q, t) = tube_path(p0, n, target, out[0], out[1])
            nm = f"{name}_{s}_{k_port}_0"
            sk, _ = d.plane(p0, e1, np.cross(e1, e2), f"{nm} path")
            d.c.append(cmd("sketch.line", infer=False, points=[skp(*a0), skp(*a1)]))
            d.c.append(cmd("sketch.arc.center_point", center=skp(*c), start="l1.end", end=skp(*q)))
            d.c.append(cmd("sketch.line", infer=False, points=["a1.end", skp(*t)]))
            d.finish()
            d.body(nm, "solid.pipe", path_sketch=sk, path=["l1", "a1", "l2"], diameter=inch(dia))
            continue
        dropv = unit([lean[order.index(k_port)], 0.0, -1.0])
        corner = p0 + (out[0] + out[1]) * n
        mid = corner + (corner[2] - mid_z) * dropv / -dropv[2]
        down = None
        # The bend back into the mouth is kept inside the room there is: a back port's drop
        # ends close to its mouth, and a bend wider than that makes no tube at all.
        back = min(3.0, 0.4 * float(np.linalg.norm(target - mid)))
        for part, (start, out_dir, end, lead, radius) in enumerate((
                (p0, n, mid, out[0], out[1]), (mid, None, target, 0.05, back))):
            if out_dir is None:
                out_dir = down
            e1, e2, (a0, a1, c, q, t) = tube_path(start, out_dir, end, lead, radius)
            down = unit(end - (start + q[0] * e1 + q[1] * e2))
            nm = f"{name}_{s}_{k_port}_{part}"
            sk, _ = d.plane(start, e1, np.cross(e1, e2), f"{nm} path")
            d.c.append(cmd("sketch.line", infer=False, points=[skp(*a0), skp(*a1)]))
            d.c.append(cmd("sketch.arc.center_point", center=skp(*c), start="l1.end", end=skp(*q)))
            d.c.append(cmd("sketch.line", infer=False, points=["a1.end", skp(*t)]))
            d.finish()
            d.body(nm, "solid.pipe", path_sketch=sk, path=["l1", "a1", "l2"], diameter=inch(dia))


def headers(d, style):
    """make_hemi.py's headers on these heads: a flange over the four ports, four primaries
    out of them, each down and one bend back into a merge cone and collector."""
    (cx, cy, cz), axis = COLLECTOR[style]
    axis = unit(axis)
    for s in (1, -1):
        n = v3(exhaust_face(s)[2])
        pc = port_center(s) + PORT_BAND[1] * n[1:]
        sk, to2d = d.plane(p3(0.0, pc), (1, 0, 0), n, f"Header flange {s}")
        a, b = to2d(p3(bank_x(s, PORT_BOLT_X[0] - 0.35), pc)), to2d(p3(bank_x(s, PORT_BOLT_X[-1] + 0.35), pc))
        d.rounded((min(a[0], b[0]), a[1] - 0.7), (max(a[0], b[0]), a[1] + 0.7), 0.3)
        d.finish()
        d.extrude(sk, f"exhaust_flange_{s}", 0.375)
        front = np.array([bank_x(s, cx), s * cy, cz])
        primaries(d, s, front, axis, "exhaust_runner", PRIMARY_D, PRIMARY_OUT, PRIMARY_MID_Z, 0.75)
        d.cone(f"exhaust_collector_{s}", front - 0.4 * axis, axis, 2.4, 1.7, 3.6)
        d.cylinder(f"exhaust_collector_pipe_{s}", front + 3.2 * axis, axis, 3.4, 3.0)
        d.cylinder(f"exhaust_collector_flange_{s}", front + 6.2 * axis, axis, 5.0, 0.375)


# The front of the engine.

def mirrored(circles):
    """Circles ((y, z), r) up the right side, lowest first, with their mirrors: once round,
    counterclockwise."""
    return circles + [((-y, z), r) for (y, z), r in reversed(circles)]


def front(d):
    def turned(name, yz, profile):
        d.revolve(name, p3(0.0, yz), (1, 0, 0), (0, 0, 1), profile)

    def hexes(name, points, x, size, tall):
        sk = d.sketch("YZ", name, offset=x)
        for y, z in points:
            for side in (1, -1):
                d.hexagon((side * y, z), size)
        d.finish()
        d.extrude(sk, name, tall, "negative")

    # The timing cover on its bolts, the seal's boss round the crank, the timing tab.
    sk = d.sketch("YZ", "Timing cover flange", offset=BLOCK_FRONT)
    d.c += outline_commands(*hull_outline(mirrored([(q, 0.45) for q in TIMING_BOLTS])))
    d.finish()
    d.extrude(sk, "timing_cover", 0.3, "negative")
    sk = d.sketch("YZ", "Timing cover", offset=BLOCK_FRONT - 0.25)
    d.c += outline_commands(*hull_outline(mirrored([((2.4, -2.1), 0.5), ((3.05, 1.6), 0.55), ((3.2, 5.4), 0.6),
                                                    ((1.5, 7.9), 0.7)])))
    d.finish()
    d.extrude(sk, "timing_cover (10)", BLOCK_FRONT - 0.25 - TIMING_FACE, "negative")
    d.cylinder("timing_cover (20)", (TIMING_FACE + 0.05, 0, 0), (-1, 0, 0), 3.4, TIMING_FACE - COVER_SEAL_X + 0.05)
    hexes("timing_cover_bolts", TIMING_BOLTS[:3], BLOCK_FRONT - 0.3, 0.5, 0.25)

    # The water pump housing: an ear on each side over the block's two water holes, with
    # its three bolts, and the body across between them.
    for s in (1, -1):
        sk = d.sketch("YZ", f"Housing flange {s}", offset=BLOCK_FRONT)
        ears = [((s * y, z), 0.5) for y, z in HOUSING_BOLTS] + [((s * 3.0, 7.4), 0.6)]
        mid = np.mean([c for c, _ in ears], axis=0)
        ears.sort(key=lambda cr: math.atan2(cr[0][1] - mid[1], cr[0][0] - mid[0]))
        d.c += outline_commands(*hull_outline(ears))
        d.finish()
        d.extrude(sk, f"water_pump_housing ({15 + s})", BLOCK_FRONT - HOUSING_FLANGE, "negative")
    sk = d.sketch("YZ", "Water pump housing", offset=BLOCK_FRONT - 0.35)
    d.c += outline_commands(*hull_outline(HOUSING_ARMS))
    d.finish()
    d.extrude(sk, "water_pump_housing", BLOCK_FRONT - 0.35 - HOUSING_FACE, "negative")
    hexes("water_pump_bolts", HOUSING_BOLTS, HOUSING_FLANGE, 0.56, 0.3)
    # The accessory brackets' bosses, standing forward off its upper corners.
    for s in (1, -1):
        d.cylinder(f"water_pump_housing_boss_{s}", (HOUSING_FLANGE + 0.2, s * 4.15, 9.15), (-1, 0, 0), 0.95, 1.9)

    # The pump on it, its snout; the inlet low on the left; the heater's nipple standing
    # up on the right.
    py, pz = PUMP
    d.cylinder("water_pump", (HOUSING_FACE + 0.05, py, pz), (-1, 0, 0), 2 * PUMP_BODY_R, HOUSING_FACE - PUMP_FACE + 0.05)
    d.cone("water_pump_snout", (PUMP_FACE, py, pz), (-1, 0, 0), 1.7, 1.0, PUMP_FACE - BELT_BACK + 1.2)
    sk = d.sketch("YZ", "water_pump_face_bolts", offset=PUMP_FACE)
    for k in range(6):
        t = math.radians(30 + 60 * k)
        d.hexagon((py + 2.08 * math.cos(t), pz + 2.08 * math.sin(t)), 0.44)
    d.finish()
    d.extrude(sk, "water_pump_face_bolts", 0.22, "negative")
    hose_neck(d, "water_pump_inlet", np.array([HOUSING_FACE + 0.75, -3.6, 6.9]), unit([-0.2, -0.62, -0.76]),
              0.88, 0.7, 3.0, 1.5)
    hose_neck(d, "water_pump_heater", np.array([HOUSING_FACE + 0.55, 2.7, 8.7]), unit([-0.15, 0.1, 1.0]),
              0.38, 0.25, 2.1, 0.9)

    # The thermostat's seat on top of the housing, its cover and neck, upright.
    tx, ty, tz = THERMOSTAT
    d.cylinder("water_pump_housing_seat", (tx, ty, 8.6), (0, 0, 1), 2.5, tz - 8.6)
    ears = [((tx, ty - 1.55), 0.45), ((tx + 0.12, ty), 1.2), ((tx, ty + 1.55), 0.45), ((tx - 0.12, ty), 1.2)]
    for name, z, t in (("water_pump_housing_seat (10)", tz - 0.35, 0.35), ("thermostat_housing", tz + 0.03, 0.3)):
        sk = d.sketch("XY", name, offset=z)
        d.c += outline_commands(*hull_outline(sorted(ears, key=lambda cr: math.atan2(cr[0][1] - ty, cr[0][0] - tx))))
        d.finish()
        d.extrude(sk, name, t)
    d.revolve("thermostat_dome", (tx, ty, 0.0), (0, 0, 1), (1, 0, 0),
              [(tz + 0.3, 0.0), (tz + 0.3, 1.12), (tz + 0.5, 1.05), (tz + 0.75, 0.8), (tz + 0.75, 0.0)])
    hose_neck(d, "thermostat_neck", np.array([tx, ty, tz + 0.7]), np.array([0.0, 0.0, 1.0]), 0.75, 0.6, 1.3, 1.1)
    d.revolve("thermostat_bead", (tx, ty, 0.0), (0, 0, 1), (1, 0, 0),
              [(tz + 1.75, 0.72), (tz + 1.75, 0.8), (tz + 1.85, 0.84), (tz + 1.95, 0.8), (tz + 1.95, 0.72)])
    for k, side in enumerate((1, -1)):
        d.cylinder(f"thermostat_bolts_{k}", (tx, ty + side * 1.55, tz + 0.33), (0, 0, 1), 0.56, 0.3)

    # The balancer and the crank pulley, turned about the crank, the pulley dished.
    b0, b1 = BALANCER
    turned("harmonic_balancer", (0.0, 0.0),
           [(COVER_SEAL_X, 0.0), (COVER_SEAL_X, 1.3), (b0, 1.3), (b0, BALANCER_R), (b1, BALANCER_R), (b1, 0.0)])
    turned("harmonic_balancer_ring", (0.0, 0.0),
           [(b0 - 0.35, BALANCER_R - 0.75), (b0 - 0.35, BALANCER_R + 0.01), (b0 - 0.5, BALANCER_R + 0.01),
            (b0 - 0.5, BALANCER_R - 0.75)])
    rim, x_front = grooves(BELT_BACK, 2, CRANK_PULLEY_R, CRANK_PULLEY_R - 0.42)
    r = CRANK_PULLEY_R
    turned("crank_pulley", (0.0, 0.0), [(b1, 0.0), (b1, r)] + rim
           + [(x_front, r - 0.6), (b1 - 0.45, r - 0.85), (b1 - 0.45, 0.0)])
    turned("crank_bolt", (0.0, 0.0), [(b1 - 0.4, 0.0), (b1 - 0.4, 0.62), (b1 - 1.0, 0.62), (b1 - 1.0, 0.0)])

    # The pump's pulley, its middle raised forward over the pump's hub and bolted to it, the
    # fan's clutch and seven blades.
    rim, x_front = grooves(BELT_BACK, 2, PUMP_PULLEY_R, PUMP_PULLEY_R - 0.42)
    hub = x_front - 0.7
    turned("upper_pulley", PUMP, [(BELT_BACK, PUMP_PULLEY_R - 0.6)] + rim
           + [(x_front, PUMP_PULLEY_R - 0.55), (BELT_BACK - 0.3, PUMP_PULLEY_R - 0.8), (BELT_BACK - 0.3, 1.75),
              (hub + 0.2, 1.6), (hub, 1.45), (hub, 0.0), (BELT_BACK, 0.0)])
    sk = d.sketch("YZ", "upper_pulley_bolts", offset=hub)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        d.hexagon((py + 0.95 * math.cos(t), pz + 0.95 * math.sin(t)), 0.5)
    d.finish()
    d.extrude(sk, "upper_pulley_bolts", 0.25, "negative")
    d.cylinder("fan_spacer", (hub + 0.05, py, pz), (-1, 0, 0), 1.2, hub - FAN_X)
    turned("fan_clutch", PUMP, [(FAN_X + 1.35, 0.0), (FAN_X + 1.35, 2.2), (FAN_X + 1.1, 2.55), (FAN_X + 0.2, 2.55),
                                (FAN_X + 0.2, 0.0)])
    d.cylinder("fan_hub", (FAN_X + 0.2, py, pz), (-1, 0, 0), 6.0, 0.16)
    center = np.array([FAN_X, py, pz])
    sections = [(2.5, 0.85, 34), (5.2, 1.35, 28), (7.6, 1.6, 23), (FAN_R, 1.35, 20)]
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

    alternator(d)
    fuel_pump(d)

    # The belt round crank, alternator and pump, in the back grooves.
    belt_x = BELT_BACK - 0.1 - 0.3
    belt = [((0.0, 0.0), CRANK_PULLEY_R - 0.2), (ALTERNATOR, ALT_PULLEY_R - 0.2), (PUMP, PUMP_PULLEY_R - 0.2)]
    sk = d.sketch("YZ", "Belt", offset=belt_x)
    d.c += outline_commands(*hull_outline(belt))
    d.c += outline_commands(*hull_outline([(c, r + 0.33) for c, r in belt]), first=len(belt) + 1)
    d.finish()
    d.extrude(sk, "belt", 0.5, "symmetric")


def alternator(d):
    """make_sbc.py's alternator, out on the right front."""
    ay, az = ALTERNATOR
    sh = BELT_BACK + 13.0       # make_sbc.py's pulley stands at -13.0

    def turned(name, profile):
        d.revolve(name, p3(0.0, (ay, az)), (1, 0, 0), (0, 0, 1), [(x + sh, r) for x, r in profile])

    turned("alternator_pulley", [(-13.0, 0.0), (-13.0, ALT_PULLEY_R), (-13.12, ALT_PULLEY_R),
                                 (-13.32, ALT_PULLEY_R - 0.4), (-13.42, ALT_PULLEY_R - 0.4),
                                 (-13.62, ALT_PULLEY_R), (-13.72, ALT_PULLEY_R), (-13.72, 0.0)])
    turned("alternator_nut", [(-13.72, 0.0), (-13.72, 0.42), (-14.05, 0.42), (-14.05, 0.0)])
    d.cylinder("alternator_fan", (-12.62 + sh, ay, az), (-1, 0, 0), 4.7, 0.07)
    sk = d.sketch("YZ", "Alternator fan vanes", offset=-12.69 + sh)
    for i in range(10):
        t0 = 2 * math.pi * i / 10
        pts = []
        for r, dt, w in ((1.15, 0.0, -0.08), (2.3, 0.42, -0.08), (2.3, 0.42, 0.08), (1.15, 0.0, 0.08)):
            t = t0 + dt
            pts.append((ay + r * math.cos(t) - w * math.sin(t), az + r * math.sin(t) + w * math.cos(t)))
        d.poly(ccw(pts))
    d.finish()
    d.extrude(sk, "alternator_fan_vanes", 0.3, "negative")
    turned("alternator", [(-12.62, 0.0), (-12.62, 2.75), (-12.35, 3.15), (-11.2, 3.15), (-11.2, 0.0)])
    turned("alternator_stator", [(-11.2, 0.0), (-11.2, 3.35), (-10.6, 3.35), (-10.6, 0.0)])
    turned("alternator_back", [(-10.6, 0.0), (-10.6, 3.1), (-10.1, 3.0), (-9.9, 2.55),
                               (-9.9, 1.0), (-9.8, 1.0), (-9.8, 0.0)])
    sk = d.sketch("YZ", "Alternator vents", offset=-12.64 + sh)
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8
        c, s_ = math.cos(t), math.sin(t)
        pts = []
        for r, w in ((1.2, -0.28), (2.45, -0.4), (2.45, 0.4), (1.2, 0.28)):
            pts.append((ay + r * c - w * s_, az + r * s_ + w * c))
        d.poly(ccw(pts))
    d.finish()
    d.extrude(sk, "alternator_vents", 0.04, "negative")
    for name, ang, x0, x1 in (("alternator_ear_pivot", -125, -12.5, -11.7),
                              ("alternator_ear_adjust", 20, -12.3, -11.9)):
        t = math.radians(ang)
        c, s_ = math.cos(t), math.sin(t)
        sk = d.sketch("YZ", name, offset=x1 + sh)
        d.c += outline_commands(*hull_outline([((ay + 2.2 * c, az + 2.2 * s_), 0.75),
                                                ((ay + 3.65 * c, az + 3.65 * s_), 0.48)]))
        d.finish()
        d.extrude(sk, name, x1 - x0, "negative")
    t = math.radians(-125)
    ear = (ay + 3.65 * math.cos(t), az + 3.65 * math.sin(t))
    sk = d.sketch("YZ", "Alternator bracket", offset=HOUSING_FLANGE)
    d.c += outline_commands(*hull_outline([(ear, 0.6), (HOUSING_BOLTS[0], 0.6)]))
    d.finish()
    d.extrude(sk, "accessory_bracket_right", 0.3, "negative")


def fuel_pump(d):
    """The mechanical fuel pump hanging at the right front: its arm out of the block, the
    domed top, the crimped rim round the diaphragm, the valve body and its fittings under it."""
    x, y, z = FUEL_PUMP
    top = z + 1.9
    foot = np.array([x, 5.3, top - 0.9])
    head = np.array([x, y, top - 0.45])
    way = unit(head - foot)
    d.cylinder("fuel_pump_mount", foot, way, 1.9, 0.75)
    d.cylinder("fuel_pump_arm", foot + 0.5 * way, way, 1.15, float(np.linalg.norm(head - foot)) - 0.5)
    d.revolve("fuel_pump", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z, 0.0), (z, 1.55), (z + 0.25, 1.55), (z + 0.4, 1.3), (z + 0.75, 1.15), (z + 0.8, 0.85), (z + 1.3, 0.7),
               (top, 0.6), (top + 0.12, 0.4), (top + 0.12, 0.0)])
    d.revolve("fuel_pump_bowl", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z + 0.05, 0.0), (z + 0.05, 1.5), (z - 0.2, 1.5), (z - 0.3, 1.15), (z - 1.1, 1.05), (z - 1.25, 0.8),
               (z - 1.25, 0.0)])
    for k, way_ in enumerate(((-0.8, 0.6, 0.0), (0.8, 0.6, 0.0))):
        d.cylinder(f"fuel_pump_fitting_{k}", (x, y, z - 0.75), unit(way_), 0.4, 1.9)


# The bottom.

def bottom(d):
    fx, ft, fr = FLYWHEEL
    d.cylinder("flywheel", (fx, 0, 0), (1, 0, 0), 2 * fr, ft)
    d.cylinder("flywheel_crank_flange", (BLOCK_BACK, 0, 0), (1, 0, 0), 3.6, fx - BLOCK_BACK)
    d.cylinder("flywheel_hub", (fx + ft, 0, 0), (1, 0, 0), 3.2, 0.3)

    # The starter on the left, low: the motor, its end cap, the nose back to the
    # bellhousing, the solenoid on its outer side.
    sy, sz = STARTER
    side = math.copysign(1.0, sy)
    d.cylinder("starter", (3.4, sy, sz), (1, 0, 0), 4.2, 5.9)
    d.cylinder("starter_end", (3.1, sy, sz), (1, 0, 0), 3.5, 0.3)
    d.cone("starter_nose", (9.3, sy, sz), (1, 0, 0), 1.8, 1.4, fx - 9.3)
    d.box("starter_nose_mount", (fx - 1.6, min(sy - side * 0.3, sy + side * 1.7), sz - 1.5),
          (fx - 0.2, max(sy - side * 0.3, sy + side * 1.7), sz + 1.7))
    d.cylinder("starter_solenoid", (6.0, sy + side * 1.6, sz + 1.6), (1, 0, 0), 1.9, 3.2)

    # Oil pan: the flange on the rail, the tray under it, the sump lofted through its
    # sections, the drain plug.
    x0, x1 = PAN_FLANGE
    sk = d.sketch("XY", "Pan flange", offset=RAIL_Z)
    d.rounded((x0, -PAN_FLANGE_Y), (x1, PAN_FLANGE_Y), 0.6)
    d.finish()
    d.extrude(sk, "oil_pan", 0.16, "negative")
    tx0, tx1, ty, tz = PAN_TRAY
    sk = d.sketch("XY", "Pan tray", offset=RAIL_Z - 0.16)
    d.rounded((tx0, -ty), (tx1, ty), 0.8)
    d.finish()
    d.extrude(sk, "oil_pan_tray", RAIL_Z - 0.16 - tz, "negative")
    for k, (a, b) in enumerate(zip(PAN_SECTIONS, PAN_SECTIONS[1:])):
        name = f"oil_pan_body ({10 + 10 * k})"
        if a[1:] == b[1:]:
            sk = d.sketch("YZ", f"Pan straight {k}", offset=a[0])
            d.poly(ccw(pan_section(a[1], tz + 0.15, a[2], a[3])))
            d.finish()
            d.extrude(sk, name, b[0] - a[0])
            continue
        sks = []
        for j, (x, w, bz, r) in enumerate((a, b)):
            sk = d.sketch("YZ", f"Pan section {k} {j}", offset=x)
            d.poly(ccw(pan_section(w, tz + 0.15, bz, r)))
            d.finish()
            sks.append(sk)
        d.loft(name, sks)
    bx, bz = PAN_DRAIN
    d.cylinder("oil_pan_drain", (bx, 0.0, bz), (0, 0, -1), 0.9, 0.3)

    # The oil pump on the outside of the block at the left front, the filter on it pointing
    # forward, down and out.
    o = np.array(OIL_PUMP, float)
    dirn = unit(OIL_FILTER_DIR)
    d.cylinder("oil_pump_mount", (o[0], -4.6, o[2] + 0.4), (0, -1, 0), 3.4, 1.0)
    d.cylinder("oil_pump", (o[0], -5.5, o[2] + 0.4), (0, -1, 0), 2.9, 1.3)
    d.cylinder("oil_pump_cover", (o[0], -6.8, o[2] + 0.4), (0, -1, 0), 2.6, 0.3)
    d.cylinder("oil_pump_filter_boss", o - 0.6 * dirn, dirn, 2.9, 1.5)
    across = unit(np.cross(dirn, [1.0, 0, 0]))
    d.revolve("oil_filter", o + 0.85 * dirn, dirn, across,
              [(0.0, 0.0), (0.0, 1.68), (0.15, 1.83), (4.9, 1.83), (5.13, 1.62), (5.2, 0.0)])


# Run inside Blender: thin each body to a budget by its size, as make_bbc.py does.
ROUND = "r0.2"
SMALL = "r0.05"
REDUCE_FACTORS = [
    ("cylinder_head_1_plug_seats", "r0.04"), ("cylinder_head_-1_plug_seats", "r0.04"),
    ("head_bolt_washers", SMALL), ("valve_cover_body", "r0.4"), ("valve_cover_fins", 0), ("valve_cover_panel", 0),
    ("valve_cover_grommet", SMALL), ("valve_cover_breather", SMALL), ("valve_cover_vent", SMALL),
    ("valve_cover_filler", SMALL), ("oil_filler", "r0.12"),
    ("air_cleaner_stud", SMALL), ("air_cleaner_wingnut_wings", 0), ("air_cleaner_wingnut", SMALL),
    ("air_cleaner_element", 0), ("air_cleaner", "r0.35"),
    ("engine_block_distributor", SMALL), ("engine_block_deck", 0), ("engine_block_lug", "r0.3"),
    ("engine_block_", 1), ("engine_block", 0),
    ("intake_manifold_bolt_bosses", SMALL), ("intake_manifold_heat", SMALL),
    ("intake_manifold_plenum_walls", ROUND), ("intake_manifold_plenum_floor", ROUND),
    ("intake_manifold_cast_choke", SMALL), ("intake_manifold_cast_fitting", SMALL),
    ("intake_manifold_cast_plug", SMALL),
    ("intake_manifold_cast_cover_bolts", 0), ("intake_manifold_cast_pad", "r0.35"), ("intake_manifold_cast_well", "r0.25"),
    ("intake_manifold_cast_body", 0), ("intake_manifold_cast", "r0.3"), ("intake_manifold_face", "r0.7"),
    ("intake_manifold_runner_1_h", "r0.12"), ("intake_manifold_runner_1_l", "r0.12"),
    ("intake_manifold_runner_-1_h", "r0.12"), ("intake_manifold_runner_-1_l", "r0.12"),
    ("intake_manifold_hole", SMALL), ("intake_manifold_plenum", 0), ("intake_manifold_pad", "r0.3"),
    ("intake_manifold_runner", "r0.3"), ("intake_manifold", 0), ("intake_pan_bolts", 0),
    ("fuel_pump_fitting", SMALL), ("fuel_pump", "r0.15"),
    ("thermostat_neck", "r0.1"), ("thermostat_bead", "r0.1"), ("thermostat_bolts", SMALL), ("thermostat", ROUND),
    ("water_pump_heater", SMALL), ("water_pump_inlet", "r0.1"), ("water_pump_housing_boss", SMALL),
    ("water_pump_housing_seat", ROUND), ("water_pump_bolts", 0), ("water_pump_face_bolts", 0),
    ("water_pump_snout", SMALL), ("water_pump", ROUND), ("timing_cover_bolts", 0), ("timing_cover", ROUND),
    ("distributor_cap_tower", SMALL), ("distributor_cap_coil", SMALL), ("distributor_vacuum", SMALL),
    ("distributor_clamp_", SMALL), ("distributor_clamp", 1), ("distributor", "r0.15"),
    ("carburetor_choke", SMALL), ("carburetor", "r0.4"),
    ("oil_filter", "r0.12"), ("oil_pump", "r0.12"), ("ignition_coil_post", SMALL), ("ignition_coil", "r0.12"),
    ("spark_plug", SMALL), ("exhaust_manifold_boss", SMALL), ("exhaust_manifold_pad", SMALL), ("exhaust_manifold_nuts", 0),
    ("exhaust_manifold_bore", ROUND), ("exhaust_manifold_valve", ROUND), ("exhaust_manifold_outlet", ROUND),
    ("exhaust_manifold_", "r0.12"), ("exhaust_manifold", ROUND), ("exhaust_collector", ROUND), ("exhaust_runner", "r0.06"),
    ("cylinder_head", 0), ("head_bolts", 0), ("exhaust_port_bolts", 0),
    ("alternator_fan_vanes", 0), ("crank_pulley", ROUND), ("upper_pulley_bolts", 0), ("upper_pulley", ROUND),
    ("alternator", ROUND),
    ("harmonic_balancer", ROUND), ("crank_bolt", SMALL), ("starter_nose_mount", 1), ("starter", "r0.12"),
    ("flywheel", ROUND), ("fan_spacer", SMALL), ("fan_clutch", "r0.12"), ("fan_hub", ROUND),
    ("fan_blades", 2), ("belt", 3), ("oil_pan_body", 0), ("oil_pan_tray", 0), ("oil_pan_drain", SMALL),
]

FINISHES = [
    ("engine_block_deck_holes", BLACK), ("engine_block_deck", MACHINED), ("engine_block_lifters", STEEL),
    ("cylinder_bores", MACHINED), ("piston", CAST_ALUMINUM),
    ("cylinder_head_1_ports", BLACK), ("cylinder_head_-1_ports", BLACK),
    ("cylinder_head_1_exhaust_ports", BLACK), ("cylinder_head_-1_exhaust_ports", BLACK),
    ("cylinder_head_1_pushrods", STEEL), ("cylinder_head_-1_pushrods", STEEL),
    ("exhaust_port_bolts", STEEL),
    ("spark_plug_base", STEEL), ("spark_plug_tip", STEEL), ("spark_plug", PORCELAIN),
    ("valve_cover_grommet", RUBBER), ("valve_cover_breather", BLACK),
    ("intake_manifold_plenum_floor", BLACK),
    ("thermostat_neck_bore", BLACK), ("water_pump_inlet_bore", BLACK), ("water_pump_heater_bore", BLACK),
    ("exhaust_manifold_bore", BLACK), ("exhaust_manifold_nuts", STEEL), ("exhaust_manifold_valve", STEEL),
    ("exhaust_manifold", CAST_IRON), ("exhaust", HEADER),
    ("ignition_coil_bracket", STEEL), ("ignition_coil_foot", STEEL), ("ignition_coil_post", STEEL),
    ("ignition_coil", BLACK),
    ("carb_throat", BLACK), ("carburetor", CAST_ALUMINUM),
    ("air_cleaner_element", ELEMENT), ("air_cleaner_wingnut", CHROME), ("air_cleaner_stud", STEEL),
    ("air_cleaner", GLOSS_BLACK),
    ("distributor_cap", TAN), ("distributor_clamp", STEEL), ("distributor_vacuum", STEEL), ("distributor", CAST_ALUMINUM),
    ("harmonic_balancer_ring", RUBBER), ("crank_pulley", GLOSS_BLACK), ("crank_bolt", STEEL),
    ("upper_pulley_bolts", STEEL), ("upper_pulley", GLOSS_BLACK), ("alternator_pulley", STEEL),
    ("fan_clutch", CAST_ALUMINUM), ("fan_spacer", STEEL), ("fan", BLACK), ("belt", RUBBER),
    ("alternator_stator", STEEL), ("alternator_fan", STEEL), ("alternator_vents", BLACK),
    ("alternator", CAST_ALUMINUM), ("accessory_bracket", BLACK),
    ("fuel_pump_mount", CAST_ALUMINUM), ("fuel_pump_fitting", STEEL), ("fuel_pump_bowl", ZINC), ("fuel_pump", CAST_ALUMINUM),
    ("starter_nose", CAST_ALUMINUM), ("starter_solenoid", ZINC), ("starter", BLACK),
    ("flywheel", STEEL), ("oil_filter", FILTER_CAN), ("oil_pan_drain", STEEL),
]
# The parts built alone, in aluminum but for their bolts and what FINISHES darkens.
COVER_FINISHES = [("valve_cover_grommet", RUBBER), ("valve_cover_breather", BLACK), ("valve_cover_panel", BLACK),
                  ("valve_bolt", STEEL), ("oil_filler", CHROME), ("valve_cover", SATIN_ALUMINUM)]
SIX_FINISHES = [("intake_manifold_hole", BLACK), ("intake_manifold_face", MACHINED), ("intake_manifold_pan", STEEL),
                ("intake_manifold_bolt_bosses", HEMI_ORANGE), ("intake_manifold_plenum_floor", BLACK),
                ("intake_manifold", HEMI_ORANGE), ("intake", STEEL)]
INTAKE_FINISHES = [("intake_manifold_plenum_floor", BLACK), ("intake_manifold_pan_rail", STEEL),
                   ("intake_manifold_pan", STEEL), ("intake_manifold", SATIN_ALUMINUM), ("intake", STEEL)]


def internals_meshes(bore, stroke, rod):
    """{name: mesh} in inches for what shows with the intake and heads off: the bores and
    flat-topped pistons, the deck's holes, the lifters and pushrods; the ports and bolt holes
    in the heads' intake faces; the carburetor's throats."""
    out, walls, floors, lifters = {}, [], [], []
    cut = bore_cut(stroke, rod)
    for s in (1, -1):
        u = v3(bank(s)[0])
        for i, x in enumerate(BORE_X):
            depth = em.piston_depth(throw_angle(s, i), stroke, rod)
            wall, piston = em.bore_and_piston(p3(bank_x(s, x), on_head(s, DECK_OUT, 0.0)), u, bore, depth, cut)
            walls.append(wall)
            out[f"piston_{s}_{i + 1}"] = piston
        for x, a, r in DECK_HOLES:
            floors.append(em.disc(p3(bank_x(s, x), on_head(s, a, 0.004)), u, r * 0.95, 10))
        lin, lr, lh = LIFTER
        rods = []
        for x in EXHAUST_X + INTAKE_X:
            base = np.array([bank_x(s, x), s * (valley_y() - lin), valley_z()]) - u * 0.2
            lifters.append(em.cylinder(base, u, lr, lh + 0.2, 12))
            top = base + u * (lh + 0.2)
            h = (top[1:] - deck_edge(s)) @ bank(s)[0]
            rods.append(em.cylinder(top, u, PUSHROD_R, 0.6 - h, 6))
        out[f"cylinder_head_{s}_pushrods"] = em.merge(rods)
        inn = v3(bank(s)[2])
        hl, hh, cr = INTAKE_PORT
        ports = [em.rounded_rect(p3(bank_x(s, x), on_head(s, INTAKE_FACE_A + 0.004, INTAKE_PORT_H)),
                                 inn, (1, 0, 0), hl, hh, cr) for x in INTAKE_PORT_X]
        ports += [em.rounded_rect(p3(bank_x(s, 0.0), on_head(s, INTAKE_FACE_A + 0.004, 1.1)), inn, (1, 0, 0),
                                  0.55, 0.35, 0.2)]
        ports += [em.disc(p3(bank_x(s, x), on_head(s, INTAKE_FACE_A + 0.004, INTAKE_BOLT_T)), inn, 0.2, 8)
                  for x in INTAKE_BOLT_X]
        out[f"cylinder_head_{s}_ports"] = em.merge(ports)
    out.update({"cylinder_bores": em.merge(walls), "engine_block_deck_holes": em.merge(floors),
                "engine_block_lifters": em.merge(lifters),
                "carb_throat": four_barrel_throats(PAD_X, 0.0, intake_levels()[3] + PAD[2])})
    return out


def reduce_obj(src, dst, blender):
    r = subprocess.run([blender, "-b", "--factory-startup", "--python-expr", BLENDER_REDUCE,
                        "--", src, dst, json.dumps(REDUCE_FACTORS)], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst):
        sys.exit(f"blender: {r.stderr.strip() or r.stdout.strip()}")


def finish_for(name, what="engine"):
    special = {"cover": COVER_FINISHES, "intake": INTAKE_FINISHES, "sixpack": SIX_FINISHES}.get(what, [])
    for prefix, mat in special + FINISHES:
        if name.startswith(prefix):
            return mat
    return HEMI_ORANGE


ENGINE_STEPS = {
    "block": block, "deck": lambda d: deck(d, *STROKES[DECK_NAME]), "heads": heads, "covers": valve_covers,
    "intake": intake, "carb": carb_and_cleaner, "distributor": distributor, "coil": coil, "manifolds": iron_manifolds,
    "front": front,
    "bottom": bottom,
}
DECK_NAME = "440"


def main():
    global DECK, DECK_NAME
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="engine", choices=("engine", "headers", "cover", "intake"),
                    help="the whole engine (default); or alone: a set of headers, the finned aluminum "
                         "valve covers, an intake")
    ap.add_argument("--deck", default="440", choices=sorted(DECKS),
                    help="440: the raised block's deck (default); 383: the low block's")
    ap.add_argument("--headers", default="long", choices=sorted(COLLECTOR),
                    help="which headers: long tubes (default) or shorties")
    ap.add_argument("--intake", default="single", choices=sorted([*ALUMINUM, "sixpack"]),
                    help="which intake: the single-plane (default), the dual quads' or the Six Pack's")
    ap.add_argument("--steps", help="build only these of the engine's steps, comma-separated, to try them "
                                    f"({', '.join(ENGINE_STEPS)}); give --sc and --glb with it")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli",
                    help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    if args.steps and not (args.sc and args.glb):
        ap.error("--steps needs --sc and --glb, so a part of the engine never replaces the whole one")
    DECK, DECK_NAME = DECKS[args.deck], args.deck
    stem = {"engine": f"engine-wedge-{args.deck}", "headers": f"wedge-{args.deck}-headers-{args.headers}",
            "cover": f"wedge-{args.deck}-valve-covers-finned",
            "intake": f"wedge-{args.deck}-intake-{args.intake}"}[args.what]
    sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", stem + ".glb"))
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    blender = shutil.which(args.blender) or args.blender
    if not os.path.exists(blender):
        sys.exit(f"no Blender at {args.blender}")

    d = Wedge()
    if args.what == "headers":
        headers(d, args.headers)
    elif args.what == "cover":
        finned_covers(d)
    elif args.what == "intake":
        six_pack(d) if args.intake == "sixpack" else aluminum_intake(d, args.intake)
    else:
        for step in args.steps.split(",") if args.steps else ENGINE_STEPS:
            ENGINE_STEPS[step](d)

    meshes = internals_meshes(*STROKES[args.deck]) if args.what == "engine" else {}
    with tempfile.TemporaryDirectory() as tmp:
        obj = os.path.join(tmp, "engine.obj")
        d.c.append(cmd("file.export_obj", path=obj))
        script = os.path.join(tmp, "engine.json")
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        os.makedirs(os.path.dirname(sc), exist_ok=True)
        print(f"building {stem}")
        SolidCraft(tool).run(script, "--save", sc)
        em.insert_meshes(SolidCraft(tool).run, sc, meshes, tmp)
        print("thinning the mesh")
        thin = os.path.join(tmp, "thin.obj")
        reduce_obj(obj, thin, blender)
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
        parts.append((name, p, nr, i, finish_for(name, "sixpack" if stem.endswith("intake-sixpack") else args.what)))
    write_glb(glb, parts)
    allp = np.concatenate([p for _, p, *_ in parts])
    print(f"{os.path.relpath(sc, ROOT)}\n{os.path.relpath(glb, ROOT)}: {len(parts)} bodies, "
          f"{sum(len(i) for *_, i, _ in parts) // 3} triangles, extent "
          f"{np.round(allp.min(axis=0), 2).tolist()} to {np.round(allp.max(axis=0), 2).tolist()}")


if __name__ == "__main__":
    main()
