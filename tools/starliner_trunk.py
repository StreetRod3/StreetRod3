"""The 1953 Starliner's trunk. For tools/starliner_to_glb.py.

Everything that shows is measured from two photos of the Hyman car taken from one spot
(reference/cars/53-Studebaker/photos/hyman-trunk.png and -spare.png). Where they were taken from was
solved from the lid opening's edge and the two rings of the spare (measuring/trunk/cam.py). The lid's
inside follows the open trunk in the brochure (brochure-trunk.png), which is a sedan's.

The lid and its hinge arms are the node 'trunk', which turns about the hinges. The spare, with what
holds it down, is the node 'spare', and the mat is 'trunk_mat'.

Inches, in the car's frame: +X the driver's side, +Y up from the ground, +Z the nose.
"""
import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter

import starliner_bay as bay
import starliner_shape as shape
import starliner_under as under
from challenger_interior import blob, revolve, tube
from starliner_interior import mesh_of, tiles
from starliner_shape import cut, gradient, inside, line
from starliner_under import BASIN_X, BASIN_Y, basin, closed, skin_x, slab

MATERIALS = {
    'board': ((0.012, 0.011, 0.011), 0.0, 0.92, 1.0),
    'jack': ((0.085, 0.080, 0.074), 0.55, 0.55, 1.0),
    'whitewall': ((0.80, 0.78, 0.72), 0.0, 0.6, 1.0),
}
PIVOT = np.array([0.0, 36.0, -60.6])        # what the lid turns about
# The middle of the spare, and which way is up through it. The photo has it at (-10.45, 24.33, -85.5),
# nearly level, where it would run into the sill, the floor's side and the wheel housing as they are drawn.
# Here it rests up on the floor's side, right up to the sill and the housing and clear of them all.
SPARE = np.array([-9.5, 27.0, -84.75])
SPARE_UP = np.array([0.15, 1.0, -0.21])
MAT_UP = 0.2
TIRE = Path(__file__).resolve().parents[1] / 'assets/parts/tire-710-15.glb'
TOOTH = 0.24                                # the mat's pattern repeats
BOARD = ((28.4, -60.4), (37.5, -55.6))      # the divider behind the back seat: (y, z) at its foot and top

# ------------------------------------------------------------- the lid, as a sheet laid on the skin
AXIS = (18.0, -80.0)        # (y, z) the sheet is unrolled about
_SKIN = []


def skin(x, a):
    """The body's surface and its normal, at x and the angle a round AXIS, from ahead over the top."""
    if not _SKIN:
        gx, ga = np.linspace(0, 27.5, 56), np.radians(np.linspace(40, 176, 137))
        px, pa = (q.ravel() for q in np.meshgrid(gx, ga, indexing='ij'))
        lo, hi = np.zeros(px.shape), np.full(px.shape, 34.0)
        for _ in range(26):
            r = (lo + hi) / 2
            within = shape.field(px, AXIS[0] + r * np.sin(pa), AXIS[1] + r * np.cos(pa)) < 0
            lo, hi = np.where(within, r, lo), np.where(within, hi, r)
        p = np.c_[px, AXIS[0] + lo * np.sin(pa), AXIS[1] + lo * np.cos(pa)]
        n = gradient(np.c_[np.maximum(px, 0.06), p[:, 1:]])[0]
        _SKIN.append(RegularGridInterpolator((gx, ga), np.c_[p, n].reshape(56, 137, 6), bounds_error=False, fill_value=None))
    x, a = np.broadcast_arrays(np.asarray(x, float), np.asarray(a, float))
    f = _SKIN[0](np.stack([np.abs(x).ravel(), a.ravel()], 1))
    s = np.where(x.ravel() < 0, -1.0, 1.0)[:, None] * [[1, 0, 0]] + [[0, 1, 1]]
    n = f[:, 3:] / np.linalg.norm(f[:, 3:], axis=1, keepdims=True)
    return (f[:, :3] * s).reshape(x.shape + (3,)), (n * s).reshape(x.shape + (3,))


def ring(lid_of, out, n=260):
    """Half the lid opening's edge on the skin, `out` beyond the lid's own line, from the middle of
    the front round the driver's side to the middle of the back."""
    t = np.linspace(0, math.pi, n)
    lo, hi = np.zeros(n), np.full(n, 1.3)
    where = lambda k: skin(26.5 * np.sin(t) * k, np.radians(112 - 56 * np.cos(t) * k))[0]
    for _ in range(24):
        k = (lo + hi) / 2
        within = lid_of(where(k)) > -out
        lo, hi = np.where(within, k, lo), np.where(within, hi, k)
    p = where(lo)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    e = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(e, s, c) for c in p.T]].T


def whole(half):
    return np.concatenate([half, (half * [-1, 1, 1])[-2:0:-1]])


def channel(car, lid_of, gap):
    """The gutter round the opening: the seal in it, the bright lip, and the sill across the back."""
    p = whole(ring(lid_of, gap))
    t = np.roll(p, -2, 0) - np.roll(p, 2, 0)
    for _ in range(4):
        t = (np.roll(t, 1, 0) + t + np.roll(t, -1, 0)) / 3
    a = np.c_[t[:, 2], 0 * t[:, 0], -t[:, 0]]
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    a *= np.sign(((np.array([0, 0, -83.0]) - p) * a).sum(1))[:, None]
    back = np.clip((28.5 - p[:, 1]) / 3.5, 0, 1)
    back = back * back * (3 - 2 * back)
    ahead = np.clip((p[:, 2] + 67.0) / 1.5, 0, 1)
    # Across the back the gutter climbs, so that the seal meets the lid's frame 2 in above its edge.
    climb, corner = np.maximum(24.9 - p[:, 1], 0), 0.5 * back * np.clip(np.abs(p[:, 0]) / 20.5, 0, 1) ** 4
    row = lambda q, d: p + a * np.broadcast_to(q, len(p))[:, None] + np.c_[np.zeros(len(p)), climb - d, np.zeros(len(p))]
    wide = 0.80 + 0.45 * back + corner
    near = 0.55 * back + corner
    car.add('paint', tiles([p + a * (near * k + 0.22 * back * (1 - k))[:, None] + np.c_[np.zeros(len(p)), (climb - 0.7) * k ** 1.4 - 0.28 * (1 - k), np.zeros(len(p))] for k in np.linspace(0, 1, 6)], True))
    car.add('rubber', tiles([row(near + 0.02 + (wide - near - 0.08) * k, 0.60 - 0.20 * math.sin(math.pi * min(max((k - 0.1) / 0.8, 0), 1)) ** 0.7) for k in np.linspace(0, 1, 9)], True))
    car.add('dark', tiles([row(near, 0.5), row(near, 0.72), row(wide - 0.05, 0.72)], True))
    # The notch in the sill round the striker.
    dip = 0.42 * back * np.clip((2.35 - np.abs(p[:, 0])) / 0.6, 0, 1)
    sill = 0.25 + 0.95 * back
    rows = [row(wide - 0.06, 0.72), row(wide, 0.55), row(wide + 0.03, 0.46), row(wide + 0.08, 0.44), row(wide + 0.14, 0.50 + dip * 0.6)]
    rows += [row(wide + 0.14 + (sill - 0.14) * k, 0.52 + 0.10 * back * k + dip) for k in (0.25, 0.5, 0.75, 0.92)]
    rows += [row(wide + sill, 0.66 + 0.1 * back + dip), row(wide + sill - 0.25 * back, 1.15 + 0.1 * back - 0.25 * ahead)]
    car.add('paint', tiles(rows, True))
    # The striker, worn to bare metal on top.
    i = np.argmax(np.where(np.abs(p[:, 0]) < 0.3, back, 0))
    o = p[i] + a[i] * (wide[i] + 0.70) + [0, climb[i] - 0.95, 0]
    o[0] = 0
    loop = shape.dense(np.array([[1.15, -0.1, 0], [1.05, 0.5, 0.05], [0.85, 0.86, 0.1], [0.45, 0.95, 0.12], [-0.45, 0.95, 0.12], [-0.85, 0.86, 0.1], [-1.05, 0.5, 0.05], [-1.15, -0.1, 0]]), 40) + o
    car.add('paint', tube(loop, 0.19, 12))
    car.add('steel', tube(loop[14:26] + [0, 0.025, 0], 0.185, 12))


def lid(car, lid_of):
    """The lid's inside: a pressed frame with three openings and two pads at the hinges."""
    x = np.linspace(-25.5, 25.5, 171)
    a = np.radians(np.linspace(52, 172, 190))
    ga, gx = np.meshgrid(a, x, indexing='ij')
    p, n = skin(gx, ga)
    _, t = mesh_of(p)
    far = lid_of(p.reshape(-1, 3))
    deg = np.degrees(ga).ravel()
    mid, slope = gx.ravel(), (deg - 75) / 75          # across, and from the hinges to the lock
    # How deep the frame stands, rising from its hem, with the pads and a bead along either side.
    deep = 0.20 + 0.85 * np.clip((far - 0.55) / 0.9, 0, 1) ** 0.8
    deep *= 1 - 0.55 * np.clip((deg - 152) / 8, 0, 1)
    for s in (1, -1):
        deep += bay.raised(mid, deg, *sorted((s * 8.6, s * 18.8)), 62.0, 72.0, 1.2, 0.30, 0.5)
    deep -= bay.raised(mid, deg, -6.8, 6.8, 63.0, 71.5, 1.2, 0.22, 0.5)
    q = (p - deep.reshape(gx.shape)[..., None] * n).reshape(-1, 3)
    top, foot = 138.0 - 0.012 * mid ** 2, 77.0
    holes = []
    for lo, hi in ((-20.5, -9.0), (-6.6, 6.6), (9.0, 20.5)):
        dx, dy = np.abs(mid - (lo + hi) / 2) - (hi - lo) / 2, np.maximum(foot - deg, deg - top) / 2.4
        r = 1.3
        holes.append(-(np.hypot(np.maximum(dx + r, 0), np.maximum(dy + r, 0)) + np.minimum(np.maximum(dx, dy) + r, 0) - r))
    hole = np.max(holes, 0)
    d = np.minimum(far - 0.16, -hole - 0.35)
    keep, _ = cut(q, t, d)
    car.add('trunk:paint', keep[0][keep[1]])
    up = np.clip(hole + 0.35, 0, 0.35) / 0.35
    rim, _ = cut(q + (0.28 * up)[:, None] * n.reshape(-1, 3), t, np.minimum(hole + 0.35, -hole))
    car.add('trunk:paint', rim[0][rim[1]])
    # The latch over the striker.
    at, out = (w[0] for w in skin(np.array([0.0]), np.radians(np.array([163.0]))))
    o = at - out * 0.75
    car.add('trunk:steel', slab([(-1.3, o[2] + 0.05), (1.3, o[2] + 0.05), (1.3, o[2] + 0.75), (-1.3, o[2] + 0.75)], o[1] - 1.1, o[1] + 1.3))
    # The arms, down under the deck to the hinges and on to where the springs hook.
    for s in (1, -1):
        c = np.array([(-74.5, 0.0), (-71.0, 0.0), (-68.0, 35.5), (-65.0, 35.0), (-62.5, 35.2), (PIVOT[2], PIVOT[1])])
        for k in (0, 1):
            w, m = skin(np.array([21.0]), np.array([math.atan2(18.5, c[k, 0] - AXIS[1])]))
            c[k] = w[0, 2], w[0, 1] - 1.35
        c = shape.dense(np.c_[c, 0 * c[:, 0]], 40)[:, :2]
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        m = np.c_[-d[:, 1], d[:, 0]]
        rows = [[(s * (20.85 + e), y + f * 0.42 * w[1], z + f * 0.42 * w[0]) for e, f in ((-0.07, -1), (0.07, -1), (0.07, 1), (-0.07, 1))] for (z, y), w in zip(c, m)]
        car.add('trunk:paint', closed(rows))
    car.frames['trunk'] = (PIVOT, np.eye(3))


def hinges(car):
    """What the lid's arms turn on: a leg bolted to each wheel housing, its cross bar, and the springs."""
    for s in (1, -1):
        foot, top = np.array([19.15, 30.9, -69.1]), np.array([20.2, 35.2, -66.7])
        up = (top - foot) / np.linalg.norm(top - foot)
        face = np.array([-0.35, 0.25, -0.9])            # the channel's open side looks back and in
        face -= up * (face @ up)
        face /= np.linalg.norm(face)
        wide = np.cross(up, face)
        rows = []
        for k in np.linspace(0, 1, 12):
            o, w = foot + (top - foot) * k, 0.52 + 0.25 * k
            section = [(-w, 0.45), (-w, 0), (w, 0), (w, 0.45), (w - 0.09, 0.45), (w - 0.09, 0.09), (-w + 0.09, 0.09), (-w + 0.09, 0.45)]
            rows.append([(o + wide * a + face * b) * [s, 1, 1] for a, b in section])
        car.add('paint', closed(rows))
        bay.bolt(car, 'plated', (foot + up * 0.55 + face * 0.1) * [s, 1, 1], face * [s, 1, 1], 0.30, 0.26, 0.45)
        # The bar, grooved at its ends for the springs.
        bar = np.array([[19.55, 35.5, -66.7], [22.15, 35.5, -66.7]])
        run = np.linspace(0, 1, 46)
        size = 0.34 - 0.10 * np.exp(-((run - 0.13) / 0.05) ** 2) - 0.10 * np.exp(-((run - 0.87) / 0.05) ** 2)
        t = np.linspace(0, 2 * math.pi, 18, endpoint=False)
        car.add('paint', closed([[((bar[0, 0] + 2.6 * q) * s, bar[0, 1] + r * math.sin(w), bar[0, 2] + r * math.cos(w)) for w in t] for q, r in zip(run, size)]))
        for x in (19.88, 21.82):
            a, b = np.array([x, 35.5, -66.7]), np.array([x - 0.6, 36.4, -61.3])
            d = (b - a) / np.linalg.norm(b - a)
            e = np.cross(d, [1, 0, 0])
            e /= np.linalg.norm(e)
            f = np.cross(d, e)
            turns, long = 17, np.linalg.norm(b - a)
            q = np.linspace(0, 1, turns * 14)
            coil = a + d * (0.62 + (long - 1.2) * q)[:, None] + 0.36 * (np.cos(q * turns * 2 * math.pi)[:, None] * e + np.sin(q * turns * 2 * math.pi)[:, None] * f)
            w = np.linspace(-2.6, 2.2, 22)
            hook = a + 0.40 * (np.cos(w)[:, None] * d + np.sin(w)[:, None] * e) + 0.08 * d
            car.add('paint', tube(coil * [s, 1, 1], 0.062, 6), tube(hook * [s, 1, 1], 0.062, 6), tube(np.array([hook[-1], coil[0]]) * [s, 1, 1], 0.062, 6))


# ------------------------------------------------------------- the floor, the wheel housings and the mat
TOP = line((-88, 20.5), (-86, 21.4), (-83, 23.9), (-80, 26.6), (-77, 28.9), (-75, 30.2), (-72, 32.2), (-70, 33.5), (-67, 35.0), (-63, 35.9), (-56, 36.4))


def rough(shape_, seed, size, high):
    """Sprayed-on sound deadener, as a height."""
    r = gaussian_filter(np.random.default_rng(seed).standard_normal(shape_), size)
    return high * np.tanh(r / r.std())


def housings(car):
    """The trunk's side of the wheel housings, up from the floor and over to the body."""
    z = np.linspace(-87.6, -56.0, 226)
    foot, floor = BASIN_X(z), basin(BASIN_X(z), z)
    top = np.maximum(TOP(z), floor + 0.05)
    out = np.maximum(skin_x(z, top - 0.3, 0.45), foot + 1.0)
    # Straight up for a little, and over to the body in a quarter of an oval.
    u = np.linspace(0, 1, 140)
    first = np.minimum(1.2, 0.25 * (top - floor))
    rows = []
    for k in u:
        w = np.clip((k - 0.12) / 0.88, 0, 1) * math.pi / 2
        rows.append(np.c_[foot + (out - foot) * (1 - math.cos(w)), floor + first * min(k / 0.12, 1) + (top - floor - first) * math.sin(w), z])
    tall = top - floor
    g = np.array(rows)
    for side, seed in ((1, 3), (-1, 4)):
        d = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
        d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
        d *= np.sign((d * ([0, 40, -75] - g)).sum(2))[..., None]
        fade = np.clip(np.minimum(u / 0.04, (1 - u) / 0.04), 0, 1)[:, None] * np.clip(tall / 2.0, 0, 1)
        bump = rough(g.shape[:2], seed, 1.25, 0.020)
        car.add('paint', tiles((g + (bump * fade)[..., None] * d) * [side, 1, 1]))


def hump(car):
    """The cover over the fuel filler, out of the floor and up to the filler's door."""
    k = np.linspace(0, 1, 130)
    x = 13.3 + 18.3 * k
    half = 2.6 * np.clip(k / 0.16, 0, 1) ** 0.5 * (1 - 0.1 * k)
    tall = 0.12 + 1.5 * np.clip(k / 0.2, 0, 1) ** 0.6 + 4.9 * k ** 1.25
    mid = -90.7 + 2.1 * k
    t = np.linspace(-1, 1, 60)
    g = np.array([np.c_[x, 20.15 + tall * np.sqrt(np.clip(1 - np.abs(q) ** 2.3, 0, 1)), mid + half * q] for q in t])
    g[:, :, 1] += rough(g.shape[:2], 7, 1.25, 0.018) * np.clip(1 - np.abs(t[:, None]) ** 6, 0, 1)
    car.add('paint', tiles(g))


def hound():
    """One repeat of the mat's houndstooth, light grey and black, a little worn."""
    n, big = 8, 8
    i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
    dark = np.where((i + j) % 4 < 2, i % 8 < 4, j % 8 < 4)
    tile = np.where(dark, 22, 200).astype(np.uint8)
    tile = np.tile(np.kron(tile, np.ones((big, big), np.uint8)), (3, 3))
    im = Image.fromarray(tile).filter(ImageFilter.GaussianBlur(1.6)).crop((64, 64, 128, 128))
    f = io.BytesIO()
    Image.merge('RGB', [im, im, im.point(lambda q: int(q * 0.97))]).save(f, 'PNG')
    return f.getvalue()


def over_hump(x, z):
    """How far (x, z) is outside the filler cover's foot."""
    k = np.clip((x - 13.3) / 19.2, 0, 1)
    half = 2.6 * np.clip(k / 0.16, 0, 1) ** 0.5 * (1 - 0.1 * k)
    return np.where(x > 13.3, np.abs(z - (-90.7 + 2.1 * k)) - half, np.hypot(x - 13.3, z + 90.7))


def mat(car):
    """The houndstooth mat: a large piece from the divider back to the filler, lapping over one behind
    it, each turned up a little at the sides."""
    sheets = []
    for z0, z1, lift in ((-90.2, -60.4, 0.16), (-98.7, -89.2, 0.0)):
        gz, gx = np.meshgrid(np.linspace(z0 - 0.8, z1, 190 if lift else 66), np.linspace(-30.5, 30.5, 260), indexing='ij')
        out = BASIN_X(gz) - 0.25
        up = np.clip(np.abs(gx) - out + 0.9, 0, 3.0)
        y = basin(gx, gz) + MAT_UP + lift + 0.55 * up ** 1.6 * (gz > -84.5)
        if lift:
            # Creases where it bends up over the axle, a fold in from either side, and its curled end.
            wave = 1.1 * np.exp(-((gz + 72.6 - 0.10 * (gx - 9.5) + 0.02 * (gx - 9.5) ** 2) / 0.55) ** 2) * np.exp(-((gx - 8.0) / 5.0) ** 2)
            wave += 0.9 * np.exp(-((gz + 70.2 + 0.035 * (gx - 3) ** 2) / 0.8) ** 2) * np.exp(-((gx - 3.5) / 4.5) ** 2)
            wave += 0.6 * np.exp(-((gx - 14.6 + 0.10 * (gz + 78)) / 0.9) ** 2) * np.clip((-gz - 72) / 4, 0, 1) * np.clip((gz + 88) / 5, 0, 1)
            wave += 0.8 * np.exp(-((gz + 66.9 + 0.02 * gx ** 2) / 0.7) ** 2) * np.exp(-((gx - 2) / 7.0) ** 2)
            wave += 0.5 * np.exp(-((gz + 76.5 + 0.06 * (gx - 2) ** 2) / 1.1) ** 2) * np.exp(-((gx - 1.5) / 5.0) ** 2)
            y = y + 0.42 * wave
            flap = bay.raised(gx, gz, -17.0, 17.0, -66.0, -57, 3.0, 0.14, 0.10)
            y = y + flap + 0.14 * np.exp(-((gz - z0) / 0.5) ** 2)
            edge = gz - (z0 + 0.25 * np.sin(gx / 5.0))
        else:
            edge = gz - (-98.45 + 0.0028 * gx ** 2)
        d = np.minimum.reduce([out + 0.22 - np.abs(gx), edge, over_hump(gx, gz) - 0.1, np.hypot(gx + 0.9, (gz + 97.4)) - 2.6 if not lift else 9 + 0 * gx])
        v, t = mesh_of(np.stack([gx, y, gz], -1))
        (v, t), _ = cut(v, t, d.ravel())
        n = np.zeros(v.shape)
        face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        for k in range(3):
            np.add.at(n, t[:, k], face)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        if n[:, 1].sum() < 0:
            n, t = -n, t[:, ::-1]
        sheets.append((v[t], n[t], np.stack([v[t][..., 0], v[t][..., 2]], -1) / TOOTH))
    car.prints.append(('trunk_mat', *(np.concatenate(q) for q in zip(*sheets)), hound(), 0.72))


def floor(car):
    """The painted floor, the divider with its post, and what lies loose by the lock."""
    z = np.linspace(-99.2, -59.5, 90)
    out = np.minimum(BASIN_X(z) + 0.4, skin_x(z, BASIN_Y(z) + 0.1, 0.5))
    car.add('paint', tiles([np.c_[q * w, basin(q * w, z), z] for q, w in ((q, out) for q in np.linspace(-1, 1, 70))]))
    (y0, z0), (y1, z1) = BOARD
    plane = lambda x, k, d=0.0: np.c_[np.broadcast_to(x, np.shape(k)), y0 + (y1 - y0) * np.asarray(k), z0 + (z1 - z0) * np.asarray(k) - d]
    k = np.linspace(0, 1, 9)
    wide = np.linspace(-23.5, 23.5, 21)
    car.add('board', tiles([plane(x, k) for x in wide]))
    car.add('paint', closed([plane(np.array(q), np.full(4, h), np.array(d)) for h in k for q, d in (((-1.35, 1.35, 1.35, -1.35), (0.0, 0.0, 0.55, 0.55)),)]))
    car.add('paint', closed([plane(np.array(q), np.full(4, h), np.array(d)) for h in k for q, d in (((-0.75, 0.75, 0.75, -0.75), (0.5, 0.5, 0.72, 0.72)),)]))
    car.add('paint', tiles([plane(wide, np.full(21, h), d) for h, d in ((0.0, 0.05), (0.05, 0.2), (0.0, 0.5))]))
    # The jack's base by the striker, and the end of its handle under the spare.
    r = np.linspace(0, 1, 9)
    t = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    corner = lambda a, b, p: np.c_[a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** p, b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** p]
    rows = [np.c_[q[:, 0] - 0.9, np.full(48, 20.42 + h), q[:, 1] - 96.6] for q, h in ((corner(2.45, 1.75, 0.35), 0.0), (corner(2.45, 1.75, 0.35), 0.28), (corner(2.3, 1.6, 0.35), 0.36), (corner(2.1, 1.4, 0.4), 0.24), (corner(0.01, 0.01, 1), 0.24))]
    car.add('gloss', tiles(rows, True))
    car.add('gloss', revolve([(1.0, 0.0), (0.97, 0.45), (0.85, 0.72), (0.6, 0.85), (0.0, 0.9)], ((-1.5, 20.6, -96.5), (0, 1, 0), (1, 0, 0)), 32))
    car.add('gloss', tube(np.array([[4.9, 21.15, -76.0], [-5.0, 21.1, -78.2]]), 0.5, 18), blob((0.14, 0.5, 0.5), (4.9, 21.15, -76.0), nu=18, nv=10))


def jack(car):
    """The jack's bar along the passenger's side, clamped to the body with a wing nut."""
    a, b = np.array([-23.8, 35.7, -67.3]), np.array([-25.9, 29.6, -76.8])
    d = (b - a) / np.linalg.norm(b - a)
    b = b + d * 7.5
    face = np.array([0.80, 0.50, -0.25])
    face -= d * (face @ d)
    face /= np.linalg.norm(face)
    wide = np.cross(d, face)
    section = [(-0.56, -0.3), (-0.56, 0.14), (-0.44, 0.24), (-0.16, 0.26), (0.0, 0.21), (0.16, 0.26), (0.44, 0.24), (0.56, 0.14), (0.56, -0.3)]
    car.add('jack', closed([[a + (b - a) * k + wide * p + face * q for p, q in section] for k in (0.0, 1.0)]))
    at = a + d * 12.1
    car.add('gloss', closed([[at + d * s + wide * p + face * q for p, q in ((-0.9, -0.3), (-0.9, 0.3), (-0.6, 0.42), (0.6, 0.42), (0.9, 0.3), (0.9, -0.3))] for s in (-0.55, 0.55)]))
    car.add('plated', tube(np.array([at + face * 0.3, at + face * 1.35]), 0.19, 12))
    car.add('gloss', revolve([(0.42, 0.45), (0.40, 0.78), (0.28, 0.95), (0.0, 0.97)], (at, face, wide), 20))
    for s in (1, -1):
        w = d * 0.5 + wide * 0.87
        car.add('gloss', blob((0.62, 0.34, 0.12), at + face * 0.95 + s * w * 0.72, np.stack([w * s * 0.94 + face * 0.34, face * 0.94 - w * s * 0.34, np.cross(w * s, face)], 1), e=(0.8, 0.8), nu=18, nv=10))


def wiring(car):
    """The tail lamps' wires, in a sleeve down from the deck to a clip on the gutter."""
    sleeve = shape.dense(np.array([[22.5, 36.3, -66.0], [23.4, 35.4, -67.3], [24.0, 34.9, -69.0], [24.2, 34.75, -70.3]]), 30)
    car.add('hose', tube(sleeve, 0.24, 14))
    car.add('braid', tube(sleeve[-2:] + [[0, 0, 0], [0.05, 0, -0.2]], 0.28, 12))
    car.add('braid', tube(shape.dense(np.array([sleeve[-1], [24.2, 34.75, -71.3], [24.15, 35.0, -72.3]]), 12), 0.06, 8))
    car.add('hose', blob((0.14, 0.5, 0.3), (24.1, 35.1, -72.4), nu=14, nv=8))


def spare(car):
    """The spare: a plain steel wheel without its disc, its tire, and the cup and bolt that hold it
    down. All of it is in the node 'spare'."""
    up = SPARE_UP / np.linalg.norm(SPARE_UP)
    ahead = np.array([0.0, 0.0, 1.0]) - up * up[2]
    ahead /= np.linalg.norm(ahead)
    left = np.cross(up, ahead)
    at = lambda p: SPARE + np.asarray(p, float) @ np.stack([left, up, ahead])        # (to the driver's side, up, ahead) from its middle
    frame = lambda p: (at(p), up, ahead)
    rim = [(8.21, 2.82), (8.24, 3.02), (8.12, 3.14), (7.95, 3.10), (7.78, 2.92), (7.66, 2.60), (7.60, 2.30), (7.44, 2.14), (7.30, 2.06), (7.22, 1.72), (7.10, 1.50),
           (6.78, 1.30), (6.55, 1.00), (6.50, 0.40), (6.50, -0.90), (6.70, -1.25), (7.35, -1.50), (7.55, -2.00), (7.62, -2.55), (7.90, -3.05), (8.21, -3.00)]
    car.add('spare:paint', revolve(rim, frame((0, 0, 0)), 96))
    # The disc, with four gaps to the rim and five bosses for the lugs.
    prof = shape.dense(np.array([(6.52, 0.55), (6.35, 0.95), (6.1, 1.45), (5.75, 1.98), (5.3, 2.40), (4.75, 2.63), (4.25, 2.67), (3.98, 2.50), (3.75, 2.12), (3.50, 1.82), (3.1, 1.73), (2.7, 1.72), (2.35, 1.66)], float), 52)
    t = np.linspace(0, 2 * math.pi, 181)
    rows = []
    for r, h in prof:
        gap = np.max([np.clip((0.34 - np.abs((t - c + math.pi) % (2 * math.pi) - math.pi)) / 0.10, 0, 1) for c in np.radians([5, 95, 185, 275])], axis=0)
        q = r - np.maximum(r - 5.88, 0) * gap
        y = h + 0.17 * sum(np.exp(-(((q * np.sin(t) - 3.0 * math.sin(c)) ** 2 + (q * np.cos(t) - 3.0 * math.cos(c)) ** 2) / 0.16) ** 2) for c in np.radians([16, 88, 160, 232, 304]))
        rows.append(at(np.c_[-q * np.sin(t), y, q * np.cos(t)]))
    car.add('spare:paint', tiles(rows))
    for c in np.radians([-132, -9, 115]):          # the slots that hold the disc's clips
        a, b = np.array([-math.sin(c), 0, math.cos(c)]), np.array([math.cos(c), 0, math.sin(c)])
        o = a * 5.05 + [0, 2.53, 0]
        n = np.array([0, 0.89, 0]) + a * 0.45
        d = np.cross(n, b)
        car.add('spare:dark', tiles([[at(o + n * 0.035 + b * w * x + d * 0.14 * y) for x in (-1, 1)] for y in (-1, 1) for w in (0.33,)]))
    c = math.radians(52)
    car.add('spare:rubber', revolve([(0.30, 0.0), (0.31, 0.35), (0.20, 0.62), (0.17, 1.05), (0.13, 1.08), (0.0, 1.1)], frame((-6.62 * math.sin(c), 1.28, 6.62 * math.cos(c))), 18))
    # The cup and its bolt, down to the floor.
    car.add('spare:gloss', revolve([(3.02, 2.02), (3.08, 2.10), (3.02, 2.17), (2.62, 2.15), (2.45, 2.02), (1.9, 1.72), (1.0, 1.50), (0.0, 1.44)], frame((0, 0, 0)), 64))
    car.add('spare:plated', tube(np.array([at((0, -6.6, 0)), at((0, 1.6, 0))]), 0.21, 12))
    bay.bolt(car, 'spare:plated', at((0, 1.45, 0)), up, 0.40, 0.42, 0.52)
    # The tire is the car's own.
    raw = TIRE.read_bytes()
    size = struct.unpack('<I', raw[12:16])[0]
    head, data = json.loads(raw[20:20 + size]), raw[28 + size:]

    def read(i, kind, wide):
        a = head['accessors'][i]
        v = head['bufferViews'][a['bufferView']]
        return np.frombuffer(data, kind, a['count'] * wide, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
    kinds = {5125: '<u4', 5123: '<u2'}
    axes = np.stack([-up, ahead, -left])            # the tire's own X is its axle, the outer face toward -X
    for m in head['meshes']:
        for p in m['primitives']:
            i = read(p['indices'], kinds[head['accessors'][p['indices']]['componentType']], 1).reshape(-1, 3)
            v, n = (read(p['attributes'][k], '<f4', 3).astype(float) for k in ('POSITION', 'NORMAL'))
            car.add('spare:' + head['materials'][p['material']]['name'], ((SPARE + v / 0.0254 @ axes)[i], (n @ axes)[i]))
    car.frames['spare'] = (SPARE, axes.T)


def build(car, lid_line, gap):
    def lid_of(q):
        return lid_line(np.abs(q) * [1, 1, 0] + q * [0, 0, 1])
    channel(car, lid_of, gap)
    lid(car, lid_of)
    hinges(car)
    housings(car)
    hump(car)
    mat(car)
    floor(car)
    jack(car)
    wiring(car)
    spare(car)
