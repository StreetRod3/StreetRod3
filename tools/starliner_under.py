"""The 1953 Starliner from below: the frame, floor pan, wheel housings, fuel tank, axles, springs and
steering. For tools/starliner_to_glb.py.

The frame is the one on plate 15-2 of the parts catalog (reference/cars/53-Studebaker). That drawing
is a parallel projection, so both rails were traced and solved as mirror images, with the wheelbase
for scale (measuring/frame15.py). How high it hangs comes from photos of the Hyman car. The tank is
from plate 03-2, the front end from plates 12-2 and 12-3, the rear springs from 15-3, and the chassis
in color on the brochure's last page shows how they go together. The pan follows the carpet and, under
the back seat and the trunk, the top of the frame. The front wheel housings are in starliner_bay.py,
since they have to fit under the engine bay's aprons.

The exhaust is left out, since the game sells it in pieces, and so are the engine and transmission.

Inches, in the car's frame: +X the driver's side, +Y up from the ground, +Z the nose.
"""
import contextlib
import math

import numpy as np
import starliner_interior as interior
import starliner_shape as shape
from challenger_interior import blob, revolve, tube
from starliner_interior import tiles
from starliner_shape import line

MATERIALS = {
    'undercoat': ((0.030, 0.029, 0.028), 0.0, 0.92, 1.0),
    'chassis': ((0.016, 0.016, 0.017), 0.0, 0.42, 1.0),
    'steel': ((0.20, 0.20, 0.20), 0.8, 0.50, 1.0),
    'tank': ((0.33, 0.33, 0.32), 0.7, 0.48, 1.0),
}
AXLE, WHEEL_Y = shape.AXLE, 14.05
## What the game can take off the car, by the piece's key and number: starliner_under_game.py and
## starliner_bay_game.py give each a node of its own.
PARTS = {}
TRACK = (28.3, 27.8)            # half of it, front and rear

# ------------------------------------------------------------------ the frame, along z
RAIL_IN = line((77.8, 15.9), (64, 15.7), (52, 15.5), (42, 16.1), (30, 16.4), (16, 16.3), (8, 17.1), (2, 18.2), (-4, 19.2), (-10, 19.6), (-20, 19.5), (-30, 19.1), (-39, 18.7), (-47, 18.2), (-53, 17.9), (-59, 18.2), (-67, 19.1), (-76, 20.0), (-88, 21.2), (-98, 21.4))
RAIL_OUT = line((77.8, 18.0), (74.4, 18.0), (71, 18.2), (68, 18.9), (64, 21.2), (60, 22.1), (56, 20.8), (52, 19.2), (48, 18.5), (42, 18.4), (30, 18.8), (16, 18.6), (8, 19.4), (2, 20.5), (-4, 21.7), (-10, 22.2), (-20, 21.9), (-30, 21.3), (-43, 20.8), (-55, 20.6), (-67, 21.0), (-76, 21.8), (-88, 22.8), (-98, 23.1))
RAIL_DRAWN = line((77.8, 17.3), (74.4, 17.4), (68, 17.4), (60, 16.6), (52, 16.2), (48, 15.6), (42, 13.9), (38, 12.5), (34, 11.3), (28, 10.4), (16, 9.9), (0, 10.1), (-16, 10.4), (-30, 10.6), (-36, 10.7), (-39, 11.3), (-43, 13.1), (-47, 15.7), (-51, 18.5), (-55, 21.3), (-59, 23.5), (-63, 24.1), (-67, 23.2), (-71, 21.7), (-76, 19.6), (-82, 17.0), (-88, 14.6), (-93, 13.8), (-98, 13.8))
RAIL_DEEP = line((74.4, 4.1), (56, 4.3), (36, 4.4), (0, 4.7), (-34, 4.7), (-60, 4.0), (-84, 4.0), (-98, 3.4))
## The plate fixes the frame's shape but not how high it hangs, and its rake only to a degree or so. In
## the photos no rail shows under the sills, and the member behind the tank ends just below the bumper.
RAKE = line((77.8, 1.3), (60, 1.7), (45, 2.0), (30, 2.3), (0, 2.9), (-30, 3.5), (-45, 3.8), (-59, 4.35), (-70, 4.6), (-98, 5.5))
LIP, THICK = 1.0, 0.15
# The top of the member under the clutch housing, and the joint at the gearbox's yoke, from
# make_stude_trans.py on the engine where the car has it (starliner_complete.py).
MOUNT_Y, MOUNT_Z = 7.37, 41.8
GEARBOX_JOINT = (0, 12.77, 27.52)
LET_IN = True


def RAIL_TOP(z):
    return RAIL_DRAWN(z) + RAKE(z)



# ------------------------------------------------------------------ the pan, and the wheel housings
PAN = interior.FLOOR - 0.5
PAN_HALF = 27.6
## Inside the back seat the pan climbs over the frame, then drops to the trunk's floor.
KICK = line((-28.5, PAN), (-31, 11.6), (-35, 13.9), (-39, 15.1), (-43, 17.2), (-47, 19.9), (-50.5, 23.2), (-53.4, 26.6), (-55.5, 28.3), (-59, 28.9), (-63, 29.0), (-67.5, 28.3), (-72, 26.4), (-76, 24.3), (-80, 21.9), (-84, 20.8), (-88, 20.3), (-104, 20.2))
CARPET_END = -29.0
## The trunk's floor is a basin: flat over the tank, up over the cross member ahead of it, and up over the
## rails to either side, where it meets the wheel housings at BASIN_X.
BASIN_X = line((-98, 31.5), (-90, 29.0), (-86, 26.6), (-84, 24.9), (-83, 23.6), (-82, 22.3), (-80, 20.6), (-78, 19.75), (-76, 19.5), (-74, 19.3), (-72, 19.1), (-69, 18.85), (-65.5, 18.5), (-61, 18.0), (-55, 17.7))
BASIN_Y = line((-90, 20.3), (-88, 20.35), (-86, 20.6), (-84, 21.4), (-83, 22.1), (-82, 22.9), (-80, 24.0), (-78, 25.0), (-76, 26.0), (-74, 26.8), (-72, 27.4), (-69, 28.3), (-65.5, 28.8), (-61, 29.0), (-55, 28.6))
BASIN_FRONT = line((-98, 20.3), (-75.2, 20.3), (-73.6, 20.8), (-70, 23.9), (-67.5, 26.3), (-65.5, 27.7), (-63.5, 28.3), (-60.5, 28.5), (-55, 28.3))
BASIN_IN = line((-98, 30), (-90, 26.0), (-87, 19.5), (-85, 17.1), (-80, 15.6), (-74, 14.2), (-70, 13.7), (-60, 13.5))      # where its sides start up
REAR_WELL = np.array([(-44.8, 11.9), (-44.7, 15.5), (-45.3, 20.5), (-47.4, 25.0), (-51.2, 28.7), (-56, 30.8), (-61, 31.2), (-67, 30.2), (-72.3, 27.2), (-76.4, 22.6), (-79.4, 17.6), (-81.6, 13.2)])
FRONT_WELL = np.array([(40.3, 11.9), (40.4, 16.5), (41.6, 22.0), (44.8, 27.0), (49.6, 30.3), (55.5, 31.9), (62, 32.0), (68, 30.4), (73, 27.2), (76.4, 22.6), (77.8, 17.5), (78.2, 13.4)])
REAR_IN = 22.35


def rail_section(z):
    """Round the rail: a deep box with its bottom plate's lips standing out either side."""
    a, b, t, d = (float(f(z)) for f in (RAIL_IN, RAIL_OUT, RAIL_TOP, RAIL_DEEP))
    low, r = t - d, 0.35
    if z < 38 and LET_IN:
        t = min(t, float(pan_y(np.array(20.0), np.array(z))) - 0.12)       # where the floor is lower it is let into it
    return [(a - LIP, low), (a - LIP, low + THICK), (a, low + THICK), (a, t - r), (a + 0.3 * r, t - 0.3 * r), (a + r, t), (b - r, t), (b - 0.3 * r, t - 0.3 * r),
            (b, t - r), (b, low + THICK), (b + LIP, low + THICK), (b + LIP, low)]


def closed(rows):
    """A sweep of closed sections, with its ends filled."""
    rows = np.asarray(rows, float)
    out = [tiles(rows, True)]
    for end, way in ((rows[0], 1), (rows[-1], -1)):
        c = end.mean(0)
        fan = np.stack([np.broadcast_to(c, end.shape), end, np.roll(end, -1, 0)], 1)
        out.append(fan[:, ::way])
    return np.concatenate(out)


def bar(path, section):
    """A cross member: at each (x, y, z, height, width) of `path`, a box whose top is at y. `section`
    widens its bottom by a lip."""
    rows = []
    for x, y, z, h, w in path:
        y, low = y + float(RAKE(z)), y + float(RAKE(z)) - h
        if z < 38 and LET_IN:
            y = min(y, float(pan_y(np.array(x), np.array(z))) - 0.12)
        h = y - low
        rows.append([(x, y, z - w / 2 + 0.3), (x, y, z + w / 2 - 0.3), (x, y - 0.3, z + w / 2), (x, y - h + THICK, z + w / 2), (x, y - h + THICK, z + w / 2 + section), (x, y - h, z + w / 2 + section),
                     (x, y - h, z - w / 2 - section), (x, y - h + THICK, z - w / 2 - section), (x, y - h + THICK, z - w / 2), (x, y - 0.3, z - w / 2)])
    return closed(rows)


def both_ways(points):
    """Half of a symmetric path, from the middle out, made whole."""
    p = np.array(points, float)
    return np.vstack([p[:0:-1] * [-1, 1, 1, 1, 1], p])


def rounded_path(points, n=49):
    """The path by x, eased through its corners."""
    p = np.array(points, float)
    x = np.linspace(p[0, 0], p[-1, 0], n)
    return np.c_[x, np.array([line(*zip(p[:, 0], c))(x) for c in p[:, 1:].T]).T]


def slab(corners, low, high):
    """An upright-sided plate: its outline seen from above, as (x, z), between two heights."""
    c = np.array(corners, float)
    return closed([np.c_[c[:, 0], np.full(len(c), y), c[:, 1]] for y in (low, high)])


def block(x, y, z):
    return slab([(x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1])], *y)


def frame(car):
    add = lambda *m, both=False: car.add('chassis:chassis', *m, both=both)
    z = np.unique(np.r_[np.linspace(77.8, 34, 52), np.linspace(34, -34, 40), np.linspace(-34, -98, 66)])[::-1]
    add(closed([[(x, y, q) for x, y in rail_section(q)] for q in z]), both=True)
    # Front: the arched member the engine's front sits on, and a spring tower on each rail.
    add(bar(rounded_path(both_ways([(0, 18.2, 60.6, 4.6, 5.0), (5, 17.8, 60.6, 4.6, 5.0), (10, 16.1, 60.5, 4.6, 5.0), (12.5, 15.1, 60.4, 4.5, 5.2), (16.2, 15.2, 60.3, 4.0, 5.8)])), 0.6))
    up = float(RAKE(60))
    tower = [(x, y + up, w) for x, y, w in ((12.4, 15.0, 6.2), (13.0, 18.4, 6.1), (13.9, 21.0, 5.8), (14.9, 21.8, 5.5), (19.0, 21.8, 5.0), (19.9, 21.3, 4.8), (20.2, 19.6, 4.6))]
    for side in (1, -1):        # a folded plate, open below the outer end for the arm and the spring
        rows = [[(x, y, 60.0 + side * w / 2), (x, y, 60.0 + side * w / 2 - side * 0.01)] for x, y, w in tower]
        web = [[(x, y, 60.0 + side * w / 2) for x, y, w in tower], [(x, up + (15.0 if x < 14.5 else 15.8 if x < 19 else 18.0), 60.0 + side * w / 2) for x, y, w in tower]]
        add(tiles(rows), tiles(web), both=True)
    add(tiles([[(x, y, 60.0 - w / 2), (x, y, 60.0 + w / 2)] for x, y, w in tower]), both=True)
    # Under the back of the clutch housing, whose mount stands on it (make_stude_trans.py):
    # dropped in the middle, with a raised pad each side.
    at = MOUNT_Z
    top = MOUNT_Y - float(RAKE(at))
    add(bar(rounded_path(both_ways([(0, top, at, 1.9, 3.3), (5.3, top, at, 1.9, 3.3), (7.2, top + 0.9, at, 2.2, 3.5), (9.4, top + 1.6, at, 2.4, 3.6), (11.4, top + 2.6, at, 3.0, 3.3), (13.2, top + 4.9, at, 3.6, 2.9), (16.4, top + 6.5, at, 3.5, 2.9)])), 0.35))
    # The one that holds the propeller shaft's bearing, humped over it.
    add(bar(rounded_path(both_ways([(0, 14.0, -8.4, 7.4, 2.0), (2.0, 13.6, -8.4, 7.1, 2.0), (4.2, 11.5, -8.4, 5.2, 2.0), (7, 11.0, -8.4, 4.8, 2.0), (19.4, 10.3, -8.4, 4.5, 2.0)])), 0.45))
    # Over the axle, for the shock absorbers, and behind the tank.
    add(bar(rounded_path(both_ways([(0, 24.6, -55.5, 2.5, 2.7), (8, 24.1, -55.5, 2.7, 2.7), (10.5, 23.7, -55.5, 4.0, 2.7), (18.3, 21.8, -55.5, 4.0, 2.7)])), 0.4))
    add(bar(rounded_path(both_ways([(0, 11.7, -96.6, 2.05, 1.9), (13.5, 11.8, -96.6, 2.05, 1.9), (17.6, 12.3, -96.6, 2.6, 1.9), (21.6, 13.6, -96.6, 3.2, 1.9)])), 0.35))
    # The hangers for the rear springs' front eyes, the arms out to the body, and its mounting pads.
    foot = float(RAIL_TOP(-37) - RAIL_DEEP(-37))
    add(block((20.9, 24.0), (foot - 0.2, foot + 0.05), (-40.5, -33.0)), block((21.0, 21.25), (foot, foot + 3.9), (-39.3, -35.0)), block((23.35, 23.6), (foot, foot + 3.9), (-39.3, -35.0)), block((20.2, 23.6), (foot + 3.9, foot + 4.1), (-39.3, -35.0)), both=True)
    for q in (3.5,):
        top = PAN - 0.1
        x0 = float(RAIL_OUT(q)) - 0.2
        add(closed([[(x0, top - 2.2, q - 1.4), (x0, top, q - 1.4), (x0, top, q + 1.4), (x0, top - 2.2, q + 1.4)], [(26.8, top - 1.1, q - 1.1), (26.8, top, q - 1.1), (26.8, top, q + 1.1), (26.8, top - 1.1, q + 1.1)]]), both=True)
    for q in (10.4, -17.0):
        x0 = float(RAIL_OUT(q))
        low = float(RAIL_TOP(q) - RAIL_DEEP(q))
        add(slab([(x0 - 0.3, q - 2.0), (x0 + 1.4, q - 1.7), (x0 + 2.5, q - 0.7), (x0 + 2.5, q + 0.7), (x0 + 1.4, q + 1.7), (x0 - 0.3, q + 2.0)], low + THICK, low + 2 * THICK), both=True)
    # The fuel line, clipped along the driver's side rail.
    run = np.linspace(46, -62, 60)
    add(tube(np.c_[RAIL_IN(run) - 0.35, RAIL_TOP(run) - RAIL_DEEP(run) + 0.9, run], 0.16, 8))


def basin(x, z):
    """The top of the trunk's floor."""
    x, z = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(z, float))
    k = np.clip((x - BASIN_IN(z)) / np.maximum(BASIN_X(z) - BASIN_IN(z), 0.5), 0, 1)
    front, side = BASIN_FRONT(z), BASIN_Y(z)
    up = 20.3 + (side - 20.3) * (k * 0.75 + 0.25 * k * k * (3 - 2 * k))
    h = np.clip(0.5 + (up - front) / 2.4, 0, 1)          # the two slopes run together in a soft valley
    return front * (1 - h) + up * h + 1.2 * h * (1 - h) * np.clip((np.maximum(up, front) - 20.3) / 2, 0, 1)


def pan_y(x, z):
    """The underside of the floor: the carpet's shape half an inch down, and the kick-up."""
    low = np.interp(z, [-44, 24, 27, 38, 40.3], [PAN, PAN, PAN + 1.1, 22.0, 23.5])
    top, k = interior.tunnel(x, np.maximum(z, -45))
    y = low + np.maximum(top - 0.5 - low, 0) * k
    # Beads pressed down into it, fore and aft.
    bead = sum(np.clip(1 - ((np.abs(x) - c) / 0.9) ** 2, 0, 1) for c in (11.5, 14.6, 24.4)) * np.clip((21.5 - z) / 1.5, 0, 1) * np.clip((z + 33) / 1.5, 0, 1)
    k = np.clip((-np.asarray(z, float) - 55.5) / 2.0, 0, 1)
    return np.maximum(y - 0.30 * bead, KICK(z) * (1 - k) + (basin(x, z) - 0.10) * k)


def skin_x(z, y, inset=0.30):
    """How far out the inside of the body is, at each (z, y)."""
    z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
    lo, hi = np.full(z.shape, 20.0), np.full(z.shape, 38.0)
    for _ in range(26):
        mid = (lo + hi) / 2
        ok = shape.field(mid.ravel(), y.ravel(), z.ravel()).reshape(z.shape) < -inset
        lo, hi = np.where(ok, mid, lo), np.where(ok, hi, mid)
    return lo


def pan(car):
    x = np.unique(np.r_[np.linspace(-PAN_HALF, PAN_HALF, 139), -REAR_IN, REAR_IN])
    z = np.r_[np.linspace(40.3, 22, 16), np.linspace(20, -27.5, 34), np.linspace(-28.2, -44.7, 34)]
    gx, gz = np.meshgrid(x, z)
    grid = np.stack([gx, pan_y(gx, gz), gz], -1)
    # Its edges turn down to the sills.
    side = lambda s: np.stack([np.full(len(z), s * PAN_HALF), np.full(len(z), PAN), z], -1)[:, None]
    car.add('undercoat', tiles(np.concatenate([side(-1), grid, side(1)], 1)))
    # Between the wheel housings, and behind them out to the body.
    x = np.linspace(-REAR_IN, REAR_IN, 60)
    z = np.linspace(-44.7, -84, 80)
    gx, gz = np.meshgrid(x, z)
    car.add('undercoat', tiles(np.stack([gx, pan_y(gx, gz), gz], -1)))
    z = np.linspace(-84, -99.4, 12)
    wide = skin_x(z, 20.2, 0.5)
    car.add('undercoat', tiles([np.c_[np.linspace(-w, w, 40), np.full(40, 20.2), np.full(40, q)] for q, w in zip(z, wide)]))
    w = np.linspace(-wide[-1], wide[-1], 60)
    tail = np.full(60, -99.4)
    for _ in range(40):         # on back to the tail's own skin
        tail -= np.where(shape.field(np.abs(w), np.full(60, 20.2), tail - 0.1) < -0.35, 0.1, 0)
    car.add('undercoat', tiles([np.c_[w, np.full(60, 20.2), np.full(60, -99.4)], np.c_[w, np.full(60, 20.2), tail]]))
    z = np.linspace(-76.4, -84, 9)
    top = KICK(z)
    out = np.maximum(skin_x(z, top, 0.5), REAR_IN + 0.1)
    first = np.maximum(pan_y(np.full(9, REAR_IN), z), top)
    car.add('undercoat', tiles([np.c_[np.linspace(REAR_IN, o, 12), np.linspace(f, y, 12), np.full(12, q)] for q, f, y, o in zip(z, first, top, out)]), both=True)
    # The sills, closed underneath.
    z = np.linspace(40.3, -44.8, 60)
    foot = skin_x(z, 12.2, 1.1)
    car.add('undercoat', tiles([[(PAN_HALF, PAN, q), (PAN_HALF + 0.6, 11.55, q), (f, 12.05, q)] for q, f in zip(z, foot)]), both=True)


def well(car, outline, x_in, floor, r=3.2):
    """A wheel housing: out from the body's skin over `outline` (z, y), round a corner and down an
    inner wall to floor(z)."""
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(outline, axis=0).T))]
    s = np.linspace(0, t[-1], 90)
    o = np.stack([line(*zip(t, c))(s) for c in outline.T], 1)
    way = np.gradient(o, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    mid = o.mean(0)
    inward = np.stack([-way[:, 1], way[:, 0]], 1)
    inward *= np.sign(((mid - o) * inward).sum(1))[:, None]
    out = skin_x(o[:, 0], o[:, 1])
    rows = [(np.linspace(0, 1, 12)[i] * (x_in + r - out) + out, 0.0) for i in range(12)]
    rows += [(np.full(90, x_in + r * (1 - math.sin(a))), r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 9)[1:]]
    grid = np.array([np.c_[x, (o + d * inward)[:, 1], (o + d * inward)[:, 0]] for x, d in rows])
    car.add('undercoat', tiles(grid), both=True)
    edge = grid[-1]
    low = floor(edge[:, 2])
    keep = edge[:, 1] > low
    edge, low = edge[keep], low[keep]
    k = np.linspace(0, 1, 40)[:, None]
    wall = np.stack([np.full((40, len(edge)), x_in), edge[:, 1] + (low - edge[:, 1]) * k, np.broadcast_to(edge[:, 2], (40, len(edge)))], -1)
    car.add('undercoat', tiles(wall), both=True)


# The quarter panels' lower edge behind the rear wheels, and across the tail.
HEM = line((-76, 13.35), (-81, 13.57), (-84, 13.94), (-87, 14.35), (-90, 14.91), (-93, 15.47), (-96, 16.12), (-99.4, 17.3))


def lining(car):
    """Undercoat inside the quarter panels and the tail, from above the hem up to the trunk's floor."""
    u, v = np.meshgrid(np.linspace(0, 1, 34), np.linspace(0, 1, 10))
    back = REAR_WELL[REAR_WELL[:, 1].argmax():][::-1]
    z = np.full(u.shape, -81.0)
    for _ in range(8):          # its front edge is the wheel housing's, which leans
        y = HEM(z) + 0.4 + v * (20.2 - HEM(z) - 0.4)
        z = np.interp(y, back[:, 1], back[:, 0]) * (1 - u) - 99.4 * u
    car.add('undercoat', tiles(np.stack([skin_x(z, y, 0.5), y, z], -1)), both=True)
    y = np.linspace(17.7, 20.2, 7)
    x = skin_x(-99.4, y, 0.5)[:, None] * np.linspace(-1, 1, 60)
    y = np.broadcast_to(y[:, None], x.shape)
    tail = np.full(x.shape, -99.4)
    for _ in range(40):
        tail -= np.where(shape.field(np.abs(x).ravel(), y.ravel(), tail.ravel() - 0.1).reshape(x.shape) < -0.4, 0.1, 0)
    car.add('undercoat', tiles(np.stack([x, y, tail], -1)))


## Corners, sides and middle: where on a triangle to look.
SPOTS = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [.5, 0, .5], [0, .5, .5], [1 / 3] * 3, [.75, .25, 0], [.25, .75, 0], [.75, 0, .25], [.25, 0, .75], [0, .75, .25], [0, .25, .75]])


def trim_cabin(car):
    """Takes away what is hidden under the back seat and behind its ends, where the wheels go."""
    for key, pieces in car.parts.items():
        if not key.startswith('interior:'):
            continue
        for i, m in enumerate(pieces):
            tris = m[0] if isinstance(m, tuple) else m
            c = tris.mean(1)
            v = tris.reshape(-1, 3)
            gone = (np.abs(v[:, 0]) > REAR_IN - 0.1) & (v[:, 2] < -44.0) & (v[:, 1] < 32)
            gone[gone] = shape.inside(v[gone, 2], v[gone, 1], np.vstack([REAR_WELL, [(-81.6, 4), (-44.8, 4)]])) > -0.05
            gone = gone.reshape(-1, 3).any(1)
            if key == 'interior:carpet':
                gone |= c[:, 2] < CARPET_END
            else:               # and what hangs through the floor, mostly the seats into the tunnel
                q = np.einsum('ij,njk->nik', SPOTS, tris).reshape(-1, 3)
                under = (q[:, 1] < pan_y(q[:, 0], q[:, 2]) + 0.15) & (np.abs(q[:, 0]) < PAN_HALF - 0.1) & (q[:, 2] > -70) & (q[:, 2] < 40)
                gone |= under.reshape(-1, len(SPOTS)).any(1)
            pieces[i] = (m[0][~gone], m[1][~gone]) if isinstance(m, tuple) else m[~gone]


def tank(car):
    """The fuel tank, flat and ribbed, its filler on the driver's side."""
    x0, x1, z0, z1, low, high = -11.8, 15.8, -94.0, -71.6, 12.9, 19.3
    u = np.linspace(x0 + 3, x1 - 3, 150)
    def half(up):
        rows = []
        for d, h in ((0.0, 0.0), (0.0, 0.42), (0.12, 0.72), (0.45, 0.92), (1.1, 1.0), (3.0, 1.0)):
            r = 2.4 * (1 - d / 3.0)
            a = np.linspace(0, math.pi / 2, 9)
            c = [(x1 - d - r + r * np.cos(a), z1 - d - r + r * np.sin(a)), (x0 + d + r - r * np.sin(a), z1 - d - r + r * np.cos(a)),
                 (x0 + d + r - r * np.cos(a), z0 + d + r - r * np.sin(a)), (x1 - d - r + r * np.sin(a), z0 + d + r - r * np.cos(a))]
            ring = np.concatenate([np.stack(q, 1) for q in c])
            rows.append(np.c_[ring[:, 0], np.full(len(ring), 16.1 + (up - 16.1) * h), ring[:, 1]])
        return tiles(rows, True)
    car.add('chassis:tank', half(high), half(low))
    v = np.r_[z0 + 3.0, z0 + 3.4, np.linspace(z0 + 3.9, z1 - 3.9, 6), z1 - 3.4, z1 - 3.0]
    rib = np.clip(1 - ((np.mod(u - x0 - 2.0, 3.0) - 1.5) / 0.75) ** 2, 0, 1) * (u > x0 + 3.7) * (u < x1 - 3.7)
    keep = (u >= x0 + 3.0) & (u <= x1 - 3.0)
    for up, s in ((high, 1), (low, -1)):
        fade = np.r_[0, 0.8, np.ones(6), 0.8, 0]
        car.add('chassis:tank', tiles([np.c_[u[keep], up + s * 0.3 * f * rib[keep], np.full(keep.sum(), q)] for q, f in zip(v, fade)]))
    car.add('chassis:tank', slab([(x0 - 0.45, z0 + 1.6), (x0 + 1.6, z0 - 0.45), (x1 - 1.6, z0 - 0.45), (x1 + 0.45, z0 + 1.6), (x1 + 0.45, z1 - 1.6), (x1 - 1.6, z1 + 0.45), (x0 + 1.6, z1 + 0.45), (x0 - 0.45, z1 - 1.6)], 16.0, 16.15))
    for x in (x0 + 5, x1 - 5):          # the straps, tight against it and painted with it
        car.add('chassis:tank', closed([[(x - 0.6, y, z), (x + 0.6, y, z), (x + 0.6, y + 0.12, z), (x - 0.6, y + 0.12, z)] for z, y in ((z0 - 0.6, 15.0), (z0 - 0.3, low + 0.1), (z0 + 1.2, low - 0.28), (z0 + 2.6, low - 0.38), (z1 - 2.6, low - 0.38), (z1 - 1.2, low - 0.28), (z1 + 0.3, low + 0.1), (z1 + 0.6, 19.6))]))
    car.add('chassis:chassis', tube([(15.0, 17.4, -90.5), (17.5, 17.9, -90.2), (20.5, 20.6, -89.6), (25.0, 23.0, -89.0), (29.0, 24.8, -88.6), (float(skin_x(-88.4, 26.4, 0.5)), 26.3, -88.4)], 1.05, 16))


def drum(car, s, x_face, z, axis=None):
    """A brake drum and its backing plate, out to the wheel's mounting face."""
    o = (np.array([0, WHEEL_Y, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))
    prof = [(1.5, x_face - 3.75), (5.9, x_face - 3.7), (6.15, x_face - 3.5), (6.15, x_face - 3.3), (5.75, x_face - 3.2), (5.75, x_face - 0.45), (5.5, x_face - 0.12), (3.2, x_face - 0.06), (0.0, x_face - 0.06)]
    m = revolve(prof, o, 48)
    car.add('running_gear:chassis', m if s > 0 else (m * [-1, 1, 1])[:, ::-1])
    for h in (x_face - 2.6, x_face - 2.0, x_face - 1.4):
        m = revolve([(5.74, h - 0.18), (5.9, h - 0.12), (5.9, h + 0.12), (5.74, h + 0.18)], o, 48)
        car.add('running_gear:chassis', m if s > 0 else (m * [-1, 1, 1])[:, ::-1])


@contextlib.contextmanager
def part(car, name):
    """Notes whatever is drawn inside as one of PARTS."""
    before = {k: len(v) for k, v in car.parts.items()}
    yield
    PARTS.update({(k, i): name for k, v in car.parts.items() for i in range(before.get(k, 0), len(v))})


def rod(a, b, r, n=14):
    return tube(np.array([a, b], float), r, n)


def rear_axle(car):
    add = lambda *m, key='chassis', both=False: car.add('running_gear:' + key, *m, both=both)
    c = np.array([0, WHEEL_Y, -AXLE])
    along, up = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    with part(car, 'rear_end'):
        add(revolve([(0.0, -24.3), (1.5, -24.3), (1.5, -7.5), (1.75, -6.0), (2.7, -4.6), (3.2, -4.2), (3.2, 4.2), (2.7, 4.6), (1.75, 6.0), (1.5, 7.5), (1.5, 24.3), (0.0, 24.3)], (c, along, up), 32))
        # The carrier, its bolted cover behind, and the pinion's nose.
        fore = np.array([0, 0.0, 1.0])
        add(revolve([(0, -4.9), (1.6, -4.85), (3.2, -4.3), (4.3, -3.2), (4.75, -2.0), (4.85, -1.75), (5.35, -1.7), (5.35, -1.1), (4.7, -1.0), (4.9, 0.5), (4.5, 2.2), (3.3, 4.0), (2.4, 5.5), (2.1, 8.0), (2.3, 8.6), (2.3, 9.3), (0, 9.3)], (c, fore, up), 40))
        for a in np.arange(10) * math.pi / 5:
            add(blob((0.36, 0.36, 0.25), c + [5.05 * math.sin(a), 5.05 * math.cos(a), -1.8], e=(0.6, 0.6), nu=8, nv=6))
    for s in (1, -1):
        drum(car, s, TRACK[1], -AXLE)
    # The springs: long leaves under the axle, an eye in the hanger and a shackle at the back.
    front, back, mid = (-37.0, 11.7), (-84.0, 13.6), (-AXLE, 11.2)
    arc = line((front[0], front[1] + 0.3), (-44, 11.5), (mid[0], mid[1]), (-77, 12.3), (back[0], back[1] + 0.3))
    ends = [(-37.0, -84.0), (-38.5, -82.0), (-43.5, -77.0), (-48, -72.5), (-52, -68.5), (-55.5, -65.0)]
    with part(car, 'springs_rear'):
        for i, (a, b) in enumerate(ends):
            q = np.linspace(a, b, 30)
            y = arc(q) - 0.28 * i
            half = np.full(30, 1.0)
            half[[0, -1]] = 0.7 if i else 1.0
            add(closed([[(22.2 - h, v, z), (22.2 + h, v, z), (22.2 + h, v - 0.24, z), (22.2 - h, v - 0.24, z)] for h, v, z in zip(half, y, q)]), key='steel', both=True)
        for z, y in (front, back):
            add(rod((21.1, y, z), (23.3, y, z), 0.62), key='steel', both=True)
            add(rod((20.9, y, z), (23.6, y, z), 0.3), key='steel', both=True)
    for x in (20.95, 23.25):
        add(block((x, x + 0.2), (back[1] - 0.5, 17.6), (-84.5, -83.5)), both=True)
    add(rod((20.9, 17.0, -84), (23.6, 17.0, -84), 0.35), both=True)
    with part(car, 'springs_rear'):
        for z in (-47.5, -73.5):
            add(block((21.1, 23.3), (float(arc(z)) - 1.0, float(arc(z)) + 0.1), (z - 0.45, z + 0.45)), both=True)
    add(block((20.7, 23.7), (9.35, 9.65), (-63.4, -57.1)), block((21.2, 23.2), (11.1, 12.7), (-62.0, -58.5)), both=True)
    for x in (20.95, 23.45):
        for z in (-62.1, -58.4):
            add(rod((x, 9.0, z), (x, 14.05, z), 0.24, 8), key='steel', both=True)
        arch = np.linspace(0, math.pi, 9)
        add(tube([(x, 14.05 + 1.85 * math.sin(a), -60.25 + 1.85 * math.cos(a)) for a in arch], 0.24, 8), key='steel', both=True)
    # The shock absorbers lean in from the spring plates to the member over the axle.
    low, high = np.array([19.2, 10.0, -58.2]), np.array([9.6, 25.6, -56.4])
    at = lambda t: low + (high - low) * t
    add(block((18.4, 21.0), (9.35, 9.65), (-59.2, -57.1)), both=True)
    with part(car, 'shocks_rear'):
        add(rod(at(0.06), at(0.55), 1.0, 20), rod(at(0.5), at(0.93), 1.22, 20), both=True)
        add(rod(at(-0.02), at(1.02), 0.3, 10), rod(at(0.0) - [0, 0, 0.6], at(0.0) + [0, 0, 0.6], 0.6), rod(at(1.0) - [0, 0, 0.6], at(1.0) + [0, 0, 0.6], 0.6), key='steel', both=True)
    # The propeller shaft, in two lengths with a bearing between.
    pinion, bearing, joint = np.array([0, 14.0, -50.4]), np.array([0, 12.6, -8.4]), np.array(GEARBOX_JOINT)
    for name, a, b in (('driveshaft_rear', pinion, bearing), ('driveshaft_front', bearing, joint)):
        with part(car, name):
            d = (b - a) / np.linalg.norm(b - a)
            add(rod(a + 2.2 * d, b - 2.4 * d, 1.45, 24))
            for p, w in ((a, 1), (b, -1)):
                if p is bearing and w > 0:
                    continue
                add(rod(p + w * 1.0 * d, p + w * 2.6 * d, 1.1, 20), blob((1.25, 1.25, 1.0), p + w * 0.6 * d, e=(0.7, 0.7), nu=16, nv=10))
                add(rod(p - [1.5, 0, 0], p + [1.5, 0, 0], 0.55), rod(p - [0, 1.5, 0], p + [0, 1.5, 0], 0.55), key='steel')
    add(rod(bearing - [0, 0, 1.5], bearing + [0, 0, 1.5], 2.1, 28))


def front_end(car):
    add = lambda *m, key='chassis', both=False: car.add('running_gear:' + key, *m, both=both)
    for s in (1, -1):
        drum(car, s, TRACK[0], AXLE)
    # The lower arm: two pressed legs from a shaft under the front member out to the kingpin.
    tip, legs = np.array([24.0, 8.9, 60.25]), [np.array([9.6, 11.4, 67.2]), np.array([9.6, 11.4, 53.3])]
    for p in legs:
        d = tip - p
        rows = []
        for t in np.linspace(0, 1, 9):
            q, w, h = p + d * t, 0.75 + 0.5 * math.sin(math.pi * t), 1.0 + 0.5 * math.sin(math.pi * t)
            rows.append([(q[0], q[1] - h / 2, q[2] - w), (q[0], q[1] - h / 2, q[2] + w), (q[0], q[1] + h / 2, q[2] + w), (q[0], q[1] + h / 2, q[2] - w)])
        add(closed(rows), both=True)
    add(slab([(15.2, 57.4), (15.2, 63.1), (18.5, 62.6), (22.6, 61.4), (22.6, 59.1), (18.5, 57.9)], 9.0, 9.35), both=True)
    add(rod((9.6, 11.4, 52.3), (9.6, 11.4, 68.2), 0.6), key='steel', both=True)
    for z in (58.6, 62.6):
        add(block((8.6, 10.6), (11.4, 15.8), (z - 0.8, z + 0.8)), both=True)
    # The coil, from the arm up through the rail into the tower.
    a = np.linspace(0, 2 * math.pi * 6.5, 200)
    with part(car, 'springs_front'):
        add(tube(np.c_[18.0 + 2.1 * np.cos(a), np.linspace(9.7, 21.4, 200), 60.2 + 2.1 * np.sin(a)], 0.31, 8), key='steel', both=True)
    with part(car, 'shocks_front'):
        add(rod((18.0, 8.6, 60.2), (18.0, 22.2, 60.2), 0.95, 18), both=True)
    # The upper arm, its shaft bolted down on the tower, and the kingpin post between the two.
    for z in (56.9, 63.5):
        p, d = np.array([16.9, 24.2, z]), np.array([23.0, 21.8, 60.25 + (z - 60.25) * 0.28]) - np.array([16.9, 24.2, z])
        rows = []
        for t in np.linspace(0, 1, 9):
            q = p + d * t + [0, 0.7 * math.sin(math.pi * t), 0]
            rows.append([(q[0], q[1] - 0.55, q[2] - 0.5), (q[0], q[1] - 0.55, q[2] + 0.5), (q[0], q[1] + 0.45, q[2] + 0.5), (q[0], q[1] + 0.45, q[2] - 0.5)])
        add(closed(rows), both=True)
    add(rod((16.9, 24.2, 56.2), (16.9, 24.2, 64.2), 0.55), rod((23.0, 21.8, 58.9), (23.0, 21.8, 61.6), 0.5), key='steel', both=True)
    add(tube([(23.0, 21.8, 60.25), (22.9, 19.0, 60.25), (23.3, 16.8, 60.25), (23.7, 15.2, 60.25), (23.8, 8.6, 60.25)], 0.72, 16), both=True)
    add(rod((23.8, 11.6, 60.25), (23.8, 16.6, 60.25), 1.25, 20), rod((23.8, WHEEL_Y, 60.25), (26.6, WHEEL_Y, 60.25), 1.1, 20), blob((1.2, 0.8, 1.2), (23.9, 8.8, 60.25), nu=16, nv=10), both=True)
    # Steering: a bell crank on a post under the front member, and a tie rod to each knuckle's arm.
    add(revolve([(0, 9.4), (1.0, 9.4), (1.1, 9.8), (1.1, 13.2), (1.5, 14.6), (2.4, 15.0), (2.4, 15.4), (0, 15.4)], ((0, 0, 58.0), (0, 1.0, 0), (1.0, 0, 0)), 24))
    add(slab([(-2.6, 54.0), (-1.2, 53.2), (1.2, 53.2), (2.6, 54.0), (1.5, 57.0), (1.1, 59.0), (-1.1, 59.0), (-1.5, 57.0)], 9.6, 10.3))
    for s in (1, -1):
        ends = np.array([s * 2.0, 9.4, 54.0]), np.array([s * 20.9, 9.9, 53.9])
        add(rod(*ends, 0.45), *(blob((0.8, 0.75, 0.8), p, nu=14, nv=8) for p in ends))
        add(tube([(s * 23.8, 11.8, 59.4), (s * 22.7, 11.2, 56.6), (s * 20.9, 10.6, 53.9)], 0.55, 12))
    add(tube([(1.6, 10.9, 55.4), (8.0, 11.5, 51.5), (13.4, 12.2, 46.4)], 0.5, 12), blob((0.8, 0.8, 0.8), (1.6, 10.9, 55.4), nu=14, nv=8))
    add(tube([(13.4, 11.6, 46.4), (13.4, 13.5, 45.4), (13.5, 17.4, 44.4)], 0.6, 12))
    add(blob((1.7, 2.0, 2.6), (14.0, 18.2, 43.6), e=(0.6, 0.6), nu=24, nv=14), rod((13.0, 17.6, 44.2), (15.9, 17.6, 44.2), 1.3, 20))


def brackets(car, front_at, rear_at):
    """The bumpers' arms, which come off with them: front_at and rear_at are where each one's back is."""
    for node, (x, y, z), (x1, y1, z1) in (('bumper_front', (17.0, 16.5, 72.6), front_at), ('bumper_rear', (22.2, 17.0, -93.5), rear_at)):
        rows = []
        for t in np.linspace(0, 1, 12):
            k = t * t * (3 - 2 * t)
            p = np.array([x + (x1 - x) * k, y + (y1 - y) * k, z + (z1 - z) * t])
            rows.append([p + [-0.2, -1.1, 0], p + [0.2, -1.1, 0], p + [0.2, 1.1, 0], p + [-0.2, 1.1, 0]])
        car.add(node + ':chassis', closed(rows), both=True)


def build(car):
    trim_cabin(car)
    frame(car)
    pan(car)
    well(car, REAR_WELL, REAR_IN, lambda z: KICK(z))
    lining(car)
    tank(car)
    rear_axle(car)
    front_end(car)
    spots = []
    for node, way, height, x in (('bumper_front', 1, 16.4, 17.5), ('bumper_rear', -1, 18.6, 22.6)):
        p = np.concatenate([(m[0] if isinstance(m, tuple) else m).reshape(-1, 3) for m in car.parts[node + ':chrome']])
        near = p[(np.abs(p[:, 0] - x) < 1.2) & (np.abs(p[:, 1] - height) < 1.6)]
        spots.append((x, height, float(near[:, 2].min() + 0.15 if way > 0 else near[:, 2].max() - 0.15)))
    brackets(car, *spots)
