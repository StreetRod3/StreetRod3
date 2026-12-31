"""The flat-four's flat cooling, as on Volkswagen's Type 3: for tools/make_vw.py's `pancake`.

The Type 3 stood its luggage on the engine, so its fan is on the end of the crank instead of up
on the generator's shaft. A cast housing in two halves goes round the fan, one arm out to each
bank: the right one leaves the top of the scroll, the left one the bottom, the way the fan turns.
Each arm has a duct forward into its bank's tin and ends in a neck for the heater's hose. The
generator lies in a saddle on the left arm, its belt behind the housing, and the coil on the right
arm. The oil cooler lies down, and a flat box with the filler and the breather is where the
Beetle's generator stands. The muffler is farther back, clear of the housing, with one tailpipe.

Drawn after Volkswagen's Type 3 Parts Book, illustrations 5, A5, B4 and 13 (see
reference/parts/vw-1600/notes.md). It gives no sizes but the generator strap's, 90 or 105 mm;
the rest are measured from the drawing against that. What the engine here leaves off is the
intake housing over the pulley and its bellows, which on a Type 3 draw the air from outside.

Millimeters, in make_vw.py's frame: +X toward the flywheel, +Y the car's left, +Z up.
"""
import math

import numpy as np
from scipy.interpolate import CubicSpline

import engine_meshes as em
import make_vw as vw
from make_235 import fillet_path
from make_vw import X, Y, Z, Bank, bar, boxed, hexagon, hose, lathe, nut, pipe, plate, rect, rounded, slab

HOUSING_X = (-245.0, -164.0)    # its back face and its front one
SPLIT_X = -203.0                # where the halves meet
FAN_R = 124.0
INLET_R = 102.0                 # the opening the fan draws through
GEN = (194.0, 118.0)            # y, z of the generator's axis
GEN_R = 48.5
GEN_X = (-94.0, -246.0)
BELT_X = -262.0
PULLEY_R = 84.0
GEN_PULLEY_R = 42.0
NECK_Y = 340.0                  # the arms' ends
RIGHT_ARM = ((60, 104, 58), (-40, 112, 54), (-130, 74, 44), (-215, 52, 35), (-NECK_Y + 12, 50, 32))     # y, z, half its height
LEFT_ARM = ((-40, -96, 62), (60, -84, 66), (128, -18, 50), (196, 22, 37), (262, 40, 33), (NECK_Y - 12, 50, 32))
COIL = ((-204.0, -138.0, 153.0), (0.0, -1.0, 0.0))
MUFFLER_X = -305.0
MUFFLER_Z = -152.0


# A casting drawn as a distance to its surface, its shapes blended where they meet.

def blend(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def arm(p, path, half_x, r):
    """A tapering arm along (y, z, half height) points, flat front and back."""
    best = np.full(p.shape[:-1], 1e9)
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        d = b[:2] - a[:2]
        t = np.clip(((p[..., 1:] - a[:2]) @ d) / (d @ d), 0, 1)
        best = np.minimum(best, np.linalg.norm(p[..., 1:] - a[:2] - t[..., None] * d, axis=-1) - (a[2] + t * (b[2] - a[2])))
    return rolled(best, np.abs(p[..., 0] - SPLIT_X) - half_x, r)


def rolled(a, b, r):
    """What is inside both, its edge rounded by r."""
    a, b = a + r, b + r
    return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r


def block(p, lo, hi, r):
    lo, hi = np.array(lo, float), np.array(hi, float)
    q = np.abs(p - (lo + hi) / 2) - (hi - lo) / 2 + r
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def scroll(y, z):
    """The scroll's radius: it opens out twice round, toward each arm."""
    turn = np.degrees(np.arctan2(z, y)) % 360       # from the car's left, over the top, to its right
    return 156 + np.interp(turn, [0, 30, 100, 150, 210, 280, 330, 360], [4, 0, 13, 3, 0, 9, 9, 4])


def housing_distance(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    r = np.hypot(y, z)
    x0, x1 = HOUSING_X
    d = rolled(r - scroll(y, z), np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2, 15)
    d = blend(d, arm(p, RIGHT_ARM, 36, 16), 22)
    d = blend(d, arm(p, LEFT_ARM, 36, 16), 22)
    # The ducts forward into the tins.
    d = blend(d, block(p, (-208, -205, 16), (-126, -108, 94), 13), 12)
    d = blend(d, block(p, (-208, 112, -2), (-90, 205, 58), 13), 12)
    # The generator's saddle, hollowed to it.
    d = blend(d, block(p, (-231, GEN[0] - 58, 20), (-177, GEN[0] + 58, GEN[1] - 4), 7), 10)
    d = np.maximum(d, -(np.hypot(y - GEN[0], z - GEN[1]) - GEN_R - 1.5))
    # Room for the distributor's clamp and its bolt.
    d = np.maximum(d, -block(p, (-176, 64, 86), (-140, 102, 126), 8))
    # The hollow the fan turns in, and the opening it draws through.
    d = np.maximum(d, -np.maximum(r - INLET_R - 4, x + 212))
    return np.maximum(d, -np.maximum(r - FAN_R - 7, np.abs(x + 208) - 25))


def seam_distance(p):
    """The flange the halves meet in, standing a little proud all round."""
    d = np.maximum(housing_distance(p) - 4.5, np.abs(p[..., 0] - SPLIT_X) - 4)
    return np.maximum(d, -(np.hypot(p[..., 1] - GEN[0], p[..., 2] - GEN[1]) - GEN_R - 1.5))


def cast(distance, lo, hi, step):
    """A mesh of where `distance` is 0 in the box: a vertex to each cell the surface goes through,
    moved onto the surface, with the surface's own normals."""
    lo = np.array(lo, float)
    step = np.broadcast_to(np.array(step, float), 3)
    n = np.ceil((np.array(hi) - lo) / step).astype(int) + 1
    axes = [lo[k] + step[k] * np.arange(n[k]) for k in range(3)]
    d = distance(np.stack(np.meshgrid(*axes, indexing="ij"), -1))
    sign = d < 0
    total, count = np.zeros((*(n - 1), 3)), np.zeros(n - 1)
    corner = np.stack(np.meshgrid(*[np.arange(m - 1) for m in n], indexing="ij"), -1).astype(float)
    for ax in range(3):
        for i in (0, 1):
            for j in (0, 1):
                o = [0, 0, 0]
                o[(ax + 1) % 3], o[(ax + 2) % 3] = i, j
                a = tuple(slice(o[k], o[k] + n[k] - 1) for k in range(3))
                o[ax] = 1
                b = tuple(slice(o[k], o[k] + n[k] - 1) for k in range(3))
                on = sign[a] != sign[b]
                at = corner + np.array(o, float) - np.eye(3)[ax] + np.eye(3)[ax] * (d[a] / np.where(d[a] == d[b], 1, d[a] - d[b]))[..., None]
                total += np.where(on[..., None], at, 0)
                count += on
    cells = count > 0
    number = np.full(n - 1, -1)
    number[cells] = np.arange(cells.sum())
    p = lo + step * total[cells] / count[cells][:, None]

    def slope(q, h=0.4):
        g = np.stack([distance(q + np.eye(3)[k] * h) - distance(q - np.eye(3)[k] * h) for k in range(3)], -1) / (2 * h)
        size = np.linalg.norm(g, axis=-1, keepdims=True)
        return np.where(size > 1e-3, g / np.maximum(size, 1e-3), X)     # nowhere to go in a hollow's middle

    for _ in range(3):
        p = p - slope(p) * np.clip(distance(p), -step.min() / 2, step.min() / 2)[:, None]
    tris = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        inner = [slice(1, n[k] - 1) for k in range(3)]
        inner[ax] = slice(0, n[ax] - 1)
        a = sign[tuple(inner)]
        inner[ax] = slice(1, n[ax])
        at = np.argwhere(a != sign[tuple(inner)])
        at[:, u] += 1
        at[:, v] += 1
        q = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = at.copy()
            c[:, u] -= du
            c[:, v] -= dv
            q.append(number[c[:, 0], c[:, 1], c[:, 2]])
        q = np.stack(q, 1)
        tris += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    tris = np.vstack(tris)
    nrm = slope(p)
    face = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    back = (face * nrm[tris].sum(1)).sum(1) < 0
    tris[back] = tris[back][:, ::-1]
    tris = tris[np.linalg.norm(face, axis=1) > 1e-6]
    return p, nrm, tris.astype(np.uint32).ravel()


def on_rim(deg):
    """A point on the scroll's edge that far round from the car's left, over the top."""
    t = math.radians(deg)
    m = np.array([0.0, math.cos(t), math.sin(t)])
    return m * float(scroll(m[1], m[2])), m


def fan_housing():
    """The two halves, the flange they meet in, the bolts, the necks for the heater's hoses."""
    body = [cast(housing_distance, (-258, -352, -182), (-80, 352, 182), 7.0),
            cast(seam_distance, (-211, -352, -182), (-195, 352, 182), (2.0, 7.0, 7.0)),
            # The lip round the inlet.
            lathe(X * HOUSING_X[0], -X, [(-13, INLET_R), (6, INLET_R), (7.5, INLET_R + 2), (7.5, INLET_R + 9), (5, INLET_R + 12), (-6, INLET_R + 13)][::-1], 72)]
    bolts = []
    for deg in (62, 88, 116, 152, 188, 222, 252, 282, 340):     # clear of the arms and the saddle
        at, m = on_rim(deg)
        at = at + X * SPLIT_X + m * 5
        body.append(lathe(at - X * 24, X, [(0, 0), (0, 8), (2, 10), (46, 10), (48, 8), (48, 0)], 18))
        bolts += [hexagon(at - X * 24, -X, 10, 5), lathe(at - X * 24, -X, [(0, 0), (0, 8), (1.4, 8), (1.4, 0)], 14)]
    for path, spots in ((RIGHT_ARM, (3,)), (LEFT_ARM, (4,))):
        for k in spots:
            y, z, h = path[k]
            for up in (1, -1):
                at = np.array([SPLIT_X, y, z + up * (h + 4)])
                body.append(lathe(at - X * 22, X, [(0, 0), (0, 7), (2, 9), (42, 9), (44, 7), (44, 0)], 16))
                bolts.append(hexagon(at - X * 22, -X, 10, 5))
    for s, (y, z, h) in ((-1, RIGHT_ARM[-1]), (1, LEFT_ARM[-1])):
        body.append(lathe((SPLIT_X, s * (NECK_Y - 14), z), Y * s, [(-14, 31), (18, 31), (20, 34), (25, 34), (26, 31), (26, 27), (8, 27), (8, 0)], 32))
    # Studs with nuts round the inlet, where a Type 3's intake housing goes.
    for deg in (28, 68, 112, 158, 205, 250, 292, 335):
        t = math.radians(deg)
        at = np.array([HOUSING_X[0], 127 * math.cos(t), 127 * math.sin(t)])
        body.append(lathe(at + X * 8, -X, [(0, 0), (0, 11), (14, 8.5), (17, 7.5), (17, 3.6), (8, 3.4), (8, 0)], 18))
    return em.merge(body), em.merge(bolts)


def cooling_fan():
    """On the crank: its back plate, the curved vanes, the ring over them."""
    c = np.zeros(3)
    x0, x1 = -188.0, -227.0
    out = [lathe(c + X * x0, -X, [(0, 0), (0, FAN_R), (2.5, FAN_R), (4, 84), (16, 50), (20, 34), (49, 32), (49, 0)], 56),
           lathe(c + X * x1, X, [(-3, 88), (-1, 90), (0, 104), (2, FAN_R), (4.5, FAN_R), (3, 104), (1, 89), (-3, 88)], 56)]
    vanes = 30
    for k in range(vanes):
        t0 = 2 * math.pi * k / vanes
        path = [(r * math.cos(t0 + a), r * math.sin(t0 + a)) for r, a in ((76, 0.0), (90, 0.03), (108, 0.10), (FAN_R - 1, 0.21))]
        out.append(vw.sheet(path, c, Y, Z, x1 + 2, x0 - 2, 2.0))
    return em.merge(out)


def generator():
    """Lying in the housing's saddle, the pulley at its back."""
    c = np.array([0.0, *GEN])
    front, back = GEN_X
    n = front - back
    body = [lathe(c + X * front, -X, [(0, 0), (0, 20), (2, 40), (7, 46), (20, GEN_R), (22, GEN_R - 1.5), (n - 20, GEN_R - 1.5), (n - 18, GEN_R),
                                      (n - 5, GEN_R - 1), (n, 42), (n, 16), (n + 3, 14), (n + 3, 0)], 40)]
    bolts = []
    for deg in (28, 74):            # the terminals, up by the front end
        t = math.radians(deg)
        d = np.array([0.0, math.cos(t), math.sin(t)])
        at = c + X * (front - 24) + d * (GEN_R - 2)
        body.append(bar(at, d, 6, 7, 12))
        bolts.append(nut(at + d * 7, d, 8, 4, 6))
    for deg in (40, 220):
        t = math.radians(deg)
        bolts.append(hexagon(c + np.array([back, 32 * math.cos(t), 32 * math.sin(t)]), -X, 8, 4))
    slots = [em.rounded_rect(c + np.array([-108.0, (GEN_R + 0.1) * math.cos(t), (GEN_R + 0.1) * math.sin(t)]), (0, math.cos(t), math.sin(t)),
                             (0, -math.sin(t), math.cos(t)), 9, 3.5, 4) for t in (0.0, math.pi / 2)]
    # The strap over it, bolted down to the saddle on both sides.
    xm, r = -204.0, GEN_R + 0.6
    arc = [((r) * math.cos(t), r * math.sin(t)) for t in np.linspace(-0.12, math.pi + 0.12, 26)]
    foot = arc[0][1]
    path = [(r + 17, foot - 2)] + [(r + 3, foot - 2)] + arc + [(-r - 3, foot - 2), (-r - 17, foot - 2)]
    strap = [vw.sheet(path, c, Y, Z, xm - 11, xm + 11, 2.4)]
    for s in (1, -1):
        bolts.append(nut(c + np.array([xm, s * (r + 9.5), foot - 0.6]), Z, 13, 7, 8))
    return {"generator": em.merge(body), "generator_slots": em.merge(slots), "generator_strap": em.merge(strap),
            "generator_bolts": em.merge(bolts)}


def pulleys():
    """The crank's pulley with its cooling blades, the generator's, the belt round them."""
    def groove(r, wide=8.0, deep=13.0):
        return [(-wide - 1.5, r), (-wide, r), (-3.5, r - deep), (3.5, r - deep), (wide, r), (wide + 1.5, r)]

    c, r = X * BELT_X, PULLEY_R
    crank = [lathe(c, -X, [(-10.5, 58), (-10.5, r - 4)] + groove(r) + [(10.5, r - 4), (12, r - 8), (12, r - 14), (-10.5, r - 16)], 64),
             lathe(c, X, [(-9, 0), (-9, 24), (-6, 27), (24, 27), (24, 0)], 32)]
    blades = 12
    for k in range(blades):         # they pull air in past the pulley
        t0 = 2 * math.pi * k / blades
        rows, nrm = [], []
        for x, a in ((10.0, -0.10), (0.0, 0.0), (-10.0, 0.13)):
            u = np.array([0.0, math.cos(t0 + a), math.sin(t0 + a)])
            rows.append([c + X * x + u * 25, c + X * x + u * (r - 13)])
            nrm.append(np.cross(X * -1.0, u))
        for side in (1, -1):
            p = np.array([q + m * 1.3 * side for row, m in zip(rows, nrm) for q in row])
            m = np.array([m * side for m in nrm for _ in (0, 1)])
            crank.append(em.orient(p, m, [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]]))
    crank_bolt = [hexagon(c - X * 9, -X, 30, 12), lathe(c - X * 9, -X, [(0, 0), (0, 21), (2.5, 21), (2.5, 0)], 28)]
    gen, r = np.array([BELT_X, *GEN]), GEN_PULLEY_R
    small = [lathe(gen, -X, [(-10.5, 0), (-10.5, r - 4)] + groove(r) + [(10.5, r - 4), (9, r - 8), (5, 24), (5, 0)], 44), bar(gen + X * 16, -X, 9, 18, 16)]
    gen_nut = [hexagon(gen - X * 5, -X, 24, 9), bar(gen - X * 14, -X, 7, 4, 14)]
    d = np.array(GEN)
    base, lean = math.atan2(d[1], d[0]), math.acos((PULLEY_R - GEN_PULLEY_R) / np.linalg.norm(d))
    pts, nrm = [], []
    for o, rad, a0, a1, k in ((np.zeros(2), PULLEY_R + 0.6, base + lean, base + 2 * math.pi - lean, 40), (d, GEN_PULLEY_R + 0.6, base - lean, base + lean, 24)):
        for t in np.linspace(a0, a1, k):
            m = np.array([math.cos(t), math.sin(t)])
            pts.append(o + rad * m)
            nrm.append(m)
    pts, nrm = np.array(pts), np.array(nrm)
    lift = lambda q, x: np.c_[np.full(len(q), x), q]
    n3, inner = lift(nrm, 0.0), pts - nrm * 9
    a, b, e, f = lift(pts, BELT_X - 6.5), lift(pts, BELT_X + 6.5), lift(inner, BELT_X - 4), lift(inner, BELT_X + 4)
    flat = np.tile(X, (len(pts), 1))
    belt = em.merge([vw.between(a, b, n3), vw.between(e, f, -n3), vw.between(a, e, -flat), vw.between(b, f, flat)])
    return em.merge(crank), em.merge(small), em.merge(crank_bolt), em.merge(gen_nut), belt


def oil_cooler():
    """Lying on its pad between the banks."""
    x0, x1, y0, y1 = -30.0, 62.0, 26.0, 120.0
    out = [boxed(0, 52, 50, 116, 93, 104, 4, 2), boxed(x0, x1, y0, y1, 103.5, 107.5, 5, 1.5), boxed(x0 + 4, x1 - 4, y0 + 4, y1 - 4, 107.5, 138, 4, 1),
           boxed(x0, x1, y0, y1, 138, 143, 5, 2)]
    return em.merge(out + [boxed(x0 + 1, x1 - 1, y0 + 1, y1 - 1, z, z + 1.8, 4, 0) for z in np.arange(111, 137, 5.0)])


def oil_filler():
    """The flat box with the filler and the breather, on the pad for the Beetle's generator."""
    box = [boxed(-140, -64, -98, -20, 97, 107.5, 9, 2),
           slab(rect(-143, -83, -142, -18, 14), (0, 0, 0), X, Y, 107, 144, 3, 8, 4),
           slab(rect(-147, -79, -146, -14, 16), (0, 0, 0), X, Y, 107, 110.5, 0, 1),
           lathe((-113, -106, 142), Z, [(0, 27), (8, 27), (8, 0)], 32),
           lathe((-113, -38, 142), Z, [(0, 12), (6, 12), (6, 7.5), (17, 7.5), (18, 6.5), (18, 0)], 20)]
    box += [nut((x, y, 107.5), Z, 13, 7, 5) for x, y in ((-73, -89), (-73, -29))]
    c = (-113, -106, 150)
    cap = [lathe(c, Z, [(0, 0), (0, 29), (2, 31), (9, 31), (11, 29), (11, 0)], 36), slab(rect(-25, 25, -4.5, 4.5, 4, 4), (c[0], c[1], 160), X, Y, 0, 9, 0, 2)]
    return em.merge(box), em.merge(cap)


def muffler_outline(half_z, half_x):
    return rounded([(-half_z, -half_x, half_x * 0.92), (half_z, -half_x, half_x * 0.92), (half_z, half_x, half_x * 0.92), (-half_z, half_x, half_x * 0.92)], 6)


def curve(points, n):
    """A smooth line through points, n of them along it."""
    points = np.array(points, float)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    return list(CubicSpline(along, points)(np.linspace(0, along[-1], n)))


def exhaust():
    """The muffler across under the housing's back, lower in the middle for it, the shields on
    top, the pods and heat exchangers into it, and one tailpipe out to the left."""
    body, flanges, hard, shells = [], [], [], []
    zm, xm = MUFFLER_Z, MUFFLER_X
    half_y, hz, hx = 338.0, 52.0, 45.0
    # Its top steps down between the shields.
    ys = np.array([-half_y, -half_y + 6, -half_y + 22, -190, -150, 150, 190, half_y - 22, half_y - 6, half_y])
    tops = np.interp(np.abs(ys), [0, 150, 190, 400], [zm + 28, zm + 28, zm + hz, zm + hz])
    pinch = np.array([0.55, 0.86, 1, 1, 1, 1, 1, 1, 0.86, 0.55])
    rows = []
    for y, top, k in zip(ys, tops, pinch):
        mid, h = (top + zm - hz) / 2, (top - zm + hz) / 2
        q, m = muffler_outline(h * k, hx * k)
        rows.append((np.c_[xm + q[:, 1], np.full(len(q), y), mid + q[:, 0]], np.c_[m[:, 1], np.zeros(len(q)), m[:, 0]]))
    for (p0, n0), (p1, n1) in zip(rows, rows[1:]):
        body.append(vw.between(p0, p1, (n0 + n1) / 2))
    for (p, _), s in ((rows[0], -1.0), (rows[-1], 1.0)):
        k = len(p)
        body.append(em.orient(np.vstack([p.mean(0), p]), np.tile(Y * s, (k + 1, 1)), [[0, 1 + j, 1 + (j + 1) % k] for j in range(k)]))
    for y in (-half_y + 22, half_y - 22):
        big = muffler_outline(hz + 3, hx + 3)
        body.append(slab(big, (xm, y, zm), Z, X, -5, 5, 2, 2))
    # The shields: pressed plates over the ends and the middle, turned down at their edges.
    for y0, y1, top in ((-322, -178, zm + hz + 6), (178, 322, zm + hz + 6), (-140, 140, zm + 34)):
        w = hx - 4
        path = [(xm - w - 7, top - 26), (xm - w, top), (xm + w, top), (xm + w + 7, top - 26)]
        body.append(vw.sheet(vw.path2(path, 9), (0, 0, 0), X, Z, -y1, -y0, 1.6))
        for y in (y0 + 34, y1 - 34):
            body.append(pipe([(xm - w + 8, y, top + 0.6), (xm + w - 8, y, top + 0.6)], 4.0, 8))
    for s in (1, -1):
        b = Bank(s)
        port = b.at(-vw.HEAD_HALF - 5, *vw.EXHAUST)
        stud = [(y - vw.EXHAUST[0], z - vw.EXHAUST[1]) for y, z in vw.EXHAUST_STUDS]
        u = b.way(0, 1, 0)
        for e in (1, -1):
            p = b.at(e * (vw.HEAD_HALF + 5), *vw.EXHAUST)
            k = X * e
            sd = 1.0 if np.cross(k, u) @ Z > 0 else -1.0
            flanges.append(plate([(0, 0, 25)] + [(a, c * sd, 11) for a, c in stud], p, k, u, 9, 1))
            hard += [nut(p + u * a + Z * c + k * 9, k, 13, 7, 8) for a, c in stud]
        # The near port's pod, back under the housing's arm and down into the muffler's end.
        end = np.array([xm + 4, s * 268.0, zm + hz - 4])
        path = curve([port, port - X * 24, np.array([port[0] - 78, s * 252.0, -46.0]), np.array([-222.0, s * 265.0, -62.0]), np.array([xm + 16, s * 268.0, -78.0]), end], 34)
        f = np.linspace(0, 1, len(path))
        body.append(pipe(path, np.interp(f, [0, 0.14, 0.30, 0.45, 0.66, 0.82, 0.92, 1], [19, 19, 30, 37, 37, 29, 22, 22]), 24, False))
        heart = path[int(len(path) * 0.5)]
        up = em.unit((0.1, s, -0.06))
        body.append(lathe(heart, up, [(20, 32), (40, 27), (62, 27), (62, 25), (36, 25)], 24))
        neck = np.array([SPLIT_X, s * (NECK_Y + 6), RIGHT_ARM[-1][1]])
        top = heart + up * 56
        # Out of the neck, round in a loop and back in to the pod.
        c, half = (neck + top) / 2, (neck - top) / 2
        c = np.array([c[0], s * 352.0, c[2]])
        loop = [c + np.array([half[0] * math.cos(t), s * abs(half[2]) * math.sin(t), half[2] * math.cos(t)]) for t in np.linspace(0, math.pi, 17)]
        run = curve([neck, *loop, top], 34)
        shells.append(hose(run, 27.0))
        # The far port's, down under the cylinders and back through the heat exchanger.
        far = b.at(vw.HEAD_HALF + 5, *vw.EXHAUST)
        iy, iz = vw.INLETS
        inlet = np.array([xm + hx - 4, s * iy, iz])
        body.append(pipe(fillet_path([far, far + X * 46, far + np.array([46, s * 12, -88]), np.array([far[0] - 26, s * (iy - 26), iz]),
                                      np.array([far[0] - 80, s * iy, iz]), inlet], 30, 6), 19.0, 16, False))
        x0, x1 = b.o[0] - 104, b.o[0] + 76
        body.append(slab(rect(-46, 46, -47, 40, 24, 5), (0, s * (iy - 8), iz + 2), Y, Z, x0, x1, 16, 16, 4))
        body.append(slab(rect(-55, 55, -2, 2, 1, 1), (0, s * (iy - 8), iz + 2), Y, Z, x0 + 10, x1 - 10))
        body.append(lathe((inlet[0], s * iy, iz), X, [(0, 26), (40, 26), (40, 22)], 24))
        hard.append(lathe((inlet[0] + 28, s * iy, iz), X, [(0, 26), (0, 31), (14, 31), (14, 26)], 24))
        hard.append(nut((inlet[0] + 35, s * iy + 5, iz - 34), Y, 11, 6, 8))
        # The plate over the port's top, where the single carburetor's heat riser would bolt on.
        riser = vw.riser_port(s)
        hard.append(plate([(0, 0, 11), (0, 22, 9), (0, -22, 9)], riser - Z * 6, Z, X, 8))
    # The tailpipe: out of the middle of the back, along it and out by the left end.
    at = np.array([xm - hx + 4, 40.0, zm - 14])
    back = xm - hx - 48
    tail = fillet_path([at, np.array([back, at[1], at[2] - 5]), np.array([back, 220.0, zm - 30]), np.array([xm - hx - 125, 234.0, zm - 32])], 33, 9)
    body.append(lathe(at, -X, [(0, 26), (16, 26), (16, 30), (22, 30), (22, 21)], 24))
    tip = em.unit(tail[-1] - tail[-2])
    body.append(pipe(tail, 20.0, 20, False))
    hard.append(lathe(tail[-1] - tip * 78, tip, [(0, 20), (0, 25), (12, 25), (12, 20)], 24))
    pipes = [lathe(tail[-1] - tip * 74, tip, [(0, 0), (0, 22.5), (96, 22.5), (97, 21.5), (96, 20.5), (40, 20.5)], 28)]
    return {"exhaust_muffler": em.merge(body), "exhaust_flanges": em.merge(flanges), "exhaust_hardware": em.merge(hard),
            "exhaust_tailpipes": em.merge(pipes), "exhaust_bore": em.disc(tail[-1] - tip * 30, tip, 20.6, 24), "heater_hoses": em.merge(shells)}


# The headers for it. None of the tubes can cross under the pulley, with the fan's housing there,
# so each side's stay on their own side as on EMPI's for the Type 3: the port's by the pulley goes
# out behind the housing's arm, round and down, and in along the bottom, and the far port's comes
# back under the cylinders and in on top of it.

COLLECTOR = (-330.0, -178.0)    # x where the tubes go in, z of its middle
ROW_X = -286.0                  # where the tubes run across, behind the housing
FAR_Y = 285.0
STINGER = (236.0, 44.0)         # short, and level, to go out under a bumper
CANISTER = (-452.0, -180.0, -66.0, -330.0)


def header():
    """The tubes, their flanges, the collector and its flange; caps on the necks for the heater's
    hoses; and the point the collector's pipe starts from."""
    cx, cz = COLLECTOR
    r = vw.TUBE_R
    tubes, flanges, hard, caps = [], [], [], []
    stud = [(y - vw.EXHAUST[0], z - vw.EXHAUST[1]) for y, z in vw.EXHAUST_STUDS]
    top, low, in_y = cz + r + 0.5, cz - r - 0.5, r + 0.5
    for s in (1, -1):
        b = Bank(s)
        u = b.way(0, 1, 0)
        for e in (1, -1):
            p = b.at(e * (vw.HEAD_HALF + 5), *vw.EXHAUST)
            k = X * e
            sd = 1.0 if np.cross(k, u) @ Z > 0 else -1.0
            flanges.append(plate([(0, 0, 23)] + [(a, c * sd, 10) for a, c in stud], p, k, u, 8, 1))
            hard += [nut(p + u * a + Z * c + k * 8, k, 13, 7, 8) for a, c in stud]
        near = b.at(-vw.HEAD_HALF - 5, *vw.EXHAUST)
        tubes.append(pipe(fillet_path([near, near - X * 32, (-176.0, s * 244.0, -36.0), (ROW_X, s * 250.0, -40.0), (ROW_X, s * 384.0, -104.0), (ROW_X, s * 338.0, low),
                                       (ROW_X, s * in_y, low), (cx - 4, s * in_y, low)], 42, 10), r, 22, False))
        far = b.at(vw.HEAD_HALF + 5, *vw.EXHAUST)
        tubes.append(pipe(fillet_path([far, far + X * 48, far + np.array([48, s * 14, -88]), (far[0] - 30, s * (FAR_Y - 26), top), (far[0] - 90, s * FAR_Y, top),
                                       (ROW_X, s * FAR_Y, top), (ROW_X, s * in_y, top), (cx - 4, s * in_y, top)], 42, 10), r, 22, False))
        # Where the far tube slips together, with its clamp.
        x = -150.0
        tubes.append(lathe((x + 30, s * FAR_Y, top), -X, [(0, r), (0, r + 2), (52, r + 2), (54, r)], 24))
        hard += [lathe((x + 24, s * FAR_Y, top), -X, [(0, r + 2), (0, r + 4.5), (13, r + 4.5), (13, r + 2)], 24),
                 nut((x + 17.5, s * FAR_Y + 5, top - 24), Y, 11, 6, 8), boxed(x + 12, x + 23, s * FAR_Y - 8, s * FAR_Y + 5, top - 29, top - 18, 2, 1)]
        riser = vw.riser_port(s)
        hard.append(plate([(0, 0, 11), (0, 22, 9), (0, -22, 9)], riser - Z * 6, Z, X, 8))
        arm_z = RIGHT_ARM[-1][1]
        caps.append(lathe((SPLIT_X, s * (NECK_Y + 12.2), arm_z), Y * s, [(0, 0), (0, 36.5), (6, 36.5), (8, 34.5), (8, 24), (6, 22), (6, 0)], 32))
    body, ends, bolts, at = vw.collector(cx, cz)
    return ({"exhaust_header": em.merge(tubes + body), "exhaust_flanges": em.merge(flanges + ends), "exhaust_hardware": em.merge(hard + bolts), "exhaust_caps": em.merge(caps)}, at)


def dress():
    """What the engine wears in place of make_vw.dress(): no carburetor or intake, which are
    the dual ones' own models."""
    out = {}
    out["fan_shroud_cast"], out["fan_shroud_bolts"] = fan_housing()
    out["cooling_fan"] = cooling_fan()
    out.update(generator())
    out["pulley_crank"], out["pulley_generator"], out["pulley_bolts_crank"], out["pulley_bolts_generator"], out["belt"] = pulleys()
    out["oil_cooler"] = oil_cooler()
    out["oil_filler_box"], out["oil_filler_cap"] = oil_filler()
    for s, side in ((1, "left"), (-1, "right")):
        out[f"cooling_tin_{side}"], out[f"cooling_tin_seals_{side}"], out[f"cooling_tin_screws_{side}"] = vw.tin(s)
    out["distributor"], out["distributor_cap"], out["distributor_vacuum"], out["distributor_clamp"], towers = vw.distributor((0.9, -0.43))
    out["coil"], out["coil_top"], out["coil_hardware"], coil_top = vw.coil(COIL, -Z)
    out["plug_wires"], out["plug_wire_boots"], out["coil_lead"] = vw.wires(towers, coil_top)
    out["fuel_pump"], out["fuel_pump_nuts"] = vw.fuel_pump()
    out.update(exhaust())
    return out
