"""The 1953 Studebaker Starliner's outer surface, for tools/starliner_to_glb.py.

Everything is in inches: x out from the centerline, y up from the ground, z forward from the
middle of the 120.5 inch wheelbase. The numbers were read off the drawings listed in
reference/cars/53-Studebaker/notes.md, scaled by the wheelbase and held to the brochure's
length, width and height.

The body and the greenhouse are each the space under a top, inside two sides, and between a
front and a back, with the corners between those rolled over by a radius that changes along
the car (smax). field() is negative inside. surface() meshes it, and cut() splits a mesh
along any curve drawn in a side, top or front view, so openings have clean edges.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator, RectBivariateSpline
from scipy.ndimage import gaussian_filter

AXLE = 60.25


def line(*points):
    """A smooth line through (at, value) points, held level past its ends."""
    p = np.array(sorted(points), float)
    f = PchipInterpolator(p[:, 0], p[:, 1])
    lo, hi = p[0, 0], p[-1, 0]
    return lambda t: f(np.clip(t, lo, hi))


# ------------------------------------------------------------------ the body's lines, along z
CENTER = line((-108, 21.75), (-102, 28.27), (-97, 33.14), (-91, 36.90), (-84, 37.75), (-75, 39.49), (-65, 39.92), (-57, 39.89), (-40, 40.58), (10, 41.90), (28, 41.90), (46, 41.20), (54, 40.66), (60, 40.15), (66, 39.57), (70, 39.05), (74, 38.33), (78, 37.66), (82, 36.92), (86, 35.86), (91, 35.93), (96, 33.43))
## The hood is one broad dome over the hollows beside it, with a faint crease along its middle, and
## the trunk lid a lower one: how far each stands over what is beside it, and how wide it is.
KEEL = line((-108, -2.87), (-98, -2.39), (-88, -1.7), (-76, -0.82), (-64, -0.2), (-50, 0), (20, 0), (36, -0), (48, 0.45), (60, 1.16), (72, 1.86), (84, 2.37), (96, 2.4))
KEEL_WIDE = line((-100, 21.35), (-80, 19.7), (-60, 18.15), (36, 12.1), (54, 10.44), (68, 9.09), (80, 8.36), (90, 7.19))
CREST = line((-106, 29.9), (-103, 31.61), (-101.6, 32.27), (-100, 32.61), (-93, 33.16), (-81, 34.33), (-66, 35.27), (-52, 36.7), (-37, 37.45), (-20, 37.6), (0, 38.38),
             (25, 39.66), (45, 39.91), (60, 39.85), (75, 38.87), (82, 37.64), (90, 36.05))
CREST_X = line((-104, 27.43), (-70, 29.17), (-38, 30.39), (0, 30.92), (25, 31.27), (60, 31.97), (84, 33.06))
SEAM_X = line((-106, 22.88), (-101, 23.12), (-66, 25.74), (-55, 26.87), (0, 27.06), (28.7, 28.25), (80.8, 20.03), (90, 18.4))
SEAM = line((-108, 20.05), (-101, 24.63), (-93, 29.86), (-85, 32.93), (-76, 34.76), (-66, 36.17), (-58, 36.74), (-45, 38.63), (0, 38.44), (28, 39.05), (45, 37.62), (60,
            36.06), (75, 33.85), (84, 29.52), (92, 24.54))
SEAM_SLOPE = line((-104, -0.675), (-75, -0.447), (-60, -0.482), (0, -0.101), (28, 0.024), (70, 0.169), (90, 0.202))
CREST_SLOPE = line((-106, 1.546), (-85, 0.659), (-70, -0.056), (-50, -0.366), (60, 0.938))
WIDTH = line((-104, 31.38), (-80, 32.7), (-60, 33.33), (-45, 33.93), (-22, 34.84), (0, 35), (22, 35.01), (40, 35.48), (60, 35.93), (75, 35.68), (86, 35.14))
SIDE = line((6, -2.99), (8, -1.91), (10, -1.14), (14, -0.32), (18, 0.02), (22, 0.15), (26, -0.01), (30, -0.99), (33, -2.29), (36, -3.23), (40, -4.31))
SHOULDER = line((86, 6.0), (70, 6.0), (45, 5.0), (20, 3.2), (-30, 2.6), (-50, 2.0), (-70, 1.2), (-106, 1.1))
# ------------------------------------------------------------------ and across its ends
## The pressed line that runs from the front fender along the door and turns down at its end;
## the panel ahead of and below it is pressed IN, deepest at the line, and comes back out level
## with the rest over the next SPREAD inches.
SWEEP = np.array([(76, 30.8), (60, 31.2), (40, 31.5), (25, 31.7), (10, 31.5), (-2, 30.9), (-10, 30.0), (-15.5, 28.4), (-18.2, 26.2),
                  (-18.6, 24.0), (-17.4, 20.5), (-15.5, 16.0), (-14.0, 11.0), (-13.5, 6.0)])
PRESSED = 0.58
SPREAD = 15.0

## Wheel arches in the side view (z, y).
ARCH_FRONT = np.array([(40.6, 4), (40.9, 8.5), (41.5, 12.5), (42.7, 16.2), (45.0, 19.7), (47.0, 22.3), (49.5, 24.6), (53.2, 26.5), (57.3, 27.4), (61.4, 27.5),
                       (65.4, 26.9), (68.6, 25.6), (71.4, 23.4), (73.0, 21.4), (74.3, 19.1), (75.4, 16.0), (76.0, 12.5), (76.3, 4)])
ARCH_REAR = np.array([(-46.2, 4), (-46.0, 12.3), (-46.0, 15.6), (-46.8, 19.6), (-48.0, 22.4), (-49.6, 24.0), (-52.0, 24.9), (-56.5, 25.15), (-62.0, 24.9),
                      (-66.9, 24.3), (-71.0, 22.7), (-73.5, 20.2), (-75.4, 17.2), (-77.5, 14.6), (-79.4, 12.8), (-80.6, 10.0), (-81.2, 4)])

# ------------------------------------------------------------------ the greenhouse
ROOF = line((-76, 27), (-66, 36.49), (-61, 40.61), (-55.7, 44), (-51, 47.54), (-46.5, 50.8), (-40.5, 53.1), (-34, 54.96), (-27, 56.15), (-21.5, 56.58), (-7.5, 57.41), (3,
            57.25), (7.5, 57.25), (12, 55.51), (22, 47.49))


def ROOF_FALL(x):
    """How far the roof has fallen, this far from the middle: a plain crown, highest on the
    centerline, that turns down over the side windows."""
    return 0.0020 * x ** 2 + 2.9e-9 * x ** 6


GLASS_SIDE = line((36, 29.75), (40, 28.82), (44, 27.89), (49, 26.73), (53, 25.80), (57, 24.87))      # one even lean from the belt to the gutter
PILLAR_IN = line((-64, 6.24), (-57, 4.37), (-48, 2.31), (-40, 1.00), (-32, 0.88), (-10, 0.88), (8, 0.22), (20, 0.27))
SCREEN_FOOT = (44.09, 24.38)      # the windshield's middle: y, z,
SCREEN_RAKE = 1.19              # how far it leans back an inch of height, and
SCREEN_WRAP = 10.30               # how far back its sides are
BACK_WRAP = 19.81                # the roof runs on down through the rear window, whose sides come
BACK_FROM = -36.0               # this far forward, all of it by BACK_FROM less 14 inches


def smax(a, b, k):
    """The larger of the two, rounded over where they come within k of each other."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.maximum(a, b) + h * h * h * k / 6.0


def hermite(t, y0, y1, m0, m1):
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * m0 + (3 * t2 - 2 * t3) * y1 + (t3 - t2) * m1


def ridge(x, wide=8.5, crease=0.05):
    """1 on the centerline, falling away to either side as a dome does, bar the crease."""
    return (1 - crease) * np.exp(-(x / wide) ** 2) + crease * np.exp(-(np.hypot(x, 0.2) - 0.2) / 1.6)


def top(x, z):
    """The hood, cowl and deck with the fenders' crowns: height at (x, z)."""
    c, s, k, xs, xk = CENTER(z), SEAM(z), CREST(z), SEAM_X(z), CREST_X(z)
    ms, mk = SEAM_SLOPE(z), CREST_SLOPE(z)
    keel = KEEL(z)
    dome = lambda x: keel * ridge(x, KEEL_WIDE(z), 0.05 * np.clip((z - 20) / 20, 0, 1))
    inner = hermite(np.clip(x / xs, 0, 1), c - keel, s - dome(xs), 0.0, (ms - (dome(xs) - dome(xs - 0.1)) / 0.1) * xs) + dome(x)
    outer = hermite(np.clip((x - xs) / (xk - xs), 0, 1), s, k, ms * (xk - xs), mk * (xk - xs))
    over = k - 0.05 * np.maximum(x - xk, 0) ** 2
    return np.where(x < xs, inner, np.where(x < xk, outer, over))


def to_path(p, q, path):
    """Distance from points (p, q) to an open path, and which side of it they are on
    (positive on its right)."""
    shape = np.broadcast(p, q).shape
    p, q = np.broadcast_to(p, shape).ravel(), np.broadcast_to(q, shape).ravel()
    best, sign = np.full(p.size, np.inf), np.ones(p.size)
    for a, b in zip(path[:-1], path[1:]):
        d = b - a
        t = np.clip(((p - a[0]) * d[0] + (q - a[1]) * d[1]) / (d @ d), 0, 1)
        r = np.hypot(p - a[0] - t * d[0], q - a[1] - t * d[1])
        near = r < best - 1e-9
        best = np.where(near, r, best)
        sign = np.where(near, np.sign(d[1] * (p - a[0]) - d[0] * (q - a[1])), sign)
    return (best * np.where(sign == 0, 1, sign)).reshape(shape)


def dense(path, n=120):
    """A smooth curve through a path's points."""
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.stack([PchipInterpolator(s, path[:, i])(t) for i in range(path.shape[1])], 1)


SWEEP_LINE = dense(SWEEP)
ARCHES = [dense(ARCH_FRONT), dense(ARCH_REAR)]


def relief(z, y, step_size):
    """What the pressed panel takes from the sides and the wheel arches' swelling adds,
    over a grid of z by y."""
    d = -to_path(z, y, SWEEP_LINE)
    step = np.clip((d + 0.3) / 1.7, 0, 1)
    level = np.clip(1 - gaussian_filter(np.maximum(d, 0), 3.0 / step_size) / SPREAD, 0, 1)      # blurred, or the line's bend leaves a fold
    ends = np.clip((76 - z) / 22, 0, 1) * np.clip((y - 9) / 13, 0, 1)
    out = -PRESSED * step * step * (3 - 2 * step) * level * level * (3 - 2 * level) * ends * (2 - ends)
    for arch, swell, reach in zip(ARCHES, (0.40, 0.65), (5.0, 6.0)):
        r = np.clip(np.abs(to_path(z, y, arch)) / reach, 0, 1)
        rise = np.clip((y - 13) / 9, 0, 1)
        out = out + swell * (1 - r * r) ** 2 * rise * rise * (3 - 2 * rise)
    return out


_z, _y = np.arange(-112, 98.1, 0.3), np.arange(0, 60.1, 0.3)
_side = RectBivariateSpline(_z, _y, WIDTH(_z)[:, None] + SIDE(_y)[None] + relief(_z[:, None], _y[None], 0.3))


def side(y, z):
    return _side.ev(z, y)


class Sheet:
    """A smooth sheet through a grid of values, held level past its edges."""
    def __init__(self, a, b, values):
        self.a, self.b, self.values = np.array(a, float), np.array(b, float), np.array(values, float)
        self.fit = RectBivariateSpline(self.a, self.b, self.values)

    def __call__(self, a, b, da=0, db=0):
        a, b = np.clip(a, self.a[0], self.a[-1]), np.clip(b, self.b[0], self.b[-1])
        return self.fit.ev(a, b, dx=da, dy=db)


NOSE_X, NOSE_Y = (0, 3, 7, 13, 20, 27, 31, 35), (8, 12, 16, 19, 21.5, 24, 26.5, 29, 32, 36, 40)
TAIL_X, TAIL_Y = (0, 5, 11, 17, 22, 26, 30, 34), (10, 16, 20, 23, 26, 28.5, 31, 33.5, 36, 40)
nose_sheet = Sheet(NOSE_X, NOSE_Y, [
    [86.77, 89.53, 90.13, 90.80, 91.05, 90.25, 88.96, 87.67, 85.98, 84.62, 81.50],
    [86.28, 89.45, 90.56, 91.50, 90.58, 89.14, 88.30, 87.35, 84.44, 81.09, 78.67],
    [85.64, 89.22, 90.53, 91.10, 90.20, 88.50, 86.78, 85.25, 83.26, 79.95, 76.54],
    [84.41, 88.44, 90.04, 90.38, 89.28, 87.76, 85.77, 83.01, 81.27, 78.22, 74.83],
    [82.67, 87.04, 89.11, 89.33, 87.60, 85.52, 83.99, 81.38, 80.40, 77.52, 74.14],
    [79.95, 85.02, 87.40, 87.98, 85.98, 83.47, 81.71, 80.16, 79.11, 76.43, 73.19],
    [77.54, 82.46, 85.25, 86.95, 85.21, 82.17, 80.94, 79.85, 78.49, 75.98, 72.87],
    [74.76, 79.57, 82.43, 84.54, 84.29, 82.00, 80.38, 79.21, 77.76, 75.28, 72.32],
])
tail_sheet = Sheet(TAIL_X, TAIL_Y, [
    [-97.98, -99.78, -101.28, -102.48, -103.00, -103.39, -103.79, -104.19, -104.57, -105.32],
    [-97.59, -99.39, -100.89, -102.09, -102.48, -102.73, -103.09, -103.57, -104.14, -105.09],
    [-97.03, -98.83, -100.33, -101.53, -101.72, -101.86, -102.27, -102.91, -103.67, -104.85],
    [-96.27, -98.07, -99.57, -100.77, -100.60, -100.78, -101.41, -102.28, -103.25, -104.62],
    [-95.61, -97.41, -98.91, -100.11, -99.35, -99.81, -100.74, -101.81, -102.91, -104.38],
    [-95.28, -97.08, -98.58, -99.78, -99.22, -99.63, -100.51, -101.56, -102.64, -104.07],
    [-95.35, -97.15, -98.65, -99.65, -99.63, -99.88, -100.53, -101.39, -102.30, -103.59],
    [-95.21, -97.01, -98.51, -99.41, -99.73, -100.04, -100.50, -101.10, -101.80, -102.90],
])


## The fender around the headlight: its middle, radius, and front.
LAMP = (30.6, 29.7)
LAMP_R = 4.85
LAMP_Z = 82.2


TUCK = line((13, 2.6), (15.5, 1.8), (17.2, 1.1), (18.5, 0.4), (19.5, 0))       # ahead of the front wheels the fenders draw in behind the bumper


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def body(x, y, z):
    a = (y - top(x, z)) * 0.93
    b = x - side(y, z) + TUCK(y) * smooth((z - 71.0) / 6.0)
    u = np.hypot(x, 1.1) - 1.1 * np.exp(-(x / 1.6) ** 2)        # the nose is round across its crest, not folded
    c = (z - nose_sheet(u, y)) / np.sqrt(1 + nose_sheet(u, y, 1) ** 2 + nose_sheet(u, y, 0, 1) ** 2)
    d = (tail_sheet(x, y) - z) / np.sqrt(1 + tail_sheet(x, y, 1) ** 2 + tail_sheet(x, y, 0, 1) ** 2)
    f = smax(a, b, SHOULDER(z) * 1.9)
    # The front turns into the fender's side more sharply round the grille than above it.
    f = smax(f, c, 9.0 - (5.0 + 2.6 * smooth((26.5 - y) / 3.0)) * np.clip((x - 20) / 8, 0, 1) - 4.0 * ridge(x))
    eye = smax(np.hypot(x - LAMP[0], y - LAMP[1]) - LAMP_R, z - LAMP_Z, 0.8) + 5.0 * np.clip((79 - z) / 15, 0, 1) ** 2
    f = -smax(-f, -eye, 4.5)
    return smax(f, d, 1.7 + 4.5 * np.clip((25.5 - x) / 6, 0, 1))


def house(x, y, z):
    # The rear window wraps: its sides are the middle's curve moved forward.
    v = np.clip(x / 29.5, 0, 0.999)
    wrap = BACK_WRAP * (1 - np.sqrt(1 - v ** 4))
    t = np.clip((BACK_FROM - z) / 14, 0, 1)
    back = z - wrap * t * t * (3 - 2 * t)
    slope = (ROOF(back + 0.5) - ROOF(back - 0.5)) * (back < BACK_FROM)
    a = (y - ROOF(back) + ROOF_FALL(x) * (1 - 0.30 * t)) * 0.93 / np.hypot(1, slope)
    b = (x - GLASS_SIDE(y) + PILLAR_IN(z)) * 0.97
    f = smax(a, b, 4.0)
    u = np.clip(x / 27.5, 0, 1.15)
    c = (z - SCREEN_FOOT[1] + SCREEN_RAKE * (y - SCREEN_FOOT[0]) + SCREEN_WRAP * u ** 2.4) / np.hypot(1, SCREEN_RAKE)
    return np.maximum(np.maximum(smax(f, c, 2.6), 34.5 - y), -70 - z)      # it stands on the body, not through it


# The tail lamp's lens, from behind. The end of the fender runs back to it.
LENS = [(29.38, 31.15), (29.8, 30.95), (30.18, 30.45), (30.32, 29.55), (30.40, 28.1), (30.38, 25.5), (30.30, 23.95), (30.12, 23.6), (29.3, 23.5), (28.5, 23.55),
        (28.25, 23.8), (28.28, 25.2), (28.42, 27.4), (28.55, 29.4), (28.75, 30.5), (29.0, 30.98)]
LENS_Z = line((22, -102.05), (23.75, -102.3), (31, -103.4), (33, -103.7))       # it leans back toward the top
LAMP_FOOT = 22.6


def outward(x, y):
    """0 on the lamp's inner side, 1 on its outer side and over its top."""
    k = np.clip(0.5 + (x - 29.35 + 0.9 * np.clip(y - 30.2, 0, 1.2)) / 1.5, 0, 1)
    return k * k * (3 - 2 * k)


def lamp_end(x, y, z):
    """The end of the fender: the lens's outline, growing as it runs forward into the body."""
    back = z - LENS_Z(y)
    out = outward(x, y)
    grow = np.interp(back, [0, 0.5, 1.5, 3.0, 4.5, 8.0], [0.40, 0.62, 0.92, 1.18, 1.22, 0.7]) * out * (1 - 0.40 * np.clip((y - 29.8) / 1.6, 0, 1)) \
        + np.interp(back, [0, 1.0, 3.0, 8.0], [0.36, 0.48, 0.75, 0.6]) * (1 - out) \
        + 1.05 * np.interp(back, [0.8, 3.2, 5.0, 8.0], [0, 1, 1, 0.2]) * np.clip((y - 29.6) / 1.4, 0, 1) * (1 - out)     # the crest over it
    return smax(smax(-inside(x, y, LENS) - grow, LAMP_FOOT - y, 0.25), smax(-0.2 - back, z + 95.5, 0.3), 0.22)


def field(x, y, z):
    """The whole car, the greenhouse filleted into the body."""
    x = np.abs(x)
    f = -smax(-body(x, y, z), -house(x, y, z), 1.3)
    if np.min(z) < -94:
        f = np.where(z < -94, -smax(-f, -lamp_end(x, y, z), 0.7), f)
    return f


# ------------------------------------------------------------------ meshing

def gradient(p, f=field, e=0.05):
    g = np.stack([f(*(p + d).T) - f(*(p - d).T) for d in np.eye(3) * e], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12), np.linalg.norm(g, axis=1) / (2 * e)


def surface(step=0.6):
    """The car's half (x >= 0) as welded vertices and triangles, on the field to a hair."""
    x, y, z = np.arange(-2 * step, 38, step), np.arange(3.0, 59, step), np.arange(-109, 93, step)
    f = np.concatenate([field(np.abs(x)[:, None, None], y[None, :, None], zs[None, None, :]) for zs in np.array_split(z, 8)], 2)
    s = f < 0
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    n = tuple(d - 1 for d in f.shape)
    cut_ = lambda a, c: a[c[0]:c[0] + n[0], c[1]:c[1] + n[1], c[2]:c[2] + n[2]]
    count = sum(cut_(s, c).astype(np.int8) for c in corners)
    cell = np.argwhere((count > 0) & (count < 8))
    total, hits = np.zeros((len(cell), 3)), np.zeros(len(cell))
    for a in corners:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(1 if q == axis else a[q] for q in range(3))
            fa, fb = f[tuple((cell + a).T)], f[tuple((cell + b).T)]
            on = (fa < 0) != (fb < 0)
            t = np.where(on, fa / np.where(on, fa - fb, 1), 0)
            p = np.array(a, float) + t[:, None] * np.eye(3)[axis]
            total += p * on[:, None]
            hits += on
    v = (cell + total / hits[:, None]) * step + [x[0], y[0], z[0]]
    index = np.full(n, -1)
    index[tuple(cell.T)] = np.arange(len(cell))
    tris = []
    for axis in range(3):
        u, w = [(axis + 1) % 3, (axis + 2) % 3]
        a = np.moveaxis(s, (axis, u, w), (0, 1, 2))
        ix = np.moveaxis(index, (axis, u, w), (0, 1, 2))
        lo, hi = a[:-1, 1:-1, 1:-1], a[1:, 1:-1, 1:-1]
        i, j, k = np.nonzero(lo != hi)
        q = np.stack([ix[i, j, k], ix[i, j + 1, k], ix[i, j + 1, k + 1], ix[i, j, k + 1]], 1)
        out = lo[i, j, k]
        q = np.where(out[:, None], q, q[:, ::-1])
        q = q[(q >= 0).all(1)]
        tris += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    tris = np.concatenate(tris)
    for _ in range(4):
        p = np.abs(v * [1, 0, 0]) + v * [0, 1, 1]
        g, size = gradient(p)
        g[:, 0] *= np.where(v[:, 0] < 0, -1, 1)
        v = v - (field(*p.T) / np.maximum(size, 0.3)).clip(-0.4, 0.4)[:, None] * g
    v, tris = cut(v, tris, v[:, 0])[0]
    # The cut runs straight across the crease in the hood: seat its points on the crease itself.
    mid = np.abs(v[:, 0]) < 1e-4
    p = v[mid] * [0, 1, 1]
    for _ in range(12):
        g = np.stack([field(*(p + d).T) - field(*(p - d).T) for d in np.eye(3)[1:] * 0.02], 1) / 0.04
        step_ = field(*p.T) / np.maximum((g ** 2).sum(1), 0.05)
        p[:, 1:] -= np.clip(step_[:, None] * g, -0.2, 0.2)
    v[mid] = p
    return tidy(v, tris)


def tidy(v, t):
    """Welds, and drops what has no area."""
    _, first, back = np.unique(np.round(v * 2e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v, t = v[first], back.reshape(-1)[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    used, back = np.unique(t, return_inverse=True)
    return v[used], back.reshape(-1, 3)


def cut(v, t, d):
    """Splits a mesh where the vertices' values `d` cross zero: (the side above, below)."""
    d = np.where(np.abs(d) < 1e-6, 0.0, d)
    sides = []
    for s in (d, -d):
        keep = t[(s[t] >= 0).all(1) & (s[t] > 0).any(1)]
        mixed = t[(s[t] > 0).any(1) & (s[t] < 0).any(1)]
        points, tris, made, base = [], [keep], 0, len(v)
        up = (s[mixed] > 0).sum(1) + 0
        # Turn each so its odd corner comes first.
        for odd_up in (True, False):
            m = mixed[(up == 1) if odd_up else (up >= 2)]
            zero = np.zeros(len(m), bool)
            if odd_up:
                r = np.argmax(s[m] > 0, 1)
            else:
                r = np.argmax(s[m] < 0, 1)
            m = np.take_along_axis(m, (r[:, None] + np.arange(3)) % 3, 1)
            a, b, c = m.T
            pab = v[a] + (s[a] / (s[a] - s[b]))[:, None] * (v[b] - v[a]) if len(m) else np.zeros((0, 3))
            pac = v[a] + (s[a] / (s[a] - s[c]))[:, None] * (v[c] - v[a]) if len(m) else np.zeros((0, 3))
            i = base + made + np.arange(len(m))
            j = i + len(m)
            points += [pab, pac]
            made += 2 * len(m)
            tris += [np.stack([a, i, j], 1)] if odd_up else [np.stack([i, b, c], 1), np.stack([i, c, j], 1)]
        sides.append(tidy(np.concatenate([v] + points), np.concatenate(tris).astype(int)))
    return sides


def inside(p, q, outline):
    """Signed distance of points (p, q) to a closed outline, positive inside it."""
    ring = np.vstack([outline, outline[:1]])
    d = np.abs(to_path(p, q, ring))
    within = np.zeros(np.shape(d), bool)
    for a, b in zip(ring[:-1], ring[1:]):
        if a[1] == b[1]:
            continue
        cross = (a[1] > q) != (b[1] > q)
        within ^= cross & (p < a[0] + (q - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
    return np.where(within, d, -d)


def edges(v, t):
    """A mesh's open edges as runs of vertices: [(indices, closed)], longest first."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    key = np.sort(e, 1)
    _, first, n = np.unique(key, axis=0, return_index=True, return_counts=True)
    after = {}
    for a, b in e[first[n == 1]]:
        after.setdefault(int(a), []).append(int(b))
    into = {b for bs in after.values() for b in bs}
    runs = []
    while after:
        start = next((a for a in after if a not in into), next(iter(after)))
        run = [start]
        while after.get(run[-1]):
            here = run[-1]
            nxt = after[here].pop()
            if not after[here]:
                del after[here]
            run.append(nxt)
            if nxt == start:
                break
        closed = run[0] == run[-1] and len(run) > 2
        runs.append((run[:-1] if closed else run, closed))
    return sorted(runs, key=lambda r: -len(r[0]))
