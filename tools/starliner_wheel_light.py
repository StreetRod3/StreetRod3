#!/usr/bin/env python3
"""The 1953 Starliner's wheel and tire for the game, in few triangles:

    python3 tools/starliner_wheel_light.py      # assets/parts/wheel-starliner-15x5.glb, tire-710-15.glb

The full ones are tools/make_wheels.py's and tools/make_tires.py's, in
reference/cars/53-Studebaker/full/, and the SolidCraft designs are of those. Here the same
outlines are turned with fewer steps, shaded as the full ones are. Left out is what never
shows: the steel's front under the chrome disc, the lug holes against the hub, and the tire
under the whitewall and inside the flanges. The rim under the tire stays, plainer, because a
car with no tires shows it.

Inches: (radius, out from the middle of the rim).
"""
import math
import os
import sys

import numpy as np
from scipy.spatial import Delaunay

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bias_tire  # noqa: E402
from make_wheels import BODY_PAINT, CHROME, GOLD, ROOT, RUBBER, TO_GAME, write_glb  # noqa: E402
from make_tires import WHITE  # noqa: E402

CORNER = 24.0                   # degrees; an outline's sharper bends are edges
CLOSE = 0.008                   # how far the outline may move

FLANGE = [(7.28, 2.75), (7.426, 2.762), (7.572, 2.790), (7.714, 2.834), (7.851, 2.892), (7.939, 2.939), (8.022, 2.992), (8.10, 3.05)]
TIP = [(8.10, 3.05), (8.15, 3.034), (8.191, 2.995), (8.211, 2.925), (8.191, 2.855), (8.15, 2.816), (8.10, 2.80)]
BEAD = [(8.10, 2.80), (7.963, 2.671), (7.799, 2.574), (7.619, 2.516), (7.559, 2.489), (7.515, 2.434), (7.50, 2.369)]
BARREL = [(7.50, 2.369), (7.50, 1.60), (6.90, 1.00), (6.90, -0.40), (7.50, -1.00), (7.50, -2.369)]
INSIDE = [(7.28, -2.75), (7.28, -1.00), (6.68, -0.40), (6.68, 1.00), (7.28, 1.60), (7.28, 2.15)]
PAN = [(7.28, 2.150), (7.046, 1.977), (6.795, 1.822), (6.531, 1.686)]
VENTED = [(6.531, 1.686), (6.04, 1.50), (5.42, 1.385), (4.80, 1.35)]
HUB = [(4.80, 1.35), (3.80, 1.35), (3.00, -0.05), (1.50, -0.05), (1.50, 0.15)]
VENTS, VENT_AT, VENT_R, STEEL = 6, 5.6, 0.65, 0.2
DISC = [(1.90, 4.95), (1.92, 5.02), (1.97, 4.99), (5.656, 2.698), (5.994, 2.488), (6.063, 2.450), (6.137, 2.420), (6.215, 2.398), (6.297, 2.385), (6.382, 2.382), (6.461, 2.389),
        (6.541, 2.405), (6.617, 2.430), (6.689, 2.462), (6.910, 2.601), (7.110, 2.772), (7.28, 2.970), (7.32, 2.961), (7.35, 2.941), (7.376, 2.902), (7.38, 2.84), (7.36, 2.67)]
DISC_BACK = [(7.28, 2.67), (6.914, 2.482), (6.708, 2.372), (6.461, 2.304), (6.211, 2.319), (5.979, 2.412), (5.637, 2.618), (1.90, 4.87), (0.0, 4.80)]
GOLD_IN = [(0.0, 4.84), (0.6, 4.8502), (1.14, 4.8776), (1.55, 4.921), (1.90, 4.98), (1.90, 4.90)]
VALVE = (6.50, 142.0, 0.165, 2.30, 2.93)        # radius, degrees, its own radius, from, to


def smooth(outline):
    """[(points, normals)]: the outline's runs between corners, in as few points as stay CLOSE."""
    p = np.array(outline, float)
    d = np.diff(p, axis=0)
    long = np.linalg.norm(d, axis=1)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / long[:, None]
    bend = np.degrees(np.arccos(np.clip((n[1:] * n[:-1]).sum(1), -1, 1)))
    cuts = [0, *(np.flatnonzero(bend > CORNER) + 1), len(p) - 1]
    runs = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        # An arc's ends are turned half a step past its first and last chords; a line's are not.
        at = [n[a]] + [n[k - 1] / long[k - 1] + n[k] / long[k] for k in range(a + 1, b)] + [n[b - 1]]

        def keep(i, j):
            if j - i < 2:
                return []
            chord = p[j] - p[i]
            off = np.abs(np.cross(np.append(chord, 0), np.c_[p[i + 1:j] - p[i], np.zeros(j - i - 1)])[:, 2]) / np.linalg.norm(chord)
            k = i + 1 + int(off.argmax())
            return [] if off.max() < CLOSE else keep(i, k) + [k] + keep(k, j)
        kept = [a, *keep(a, b), b]
        nn = np.array([at[k - a] for k in kept])
        runs.append((p[kept], nn / np.linalg.norm(nn, axis=1, keepdims=True)))
    return runs


def place(r, turn, out):
    return np.stack(np.broadcast_arrays(r * np.cos(turn), r * np.sin(turn), out), -1)


def turned(outline, n, last=None):
    """The outline turned round the axle in n steps: (triangles, normals). With last, its final ring has that many."""
    tris, nrms = [], []
    runs = smooth(outline)
    for k, (p, m) in enumerate(runs):
        for i in range(len(p) - 1):
            end = last if last and k == len(runs) - 1 and i == len(p) - 2 else n
            rings = []
            for j, steps in ((i, n), (i + 1, end)):
                a = np.arange(steps) * 2 * math.pi / steps
                rings.append((a, place(p[j, 0], a, p[j, 1]), place(m[j, 0], a, m[j, 1])))
            t, q = bias_tire.between(*rings)
            tris.append(t)
            nrms.append(q)
    return np.concatenate(tris), np.concatenate(nrms)


def vented(n):
    """The steel's back with its round vents, and their edges."""
    p = np.array(VENTED)[::-1]
    (q, m), = smooth(VENTED)
    q, m = q[::-1], m[::-1]
    ring = np.arange(n) * 2 * math.pi / n
    hole = np.arange(12) * 2 * math.pi / 12
    flat = [np.stack([r * np.cos(ring), r * np.sin(ring)], 1) for r in (p[0, 0], p[-1, 0])]
    rims = []
    for k in range(VENTS):
        a = k * 2 * math.pi / VENTS
        rims.append(np.array([VENT_AT * math.cos(a), VENT_AT * math.sin(a)]) + VENT_R * np.stack([np.cos(hole), np.sin(hole)], 1))
    # Between the vents, a point to follow the dish.
    a = (np.arange(VENTS) + 0.5) * 2 * math.pi / VENTS
    flat += rims + [5.6 * np.stack([np.cos(a), np.sin(a)], 1)]
    flat = np.concatenate(flat)
    tri = Delaunay(flat).simplices
    mid = flat[tri].mean(1)
    inner = (tri < n).all(1)
    gone = np.zeros(len(tri), bool)
    for k in range(VENTS):
        on = (tri >= 2 * n + 12 * k) & (tri < 2 * n + 12 * (k + 1))
        gone |= on.all(1)
    tri = tri[~inner & ~gone]

    def lift(xy, back=0.0):
        r, a = np.hypot(*xy.T), np.arctan2(xy[:, 1], xy[:, 0])
        return place(r, a, np.interp(r, p[:, 0], p[:, 1]) + back), place(np.interp(r, q[:, 0], m[:, 0]), a, np.interp(r, q[:, 0], m[:, 1]))
    at, nn = lift(flat)
    tris, nrms = [at[tri]], [nn[tri]]
    for rim in rims:
        c = rim.mean(0)
        low, high = lift(rim)[0], lift(rim, STEEL)[0]
        face = np.c_[(c - rim) / VENT_R, np.zeros(12)]
        l2, h2, f2 = (np.roll(v, -1, 0) for v in (low, high, face))
        tris.append(np.concatenate([np.stack([low, l2, h2], 1), np.stack([low, h2, high], 1)]))
        nrms.append(np.concatenate([np.stack([face, f2, f2], 1), np.stack([face, f2, face], 1)]))
    return np.concatenate(tris), np.concatenate(nrms)


def valve():
    r, a, own, low, high = VALVE
    c = np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0])
    t, n = turned([(0.0, high), (own, high), (own, low)], 10)
    return t + c, n


def join(*pieces):
    """One mesh: the triangles turned to face as they are shaded, those with no size dropped, and like corners shared."""
    t, n = (np.concatenate(x) for x in zip(*pieces))
    face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    good = np.linalg.norm(face, axis=1) > 1e-7
    t, n, face = t[good], n[good], face[good]
    back = (face * n.sum(1)).sum(1) < 0
    t[back], n[back] = t[back][:, ::-1], n[back][:, ::-1]
    unique, index = np.unique(np.round(np.concatenate([t.reshape(-1, 3), n.reshape(-1, 3)], 1), 5) + 0.0, axis=0, return_inverse=True)
    return unique[:, :3], unique[:, 3:], index.reshape(-1).astype(np.uint32)


def mirror(outline):
    return [(r, -z) for r, z in outline[::-1]]


def wheel():
    steel = join(turned([(7.28, 2.55), *FLANGE], 96), turned(TIP, 96), turned(BEAD, 96, 48), turned(BARREL, 48), turned(mirror(BEAD), 48, 64),
                 turned(mirror(TIP), 64), turned(mirror(FLANGE), 64, 48), turned(INSIDE, 48), turned(PAN, 48), vented(48), turned(HUB, 48))
    return [("wheel", steel, BODY_PAINT), ("cap", join(turned(DISC, 96), turned(DISC_BACK, 48)), CHROME),
            ("center", join(turned(GOLD_IN, 48)), GOLD), ("valve", join(valve()), RUBBER)]


def main():
    tire = bias_tire.build(light=True)
    for stem, parts in (("wheel-starliner-15x5", wheel()), ("tire-710-15", [("tire", tire["Tire"], RUBBER), ("whitewall", tire["Whitewall"], WHITE)])):
        path = os.path.join(ROOT, "assets", "parts", stem + ".glb")
        write_glb(path, [(f"{stem}-{n}", p @ TO_GAME * 0.0254, nr @ TO_GAME, i, m) for n, (p, nr, i), m in parts])
        print(os.path.relpath(path, ROOT), {n: len(i) // 3 for n, (_, _, i), _ in parts}, sum(len(i) for _, (_, _, i), _ in parts) // 3)


if __name__ == "__main__":
    main()
