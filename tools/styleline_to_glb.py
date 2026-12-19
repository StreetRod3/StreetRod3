#!/usr/bin/env python3
"""Convert the Street Rod 3 team's 1950 Chevrolet Styleline into a car body GLB.

    python3 -I tools/styleline_to_glb.py reference/cars/50-Chevy/1950chevystyleline.blend \
        assets/cars/chevy-styleline-1950.glb

Source: reference/cars/50-Chevy/1950chevystyleline.blend, made by the original Street Rod 3
team (see reference/cars/50-Chevy/notes.md). It is a low-poly body in seven objects
(Body, Brightwork, Hood, Radiator, Gas Tank, Front Bumper, Rear Bumper), flat shaded,
colored by material settings alone (mat0 to mat15; the images they once pointed at are
not in the file), with no wheels and no glass but the rear window's and the rear quarter
windows' (mat12, made clear here). In its own frame the nose points along -Y,
Z is up and the driver's side is +X. Blender opens the file (this script runs itself under
`blender -b` for that, so Blender must be on the PATH) and hands back every triangle with
its object and material; the rest is plain Python.

The GLB is laid out like the other cars' (tools/c10_to_glb.py):

  * Y up, nose along +Z, driver's side +X;
  * centered on X and Z, lowest point of the body at Y = 0;
  * real size in meters, scaled evenly so the length over the bumpers is LENGTH_M;
  * a palette texture, CELL px per color: the body paint (mat10 outside, mat11 the inner
    panels) is white with alpha 1, which car_paint_mask.gdshader multiplies by the car's
    paint, and over the belt line (BELT; the roof and the windshield pillars) it is the
    accent, yellow with alpha 1, which takes the car file's accent paint; everything else
    alpha 0, with its color from the material (linear in the file, sRGB here) or, in the
    cabin, from the photos (LOOKS);
  * shaded smooth over folds gentler than SMOOTH_ANGLE, crisp over sharper ones;
  * the front door seam widened where it turns down (SEAM_BAND);
  * a light grey headliner under the roof, clear glass, the model's slits closed
    (SLITS), and the dash and the cabin's side panels held inside the body's skin;
  * an ORM palette in the same layout (R = AO, G = roughness, B = metallic);
  * `bumper_front` and `bumper_rear` nodes so the game can strip them;
  * the model's dash (a flat wall) built out into the real car's (tools/styleline_dash.py),
    with a working speedometer and gas gauge, a steering wheel (`driving_wheel`) and its
    column; the dash's painted parts (its lower part the body color, its top the accent)
    are in `styleline_dash_paint`, and the rest under nodes whose names start with
    `dash_`, which the game never paints.

A few numbers for the .car file are printed at the end.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np

LENGTH_M = 197.5 * 0.0254
CELL = 16
BUMPERS = {'Front Bumper': 'bumper_front', 'Rear Bumper': 'bumper_rear'}
PAINT = {'mat10', 'mat11'}
## The accent's stand-in material name, for the body's paint over the belt line.
ACCENT = 'accent'
PLAIN = (255, round(0.82 * 255), round(0.05 * 255))
CHROME = ((236, 236, 240), (255, 18, 255))
## (color, (AO, roughness, metallic)) by material; the rest take their own color.
LOOKS = {
    'mat0': CHROME,
    'mat13': CHROME,
    # The underside and frame, and the gas tank.
    'mat1': ((30, 30, 30), (255, 210, 20)),
    'mat2': ((34, 34, 34), (255, 200, 20)),
    # Lamps: the parking lamps amber, the tail lamps red, their bezels chrome.
    'mat3': ((236, 150, 40), (255, 50, 10)),
    'mat5': ((190, 14, 22), (255, 50, 10)),
    'mat4': CHROME, 'mat6': CHROME, 'mat7': CHROME, 'mat8': CHROME, 'mat9': CHROME,
    # The cabin, as in the reference photos (the model's own is pink): grey-blue tweed
    # seats and door panels, dark grey carpet, the kick panels and firewall under the dash
    # dark grey, the seats' piping light grey.
    'cloth': ((88, 92, 102), (255, 242, 0)),
    'carpet': ((52, 53, 56), (255, 255, 0)),
    'kick': ((74, 76, 80), (255, 216, 0)),
    'piping': ((150, 152, 154), (255, 150, 0)),
    'headliner': ((196, 194, 184), (255, 245, 0)),
}
## The cabin's materials in the model: its pink (seats, door panels, floor, firewall) and
## the seats' white piping. The paint's inner panels include the transmission tunnel,
## which shows through the floor from inside: inside CABIN_TUNNEL it is carpet.
CABIN_MAT = 'mat14'
PIPING_MAT = 'mat15'
CABIN_TUNNEL = ((-0.48, 0.48), (0.09, 0.45), (-1.0, 1.16))
## The floor (facing up, under FLOOR_Y) is carpet; forward of KICK_Z the cabin is the kick
## panels and firewall. The cabin's side panels' tops stand a little outside the body
## along the rear quarters: they are held inside its skin as the dash is.
FLOOR_Y = 0.24
KICK_Z = 0.9
## The model leaves slits the cabin shows through: between each windshield pillar's paint
## and its chrome at the top, and between each quarter panel and its rear fender (and the
## fender's chrome) from the door back. SLITS: each slit's two open edges (the game's
## frame, from the model, which is not quite symmetrical); the first is the panel whose
## shading the strip that closes it takes.
SLITS = (
    (((0.5837, 1.3159, 0.642), (0.5971, 1.303, 0.6328), (0.6398, 1.2832, 0.5796), (0.6491, 1.2487, 0.5643)),
     ((0.5892, 1.3164, 0.6436), (0.6043, 1.3013, 0.6315), (0.6446, 1.282, 0.5832), (0.6548, 1.2487, 0.5643))),
    (((-0.591, 1.3159, 0.642), (-0.6044, 1.303, 0.6328), (-0.6471, 1.2832, 0.5796), (-0.6564, 1.2487, 0.5641)),
     ((-0.5908, 1.3164, 0.6436), (-0.6059, 1.3013, 0.6315), (-0.6462, 1.282, 0.5809), (-0.6553, 1.2522, 0.5661),
      (-0.6564, 1.2487, 0.5643))),
    (((0.7839, 0.7507, -0.1983), (0.8033, 0.7252, -0.7487), (0.7983, 0.7446, -0.9965), (0.7979, 0.7367, -1.3006),
      (0.7982, 0.7224, -1.5114), (0.7988, 0.6883, -1.786)),
     ((0.7898, 0.7498, -0.1978), (0.8099, 0.7264, -0.7468), (0.804, 0.7445, -0.9969), (0.8038, 0.7347, -1.3007),
      (0.8039, 0.7247, -1.5118), (0.804, 0.693, -1.786))),
    (((-0.7912, 0.7507, -0.1983), (-0.8106, 0.7252, -0.7487), (-0.8056, 0.7446, -0.9965), (-0.8056, 0.7444, -1.0053),
      (-0.8052, 0.7367, -1.3006), (-0.8055, 0.7224, -1.5114), (-0.8061, 0.6883, -1.786)),
     ((-0.7914, 0.7498, -0.1978), (-0.8114, 0.7264, -0.7468), (-0.8056, 0.7445, -0.9969), (-0.8056, 0.7441, -1.0098),
      (-0.8054, 0.7347, -1.3007), (-0.8055, 0.7247, -1.5118), (-0.8056, 0.693, -1.786))),
)
## The headliner: the roof's paint over HEADLINER (heights along the car, z forward: the
## side windows' tops, and down to the belt behind the rear doors, so it covers the rear
## pillars too; the center and windshield pillars stay painted), copied HEADLINER_IN (m)
## in under it and facing the cabin, so the paint is never seen from inside.
# The front door's seam pinches to nothing where its diagonal under the window turns down
# into its upright: a dark band laid over the turn on both sides, SEAM_PROUD m off the
# paint, its center line (z, y) with its width there, its ends cut level as the model's
# seam is, so it meets the seam's own width above and below.
SEAM_BAND = ((0.969, 0.8249, 0.0055), (1.068, 0.775, 0.008), (1.0915, 0.6914, 0.0106))
SEAM_MAT = 'mat2'
SEAM_PROUD = 0.0015
HEADLINER = ((-1.2, -0.75, -0.65, -0.3, 0.55, 0.7), (0.85, 0.85, 1.29, 1.335, 1.335, 1.36))
HEADLINER_IN = 0.012
## The rear window and the rear quarter windows: clear glass, as on the other cars.
GLASS_MAT = 'mat12'
GLASS_MATERIAL = {
    'name': 'glass',
    'pbrMetallicRoughness': {'baseColorFactor': [0.62, 0.72, 0.70, 0.22],
                             'metallicFactor': 0.0, 'roughnessFactor': 0.04},
    'alphaMode': 'BLEND',
    'doubleSided': True,
}
## The model's dash wall's material, and how far forward of the cabin it stands (m).
WALL_MAT = 'mat14'
## The belt line, where the body's paint (below) meets the accent (the roof, above): its
## height along the car (GLB meters, z forward), along the doors' tops (the belt molding)
## and on forward, so the windshield pillars are the accent right down to it, and over
## the trunk lid. The cowl and the fenders' tops in front of the windshield (paint with
## its middle forward of COWL_Z) stand over the belt but are the body's.
BELT = ((-3.0, -1.25, -1.0, -0.4, 0.2, 0.6, 3.0),
        (0.911, 0.911, 0.876, 0.874, 0.908, 0.932, 0.932))
COWL_Z = 0.88
WALL_Z = 0.8
## The dash keeps SKIN_GAP (m) inside the body's skin: its ends and the back of its shelf
## would show through the cowl and the windshield pillars' feet.
SKIN_GAP = 0.004
# The model is flat shaded. Its corners are shaded smooth instead: each takes the normals
# of the faces meeting at its point (within WELD m, the same material, the paint's two
# materials as one) that turn from its own face by less than SMOOTH_ANGLE degrees, so
# the panels round off and the folds sharper than that stay crisp.
SMOOTH_ANGLE = 60.0
WELD = 0.0005


def srgb(c):
    c = max(0.0, min(1.0, c))
    return round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


def dump(blend, out):
    """Under Blender: every mesh object's triangles in the file's world frame, with corner
    normals and material names, into an .npz; material settings into out.json."""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
    pos, nrm, mat, obj = [], [], [], []
    mats = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data
        me.calc_loop_triangles()
        m = np.array(o.matrix_world)
        lin = m[:3, :3]
        co = np.array([v.co[:] for v in me.vertices])
        cn = np.array([c.vector[:] for c in me.corner_normals])
        for t in me.loop_triangles:
            pos.append(co[list(t.vertices)] @ lin.T + m[:3, 3])
            nn = cn[list(t.loops)] @ np.linalg.inv(lin)
            nrm.append(nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12))
            name = o.material_slots[t.material_index].material.name
            mat.append(name)
            obj.append(o.name)
            if name not in mats:
                mt = o.material_slots[t.material_index].material
                mats[name] = {'color': list(mt.diffuse_color[:3]), 'roughness': mt.roughness, 'metallic': mt.metallic}
    np.savez(out, pos=np.array(pos), nrm=np.array(nrm), mat=np.array(mat), obj=np.array(obj))
    with open(out + '.json', 'w') as f:
        json.dump(mats, f)


def load(blend):
    with tempfile.TemporaryDirectory() as tmp:
        npz = os.path.join(tmp, 'mesh.npz')
        subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python',
                        os.path.abspath(__file__), '--', 'dump', os.path.abspath(blend), npz],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        data = dict(np.load(npz))
        return data, json.load(open(npz + '.json'))


def look(name, info):
    if name in LOOKS:
        return LOOKS[name]
    m = info[name]
    return (tuple(srgb(c) for c in m['color']),
            (255, round(255 * m.get('roughness', 0.8)), round(255 * m.get('metallic', 0.0))))


def smooth(tris, nrm, kind, angle):
    """Corner normals for triangles tris (n, 3, 3) of kinds kind (n): at each corner, the
    normals of the faces of the same kind meeting there that turn from this corner's face
    by less than angle degrees, each weighted by its angle at that corner. Faces face the
    way their normals nrm say."""
    face = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    face *= np.sign(np.einsum('ij,ij->i', face, nrm.sum(1)) + 1e-30)[:, None]
    size = np.linalg.norm(face, axis=1)
    ok = size > 1e-12
    face[ok] /= size[ok, None]
    face[~ok] = nrm.mean(1)[~ok]
    e1 = np.roll(tris, -1, 1) - tris
    e2 = np.roll(tris, 1, 1) - tris
    cos = np.einsum('ijk,ijk->ij', e1, e2) / np.maximum(
        np.linalg.norm(e1, axis=2) * np.linalg.norm(e2, axis=2), 1e-12)
    weight = np.arccos(np.clip(cos, -1, 1)).ravel()
    _, kid = np.unique(kind, return_inverse=True)
    key = np.concatenate([np.repeat(kid.ravel(), 3)[:, None],
                          np.round(tris.reshape(-1, 3) / WELD).astype(np.int64)], 1)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.ravel()
    fid = np.repeat(np.arange(len(tris)), 3)
    limit = math.cos(math.radians(angle))
    out = np.repeat(face, 3, 0)
    order = np.argsort(vid, kind='stable')
    starts = np.flatnonzero(np.diff(np.concatenate([[-1], vid[order]])))
    for group in np.split(order, starts[1:]):
        if len(group) < 2:
            continue
        f = face[fid[group]]
        near = (f @ f.T) >= limit
        n = (near * weight[group][None, :]) @ f
        out[group] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return out.reshape(-1, 3, 3)


def orient(tris, nrm):
    """Triangles wound so each faces the way its corners' normals point."""
    tris, nrm = np.array(tris, float), np.array(nrm, float)
    face = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    flip = np.einsum('ij,ij->i', face, nrm.sum(1)) < 0
    tris[flip] = tris[flip][:, ::-1]
    nrm[flip] = nrm[flip][:, ::-1]
    return tris, nrm


def ray_hits(origins, d, tris):
    """For each origin, the distance along d to the nearest triangle of tris ahead of it
    (inf where none)."""
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    p = np.cross(d, e2)
    det = np.einsum("kj,kj->k", e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    best = np.full(len(origins), np.inf)
    for i in range(0, len(origins), 256):
        s = origins[i:i + 256, None, :] - v0[None]
        u = np.einsum('mkj,kj->mk', s, p) * inv
        q = np.cross(s, e1[None])
        v = (q @ d) * inv
        t = np.einsum('kj,mkj->mk', e2, q) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
        best[i:i + 256] = np.where(hit, t, np.inf).min(1)
    return best


def keep_inside(tris, skin, up=True):
    """tris (n, 3, 3) with any corner outside the body's skin brought back in: out to the
    sides by rays across the car from inboard, and (up) up by rays from under the dash."""
    v = tris.reshape(-1, 3).copy()
    side = np.abs(v[:, 0]) > 0.45
    if side.any():
        sx = np.sign(v[side, 0])
        o = np.stack([sx * 0.30, v[side, 1], v[side, 2]], 1)
        lim = np.full(len(o), np.inf)
        for sgn in (-1.0, 1.0):
            m = sx == sgn
            if m.any():
                lim[m] = 0.30 + ray_hits(o[m], np.array([sgn, 0.0, 0.0]), skin) - SKIN_GAP
        v[side, 0] = sx * np.minimum(np.abs(v[side, 0]), lim)
    top = (v[:, 1] > 0.85) & up
    if top.any():
        o = np.stack([v[top, 0], np.full(top.sum(), 0.80), v[top, 2]], 1)
        lim = 0.80 + ray_hits(o, np.array([0.0, 1.0, 0.0]), skin) - SKIN_GAP
        v[top, 1] = np.minimum(v[top, 1], lim)
    return v.reshape(tris.shape)


def zip_strip(a, b):
    """Triangles closing the strip between two chains of points running the same way."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    def along(c):
        d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        return d / d[-1]
    ta, tb = along(a), along(b)
    i = j = 0
    tris = []
    while i < len(a) - 1 or j < len(b) - 1:
        if j == len(b) - 1 or (i < len(a) - 1 and ta[i + 1] <= tb[j + 1]):
            tris.append([a[i], a[i + 1], b[j]])
            i += 1
        else:
            tris.append([a[i], b[j + 1], b[j]])
            j += 1
    return np.array(tris)


def band_edges(line, step=0.012):
    """The two edges (z, y) of a band along line, rows (z, y, width): mitred at the turns,
    the ends cut level, points every step or so."""
    line = np.asarray(line, float)
    pts, wid = [], []
    for (p, w0), (q, w1) in zip(zip(line[:-1, :2], line[:-1, 2]), zip(line[1:, :2], line[1:, 2])):
        k = max(1, math.ceil(np.linalg.norm(q - p) / step))
        for f in np.arange(k) / k:
            pts.append(p + (q - p) * f)
            wid.append(w0 + (w1 - w0) * f)
    pts.append(line[-1, :2])
    wid.append(line[-1, 2])
    pts, wid = np.array(pts), np.array(wid)
    seg = np.diff(pts, axis=0)
    seg /= np.linalg.norm(seg, axis=1, keepdims=True)
    side = np.stack([seg[:, 1], -seg[:, 0]], 1)
    off = np.zeros_like(pts)
    for i in range(len(pts)):
        if i in (0, len(pts) - 1):
            t = seg[0 if i == 0 else -1]
            off[i] = (np.sign(t[1]) or 1.0) * np.array([1.0, 0.0]) * (wid[i] / 2) / abs(t[1])
            off[i] *= np.sign(off[i] @ side[0 if i == 0 else -1])
        else:
            n = side[i - 1] + side[i]
            n /= np.linalg.norm(n)
            off[i] = n * (wid[i] / 2) / (n @ side[i])
    return pts + off, pts - off


def wall_function(tris):
    """wall(x, y): the z of the model's dash wall (its triangles, the game's frame) at x,
    y, by a ray from the cabin forward; x is held inside the wall's ends, and moved in
    where the wall does not reach that far at that height."""
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    xs = tris[..., 0]
    x_lo, x_hi = xs.min() + 0.01, xs.max() - 0.01

    def wall(x, y):
        # Near the doors the wall stops short at some heights: there, the wall just inboard.
        x = min(max(float(x), x_lo), x_hi)
        for _ in range(40):
            z = hit_z(x, y)
            if z is not None:
                return z
            x -= math.copysign(0.005, x)
        raise SystemExit(f'no dash wall at y {y:.3f}')

    def hit_z(x, y):
        o = np.array([x, float(y), 0.0])
        d = np.array([0.0, 0.0, 1.0])
        p = np.cross(d, e2)
        det = np.einsum('ij,ij->i', e1, p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = o - v0
        u = np.einsum('ij,ij->i', s, p) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        t = np.einsum('ij,ij->i', e2, q) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > WALL_Z)
        return float(t[hit].min()) if hit.any() else None
    return wall


def build(src, dst):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from PIL import Image
    from studebaker_to_glb import Gltf, png_bytes, share_corners
    from studebaker_dash import quaternion
    import styleline_dash as dash

    data, info = load(src)
    pos, nrm, mat, obj = data['pos'], data['nrm'], data['mat'], data['obj']
    flat = pos.reshape(-1, 3)
    lo, hi = flat.min(0), flat.max(0)
    scale = LENGTH_M / (hi[1] - lo[1])
    origin = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])

    def to_game(a):
        a = (np.asarray(a) - origin) * scale
        return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)

    def dir_to_game(a):
        a = np.asarray(a)
        return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)

    gpos, gnrm = to_game(pos), dir_to_game(nrm)
    group = np.array([BUMPERS.get(o, 'body') for o in obj])
    kind = np.array([g + ':' + ('paint' if m in PAINT else m) for g, m in zip(group, mat)])
    gnrm = smooth(gpos, gnrm, kind, SMOOTH_ANGLE)

    # The slits closed in paint, shaded as the panel beside each: each corner takes the
    # normal of the paint at the nearest point of the slit's first edge (at the paint
    # nearest that point, where it is on chrome).
    paint_v = gpos[np.isin(mat, list(PAINT))].reshape(-1, 3)
    paint_n = gnrm[np.isin(mat, list(PAINT))].reshape(-1, 3)
    for a, b in SLITS:
        a = np.array(a)
        a_n = []
        for p in a:
            d = np.linalg.norm(paint_v - p, axis=1)
            a_n.append(paint_n[d < max(0.001, d.min() + 1e-6)].mean(0))
        a_n = np.array(a_n)
        a_n /= np.linalg.norm(a_n, axis=1, keepdims=True)
        strip = zip_strip(a, b)
        near = np.linalg.norm(strip[:, :, None, :] - a[None, None], axis=3).argmin(2)
        gpos = np.concatenate([gpos, strip])
        gnrm = np.concatenate([gnrm, a_n[near]])
        mat = np.concatenate([mat, ['mat10'] * len(strip)])
        group = np.concatenate([group, ['body'] * len(strip)])

    # The front door seam's turn widened (SEAM_BAND), on the paint of each side.
    skin_at = np.isin(mat, list(PAINT) + [SEAM_MAT]) & (group == 'body')
    skin_n = gnrm[np.isin(mat, list(PAINT)) & (group == 'body')].reshape(-1, 3)
    skin_v = gpos[np.isin(mat, list(PAINT)) & (group == 'body')].reshape(-1, 3)
    skins = {sx: gpos[skin_at & (np.sign(gpos.mean(1)[:, 0]) == sx)] for sx in (1.0, -1.0)}
    for sx, skin in skins.items():
        chains = []
        for edge in band_edges(SEAM_BAND):
            o = np.stack([np.full(len(edge), sx * 1.5), edge[:, 1], edge[:, 0]], 1)
            x = sx * (1.5 - ray_hits(o, np.array([-sx, 0.0, 0.0]), skin))
            chains.append(np.stack([x, edge[:, 1], edge[:, 0]], 1))
        strip = zip_strip(*chains)
        near = np.linalg.norm(strip.reshape(-1, 3)[:, None] - skin_v[None], axis=2).argmin(1)
        n = skin_n[near].reshape(-1, 3, 3)
        gpos = np.concatenate([gpos, strip + SEAM_PROUD * n])
        gnrm = np.concatenate([gnrm, n])
        mat = np.concatenate([mat, [SEAM_MAT] * len(strip)])
        group = np.concatenate([group, ['body'] * len(strip)])

    # The body's paint over the belt line is the accent: cut it there.
    belt = lambda t: np.interp(t[:, 2], *BELT)
    painted = np.isin(mat, list(PAINT)) & (group == 'body')
    over, under = dash.clip((gpos[painted], gnrm[painted]), belt)
    cowl = over[0].mean(1)[:, 2] > COWL_Z
    under = (np.concatenate([under[0], over[0][cowl]]), np.concatenate([under[1], over[1][cowl]]))
    over = (over[0][~cowl], over[1][~cowl])
    keep = ~painted
    gpos = np.concatenate([gpos[keep], under[0], over[0]])
    gnrm = np.concatenate([gnrm[keep], under[1], over[1]])
    paint_mat = sorted(PAINT)[0]
    mat = np.concatenate([mat[keep], [paint_mat] * len(under[0]), [ACCENT] * len(over[0])])
    group = np.concatenate([group[keep], ['body'] * (len(under[0]) + len(over[0]))])

    # The headliner, under the roof: each corner moved in along the roof's normal there.
    roof = mat == ACCENT
    hl = dash.clip((gpos[roof], gnrm[roof]), lambda t: np.interp(t[:, 2], *HEADLINER))[0][0]
    corners = hl.reshape(-1, 3)
    _, at = np.unique(corners.round(4), axis=0, return_inverse=True)
    at = at.ravel()
    face = np.repeat(np.cross(hl[:, 1] - hl[:, 0], hl[:, 2] - hl[:, 0]), 3, 0)
    # The roof's outside faces whichever way its normals say: make each face's point out (up).
    face *= np.sign(face[:, 1:2] + 1e-12)
    vn = np.zeros((at.max() + 1, 3))
    np.add.at(vn, at, face)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True)
    hl = (corners - HEADLINER_IN * vn[at]).reshape(-1, 3, 3)
    gpos = np.concatenate([gpos, hl])
    gnrm = np.concatenate([gnrm, -vn[at].reshape(-1, 3, 3)])
    mat = np.concatenate([mat, ['headliner'] * len(hl)])
    group = np.concatenate([group, ['body'] * len(hl)])

    # The cabin's side panels held inside the body's paint.
    c = gpos.mean(1)
    paint_skin = gpos[(group == 'body') & np.isin(mat, list(PAINT) + [ACCENT]) & (np.abs(c[:, 0]) > 0.4)]
    gpos[mat == CABIN_MAT] = keep_inside(gpos[mat == CABIN_MAT], paint_skin, up=False)

    # Each triangle's look: its material's, but in the cabin as the photos show it.
    skin = mat.astype(object).copy()
    c = gpos.mean(1)
    up = gnrm.mean(1)[:, 1]
    (tx0, tx1), (ty0, ty1), (tz0, tz1) = CABIN_TUNNEL
    tunnel = np.isin(mat, list(PAINT)) & (group == 'body') & (c[:, 0] > tx0) & (c[:, 0] < tx1) & \
        (c[:, 1] > ty0) & (c[:, 1] < ty1) & (c[:, 2] > tz0) & (c[:, 2] < tz1)
    cabin = mat == CABIN_MAT
    floor = cabin & (up > 0.5) & (c[:, 1] < FLOOR_Y)
    skin[tunnel | floor] = 'carpet'
    skin[cabin & ~floor & (c[:, 2] > KICK_Z)] = 'kick'
    skin[cabin & ~floor & (c[:, 2] <= KICK_Z)] = 'cloth'
    skin[mat == PIPING_MAT] = 'piping'

    # The palette: each look, the paint white with alpha 1.
    names = sorted(set(skin))
    looks = []
    cell_of = {}
    for name in names:
        lk = ((((255, 255, 255), PLAIN), True) if name in PAINT else
              (((255, 255, 0), PLAIN), True) if name == ACCENT else (look(name, info), False))
        if lk not in looks:
            looks.append(lk)
        cell_of[name] = looks.index(lk)
    grid = math.ceil(math.sqrt(len(looks)))
    size = grid * CELL
    albedo = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    orm = Image.new('RGB', (size, size), PLAIN)
    cells = []
    for i, ((color, rough), is_paint) in enumerate(looks):
        cx, cy = i % grid, i // grid
        box = (cx * CELL, cy * CELL, cx * CELL + CELL, cy * CELL + CELL)
        albedo.paste(tuple(color) + ((255,) if is_paint else (0,)), box)
        orm.paste(tuple(rough), box)
        cells.append(((cx + 0.5) / grid, (cy + 0.5) / grid))

    out = Gltf()
    out.images = [png_bytes(albedo), png_bytes(orm)]
    out.textures = [0, 1]
    name = os.path.splitext(os.path.basename(dst))[0]
    out.materials = [{
        'name': name + '_palette',
        'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 1},
                                 'metallicFactor': 1.0, 'roughnessFactor': 1.0},
        'alphaMode': 'OPAQUE', 'doubleSided': True}]

    def prim(tris, nrms, uvs, material):
        tris, nrms = orient(tris, nrms)
        p, n, u, idx = share_corners(tris.reshape(-1, 3).astype(np.float32), nrms.reshape(-1, 3).astype(np.float32),
                                     np.asarray(uvs).reshape(-1, 2).astype(np.float32))
        return out.primitive(p, n, idx, material, u)

    glass_mat = len(out.materials)
    out.materials.append(GLASS_MATERIAL)

    def body_mesh(g):
        sel = (group == g) & (mat != GLASS_MAT)
        uv = np.repeat(np.array([cells[cell_of[m]] for m in skin[sel]], np.float32)[:, None, :], 3, 1)
        prims = [prim(gpos[sel], gnrm[sel], uv, 0)]
        glass = (group == g) & (mat == GLASS_MAT)
        if glass.any():
            prims.append(prim(gpos[glass], gnrm[glass], np.zeros((glass.sum(), 3, 2)), glass_mat))
        return out.mesh(g if g != 'body' else name, prims)

    roots = [out.node(name, mesh=body_mesh('body'))]
    for g in BUMPERS.values():
        roots.append(out.node(g, mesh=body_mesh(g)))

    # The dash, against the model's wall.
    wall_tris = gpos[(mat == WALL_MAT) & (gnrm.mean(1)[:, 2] < -0.5) & (gpos.mean(1)[:, 2] > WALL_Z)]
    wall = wall_function(wall_tris)
    d_albedo, d_orm, swatch_uv = dash.palette()
    base = len(out.images)
    out.images += [d_albedo, d_orm]
    out.textures += [base, base + 1]
    dash_mat = len(out.materials)
    out.materials.append({'name': 'dash_styleline_mat', 'doubleSided': True,
                          'pbrMetallicRoughness': {'baseColorTexture': {'index': base},
                                                   'metallicRoughnessTexture': {'index': base + 1},
                                                   'metallicFactor': 1.0, 'roughnessFactor': 1.0}})
    face_mats = {}
    # The emblem and plate turn with the wheel, outside the dash's nodes: their textures'
    # alpha 0 keeps the game's paint off them.
    for key, im, emissive, metallic, rough in (('face', dash.cluster_texture(), 0.55, 0.0, 0.4),
                                               ('clock_face', dash.clock_texture(), 0.45, 0.0, 0.4),
                                               ('radio_face', dash.radio_texture(), 0.45, 0.0, 0.4),
                                               ('emblem', dash.emblem_texture(), 0.0, 0.2, 0.15),
                                               ('horn_plate', dash.plate_texture(), 0.0, 0.85, 0.22)):
        out.images.append(png_bytes(im))
        out.textures.append(len(out.images) - 1)
        face_mats[key] = len(out.materials)
        name = f'dash_styleline_{key}_mat' if key not in ('emblem', 'horn_plate') else f'styleline_wheel_{key}_mat'
        out.materials.append(dash.face_material(name, len(out.textures) - 1, emissive, metallic, rough))
    needle_mat = len(out.materials)
    out.materials.append(dash.NEEDLE_MATERIAL)

    def swatch_prims(by_swatch):
        prims = []
        tris = [t for t, _ in by_swatch.values()]
        nrms = [n for _, n in by_swatch.values()]
        uvs = [np.tile(swatch_uv[k], (len(t), 3, 1)) for k, (t, _) in by_swatch.items()]
        if tris:
            prims.append(prim(np.concatenate(tris), np.concatenate(nrms), np.concatenate(uvs), dash_mat))
        return prims

    cluster = dash.cluster_parts(wall)
    shell = dash.shell(wall)
    detail, faces = dash.details(wall)
    by_swatch = {}
    for parts in (shell, detail):
        for k, (t, n) in parts.items():
            by_swatch.setdefault(k, []).append((t, n))
    # The collar: green over the strip, grey under it, cut on the line.
    over, under = dash.clip(cluster['housing'], dash.STRIP_Y)
    by_swatch.setdefault('green', []).append(over)
    by_swatch.setdefault('grey', []).append(under)
    joined = {k: (np.concatenate([t for t, _ in v]), np.concatenate([n for _, n in v])) for k, v in by_swatch.items()}
    # Held inside the body's skin (its paint and trim round the cowl), so nothing shows outside.
    c = gpos.mean(1)
    skin_tris = gpos[(group == 'body') & ~np.isin(mat, [CABIN_MAT, PIPING_MAT, GLASS_MAT, 'headliner']) &
                     (c[:, 1] > 0.5) & (c[:, 1] < 1.3) & (c[:, 2] > 0.4) & (c[:, 2] < 1.4)]
    joined = {k: (keep_inside(t, skin_tris), n) for k, (t, n) in joined.items()}
    # The painted parts go outside the dash_ nodes, which the game never paints.
    paint_prims = swatch_prims({k: v for k, v in joined.items() if k in dash.PAINTED})
    prims = swatch_prims({k: v for k, v in joined.items() if k not in dash.PAINTED})
    for key, t, n, uv in faces:
        prims.append(prim(t, n, uv, face_mats[key]))
    roots.append(out.node('dash_styleline', mesh=out.mesh('dash_styleline', prims)))
    roots.append(out.node('styleline_dash_paint', mesh=out.mesh('styleline_dash_paint', paint_prims)))

    # The cluster: the fixed parts and the speedometer's needle in the speedometer's pod,
    # the gas gauge's pointer in a pod of its own.
    fixed = cluster['fixed']
    c_prims = swatch_prims({'chrome': (np.concatenate([t for t, _ in fixed['chrome']]),
                                       np.concatenate([n for _, n in fixed['chrome']]))})
    ft, fn, fu = fixed['face'][0]
    c_prims.append(prim(ft, fn, fu, face_mats['face']))
    nt = np.concatenate([t for t, _ in fixed['needle']])
    nn = np.concatenate([n for _, n in fixed['needle']])
    c_prims.append(prim(nt, nn, np.zeros(nt.shape[:2] + (2,)), needle_mat))

    def needle_mesh(nm, parts):
        t = np.concatenate([a for a, _ in parts])
        n = np.concatenate([b for _, b in parts])
        return out.mesh(nm, [prim(t, n, np.zeros(t.shape[:2] + (2,)), needle_mat)])

    o, b = cluster['origin'], cluster['basis']
    speedo = out.node('speedo_needle', mesh=needle_mesh('speedo_needle', cluster['speedo']))
    face_node = out.node('dash_styleline_cluster', mesh=out.mesh('dash_styleline_cluster', c_prims))
    roots.append(out.node('dash_speedo_arch_%d_mph_%d_pod' % (dash.SPEEDO_SWEEP, dash.SPEEDO_MAX),
                          translation=o, rotation=quaternion(b), children=[face_node, speedo]))
    gx, gz = cluster['gas_at']
    gas_at = o + b @ np.array([gx, 0.0, gz])
    fuel = out.node('fuel_needle', mesh=needle_mesh('fuel_needle', cluster['gas']))
    roots.append(out.node('dash_fuel_arch_%d_pod' % dash.GAS_SWEEP, translation=gas_at, rotation=quaternion(b),
                          children=[fuel]))

    # The steering wheel and, not turning with it, its column and gear lever.
    hub = np.array(dash.WHEEL_AT)
    tilt = math.radians(dash.COLUMN_TILT)
    axis = np.array([0.0, -math.sin(tilt), math.cos(tilt)])
    across = np.array([1.0, 0.0, 0.0])
    wheel_basis = np.stack([across, np.cross(axis, across), axis], 1)
    w_parts, w_faces = dash.wheel_parts()
    wt = np.concatenate([t for _, t, _ in w_parts])
    wn = np.concatenate([n for _, _, n in w_parts])
    wu = np.concatenate([np.tile(swatch_uv[k], (len(t), 3, 1)) for k, t, _ in w_parts])
    w_prims = [prim(wt, wn, wu, dash_mat)] + [prim(t, n, uv, face_mats[key]) for key, t, n, uv in w_faces]
    wheel_mesh = out.mesh('driving_wheel_mesh', w_prims)
    roots.append(out.node('driving_wheel', translation=hub, rotation=quaternion(wheel_basis),
                          children=[out.node('driving_wheel_mesh', mesh=wheel_mesh)]))
    c_parts = dash.column_parts()
    ct = np.concatenate([t for _, t, _ in c_parts])
    cn = np.concatenate([n for _, _, n in c_parts])
    cu = np.concatenate([np.tile(swatch_uv[k], (len(t), 3, 1)) for k, t, _ in c_parts])
    roots.append(out.node('dash_steering_column', mesh=out.mesh('dash_steering_column', [prim(ct, cn, cu, dash_mat)]),
                          translation=hub, rotation=quaternion(wheel_basis)))
    out.write(dst, roots)

    # The numbers for the .car file.
    body = gpos[group == 'body'].reshape(-1, 3)
    allg = gpos.reshape(-1, 3)
    size_m = allg.max(0) - allg.min(0)
    print(f'{dst}: {len(gpos)} body tris, {len(looks)} colors, {os.path.getsize(dst) / 1e6:.2f} MB, '
          f'size {size_m.round(3)} m ({(size_m / 0.0254).round(1)} in), scale {scale:.5f}')
    # The wheel mounts in the car file are not found here: the front axle is the middle of
    # the front opening (z 1.43 to 2.21), and the rear, hidden behind the fender skirts,
    # is the 115-inch wheelbase behind it.
    print('steering wheel hub', hub.round(3), 'tilt', dash.COLUMN_TILT,
          'column to dash foot gap %.4f m' % dash.column_meets_dash()[1])
    print('speedometer pivot', o.round(3), 'gas pivot', gas_at.round(3), 'facing', (-b[:, 1]).round(3))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if argv and argv[0] == 'dump':
        dump(argv[1], argv[2])
    else:
        build(argv[0], argv[1])
