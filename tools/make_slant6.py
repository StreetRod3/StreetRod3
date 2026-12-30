#!/usr/bin/env python3
"""Build a Chrysler slant six in SolidCraft and export it as a game GLB.

    python3 tools/make_slant6.py            # the engine, with the stock one-barrel and manifolds
    python3 tools/make_slant6.py headers    # the headers alone: two three-into-one halves
    python3 tools/make_slant6.py intake     # the long-ram aluminum four-barrel intake alone
    python3 tools/make_slant6.py offy-2x1   # Offenhauser's dual one-barrel intake alone
    python3 tools/make_slant6.py offy-4bbl  # Offenhauser's four-barrel intake alone

The slant six is Chrysler's inline six of 1960 on, its whole block leaned 30 degrees to
the right so it sits low: the 170, 198 and 225. The game draws all three with this one
model, the tall-deck block of the 198 and 225 (10.68 in crank to deck, 3.40 in bore,
the 225's 4.125 in stroke and 6.70 in rods, bores 4.00 in apart). The dress is the
1960s one-barrel's: from the head's upper side six long runners curving out and in to a
plenum box out on the left, the carburetor on it under a round air cleaner with a
snorkel, the exhaust manifold under the runners, a Y out of its log carried under the
plenum to heat it and its outlet down from there. Reference: reference/parts/slant-6/
(notes.md): Chrysler's sections and photos of the 170 and 225.

  block         one outline across the bank, extruded front to back: narrow under the
                head, the cam bulge low on the right, the crankcase and the pan rail, all
                leaned with the bank; the flywheel housing behind
  head          a slab on the deck, the intake ports above the exhaust ports on its
                manifold face (up and to the left), the plugs out of its right face, a pocket
                in its top for the rocker gear (tools/valve_gear.py slant6) with the head
                bolts in it, the thermostat housing and its neck on the front
  valve cover   stamped steel, its section Chrysler's 1963 one: the top level in the car, the
                sides pressed in at the four bolts down each, the front end a little higher;
                the oil filler cap at the front, the breather toward the back
  intake        six runners from the ports out and over the exhaust, closing in to the
                plenum's side; the plenum box and its pad
  carburetor    a one-barrel, its bowl on the front
  air cleaner   round and flat, the snorkel forward
  exhaust       one casting after photos of the 1960s manifold: a square flange on each port
                (ears on the end ones), an arm out of each bending down into a log under the
                runners, flaring into it, a bead down each arm; the end arms turn into the
                log, its halves turn out steeply at ports 3 and 4 into the fuller legs of a
                Y, meeting over a small arch and running on as one root into the heat
                riser's box, as wide as the plenum's floor it sits under, its
                three-eared flange and opening up into the plenum, a rib down its outer
                face, narrowing down to the outlet flange; the heat valve's plate across
                the opening, its spring and counterweight on the front
  right side    the plug wires, the distributor leaning out of the block between cylinders
                3 and 4, the oil pump under it with the filter behind, the fuel pump ahead,
                the coil, the dipstick
  front         the timing cover over the chain, the water pump high on the block's front
                with the fan, the crank pulley, the generator low on the left, the belt
  left side     the starter at the back
  oil pan       its rail leaned with the block, its floor level, the sump deep under the left
  headers       (built alone) two halves, the front three ports and the back three, each
                three tubes down the block's left side into a collector
  long-ram      (built alone) after Chrysler's 1960 Hyper-Pak: cast aluminum, six runners of
                rounded-square section out level from the ports, fanning in to a short
                plenum about 20 in out on the left so their lengths come out near even,
                flaring into it; a Carter AFB four-barrel on a pad at its middle under a
                round open-element air cleaner
  offy-2x1      (built alone) Offenhauser's dual one-barrel (OF5041): a pad straight out from
                ports 2 and 5, runners 1 and 6 looped round into the pads' outer sides, 3 and
                4 side by side then splitting over a web to their inner sides; a one-barrel
                and a small round air cleaner on each pad
  offy-4bbl     (built alone) Offenhauser's four-barrel (OF5270): one plenum in the middle,
                3 and 4 straight into its back, 2 and 5 and the wider-swept 1 and 6 curling
                in to its sides; an AFB and a round air cleaner on it

Every part is a body of its own, drawn from numbers in this script; to change the engine,
change the numbers and run it again. The helpers are make_235.py's, make_sbc.py's and
make_flathead.py's.

Two frames. The car's is in inches, +X toward the back, +Y to the right, +Z up, the crank
on the X axis, the block's middle at X = 0. The bank's frame is the same turned about the
crank: (a, h) across and up the bank, +a toward the plugs. A point (x, a, h) of the bank
is (x, a cos 30 + h sin 30, -a sin 30 + h cos 30) in the car. The block, head, cover and
what is fixed on them are drawn in the bank's frame and turned at the end (Slant.bank());
the manifolds, carburetor, front and the rest are drawn in the car's frame. The GLB is in
the frame of the other engine models (engine_assembly.gd): engine units of 0.22 m, the
crank on its X axis at Z -0.36.

Writes resources/engines/STEM.sc, the SolidCraft design, and assets/parts/STEM.glb, STEM
being engine-slant6, slant6-headers, slant6-intake-longram, slant6-intake-offy-2x1 or
slant6-intake-offy-4bbl. The finned valve cover is tools/valve_gear.py's.
The design holds the whole part as the GLB does: its bank's bodies turned into place by a
last "Lean the bank" move, and the meshes this script builds itself (bores, pistons,
runners, tubes, cover shells, wires) as mesh bodies in a component named "exact meshes".
Needs SolidCraft's command line and Blender, as tools/make_flathead.py does.
"""
import argparse
import contextlib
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
    BLACK, CAST_ALUMINUM, CAST_IRON, MACHINED, PORCELAIN, RUBBER, SATIN_ALUMINUM, STEEL, ZINC,
    crease_normals, hull_outline, inch, outline_commands, read_tris, skp)
from make_sbc import BLENDER_REDUCE, CHROME, HEADER, SBC, ccw  # noqa: E402
from make_235 import fillet_path, tube3  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import engine_meshes as em  # noqa: E402
import headers as hd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEMS = {"engine": "engine-slant6", "headers": "slant6-headers",
         "intake": "slant6-intake-longram", "offy-2x1": "slant6-intake-offy-2x1",
         "offy-4bbl": "slant6-intake-offy-4bbl"}

LEAN = math.radians(30.0)
C, S = math.cos(LEAN), math.sin(LEAN)

# The 225's insides on the tall deck.
BORE = 3.40
STROKE = 4.125
ROD = 6.70
DECK = 10.68
BORE_X = [-10.0, -6.0, -2.0, 2.0, 6.0, 10.0]
GAPS_X = [(a + b) / 2 for a, b in zip(BORE_X, BORE_X[1:])]
CRANK_ANGLE = [0, 120, 240, 240, 120, 0]    # firing 1-5-3-6-2-4: 1 and 6 at the top

# The block across the bank (a, h): the pan rail below the crank, the crankcase, the cam's
# bulge on the right, the narrow upper block under the head.
BLOCK_FRONT = -12.3
BLOCK_BACK = 12.3
RAIL = (4.7, -1.0)      # the rail lip's half width and its h
CASE_A = 4.3            # the crankcase's sides
CAM_A = 4.15            # the cam bulge on the right, from h 3.0 to 6.4
UPPER_R = 3.35          # the upper block's right side (plugs, pushrods)
UPPER_L = 3.25          # and its left (manifolds)
DECK_SLAB = 0.12
CAM = (2.9, 3.7)        # the cam's middle (a, h)

# The head and its faces.
HEAD_HALF = 12.1
HEAD_L = 3.55           # the manifold face, out to the left of the bores
HEAD_R = 3.45           # the plug face
HEAD_TOP = DECK + 3.7
HEAD_BEVEL = 0.25       # the plug side's top edge
# The pocket in its top for the rocker gear: half long, a from and to, corner radius, depth;
# and the head bolts (x, a), all of them in it, and the foot of their heads under the rail.
ROCKER_POCKET = (11.55, -2.25, 2.32, 0.5, 0.75)
HEAD_BOLTS = [(x, a) for x in GAPS_X for a in (-1.75, 1.75)] + [(s * x, a) for s in (-1, 1) for x, a in ((11.15, -1.85), (11.2, 1.55))]
HEAD_BOLT_FOOT = 0.4
# The valves run E-I-E-I-E-I-I-E-I-E-I-E along the head, mirrored about its middle, so each
# cylinder's ports sit 0.8 in either side of its bore: the intakes toward the middle (3 and 4
# side by side on one flange), the exhausts away from it.
VALVE_OFF = 0.8
INTAKE_X = [x - math.copysign(VALVE_OFF, x) for x in BORE_X]
EXHAUST_X = [x + math.copysign(VALVE_OFF, x) for x in BORE_X]
INTAKE_PORT_H = DECK + 2.7
EXHAUST_PORT_H = DECK + 1.15
INTAKE_PORT = (0.85, 0.6, 0.3)  # half long, half high, corner radius
EXHAUST_PORT_R = 0.62
PLUG_H = DECK + 1.35
PLUG_AXIS = (1.0, 0.3)  # out of the plug face, a little up the bank
PLUG_X = [x + 0.45 for x in BORE_X]

# The valve cover on the head (bank frame).
# Its section is Chrysler's 1963 one: the sides, the top level with the car, so sloping across
# the bank. Heights are over the head's rail.
COVER_HALF = 11.75
COVER_ROLL = 0.65       # the ends and their top edges round over this much
COVER_RIGHT = 2.42      # the plug side's foot, and how much it leans in going up
COVER_LEFT = -2.9       # the manifold side's, and in the pockets at the bolts
COVER_POCKET = -2.12
COVER_LEAN = (0.04, 0.03)
COVER_CORNERS = (1.0, 0.45)
COVER_TOP = [(-11.8, 3.46), (-5.6, 3.46), (-5.0, 3.34), (8.4, 3.34), (9.1, 3.2), (11.8, 3.2)]   # x, the top's height at a = 0
COVER_BOLT_A = (-2.65, 2.78)
COVER_BOLT_X = ([-9.05, -4.43, 4.43, 9.05], [-10.1, -3.4, 3.4, 10.1])     # the manifold side's and the plug side's
COVER_BITE = (0.36, 0.3)        # half a pocket's width, its sides' run
COVER_FLANGE = (11.95, -3.05, 3.17, 0.6, 0.1)   # half long, a from and to, corner radius, thick
FILLER = (-7.4, -0.55)  # the oil filler cap (x, a) on top
BREATHER = (5.0, -0.55)

# The front, along the crank: the timing cover's face, the belt, the fan.
COVER_FACE = -13.2
BELT_X = -14.4
FAN_X = -15.6
FAN_R = 7.4
CRANK_PULLEY_R = 3.1
PUMP_BANK = (-1.6, 7.4)         # the water pump on the block's front, (a, h)
PUMP_PULLEY_R = 2.6
GENERATOR = (-7.0, 2.6)         # car (y, z)
GENERATOR_R = 2.5
GENERATOR_BACK = -4.5
GEN_PULLEY_R = 1.2

# The stock intake, car frame: the runners level at RUNNER_Z out to the plenum's side.
RUNNER_Z = 13.9
RUNNER_R = 0.68
PLENUM = (4.7, -9.4, -5.9, 12.0, 15.2)    # half long, y0, y1, z0, z1
PLENUM_IN = 0.38        # where each runner meets the plenum's side, of its port's x
CARB_X = 0.0
CARB_Y = (PLENUM[1] + PLENUM[2]) / 2
CARB_PAD = PLENUM[4]
CARB_TOP = CARB_PAD + 3.3
CLEANER = (10.0, 3.2)   # the air cleaner's diameter and height
SNORKEL = (2.1, 7.5)    # its snorkel's diameter and how far forward of the cleaner's middle

# The stock exhaust, car frame: one iron casting after photos of the 1960s manifold. A
# flange on each port, an arm out of it bending down into a log along the head below the
# runners; the end arms turn into the log, its halves run in to ports 3 and 4 and sweep
# out from there under the runners into the heat riser's box below the plenum's floor, two
# legs of a Y over an arch; the box narrows down to the outlet.
EXH_FLANGE = (0.6, 0.5, 0.32, 0.05)   # its corners' x and h from the port, their radius; how far below the port
EXH_EAR = (1.3, 0.42, 0.2)        # the end flanges' ears: how far out along the engine, radius, hole
EXH_ARM = (0.8, 0.7)              # an arm's half width along the engine and half depth
EXH_ARM_BEND = 1.3
EXH_LOG = (-2.4, 9.7)             # y, z of the log's middle
EXH_LOG_SIZE = (0.8, 0.95)        # its half depth and half height
EXH_TURN_X = EXHAUST_X[3]         # where each half turns out toward the riser, at port 3 (4)
EXH_LEG = (0.55, -4.9)            # where the legs meet, x either side of the middle and y, running on into the box
EXH_LEG_SIZE = (0.95, 1.0)        # a leg's half width and half height, fuller than the log
EXH_CROTCH = 0.75                 # the radius the arms flare out to the log by
# The riser's box under the plenum: (z, half long, half wide, squareness) at each section,
# from its top under the flange down to the outlet, round at the foot.
EXH_FLANGE_Z = (PLENUM[3] - 0.37, PLENUM[3] - 0.02)
EXH_RISER = [(EXH_FLANGE_Z[0] + 0.01, 1.6, 1.75, 6.0), (9.2, 1.6, 1.75, 6.0), (8.2, 1.2, 1.25, 3.0),
             (7.2, 1.0, 1.0, 2.0), (6.6, 1.0, 1.0, 2.0)]
EXH_RISER_OPENING = (0.75, 1.25, 0.3)   # its opening up into the plenum: half long, half wide, corners
EXH_RISER_EARS = [((0.0, 2.4), 0.4), ((1.75, -2.2), 0.4), ((-1.75, -2.2), 0.4)]   # (x, y) off the riser's middle
EXH_OUTLET_Z = 6.3
HEAT_VALVE_Z = 11.0               # the heat valve's shaft, along the engine, its counterweight out the front

# The right side.
DIST_X = 0.0
DIST_BANK_AXIS = (0.4, 0.917)   # (a, h): out of the block, leaning out to the right
DIST_FOOT = (4.3, 3.3)          # where the shank goes into the block (a, h)
OIL_PUMP = (0.6, 4.8, 4.3, 5.4, -0.6, 2.6)      # x0, x1, a0, a1, h0, h1
OIL_FILTER_X = 3.7
OIL_FILTER_BANK_AXIS = (0.75, 0.66)    # (a, h): out to the right, about level
FUEL_PUMP_X = -7.2
COIL = (-4.0, 9.0, 2.2, 6.4, 2.0)      # x, y, bottom, top, diameter (car frame)
DIPSTICK = (8.0, 4.5, 1.2, 11.2)       # x, a, from h, to h

# The left side and the back.
STARTER = (-6.9, 3.0, 4.5, 5.2, 12.4)  # y, z, diameter, front, back
FLYWHEEL = (14.0, 1.8)                 # housing diameter, depth

# The oil pan, car frame under the leaned rail.
PAN_BACK = 11.8
PAN_FLOOR = -9.0
PAN_SECTION = [(-4.75, -6.8), (-4.2, PAN_FLOOR), (0.6, PAN_FLOOR), (3.6, -4.4)]  # from the left rail round

# The headers, drawn by headers.py after Clifford's set for the 225 (reference/parts/slant-6/headers):
# the front three ports and the back three, each three into one. The flanges are combs, a bar along
# under the intake's with a tab down over each port and a bolt low in it. (x from the port, h up from
# the ports' middles.)
HEADER_BAR = (0.34, 0.74)               # the bar's bottom and top
HEADER_TAB = (-0.86, 1.12, -1.02, 0.3)  # a tab from, to, its foot, its corners cut
HEADER_BOLT = (0.8, -0.72)
HEADER_BORE = (1.24, 1.24, 0.6)
# Both halves end between the generator (ahead) and the starter (behind), leaning back. In the car:
# each half's collector mouth and axis; how far each tube runs straight out of its port and into the
# collector, with only a bend at each end; its place in the collector (out to the left, back), in its radii.
HEADERS = {"dia": 1.5, "radius": 0.9, "tubes": 3, "merge": (2.6, 1.1, 1.2), "fluted": 0.85, "neck": 0.4}
HEADER_WAYS = {
    "front": {"ports": (0, 1, 2), "mouth": (-2.95, -7.1, 5.75), "axis": (0.38, 0.0, -0.925), "out": (1.95, 1.97, 1.95), "run": (0.7, 2.15, 0.9),
              "mouths": [(-0.577, -1.0), (1.155, 0.0), (-0.577, 1.0)]},
    "back": {"ports": (3, 4, 5), "mouth": (2.0, -7.9, 5.4), "axis": (0.2, 0.0, -0.98), "out": (1.87, 1.89, 1.86), "run": (1.25, 2.25, 0.75),
             "mouths": [(-0.577, -1.0), (1.155, 0.0), (-0.577, 1.0)]}}

# The long-ram intake, after the Hyper-Pak: six cast runners out level from the ports, fanning in
# to a short plenum on the left so their lengths come out near even, the four-barrel on it.
RAM_Y = -16.0           # the plenum's middle
RAM_Z = RUNNER_Z - 0.4
RAM_RUNNER = (0.76, 0.92)   # a runner's half width and half height, round a 1.12 x 1.44 in passage
RAM_ENTRY = 0.475       # where each runner meets the plenum, of its port's x
# The plenum along the engine: (x, half wide, half tall) out to where its ends start to round,
# widest under the four-barrel.
RAM_PLENUM = [(0.0, 2.6, 1.9), (3.0, 2.55, 1.9), (4.6, 1.75, 1.9), (5.8, 1.75, 1.9)]
RAM_PLENUM_END = 1.05   # how far its rounded ends run on
RAM_PAD = RAM_Z + 2.4
RAM_CLEANER = (14.0, 3.0)   # the four-barrel's air cleaner: diameter, height

# Offenhauser's aluminum intakes (photos in reference/parts/slant-6/): cast runners out level
# from the ports at OFFY_Z. The dual one-barrel (OF5041) has a pad straight out from ports 2
# and 5, runner 2 (5) straight into it, 1 (6) looped round into its outer side, 3 and 4 side
# by side then splitting to the pads' inner sides over a web; the four-barrel (OF5270) has one
# plenum in the middle, 3 and 4 straight into its back, 2 (5) and 1 (6) curling in to its sides.
OFFY_Z = RUNNER_Z
OFFY2_PAD_Y = -4.4              # the one-barrel pads' middles, out from the head
OFFY2_CHAMBER = (1.35, 1.75)    # half along the engine, half across, under each pad
OFFY4_PLENUM = (0.0, -3.6, 3.1, 2.4)    # x, y, half along, half across
OFFY4_ENTRY_Y = (-5.0, -2.6)    # where runners 1 (6) and 2 (5) meet the plenum's sides
ONE_BARREL_CLEANER = (6.0, 2.4)
OFFY4_CLEANER = (12.0, 2.8)

PAINT = {"name": "paint", "pbrMetallicRoughness": {
    "baseColorFactor": [0.13, 0.36, 0.44, 1], "metallicFactor": 0.25, "roughnessFactor": 0.5}}
GLASS = {"name": "glass", "pbrMetallicRoughness": {
    "baseColorFactor": [0.55, 0.62, 0.7, 1], "metallicFactor": 0.2, "roughnessFactor": 0.1}}
WIRE = {"name": "wire", "pbrMetallicRoughness": {
    "baseColorFactor": [0.06, 0.06, 0.06, 1], "metallicFactor": 0.0, "roughnessFactor": 0.6}}
ELEMENT = {"name": "element", "pbrMetallicRoughness": {    # an air cleaner's paper element
    "baseColorFactor": [0.78, 0.72, 0.58, 1], "metallicFactor": 0.0, "roughnessFactor": 0.9}}
FINISHES = [
    ("engine_block_deck_holes", BLACK), ("engine_block_deck", MACHINED), ("cylinder_bores", MACHINED),
    ("piston", CAST_ALUMINUM), ("cylinder_head_ports", BLACK), ("engine_block_distributor_hole", BLACK),
    ("head_bolt", STEEL), ("valve_bolt", STEEL), ("valve_cover_filler_neck", PAINT), ("valve_cover_filler", BLACK), ("valve_cover_breather_neck", PAINT), ("valve_cover_breather", BLACK),
    ("intake_manifold_carb_bore", BLACK), ("intake_manifold_bores", BLACK), ("carb_throat", BLACK), ("water_outlet_bore", BLACK),
    ("exhaust_manifold_bore", BLACK), ("exhaust_bore", BLACK), ("exhaust_bolts", STEEL), ("exhaust_manifold_heat_valve", STEEL),
    ("exhaust_manifold", CAST_IRON),
    ("exhaust_flange", HEADER), ("exhaust_runner", HEADER), ("exhaust_collector", HEADER), ("carburetor", ZINC), ("air_cleaner_element", ELEMENT), ("air_cleaner", CHROME),
    ("plug_wire", WIRE), ("distributor_cap", BLACK), ("distributor", STEEL), ("vacuum_advance", STEEL),
    ("coil", BLACK), ("fuel_pump", STEEL), ("oil_filter", BLACK), ("dipstick", STEEL),
    ("spark_plug_base", STEEL), ("spark_plug_tip", STEEL), ("spark_plug", PORCELAIN),
    ("generator", BLACK), ("starter", BLACK), ("fan", BLACK), ("pulley", BLACK), ("belt", RUBBER),
    ("crank_snout", STEEL), ("flywheel_holes", BLACK), ("flywheel", STEEL), ("oil_pan_drain", STEEL),
]


# Frames.

def W(a, h):
    """A bank point (a, h) in the car's (y, z)."""
    return np.array([a * C + h * S, -a * S + h * C])


def W3(x, a, h):
    y, z = W(a, h)
    return np.array([x, y, z], float)


def Wdir(da, dh):
    """A bank direction in the car's (0, y, z)."""
    return np.array([0.0, da * C + dh * S, -da * S + dh * C])


def lean(p):
    """Bank-frame points (n x 3) into the car's frame."""
    p = np.array(p, float)
    y, z = p[:, 1].copy(), p[:, 2].copy()
    p[:, 1], p[:, 2] = y * C + z * S, -y * S + z * C
    return p


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


MANIFOLD_N = Wdir(-1.0, 0.0)    # out of the manifold face, in the car


class Slant(SBC):
    def __init__(self):
        super().__init__()
        self.leaned = set()

    @contextlib.contextmanager
    def bank(self):
        """Bodies made in this block are drawn in the bank's frame."""
        start = len(self.c)
        yield
        self.leaned |= {c["params"]["body_name"] for c in self.c[start:] if "body_name" in c.get("params", {})}


# The block, in the bank's frame.

def block(d):
    ra, rh = RAIL
    right = [(ra, rh), (ra, rh + 0.35), (CASE_A, rh + 0.35), (CASE_A, 2.0), (CAM_A, 3.0), (CAM_A, 6.4),
             (UPPER_R, 7.4), (UPPER_R, DECK - DECK_SLAB)]
    left = [(-UPPER_L, DECK - DECK_SLAB), (-UPPER_L, 5.4), (-CASE_A, 3.2), (-CASE_A, rh + 0.35),
            (-ra, rh + 0.35), (-ra, rh)]
    sk = d.sketch("YZ", "Block", offset=BLOCK_FRONT)
    d.poly(ccw(right + left))
    d.finish()
    d.extrude(sk, "engine_block", BLOCK_BACK - BLOCK_FRONT)

    # Freeze plugs in the left side, between the cylinders, on their raised rings.
    sk = d.sketch("XZ", "Freeze plug rings", offset=-UPPER_L)
    for x in BORE_X[::2]:
        d.circle((x + 2.0, -7.6), 0.9)
    d.finish()
    d.extrude(sk, "engine_block_plug_rings", 0.12, "negative")
    sk = d.sketch("XZ", "Freeze plugs", offset=-UPPER_L - 0.1)
    for x in BORE_X[::2]:
        d.circle((x + 2.0, -7.6), 0.7)
    d.finish()
    d.extrude(sk, "freeze_plug", 0.06, "negative")

    # The oil pump on the right, under the distributor, the filter's pad on its side.
    x0, x1, a0, a1, h0, h1 = OIL_PUMP
    d.box("engine_block_oil_pump", (x0, a0, h0), (x1, a1, h1))
    d.cylinder("engine_block_filter_pad", (OIL_FILTER_X, a1 - 0.1, 0.9), (0,) + tuple(unit(OIL_FILTER_BANK_AXIS)),
               2.3, 0.4)
    # The fuel pump's pad, forward.
    d.box("engine_block_fuel_pump_pad", (FUEL_PUMP_X - 1.0, CASE_A - 0.1, -0.2), (FUEL_PUMP_X + 1.0, CASE_A + 0.5, 1.8))
    # The distributor's boss round its shank.
    d.box("engine_block_distributor_pad", (DIST_X - 1.2, CAM_A - 0.1, 2.6), (DIST_X + 1.2, CAM_A + 0.3, 4.6))

    # The pan's flange under the rail.
    d.box("oil_pan_flange", (BLOCK_FRONT, -ra, rh - 0.25), (PAN_BACK, ra, rh))

    # The timing cover round the crank and up round the cam sprocket.
    sk = d.sketch("YZ", "Timing cover", offset=BLOCK_FRONT)
    d.c += outline_commands(*hull_outline([((0.0, 0.0), 2.6), (CAM, 2.5)]))
    d.finish()
    d.extrude(sk, "timing_cover", BLOCK_FRONT - COVER_FACE, "negative")
    # The water pump's housing on the block's front, above.
    pa, ph = PUMP_BANK
    d.cylinder("water_pump_housing", (BLOCK_FRONT, pa, ph), (-1, 0, 0), 4.4, 1.2)


def piston_depth(angle):
    return em.piston_depth(angle, STROKE, ROD)


def bore_cut():
    return max(piston_depth(a) for a in CRANK_ANGLE) + 1.0


def deck_holes():
    """The deck's small holes (x, a, diameter): head bolts, pushrods, water."""
    holes = [(x, a, 0.5) for x, a in HEAD_BOLTS]
    holes += [(x + dx, 2.6, 0.42) for x in BORE_X for dx in (-0.65, 0.65)]
    holes += [(x, -2.75, 0.3) for x in BORE_X]
    holes += [(x, 0.0, 0.3) for x in GAPS_X]
    return holes


def deck(d):
    sk = d.sketch("XY", "Deck", offset=DECK - DECK_SLAB)
    d.c.append(cmd("sketch.rectangle.two_point", p0=skp(BLOCK_FRONT, -UPPER_L), p1=skp(BLOCK_BACK, UPPER_R)))
    d.finish()
    d.extrude(sk, "engine_block_deck", DECK_SLAB)
    lift = 0.05     # the cut starts a little above the deck: from on it, the kernel fails imprinting
    sk = d.sketch("XY", "Bores", offset=DECK + lift)
    for x in BORE_X:
        d.c.append(cmd("sketch.polygon.inscribed", center=skp(x, 0.0), radius=round(BORE / 2 * 25.4, 4), sides=36))
    d.finish()
    d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(bore_cut() + lift), direction="negative",
                   operation="cut", targets=["engine_block", "engine_block_deck"], name="Bores cut"))
    sk = d.sketch("XY", "Deck holes", offset=DECK + lift)
    for x, a, dia in deck_holes():
        d.c.append(cmd("sketch.polygon.inscribed", center=skp(x, a), radius=round(dia / 2 * 25.4, 4), sides=8))
    d.finish()
    d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(0.1 + lift), direction="negative",
                   operation="cut", targets=["engine_block_deck"], name="Holes cut"))


def rocker_pocket_outline():
    """The rocker gear's pocket's outline (x, a)."""
    half, a0, a1, r, _ = ROCKER_POCKET
    return [(cx + r * math.cos(t), ca + r * math.sin(t)) for cx, ca, q in (
        (half - r, a1 - r, 0), (-half + r, a1 - r, 1), (-half + r, a0 + r, 2), (half - r, a0 + r, 3))
        for t in np.linspace(q * math.pi / 2, (q + 1) * math.pi / 2, 7)]


def head(d):
    b = HEAD_BEVEL
    sk = d.sketch("YZ", "Head", offset=-HEAD_HALF)
    d.poly(ccw([(-HEAD_L, DECK), (HEAD_R, DECK), (HEAD_R, HEAD_TOP - b), (HEAD_R - b, HEAD_TOP),
                (-HEAD_L, HEAD_TOP)]))
    d.finish()
    d.extrude(sk, "cylinder_head", 2 * HEAD_HALF)

    # Its top opened for the rocker gear, and the head bolts in there, on bosses that are
    # drawn with the gear (tools/valve_gear.py).
    lift = 0.05
    sk = d.sketch("XY", "Rocker pocket", offset=HEAD_TOP + lift)
    d.poly(rocker_pocket_outline())
    d.finish()
    d.c.append(cmd("solid.extrude", sketch=sk, distance=inch(ROCKER_POCKET[4] + lift), direction="negative",
                   operation="cut", targets=["cylinder_head"], name="Rocker pocket cut"))
    sk = d.sketch("XY", "Head bolts", offset=HEAD_TOP - HEAD_BOLT_FOOT)
    for spot in HEAD_BOLTS:
        d.hexagon(spot, 0.62)
    d.finish()
    d.extrude(sk, "head_bolts", 0.38)

    # Spark plugs out of the plug face, between the bosses.
    a = unit((0.0,) + PLUG_AXIS)
    for i, x in enumerate(PLUG_X):
        base = np.array([x, HEAD_R, PLUG_H])
        d.cylinder(f"spark_plug_base_{i}", base - a * 0.1, a, 0.85, 0.45)
        d.cylinder(f"spark_plug_{i}", base + a * 0.35, a, 0.55, 1.2)
        d.cylinder(f"spark_plug_tip_{i}", base + a * 1.55, a, 0.25, 0.35)

    # The thermostat housing on the front, high on the manifold side.
    d.cylinder("water_outlet", (-HEAD_HALF + 0.05, -1.6, HEAD_TOP - 1.15), (-1, 0, 0), 2.0, 0.8)


def plug_tip(i):
    """A plug's tip, car frame."""
    a = unit(PLUG_AXIS)
    return W3(PLUG_X[i], HEAD_R + a[0] * 1.9, PLUG_H + a[1] * 1.9)


# The valve cover.

LEVEL = math.tan(LEAN)          # how fast the cover's level top climbs across the bank
CAR_UP = np.array([0.0, -math.sin(LEAN), math.cos(LEAN)])       # up in the car, in the bank's frame


def rounded_corner(p0, p, p1, r, n):
    """n + 1 points round the corner at p between the lines from p0 and to p1."""
    p0, p, p1 = (np.asarray(q, float) for q in (p0, p, p1))
    u, v = unit(p0 - p), unit(p1 - p)
    half = math.acos(np.clip(u @ v, -1, 1)) / 2
    mid = p + unit(u + v) * r / math.sin(half)
    s = p + u * r / math.tan(half) - mid
    e = p + v * r / math.tan(half) - mid
    turn = math.pi - 2 * half
    return [mid + (s * math.sin(turn * (1 - k / n)) + e * math.sin(turn * k / n)) / math.sin(turn) for k in range(n + 1)]


def cover_section(top, left, right, foot, corners=COVER_CORNERS, inset=0.0):
    """A cover's section (a, height over the rail) from its foot on the plug side up over its
    level top to its foot on the other: always as many points. inset draws it in all round
    but at its foot."""
    lr, ll = COVER_LEAN
    right, left, top = right - inset, left + inset, top - inset / math.cos(LEAN)
    x0 = (right + lr * foot - lr * top) / (1 + lr * LEVEL)
    x1 = (left - ll * foot + ll * top) / (1 - ll * LEVEL)
    f0, f1 = np.array([right, foot]), np.array([left, foot])
    p0, p1 = np.array([x0, top + LEVEL * x0]), np.array([x1, top + LEVEL * x1])
    arc0 = rounded_corner(f0, p0, p1, max(corners[0] - inset, 0.12), 12)
    arc1 = rounded_corner(p0, p1, f1, max(corners[1] - inset, 0.08), 8)

    def run(a, b, n):
        return [a + (b - a) * k / n for k in range(n)]
    return np.array(run(f0, arc0[0], 5) + arc0[:-1] + run(arc0[-1], arc1[0], 6) + arc1[:-1] + run(arc1[-1], f1, 5) + [f1])


def cover_skin(section, xs, half, roll, height=0.0):
    """A cover's skin through section(x, inset) at each x and rounded over at its ends, in the
    bank's frame, height over the rail."""
    ts = np.linspace(math.pi / 2, 0, 9)
    rows = [(-half + roll - roll * math.sin(t), roll * (1 - math.cos(t))) for t in ts]
    rows += [(x, 0.0) for x in xs if abs(x) < half - roll - 0.01]
    rows += [(half - roll + roll * math.sin(t), roll * (1 - math.cos(t))) for t in ts[::-1]]
    pts = np.array([[(x, a, HEAD_TOP + height + u) for a, u in section(x, k)] for x, k in rows])
    m = pts.shape[1]
    tris = []
    for i in range(len(pts) - 1):
        for k in range(m - 1):
            a = i * m + k
            tris += [[a, a + 1, a + m + 1], [a, a + m + 1, a + m]]
    for i, flip in ((0, True), (len(pts) - 1, False)):
        for k in range(1, m - 1):
            tri = [i * m, i * m + k, i * m + k + 1]
            tris.append(tri[::-1] if flip else tri)
    p = pts.reshape(-1, 3)
    tris = np.array(tris)
    q = p[tris] - p.mean(axis=0)
    if np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() < 0:
        tris = tris[:, ::-1]
    p, n, i = crease_normals(p, tris, 35.0)
    return p, n, np.asarray(i, dtype=np.uint32).ravel()


def flange_ring(grow=0.0):
    half, a0, a1, r, _ = COVER_FLANGE
    return [(cx + (r + grow) * math.cos(t), ca + (r + grow) * math.sin(t)) for cx, ca, q in (
        (half - r, a1 - r, 0), (-half + r, a1 - r, 1), (-half + r, a0 + r, 2), (half - r, a0 + r, 3))
        for t in np.linspace(q * math.pi / 2, (q + 1) * math.pi / 2, 9)]


def cover_plate(u0, u1, grow=0.0, soft=0.03):
    """The cover's flange, a rounded plate between two heights over the rail."""
    rings = [[(x, a, HEAD_TOP + u) for x, a in flange_ring(grow + k)] for u, k in ((u0, 0.0), (u1 - soft, 0.0), (u1, -soft))]
    m = len(rings[0])
    p = np.array(rings).reshape(-1, 3)
    tris = [q for i in range(2) for k in range(m) for q in (
        [i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m], [i * m + k, (i + 1) * m + (k + 1) % m, (i + 1) * m + k])]
    tris += [[2 * m, 2 * m + k, 2 * m + k + 1] for k in range(1, m - 1)] + [[0, k + 1, k] for k in range(1, m - 1)]
    p, n, i = crease_normals(p, np.array(tris), 35.0)
    return p, n, np.asarray(i, dtype=np.uint32).ravel()


def cover_bolts(u):
    """The cover's bolts on a flange whose top is u over the rail: the manifold side's from the
    front, then the plug side's."""
    from make_vw import hexagon, lathe      # here, since it imports this script
    up = np.array([0.0, 0.0, 1.0])
    out = {}
    for i, (a, x) in enumerate((a, x) for a, xs in zip(COVER_BOLT_A, COVER_BOLT_X) for x in xs):
        at = np.array([x, a, HEAD_TOP + u])
        out[f"valve_bolt_{i}"] = em.merge([lathe(at, up, [(0, 0.26), (0.05, 0.26), (0.06, 0.24), (0.06, 0)], 18), hexagon(at + up * 0.06, up, 0.44, 0.22)])
    return out


def stock_top(x):
    return float(np.interp(x, *zip(*COVER_TOP)))


def cover_seat(spot, top=stock_top):
    """A point of the cover's top, for what stands on it, in the bank's frame."""
    x, a = spot
    return np.array([x, a, HEAD_TOP + top(x) + LEVEL * a])


def stock_section(x, inset=0.0):
    """The stock cover's section at x: pressed in at the bolts, all the way on the manifold
    side and a little on the plug side."""
    half, run = COVER_BITE

    def bite(bolts):
        d = min(abs(x - b) for b in bolts)
        q = np.clip((half + run - d) / run, 0, 1)
        return q * q * (3 - 2 * q)
    left = COVER_LEFT + (COVER_POCKET - COVER_LEFT) * bite(COVER_BOLT_X[0])
    return cover_section(stock_top(x), left, COVER_RIGHT - 0.1 * bite(COVER_BOLT_X[1][1:3]), COVER_FLANGE[4] - 0.01, inset=inset)


def stock_cover_meshes():
    """The stamped cover, its flange, its bolts, the filler's cap and the breather's."""
    from make_vw import lathe
    half, run = COVER_BITE
    xs = set(np.linspace(-11, 11, 23))
    for b in COVER_BOLT_X[0] + COVER_BOLT_X[1][1:3]:
        xs |= {b + s * (half + run * k / 6) for s in (-1, 1) for k in range(7)}
    xs |= {x for x, _ in COVER_TOP}
    out = {"valve_cover": cover_skin(stock_section, sorted(xs), COVER_HALF, COVER_ROLL),
           "valve_cover_lip": cover_plate(0.0, COVER_FLANGE[4]), **cover_bolts(COVER_FLANGE[4])}
    at = cover_seat(FILLER)
    out["valve_cover_filler_neck"] = lathe(at - CAR_UP * 0.1, CAR_UP, [(0, 1.25), (0.14, 1.2), (0.26, 0.92), (0.45, 0.8), (0.6, 0.8)], 36)
    out["valve_cover_filler"] = lathe(at + CAR_UP * 0.45, CAR_UP, [(0, 0.75), (0, 1.3), (0.05, 1.32), (0.09, 1.25), (0.95, 1.22)] +
                                      [(0.95 + 0.4 * math.sin(t), 0.82 + 0.4 * math.cos(t)) for t in (math.pi / 6, math.pi / 3, math.pi / 2)] + [(1.35, 0)], 40)
    at = cover_seat(BREATHER)
    out["valve_cover_breather_neck"] = lathe(at - CAR_UP * 0.1, CAR_UP, [(0, 0.95), (0.13, 0.9), (0.24, 0.68), (0.6, 0.62)], 32)
    out["valve_cover_breather"] = lathe(at + CAR_UP * 0.42, CAR_UP, [(0, 0.6), (0, 0.72), (0.8, 0.7), (0.88, 0.62), (0.88, 0)], 32)
    return out


# What shows with parts off (bank frame).

def deck_meshes():
    out, walls = {}, []
    cut = bore_cut()
    for i, (x, ang) in enumerate(zip(BORE_X, CRANK_ANGLE)):
        wall, piston = em.bore_and_piston((x, 0.0, DECK), (0, 0, 1), BORE, piston_depth(ang), cut)
        walls.append(wall)
        out[f"piston_{i + 1}"] = piston
    out["cylinder_bores"] = em.merge(walls)
    out["engine_block_deck_holes"] = em.merge([em.disc((x, a, DECK - 0.097), (0, 0, 1), dia / 2 * 0.92, 8)
                                               for x, a, dia in deck_holes()])
    left = (0.0, -1.0, 0.0)
    ports = [em.rounded_rect((x, -HEAD_L - 0.004, INTAKE_PORT_H), left, (1, 0, 0), *INTAKE_PORT) for x in INTAKE_X]
    ports += [em.disc((x, -HEAD_L - 0.004, EXHAUST_PORT_H), left, EXHAUST_PORT_R, 12) for x in EXHAUST_X]
    out["cylinder_head_ports"] = em.merge(ports)
    # The thermostat housing's neck, forward and turning up the bank to the hose.
    h = HEAD_TOP - 1.15
    neck = fillet_path([(-HEAD_HALF - 0.7, -1.6, h), (-HEAD_HALF - 1.7, -1.6, h), (-HEAD_HALF - 2.0, -1.6, h + 1.4)], 0.7)
    end, way = np.array(neck[-1]), unit(np.array(neck[-1]) - np.array(neck[-2]))
    out["water_outlet_neck"] = tube3(neck, 0.62, 14)
    out["water_outlet_bore"] = em.disc(end + way * 0.004, way, 0.5, 12)
    return out


# The manifolds' flanges on the head (bank frame).

def port_flanges(d, name, kind):
    sk = d.sketch("XZ", f"{name} flanges", offset=-HEAD_L)
    if kind == "intake":
        # The middle two ports share one flange.
        spans = [(x - 1.15, x + 1.15) for x in INTAKE_X[:2] + INTAKE_X[4:]] + [(INTAKE_X[2] - 1.15, INTAKE_X[3] + 1.15)]
        for x0, x1 in spans:
            d.rounded((x0, -(INTAKE_PORT_H + 0.75)), (x1, -(INTAKE_PORT_H - 0.75)), 0.35)
    else:
        # A square flange on each port, the end ones with an ear out along the engine.
        fx, fh, fr, drop = EXH_FLANGE
        ex, er, eh = EXH_EAR
        holes, first = [], 1
        for i, x in enumerate(EXHAUST_X):
            h = EXHAUST_PORT_H - drop
            circles = [((x + sx * fx, -(h + sh * fh)), fr) for sx, sh in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            if i in (0, 5):
                side = math.copysign(1, x)
                circles.append(((x + side * ex, -h), er))
                holes.append((x + side * ex, -h))
            mid = np.mean([c for c, _ in circles], axis=0)
            circles.sort(key=lambda c: math.atan2(c[0][1] - mid[1], c[0][0] - mid[0]))
            d.c += outline_commands(*hull_outline(circles), first=first)
            first += len(circles)
        for c in holes:
            d.circle(c, eh)
    d.finish()
    d.extrude(sk, f"{name}_flanges", 0.35, "negative")


def intake_port(i):
    return W3(INTAKE_X[i], -HEAD_L - 0.3, INTAKE_PORT_H)


def exhaust_port(i):
    return W3(EXHAUST_X[i], -HEAD_L - 0.3, EXHAUST_PORT_H)


# The stock intake (car frame).

def runner_path(i):
    p0 = intake_port(i)
    p1 = p0 + MANIFOLD_N * 1.0
    xe = BORE_X[i] * PLENUM_IN
    return fillet_path([p0, p1, (INTAKE_X[i], p1[1] - 1.2, RUNNER_Z), (xe, PLENUM[2] + 2.0, RUNNER_Z),
                        (xe, PLENUM[2] - 0.6, RUNNER_Z)], 1.4)


def stock_intake(d):
    hl, y0, y1, z0, z1 = PLENUM
    sk = d.sketch("XY", "Plenum", offset=z0)
    d.rounded((-hl, y0), (hl, y1), 0.9)
    d.finish()
    d.extrude(sk, "intake_manifold_plenum", z1 - z0 - 0.4)
    # The pad on top, square to the one-barrel's base, its studs.
    sk = d.sketch("XY", "Carb pad", offset=z1 - 0.4)
    d.rounded((CARB_X - 1.9, CARB_Y - 1.9), (CARB_X + 1.9, CARB_Y + 1.9), 0.4)
    d.finish()
    d.extrude(sk, "intake_manifold_pad", 0.4)
    d.cylinder("intake_manifold_studs", (CARB_X - 1.45, CARB_Y - 1.45, z1), (0, 0, 1), 0.3, 0.5)
    d.cylinder("intake_manifold_studs (2)", (CARB_X + 1.45, CARB_Y + 1.45, z1), (0, 0, 1), 0.3, 0.5)


def stock_intake_meshes():
    runners = [tube3(runner_path(i), RUNNER_R, 14) for i in range(6)]
    return {"intake_manifold_runners": em.merge(runners),
            "intake_manifold_carb_bore": em.disc((CARB_X, CARB_Y, CARB_PAD + 0.004), (0, 0, 1), 0.7, 16)}


def one_barrel(d, x=CARB_X, y=CARB_Y, z=CARB_PAD, tag=""):
    """A one-barrel on a pad at (x, y, z), its air horn's top 3.3 in up; tag tells a second
    one's bodies apart."""
    d.box(f"carburetor_base{tag}", (x - 1.7, y - 1.7, z), (x + 1.7, y + 1.7, z + 0.3))
    sk = d.sketch("XY", f"Carburetor{tag}", offset=z + 0.3)
    d.rounded((x - 1.3, y - 1.4), (x + 1.3, y + 1.4), 0.45)
    d.finish()
    d.extrude(sk, f"carburetor{tag}", 2.4)
    # The float bowl on the front, the throttle lever on the back.
    d.cylinder(f"carburetor_bowl{tag}", (x - 1.3, y, z + 0.6), (0, 0, 1), 2.0, 1.6)
    d.box(f"carburetor_lever{tag}", (x + 1.3, y - 1.2, z + 0.5), (x + 1.6, y - 0.4, z + 0.9))
    d.cylinder(f"carburetor_horn{tag}", (x, y, z + 2.7), (0, 0, 1), 2.5, 0.6)
    return z + 3.3


def air_cleaner(d):
    dia, h = CLEANER
    x, y, z = CARB_X, CARB_Y, CARB_TOP
    o = np.array([x, y, 0.0])
    d.revolve("air_cleaner", o, (0, 0, 1), (1, 0, 0),
              [(z, 1.25), (z, dia / 2 - 0.3), (z + 0.3, dia / 2), (z + h - 0.35, dia / 2),
               (z + h, dia / 2 - 0.5), (z + h + 0.15, 1.0), (z + h + 0.15, 0.0), (z + 0.15, 0.0), (z + 0.15, 1.25)])
    d.cylinder("air_cleaner_wingnut", (x, y, z + h + 0.15), (0, 0, 1), 0.8, 0.45)
    # The snorkel forward out of its side.
    sd, reach = SNORKEL
    d.cylinder("air_cleaner_snorkel", (x - dia / 2 + 0.6, y, z + h / 2), (-1, 0, 0), sd, reach - dia / 2 + 0.6)
    d.cylinder("air_cleaner_snorkel_lip", (x - reach, y, z + h / 2), (-1, 0, 0), sd + 0.3, 0.3)
    return z


def air_cleaner_meshes():
    sd, reach = SNORKEL
    dia, h = CLEANER
    return {"carb_throat": em.disc((CARB_X, CARB_Y, CARB_TOP - 0.004), (0, 0, 1), 0.85, 16),
            "air_cleaner_snorkel_mouth": em.disc((CARB_X - reach - 0.304, CARB_Y, CARB_TOP + h / 2), (-1, 0, 0),
                                                 sd / 2 - 0.1, 16)}


# The stock exhaust manifold (car frame).

def stock_exhaust(d):
    # The riser's flange up against the plenum's floor: three ears, its opening into the plenum.
    sk = d.sketch("XY", "Exhaust riser flange", offset=EXH_FLANGE_Z[0])
    circles = [((CARB_X + x, CARB_Y + y), r) for (x, y), r in EXH_RISER_EARS]
    circles += [((CARB_X + sx * 1.55, CARB_Y + 1.7), 0.3) for sx in (-1, 1)]
    circles.sort(key=lambda c: math.atan2(c[0][1] - CARB_Y, c[0][0] - CARB_X))
    d.c += outline_commands(*hull_outline(circles))
    hl, hw, r = EXH_RISER_OPENING
    d.rounded((CARB_X - hl, CARB_Y - hw), (CARB_X + hl, CARB_Y + hw), r)
    for (x, y), _ in EXH_RISER_EARS:
        d.circle((CARB_X + x, CARB_Y + y), 0.18)
    d.finish()
    d.extrude(sk, "exhaust_manifold_riser_flange", EXH_FLANGE_Z[1] - EXH_FLANGE_Z[0])
    # The outlet's flange down at the riser's foot, an ear either side along the engine.
    circles = [((CARB_X + 1.5, CARB_Y), 0.38), ((CARB_X, CARB_Y + 0.001), 1.3), ((CARB_X - 1.5, CARB_Y), 0.38),
               ((CARB_X, CARB_Y - 0.001), 1.3)]
    sk = d.sketch("XY", "Exhaust outlet flange", offset=EXH_OUTLET_Z)
    d.c += outline_commands(*hull_outline(circles))
    for x in (1.5, -1.5):
        d.circle((CARB_X + x, CARB_Y), 0.18)
    d.finish()
    d.extrude(sk, "exhaust_manifold_outlet_flange", 0.35)


def elbow(p0, t0, q, r, n=8):
    """From p0 heading along t0, an arc of radius r turning toward q until it points at q,
    then straight on to q."""
    p0, q, t0 = np.asarray(p0, float), np.asarray(q, float), unit(t0)
    w = q - p0
    m = unit(w - (w @ t0) * t0)
    qs, qh = w @ t0, w @ m
    lo, hi = 0.0, math.pi
    for _ in range(60):   # where qs sin(f) - (qh - r) cos(f) - r crosses zero
        f = (lo + hi) / 2
        if qs * math.sin(f) - (qh - r) * math.cos(f) - r < 0:
            lo = f
        else:
            hi = f
    return [p0 + r * math.sin(f) * t0 + r * (1 - math.cos(f)) * m for f in np.linspace(0, lo, n + 1)] + [q]


def loft(sections, n=40, cap_first=False, cap_last=False):
    """A smooth skin through rounded-rectangle sections (centre, u, v, half u, half v,
    squareness: 2 is an ellipse, higher squarer), open at the ends unless capped."""
    rings = []
    for c, u, v, hu, hv, sq in sections:
        c, u, v = (np.asarray(a, float) for a in (c, u, v))
        ring = []
        for j in range(n):
            t = 2 * math.pi * j / n
            ct, st = math.cos(t), math.sin(t)
            ring.append(c + hu * math.copysign(abs(ct) ** (2 / sq), ct) * u
                        + hv * math.copysign(abs(st) ** (2 / sq), st) * v)
        rings.append(ring)
    p = np.array([q for ring in rings for q in ring])
    tris = []
    for k in range(len(rings) - 1):
        for j in range(n):
            a, b = k * n + j, k * n + (j + 1) % n
            tris += [[a, b, b + n], [a, b + n, a + n]]
    # Smooth normals from the faces, turned to point out of the middles.
    nrm = np.zeros_like(p)
    for t in tris:
        fn = np.cross(p[t[1]] - p[t[0]], p[t[2]] - p[t[0]])
        nrm[t] += fn
    nrm = np.array([unit(v) if np.linalg.norm(v) > 1e-12 else v for v in nrm])
    mids = np.repeat([np.asarray(sec[0], float) for sec in sections], n, axis=0)
    if np.sum(np.einsum("ij,ij->i", nrm, p - mids)) < 0:
        nrm = -nrm
    pieces = [em.orient(p, nrm, tris)]
    for end, rim, inner in ((cap_first, p[:n], 1), (cap_last, p[-n:], -2)):
        if end:
            c = np.asarray(sections[0 if inner == 1 else -1][0], float)
            out = unit(c - np.asarray(sections[inner][0], float))
            pieces.append(em.orient(np.vstack([c, rim]), np.tile(out, (n + 1, 1)),
                                    [[0, 1 + j, 1 + (j + 1) % n] for j in range(n)]))
    return em.merge(pieces)


def upright_frames(path):
    """Each point's (t, u, v) along a 3D path: t along it, v as near world up as t allows."""
    path = [np.asarray(q, float) for q in path]
    out = []
    for k in range(len(path)):
        t = unit(path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)])
        v = unit(np.array([0.0, 0.0, 1.0]) - t[2] * t)
        out.append((t, np.cross(v, t), v))
    return out


def sweep(path, size, sq=4.0, n=32):
    """A rounded-rectangle section swept along a 3D path, kept upright (its v as near world
    up as the path allows); size(along, left) gives the half sizes from the distances along
    the path from its start and to its end."""
    path = [np.asarray(q, float) for q in path]
    run = path_run(path)
    sections = []
    for k, (q, (t, u, v)) in enumerate(zip(path, upright_frames(path))):
        hu, hv = size(run[k], run[-1] - run[k])
        sections.append((q, u, v, hu, hv, sq))
    return loft(sections, n)


def bead(path, size, keep):
    """A cast bead along the top of a swept section: keep(along, left) says where it runs."""
    path = [np.asarray(q, float) for q in path]
    run = path_run(path)
    sections = [(q + v * (size(run[k], run[-1] - run[k])[1] - 0.05), u, v, 0.11, 0.15, 2.5)
                for k, (q, (t, u, v)) in enumerate(zip(path, upright_frames(path))) if keep(run[k], run[-1] - run[k])]
    return loft(sections, 12, cap_first=True, cap_last=True)


def densify(path, step=0.25):
    """A path with its long straight legs cut into steps, for sizes that change along it."""
    path = [np.asarray(q, float) for q in path]
    out = [path[0]]
    for q in path[1:]:
        k = max(1, int(math.ceil(np.linalg.norm(q - out[-1]) / step)))
        out += [out[-1] + (q - out[-1]) * (j / k) for j in range(1, k + 1)]
    return out


def path_run(path):
    return np.concatenate([[0.0], np.cumsum([np.linalg.norm(np.subtract(b, a)) for a, b in zip(path, path[1:])])])


def crotch(left, into):
    """How far an arm flares out where it meets the log, `left` from the log's middle and
    `into` from there to the log's skin: a cast fillet of radius EXH_CROTCH."""
    r, s = EXH_CROTCH, left - into
    if s >= r:
        return 0.0
    if s <= 0:
        return r
    return r - math.sqrt(r * r - (r - s) ** 2)


def exhaust_half(side):
    """Port 1's arm (6's for side +1) down and round into the log, the log along the head to
    port 3 (4), turning out there under the runners into the leg into the riser's box."""
    ly, lz = EXH_LOG
    i = 0 if side < 0 else 5
    x = EXHAUST_X[i]
    arm = elbow(exhaust_port(i) - MANIFOLD_N * 0.2, MANIFOLD_N, (x, ly, lz), EXH_ARM_BEND)
    rest = fillet_path([arm[-2], (x, ly, lz), (side * EXH_TURN_X, ly, lz),
                        (side * EXH_LEG[0], EXH_LEG[1], lz), (side * EXH_LEG[0], CARB_Y, lz)], 1.1)
    # The bend into the log: rest's first corner, its 7 points from rest[1]; the turn out
    # into the leg, the next corner's 7 points from rest[9].
    run = path_run(arm[:-2] + rest)
    r0, r1 = run[len(arm) - 2 + 1] - 0.5, run[len(arm) - 2 + 7]
    r2, r3 = run[len(arm) - 2 + 9], run[len(arm) - 2 + 15]
    path = densify(arm[:-2] + rest)

    def size(along, left):
        def ease(a, b):
            f = min(1.0, max(0.0, (along - a) / (b - a)))
            return f * f * (3 - 2 * f)
        f, g = ease(r0, r1), ease(r2, r3)
        return tuple(arm_ + f * (log - arm_) + g * (leg - log)
                     for arm_, log, leg in zip(EXH_ARM, EXH_LOG_SIZE, EXH_LEG_SIZE))
    return em.merge([sweep(path, size, sq=3.2, n=36), bead(path, size, lambda along, left: 0.35 < along < r0 + 0.3)])


def exhaust_arm(i):
    """A middle port's arm, down into the log from above, flaring into it."""
    ly, lz = EXH_LOG
    path = densify(elbow(exhaust_port(i) - MANIFOLD_N * 0.2, MANIFOLD_N, (EXHAUST_X[i], ly, lz), EXH_ARM_BEND), 0.15)
    into = 0.88

    def size(along, left):
        c = crotch(left, into)
        return EXH_ARM[0] + c, EXH_ARM[1] + 0.45 * c
    return em.merge([sweep(path, size, sq=3.2, n=36),
                     bead(path, size, lambda along, left: along > 0.35 and left > into + 0.2)])


def pocket(c, hl, hw, depth, sq=6.0, n=36):
    """A dark rounded-square hole down from c: its walls facing in, its floor up."""
    c = np.asarray(c, float)
    p, nrm, idx = loft([(c, (1, 0, 0), (0, 1, 0), hl, hw, sq), (c - [0, 0, depth], (1, 0, 0), (0, 1, 0), hl, hw, sq)],
                       n, cap_last=True)
    return em.orient(p, -nrm, idx.reshape(-1, 3))


def stock_exhaust_meshes():
    """The cast-iron manifold: the arms, the log in two halves turning out into the legs of
    the Y, the riser's box narrowing down to the outlet with a rib down its outer face; the
    dark opening up into the plenum and the outlet's bore; the heat valve's shaft and plate
    in the opening, its spring and counterweight out the front."""
    riser = [((CARB_X, CARB_Y, z), (1, 0, 0), (0, 1, 0), hl, hw, sq) for z, hl, hw, sq in EXH_RISER]
    rib = [((CARB_X, CARB_Y - hw + 0.03, z), (1, 0, 0), (0, 1, 0), 0.17, 0.2, 2.5)
           for z, hl, hw, sq in EXH_RISER[:-1]]
    body = em.merge([exhaust_half(-1), exhaust_half(1)] + [exhaust_arm(i) for i in (1, 2, 3, 4)]
                    + [loft(riser), loft(rib, cap_first=True, cap_last=True)])
    # The heat valve: its shaft along the engine across the opening, the plate on it.
    hl, hw, _ = EXH_RISER_OPENING
    vz, top = HEAT_VALVE_Z, EXH_FLANGE_Z[1]
    tilt = math.radians(25)
    plate_n = (0.0, -math.sin(tilt), math.cos(tilt))
    front = CARB_X - EXH_RISER[0][1]
    valve = em.merge([tube3([(CARB_X - hl, CARB_Y, vz), (CARB_X + hl, CARB_Y, vz)], 0.1, 8),
                      loft([(np.array([CARB_X, CARB_Y, vz]) + side * 0.03 * np.array(plate_n), (1, 0, 0),
                              np.cross(plate_n, (1, 0, 0)), hl - 0.06, hw - 0.1, 6.0) for side in (-1, 1)],
                           24, cap_first=True, cap_last=True),
                      em.cylinder((front + 0.15, CARB_Y, vz), (-1, 0, 0), 0.2, 0.6, 12),
                      em.cylinder((front - 0.45, CARB_Y, vz), (-1, 0, 0), 0.45, 0.25, 16),
                      em.disc((front - 0.45, CARB_Y, vz), (1, 0, 0), 0.45, 16),
                      em.cylinder((front - 0.7, CARB_Y, vz), (-1, 0, 0), 0.8, 0.45, 20),
                      em.disc((front - 0.7, CARB_Y, vz), (1, 0, 0), 0.8, 20),
                      em.cylinder((CARB_X - front - 0.15, CARB_Y, vz), (1, 0, 0), 0.17, 0.4, 10)])
    bore = em.merge([pocket((CARB_X, CARB_Y, top - 0.01), hl - 0.02, hw - 0.02, top - 0.01 - (vz - 0.55)),
                     em.disc((CARB_X, CARB_Y, EXH_OUTLET_Z - 0.004), (0, 0, -1), 0.95, 16)])
    return {"exhaust_manifold": body, "exhaust_manifold_heat_valve": valve, "exhaust_manifold_bore": bore}


# The headers.

def header_frame():
    """The middle of the exhaust ports on the manifold face, the way up the face and out of it, in 3D."""
    return W3(0.0, -HEAD_L, EXHAUST_PORT_H), Wdir(0.0, 1.0), MANIFOLD_N


def header_routes(half):
    """One half's three primaries' ways and its collector's mouth and axis (headers.py), and the set."""
    o, _, n = header_frame()
    h = {**HEADERS, **HEADER_WAYS[half]}
    mouth = np.array(h["mouth"])
    routes, axis = hd.routes(h, -1, mouth, [(o + np.array([EXHAUST_X[i], 0.0, 0.0]), n) for i in h["ports"]])
    return routes, mouth, axis, h


def header_flange(ports):
    """A half's flange, (x, up from the ports' middles), as a list of points."""
    lo, hi = HEADER_BAR
    x0, x1, foot, cut = HEADER_TAB
    xs = [EXHAUST_X[i] for i in ports]
    pts = [(xs[0] + x0, hi - cut), (xs[0] + x0 + cut, hi), (xs[-1] + x1 - cut, hi), (xs[-1] + x1, hi - cut)]
    for x in xs[::-1]:
        pts += [(x + x1, lo)] if x != xs[-1] else []
        pts += [(x + x1, foot + cut), (x + x1 - cut, foot), (x + x0 + cut, foot), (x + x0, foot + cut)]
        pts += [(x + x0, lo)] if x != xs[0] else []
    return pts


def headers(d):
    """The headers alone: each half's flange over its three ports with its bolts, the collector and
    its flange. The primaries between them are header_meshes()."""
    o, up, n = header_frame()
    for half, ways in HEADER_WAYS.items():
        xs = [EXHAUST_X[i] for i in ways["ports"]]
        spots = [(x + HEADER_BOLT[0], HEADER_BOLT[1]) for x in xs]
        hd.flange(d, half, o, up, n, header_flange(ways["ports"]), [(x, 0.0) for x in xs], HEADER_BORE, spots)
        hd.bolts(d, half, o, up, n, spots)
        _, mouth, axis, h = header_routes(half)
        hd.collector(d, half, h, mouth, axis)


def header_meshes():
    """{name: mesh} in inches: the primaries."""
    out = {}
    for half in HEADER_WAYS:
        routes, _, _, h = header_routes(half)
        out.update({f"exhaust_runner_{half}_{k}": hd.primary(h, r, MANIFOLD_N, HEADER_BORE[:2], square=2) for k, r in enumerate(routes)})
    return out


# The long-ram intake (car frame).

def longram(d):
    # The four-barrel's pad on the plenum's top, at its widest.
    top = RAM_Z + RAM_PLENUM[0][2]
    carb_pad(d, "intake_manifold_pad", CARB_X, RAM_Y, (2.9, 2.6), 0.5, top - 0.3, RAM_PAD, FOUR_BARREL_BORES)
    z = four_barrel(d, RAM_PAD)
    four_barrel_cleaner(d, z)


def four_barrel(d, z, x=CARB_X, y=RAM_Y):
    """A Carter AFB: base, body, the float bowls on the ends, the air horn, the choke
    housing and throttle lever on its sides. Returns the air horn's top. The body and air
    horn are rounded off at the corners and the bowls kept narrow, so the base flange's
    corner studs (FOUR_BARREL_BORES) and their nuts show from above."""
    d.box("carburetor_base", (x - 2.75, y - 2.45, z), (x + 2.75, y + 2.45, z + 0.5))
    sk = d.sketch("XY", "Four-barrel body", offset=z + 0.5)
    d.rounded((x - 2.4, y - 2.3), (x + 2.4, y + 2.3), 0.9)
    d.finish()
    d.extrude(sk, "carburetor", 1.8)
    for k, (x0, x1) in enumerate(((-3.5, -2.2), (2.2, 3.5))):
        sk = d.sketch("XY", f"Bowl {k}", offset=z + 0.6)
        d.rounded((x + x0, y - 1.6), (x + x1, y + 1.6), 0.55)
        d.finish()
        d.extrude(sk, f"carburetor_bowl_{k}", 1.9)
    sk = d.sketch("XY", "Air horn", offset=z + 2.3)
    d.rounded((x - 2.4, y - 2.3), (x + 2.4, y + 2.3), 0.9)
    d.finish()
    d.extrude(sk, "carburetor_air_horn", 0.35)
    d.cylinder("carburetor_choke", (x + 1.2, y + 2.3, z + 1.5), (0, 1, 0), 1.3, 0.55)
    d.box("carburetor_lever", (x - 0.9, y - 2.75, z + 0.4), (x + 0.3, y - 2.45, z + 1.1))
    return z + 2.65


def four_barrel_cleaner(d, z, x=CARB_X, y=RAM_Y, size=RAM_CLEANER, tag=""):
    """A round open-element air cleaner on a carburetor: the pan, the element, the lid."""
    dia, h = size
    o = np.array([x, y, 0.0])
    r = dia / 2
    d.revolve(f"air_cleaner{tag}", o, (0, 0, 1), (1, 0, 0),
              [(z, 1.6), (z, r - 0.25), (z + 0.15, r), (z + 0.45, r), (z + 0.45, r - 0.55), (z + 0.15, r - 0.55),
               (z + 0.15, 1.6)])
    d.revolve(f"air_cleaner_element{tag}", o, (0, 0, 1), (1, 0, 0),
              [(z + 0.45, r - 0.45), (z + h - 0.45, r - 0.45), (z + h - 0.45, r - 1.9), (z + 0.45, r - 1.9)])
    d.revolve(f"air_cleaner_lid{tag}", o, (0, 0, 1), (1, 0, 0),
              [(z + h - 0.45, r), (z + h - 0.15, r), (z + h, r - 0.6), (z + h + 0.2, 1.2), (z + h + 0.2, 0.0),
               (z + h - 0.3, 0.0), (z + h - 0.3, r - 0.55), (z + h - 0.45, r - 0.55)])
    d.cylinder(f"air_cleaner_wingnut{tag}", (x, y, z + h + 0.2), (0, 0, 1), 0.9, 0.45)


FOUR_BARREL_BORES = [(tx, ty, 0.8) for tx in (-0.95, 0.95) for ty in (-0.9, 0.9)] + \
    [(tx, ty, 0.17) for tx in (-2.4, 2.4) for ty in (-2.15, 2.15)]     # (x, y, radius) on the pad's middle
ONE_BARREL_BORES = [(0.0, 0.0, 0.75), (0.0, -1.5, 0.17), (0.0, 1.5, 0.17)]


def carb_pad(d, body, x, y, half, r, z0, z1, holes):
    """A carburetor's pad from z0 up to z1, half = (along, across), with its barrels' bores
    and stud holes through it."""
    sk = d.sketch("XY", body.replace("_", " ").capitalize(), offset=z0)
    d.rounded((x - half[0], y - half[1]), (x + half[0], y + half[1]), r)
    for hx, hy, hr in holes:
        d.circle((x + hx, y + hy), hr)
    d.finish()
    d.extrude(sk, body, z1 - z0)


def carb_pad_bores(x, y, z, holes):
    """Dark discs a little way down a pad's holes, at z: what is below them is the runners' ends."""
    return [em.disc((x + hx, y + hy, z), (0, 0, 1), hr * 0.98, 16 if hr > 0.4 else 8) for hx, hy, hr in holes]


def ram_runner_path(i):
    """Out of the port square, level along the engine's side, then in toward the plenum's
    middle, straight into it."""
    p0 = intake_port(i) - MANIFOLD_N * 0.2
    p1 = p0 + MANIFOLD_N * 1.3
    xe = BORE_X[i] * RAM_ENTRY
    return fillet_path([p0, p1, (INTAKE_X[i], p1[1] - 1.6, RAM_Z + 0.5), (INTAKE_X[i], -4.5, RAM_Z + 0.5),
                        (xe, -11.5, RAM_Z + 0.2), (xe, RAM_Y + 0.4, RAM_Z)], 3.0, 10)


def ram_runner_size(along, left):
    """Wide and low at the port, a tall cast runner along its run, flaring into the plenum."""
    hu, hv = RAM_RUNNER
    f = min(1.0, along / 1.8)
    flare = max(0.0, 1.0 - left / 3.6) ** 2     # mostly in height: the runners sit close at the plenum
    return (0.95 + (hu - 0.95) * f + 0.1 * flare, 0.68 + (hv - 0.68) * f + 0.4 * flare)


def longram_meshes():
    runners = [sweep(ram_runner_path(i), ram_runner_size) for i in range(6)]
    # The plenum, its rounded ends closed.
    prof = RAM_PLENUM + [(RAM_PLENUM[-1][0] + RAM_PLENUM_END * e, RAM_PLENUM[-1][1] * math.sqrt(1 - e * e),
                          RAM_PLENUM[-1][2] * math.sqrt(1 - e * e)) for e in (0.45, 0.75, 0.92, 0.985)]
    prof = [(-x, w, h) for x, w, h in prof[::-1] if x > 0] + prof
    plenum = loft([((CARB_X + x, RAM_Y, RAM_Z), (0, 1, 0), (0, 0, 1), w, h, 5.0) for x, w, h in prof], 40,
                  cap_first=True, cap_last=True)
    return {"intake_manifold_runners": em.merge(runners), "intake_manifold_plenum": plenum,
            "intake_manifold_bores": em.merge(carb_pad_bores(CARB_X, RAM_Y, RAM_PAD - 0.15,
                                                             FOUR_BARREL_BORES)),
            "carb_throat": four_barrel_throats(CARB_X, RAM_Y, RAM_PAD)}


def four_barrel_throats(x, y, z):
    """The four-barrel's dark throats at its air horn's top, for a carburetor on a pad at z."""
    z += 2.65
    return em.merge([em.disc((x + tx, y + ty, z + 0.004), (0, 0, 1), 0.72, 16)
                     for tx in (-0.95, 0.95) for ty in (-0.9, 0.9)])


# The Offenhauser intakes (car frame).

def offy_runner(i, *legs, r=2.4):
    """Out of port i square, level at OFFY_Z, then on through the given (x, y) points."""
    p0 = intake_port(i) - MANIFOLD_N * 0.2
    p1 = p0 + MANIFOLD_N * 1.0
    pts = [p0, p1, (INTAKE_X[i], p1[1] - 1.0, OFFY_Z)] + [(x, y, OFFY_Z) for x, y in legs]
    return sweep(fillet_path(pts, r, 10), offy_runner_size, sq=3.0)


def offy_runner_size(along, left):
    """A little wide and low on its port's flange, then an even cast tube."""
    f = min(1.0, along / 1.5)
    return 0.9 - 0.05 * f, 0.72 + 0.16 * f


def offy_chamber(x, y, hl, hw, z0, z1):
    """A cast box under a carburetor pad, rounded at its corners and closed below."""
    return loft([((x, y, z), (1, 0, 0), (0, 1, 0), hl * k, hw * k, 5.0)
                 for z, k in ((z0, 0.8), (z0 + 0.25, 0.95), (z0 + 0.7, 1.0), (z1, 1.0))], 40, cap_first=True)


def offy_2x1(d):
    pad_z = OFFY_Z + 1.2
    for k, x in enumerate((INTAKE_X[1], INTAKE_X[4])):
        tag = "" if k == 0 else " (2)"
        carb_pad(d, f"intake_manifold_pad{tag}", x, OFFY2_PAD_Y, (1.75, 1.95), 0.4, pad_z - 0.4, pad_z,
                 ONE_BARREL_BORES)
        top = one_barrel(d, x, OFFY2_PAD_Y, pad_z, tag)
        four_barrel_cleaner(d, top, x, OFFY2_PAD_Y, ONE_BARREL_CLEANER, tag)
        # The round boss on top of runner 2 (5).
        d.cylinder(f"intake_manifold_boss{tag}", (x, 0.2, OFFY_Z), (0, 0, 1), 1.0, RAM_RUNNER[1] + 0.12)
    # The web between the middle arms, the rib between runners 3 and 4, the bosses on the web.
    web = [((-1.0, 1.0), 0.3), ((1.0, 1.0), 0.3), ((-3.3, -4.0), 0.3), ((3.3, -4.0), 0.3),
           ((-1.6, -6.1), 0.3), ((1.6, -6.1), 0.3)]
    sk = d.sketch("XY", "Middle web", offset=OFFY_Z - 0.2)
    d.c += outline_commands(*hull_outline(web))
    d.finish()
    d.extrude(sk, "intake_manifold_web", 0.35)
    d.box("intake_manifold_rib", (-0.25, -1.4, OFFY_Z - 0.6), (0.25, 1.2, OFFY_Z + 0.85))
    for k, (x, y) in enumerate(((0.0, -1.4), (0.0, -4.9), (-1.2, -5.8), (1.2, -5.8))):
        d.cylinder("intake_manifold_bosses" + ("" if k == 0 else f" ({k + 1})"), (x, y, OFFY_Z - 0.55), (0, 0, 1),
                   0.9, 1.0)


def offy_2x1_meshes():
    hl, hw = OFFY2_CHAMBER
    runners, chambers = [], []
    for side in (-1, 1):
        a, b, c = (0, 1, 2) if side < 0 else (5, 4, 3)
        px = INTAKE_X[b]
        runners.append(offy_runner(a, (INTAKE_X[a], OFFY2_PAD_Y), (px, OFFY2_PAD_Y)))
        runners.append(offy_runner(b, (px, OFFY2_PAD_Y)))
        # The middle arm comes in low on the pad's inner side, clear of runner 2 (5) coming in above it.
        runners.append(offy_runner(c, (INTAKE_X[c], -1.4), (px, OFFY2_PAD_Y - 0.7), r=2.0))
        chambers.append(offy_chamber(px, OFFY2_PAD_Y, hl, hw, OFFY_Z - 1.1, OFFY_Z + 0.85))
    bores = [b for px in (INTAKE_X[1], INTAKE_X[4]) for b in carb_pad_bores(px, OFFY2_PAD_Y, OFFY_Z + 1.05,
                                                                            ONE_BARREL_BORES)]
    return {"intake_manifold_runners": em.merge(runners), "intake_manifold_chambers": em.merge(chambers),
            "intake_manifold_bores": em.merge(bores)}


def offy_4bbl(d):
    x, y, hl, hw = OFFY4_PLENUM
    pad_z = OFFY_Z + 1.5
    carb_pad(d, "intake_manifold_pad", x, y, (2.9, 2.75), 0.45, pad_z - 0.5, pad_z, FOUR_BARREL_BORES)
    top = four_barrel(d, pad_z, x, y)
    four_barrel_cleaner(d, top, x, y, OFFY4_CLEANER)
    # The bosses low on the plenum's far side.
    for k, bx in enumerate((-1.6, 0.0, 1.6)):
        d.cylinder("intake_manifold_bosses" + ("" if k == 0 else f" ({k + 1})"), (x + bx, y - hw + 0.2, OFFY_Z - 1.3),
                   (0, 0, 1), 0.9, 1.1)


def offy_4bbl_meshes():
    x, y, hl, hw = OFFY4_PLENUM
    runners = []
    for side in (-1, 1):
        a, b, c = (0, 1, 2) if side < 0 else (5, 4, 3)
        y1, y2 = OFFY4_ENTRY_Y
        # Runner 1 (6) sweeps round on a wide arc, drawn point by point (a fillet's radius is
        # held to its legs).
        big, xa = 4.5, INTAKE_X[a]
        arc = [(xa - side * big * (1.0 - math.cos(t)), y1 + big * (1.0 - math.sin(t)))
               for t in np.linspace(0.0, math.pi / 2, 10)]
        runners.append(offy_runner(a, *arc, (x + side * 1.0, y1), r=1.0))
        runners.append(offy_runner(b, (INTAKE_X[b], y2), (x + side * 1.0, y2), r=2.4))
        runners.append(offy_runner(c, (INTAKE_X[c], y)))
    plenum = offy_chamber(x, y, hl, hw, OFFY_Z - 1.2, OFFY_Z + 1.05)
    return {"intake_manifold_runners": em.merge(runners), "intake_manifold_plenum": plenum,
            "intake_manifold_bores": em.merge(carb_pad_bores(x, y, OFFY_Z + 1.35, FOUR_BARREL_BORES)),
            "carb_throat": four_barrel_throats(x, y, OFFY_Z + 1.5)}


# The right side (car frame).

def dist_foot():
    return W3(DIST_X, *DIST_FOOT)


def distributor(d):
    a = dist_axis()
    base = dist_foot()
    d.cylinder("engine_block_distributor_boss", base, a, 1.7, 2.2)
    d.cylinder("distributor_shank", base + a * 2.2, a, 1.0, 0.6)
    d.cylinder("distributor_body", base + a * 2.8, a, 2.4, 2.4)
    d.cylinder("distributor_cap", base + a * 5.2, a, 2.9, 1.5)
    d.cylinder("distributor_cap_top", base + a * 6.7, a, 1.6, 0.45)
    e1 = np.array([1.0, 0.0, 0.0])
    e2 = np.cross(a, e1)
    for k in range(6):
        t = math.radians(30 + 60 * k)
        d.cylinder(f"distributor_cap_tower_{k}", base + a * 6.6 + 1.05 * (math.cos(t) * e1 + math.sin(t) * e2), a,
                   0.42, 0.55)
    # The vacuum advance off its side toward the back.
    side = base + a * 4.0
    d.cylinder("vacuum_advance", side + e1 * 1.2, e1, 1.4, 0.8)
    d.cylinder("vacuum_advance_arm", side, e1, 0.4, 1.25)


def dist_axis():
    return Wdir(*unit(DIST_BANK_AXIS))


def dist_towers():
    a = dist_axis()
    e1 = np.array([1.0, 0.0, 0.0])
    e2 = np.cross(a, e1)
    top = dist_foot() + a * 7.15
    return [top + 1.05 * (math.cos(t) * e1 + math.sin(t) * e2) for t in (math.radians(30 + 60 * k) for k in range(6))]


def arc_wire(p0, p1, sag, n=10):
    """A plug wire from p0 to p1 hanging sag below the straight line between them."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return [p0 + (p1 - p0) * t - np.array([0.0, 0.0, sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, n)]


def distributor_hole():
    a = dist_axis()
    return {"engine_block_distributor_hole": em.disc(dist_foot() + a * 2.204, a, 0.5, 12)}


def wire_meshes():
    towers = sorted(dist_towers(), key=lambda q: q[0])
    wires = [tube3(arc_wire(plug_tip(i) + Wdir(*PLUG_AXIS) * 0.2, towers[i], 1.2), 0.17, 8) for i in range(6)]
    boots = [em.cylinder(plug_tip(i) - Wdir(*unit(PLUG_AXIS)) * 0.3, Wdir(*unit(PLUG_AXIS)), 0.32, 0.8, 10)
             for i in range(6)]
    x, y, _, z1, _ = COIL
    coil_wire = tube3(arc_wire((x, y, z1 + 0.5), dist_foot() + dist_axis() * 7.2, -0.6), 0.17, 8)
    return {"plug_wires": em.merge(wires + [coil_wire]), "plug_wire_boots": em.merge(boots)}


def right_side(d):
    distributor(d)
    # The oil filter on the pump's pad, out to the right.
    fb = unit(OIL_FILTER_BANK_AXIS)
    fa = Wdir(*fb)
    base = W3(OIL_FILTER_X, OIL_PUMP[3] - 0.1 + 0.4 * fb[0], 0.9 + 0.4 * fb[1])
    d.cylinder("oil_filter", base, fa, 3.7, 4.6)
    d.cylinder("oil_filter_base", base, fa, 2.9, 0.4)

    # The fuel pump on its pad, its body out to the right, the lines' fittings.
    pad = W3(FUEL_PUMP_X, CASE_A + 0.5, 0.8)
    out = Wdir(1.0, 0.0)
    d.cylinder("fuel_pump_body", pad, out, 2.2, 1.0)
    d.cylinder("fuel_pump", pad + out * 1.0, out, 3.0, 1.3)
    d.cylinder("fuel_pump_fitting", pad + out * 2.3, out, 0.5, 0.5)

    # The coil, standing on a bracket off the block.
    x, y, z0, z1, dia = COIL
    d.cylinder("coil", (x, y, z0), (0, 0, 1), dia, z1 - z0)
    d.cylinder("coil_tower", (x, y, z1), (0, 0, 1), 0.65, 0.5)
    foot = W3(x, CAM_A, 5.2)
    d.box("coil_bracket", (x - 0.4, foot[1] - 0.1, z0 + 1.5), (x + 0.4, y, z0 + 2.0))

    # The dipstick up the right side, leaning with the bank, its ring on top.
    x, a, h0, h1 = DIPSTICK
    d.cylinder("dipstick", W3(x, a, h0), Wdir(0, 1), 0.3, h1 - h0)
    d.cylinder("dipstick_ring", W3(x, a, h1), Wdir(0, 1), 1.0, 0.2)


# The front (car frame).

def front(d):
    pump = W(*PUMP_BANK)
    d.cylinder("water_pump_snout", (COVER_FACE + 0.4, *pump), (-1, 0, 0), 1.5, COVER_FACE + 0.4 - BELT_X)
    d.cylinder("crank_snout", (COVER_FACE, 0.0, 0.0), (-1, 0, 0), 2.2, COVER_FACE - BELT_X + 0.8)
    pulleys = [("crank", (0.0, 0.0), CRANK_PULLEY_R), ("pump", tuple(pump), PUMP_PULLEY_R),
               ("generator", GENERATOR, GEN_PULLEY_R)]
    for name, (y, z), r in pulleys:
        d.cylinder(f"pulley_{name}", (BELT_X + 0.45, y, z), (-1, 0, 0), r * 2, 0.9)
    d.cylinder("pulley_crank_damper", (BELT_X + 1.35, 0.0, 0.0), (-1, 0, 0), CRANK_PULLEY_R * 2 - 0.4, 1.0)
    sk = d.sketch("YZ", "Belt", offset=BELT_X)
    d.c += outline_commands(*hull_outline([(c, r) for _, c, r in pulleys]))
    d.c += outline_commands(*hull_outline([(c, r + 0.3) for _, c, r in pulleys]), first=len(pulleys) + 1)
    d.finish()
    d.extrude(sk, "belt", 0.55, "symmetric")

    # The fan on the pump's pulley.
    py, pz = pump
    d.cylinder("fan_hub", (FAN_X + 0.6, py, pz), (-1, 0, 0), 2.6, 0.6)
    d.cylinder("fan_spacer", (BELT_X - 0.45, py, pz), (-1, 0, 0), 1.6, BELT_X - 0.45 - FAN_X - 0.6)
    sk = d.sketch("YZ", "Fan", offset=FAN_X)
    blade = [(1.1, -0.9), (FAN_R - 1.4, -1.6), (FAN_R, -1.0), (FAN_R, 1.0), (FAN_R - 1.4, 1.6), (1.1, 0.9)]
    for k in range(4):
        t = math.radians(20 + 90 * k)
        c, sn = math.cos(t), math.sin(t)
        d.poly([(py + r * c - w * sn, pz + r * sn + w * c) for r, w in blade])
    d.finish()
    d.extrude(sk, "fan_blades", 0.12, "symmetric")

    # The generator low on the left, its bracket to the block.
    gy, gz = GENERATOR
    d.cylinder("generator", (BLOCK_FRONT, gy, gz), (1, 0, 0), GENERATOR_R * 2, GENERATOR_BACK - BLOCK_FRONT)
    d.cylinder("generator_end", (BLOCK_FRONT, gy, gz), (-1, 0, 0), GENERATOR_R * 2 - 0.6, 0.6)
    d.cylinder("generator_shaft", (BLOCK_FRONT - 0.6, gy, gz), (-1, 0, 0), 0.7, BLOCK_FRONT - 0.6 - BELT_X)
    foot = W(-CASE_A, 2.0)
    d.box("generator_bracket", (-9.5, gy + GENERATOR_R - 0.3, gz - 0.4), (-8.6, foot[0] + 0.2, gz + 0.4))


# The left side, back and bottom (car frame).

def bottom(d):
    sy, sz, sd, s0, s1 = STARTER
    d.cylinder("starter", (s0, sy, sz), (1, 0, 0), sd, s1 - s0)
    d.cylinder("starter_solenoid", (s0 + 1.2, sy - 0.6, sz + sd / 2 + 0.7), (1, 0, 0), 2.0, 4.0)
    d.cylinder("starter_nose", (s1, sy, sz), (1, 0, 0), sd * 0.6, BLOCK_BACK + FLYWHEEL[1] - s1)

    dia, depth = FLYWHEEL
    sk = d.sketch("YZ", "Flywheel housing", offset=BLOCK_BACK)
    d.circle((0.0, 0.0), dia / 2)
    d.circle((0.0, 0.0), dia / 2 - 0.4)
    d.finish()
    d.extrude(sk, "engine_block_flywheel_housing", depth)
    sk = d.sketch("YZ", "Flywheel flange", offset=BLOCK_BACK + depth - 0.3)
    d.circle((0.0, 0.0), dia / 2 + 0.6)
    d.circle((0.0, 0.0), dia / 2 - 0.4)
    d.finish()
    d.extrude(sk, "engine_block_flywheel_flange", 0.3)
    d.cylinder("flywheel", (BLOCK_BACK + 0.3, 0.0, 0.0), (1, 0, 0), dia - 1.4, 0.8)
    d.cylinder("flywheel_hub", (BLOCK_BACK + 1.1, 0.0, 0.0), (1, 0, 0), 3.0, 0.25)

    # The pan: its top along the leaned rail, level underneath, deep under the left.
    ra, rh = RAIL
    top_l, top_r = W(-ra, rh - 0.25), W(ra, rh - 0.25)
    sect = [tuple(top_r), tuple(top_l)] + PAN_SECTION
    sk = d.sketch("YZ", "Oil pan", offset=BLOCK_FRONT)
    d.poly(ccw(sect))
    d.finish()
    d.extrude(sk, "oil_pan", PAN_BACK - BLOCK_FRONT)
    d.cylinder("oil_pan_drain", (-4.0, -2.0, PAN_FLOOR), (0, 0, -1), 0.9, 0.3)


def flywheel_meshes():
    return {"flywheel_holes": em.merge([em.disc((BLOCK_BACK + 1.104, 5.0 * math.cos(t), 5.0 * math.sin(t)),
                                                (1, 0, 0), 0.2, 8) for t in np.radians(np.arange(30, 360, 60))])}


# Building.

ROUND = "r0.35"
REDUCE_FACTORS = [
    ("engine_block_deck", 0), ("engine_block_oil_pump", 0), ("engine_block_fuel", 0),
    ("engine_block_distributor_pad", 0), ("engine_block", 0), ("cylinder_head", 0),
    ("head_bolts", 0),
    ("timing_cover", "r0.3"), ("oil_pan", 0), ("intake_manifold_plenum", "r0.3"), ("intake_manifold_pad", "r0.3"),
    ("carburetor_base", 0), ("carburetor_air_horn", 0), ("carburetor_lever", 0), ("carburetor_bowl", ROUND),
    ("carburetor_horn", ROUND),
    ("belt", "r0.3"), ("fan_blades", 0), ("air_cleaner", ROUND), ("coil_bracket", 0), ("generator_bracket", 0),
    ("exhaust_flange", "n900"), *hd.REDUCE,
]


def reduce_obj(src, dst, blender):
    r = subprocess.run([blender, "-b", "--factory-startup", "--python-expr", BLENDER_REDUCE,
                        "--", src, dst, json.dumps(REDUCE_FACTORS)], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst):
        sys.exit(f"blender: {r.stderr.strip() or r.stdout.strip()}")


def finish_for(name, what="engine"):
    if what in ("intake", "offy-2x1", "offy-4bbl") and name.startswith("intake_manifold") and \
            not name.startswith("intake_manifold_bores"):
        return SATIN_ALUMINUM
    for prefix, mat in FINISHES:
        if name.startswith(prefix):
            return mat
    return PAINT


def build(what):
    """The design's commands, the meshes {name: (positions, normals, indices)} in inches,
    and the names drawn in the bank's frame."""
    d = Slant()
    meshes, leaned_meshes = {}, {}
    if what == "headers":
        headers(d)
        meshes.update(header_meshes())
    elif what in ("intake", "offy-2x1", "offy-4bbl"):
        with d.bank():
            port_flanges(d, "intake_manifold", "intake")
        builder, mesher = {"intake": (longram, longram_meshes), "offy-2x1": (offy_2x1, offy_2x1_meshes),
                           "offy-4bbl": (offy_4bbl, offy_4bbl_meshes)}[what]
        builder(d)
        meshes.update(mesher())
    else:
        with d.bank():
            block(d)
            deck(d)
            head(d)
            port_flanges(d, "intake_manifold", "intake")
            port_flanges(d, "exhaust_manifold", "exhaust")
        stock_intake(d)
        one_barrel(d)
        air_cleaner(d)
        stock_exhaust(d)
        right_side(d)
        front(d)
        bottom(d)
        leaned_meshes.update(deck_meshes())
        leaned_meshes.update(stock_cover_meshes())
        for part in (stock_intake_meshes, air_cleaner_meshes, stock_exhaust_meshes, wire_meshes, flywheel_meshes,
                     distributor_hole):
            meshes.update(part())
    for name, (p, n, i) in leaned_meshes.items():
        meshes[name] = (lean(p), lean(n), i)
    return d, meshes


def finish_design(tool, sc, raw_obj, leaned, meshes, tmp):
    """Make the saved design whole, as the GLB is: turn the bank's bodies into place, and
    bring in the meshes built here (pistons, runners, tubes, cover shells...) as mesh
    bodies (engine_meshes.insert_meshes)."""
    names = [line[2:].strip() for line in open(raw_obj) if line.startswith("o ")]
    turn = [n for n in names if re.sub(r"([ _]\(\d+\))+$", "", n) in leaned]
    before = [cmd("solid.move", bodies=turn, axis=[1, 0, 0], angle=f"{-math.degrees(LEAN):g} deg",
                  origin=[0, 0, 0], name="Lean the bank")] if turn else []
    em.insert_meshes(SolidCraft(tool).run, sc, meshes, tmp, before)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="engine", choices=tuple(STEMS),
                    help="the engine with its stock manifolds (default); or alone: the headers, "
                         "the long-ram intake, or Offenhauser's dual one-barrel or four-barrel intake")
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    stem = STEMS[args.what]
    sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(ROOT, "assets", "parts", stem + ".glb"))
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    blender = shutil.which(args.blender) or args.blender
    if not os.path.exists(blender):
        sys.exit(f"no Blender at {args.blender}")

    d, meshes = build(args.what)
    with tempfile.TemporaryDirectory() as tmp:
        obj = os.path.join(tmp, "engine.obj")
        d.c.append(cmd("file.export_obj", path=obj))
        script = os.path.join(tmp, "engine.json")
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        os.makedirs(os.path.dirname(sc), exist_ok=True)
        print(f"building {stem}")
        SolidCraft(tool).run(script, "--save", sc)
        finish_design(tool, sc, obj, d.leaned, meshes, tmp)
        print("thinning the mesh")
        thin = os.path.join(tmp, "thin.obj")
        reduce_obj(obj, thin, blender)
        bodies = read_tris(thin)
    made = {n.replace(" ", "_") for n in bodies}
    wanted = {c["params"]["body_name"] for c in d.c if "body_name" in c.get("params", {})}
    missing = sorted(w for w in wanted if w.replace(" ", "_") not in made)
    if missing:
        print("missing bodies: " + ", ".join(missing))

    leaned = {n.replace(" ", "_") for n in d.leaned}
    merged = {}
    for name, (p, t) in bodies.items():
        base = re.sub(r"([ _]\(\d+\))+$", "", name)
        if base.replace(" ", "_") in leaned:
            p = lean(p)
        p, nr, i = crease_normals(p, t)
        if base in merged:
            mp, mn, mi = merged[base]
            merged[base] = (np.vstack([mp, p]), np.vstack([mn, nr]), np.concatenate([mi, i + len(mp)]))
        else:
            merged[base] = (p, nr, i)
    merged.update(em.to_mm(meshes))
    parts = []
    for name, (p, nr, i) in merged.items():
        p = p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36])
        parts.append((name, p, nr, i, finish_for(name, args.what)))
    write_glb(glb, parts)
    allp = np.concatenate([p for _, p, *_ in parts])
    print(f"{os.path.relpath(sc, ROOT)}\n{os.path.relpath(glb, ROOT)}: {len(parts)} bodies, "
          f"{sum(len(i) for *_, i, _ in parts) // 3} triangles, extent "
          f"{np.round(allp.min(axis=0), 2).tolist()} to {np.round(allp.max(axis=0), 2).tolist()}")


if __name__ == "__main__":
    main()
