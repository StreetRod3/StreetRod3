"""The Direct Connection lettering on the big-block Chrysler's covers (tools/valve_gear.py), as shapely shapes in inches.

direct_connection() is Chrysler's Direct Connection name, its letters measured off the cover of
the B-RB racing manual, where it is printed large, and set in one line with the five triangles
of the pentastar as on the stamped cover in reference/parts/mopar-big-block/valve-covers.

x runs to the reader's right and y up, both from the middle of the name.
"""
import math

import numpy as np

# Direct Connection, in the manual's pixels: the small letters are 130 high, their uprights 47
# wide, each letter here with its left edge and its foot at 0.
DC_SCALE = 0.0056       # inches a pixel: as large as fits the cover beside the filler
DC_STEM = 47.5
DC_GAP = 14             # between letters
DC_ARROW = (98, 235, 108)       # each arrow's length and height, the height of the bar's middle
DC_STAR = (104, 78, 25)         # the pentastar's radius, the height of its middle, its space before the d


def _letter(ch):
    """A letter's shape and how wide it is."""
    from shapely import affinity
    from shapely.geometry import Point, Polygon, box
    from shapely.ops import unary_union
    h, w = 130, DC_STEM

    def bowl(cx, rx=69):
        return affinity.scale(Point(cx, h / 2).buffer(1, quad_segs=12), rx, 67)

    def hole(cx, r=23):
        return Point(cx, h / 2).buffer(r, quad_segs=8)

    if ch == "o":
        return bowl(69).difference(hole(69)), 138
    if ch == "d":
        return unary_union([bowl(69).intersection(box(0, -10, 110, 140)), box(92.5, 0, 140, 180)]).difference(hole(69.5)), 140
    if ch == "i":
        return unary_union([box(0, 0, w, h), box(0, 141, w, 180)]), w
    if ch == "r":
        return unary_union([box(0, 0, w, h), Polygon([(40, 70), (w, 75), (51, 81), (57, 85), (66, 87), (76, 88), (76, 130), (62, 128), (53, 125), (w, 121), (40, 121)])]), 76
    if ch == "n":
        arch = unary_union([Point(76, 90).buffer(42, quad_segs=10), box(40, 80, 76, 127), box(70, 0, 118, 90)])
        slot = unary_union([box(w, -1, 71, 77), affinity.scale(Point(59.2, 77).buffer(1, quad_segs=6), 11.8, 11)])
        return unary_union([box(0, 0, w, h), arch]).difference(slot), 118
    if ch == "c":
        shape = unary_union([bowl(70, 70).intersection(box(-5, -10, 70, 140)), box(69.9, -2, 93.6, 132)])
        return shape.difference(unary_union([hole(70), box(70, 42, 100, 88)])), 93.6
    if ch == "e":
        eye = Polygon([(46, 70), (46, 79), (51, 89), (60, 95), (70, 96), (77, 92), (76, 86), (56, 71), (50, 68.5)])
        mouth = Polygon([(150, 97), (131, 85), (73, 51), (69, 44), (72, 39), (80, 38), (95, 40), (110, 46), (123, 56), (150, 56)])
        lip = Polygon([(124, 56), (124.5, 14), (100, 4), (80, 30)])
        return unary_union([bowl(65.5, 65.5), lip]).difference(unary_union([eye, mouth])), 131
    if ch == "t":
        stem = Polygon([(9.7, 14), (14, 5), (24, 0), (71.5, 0), (76, 42.6), (62, 43.5), (56, 52), (56, 168.5), (9.7, 144)])
        return unary_union([stem, box(0, 83, 74.5, h)]), 74.5
    raise ValueError(ch)


def direct_connection():
    """The pentastar's triangles and the name, a list of shapes."""
    from shapely import affinity
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    r, mid, space = DC_STAR
    shapes = []
    points = [np.array([math.cos(a), math.sin(a)]) * r for a in np.radians(90 + 72 * np.arange(6))]
    for p, q in zip(points, points[1:]):
        out = (p + q) / 2
        shapes.append(Polygon([p + (q - p) * 0.045, q - (q - p) * 0.045, out * 0.17]))
    x = 0.0

    def write(word):
        nonlocal x
        out = []
        for ch in word:
            shape, wide = _letter(ch)
            out.append(affinity.translate(shape, x, 0))
            x += wide + DC_GAP
        return out

    star, shapes = shapes, write("direct")
    # The t's bar runs into the first arrow's tail, and the second's into the c.
    long, high, bar = DC_ARROW
    tail = shapes.pop()
    a = x - DC_GAP + 48
    shapes.append(unary_union([tail, box(a - 80, bar - 23.4, a + 1, bar + 23.4), Polygon([(a, bar - high / 2), (a, bar + high / 2), (a + long - 3, bar)])]))
    b = a + 2 * long
    x = b + 73
    first, *rest = write("connection")
    shapes.append(unary_union([first, box(b - 1, bar - 23.4, b + 148, bar + 23.4), Polygon([(b, bar - high / 2), (b, bar + high / 2), (a + long + 3, bar)])]))
    shapes += rest
    shapes = [g.buffer(-2.5).buffer(2.5, quad_segs=2) for g in shapes]
    shapes += [affinity.translate(g, -space - r * math.cos(math.radians(18)), mid) for g in star]
    x0, y0, x1, y1 = unary_union(shapes).bounds
    return [affinity.scale(affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2), DC_SCALE, DC_SCALE, origin=(0, 0)) for g in shapes]
