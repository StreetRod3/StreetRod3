#!/usr/bin/env python3
"""Build a 426 Hemi V8 in SolidCraft and export it as a game GLB.

    python3 tools/make_hemi.py                             # the Street Hemi
    python3 tools/make_hemi.py headers --headers shorty    # a set of headers alone
    python3 tools/make_hemi.py intake --intake crossram    # an intake alone: aluminum, crossram, or arched,
                                                           # kept for later

The 426 Hemi is an engine of its own, not one of the B or RB wedges: its block is its
own casting, with cross-bolted mains and its own head bolts and engine mounts, but it is
laid out on the raised-block wedge's dimensions, a 10.725 in deck, 4.80 in bore spacing
and 3.75 in stroke, with a 4.25 in bore; its heads are twice as wide as a wedge's, the
plugs down tubes in the middle of the valve covers.
This is the Street Hemi of 1966 to 1971: two four-barrels in tandem on an aluminum intake,
cast-iron exhaust manifolds shaped like headers, crinkle-black valve covers, the rest
Hemi Orange.

The numbers that make it a Hemi are Chrysler's (reference/parts/426/: the Direct
Connection B-RB racing manual, which gives the raised block's dimensions and notes what
the Hemi shares with the wedges, the 1963 Hemi layout drawing and the cross-section for
the heads). The shapes and where the parts are come from a rough sculpt
of a Street Hemi (reference/parts/426/hemi-426.stl, scaled to the 4.80 in bore spacing)
and a photo of a 1966 Street Hemi: the heads' outline across the bank, the valve covers'
section, the intake's height, the carburetors' places, the water pump high on the front,
the alternator on the right, the pan deep at the front. From Chrysler's layout of the time,
not the sculpt: the distributor at the right front, the fuel pump on the right, the oil
filter low on the left, the starter on the right. It has:

  block         one outline across the engine, extruded front to back: each bank's outer
                wall down from the deck's edge to the skirt, the deep skirts down past the
                crank to the pan rail; the valley under a tappet cover; the bellhousing
                flange at the back, the mount pads on the sides, freeze plugs
  heads         the Hemi's outline across the bank: the low outer side up from the deck to
                a boss under the exhaust ports, the exhaust face square to the ground with
                a two-bolt pad round each port, leaning out above them to the valve cover
                rail, the rail falling toward the valley, the intake face high over it;
                the rocker gear's pocket cut in its top (tools/valve_gear.py draws the gear)
  valve covers  crinkle black, from Chrysler's layout and the 1966 photo: short walls, a
                slope up from each to a flat strip along the top, the valley side's corners
                cut off and the front end sloped, dented over the bolts round the flange; a
                rubber seal over each plug for its wire (the game draws the wires); the oil
                filler on the left, the breather on the right. Drawn as exact meshes, as the
                bores are
  intake        aluminum, painted: a flange on each head's intake face, a floor between
                them, a runner up out of each port into one long plenum, two carb pads on
                it one behind the other
  carburetors   a square-flange four-barrel (make_sbc.py's) on the front pad, which the
                game sets on both, under one long oval air cleaner over the two
  distributor   at the right front of the valley, the coil on the left head's front
  manifolds     cast iron shaped like headers, as the 1966 photo's: a flange on each port,
                a thick runner out of each, down and back into a cast collector behind the
                back port, the outlet down at the back
  headers       (built alone) long tubes or shorties, drawn by headers.py
  aluminum intake (built alone) the stock intake's floor, flanges and runners in natural
                aluminum with one four-barrel pad in the plenum's middle
  cross-ram     (built alone) the race intake: a plenum along each side of the valley
                high over it with a four-barrel on each, staggered so the two fit, each
                bank's runners climbing across the valley into the other side's plenum,
                narrow and tall so the two banks' runners pass between each other
  front         the timing cover, the water pump's big housing high on it with the
                thermostat on top, the balancer and crank pulley, the pump pulley and fan,
                the alternator on the right, the fuel pump on the right, the belt
  bottom        the oil pan, deep at the front, the oil pump and filter on the left, the
                starter on the right, the flywheel

Every part is a body of its own, drawn from numbers in this script; to change the engine,
change the numbers and run it again. The helpers are make_sbf.py's, make_sbc.py's and
make_flathead.py's.

Writes resources/engines/STEM.sc, the SolidCraft design, and assets/parts/STEM.glb, STEM
being engine-hemi-426 for the engine, hemi-426-headers-long and -shorty for the headers,
hemi-426-intake-aluminum and hemi-426-intake-crossram. The finned covers are
tools/valve_gear.py's.
Needs SolidCraft's command line and Blender, as tools/make_flathead.py does.

The design is in inches with the crank on the X axis: +X toward the back of the car, +Y
to its right, +Z up, the block's middle on X = 0. The GLB is in the frame of the other
engine models (engine_assembly.gd): engine units of 0.22 m, the crank at Z -0.36. Node
names follow make_sbf.py's, +1 the right bank and -1 the left. Chrysler's left bank is the
one ahead, as the Chevy's.
"""
import argparse
import functools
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
    BLENDER_REDUCE, CHROME, FILTER, FILTER_CAN, HEADER, SBC, ccw, hose_neck, lerp,
    p3, tube_path, unit, v3)
from make_sbf import grooves, rise_path, shrunk  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
from make_vw import hexagon, lathe  # noqa: E402
import castings as ca  # noqa: E402
import engine_meshes as em  # noqa: E402
import headers as hd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEM = "engine-hemi-426"

# Crank to deck and bore spacing as the raised-block wedge's (the B-RB racing manual);
# bore, stroke, rod.
DECK = 10.725
BORE = 4.25
STROKE = 3.75
ROD = 6.86

# The block. Bores, ports and bolts are along each bank from the bank's middle.
BLOCK_FRONT = -11.35
BLOCK_BACK = 11.35
DECK_OUT = 3.5          # bank axis out to the deck's outer edge
DECK_IN = 4.0           # bank axis in to the deck's inner edge
VALLEY_DROP = 1.4       # the valley floor, this far under the decks' inner edges
WALL_FOOT = (8.0, 1.0)  # where each bank's outer wall comes down to the skirt (|y|, z)
SKIRT_Y = 7.0           # the deep skirts, down past the crank to the pan rail
RAIL_Z = -3.0           # the pan rail
BORE_MID = -0.3         # the bores' middle along the crank, both banks
BANK_SHIFT = 0.47       # the left bank sits this far ahead of that, the right back
BORE_X = [-7.2, -2.4, 2.4, 7.2]     # 4.80 in apart
HEAD_BOLT_X = [-9.6, -4.8, 0.0, 4.8, 9.6]
# The bellhousing flange across the back, (y, z) for the right half, and its bolt bosses.
BELL_FLANGE = [(9.2, RAIL_Z), (9.2, 3.6), (8.4, 6.2), (5.0, 9.6), (1.6, 10.4)]
BELL_BOSSES = [(8.6, -1.8), (8.9, 1.8), (7.4, 5.9), (3.8, 9.3)]
FREEZE_PLUG_X = [-4.8, 0.0, 4.8]    # along the bank, between the cylinders
FREEZE_PLUG_T = 0.45    # how far down the outer wall from the deck's edge
MOUNT_X = -3.8          # the side mounts' pads, along the block
# The tappet cover over the valley, under the intake (half long, |y|, its top).
VALLEY_COVER = (10.9, 4.7, 10.45)

# What shows with the heads off.
THROWS = [0, 90, 270, 180]
DECK_PLATE = 0.012
DECK_BOLTS = (0.75, 6.8, 0.29)      # the bolt rows, in from the deck's outer edge; radius
DECK_WATER = (1.0, 6.15, 0.17)      # the water holes beside each bore, likewise
DOME = (0.78, 0.55)                 # the pistons' domes: across (of the bore), standing up

# The heads, in each deck's own frame: a in from the deck's outer edge, h up off it. From
# the sculpt and the cross-section: the deck, the intake side up to its face high over the
# valley, the rail falling toward the valley, the outer side leaning out above the exhaust
# face, the face square to the ground, the boss under the ports, the low outer side down
# to the deck.
HEAD_HALF = 10.4
HEAD = [(0.0, 0.0), (7.5, 0.0), (10.2, 2.2), (10.2, 5.5), (1.51, 7.61), (1.43, 7.27), (1.79, 6.77), (1.7, 6.0), (0.3, 4.6),
        (0.95, 3.15), (0.75, 2.5)]
EXHAUST_FACE = ((0.3, 4.6), (1.7, 6.0))     # bottom and top, (a, h)
RAIL = ((1.95, 7.5), (10.2, 5.5))           # the valve cover rail, outer and inner, (a, h)
INTAKE_FACE_A = 10.2
HEAD_END_BEVEL = 0.35
# The exhaust ports, in the middle of the face at each bore: the opening, the pad round it
# with an ear for a bolt each side (x along the face, v up it, r) and how far the pad
# stands out.
PORT_T = 0.5
PORT_OPENING = (1.55, 1.25, 0.35)            # across, up, corner
PORT_PAD = [(-1.5, 0.0, 0.42), (-0.75, -0.72, 0.25), (0.75, -0.72, 0.25), (1.5, 0.0, 0.42),
            (0.75, 0.68, 0.25), (-0.75, 0.68, 0.25)]
PORT_PAD_T = 0.2
PORT_FACE = 0.2                              # where the exhausts bolt on, out from the head's face
PORT_BOLT_X = 1.5
# The lower head bolts on bosses up the outer side, along the bank: a, and the bosses'
# foot and top and the bolts' tops (h).
HEAD_BOLT_LEDGE = (0.55, 0.4, 2.3, 2.7)

# Valve covers, in the rail's frame: x along the bank from its middle, c across from the rail's
# outer edge toward the valley, lift up off it. The heads are one casting, turned end for end on
# the left bank, so x runs back on the right and forward on the left. From Chrysler's 1963
# layout and a photo of a street Hemi (reference/parts/426): short walls, a slope up from each
# to a flat strip over the plugs, the corners on the valley side cut off, the front end sloped.
# The section is the drawing's let down COVER_SINK, as this head's rail stands higher than
# Chrysler's; the rocker gear (valve_gear.py) is let down as far.
COVER_SINK = 0.8
COVER_SECTION = [(-1.0, 0.2), (0.05, 0.9), (2.55, 2.75), (2.72, 3.12), (2.92, 3.2), (5.5, 2.95), (5.72, 2.86), (5.92, 2.5),
                 (8.05, 1.15), (9.0, 0.55)]
COVER_FLANGE = (-0.47, 8.52, 10.35, 0.12)       # c from, to, half long, thick
# The valley side's corners are cut from this x on that edge to this c on the end: front, back.
COVER_CORNERS = ((-8.5, 6.0), (9.35, 6.95))
COVER_ROUND = 0.75              # the flange's corners
COVER_WALL = 0.5                # the walls stand in from the flange's edge
COVER_EDGE = 0.22               # how round the pressing's edges are
COVER_NOSE = 0.95               # the cast covers' ends instead: how far in the top rolls down to them, and their corners
COVER_NOSE_DROP = 0.75          # and how far down
COVER_END_SLOPE = (-9.85, 1.9, 1.9)    # the front end: from this x and lift, up this steeply
COVER_BOLTS = ([(x, -0.21) for x in (-4.8, 0.0, 4.8)] + [(x, 8.27) for x in (-4.8, 0.0, 4.8)] +
               [(-9.95, 0.12), (9.95, 0.12), (-9.22, 7.08), (9.62, 7.64)])
COVER_BITE = 0.4                # the dents over the bolts
# The plugs' tubes come up through the strip, each a little along from its bore; a rubber seal
# round each wire.
PLUG_ALONG = 0.92
PLUG_C = 4.19
PLUG_SEAL_R = 0.8
VENT = (5.72, 6.85)     # the oil filler on the left cover (x, c), the breather on the right
# The rocker gear's pocket: how deep, and in from the flange's edge outside, at the ends and
# on the valley side.
ROCKER_POCKET = (1.45, 0.78, 0.6)

# Intake, in each head's frame where it sits on it: the flange on each intake face (up the
# face from, to; thick), the runners' ports up it, the bolts' line up it and along each bank
# from its middle.
INTAKE_FLANGE = (2.3, 5.3, 0.6)
INTAKE_PORT_H = 3.8
INTAKE_BOLT_T = 3.8
INTAKE_BOLT_X = [-9.6, -4.8, 0.0, 4.8, 9.6]
INTAKE_FRONT_RIGHT = -8.1   # the right flange and the floor stop here, clear of the distributor
INTAKE_FLOOR_T = 0.55
RUNNER_BENDS = (1.0, 1.0)
RUNNER_CORNER = 0.45
RUNNER_BURY = 0.3
# The runners: (cylinder front to back, bank, top over the ports, across, deep, where each
# ends in the plenum's side (|y|), how steeply it climbs out of its port).
INTAKE_RUNNERS = [(i, s, 2.6, 1.9, 1.7, 2.9, 45) for s in (1, -1) for i in range(4)]
FLOOR_INSET = 0.2
# The plenum along the middle from above (x0, x1, |y|), a lobe at the front left out to the
# left front runner (x0, x1, y up to), its top; the carb pads on it, front and back.
PLENUM = (-8.1, 8.4, 3.1)
PLENUM_LOBE = (-9.1, -6.0, 0.2)
PLENUM_TOP = 18.9
PADS_X = (-4.6, 3.6)
PAD_Z = 20.6            # the pads' underside
PAD = (2.65, 2.6, 0.4)  # half long, half wide, thick
PAD_BOSSES = [(2.75, 2.58), (-2.85, 2.58)]
PAD_BOSS_R = 0.55
PAD_HOLES = [(-0.91, -0.95), (0.91, -0.95)]
PAD_HOLE_R = 0.8
PAD_SLOT = ((-0.99, 0.95), (0.99, 0.95), 0.82)
PLENUM_FLOOR = 1.1
# The Street Hemi's own intake, 2780543, drawn as a field (castings.py), and a machined plate on it
# for both carburetors. It is on two levels: cylinders 1 and 7 on the left and 4 and 6 on the right
# are fed off the top one, level with the plate; 3, 5, 2 and 8 come out from under it, 2 in lower. Its
# sizes are off two photos (reference/parts/426/intake), the camera's place worked out from the
# bolts, which stand 4.80 in apart by the cylinder as the ports do; fitted to this engine's heads.
# Everything is from above, x from the front. The plate: its top, thick, half wide, its ends in the
# hollow and its ears' radius; the bores under each carburetor (x, y, r) and the oval between.
STREET_TOP, STREET_THICK, STREET_HALF = 18.0, 0.3, 3.0
STREET_ENDS, STREET_EAR = (-6.95, 5.9), 0.44
STREET_BORES = [(-0.87, 0.94, 0.73), (-0.87, -0.94, 0.73), (0.92, 0.94, 0.84), (0.92, -0.94, 0.84)]
STREET_OVAL = (-0.5, 0.88, 1.85, 0.55, 1.35)      # x, half wide, half long, how deep on the right and the left
STREET_FOOT = 16.3                                # the bores' dark
# The roof's height by |y| on each level, and past where, front and back, the high one falls this
# much an inch.
STREET_HIGH = [(0.0, 17.68), (3.1, 17.64), (4.0, 17.35), (4.7, 16.92), (5.2, 16.5), (5.6, 16.05), (5.95, 15.6), (6.3, 15.2), (7.0, 14.6)]
STREET_LOW = [(0.0, 16.12), (3.0, 16.1), (4.7, 16.04), (5.2, 15.88), (5.65, 15.52), (6.3, 15.1), (7.0, 14.6)]
STREET_FALL = (7.9, 6.9, 0.3)
# Each piece from above at its top edge: (its level, its outline). First the box under the plate.
STREET_PIECES = [
    ("high", [(-6.5, -2.95), (5.5, -2.95), (5.5, 2.98), (-6.5, 2.98)]),
    # Cylinder 1's hood, round the front from the plate's right ear, and 7's round the back.
    ("high", [(-4.6, 2.98), (-7.85, 2.98), (-7.8, 1.6), (-8.1, 0.3), (-9.1, -1.1), (-9.8, -2.4), (-9.8, -3.4), (-9.4, -4.5), (-8.8, -5.1), (-8.8, -6.8),
              (-7.1, -6.8), (-7.05, -5.2), (-6.0, -4.4), (-6.2, -2.9), (-4.6, -2.9)]),
    ("high", [(3.0, 2.98), (3.0, -2.9), (5.3, -2.9), (5.4, -4.4), (5.6, -5.1), (5.6, -6.8), (7.25, -6.8), (7.25, -5.1), (7.95, -3.7), (8.1, -2.2), (7.75, -0.4), (7.1, 1.2), (6.75, 2.98)]),
    # 4 and 6.
    ("high", [(-3.05, 6.8), (-3.05, 4.7), (-3.85, 2.6), (-1.25, 2.6), (-1.15, 4.6), (-1.4, 5.1), (-1.4, 6.8)]),
    ("high", [(1.75, 6.8), (1.8, 2.6), (4.0, 2.6), (3.9, 4.6), (3.4, 5.1), (3.4, 6.8)]),
    # 2 and 8.
    ("low", [(-7.8, 6.8), (-7.8, 0.6), (-5.9, 0.6), (-5.95, 6.8)]),
    ("low", [(6.4, 6.8), (6.25, 0.4), (8.0, 0.4), (8.35, 3.4), (8.2, 5.0), (8.2, 6.8)]),
    # 3 and 5.
    ("low", [(-4.05, -6.8), (-4.2, -2.4), (-1.55, -2.4), (-1.6, -4.5), (-2.2, -5.1), (-2.2, -6.8)]),
    ("low", [(0.8, -6.8), (0.75, -2.4), (2.95, -2.4), (2.9, -4.5), (2.5, -5.1), (2.5, -6.8)])]
STREET_SHELF = (6.4, 3.75, 15.1)                  # the lower level's floor along the box: half long, half wide, top
# The rail each bank's bolts stand along: its top, how far it runs along the bank from its middle,
# the bolts beside each port and out, their bosses' radius and top.
STREET_RAIL, STREET_LONG = 15.55, 8.95
STREET_BOLT = (1.25, 5.5)
STREET_BOSS = (0.41, 16.32)
STREET_TURNED = {1: 2, -1: 5}                      # the bolt on each bank that the hood screen turns (engine_assembly.gd's HEMI_STREET_BOLTS)
STREET_LUGS = [(0, 1), (3, -1), (7, -1)]          # the left bank's bolts with a lug, and which way it goes
STREET_HOSE = (7.85, 1.9, 16.35)                  # the boss for the brakes' hose (x, y, its top)
STREET_RIB = (-10.55, -2.35, 0.42, 16.95)         # the rib down the front: its face, middle, half wide, top
STREET_END_BOLTS = [(-10.85, -0.85), (-10.85, -4.3), (10.3, 3.9), (9.35, -3.9)]     # down into the block's end rails
STREET_TRIANGLES = 14000
# A dual-quad intake with arched runners, kept for later and not in the game: one casting, drawn as a
# field (castings.py), with a machined plate on top for both carburetors. The plate: its ends
# between the studs' ears, half wide, thick, its ears' radius; the bores in it under each
# carburetor (x, y, r); the oval between the two (x, half wide, half long, how deep on the right
# half and the left).
ARCHED_PLATE = (-7.42, 6.38, 2.98, 0.45, 0.46)
ARCHED_BORES = [(-0.95, 1.0, 0.76), (-0.95, -1.0, 0.76), (0.95, 1.0, 0.88), (0.95, -1.0, 0.88)]
ARCHED_OVAL = (-0.55, 0.74, 1.95, 1.1, 2.2)
ARCHED_BORE_FOOT = 19.1
# Its runners from the flange in to under the plate: |y| at each end, how far each cylinder's leans
# along the block on the way, tops and widths (along, value), shoulders. The front left and back
# right ones are part of the hoods over the ends: outlines from above on the right bank (x, y),
# turned half round for the left, and their tops.
ARCHED_RUN = (6.3, 1.6)
ARCHED_LEAN = (0.25, -0.45, 0.45, -0.25)
ARCHED_TOPS = [(0.0, 15.9), (0.12, 16.3), (0.24, 17.0), (0.38, 18.05), (0.52, 18.85), (0.7, 19.45), (1.0, 19.75)]
ARCHED_WIDE = [(0.0, 1.5), (0.2, 1.55), (0.45, 1.75), (0.7, 2.1), (1.0, 2.5)]
ARCHED_ROUND = 0.7
ARCHED_HOOD = [(5.6, -2.2), (7.0, -1.9), (8.3, -0.7), (9.0, 0.7), (9.2, 2.2), (8.95, 3.6), (8.5, 4.9), (6.7, 4.9), (5.6, 3.4)]
ARCHED_HOOD_TOP = 20.0
# Its bolts, beside each port (from its middle, up the face), their bosses' radius and height off
# the face; the lugs on the left bank for brackets, along it from its middle (from, to).
ARCHED_BOLT = (1.32, 4.55)
ARCHED_BOSS = (0.44, 1.0)
ARCHED_LUGS = [(-9.45, -8.1), (-1.75, -0.45), (8.1, 9.45)]
ARCHED_HOSE = (9.35, 1.1, 17.2)     # the boss for the brakes' hose at the back (x, y, its top)
ARCHED_TRIANGLES = 13000
# The aluminum single four-barrel intake's pad, in the plenum's middle.
PAD_SINGLE_X = -0.5
# The race cross-ram: a plenum along each side of the valley high over it (from x, to x,
# its inner and outer |y|, bottom, top, corners' radius), a pad on each (x, y), staggered so
# the carburetors fit, their pads' underside; each runner (wide, deep, straight out of its
# port, its bend) climbs across into the other side's plenum (its end there: |y|, z).
CROSSRAM_PLENUM = (-9.8, 8.9, 1.2, 5.0, 19.4, 22.0, 0.8)
CROSSRAM_PADS = [(-3.1, -3.1), (3.1, 3.1)]
CROSSRAM_PAD_Z = 23.1
CROSSRAM_RUNNER = (0.8, 2.2, 0.4, 1.5)
CROSSRAM_ENTRY = (3.0, 20.4)
# On each head's intake face, showing with the intake off: a port where each runner meets
# it (half long, half high, corner).
INTAKE_PORT = (0.85, 0.95, 0.35)
# The oval air cleaner over both carburetors: half the straight length, radius.
CLEANER = (4.1, 6.2)

DIST = (-10.3, 2.3)     # the distributor's axis (x, y), at the valley's right front
DIST_BOSS = (9.0, 10.9)  # its boss in the block, from, to (z)
DIST_VACUUM = (-0.5, -0.86, 0.0)
CLAMP_WAY = (-0.3, -1.0)
CLAMP_REACH = 1.6
COIL = (-12.4, -5.6, 12.0)

# The stock exhaust, as the 1966 photo's: cast iron shaped like headers. A flange on each
# port's pad, a thick runner out of each (straight out, then the bend's radius); the front
# two down to MANIFOLD_MID_Z, then back, the back two straight down and back, into a cast
# collector behind the back port (its mouth: x along the bank, |y|, z; its axis, down and
# back to the outlet's flange), flared open toward the runners (radius at the mouth and at
# the outlet, length).
MANIFOLD_FLANGE_T = 0.45
MANIFOLD_RUNNER_D = 1.75
MANIFOLD_OUT = (0.5, 1.2)
MANIFOLD_MID_Z = 5.4
MANIFOLD_LEAN = (0.7, 0.58, 0.0, 0.0)   # the front two drop leaning back, so they sweep into the collector
MANIFOLD_COLLECTOR = ((9.3, 12.2, 2.6), (0.8, 0.0, -0.6))
MANIFOLD_OUTLET_D = 2.2
MANIFOLD_FLARE = (3.0, 1.15, 3.6)
# Headers, as headers.py's are given: long tubes after Hooker's 5210 for the Challenger, shorties
# after a tight-tucked set for the older Chrysler Hemis (reference/parts/426/headers). A bank's
# ways are the collector's mouth and the tubes' corners as (x from the bank's middle,
# out, up) from the ports' middles.
HEADERS = {
    "shorty": {"dia": 1.875, "radius": 1.5, "neck": 0.25, "merge": (2.6, 0.7, 1.5), "fluted": 0.6},
    "long": {"dia": 2.0, "radius": 1.9, "neck": 0.25, "merge": (3.4, 2.4, 1.5), "fluted": 1.0}}
LONG_WAYS = {"mouth": (12.01, 1.47, -14.19), "axis": (0.95, 0.0, -0.31), "mouths": [(1, -1), (-1, -1), (-1, 1), (1, 1)], "out": (2.48, 2.85, 2.61, 2.52), "run": (2.62, 7.05, 2.0, 1.13), "via": {0: [(-0.66, 2.71, -10.3)], 2: [(3.63, 2.71, -7.88)]}}
SHORTY_WAYS = {"mouth": (0.91, 1.81, -7.78), "axis": (0.3, 0.0, -0.954), "mouths": [(1, -1), (-1, -1), (-1, 1), (1, 1)], "out": (2.65, 2.57, 2.59, 2.6), "run": (0.7, 1.89, 1.3, 0.71), "via": {}}
HEADER_WAYS = {"long": {1: LONG_WAYS, -1: LONG_WAYS}, "shorty": {1: SHORTY_WAYS, -1: SHORTY_WAYS}}
HEADER_BORE = (1.55, 1.25, 0.35)    # the ports in the flange: across, tall, corner
# The flange, off the gaskets: one bar over the four ports, (x from the bank's middle, v up from the
# ports' middles), its lower corners cut off.
HEADER_BAR = [(-8.5, -0.9), (8.5, -0.9), (9.1, -0.35), (9.1, 0.9), (-9.1, 0.9), (-9.1, -0.35)]

# Front: the timing cover's outline across (circles ((y, z), r) counterclockwise) out to the
# seal's face, the pump housing's pad on it out to its face, the pump's body on that, high
# up as the sculpt's.
TIMING_COVER = [((5.8, 0.0), 0.6), ((5.4, 4.0), 0.8), ((4.2, 7.5), 1.0), ((0.0, 10.6), 1.0),
                ((-4.2, 7.5), 1.0), ((-5.4, 4.0), 0.8), ((-5.8, 0.0), 0.6), ((-3.5, -3.4), 0.4),
                ((3.5, -3.4), 0.4)]
COVER_SEAL_X = -12.3
PUMP_PAD = [((0.0, 4.2), 1.8), ((4.0, 7.6), 1.4), ((0.0, 11.2), 1.3), ((-4.0, 7.6), 1.4)]
COVER_FACE = -13.0
PUMP = (0.0, 9.2)
PUMP_BODY = [((0.0, 5.8), 1.0), ((4.2, 8.0), 0.8), ((0.0, 9.2), 3.1), ((-4.2, 8.0), 0.8)]
PUMP_FACE = -14.4
THERMOSTAT = (-13.6, -2.0)
BALANCER = (-12.6, -14.6)       # back and front
BALANCER_R = 3.6
BELT_BACK = -14.75
CRANK_PULLEY_R = 3.5
PUMP_PULLEY_R = 4.3
FAN_X = -19.2
FAN_R = 9.0
ALTERNATOR = (7.8, 10.0)
ALT_PULLEY_R = 1.45
FUEL_PUMP = (-11.9, 5.2, 2.0)

# Bottom: the flywheel (front face, thickness, radius), the starter's axis (y, z), the oil
# pan, the drain, the oil pump and filter on the left. The pan as the sculpt's: the flange
# on the rail (its ends and half width), a tray under it the full width (its ends, half
# width, bottom), and the sump below lofted through sections along the crank (x, half
# width, bottom, the bottom corners' radius): the front deep and wide with a rounded front
# wall ending under the timing cover, stepping in narrower behind the middle and climbing
# toward the back, its corners rounder there, curving up into the back wall.
FLYWHEEL = (12.25, 0.9, 7.2)
STARTER = (8.8, -2.4)
PAN_FLANGE = (-12.4, 10.9)
PAN_FLANGE_Y = 7.3
PAN_TRAY = (-12.3, 10.8, 6.3, -3.85)
PAN_SECTIONS = [(-12.4, 5.4, -4.8, 0.6), (-12.2, 5.6, -8.0, 0.8), (-11.7, 5.7, -10.6, 0.9),
                (-10.9, 5.8, -11.9, 0.9), (-9.8, 5.8, -12.5, 0.9), (-3.0, 5.8, -12.5, 0.9),
                (-1.6, 5.0, -12.0, 1.0), (0.0, 4.8, -11.5, 1.1), (4.0, 5.2, -10.4, 1.8),
                (8.0, 5.0, -9.6, 2.2), (9.8, 4.8, -8.4, 2.2), (10.6, 4.6, -6.0, 1.6),
                (11.0, 4.5, -4.4, 0.4)]
PAN_DRAIN = (-7.0, -12.5)
OIL_FILTER = (-8.5, -7.6, -2.6)
OIL_FILTER_DIR = (0.0, -0.42, -0.91)

HEMI_ORANGE = {"name": "paint", "pbrMetallicRoughness": {
    "baseColorFactor": [0.80, 0.12, 0.015, 1], "metallicFactor": 0.2, "roughnessFactor": 0.45}}
CRINKLE = {"name": "crinkle black", "pbrMetallicRoughness": {
    "baseColorFactor": [0.025, 0.025, 0.025, 1], "metallicFactor": 0.1, "roughnessFactor": 0.85}}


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


def valley_z():
    return deck_inner(1)[1] - VALLEY_DROP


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
    return [bank_x(s, x) for x in BORE_X]


class Hemi(SBC):
    pass


# The block.

def wall_foot(s):
    return np.array([s * WALL_FOOT[0], WALL_FOOT[1]])


def outer_wall(s, t):
    """A point t of the way down bank s's outer wall from the deck's edge to its foot, and
    the wall's outward normal, both (y, z)."""
    a, b = deck_edge(s), wall_foot(s)
    along = unit(b - a)
    n = np.array([along[1], -along[0]])
    if n[0] * s < 0:
        n = -n
    return a + t * (b - a), n


def block_outline():
    """The block's outline across the engine (y, z), counterclockwise."""
    inner = deck_inner(1)
    vz = valley_z()
    fy, fz = WALL_FOOT
    right = [(SKIRT_Y, RAIL_Z), (SKIRT_Y, 0.0), (fy, 0.0), (fy, fz),
             tuple(deck_edge(1)), tuple(inner), (inner[0], vz)]
    left = [(-y, z) for y, z in reversed(right)]
    return ccw(right + left)


def block(d):
    sk = d.sketch("YZ", "Block", offset=BLOCK_FRONT)
    d.poly(block_outline())
    d.finish()
    d.extrude(sk, "engine_block", BLOCK_BACK - BLOCK_FRONT)

    # The valley's front and back walls, up to the decks' inner corners.
    inner = deck_inner(1)
    for k, (x0, x1) in enumerate(((BLOCK_FRONT, BLOCK_FRONT + 0.9), (BLOCK_BACK - 0.9, BLOCK_BACK))):
        sk = d.sketch("YZ", f"Valley wall {k}", offset=x0)
        right = [(inner[0], valley_z() - 0.2), tuple(inner)]
        d.poly(ccw(right + [(-y, z) for y, z in reversed(right)]))
        d.finish()
        d.extrude(sk, f"engine_block_end_wall_{k}", x1 - x0)

    # The tappet cover over the valley, a rib down its middle.
    hx, hy, top = VALLEY_COVER
    sk = d.sketch("XY", "Valley cover", offset=top - 0.15)
    d.rounded((-hx, -hy), (hx, hy), 0.5)
    d.finish()
    d.extrude(sk, "valley_cover", 0.15)
    sk = d.sketch("XY", "Valley cover rib", offset=top)
    d.rounded((-hx + 1.0, -0.6), (hx - 1.0, 0.6), 0.5)
    d.finish()
    d.extrude(sk, "valley_cover_rib", 0.25)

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

    for s in (1, -1):
        # Freeze plugs set in raised rings in the outer wall.
        c, n = outer_wall(s, FREEZE_PLUG_T)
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
        # The side mount's pad lower down, with its bolt bosses.
        c, n = outer_wall(s, 0.85)
        sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), f"Mount pad {s}")
        m = to2d(p3(MOUNT_X, c))
        d.rounded((m[0] - 1.9, m[1] - 0.55), (m[0] + 1.9, m[1] + 0.55), 0.35)
        d.finish()
        d.extrude(sk, f"engine_block_mount_{s}", 0.25)
        sk, to2d = d.plane(p3(0.0, c), (1, 0, 0), v3(n), f"Mount bosses {s}")
        for dx in (-1.3, 1.3):
            d.circle(to2d(p3(MOUNT_X + dx, c)), 0.38)
        d.finish()
        d.extrude(sk, f"engine_block_mount_bosses_{s}", 0.42)


# The insides.

def throw_angle(s, i):
    return THROWS[i] - s * 45


def bore_cut():
    return max(em.piston_depth(throw_angle(s, i), STROKE, ROD) for s in (1, -1) for i in range(4)) + 1.0


def deck_holes():
    """The deck's small holes (x along the bank, a in from the outer edge, radius)."""
    ob, ib, br = DECK_BOLTS
    ow, iw, wr = DECK_WATER
    return ([(x, a, br) for x in HEAD_BOLT_X for a in (ob, ib)] +
            [(x, a, wr) for x in BORE_X for a in (ow, iw)])


def deck(d):
    """The bores cut down each bank, and the machined deck plate round them with its holes."""
    for s in (1, -1):
        u = bank(s)[0]
        # The cut starts a little above the deck: from on it, the kernel fails imprinting.
        lift = 0.05
        sk, to2d = d.plane(p3(0.0, deck_edge(s) + lift * u), (1, 0, 0), v3(u), f"Bores {s}")
        for x in BORE_X:
            c = to2d(p3(bank_x(s, x), on_head(s, DECK_OUT, lift)))
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*c), radius=round(BORE / 2 * MM, 4), sides=36))
        d.finish()
        d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(bore_cut() + lift), direction="negative",
                       operation="cut", targets=["engine_block"], name=f"Bores cut {s}"))
        sk, to2d = d.plane(p3(0.0, deck_edge(s)), (1, 0, 0), v3(u), f"Deck {s}")
        c0 = to2d(p3(bank_x(s, -HEAD_HALF), on_head(s, 0.0, 0.0)))
        c1 = to2d(p3(bank_x(s, HEAD_HALF), on_head(s, DECK_OUT + DECK_IN, 0.0)))
        d.c.append(cmd("sketch.rectangle.two_point", p0=skp(min(c0[0], c1[0]), min(c0[1], c1[1])),
                       p1=skp(max(c0[0], c1[0]), max(c0[1], c1[1]))))
        for x in BORE_X:
            c = to2d(p3(bank_x(s, x), on_head(s, DECK_OUT, 0.0)))
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*c), radius=round(BORE / 2 * MM, 4), sides=36))
        for x, a, r in deck_holes():
            c = to2d(p3(bank_x(s, x), on_head(s, a, 0.0)))
            d.c.append(cmd("sketch.polygon.inscribed", center=skp(*c), radius=round(r * MM, 4), sides=10))
        d.finish()
        d.extrude(sk, f"engine_block_deck_{s}", DECK_PLATE)


# The heads.

def head_outline(s, outline=HEAD):
    return [tuple(on_head(s, a, h)) for a, h in outline]


def heads(d):
    bevel = HEAD_END_BEVEL
    for s in (1, -1):
        x0, x1 = bank_x(s, -HEAD_HALF), bank_x(s, HEAD_HALF)
        sk = d.sketch("YZ", f"Head {s}", offset=x0 + bevel)
        d.poly(ccw(head_outline(s)))
        d.finish()
        d.extrude(sk, f"cylinder_head_{s}", x1 - x0 - 2 * bevel)
        # Each end lofted from a smaller outline at the face out to the full one.
        small = shrunk(head_outline(s), bevel * 0.6)
        for k, (xf, xb) in enumerate(((x0, x0 + bevel), (x1, x1 - bevel))):
            sks = []
            for x, outline in ((xf, small), (xb, head_outline(s))):
                sk = d.sketch("YZ", f"Head {s} end {k} at {x:.3f}", offset=x)
                d.poly(ccw(outline))
                d.finish()
                sks.append(sk)
            d.loft(f"cylinder_head_{s} ({10 + 10 * k})", sks)

        # The exhaust ports' pads, their bolts and the dark openings.
        f0, up, n = exhaust_face(s)
        pc = port_center(s)
        sk, to2d = d.plane(p3(0.0, pc), (1, 0, 0), v3(n), f"Port pads {s}")
        first = 1
        for x in port_xs(s):
            pts = [(np.array(to2d(p3(x + dx, pc + v * up))), r) for dx, v, r in PORT_PAD]
            c = sum(p for p, _ in pts) / len(pts)
            pts.sort(key=lambda pr: math.atan2(*(pr[0] - c)[::-1]))
            d.c += outline_commands(*hull_outline([(tuple(p), r) for p, r in pts]), first=first)
            first += len(pts)
        d.finish()
        d.extrude(sk, f"cylinder_head_{s} (40)", PORT_PAD_T, start_offset=inch(-0.1))
        w, h, r = PORT_OPENING
        sk, to2d = d.plane(p3(0.0, pc + (PORT_PAD_T - 0.01) * n), (1, 0, 0), v3(n), f"Port openings {s}")
        for x in port_xs(s):
            c = to2d(p3(x, pc + (PORT_PAD_T - 0.01) * n))
            d.rounded((c[0] - w / 2, c[1] - h / 2), (c[0] + w / 2, c[1] + h / 2), r)
        d.finish()
        d.extrude(sk, f"cylinder_head_{s}_ports", 0.02)
        sk, to2d = d.plane(p3(0.0, pc + PORT_PAD_T * n), (1, 0, 0), v3(n), f"Port bolts {s}")
        for x in port_xs(s):
            for dx in (-PORT_BOLT_X, PORT_BOLT_X):
                d.hexagon(to2d(p3(x + dx, pc + PORT_PAD_T * n)), 0.5)
        d.finish()
        d.extrude(sk, f"exhaust_port_bolts_{s}", 0.3)

        # The lower head bolts on their bosses up the outer side.
        u = bank(s)[0]
        a, h0, h1, h2 = HEAD_BOLT_LEDGE
        for k, x in enumerate(HEAD_BOLT_X):
            base = p3(bank_x(s, x), on_head(s, a, h0))
            d.cylinder(f"cylinder_head_{s}_bosses ({10 + 10 * k})", base, v3(u), 0.95, h1 - h0)
        sk, to2d = d.plane(p3(0.0, on_head(s, a, h1)), (1, 0, 0), v3(u), f"Head bolts {s}")
        for x in HEAD_BOLT_X:
            d.hexagon(to2d(p3(bank_x(s, x), on_head(s, a, h1))), 0.62)
        d.finish()
        d.extrude(sk, f"head_bolts_{s}", h2 - h1)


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


def cover_frame(s):
    """at(x, c, lift) and way(x, c, lift) in 3D on bank s's rail, its head turned with it."""
    o, across, up = rail_frame(s)
    o, axes = p3(bank_x(s, 0.0), o), np.array([[s, 0.0, 0.0], v3(across), v3(up)], float)
    return (lambda x, c, u: o + np.array([x, c, u]) @ axes), (lambda x, c, u: np.array([x, c, u]) @ axes)


def cover_outline(inset=0.0, outer=None):
    """The covers' outline on the rail, (x, c), drawn in by inset (on the outer side by outer)."""
    from shapely.geometry import Polygon
    c0, c1, half, _ = COVER_FLANGE
    (xf, cf), (xb, cb) = COVER_CORNERS
    p = Polygon([(-half, c0), (half, c0), (half, cb), (xb, c1), (xf, c1), (-half, cf)])
    r = COVER_ROUND
    p = p.buffer(-r, join_style=2).buffer(r, quad_segs=6).buffer(-inset, quad_segs=6)
    if outer is not None:
        p = p.intersection(Polygon([(-20, c0 + outer), (20, c0 + outer), (20, 20), (-20, 20)]))
    return p


def cover_body_outline(corner=0.0):
    """The body's foot: in from the flange, its corners rounded, bitten in round the bolts."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    bites = unary_union([Point(b).buffer(COVER_BITE, quad_segs=8) for b in COVER_BOLTS])
    foot = cover_outline(COVER_WALL).buffer(-corner, join_style=2).buffer(corner, quad_segs=10)
    return foot.difference(bites).buffer(-0.12, quad_segs=3).buffer(0.12, quad_segs=3)


@functools.lru_cache(1)
def cover_ends():
    """What the covers' ends and cut corners leave, the long sides left open: the region the
    cast covers' tops roll down to the edges of."""
    from shapely.geometry import Polygon
    half = COVER_FLANGE[2]
    c1 = COVER_FLANGE[1]
    (xf, cf), (xb, cb) = COVER_CORNERS
    kf, kb = (xf + half) / (c1 - cf), (xb - half) / (c1 - cb)
    far = c1 + 1.5
    p = Polygon([(-half, -9), (half, -9), (half, cb), (half + kb * (far - cb), far), (-half + kf * (far - cf), far), (-half, cf)])
    return p.buffer(-COVER_WALL, join_style=2).buffer(-COVER_NOSE, join_style=2).buffer(COVER_NOSE, quad_segs=10)


def cover_height(x, c, sloped=True):
    """How high the covers' top stands off the flange, its edges rounded over: the section, and
    the pressing's sloped front end, or without sloped the cast covers' rounded ends."""
    sc, sl = np.array(COVER_SECTION).T
    x, c = np.asarray(x, float), np.asarray(c, float)
    total = 0.0
    ring = [(0.0, 0.0)] + [(r * math.cos(q), r * math.sin(q)) for r, n in ((0.5, 6), (1.0, 10)) for q in np.arange(n) * 2 * math.pi / n]
    for dx, dc in ring:
        h = np.interp(c + dc * COVER_EDGE, sc, sl)
        if sloped:
            x0, h0, k = COVER_END_SLOPE
            h = np.minimum(h, h0 + k * (x + dx * COVER_EDGE - x0))
        total = total + h
    h = total / len(ring)
    if sloped:
        return h
    import shapely
    ends = cover_ends()
    pts = shapely.points(np.broadcast_to(x, np.shape(h)), np.broadcast_to(c, np.shape(h)))
    e = np.where(shapely.contains(ends, pts), shapely.distance(ends.exterior, pts), 0.0)
    q = np.clip(1 - e / COVER_NOSE, 0, 1)
    return h - np.minimum(COVER_NOSE_DROP, 0.55 * h) * (1 - np.sqrt(1 - q * q))


def cover_shell(s, foot, sloped=True, panel=None):
    """The body on bank s from foot up off the rail: [its skin, the skin inside panel (a shape
    in x and c)]."""
    from shapely.geometry import box
    at, way = cover_frame(s)
    r = COVER_EDGE
    base = cover_body_outline(0.0 if sloped else COVER_NOSE)
    # Rings up the wall and in round its top edge.
    xy = np.array(base.exterior.coords)[:-1]
    pts = []
    for a, b in zip(xy, np.roll(xy, -1, axis=0)):
        long_ = np.linalg.norm(b - a)
        step = 0.9 if abs(b[1] - a[1]) < 1e-6 and max(abs(a[0]), abs(b[0])) < 9.0 else 0.2
        n = max(int(math.ceil(long_ / step)), 1)
        pts += [a + (b - a) * k / n for k in range(n)]
    pts = np.array(pts)
    edge = np.roll(pts, -1, axis=0) - pts
    normal = np.stack([edge[:, 1], -edge[:, 0]], axis=1) / np.linalg.norm(edge, axis=1)[:, None]
    normal = normal + np.roll(normal, 1, axis=0)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    if not base.exterior.is_ccw:
        normal = -normal

    def top(q):
        return foot + cover_height(q[:, 0], q[:, 1], sloped)

    rows, ways = [np.column_stack([pts, np.full(len(pts), foot)])], [np.column_stack([normal, np.zeros(len(pts))])]
    for t in np.linspace(0.0, math.pi / 2, 5):
        q = pts - normal * r * (1 - math.cos(t))
        rows.append(np.column_stack([q, top(q) - r * (1 - math.sin(t))]))
        ways.append(np.column_stack([normal * math.cos(t), np.full(len(pts), math.sin(t))]))
    m = len(pts)
    p = np.array([at(*q) for row in rows for q in row])
    n = np.array([way(*unit(q)) for row in ways for q in row])

    def slope_way(x, c):
        e = 0.03
        return way(*unit([-(cover_height(x + e, c, sloped) - cover_height(x - e, c, sloped)) / (2 * e),
                          -(cover_height(x, c + e, sloped) - cover_height(x, c - e, sloped)) / (2 * e), 1.0]))

    n[-m:] = [slope_way(*q[:2]) for q in rows[-1]]
    tris = []
    for i in range(len(rows) - 1):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            tris += [[a, b, b + m], [a, b + m, a + m]]
    skin = [em.orient(p, n, tris)]
    # The top inside them, in cells fine where it bends.
    inner = base.buffer(-r + 0.004)
    cs = sorted(set(np.round(np.concatenate([np.arange(-0.2, 8.6, 0.55), *[np.arange(c - 0.24, c + 0.25, 0.12) for c, _ in COVER_SECTION[2:8]]]), 3)))
    xs = [-10.2, -9.6, -9.2, -8.9, -8.6, -8.4, -8.2, -8.0, -7.8, -7.4, -6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0, 8.0, 9.0, 10.2]
    if not sloped:
        xs = [-10.2, *np.arange(-9.84, -7.9, 0.14), -6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0, *np.arange(8.02, 9.9, 0.14), 10.2]
    black = []
    for x0, x1 in zip(xs, xs[1:]):
        for c0, c1 in zip(cs, cs[1:]):
            cell = inner.intersection(box(x0, c0, x1, c1))
            for shape, out in ((cell if panel is None else cell.difference(panel), skin), (None if panel is None else cell.intersection(panel), black)):
                for g in ([] if shape is None or shape.is_empty else getattr(shape, "geoms", [shape])):
                    if g.geom_type != "Polygon" or g.area < 1e-5:
                        continue
                    flat, idx = triangulated(g)
                    h = top(flat)
                    out.append(em.orient([at(x, c, u) for (x, c), u in zip(flat, h)], [slope_way(x, c) for x, c in flat], idx.tolist()))
    return [em.merge(skin), em.merge(black) if black else None]


def triangulated(poly):
    """A flat shape's corners and the triangles between them."""
    import mapbox_earcut
    rings = [np.array(q.coords)[:-1, :2] for q in [poly.exterior, *poly.interiors]]
    flat = np.vstack(rings)
    return flat, mapbox_earcut.triangulate_float64(flat, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)


def plate(s, shape, u0, u1):
    """A flat plate of a shape in x and c on bank s's rail, from u0 up to u1."""
    at, way = cover_frame(s)
    xy = np.array(shape.exterior.coords)[:-1]
    if not shape.exterior.is_ccw:
        xy = xy[::-1]
    pieces = []
    for u, side in ((u1, 1.0), (u0, -1.0)):
        flat, idx = triangulated(shape)
        pieces.append(em.orient([at(x, c, u) for x, c in flat], [way(0, 0, side)] * len(flat), idx.tolist()))
    edge = np.roll(xy, -1, axis=0) - xy
    normal = np.stack([edge[:, 1], -edge[:, 0]], axis=1) / np.linalg.norm(edge, axis=1)[:, None]
    normal = normal + np.roll(normal, 1, axis=0)
    normal = np.array([way(*unit(q), 0.0) for q in normal])
    m = len(xy)
    pieces.append(em.orient([at(x, c, u) for u in (u0, u1) for x, c in xy], np.vstack([normal, normal]),
                            [t for k in range(m) for t in ([k, (k + 1) % m, m + (k + 1) % m], [k, m + (k + 1) % m, m + k])]))
    return em.merge(pieces)


def plug_seats(s, foot):
    """Where each plug's seal sits on bank s's cover's strip, front to back: its middle and the
    strip's way up there."""
    at, way = cover_frame(s)
    lift = float(cover_height(0.0, PLUG_C))
    fall = float(cover_height(0.0, PLUG_C + 0.2) - cover_height(0.0, PLUG_C - 0.2)) / 0.4
    return [(at(x * s + PLUG_ALONG, PLUG_C, foot + lift), way(*unit([0.0, -fall, 1.0]))) for x in BORE_X]


def plug_seal(at, up):
    """A plug tube's rubber seal, its boot's nub standing in the middle."""
    r = PLUG_SEAL_R
    return lathe(at, up, [(-0.05, r), (0.07, r), (0.12, r - 0.06), (0.1, r - 0.2), (0.07, 0.42), (0.12, 0.3), (0.3, 0.24), (0.32, 0.2), (0.32, 0.0)], 28)


def cover_bolt(at, up):
    """One of the covers' bolts with its washer."""
    return em.merge([lathe(at, up, [(0, 0.21), (0.035, 0.21), (0.045, 0.19), (0.045, 0)], 16), hexagon(at + up * 0.045, up, 0.36, 0.2)])


def valve_covers():
    """The stock covers, pressed steel in crinkle black: {name: mesh}."""
    out = {}
    foot = COVER_FLANGE[3]
    for s in (1, -1):
        at, way = cover_frame(s)
        up = way(0, 0, 1)
        out[f"valve_cover_{s}"] = plate(s, cover_outline(), 0.0, foot)
        out[f"valve_cover_body_{s}"] = cover_shell(s, foot)[0]
        for i, (p, n) in enumerate(plug_seats(s, foot)):
            out[f"valve_cover_well_{s}_{i}"] = plug_seal(p, n)
        for i, (x, c) in enumerate(COVER_BOLTS):
            out[f"valve_bolt_{s}_{i}"] = cover_bolt(at(x, c, foot), up)
        x, c = VENT
        out.update(cover_vent(s, at(x, c, foot + float(cover_height(x, c)) - 0.35), up))
    return out


def cover_vent(s, at, up, neck=0.75):
    """The oil filler cap on the left cover, the breather on the right, on a neck that tall."""
    if s < 0:
        return {"valve_cover_filler_neck": lathe(at, up, [(0, 0.62), (neck, 0.62)], 28),
                "oil_filler_cap": lathe(at + up * (neck - 0.05), up, [(0, 0.6), (0, 0.84), (0.05, 0.88), (0.36, 0.88), (0.46, 0.78), (0.46, 0)], 36)}
    return {"valve_cover_breather_neck": lathe(at, up, [(0, 0.5), (neck, 0.5)], 28),
            "valve_cover_breather": lathe(at + up * (neck - 0.05), up, [(0, 0.5), (0, 0.84), (0.05, 0.88), (0.6, 0.88), (0.7, 0.78), (0.7, 0)], 36)}


def rocker_pockets(d):
    """The pockets cut in the heads' tops for the rocker gear."""
    depth = ROCKER_POCKET[0]
    for s in (1, -1):
        at, way = cover_frame(s)
        sk, to2d = d.plane(at(0, 0, 0), (1, 0, 0), way(0, 0, 1), f"Rocker pocket {s}")
        d.poly(ccw([to2d(at(x, c, 0.0)) for x, c in rocker_pocket_outline()]))
        d.finish()
        # From a little above the rail, or rounding can leave a skin over the pocket.
        d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(depth + 0.05), direction="negative",
                       start_offset=inch(0.05), operation="cut", targets=[f"cylinder_head_{s}"], name=f"Rocker pocket cut {s}"))


def rocker_pocket_outline():
    """The pocket's outline in x and c, wide of the covers' bolts."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    _, outer, inset = ROCKER_POCKET
    lobes = unary_union([Point(b).buffer(0.42, quad_segs=4) for b in COVER_BOLTS])
    p = cover_outline(inset, outer).difference(lobes).buffer(-0.12, quad_segs=2).buffer(0.12, quad_segs=2).simplify(0.012)
    return [tuple(q) for q in np.array(p.exterior.coords)[:-1]]


# The intake.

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
    """The intake's heights: the floor's underside and top, the runners' port height, the
    carb pads' underside."""
    z0 = on_head(1, INTAKE_FACE_A + INTAKE_FLANGE[2], INTAKE_FLANGE[0])[1] - 0.45
    _, zp, _ = runner_port()
    return z0, z0 + INTAKE_FLOOR_T, zp, PAD_Z


def web_under(d, name, x, w, path):
    """The casting under a runner's rise, so it never shows an underside: in the upright
    plane at x, w wide, from the centerline path (y, z) down to the floor and back along it
    to the flange's face."""
    zf = intake_levels()[1] - 0.05
    sgn = 1.0 if path[0][0] > 0 else -1.0
    pts = list(path) + [(path[-1][0], zf), (sgn * flange_face_y(), zf)]
    sk = d.sketch("YZ", f"{name} web", offset=x - w / 2)
    d.poly(ccw([(float(y), float(z)) for y, z in pts]))
    d.finish()
    d.extrude(sk, name, w)


def runner(d, name, x, s, top, w, h, to_y, climb):
    """make_sbf.py's runner, straight in: a square runner with rounded corners from bank
    s's port at x, up and in out of the port at climb degrees, a bend over level, and on
    across into the plenum's side at to_y."""
    yp, zp, _ = runner_port()
    th = math.radians(climb)
    y0, z0 = yp + RUNNER_BURY * math.cos(th), zp - RUNNER_BURY * math.sin(th)
    zc = top - h / 2
    rise = zc - z0
    room = abs(to_y - s * y0)
    fit = (room - rise / math.tan(th)) / (math.sin(th) - (1 - math.cos(th)) / math.tan(th))
    r1 = min(RUNNER_BENDS[0], 0.9 * rise / (1 - math.cos(th)), fit)
    if r1 < 0.15:
        sys.exit(f"{name}: no room to bend over ({room:.2f} in across for a {rise:.2f} in rise)")
    lead = max((rise - r1 * (1 - math.cos(th))) / math.sin(th), 0.05)

    def world(u):
        return [round(float(c) * MM, 4) for c in (x, s * (y0 - u[0]), z0 + u[1])]

    u1 = lead * np.array([math.cos(th), math.sin(th)])
    c = u1 + r1 * np.array([math.sin(th), -math.cos(th)])
    u2 = c + np.array([0.0, r1])
    u3 = np.array([room, u2[1]])
    mid = math.pi / 2 + th / 2
    sk = d.sketch("XY", f"{name} path")
    d.c.append(cmd("sketch.options", sketch_3d=True))
    d.c.append(cmd("sketch.line3d", points=[world((0.0, 0.0)), world(u1)]))
    d.c.append(cmd("sketch.arc3d", start=world(u1), through=world(c + r1 * np.array([math.cos(mid), math.sin(mid)])),
                   end=world(u2)))
    path = ["w1", "w2"]
    if u3[0] - u2[0] > 0.05:
        d.c.append(cmd("sketch.line3d", points=[world(u2), world(u3)]))
        path.append("w3")
    d.finish()
    p0 = np.array([x, s * y0, z0])
    out = np.array([0.0, -s * math.cos(th), math.sin(th)])
    prof, to2d = d.plane(p0, (1, 0, 0), out, f"{name} section")
    cx, cy = to2d(p0)
    d.rounded((cx - w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), RUNNER_CORNER)
    d.finish()
    d.body(name, "solid.sweep", sketch=prof, path_sketch=sk, path=path)
    web_under(d, name.replace("_runner_", "_web_"), x, w, rise_path(y0, z0, s, th, r1, lead, u3[0]))


def floor_outline():
    """The intake's floor from above (x, y), counterclockwise: each half as long as its
    head, the right half stopping short at the front for the distributor, rounded off."""
    from shapely.geometry import box
    fy = flange_face_y() + 0.3
    halves = []
    for s in (1, -1):
        x0, x1 = bank_x(s, -HEAD_HALF) + FLOOR_INSET, bank_x(s, HEAD_HALF) - FLOOR_INSET
        if s == 1:
            x0 = INTAKE_FRONT_RIGHT
        y0, y1 = sorted((0.0, s * fy))
        halves.append(box(x0, y0 - 0.4 * (s == 1), x1, y1 + 0.4 * (s == -1)))
    shape = halves[0].union(halves[1]).buffer(0.35, 4).buffer(-0.7, 4).buffer(0.35, 4).simplify(0.01)
    return ccw([tuple(map(float, q)) for q in list(shape.exterior.coords)[:-1]])


def plenum_outline():
    from shapely.geometry import box
    x0, x1, hy = PLENUM
    lx0, lx1, ly = PLENUM_LOBE
    shape = box(x0, -hy, x1, hy).union(box(lx0, -hy, lx1, ly))
    shape = shape.buffer(-0.9, 4).buffer(0.9, 4).buffer(0.4, 4).buffer(-0.4, 4).simplify(0.01)
    return ccw([tuple(map(float, q)) for q in list(shape.exterior.coords)[:-1]])


def intake(d, style):
    """The Street Hemi's dual-quad intake (stock), the aluminum single four-barrel
    (aluminum) or the race cross-ram (crossram): the same floor, flanges and bolts on the
    heads, and each style's runners, plenum and pads."""
    z0, z1, zp, pad_z = intake_levels()
    nm = "intake_manifold"
    sk = d.sketch("XY", "Intake floor", offset=z0)
    d.poly(floor_outline())
    d.finish()
    d.extrude(sk, nm, z1 - z0)

    t0, t1, thick = INTAKE_FLANGE
    for s in (1, -1):
        f0, up, n = intake_face(s)
        xa, xb = bank_x(s, -HEAD_HALF) + 0.1, bank_x(s, HEAD_HALF) - 0.1
        if s == 1:
            xa = INTAKE_FRONT_RIGHT
        sk, to2d = d.plane(p3(0.0, f0), (1, 0, 0), v3(n), f"Intake flange {s}")
        d.rounded(to2d(p3(xa, f0 + t0 * up)), to2d(p3(xb, f0 + t1 * up)), 0.3)
        d.finish()
        d.extrude(sk, f"{nm}_flange_{s}", thick)
        bolt = f0 + INTAKE_BOLT_T * up + thick * n
        xs = [bank_x(s, x) for x in INTAKE_BOLT_X if xa + 0.5 < bank_x(s, x) < xb - 0.5]
        sk, to2d = d.plane(p3(0.0, bolt), (1, 0, 0), v3(n), f"Intake bolt bosses {s}")
        for x in xs:
            d.circle(to2d(p3(x, bolt)), 0.48)
        d.finish()
        d.extrude(sk, f"{nm}_bolt_bosses_{s}", 0.15, start_offset=inch(-0.05))
        sk, to2d = d.plane(p3(0.0, bolt), (1, 0, 0), v3(n), f"Intake bolts {s}")
        for x in xs:
            d.hexagon(to2d(p3(x, bolt)), 0.5)
        d.finish()
        d.extrude(sk, f"intake_bolts_{s}", 0.28, start_offset=inch(0.1))

    if style == "crossram":
        cross_ram(d)
        return

    for k, (i, s, top, w, h, end, climb) in enumerate(INTAKE_RUNNERS):
        runner(d, f"{nm}_runner_{k}", bank_x(s, BORE_X[i]), s, zp + top, w, h, s * end, climb)

    # The plenum along the middle, from the floor up, and the pads on it.
    sk = d.sketch("XY", "Plenum", offset=z1 - 0.1)
    d.poly(plenum_outline())
    d.finish()
    d.extrude(sk, f"{nm}_plenum", PLENUM_TOP - z1 + 0.1)
    pads = [(PAD_SINGLE_X, 0.0)]
    for j, (cx, cy) in enumerate(pads):
        carb_pad(d, j, cx, cy, PLENUM_TOP, pad_z)


def street_studs():
    return [(cx + x, sy * y) for cx in PADS_X for x, y in PAD_BOSSES for sy in (1, -1)]


def street_plate():
    """The plate's outline from above: straight sides, ears at the corners, its ends hollowed between."""
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    (x0, x1), half, r = STREET_ENDS, STREET_HALF, STREET_EAR
    studs = street_studs()
    e0, e1 = min(q[0] for q in studs), max(q[0] for q in studs)
    y = studs[0][1]
    body = Polygon([(e0, half), (e0 - 0.3, y - 0.3), (x0, y - 1.15), (x0, 1.15 - y), (e0 - 0.3, 0.3 - y), (e0, -half),
                    (e1, -half), (e1 + 0.3, 0.3 - y), (x1, 1.15 - y), (x1, y - 1.15), (e1 + 0.3, y - 0.3), (e1, half)])
    ring = unary_union([body, *(Point(q).buffer(r, 24) for q in studs if q[0] in (e0, e1))])
    ring = ring.buffer(0.3, 24).buffer(-0.6, 24).buffer(0.3, 24).simplify(0.004)
    return ccw([tuple(map(float, q)) for q in list(ring.exterior.coords)[:-1]])


def street_bolts(s):
    """The bolts of bank s from above, front to back."""
    return [(bank_x(s, x + dx), s * STREET_BOLT[1]) for x in BORE_X for dx in (-STREET_BOLT[0], STREET_BOLT[0])]


def street_lugs():
    """The left bank's lugs: (x from, to, the tapped hole's x)."""
    out = []
    for k, way in STREET_LUGS:
        x = street_bolts(-1)[k][0]
        out.append((*sorted((x - way * 0.42, x + way * 1.12)), x + way * 0.72))
    return out


def street_field(p):
    """The Street Hemi intake's casting, less its machined plate."""
    z0, z1, _, _ = intake_levels()
    x, y, z = p.T
    out = np.abs(y)
    # Its pieces, each drafted walls up to a rounded edge at its own level's roof.
    a, b, slope = STREET_FALL
    roofs = {"high": np.interp(out, *zip(*eased(STREET_HIGH, 80))) - slope * (np.maximum(-a - x, 0) + np.maximum(x - b, 0)),
             "low": np.interp(out, *zip(*eased(STREET_LOW, 80)))}
    solid = None
    for level, ring in STREET_PIECES:
        roof = roofs[level]
        walls = ca.outline(x, y, rounded(ring, 0.2)) - 0.06 * np.maximum(roof - z, 0)
        piece = ca.smax(walls, (z - roof) * 0.86, 0.45 if level == "high" else 0.28)
        solid = piece if solid is None else ca.smin(solid, piece, 0.22)
    long, wide, high = STREET_SHELF
    solid = ca.smin(solid, ca.box(p, (-long, -wide, z0), (long, wide, high), 0.15), 0.2)
    # The boss for the brakes' hose, the block over the heat tubes, the rib down the front.
    solid = ca.smin(solid, ca.post(p, (*STREET_HOSE[:2], z0), (0, 0, 1), 0.4, STREET_HOSE[2] - z0, 0.05, 0.03), 0.3)
    heat = ca.smin(ca.box(p, (7.5, 0.1, z0), (9.65, 2.6, 15.35), 0.15), ca.box(p, (7.5, -2.6, z0), (9.3, 0.4, 15.0), 0.15), 0.12)
    solid = ca.smin(solid, heat, 0.3)
    face, mid, half, high = STREET_RIB
    rib = ca.smax(ca.box(p, (face, mid - half, z0), (-8.3, mid + half, high), 0.1), (z - high + 0.5 * np.maximum(-10.0 - x, 0)) * 0.9, 0.12)
    for h in (14.95, 16.0):
        rib = ca.smax(rib, -ca.post(p, (face + 0.35, mid, h), (-1, 0, 0), 0.13, 1.0, 0.01), 0.02)
    solid = ca.smin(solid, rib, 0.12)
    # The floor over the valley.
    solid = ca.smin(solid, ca.smax(ca.outline(x, y, floor_outline()), np.maximum(z0 - z, z - z1), 0.1), 0.3)
    for q in STREET_END_BOLTS:
        solid = ca.smin(solid, ca.post(p, (*q, z0), (0, 0, 1), 0.36, z1 + 0.06 - z0, 0.03, 0.03), 0.1)
    for s in (1, -1):
        # The rail on the head, its bolts' bosses, the lugs.
        rail = [(3.9, z1), (4.3, z0 - 0.2), (6.6, z0 + 1.0), (6.6, STREET_RAIL), (5.1, STREET_RAIL), (4.7, z1 + 0.25)]
        mid = bank_x(s, 0.0)
        bar = ca.smax(ca.outline(s * y, z, rail), np.abs(x - mid) - STREET_LONG, 0.12)
        solid = ca.smin(solid, bar, 0.25)
        r, high = STREET_BOSS
        for q in street_bolts(s):
            solid = ca.smin(solid, ca.post(p, (*q, 14.4), (0, 0, 1), r, high - 14.4, 0.04, 0.03), 0.16)
        if s < 0:
            for xa, xb, hole in street_lugs():
                lug = ca.box(p, (xa, -STREET_BOLT[1] - 0.42, 14.4), (xb, -STREET_BOLT[1] + 0.42, high), 0.08)
                solid = ca.smax(solid, -ca.box(p, (xa, -STREET_BOLT[1] - 0.9, high), (xb, -STREET_BOLT[1] + 0.42, high + 3), 0.03), 0.06)
                lug = ca.smax(lug, -ca.post(p, (hole, -STREET_BOLT[1], high - 0.3), (0, 0, 1), 0.13, 1.0, 0.01), 0.03)
                solid = ca.smin(solid, lug, 0.05)
        # Room for each bolt's head and a socket, and nothing into the head.
        for q in street_bolts(s):
            solid = ca.smax(solid, -ca.post(p, (*q, high), (0, 0, 1), 0.43, 3.0, 0.03), 0.04)
        solid = ca.smax(solid, s * y - STREET_BOLT[1] - 0.46, 0.08)
        solid = np.maximum(solid, 0.012 - on_face(p, s)[:, 2])
    # Room for the distributor, then the bores and the oval.
    solid = ca.smax(solid, -ca.post(p, (*DIST, 12.0), (0, 0, 1), 2.16, 12.0), 0.05)
    for k, cx in enumerate(PADS_X):
        for bx, by, r in STREET_BORES:
            solid = ca.smax(solid, -ca.post(p, (cx + bx, by, STREET_FOOT - 0.05), (0, 0, 1), r + 0.06, 4.0, 0.02), 0.03)
        if k:       # the back one's front pair open into one another
            bx, by, r = STREET_BORES[0]
            slot = np.hypot(x - cx - bx, np.maximum(np.abs(y) - by, 0)) - r - 0.07
            solid = ca.smax(solid, -np.maximum(slot, 17.15 - z), 0.03)
            solid = ca.smax(solid, -np.maximum(np.maximum(slot, STREET_FOOT - z), 0.1 - y), 0.03)
    ox, ow, ol, right, left = STREET_OVAL
    oval = np.hypot(x - ox, np.maximum(out - (ol - ow), 0)) - ow - 0.02
    for deep, half in ((min(right, left), -9.0), (max(right, left), y if left > right else -y)):
        solid = ca.smax(solid, -ca.smax(ca.smax(oval, STREET_TOP - deep - z, 0.15), half, 0.1), 0.04)
    for q in street_studs():
        solid = ca.smax(solid, -ca.post(p, (*q, 17.0), (0, 0, 1), 0.18, 3.0, 0.02), 0.02)
    return np.maximum(ca.smax(solid, z - (STREET_TOP - STREET_THICK + 0.02), 0.03), z0 - z)


def street_intake(d):
    """What is machined on the Street Hemi's intake and screwed into it: the plate both carburetors
    stand on, the bolts, the brakes' hose fitting. The casting is street_meshes()."""
    nm = "intake_manifold"
    sk = d.sketch("XY", "Carb plate", offset=STREET_TOP - STREET_THICK)
    d.poly(street_plate())
    for k, cx in enumerate(PADS_X):
        for x, y, r in STREET_BORES[2 * k:]:
            d.circle((cx + x, y), r)
        if k:
            x, y, r = STREET_BORES[0]
            d.rounded((cx + x - r - 0.07, -y - r - 0.07), (cx + x + r + 0.07, y + r + 0.07), r + 0.065)
    for q in street_studs():
        d.circle(q, 0.16)
    ox, ow, ol, _, _ = STREET_OVAL
    d.rounded((ox - ow, -ol), (ox + ow, ol), ow - 0.005)
    d.finish()
    d.extrude(sk, f"{nm}_pad", STREET_THICK)
    for s in (1, -1):
        sk = d.sketch("XY", f"Intake bolts {s}", offset=STREET_BOSS[1])
        for k, q in enumerate(street_bolts(s)):
            if k != STREET_TURNED[s]:
                d.hexagon(q, 0.5)
        d.finish()
        d.extrude(sk, f"intake_bolts_{s}", 0.28)
        # The one the hood screen turns, and draws itself.
        sk = d.sketch("XY", f"Intake bolt turned {s}", offset=STREET_BOSS[1])
        d.hexagon(street_bolts(s)[STREET_TURNED[s]], 0.5)
        d.finish()
        d.extrude(sk, f"intake_bolts_turned_{s}", 0.28)
    sk = d.sketch("XY", "Intake end bolts", offset=intake_levels()[1] + 0.06)
    for q in STREET_END_BOLTS:
        d.hexagon(q, 0.5)
    d.finish()
    d.extrude(sk, "intake_bolts_end", 0.26)
    x, y, z = STREET_HOSE
    sk = d.sketch("XY", "Intake hose fitting", offset=z)
    d.hexagon((x, y), 0.55)
    d.finish()
    d.extrude(sk, "intake_bolts_fitting", 0.25)
    d.cylinder("intake_bolts_fitting (10)", (x, y, z + 0.2), (0, 0, 1), 0.34, 0.5)


def street_meshes():
    """{name: mesh} in inches: the Street Hemi intake's casting and the dark down its bores."""
    z0, under = intake_levels()[0], STREET_TOP - STREET_THICK
    return {"intake_manifold_casting": ca.skin(street_field, (-11.4, -6.9, z0 - 0.15), (10.8, 6.9, STREET_TOP + 0.1), 0.09, STREET_TRIANGLES),
            "intake_manifold_plenum_floor": em.merge([em.disc((cx + x, y, STREET_FOOT + 0.03), (0, 0, 1), r + 0.03, 24) for cx in PADS_X for x, y, r in STREET_BORES] +
                                                     [em.tube_wall((cx + x, y, STREET_FOOT + 0.03), (0, 0, 1), r + 0.02, (17.12 if k and i < 2 else under) - STREET_FOOT - 0.03, 24, True)
                                                      for k, cx in enumerate(PADS_X) for i, (x, y, r) in enumerate(STREET_BORES) if not (k and i == 0)])}


def arched_studs():
    return [(cx + x, sy * y) for cx in PADS_X for x, y in PAD_BOSSES for sy in (1, -1)]


def arched_plate():
    """The plate's outline from above: straight sides, an ear at each corner stud, hollow between."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    x0, x1, hy, _, r = ARCHED_PLATE
    ends = [q for q in arched_studs() if not x0 + 0.5 < q[0] < x1 - 0.5]
    ears = [unary_union([Point(q).buffer(r), Point(q[0] * 0.8, q[1] * 0.75).buffer(0.8)]).convex_hull for q in ends]
    ring = unary_union([box(x0, -hy, x1, hy).buffer(-0.3).buffer(0.3), *ears]).buffer(0.4).buffer(-0.4).simplify(0.01)
    return ccw([tuple(map(float, q)) for q in list(ring.exterior.coords)[:-1]])


def rounded(ring, r):
    """An outline with its corners rounded to r."""
    from shapely.geometry import Polygon
    return list(Polygon(ring).buffer(-r, 24).buffer(r, 48).simplify(0.0004).exterior.coords)[:-1]


def eased(pairs, n=40):
    """(along, value) pairs with a smooth curve drawn through them."""
    from scipy.interpolate import PchipInterpolator
    t = np.linspace(pairs[0][0], pairs[-1][0], n)
    return list(zip(t, PchipInterpolator(*zip(*pairs))(t)))


def on_face(p, s):
    """Points as (x, up bank s's intake face, off it toward the valley)."""
    f0, up, n = intake_face(s)
    q = p[:, 1:] - f0
    return np.stack([p[:, 0], q @ up, q @ n], axis=1)


def arched_bolts(s):
    """The bolts of bank s, x along it."""
    return [bank_x(s, x + dx) for x in BORE_X for dx in (-ARCHED_BOLT[0], ARCHED_BOLT[0])]


def arched_field(p):
    """The arched intake's casting, less its machined plate."""
    z0, z1, _, _ = intake_levels()
    x, y, z = p.T
    px0, px1, hy, thick, _ = ARCHED_PLATE
    top = PAD_Z + PAD[2] - thick
    # The floor over the valley, the plenum down the middle, a post up to each ear.
    solid = ca.smax(ca.outline(x, y, floor_outline()), np.maximum(z0 - z, z - z1), 0.1)
    q = np.stack([np.maximum(px0 + 0.35 - x, x - px1 + 0.35), np.abs(y) - hy + 0.3], axis=1) - 0.06 * np.maximum(top - z, 0)[:, None] + 0.4
    body = np.hypot(*np.maximum(q, 0).T) + np.minimum(q.max(axis=1), 0) - 0.4
    for ex, ey in arched_studs():
        if not px0 + 0.5 < ex < px1 - 0.5:
            body = ca.smin(body, ca.post(p, (ex, ey, 17.0), (0, 0, 1), 0.36, 4.0, 0.03, 0.12), 0.45)
    # The hoods over the ends, the front one over to the left and the back one to the right.
    hood = rounded(ARCHED_HOOD, 1.3)
    for s in (1, -1):
        ring = [(s * u + (0.0 if s > 0 else -0.6), s * v) for u, v in hood]
        side = ca.outline(x, y, ring) - 0.05 * np.maximum(ARCHED_HOOD_TOP - z, 0)
        # Its top falls away outward to the flange.
        fall = ARCHED_HOOD_TOP - 0.16 * np.maximum(s * y - 1.6, 0) ** 2 - 0.1 * np.maximum(np.abs(x) - 7.2, 0) ** 2
        body = ca.smin(body, ca.smax(side, (z - fall) * 0.85, 1.5), 0.5)
    ya, yb = ARCHED_RUN
    tops, wide = eased(ARCHED_TOPS), eased(ARCHED_WIDE)
    for s in (1, -1):
        for at, lean in zip(BORE_X, ARCHED_LEAN):
            at = bank_x(s, at)
            path = [(at, s * ya), (at, s * (ya - 1.3)), (at + 0.45 * lean, s * (ya - 2.3)), (at + lean, s * yb)]
            body = ca.smin(body, ca.runner(p, path, tops, wide, ARCHED_ROUND, 0.09), 0.5)
    # The block over the heat tubes at the back, the boss for the brakes' hose, the rib down the front.
    heat = ca.smin(ca.box(p, (8.0, -2.0, z0), (10.0, 2.3, 15.9), 0.2), ca.box(p, (9.4, -1.5, z0), (10.35, 1.8, 15.5), 0.12), 0.15)
    solid = ca.smin(solid, heat, 0.4)
    solid = ca.smin(solid, ca.post(p, (*ARCHED_HOSE[:2], z0), (0, 0, 1), 0.52, ARCHED_HOSE[2] - z0, 0.06, 0.06), 0.4)
    solid = ca.smin(solid, ca.smin(ca.box(p, (-10.4, -2.35, z0), (-8.0, -1.45, 17.9), 0.15), ca.post(p, (-10.2, -1.9, 16.9), (-1, 0, 0), 0.27, 0.6, 0.06), 0.1), 0.3)
    flat = ca.smax(body, z - top - 0.02, 0.03)
    solid = ca.smin(solid, flat, 0.6)
    # The flange on each head, its bolts' bosses and the lugs.
    t0, t1, wide = INTAKE_FLANGE
    for s in (1, -1):
        f = on_face(p, s)
        xa, xb = bank_x(s, -HEAD_HALF) + 0.1, bank_x(s, HEAD_HALF) - 0.1
        solid = ca.smin(solid, ca.box(f, (xa, t0, -0.3), (xb, t1, wide), 0.14), 0.45)
        r, high = ARCHED_BOSS
        for bx in arched_bolts(s):
            solid = ca.smin(solid, ca.post(f, (bx, ARCHED_BOLT[1], 0.2), (0, 0, 1), r, high - 0.2, 0.05, 0.1), 0.22)
        if s < 0:
            for a, b in ARCHED_LUGS:
                solid = ca.smin(solid, ca.box(f, (bank_x(s, a), ARCHED_BOLT[1] - 0.46, 0.2), (bank_x(s, b), ARCHED_BOLT[1] + 0.46, high), 0.1), 0.18)
        solid = np.maximum(solid, np.maximum(0.012 - f[:, 2], f[:, 1] - t1 - 0.06))
        # A spanner's room over each bolt's head.
        for bx in arched_bolts(s):
            solid = ca.smax(solid, -ca.post(f, (bx, ARCHED_BOLT[1], high), (0, 0, 1), 0.35, 0.45, 0.04), 0.12)
    # Room for the distributor, then the bores and the oval.
    solid = ca.smax(solid, -ca.post(p, (*DIST, 12.0), (0, 0, 1), 2.3, 12.0), 0.15)
    for cx in PADS_X:
        for bx, by, r in ARCHED_BORES:
            solid = ca.smax(solid, -ca.post(p, (cx + bx, by, ARCHED_BORE_FOOT), (0, 0, 1), r + 0.02, 4.0, 0.02), 0.03)
    ox, ow, ol, right, left = ARCHED_OVAL
    oval = np.hypot(x - ox, np.maximum(np.abs(y) - (ol - ow), 0)) - ow - 0.02
    foot = np.where(y > 0, PAD_Z - right, PAD_Z - left)
    return np.maximum(ca.smax(solid, -ca.smax(oval, foot - z, 0.15), 0.04), z0 - z)


def arched_intake(d):
    """What is machined on the arched intake and screwed into it: the plate both carburetors
    stand on, the bolts, the brakes' hose fitting. The casting is arched_meshes()."""
    nm = "intake_manifold"
    *_, thick, _ = ARCHED_PLATE
    sk = d.sketch("XY", "Carb plate", offset=PAD_Z + PAD[2] - thick)
    d.poly(arched_plate())
    for cx in PADS_X:
        for x, y, r in ARCHED_BORES:
            d.circle((cx + x, y), r)
    for q in arched_studs():
        d.circle(q, 0.17)
    ox, ow, ol, _, _ = ARCHED_OVAL
    d.rounded((ox - ow, -ol), (ox + ow, ol), ow - 0.005)
    d.finish()
    d.extrude(sk, f"{nm}_pad", thick)
    for s in (1, -1):
        f0, up, n = intake_face(s)
        at = f0 + ARCHED_BOLT[1] * up + ARCHED_BOSS[1] * n
        sk, to2d = d.plane(p3(0.0, at), (1, 0, 0), v3(n), f"Intake bolts {s}")
        for bx in arched_bolts(s):
            d.hexagon(to2d(p3(bx, at)), 0.5)
        d.finish()
        d.extrude(sk, f"intake_bolts_{s}", 0.28)
    x, y, z = ARCHED_HOSE
    sk = d.sketch("XY", "Intake hose fitting", offset=z)
    d.hexagon((x, y), 0.7)
    d.finish()
    d.extrude(sk, "intake_bolts_fitting", 0.3)
    d.cylinder("intake_bolts_fitting (10)", (x, y, z + 0.25), (0, 0, 1), 0.42, 0.55)


def arched_meshes():
    """{name: mesh} in inches: the arched intake's casting and the dark down its bores."""
    z0 = intake_levels()[0]
    return {"intake_manifold_casting": ca.skin(arched_field, (-11.4, -6.9, z0 - 0.15), (10.8, 6.9, 20.9), 0.1, ARCHED_TRIANGLES),
            "intake_manifold_plenum_floor": em.merge([em.disc((cx + x, y, ARCHED_BORE_FOOT + 0.03), (0, 0, 1), r, 20)
                                                      for cx in PADS_X for x, y, r in ARCHED_BORES])}


def carb_pad(d, j, cx, cy, under, pad_z):
    """A carb pad at (cx, cy), as make_sbf.py's: a neck up off what is under it (from
    `under`), its walls round the pad's openings up to the pad, which runs round its
    studs' bosses."""
    nm = "intake_manifold"
    px, py, pt = PAD
    floor = pad_z - PLENUM_FLOOR

    def openings(first):
        (sx0, sy0), (sx1, sy1), sr = PAD_SLOT
        d.c += outline_commands(*hull_outline([((cx + sx0, cy + sy0), sr), ((cx + sx1, cy + sy1), sr)]),
                                first=first)
        for x, y in PAD_HOLES:
            d.circle((cx + x, cy + y), PAD_HOLE_R)

    if floor - under > 0.15:
        sk = d.sketch("XY", f"Pad neck {j}", offset=under - 0.1)
        d.rounded((cx - px - 0.1, cy - py - 0.1), (cx + px + 0.1, cy + py + 0.1), 0.8)
        d.finish()
        d.extrude(sk, f"{nm}_neck ({10 + j})", floor - under + 0.1, taper="3 deg")
    corners = [((cx + sx * (px + 0.1 - 0.8), cy + sy * (py + 0.1 - 0.8)), 0.8)
               for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    sk = d.sketch("XY", f"Plenum walls {j}", offset=floor)
    d.c += outline_commands(*hull_outline(corners))
    openings(5)
    d.finish()
    d.extrude(sk, f"{nm}_plenum_walls ({10 + j})", pad_z - floor)
    sk = d.sketch("XY", f"Plenum floor {j}", offset=floor)
    openings(1)
    d.finish()
    d.extrude(sk, f"{nm}_plenum_floor ({10 + j})", 0.02)
    bosses = [(cx + x, cy + sy * y) for x, y in PAD_BOSSES for sy in (1, -1)]
    sk = d.sketch("XY", f"Carb pad {j}", offset=pad_z)
    mid = np.mean(bosses, axis=0)
    ring = sorted(bosses, key=lambda q: math.atan2(q[1] - mid[1], q[0] - mid[0]))
    d.c += outline_commands(*hull_outline([(q, PAD_BOSS_R) for q in ring]))
    openings(5)
    d.finish()
    d.extrude(sk, f"{nm}_pad ({10 + j})", pt)
    sk = d.sketch("XY", f"Pad bosses {j}", offset=under - 0.1)
    for q in bosses:
        d.circle(q, 0.45)
    d.finish()
    d.extrude(sk, f"{nm}_pad_bosses ({10 + j})", pad_z + pt + 0.12 - (under - 0.1))


def cross_ram(d):
    """The race cross-ram: a plenum box along each side of the valley high over it, a
    four-barrel on each, staggered so the two fit; each bank's runners climb out of its
    ports and across the valley into the other side's plenum, narrow and tall so the two
    banks' runners pass between each other where they cross."""
    nm = "intake_manifold"
    yp, zp, _ = runner_port()
    w, h, lead, bend = CROSSRAM_RUNNER
    x0, x1, y_in, y_out, z_bottom, z_top, corner = CROSSRAM_PLENUM
    for k, (i, s) in enumerate((i, s) for s in (1, -1) for i in range(4)):
        x = bank_x(s, BORE_X[i])
        out = np.array([0.0, -s * S45, S45])
        p0 = np.array([x, s * yp, zp]) - RUNNER_BURY * out
        target = np.array([x, -s * CROSSRAM_ENTRY[0], CROSSRAM_ENTRY[1]])
        e1, e2, (a0, a1, c, q, tt) = tube_path(p0, out, target, lead, bend)
        name = f"{nm}_runner_{k}"
        sk, _ = d.plane(p0, e1, np.cross(e1, e2), f"{name} path")
        d.c.append(cmd("sketch.line", infer=False, points=[skp(*a0), skp(*a1)]))
        d.c.append(cmd("sketch.arc.center_point", center=skp(*c), start="l1.end", end=skp(*q)))
        d.c.append(cmd("sketch.line", infer=False, points=["a1.end", skp(*tt)]))
        d.finish()
        prof, to2d = d.plane(p0, (1, 0, 0), out, f"{name} section")
        cx, cy = to2d(p0)
        d.rounded((cx - w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), 0.3)
        d.finish()
        d.body(name, "solid.sweep", sketch=prof, path_sketch=sk, path=["l1", "a1", "l2"])
    for j, s in enumerate((-1, 1)):
        sk = d.sketch("XY", f"Cross-ram plenum {j}", offset=z_bottom)
        d.rounded((x0, min(s * y_in, s * y_out)), (x1, max(s * y_in, s * y_out)), corner)
        d.finish()
        d.extrude(sk, f"{nm}_plenum ({10 + j})", z_top - z_bottom)
        cx, cy = CROSSRAM_PADS[j]
        carb_pad(d, j, cx, cy, z_top, CROSSRAM_PAD_Z)


def carburetor(d, x, j):
    """make_sbc.py's square-flange four-barrel on pad j at x; returns its top."""
    z = STREET_TOP
    sfx = f" ({100 + 10 * j})"
    d.box("carburetor_base" + sfx, (x - 2.8, -2.65, z), (x + 2.8, 2.65, z + 0.75))
    z += 0.75
    d.box("carburetor" + sfx, (x - 2.25, -2.5, z), (x + 2.25, 2.5, z + 1.5))
    for end, x0, x1 in (("front", -4.0, -2.25), ("back", 2.25, 4.0)):
        sk = d.sketch("XY", f"Bowl {end} {j}", offset=z - 0.15)
        d.rounded((x + x0, -2.35), (x + x1, 2.35), 0.45)
        d.finish()
        d.extrude(sk, f"carburetor_bowl_{end}" + sfx, 2.55)
        sx = x0 if end == "front" else x1
        d.cylinder(f"carburetor_bowl_screw_{end}" + sfx, (x + sx, 1.6, z + 1.9), (np.sign(sx), 0, 0), 0.4, 0.15)
    z += 1.5
    d.box("carburetor_air_horn" + sfx, (x - 2.25, -2.5, z), (x + 2.25, 2.5, z + 0.35))
    z += 0.35
    sk = d.sketch("XY", f"Air cleaner ring {j}", offset=z)
    d.circle((x, 0), 2.5625)
    d.circle((x, 0), 2.35)
    d.finish()
    d.extrude(sk, "carburetor_ring" + sfx, 0.55)
    for tx in (-0.91, 0.91):
        for ty in (-0.95, 0.95):
            d.cylinder(f"carb_throat_{tx}_{ty}" + sfx, (x + tx, ty, z), (0, 0, 1), 1.56 if tx < 0 else 1.69, 0.04)
    return z + 0.55


def stadium(cx, half, r, n_end=16):
    """An oval (x, y) round the line from cx - half to cx + half, r out, counterclockwise,
    with the outward normals."""
    pts, nrm = [], []
    for k in range(n_end + 1):
        t = -math.pi / 2 + math.pi * k / n_end
        nrm.append((math.cos(t), math.sin(t)))
        pts.append((cx + half + r * math.cos(t), r * math.sin(t)))
    for k in range(n_end + 1):
        t = math.pi / 2 + math.pi * k / n_end
        nrm.append((math.cos(t), math.sin(t)))
        pts.append((cx - half + r * math.cos(t), r * math.sin(t)))
    return pts, nrm


def pleated(cx, half, r, depth, pitch=0.24):
    """The oval at r with pleats depth deep every pitch along it."""
    from shapely.geometry import LineString
    pts, _ = stadium(cx, half, r, 24)
    ring = LineString(pts + [pts[0]])
    n = int(ring.length / pitch) * 2
    out = []
    for k in range(n):
        p = ring.interpolate(ring.length * k / n)
        q = ring.interpolate(ring.length * (k + 0.5) / n)
        tx, ty = q.x - p.x, q.y - p.y
        ln = math.hypot(tx, ty)
        nx, ny = ty / ln, -tx / ln
        dd = 0.0 if k % 2 == 0 else -depth
        out.append((p.x + nx * dd, p.y + ny * dd))
    return out


def air_cleaner(d, zb):
    """One long oval air cleaner over both carburetors: the pan, the pleated element, the
    lid, a stud and wing nut over each carburetor."""
    cx = sum(PADS_X) / 2
    half, r = CLEANER
    pan, _ = stadium(cx, half, r)
    sk = d.sketch("XY", "Air cleaner pan", offset=zb)
    d.poly(ccw(pan))
    d.finish()
    d.extrude(sk, "air_cleaner_base", 0.12)
    sk = d.sketch("XY", "Air cleaner rim", offset=zb + 0.12)
    d.poly(ccw(pan))
    d.poly(ccw(stadium(cx, half, r - 0.15)[0]))
    d.finish()
    d.extrude(sk, "air_cleaner_base (10)", 0.48)
    sk = d.sketch("XY", "Element", offset=zb + 0.12)
    d.poly(ccw(pleated(cx, half, r - 0.3, 0.22)))
    d.poly(ccw(stadium(cx, half, r - 1.1)[0]))
    d.finish()
    d.extrude(sk, "air_cleaner_element", 2.6)
    zl = zb + 2.72
    sk = d.sketch("XY", "Air cleaner lid", offset=zl - 0.45)
    d.poly(ccw(pan))
    d.poly(ccw(stadium(cx, half, r - 0.15)[0]))
    d.finish()
    d.extrude(sk, "air_cleaner_lid", 0.45)
    sk = d.sketch("XY", "Air cleaner lid top", offset=zl)
    d.poly(ccw(pan))
    d.finish()
    d.extrude(sk, "air_cleaner_lid (10)", 0.55, taper="-45 deg")
    for j, x in enumerate(PADS_X):
        d.cylinder(f"air_cleaner_stud ({10 + j})", (x, 0, zl + 0.5), (0, 0, 1), 0.3, 0.6)
        d.cylinder(f"air_cleaner_wingnut ({10 + j})", (x, 0, zl + 0.55), (0, 0, 1), 0.75, 0.5)
        sk = d.sketch("XZ", f"Wing nut {j}", offset=0.0)
        for side in (1, -1):
            d.poly([(x + side * 0.3, -(zl + 0.6)), (x + side * 1.25, -(zl + 0.85)),
                    (x + side * 1.35, -(zl + 1.4)), (x + side * 0.95, -(zl + 1.45)),
                    (x + side * 0.3, -(zl + 1.05))])
        d.finish()
        d.extrude(sk, f"air_cleaner_wingnut_wings ({10 + j})", 0.12, "symmetric")


def clamp_bolt():
    way = unit(CLAMP_WAY)
    return DIST[0] + CLAMP_REACH * way[0], DIST[1] + CLAMP_REACH * way[1]


def distributor(d):
    """Only the outside: its boss up out of the valley's front, the housing, the cap, the
    vacuum advance off to the left, the hold-down clamp."""
    x, y = DIST
    zb0, z = DIST_BOSS
    d.cylinder("engine_block_distributor_boss", (x, y, zb0), (0, 0, 1), 2.3, z - zb0)
    bx, by = clamp_bolt()
    d.cylinder("engine_block_distributor_boss (10)", (bx, by, zb0), (0, 0, 1), 0.95, z - zb0 + 0.25)
    o = np.array([x, y, 0.0])
    d.revolve("distributor_body", o, (0, 0, 1), (1, 0, 0),
              [(z - 0.3, 0.0), (z - 0.3, 0.64), (z + 0.25, 0.64), (z + 0.25, 0.95), (z + 0.45, 0.95),
               (z + 0.45, 0.7), (z + 1.75, 0.7), (z + 1.85, 1.75), (z + 2.15, 1.75), (z + 2.15, 0.0)])
    d.revolve("distributor_cap", o, (0, 0, 1), (1, 0, 0),
              [(z + 2.1, 0.0), (z + 2.1, 1.95), (z + 2.4, 2.02), (z + 2.6, 1.95), (z + 3.7, 1.95),
               (z + 3.95, 1.6), (z + 4.75, 1.62), (z + 4.95, 1.48), (z + 5.05, 1.2), (z + 5.05, 0.0)])
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8
        base = o + np.array([1.15 * math.cos(t), 1.15 * math.sin(t), z + 4.75])
        d.cylinder(f"distributor_cap_tower_{k}", base, (0, 0, 1), 0.62, 0.85)
    d.cylinder("distributor_cap_coil_tower", o + np.array([0, 0, z + 4.85]), (0, 0, 1), 0.72, 1.05)
    arm = unit(DIST_VACUUM)
    za = z + 1.8
    d.cylinder("distributor_vacuum_arm", o + np.array([0, 0, za]) + 0.6 * arm, arm, 0.6, 0.8)
    d.cylinder("distributor_vacuum", o + np.array([0, 0, za]) + 1.35 * arm, arm, 2.2, 1.1)
    d.cone("distributor_vacuum_end", o + np.array([0, 0, za]) + 2.45 * arm, arm, 1.1, 0.6, 0.35)
    d.cylinder("distributor_vacuum_nipple", o + np.array([0, 0, za]) + 2.8 * arm, arm, 0.25, 0.45)
    way = unit(CLAMP_WAY)
    sk = d.sketch("XY", "Distributor clamp", offset=z + 0.45)
    d.c += outline_commands(*hull_outline([((x + 0.55 * way[0], y + 0.55 * way[1]), 0.35), ((bx, by), 0.35)]))
    d.finish()
    d.extrude(sk, "distributor_clamp", 0.2)
    d.cylinder("distributor_clamp_bolt", (bx, by, z + 0.65), (0, 0, 1), 0.55, 0.3)


def coil(d):
    """The coil standing on its bracket off the left head's front."""
    x, y, z = COIL
    d.revolve("ignition_coil", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z, 0.0), (z, 1.05), (z + 4.9, 1.05), (z + 5.1, 1.15), (z + 5.45, 1.15),
               (z + 5.55, 0.95), (z + 5.55, 0.0)])
    d.revolve("ignition_coil_tower", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z + 5.5, 0.0), (z + 5.5, 0.42), (z + 6.05, 0.38), (z + 6.15, 0.25), (z + 6.15, 0.0)])
    d.revolve("ignition_coil_bracket", (x, y, 0.0), (0, 0, 1), (1, 0, 0),
              [(z + 1.8, 1.0), (z + 1.8, 1.17), (z + 2.5, 1.17), (z + 2.5, 1.0)])
    head = bank_x(-1, -HEAD_HALF)
    d.box("ignition_coil_strap", (x + 1.0, y - 0.5, z + 1.9), (head + 0.05, y + 0.5, z + 2.3))


# Exhaust manifolds and headers.

def primaries(d, s, front, axis, name, dia, out, mid_z, spread, lean, direct=()):
    """Four tubes from bank s's ports, each out of its port, bent down to mid_z and then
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


def iron_manifolds(d):
    """Cast iron, shaped like headers as the 1966 photo's: a flange on each port's pad, a
    thick runner out of each, down and back into a cast collector behind the back port,
    its outlet down and back to a round two-bolt flange."""
    (cx, cy, cz), axis = MANIFOLD_COLLECTOR
    axis = unit(axis)
    for s in (1, -1):
        _, up, n = exhaust_face(s)
        pc = port_center(s)
        sk, to2d = d.plane(p3(0.0, pc), (1, 0, 0), v3(n), f"Manifold flanges {s}")
        first = 1
        for x in port_xs(s):
            pts = [(np.array(to2d(p3(x + dx, pc + v * up))), rr) for dx, v, rr in PORT_PAD]
            c = sum(p for p, _ in pts) / len(pts)
            pts.sort(key=lambda pr: math.atan2(*(pr[0] - c)[::-1]))
            d.c += outline_commands(*hull_outline([(tuple(p), rr) for p, rr in pts]), first=first)
            first += len(pts)
        d.finish()
        d.extrude(sk, f"exhaust_manifold_{s}", MANIFOLD_FLANGE_T, start_offset=inch(PORT_PAD_T))

        front = np.array([bank_x(s, cx), s * cy, cz])
        primaries(d, s, front, axis, "exhaust_manifold_runner", MANIFOLD_RUNNER_D, MANIFOLD_OUT,
                  MANIFOLD_MID_Z, 0.75, MANIFOLD_LEAN, direct=(2, 3))
        r0, r1, length = MANIFOLD_FLARE
        d.cone(f"exhaust_manifold_collector_{s}", front - (length - 1.6) * axis, axis, r0, r1, length)
        d.cylinder(f"exhaust_manifold_outlet_{s}", front + 1.4 * axis, axis, 2.2, 1.8)    # from inside the cone
        end = front + 3.2 * axis
        across = unit(np.cross(axis, [0, 0, 1]))
        sk, to2d = d.plane(end, across, axis, f"Manifold outlet flange {s}")
        o = to2d(end)
        d.c += outline_commands(*hull_outline([((o[0], o[1] - 0.35), 1.15), ((o[0] + 1.85, o[1]), 0.42),
                                               ((o[0], o[1] + 0.35), 1.15), ((o[0] - 1.85, o[1]), 0.42)]))
        d.circle(o, MANIFOLD_OUTLET_D / 2 - 0.2)
        d.finish()
        d.extrude(sk, f"exhaust_manifold_outlet_flange_{s}", 0.4)
        d.cylinder(f"exhaust_manifold_bore_{s}", end - 0.6 * axis, axis, MANIFOLD_OUTLET_D - 0.45, 0.02)


def header_flange():
    """The headers' flange, (x from the bank's middle, v up from the ports' middles), as a list of points."""
    from shapely.geometry import Polygon
    return list(Polygon(HEADER_BAR).buffer(-0.3).buffer(0.3, 8).simplify(0.012).exterior.coords)[:-1]


def header_frame(s):
    """The middle of bank s's ports on their pads' faces, the way up the face and out of it, in 3D."""
    _, up, n = exhaust_face(s)
    return p3(bank_x(s, 0.0), port_center(s) + PORT_FACE * n), v3(up), v3(n)


def header_routes(style, s):
    """Bank s's four primaries' ways and its collector's mouth and axis (headers.py), and the set."""
    o, _, n = header_frame(s)
    at = lambda x, out, up: o + np.array([x, s * out, up])
    ways = HEADER_WAYS[style][s]
    mouth = at(*ways["mouth"])
    corners = {k: [(p[0] - mouth[0], abs(p[1]), p[2]) for p in (at(*q) for q in via)] for k, via in ways["via"].items()}
    h = {**HEADERS[style], **ways, "via": corners}
    routes, axis = hd.routes(h, s, mouth, [(at(x, 0.0, 0.0), n) for x in BORE_X])
    return routes, mouth, axis, h


def header_meshes(style):
    """{name: mesh} in inches: the primaries."""
    out = {}
    for s in (1, -1):
        routes, _, _, h = header_routes(style, s)
        out.update({f"exhaust_runner_{s}_{k}": hd.primary(h, route, header_frame(s)[2], HEADER_BORE[:2]) for k, route in enumerate(routes)})
    return out


def headers(d, style):
    """A set of headers alone: on each head one flange over the four ports with its bolts, the
    collector and its flange. The primaries between them are header_meshes()."""
    bolts = [(x + dx, 0.0) for x in BORE_X for dx in (-PORT_BOLT_X, PORT_BOLT_X)]
    for s in (1, -1):
        o, up, n = header_frame(s)
        hd.flange(d, s, o, up, n, header_flange(), [(x, 0.0) for x in BORE_X], HEADER_BORE, bolts)
        hd.bolts(d, s, o, up, n, bolts)
        _, mouth, axis, h = header_routes(style, s)
        hd.collector(d, s, h, mouth, axis)


# The front of the engine.

def front(d):
    def turned(name, yz, profile):
        d.revolve(name, p3(0.0, yz), (1, 0, 0), (0, 0, 1), profile)

    # Timing cover over the block's front, round the crank and up to the pump housing's pad.
    sk = d.sketch("YZ", "Timing cover", offset=BLOCK_FRONT)
    d.c += outline_commands(*hull_outline(TIMING_COVER))
    d.finish()
    d.extrude(sk, "timing_cover", BLOCK_FRONT - COVER_SEAL_X, "negative")
    sk = d.sketch("YZ", "Timing cover pump pad", offset=COVER_SEAL_X)
    d.c += outline_commands(*hull_outline(PUMP_PAD))
    d.finish()
    d.extrude(sk, "timing_cover_pad", COVER_SEAL_X - COVER_FACE, "negative")

    # The water pump: the body on the pad, the snout, the hub; its inlet low on the left,
    # the heater fitting on the right; the thermostat housing on top, its neck forward.
    py, pz = PUMP
    sk = d.sketch("YZ", "Water pump", offset=COVER_FACE)
    d.c += outline_commands(*hull_outline(PUMP_BODY))
    d.finish()
    d.extrude(sk, "water_pump_housing", COVER_FACE - PUMP_FACE, "negative")
    d.cone("water_pump_snout", (PUMP_FACE, py, pz), (-1, 0, 0), 2.3, 1.1, PUMP_FACE - BELT_BACK + 1.2)
    hose_neck(d, "water_pump_inlet", np.array([PUMP_FACE + 0.6, -2.6, 6.6]), unit([-0.3, -0.7, -0.65]),
              0.85, 0.68, 3.0, 1.5)
    hose_neck(d, "water_pump_heater", np.array([PUMP_FACE + 0.3, 2.4, 11.2]), unit([-0.6, 0.35, 0.72]),
              0.4, 0.27, 1.3, 0.8)
    tx, ty = THERMOSTAT
    seat = pz + math.sqrt(PUMP_BODY[2][1] ** 2 - ty ** 2) - 0.3
    d.cylinder("thermostat_housing", (tx, ty, seat), (0, 0, 1), 2.2, 0.5)
    d.revolve("thermostat_dome", (tx, ty, 0.0), (0, 0, 1), (1, 0, 0),
              [(seat + 0.45, 0.0), (seat + 0.45, 1.0), (seat + 0.95, 0.95), (seat + 1.3, 0.75), (seat + 1.45, 0.0)])
    neck = np.array([tx, ty, seat + 0.8])
    dirn = unit([-0.75, 0.0, 0.66])
    hose_neck(d, "thermostat_neck", neck, dirn, 0.72, 0.56, 2.1, 1.3)
    d.cylinder("thermostat_bead", neck + 1.6 * dirn, dirn, 1.6, 0.16)

    # The balancer and the crank pulley, turned about the crank.
    b0, b1 = BALANCER
    turned("harmonic_balancer", (0.0, 0.0),
           [(COVER_SEAL_X, 0.0), (COVER_SEAL_X, 1.3), (b0, 1.3), (b0, BALANCER_R), (b1, BALANCER_R), (b1, 0.0)])
    turned("harmonic_balancer_ring", (0.0, 0.0),
           [(b0 - 0.35, BALANCER_R - 0.75), (b0 - 0.35, BALANCER_R + 0.01), (b0 - 0.5, BALANCER_R + 0.01),
            (b0 - 0.5, BALANCER_R - 0.75)])
    rim, x_front = grooves(BELT_BACK, 2, CRANK_PULLEY_R, CRANK_PULLEY_R - 0.42)
    turned("crank_pulley", (0.0, 0.0), [(b1, 0.0), (b1, CRANK_PULLEY_R)] + rim + [(x_front, 0.0)])
    turned("crank_bolt", (0.0, 0.0), [(x_front, 0.0), (x_front, 0.55), (x_front - 0.5, 0.55),
                                       (x_front - 0.5, 0.0)])

    # The pump's pulley, dished forward to its web on the hub, the fan on a spacer.
    rim, x_front = grooves(BELT_BACK, 2, PUMP_PULLEY_R, PUMP_PULLEY_R - 0.42)
    turned("upper_pulley", PUMP, [(BELT_BACK, PUMP_PULLEY_R - 0.55)] + rim
           + [(x_front, 0.6), (x_front + 0.2, 0.6), (x_front + 0.2, PUMP_PULLEY_R - 0.55)])
    d.cylinder("fan_spacer", (x_front, py, pz), (-1, 0, 0), 2.5, x_front - FAN_X - 0.1)
    d.cylinder("fan_hub", (FAN_X + 0.08, py, pz), (-1, 0, 0), 5.0, 0.16)
    center = np.array([FAN_X, py, pz])
    sections = [(2.1, 0.95, 38), (5.5, 1.8, 30), (8.0, 2.05, 23), (FAN_R, 1.35, 20)]
    for k in range(4):
        t = math.radians(45 + 90 * k)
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
    ring = [((0.0, 0.0), CRANK_PULLEY_R - 0.2), (ALTERNATOR, ALT_PULLEY_R - 0.2), (PUMP, PUMP_PULLEY_R - 0.2)]
    sk = d.sketch("YZ", "Belt", offset=belt_x)
    d.c += outline_commands(*hull_outline(ring))
    d.c += outline_commands(*hull_outline([(c, r + 0.33) for c, r in ring]), first=len(ring) + 1)
    d.finish()
    d.extrude(sk, "belt", 0.5, "symmetric")


def alternator(d):
    """make_sbc.py's alternator, high on the right as the sculpt's."""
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
    sk = d.sketch("YZ", "Alternator bracket", offset=COVER_FACE)
    d.c += outline_commands(*hull_outline([(ear, 0.6), (PUMP_PAD[1][0], 0.7)]))
    d.finish()
    d.extrude(sk, "accessory_bracket_right", 0.3, "negative")


def fuel_pump(d):
    """The mechanical fuel pump on the right front of the block, its body out to the
    right, the domed bowl, a line fitting front and back."""
    x, y, z = FUEL_PUMP
    d.cylinder("fuel_pump_mount", (x, y - 0.3, z), (0, 1, 0), 2.4, 0.9)
    d.cylinder("fuel_pump", (x, y + 0.6, z), (0, 1, 0), 2.9, 0.9)
    d.revolve("fuel_pump_bowl", (x, y + 1.5, z), (0, 1, 0), (0, 0, 1),
              [(0.0, 0.0), (0.0, 1.45), (0.4, 1.4), (0.75, 1.05), (0.85, 0.0)])
    for k, dx in enumerate((-1.0, 1.0)):
        d.cylinder(f"fuel_pump_fitting_{k}", (x, y + 1.0, z), (dx, 0, 0), 0.35, 1.9)


# The bottom.

def pan_section(w, top, bottom_z, r, n=6):
    """The sump's section across (y, z): straight sides w out from the middle from top down
    to the bottom's corners, rounded at r, the same number of points whatever the size."""
    pts = [(w, top)]
    for k in range(n + 1):
        a = -k * (math.pi / 2) / n
        pts.append((w - r + r * math.cos(a), bottom_z + r + r * math.sin(a)))
    for k in range(n + 1):
        a = -math.pi / 2 - k * (math.pi / 2) / n
        pts.append((-w + r + r * math.cos(a), bottom_z + r + r * math.sin(a)))
    pts.append((-w, top))
    return pts


def bottom(d):
    fx, ft, fr = FLYWHEEL
    d.cylinder("flywheel", (fx, 0, 0), (1, 0, 0), 2 * fr, ft)
    d.cylinder("flywheel_crank_flange", (BLOCK_BACK, 0, 0), (1, 0, 0), 3.6, fx - BLOCK_BACK)
    d.cylinder("flywheel_hub", (fx + ft, 0, 0), (1, 0, 0), 3.2, 0.3)

    # The starter on the right, low: the motor, its end cap, the nose back to the
    # bellhousing, the solenoid on top.
    sy, sz = STARTER
    d.cylinder("starter", (3.2, sy, sz), (1, 0, 0), 4.5, 5.9)
    d.cylinder("starter_end", (2.9, sy, sz), (1, 0, 0), 3.7, 0.3)
    d.cone("starter_nose", (9.1, sy, sz), (1, 0, 0), 1.8, 1.4, fx - 9.1)
    d.box("starter_nose_mount", (fx - 1.6, sy - 1.7, sz - 1.5), (fx - 0.2, sy + 0.3, sz + 1.7))
    d.cylinder("starter_solenoid", (4.6, sy + 0.4, sz + 2.2), (1, 0, 0), 2.0, 3.4)

    # Oil pan: the flange on the rail, the pan below in its side profile, the drain plug.
    x0, x1 = PAN_FLANGE
    sk = d.sketch("XY", "Pan flange", offset=RAIL_Z)
    d.rounded((x0, -PAN_FLANGE_Y), (x1, PAN_FLANGE_Y), 0.6)
    d.finish()
    d.extrude(sk, "oil_pan", 0.16, "negative")
    tx0, tx1, ty, tz = PAN_TRAY
    sk = d.sketch("XY", "Pan tray", offset=RAIL_Z - 0.16)
    d.rounded((tx0, -ty), (tx1, ty), 1.0)
    d.finish()
    d.extrude(sk, "oil_pan_tray", RAIL_Z - 0.16 - tz, "negative")
    sks = []
    for k, (x, w, bz, r) in enumerate(PAN_SECTIONS):
        sk = d.sketch("YZ", f"Pan section {k}", offset=x)
        d.poly(ccw(pan_section(w, tz + 0.15, bz, r)))
        d.finish()
        sks.append(sk)
    d.loft("oil_pan_body", sks)
    bx, bz = PAN_DRAIN
    d.cylinder("oil_pan_drain", (bx, 0.0, bz), (0, 0, -1), 0.9, 0.3)

    # The oil pump low on the block's left front, the filter on its cover pointing down
    # and out.
    ox, oy, oz = OIL_FILTER
    dirn = unit(OIL_FILTER_DIR)
    d.cylinder("engine_block_oil_pump", (ox, oy, oz) - 1.3 * dirn, dirn, 3.2, 1.35)
    d.cylinder("oil_filter_adapter", (ox, oy, oz), dirn, 2.9, 0.4)
    across = unit(np.cross(dirn, [1.0, 0, 0]))
    d.revolve("oil_filter", np.array([ox, oy, oz]) + 0.4 * dirn, dirn, across,
              [(0.0, 0.0), (0.0, 1.68), (0.15, 1.83), (4.9, 1.83), (5.13, 1.62), (5.2, 0.0)])


# Run inside Blender: thin each body to a budget by its size, as make_sbc.py does.
# Budgets, first match wins: a number scales make_sbc.py's budget by the body's size, 0 keeps
# it whole, "rN" collapses it to N of its triangles. SolidCraft meshes every cylinder in rows
# of 128 facets however small it is, and lofts and tapers as finely, so most curved bodies
# here are collapsed hard.
ROUND = "r0.2"
SMALL = "r0.05"
REDUCE_FACTORS = [
    ("cylinder_head_1_bosses", "r0.03"), ("cylinder_head_-1_bosses", "r0.03"),
    ("air_cleaner_stud", SMALL), ("air_cleaner_wingnut", SMALL), ("air_cleaner_element", 0), ("air_cleaner", 0),
    ("engine_block_distributor", SMALL), ("engine_block_oil_pump", ROUND), ("engine_block_deck", 0),
    ("engine_block_", 1), ("engine_block", 0), ("valley_cover", 0),
    ("intake_manifold_pad_bosses", "r0.04"), ("intake_manifold_bolt_bosses", SMALL),
    ("intake_manifold_plenum_walls", ROUND), ("intake_manifold_plenum_floor", "r0.3"),
    ("intake_manifold_plenum", 0), ("intake_manifold_pad", "r0.3"), ("intake_manifold_neck", ROUND),
    ("intake_manifold_runner", "r0.08"), ("intake_manifold_web", 0),
    ("fuel_pump_fitting", SMALL), ("fuel_pump", ROUND),
    ("thermostat_neck", SMALL), ("thermostat_bead", SMALL), ("thermostat", ROUND),
    ("water_pump_heater", SMALL), ("water_pump_inlet", SMALL), ("water_pump_snout", ROUND),
    ("distributor_cap_tower", SMALL), ("distributor_cap_coil", SMALL), ("distributor_vacuum", SMALL),
    ("distributor_clamp", 1), ("distributor", ROUND),
    ("carb_throat", SMALL), ("carburetor_bowl_screw", SMALL), ("carburetor_ring", ROUND),
    ("oil_filter", "r0.12"), ("ignition_coil_strap", 1), ("ignition_coil", "r0.12"),
    ("exhaust_manifold_runner", "r0.06"), ("exhaust_manifold_collector", "r0.12"),
    ("exhaust_manifold_outlet_flange", ROUND), ("exhaust_manifold_outlet", "r0.12"),
    ("exhaust_manifold_bore", ROUND), ("exhaust_manifold", "r0.2"),
    ("exhaust_flange", "n1200"), *hd.REDUCE,
    ("cylinder_head", 0), ("head_bolts", 0), ("exhaust_port_bolts", 0),
    ("valve_cover_breather", ROUND), ("valve_cover_filler", ROUND), ("oil_filler", ROUND),
    ("alternator_fan_vanes", 0), ("crank_pulley", ROUND), ("upper_pulley", ROUND), ("alternator", ROUND),
    ("harmonic_balancer", ROUND), ("crank_bolt", ROUND), ("starter_nose_mount", 1), ("starter", "r0.12"),
    ("flywheel", ROUND), ("fan_spacer", "r0.1"), ("fan_hub", ROUND),
    ("fan_blades", 2), ("belt", 3), ("oil_pan_body", "r0.1"), ("oil_pan_tray", 0), ("oil_pan_drain", ROUND),
]

FINISHES = [
    ("engine_block_deck_holes", BLACK), ("engine_block_deck", MACHINED), ("cylinder_bores", MACHINED),
    ("piston", CAST_ALUMINUM),
    ("cylinder_head_1_ports", BLACK), ("cylinder_head_-1_ports", BLACK),
    ("exhaust_port_bolts", STEEL), ("head_bolts", STEEL),
    ("valve_bolt", STEEL), ("valve_cover_well", RUBBER), ("valve_cover_filler_neck", STEEL), ("valve_cover_breather_neck", STEEL), ("valve_cover_breather", BLACK),
    ("oil_filler", BLACK), ("valve_cover", CRINKLE),
    ("freeze_plug", STEEL),
    ("intake_bolts", STEEL), ("intake_manifold_plenum_floor", BLACK),
    ("thermostat_neck_bore", BLACK), ("water_pump_inlet_bore", BLACK), ("water_pump_heater_bore", BLACK),
    ("exhaust_manifold_bore", BLACK), ("exhaust_manifold", CAST_IRON),
    ("exhaust_bolts", STEEL), ("exhaust_bore", BLACK), ("exhaust", HEADER),
    ("ignition_coil_strap", STEEL), ("ignition_coil", BLACK),
    ("carb_throat", BLACK), ("carburetor", ZINC),
    ("air_cleaner_element", FILTER), ("air_cleaner_wingnut", CHROME), ("air_cleaner", BLACK),
    ("distributor_cap", BLACK), ("distributor", STEEL),
    ("harmonic_balancer_ring", RUBBER), ("harmonic_balancer", BLACK), ("crank_pulley", BLACK),
    ("crank_bolt", STEEL), ("upper_pulley", BLACK), ("alternator_pulley", STEEL),
    ("fan_spacer", STEEL), ("fan", BLACK), ("belt", RUBBER),
    ("alternator_stator", STEEL), ("alternator_fan", STEEL), ("alternator_vents", BLACK),
    ("alternator", CAST_ALUMINUM), ("accessory_bracket", BLACK),
    ("fuel_pump_bowl", STEEL), ("fuel_pump_fitting", STEEL), ("fuel_pump", CAST_IRON),
    ("starter_nose", CAST_ALUMINUM), ("starter", BLACK),
    ("flywheel", STEEL), ("oil_filter", FILTER_CAN), ("oil_pan_drain", STEEL),
]


def dome(center, axis, r, h, rings=4, n=36):
    """A piston's dome: a low cap r across standing h up off center along axis."""
    a = unit(axis)
    e1, e2 = em.frame(a)
    c = np.asarray(center, float)
    pts, nrm = [c + h * a], [a]
    for k in range(1, rings + 1):
        f = k / rings
        rr, hh = r * f, h * (1 - f * f)
        slope = 2 * h * f / r
        for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
            radial = math.cos(t) * e1 + math.sin(t) * e2
            pts.append(c + rr * radial + hh * a)
            nrm.append(unit(a + slope * radial))
    tris = [[0, 1 + j, 1 + (j + 1) % n] for j in range(n)]
    for k in range(rings - 1):
        b0, b1 = 1 + k * n, 1 + (k + 1) * n
        for j in range(n):
            j2 = (j + 1) % n
            tris += [[b0 + j, b1 + j, b1 + j2], [b0 + j, b1 + j2, b0 + j2]]
    return em.orient(np.array(pts), np.array(nrm), tris)


def internals_meshes():
    """{name: mesh} in inches for what shows with the heads off: the bores, the domed
    pistons, the deck's holes; on the heads' intake faces, the ports and bolt holes."""
    out, walls, floors = {}, [], []
    cut = bore_cut()
    for s in (1, -1):
        u = v3(bank(s)[0])
        for i, x in enumerate(BORE_X):
            depth = em.piston_depth(throw_angle(s, i), STROKE, ROD)
            c = p3(bank_x(s, x), on_head(s, DECK_OUT, 0.0))
            wall, piston = em.bore_and_piston(c, u, BORE, depth, cut)
            walls.append(wall)
            out[f"piston_{s}_{i + 1}"] = em.merge([piston, dome(c - u * depth, u, BORE / 2 * DOME[0], DOME[1])])
        for x, a, r in deck_holes():
            floors.append(em.disc(p3(bank_x(s, x), on_head(s, a, 0.004)), u, r * 0.95, 10))

        inn = v3(bank(s)[2])
        ports = []
        hl, hh, cr = INTAKE_PORT
        for x in BORE_X:
            ports.append(em.rounded_rect(p3(bank_x(s, x), on_head(s, INTAKE_FACE_A + 0.004, INTAKE_PORT_H)),
                                         inn, (1, 0, 0), hl, hh, cr))
        for x in INTAKE_BOLT_X:
            ports.append(em.disc(p3(bank_x(s, x), on_head(s, INTAKE_FACE_A + 0.004, INTAKE_BOLT_T)), inn, 0.2, 8))
        out[f"cylinder_head_{s}_ports"] = em.merge(ports)
    out.update({"cylinder_bores": em.merge(walls), "engine_block_deck_holes": em.merge(floors)})
    return out


def reduce_obj(src, dst, blender):
    r = subprocess.run([blender, "-b", "--factory-startup", "--python-expr", BLENDER_REDUCE,
                        "--", src, dst, json.dumps(REDUCE_FACTORS)], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst):
        sys.exit(f"blender: {r.stderr.strip() or r.stdout.strip()}")


def finish_for(name, what="engine"):
    if what == "engine" and name.startswith("intake_manifold_pad"):
        return SATIN_ALUMINUM
    if what == "intake" and name.startswith("intake_manifold") and not name.startswith("intake_manifold_plenum_floor"):
        return SATIN_ALUMINUM
    for prefix, mat in FINISHES:
        if name.startswith(prefix):
            return mat
    return HEMI_ORANGE


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="engine", choices=("engine", "headers", "intake"),
                    help="the whole engine with its cast-iron manifolds (default); or alone: a set of "
                         "headers, an intake")
    ap.add_argument("--headers", default="long", choices=sorted(HEADERS),
                    help="which headers: long tubes (default) or shorties")
    ap.add_argument("--intake", default="aluminum", choices=("aluminum", "crossram", "arched"),
                    help="which intake: the aluminum single four-barrel (default), the race cross-ram, or the "
                         "dual-quad with arched runners kept for later")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--obj", help="also keep SolidCraft's unthinned OBJ here (for comparing to the reference)")
    ap.add_argument("--obj-in", help="thin this OBJ, kept with --obj from an earlier run, instead of building "
                                     "in SolidCraft again (to try budgets; the .sc is left as it is)")
    ap.add_argument("--solidcraft", default="solidcraft-cli",
                    help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    stem = {"engine": STEM, "headers": f"hemi-426-headers-{args.headers}",
            "intake": f"hemi-426-intake-{args.intake}"}[args.what]
    sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", stem + ".glb"))
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    blender = shutil.which(args.blender) or args.blender
    if not os.path.exists(blender):
        sys.exit(f"no Blender at {args.blender}")

    d = Hemi()
    if args.what == "headers":
        headers(d, args.headers)
    elif args.what == "intake":
        arched_intake(d) if args.intake == "arched" else intake(d, args.intake)
    else:
        block(d)
        deck(d)
        heads(d)
        rocker_pockets(d)
        street_intake(d)
        # One carburetor, on the front pad: the game sets it on each pad of the intake.
        air_cleaner(d, carburetor(d, PADS_X[0], 0))
        distributor(d)
        coil(d)
        iron_manifolds(d)
        front(d)
        bottom(d)

    meshes = {"engine": lambda: {**internals_meshes(), **valve_covers(), **street_meshes()}, "headers": lambda: header_meshes(args.headers),
              "intake": arched_meshes if args.intake == "arched" else dict}[args.what]()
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
    # A drawn body may share its name with a mesh, as the heads' ports out and in do: keep both.
    for name, (p, nr, i) in em.to_mm(meshes).items():
        if name in merged:
            mp, mn, mi = merged[name]
            p, nr, i = np.vstack([mp, p]), np.vstack([mn, nr]), np.concatenate([mi, i + len(mp)])
        merged[name] = (p, nr, i)
    parts = []
    for name, (p, nr, i) in merged.items():
        p = p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36])
        parts.append((name, p, nr, i, finish_for(name, "engine" if args.intake == "arched" else args.what)))
    write_glb(glb, parts)
    allp = np.concatenate([p for _, p, *_ in parts])
    print(f"{os.path.relpath(sc, ROOT)}\n{os.path.relpath(glb, ROOT)}: {len(parts)} bodies, "
          f"{sum(len(i) for *_, i, _ in parts) // 3} triangles, extent "
          f"{np.round(allp.min(axis=0), 2).tolist()} to {np.round(allp.max(axis=0), 2).tolist()}")


if __name__ == "__main__":
    main()
