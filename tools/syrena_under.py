"""The Syrena Sport's underside: the floor pan with its tunnel plate and beads, the sills' undersides,
the front trunk's floor, the cover over the transaxle, the splash panels behind the back wheels and
the back of the frame. For tools/syrena_to_glb.py.

The drawing shows only the pan's bottom line, 2 cm under the sills. The rest is laid out like a
Beetle's, since its engine and transaxle hang from it: a tube across the car for the back torsion
bars and two horns from it round the transaxle (scripts/under_car.gd draws the same ones). The axles
themselves, the springs and the shock absorbers are the game's.

Meters, in the car's frame: +X the driver's side, +Y up from the ground, +Z the nose.
"""
import math

import numpy as np
import syrena_bay as bay
import syrena_interior as cabin
from challenger_interior import grid_tris, tube

PAN = 2.5                       # px between the carpet and the pan
CLOSE = 1.2                     # and over the transaxle, where there is less room
PAN_HALF = 135.5                # px
SILL = (0.692, 0.187)           # the sill's lower edge
SILL_Z = (0.895, -0.665)
TRUNK_Y, TRUNK_FRONT = 0.500, 1.618
FLANGE_AHEAD = -0.150           # the engine's flange from the back axle
# The torsion bars' tube and a horn, from the flange and the crank: ahead, up, out (transaxle.gd).
TORSION = (0.556, -0.060)
# It ends on the strap the housing hangs in, short of the engine's front exhaust ports.
HORN = [(0.556, -0.050, 0.130), (0.42, 0.030, 0.200), (0.24, 0.060, 0.225), (0.14, 0.048, 0.222), (0.09, 0.030, 0.212), (0.044, 0.0245, 0.197)]
# The plate under its end that the strap's bolt goes through: from, to.
HORN_PLATE = ((0.044, -0.037, 0.191), (0.080, 0.013, 0.198))


def bead(x, z0, z1, y, wide=0.011, deep=0.006):
    """A long rounded rib standing down from a floor at height y."""
    rows = []
    for t in np.r_[0, 0.02, 0.06, 0.94, 0.98, 1]:
        k = 0.0 if t in (0, 1) else (0.7 if t in (0.02, 0.98) else 1.0)
        a = np.linspace(-1, 1, 5)
        rows.append(np.stack([x + wide * k * a, y - deep * k * (1 - a ** 2), np.full(5, z0 + t * (z1 - z0))], -1))
    return grid_tris(np.array(rows))


def pan(car, parts):
    """Under the toe board, the floor, the step and the back seat, following the carpet."""
    h = np.unique(np.r_[np.linspace(-PAN_HALF, PAN_HALF, 40), np.linspace(-41, 41, 25), -110.5, 110.5])
    up = cabin.hump(h)
    floor_y = cabin.FLOOR_Y + PAN
    # Out past the wheel housings' flat sides it stops at the tubs.
    end = np.where(np.abs(h) > 110.4, 690.0, 736.0)
    under = cabin.SHELF_Y + CLOSE - up
    rows = [car(h, y, np.full_like(h, px)) for px, y in ((316.4, 383.0), (349.4, floor_y), (500.0, floor_y), (652.0, floor_y))]
    rows += [car(h, under, 676 + CLOSE + t * (end - 676 - CLOSE)) for t in (0, 0.5, 1)]
    parts['undercoat'].append(grid_tris(np.array(rows)))
    y = car(0, floor_y, 0)[1]
    z0, z1 = car(0, 0, 360)[2], car(0, 0, 642)[2]
    # The tunnel's bottom plate, bolted on, and three beads either side of it.
    x = np.array([-0.092, -0.088, 0.088, 0.092])
    plate = [np.stack([x, y - np.array([0, 0.005, 0.005, 0]), np.full(4, z)], -1) for z in (z0, z0 - 0.004, z1 + 0.004, z1)]
    plate[0][:, 1] = plate[-1][:, 1] = y
    parts['undercoat'].append(grid_tris(np.array(plate)))
    for s in (1, -1):
        for x in (0.20, 0.33, 0.46):
            parts['undercoat'].append(bead(s * x, z0 - 0.04, z1 + 0.04, y))


def footwell_sides(car, parts):
    """Outside the footwell's side trim, which leans out past the pan's edge."""
    y = np.linspace(383.0, 434.0, 5)
    toe = 317.5 + (y - 383.0) * 33 / (cabin.FLOOR_Y - 383)
    out = cabin.wall(y) + 1.0
    rows = [car(np.full(5, PAN_HALF - 1), y, toe), car(out, y, toe), car(out, y, np.full(5, 372.0))]
    m = grid_tris(np.array(rows))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]
    # Under the toe board, from the pan's edge out to the sill's front end.
    y = np.linspace(410.0, cabin.FLOOR_Y + PAN, 5)
    toe = 316.4 + (y - 383.0) * 33 / (cabin.FLOOR_Y + PAN - 383)
    m = grid_tris(np.array([car(np.full(5, PAN_HALF), y, px) for px in (np.full(5, 329.0), np.maximum(toe, 329.0))]))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]
    # And under the step, back to the tub.
    y = np.linspace(cabin.SHELF_Y + CLOSE, cabin.FLOOR_Y + PAN, 4)
    step = 652.0 + (cabin.FLOOR_Y + PAN - y) * 25.2 / 71.3
    m = grid_tris(np.array([car(np.full(4, PAN_HALF), y, px) for px in (step, np.full(4, 687.0))]))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]


def sills(car, parts):
    """From the pan's edge out to the sill's lower edge, closed at both ends."""
    x0, y0 = car(PAN_HALF, cabin.FLOOR_Y + PAN, 0)[:2]
    line = np.array([(x0 - 0.002, y0), (x0 + 0.016, y0), (x0 + 0.034, SILL[1] - 0.012), (SILL[0], SILL[1])])
    zs = (SILL_Z[0], 0.3, -0.2, SILL_Z[1])
    m = grid_tris(np.array([np.c_[line, np.full(len(line), z)] for z in zs]))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]
    for z in (SILL_Z[0], SILL_Z[1]):
        m = grid_tris(np.array([np.c_[line, np.full(len(line), z)], np.c_[line[:, 0], np.full(len(line), 0.42), np.full(len(line), z)]]))
        parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]


def trunk(car, parts, front):
    """The front trunk's floor between the wheel wells, and the panel that closes it to the nose."""
    back = car(0, 0, 318.0)[2]
    inner = bay.WELL_IN + 0.002
    x = np.array([-inner, -0.2, 0.0, 0.2, inner])
    parts['undercoat'].append(grid_tris(np.array([np.stack([x, np.full(5, TRUNK_Y), np.full(5, z)], -1) for z in (back, front, TRUNK_FRONT)])))
    for x in (-0.24, -0.12, 0.0, 0.12, 0.24):
        parts['undercoat'].append(bead(x, back + 0.05, TRUNK_FRONT - 0.05, TRUNK_Y))
    wide = 0.62
    # Ahead of the wells it reaches out to the fenders.
    m = grid_tris(np.array([[[inner, TRUNK_Y, front + 0.315], [wide, TRUNK_Y, front + 0.315]], [[inner, TRUNK_Y, TRUNK_FRONT], [wide, TRUNK_Y, TRUNK_FRONT]]]))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]
    x = np.linspace(-wide, wide, 15)
    foot = 0.222 + 0.055 * np.clip((np.abs(x) - 0.35) / 0.27, 0, 1) ** 1.5
    parts['undercoat'].append(grid_tris(np.array([np.stack([x, y, np.full(15, TRUNK_FRONT)], -1) for y in (foot, np.full(15, TRUNK_Y))])))


def over_transaxle(car, parts, axle):
    """From the back seat's edge up to the firewall over its opening."""
    h = np.r_[-110.4, np.linspace(-41, 41, 17), 110.4]
    low = car(h, cabin.SHELF_Y + CLOSE - cabin.hump(h), np.full_like(h, 736.0))
    wall = axle - bay.WALL_BACK
    top = np.stack([low[:, 0], np.full(len(h), bay.CRANK_Y + bay.BELL_R + 0.012), np.full(len(h), wall + 0.001)], -1)
    # Steep at first: the starter is close under it.
    ahead = axle + bay.SHOCK_HI[0] + 0.004
    knee = np.stack([low[:, 0], top[:, 1], np.full(len(h), ahead)], -1)
    parts['undercoat'].append(grid_tris(np.array([low, knee])))
    # Between the shock absorbers' pockets it is narrower, and full width again behind them.
    behind, narrow = axle + bay.SHOCK_LO[0] - 0.004, bay.SIDE - bay.SHOCK_DEEP + 0.002
    y, wide = top[0, 1], abs(low[0, 0])
    for half, za, zb in ((narrow, ahead, behind), (wide, behind, wall + 0.001)):
        x = np.linspace(-half, half, 5)
        parts['undercoat'].append(grid_tris(np.array([np.stack([x, np.full(5, y), np.full(5, z)], -1) for z in (za, zb)])))


def splash(shell, parts, axle):
    """Behind each back tub, from the inner fender out to the body."""
    y = 0.312
    zs = np.linspace(axle - 0.392, axle - 0.745, 8)
    out = np.array([(shell.hit(0, 1, np.array([0.50, y + 0.03, z])) or [np.array([0.69, 0, 0])])[0][0] - 0.003 for z in zs])
    inner = bay.SIDE - 0.001
    m = grid_tris(np.array([[[inner, y, z], [o, y, z]] for z, o in zip(zs, out)]))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]


def frame(parts, axle):
    """The torsion bars' tube, the stub that joins it to the tunnel, and the horns."""
    flange, crank = axle + FLANGE_AHEAD, bay.CRANK_Y
    y, z = crank + TORSION[1], flange + TORSION[0]
    parts['dark'].append(tube([(-0.462, y, z), (0.462, y, z)], 0.034, 20))
    for s in (1, -1):
        parts['dark'].append(tube([(s * 0.448, y, z), (s * 0.462, y, z)], 0.052, 20))
        p = np.array([(s * out, crank + up, flange + ahead) for ahead, up, out in HORN])
        t = np.linspace(0, len(p) - 1, 17)
        from scipy.interpolate import PchipInterpolator
        parts['dark'].append(tube(PchipInterpolator(np.arange(len(p)), p)(t), 0.022, 10))
        (a0, u0, o0), (a1, u1, o1) = HORN_PLATE
        ring = np.array([[o0, u0], [o1, u0], [o1, u1], [o0, u1]])[::s]
        ends = [np.c_[s * ring[:, 0], crank + ring[:, 1], np.full(4, flange + a)] for a in (a0, a1)]
        parts['dark'].append(grid_tris(np.array([np.repeat(ends[0].mean(0)[None], 4, 0), *ends, np.repeat(ends[1].mean(0)[None], 4, 0)]), closed_u=True))
    box = np.array([[-0.036, -0.030], [0.036, -0.030], [0.036, 0.030], [-0.036, 0.030]])
    parts['dark'].append(grid_tris(np.array([np.c_[box[:, 0], y + box[:, 1], q] for q in (z + np.where(box[:, 1] > 0, 0.048, 0.066), np.full(4, z))]), closed_u=True))


def build(shell, parts, scale, car):
    axle, front = car(0, 0, bay.AXLE_PX)[2], car(0, 0, bay.FRONT_PX)[2]
    pan(car, parts)
    footwell_sides(car, parts)
    sills(car, parts)
    trunk(car, parts, front)
    over_transaxle(car, parts, axle)
    splash(shell, parts, axle)
    frame(parts, axle)
