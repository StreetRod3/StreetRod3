"""The Syrena Sport's wheel cover, for tools/make_wheels.py.

Drawn from the car's 1961 drawing and the photos of the real one: a bright outer ring, 23
webs round a channel whose floor falls away toward the rim (so each web is a triangle seen
from the side), a slot at the deep end between each pair of webs, a dome with a step in it,
and a three-eared spinner round a black center with the FSO badge.

Inches, in the wheel design's frame: the axle along Z, outboard toward +Z, here from the
rim's outboard edge.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from challenger_interior import grid_tris, prism, revolve, smooth_normals  # noqa: E402

WEBS = 23
STEPS = 8                       # columns between one web and the next
FRAME = ((0.0, 0.0, 0.0), (0, 0, 1), (1, 0, 0))
FRAME_XY = ((0.0, 0.0, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
# Radius and height, from the edge that wraps the rim's flange inward.
RING = [(8.36, -0.10), (8.44, -0.02), (8.45, 0.08), (8.40, 0.18), (8.28, 0.25), (8.10, 0.27), (7.92, 0.24), (7.80, 0.19), (7.74, 0.11), (7.72, -0.16)]
FLOOR = [(7.72, -0.16), (7.62, -0.155), (7.24, -0.06), (6.70, 0.12), (6.22, 0.30)]  # just over the rim's flange
SLOT = 1                        # the band of FLOOR the slots are cut through
DOME = [(6.22, 0.30), (6.18, 0.38), (6.08, 0.43), (5.85, 0.51), (5.50, 0.61), (5.16, 0.68), (5.02, 0.69), (4.95, 0.76), (4.88, 0.86), (4.78, 0.92), (4.62, 0.96), (4.20, 1.05), (3.60, 1.17), (3.00, 1.28), (2.40, 1.38), (1.90, 1.44)]
HUB = [(2.26, 1.36), (2.17, 1.52), (2.10, 1.74), (2.03, 1.90), (1.93, 1.99), (1.80, 2.02), (1.69, 1.99), (1.64, 1.90)]
CENTER = [(1.66, 1.915), (1.30, 1.955), (0.90, 1.98), (0.45, 1.995), (0.0, 2.0)]
EARS = (-90, 30, 150)
EAR_REACH = 3.25
BADGE_R = 0.80


def outward(tris):
    """Faces toward +Z, or away from the axle where they stand straight up."""
    tris = np.asarray(tris, float)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    if n[:, 2].sum() < 0:
        tris = tris[:, ::-1]
    return tris


def around(profile, skip=lambda band, column: False):
    """profile turned about the axle, less the cells skip picks."""
    n = WEBS * STEPS
    a = 2 * np.pi * np.arange(n + 1) / n
    p = np.array(profile, float)
    grid = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:], n + 1, 1)], -1)
    out = []
    for j in range(len(p) - 1):
        for i in range(n):
            if skip(j, i % STEPS):
                continue
            q = grid[j, i], grid[j, i + 1], grid[j + 1, i + 1], grid[j + 1, i]
            out += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return outward(out)


def web(angle):
    """One web, its top level from the dome to the ring and its foot in the floor."""
    c, s = math.cos(angle), math.sin(angle)
    rows = []
    for r, foot in ((6.16, 0.28), (6.7, 0.09), (7.24, -0.09), (7.76, -0.17)):
        top = np.interp(r, (6.16, 7.76), (0.36, 0.18))
        rows.append([(c * r - s * w, s * r + c * w, z) for w, z in ((-0.13, foot), (-0.075, top - 0.05), (-0.035, top), (0.035, top), (0.075, top - 0.05), (0.13, foot))])
    return outward(grid_tris(np.array(rows)))


def ear(degrees):
    """One of the spinner's ears: a blunt blade that thins and falls toward its tip."""
    a = math.radians(degrees)
    rows = []
    for t in np.concatenate([np.linspace(0, 0.7, 7), 0.7 + 0.3 * np.sin(np.linspace(0, np.pi / 2, 8))[1:]]):
        r = 1.85 + t * (EAR_REACH - 1.85)
        half = (0.70 - 0.32 * t) * math.sqrt(max(0.0, 1 - (max(0.0, t - 0.7) / 0.3) ** 2))
        foot = np.interp(-r, [-q[0] for q in DOME], [q[1] for q in DOME]) - 0.06
        top = 1.94 - 0.36 * t ** 1.5 - 0.10 * max(0.0, (t - 0.7) / 0.3) ** 3
        row = []
        for u, h in ((-1, 0), (-0.94, 0.55), (-0.78, 0.86), (-0.4, 0.97), (0, 1), (0.4, 0.97), (0.78, 0.86), (0.94, 0.55), (1, 0)):
            w = u * half
            row.append((math.cos(a) * r - math.sin(a) * w, math.sin(a) * r + math.cos(a) * w, foot + h * (top - foot)))
        rows.append(row)
    return outward(grid_tris(np.array(rows)))


def badge():
    """The FSO badge: a ring, a bar across, and the F's stem and arm."""
    z = 1.96
    out = [outward(revolve([(BADGE_R, z), (BADGE_R, 2.03), (BADGE_R - 0.09, 2.03), (BADGE_R - 0.09, z)], FRAME, 48))]

    def bar(x0, y0, x1, y1):
        out.append(prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, 2.025, FRAME_XY))

    r = BADGE_R - 0.03
    bar(-0.06, -r, 0.06, r)
    bar(-r, -0.04, r, 0.04)
    bar(-0.06, 0.34, 0.34, 0.44)
    return out


def indexed(meshes, lift, crease):
    tris = np.concatenate(meshes) + [0, 0, lift]
    area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
    tris = tris[area > 1e-9]
    # smooth_normals welds in meters.
    nrm = smooth_normals(tris * 0.0254, crease).reshape(-1, 3)
    corners = np.round(np.concatenate([tris.reshape(-1, 3), nrm], 1), 5)
    unique, index = np.unique(corners, axis=0, return_inverse=True)
    return unique[:, :3], unique[:, 3:], index.reshape(-1).astype(np.uint32)


def build(edge):
    """{body: (positions, normals, indices)} in inches, edge being the rim's outboard edge."""
    middle = (STEPS // 2 - 1, STEPS // 2)
    cover = [around(RING), around(FLOOR, lambda band, column: band == SLOT and column in middle), around(DOME),
             outward(revolve(HUB, FRAME, 72))]
    cover += [web(2 * math.pi * k / WEBS) for k in range(WEBS)] + [ear(d) for d in EARS]
    return {"Cover": indexed(cover, edge, 40.0),
            "Center": indexed([outward(revolve(CENTER, FRAME, 48))], edge, 40.0),
            "Badge": indexed(badge(), edge, 30.0)}
