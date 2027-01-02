#!/usr/bin/env python3
"""The 15x7 wheels and the tires for the game, in few triangles:

    python3 tools/wheel_light.py reference/parts/wheels/full assets/parts [STEM...]

The first folder has the full ones, as tools/make_wheels.py and tools/make_tires.py write them;
the lighter ones go to the second under the same names, with the same bodies, origins and materials.
The SolidCraft designs are of the full ones.

Each body's outline is measured off the full mesh and turned again in fewer steps, no more than
CLOSE off, with the full one's smooth shading and sharp edges. The spoke windows, vents and lug
holes are cut from the designs' own parameters. Left out is the front of the steel behind
a hubcap or cover, which never shows. The tire is whole, as the premium wheel is smaller than
its opening. The Syrena's cover is not a plain turned shape, so it stays as it is.
"""
import math
import os
import re
import sys

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bias_tire  # noqa: E402
import make_wheels as mw  # noqa: E402
import starliner_wheel_light as sl  # noqa: E402
from c56_light import accessor, read_glb  # noqa: E402

CLOSE = 0.010                   # inches the outline may move, and
MIRROR = 0.003                  # on chrome, whose reflections show every bend, and
LOOSE = 0.030                   # where the tire or the wheel hides it
SHADE = 5.0                     # degrees the shading may turn
SHARP = 8.0                     # degrees between two normals that make an edge
STEEL = 0.2                     # the steel wheels' center, its thickness
SLICE = {"mag": 1.3, "steel": 17.3, "c1": 17.3, "moon": 17.3, "syrena": 17.3, "tire": 17.3}   # degrees, clear of every cut


def steps(r, z, design, body):
    """How many sides a ring has: most where the eye sees its edge."""
    if design == "tire":
        return 72 if abs(r - 12.505) > 0.02 else 36         # a groove's floor
    if (design, body) == ("moon", "cap"):                   # its brush marks follow the sides
        return 96 if r > 2.0 else 48 if r > 0.5 else 24
    if r > 7.45 and z > 0.0 and not (body == "wheel" and z < 3.7 and design != "syrena"):
        return 72
    return 48 if r > 2.0 or (body == "cap" and r > 0.5) else 30 if r > 1.0 else 20


def outline(pos, nrm, tri, angle):
    """Where the half plane at that angle round the axle cuts the mesh: runs of (points, normals),
    (radius, out) each, from one sharp edge to the next."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    along = lambda v: np.c_[v[:, 0] * c + v[:, 1] * s, v[:, 2]]
    flat, lean, w = along(pos), along(nrm), pos[:, 1] * c - pos[:, 0] * s
    side = w[tri] < 0
    at, near, shade = {}, {}, {}
    for t in tri[side.any(1) & ~side.all(1)]:
        ends = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            i, k = t[a], t[b]
            if (w[i] < 0) != (w[k] < 0):
                f = w[i] / (w[i] - w[k])
                p, n = flat[i] + f * (flat[k] - flat[i]), lean[i] + f * (lean[k] - lean[i])
                ends.append((p, n))
        if len(ends) < 2 or max(ends[0][0][0], ends[1][0][0]) < 1e-6:
            continue
        ends.sort(key=lambda e: e[0][0])
        (p, n), (q, m) = ends
        if p[0] < 0:                                # a flat across the axle: as far as the axle
            f = p[0] / (p[0] - q[0])
            ends[0] = p + f * (q - p), n + f * (m - n)
        ends = [((round(p[0], 3) + 0.0, round(p[1], 3)), p, n / np.linalg.norm(n)) for p, n in ends]
        if ends[0][0] != ends[1][0]:
            (a, p, na), (b, q, nb) = ends
            at.setdefault(a, p)
            at.setdefault(b, q)
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
            shade[a, b], shade[b, a] = (na, nb), (nb, na)
    # An outline that reaches the axle is open there.
    start = next((k for k in near if len(near[k]) == 1), None)
    closed = start is None
    chain = [start or min(near)]
    while True:
        more = [k for k in near[chain[-1]] if k not in chain[-2:] and not (closed and k == chain[0] and len(chain) < 3)]
        if not more or more[0] == chain[0]:
            break
        chain.append(more[0])
        if len(chain) > len(near):
            raise SystemExit("outline broken")
    if len(chain) < len(near):
        raise SystemExit(f"outline broken: {len(chain)} of {len(near)} points")
    sharp = lambda a, b: a @ b < math.cos(math.radians(SHARP))
    if closed:                                      # start and end on an edge
        loop = chain[-1:] + chain + chain[:1]
        k = next(k for k in range(len(chain)) if sharp(shade[loop[k], loop[k + 1]][1], shade[loop[k + 1], loop[k + 2]][0]))
        chain = chain[k:] + chain[:k + 1]
    runs = []
    for a, b in zip(chain, chain[1:]):
        na, nb = shade[a, b]
        if not runs or sharp(runs[-1][1][-1], na):
            runs.append(([at[a]], [na]))
        runs[-1][0].append(at[b])
        runs[-1][1].append(nb)
    return [(np.array(p), np.array(n)) for p, n in runs]


def under_tire(p, n):
    """Whether that part of a rim has the tire on it."""
    return p[0] > 6.8 and abs(p[1]) < 3.8 and (n[0] > 0.3 or (p[0] > 7.45 and n[1] * p[1] < 0))


def thin(p, n, close):
    """The run in as few points as stay that close, and where it shows, shaded as it was."""
    def keep(i, j):
        if j - i < 2:
            return []
        chord = p[j] - p[i]
        d = p[i + 1:j] - p[i]
        off = np.abs(d[:, 0] * chord[1] - d[:, 1] * chord[0]) / max(np.linalg.norm(chord), 1e-9)
        off = off / close
        if close < LOOSE:
            along = np.clip(d @ chord / max(chord @ chord, 1e-9), 0, 1)[:, None]
            lean = n[i] + along * (n[j] - n[i])
            lean /= np.linalg.norm(lean, axis=1, keepdims=True)
            off = np.maximum(off, np.degrees(np.arccos(np.clip((lean * n[i + 1:j]).sum(1), -1, 1))) / SHADE)
        k = i + 1 + int(off.argmax())
        return [] if off.max() < 1 else keep(i, k) + [k] + keep(k, j)
    k = [0, *keep(0, len(p) - 1), len(p) - 1]
    return p[k], n[k]


def holes(design):
    """The cuts through the wheel, as polygons seen along the axle."""
    v = {}

    def value(e):
        e = re.sub(r"(\d)\s*(in|deg)\b", r"\1", str(e))
        return float(eval(e, {"__builtins__": {}, "min": min}, v))
    for name, e, _ in mw.RIM_PARAMS + mw.FACE_PARAMS[design] + mw.DERIVED:
        v[name] = value(mw.DEFAULTS.get(design, {}).get(name, e))

    def round_hole(r, turn, across, sides):
        a = math.radians(turn)
        b = np.arange(sides) * 2 * math.pi / sides
        return Polygon(np.c_[r * math.cos(a) + across / 2 * np.cos(b), r * math.sin(a) + across / 2 * np.sin(b)])
    out = [round_hole(v["bolt_circle"] / 2, v["lug_angle"] + k * 360 / v["lugs"], v["lug_hole"], 12) for k in range(int(v["lugs"]))]
    if design not in mw.WIN_OUT:
        return out + [round_hole(v["vent_circle"] / 2, v["vent_angle"] + k * 360 / v["vents"], v["vent_dia"], 16) for k in range(int(v["vents"]))]
    r0, r1 = v["win_in"], value(mw.WIN_OUT[design])
    turn = 2 * math.pi / v["spokes"]

    def edge(r, w):
        return math.asin(w / 2 / r)
    a0, a1 = edge(r0, v["spoke_w_in"]), edge(r1, v["spoke_w_out"])
    sector = Polygon([(r * math.cos(a), r * math.sin(a)) for r, a in
                      [(r1, x) for x in np.linspace(a1, turn - a1, 200)] + [(r0, x) for x in np.linspace(turn - a0, a0, 200)]])
    half = Point(0, 0).buffer((r0 + r1) / 2, 256)
    window = [sector.buffer(-r, 64).buffer(r, 64) for r in (v["win_r_in"], v["win_r_out"])]
    window = window[0].intersection(half).union(window[1].difference(half)).simplify(CLOSE)
    return out + [shapely.affinity.rotate(window, math.degrees(k * turn), origin=(0, 0)) for k in range(int(v["spokes"]))]


def circle(r, n):
    a = np.arange(n) * 2 * math.pi / n
    return np.c_[r * np.cos(a), r * np.sin(a)]


class Faces:
    """Triangles and normals from rings of an outline, with holes through its faces."""

    def __init__(self, cuts):
        self.cuts = cuts
        self.reach = [(shapely.distance(Point(0, 0), c), shapely.hausdorff_distance(Point(0, 0), c)) for c in cuts]
        self.tris, self.nrms = [], []
        self.rims = [{} for _ in cuts]      # where each hole's edge meets the faces: {(x, y): [out, ...]}

    def add(self, p, m, n):
        lo, hi = sorted((p[0, 0], p[1, 0]))
        cut = [k for k, (a, b) in enumerate(self.reach) if a < hi and b > lo] if hi - lo > 0.05 else []
        if not cut:
            rings = []
            for j in (0, 1):
                a = np.arange(n[j]) * 2 * math.pi / n[j]
                rings.append((a, sl.place(p[j, 0], a, p[j, 1]), sl.place(m[j, 0], a, m[j, 1])))
            t, q = bias_tire.between(*rings)
        else:
            i, o = np.argsort(p[:, 0])
            band = Polygon(circle(p[o, 0], n[o]), [circle(p[i, 0], n[i])])
            left = band.difference(shapely.union_all([self.cuts[k] for k in cut]))
            flat = np.array([g.exterior.coords[:3] for g in shapely.constrained_delaunay_triangles(left).geoms])[:, :, :2]
            r, a = np.hypot(flat[..., 0], flat[..., 1]), np.arctan2(flat[..., 1], flat[..., 0])
            f = np.clip((r - p[i, 0]) / (p[o, 0] - p[i, 0]), 0, 1)
            # A corner a hole makes on a ring's side is on the ring, for the next band to meet it.
            for ring, full in ((band.interiors[0], 0), (band.exterior, 1)):
                f[shapely.distance(shapely.points(flat), ring) < 1e-7] = full
            z = p[i, 1] + f * (p[o, 1] - p[i, 1])
            t = np.dstack([flat, z])
            q = sl.place(m[i, 0] + f * (m[o, 0] - m[i, 0]), a, m[i, 1] + f * (m[o, 1] - m[i, 1]))
            for k in cut:
                edge = shapely.distance(shapely.points(flat.reshape(-1, 2)), self.cuts[k].exterior) < 1e-7
                for x, y, h in np.c_[flat.reshape(-1, 2), z.ravel()][edge]:
                    self.rims[k].setdefault(m[:, 1].sum() > 0, {})[(round(x, 6), round(y, 6))] = h
        self.tris.append(t)
        self.nrms.append(q)

    def walls(self):
        """The sides of the holes, from the front face's edge to the back's."""
        for cut, rim in zip(self.cuts, self.rims):
            if not rim:
                continue
            if len(rim) < 2:                    # the front is left out: as deep as the steel is thick
                rim[True] = {at: z + STEEL for at, z in rim[False].items()}
            line = cut.exterior
            c = np.array(line.coords)[:-1]
            d = np.roll(c, -1, 0) - c
            out = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None] * (1 if line.is_ccw else -1)    # into the hole
            length = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]
            # A corner's normal is its two sides' between them, unless it is sharp.
            soft = (out * np.roll(out, 1, 0)).sum(1) > math.cos(math.radians(50))
            mean = out + np.roll(out, 1, 0)
            mean /= np.linalg.norm(mean, axis=1, keepdims=True)
            rows = []
            for side in (True, False):
                xy = np.array(list(rim[side]))
                s = shapely.line_locate_point(line, shapely.points(xy))
                o = np.argsort(s)
                rows.append((s[o], np.c_[xy, list(rim[side].values())][o]))

            def normal(s, k):
                e, f = (s - length[k]) / (length[k + 1] - length[k]), (k + 1) % len(c)
                a = mean[k] if soft[k] else out[k]
                b = mean[f] if soft[f] else out[k]
                return np.r_[a + min(max(e, 0), 1) * (b - a), 0]
            for k in range(len(c)):
                runs = []
                for s, q in rows:
                    on = (s > length[k] + 1e-6) & (s < length[k + 1] - 1e-6)
                    ends = [q[np.abs(np.mod(s - length[j] + length[-1] / 2, length[-1]) - length[-1] / 2).argmin()] for j in (k, k + 1)]
                    runs.append(([length[k], *s[on], length[k + 1]], [ends[0], *q[on], ends[1]]))
                (sa, a), (sb, b) = runs
                i = j = 0
                while i < len(a) - 1 or j < len(b) - 1:
                    if j == len(b) - 1 or (i < len(a) - 1 and sa[i + 1] <= sb[j + 1]):
                        t, s = (a[i], a[i + 1], b[j]), (sa[i], sa[i + 1], sb[j])
                        i += 1
                    else:
                        t, s = (a[i], b[j + 1], b[j]), (sa[i], sb[j + 1], sb[j])
                        j += 1
                    self.tris.append(np.array([t]))
                    self.nrms.append(np.array([[normal(x, k) for x in s]]))


def lighter(pos, nrm, tri, design, body):
    """One body: (positions, normals, indices), in inches, out along z."""
    faces = Faces(holes(design) if body == "wheel" else [])
    runs = outline(pos, nrm, tri, SLICE[design])
    widest = max(p[:, 0].max() for p, _ in runs)
    for p, n in runs:
        mid, lean = p[len(p) // 2], n[len(p) // 2]
        back = body == "cap" and lean[1] < 0
        p, n = thin(p, n, LOOSE if back or (body == "wheel" and under_tire(mid, lean)) else 1.5 * CLOSE if body == "tire" else MIRROR if body == "cap" else CLOSE)
        for i in range(len(p) - 1):
            a, b = p[i:i + 2], n[i:i + 2]
            r, front = a[:, 0], b[:, 1].sum() > 0.2
            if body == "wheel" and front and a[:, 1].mean() > -0.5 and r.max() < {"steel": 3.7, "c1": 7.3, "moon": 7.2}.get(design, 0):
                continue
            faces.add(a, b, [24 if back and q[0] < widest - 0.1 else steps(*q, design, body) for q in a])
    faces.walls()
    return sl.join((np.concatenate(faces.tris), np.concatenate(faces.nrms)))


STEMS = {"wheel-steel-15x7": "steel", "wheel-c1-15x7": "c1", "wheel-mag-15x7": "mag", "wheel-moon-15x7": "moon",
         "wheel-syrena-15x4": "syrena", "tire-225-60r15": "tire", "tire-145-93r15": "tire"}


def main():
    full, game, *only = sys.argv[1:]
    for stem in only or STEMS:
        design = STEMS[stem]
        gltf, blob = read_glb(os.path.join(full, stem + ".glb"))
        parts, was = [], 0
        for node in gltf["nodes"]:
            prim = gltf["meshes"][node["mesh"]]["primitives"][0]
            p, n, i = (accessor(gltf, blob, k) for k in (prim["attributes"]["POSITION"], prim["attributes"]["NORMAL"], prim["indices"]))
            p, n, i = p.astype(float), n.astype(float), i.reshape(-1)
            was += len(i) // 3
            body = node["name"][len(stem) + 1:] or "tire"
            if body in ("wheel", "cap", "tire"):
                p, n, i = lighter(p @ mw.TO_GAME.T / 0.0254, n @ mw.TO_GAME.T, i.reshape(-1, 3).astype(int), design, body)
                p, n = p @ mw.TO_GAME * 0.0254, n @ mw.TO_GAME
            parts.append((node["name"], p, n, i, gltf["materials"][prim["material"]]))
        os.makedirs(game, exist_ok=True)
        mw.write_glb(os.path.join(game, stem + ".glb"), parts)
        print(f"{stem}: {sum(len(i) for *_, i, _ in parts) // 3} triangles, were {was}", {n[len(stem) + 1:] or "tire": len(i) // 3 for n, _, _, i, _ in parts})


if __name__ == "__main__":
    main()
