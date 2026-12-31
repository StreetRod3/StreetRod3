#!/usr/bin/env python3
"""Draw the 1953 Studebaker Starliner's grille in SolidCraft: the frame round one opening, the shelf
inside it, the bar across it and the parking lamp in the bar's end.

    python3 tools/make_starliner_grille.py

Writes resources/cars/starliner-grille.sc, the driver's side; starliner_to_glb.py takes the shapes
from that file and mirrors them. Needs SolidCraft's command line.

The frame's two edges are straight runs, slightly bowed, with a rounded corner between each pair, on
one smooth surface. Their numbers were worked out from six photos of a real car at once, together
with where each photo was taken from (reference/cars/53-Studebaker/notes.md). The chrome's peak
stands at one fraction of the way from the outer edge to the inner one all the way round.

The design is in millimeters: X out from the car's middle, Z up from the ground, -Y forward from the
middle of the wheelbase. The numbers here are in inches, (out, up, forward).
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import shapely
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import LineString, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.join(HERE, '..', 'resources', 'cars', 'starliner-grille.sc')

# An edge: corners (out, up), each side's bow, and how far before and after each corner it rounds.
# From the inner lower corner: up the slant, along the top, down the outer end, back along the foot.
OUTER = ([(3.005, 20.813), (8.124, 26.064), (34.113, 23.529), (34.815, 20.400)], [0.657, 0.357, 0.450, 0.024], [(1.864, 1.158), (1.591, 1.814), (2.747, 0.971), (0.568, 2.040)])
INNER = ([(4.078, 21.309), (7.889, 25.407), (33.757, 22.858), (33.938, 20.875)], [0.285, 0.221, 0.021, 0.090], [(0.940, 0.429), (1.083, 2.616), (1.439, 1.046), (1.445, 0.606)])
DEPTH = (87.9467, -3.4567, -0.1682, 0.6072, 0.3254, 0.7990, 0.1836)
SUNK = 0.293                    # the inner edge stands this far behind the outer one's surface
PEAK, CROWN = 0.42, 0.075       # where across the band its peak is, and how high it stands
SCALE = 1 / 1.018               # the photos' solution to the car's own size, by the bumper bolts


def outline(edge, side=160, corner=60):
    v, bow, cut = (np.array(q, float) for q in edge)
    n = len(v)

    def along(i, s):
        a, b = v[i], v[(i + 1) % n]
        d = b - a
        s = np.asarray(s, float)[:, None]
        return a + d * s + np.array([-d[1], d[0]]) / np.linalg.norm(d) * bow[i] * 4 * s * (1 - s)
    long = [np.linalg.norm(v[(i + 1) % n] - v[i]) for i in range(n)]
    out = []
    for i in range(n):
        j = (i + 1) % n
        s0, s1 = cut[i, 1] / long[i], 1 - cut[j, 0] / long[i]
        out.append(along(i, np.linspace(s0, s1, side)))
        p0, p2 = along(i, [s1])[0], along(j, [cut[j, 1] / long[j]])[0]
        e0, e2 = along(i, [s1 + 0.02])[0] - p0, along(j, [cut[j, 1] / long[j] - 0.02])[0] - p2
        p1 = p0 + e0 * np.linalg.solve(np.stack([e0, -e2], 1), p2 - p0)[0]
        w = np.sqrt((1 + (p1 - p0) @ (p2 - p1) / np.linalg.norm(p1 - p0) / np.linalg.norm(p2 - p1)) / 2)
        u = np.linspace(0, 1, corner + 2)[1:-1, None]
        out.append(((1 - u) ** 2 * p0 + 2 * w * u * (1 - u) * p1 + u * u * p2) / ((1 - u) ** 2 + 2 * w * u * (1 - u) + u * u))
    q = np.vstack(out)
    return np.roll(q, -(3 * (side + corner) + side // 2), axis=0)       # from the middle of the foot, where it is straight


def face(q):
    x, y, z = (q[:, 0] - 18) / 15, q[:, 1] - 22.5, DEPTH
    return z[0] + z[1] * x + z[2] * x ** 2 + z[3] * x ** 3 - 8 * z[4] * np.clip(x - 0.6, 0, None) ** 2 - (z[5] + z[6] * x) * y


def line(*points):
    p = np.array(points, float).T
    f = PchipInterpolator(p[0], p[1])
    return lambda x: f(np.clip(x, p[0][0], p[0][-1]))


def on_car(p):
    """The photos' solution, brought to the car's own size."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0] * SCALE, 16.8 + (p[..., 1] - 16.8) * SCALE, 82.7 + (p[..., 2] - 83) * SCALE], -1)


def mm(p):
    return (on_car(p)[..., [0, 2, 1]] * [25.4, -25.4, 25.4]).round(4)


def even(a, b, n=420, soft=1.6):
    """Both edges at the same n places, evenly spaced along the two of them together."""
    a, b = np.vstack([a, a[:1]]), np.vstack([b, b[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1) + np.linalg.norm(np.diff(b, axis=0), axis=1))]
    at = np.linspace(0, s[-1], n + 1)[:-1]
    # The rounding is eased a little, so the sides run into the corners without a jump.
    return [gaussian_filter1d(np.stack([np.interp(at, s, q[:, 0]), np.interp(at, s, q[:, 1])], 1), soft, axis=0, mode='wrap') for q in (a, b)]


outer, inner = even(outline(OUTER), outline(INNER))
O = np.c_[outer, face(outer)]
I = np.c_[inner, face(inner) - SUNK]
NORMAL = np.array([0.18, 0.60, 0.78])          # roughly out of the band, for its thickness


def across(t, lift=0.0):
    return O + (I - O) * t + NORMAL * lift


def crown(t):
    return CROWN * (1 - ((t - PEAK) / (PEAK if t < PEAK else 1 - PEAK)) ** 2)


def back_edge():
    """Where the shelf ends and the dark begins: deepest at the inner end, no deeper than an inch
    under the top."""
    low = np.clip((I[:, 1] - I[:, 1].min()) / 1.2, 0, 1)
    deep = (1 - low) * line((4, 2.9), (8, 2.3), (13, 1.35), (18, 1.0), (25, 1.0), (31, 1.35), (34, 1.4))(I[:, 0]) + low * line((4, 2.7), (7, 1.9), (10, 1.1), (34, 0.9))(I[:, 0])
    mid = np.array([18, 22.9, 0])
    way = (mid - I) * [1, 1, 0]
    way[:, 0] = np.clip(way[:, 0], -1.5, 1.5)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    far = line((3.5, 1.0), (6, 0.75), (9, 0.2), (34, 0.12))(I[:, 0])
    return I + way * far[:, None] - np.outer(deep, [0, 0, 1])


# The bar, by how far out: its top, foot, middle (forward) and half its depth.
BAR = dict(top=line((6.5, 23.18), (7.9, 23.15), (16, 22.98), (25.3, 22.78), (26.0, 22.84), (26.6, 23.05), (27.05, 23.14), (27.75, 23.14)),
           foot=line((6.5, 22.06), (7.8, 22.00), (16, 21.74), (24.6, 21.46), (26.4, 21.40), (27.75, 21.38)),
           mid=line((6.5, 88.62), (12, 87.85), (18, 86.85), (25, 85.55), (27.75, 85.05)),
           half=line((6.5, 0.76), (24.6, 0.76), (26.6, 0.92), (27.75, 0.96)))
# The lamp's lens in the same way, on to its tip.
LENS = dict(top=line((27.75, 23.52), (30, 23.23), (32, 22.81), (33.3, 22.50)), foot=line((27.75, 21.34), (30, 21.24), (32.4, 21.10), (33.3, 21.08)),
            mid=line((27.75, 84.75), (30, 84.0), (32, 83.1), (33.3, 82.5)), half=line((27.75, 1.05), (30, 1.0), (32, 0.88), (33.3, 0.75)))

# Where the lens ends, and how much of it is the rounded end.
TIP, ROUND = 33.3, 1.1


def ring(shape, x, grow=1.0, square=2.5, n=24):
    """The shape's rounded-square section at x, from the middle of its foot."""
    t, b, half = shape['top'](x), shape['foot'](x), shape['half'](x)
    a = np.linspace(0, 2 * np.pi, 2001) - np.pi / 2
    c, s = (np.sign(f(a)) * np.abs(f(a)) ** (2 / square) for f in (np.cos, np.sin))
    p = np.stack([half * c * grow, (t - b) / 2 * s * grow], 1)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = np.linspace(0, far[-1], n + 1)[:-1]
    return np.stack([np.full(n, x), (t + b) / 2 + np.interp(at, far, p[:, 1]), shape['mid'](x) + np.interp(at, far, p[:, 0])], 1)


# The names, traced from a photo of the two castings laid flat (photos/trim-parts.png), in tenths of
# its pixels, x along the word and y down. One strip runs along the foot, broken where the legs of an
# m, n, k or r stand on the bar themselves. Where each stands on the bar comes from three photos of
# the car, which agree with the casting to a few hundredths of an inch.
PEN = 30
NAMES = {
    'Commander': dict(
        side=1, start=7.60, left=72, scale=185.5, strips=[(150, 873), (1026, 1303), (1459, 2103), (2162, 2963), (2999, 3232)],
        foot=line((150, 153), (850, 161), (1550, 158), (2050, 156), (2700, 152), (3232, 149)),
        blocks=[[(405, 50), (300, 55), (200, 68), (120, 88), (85, 108), (72, 130), (85, 152), (110, 166), (170, 170), (240, 170), (240, 139), (200, 138), (165, 134), (152, 124), (166, 110), (210, 97), (300, 88), (396, 84)]],
        strokes=[
            [(536, 150), (541, 118), (558, 105), (612, 105), (630, 118), (624, 150)],
            [(860, 161), (903, 92)], [(896, 107), (1070, 107), (1042, 161)], [(985, 107), (950, 170)],
            [(1290, 161), (1331, 92)], [(1324, 107), (1498, 107), (1475, 161)], [(1413, 107), (1378, 170)],
            [(1716, 152), (1724, 118), (1742, 106), (1836, 106)], [(1842, 82), (1817, 152)],
            [(2090, 157), (2129, 88)], [(2122, 107), (2206, 107), (2178, 157)],
            [(2413, 152), (2421, 118), (2439, 106), (2534, 106)], [(2546, 52), (2515, 152)],
            [(2950, 153), (2990, 84), (3026, 134), (3012, 151)]],
        fine=[[(2700, 150), (2708, 114), (2726, 103), (2784, 103), (2797, 114), (2784, 132), (2728, 133)]],
        wells=[[(541, 146), (548, 112), (618, 112), (620, 146)], [(1720, 148), (1730, 112), (1826, 112), (1815, 148)], [(2417, 148), (2427, 112), (2524, 112), (2513, 148)]]),
    'Studebaker': dict(
        side=-1, start=25.06, left=55, scale=198.0, strips=[(55, 2523), (2576, 3078), (3122, 3440)],
        foot=line((55, 168), (400, 169), (900, 177), (1500, 183), (1750, 182), (2450, 181), (3150, 176), (3440, 173)),
        blocks=[[(540, 72), (440, 66), (340, 69), (275, 89), (258, 104), (290, 160), (300, 175), (390, 175), (378, 155), (345, 116), (358, 104), (400, 99), (532, 99)]],
        strokes=[
            [(628, 119), (856, 122)], [(716, 98), (684, 170)], [(1004, 116), (985, 172)], [(1102, 116), (1072, 172)],
            [(1307, 176), (1315, 143), (1333, 132), (1425, 132)], [(1449, 94), (1410, 176)],
            [(1927, 178), (1985, 95)], [(1965, 131), (2046, 131), (2054, 142), (2034, 176)],
            [(2238, 176), (2247, 143), (2265, 131), (2355, 131)], [(2366, 108), (2338, 176)],
            [(2510, 181), (2551, 98)], [(2622, 114), (2566, 144), (2590, 181)],
            [(3065, 177), (3106, 100), (3146, 156), (3135, 176)]],
        fine=[[(q, 174), (q + 8, 139), (q + 26, 128), (q + 86, 128), (q + 98, 139), (q + 84, 157), (q + 28, 158)] for q in (1625, 2797)],
        wells=[[(1311, 172), (1321, 138), (1420, 138), (1408, 172)], [(1945, 172), (1968, 138), (2044, 138), (2032, 172)], [(2242, 172), (2252, 138), (2348, 138), (2338, 172)]]),
}
LEAN = 46.0         # degrees the letters lean back


def word(name):
    """A name's outline and its letters' black wells, in inches along the word and up its own face."""
    n = NAMES[name]
    level = lambda q: [((x - n['left']) / n['scale'], (n['foot'](x) + PEN / 2 - y) / n['scale']) for x, y in q]
    pen = lambda q, wide: LineString(level(q)).buffer(wide / 2 / n['scale'], cap_style='flat', join_style='mitre', mitre_limit=1.4)
    made = [Polygon(level(q)) for q in n['blocks']] + [pen(q, PEN) for q in n['strokes']] + [pen(q, 22) for q in n['fine']]
    made += [pen([(x, n['foot'](x)) for x in np.linspace(a, b, 9)], PEN + 4) for a, b in n['strips']]
    whole = shapely.union_all(made).buffer(0.012, join_style='mitre').buffer(-0.012, join_style='mitre').simplify(0.006)
    return whole, [Polygon(level(q)) for q in n['wells']]


class Design:
    def __init__(self):
        self.commands, self.count = [], 0

    def do(self, command, **params):
        self.commands.append({'command': command, 'params': params})

    def curve(self, p):
        """A smooth curve through points in space."""
        self.count += 1
        name = f'curve {self.count}'
        self.do('sketch.create3d', name=name)
        self.do('sketch.spline3d', points=mm(p).tolist())
        self.do('sketch.finish')
        return {'sketch': name, 'curves': ['w1']}

    def skin(self, name, *loops):
        """A surface through closed loops, in two halves that meet in the middle of the foot and of
        the top, where it is all but straight."""
        half = len(loops[0]) // 2
        for side, part in (('inner', slice(0, half + 1)), ('outer', slice(half, None))):
            sections = [self.curve(np.vstack([p, p[:1]])[part]) for p in loops]
            self.do('surface.loft', sections=sections, body_name=f'{name} {side}', name=f'{name} {side}')

    def section(self, p):
        """A flat closed outline across the car, at one distance out."""
        self.count += 1
        name = f'section {self.count}'
        q = mm(p)
        self.do('sketch.create', plane={'origin': [float(q[0, 0]), 0, 0], 'x_dir': [0, 1, 0], 'y_dir': [0, 0, 1]}, name=name)
        self.do('sketch.spline.fit_point', points=q[:, 1:].tolist(), periodic=True)
        self.do('sketch.finish')
        return {'sketch': name}

    def name(self, name, deep=0.17, bevel=0.05):
        """A name standing on its bar and leaning back, its strokes beveled to a narrow face."""
        side, start = NAMES[name]['side'], NAMES[name]['start']
        ends = on_car(np.stack([[q, BAR['top'](q), BAR['mid'](q)] for q in (8.0, 25.0)]))
        way = (ends[1] - ends[0]) / (ends[1] - ends[0])[0]
        along = way * [1, side, side]
        along /= np.linalg.norm(along)
        up = np.array([0, np.cos(np.radians(LEAN)), -np.sin(np.radians(LEAN))])
        up -= along * (up @ along)
        up /= np.linalg.norm(up)
        out = np.cross(along, up)
        origin = (ends[0] + way * (start - ends[0][0]) + [0, 0, 0.26]) * [side, 1, 1]
        turn = lambda q: (q[[0, 2, 1]] * [1, -1, 1]).tolist()

        def prism(shape, body, front, back, **more):
            """The outline, solid from `front` to `back` behind the letters' face."""
            self.count += 1
            self.do('sketch.create', plane={'origin': [q * 25.4 for q in turn(origin - out * front)], 'x_dir': turn(along), 'y_dir': turn(up)}, name=f'{body} outline {self.count}')
            for part in getattr(shape, 'geoms', [shape]):
                for r in (part.exterior, *part.interiors):
                    self.do('sketch.line', points=(np.array(r.coords)[:-1] * 25.4).round(3).tolist(), closed=True)
            self.do('sketch.finish')
            self.do('solid.extrude', distance=abs(back - front) * 25.4, direction='negative' if back > front else 'positive', operation='new', body_name=body, name=body, **more)
        whole, wells = word(name)
        prism(whole, name, bevel, deep)
        prism(whole, f'{name} bevel', bevel, 0.0, taper=-40)
        for k, well in enumerate(wells):
            prism(well, f'Well {name} {k + 1}', bevel + 0.03, deep - 0.01)

    def cap(self, name, shape, x, p):
        """The rounded end of a shape, from its section p to its tip at x."""
        self.count += 1
        tip = f'tip {self.count}'
        q = mm([x, (shape['top'](x) + shape['foot'](x)) / 2, shape['mid'](x)])
        self.do('sketch.create', plane={'origin': [float(q[0]), 0, 0], 'x_dir': [0, 1, 0], 'y_dir': [0, 0, 1]}, name=tip)
        self.do('sketch.point', point=[float(q[1]), float(q[2])])
        self.do('sketch.finish')
        self.do('solid.loft', sections=[{'sketch': tip, 'point': 'p1', 'tip': 'tangent'}, self.section(p)], operation='new', body_name=name, name=name)

    def solid(self, name, rings):
        self.do('solid.loft', sections=[self.section(p) for p in rings], operation='new', body_name=name, name=name)

    def loft(self, name, outlines):
        """A solid through straight-edged outlines across the car."""
        sections = []
        for p in outlines:
            q = mm(p)
            self.count += 1
            outline = f'section {self.count}'
            self.do('sketch.create', plane={'origin': [float(q[0, 0]), 0, 0], 'x_dir': [0, 1, 0], 'y_dir': [0, 0, 1]}, name=outline)
            self.do('sketch.line', points=q[:, 1:].tolist(), closed=True)
            self.do('sketch.finish')
            sections.append({'sketch': outline})
        self.do('solid.loft', sections=sections, operation='new', body_name=name, name=name)

    def shell(self, name, way, thick, grow=1.0, n=17):
        """Half of the lamp's shape as a thin shell with a rounded outer end: the front (way 1) or the back (-1)."""
        def arc(x, less):
            t, b, half = LENS['top'](x), LENS['foot'](x), LENS['half'](x)
            end = max(0.0, (x - TIP + ROUND) / ROUND)
            size = (1 - end ** 2.2) ** (1 / 2.2) * grow
            a = np.linspace(-np.pi / 2, np.pi / 2, n)
            c, s = np.abs(np.cos(a)) ** (2 / 2.8), np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / 2.8)
            return np.stack([np.full(n, x), (t + b) / 2 + ((t - b) / 2 * size - less) * s, LENS['mid'](x) + way * (half * size - less) * c], 1)
        stations = np.r_[27.77, 28.6, 29.6, 30.6, TIP - ROUND, TIP - ROUND * (1 - np.array([0.3, 0.5, 0.68, 0.82, 0.92, 0.975]))]
        self.loft(name, [np.vstack([arc(x, 0), arc(x, thick)[::-1]]) for x in stations])

    def screw(self, name, at, r, up=False):
        """A cross-head screw whose face is at a point, pointing forward or up."""
        a = np.linspace(0, 2 * np.pi, 21)[:-1]
        k, w = 0.6 * r, 0.13 * r
        cross = [(k, w), (w, w), (w, k), (-w, k), (-w, w), (-k, w), (-k, -w), (-w, -w), (-w, -k), (w, -k), (w, -w), (k, -w)]
        way = np.array([0, 1, 0] if up else [0, 0, 1])
        for body, shape, back, front in ((name, np.stack([np.cos(a), np.sin(a)], 1) * r, 0.12, 0), (f'Well {name}', np.array(cross), 0.02, 0.006)):
            self.count += 1
            self.do('sketch.create', plane={'origin': mm(np.array(at) - way * back).tolist(), 'x_dir': [1, 0, 0], 'y_dir': [0, 1, 0] if up else [0, 0, 1]}, name=f'{body} outline {self.count}')
            self.do('sketch.line', points=(shape * 25.4).round(3).tolist(), closed=True)
            self.do('sketch.finish')
            self.do('solid.extrude', distance=(back + front) * 25.4, direction='positive', operation='new', body_name=body, name=body)

    def strip(self, name, xs, foot, top, lift, n=9):
        """A raised piece on the front of the lens, from x to x and from foot to top (functions of x)."""
        outlines = []
        for x in xs:
            t, b = LENS['top'](x), LENS['foot'](x)
            y = np.linspace(foot(x), top(x), n)
            z = LENS['mid'](x) + LENS['half'](x) * (1 - np.abs((2 * y - t - b) / (t - b)) ** 2.8) ** (1 / 2.8)
            outlines.append(np.stack([np.full(2 * n, x), np.r_[y, y[::-1]], np.r_[z + lift, z[::-1] - 0.05]], 1))
        self.loft(name, outlines)


def build():
    d = Design()
    d.skin('Frame edge', across(0, -0.75), across(0, -0.05))
    d.skin('Frame bevel', across(0, -0.05), across(0.035, crown(0.035)))
    d.skin('Frame face', *(across(t, crown(t)) for t in (0.035, 0.2, PEAK, 0.68, 0.94)))
    d.skin('Frame lip', across(0.94, crown(0.94)), across(1.0, -0.05), I - [0, 0, 0.16])
    b = back_edge()
    d.skin('Shelf', I - [0, 0, 0.16], (I + b) / 2 - [0, 0, 0.08], b)
    d.skin('Dark', b, b - [0, 0, 2.2])
    d.solid('Bar', [ring(BAR, x) for x in (7.1, 9, 12, 15, 18, 21, 23.5, 24.8, 25.4, 25.9, 26.4, 26.9, 27.35, 27.75)])
    d.cap('Bar end', BAR, 6.45, ring(BAR, 7.1))
    # The lamp: a clear lens over the front only, with a reflector behind it that closes its inner end.
    d.shell('Lens', 1, 0.05)
    d.shell('Reflector', -1, 0.06, 1.01)
    d.solid('Reflector end', [ring(LENS, x, 1.0, 2.8) for x in (27.70, 27.76)])
    # Molded into the lens: a band of fine ribs, a clear pad with raised edges, and curved steps from the
    # pad up over the top.
    low, high = line((28, 21.99), (28.88, 21.99), (28.98, 21.70), (32.2, 21.44), (32.3, 21.82), (32.5, 21.82)), line((28, 22.66), (32.5, 22.32))
    for k, x in enumerate(np.r_[np.arange(28.10, 29.62, 0.125), np.arange(30.90, 32.42, 0.15)]):
        d.strip(f'Rib {k + 1}', (x, x + 0.06), low, high, 0.04)
    flat = lambda y: lambda x: y
    d.strip('Block inner side', (29.76, 29.87), flat(21.44), flat(22.58), 0.11)
    d.strip('Block outer side', (30.63, 30.76), flat(21.44), flat(22.58), 0.11)
    d.strip('Block foot', (29.87, 30.63), flat(21.44), flat(21.54), 0.11)
    d.strip('Block top', (29.87, 30.63), flat(22.47), flat(22.58), 0.11)
    for k, y in enumerate((22.66, 22.78, 22.88, 22.97, 23.05)):
        d.strip(f'Step {k + 1}', (29.85, 30.62), flat(y), flat(y + 0.05), 0.08)
    # Its two screws, and the one through the shelf.
    d.screw('Screw 1', (28.68, 21.82, 85.49), 0.13)
    d.screw('Screw 2', (32.5, 21.66, 83.80), 0.13)
    d.screw('Screw 3', (32.1, 21.02, 85.3), 0.19, up=True)
    for name in NAMES:
        d.name(name)
    return d.commands


def run(tool, commands, *args):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'script.json')
        with open(path, 'w') as f:
            json.dump({'commands': commands}, f)
        r = subprocess.run([tool, 'run', path, *args], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr.strip()[-1500:])


def main():
    os.makedirs(os.path.dirname(DESIGN), exist_ok=True)
    run('solidcraft-cli', build(), '--save', DESIGN, *sys.argv[1:])
    print(os.path.relpath(DESIGN))


if __name__ == '__main__':
    main()
