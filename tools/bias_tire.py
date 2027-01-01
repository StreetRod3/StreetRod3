"""A 1950s bias-ply whitewall, for tools/make_tires.py: the 7.10-15 on the 1953 Studebaker.

Drawn from photos of Firestone's (reference/cars/53-Studebaker/photos/hyman-wheel.png and
hyman-trunk-spare.png): a tall, round section, a wide whitewall standing a hair above the
black, 128 gashes cut across the shoulder that scallop the tread's edge, and a tread of ribs
with sawtooth grooves between.

Inches, the axle along Z, outboard toward +Z, from the middle of the tire.
"""
import math
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from starliner_to_glb import corner_normals  # noqa: E402

GASHES = 128
# Radius and how far out from the middle, from the bead up the wheel's flange and over the sidewall.
SIDE = [(7.50, 2.50), (7.80, 2.57), (8.10, 2.80), (8.55, 3.06), (9.20, 3.30), (10.0, 3.50), (10.8, 3.56), (11.4, 3.51), (11.9, 3.40), (12.4, 3.23), (12.9, 3.01), (13.35, 2.76), (13.70, 2.50)]
WHITE = (8.22, 11.40)           # the whitewall, from just over the flange
RAISED = 0.03
CUT = 11.88                     # where the gashes start
OUTSIDE, CROWN = 14.10, 0.34    # the tread's middle, and how far its edges sit below that
EDGE = 2.50                     # the tread's half width
GROOVES = (1.72, 0.62)          # out from the middle
GROOVE_W, GROOVE_D, ZIGZAG = 0.17, 0.26, 0.055
# Round one gash's share of the tire: the cut itself, then the pleat rising to the next.
PLEAT = np.array([0.0, 0.07, 0.15, 0.5, 0.985])


def around(rows, turn):
    """rows[i] = (radius, z) at each angle of `turn`, as triangles that close on themselves."""
    r, z = np.asarray([p[0] for p in rows]), np.asarray([p[1] for p in rows])
    g = np.stack([r * np.cos(turn), r * np.sin(turn), np.broadcast_to(z, r.shape)], -1)
    h = np.roll(g, -1, 1)
    a, b, c, d = g[:-1], h[:-1], h[1:], g[1:]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])


def outward(tris):
    """Turned to face away from the middle of the rubber."""
    m = tris.mean(1)
    ring = np.hypot(m[:, 0], m[:, 1])
    core = m * [1, 1, 0] * (10.6 / ring)[:, None]
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    return np.where((((m - core) * n).sum(1) < 0)[:, None, None], tris[:, ::-1], tris)


def side_z(r):
    """How far out the sidewall stands at radius r."""
    p = np.array(SIDE)
    return PchipInterpolator(p[:, 0], p[:, 1])(r)


def tread_r(z):
    return OUTSIDE - CROWN * (np.abs(z) / EDGE) ** 2.2


def build():
    """{body: (positions, normals, indices)} in inches."""
    whole = lambda n: np.arange(n) * 2 * math.pi / n
    ring = lambda r, z, n: (np.full(n, float(r)), np.full(n, float(z)))
    black, white = [], []
    n = 192
    for s in (1, -1):
        # Bead to the foot of the gashes, smooth. Outboard it stops under the whitewall.
        r = np.r_[np.linspace(7.50, 8.10, 5), np.linspace(8.25, 11.4, 12), np.linspace(11.5, CUT, 4)]
        black.append(around([ring(q, s * side_z(q), n) for q in r], whole(n)))
        # The shoulder, over the tread's edge and down into the first groove.
        turn = ((np.arange(GASHES)[:, None] + PLEAT) * 2 * math.pi / GASHES).ravel()
        u = np.tile(PLEAT, GASHES)
        pleat = np.where(u < 0.15, 1 - 0.68 * u / 0.15, 0.32 * (1 - u) / 0.85)
        saw = ZIGZAG * (1 - 4 * np.abs(u - 0.5))
        rows = []
        for q in np.r_[CUT, 11.93, 12.3, 12.8, 13.25, 13.55]:
            depth = 0.22 * np.interp(q, (CUT, 11.93, 13.0), (0.0, 0.5, 1.0))
            lean = math.atan2(-(side_z(min(q + 0.05, 13.7)) - side_z(q - 0.05)), 0.10)       # inward along the normal
            rows.append((q - depth * pleat * math.sin(lean), s * (side_z(q) - depth * pleat * math.cos(lean))))
        for z, k in ((EDGE - 0.06, 1.0), (EDGE - 0.22, 0.8), (EDGE - 0.45, 0.0)):
            rows.append((tread_r(z) - 0.20 * pleat * k * 0.6, s * (z - 0.20 * pleat * k)))
        g = GROOVES[0]
        rows += [(np.full(len(u), tread_r(g)), s * (g + GROOVE_W / 2 + saw)), (np.full(len(u), tread_r(g) - GROOVE_D), s * (g + GROOVE_W / 2 - 0.03 + saw)),
                 (np.full(len(u), tread_r(g) - GROOVE_D), np.full(len(u), s * (g - 0.02)))]
        black.append(around(rows, turn))
    # The ribs between the first grooves.
    u = np.tile([0.0, 0.5], GASHES)
    turn = np.arange(2 * GASHES) * math.pi / GASHES
    saw = ZIGZAG * (1 - 4 * np.abs(u - 0.5))
    at = lambda z, d=0.0: (np.full(len(u), tread_r(np.mean(z)) - d), z + 0 * u)
    rows = [at(GROOVES[0] + 0.02, GROOVE_D)]
    for g in (GROOVES[0], GROOVES[1], -GROOVES[1], -GROOVES[0]):
        a, b = g + GROOVE_W / 2 + saw, g - GROOVE_W / 2 + saw
        if g != GROOVES[0]:
            rows += [at(a), at(a - 0.03, GROOVE_D)]
        if g != -GROOVES[0]:
            rows += [at(b + 0.03, GROOVE_D), at(b)]
            if g == GROOVES[1]:
                rows.append(at(0.0))
    rows.append(at(-GROOVES[0] - 0.02, GROOVE_D))
    black.append(around(rows, turn))
    # Outboard only: the whitewall, with a fine raised line near its outer edge.
    r = np.r_[WHITE[0], WHITE[0] + 0.02, np.linspace(8.5, 10.9, 12), 11.02, 11.05, 11.09, 11.12, 11.25, WHITE[1] - 0.02, WHITE[1]]
    lift = np.r_[-0.02, RAISED, np.full(12, RAISED), RAISED, RAISED + 0.018, RAISED + 0.018, RAISED, RAISED, RAISED, -0.02]
    white.append(around([ring(q, side_z(q) + h, n) for q, h in zip(r, lift)], whole(n)))

    def indexed(tris):
        tris = outward(np.concatenate(tris))
        nrm = corner_normals(tris, 32.0).reshape(-1, 3)
        corners = np.round(np.concatenate([tris.reshape(-1, 3), nrm], 1), 5)
        unique, index = np.unique(corners, axis=0, return_inverse=True)
        return unique[:, :3], unique[:, 3:], index.reshape(-1).astype(np.uint32)
    return {"Tire": indexed(black), "Whitewall": indexed(white)}
