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
BAR = dict(top=line((6.5, 23.18), (7.9, 23.15), (16, 22.98), (25.3, 22.78), (26.0, 22.84), (26.6, 22.97), (27.05, 23.02), (27.75, 23.02)),
           foot=line((6.5, 22.06), (7.8, 22.00), (16, 21.74), (24.6, 21.46), (26.4, 21.39), (27.75, 21.35)),
           mid=line((6.5, 88.62), (12, 87.85), (18, 86.85), (25, 85.55), (26.4, 85.25), (27.75, 84.90)),
           half=line((6.5, 0.76), (24.6, 0.76), (26.6, 0.88), (27.75, 0.87)))
# The lamp, on to its tip: its top (at the back), its foot, the height at which it stands furthest forward,
# how far forward that is, and how far back from there its top lies.
LAMP = dict(top=line((27.75, 23.17), (30, 22.97), (32, 22.66), (33.3, 22.35)), foot=line((27.75, 21.34), (30, 21.24), (32.4, 21.10), (33.3, 21.08)),
            nose=line((27.75, 22.03), (30, 21.92), (33.3, 21.72)), front=line((27.75, 85.78), (30, 85.0), (32, 83.98), (33.3, 83.25)),
            deep=line((27.75, 1.92), (30, 1.80), (32, 1.55), (33.3, 1.30)))
UNDER = 1.1         # the front's curve below the nose is part of an oval this tall, cut off at the foot
# Where the lens ends, and how much of it is the rounded end.
TIP, ROUND = 33.3, 1.1
# How deep the edges of its raised shapes start in it.
SUNK = -0.008
# How far the pad in the middle stands out.
PAD = 0.26



def lamp_front(x, y):
    """Points on the front of the lens at x and the heights y, and the way it faces there."""
    y = np.asarray(y, float)
    q = (y - LAMP['nose'](x)) / np.where(y > LAMP['nose'](x), LAMP['top'](x) - LAMP['nose'](x), UNDER)
    c = np.sqrt(1 - q ** 2)
    z = LAMP['front'](x) - LAMP['deep'](x) * (1 - c)
    n = np.stack([np.zeros(len(y)), q / np.where(y > LAMP['nose'](x), LAMP['top'](x) - LAMP['nose'](x), UNDER), c / LAMP['deep'](x)], 1)
    return np.stack([np.full(len(y), x), y, z], 1), n / np.linalg.norm(n, axis=1, keepdims=True)


def ring(shape, x, grow=1.0, square=2.5, n=24):
    """The shape's rounded-square section at x, from the middle of its foot."""
    t, b, half = shape['top'](x), shape['foot'](x), shape['half'](x)
    a = np.linspace(0, 2 * np.pi, 2001) - np.pi / 2
    c, s = (np.sign(f(a)) * np.abs(f(a)) ** (2 / square) for f in (np.cos, np.sin))
    p = np.stack([half * c * grow, (t - b) / 2 * s * grow], 1)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = np.linspace(0, far[-1], n + 1)[:-1]
    return np.stack([np.full(n, x), (t + b) / 2 + np.interp(at, far, p[:, 1]), shape['mid'](x) + np.interp(at, far, p[:, 0])], 1)


def bar_ring(x, n=40):
    """The bar's section at x. Toward its outer end it takes the shape of the lens, so the two meet flush;
    only the top of the lens, at the back, stands above it."""
    end = 27.75
    own = ring(BAR, x, n=n)
    w = np.clip((x - 24.4) / (27.4 - 24.4), 0, 1)
    w = w * w * (3 - 2 * w)
    if w == 0:
        return own
    foot = LAMP['foot'](end) + 0.01
    p, out = lamp_front(end, np.linspace(foot, 23.02, 40))
    front = (p - out * 0.012)[:, 1:]
    back = front[:, 1].max() - 1.75
    loop = np.vstack([[foot, (front[0, 1] + back) / 2], front, [23.0, front[-1, 1] - 0.15], [22.7, back + 0.08], [22.2, back], [21.7, back + 0.05], [foot, back + 0.3], [foot, (front[0, 1] + back) / 2]])
    def round_the_middle(p):
        """The outline's points at even angles about its middle, from straight down and round by the front."""
        middle = (p.min(0) + p.max(0)) / 2
        q = np.vstack([a + (b - a) * np.linspace(0, 1, 20)[:-1, None] for a, b in zip(p, np.roll(p, -1, axis=0))]) - middle
        angle, size = np.arctan2(q[:, 1], -q[:, 0]), np.linalg.norm(q, axis=1)
        a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
        d = np.interp(a, *(v[np.argsort(angle)] for v in (angle, size)), period=2 * np.pi)
        return middle, np.stack([-np.cos(a), np.sin(a)], 1), d[:, None]
    m0, way, d0 = round_the_middle(own[:, 1:])
    # As tall and as far forward as the bar is here.
    low, high = own[:, 1].min(), own[:, 1].max()
    loop = np.stack([low + (loop[:, 0] - foot) * (high - low) / (23.02 - foot), loop[:, 1] + own[:, 2].max() - loop[:, 1].max()], 1)
    m1, way, d1 = round_the_middle(loop[:-1])
    return np.c_[np.full(n, x), m0 + (m1 - m0) * w + way * (d0 + (d1 - d0) * w)]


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
        """A solid through closed outlines across the car. Each is a list of runs of points, joined up by
        straight lines: two points make a line, more a smooth curve."""
        sections = []
        for edges in outlines:
            runs = [mm(p)[:, 1:].tolist() for p in edges]
            self.count += 1
            outline = f'section {self.count}'
            self.do('sketch.create', plane={'origin': [float(mm(edges[0])[0, 0]), 0, 0], 'x_dir': [0, 1, 0], 'y_dir': [0, 0, 1]}, name=outline)
            for a, b in zip(runs, runs[1:] + runs[:1]):
                self.do('sketch.line' if len(a) == 2 else 'sketch.spline.fit_point', points=a)
                if a[-1] != b[0]:
                    self.do('sketch.line', points=[a[-1], b[0]])
            self.do('sketch.finish')
            sections.append({'sketch': outline})
        self.do('solid.loft', sections=sections, operation='new', body_name=name, name=name)

    def lamp(self):
        """The lens, a thin shell over the front from the foot to the top, and the reflector that closes
        it behind, both with a rounded outer end."""
        def half(x, less, back):
            """The outline at x, shrunk toward its middle near the tip, and in by `less`."""
            end = max(0.0, (x - TIP + ROUND) / ROUND)
            size = (1 - end ** 2.2) ** (1 / 2.2)
            foot, top = LAMP['foot'](x), LAMP['top'](x)
            nose, z0 = LAMP['nose'](x), LAMP['front'](x) - LAMP['deep'](x)
            if back:        # one smooth bowl, from the top round to the foot of the glass
                lip = z0 + LAMP['deep'](x) * np.sqrt(1 - ((nose - foot) / UNDER) ** 2)
                mid, far, a = (top + foot) / 2, z0 - 0.22 + less, np.linspace(0, np.pi / 2, 10)
                p = np.vstack([np.stack([mid + (top - mid - less) * np.cos(a), z0 - (z0 - far) * np.sin(a)], 1),
                               np.stack([mid - (mid - foot - less) * np.sin(a), far + (lip - far) * (1 - np.cos(a))], 1)[1:]])
            else:
                # The inside of the glass runs down to the same foot as the outside.
                low = -np.arcsin((nose - foot) / UNDER)
                for _ in range(8):
                    n = np.array([np.sin(low) / UNDER, np.cos(low) / LAMP['deep'](x)])
                    low = -np.arcsin((nose - foot - less * n[0] / np.linalg.norm(n)) / UNDER)
                a = np.r_[np.linspace(low, 0, 7)[:-1], np.linspace(0, np.pi / 2, 15)]
                up = np.where(a > 0, top - nose, UNDER)
                p = np.stack([nose + up * np.sin(a), z0 + LAMP['deep'](x) * np.cos(a)], 1)
                n = np.stack([np.sin(a) / up, np.cos(a) / LAMP['deep'](x)], 1)
                p = p - less * n / np.linalg.norm(n, axis=1, keepdims=True)
            middle = np.array([nose, LAMP['front'](x) - 0.85])
            return np.c_[np.full(len(p), x), middle + (p - middle) * size]
        stations = np.r_[27.77, 28.6, 29.6, 30.6, TIP - ROUND, TIP - ROUND * (1 - np.array([0.3, 0.5, 0.68, 0.82, 0.92, 0.975]))]
        self.loft('Lens', [[half(x, 0, False), half(x, 0.08, False)[::-1]] for x in stations])
        shell = []
        for x in stations:
            shell.append([half(x, 0, True), half(x, 0.06, True)[::-1]])
        self.loft('Reflector', shell)
        self.loft('Reflector end', [[half(x, 0, False) + [d, 0, 0], half(x, 0, True) + [d, 0, 0]] for x in (27.77,) for d in (-0.07, -0.01)])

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

    def relief(self, name, xs, foot, top, height, bevel=0.0, n=9):
        """A raised shape on the front of the lens, over the x stations and from foot to top (functions
        of x). It stands height(along, up) off the surface, both 0 to 1 across it, with its foot and top
        beveled over that share of it. Joined to the lens later."""
        outlines = []
        for x in xs:
            up = np.linspace(bevel, 1 - bevel, n)
            up = np.r_[0, up, 1] if bevel else up
            p, out = lamp_front(x, foot(x) + (top(x) - foot(x)) * up)
            h = height((x - xs[0]) / (xs[-1] - xs[0]), up) * np.ones(len(up))
            if bevel:
                h[[0, -1]] = SUNK
            front, back = p + out * h[:, None], (p - out * 0.04)[::-1]
            outlines.append([front[:2], front[1:-1], front[-2:], back] if bevel else [front, back])
        self.loft(name, outlines)
        self.raised = getattr(self, 'raised', []) + [name]


def build():
    d = Design()
    d.skin('Frame edge', across(0, -0.75), across(0, -0.05))
    d.skin('Frame bevel', across(0, -0.05), across(0.035, crown(0.035)))
    d.skin('Frame face', *(across(t, crown(t)) for t in (0.035, 0.2, PEAK, 0.68, 0.94)))
    d.skin('Frame lip', across(0.94, crown(0.94)), across(1.0, -0.05), I - [0, 0, 0.16])
    b = back_edge()
    d.skin('Shelf', I - [0, 0, 0.16], (I + b) / 2 - [0, 0, 0.08], b)
    d.skin('Dark', b, b - [0, 0, 2.2])
    d.solid('Bar', [bar_ring(x) for x in (7.1, 9, 12, 15, 18, 21, 23.5, 24.8, 25.4, 25.9, 26.3, 26.6, 26.9, 27.2, 27.5, 27.75)])
    d.cap('Bar end', BAR, 6.45, bar_ring(7.1))
    # The lamp: a clear lens over the front only, with a reflector behind it that closes its inner end.
    d.lamp()
    # The front of the glass itself is shaped: a band of upright flutes, a pad with beveled edges, and
    # ridges from the pad up over the top. All one piece with the lens.
    low, high = line((28, 21.99), (28.88, 21.99), (28.98, 21.70), (32.2, 21.44), (32.3, 21.82), (32.5, 21.82)), line((28, 22.66), (32.5, 22.32))
    round_ = lambda q: np.sin(np.pi * q)
    for k, x in enumerate(np.r_[np.arange(28.10, 29.62, 0.125), np.arange(30.88, 32.40, 0.15)]):
        wide = 0.112 if x < 30 else 0.136
        d.relief(f'Flute {k + 1}', x + wide * np.linspace(0, 1, 5), lambda _, x=x: low(x), lambda _, x=x: high(x), lambda along, up: SUNK + 0.053 * round_(along) * np.clip(np.minimum(up, 1 - up) / 0.1, 0, 1))
    flat = lambda y: lambda x: y
    for part, xs, height in (('inner edge', (29.72, 29.95), lambda along, up: SUNK + PAD * along), ('face', (29.95, 30.62), lambda along, up: SUNK + PAD),
                             ('outer edge', (30.62, 30.86), lambda along, up: SUNK + PAD * (1 - along))):
        d.relief(f'Pad {part}', xs, flat(21.42), flat(22.60), height, bevel=0.15)
    # The ridges climb from the pad's edge and sink into the lens near its top.
    at = lambda a: lambda x: LAMP['nose'](x) + (LAMP['top'](x) - LAMP['nose'](x)) * np.sin(np.radians(a))
    for k in range(5):
        for part, xs, size in (('inner end', (29.84, 29.98), lambda along: along), ('', (29.98, 30.58), lambda along: 1), ('outer end', (30.58, 30.72), lambda along: 1 - along)):
            d.relief(f'Ridge {k + 1} {part}'.strip(), xs, at(37 + 5 * k), at(42 + 5 * k),
                     lambda along, up, k=k, size=size: SUNK + size(along) * (0.16 * (1 - (k + up) / 5) + 0.06 * round_(up)))
    d.do('solid.combine', target='Lens', tools=d.raised, operation='join', touching='one_body', name='Lens glass')
    # Its two screws, and the one through the shelf.
    for k, (x, y) in enumerate(((28.68, 21.82), (32.5, 21.66))):
        d.screw(f'Screw {k + 1}', lamp_front(x, [y])[0][0] + [0, 0, 0.05], 0.13)
    d.screw('Shelf screw', (32.1, 21.02, 85.3), 0.19, up=True)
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
