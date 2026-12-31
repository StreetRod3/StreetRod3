#!/usr/bin/env python3
"""Finish Krzysztof Gorecki's FSO Syrena Sport shell into a car body GLB.

    python3 tools/syrena_to_glb.py reference/cars/syrena/full/syrena-sport-1960.glb
    python3 tools/syrena_to_glb.py --game assets/cars/syrena-sport-1960.glb

--game is the same car in a quarter of the triangles (tools/syrena_light.py), its colors in a
texture that marks the paint, as the game wants them; it needs Blender.

Source: reference/cars/syrena/Syrena_Sport.gltf, the outer body as one untextured piece, by
Krzysztof Gorecki. Everything it lacks is built here from numbers read off the 1961 scale
drawing of the car by Zdzislaw Grochowski (sheet 1; links in reference/cars/syrena/notes.md).
The shell lies on that drawing's lines, so both share one scale, set by the 2,300 mm wheelbase.

Points are written as the drawing gives them: `px` along the side view (nose left), `half`
from the centerline, `y` down the side view, all in the drawing's pixels; car() turns them
into the game's frame: Y up from the ground, nose along +Z, the driver's side +X, meters.

The interior and dash are in tools/syrena_interior.py, from the drawing's sheet 2. The steering
wheel is its own `driving_wheel` node, its +Z down the column, the gauges are pods with their
needles as the game turns them, and the rear bumper is `bumper_rear`. The engine bay behind
the back axle is in tools/syrena_bay.py; its lid is `engine_lid` and the tin that comes off with
the engine `bay_tin`. The license plates' holders are here and the plates
are the game's (PLATES). The roof is `hardtop`, a piece that comes off with its headliner, its
chrome, and the rear window, and the door windows are `glass_left` and `glass_right`.
"""
import json
import math
import os
import sys

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from challenger_interior import (blob, drop_degenerate, grid_tris, prism, revolve,  # noqa: E402
                                 rounded_rect, smooth_normals, tube)
import syrena_bay  # noqa: E402
import syrena_cloth  # noqa: E402
import syrena_interior  # noqa: E402
import syrena_under  # noqa: E402

SOURCE = os.path.join(ROOT, 'reference', 'cars', 'syrena', 'Syrena_Sport.gltf')

## The drawing: the wheel centers' distance and the lines the frame hangs on (px).
WHEELBASE_M = 2.300
WHEELBASE_PX = 526.0
M = WHEELBASE_M / WHEELBASE_PX
MID_PX = 534.0       # the side view's column at Z = 0
GROUND = 499.5       # its ground line
## The shell in the same frame: drawing px per model unit, and its origin's row.
UNIT_PX = 1.0 / 0.11186
SHELL_Y = 357.0

## The roof, half of it, front to back: rows of (half, y, px) from the centerline to the edge.
## The first is the windshield header, the last the rear window's arch; the edge runs back
## along the door glass, down the rear pillar and across its foot.
ROOF = [
    [(0, 231.5, 523.5), (40, 231.8, 524.5), (74, 232.6, 528), (94, 234, 532), (104, 235, 537), (114, 236.3, 545), (122, 238, 557)],
    [(0, 220.6, 558), (40, 221, 559), (79, 223, 562), (99, 226, 566), (110, 229.2, 571), (118, 233, 577), (123.5, 238, 584)],
    [(0, 218.6, 610), (40, 219, 611), (79, 221, 614), (99, 224, 617), (111, 228, 620), (120, 234, 623), (125, 241.5, 626)],
    [(0, 219.8, 655), (40, 220.2, 655.5), (79, 222.4, 657), (99, 226, 658), (113, 232, 659.5), (122, 240, 661), (127.5, 250, 662)],
    [(0, 225, 690), (40, 225.5, 690), (79, 228.6, 688.5), (99, 233.5, 686), (115, 243, 682.5), (125, 256, 678.5), (131.5, 272, 675)],
    [(0, 235.5, 712), (40, 236.3, 711.5), (79, 240.5, 708), (99, 247, 702.5), (117, 260, 693), (129, 278, 681), (137, 298, 669)],
    [(0, 241.5, 722), (40, 242.6, 721.5), (79, 247.5, 717.5), (99, 254.5, 711.5), (118, 268.5, 700), (131, 290, 682), (140.3, 319.5, 664)],
    [(0, 249, 731), (40, 250, 730.5), (79, 255, 727), (99, 262, 722), (119, 275, 713), (131, 291, 701.5), (141, 318, 681)],
]
ROOF_THICK = 0.014
RAIL_R = 0.0062        # the windshield frame's top rail

## The windshield pillar, foot and head (half, y, px).
PILLAR = ((139.6, 310.5, 503.0), (122.0, 239.5, 560.0))

## The rear bumper, one side, from the middle out and around to its tip on the fender:
## (half, px, top y, bottom y).
BUMPER = [
    (0, 969, 425.5, 439), (60, 968, 425.5, 439), (92, 967, 425.5, 439), (104, 967.5, 423, 437.5),
    (114, 969, 415, 433), (124, 971.5, 408.5, 428.5), (136, 975, 405.5, 426.5), (148, 976.5, 405.5, 426.5),
    (157, 973, 405.8, 426.5), (163.5, 963, 406.2, 426.3), (167, 946, 407, 426), (168.8, 925, 407.5, 425),
    (169.8, 900, 408.5, 424), (170, 883, 410.5, 421.5), (169.5, 875, 414.5, 417.5),
]
BUMPER_OUT = 0.016    # how far its face stands out, and
BUMPER_CLEAR = 0.006  # how far its back keeps off the body

GRILLE_BARS = 8
GRILLE_UPRIGHTS = 30
LAMP_HALF, LAMP_Y = 129.0, 345.0       # headlights
PARK_HALF, PARK_Y = 122.5, 403.5       # parking lamps in the grille
TAIL_HALF, TAIL_Y = 145.5, 382.5       # tail lamps
TAIL_W, TAIL_H = 23.0, 30.0

## name: (color, metallic, roughness, alpha)
# The plates' middles and the way they face, for the car's file; 12 x 6 inches, a bit over
# the metal behind them.
PLATES = {'front': ((0.0, 0.361, 1.946), (0.0, 0.1, 0.995)), 'rear': ((0.0, 0.478, -1.8655), (0.0, 0.0, -1.0))}
PLATE_SIZE = (0.3028, 0.1504)
SIDES = {1: 'left', -1: 'right'}
# The pieces of the car the game has a use for on their own, by what their parts' keys start
# with: what strips, opens, comes off with the engine and blinks.
NODES = {'bumper': 'bumper_rear', 'lid:': 'engine_lid', 'tin:': 'bay_tin', 'top:': 'hardtop',
         'glass_left:': 'glass_left', 'glass_right:': 'glass_right',
         **{f'indicator_{end}_{side}:': f'indicator_{end}_{side}' for end in ('front', 'rear') for side in ('left', 'right')}}
CREASE = 38.0                   # degrees; sharper edges than this show
GAME_TOLERANCE = 0.0008         # how far --game may move a surface
KEPT = ('suede_black',)          # whose shading that must not change either
CELL = 64                       # pixels to a color in the game's palette

MATERIALS = {
    'paint': ((0.62, 0.075, 0.03), 0.0, 0.18, 1.0),
    'roof': ((0.012, 0.012, 0.014), 0.0, 0.08, 1.0),
    'headliner': ((0.72, 0.68, 0.56), 0.0, 0.85, 1.0),
    'chrome': ((0.82, 0.82, 0.84), 1.0, 0.09, 1.0),
    'grille': ((0.80, 0.81, 0.82), 0.55, 0.30, 1.0),
    'aluminum': ((0.62, 0.63, 0.65), 1.0, 0.35, 1.0),
    'rubber': ((0.018, 0.018, 0.018), 0.0, 0.7, 1.0),
    'dark': ((0.01, 0.01, 0.01), 0.0, 0.9, 1.0),
    'glass': ((0.85, 0.92, 0.92), 0.0, 0.03, 0.16),
    'lens': ((0.95, 0.97, 1.0), 0.0, 0.05, 0.28),
    'amber': ((0.85, 0.22, 0.01), 0.0, 0.12, 1.0),
    'red': ((0.36, 0.008, 0.01), 0.0, 0.12, 1.0),
    'board': ((0.055, 0.050, 0.045), 0.0, 0.95, 1.0),
    'undercoat': ((0.022, 0.021, 0.020), 0.0, 0.92, 1.0),
    'tin': ((0.03, 0.03, 0.032), 0.2, 0.5, 1.0),
}


def car(half, y, px):
    return np.stack(np.broadcast_arrays(np.asarray(half, float) * M, (GROUND - np.asarray(y, float)) * M,
                                        (MID_PX - np.asarray(px, float)) * M), -1)


def mirrored(tris):
    return (tris * [-1, 1, 1])[:, ::-1]


# ----------------------------------------------------------------------------- the shell

def load_shell():
    """The shell in the car's frame: welded vertices and faces."""
    gltf = json.load(open(SOURCE))
    data = open(os.path.join(os.path.dirname(SOURCE), gltf['buffers'][0]['uri']), 'rb').read()

    def accessor(i):
        a = gltf['accessors'][i]
        v = gltf['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        t = np.dtype({5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']])
        step = v.get('byteStride') or n * t.itemsize
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        rows = np.lib.stride_tricks.as_strided(np.frombuffer(data, 'u1')[start:], (a['count'], n * t.itemsize), (step, 1))
        return np.ascontiguousarray(rows).view(t).reshape(-1, n)

    prims = [m['primitives'][0] for m in gltf['meshes']]
    v = accessor(prims[0]['attributes']['POSITION']).astype(float)
    f = np.vstack([accessor(p['indices']).reshape(-1, 3) for p in prims]).astype(int)
    _, first, inverse = np.unique(np.round(v * 1e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v, f = v[first], inverse.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    pos = np.stack([v[:, 0] * UNIT_PX * M, v[:, 2] * UNIT_PX * M + (GROUND - SHELL_Y) * M, -v[:, 1] * UNIT_PX * M], 1)
    return pos, f


def openings(f):
    """The shell's open edges, as closed runs of vertices, longest first."""
    edges = {(int(a), int(b)) for t in f for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    after = {}
    for a, b in edges:
        if (b, a) not in edges:
            after.setdefault(a, []).append(b)
    runs = []
    while after:
        run = [next(iter(after))]
        while after.get(run[-1]):
            here = run[-1]
            nxt = after[here].pop()
            if not after[here]:
                del after[here]
            if nxt == run[0]:
                break
            run.append(nxt)
        runs.append(run)
    return sorted(runs, key=len, reverse=True)


class Shell:
    def __init__(self):
        self.pos, self.faces = load_shell()
        self.tris = self.pos[self.faces]
        n = np.cross(self.tris[:, 1] - self.tris[:, 0], self.tris[:, 2] - self.tris[:, 0])
        self.nrm = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        self.runs = [self.pos[r] for r in openings(self.faces)]

    def hit(self, axis, side, point):
        """The first of the shell met coming in along `axis` from its `side` (+1 or -1) end
        through `point`: (where, normal there facing out), or None."""
        u, v = [a for a in range(3) if a != axis]
        a, b, c = self.tris[:, 0], self.tris[:, 1], self.tris[:, 2]
        pu, pv = point[u], point[v]

        def side_of(p, q):
            return (q[:, u] - p[:, u]) * (pv - p[:, v]) - (q[:, v] - p[:, v]) * (pu - p[:, u])

        wa, wb, wc = side_of(b, c), side_of(c, a), side_of(a, b)
        inside = ((wa >= 0) & (wb >= 0) & (wc >= 0)) | ((wa <= 0) & (wb <= 0) & (wc <= 0))
        total = wa + wb + wc
        inside &= np.abs(total) > 1e-14
        k = np.nonzero(inside)[0]
        if not len(k):
            return None
        d = (wa[k] * a[k, axis] + wb[k] * b[k, axis] + wc[k] * c[k, axis]) / total[k]
        best = np.argmax(d * side)
        where = np.array(point, float)
        where[axis] = d[best]
        n = self.nrm[k[best]]
        return where, n * (1 if n[axis] * side >= 0 else -1)


# ------------------------------------------------------------------------------- shapes

def resample(path, n):
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    keep = np.r_[True, np.diff(s) > 1e-9]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s[keep], path[keep, i]) for i in range(path.shape[1])], 1)


def smooth(path, n, kind=CubicSpline):
    """A curve through the points of `path`, as n points evenly spread."""
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    fine = np.stack([kind(s, path[:, i])(np.linspace(0, s[-1], n * 8)) for i in range(path.shape[1])], 1)
    return resample(fine, n)


def strip(path, normals, width, height, taper=0.0, n=7):
    """A raised molding along a path on the body: a half oval `width` across, `height` high,
    narrowing over the last `taper` meters at both ends."""
    path, normals = np.asarray(path, float), np.asarray(normals, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    rows = []
    for k, p in enumerate(path):
        t = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        t /= np.linalg.norm(t)
        up = normals[k] - (normals[k] @ t) * t
        up /= np.linalg.norm(up)
        across = np.cross(t, up)
        w = 1.0
        if taper:
            w = math.sqrt(min(1.0, max(0.02, min(s[k], s[-1] - s[k]) / taper)))
        a = np.linspace(-1, 1, n) * math.pi / 2
        rows.append(p - 0.002 * up + w * (np.sin(a)[:, None] * across * width / 2 + np.cos(a)[:, None] * up * (height + 0.002)))
    return grid_tris(np.array(rows))


def roof_grid(nu=61, nv=49):
    """The roof as a grid of points: rows front to back, columns right edge to left."""
    rows = [np.array([(-h, y, p) for h, y, p in r[:0:-1]] + list(r), float) for r in ROOF]
    at = []
    for r in rows:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]
        at.append(s / s[-1])
    u = np.mean(at, 0)
    u = (u + 1 - u[::-1]) / 2
    fine = np.linspace(0, 1, nu)
    across = np.array([CubicSpline(u, r)(fine) for r in rows])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(across, axis=0), axis=2).mean(1))]
    grid = PchipInterpolator(s / s[-1], across, axis=0)(np.linspace(0, 1, nv))
    return car(grid[..., 0], grid[..., 1], grid[..., 2])


def grid_normals(g):
    n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    return n if n[len(n) // 2, n.shape[1] // 2, 1] > 0 else -n


def between(low, high, n, bulge):
    """A pane between two edges, bowed `bulge` meters outward along `bulge`'s direction."""
    t = np.linspace(0, 1, n)[:, None, None]
    arch = np.sin(np.linspace(0, math.pi, n))[:, None, None]
    return low[None] * (1 - t) + high[None] * t + arch * np.asarray(bulge)[None]


def facing(tris, way):
    """The triangles turned so that, on the whole, they face `way`."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]).sum(0)
    return tris if n @ np.asarray(way, float) > 0 else tris[:, ::-1]


# -------------------------------------------------------------------------------- parts

def greenhouse(shell, parts):
    """The windshield, the door glass, and the hardtop with its rear window (`top:`). What
    is left with that off and the glass down has its own finished edges."""
    grid = roof_grid()
    n = grid_normals(grid)
    inner = grid - n * ROOF_THICK
    parts['top:roof'].append(facing(grid_tris(grid), (0, 1, 0)))
    parts['top:headliner'].append(facing(grid_tris(inner), (0, -1, 0)))
    rim = [np.concatenate([a[0], a[1:, -1], a[-1, -2::-1], a[-2:0:-1, 0]]) for a in (grid, inner)]
    parts['top:rubber'].append(grid_tris(np.array(rim), closed_u=True))

    cowl = shell.runs[1]
    half, px = cowl[:, 0] / M, MID_PX - cowl[:, 2] / M
    # The windshield, from the cowl's edge up to the header.
    front = cowl[px < 505]
    front = front[np.argsort(np.arctan2(front[:, 0], front[:, 2] + 0.35))]
    front = np.concatenate([car(*[[v] for v in (-PILLAR[0][0], PILLAR[0][1], PILLAR[0][2])]),
                            front[np.abs(front[:, 0]) < 139.2 * M], car(*[[v] for v in PILLAR[0]])])
    base = resample(front, 61)
    header = resample(inner[0], 61)
    header[:, 1] -= 0.012
    out = np.stack([base[:, 0] * 0.4, np.zeros(61), np.full(61, 0.35)], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    parts['glass'].append(facing(grid_tris(between(base, header, 13, out * 0.012)), (0, 0.3, 1)))
    parts['rubber'] += [tube(base + [0, 0.003, 0], 0.008, 8), tube(header, 0.008, 8)]
    parts['chrome'].append(tube(resample(grid[0], 61) + [0, -0.004, 0.002], 0.0055, 8))
    # The frame's top rail, inside the roof's front edge while that is on.
    parts['chrome'].append(tube(resample((grid[0] + inner[0]) / 2, 61) + [0, -0.001, -0.005], RAIL_R, 12))

    # The wipers, parked: both lie toward the driver's side, one pivot either side of the middle.
    pane = between(base, header, 13, out * 0.012)

    def on_glass(half_px, t, off):
        i = np.interp(half_px * M, pane[0, :, 0], np.arange(61))
        a, b, f = int(i), min(int(i) + 1, 60), i - int(i)
        col = pane[:, a] * (1 - f) + pane[:, b] * f
        q = np.array([np.interp(t, np.linspace(0, 1, 13), col[:, k]) for k in range(3)])
        return q + off * np.array([0.0, 0.75, 0.66])

    for pivot in (-31.0, 41.0):
        foot = on_glass(pivot, 0.0, 0.0) + [0, 0.004, 0.030]
        parts['chrome'].append(revolve([(0.0, 0.016), (0.008, 0.014), (0.011, 0.006), (0.012, -0.012)], (foot, (0, 0.8, 0.6), (1, 0, 0)), 16))
        parts['chrome'].append(tube([foot + [0, 0.010, 0.006], on_glass(pivot + 18, 0.075, 0.022), on_glass(pivot + 36, 0.135, 0.014)], 0.0028, 8))
        blade = [on_glass(pivot + d, 0.135 + (d - 36) * 0.0022, 0.0075) for d in np.linspace(8, 64, 12)]
        parts['rubber'].append(tube(blade, 0.0042, 6))
        parts['chrome'].append(tube([q + [0, 0.004, 0.003] for q in blade[1:-1]], 0.0024, 6))

    # The rear window, from the roof's arch down to the deck.
    rear = cowl[px > 681]
    rear = rear[np.argsort(np.arctan2(rear[:, 0], -rear[:, 2] - 0.4))]
    low = resample(rear, 61)
    low[:, 1] += 0.004
    arch = resample(inner[-1], 61)
    out = np.stack([low[:, 0] * 0.6, np.full(61, 0.25), np.full(61, -0.3)], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    parts['top:glass'].append(facing(grid_tris(between(low, arch, 13, out * 0.014)), (0, 0.5, -1)))
    parts['top:rubber'] += [tube(low, 0.009, 8), tube(resample(grid[-1], 61), 0.006, 8)]
    # The molding round the opening that the hardtop sits on.
    seat = cowl[px > 662]
    seat = resample(seat[np.argsort(np.arctan2(seat[:, 0], -seat[:, 2] - 0.4))], 90)
    parts['chrome'].append(tube(seat + [0, 0.001, 0], 0.0055, 8))

    # The door glass and its frame, one side and its mirror image.
    edge = grid[:, -1]
    k = int(np.argmin(np.abs(edge[:, 1] - (GROUND - 319) * M) + (edge[:, 2] < (MID_PX - 672) * M)))
    rail = resample(edge[:k + 1], 40)
    foot, head = car(*PILLAR[0]), car(*PILLAR[1])
    sill = cowl[(half > 100) & (px > 506) & (px < 662)]
    sill = sill[np.argsort(-sill[:, 2])]
    outline = np.concatenate([foot[None], head[None], rail[2:], sill[::-1]])
    middle = np.array([0.0, (GROUND - 278) * M, (MID_PX - 600) * M])
    middle[0] = 131.5 * M
    pane = np.stack([np.broadcast_to(middle, (len(outline), 3)), outline, np.roll(outline, -1, 0)], 1)
    for side in SIDES:
        parts[f'glass_{SIDES[side]}:glass'].append(facing(pane, (1, 0, 0)) if side > 0 else mirrored(facing(pane, (1, 0, 0))))
    door = {'top:chrome': [tube(rail, 0.0065, 8)]}
    door['chrome'] = [tube(resample(np.stack([foot, head]), 12) + [0.002, 0, 0.004], 0.009, 8)]
    # The cap on the corner, where the top rail, the pillar, and its seal all end.
    door['chrome'].append(blob((0.0125, 0.0095, 0.0185), head + [-0.002, -0.003, -0.006], e=(0.6, 0.7), nu=20, nv=12))
    inset = np.array([-0.004, -0.013, 0.0])
    gasket = np.concatenate([resample(np.stack([foot, head]), 12)[:-1] + [-0.004, 0, -0.016], rail[1:-1] + inset])
    aft = rail[1:-1, 2] < (MID_PX - 655) * M
    gasket[11:][aft] += [0, 0.008, 0.012]
    # The seal up the pillar stays with it, and the one along the roof goes with that.
    door['rubber'] = [tube(gasket[:12], 0.009, 8), tube(resample(np.concatenate([foot[None], sill]), 30), 0.006, 8)]
    door['top:rubber'] = [tube(gasket[11:], 0.009, 8)]
    for name, meshes in door.items():
        for m in meshes:
            parts[name] += [m, mirrored(m)]
    return grid


def on_side(shell, points, off=0.0):
    """Points of the side view (px, y) laid on the left side of the body: (where, normals)."""
    got = [shell.hit(0, 1, car(0, y, px)) for px, y in points]
    got = [g for g in got if g is not None]
    where, n = np.array([g[0] for g in got]), np.array([g[1] for g in got])
    n = np.array([n[max(0, i - 2):i + 3].mean(0) for i in range(len(n))])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return where + off * n, n


def side_trim(shell, parts):
    # The spear over the front wheel and down the door, and the short one on the rear fender.
    for line, width in (([(168, 347), (182, 341), (205, 336.5), (250, 333), (300, 334), (360, 338.5), (420, 346), (480, 356), (530, 365.5), (577, 376.5)], 0.013),
                        ([(699, 353), (700.5, 347), (708, 344.5), (740, 343.5), (780, 344.5), (820, 347.5), (860, 352), (900, 357.5), (934, 363.5)], 0.010)):
        where, n = on_side(shell, smooth(line, 70))
        m = strip(where, n, width, 0.007, taper=0.05)
        parts['chrome'] += [m, mirrored(m)]
    # The door handle: a bar on two feet, with the push button at its rear end.
    where, n = on_side(shell, [(607, 340.5), (627, 340.5), (646, 340.5)])
    bar = smooth(np.array([where[0] + 0.006 * n[0], where[1] + 0.026 * n[1], where[2] + 0.024 * n[2]]), 14)
    m = [strip(bar, np.repeat(n[1:2], 14, 0), 0.017, 0.007, taper=0.03),
         facing(strip(bar, np.repeat(-n[1:2], 14, 0), 0.017, 0.003, taper=0.03), -n[1])]
    m.append(revolve([(0.0, 0.034), (0.010, 0.032), (0.013, 0.026), (0.013, -0.004)], (where[2], n[2], (0, 1, 0)), 18))
    parts['chrome'] += m + [mirrored(q) for q in m]


def badge(shell, chrome, px, r):
    """The round FSO badge on the hood or the trunk lid."""
    where, n = shell.hit(1, 1, car(0, 0, px))
    chrome.append(revolve([(r - 0.007, 0.002), (r - 0.005, 0.006), (r - 0.002, 0.006), (r, -0.004)], (where, n, (1, 0, 0)), 28))
    along = np.cross((1, 0, 0), n)
    for a, b in ((np.array([1.0, 0, 0]), along), (along, np.array([1.0, 0, 0]))):
        chrome.append(prism([(-r + 0.004, -0.003), (r - 0.004, -0.003), (r - 0.004, 0.003), (-r + 0.004, 0.003)], -0.004, 0.005, (where, a, b, n)))


def nose(shell, parts):
    mouth = shell.runs[2]
    top = mouth[mouth[:, 1] > (GROUND - 403) * M]
    bottom = mouth[mouth[:, 1] <= (GROUND - 403) * M]
    top, bottom = top[np.argsort(top[:, 0])], bottom[np.argsort(bottom[:, 0])]
    reach = np.abs(mouth[:, 0]).max()

    def upper(x):
        return np.interp(x, top[:, 0], top[:, 1])

    def lower(x):
        return np.interp(x, bottom[:, 0], bottom[:, 1])

    def depth(x):  # the grille follows the lip's curve, a little way in
        return (MID_PX - (101 + 0.00125 * (np.asarray(x) / M) ** 2)) * M

    # The grille: flat bars across, short uprights between them.
    def slat(points, tall, deep):
        rows = [[p + [0, tall / 2, -deep], p + [0, tall / 2, 0], p + [0, -tall / 2, 0], p + [0, -tall / 2, -deep]] for p in points]
        return facing(grid_tris(np.array(rows)), (0, 0, 1))

    lo, hi = lower(0.0), upper(0.0)
    for k in range(GRILLE_BARS):
        share = (k + 0.5) / GRILLE_BARS
        x = np.linspace(-reach + 0.004, reach - 0.004, 81)
        y = lower(x) + share * (upper(x) - lower(x))
        parts['grille'].append(slat(np.stack([x, y, depth(x)], 1), 0.0045, 0.018))
    for x in np.linspace(-reach, reach, GRILLE_UPRIGHTS + 2)[1:-1]:
        y0, y1 = lower(x), upper(x)
        z = float(depth(x)) - 0.002
        w = 0.0024
        a = np.array([[[x - w, y, z - 0.016], [x - w, y, z], [x + w, y, z], [x + w, y, z - 0.016]] for y in (y0, y1)])
        parts['grille'].append(facing(grid_tris(a), (0, 0, 1)))
    # What shows between them.
    x = np.linspace(-reach, reach, 41)
    back = np.array([np.stack([x, f(x), np.full(41, mouth[:, 2].min() + 0.001)], 1) for f in (lower, upper)])
    parts['dark'].append(facing(grid_tris(back), (0, 0, 1)))

    for side in (1, -1):
        # Parking lamps, round, standing out of the grille.
        c = car(side * PARK_HALF, PARK_Y, 0)
        c[2] = depth(c[0])
        frame = (c, (0, 0, 1), (1, 0, 0))
        parts['chrome'].append(revolve([(0.030, -0.03), (0.032, 0.012), (0.030, 0.019), (0.026, 0.020), (0.024, 0.014)], frame, 28))
        parts[f'indicator_front_{SIDES[side]}:lens'].append(revolve([(0.0255, 0.014), (0.022, 0.022), (0.014, 0.028), (0.0, 0.031)], frame, 28))
        parts['aluminum'].append(revolve([(0.025, 0.013), (0.012, 0.003), (0.0, 0.0)], frame, 28))
        # Headlights in the fenders' cups.
        ring = [r for r in shell.runs[3:] if len(r) < 60 and np.sign(r[:, 0].mean()) == side and abs(r[:, 0].mean()) > 0.4][0]
        c = (ring.min(0) + ring.max(0)) / 2
        c[2] = (MID_PX - 150.0) * M
        frame = (c, (0, 0, 1), (1, 0, 0))
        parts['chrome'].append(revolve([(0.079, -0.012), (0.0805, 0.004), (0.079, 0.011), (0.075, 0.014), (0.071, 0.011), (0.070, 0.004)], frame, 48))
        parts['lens'].append(revolve([(0.0715, 0.008), (0.066, 0.016), (0.052, 0.026), (0.030, 0.033), (0.0, 0.036)], frame, 48))
        parts['chrome'].append(revolve([(0.071, 0.006), (0.060, -0.018), (0.040, -0.038), (0.018, -0.047), (0.0, -0.048)], frame, 48))

    # The hood scoop's bright lip, over its opening.
    gap = shell.runs[-1] if len(shell.runs[-1]) > 60 else shell.runs[3]
    gap = [r for r in shell.runs if abs(r[:, 0].mean()) < 0.02 and np.ptp(r[:, 0]) < 0.4][0]
    lip = gap[gap[:, 1] > gap[:, 1].mean()]
    lip = resample(lip[np.argsort(lip[:, 0])], 31)
    across = []
    for p in lip:
        q = p + [0, 0, -0.012]
        got = shell.hit(1, 1, q)
        across.append(got[0] if got is not None else q)
    across = np.array(across)
    parts['chrome'].append(strip(across + [0, 0, 0.012], np.tile([0, 0.9, 0.45], (31, 1)), 0.026, 0.006, n=9))
    # Dark inside, just behind the opening and no wider than it.
    lo, hi = gap.min(0), gap.max(0)
    x = np.linspace(lo[0] + 0.011, hi[0] - 0.011, 31)
    under, over = gap[gap[:, 1] <= gap[:, 1].mean()], gap[gap[:, 1] > gap[:, 1].mean()]
    edge = [np.interp(x, g[np.argsort(g[:, 0]), 0], g[np.argsort(g[:, 0]), 1]) for g in (under, over)]
    parts['dark'].append(facing(grid_tris(np.array([np.stack([x, e, np.full(31, lo[2] - 0.006)], 1) for e in edge])), (0, 0, 1)))


def tail(shell, parts):
    # The lamps: upright and square, leaning with the fender's end; amber over red.
    corners = rounded_rect(TAIL_W * M, TAIL_H * M, 0.022, 8)
    c = car(TAIL_HALF, TAIL_Y, 965.0)
    up = car(0, 368, 970) - car(0, 398, 961)
    up /= np.linalg.norm(up)
    right = np.array([1.0, 0, 0])
    out = np.cross(up, right)
    out = out if out[2] < 0 else -out

    def ring(scale, h):
        k = 1 - scale / np.abs(corners).max(0)
        return c + corners[:, :1] * k[0] * right + corners[:, 1:] * k[1] * up + h * out

    lamp = {'rubber': [grid_tris(np.array([ring(0, -0.075), ring(0, 0.0)]), closed_u=True)],
            'chrome': [grid_tris(np.array([ring(0, -0.002), ring(0, 0.004), ring(0.003, 0.006), ring(0.007, 0.004), ring(0.007, -0.002)]), closed_u=True)]}
    w, h = TAIL_W * M / 2 - 0.007, TAIL_H * M / 2 - 0.007
    for name, lo, hi in (('red', -1.0, -0.02), ('amber', 0.02, 1.0)):
        a, b = np.linspace(-1, 1, 21), np.linspace(lo, hi, 13)
        aa, bb = np.meshgrid(a, b)
        # Rounded corners: rows near the ends draw in.
        drop = np.maximum(0, np.abs(bb) * h - (h - 0.017))
        width = w - 0.017 + np.sqrt(np.maximum(0, 0.017 ** 2 - drop ** 2))
        bow = 0.012 * (1 - aa ** 4) * (1 - bb ** 4) + 0.001
        lamp[name] = [c + (aa * width)[..., None] * right + (bb * h)[..., None] * up + bow[..., None] * out]
        lamp[name] = [facing(grid_tris(lamp[name][0]), out)]
    lamp['dark'] = [facing(grid_tris(np.array([ring(0.006, 0.0), ring(0.045, 0.0)]), closed_u=True), out),
                    prism([(-w, -0.002), (w, -0.002), (w, 0.002), (-w, 0.002)], 0, 0.009, (c, right, up, out))]
    for name, meshes in lamp.items():
        for m in meshes:
            for side, own in ((1, m), (-1, mirrored(m))):
                parts[f'indicator_rear_{SIDES[side]}:amber' if name == 'amber' else name].append(own)

    # The bumper: one hand-made piece, its ends kicked up and carried around the fenders.
    line = np.array(BUMPER, float)
    full = np.concatenate([line[:0:-1] * [-1, 1, 1, 1], line])
    full = smooth(full, 141, PchipInterpolator)
    mid = car(full[:, 0], (full[:, 2] + full[:, 3]) / 2, full[:, 1])
    tall = (full[:, 3] - full[:, 2]) * M
    t = np.gradient(mid, axis=0)
    out = np.cross(t, [0, 1.0, 0])
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    if out[70, 2] > 0:
        out = -out
    # Kept clear of the body all the way along.
    push = np.zeros(len(mid))
    for i, p in enumerate(mid):
        for dy in (-tall[i] / 2, 0, tall[i] / 2):
            q = p + [0, dy, 0]
            axis = 2 if abs(out[i, 2]) > 0.7 else 0
            got = shell.hit(axis, np.sign(out[i, axis]), q)
            if got is not None:
                push[i] = max(push[i], (got[0] - q) @ out[i] + BUMPER_CLEAR)
    if push.max() > 0:
        print(f'bumper moved out up to {push.max() * 1000:.0f} mm to clear the body')
        push = np.maximum(push, np.convolve(np.pad(push, 6, 'edge'), np.ones(13) / 13, 'valid'))
        mid = mid + push[:, None] * out
    shape = [(-1.0, -0.2), (-0.97, 0.25), (-0.7, 0.62), (-0.3, 0.88), (0.1, 1.0), (0.45, 0.86), (0.8, 0.5), (0.98, 0.15), (1.0, -0.2)]
    ends = np.minimum(1, np.minimum(np.arange(141), np.arange(141)[::-1]) / 6 + 0.25)
    rows = np.array([[mid[i] + [0, v * tall[i] / 2, 0] + BUMPER_OUT * d * ends[i] * out[i] for v, d in shape] for i in range(141)])
    parts['bumper'].append(facing(grid_tris(rows), (0, 0, -1)))
    back = np.array([[r[0], r[-1]] for r in rows])
    parts['bumper'].append(facing(grid_tris(back), (0, 0, 1)))
    for s in (1, -1):  # its brackets, into the tail panel
        p = car(s * 70, 432, 966)
        got = shell.hit(2, -1, p)
        inner = got[0][2] + 0.02 if got is not None else p[2] + 0.06
        parts['bumper_dark'].append(prism([(-0.02, -0.014), (0.02, -0.014), (0.02, 0.014), (-0.02, 0.014)], p[2] + 0.004, inner, ((p[0], p[1], 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))))

    # The trunk lid's hinges and the filler cap, on the right.
    for s in (1, -1):
        pts = [shell.hit(1, 1, car(s * 77, 0, px)) for px in np.linspace(795, 831, 14)]
        parts['lid:chrome'].append(strip([p[0] for p in pts], [p[1] for p in pts], 0.018, 0.010, taper=0.02))
    where, n = shell.hit(1, 1, car(-115, 0, 795.5))
    parts['chrome'].append(revolve([(0.0, 0.014), (0.010, 0.014), (0.012, 0.010), (0.030, 0.009), (0.035, 0.006), (0.037, -0.004)], (where, n, (1, 0, 0)), 32))


def plates(parts):
    """What the license plates are fixed to: a metal back, on two blocks at the front, where
    it hangs off the grille opening's lower lip. The game puts the plates on (`plates` in
    the car's file), at PLATES."""
    for end, (where, normal) in PLATES.items():
        n = np.array(normal, float)
        n /= np.linalg.norm(n)
        right = np.cross([0, 1.0, 0], n)
        up = np.cross(n, right)
        frame = (np.array(where, float), right, up, n)
        w, h = PLATE_SIZE[0] / 2, PLATE_SIZE[1] / 2
        parts['aluminum'].append(prism([(-w, -h), (w, -h), (w, h), (-w, h)], -0.0025, -0.001, frame))
        for x in (-0.09, 0.09):
            for y, deep in ((-0.036, 0.035),) if end == 'front' else ((-0.06, 0.016), (0.055, 0.016)):
                parts['dark'].append(prism([(x - 0.012, y - 0.007), (x + 0.012, y - 0.007), (x + 0.012, y + 0.007), (x - 0.012, y + 0.007)], -deep, -0.002, frame))


def flatten_sill(shell):
    """The crease that comes down the door runs on across the sill in the shell; on the car
    it stops at the sill's top. The sill there is drawn straight between either side of it."""
    pos = shell.pos
    px, y = MID_PX - pos[:, 2] / M, GROUND - pos[:, 1] / M
    for i in np.nonzero((y > 442) & (px > 500) & (px < 592) & (np.abs(pos[:, 0]) > 0.6))[0]:
        side = np.sign(pos[i, 0])
        ends = [shell.hit(0, side, car(0, min(y[i], 456.0), q)) for q in (500, 592)]
        if None not in ends:
            t = (px[i] - 500) / 92
            pos[i, 0] = ends[0][0][0] * (1 - t) + ends[1][0][0] * t
    shell.tris = pos[shell.faces]


def body(shell, parts):
    flatten_sill(shell)
    shell.lid_z = car(0, 0, 880)[2]
    shell.lid = syrena_bay.cut_lid(shell)
    mid = shell.tris.mean(1)
    px, y = MID_PX - mid[:, 2] / M, GROUND - mid[:, 1] / M
    sill = (y > 441.5) & (px > 331) & (px < 690) & (np.abs(mid[:, 0]) > 0.55)
    parts['paint'].append(shell.tris[~sill & ~shell.lid])
    parts['aluminum'].append(shell.tris[sill])


def assemble():
    """The shell, everything on it by material, the steering wheel and the gauges."""
    shell = Shell()
    parts = {k: [] for k in (*MATERIALS, 'bumper', 'bumper_dark', 'lid:paint', 'lid:chrome', 'tin:tin', 'tin:rubber', 'tin:aluminum',
                             'top:roof', 'top:headliner', 'top:rubber', 'top:glass', 'top:chrome', 'glass_left:glass', 'glass_right:glass',
                             *(f'{k}{"lens" if "front" in k else "amber"}' for k in NODES if k.startswith('indicator')))}
    body(shell, parts)
    greenhouse(shell, parts)
    side_trim(shell, parts)
    badge(shell, parts['chrome'], 136.5, 0.034)
    badge(shell, parts['lid:chrome'], 917.0, 0.034)
    nose(shell, parts)
    tail(shell, parts)
    plates(parts)
    front = syrena_bay.build(shell, parts, M, car(0, 0, syrena_bay.AXLE_PX)[2])
    syrena_under.build(shell, parts, M, car)
    steering, dials = syrena_interior.build(car, parts, M, shell.runs[1])
    return shell, {k: v for k, v in parts.items() if v}, steering, dials


def exterior():
    return assemble()[:2]


def lightened(parts, steering):
    """The same for the game: fewer triangles, and the shading of all of them."""
    from syrena_light import lighten
    pieces, homes = [], []
    for home, meshes in [((0, k), v) for k, v in parts.items()] + [((1, k), v) for k, v in steering[0].items()]:
        meshes = [drop_degenerate(m)[0] for m in meshes]
        nrm = smooth_normals(np.concatenate(meshes), CREASE)
        at = 0
        for m in meshes:
            pieces.append((m, nrm[at:at + len(m)], 1.0))
            homes.append(home)
            at += len(m)
    light = ({}, {})
    for (which, k), piece in zip(homes, lighten(pieces, GAME_TOLERANCE, [k in KEPT for _, k in homes])):
        light[which].setdefault(k, []).append(piece)
    return light[0], (light[1], *steering[1:])


def palette(looks):
    """The game's paint works by texture (car_paint_mask.gdshader): a square of color for each
    opaque material, the paint's white with alpha 1 and the rest alpha 0, and their roughness
    and metal in another. Returns both as PNGs and the middle of each one's square."""
    from PIL import Image
    from studebaker_to_glb import png_bytes
    names = [k for k, v in looks.items() if v[3] == 1 and k not in syrena_cloth.CLOTHS]
    across = math.ceil(math.sqrt(len(names)))
    color = Image.new('RGBA', (across * CELL, across * CELL))
    orm = Image.new('RGB', color.size)
    middle = {}
    for i, name in enumerate(names):
        rgb, metal, rough, _ = looks[name]
        at = (i % across * CELL, i // across * CELL)
        box = (*at, at[0] + CELL, at[1] + CELL)
        srgb = [round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)) for c in rgb]
        color.paste((255, 255, 255, 255) if name == 'paint' else (*srgb, 0), box)
        orm.paste((255, round(255 * rough), round(255 * metal)), box)
        middle[name] = ((at[0] + CELL / 2) / color.width, (at[1] + CELL / 2) / color.height)
    return png_bytes(color), png_bytes(orm), middle


def write(dst, parts, steering, dials, game=False):
    from impala_dash import FACE_LIFT, NEEDLE_LIFT, face_mesh, pod_basis
    from studebaker_dash import _needle, quaternion
    from studebaker_to_glb import Gltf, png_bytes, share_corners
    out = Gltf()
    index = {}
    looks = MATERIALS | syrena_interior.MATERIALS
    middle = {}
    if game:
        *pngs, middle = palette(looks)
        for png in pngs:
            out.images.append(png)
            out.textures.append(len(out.images) - 1)
        out.materials.append({'name': 'syrena_palette', 'doubleSided': True, 'alphaMode': 'OPAQUE',
                              'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 1}}})
    for name, (color, metal, rough, alpha) in looks.items():
        if name in middle:
            index[name] = 0
            continue
        index[name] = len(out.materials)
        m = {'name': name, 'doubleSided': True,
             'pbrMetallicRoughness': {'baseColorFactor': [*color, alpha], 'metallicFactor': metal, 'roughnessFactor': rough}}
        if alpha < 1:
            m['alphaMode'] = 'BLEND'
        if name in syrena_cloth.CLOTHS:
            m['alphaMode'] = 'OPAQUE'
            m['pbrMetallicRoughness'].pop('baseColorFactor')
            at = []
            for png in map(png_bytes, syrena_cloth.pictures(name, color)):
                if png not in out.images:       # the two suedes share a normal map
                    out.images.append(png)
                    out.textures.append(len(out.images) - 1)
                at.append({'index': out.images.index(png)})
            m['pbrMetallicRoughness']['baseColorTexture'], m['normalTexture'] = at
        out.materials.append(m)
    same = {'bumper': 'chrome', 'bumper_dark': 'dark'}

    def primitives(group, frame=None):
        """One for each of the file's materials, of {material: its triangles}."""
        together = {}
        for key, tris in group.items():
            name = key.split(':')[-1]
            name = same.get(name, name)
            p, n = shaded(tris, key, frame)
            if name in syrena_cloth.CLOTHS:
                uv = np.float32(syrena_cloth.lay(name, p.reshape(-1, 3, 3).astype(float))).round(4)
            else:
                uv = np.tile(np.float32(middle.get(name, (0, 0))), (len(p), 1))
            together.setdefault(index[name], []).append((p, n, uv))
        got = []
        for material, pieces in together.items():
            p, n, uv, i = share_corners(*(np.concatenate(a) for a in zip(*pieces)))
            got.append(out.primitive(p, n, i, material, uv if game or 'normalTexture' in out.materials[material] else None))
        return got

    def shaded(tris, key, frame):
        if isinstance(tris[0], tuple):      # shaded already
            tris, nrm = (np.concatenate(a) for a in zip(*tris))
        else:
            tris = drop_degenerate(np.concatenate(tris))[0]
            nrm = smooth_normals(tris, CREASE)
        if frame is not None:
            tris, nrm = (tris - frame[0]) @ frame[1], nrm @ frame[1]
        count[key] = count.get(key, 0) + len(tris)
        return tris.reshape(-1, 3).astype(np.float32), nrm.reshape(-1, 3).astype(np.float32)

    count = {}
    roots = []
    for name, own in (('syrena-sport-1960', None), *((name, own) for own, name in NODES.items())):
        mine = {k: v for k, v in parts.items() if (k.startswith(own) if own else not k.startswith(tuple(NODES)))}
        roots.append(out.node(name, mesh=out.mesh(name, primitives(mine))))

    # The steering wheel about its hub, +Z down the column.
    meshes, hub, axis = steering
    across = np.array([1.0, 0.0, 0.0]) - axis[0] * axis
    across /= np.linalg.norm(across)
    basis = np.stack([across, np.cross(axis, across), axis], 1)
    mesh = out.mesh('driving_wheel_mesh', primitives(meshes, (hub, basis)))
    roots.append(out.node('driving_wheel', translation=hub, rotation=quaternion(basis),
                          children=[out.node('driving_wheel_mesh', mesh=mesh)]))

    # The gauges: a lit face and its needle in each pod.
    def flat(tris, nrm, uv, material):
        p, n, u, i = share_corners(tris.reshape(-1, 3).astype(np.float32), nrm.reshape(-1, 3).astype(np.float32),
                                   uv.reshape(-1, 2).astype(np.float32))
        return out.primitive(p, n, i, material, u)

    out.materials.append({'name': 'dash_syrena_needle_mat', 'doubleSided': True, 'emissiveFactor': [0.20, 0.01, 0.01],
                          'pbrMetallicRoughness': {'baseColorFactor': [0.45, 0.02, 0.02, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.4}})
    needle_mat = len(out.materials) - 1
    for name, center, into, radius, png, hand_name, rest_deg, reach in dials:
        children = []
        if png is not None:
            out.images.append(png)
            out.textures.append(len(out.images) - 1)
            picture = {'index': len(out.textures) - 1}
            out.materials.append({'name': name.rsplit('_pod', 1)[0] + '_mat', 'doubleSided': True, 'emissiveFactor': [0.25, 0.25, 0.25],
                                  'emissiveTexture': picture,
                                  'pbrMetallicRoughness': {'baseColorTexture': picture, 'metallicFactor': 0.0, 'roughnessFactor': 0.5}})
            children.append(out.node(name + '_face', mesh=out.mesh(name + '_face', [flat(*face_mesh(radius), len(out.materials) - 1)])))
        if 'linear' in name:    # an upright pointer, resting at F; the game slides it to -X
            from beetle_to_glb import flat_quad
            q, qn, quv = flat_quad(0.0007, reach, 0.0)
            hand = out.mesh(hand_name, [flat(q.reshape(-1, 3, 3), qn, quv, needle_mat)])
            children.append(out.node(hand_name, mesh=hand, translation=[rest_deg / 2, -FACE_LIFT - NEEDLE_LIFT, 0.0]))
        else:
            tris, tn = _needle(reach, 0.20 * reach, 0.055 * reach, rest_deg, -FACE_LIFT - NEEDLE_LIFT)
            children.append(out.node(hand_name, mesh=out.mesh(hand_name, [flat(tris, tn, np.zeros((len(tris), 3, 2)), needle_mat)])))
        roots.append(out.node(name, translation=center, rotation=quaternion(pod_basis(into)), children=children))
    out.write(dst, roots)
    print(count, 'total', sum(count.values()))


if __name__ == '__main__':
    game = '--game' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--game']
    if len(args) != 1:
        sys.exit(__doc__)
    _, built, wheel, faces = assemble()
    every = np.concatenate([np.concatenate(v).reshape(-1, 3) for v in built.values()])
    print('size', (every.max(0) - every.min(0)).round(3), 'm; top', every[:, 1].max().round(3), 'm above the ground')
    if game:
        built, wheel = lightened(built, wheel)
    write(args[0], built, wheel, faces, game)
