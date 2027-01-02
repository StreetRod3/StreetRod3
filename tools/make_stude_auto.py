#!/usr/bin/env python3
"""Build the 1953 Commander's Automatic Drive, Borg-Warner's DG-200, with its converter housing, in
SolidCraft, and export it as a game GLB:

    python3 tools/make_stude_auto.py

It takes the place of the three-speed of make_stude_trans.py and is drawn in the same frame, in
inches from the crank at the block's middle: x back, y to the right, z up.

The lengths and heights are the section's in the shop manual, the left side is its picture of the
gearbox, and the right, the back and the underneath are photos of the DG-250 that followed it
(reference/parts/studebaker-transmission/; notes.md there has the measuring). It has:

  converter_housing  cast, open at the front and below, with the starter's pocket at the left, and a
                     screened slot for the converter's cooling air each side
  converter          the torque converter with its starter gear, seen through the slots
  converter_cover    the stamped cover below the housing, with the chute the air leaves by
  auto_case          the case, with the oil filler and the maker's plate at the left
  auto_*_servo       the covers over the band servos: reverse at the left, low and forward at the right
  auto_pan           the oil pan, its drain plug at the front left corner
  auto_extension     the case behind, with the speedometer's drive at the left, the rear oil pump and
                     the anti-creep switch at the right, and the throttle's lever
  output_yoke        the yoke the driveshaft's joint bolts to
  mount              a rubber each side of the housing, on a pedestal on the frame member's raised ends

Writes resources/engines/transmission-studebaker-automatic.sc and
assets/parts/transmission-studebaker-automatic.glb. Needs SolidCraft's command line and Blender.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import castings as ca  # noqa: E402
import make_stude_trans as manual  # noqa: E402
from make_flathead import BLACK, MACHINED, RUBBER, STEEL  # noqa: E402
from make_sbc import SBC  # noqa: E402
from make_stude import OLIVE, RAIL_Z, STARTER  # noqa: E402
from make_stude_trans import EAR_BOLTS, FLANGE, FRONT, IRON, LEAN, RIM_BOLTS, both, bolts, curved, mount_frame, polar, smoothed  # noqa: E402,F401
from make_vw import mat  # noqa: E402

STEM = "transmission-studebaker-automatic"
STEP = 0.085

# The housing. Its flange has the three-speed's bolts, but ends below where the cover is.
BACK = FRONT + 7.84
WALL = 0.28
RIM = [(0.0, 7.7), (2.4, 7.72), (5.2, 6.4), (7.1, 3.7), (7.55, 0.9), (7.5, -1.6), (7.05, -3.7), (5.9, -5.3), (4.1, -6.5), (1.9, -7.3), (0.0, -7.5)]
DOME = PchipInterpolator([0, 0.3, 0.5, 0.6, 0.73, 0.86, 0.94, 1.0], [1.0, 1.0, 0.95, 0.875, 0.68, 0.37, 0.15, 0.04])      # from the back's outline (0) to the front's (1)
SPLIT = -5.05                   # the cover's flange
CHUTE, CHUTE_Y = (0.7, 2.9, 1.7, -7.85), -0.9     # off the front: from, to; half wide; bottom
SLOT = (BACK - 1.15, -0.7, 0.53, 1.95)      # the air's slot each side: middle x, z; half wide, half tall
TOP_BOLTS = (3.9, 2.9)
LOW_STUDS = (2.25, -4.6)
# The flat each side for the mount: its middle, and the way it faces.
SEAT = np.array([BACK - 2.35, 5.35, -3.75])
SEAT_WAY = np.array([0.0, np.cos(np.radians(38)), -np.sin(np.radians(38))])

# The case, and the one behind it.
CASE = 9.5
TAIL = BACK + CASE
TAIL_END = TAIL + 3.9
RAIL = -5.2                     # the pan's flange
PAN = (1.0, 8.85, 3.55, -7.5, -6.95)         # inside the flange: from, to off the case's front; half wide; bottom, front and back
JOINT = TAIL_END + 1.6          # the joint's middle
FILLER = (5.6, -4.45)
PLATE = (5.65, -1.2)

# Bolts as (off the case's front, z). Each cover's outline goes round them.
REVERSE_BOLTS = [(0.5, -1.25), (0.5, -2.45), (1.85, -2.0), (3.3, -2.95), (1.45, -3.85), (0.5, -5.1)]
REVERSE_RING = [(0.5, -1.25), (1.9, -1.25), (2.35, -1.7), (3.5, -2.5), (4.35, -3.1), (4.45, -3.9), (4.05, -4.8), (3.1, -5.45), (1.0, -5.55), (0.5, -5.1)]
ADJUST = [(3.85, -3.8), (7.2, -3.3)]
LOW = [((3.9, -4.3), 1.45), ((7.35, -4.3), 1.6)]
LOW_BOLTS = [(8.0, -2.75), (4.4, -2.45), (2.45, -3.05), (2.3, -5.1), (5.75, -5.75), (9.05, -5.45), (9.15, -3.45), (5.65, -3.6)]
LOW_RING = [(8.0, -2.75), (5.9, -2.3), (4.4, -2.45), (2.45, -3.05), (2.05, -4.1), (2.3, -5.1), (3.7, -5.75), (7.2, -5.85), (9.05, -5.45), (9.35, -4.4), (9.15, -3.45)]
PAN_BOLTS = [(x, s * 3.93) for s in (1, -1) for x in (0.55, 3.3, 6.1, 8.9)] + [(9.25, -1.9), (9.25, 1.9)]

# Behind: the outline of the front part, and of the box the governor is in, at the left.
FRONT_PART = [(-3.45, 0.0)] + [(-3.45 * np.cos(a), 3.45 * np.sin(a)) for a in np.linspace(0.15, np.pi * 1.06, 26)] + [(3.0, -2.4), (2.2, -3.7), (0.8, -4.1), (-3.0, -4.1), (-3.5, -3.6)]
GOVERNOR = [(-3.3, 0.5), (-2.5, 1.75), (-0.6, 1.75), (0.9, -1.5), (1.1, -3.9), (-3.0, -3.95), (-3.3, -3.6)]
SPEED_BOLTS = [(TAIL + 0.7, -2.3), (TAIL + 2.55, -1.65)]
PUMP = (TAIL + 1.55, -2.15)
PUMP_BOLTS = [(TAIL + 1.55 + 1.32 * np.cos(a), -2.15 + 1.32 * np.sin(a)) for a in np.radians((100, 172, 244, 316, 28))]
SWITCH = (3.35, -1.95)
CORNER_BOLT = (-3.45, -4.1)
SHOULDER_BOLTS = [(-0.95, 2.85), (2.2, 2.15)]


EDGE = [(y - 0.5 * np.exp(-((z - 0.4) / 2.6) ** 2) if y < 0 else y, z) for y, z in curved(both(RIM) + [RIM[0]], 120)][:-1]
_a, _front = polar(EDGE)
_front = smoothed(_front - 0.62, 10)
_back = smoothed(polar([(4.3 * np.cos(a), 4.3 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 60, endpoint=False)])[1], 4)


def dome(p, shrink=0.0):
    a, r = np.arctan2(p[:, 2], p[:, 1]), np.hypot(p[:, 1], p[:, 2])
    s = np.clip((p[:, 0] - FRONT) / (BACK - FRONT), 0, 1)
    f, b = np.interp(a, _a, _front, period=2 * np.pi), np.interp(a, _a, _back, period=2 * np.pi)
    return (r - b - (f - b) * DOME(s) + shrink) * 0.72


def prism(u, v, w, ring, lo, hi, r=0.08, grow=0.0):
    """An outline in u and v, grown with round corners, between two places along w."""
    return ca.smax(ca.outline(u, v, ring) - grow, np.abs(w - (lo + hi) / 2) - (hi - lo) / 2, r)


def mirrored(p):
    return p * [1, -1, 1]


def back_face(p, x0, x1):
    """The round flange where the case bolts on, with its four ears."""
    x, y, z = p.T
    disc = ca.smax(np.hypot(y, z) - 4.45, np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2, 0.12)
    for ey, ez in (TOP_BOLTS, LOW_STUDS):
        for s in (1, -1):
            disc = ca.smin(disc, ca.post(p, (x0, s * ey, ez), (1, 0, 0), 0.55, x1 - x0, 0.05), 0.4)
    return disc


def housing_field(p):
    x, y, z = p.T
    sy, sz = STARTER
    ends = np.maximum(x - BACK, FRONT - x)
    pocket = ca.post(p, (FRONT, sy, sz), (1, 0, 0), 1.9, 3.2, 0.9)
    solid = ca.smax(ca.smin(dome(p), pocket, 0.9), ends, 0.04)
    ring = ca.smax(ca.outline(y, z, EDGE) + 0.24, np.abs(x - FRONT - FLANGE / 2) - FLANGE / 2, 0.1)
    rim = ca.smin(ring, ca.post(p, (FRONT, sy, sz), (1, 0, 0), 1.93, FLANGE, 0.06), 0.9)
    for by, bz in RIM_BOLTS + [(6.5, -3.9)]:
        for side in (1, -1):
            if side < 0 and np.hypot(-by - sy, bz - sz) < 1.7:
                continue
            rim = ca.smin(rim, ca.post(p, (FRONT, side * by, bz), (1, 0, 0), 0.52, FLANGE + 0.12, 0.06), 0.18)
    solid = ca.smin(solid, rim, 0.3)
    solid = ca.smin(solid, back_face(p, BACK - 0.45, BACK), 0.25)
    q = np.column_stack([x, np.abs(y), z])
    # A flat each side with the slot in it, running down into the one for the mount.
    flat = ca.box(q, (SLOT[0] - 1.0, 3.6, SLOT[1] - 2.5), (BACK - 0.02, 5.2, SLOT[1] + 2.45), 0.15)
    solid = ca.smin(solid, flat, 0.45)
    v = q - SEAT
    up = np.cross(SEAT_WAY, [1.0, 0, 0])
    seat = ca.box(np.column_stack([v[:, 0], v @ up, v @ SEAT_WAY]), (-1.25, -1.15, -2.2), (1.25, 1.15, 0.0), 0.12)
    solid = ca.smin(solid, seat, 0.4)
    # The bottom's corners, down to the pan's level.
    low = ca.box(q, (BACK - 3.2, -1, SPLIT), (BACK, 3.6, -3.6), 0.1)
    solid = ca.smin(solid, low, 0.3)
    hollow = np.maximum(dome(p, WALL), x - BACK + 0.4)
    hollow = ca.smin(hollow, ca.post(p, (FRONT - 0.5, sy, sz), (1, 0, 0), 1.63, 3.45, 0.7), 0.3)
    solid = ca.smax(solid, -hollow, 0.08)
    solid = ca.smax(solid, -ca.post(p, (BACK - 1.2, 0, 0), (1, 0, 0), 3.62, 2.0, 0.02), 0.04)
    slot = ca.box(q, (SLOT[0] - SLOT[2], 3.4, SLOT[1] - SLOT[3]), (SLOT[0] + SLOT[2], 9, SLOT[1] + SLOT[3]), 0.35)
    solid = ca.smax(solid, -slot, 0.06)
    solid = ca.smax(solid, SPLIT - z, 0.04)
    return np.maximum(solid, ends)


def cover_field(p):
    """Filled: only its outside shows."""
    x, y, z = p.T
    ends = np.maximum(x - BACK + 0.9, FRONT + 0.03 - x)
    tray = ca.smax(np.maximum(dome(p, 0.12), x - BACK + 1.3), z - SPLIT, 0.03)
    # The chute the air leaves by, hung under it and open at the back.
    x0, x1, half, low = CHUTE
    chute = ca.box(p, (FRONT + x0, CHUTE_Y - half, low), (FRONT + x1, CHUTE_Y + half, -5.5), 0.2)
    chute = ca.smax(chute, low + 0.55 - z - 0.55 * (x - FRONT - x0), 0.1)
    tray = ca.smin(tray, chute, 0.15)
    tray = ca.smax(tray, -ca.box(p, (FRONT + x0 + 0.5, CHUTE_Y - half + 0.13, low + 0.13), (FRONT + x1 + 1, CHUTE_Y + half - 0.13, -6.95), 0.08), 0.04)
    lip = np.maximum(dome(p, -0.32), np.abs(z - SPLIT + 0.06) - 0.06)
    front = np.maximum(ca.outline(y, z, EDGE) + 0.3, np.abs(x - FRONT - 0.1) - 0.07)
    solid = ca.smin(tray, np.minimum(lip, front), 0.12)
    return np.maximum(np.maximum(solid, ends), z - SPLIT - 0.0)


def case_field(p):
    x, y, z = p.T
    u = x - BACK
    # The drum the bands are in, drawn in at the back, and the sides down to the pan.
    drum = ca.smax(np.hypot(y, z) - 3.62 + 0.55 * np.maximum(u - 8.35, 0) ** 1.2, np.abs(u - 4.7) - 4.7, 0.3)
    half = [(3.45, 0.9), (3.72, -0.6), (3.8, -2.6), (3.95, -4.2), (4.0, RAIL)]
    sides = ca.smax(ca.outline(y, z, both(half)), np.abs(u - CASE / 2) - CASE / 2 + 0.02, 0.15)
    solid = ca.smin(drum, sides, 0.5)
    front = ca.smin(back_face(p, BACK, BACK + 0.45), prism(y, z, u, both([(3.9, -2.0), (4.15, -3.5), (4.2, RAIL)]), 0.0, 0.45, 0.05), 0.3)
    front = ca.smin(front, ca.box(p, (BACK, -0.6, 3.6), (BACK + 0.42, 0.6, 4.85), 0.1), 0.25)
    solid = ca.smin(solid, front, 0.3)
    rail = ca.box(p, (BACK, -4.25, RAIL), (TAIL - 0.02, 4.25, RAIL + 0.32), 0.08)
    solid = ca.smin(solid, rail, 0.25)
    solid = ca.smin(solid, prism(y, z, u, FRONT_PART, CASE - 0.4, CASE, 0.06), 0.25)
    for by, bz in SHOULDER_BOLTS:
        solid = ca.smin(solid, ca.post(p, (TAIL - 1.5, by, bz), (1, 0, 0), 0.5, 1.5, 0.1), 0.25)
    solid = ca.smin(solid, ca.box(p, (TAIL - 1.5, -3.75, -0.2), (TAIL, -2.0, 1.3), 0.2), 0.3)
    # The step at the front left, and the webs at the right.
    solid = ca.smin(solid, ca.box(p, (BACK + 0.2, -4.05, -0.5), (BACK + 2.3, -2.5, 0.85), 0.15), 0.3)
    # The filler's neck, its foot narrowing down the side.
    fx, fy = BACK + FILLER[0], FILLER[1]
    neck = ca.smin(ca.post(p, (fx, fy, 1.2), (0, 0, 1), 0.8, 1.2, 0.06), ca.rod(p, (fx, fy, 1.45), (fx, fy + 0.7, 0.2), 0.82, 0.46), 0.15)
    neck = ca.smin(neck, ca.box(p, (fx - 0.6, fy, 0.5), (fx + 0.6, -2.3, 1.9), 0.2), 0.3)
    neck = ca.smin(neck, ca.post(p, (fx, fy - 0.62, 0.95), (0, -1, 0), 0.34, 0.3, 0.05), 0.12)
    solid = ca.smin(solid, neck, 0.35)
    # The oval the maker's plate is on, and the bosses for the adjuster and the selector's shaft.
    oval = (np.hypot((u - PLATE[0]) / 2.0, (z - PLATE[1]) / 0.79) - 1) * 0.7
    solid = ca.smin(solid, ca.smax(oval, np.abs(y + 3.6) - 0.42, 0.06), 0.2)
    for (bx, bz), r, out in ((ADJUST[1], 0.46, 4.3), ((7.8, -4.5), 0.5, 4.35)):
        solid = ca.smin(solid, ca.post(p, (BACK + bx, -3.5, bz), (0, -1, 0), r, out - 3.5, 0.06), 0.2)
    solid = ca.smin(solid, ca.post(p, (BACK + 1.45, 3.5, -3.9), (0, 1, 0), 0.5, 0.75, 0.06), 0.2)
    return np.maximum(solid, np.maximum(x - TAIL, BACK - x))


def reverse_field(p):
    """The reverse servo's cover. Out is the car's left."""
    x, y, z = p.T
    u, w = x - BACK, -y
    solid = prism(u, z, w, REVERSE_RING, 3.7, 4.85, 0.14, 0.42)
    solid = ca.smin(solid, ca.post(p, (BACK + 2.3, -4.0, -4.0), (0, -1, 0), 1.9, 1.15, 0.2, 0.25), 0.4)
    for bx, bz in REVERSE_BOLTS:
        solid = ca.smin(solid, ca.post(p, (BACK + bx, -4.0, bz), (0, -1, 0), 0.4, 1.3, 0.08), 0.22)
    # The oil's passage up the front edge, and the seat of the valve's cover.
    solid = ca.smin(solid, ca.rod(p, (BACK + 0.95, -4.95, -2.2), (BACK + 0.95, -4.95, -5.5), 0.42), 0.25)
    solid = ca.smin(solid, ca.box(p, (BACK + 1.75, -5.6, -5.7), (BACK + 3.5, -4.5, -4.05), 0.15), 0.25)
    solid = ca.smin(solid, ca.post(p, (BACK + ADJUST[0][0], -4.0, ADJUST[0][1]), (0, -1, 0), 0.5, 1.15, 0.07), 0.25)
    return np.maximum(solid, 0.03 - u)


VALVE = [(1.85, -4.2), (2.5, -3.75), (3.55, -4.6), (3.2, -5.4), (2.5, -5.8), (1.85, -5.35)]
VALVE_BOLTS = [(2.5, -3.8), (1.85, -5.35), (3.0, -5.45)]


def valve_field(p):
    """The small cover on it, over the reverse shuttle valve."""
    x, y, z = p.T
    solid = prism(x - BACK, z, -y, VALVE, 5.58, 5.88, 0.05, 0.27)
    for bx, bz in VALVE_BOLTS:
        solid = ca.smin(solid, ca.post(p, (BACK + bx, -5.3, bz), (0, -1, 0), 0.33, 0.6, 0.05), 0.12)
    return ca.smin(solid, ca.rod(p, (BACK + 2.1, -5.85, -4.65), (BACK + 3.25, -5.85, -4.6), 0.42), 0.15)


def low_field(p):
    """The low and forward servos' cover, at the car's right."""
    x, y, z = p.T
    u = x - BACK
    solid = prism(u, z, y, LOW_RING, 3.7, 4.65, 0.12, 0.42)
    for (bx, bz), r in LOW:
        solid = ca.smin(solid, ca.post(p, (BACK + bx, 4.0, bz), (0, 1, 0), r, 1.4, 0.32, 0.06), 0.25)
        solid = ca.smin(solid, ca.post(p, (BACK + bx, 4.0, bz), (0, 1, 0), 0.42, 1.55, 0.06), 0.15)
    for bx, bz in LOW_BOLTS:
        solid = ca.smin(solid, ca.post(p, (BACK + bx, 4.0, bz), (0, 1, 0), 0.38, 0.95, 0.08), 0.2)
    # Ribs: a tent between the drums, one down from each.
    peak = np.array([BACK + 5.75, 4.7, -2.45])
    for end, low in ((4.75, 0.24), (6.65, 0.24)):
        solid = ca.smin(solid, ca.rod(p, peak, (BACK + end, 5.25, -3.5), low), 0.2)
    for (bx, bz), foot in zip([c for c, _ in LOW], ((5.1, -5.6), (6.3, -5.65))):
        solid = ca.smin(solid, ca.rod(p, (BACK + bx, 5.3, bz), (BACK + foot[0], 4.75, foot[1]), 0.24, 0.34), 0.2)
    return solid


def pan_field(p):
    x, y, z = p.T
    x0, x1, half, low0, low1 = PAN
    u = x - BACK
    bottom = low0 + (low1 - low0) * (u - x0) / (x1 - x0)
    side = np.maximum(z + 7.5, 0) * 0.05
    q0 = np.abs(u - (x0 + x1) / 2) - (x1 - x0) / 2 - side
    q1 = np.abs(y) - half - side
    r = 0.62
    wall = np.hypot(np.maximum(q0 + r, 0), np.maximum(q1 + r, 0)) + np.minimum(np.maximum(q0, q1) + r, 0) - r
    tub = ca.smax(ca.smax(wall, bottom - z, 0.5), z - RAIL + 0.03, 0.01)
    lip = ca.box(p, (BACK + 0.1, -4.25, RAIL - 0.13), (TAIL - 0.02, 4.25, RAIL - 0.01), 0.06)
    return ca.smin(tub, lip, 0.16)


def extension_field(p):
    x, y, z = p.T
    u = x - TAIL
    solid = prism(y, z, u, FRONT_PART, 0.0, 1.5, 0.12)
    solid = ca.smin(solid, prism(y, z, u, GOVERNOR, 0.2, TAIL_END - TAIL - 0.12, 0.3, 0.1), 0.35)
    solid = ca.smin(solid, ca.post(p, (TAIL + 0.3, 0, 0), (1, 0, 0), 1.8, TAIL_END - TAIL - 0.3, 0.12, 0.03), 0.3)
    # Where the speedometer's housing and the rear pump bolt on.
    solid = ca.smin(solid, ca.box(p, (TAIL + 0.15, -3.95, -3.0), (TAIL + 3.1, -2.8, -0.2), 0.15), 0.2)
    solid = ca.smin(solid, ca.box(p, (TAIL + 0.1, 1.2, -3.4), (TAIL + 2.6, 2.75, -0.6), 0.2), 0.3)
    solid = ca.smin(solid, ca.post(p, (TAIL + 2.55, -2.95, 0.0), (0, 0, 1), 0.3, 0.72, 0.05), 0.15)
    solid = ca.smin(solid, ca.post(p, (TAIL + 2.35, -1.5, -3.5), (0, 0, -1), 0.75, 0.68, 0.05), 0.15)
    solid = ca.smin(solid, ca.post(p, (TAIL, *CORNER_BOLT), (1, 0, 0), 0.45, 0.5, 0.06), 0.25)
    for by, bz in ((-2.75, -3.35), (0.45, -3.4)):
        solid = ca.smin(solid, ca.post(p, (TAIL_END - 1.0, by, bz), (1, 0, 0), 0.42, 0.95, 0.06), 0.2)
    solid = ca.smax(solid, -ca.post(p, (TAIL_END - 0.25, 0, 0), (1, 0, 0), 1.36, 1.0, 0.03), 0.03)
    return np.maximum(solid, -u)


def speedometer_field(p):
    x, y, z = p.T
    solid = ca.smin(ca.box(p, (TAIL + 0.15, -4.7, -2.65), (TAIL + 1.95, -3.8, -0.3), 0.18), prism(x, z, -y, SPEED_BOLTS + [(TAIL + 1.2, -0.8)], 3.8, 4.55, 0.06, 0.42), 0.2)
    return ca.smin(solid, ca.rod(p, (TAIL + 0.6, -4.5, -0.8), (TAIL + 1.5, -4.5, -0.8), 0.5), 0.12)


def speedometer_cover_field(p):
    x, y, z = p.T
    ends = np.array(SPEED_BOLTS)
    mid = ends.mean(axis=0) + [-0.1, 0.0]
    ring = [ends[0], mid + [-0.25, 0.5], ends[1], mid + [0.3, -0.5]]
    return prism(x, z, -y, [tuple(q) for q in ring], 4.72, 4.92, 0.04, 0.36)


def pump_field(p):
    x, y, z = p.T
    solid = prism(x, z, y, PUMP_BOLTS, 2.6, 4.2, 0.08, 0.34)
    solid = ca.smin(solid, ca.post(p, (TAIL + 2.3, SWITCH[0], SWITCH[1]), (1, 0, 0), 0.55, 1.05, 0.08), 0.25)
    return solid


def pump_cover_field(p):
    x, y, z = p.T
    return prism(x, z, y, PUMP_BOLTS, 4.24, 4.62, 0.06, 0.36)


def yoke_field(p):
    hub = ca.post(p, (TAIL_END - 0.3, 0, 0), (1, 0, 0), 1.0, 0.85, 0.05)
    dish = ca.post(p, (TAIL_END + 0.25, 0, 0), (1, 0, 0), 1.3, 0.42, 0.1)
    arms = ca.box(p, (TAIL_END + 0.3, -2.05, -0.95), (JOINT, 2.05, 0.95), 0.12)
    arms = ca.smax(arms, -ca.box(p, (TAIL_END + 0.68, -1.28, -3), (JOINT + 1, 1.28, 3), 0.25), 0.1)
    solid = ca.smin(ca.smin(hub, dish, 0.15), arms, 0.2)
    solid = ca.smax(solid, -ca.post(p, (JOINT, -3, 0), (0, 1, 0), 0.53, 6, 0.01), 0.03)
    return ca.smax(solid, -ca.post(p, (TAIL_END + 0.6, 0, 0), (1, 0, 0), 0.78, 1, 0.02), 0.03)


def selector_field(p):
    """The selector's lever, flat, an eye at its end."""
    a, b = np.array([BACK + 7.8, 0, -4.5]), np.array([BACK + 8.25, 0, -3.35])
    q = p * [1, 0, 1]
    bar = ca.smin(ca.rod(q, a, b, 0.42, 0.3), np.linalg.norm(q - a, axis=1) - 0.52, 0.1)
    bar = np.maximum(bar, -(np.linalg.norm(q - b, axis=1) - 0.13))
    return ca.smax(bar, np.abs(p[:, 1] + 4.62) - 0.11, 0.04)


def throttle_field(p):
    a, b = np.array([TAIL + 2.55, -2.95, 0]), np.array([TAIL + 3.9, -3.45, 0])
    q = p * [1, 1, 0]
    bar = ca.smin(ca.rod(q, a, b, 0.24, 0.2), np.linalg.norm(q - a, axis=1) - 0.3, 0.1)
    for t in (0.78, 1.0):
        bar = np.maximum(bar, -(np.linalg.norm(q - a - t * (b - a), axis=1) - 0.075))
    return ca.smax(bar, np.abs(p[:, 2] - 0.95) - 0.07, 0.03)


# The mounts, in the frame's own level (back, out to the side, up from the member's dropped middle):
# the pedestal's top, and how high the member's raised end is under it.
CAGE_TOP = 3.55
CAGE = (6.0, 8.9)


def side(p):
    q = mount_frame(p)
    return np.column_stack([q[:, 0], np.abs(q[:, 1]), q[:, 2]])


def ends(y):
    return np.interp(y, [5.3, 7.2, 9.4, 11.4], [0.0, 0.9, 1.6, 2.6]) + 0.02


def cage_field(p):
    q = side(p)
    y0, y1 = CAGE
    hat = ca.box(q, (-1.3, y0, -1), (1.3, y1, CAGE_TOP), 0.3)
    hat = ca.smax(hat, -ca.box(q, (-2, y0 + 0.14, -2), (2, y1 - 0.14, CAGE_TOP - 0.14), 0.2), 0.03)
    low = ends(q[:, 1])
    feet = np.maximum(np.maximum(np.abs(q[:, 0]) - 1.3, np.abs(q[:, 1] - 8.0) - 2.0), np.abs(q[:, 2] - low - 0.07) - 0.07)
    feet = np.maximum(feet, 8.8 - q[:, 1])
    return np.maximum(ca.smin(hat, feet, 0.12), low - q[:, 2])


def seat_frame(p):
    v = np.column_stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]]) - SEAT
    return np.column_stack([v[:, 0], v @ np.cross(SEAT_WAY, [1.0, 0, 0]), v @ SEAT_WAY])


def bracket_field(p):
    """The steel the rubber is molded to, screwed to the housing's flat."""
    return ca.box(seat_frame(p), (-1.15, -1.1, 0.01), (1.15, 1.1, 0.2), 0.06)


def rubber_field(p):
    q, v = side(p), seat_frame(p)
    block = ca.box(q, (-1.1, CAGE[0] + 0.2, CAGE_TOP + 0.02), (1.1, CAGE[1] - 0.25, CAGE_TOP + 1.6), 0.25)
    arm = ca.box(v, (-1.0, -0.75, 0.15), (1.0, 1.0, 1.5), 0.25)
    return np.maximum(ca.smin(block, arm, 0.6), 0.15 - v[:, 2])


def meshes():
    jobs = {
        "converter_housing": lambda: ca.skin(housing_field, (FRONT - 0.2, -9.9, SPLIT - 0.3), (BACK + 0.2, 8.4, 8.4), 0.09, 11000),
        "converter_cover": lambda: ca.skin(cover_field, (FRONT - 0.1, -7.2, -8.1), (BACK - 0.6, 7.2, SPLIT + 0.2), 0.07, 2600),
        "auto_case": lambda: ca.skin(case_field, (BACK - 0.2, -5.6, RAIL - 0.3), (TAIL + 0.2, 4.9, 5.1), STEP, 9000),
        "auto_reverse_servo": lambda: ca.skin(reverse_field, (BACK - 0.1, -6.2, -6.4), (BACK + 5.1, -3.5, -0.6), 0.07, 3000),
        "auto_valve_cover": lambda: ca.skin(valve_field, (BACK + 1.2, -6.5, -6.3), (BACK + 4.1, -5.2, -3.2), 0.06, 900),
        "auto_low_servo": lambda: ca.skin(low_field, (BACK + 1.4, 3.5, -6.5), (BACK + 10.1, 5.9, -1.6), 0.075, 4200),
        "auto_pan": lambda: ca.skin(pan_field, (BACK - 0.1, -4.5, -7.8), (TAIL + 0.2, 4.5, RAIL + 0.2), STEP, 1500),
        "auto_extension": lambda: ca.skin(extension_field, (TAIL - 0.2, -4.2, -4.8), (TAIL_END + 0.2, 3.8, 3.8), STEP * 0.9, 5000),
        "auto_speedometer": lambda: ca.skin(speedometer_field, (TAIL - 0.2, -5.3, -3.1), (TAIL + 3.3, -3.7, 0.0), 0.06, 900),
        "auto_speedometer_cover": lambda: ca.skin(speedometer_cover_field, (TAIL + 0.1, -5.1, -3.0), (TAIL + 3.2, -4.5, -0.9), 0.05, 260),
        "auto_rear_pump": lambda: ca.skin(pump_field, (TAIL - 0.3, 2.4, -4.1), (TAIL + 3.5, 4.4, -0.3), 0.07, 1100),
        "auto_rear_pump_cover": lambda: ca.skin(pump_cover_field, (TAIL - 0.3, 4.1, -4.1), (TAIL + 3.5, 4.8, -0.3), 0.06, 400),
        "output_yoke": lambda: ca.skin(yoke_field, (TAIL_END - 0.5, -2.3, -1.6), (JOINT + 0.2, 2.3, 1.6), 0.06, 1800),
        "selector_lever": lambda: ca.skin(selector_field, (BACK + 7.1, -4.9, -5.3), (BACK + 8.8, -4.35, -2.8), 0.05, 260),
        "throttle_lever": lambda: ca.skin(throttle_field, (TAIL + 2.0, -3.8, 0.75), (TAIL + 4.3, -2.5, 1.15), 0.035, 260),
    }
    low, high = (SEAT[0] - 2.4, 4.6, -11.0), (SEAT[0] + 2.4, 10.4, -2.2)
    for name, field, count in (("mount_cage", cage_field, 1100), ("mount_bracket", bracket_field, 120), ("mount_rubber", rubber_field, 500)):
        for s, hand in ((1, "right"), (-1, "left")):
            lo = low if s > 0 else (low[0], -high[1], low[2])
            hi = high if s > 0 else (high[0], -low[1], high[2])
            jobs[f"{name}_{hand}"] = lambda field=field, lo=lo, hi=hi, count=count: ca.skin(field, lo, hi, 0.06, count)
    with ThreadPoolExecutor(3) as pool:
        return dict(zip(jobs, pool.map(lambda f: f(), jobs.values())))


def heads(d, name, places, base, way, flats, thick, first=10):
    """Hex heads standing on places (x, y, z), all facing one way."""
    way = np.asarray(way, float)
    across = [1.0, 0, 0] if abs(way[0]) < 0.9 else [0, 1.0, 0]
    sk, to2d = d.plane(base, across, way, f"{name} {first}")
    for p in places:
        d.hexagon(to2d(p), flats)
    d.finish()
    d.extrude(sk, f"{name} ({first})", thick)


def sides(d, name, places, out, flats, thick, hand, first=10):
    """Hex heads on a side of the case: places are (x, z), out how far from the crank they stand."""
    heads(d, name, [(x, hand * out, z) for x, z in places], (places[0][0], hand * out, places[0][1]), (0, hand, 0), flats, thick, first)


def design():
    d = SBC()
    at = lambda places: [(BACK + x, z) for x, z in places]
    # The front plate's cover, below the engine.
    low = [(y * 0.955, z * 0.955) for y, z in EDGE[:60] if z < RAIL_Z - 0.45]
    ring = [(low[0][0] + 0.02, RAIL_Z - 0.2)] + low[::2] + [(0.0, RIM[-1][1] * 0.955)]
    sk = d.sketch("YZ", "Front plate", offset=FRONT - 0.07)
    d.poly(ring + [(-y, z) for y, z in ring[::-1] if y])
    d.finish()
    d.extrude(sk, "front_plate", 0.08)
    bolts(d, "front_plate_bolts", [(6.5, -3.9), (-6.5, -3.9)], FRONT - 0.05, 0.5, 0.22, -1)
    bolts(d, "converter_housing_bolts", [(s * y, z) for y, z in RIM_BOLTS for s in (1, -1) if s > 0 or z > 7], FRONT + FLANGE + 0.1, 0.56, 0.28)
    # The two the game's transmission screen turns (scripts/gearbox_model.gd).
    bolts(d, "converter_housing_turned_bolts", [(-y, z) for y, z in RIM_BOLTS[1:3]], FRONT + FLANGE + 0.1, 0.56, 0.28)
    for k, (x, y) in enumerate((FRONT + u, s * v) for u, v in ((1.3, 5.15), (4.1, 4.9)) for s in (1, -1)):
        heads(d, "converter_cover_bolts", [(x, y, SPLIT - 0.12)], (x, y, SPLIT - 0.12), (0, 0, -1), 0.44, 0.17, 10 + k)

    # The converter, its gear at the front, its blower round it, and the front pump behind.
    d.revolve("converter", (FRONT, 0, 0), (1, 0, 0), (0, 0, 1), [(1.62, 0.0), (1.62, 5.6), (1.8, 5.95), (4.4, 5.95), (4.5, 6.2), (4.7, 6.2), (4.85, 5.75), (5.8, 5.1), (6.35, 4.2), (6.5, 3.2), (6.3, 2.0), (6.3, 1.3), (7.0, 1.3), (7.0, 0.0)])
    d.revolve("converter_gear", (FRONT, 0, 0), (1, 0, 0), (0, 0, 1), [(1.65, 5.85), (1.65, 6.55), (2.05, 6.55), (2.05, 5.85)])
    d.cylinder("front_pump", (BACK - 0.7, 0, 0), (1, 0, 0), 7.2, 0.68)
    # The screens: wires across each slot.
    sx, sz, half, tall = SLOT
    n = 0
    for s in (1, -1):
        for k in range(4):
            x = sx + (k - 1.5) * 0.27
            d.box(f"air_screen ({10 + n})", (x - 0.03, min(s * 4.78, s * 4.84), sz - tall - 0.1), (x + 0.03, max(s * 4.78, s * 4.84), sz + tall + 0.1))
            n += 1
        for k in range(13):
            z = sz + (k - 6) * 0.3
            d.box(f"air_screen ({10 + n})", (sx - half - 0.1, min(s * 4.72, s * 4.78), z - 0.03), (sx + half + 0.1, max(s * 4.72, s * 4.78), z + 0.03))
            n += 1

    # The case's bolts to the housing, and the covers'.
    bolts(d, "auto_case_bolts", [(s * TOP_BOLTS[0], TOP_BOLTS[1]) for s in (1, -1)], BACK + 0.45, 0.66, 0.32)
    sides(d, "auto_servo_bolts", at(REVERSE_BOLTS), 5.29, 0.5, 0.25, -1, 10)
    sides(d, "auto_servo_bolts", at(VALVE_BOLTS), 5.89, 0.44, 0.2, -1, 20)
    sides(d, "auto_servo_bolts", at(LOW_BOLTS), 4.94, 0.5, 0.25, 1, 30)
    sides(d, "auto_servo_plugs", at([c for c, _ in LOW]), 5.54, 0.56, 0.2, 1, 10)
    heads(d, "auto_servo_plugs", [(BACK + 1.0, -4.95, -5.95)], (BACK + 1.0, -4.95, -5.88), (0, 0, -1), 0.5, 0.25, 20)
    for k, (bx, bz) in enumerate(at(ADJUST)):
        out = (5.14, 4.29)[k]
        sides(d, "auto_adjusters", [(bx, bz)], out, 0.75, 0.3, -1, 10 + k)
        d.cylinder(f"auto_adjusters ({20 + k})", (bx, -out, bz), (0, -1, 0), 0.44, 0.58)
        d.box(f"auto_adjusters ({30 + k})", (bx - 0.14, -out - 0.8, bz - 0.14), (bx + 0.14, -out - 0.5, bz + 0.14))
    sides(d, "auto_adjusters", [(BACK + 1.45, -3.9)], 4.24, 0.75, 0.3, 1, 12)
    d.cylinder("auto_adjusters (22)", (BACK + 1.45, 4.24, -3.9), (0, 1, 0), 0.44, 0.58)
    d.box("auto_adjusters (32)", (BACK + 1.31, 4.74, -4.04), (BACK + 1.59, 5.04, -3.76))
    d.cylinder("selector_shaft", (BACK + 7.8, -4.3, -4.5), (0, -1, 0), 0.5, 0.55)

    # The pan's bolts, and its plug, low on the left at the front.
    for k, (x, y) in enumerate(PAN_BOLTS):
        heads(d, "auto_pan_bolts", [(BACK + x, y, RAIL - 0.13)], (BACK + x, y, RAIL - 0.13), (0, 0, -1), 0.44, 0.2, 10 + k)
    x0, half, low = PAN[0], PAN[2], PAN[3]
    d.cylinder("auto_drain_plug (10)", (BACK + x0 + 0.8, -half + 0.1, low + 0.82), (0, -1, 0), 1.24, 0.17)
    sides(d, "auto_drain_plug", [(BACK + x0 + 0.8, low + 0.82)], half + 0.07, 1.0, 0.24, -1, 20)

    # The filler's cap with the bar it is turned by, and the maker's plate.
    fx, fy = BACK + FILLER[0], FILLER[1]
    d.cylinder("filler_cap (10)", (fx, fy, 2.39), (0, 0, 1), 1.36, 0.14)
    d.cylinder("filler_cap (11)", (fx, fy, 2.51), (0, 0, 1), 1.05, 0.08)
    d.box("filler_cap (12)", (fx - 0.5, fy - 0.07, 2.55), (fx + 0.5, fy + 0.07, 2.77))
    px, pz = BACK + PLATE[0], PLATE[1]
    for name, a, b, out, thick in (("makers_plate_rim", 1.87, 0.66, 4.0, 0.045), ("makers_plate", 1.74, 0.55, 4.03, 0.03)):
        sk, to2d = d.plane((px, -out, pz), (1, 0, 0), (0, -1, 0), name)
        d.poly([to2d((px + a * np.cos(t), -out, pz + b * np.sin(t))) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)])
        d.finish()
        d.extrude(sk, name, thick)
    for k, (u0, u1, v0, v1) in enumerate(((-0.55, 0.95, -0.3, -0.16), (-1.3, -0.42, 0.06, 0.13), (0.42, 1.3, 0.06, 0.13), (-1.2, -0.42, 0.2, 0.25), (0.42, 1.2, 0.2, 0.25), (-0.5, 0.6, -0.1, -0.04), (-0.95, 0.95, -0.44, -0.4))):
        d.box(f"makers_plate_marks ({10 + k})", (px + u0, -4.072, pz + v0), (px + u1, -4.05, pz + v1))
    for k, s in enumerate((1, -1)):
        d.cylinder(f"makers_plate_marks ({20 + k})", (px + s * 1.6, -4.04, pz), (0, -1, 0), 0.16, 0.06)

    # Behind.
    bolts(d, "auto_extension_bolts", SHOULDER_BOLTS, TAIL + 1.49, 0.56, 0.3)
    bolts(d, "auto_extension_corner_bolt", [CORNER_BOLT], TAIL + 0.49, 0.56, 0.3)
    bolts(d, "auto_extension_low_bolts", [(-2.75, -3.35), (0.45, -3.4)], TAIL_END - 0.06, 0.5, 0.26)
    heads(d, "auto_extension_plug", [(TAIL + 2.35, -1.5, -4.17)], (TAIL + 2.35, -1.5, -4.17), (0, 0, -1), 1.0, 0.25)
    sides(d, "auto_speedometer_bolts", SPEED_BOLTS, 4.91, 0.5, 0.24, -1)
    d.cylinder("auto_speedometer_cork", (TAIL + 0.14, -4.5, -0.8), (-1, 0, 0), 0.6, 0.42)
    sides(d, "auto_rear_pump_bolts", PUMP_BOLTS, 4.61, 0.5, 0.25, 1)
    wy, wz = SWITCH
    d.cylinder("creep_switch (10)", (TAIL + 3.3, wy, wz), (1, 0, 0), 0.8, 0.3)
    d.cylinder("creep_switch (11)", (TAIL + 3.55, wy, wz), (1, 0, 0), 2.0, 0.75)
    d.cylinder("creep_switch_face", (TAIL + 4.3, wy, wz), (1, 0, 0), 1.75, 0.05)
    for k, s in enumerate((1, -1)):
        d.cylinder(f"creep_switch_posts ({10 + k})", (TAIL + 4.34, wy + s * 0.42, wz - 0.3), (1, 0, 0), 0.24, 0.36)
    d.cylinder("throttle_shaft", (TAIL + 2.55, -2.95, 0.7), (0, 0, 1), 0.3, 0.45)
    d.cylinder("rear_seal", (TAIL_END - 0.24, 0, 0), (1, 0, 0), 2.7, 0.2)
    bolts(d, "output_nut", [(0, 0)], TAIL_END + 0.58, 1.1, 0.45)
    d.cylinder("output_shaft_end", (TAIL_END + 0.6, 0, 0), (1, 0, 0), 0.74, 0.62)

    # The mounts' screws up into the housing, their nuts under the pedestals' tops, and the pedestals'.
    up = np.array([-np.sin(LEAN), 0, np.cos(LEAN)])
    foot = np.array([manual.PAD[0], 0, manual.PAD[1]]) - manual.DROP * up
    for k, s in enumerate((1, -1)):
        hand = np.array([1, s, 1])
        along = np.cross(SEAT_WAY, [1.0, 0, 0])
        for j, t in enumerate((0.85, -0.85)):
            p = (SEAT + [t, 0, 0] + 0.95 * along * np.sign(along[2]) + 0.19 * SEAT_WAY) * hand
            heads(d, "mount_screws", [p], p, SEAT_WAY * hand, 0.56, 0.26, 10 + 2 * k + j)
        d.cylinder(f"mount_nuts ({10 + k})", foot + [0, s * 7.3, 0] + (CAGE_TOP - 0.42) * up, up, 0.68, 0.3)
        d.cylinder(f"mount_feet_bolts ({10 + k})", foot + [0, s * 9.4, 0] + 1.74 * up, up, 0.6, 0.26)
    return d


REDUCE = [("converter_gear", "n300"), ("converter", "n700"), ("front_pump", "n60"), ("front_plate_bolts", 0), ("front_plate", "n200"), ("output_nut", 0)]
BOLT = mat("auto_bolts", (0.24, 0.235, 0.22), 0.8, 0.45)
ALUMINUM = mat("auto_aluminum", (0.42, 0.42, 0.41), 0.75, 0.5)
FINISHES = [
    ("converter_housing_bolts", STEEL), ("converter_housing_turned", STEEL), ("converter_housing", OLIVE), ("converter_cover_bolts", STEEL), ("converter_cover", BLACK),
    ("converter", mat("converter_steel", (0.11, 0.108, 0.1), 0.6, 0.6)), ("front_plate_bolts", STEEL), ("front_plate", BLACK), ("air_screen", STEEL),
    ("mount_rubber", RUBBER), ("mount_cage", BLACK), ("mount_bracket", BLACK), ("mount", STEEL),
    ("makers_plate_rim", mat("plate_metal", (0.6, 0.6, 0.58), 0.8, 0.35)), ("makers_plate_marks", mat("plate_metal", (0.6, 0.6, 0.58), 0.8, 0.35)), ("makers_plate", mat("plate_black", (0.012, 0.012, 0.012), 0.1, 0.4)),
    ("auto_case_bolts", BOLT), ("auto_servo_bolts", BOLT), ("auto_servo_plugs", BOLT), ("auto_adjusters", BOLT), ("auto_valve_cover", ALUMINUM),
    ("auto_pan_bolts", BOLT), ("auto_pan", BLACK), ("auto_drain_plug", BOLT), ("filler_cap", STEEL), ("selector", BOLT), ("throttle", BOLT),
    ("auto_extension_bolts", BOLT), ("auto_extension_low_bolts", BOLT), ("auto_extension_corner", BOLT), ("auto_extension_plug", BOLT), ("auto_speedometer_bolts", BOLT),
    ("auto_speedometer_cork", mat("cork", (0.35, 0.22, 0.11), 0.0, 0.9)), ("auto_speedometer", ALUMINUM), ("auto_rear_pump_bolts", BOLT),
    ("creep_switch_face", BLACK), ("creep_switch", STEEL), ("rear_seal", BLACK), ("output_nut", STEEL), ("output_shaft", MACHINED),
    ("output_yoke", mat("forged", (0.14, 0.135, 0.13), 0.7, 0.5)),
]


if __name__ == "__main__":
    manual.make(__doc__, STEM, design, meshes, REDUCE, FINISHES)
