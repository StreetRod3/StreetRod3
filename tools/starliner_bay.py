"""The 1953 Starliner under the hood: cowl, firewall, fender aprons, radiator and its shroud, battery,
wiper motor, relays and wiring. For tools/starliner_to_glb.py.

Measured from the three engine photos of the Hyman car (reference/cars/53-Studebaker). Their cameras
were solved together from the 232's own castings, which the game has, and the finished body was then
fitted to the fenders' folds in the same photos (measuring/bay/). What the photos show of each piece
is triangulated. The radiator's end is the furthest from the engine and came out a little too far
forward and high for the closed hood, so it is eased back (front()).

The engine, its hoses and the battery's cables are left out: the game puts in whichever engine the
car has. opened() is what tools/starliner_bay_game.py adds for the hood screen: the hood up on its
hinges, its tie rod and prop, and the 232's coil on the cowl.

Inches, in the car's frame: +X the driver's side, +Y up from the ground, +Z the nose.
"""
import math

import numpy as np
import starliner_shape as shape
import starliner_under as under
from challenger_interior import blob, revolve, tube
from scipy.interpolate import CubicSpline, RegularGridInterpolator
from starliner_interior import tiles
from starliner_shape import line
from starliner_under import block, closed, slab

MATERIALS = {
    'gloss': ((0.010, 0.009, 0.009), 0.0, 0.14, 1.0),
    'plated': ((0.46, 0.44, 0.39), 0.9, 0.38, 1.0),
    'cast': ((0.42, 0.42, 0.42), 0.9, 0.40, 1.0),
    'hose': ((0.022, 0.022, 0.023), 0.0, 0.62, 1.0),
    'loom': ((0.016, 0.016, 0.016), 0.0, 0.50, 1.0),
    'ceramic': ((0.60, 0.55, 0.43), 0.0, 0.45, 1.0),
    'braid': ((0.17, 0.14, 0.075), 0.0, 0.85, 1.0),
    'case': ((0.014, 0.014, 0.015), 0.0, 0.48, 1.0),
    'wire_red': ((0.55, 0.060, 0.022), 0.0, 0.8, 1.0),
    'wire_green': ((0.38, 0.42, 0.030), 0.0, 0.8, 1.0),
    'wire_yellow': ((0.62, 0.42, 0.060), 0.0, 0.8, 1.0),
    'core': ((0.030, 0.029, 0.027), 0.4, 0.7, 1.0),
}
WALL_Z = 42.1                   # the firewall
LIP_Y = 34.9                    # the cowl's front edge
BACK_Z = 30.6                   # as far back under the hood's rear edge as the cowl goes
SHELF_IN = 17.9                 # the aprons' inner walls, which come in ahead of the springs
AHEAD = 82.6                    # and their front ends
HOOD_SIDE = None


_LID = []


def lid(x, z):
    """The underside of the closed hood, found from the body's own surface, as its height map does
    not know the nose, which hangs over."""
    if not _LID:
        gx, gz = np.linspace(0, 28, 57), np.linspace(28, 93, 131)
        px, pz = (q.ravel() for q in np.meshgrid(gx, gz, indexing='ij'))
        y, still = np.full(px.shape, 22.0), np.ones(px.shape, bool)
        for step in (0.4, 0.05):
            still[:] = True
            for _ in range(60 if step > 0.1 else 9):
                still &= shape.field(px, y + step, pz) < -0.2
                y = np.where(still, y + step, y)
        _LID.append(RegularGridInterpolator((gx, gz), y.reshape(57, 131), bounds_error=False, fill_value=None))
    x, z = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(z, float))
    return _LID[0](np.stack([x.ravel(), z.ravel()], 1)).reshape(x.shape)


def front(p):
    """Eases a measured point near the radiator back and down, and puts the middle on the centerline."""
    p = np.array(p, float)
    past = np.maximum(p[..., 2] - 66.0, 0)
    p[..., 0] -= 1.35 * np.clip(1 - np.abs(p[..., 0]) / 24.0, 0, 1)
    p[..., 1] -= 0.075 * past
    p[..., 2] -= 0.085 * past
    return p


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def sheet(outline, place, step=0.3):
    """A panel cut from flat stock: its outline in (p, q), and place(p, q) -> where that goes."""
    o = np.asarray(outline, float)
    lo, hi = o.min(0) - step, o.max(0) + step
    n = np.maximum(((hi - lo) / step).astype(int), 2)
    p, q = np.meshgrid(np.linspace(lo[0], hi[0], n[0]), np.linspace(lo[1], hi[1], n[1]), indexing='ij')
    i = np.arange(p.size).reshape(p.shape)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    v, t = np.c_[p.ravel(), q.ravel(), np.zeros(p.size)], np.r_[np.c_[a, b, c], np.c_[a, c, d]]
    (v, t), _ = shape.cut(v, t, shape.inside(v[:, 0], v[:, 1], o))
    return place(v[:, 0], v[:, 1])[t]


def bead(p, q, a, b, wide, high):
    """A rounded rib pressed from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(((p - a[0]) * d[0] + (q - a[1]) * d[1]) / (d @ d), 0, 1)
    r = np.hypot(p - a[0] - t * d[0], q - a[1] - t * d[1]) / (wide / 2)
    return high * np.clip(1 - r ** 2, 0, 1) ** 0.7


def raised(p, q, x0, x1, y0, y1, r, high, soft=0.35):
    """A rounded rectangle pressed out of a panel."""
    dx, dy = np.abs(p - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(q - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    return high * np.clip(0.5 - d / (2 * soft), 0, 1)


def bolt(car, key, at, out, r=0.24, tall=0.2, washer=0.38):
    """A hex head on its washer, standing out along `out`."""
    at, out = np.asarray(at, float), np.asarray(out, float) / np.linalg.norm(out)
    up = np.cross(out, [0.37, 0.81, 0.45])
    up /= np.linalg.norm(up)
    car.add(key, revolve([(washer, 0.0), (washer, 0.05), (0.0, 0.05)], (at, out, up), 14), revolve([(r, 0.05), (r, tall), (r * 0.8, tall + 0.03), (0, tall + 0.03)], (at, out, up), 6))


# ------------------------------------------------------------- the cowl and the firewall

def cowl_y(x, z):
    """From its lip up to the back of the hood, a little below it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    t = np.clip((42.0 - z) / (42.0 - BACK_Z), 0, 1.2)
    high = lid(x, np.full(x.shape, BACK_Z)) - 0.8
    return 35.15 + (high - 35.15) * t ** 0.85


def cowl_x(z):
    """Out to the fender's flange."""
    return fold(np.maximum(z, 30.0))[0] - 0.45


def pressed(x, z, y):
    """The cowl's height with its pressings: raised in the middle, and flatter where the wiper motor's bracket sits."""
    return y + raised(x, z, -18.5, 18.5, 20, 40.9, 2.0, 0.42, 0.3) - raised(x, z, -5.0, 6.5, 38.2, 46, 1.2, 0.35, 0.5)


# Its front edge, from the top around to the firewall.
LIP = [(42.35, 35.06), (42.65, 34.98), (42.85, 34.8), (42.85, 34.55), (42.65, 34.42), (42.3, 34.4), (WALL_Z, 34.3)]


def cowl_sheet(car):
    """As far as the closed hood needs it. cowl_open() is the whole of it."""
    u = np.linspace(-1, 1, 121)
    rows = []
    for q in np.r_[np.linspace(BACK_Z, 41.2, 54), 41.6, 42.0]:
        x, z = u * cowl_x(q), np.full(121, q)
        rows.append(np.c_[x, pressed(x, z, cowl_y(x, z)), z])
    x = u * cowl_x(42.0)
    rows += [np.c_[x, np.full(x.shape, y), np.full(x.shape, q)] for q, y in LIP]
    car.add('paint', tiles(rows))


def cowl_open(car):
    """The cowl as the open hood shows it, in one sheet: back under the panel the wipers are on, and
    out to the fenders, where it turns up in a flange that ends under their skin and runs into the
    aprons at the front. It stays over the tops of the cabin's toe board and side panels."""
    soft = lambda a, b, k: -smin(-a, -b, k)
    ease = lambda t: t * t * (3 - 2 * t)
    past = lambda q, a, r: 0.5 * (q - a + math.hypot(q - a, r))             # how far q is past a, begun gently
    wide = np.linspace(-26, 26, 105)
    back = np.polynomial.Polynomial.fit(wide, lid(np.abs(wide), np.full(105, BACK_Z)) - 0.8, 8)
    u, k = np.linspace(-1, 1, 141), np.linspace(0, 1, 27)
    sheet_rows, flanges = [], {1: [], -1: []}
    for q in np.r_[np.linspace(26.4, 41.2, 75), 41.6, 42.0]:
        side, skin = float(HOOD_SIDE(max(q, 28.0))), float(fold(max(q, BACK_Z))[1])
        near = float(np.clip((q - 38.6) / 3.4, 0, 1))
        def height(x):
            z = np.full(x.shape, float(q))
            over = 38.12 - 0.6 * np.sqrt(np.maximum(q - 33.1, 0) ** 2 + 0.16) + 0.24       # the toe board
            slope = 35.15 + (back(x) - 35.15) * np.clip((42.0 - BACK_Z - past(q, BACK_Z, 1.5)) / (42.0 - BACK_Z), 0, 1) ** 0.85
            return pressed(x, z, soft(slope, np.full(x.shape, over), 0.3))
        # The flange: up from `foot` to `top`, level over the side panel, and on down under the skin.
        top = min(26.25, side - 0.45)
        foot = top - 1.9 + 1.87 * ease(near)
        under_skin = skin - 0.55
        crest = float(soft(np.array(under_skin), 38.07 - 0.9 * max(q - 38.6, 0) ** 2 / (abs(q - 38.6) + 0.6), 0.1))
        x = u * foot
        sheet_rows.append(np.c_[x, height(x), np.full(141, q)])
        seam = side - 0.22              # the dark edge the hood shuts on
        fx = np.r_[np.linspace(foot, top, 17), np.linspace(max(top + 0.02, min(26.48, seam - 0.06)), seam, 6), np.linspace(seam + 0.05, side + 0.6, 4)]
        rise = ease(np.clip((fx - foot) / (top - foot), 0, 1))
        fy = height(fx) * (1 - rise) + crest * rise
        fy[17:] += (under_skin - crest) * ease(np.clip((fx[17:] - fx[17]) / (seam - fx[17]), 0, 1))
        # At the front it is the apron's own edge.
        ex, ey = float(fold(q)[0]), float(fold(q)[1])
        base = float(height(np.array([foot]))[0])
        h = base + (ey - 0.42 - base) * k
        edge = ex - np.interp(ey - h, [0, 0.25, 1.0, 1.75, 1.95, 2.2, 3.0], [0, 0.10, 0.35, 0.50, 0.62, 0.58, 0.68])
        m = ease(near)
        px, py = fx * (1 - m) + edge * m, fy * (1 - m) + h * m
        px[0], py[0] = foot, base
        px, py = np.r_[px, side + 0.6], np.r_[py, min(py[-1], under_skin)]          # closed under the skin
        for s in (1, -1):
            flanges[s].append(np.c_[s * px, py, np.full(28, q)][::s])
    for s in (1, -1):           # and goes on behind it
        for q, out in ((42.2, 0.05), (43.0, 0.06)):
            ex, ey = (float(w) for w in fold(q))
            lap = flanges[s][-1].copy()
            lap[:, 0] = s * (ex - np.interp(ey - lap[:, 1], [0, 0.25, 1.0, 1.75, 1.95, 2.2, 3.0], [0, 0.10, 0.35, 0.50, 0.62, 0.58, 0.68]) + out)
            lap[:, 2] = q
            lap[-1 if s > 0 else 0, 0] = s * (ex + 0.44)
            flanges[s].append(lap)
    reach = u * 25.95
    front = [sheet_rows[-1]] + [np.c_[reach, np.full(141, y), np.full(141, q)] for q, y in LIP]
    tris = [tiles(sheet_rows), tiles(front), *(tiles(f) for f in flanges.values())]
    car.add('paint', np.concatenate(tris))


def cowl(car):
    cowl_sheet(car)
    # The hood's rubber, and the seam behind it.
    for q, r, key in ((37.4, 0.24, 'rubber'), (35.7, 0.13, 'plated'), (35.45, 0.12, 'rubber')):
        x = np.linspace(-21.5, 21.5, 60)
        back = q + 0.0016 * x ** 2
        car.add(key, tube(np.c_[x, cowl_y(x, back) + 0.42 * (np.abs(x) < 18.5) + 0.05, back], r, 8))
    # The body number's plate, screwed on at the passenger's side.
    at = lambda p, q: np.c_[p, cowl_y(p, q) + 0.47, q]
    car.add('paint', sheet([(-17.3, 38.7), (-12.6, 38.7), (-12.6, 40.5), (-17.3, 40.5)], at, 0.4))
    for x in (-16.9, -13.0):
        bolt(car, 'paint', at(np.array([x]), np.array([39.6]))[0], (0, 1, 0.45), 0.13, 0.1, 0.16)
    # A thin wire along the lip, in two painted clips.
    x = np.linspace(-21.0, -4.0, 30)
    car.add('loom', tube(np.c_[x, 35.16 + 0.05 * np.sin(x * 0.8), np.full(30, 42.45)], 0.07, 6))
    for x in (-15.0, -7.6):
        car.add('paint', closed([[(x + s - 0.25, y, z), (x + s + 0.25, y, z), (x + s + 0.25, y + 0.05, z + 0.02), (x + s - 0.25, y + 0.05, z + 0.02)] for s, y, z in ((0, 35.35, 41.5), (0.1, 35.3, 42.4), (0.15, 35.05, 42.95), (0.2, 34.5, 43.05))]))


def wall_bottom(x):
    """Where the firewall meets the floor, or the aprons outside it."""
    x = np.asarray(x, float)
    return np.where(np.abs(x) < SHELF_IN + 0.1, under.pan_y(x, np.full(x.shape, 40.3)), shelf(np.abs(x), np.full(x.shape, WALL_Z), x) - 0.4)


def firewall(car):
    u, v = np.meshgrid(np.linspace(-23.2, 23.2, 211), np.linspace(0, 1, 74))
    low = wall_bottom(u)
    y = low + (34.4 - low) * v
    z = WALL_Z - 1.8 * np.clip((27.0 - y) / 3.5, 0, 1) ** 1.6 * (np.abs(u) < SHELF_IN + 0.1)
    # Its pressings: two wide panels, the ribs inside them, and round seats for what goes through.
    z = z + raised(u, y, 2.4, 17.2, 20.0, 31.6, 2.2, 0.55, 0.5) + raised(u, y, 7.0, 15.0, 22.0, 30.2, 2.6, 0.40, 0.5)
    z = z + raised(u, y, -16.6, -2.4, 20.0, 31.9, 2.2, 0.55, 0.5) - raised(u, y, -9.8, -4.4, 27.6, 31.0, 1.2, 0.35, 0.4)
    for x, h, r in ((11.0, 26.6, 1.5), (-7.2, 30.1, 1.6)):
        z = z + raised(u, y, x - r, x + r, h - r, h + r, r, 0.25, 0.25)
    car.add('paint', tiles(np.stack([u, y, z], -1)))
    out = (0, 0, 1.0)
    for x, h, r in ((6.1, 33.0, 0.62), (-7.2, 30.1, 1.1), (-12.0, 33.3, 0.5)):       # grommets
        car.add('rubber', revolve([(r, 0.0), (r, 0.18), (r * 0.8, 0.30), (r * 0.45, 0.30), (r * 0.45, 0.1), (0, 0.1)], ((x, h, WALL_Z + (0.35 if h > 32 else 0.2)), out, (0, 1.0, 0)), 24))
    for x, h in ((5.6, 30.4), (13.8, 33.1), (-4.6, 33.4), (-10.0, 27.9), (-13.4, 27.9)):
        bolt(car, 'plated' if x < 8 else 'paint', (x, h, WALL_Z + (0.55 if h < 31.5 else 0.0)), out)
    bolt(car, 'plated', (11.0, 26.6, WALL_Z + 1.15), out, 0.5, 0.5, 0.75)
    # The throttle's bell crank on its bracket.
    car.add('plated', block((7.5, 8.9), (26.4, 28.3), (WALL_Z + 0.9, WALL_Z + 1.05)), block((8.1, 8.25), (26.7, 29.0), (WALL_Z + 0.9, WALL_Z + 2.3)),
            tube([(8.0, 27.6, WALL_Z + 2.0), (9.6, 27.9, WALL_Z + 2.0)], 0.2, 10), tube([(9.4, 27.9, WALL_Z + 2.0), (9.5, 26.6, WALL_Z + 2.0)], 0.14, 8))
    bolt(car, 'plated', (7.9, 26.8, WALL_Z + 1.05), out, 0.18, 0.14, 0.26)
    # The harness across it, and its clips.
    run = [(6.1, 33.0, 42.5), (7.0, 33.2, 43.1), (9.0, 33.4, 43.0), (11.5, 33.0, 42.9), (14.0, 31.9, 42.9), (16.5, 30.6, 43.2)]
    car.add('loom', tube(spline(run, 40), 0.24, 10))
    for x, h in ((10.0, 33.3), (14.9, 31.5)):
        car.add('plated', block((x - 0.28, x + 0.28), (h - 0.35, h + 1.1), (WALL_Z + 0.02, WALL_Z + 0.1)), tube([(x - 0.28, h, 42.95), (x + 0.28, h, 42.95)], 0.33, 12))
        bolt(car, 'plated', (x, h + 0.75, WALL_Z + 0.1), out, 0.17, 0.13, 0.22)


def spline(points, n):
    p = np.asarray(points, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return CubicSpline(t, p)(np.linspace(0, t[-1], n))


# ---------------------------------------------------------------------------- the aprons

def fold(z):
    """The edge of the fender's top, where it turns down into the bay."""
    z = np.asarray(z, float)
    x = HOOD_SIDE(z) + 0.16
    return x, shape.top(x.ravel(), z.ravel()).reshape(x.shape) - 0.06


def top_edge(z):
    """Where the apron hangs from: the fold, held under the hood at the nose, and how much of the
    flange's depth there is."""
    fx, fy = fold(np.minimum(z, 80.0))
    fy = np.minimum(fy, lid(fx - 0.6, z) - np.clip((z - 77.0) / 2, 0, 1) * 0.5 + 0.14)
    return fx, fy, np.clip((80.5 - z) / 3.0, 0.25, 1)


# Across the top of the apron, from the flange in to the edge: how high it is.
SHELF = line((14.5, 25.0), (16.0, 25.8), (18.3, 27.0), (20.0, 27.9), (21.4, 29.1), (22.3, 30.5), (23.0, 32.0), (24.5, 34.5))


def inner(z):
    return SHELF_IN - 2.1 * np.clip((np.asarray(z, float) - 65.5) / 5.5, 0, 1) ** 1.3


def shelf(x, z, side=1.0):
    """The apron's top, at x out from the middle. On the driver's side it is let down for the battery."""
    x, z, side = np.broadcast_arrays(*(np.asarray(q, float) for q in (x, z, side)))
    fx, fy = fold(np.clip(z, 30, 80))
    y = SHELF(x - (fx - 24.6) * np.clip((x - 18) / 6, 0, 1.2)) + 0.25 * (fy - 36.6)
    sunk = np.clip((z - 45.0) / 1.5, 0, 1) * np.clip((64.0 - z) / 1.8, 0, 1) * (side > 0)
    flat = 27.5 + 6.0 * np.clip((x - 23.1) / 0.8, 0, 1)
    y = y * (1 - sunk) + np.minimum(y, flat) * sunk
    # The hollow ahead of the wheel, and the rib that runs down in front of it.
    y = y - 2.0 * np.exp(-((z - 75.3) / 2.6) ** 4) * np.exp(-((x - 21.6) / 1.6) ** 4)
    rib = 66.0 + (22.3 - x) * 0.85
    return y + 0.95 * np.clip(1.25 - 1.25 * ((z - rib) / 1.05) ** 4, 0, 1) * np.clip((23.2 - x) / 1.4, 0, 1)


def aprons(car):
    z = np.r_[np.linspace(WALL_Z, 57.0, 45), np.linspace(57.4, 73.0, 70), np.linspace(73.4, AHEAD, 30)]
    low = np.maximum(under.RAIL_TOP(z), 11.9)
    for side in (1, -1):
        fx, fy, drop = top_edge(z)
        # Down from the fold, in under a step, then across the apron's top.
        lines = [(fx, fy), (fx - 0.10, fy - 0.25), (fx - 0.35, fy - 1.0), (fx - 0.50, fy - 1.75 * drop), (fx - 0.62, fy - 1.95 * drop), (fx - 0.58, fy - 2.2 * drop)]
        edge = fx - 1.0
        for k in np.linspace(0, 1, 60):
            x = edge + (inner(z) + 0.75 - edge) * k
            y = shelf(x, z, side)
            lines.append((x, np.minimum(y, fy - 2.45 * drop - 1.0 * k)))
        x1, y1 = lines[-1]
        for a in np.linspace(0, math.pi / 2, 7)[1:]:
            lines.append((x1 - 0.75 * math.sin(a), y1 - 0.75 * (1 - math.cos(a))))
        grid = np.array([np.c_[x * side, y, z] for x, y in lines])
        car.add('paint', tiles(grid))
        y1 = lines[-1][1]
        wall = np.array([np.c_[(inner(z) - 0.35 * np.sin(k * math.pi)) * side, y1 + (low - y1) * k, z] for k in np.linspace(0, 1, 26)])
        tris = tiles(wall)
        c = tris.mean(1)
        # Open round the spring and the arms.
        keep = ~((c[:, 2] > 56.0) & (c[:, 2] < 64.6) & (c[:, 1] < 25.0))
        car.add('paint', tris[keep])
        # Their undersides, where no wheel housing is below.
        for part in (grid, wall):
            under_side = tiles(part + np.array([0.14 * side, -0.14, 0]))
            c = under_side.mean(1)
            car.add('undercoat', under_side[((c[:, 2] > 77.0) | (c[:, 2] < 44.0)) & ~((c[:, 2] > 56) & (c[:, 2] < 64.6) & (c[:, 1] < 25))])
        # The wheel housing under it.
        housing(car, side)
        # Plugs along the flange, and the hood spring's hook.
        for q in (45.0, 54.0, 63.4, 72.0):
            f = np.array([float(w) for w in fold(q)])
            car.add('rubber', revolve([(0.0, 0.22), (0.25, 0.2), (0.42, 0.08), (0.45, -0.02)], ((side * (f[0] - 0.33), f[1] - 0.85, q), (-side * 0.95, 0.3, 0), (0, 0, 1.0)), 16))
    bulkhead(car)


def housing(car, side):
    """The front wheel housing: the arch, held down toward the middle to fit under the apron."""
    o = under.FRONT_WELL
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]
    s = np.linspace(0, t[-1], 110)
    z, y = (line(*zip(t, c))(s) for c in o.T)
    out = under.skin_x(z, y)
    fx, fy, drop = top_edge(z)
    edge = fx - 1.0
    rows = []
    for k in np.linspace(0, 1, 110):
        x = out + (inner(z) + 0.18 - out) * k
        far = np.clip((edge - x) / (edge - inner(z) - 0.75), 0, 1)          # as far in as the apron's own line there
        cap = np.minimum(np.where(x < fx - 0.35, shelf(np.minimum(x, edge) - 0.22, z, side), 99.0), fy - 2.45 * drop - far) - 0.3
        rows.append(np.c_[x * side, np.minimum(y, cap), z])
    car.add('undercoat', tiles(rows))
    edge = rows[-1]
    low = np.maximum(under.RAIL_TOP(edge[:, 2]), 11.9)
    edge, low = edge[edge[:, 1] > low], low[edge[:, 1] > low]
    k = np.linspace(0, 1, 40)[:, None]
    tris = tiles(np.stack([np.broadcast_to(edge[:, 0], (40, len(edge))), edge[:, 1] + (low - edge[:, 1]) * k, np.broadcast_to(edge[:, 2], (40, len(edge)))], -1))
    c = tris.mean(1)
    car.add('undercoat', tris[~((c[:, 2] > 56.0) & (c[:, 2] < 64.6) & (c[:, 1] < 25.0))])


def bulkhead(car):
    """Closes the fenders off ahead of the aprons, beside the radiator."""
    x = np.linspace(14.0, 22.0, 24)
    top = np.minimum(shelf(x, np.full(24, AHEAD - 0.5), -1.0) + 0.1, lid(x, np.full(24, AHEAD)) - 0.9)
    rows = [np.c_[x, 15.5 + (top - 15.5) * k, np.full(24, AHEAD - 0.1)] for k in np.linspace(0, 1, 20)]
    rows += [np.c_[x, top, np.full(24, AHEAD + 0.5)], np.c_[x, top - 0.6, np.full(24, AHEAD + 0.5)]]
    car.add('paint', tiles(rows), both=True)


# ------------------------------------------------------------- the radiator and its shroud

TANK_Z = (79.3, 81.6)
TANK = line((0, 32.4), (5.8, 32.2), (7.6, 31.55), (8.5, 31.0), (10.6, 29.7), (12.0, 28.8))      # its top, out from the middle


def radiator(car):
    key = 'radiator:'
    z0, z1 = TANK_Z
    x = np.r_[-12.0, np.linspace(-11.95, 11.95, 120), 12.0]
    top = TANK(np.abs(x))
    # Two dimples in the top, and the front edge scalloped for its bolts.
    dent = sum(bead(x, np.zeros(x.shape), (c, -0.01), (c, 0.01), 0.9, 1.0) for c in (-3.1, 3.1))
    bite = sum(np.clip(1 - ((x - c) / 1.0) ** 2, 0, 1) for c in (-9.6, -5.2, 0.0, 5.2, 9.6))
    foot = 27.4
    rows = []
    for z, d in ((z0, None), (z0, 0.35), (z0 + 0.1, 0.1), (z0 + 0.35, 0.0), (z0 + 0.7, 0.0), (z0 + 0.95, -1), (z0 + 1.55, -1), (z0 + 1.7, 0.0), (z1 - 0.35, 0.0), (z1 - 0.1, 0.1), (z1, 0.35), (z1, None)):
        y = np.full(x.shape, foot) if d is None else top + 0.16 * dent if d == -1 else top - d
        q = np.full(x.shape, z) - (0.28 * bite if z > z1 - 0.2 else 0)
        rows.append(np.c_[x, y, q])
    car.add(key + 'gloss', tiles(rows), closed([[(s * 12.0, foot, z0), (s * 12.0, 28.8, z0), (s * 12.0, 28.8, z1), (s * 12.0, foot, z1)] for s in (1, 1.002)]), closed([[(s * 12.0, foot, z0), (s * 12.0, 28.8, z0), (s * 12.0, 28.8, z1), (s * 12.0, foot, z1)] for s in (-1, -1.002)]))
    # The core, its fins as fine ridges, and the bottom tank.
    u = np.linspace(-11.8, 11.8, 237)
    for z, s in ((z0 + 0.15, -1), (z1 - 0.15, 1)):
        ridge = 0.07 * s * (np.arange(237) % 2)
        car.add(key + 'core', tiles([np.c_[u, np.full(237, y), z + ridge] for y in np.linspace(foot, 16.4, 24)]))
    car.add(key + 'gloss', block((-12.0, 12.0), (14.0, 16.4), (z0, z1)))
    # Filler neck and cap.
    at, up, ahead = (0.0, 32.1, 80.55), (0, 1.0, 0), (1.0, 0, 0)
    car.add(key + 'gloss', revolve([(1.75, 0.0), (1.55, 0.35), (1.2, 0.5), (1.2, 0.95)], (at, up, ahead), 36))
    a = np.linspace(0, 2 * math.pi, 73)[:-1]
    ear = 1.38 + 0.52 * np.exp(-(np.sin(a) / 0.30) ** 2)
    ring = lambda k, y: np.c_[at[0] + k * ear * np.cos(a), np.full(72, at[1] + y), at[2] + k * np.minimum(ear, 1.45) * np.sin(a)]
    disc = lambda r, y: np.c_[at[0] + r * np.cos(a), np.full(72, at[1] + y), at[2] + r * np.sin(a)]
    car.add(key + 'cast', tiles([ring(0.97, 0.92), ring(1.0, 1.0), ring(1.0, 1.12), ring(0.95, 1.18), disc(1.15, 1.2), disc(0.80, 1.22), disc(0.74, 1.30), disc(0.62, 1.30), disc(0.5, 1.23), disc(0.24, 1.23)], True))
    car.add(key + 'gold', revolve([(0.24, 1.22), (0.22, 1.29), (0.0, 1.32)], (at, up, ahead), 20))
    # The hose necks, both on the driver's side, and the one below.
    for p, d, r in (((8.6, 29.4, z0 + 0.3), (0.12, 0.05, -1.0), 0.86), ((-7.0, 15.2, z0 + 0.2), (0, 0, -1.0), 0.86)):
        d = np.array(d) / np.linalg.norm(d)
        car.add(key + 'gloss', revolve([(r, -0.5), (r, 1.3), (r + 0.08, 1.38), (r + 0.06, 1.5), (r - 0.1, 1.5), (r - 0.1, 0.0)], (np.array(p), d, np.cross(d, [1.0, 0, 0])), 28))
    # The support round it, bolted to the frame and the aprons.
    for s in (1, -1):
        car.add(key + 'gloss', closed([[(s * 12.1, y, z0 - 0.1), (s * w, y, z0 - 0.1), (s * w, y, z1 + 0.3), (s * 12.1, y, z1 + 0.3)] for y, w in ((27.6, 14.0), (26.8, 14.4), (18.0, 14.4), (13.4, 14.0))]))
        for y in (27.0, 25.6, 22.5):
            bolt(car, key + 'plated', (s * 13.5, y, z0 - 0.1), (0, 0, -1), 0.2, 0.15, 0.3)
    car.add(key + 'gloss', block((-14.0, 14.0), (12.9, 14.0), (z0 - 0.1, z1 + 0.3)))


# The shroud's face, from in front: (x, how far up the slope from its lower edge).
FACE = [(-11.3, 0.9), (-9.3, 3.5), (-7.2, 6.3), (-5.3, 7.95), (-3.1, 8.8), (-1.1, 9.15), (1.1, 9.15), (3.0, 8.75), (5.2, 7.7), (7.1, 6.2), (8.5, 4.3), (8.6, 3.2), (7.6, 1.4), (7.0, 0.0), (-11.3, 0.0)]


def shroud(car):
    key = 'radiator:gloss'
    low = front([1.0, 31.55, 80.25])
    high = front([1.0, 38.05, 73.4])
    way = high - low
    way[0] = 0
    way /= np.linalg.norm(way)
    out = np.array([0, -way[2], way[1]])
    out *= np.sign(out[2])
    base = np.array([0, low[1], low[2]])
    place = lambda p, q, d=0.0: base + np.outer(p, [1.0, 0, 0]) + np.outer(q, way) + np.outer(np.broadcast_to(d, np.shape(p)), out)
    face = lambda p, q: place(p, q, bead(p, q, (0.1, 5.0), (0.1, 8.5), 0.95, 0.26) + sum(bead(p, q, (a, h), (b, h), 0.55, -0.24) for a, b, h in ((-7.3, -0.75, 4.55), (0.95, 7.6, 4.55), (-9.8, -1.2, 1.7), (1.4, 6.9, 1.7))))
    car.add(key, sheet(FACE, face, 0.16))
    # Back from its edge over the fan: straight back at the top, and further round the sides.
    rim = np.array(FACE[:-1], float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(rim, axis=0).T))]
    s = np.linspace(0, t[-1], 120)
    rim = np.c_[np.interp(s, t, rim[:, 0]), np.interp(s, t, rim[:, 1])]
    for _ in range(3):
        rim[1:-1] = 0.25 * rim[:-2] + 0.5 * rim[1:-1] + 0.25 * rim[2:]
    a = place(rim[:, 0], rim[:, 1])
    back = a.copy()
    back[:, 2] = np.minimum(70.1 + 0.28 * (high[1] - a[:, 1]), a[:, 2] - 2.4)
    back[:, 0] += 0.8 * np.sign(rim[:, 0]) * np.clip(np.abs(rim[:, 0]) / 8, 0, 1)
    rows = [a + (back - a) * k for k in np.linspace(0, 1, 9)]
    car.add(key, tiles(rows), tiles([rows[-1], rows[-1] * [0.97, 1, 1] - [0, 0.18, 0]]))
    # A second piece laps over the top of the band.
    pick = (rim[:, 1] > 6.1)
    rise = np.array([0, 0.09, 0])
    p, q = a[pick] + rise - [0, 0, 0.25], back[pick] + rise - [0, 0, 0.5]
    p[:, 0] *= 1.012
    q[:, 0] *= 1.012
    car.add(key, tiles([p - [0, 0.09, 0], p, p + (q - p) * 0.5, q, q - [0, 0.09, 0]]))
    # Down either side of the core to the bottom.
    for end, s in ((a[0], -1), (a[-1], 1)):
        b = back[0] if s < 0 else back[-1]
        foot = [(end[0], 17.0, TANK_Z[0] - 0.1), (b[0], 17.0, b[2] + 1.6)]
        car.add(key, tiles([[end, b], [(end[0], end[1] - 1.5, TANK_Z[0] - 0.1), (b[0], b[1] - 2.0, b[2] + 0.3)], foot]))
    # Under the face's lower edge, back to the tank.
    x = np.linspace(-11.3, 7.0, 40)
    lower = place(x, np.zeros(40))
    car.add(key, tiles([lower, lower - [0, 0.5, 0] + [0, 0, 0.1], np.c_[x, np.full(40, 27.8), np.full(40, TANK_Z[0] - 0.05)]]))
    # Its bracket to the driver's side, with two bolts.
    at = place(np.array([8.45]), np.array([4.3]))[0]
    side = np.array([0.9, 0.35, -0.25]) / np.linalg.norm([0.9, 0.35, -0.25])
    car.add(key, closed([[at + np.array([0.12 + 0.35 * k, 0.5 - 0.35 * k, -0.2 - 2.9 * k]), at + np.array([0.20 + 0.35 * k, -0.9 - 0.35 * k, -0.2 - 2.9 * k]), at + np.array([0.28 + 0.35 * k, -0.9 - 0.35 * k, -0.2 - 2.9 * k]), at + np.array([0.20 + 0.35 * k, 0.5 - 0.35 * k, -0.2 - 2.9 * k])] for k in np.linspace(0, 1, 4)]))
    for k in (0.25, 0.65):
        bolt(car, key, at + np.array([0.26 + 0.35 * k, -0.2 - 0.35 * k, -0.2 - 2.9 * k]), side, 0.26, 0.24, 0.42)
    for x in (-5.2, 4.3):           # two clips low on the face
        car.add(key, closed([[place(np.array([x + d]), np.array([h]), c)[0] for d, h in ((-0.4, 0.15), (0.4, 0.15), (0.4, 0.95), (-0.4, 0.95))] for c in (0.0, 0.09)]))
    terminals(car, place, out)


def terminals(car, place, out):
    """The strip the lamps' wires meet on, and the wires down to the harness behind the tank."""
    at = lambda x, h, d: place(np.array([x]), np.array([h]), d)[0]
    bar = lambda x0, x1, h0, h1, d0, d1: closed([[at(x, h, d) for h, d in ((h0, d0), (h1, d0), (h1, d1), (h0, d1))] for x in (x0, x1)])
    mid, h = 0.05, 3.25
    car.add('radiator:ceramic', bar(mid - 2.65, mid + 2.65, h - 0.45, h + 0.45, 0.02, 0.16))
    for i in range(5):
        x = mid - 1.55 + 0.775 * i
        car.add('radiator:ceramic', bar(x - 0.37, x + 0.37, h - 0.33, h + 0.45, 0.16, 0.34))
        car.add('radiator:plated', bar(x - 0.28, x + 0.28, h - 0.40, h + 0.16, 0.34, 0.39))
        bolt(car, 'radiator:plated', at(x, h - 0.12, 0.39), out, 0.17, 0.2, 0.22)
    for s in (-1, 1):
        bolt(car, 'radiator:plated', at(mid + 2.35 * s, h, 0.16), out, 0.2, 0.16, 0.28)
    colors = ('wire_red', 'wire_red', 'loom', 'loom', 'wire_green', 'wire_green', 'wire_yellow', 'wire_green', 'wire_yellow', 'wire_yellow')
    for i, color in enumerate(colors):
        x = mid - 1.55 + 0.775 * (i // 2) + (0.16 if i % 2 else -0.16)
        end = -2.9 + 0.38 * i * (0.9 if i % 2 else 1.1)
        a, b = at(x, h - 0.35, 0.45), at(x + 0.05, h - 1.3, 0.75 + 0.1 * (i % 3))
        c = at(0.5 * (x + end), h - 2.5, 1.0 + 0.14 * (i % 4))
        z = np.array([end, 30.2, TANK_Z[0] - 0.55])
        run = spline([a, b, c, z], 26)
        car.add('radiator:loom', tube(run[:10], 0.13, 8))
        car.add('radiator:' + color, tube(run[8:], 0.085, 8))


# --------------------------------------------------------------------- what is bolted in

def battery(car):
    """A six-volt one in its frame, with the cables' posts bare."""
    x0, x1, z0, z1, y0, y1 = 15.1, 22.7, 46.9, 56.0, 27.75, 34.6
    key = 'battery:'
    r = 0.25
    ring = lambda g, y: np.array([(x0 - g + r, y, z0 - g), (x1 + g - r, y, z0 - g), (x1 + g, y, z0 - g + r), (x1 + g, y, z1 + g - r), (x1 + g - r, y, z1 + g), (x0 - g + r, y, z1 + g), (x0 - g, y, z1 + g - r), (x0 - g, y, z0 - g + r)])
    car.add(key + 'case', closed([ring(g, y) for g, y in ((-0.12, y0), (-0.05, y0 + 0.2), (0.0, y1 - 1.1), (0.0, y1 - 0.45), (-0.12, y1 - 0.25))]))
    # Ribs down the sides.
    for z in np.linspace(z0 + 0.5, z1 - 0.5, 31):
        if not 49.3 < z < 53.6:
            car.add(key + 'case', block((x0 - 0.06, x0 + 0.02), (y0 + 0.5, y1 - 1.3), (z - 0.06, z + 0.06)))
    for x in np.linspace(x0 + 0.5, x1 - 0.5, 27):
        car.add(key + 'case', block((x - 0.06, x + 0.06), (y0 + 0.5, y1 - 1.6), (z1 - 0.02, z1 + 0.06)))
    # The frame that holds it: an angle all round the top, on two long studs.
    car.add(key + 'gloss', closed([ring(0.16, y1 - 0.6), ring(0.2, y1 - 0.55), ring(0.2, y1 + 0.02), ring(0.12, y1 + 0.1), ring(-0.35, y1 + 0.1), ring(-0.4, y1 + 0.02), ring(-0.4, y1 - 0.2)])[:-16])
    for x, z in ((x0 + 3.8, z1 + 0.45), (x0 + 3.8, z0 - 0.45)):
        car.add(key + 'plated', tube([(x, y1 - 0.9, z), (x, y1 + 1.0, z)], 0.13, 10), blob((0.42, 0.14, 0.14), np.array([x, y1 + 0.38, z]), e=(0.7, 0.7), nu=12, nv=8), blob((0.14, 0.36, 0.14), np.array([x + 0.34, y1 + 0.58, z]), e=(0.7, 0.7), nu=10, nv=8), blob((0.14, 0.36, 0.14), np.array([x - 0.34, y1 + 0.58, z]), e=(0.7, 0.7), nu=10, nv=8))
        car.add(key + 'gloss', block((x - 0.45, x + 0.45), (y1 + 0.02, y1 + 0.2), (z - 0.42, z + 0.42)))
    up, ahead = (0, 1.0, 0), (1.0, 0, 0)
    for z in (z0 + 1.7, 0.5 * (z0 + z1), z1 - 1.7):          # its caps
        car.add(key + 'case', revolve([(0.62, 0.0), (0.62, 0.3), (0.5, 0.42), (0.0, 0.42)], ((x0 + 5.4, y1 - 0.25, z), up, ahead), 24))
    for z in (z0 + 1.3, z1 - 1.3):          # and posts
        car.add(key + 'plated', revolve([(0.62, 0.0), (0.58, 0.1), (0.36, 0.14), (0.32, 0.72), (0.0, 0.72)], ((x0 + 2.2, y1 - 0.25, z), up, ahead), 24))
    car.add(key + 'gloss', closed([[(x0 + 0.1, y0 + 0.2, z1 + 0.1 + g), (x0 + 3.2, y1 - 2.6, z1 + 0.1 + g), (x1 - 0.5, y1 - 2.0, z1 + 0.1 + g), (x1 - 0.5, y1 - 2.7, z1 + 0.1 + g), (x0 + 4.2, y1 - 3.3, z1 + 0.1 + g), (x0 + 1.4, y0 + 0.2, z1 + 0.1 + g)] for g in (0.0, 0.14)]))
    # Its tray, on the apron.
    car.add(key + 'gloss', block((x0 - 0.5, x1 + 0.2), (y0 - 0.18, y0), (z0 - 0.7, z1 + 0.7)), block((x0 - 0.55, x0 - 0.45), (y0 - 0.9, y0 + 0.5), (z0 - 0.7, z1 + 0.7)))
    for z in (48.3, 54.6):
        car.add(key + 'gloss', closed([[(x0 - 0.5, 27.6, z - 0.7), (x0 - 0.5, 27.6, z + 0.7), (x0 - 0.5, 26.9, z + 0.7), (x0 - 0.5, 26.9, z - 0.7)], [(SHELF_IN + 0.2, 27.0, z - 0.6), (SHELF_IN + 0.2, 27.0, z + 0.6), (SHELF_IN + 0.2, 25.0, z + 0.6), (SHELF_IN + 0.2, 25.0, z - 0.6)]]))


def starter_switch(car):
    """The starter's switch, on the driver's apron ahead of the battery."""
    at, along = np.array([20.9, 30.2, 60.1]), np.array([0.72, 0.28, 0.63])
    along /= np.linalg.norm(along)
    up = np.cross(along, [0, 0, 1.0])
    up /= np.linalg.norm(up)
    car.add('case', revolve([(0.0, -1.2), (1.1, -1.2), (1.15, -1.1), (1.15, 1.0)], (at, along, up), 30))
    car.add('plated', revolve([(1.17, 0.8), (1.2, 1.05), (1.05, 1.1), (0.35, 1.1), (0.3, 1.2), (0.0, 1.2)], (at, along, up), 30))
    for s in (-1, 1):
        p = at - 0.7 * along + s * 0.55 * np.cross(along, up) - 0.9 * up
        car.add('plated', tube([p, p - 0.55 * up], 0.16, 10))
    car.add('plated', slab([(20.2, 58.9), (22.3, 60.2), (21.8, 61.9), (19.9, 60.8)], 28.75, 28.87), slab([(20.2, 58.9), (20.4, 59.0), (20.1, 60.9), (19.9, 60.8)], 27.4, 28.8), slab([(22.1, 60.1), (22.3, 60.2), (21.8, 61.9), (21.6, 61.8)], 27.4, 28.8))
    bolt(car, 'plated', (21.7, 28.87, 61.2), (-0.3, 1, 0), 0.2, 0.15, 0.3)


def fittings(car):
    starter_switch(car)
    # Boxes on the radiator's support: the voltage regulator and the lamps' relay.
    def box(x, y, z, w, h, d, turn, key='cast'):
        c, s = math.cos(turn), math.sin(turn)
        ring = lambda g, q: [(x + c * a + s * b, y + q, z - s * a + c * b) for a, b in ((-w / 2 + g, -d / 2 + g), (w / 2 - g, -d / 2 + g), (w / 2 - g, d / 2 - g), (-w / 2 + g, d / 2 - g))]
        car.add(key, closed([ring(0, 0), ring(0, h - 0.15), ring(0.15, h)]))
        car.add('plated', closed([ring(-0.55, -0.12), ring(-0.55, -0.02)]))
        for a, b in ((-1, -1), (1, 1)):
            q = np.array([x + c * a * (w / 2 + 0.3) + s * b * (d / 2 + 0.3), y - 0.02, z - s * a * (w / 2 + 0.3) + c * b * (d / 2 + 0.3)])
            bolt(car, 'plated', q, (0, 1, 0), 0.2, 0.16, 0.3)
    box(13.6, 29.2, 76.6, 1.9, 1.7, 2.6, 0.5)
    box(-15.9, 28.9, 76.9, 3.4, 1.9, 2.5, 0.25)
    for s, w in ((1, 15.6), (-1, 18.4)):         # the shelves they stand on, out from the support
        car.add('gloss', closed([[(s * 12.2, y, 75.0), (s * w, y, 74.8), (s * w, y, 78.6), (s * 12.2, y, 79.6)] for y in (28.7 if s < 0 else 29.0, 28.8 if s < 0 else 29.1)]))
    wiper(car)
    hinges(car)
    looms(car)


def wiper(car):
    """The wiper motor, lying across the cowl on its bracket."""
    car.add('gloss', slab([(-3.5, 40.6), (-3.1, 41.5), (-1.0, 42.3), (2.6, 42.9), (2.8, 41.6), (1.6, 39.8), (-1.0, 39.5), (-3.0, 39.8)], 35.75, 35.9))
    up = (0, 0.9, 0.44)
    bolt(car, 'plated', (-2.7, 35.9, 40.6), up, 0.22, 0.16, 0.34)
    car.add('gloss', block((-1.0, 2.0), (35.2, 36.2), (40.2, 42.2)))
    d = np.array(up) / np.linalg.norm(up)
    car.add('cast', revolve([(1.45, 0.0), (1.45, 0.35), (1.30, 0.5), (1.15, 0.95), (0.85, 1.25), (0.0, 1.35)], ((0.2, 36.0, 41.0), d, (1.0, 0, 0)), 36))
    for a in np.arange(3) * 2 * math.pi / 3 + 0.5:
        q = np.array([0.2, 36.0, 41.0]) + 0.5 * d + 1.35 * (math.cos(a) * np.array([1.0, 0, 0]) + math.sin(a) * np.cross(d, [1.0, 0, 0]))
        bolt(car, 'plated', q, d, 0.14, 0.12, 0.2)
    o, x, y = np.array([1.4, 36.5, 41.9]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    car.add('cast', revolve([(0.0, 0.0), (1.0, 0.0), (1.22, 0.25), (1.22, 1.9)], (o, x, y), 36))
    car.add('gloss', revolve([(1.24, 1.85), (1.24, 3.3), (1.1, 3.55), (0.35, 3.62), (0.3, 3.8), (0.0, 3.8)], (o, x, y), 36))
    for a in np.arange(3) * 2 * math.pi / 3:
        bolt(car, 'gloss', o + 3.55 * x + 0.8 * np.array([0, math.cos(a), math.sin(a)]), x, 0.14, 0.12, 0.18)
    car.add('rubber', revolve([(0.55, 0.0), (0.55, 0.15), (0.4, 0.25), (0.0, 0.25)], ((-4.4, 37.35, 39.3), d, x), 20))
    car.add('loom', tube(spline([(-4.4, 37.5, 39.3), (-4.9, 37.3, 40.4), (-4.2, 36.3, 41.6), (-2.2, 35.9, 42.2), (-0.6, 36.1, 42.1)], 30), 0.17, 8))


def plate_and_pivot(car, s, y, node=''):
    """The hinge's plate at the cowl's end, and its bushing at the height y."""
    x = s * 23.0
    plate = [(43.3, 30.6), (45.0, 30.9), (46.3, 33.2), (46.0, 35.3), (44.6, 35.9), (43.2, 34.9)]
    if y > 36:                   # as it shows in the photos, with the links up
        plate = [(43.3, 30.6), (45.0, 30.9), (46.3, 33.2), (47.4, 35.6), (47.2, 36.5), (44.9, 37.0), (43.9, 36.4), (43.2, 34.9)]
    car.add(node + 'gloss', closed([[(x + s * d, h, z) for z, h in plate] for d in (-0.08, 0.08)]))
    for z, h in ((44.1, 31.6), (44.5, 33.0)):
        bolt(car, node + 'gloss', (x - s * 0.08, h, z), (-s, 0, 0), 0.24, 0.18, 0.36)
    pivot = np.array([x - s * 0.2, y, 44.9 if y < 36 else LINKS[0][0][0]])
    car.add(node + 'plated', revolve([(0.0, -0.3), (0.34, -0.3), (0.34, 0.25), (0.0, 0.25)], (pivot, (s, 0, 0), (0, 1.0, 0)), 20))


def spring(car, s, top, wound=None, node=''):
    """The spring, wound, from `top` to its hook on the apron; `wound` is how long the coils are
    when a wire goes on from them."""
    a, b = np.array(top, float), np.array([s * 23.35, 34.0, 55.2])
    d = b - a
    long = np.linalg.norm(d)
    d /= long
    k = np.linspace(1.4 if wound is None else long - 1.2 - wound, long - 1.2, 191)
    ridge = 0.33 + 0.05 * np.abs(np.sin(np.arange(191) * math.pi / 5))
    prof = [(0.0, k[0])] + [(r, q) for r, q in zip(ridge, k)] + [(0.0, k[-1])]
    car.add(node + 'loom', revolve(prof, (a, d, np.cross(d, [1.0, 0, 0])), 14))
    car.add(node + 'plated', tube([a, a + (k[0] + 0.05) * d], 0.06, 6), tube([b - 1.25 * d, b - 0.2 * d], 0.06, 6), blob((0.1, 0.42, 0.34), b, e=(0.8, 0.8), nu=14, nv=8))


def hinges(car):
    """The hood's hinges beside the cowl, their arms folded back under it, and the springs."""
    for s in (1, -1):
        x = s * 23.0
        plate_and_pivot(car, s, 35.0)
        arm = np.array([(34.95, 44.9), (36.1, 42.0), (36.9, 38.5), (37.15, 34.5)])
        high = lid(np.full(4, 23.0), arm[:, 1]) - 0.75
        arm[:, 0] = np.minimum(arm[:, 0], high)
        car.add('gloss', closed([[(x - s * 0.34, y + 0.32, z), (x - s * 0.22, y + 0.32, z), (x - s * 0.22, y - 0.32, z), (x - s * 0.34, y - 0.32, z)] for y, z in arm]))
        spring(car, s, (x - s * 0.1, 34.9, 46.0))


# The hinge with the hood up, as (z, y): each of its two links' pivots on the plate, where it meets
# the hood when that is shut, and where when it is open. The pivots and the links' slopes are from
# the photos; the rest is the linkage that fits them and lays the hood shut.
LINKS = (((44.7, 36.2), (36.21, 37.51), (46.5, 44.6)), ((46.7, 36.0), (38.02, 35.2), (49.4, 44.3)))
OPEN = 45.5                    # degrees the hood turns
PROP = (36.0, (15.0, 31.3, 83.2))   # the prop's length, from its size beside the grille panel in plate 16-4, and its foot


def up(p):
    """Where a point of the closed hood is with it open."""
    p = np.asarray(p, float)
    c, s = math.cos(math.radians(OPEN)), math.sin(math.radians(OPEN))
    (z0, y0), (z1, y1) = LINKS[0][1:]
    y, z = p[..., 1] - y0, p[..., 2] - z0
    return np.stack([p[..., 0], y1 + z * s + y * c, z1 + z * c - y * s], -1)


def swung(n):
    return up(np.asarray(n, float)) - up(np.zeros(3))


def links(car):
    """The hinges with the hood up, their brackets on the hood, and their springs, all in the hood's
    node: the game takes the hood away to show the engine, and hinges alone would hold nothing."""
    for s in (1, -1):
        x = s * 23.0
        plate_and_pivot(car, s, LINKS[0][0][1], 'hood_open:')
        for (foot, _, top), side in zip(LINKS, (-0.34, 0.16)):
            d = np.array(top) - foot
            d = d / np.linalg.norm(d)
            m = np.array([-d[1], d[0]])
            a, b = np.array(foot) - 0.3 * d, np.array(top) + 0.3 * d
            # A channel: a web and two flanges, as the pressed links are.
            for lo, hi, x0, x1 in ((-0.36, 0.36, 0.0, 0.1), (-0.36, -0.27, 0.0, 0.34), (0.27, 0.36, 0.0, 0.34)):
                ring = lambda q: [(x - s * (-side + w), (q + m * h)[1], (q + m * h)[0]) for h, w in ((lo, x0), (hi, x0), (hi, x1), (lo, x1))]
                car.add('hood_open:gloss', closed([ring(a), ring(b)]))
            for end in (foot, top):
                bolt(car, 'hood_open:gloss', (x - s * (-side + 0.1), end[1], end[0]), (-s, 0, 0), 0.24, 0.3, 0.34)
        # The bracket on the hood the links' tops are on, and its bolts.
        shut = np.array([LINKS[0][1], LINKS[1][1]])
        z = np.linspace(shut[0][0] - 1.6, shut[1][0] + 1.2, 12)
        roof = lid(np.full(12, 22.4), z) - 0.24
        foot = np.minimum(np.interp(z, shut[:, 0], shut[:, 1]) - 0.5, roof - 0.3)
        x0 = s * 22.84
        face = [(x0, h, q) for h, q in zip(roof, z)], [(x0, h, q) for h, q in zip(foot, z)]
        car.add('hood_open:gloss', up(tiles([np.array(r) for r in face])), up(tiles([np.array(r) + [-s * 0.1, 0, 0] for r in face])))
        inward = np.array([[(x0 - s * w, lid(np.array([abs(x0) - w]), np.array([q]))[0] - 0.26, q) for q in z] for w in (0.0, 0.6, 1.3)])
        car.add('hood_open:gloss', up(tiles(list(inward))))
        for q in (z[2], z[-3]):
            h = lid(np.array([22.2]), np.array([q]))[0] - 0.28
            bolt(car, 'hood_open:plated', up((s * 22.2, h, q)), swung((0, -1, 0)), 0.22, 0.2, 0.36)
        # The spring hooks on the tie rod, by a wire.
        spring(car, s, (x + s * 0.3, LINKS[0][2][1] + 0.2, LINKS[0][2][0] - 0.2), 6.6, 'hood_open:')


def tie(car):
    """The rod from one hinge over to the other, close under the hood, its ends bent down."""
    z = LINKS[0][1][0] - 1.1
    x = np.linspace(-20.5, 20.5, 42)
    rod = np.c_[x, lid(np.abs(x), np.full(42, z)) - 0.62, np.full(42, z)]
    ends = lambda s: np.array([(s * 22.3, rod[0, 1] - 0.25, z + 0.1), (s * 22.9, LINKS[0][1][1] + 0.5, z + 0.5), (s * 23.1, LINKS[0][1][1] + 0.1, LINKS[0][1][0])])
    car.add('hood_open:gloss', tube(up(spline(np.vstack([ends(-1)[::-1], rod[::3], ends(1)]), 150)), 0.19, 10))
    for s in (-9, 9):           # its anti-rattlers
        h = lid(np.array([9.0]), np.array([z]))[0]
        car.add('hood_open:rubber', up(tube([(s - 0.6, h - 0.62, z), (s + 0.6, h - 0.62, z)], 0.36, 12)))


def opened(car):
    """The hood's ironwork with it open, after parts catalog plate 16-4. What comes off with
    the hood is in its node."""
    links(car)
    tie(car)
    cowl_open(car)
    # The firewall's corners, out to the aprons, behind the hinges.
    x = np.linspace(23.1, float(fold(np.array([WALL_Z]))[0][0]) - 0.3, 16)
    low = np.minimum(shelf(x, np.full(16, WALL_Z), -1.0) - 0.4, 34.3)
    for s in (1, -1):
        panel = np.array([np.c_[s * x, low + (34.5 - low) * k, np.full(16, WALL_Z + 0.02)] for k in np.linspace(0, 1, 8)])
        car.add('paint', tiles(panel[:, ::s]), tiles(panel[:, ::-s] - [0, 0, 0.05]))          # SolidCraft drops faces back to back
    # The prop, from the panel behind the grille up into the hood.
    long, foot = PROP
    foot = np.array(foot)
    z = np.linspace(50, 86, 721)
    spots = up(np.c_[np.full(721, 17.0), lid(np.full(721, 17.0), z) - 0.45, z])
    far = np.linalg.norm(spots - foot, axis=1)
    top = spots[np.argmin(np.abs(far - long))]
    d = (top - foot) / np.linalg.norm(top - foot)
    car.add('hood_open:gloss', tube(np.array([foot + [1.2, -0.1, 0], foot + [0.25, 0, 0], foot + 0.4 * d, top - 0.3 * d, top]), 0.17, 10))
    car.add('hood_open:gloss', block((foot[0] - 0.3, foot[0] + 0.9), (foot[1] - 0.55, foot[1] - 0.15), (foot[2] - 0.4, foot[2] + 0.4)))
    n = swung((0, -1, 0))
    car.add('hood_open:gloss', revolve([(0.0, -0.35), (0.62, -0.35), (0.62, -0.2), (0.34, -0.1), (0.34, 0.35), (0.2, 0.35)], (top, n, (1.0, 0, 0)), 20))
    # The latch's dovetail and its spring, in the hood's front.
    z = 85.0
    h = float(lid(np.array([0.0]), np.array([z]))[0])
    at = up((0, h - 0.2, z))
    car.add('hood_open:plated', revolve([(0.0, 0.0), (0.9, 0.0), (0.9, 0.12), (0.26, 0.14), (0.26, 2.3), (0.42, 2.45), (0.42, 2.6), (0.24, 2.8), (0.24, 3.0), (0.0, 3.4)], (at, n, (1.0, 0, 0)), 24))
    turns = np.linspace(0, 6 * 2 * math.pi, 130)
    side = np.cross(n, [1.0, 0, 0])
    car.add('hood_open:dark', tube(at + np.c_[0.2 + 1.9 * turns / turns[-1]] * n + 0.58 * (np.cos(turns)[:, None] * [1.0, 0, 0] + np.sin(turns)[:, None] * side), 0.08, 6))


COIL = ((9.5, 35.1, 43.8), (9.6, 33.8, 45.0), (9.8, 38.3, 40.5))    # the can's front, its tower's tip, and its back


def coil(car):
    """The 232's coil in its clamp on the cowl, its tower down over the lip."""
    front, tip, back = (np.array(p) for p in COIL)
    d = (back - front) / np.linalg.norm(back - front)
    long, reach = np.linalg.norm(back - front), np.linalg.norm(front - tip)
    way = (front, d, (1.0, 0, 0))
    car.add('coil:case', revolve([(0.0, -reach), (0.32, -reach), (0.36, -reach + 0.1), (0.36, -reach + 0.55), (0.55, -0.5), (0.95, -0.35), (1.0, 0.0), (0.0, 0.0)], way, 28))
    car.add('coil:gloss', revolve([(0.0, 0.0), (1.02, 0.0), (1.08, 0.08), (1.08, long - 0.15), (1.0, long), (0.0, long)], way, 32))
    car.add('coil:plated', revolve([(1.09, long * 0.42), (1.14, long * 0.42), (1.14, long * 0.42 + 0.95), (1.09, long * 0.42 + 0.95)], way, 32))
    side = np.cross(d, [1.0, 0, 0])
    for s in (-1, 1):
        q = front - 0.38 * d + s * 0.72 * np.array([1.0, 0, 0])
        car.add('coil:plated', tube([q, q - 0.4 * d], 0.11, 10), tube([q - 0.1 * d, q - 0.25 * d], 0.2, 6))
        # The clamp's feet, down to the cowl, and their screws.
        mid = front + (long * 0.42 + 0.47) * d
        foot = mid + s * 1.75 * np.array([1.0, 0, 0])
        foot[1] = float(cowl_y(foot[0], foot[2])) + 0.5
        arm = mid + s * 1.1 * np.array([1.0, 0, 0])
        car.add('coil:plated', closed([[p + w * d for w in (-0.42, 0.42)] + [p + w * d + np.array([0, 0.1, 0.02]) for w in (0.42, -0.42)] for p in (arm, arm * [0, 1, 1] * 0.5 + foot * [0, 1, 1] * 0.5 + arm * [1, 0, 0] + [s * 0.1, 0, 0], foot - [s * 0.35, 0, 0], foot + [s * 0.45, 0, 0])]))
        bolt(car, 'coil:plated', foot + [0, 0.1, 0], (0, 1, 0.45), 0.2, 0.16, 0.3)


def on_apron(car, run, r):
    """A wire laid on the driver's apron, not through it."""
    run[:, 1] = np.maximum(run[:, 1], shelf(np.maximum(run[:, 0], SHELF_IN), run[:, 2], 1.0) + r + 0.02)
    car.add('loom', tube(run, r, 10))


def switch_wire(car):
    """Off the harness and down past the starter's switch."""
    on_apron(car, spline([(22.2, 31.9, 60.2), (21.7, 31.0, 61.6), (20.9, 29.6, 62.9), (19.6, 28.5, 64.2), (18.3, 27.7, 65.4), (17.4, 26.9, 66.6)], 40), 0.24)


def looms(car):
    """The harness behind the radiator, and along the driver's apron to the battery."""
    z = TANK_Z[0] - 0.45
    for dy, r, key in ((0.0, 0.34, 'loom'), (-0.62, 0.30, 'loom'), (0.33, 0.12, 'braid')):
        y = 30.5 + dy
        car.add(key, tube(spline([(-20.6, 26.4 + dy, 79.6), (-18.0, 27.9 + dy, 79.0), (-14.6, 29.7 + 0.6 * dy, 78.2), (-11.6, y - 0.1, z), (-6, y, z - 0.05 + 0.2 * (dy > 0)), (0, y, z), (5.0, y, z), (8.6, y + 0.9, z - 0.35), (11.5, y - 0.3, z - 0.2), (15.0, 28.6 + dy, 78.4), (19.0, 26.6 + dy, 78.9)], 90), r, 10))
    main = spline([(21.6, 33.0, 57.6), (22.2, 31.9, 60.2), (22.3, 31.3, 62.8), (21.9, 30.6, 65.6), (21.0, 30.2, 68.6), (20.2, 29.3, 72.0), (19.3, 28.6, 75.4), (18.6, 28.5, 78.4)], 70)
    on_apron(car, main, 0.30)
    switch_wire(car)
    past_battery(car)
    for k in (14, 38):
        p = main[k]
        car.add('paint', tube([p - [0, 0, 0.35], p + [0, 0, 0.35]], 0.37, 14))
    left = spline([(-18.2, 30.9, 76.6), (-19.3, 30.0, 74.0), (-19.8, 29.6, 71.5), (-18.8, 29.2, 68.0), (-17.6, 27.9, 64.6)], 50)
    left[:, 1] = np.maximum(left[:, 1], shelf(np.maximum(-left[:, 0], SHELF_IN), left[:, 2], -1.0) + 0.2)
    car.add('loom', tube(left, 0.18, 8))
    p = left[12]
    car.add('plated', tube([p - [0, 0, 0.25], p + [0, 0, 0.25]], 0.26, 12), block((p[0] + 0.1, p[0] + 1.1), (p[1] - 0.28, p[1] - 0.2), (p[2] - 0.25, p[2] + 0.25)))


def past_battery(car):
    """The harness from the firewall on, over the battery's edge."""
    back = spline([(16.5, 30.6, 43.2), (18.5, 30.9, 44.2), (21.0, 32.2, 45.6), (23.2, 33.1, 48.5), (23.3, 33.2, 54.0), (21.6, 33.0, 57.6)], 50)
    car.add('loom', tube(back, 0.24, 10))


def along_apron(car):
    """The same with no battery there: around the hinge's plate and along the apron's side, held by two clips."""
    z = np.array([48.6, 50.4, 52.4])
    y = np.array([32.5, 32.65, 32.8])
    x = np.linspace(20, 26, 1200)
    side = [x[np.argmax(shelf(x, np.full(1200, q), 1.0) > h)] - 0.3 for q, h in zip(z, y)]
    run = spline([(16.5, 30.6, 43.2), (18.6, 30.6, 43.5), (20.7, 31.0, 44.4), (22.0, 31.8, 46.2), *np.c_[side, y, z], (21.6, 33.0, 57.6)], 60)
    car.add('loom', tube(run, 0.24, 10))
    for q in (49.2, 52.6):
        p = run[np.argmin(np.abs(run[:, 2] - q))]
        car.add('paint', tube([p - [0, 0, 0.35], p + [0, 0, 0.35]], 0.31, 12))


def ahead(car):
    """Between the radiator and the nose: the panel under the hood's front with its latch, and the
    splash pan below."""
    x = np.linspace(-13.6, 13.6, 70)
    rows = []
    for z in np.linspace(TANK_Z[1] + 0.05, 86.4, 18):
        rows.append(np.c_[x, np.minimum(31.9 - 0.25 * (z - 82), lid(x, np.full(70, z)) - 0.9), np.full(70, z)])
    car.add('gloss', tiles(rows))
    y = lambda p, q: np.minimum(31.9 - 0.25 * (q - 82), lid(p, q) - 0.9)
    plate = [(-5.6, 83.5), (5.6, 83.5), (6.4, 84.0), (6.4, 86.1), (-6.4, 86.1), (-6.4, 84.0)]
    car.add('cast', sheet(plate, lambda p, q: np.c_[p, y(p, q) + 0.1 + raised(p, q, -5.2, 5.2, 84.2, 85.8, 0.5, 0.22, 0.2), q], 0.25))
    for p, q in ((-5.7, 84.0), (5.7, 84.0), (-5.9, 85.8), (5.9, 85.8)):
        bolt(car, 'plated', (p, float(y(np.array([p]), np.array([q]))[0]) + 0.1, q), (0, 1, 0.25), 0.2, 0.15, 0.3)
    for p in (-3.2, 3.2):
        car.add('dark', sheet([(p - 1.0, 84.85), (p + 1.0, 84.85), (p + 1.0, 85.15), (p - 1.0, 85.15)], lambda a, b: np.c_[a, y(a, b) + 0.335, b], 0.2))
    z = np.linspace(TANK_Z[1] + 0.3, 87.8, 14)
    x = np.linspace(-15.4, 15.4, 30)
    car.add('undercoat', tiles([np.c_[x, np.full(30, 13.4 - 0.06 * (q - 82)), np.full(30, q)] for q in z]))


def build(car, hood_side):
    """`hood_side` is how far out the hood goes at each z."""
    global HOOD_SIDE
    HOOD_SIDE = hood_side
    cowl(car)
    firewall(car)
    aprons(car)
    radiator(car)
    shroud(car)
    battery(car)
    fittings(car)
    ahead(car)
