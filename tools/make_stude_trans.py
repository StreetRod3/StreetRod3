#!/usr/bin/env python3
"""Build the 1953 Commander's three-speed gearbox with its clutch housing, in SolidCraft, and export
it as a game GLB:

    python3 tools/make_stude_trans.py

It bolts to the back of the engines of make_stude.py and is drawn in their frame, in inches from the
crank at the block's middle: x back, y to the right, z up.

The shapes are the parts catalog's (reference/parts/studebaker-transmission/; notes.md there has the
measuring): plate 01-5 the clutch housing, 07-1 the gearbox, 02-2 the clutch release, and page 145
the case from above, to scale. It has:

  clutch_housing    cast, open at the front, with the starter's pocket at the left, a slot on top, and
                    the release shaft across it: a plug over its right end, its lever on the left one
  housing_cover     the plate over the front of the housing, below the engine
  release           the shaft and its fork, and the bearing on the front bearing's sleeve
  gearbox           the case, the stamped cover with its six screws, the two shift shafts at the left
                    with a lever each (the gearshift is on the steering column), the plugs
  rear              the flange with the rear bearing and seal, the speedometer's take-off at the right
  output_yoke       the yoke the driveshaft's joint bolts to
  mount             the rubber under the back of the housing, in its cage, which stands level on the
                    Starliner's frame member (starliner_under.py) though the engine leans

Writes resources/engines/transmission-studebaker-3speed.sc and
assets/parts/transmission-studebaker-3speed.glb. Needs SolidCraft's command line and Blender.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.interpolate import CubicSpline

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import castings as ca  # noqa: E402
import engine_meshes as em  # noqa: E402
import make_fe  # noqa: E402
from make_flathead import BLACK, MACHINED, RUBBER, STEEL, crease_normals, read_tris  # noqa: E402
from make_sbc import SBC  # noqa: E402
from make_stude import BLOCK_BACK, OLIVE, RAIL_Z, STARTER  # noqa: E402
from make_vw import mat  # noqa: E402
from make_wheels import ROOT, SolidCraft, cmd, write_glb  # noqa: E402

STEM = "transmission-studebaker-3speed"
STEP = 0.085
IRON = mat("gearbox_iron", (0.075, 0.073, 0.07), 0.55, 0.55)

# The clutch housing: its front on the block, its back where the case bolts on.
FRONT, BACK = BLOCK_BACK + 0.02, BLOCK_BACK + 6.72
FLANGE = 0.5
# The flange, right half, top to bottom (y, z), and its bolts'. Above the pan's rail it is the block's.
RIM = [(0.0, 7.7), (2.4, 7.72), (5.2, 6.4), (7.1, 3.7), (7.55, 0.9), (7.5, -1.6), (7.3, -3.7), (6.1, -5.8), (4.1, -7.4), (1.9, -8.2), (0.0, -8.25)]
RIM_BOLTS = [(1.8, 7.25), (4.6, 6.0), (6.55, 3.2), (6.7, -0.6)]
COVER_BOLTS = [(6.75, -3.7), (3.9, -7.0)]
FACE = (3.75, 2.6, -3.2)       # the back: half wide, top, bottom
WALL = 0.28
SLOT = (FRONT + 5.0, 1.0)       # the slot on top: x, y
SHAFT_X, SHAFT_Z = FRONT + 5.2, -2.4

# The case. Its four screws to the housing; its section, right side, and how much further out the left is.
CASE = 7.9
EAR_BOLTS = [(3.25, 1.9), (3.25, -2.5)]
LEDGE = [(2.62, 3.1), (2.62, 2.72), (2.42, 2.6), (2.42, 1.85)]
SWELL = [(2.42, 1.85), (2.9, 1.66), (3.26, 1.12), (3.34, 0.3), (3.15, -0.8), (2.78, -2.0), (2.5, -3.1), (2.05, -4.1), (1.2, -4.8), (0.0, -5.0)]
LEFT = 0.12
TOP = 3.1
LID = (0.15, 7.75, 2.6)         # the cover, off the case's front: from, to; half wide
LID_BOLTS = [(x, s * 1.8) for x in (0.72, 3.95, 7.18) for s in (1, -1)]
SHIFT_X, SHIFT_Z = (2.44, 6.05), -1.65      # the shift shafts
BOSS_Y = -4.72

# The flange behind the case, its screws (y, z), the bearing's housing, the yoke.
TAIL = BACK + CASE
TAIL_BOLTS = [(1.95, 1.15), (-1.95, 1.15), (1.8, -2.7), (-1.8, -2.7)]
TAIL_END = TAIL + 2.15
YOKE = TAIL_END + 0.1
JOINT = YOKE + 2.35             # the joint's middle

# The mount: where its middle is under the housing's pad, how far down the frame is from there, and
# how far the engine leans back in the car.
PAD = (BACK - 1.37, FACE[2] - 0.75)
DROP, LEAN = 3.62, np.radians(8.846)
MOUNT_BOLTS = 2.3



def both(half):
    return half + [(-y, z) for y, z in half[::-1] if y]


def curved(points, n=60):
    """A smooth line through the points."""
    points = np.asarray(points, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    return [tuple(q) for q in CubicSpline(s, points)(np.linspace(0, s[-1], n))]


def polar(ring, n=720):
    """An outline about the crank as its radius at n even angles."""
    a = np.linspace(-np.pi, np.pi, n, endpoint=False)
    u, v = np.cos(a), np.sin(a)
    lo, hi = np.zeros(n), np.full(n, 30.0)
    for _ in range(26):
        m = (lo + hi) / 2
        inside = ca.outline(u * m, v * m, ring) < 0
        lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
    return a, lo


def smoothed(r, k):
    n = len(r)
    w = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / k) ** 2)
    return np.convolve(np.concatenate([r, r, r]), w / w.sum(), "same")[n:2 * n]


# The starter stands further out than the flange's right side does, so the left is a little fuller.
EDGE = [(y - 0.5 * np.exp(-((z - 0.4) / 2.6) ** 2) if y < 0 else y, z) for y, z in curved(both(RIM) + [RIM[0]], 120)][:-1]
_a, _front = polar(EDGE)
_front = smoothed(_front - 0.62, 10)
_back = smoothed(polar([(FACE[0], FACE[1]), (FACE[0], FACE[2]), (-FACE[0], FACE[2]), (-FACE[0], FACE[1])])[1], 7)


def funnel(p, shrink=0.0):
    """The housing's wall: the flange's outline drawn in to the back's, full at the shoulder for the clutch."""
    a, r = np.arctan2(p[:, 2], p[:, 1]), np.hypot(p[:, 1], p[:, 2])
    s = np.clip((p[:, 0] - FRONT) / (BACK - FRONT), 0, 1)
    f, b = np.interp(a, _a, _front, period=2 * np.pi), np.interp(a, _a, _back, period=2 * np.pi)
    wall = b + (f - b) * (1 - s ** 1.55)
    return (r - wall + shrink) * 0.76


def housing_field(p):
    x, y, z = p.T
    sy, sz = STARTER
    pocket = ca.post(p, (FRONT, sy, sz), (1, 0, 0), 1.9, 3.0, 0.8)
    solid = ca.smin(funnel(p), pocket, 0.9)
    solid = ca.smax(solid, np.maximum(x - BACK, FRONT - x), 0.04)
    for side, out in ((1, 5.35), (-1, 5.35)):       # the release shaft's bosses
        solid = ca.smin(solid, ca.post(p, (SHAFT_X, side * 2.6, SHAFT_Z), (0, side, 0), 0.72, out - 2.6, 0.08), 0.35)
    ring = np.maximum(ca.outline(y, z, EDGE) + 0.24, np.abs(x - FRONT - FLANGE / 2) - FLANGE / 2)
    rim = ca.smin(ring, ca.post(p, (FRONT, sy, sz), (1, 0, 0), 1.93, FLANGE, 0.06), 0.9)
    for by, bz in RIM_BOLTS + COVER_BOLTS:
        for side in (1, -1):
            if side < 0 and np.hypot(-by - sy, bz - sz) < 1.7:
                continue
            rim = ca.smin(rim, ca.post(p, (FRONT, side * by, bz), (1, 0, 0), 0.52, FLANGE + 0.12, 0.06), 0.18)
    solid = ca.smin(solid, rim, 0.3)
    # Corners for the case's screws, a plate's thickness deep.
    corners = np.min([ca.post(p, (BACK - 0.75, s * ey, ez), (1, 0, 0), 0.6, 0.75, 0.05) for ey, ez in EAR_BOLTS for s in (1, -1)], axis=0)
    solid = ca.smin(solid, corners, 0.3)
    # The pad for the rear mount under it.
    pad = ca.box(p, (BACK - 2.5, -3.1, PAD[1]), (BACK - 0.25, 3.1, FACE[2] + 0.5), 0.12)
    solid = ca.smin(solid, pad, 0.3)
    hollow = np.maximum(funnel(p, WALL), x - BACK + 0.55)
    bore = ca.post(p, (FRONT - 0.5, sy, sz), (1, 0, 0), 1.63, 3.25, 0.6)
    hollow = ca.smin(hollow, bore, 0.3)
    solid = ca.smax(solid, -hollow, 0.08)
    # Two webs inside, from the back to the right side.
    for wz in (1.5, -1.5):
        web = ca.smax(np.abs(z - wz) - 0.13, np.maximum(funnel(p, 0.1), 7.4 - y - 0.95 * (x - FRONT)), 0.05)
        solid = ca.smin(solid, web, 0.15)
    solid = ca.smax(solid, -ca.post(p, (BACK - 1.2, 0, 0), (1, 0, 0), 2.13, 2.0, 0.02), 0.04)
    flat = np.column_stack([x, y, np.zeros_like(x)])
    slot = np.maximum(ca.rod(flat, np.array([SLOT[0], SLOT[1] - 0.45, 0]), np.array([SLOT[0], SLOT[1] + 0.45, 0]), 0.3), 2.0 - z)
    solid = ca.smax(solid, -slot, 0.05)
    return np.maximum(solid, np.maximum(x - BACK, FRONT - x))       # the fillets leave both faces flat


def section(grow=0.0):
    half = LEDGE[:-1] + curved(SWELL, 24)[:-1]
    return [(y + grow, z) for y, z in half] + [(0.0, SWELL[-1][1] - grow)] + [(-y - grow - (LEFT if z < 1.6 else 0.0), z) for y, z in half[::-1]]


def case_field(p):
    x, y, z = p.T
    along = np.abs(x - BACK - CASE / 2) - CASE / 2
    solid = ca.smax(ca.outline(y, z, section()), along, 0.1)
    # The front: a plate with an ear at each corner, its sides drawn in between them.
    ears = [ca.post(p, (BACK, s * ey, ez), (1, 0, 0), 0.6, 0.6, 0.07) for ey, ez in EAR_BOLTS for s in (1, -1)]
    ring = [(2.6, TOP), (3.0, 2.3), *curved([(3.3, 1.5), (2.72, 0.7), (2.66, -1.3), (3.2, -2.3), (3.05, -3.0), (2.3, -4.2), (1.2, -4.85), (0.0, -5.02)], 24)]
    plate = ca.smax(ca.outline(y, z, both(ring)), np.abs(x - BACK - 0.27) - 0.27, 0.08)
    for ear in ears:
        plate = ca.smin(plate, ear, 0.28)
    solid = ca.smin(solid, plate, 0.2)
    # The back: a low lip, and the pad at its right shoulder that has the serial number.
    lip = ca.smax(ca.outline(y, z, section(0.08)), np.abs(x - TAIL + 0.22) - 0.22, 0.08)
    solid = ca.smin(solid, lip, 0.15)
    solid = ca.smin(solid, ca.box(p, (TAIL - 1.95, 2.3, 1.2), (TAIL - 0.05, 3.5, 1.95), 0.08), 0.12)
    # A rib round its waist, as the drawing has.
    rib = np.maximum(np.abs(z - 0.95) - 0.1, np.abs(np.abs(y) - 3.28) - 0.16)
    solid = ca.smin(solid, np.maximum(rib, along + 0.4), 0.12)
    for sx in SHIFT_X:
        boss = ca.post(p, (BACK + sx, -2.4, SHIFT_Z), (0, -1, 0), 0.8, -BOSS_Y - 2.4, 0.1, 0.05)
        # A square shoulder over it, for the pin that locks the shaft's bushing.
        q = ca.box(p, (BACK + sx - 0.68, BOSS_Y + 0.3, SHIFT_Z - 0.3), (BACK + sx + 0.68, -2.4, SHIFT_Z + 1.05), 0.12)
        solid = ca.smin(solid, ca.smin(boss, q, 0.15), 0.25)
    for by, bz, side in ((3.12, -1.4, 1), (2.15, -3.95, 1)):      # the filler's and the drain's
        way = np.array([0, 1.0, 0]) if bz > -2 else np.array([0, 0.62, -0.78])
        solid = ca.smin(solid, ca.post(p, (TAIL - 2.3, by - 0.3 * way[1], bz - 0.3 * way[2]), way, 0.68, 0.5, 0.06), 0.12)
    return solid


def tail_field(p):
    x, y, z = p.T
    ring = [(-1.9, 1.5), (1.9, 1.5), (2.0, 0.2), (1.95, -1.6), (2.3, -2.9), (1.7, -3.5), (-1.7, -3.5), (-2.3, -2.9), (-1.95, -1.6), (-2.0, 0.2)]
    thick = np.abs(x - TAIL - 0.22) - 0.22
    solid = ca.smax(ca.smin(ca.outline(y, z, ring), np.hypot(y, z) - 2.05, 0.3), thick, 0.08)
    for by, bz in TAIL_BOLTS:
        solid = ca.smin(solid, ca.post(p, (TAIL, by, bz), (1, 0, 0), 0.5, 0.52, 0.06), 0.2)
    drum = ca.post(p, (TAIL + 0.1, 0, 0), (1, 0, 0), 1.78, TAIL_END - TAIL - 0.1, 0.14)
    solid = ca.smin(solid, drum, 0.3)
    # The countershaft's end is under this, and the speedometer's gear in the boss at the right.
    solid = ca.smin(solid, ca.box(p, (TAIL + 0.1, -0.85, -3.15), (TAIL + 0.75, 0.85, -2.2), 0.2), 0.25)
    solid = ca.smin(solid, ca.post(p, (TAIL + 1.35, 0.8, -1.25), (0, 1, 0), 0.62, 1.55, 0.08), 0.3)
    return ca.smax(solid, -ca.post(p, (TAIL_END - 0.25, 0, 0), (1, 0, 0), 1.45, 1.0, 0.03), 0.03)


def yoke_field(p):
    x, y, z = p.T
    hub = ca.post(p, (YOKE - 0.45, 0, 0), (1, 0, 0), 0.94, 1.45, 0.06)
    dish = ca.post(p, (YOKE + 0.45, 0, 0), (1, 0, 0), 1.3, 0.5, 0.1)
    arms = ca.box(p, (YOKE + 0.5, -2.05, -0.95), (JOINT, 2.05, 0.95), 0.12)
    arms = ca.smax(arms, -ca.box(p, (YOKE + 0.95, -1.28, -3), (JOINT + 1, 1.28, 3), 0.3), 0.1)
    solid = ca.smin(ca.smin(hub, dish, 0.15), arms, 0.2)
    solid = ca.smax(solid, -ca.post(p, (JOINT, -3, 0), (0, 1, 0), 0.53, 6, 0.01), 0.03)      # the joint's cups
    return ca.smax(solid, -ca.post(p, (YOKE + 0.8, 0, 0), (1, 0, 0), 0.78, 1, 0.02), 0.03)


def lever_field(x0, path, hole):
    """A flat shift lever: bars end to end, an eye at each end."""
    path = [np.array([x0 + a, 0.0, SHIFT_Z + b]) for a, b in path]

    def field(p):
        q = p * [1, 0, 1]
        bar = np.min([ca.rod(q, a, b, 0.33) for a, b in zip(path, path[1:])], axis=0)
        bar = ca.smin(bar, np.linalg.norm(q - path[0], axis=1) - 0.52, 0.15)
        bar = ca.smin(bar, np.linalg.norm(q - path[-1], axis=1) - 0.45, 0.15)
        bar = np.maximum(bar, -(np.linalg.norm(q - path[-1], axis=1) - hole))
        return ca.smax(bar, np.abs(p[:, 1] - BOSS_Y + 0.27) - 0.1, 0.04)
    return field


LEVERS = [[(0, 0), (-0.25, -1.0), (0.42, -1.75), (0.25, -2.95)], [(0, 0), (0.1, -0.95), (0.8, -1.65), (0.75, -2.85)]]


def release_lever_field(p):
    q = p * [1, 0, 1]
    a, b, c = (np.array([SHAFT_X + u, 0, SHAFT_Z + v]) for u, v in ((0, 0), (-0.35, -1.5), (0.1, -3.2)))
    bar = ca.smin(np.minimum(ca.rod(q, a, b, 0.42, 0.36), ca.rod(q, b, c, 0.36, 0.34)), np.linalg.norm(q - a, axis=1) - 0.66, 0.15)
    bar = np.maximum(bar, -(np.linalg.norm(q - c, axis=1) - 0.17))
    flat = ca.smax(bar, np.abs(p[:, 1] + 5.78) - 0.12, 0.04)
    return ca.smin(flat, ca.post(p, (SHAFT_X, -5.42, SHAFT_Z), (0, -1, 0), 0.66, 0.9, 0.06), 0.08)


def fork_field(p):
    solid = None
    for s in (1, -1):
        arm = ca.rod(p, (SHAFT_X, s * 1.3, SHAFT_Z), (SHAFT_X - 0.55, s * 1.3, -0.1), 0.34, 0.24)
        arm = ca.smax(arm, np.abs(p[:, 1] - s * 1.3) - 0.11, 0.04)
        solid = arm if solid is None else np.minimum(solid, arm)
    return solid


def mount_frame(p):
    """Points as the mount has them: to the back, across, and up from the frame."""
    up = np.array([-np.sin(LEAN), 0, np.cos(LEAN)])
    q = p - (np.array([PAD[0], 0, PAD[1]]) - DROP * up)
    return np.column_stack([q @ [np.cos(LEAN), 0, np.sin(LEAN)], q[:, 1], q @ up])


def cage_field(p):
    q = mount_frame(p)
    lean = np.column_stack([q[:, 0] * (1 + 0.05 * q[:, 2]), q[:, 1] * (1 + 0.035 * q[:, 2]), q[:, 2]])
    hat = ca.box(lean, (-1.5, -4.1, -1), (1.5, 4.1, 2.95), 0.35)
    hat = ca.smax(hat, -ca.box(lean, (-1.36, -3.96, -2), (1.36, 3.96, 2.81), 0.25), 0.03)
    hat = ca.smax(hat, -ca.box(q, (-3, -2.6, -1), (3, 2.6, 0.95), 0.5), 0.05)       # arched over the member
    for s in (1, -1):
        hat = ca.smax(hat, -ca.box(q, (-0.62, s * MOUNT_BOLTS - 0.62, 2), (0.62, s * MOUNT_BOLTS + 0.62, 4), 0.08), 0.03)
    feet = np.min([ca.box(q, (-1.5, min(s * 3.9, s * 5.1), 0), (1.5, max(s * 3.9, s * 5.1), 0.15), 0.06) for s in (1, -1)], axis=0)
    return np.maximum(ca.smin(hat, feet, 0.12), -q[:, 2])


def rubber_field(p):
    q = mount_frame(p)
    solid = ca.box(q, (-1.2, -3.7, 0.75), (1.2, 3.7, 2.6), 0.2)
    solid = ca.smax(solid, -np.hypot(np.abs(q[:, 0]) - 1.35, q[:, 2] - 1.65) + 0.42, 0.1)       # waisted
    for s in (1, -1):
        solid = ca.smin(solid, ca.box(q, (-0.5, s * MOUNT_BOLTS - 0.5, 2.4), (0.5, s * MOUNT_BOLTS + 0.5, 3.45), 0.1), 0.15)
    return solid


def meshes():
    jobs = {
        "clutch_housing": lambda: ca.skin(housing_field, (FRONT - 0.2, -9.9, -8.9), (BACK + 0.2, 8.4, 8.4), 0.09, 11000),
        "gearbox_case": lambda: ca.skin(case_field, (BACK - 0.2, -5.1, -5.4), (TAIL + 0.2, 4.2, 3.4), STEP, 7000),
        "rear_housing": lambda: ca.skin(tail_field, (TAIL - 0.2, -2.9, -3.9), (TAIL_END + 0.2, 2.9, 2.3), STEP * 0.8, 2600),
        "output_yoke": lambda: ca.skin(yoke_field, (YOKE - 0.6, -2.3, -1.6), (JOINT + 0.2, 2.3, 1.6), STEP * 0.7, 1800),
        "shift_lever_low": lambda: ca.skin(lever_field(BACK + SHIFT_X[1], LEVERS[1], 0.2), (BACK + 5.0, BOSS_Y - 0.5, -5.2), (BACK + 7.6, BOSS_Y, -0.9), 0.05, 500),
        "shift_lever_high": lambda: ca.skin(lever_field(BACK + SHIFT_X[0], LEVERS[0], 0.2), (BACK + 1.4, BOSS_Y - 0.5, -5.2), (BACK + 3.6, BOSS_Y, -0.9), 0.05, 500),
        "release_lever": lambda: ca.skin(release_lever_field, (SHAFT_X - 1.0, -6.5, -6.3), (SHAFT_X + 1.0, -5.2, -1.5), 0.06, 700),
        "release_fork": lambda: ca.skin(fork_field, (SHAFT_X - 1.1, -1.6, SHAFT_Z - 0.6), (SHAFT_X + 0.6, 1.6, 0.4), 0.06, 400),
    }
    foot = np.array([PAD[0] + DROP * np.sin(LEAN), 0, PAD[1] - DROP * np.cos(LEAN)])
    jobs["mount_cage"] = lambda: ca.skin(cage_field, foot - [2.4, 5.3, 0.6], foot + [1.9, 5.3, 3.5], 0.07, 2200)
    jobs["mount_rubber"] = lambda: ca.skin(rubber_field, foot - [2.4, 4.0, 0.3], foot + [1.7, 4.0, 4.0], 0.07, 900)
    with ThreadPoolExecutor(3) as pool:
        out = dict(zip(jobs, pool.map(lambda f: f(), jobs.values())))
    holes = [em.disc((SHAFT_X, 5.354, SHAFT_Z), (0, 1, 0), 0.42, 16)]
    out["clutch_housing_plug"] = em.merge(holes)
    return out


def bolts(d, name, places, x, flats, thick, way=1):
    """Hex heads on a face square to the crank."""
    sk = d.sketch("YZ", name, offset=x)
    for y, z in places:
        d.hexagon((y, z), flats)
    d.finish()
    d.extrude(sk, name, thick, "positive" if way > 0 else "negative")


def design():
    d = SBC()
    sy, sz = STARTER
    # The plate over the housing's front below the engine, its edge turned forward at the pan.
    low = [(y * 0.955, z * 0.955) for y, z in EDGE[:60] if z < RAIL_Z - 0.45]
    ring = [(low[0][0] + 0.02, RAIL_Z - 0.2)] + low[::2] + [(0.0, RIM[-1][1] * 0.955)]
    sk = d.sketch("YZ", "Cover plate", offset=FRONT - 0.07)
    d.poly(ring + [(-y, z) for y, z in ring[::-1] if y])
    d.finish()
    d.extrude(sk, "housing_cover", 0.08)
    d.box("housing_cover_lip", (FRONT - 0.5, -6.2, RAIL_Z - 0.28), (FRONT - 0.02, 6.2, RAIL_Z - 0.2))
    bolts(d, "housing_cover_bolts", [(s * y, z) for y, z in COVER_BOLTS for s in (1, -1)], FRONT - 0.05, 0.5, 0.22, -1)
    bolts(d, "clutch_housing_bolts", [(s * y, z) for y, z in RIM_BOLTS for s in (1, -1) if s > 0 or z > 7], FRONT + FLANGE + 0.1, 0.56, 0.28)
    # The two the game's transmission screen turns (scripts/gearbox_model.gd).
    bolts(d, "clutch_housing_turned_bolts", [(-y, z) for y, z in RIM_BOLTS[1:3]], FRONT + FLANGE + 0.1, 0.56, 0.28)
    # The mount's: up into the housing's pad, and its cage down to the member.
    up = np.array([-np.sin(LEAN), 0, np.cos(LEAN)])
    foot = np.array([PAD[0], 0, PAD[1]]) - DROP * up
    for k, s in enumerate((1, -1)):
        d.cylinder(f"mount_washers ({10 + k})", foot + [0, s * MOUNT_BOLTS, 0] + 3.42 * up, up, 1.15, 0.22)
        d.cylinder(f"mount_bolts ({10 + k})", foot + [0, s * MOUNT_BOLTS, 0] + 0.45 * up, up, 0.75, 0.32)
        d.cylinder(f"mount_feet_bolts ({10 + k})", foot + [0, s * 4.65, 0] + 0.14 * up, up, 0.56, 0.24)

    # The release: the shaft across, the bearing on the sleeve round the input shaft.
    d.cylinder("release_shaft", (SHAFT_X, -6.35, SHAFT_Z), (0, 1, 0), 0.8, 11.5)
    d.cylinder("gearbox_sleeve", (BACK - 4.3, 0, 0), (1, 0, 0), 1.75, 4.0)
    d.cylinder("gearbox_retainer", (BACK - 0.32, 0, 0), (1, 0, 0), 4.25, 0.36)
    bolts(d, "gearbox_retainer_bolts", [(s * 1.25, t * 1.25) for s in (1, -1) for t in (1, -1)], BACK - 0.3, 0.5, 0.22, -1)
    d.cylinder("release_collar", (SHAFT_X - 1.15, 0, 0), (1, 0, 0), 2.3, 1.0)
    d.cylinder("release_bearing", (SHAFT_X - 1.75, 0, 0), (1, 0, 0), 3.3, 0.62)

    # The input shaft: splined for the clutch, its nose in the crank.
    d.cylinder("input_shaft", (BACK - 6.0, 0, 0), (1, 0, 0), 0.97, 2.0)
    d.cylinder("input_shaft_nose", (BACK - 7.0, 0, 0), (1, 0, 0), 0.67, 1.1)
    for k in range(10):
        a = 2 * np.pi * k / 10
        u = np.array([0.0, np.cos(a), np.sin(a)])
        sk, to2d = d.plane((BACK - 5.95, 0, 0), np.cross([1.0, 0, 0], u), (1, 0, 0), f"Spline {k}")
        at = lambda r, w: to2d(np.array([BACK - 5.95, 0, 0]) + r * u + w * np.cross([1.0, 0, 0], u))
        d.poly([at(0.42, -0.085), at(0.42, 0.085), at(0.5625, 0.08), at(0.5625, -0.08)])
        d.finish()
        d.extrude(sk, f"input_shaft_splines ({10 + k})", 1.9)

    # The case's four screws and lock washers, heads behind the ears.
    bolts(d, "gearbox_bolts", [(s * y, z) for y, z in EAR_BOLTS for s in (1, -1)], BACK + 0.67, 0.66, 0.3)
    for k, (y, z) in enumerate((s * y, z) for y, z in EAR_BOLTS for s in (1, -1)):
        d.cylinder(f"gearbox_washers ({10 + k})", (BACK + 0.59, y, z), (1, 0, 0), 0.76, 0.09)

    # The cover: a gasket, the plate, its raised middle drawn in round the middle screws.
    x0, x1, half = BACK + LID[0], BACK + LID[1], LID[2]
    for name, z, thick, by in (("gearbox_cover_gasket", TOP - 0.01, 0.05, 0.02), ("gearbox_cover", TOP + 0.04, 0.1, 0.0)):
        sk = d.sketch("XY", name, offset=z)
        d.rounded((x0 - by, -half - by), (x1 + by, half + by), 0.55)
        d.finish()
        d.extrude(sk, name, thick)
    wide = [(1.1, 0.0), (1.1, 1.2), (1.45, 1.85), (2.2, 2.05), (2.95, 1.8), (3.45, 1.3), (3.95, 1.16), (4.45, 1.3), (4.95, 1.8), (5.7, 2.05), (6.45, 1.85), (6.8, 1.2), (6.8, 0.0)]
    side = curved(wide[1:-1], 40)
    for name, z, thick, by in (("gearbox_cover_raised (10)", TOP + 0.1, 0.16, 0.0), ("gearbox_cover_raised (11)", TOP + 0.25, 0.07, 0.09)):
        sk = d.sketch("XY", name, offset=z)
        mid = np.array([3.95, 0.0])
        d.poly([(BACK + x + by * np.sign(mid[0] - x), y - by) for x, y in side] + [(BACK + x + by * np.sign(mid[0] - x), by - y) for x, y in side[::-1]])
        d.finish()
        d.extrude(sk, name, thick)
    sk = d.sketch("XY", "Cover screws", offset=TOP + 0.13)
    for x, y in LID_BOLTS:
        d.hexagon((BACK + x, y), 0.5)
    d.finish()
    d.extrude(sk, "gearbox_cover_bolts", 0.22)
    d.cylinder("gearbox_cover_vent", (BACK + 1.6, 0.0, TOP + 0.3), (0, 0, 1), 0.34, 0.14)

    # The shift shafts, a nut on each, the grommets in the levers' ends, the pins over the bosses.
    for k, sx in enumerate(SHIFT_X):
        x = BACK + sx
        d.cylinder(f"shift_shafts ({10 + k})", (x, BOSS_Y + 0.1, SHIFT_Z), (0, -1, 0), 0.62, 0.34)
        d.cylinder(f"shift_shafts ({20 + k})", (x, BOSS_Y - 0.1, SHIFT_Z), (0, -1, 0), 0.38, 0.72)
        sk, to2d = d.plane((x, BOSS_Y - 0.37, SHIFT_Z), (1, 0, 0), (0, -1, 0), f"Shift nut {k}")
        d.hexagon(to2d((x, 0, SHIFT_Z)), 0.6)
        d.finish()
        d.extrude(sk, f"shift_nuts ({10 + k})", 0.28)
        d.cylinder(f"shift_pins ({10 + k})", (x, -4.0, SHIFT_Z + 1.0), (0, 0, 1), 0.26, 0.16)
        u, v = LEVERS[k][-1]
        d.cylinder(f"shift_grommets ({10 + k})", (x + u, BOSS_Y - 0.1, SHIFT_Z + v), (0, -1, 0), 0.62, 0.34)
    # The filler and drain plugs, square headed.
    d.cylinder("gearbox_plugs (10)", (TAIL - 2.3, 3.28, -1.4), (0, 1, 0), 0.86, 0.14)
    d.box("gearbox_plugs (11)", (TAIL - 2.5, 3.38, -1.6), (TAIL - 2.1, 3.68, -1.2))
    way = np.array([0, 0.62, -0.78])
    at = np.array([TAIL - 2.3, 2.15, -3.95]) + 0.15 * way
    d.cylinder("gearbox_plugs (12)", at, way, 0.86, 0.16)
    d.cylinder("gearbox_plugs (13)", at, way, 0.5, 0.42)

    bolts(d, "rear_housing_bolts", TAIL_BOLTS, TAIL + 0.5, 0.56, 0.3)
    d.cylinder("rear_seal", (TAIL_END - 0.24, 0, 0), (1, 0, 0), 2.88, 0.2)
    d.cylinder("speedometer_nut", (TAIL + 1.35, 2.3, -1.25), (0, 1, 0), 0.9, 0.4)
    d.cylinder("speedometer_cable_end", (TAIL + 1.35, 2.6, -1.25), (0, 1, 0), 0.46, 0.55)
    bolts(d, "output_nut", [(0, 0)], YOKE + 0.78, 1.1, 0.55)
    d.cylinder("output_shaft_end", (YOKE + 0.8, 0, 0), (1, 0, 0), 0.74, 0.78)
    return d


REDUCE = [("gearbox_cover", "n500"), ("gearbox_sleeve", "n240"), ("gearbox_retainer", "n280"), ("release_collar", "n260"), ("release_bearing", "n280"),
          ("housing_cover_lip", 0), ("housing_cover", "n200"), ("shift_grommets", "n70"), ("output_nut", 0)]
FINISHES = [
    ("clutch_housing_plug", STEEL), ("clutch_housing_bolts", STEEL), ("clutch_housing", OLIVE), ("housing_cover_bolts", STEEL), ("housing_cover", BLACK),
    ("mount_rubber", RUBBER), ("mount_cage", BLACK), ("mount", STEEL),
    ("release_bearing", MACHINED), ("release_lever", BLACK), ("release", STEEL), ("input_shaft", MACHINED),
    ("gearbox_sleeve", MACHINED), ("gearbox_retainer_bolts", STEEL), ("gearbox_retainer", IRON), ("gearbox_bolts", STEEL), ("gearbox_washers", STEEL),
    ("gearbox_cover_gasket", mat("gasket", (0.32, 0.25, 0.15), 0.0, 0.95)), ("gearbox_cover_bolts", STEEL), ("gearbox_cover", mat("gearbox_cover", (0.06, 0.06, 0.06), 0.4, 0.4)),
    ("gearbox_plugs", STEEL), ("gearbox", IRON), ("shift_grommets", RUBBER), ("shift_lever", mat("lever", (0.3, 0.3, 0.29), 0.8, 0.45)), ("shift", STEEL),
    ("rear_housing_bolts", STEEL), ("rear_housing", IRON), ("rear_seal", BLACK), ("speedometer_nut", STEEL), ("speedometer", BLACK),
    ("output_nut", STEEL), ("output_shaft", MACHINED), ("output_yoke", mat("forged", (0.14, 0.135, 0.13), 0.7, 0.5)),
]


def make(doc, stem, design, meshes, reduce, finishes):
    """Builds a gearbox's design file and its GLB. make_stude_auto.py uses it too."""
    ap = argparse.ArgumentParser(description=doc.split("\n")[0])
    ap.add_argument("--sc", default=os.path.join(ROOT, "resources", "engines", stem + ".sc"), help="design file")
    ap.add_argument("--glb", default=os.path.join(ROOT, "assets", "parts", stem + ".glb"), help="mesh")
    args = ap.parse_args()
    tool, blender = (shutil.which(t) or sys.exit(f"no {t}") for t in ("solidcraft-cli", "blender"))
    d = design()
    with tempfile.TemporaryDirectory() as tmp:
        obj, script, thin = (os.path.join(tmp, f) for f in ("box.obj", "box.json", "thin.obj"))
        d.c.append(cmd("file.export_obj", path=obj))
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        with ThreadPoolExecutor(1) as pool:
            built = pool.submit(SolidCraft(tool).run, script, "--save", args.sc)
            cast = meshes()
            built.result()
        em.insert_meshes(SolidCraft(tool).run, args.sc, cast, tmp)
        make_fe.reduce_obj(obj, thin, blender, reduce)
        bodies = read_tris(thin)
    made = {n.replace(" ", "_") for n in bodies}
    missing = sorted(w for w in {c["params"]["body_name"] for c in d.c if "body_name" in c.get("params", {})} if w.replace(" ", "_") not in made)
    if missing:
        sys.exit("missing bodies: " + ", ".join(missing))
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
    parts = [(name, p * 0.001 / 0.22 + np.array([0.0, 0.0, -0.36]), nr, i, next((finish for prefix, finish in finishes if name.startswith(prefix)), IRON)) for name, (p, nr, i) in merged.items()]
    write_glb(args.glb, parts)
    print(f"{args.sc}\n{args.glb}: {len(parts)} bodies, {sum(len(i) for *_, i, _ in parts) // 3} triangles")
    print({n: len(i) // 3 for n, (_, _, i) in merged.items()})


if __name__ == "__main__":
    make(__doc__, STEM, design, meshes, REDUCE, FINISHES)
