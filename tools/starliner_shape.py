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
CENTER = line((96, 26.0), (91, 29.6), (86, 32.4), (82, 34.4), (78, 35.9), (74, 37.0), (70, 37.9), (66, 38.6), (60, 39.5), (54, 40.1), (46, 40.6), (28, 41.0),
              (10, 41.2), (-40, 40.6), (-57, 39.7), (-65, 38.6), (-75, 37.2), (-84, 35.6), (-91, 33.9), (-97, 32.1), (-102, 30.1), (-108, 26.6))
## The hood is one broad dome over the hollows beside it, with a faint crease along its middle:
## how far it stands over them along the hood, and how far forward its prow stands, by height.
KEEL = line((36, 0.0), (48, 0.5), (60, 1.3), (72, 2.1), (84, 2.7), (96, 2.8))
PROW = line((15.5, 0.0), (18.5, 1.1), (22, 2.5), (28, 3.0), (36, 3.0))
KEEL_WIDE = 8.5
CREST = line((90, 31.9), (82, 33.5), (75, 34.8), (60, 36.3), (45, 37.2), (25, 37.8), (0, 37.5), (-20, 36.9), (-37, 36.1), (-52, 35.5),
             (-66, 34.5), (-81, 33.0), (-93, 31.7), (-100, 30.9), (-101.6, 30.5), (-103, 29.8), (-106, 28.0))
CREST_X = line((84, 29.6), (60, 29.6), (25, 30.4), (0, 30.8), (-38, 30.5), (-70, 30.4), (-104, 29.8))
SEAM_X = line((90, 18.8), (80.8, 20.4), (28.7, 28.4), (0, 27.0), (-55, 26.4), (-66, 25.4), (-101, 23.7), (-106, 23.5))
SEAM = line((92, 27.5), (84, 31.0), (75, 33.2), (60, 35.2), (45, 36.7), (28, 37.9), (0, 38.4), (-45, 38.2), (-58, 37.3), (-66, 36.0),
            (-76, 34.0), (-85, 31.7), (-93, 28.8), (-101, 25.6), (-108, 22.6))
SEAM_SLOPE = line((90, -0.10), (70, -0.08), (28, -0.10), (0, -0.10), (-60, -0.10), (-75, 0.05), (-104, 0.05))
CREST_SLOPE = line((60, 0.0), (-50, 0.0), (-70, 0.45), (-85, 1.2), (-106, 2.1))
WIDTH = line((86, 34.0), (75, 34.6), (60, 35.0), (40, 34.9), (22, 34.7), (0, 34.9), (-22, 35.1), (-45, 34.85), (-60, 34.5),
             (-80, 33.3), (-104, 31.2))
SIDE = line((6, -3.6), (8, -2.5), (10, -1.7), (14, -0.75), (18, -0.2), (22, 0.0), (26, -0.1), (30, -0.65), (33, -1.45), (36, -2.7), (40, -4.8))
SHOULDER = line((86, 6.0), (70, 6.0), (45, 5.0), (20, 3.2), (-30, 2.6), (-50, 2.0), (-70, 1.2), (-106, 1.1))
# ------------------------------------------------------------------ and across its ends
NOSE = line((0, 87.1), (5, 86.9), (10, 86.4), (20, 85.0), (28, 83.0), (33, 81.6), (37, 80.2))
NOSE_LEAN = line((6, -8.0), (8.3, -5.0), (11, -2.4), (15, -0.7), (19, 0.0), (22, 0.0), (26, -0.6), (30, -2.0), (34, -4.6), (40, -9.5))
TAIL = line((0, -104.4), (12, -104.1), (24, -103.6), (31, -103.0), (36, -102.2))
TAIL_LEAN = 0.24
## The pressed line that runs from the front fender along the door and turns down at its end;
## the panel ahead of and below it is pressed IN, deepest at the line, and comes back out level
## with the rest over the next SPREAD inches.
SWEEP = np.array([(76, 30.6), (60, 31.3), (40, 31.9), (25, 32.1), (10, 31.8), (-2, 31.0), (-10, 30.0), (-15.5, 28.4), (-18.2, 26.2),
                  (-18.6, 24.0), (-17.4, 20.5), (-15.5, 16.0), (-14.0, 11.0), (-13.5, 6.0)])
PRESSED = 0.58
SPREAD = 15.0

## Wheel arches in the side view (z, y).
ARCH_FRONT = np.array([(39.4, 4), (39.9, 10.5), (42.0, 15.2), (45.2, 20.6), (48.6, 24.6), (53.0, 27.2), (60.0, 28.4), (67.0, 27.8),
                       (71.0, 25.4), (73.6, 21.6), (75.4, 17.0), (76.4, 12.0), (76.8, 4)])
ARCH_REAR = np.array([(-41.8, 4), (-42.4, 10.0), (-44.4, 15.6), (-47.2, 20.6), (-50.2, 23.5), (-54.5, 24.8), (-61.0, 25.0), (-66.8, 24.5),
                      (-70.8, 22.5), (-73.6, 18.8), (-75.8, 14.0), (-77.0, 10.0), (-77.6, 4)])

# ------------------------------------------------------------------ the greenhouse
ROOF = line((22, 46.0), (12, 52.8), (7.5, 54.6), (3.0, 55.6), (-7.5, 56.25), (-21.5, 55.7), (-27.0, 55.1), (-34.0, 54.0), (-40.5, 52.5),
            (-46.5, 50.6), (-51.0, 48.4), (-55.7, 45.2), (-61.0, 40.9), (-66.0, 36.4), (-76.0, 27.0))
ROOF_FALL = line((0, 0), (8, 0.18), (16, 0.85), (22, 1.9), (26, 3.0), (30, 4.6))
GLASS_SIDE = line((36, 30.4), (39, 29.8), (44, 28.8), (49, 27.7), (53, 26.7), (57, 25.6))
PILLAR_IN = line((20, 1.2), (8, 0.35), (-10, 0.0), (-32, 0.0), (-40, 0.6), (-48, 2.0), (-57, 4.4), (-64, 6.5))
SCREEN_FOOT = (41.2, 24.6)      # the windshield's middle: y, z,
SCREEN_RAKE = 1.31              # how far it leans back an inch of height, and
SCREEN_WRAP = 5.2               # how far back its sides are
BACK_WRAP = 14.0                # the roof runs on down through the rear window, whose sides come
BACK_FROM = -36.0               # this far forward, all of it by BACK_FROM less 14 inches


def smax(a, b, k):
    """The larger of the two, rounded over where they come within k of each other."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.maximum(a, b) + h * h * h * k / 6.0


def hermite(t, y0, y1, m0, m1):
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * m0 + (3 * t2 - 2 * t3) * y1 + (t3 - t2) * m1


def ridge(x):
    """1 on the centerline, falling away to either side as a dome does, bar the crease."""
    return 0.95 * np.exp(-(x / KEEL_WIDE) ** 2) + 0.05 * np.exp(-(np.hypot(x, 0.2) - 0.2) / 1.6)


def top(x, z):
    """The hood, cowl and deck with the fenders' crowns: height at (x, z)."""
    c, s, k, xs, xk = CENTER(z), SEAM(z), CREST(z), SEAM_X(z), CREST_X(z)
    ms, mk = SEAM_SLOPE(z), CREST_SLOPE(z)
    keel = KEEL(z)
    inner = hermite(np.clip(x / xs, 0, 1), c - keel, s, 0.0, ms * xs) + keel * ridge(x)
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


## The fender around the headlight: its middle, radius, and front.
LAMP = (29.5, 28.9)
LAMP_R = 4.75
LAMP_Z = 82.2


def body(x, y, z):
    a = (y - top(x, z)) * 0.93
    b = x - side(y, z)
    c = (z - NOSE(x) - NOSE_LEAN(y) - PROW(y) * ridge(x)) * 0.95
    d = (TAIL(x) + TAIL_LEAN * (32.0 - y) - z) * 0.96
    f = smax(a, b, SHOULDER(z) * 1.9)
    f = smax(f, c, 9.0 - 5.0 * np.clip((x - 20) / 8, 0, 1) - 4.0 * ridge(x))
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
    return np.maximum(smax(f, c, 2.6), 34.5 - y)      # it stands on the body, not through it


def field(x, y, z):
    """The whole car, the greenhouse filleted into the body."""
    return -smax(-body(x, y, z), -house(x, y, z), 1.3)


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
    return tidy(*cut(v, tris, v[:, 0])[0])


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
