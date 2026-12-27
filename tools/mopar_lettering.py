"""The lettering on the big-block Chrysler's covers (tools/valve_gear.py), as shapely shapes in inches.

direct_connection() is Chrysler's Direct Connection name, its letters measured off the cover of
the B-RB racing manual, where it is printed large, and set in one line with the five triangles
of the pentastar as on the stamped cover in reference/parts/mopar-big-block/valve-covers.
edelbrock() is the Edelbrock script, its outline traced from the front-on photo there.

x runs to the reader's right and y up, both from the middle of the name.
"""
import math

import numpy as np

# The script's outline and the holes in it, in tenths of the photo's pixels, y down. The photo
# is 51 pixels to the inch across; it looks down at the cover 22 degrees off square, from the
# ellipse the filler hole makes, so up it an inch is less.
EDELBROCK_SCALE = (510.0, 473.0)
EDELBROCK_MID = (830.0, 330.0)
EDELBROCK = [
    [
      (101, 481), (100, 506), (104, 523), (111, 539), (126, 557), (155, 570), (194, 566), (217, 556), (264, 514), (303, 453), (309, 449), (316, 450),
      (326, 461), (342, 471), (370, 475), (399, 459), (413, 434), (422, 427), (444, 435), (473, 432), (499, 411), (515, 389), (556, 400), (593, 392),
      (619, 377), (659, 346), (667, 349), (680, 370), (704, 377), (743, 364), (764, 343), (774, 339), (786, 342), (798, 357), (813, 366), (839, 367),
      (860, 360), (885, 339), (905, 311), (924, 259), (937, 251), (962, 243), (972, 242), (985, 252), (986, 263), (965, 292), (954, 324), (957, 345),
      (969, 360), (1000, 368), (1040, 359), (1047, 364), (1051, 377), (1071, 401), (1087, 409), (1113, 409), (1132, 404), (1156, 389), (1177, 368),
      (1193, 345), (1207, 341), (1225, 350), (1230, 358), (1229, 372), (1215, 413), (1215, 426), (1221, 448), (1231, 462), (1242, 469), (1267, 479),
      (1318, 476), (1336, 497), (1364, 506), (1377, 502), (1394, 477), (1405, 472), (1409, 477), (1414, 514), (1431, 546), (1440, 555), (1469, 567),
      (1494, 567), (1529, 558), (1555, 546), (1564, 535), (1559, 523), (1551, 521), (1514, 536), (1487, 537), (1472, 527), (1460, 505), (1455, 468),
      (1459, 458), (1474, 449), (1532, 435), (1537, 428), (1534, 420), (1516, 409), (1504, 410), (1455, 429), (1443, 427), (1438, 419), (1443, 404),
      (1489, 364), (1546, 291), (1547, 284), (1542, 276), (1526, 265), (1516, 264), (1500, 274), (1427, 377), (1387, 417), (1351, 441), (1315, 450),
      (1283, 449), (1262, 437), (1251, 414), (1250, 403), (1253, 395), (1263, 376), (1284, 358), (1328, 341), (1343, 346), (1349, 354), (1347, 364),
      (1340, 373), (1341, 382), (1351, 387), (1365, 385), (1379, 369), (1381, 359), (1381, 343), (1373, 333), (1346, 321), (1316, 321), (1276, 330),
      (1238, 327), (1220, 317), (1213, 306), (1207, 287), (1188, 262), (1157, 249), (1139, 249), (1121, 253), (1110, 260), (1079, 289), (1053, 318),
      (1030, 337), (1019, 340), (1007, 339), (999, 328), (998, 306), (1022, 279), (1048, 257), (1050, 245), (1005, 224), (995, 212), (977, 200),
      (964, 201), (945, 216), (928, 224), (903, 215), (887, 219), (883, 226), (882, 235), (887, 248), (887, 260), (877, 295), (868, 313), (845, 336),
      (834, 337), (823, 333), (816, 325), (815, 311), (829, 253), (843, 231), (858, 222), (886, 196), (897, 175), (904, 151), (904, 117), (900, 105),
      (880, 82), (867, 77), (852, 78), (832, 84), (818, 102), (796, 237), (778, 287), (757, 319), (737, 332), (726, 334), (715, 327), (708, 312),
      (709, 286), (731, 145), (742, 115), (742, 106), (738, 100), (714, 100), (693, 109), (684, 120), (679, 204), (660, 290), (647, 316), (618, 347),
      (595, 363), (572, 371), (552, 369), (548, 363), (552, 352), (583, 336), (609, 309), (616, 287), (617, 264), (608, 243), (595, 230), (581, 223),
      (557, 221), (527, 230), (513, 249), (506, 266), (500, 304), (496, 365), (479, 393), (464, 404), (457, 404), (449, 398), (443, 377), (431, 257),
      (432, 183), (427, 172), (421, 169), (412, 169), (400, 174), (390, 189), (390, 210), (400, 283), (398, 294), (387, 302), (362, 301), (338, 314),
      (321, 336), (280, 430), (254, 475), (214, 516), (178, 525), (163, 518), (152, 506), (149, 484), (152, 471), (167, 445), (186, 427), (236, 394),
      (245, 373), (241, 357), (235, 353), (224, 353), (213, 359), (196, 360), (184, 357), (171, 342), (172, 318), (191, 283), (222, 254), (240, 251),
      (251, 262), (251, 275), (240, 314), (246, 326), (260, 325), (286, 307), (292, 296), (296, 272), (293, 242), (287, 230), (276, 220), (237, 220),
      (181, 243), (141, 276), (123, 305), (119, 329), (121, 363), (140, 391), (141, 402), (111, 446),
    ],
    [
      (1084, 351), (1102, 318), (1119, 298), (1133, 288), (1155, 281), (1173, 289), (1179, 296), (1180, 310), (1176, 325), (1157, 354), (1140, 369),
      (1118, 380), (1103, 380), (1086, 365),
    ],
    [
      (842, 172), (850, 122), (856, 113), (866, 110), (874, 121), (867, 156), (854, 179), (845, 180),
    ],
    [
      (536, 312), (546, 276), (561, 259), (574, 255), (585, 262), (587, 276), (559, 317), (552, 321), (542, 321),
    ],
    [
      (345, 384), (350, 354), (363, 334), (384, 329), (400, 338), (405, 354), (402, 404), (398, 415), (387, 428), (373, 432), (359, 426), (348, 407),
    ],
]


def edelbrock():
    """The Edelbrock script, one shape."""
    from shapely.geometry import Polygon
    rings = []
    for ring in EDELBROCK:
        p = np.array([((x - EDELBROCK_MID[0]) / EDELBROCK_SCALE[0], (EDELBROCK_MID[1] - y) / EDELBROCK_SCALE[1]) for x, y in ring])
        # Each corner cut, so the traced points run into curves.
        q = np.roll(p, -1, axis=0)
        rings.append(np.stack([p * 0.75 + q * 0.25, p * 0.25 + q * 0.75], axis=1).reshape(-1, 2))
    return Polygon(rings[0], rings[1:]).buffer(0)


# Direct Connection, in the manual's pixels: the small letters are 130 high, their uprights 47
# wide, each letter here with its left edge and its foot at 0.
DC_SCALE = 0.00486      # inches a pixel
DC_STEM = 47.5
DC_GAP = 14             # between letters
DC_ARROW = (98, 235, 108)       # each arrow's length and height, the height of the bar's middle
DC_STAR = (104, 78, 35)         # the pentastar's radius, the height of its middle, its space before the d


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
    shapes = [affinity.translate(g, r, mid) for g in shapes]
    x = 2 * r + space - 10

    def write(word):
        nonlocal x
        out = []
        for ch in word:
            shape, wide = _letter(ch)
            out.append(affinity.translate(shape, x, 0))
            x += wide + DC_GAP
        return out

    shapes += write("direct")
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
    x0, x1 = 0.0, x - DC_GAP
    return [affinity.scale(affinity.translate(g.buffer(-2.5).buffer(2.5, quad_segs=2), -(x0 + x1) / 2, -mid), DC_SCALE, DC_SCALE, origin=(0, 0)) for g in shapes]
