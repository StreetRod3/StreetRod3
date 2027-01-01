#!/usr/bin/env python3
"""The 1953 Starliner's interior, dash and gauges, for tools/starliner_to_glb.py.

Measured from the interior photos in reference/cars/53-Studebaker/photos: two of them were solved
as cameras together with the body (measuring/cabin5.py and cabin6.py), which puts the dash, the
wheel, the gauges and the door controls in the car's own inches. x is toward the driver's side, y up
from the ground, z toward the nose.

The seats and panels are in two materials, 'trim_main' and 'trim_light', so that a car can have the
upholstery that goes with its paint.
"""
import io
import math

import numpy as np
import shapely
import shapely.affinity
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Polygon

import starliner_shape as shape
from challenger_interior import blob, grid_tris, prism, revolve, rounded_rect, tube
from starliner_shape import cut, gradient, inside, line

MATERIALS = {
    'trim_main': ((0.40, 0.018, 0.010), 0.0, 0.38, 1.0),
    'trim_light': ((0.82, 0.75, 0.56), 0.0, 0.5, 1.0),
    'thread': ((0.56, 0.12, 0.085), 0.0, 0.7, 1.0),
    'groove': ((0.025, 0.008, 0.006), 0.0, 0.9, 1.0),
    'carpet': ((0.085, 0.036, 0.018), 0.0, 0.97, 1.0),
    'mat': ((0.022, 0.018, 0.016), 0.0, 0.75, 1.0),
    'dash_top': ((0.27, 0.22, 0.185), 0.0, 0.2, 1.0),
    'garnish': ((0.47, 0.42, 0.35), 0.0, 0.25, 1.0),
    'dash_low': ((0.17, 0.13, 0.108), 0.0, 0.32, 1.0),
    'pod': ((0.125, 0.108, 0.11), 0.0, 0.25, 1.0),
    'ribbed': ((0.55, 0.55, 0.56), 0.7, 0.35, 1.0),
    'amber': ((0.34, 0.20, 0.012), 0.35, 0.3, 1.0),
    'wheel_tan': ((0.48, 0.41, 0.29), 0.0, 0.25, 1.0),
    'column': ((0.42, 0.36, 0.29), 0.0, 0.25, 1.0),
    'medallion': ((0.80, 0.40, 0.09), 0.75, 0.22, 1.0),
    'black': ((0.012, 0.011, 0.012), 0.0, 0.3, 1.0),
    'headliner': ((0.62, 0.56, 0.43), 0.0, 0.9, 1.0),
    'cream': ((0.80, 0.74, 0.55), 0.0, 0.5, 1.0),
    'windlace': ((0.36, 0.27, 0.15), 0.0, 0.9, 1.0),
    'lit_red': ((0.55, 0.03, 0.015), 0.0, 0.4, 1.0),
}

FLOOR = 11.4
PITCH = 2.05                    # the seats' pleats
STRIP = (37.5, 39.42)          # the dash's bright strip, foot and top
PANEL_Z = 19.95                 # the ribbed gauge panel
PODS = [('ammeter', 18.45, 35.4), ('speedo', 14.75, 35.45), ('clock', 8.45, 35.45), ('oil', 4.55, 35.3)]
POD_R, DIAL_R = 1.93, 1.55
DIAL_Z = 19.1
WHEEL = np.array([11.5, 37.5, 7.3])
WHEEL_R = 8.4
LEAN = math.radians(18.7)
SPEEDO = (314, 110)             # the needle's sweep and the top speed on the dial
FUEL_SWEEP = 60
AXIS = np.array([0.0, -math.sin(LEAN), math.cos(LEAN)])         # down the column
UP = np.array([0.0, math.cos(LEAN), math.sin(LEAN)])
RIGHT = np.array([-1.0, 0.0, 0.0])                              # the driver's right


def face_z(x):
    """The dash's face, which bows a little toward the front in the middle."""
    return 20.6 - 0.00176 * np.asarray(x, float) ** 2


def bow(x):
    return face_z(x) - 20.6


def belt(z):
    return np.interp(z, [-60, -34, -20.5, -3.4, 12, 19, 30], [36.45, 36.45, 36.75, 37.5, 38.5, 39.6, 39.6])


def wall(y):
    """The door trim's half width at a height."""
    return 26.9 + 0.045 * (37.6 - np.asarray(y, float))


def pleats(s, pitch, high, thin=0.10):
    """Padded leather between seams: nearly flat, and drawn down sharply to each line of stitches."""
    t = np.abs((np.asarray(s) / pitch) % 1 - 0.5) * 2
    return -high * (0.32 * t ** 3 + 0.68 * np.exp(-((1 - t) * pitch / 2 / thin) ** 2))


def steps(a, b, pitch):
    """Where to put points across pleats, close together at the seams."""
    k = np.arange(math.floor(a / pitch), math.ceil(b / pitch) + 1)[:, None] + np.array([0, 0.03, 0.07, 0.15, 0.3, 0.5, 0.7, 0.85, 0.93, 0.97])
    k = k.reshape(-1) * pitch
    return k[(k >= a) & (k <= b)]


def slab(car, key, outline, x0, x1, **kw):
    """A flat shape of any outline (z, y), from x0 to x1 across the car."""
    half = (x1 - x0) / 2
    place = lambda u, v, h: np.stack([np.full(len(u), (x0 + x1) / 2 + h), v, u], 1)
    for s in (1, -1):
        car.add(key, car.raised(Polygon(outline), 0.0, s * half, place, step=2.0), **kw)


def mesh_of(rows):
    """A grid of points as (points, triangles)."""
    rows = np.asarray(rows, float)
    a, b = rows.shape[:2]
    k = np.arange(a * b).reshape(a, b)
    q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
    return rows.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])


def tiles(rows, closed_u=False):
    """grid_tris, quickly."""
    rows = np.asarray(rows, float)
    if closed_u:
        rows = np.concatenate([rows, rows[:, :1]], 1)
    v, t = mesh_of(rows)
    return v[t]


def lettering(word, tall, width=1.0, bold=True, family='DejaVu Sans'):
    """A word's outline, centered on 0, `tall` high."""
    face = FontProperties(family=family, weight='bold' if bold else 'normal')
    loops = [Polygon(q) for q in TextPath((0, 0), word, size=10, prop=face).to_polygons() if len(q) > 3]
    made = Polygon()
    for q in loops:
        made = made.symmetric_difference(q.buffer(0))
    a, b, c, d = made.bounds
    k = tall / 7.3
    return shapely.affinity.affine_transform(made, [k * width, 0, 0, k, -(a + c) / 2 * k * width, -(b + d) / 2 * k])


def upright(at, normal=(0.0, 0.0, -1.0)):
    """A place() for flat things facing the cabin: u to the driver's right, v up, h out."""
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    v = np.array([0, 1.0, 0]) - n[1] * n
    v /= np.linalg.norm(v)
    u = np.cross(v, n)
    return lambda a, b, h: np.asarray(at, float) + np.outer(a, u) + np.outer(b, v) + h * n


# --------------------------------------------------------------------------- the floor and walls

def tunnel(x, z):
    top = np.interp(z, [-45, -20, 5, 15, 21, 24, 30, 40], [16.0, 15.6, 16.2, 18.0, 20.3, 20.9, 22.5, 24.0])
    half = np.interp(z, [-45, 5, 20, 30, 40], [5.0, 5.0, 8.0, 10.5, 12.0])
    k = np.clip((half + 4.2 - np.abs(x)) / 4.2, 0, 1)
    return top, k * k * (3 - 2 * k)


def floor(car):
    x = np.linspace(-27.6, 27.6, 93)
    z = np.r_[np.linspace(-44, 22, 45), np.linspace(23, 38, 16)]
    gx, gz = np.meshgrid(x, z)
    low = np.interp(gz, [-44, 24, 27, 38], [FLOOR, FLOOR, 12.6, 22.5])
    top, k = tunnel(gx, gz)
    y = low + np.maximum(top - low, 0) * k
    car.add('interior:carpet', tiles(np.stack([gx, y, gz], 2)))
    # The firewall above the toe board, up under the dash.
    car.add('interior:dark', tiles([np.c_[x, np.full(93, a), np.full(93, b)] for a, b in ((21, 37.6), (33, 38.5), (38, 33))]))
    # The driver's rubber mat, ribbed, runs up the toe board.
    for s in (1,):
        run = np.r_[np.linspace(9, 24, 160), np.linspace(24.1, 33, 90)]
        rows = []
        for i, q in enumerate(run):
            base = np.interp(q, [-44, 24, 27, 38], [FLOOR, FLOOR, 12.6, 22.5])
            rows.append([(s * a, base + 0.22 + (0.10 if i % 6 < 3 else 0.0), q) for a in np.linspace(13.6, 25.2, 3)])
        car.add('interior:mat', tiles(rows))
    # The vent in the top of the tunnel: a round plate with rings pressed in it.
    at = np.array([1.2, tunnel(1.2, 23.0)[0] + 0.05, 23.0])
    axis = np.array([0.0, 0.985, -0.17])
    car.add('interior:black', revolve([(0.0, 0.10), (0.9, 0.10), (1.0, 0.2), (1.1, 0.10), (1.35, 0.10), (1.45, 0.2), (1.55, 0.10), (1.8, 0.10), (1.9, 0.2), (2.0, 0.12), (2.45, 0.16), (2.6, -0.1)], (at, axis, (1, 0, 0)), 48))
    for a in (0, math.pi):
        car.add('interior:chrome', blob((0.11, 0.05, 0.11), at + [2.2 * math.cos(a), 0.2, 2.2 * math.sin(a)], e=(1, 1), nu=10, nv=6))
    # Kick panels, with their black vents, and the sills' plates.
    y = np.linspace(FLOOR, 38, 8)
    car.add('interior:dash_low', tiles([np.c_[np.full(8, 26.4), y, np.full(8, q)] for q in (23.4, 38.5)]), both=True)
    vent = rounded_rect(5.0, 8.0, 0.6)
    car.add('interior:black', prism(vent, -0.05, 0.3, ((26.4, 24.5, 28.5), (0, 0, 1), (0, 1, 0), (-1, 0, 0))), both=True)
    for i in range(9):
        car.add('interior:mat', prism(rounded_rect(4.2, 0.3, 0.1, 2), 0.3, 0.42, ((26.4, 21.5 + 0.75 * i, 28.5), (0, 0, 1), (0, 1, 0), (-1, 0, 0))), both=True)
    ribs = np.linspace(27.6, 33.6, 60)
    up = 12.65 + 0.05 * (np.arange(60) % 4 < 2)
    car.add('interior:silver', tiles([np.c_[ribs, up, np.full(60, q)] for q in (-21.6, 23.6)]), both=True)
    car.add('interior:carpet', tiles([np.c_[[27.4, 27.6], [FLOOR, 12.65], [q, q]] for q in (-21.8, 23.6)]), both=True)


## The light panel in the door, and what follows it behind the door: (z, y).
DOOR_LIGHT = [(1.9, 39.5), (4.6, 32.0), (5.9, 28.5), (1.6, 27.1), (-8.4, 26.0), (-21.9, 24.6), (-21.9, 39.5)]
QUARTER_LIGHT = [(-22.6, 39.5), (-22.6, 24.5), (-52.0, 21.4), (-52.0, 39.5)]


def on_wall(z, y, off=0.0):
    z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
    return np.stack([wall(y) - off, y, z], -1)


def doors(car):
    slant = 0.42
    for z0, z1, light, node in ((-21.95, 23.4, DOOR_LIGHT, 'door'), (-50.0, -22.55, QUARTER_LIGHT, 'interior')):
        # The pleats lean, their feet toward the front.
        s = steps(z0 - 14, z1 + 14, 1.75)
        y = np.linspace(17.2, 39.6, 24)
        gs, gy = np.meshgrid(s, y)
        gz = gs + slant * (37.6 - gy)
        v, t = mesh_of(on_wall(gz, gy, 0.45 + pleats(gs, 1.75, 0.30)))
        box = np.minimum(np.minimum(v[:, 2] - z0, z1 - v[:, 2]), belt(v[:, 2]) - 0.35 - v[:, 1])
        outline = shape_round(light, 2.2 if node == 'door' else 0.3)
        d = np.minimum(box, -inside(v[:, 2], v[:, 1], outline))
        a, b = cut(v, t, d)[0]
        car.add(f'{node}:trim_main', a[b], both=True)
        # The plain strip along the foot, with a seam over it.
        foot = [on_wall([z0, z1], q, o) for q, o in ((17.25, 0.25), (17.15, 0.55), (15, 0.6), (13.3, 0.45), (13.0, 0.0))]
        car.add(f'{node}:trim_main', tiles(foot), both=True)
        car.add(f'{node}:trim_main', *(tiles([on_wall(q, np.minimum(y, belt(q) - 0.4), k) for k in (-2.5, 0.0, 0.4)]) for q in (z0, z1)), both=True)
        # The light panel stands a little proud, edged in chrome along the front and the foot.
        gz, gy = np.meshgrid(np.linspace(z0, 7, 60) if node == 'door' else np.linspace(z0, z1, 40), np.linspace(21, 39.6, 40))
        v, t = mesh_of(on_wall(gz, gy, 0.55))
        d = np.minimum(np.minimum(inside(v[:, 2], v[:, 1], outline), belt(v[:, 2]) - 0.35 - v[:, 1]), v[:, 2] - z0)
        a, b = cut(v, t, d)[0]
        car.add(f'{node}:trim_light', a[b], both=True)
        ring = outline[(outline[:, 1] < belt(outline[:, 0]) - 0.4) & (outline[:, 0] > z0 + 0.1) & (outline[:, 0] < z1 - (0.1 if node != 'door' else -9))]
        cutat = np.argmax(np.linalg.norm(ring - np.roll(ring, 1, 0), axis=1))
        ring = np.roll(ring, -cutat, 0)
        car.add(f'{node}:chrome', tube(on_wall(ring[:, 0], ring[:, 1], 0.52), 0.13, 8), both=True)
        # The bright ledge along the top, from the trim out to the glass.
        z = np.linspace(z0 if node == 'door' else -50.0, min(z1, 17.5), 60)
        top = belt(z)
        skin = np.interp(z, [-50, -46, -32, 5, 17], [27.2, 28.2, 28.4, 29.0, 29.5])
        rows = [np.c_[wall(top) - 0.35, top - 0.55, z], np.c_[wall(top) - 0.75, top - 0.4, z], np.c_[wall(top) - 0.8, top - 0.1, z],
                np.c_[wall(top) - 0.4, top + 0.12, z], np.c_[skin - 0.9, top + 0.35, z], np.c_[skin, top + 0.3, z]]
        car.add(f'{node}:chrome', tiles(rows), both=True)
    # Armrests: a padded wedge, higher at its front.
    for z0, y0, z1, y1, node in ((3.0, 29.6, -6.0, 28.0, 'door'), (-34.6, 27.4, -42.4, 26.3, 'interior')):
        ax = np.array([0.0, y0 - y1, z0 - z1])
        long = np.linalg.norm(ax)
        ax /= long
        rot = np.stack([[1, 0, 0], np.cross(ax, [1, 0, 0]), ax], 1)
        mid = on_wall((z0 + z1) / 2, (y0 + y1) / 2, 1.55)
        taper = lambda p: np.stack([p[..., 0] - 0.35 * (np.abs(p[..., 2]) / (long / 2)) ** 3 * (p[..., 0] < 0) * p[..., 0], p[..., 1] * (1 - 0.35 * (p[..., 2] / (long / 2)) ** 2), p[..., 2]], -1)
        car.add(f'{node}:trim_main', blob((1.35, 0.72, long / 2), mid + [0, 0.35, 0], rot, e=(0.55, 0.35), nu=40, nv=16, shape=taper), both=True)
        car.add(f'{node}:windlace', blob((1.42, 0.22, long / 2 + 0.12), mid - [0, 0.18, 0], rot, e=(0.4, 0.35), nu=40, nv=8), both=True)
    # The window's crank, the door's handle, and the quarter window's crank.
    for z, y, dz, dy, knob, node in ((8.75, 31.5, -3.5, 0.9, True, 'door'), (16.2, 31.0, -0.5, -3.3, False, 'door'), (-30.2, 31.0, -3.6, -0.5, True, 'interior')):
        o = on_wall(z, y, 0.4)
        car.add(f'{node}:chrome', revolve([(0.0, 0.72), (0.42, 0.7), (0.55, 0.55), (0.62, 0.3), (1.05, 0.22), (1.15, 0.0)], (o, (-1, 0, 0), (0, 1, 0)), 32), both=True)
        way = np.array([0, dy, dz])
        a, b, c = o + [-0.62, 0, 0], o + 0.5 * way + [-0.8, 0, 0], o + way + [-1.1, 0, 0]
        car.add(f'{node}:chrome', tube(shape.dense(np.array([a, b, c]), 12), 0.2, 10), both=True)
        if knob:
            car.add(f'{node}:chrome', revolve([(0.0, 0.9), (0.28, 0.85), (0.38, 0.6), (0.3, 0.3), (0.22, 0.0)], (c, (-1, 0, 0), (0, 1, 0)), 18), both=True)
        else:
            car.add(f'{node}:chrome', blob((0.16, 0.34, 0.22), c, e=(0.8, 0.8), nu=14, nv=8), both=True)
    # What shows past the door's front edge, and the welting up it.
    car.add('interior:dash_low', tiles([[(q, FLOOR, 23.5), (q, 38.6, 23.5)] for q in (26.3, 30.0)]), both=True)
    y = np.linspace(12.6, 38.6, 30)
    car.add('interior:windlace', tube(np.c_[wall(y) + 0.1, y, np.full(30, 23.75)], 0.32, 8), both=True)


def shape_round(outline, r):
    p = Polygon(outline).buffer(-r, 24).buffer(r, 24)
    q = p.exterior
    return np.array([q.interpolate(k).coords[0] for k in np.arange(0, q.length, 0.3)])


def overhead(car, screen, back, window):
    """The headliner, the pillars and the frames round the glass: the roof itself, set in. `screen` and
    `window` are the glass's outlines and back(points) is positive inside the rear window."""
    v, t = shape.surface(0.9)
    y, z = v[:, 1], v[:, 2]
    d = np.minimum.reduce([y - np.where(z < -51, 38.2, belt(z) + 0.3), 24.2 - z, z + 62.0])
    v, t = cut(v, t, d)[0]
    front = lambda q: np.where(q[:, 2] > 2.0, inside(q[:, 0], q[:, 1], screen), -9.0)
    side = lambda q: np.where((np.abs(q[:, 0]) > 15) & (q[:, 2] < 15.5), inside(q[:, 2], q[:, 1], window), -9.0)
    rear = lambda q: np.where(q[:, 2] < -36, back(q), -9.0)
    for test in (front, side, rear):
        v, t = cut(v, t, -test(v) - 0.02)[0]
    # The rear deck is not the roof's.
    v, t = cut(v, t, np.where(v[:, 2] < -52, v[:, 1] - np.interp(np.abs(v[:, 0]), [0, 14, 21.5, 25.5], [41.6, 41.1, 39.7, 38.0]), 9.0))[0]
    near = -np.maximum(np.maximum(front(v), rear(v)), -9)
    n = gradient(np.c_[np.maximum(v[:, 0], 0.06), v[:, 1:]])[0]
    edge = np.minimum(near, -side(v))
    deep = 0.45 + 0.75 * np.clip(edge / 1.6, 0, 1) ** 0.6
    p = v - deep[:, None] * n * np.where(v[:, :1] < 1e-4, [0, 1, 1], 1)     # in from the skin, close to it at the glass
    frame = 1.7 - near
    frame = np.maximum(frame, np.where((v[:, 2] > 1.0) & (np.abs(v[:, 0]) > 18), 1.2, -9))      # and the windshield pillars
    frame = np.maximum(frame, np.where((v[:, 1] < belt(v[:, 2]) + 1.6) & (v[:, 2] > -32), 1.0, -9))        # and under the side windows
    for key, part in zip(('garnish', None), cut(p, t, frame)):
        a, b = part
        if key:
            car.add(f'interior:{key}', a[b], both=True)
            continue
        cloth, quarter = cut(a, b, np.maximum(a[:, 1] - 50.6, np.where(a[:, 2] > -26, 9.0, -9.0)))
        car.add('interior:headliner', cloth[0][cloth[1]], both=True)
        car.add('interior:cream', quarter[0][quarter[1]], both=True)
    # The mirror, on its arm from over the windshield.
    head = np.array([0.0, 49.7, 9.6])
    tilt = np.array([[0.985, 0, -0.17], [0, 1, 0], [0.17, 0, 0.985]])
    car.add('interior:chrome', blob((3.6, 1.05, 0.42), head, tilt, e=(0.35, 0.4), nu=40, nv=16))
    car.add('interior:silver', blob((3.35, 0.87, 0.06), head - tilt[:, 2] * 0.42, tilt, e=(0.35, 0.4), nu=40, nv=10))
    car.add('interior:chrome', tube([head + tilt[:, 2] * 0.3, head + [0, 1.4, 1.1], head + [0, 4.2, 1.7]], 0.2, 10))


# --------------------------------------------------------------------------- the seats

def edge_round(d, r):
    q = np.clip(d / r, 0, 1)
    return r * (1 - np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)))


def eased(t, p=2.7):
    """edge_round() for t from 0 to 1, but running out more gently into the flat. With `p` 2 it is
    a quarter circle, and squarer the higher that is."""
    t = 1 - np.clip(t, 0, 1)
    return 1 - np.clip(1 - t ** p, 0, 1) ** (1 / p)


def columns(x0, x1, pitch, r):
    """x's across a seat: by its pleats, and close together where the ends are rounded."""
    k = steps(x0, x1, pitch)
    end = r * (1 - np.cos(np.linspace(0, math.pi / 2, 9)))
    return np.unique(np.round(np.r_[k[(k > x0 + 0.1) & (k < x1 - 0.1)], x0 + end, x1 - end], 4))


def cushion(car, x0, x1, profile, first, last, welt, sweep=0.0, r=2.4, pad=0.40):
    """A seat's cushion: a closed side outline (z, y), pleated between the points nearest `first` and
    `last`. Its top rolls over to the ends. A welt runs along the front and, at the ends that show,
    dips along `welt`, (z, y). Its front is `sweep` farther back at the car's sides."""
    ring = Polygon(profile).buffer(-r, 24).buffer(r, 24).exterior
    ring = np.array([ring.interpolate(k, True).coords[0] for k in np.linspace(0, 1, 150)[:-1]])
    n = len(ring)
    side = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    out = np.stack([side[:, 1], -side[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    if ((ring - ring.mean(0)) * out).sum() < 0:
        out = -out
    i0, i1 = (int(np.argmin(np.linalg.norm(ring - q, axis=1))) for q in (first, last))
    if (i1 - i0) % n > n / 2:       # the pleats go over the top, the shorter way round
        i0, i1 = i1, i0
    k = (np.arange(n) - i0) % n
    fade = np.clip(np.minimum(k, (i1 - i0) % n - k) / 2.0, 0, 1)
    # The ends roll over from the top; the front's corners are tighter.
    high = np.clip((ring[:, 1] - ring[:, 1].min() - 0.8) / 3.0, 0, 1) * np.array(out[:, 1] > -0.5) * (1 - 0.6 * np.clip(out[:, 0], 0, 1))
    low, deep = ring[:, 0].min(), np.ptp(ring[:, 0])
    back = lambda x, z: sweep * (np.abs(x) / 25.0) ** 3 * np.clip((z - low) / deep, 0, 1)
    xs = columns(x0, x1, PITCH, r)
    rows = []
    for x in xs:
        end = min(x - x0, x1 - x)
        p = ring - out * (edge_round(end, r) * high)[:, None]
        p = p + out * (pleats(x, PITCH, pad) * fade * np.clip((end - 0.25) / 0.3, 0, 1))[:, None]
        rows.append(np.c_[np.full(n, x), p[:, 1], p[:, 0] - back(x, p[:, 0])])
    rows = np.array(rows)
    car.add('interior:trim_main', tiles(rows, True))
    for g, way in ((rows[0], -1), (rows[-1], 1)):
        x = g[0, 0]
        face = Polygon(g[:, [2, 1]]).buffer(0)
        car.add('interior:trim_main', car.raised(face, 0.0, 0.001 * way, lambda u, v, h, x=x: np.stack([np.full(len(u), x + h), v, u], 1), step=2.0))
    # The welt, along the front and down round the ends at the doors.
    front = min((i0, i1), key=lambda i: -ring[i, 0])
    lip = rows[:, front] + [0, 0, 0.05]
    for x, way in ((x0, -1), (x1, 1)):
        if abs(x) < 20:
            continue
        end = lip[0 if way < 0 else -1]
        dip = shape.dense(np.vstack([[(end[2], end[1])], welt]), 40)
        dip = np.c_[np.full(40, x + 0.04 * way), dip[:, 1], dip[:, 0]]
        lip = np.vstack([dip[::-1], lip]) if way < 0 else np.vstack([lip, dip])
    car.add('interior:trim_main', tube(shape.dense(lip, 260), 0.13, 8))


def swelled(x, y, x0, x1, front, side, full=2.6):
    """A seat back's face: full in the middle, falling away to the stitching at its sides."""
    u = np.clip(np.abs((x - (x0 + x1) / 2) / ((x1 - x0) / 2)), 0, 1)
    return front(y) + (side(y) - front(y)) * u ** full


def rolled(x, y, top, lip, x0, x1, front, side, inner, roll):
    """A seat back's face that goes round into its sides without an edge, the stitching sitting part
    way round the curve, and rolls back over the top. side(y) and inner(y) are the z of the stitching
    at the door and at the end nearer the car's middle; `top` is the top's y at each x and `lip` the z
    its roll reaches there. `roll`: how tight the swell is, how far in the sides' roll reaches and how
    deep it is, and how far down the top's reaches in the middle and at the ends."""
    full, wide, deep, middle, ends = roll
    w = np.clip((x - (x0 + x1) / 2) / ((x1 - x0) / 2), -1, 1)
    door = (1 + w * np.sign(x0 + x1)) / 2
    deep = deep * (0.2 + 0.8 * door)        # the inboard edge is flatter
    k = 1 - 0.18                    # the roll stops short of square, and the side goes on with it
    q = 1 - np.clip(np.minimum(x - x0, x1 - x) / wide, 0, 1)
    turn = 1 - (1 - np.sqrt(1 - (k * q) ** 2)) / (1 - math.sqrt(1 - k * k))

    def plain(y):
        s = side(y) * door + inner(y) * (1 - door)
        more = front(y) - s - deep
        up, down = 0.5 * (more + np.sqrt(more ** 2 + 0.2)), 0.5 * (more - np.sqrt(more ** 2 + 0.2))
        return s + deep * turn + up * (1 - np.abs(w) ** full) + down * (1 - np.abs(w) ** 2.4) ** 2
    reach = middle + (ends - middle) * w ** 4
    return plain(y) - (plain(top) - lip) * eased(np.maximum(top - y, 0) / reach)


CORNER = 2.1                    # how square the seat backs' upper corners are, as in eased()


def plump(xs, k, x0, x1, top, front, side, inner, rear, corner, roll, dip, foot=17.2):
    """A front seat back as grids: x, y, the z of its face and of its back, and how far below the
    top each point is, and x for the back, which is a little wider. Face and back meet in one round
    over the top. `roll` is as in rolled(), then
    how far ahead of the back the top's highest line is, how far down the back's round reaches, how much
    of the way to the back that line goes by the door, and how much farther down the round reaches there.
    The top is `dip` lower at the middle of the car."""
    peak = lambda x: top - dip * (1 - np.clip(np.abs(x) / 11, 0, 1)) ** 2
    ends = np.minimum(xs - x0, x1 - xs)
    high = peak(xs)
    for off, c in ((xs - x0, corner[0]), (x1 - xs, corner[1])):
        high = np.minimum(high, peak(xs) - c * eased(off / c, CORNER))
    # Its foot is rounded too.
    low = foot + 1.3 * (1 - np.sqrt(np.clip(1 - np.clip(1 - ends / 1.3, 0, 1) ** 2, 0, 1)))
    y = low[None] + (high - low)[None] * k[:, None]
    x = np.broadcast_to(xs, y.shape)
    crown = np.maximum(peak(x) - y, 0)
    *roll, ahead, down, sweep, gentle = roll
    far = np.clip((x - (x0 + x1) / 2) / ((x1 - x0) / 2) * np.sign(x0 + x1), 0, 1)        # the door's end comes down more gently
    lip = rear(peak(x)) + ahead * (1 - sweep * far ** 4)
    at = rolled(x, y, peak(x), lip, x0, x1, front, side, inner, roll)
    over = eased(crown / (down + gentle * far ** 4))
    behind = rear(y) + (lip - rear(y)) * over + edge_round(np.minimum(np.broadcast_to(ends, y.shape), np.broadcast_to(high, y.shape) - y), 0.9) * (1 - over)
    return x, y, at, behind, crown, x + 0.3 * girth(x, y, at - behind, x0, x1)


def girth(x, y, thick, x0, x1):
    """How much of its full bulge a seat back's side has: all of it at the door, less by the frame at
    the foot and where the two backs all but touch, and none in the middle or where it is thin."""
    way = np.clip(1 - (x1 - x) / 3, 0, 1) ** 2 - np.clip(1 - (x - x0) / 3, 0, 1) ** 2
    thick = np.clip(thick / 4.5, 0, 1)
    return way * np.where(np.abs(x) < 4, 0.25, 1.0) * (0.5 + 0.5 * np.clip((y - 27) / 5, 0, 1)) * thick * thick * (3 - 2 * thick)


def puffed(a, b, groove, x0, x1, high=1.0):
    """The seat back's side between its face's rim `a` and its back's rim `b`: a pillow as far as the
    `groove`, that much of the way back, and then a plain band that goes on round into the back. A
    function of how far back, 0 to 1."""
    full = girth(a[:, 0], a[:, 1], a[:, 2] - b[:, 2], x0, x1)

    def at(q):
        q = np.broadcast_to(np.asarray(q, float), (len(a),))
        pillow = np.sin(math.pi * np.clip(q / groove, 0, 1)) ** 0.8
        nick = np.exp(-np.abs(q - groove) * np.maximum(a[:, 2] - b[:, 2], 0.3) / 0.07)
        out = full * (0.3 * (np.sin(math.pi / 2 * q) - q) + 0.65 * high * pillow) - 0.16 * np.sign(full) * np.minimum(np.abs(full) * 3, 1) * nick
        return a + (b - a) * q[:, None] + out[:, None] * [1.0, 0, 0]
    return at


def backrest(car, x0, x1, top, front, side, rear, corner, insert=None, plain=0.4, foot=17.2, r=0.5, welt=None, over=2.2, full=2.6, dip=0.0, roll=None, inner=None, high=1.0, seams=(0.0, PITCH)):
    """A seat back, boxed: front(y), side(y) and rear(y) are the z of its face's middle, of the
    stitching down its sides and of its back; `corner` the radii of its upper corners. The pleats
    fill `insert`, an outline in (x, y), or run over the top but for a `plain` border inboard. The top is `dip`
    lower at the middle of the car. With `roll`, as in plump(), the face goes round into
    the sides and over the top without an edge, and the sides puff out `high` either side of the welt. `seams` are where a pleat's seam
    is and how far apart they are."""
    first, pitch = seams
    xs = columns(x0 - first, x1 - first, pitch, 1.4) + first
    if roll is not None:
        turn = 4.0 * (1 - np.cos(np.linspace(0, math.pi / 2, 26)))
        xs = np.unique(np.round(np.r_[xs, x0 + turn, x1 - turn], 4))
    if insert is not None:
        xs = np.unique(np.round(np.r_[xs, np.arange(x0 + 1.5, x1 - 1.5, 0.11)], 4))
    far = max(abs(x0), abs(x1))
    bowl = lambda x: dip * (1 - np.abs(x) / far)

    def skyline(x):
        y = np.full_like(x, top)
        for a, sign, c in ((x0, 1, corner[0]), (x1, -1, corner[1])):
            d = np.clip(sign * (x - a), 0, c)
            y = np.minimum(y, top - (c - np.sqrt(np.clip(c * c - (c - d) ** 2, 0, None))))
        return y - bowl(x)
    skyline_y = skyline(xs)
    k = np.r_[np.linspace(0, 0.9, 230 if insert is not None else 60), 0.9 + 0.1 * np.sin(np.linspace(0, math.pi / 2, 14))[1:]]
    # Its foot is rounded too.
    low = foot + 1.3 * (1 - np.sqrt(np.clip(1 - np.clip(1 - np.minimum(xs - x0, x1 - xs) / 1.3, 0, 1) ** 2, 0, 1)))
    y = low[None] + (skyline_y - low)[None] * k[:, None]
    x = np.broadcast_to(xs, y.shape)
    outline = np.vstack([np.c_[xs, skyline_y], [(x1, foot - 9), (x0, foot - 9)]])
    d = np.maximum(inside(x, y, outline), 0)
    d[-1] = 0
    d[:, [0, -1]] = 0
    crown = np.maximum(top - bowl(x) - y, 0)
    if roll is not None:
        k = np.r_[np.linspace(0, 0.85, 200 if insert is not None else 60), 0.85 + 0.15 * np.sin(np.linspace(0, math.pi / 2, 26))[1:]]
        x, y, at, behind, crown, wider = plump(xs, k, x0, x1, top, front, side, inner, rear, corner, roll, dip, foot)
    soft = pleats(x - first, pitch, 0.40)
    if insert is None:
        clear = np.where(np.abs(x) < 12.5, np.minimum(np.abs(x - x0), np.abs(x - x1)) - plain, 9.0) if x0 * x1 > 0 else d
        soft = soft * np.clip(np.minimum(x - x0, x1 - x) / 0.7, 0, 1) * np.clip(clear / 0.8, 0, 1)
    else:
        e = inside(x, y, insert)
        ease = lambda q: q * q * (3 - 2 * q)
        puff = lambda q: 1 - (1 - np.clip(q, 0, 1)) ** 2
        # Worn flat lower down. The panel and the leather round it both puff up from the seam between.
        worn = 0.35 + 0.65 * ease(np.clip((y - 20) / 11, 0, 1))
        soft = pleats(x - first, pitch, 0.24, 0.07) * ease(np.clip(e / 0.25, 0, 1)) + 0.17 * puff(e / 0.8) + 0.32 * puff(-e / 2.0)
        soft = soft * worn * ease(np.clip(np.minimum(np.minimum(x - x0, x1 - x) / 2.5, crown / 3.0), 0, 1))
    droop = lambda reach: 0.9 * soft * np.clip(1 - crown / reach, 0, 1)
    if roll is None:
        at = swelled(x, y, x0, x1, front, side, full) + r - edge_round(d, r) - over / 3.6 * edge_round(crown, 3.6)
        behind = rear(y) + edge_round(d, r)
    face = np.stack([x, y + droop(4.0), at + soft], 2)
    if roll is None:
        tail = np.stack([x, y + droop(1.5), behind + 0.4 * edge_round(crown, 2.4)], 2)
    else:
        tail = np.stack([wider, y + droop(1.5), behind + soft * np.clip(1 - crown / 0.6, 0, 1)], 2)
    car.add('interior:trim_main', tiles(face), tiles(tail))
    rim = lambda g: np.concatenate([g[:, 0], g[-1, 1:], g[::-1, -1][1:]])
    a, b = rim(face), rim(tail)
    if roll is None:
        bulge = np.zeros_like(a)
        bulge[:, 0] = np.clip(1 - (x1 - a[:, 0]) / 3, 0, 1) ** 2 - np.clip(1 - (a[:, 0] - x0) / 3, 0, 1) ** 2
        strip = lambda q: a * (1 - q) + b * q + 0.18 * np.sin(math.pi * q) * bulge
        car.add('interior:trim_main', tiles([strip(q) for q in np.linspace(0, 1, 7)]))
        return
    q = welt(a[:, 1])
    strip = puffed(a, b, q, x0, x1, high)
    car.add('interior:trim_main', tiles([strip(q * t) for t in 1 - np.linspace(1, 0, 23) ** 1.7] + [strip(q + (1 - q) * t) for t in np.linspace(0, 1, 16)[1:] ** 1.7]))
    # The side meets the shell behind it in a groove, and the face in two lines of stitches that run up
    # the side and turn back over the shoulder to the groove.
    # Over the top the groove lies just behind the crest.
    line = strip(q)
    span = slice(len(k) - 1, len(k) - 1 + len(xs))
    t = np.clip(np.minimum(xs - x0 - corner[0], x1 - corner[1] - xs) / 7.0, 0, 1)
    for i, back in enumerate(0.5 * t * t * (3 - 2 * t)):
        if back > 0:            # so far down the back from the crest, along the leather
            column = tail[::-1, i]
            along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(column, axis=0), axis=1))]
            line[span.start + i] += [np.interp(back, along, column[:, n]) - column[0, n] for n in range(3)]
    sides = np.r_[slice(0, span.start + int(np.argmax(t > 0)) + 1)], np.r_[slice(span.stop - int(np.argmax(t[::-1] > 0)) - 1, len(line))]
    car.add('interior:groove', *(tube(shape.dense(line[i], 160), 0.03, 6) for i in sides), tube(shape.dense(line[span] + [0, 0.008, -0.006], 240), 0.02, 6))
    for x, sign, c in ((x0, 1, corner[0]), (x1, -1, corner[1])):
        near = sign * (a[:, 0] - x) < c - 0.3
        for gap, key, size, dash in ((0.0, 'interior:trim_main', 0.03, 0.2), (0.035, 'interior:thread', 0.018, 0.11)):
            over_top = np.clip(1 - (a[:, 2] - b[:, 2]) / 2.2, 0, 1)
            run = strip(np.clip(gap + (q - gap) * over_top ** 2, 0, 1))[near]
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))]
            put = lambda k: np.stack([np.interp(k, s, run[:, i]) for i in range(3)], -1)
            for t in np.arange(0.2, s[-1] - 0.3, 0.2):
                car.add(key, tube(put(np.linspace(t, t + dash, 3)), size, 5))


# The driver's insert, where the photo has it on the seat's own face.
ARCH = [(6.8, 8), (7.4, 20), (7.7, 25), (7.9, 28.5), (8.2, 31.2), (8.6, 32.8), (9.3, 34.4), (10.3, 35.2), (11.7, 35.5), (13.4, 35.6), (15.5, 35.6), (17.3, 35.55), (19.2, 35.2), (20.3, 34.6), (20.8, 33.8),
        (21.1, 32.4), (21.35, 30.5), (21.6, 28), (21.75, 26), (21.9, 24.6), (22.3, 22.6), (22.9, 18), (23.6, 8)]
ROLL = (2.69, 3.2, 1.35, 2.20, 2.94, 2.2, 2.6, 0.55, 1.7)
DRIVER_SEAMS = (11.30, 2.07)
BACK_FRONT = line((14, -7.49), (17, -6.16), (22, -5.29), (26, -5.72), (30, -7.68), (34, -10.27), (37, -11.93), (40.3, -14.16))
# The driver's own, more sat in, solved from the photo's pleats and the seat's outline.
DRIVER_FRONT = line((17, -5.70), (21, -7.00), (25, -8.30), (29, -9.60), (33, -11.00), (36.5, -13.22), (39.8, -14.88))
BACK_SIDE = line((14, -9.40), (18, -9.50), (22, -9.80), (25.2, -10.22), (28.9, -10.78), (32.5, -11.28), (36, -12.39), (39, -13.29), (41, -13.39))
BACK_REAR = line((14, -13.40), (22.3, -15.12), (28.8, -16.36), (32.2, -16.94), (36, -17.43), (38.3, -17.57), (40.3, -17.69))
BACK_WELT = line((17, 0.51), (19.7, 0.54), (23.9, 0.67), (28, 0.76), (34, 0.83), (40.3, 0.85))
DRIVER_INNER = line((14, -6.40), (21.5, -8.50), (26.2, -10.20), (29.4, -11.50), (31.9, -12.50), (34.4, -13.74), (36.2, -14.74), (37.6, -15.39), (38.8, -16.03), (39.8, -16.64))
# The passenger's, from its own trace: its inboard edge, its back and its groove.
PASSENGER_ROLL = (2.66, 3.2, 1.35, 3.88, 3.32, 1.80, 2.40, 0.00, 1.7)
PASSENGER_INNER = line((14, -5.62), (21.5, -7.72), (26.2, -9.42), (29.4, -10.71), (31.9, -11.71), (34.4, -12.91), (36.2, -13.69), (37.6, -14.17), (38.8, -14.66), (39.8, -15.14))
PASSENGER_REAR = line((14, -13.40), (22.3, -15.25), (28.8, -16.85), (32.2, -17.62), (36, -18.32), (38.3, -18.57), (40.3, -18.69))
PASSENGER_WELT = line((17, 0.58), (19.7, 0.61), (23.9, 0.74), (28, 0.83), (34, 0.90), (40.3, 0.92))


def seats(car):
    # The front seat: one cushion, two backs that fold.
    cushion(car, -25.2, 25.2, [(-10, 16), (0, 15.6), (9.0, 15.4), (10.4, 16.4), (11.0, 20), (11.4, 23.6), (11.0, 25.3), (9.4, 26.35), (6.5, 26.6), (2, 25.9), (-3, 24.3), (-8, 22.4), (-10, 21)],
            (11.3, 24.2), (-9, 22), [(8.9, 22.3), (8.0, 20.7), (5.7, 19.2), (0.4, 17.9), (-6, 17.0), (-9.9, 17.2)], sweep=1.1)
    # The driver's is pleated under an arch, with plain leather round it; the passenger's right over the top.
    arch = shape_round(ARCH, 1.0)
    for _ in range(6):
        arch = (np.roll(arch, 1, 0) + 2 * arch + np.roll(arch, -1, 0)) / 4
    backrest(car, 0.25, 24.7, 40.4, DRIVER_FRONT, BACK_SIDE, BACK_REAR, (4.5, 2.9), arch, welt=BACK_WELT, dip=2.0, roll=ROLL, inner=DRIVER_INNER, high=1.00, seams=DRIVER_SEAMS)
    backrest(car, -24.7, -0.15, 39.39, BACK_FRONT, BACK_SIDE, PASSENGER_REAR, (3.1, 2.4), plain=0.9, welt=PASSENGER_WELT, dip=0.0, roll=PASSENGER_ROLL, inner=PASSENGER_INNER, high=1.00)
    # The frame's side, painted to match, runs along under the cushion and up behind the back.
    flap = shape_round([(8.0, 12.6), (8.3, 20.2), (5.5, 18.8), (0.4, 17.7), (-6, 16.8), (-9.9, 17.6), (-11.5, 19.5), (-13.2, 24.7), (-14.2, 27.4), (-15.7, 28.9), (-16.1, 28.9), (-15.3, 26.6), (-14.5, 22.3), (-13.0, 13.6), (-12.5, 12.6)], 0.1)
    slab(car, 'interior:trim_main', flap, 24.8, 25.26, both=True)
    car.add('interior:trim_main', prism([(9.0, 17.0), (8.3, 12.6), (-12.8, 12.6), (-12.8, 17.0)], -24.85, 24.85, ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0))))
    # The back seat: two cushions, one back, and the armrest between with its ashtray.
    side = [(-43, 13), (-30, 12.6), (-25.6, 12.6), (-24.4, 13.6), (-23.8, 17), (-23.6, 20.6), (-24.0, 22.2), (-25.6, 23.2), (-28.5, 23.5), (-33, 22.9), (-38, 21.8), (-43, 20.6)]
    for a, b in ((4.0, 26.3), (-26.3, -4.0)):
        cushion(car, a, b, side, (-23.7, 21.2), (-42, 20.8), [(-25.7, 19.6), (-26.9, 18.1), (-31, 16.8), (-38, 16.0)], sweep=0.8, r=1.7)
    front = line((14, -40.5), (20, -40.6), (24, -41.2), (28, -42.4), (32, -44.0), (36, -46.6), (38.8, -49.6))
    rear = line((14, -46), (24, -48), (34, -52), (38.8, -53.4))
    backrest(car, -26.4, 26.4, 38.8, front, lambda y: front(y) - 0.9, rear, (3.2, 3.2), foot=16.5, r=1.4)
    body = [(-43, 13), (-25.2, 13), (-24.6, 14), (-24.6, 18.6), (-25.4, 19.4), (-29.6, 20.0), (-31.0, 21.4), (-31.6, 24.5), (-43, 24.5)]
    slab(car, 'interior:trim_main', shape_round(body, 0.4), -3.9, 3.9)
    ax = np.array([0, 0.09, 1.0]) / math.hypot(0.09, 1)
    rot = np.stack([[1, 0, 0], np.cross(ax, [1, 0, 0]), ax], 1)
    car.add('interior:trim_main', blob((4.1, 1.25, 6.6), (0, 25.5, -37.3), rot, e=(0.35, 0.3), nu=56, nv=18))
    tray = (0, 19.85, -27.4)
    frame = ((1, 0, 0), (0, 0.14, 0.99), (0, 0.99, -0.14))
    car.add('interior:chrome', prism(rounded_rect(5.0, 3.2, 0.4), -0.2, 0.22, (tray, *frame)))
    car.add('interior:trim_main', prism(rounded_rect(4.1, 2.4, 0.3), 0.2, 0.30, (tray, *frame)))
    car.add('interior:chrome', prism([(-0.75, 0.4), (0, -0.75), (0.75, 0.4), (0, -0.1)], 0.28, 0.42, (tray, *frame)))


def shelf(car, sill):
    """The package shelf, from the top of the back seat to the foot of the rear window."""
    x = np.linspace(-25.4, 25.4, 61)
    end = sill(np.abs(x))
    a = np.c_[x, np.full(61, 38.1), np.full(61, -50.8)]
    b = np.c_[x, end[:, 1] - 0.5, end[:, 2] + 0.9]
    car.add('interior:dash_top', tiles([a * (1 - k) + b * k + [0, 0.35 * math.sin(math.pi * k), 0] for k in np.linspace(0, 1, 9)]))
    m, n = (a[30] * 0.45 + b[30] * 0.55) + [0, 0.35, 0], b[30] - a[30]
    n /= np.linalg.norm(n)
    frame = (m, (1, 0, 0), n, np.cross([1, 0, 0], n) * -1)
    frame = (m, (1, 0, 0), n, (0, abs(n[2]), abs(n[1])))
    oval = shapely.geometry.Polygon(rounded_rect(15.5, 4.6, 1.9))
    hole = oval.buffer(-0.55)
    place = lambda u, v, h: m + np.outer(u, [1, 0, 0]) + np.outer(v, n) + h * np.array(frame[3])
    car.add('interior:dash_top', car.raised(oval.difference(hole), -0.1, 0.35, place))
    car.add('interior:dash_low', car.raised(hole, -0.1, 0.08, place))
    for s in (1, -1):
        car.add('interior:gold', prism([(0.0, -0.45), (s * 0.35, 0.05), (s * 1.0, 0.5), (0.0, 0.0)], 0.06, 0.25, frame))


# --------------------------------------------------------------------------- the dash

def dash(car, glass_foot):
    x = np.linspace(-26.4, 26.4, 89)
    off = bow(x)
    foot = glass_foot(np.minimum(np.abs(x), 25.4))
    foot_y, foot_z = foot[:, 1] - 0.75, foot[:, 2] - 0.55
    low = np.clip((np.abs(x) - 17) / 9, 0, 1) ** 2 * 0.9           # it falls off toward its ends
    brow = [(39.40, 20.75), (39.43, 20.25), (39.6, 19.75), (39.95, 19.15), (40.5, 18.75), (41.1, 18.62), (41.65, 18.85), (42.05, 19.5)]
    rows = [np.c_[x, np.full(89, a) - low * (a - 39.33) / 2.7, b + off] for a, b in brow]
    last = rows[-1]
    for k in (0.33, 0.66, 1.0):
        rows.append(np.c_[x, last[:, 1] * (1 - k) + foot_y * k + 0.25 * math.sin(math.pi * k), last[:, 2] * (1 - k) + foot_z * k])
    car.add('interior:dash_top', tiles(rows))
    g = np.c_[x, foot_y, foot_z]
    car.add('interior:garnish', tiles([g + [0, a, b] for a, b in ((0.05, -1.75), (0.26, -1.7), (0.36, -1.5), (0.52, -0.2), (0.85, 0.25), (0.8, 0.6))]))
    for u in np.linspace(-22, 22, 9):
        q = np.array([np.interp(u, x, g[:, i]) for i in range(3)])
        car.add('interior:chrome', blob((0.15, 0.06, 0.15), q + [0, 0.46, -0.95], e=(1, 1), nu=10, nv=6))
    # Below the strip: the lower panel, which turns under along its foot.
    lower = [(37.7, 20.7), (37.4, 20.72), (36.0, 20.95), (34.0, 21.25), (33.6, 21.5), (33.5, 22.0), (33.8, 24.0)]
    car.add('interior:dash_low', tiles([np.c_[x, np.full(89, a), b + off] for a, b in lower]))
    # Its ends turn forward to the pillars, and close the strip's.
    car.add('interior:dash_low', tiles([np.c_[x, np.full(89, a), 20.62 + off] for a in STRIP]))

    # The bright strip, in lengths with a dark line between.
    TILT = 0.18
    prof = [(STRIP[0], 20.75), (STRIP[0] - 0.03, 20.35), (37.62, 20.16), (37.74, 20.12), (39.2, 20.12), (39.31, 20.16), (STRIP[1] + 0.02, 20.35), (STRIP[1], 20.75)]

    def length(a, b, key='chrome', out=0.0, end=0.0):
        u = np.linspace(a, b, max(3, int(abs(b - a))))
        g = np.array([np.c_[u, np.full(len(u), h), d + (d < 20.5) * ((h - 38.46) * TILT - out) + bow(u)] for h, d in prof])
        car.add(f'interior:{key}', tiles(g))
        for e in (g[:, 0], g[:, -1]):
            car.add(f'interior:{key}', np.stack([np.broadcast_to(e.mean(0), e.shape), e, np.roll(e, -1, 0)], 1))
    for a, b in ((20.9, 3.2), (3.13, 1.2), (1.13, -6.85), (-6.92, -12.4), (-12.47, -24.1)):
        length(a, b)
    for a, b in ((21.55, 20.97), (-24.17, -25.0)):
        length(a, b, out=0.14)
    out = np.array([0, TILT, -1.0]) / math.hypot(TILT, 1)
    face = lambda u, v, h=0.0: np.array([u, v, 20.12 + (v - 38.46) * TILT + bow(u)]) + h * out

    def follow(u0):         # a place() that keeps to the strip as it bows
        return lambda a, b, h: np.stack([u0 - np.asarray(a), 38.5 + np.asarray(b), 20.12 + (0.04 + np.asarray(b)) * TILT + bow(u0 - np.asarray(a))], 1) + h * out
    mid = 38.5
    # Six switches, amber cups with bright toggles, and their labels between.
    names = {18.2: ('FOG', 0, 1), 16.6: ('LIGHT', 1, 1), 15.0: ('INST', 1, 1), 8.35: ('DEF', 1, 1), 6.8: ('AIR', 1, 1), 5.2: ('START', 0, 1)}
    for i, u in enumerate((19.0, 17.4, 15.8, 7.56, 6.0, 4.4)):
        at = (face(u, mid), out, (1, 0, 0))
        car.add('interior:chrome', revolve([(0.58, 0.0), (0.57, 0.10), (0.52, 0.14), (0.47, 0.11), (0.43, 0.05)], at, 32))
        car.add('interior:amber', revolve([(0.44, 0.06), (0.38, 0.02), (0.25, 0.012), (0.0, 0.01)], at, 28))
        tip = face(u, mid + 0.10, 0.85)
        car.add('interior:chrome', tube([face(u, mid, 0.0), tip], 0.10, 10), blob((0.17, 0.17, 0.17), tip, e=(1, 1), nu=14, nv=10))
    for u, (word, up, down) in names.items():
        place = follow(u)
        plate = Polygon(rounded_rect(0.34, 1.02, 0.03, 2))
        for on, s in ((up, 1), (down, -1)):
            if on:
                plate = plate.union(Polygon([(-0.27, s * 0.48), (0.27, s * 0.48), (0, s * 0.70)]))
        car.add('interior:black', car.raised(plate, 0.0, 0.03, place, step=9))
        gap = 0.19 if len(word) > 3 else 0.25
        for i, ch in enumerate(word):
            car.add('interior:white', car.raised(shapely.affinity.translate(lettering(ch, 0.13), 0, gap * ((len(word) - 1) / 2 - i)), 0.03, 0.045, place, step=9))
    name = car.script('Studebaker', 0.40, 4.8, 0.055)
    name = shapely.affinity.scale(name, 4.8 / (name.bounds[2] - name.bounds[0]), 1.0, origin=(0, 0))
    car.add('interior:gold', car.raised(shapely.affinity.translate(name, 0, -0.18), 0.0, 0.06, follow(11.75)))
    for u in (14.5, 8.95):
        place = follow(u)
        car.add('interior:chrome', revolve([(0.17, 0.0), (0.16, 0.05), (0.1, 0.08), (0.0, 0.085)], (face(u, mid), out, (1, 0, 0)), 18))
        for turn in (30, 120):
            car.add('interior:black', car.raised(shapely.affinity.rotate(Polygon(rounded_rect(0.2, 0.045, 0.01, 1)), turn), 0.07, 0.09, place, step=9))
    # The ignition lock.
    at = (face(2.17, mid), out, (1, 0, 0))
    car.add('interior:chrome', revolve([(0.62, 0.0), (0.60, 0.16), (0.52, 0.2), (0.45, 0.12), (0.42, 0.10), (0.40, 0.17), (0.0, 0.18)], at, 32))
    car.add('interior:black', prism(rounded_rect(0.09, 0.42, 0.04, 3), 0.15, 0.19, (face(2.17, mid), (1, 0, 0), (0, 1, TILT), out)))
    # The radio: a black dial, its two knobs, and five buttons hung in a tongue under it.
    place = follow(-2.74)
    car.add('interior:black', car.raised(Polygon(rounded_rect(5.1, 1.12, 0.08, 3)), 0.0, 0.02, place, step=0.8))
    for i, word in enumerate(('54', '6', '7', '8', '10', '12', '14', '16')):
        car.add('interior:white', car.raised(shapely.affinity.translate(lettering(word, 0.42, 0.62, False), -1.35 + 0.5 * i, 0.12), 0.02, 0.03, place, step=9))
    for i, word in enumerate(('HI', 'M', 'LO')):
        car.add('interior:white', car.raised(shapely.affinity.translate(lettering(word, 0.12), -1.95, 0.32 - 0.32 * i), 0.02, 0.03, place, step=9))
    for y in (-0.28, -0.36, -0.44):
        car.add('interior:white', car.raised(Polygon([(-1.6, y), (2.2, y), (2.2, y + 0.025), (-1.6, y + 0.025)]), 0.02, 0.03, place, step=9))
    car.add('interior:lit_red', car.raised(Polygon([(-0.42, -0.5), (-0.38, -0.5), (-0.38, 0.45), (-0.42, 0.45)]), 0.03, 0.045, place, step=9))
    for u in (0.37, -5.85, -8.0):
        at = (face(u, mid), out, (1, 0, 0))
        a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
        r = 0.60 - 0.035 * (np.arange(96) % 4 < 2)
        o = face(u, mid)
        rows = [o + np.c_[r * k * np.cos(a), r * k * np.sin(a), r * k * np.sin(a) * TILT] + h * out for k, h in ((1.0, 0.0), (1.0, 0.55), (0.8, 0.6))]
        car.add('interior:black', tiles(rows, True))
        car.add('interior:chrome', revolve([(0.46, 0.55), (0.49, 0.95), (0.47, 1.05), (0.42, 1.08), (0.36, 1.0), (0.2, 0.96), (0.0, 0.95)], at, 32))
    tongue = shape_round([(-2.3, 0.0), (-2.05, -0.62), (2.05, -0.62), (2.3, 0.0)], 0.1)
    place = upright((-2.95, STRIP[0] + 0.1, 20.2))
    car.add('interior:chrome', car.raised(Polygon(tongue), -0.5, 0.05, place))
    red = car.script('Studebaker', 0.15, 2.0, 0.035)
    car.add('interior:lit_red', car.raised(shapely.affinity.translate(red, 0, -0.31), 0.05, 0.08, place))
    for i in range(5):
        u = -2.95 + 0.72 * (i - 2)
        rows = []
        for j in range(17):
            v, d = 37.12 - 0.42 * j / 16, 0.72 - 0.05 * (j % 2)
            rows.append([(u + 0.31, v, 20.2 - d), (u - 0.31, v, 20.2 - d)])
        car.add('interior:black', tiles(rows), blob((0.31, 0.21, 0.35), (u, 36.91, 19.9), e=(0.15, 0.15), nu=16, nv=8))
    # The speaker's grille, a leaning panel of holes in the lower dash.
    slope = np.array([0.0, 1.0, -0.16])
    spot = lambda u, v: np.array([u, v, 20.95 - (v - 36.0) * 0.17 + bow(u)])
    corners = [(-0.4, 36.4), (-6.7, 36.4), (-8.4, 34.55), (-1.9, 34.55)]
    lay = lambda q, h: np.array([spot(*c) for c in q]) - [0, 0, h]
    q = lay(corners, 0.03)
    car.add('interior:dash_low', np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]))
    car.add('interior:dash_low', tube(np.vstack([q, q[:1]]), 0.05, 6))
    holes = []
    for i in range(15):
        k = (i + 0.7) / 15.4
        for j in range(48):
            s = (j + 0.8 + 0.5 * (i % 2)) / 49
            u, v = -0.4 - 1.5 * k - (6.3 + 0.2 * k) * s, 36.4 - 1.85 * k
            c = spot(u, v) - [0, 0, 0.045]
            holes.append([c + [0.036, 0.036, 0], c + [-0.036, 0.036, 0], c + [-0.036, -0.036, 0], c + [0.036, -0.036, 0]])
    holes = np.array(holes)
    car.add('interior:black', np.concatenate([holes[:, [0, 1, 2]], holes[:, [0, 2, 3]]]))
    # The ashtray beside it, and the glove box's door with its lock.
    c = spot(-10.9, 35.35)
    place = upright(c, (0, 0.17, -1))
    lid = Polygon(shape_round([(1.6, 0.75), (-1.6, 0.75), (-1.35, -0.7), (1.85, -0.7)], 0.12))
    car.add('interior:black', car.raised(lid.buffer(0.05), 0.0, 0.03, place))
    car.add('interior:dash_low', car.raised(lid, 0.0, 0.14, place))
    for u in (-12.43, -24.13):
        v = np.linspace(STRIP[0], 33.6, 8)
        car.add('interior:black', tiles([np.array([spot(u + d, q) - [0, 0, 0.05] for q in v]) for d in (0.035, -0.035)]))
    at = (face(-17.9, mid), out, (1, 0, 0))
    car.add('interior:chrome', revolve([(0.62, 0.0), (0.60, 0.16), (0.52, 0.2), (0.46, 0.08)], at, 32), revolve([(0.27, 0.05), (0.26, 0.24), (0.0, 0.25)], at, 24))
    car.add('interior:amber', revolve([(0.47, 0.09), (0.25, 0.06)], at, 32))
    car.add('interior:black', prism(rounded_rect(0.07, 0.3, 0.03, 3), 0.2, 0.26, (face(-17.9, mid), (1, 0, 0), (0, 1, 0), out)))
    # The defroster's knob on top.
    at = np.array([2.5, 42.0, 19.2])
    car.add('interior:chrome', revolve([(0.32, 0.0), (0.3, 0.12), (0.16, 0.2), (0.13, 0.55)], (at, (0, 0.75, -0.66), (1, 0, 0)), 18))
    car.add('interior:pod', blob((0.22, 0.62, 0.3), at + [0, 0.35, -0.62], np.array([[1, 0, 0], [0, 0.9, 0.44], [0, -0.44, 0.9]]), e=(0.7, 0.7), nu=20, nv=14))


def gauge_panel(car):
    """The ribbed panel ahead of the driver, with its four hooded gauges."""
    x0, x1, y0, y1 = 3.35, 20.0, 33.75, 37.62
    y = np.linspace(y0, y1, 62 * 2 + 1)
    x = np.linspace(x0, x1, 9)
    rib = 0.035 * (np.arange(len(y)) % 4 < 2)
    rows = [np.c_[x, np.full(9, v), PANEL_Z - r + bow(x)] for v, r in zip(y, rib)]
    car.add('interior:ribbed', tiles(rows))
    box = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    deep = [np.array([(a, b, q + bow(a)) for a, b in box + box[:1]]) for q in (PANEL_Z, 23.0)]
    car.add('interior:pod', tiles(deep))
    a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    for name, cx, cy in PODS:
        z0 = bow(cx)
        # The upper part is a hood that stands out over the glass; it steps down to a low rim.
        k = np.clip((np.sin(a) + 0.42) / 0.30, 0, 1)
        k = k * k * (3 - 2 * k)
        lip = 17.75 - 0.55 * k - 0.45 * np.sin(a)
        ring = lambda r, z: np.c_[cx + r * np.cos(a), cy + r * np.sin(a), z + z0]
        flare = POD_R - 0.12
        rows = [ring(flare, np.full(96, PANEL_Z + 0.4)), ring(flare, lip + 0.35), ring(POD_R - 0.02, lip + 0.12), ring(POD_R, lip), ring(POD_R - 0.09, lip - 0.09), ring(POD_R - 0.20, lip - 0.04),
                ring(POD_R - 0.24, lip + 0.12), ring(DIAL_R + 0.02, np.full(96, DIAL_Z - 0.05))]
        car.add('interior:pod', tiles(np.array(rows), True))
        # Amber lining in the hood's upper corners, the side away from the wheel.
        b = np.linspace(math.radians(-8), math.radians(82), 30)
        if cx > WHEEL[0]:
            b = math.pi - b
        s = np.clip((np.sin(b) + 0.42) / 0.30, 0, 1)
        front = 17.75 - 0.55 * s * s * (3 - 2 * s) - 0.45 * np.sin(b) + 0.25
        rows = [np.c_[cx + r * np.cos(b), cy + r * np.sin(b), z + z0] for r, z in ((POD_R - 0.26, front), (DIAL_R - 0.02, np.full(30, DIAL_Z - 0.08)))]
        car.add('interior:amber', tiles(rows))
        car.add('interior:black', revolve([(DIAL_R + 0.03, 0.0), (0.0, 0.0)], ((cx, cy, DIAL_Z + 0.02 + z0), (0, 0, -1), (1, 0, 0)), 48))
        car.add('interior:glass', revolve([(DIAL_R + 0.02, 0.18), (0.0, 0.18)], ((cx, cy, DIAL_Z + z0), (0, 0, -1), (1, 0, 0)), 48))
    # The gold V-8 between them, and the arrows that show the turn signal.
    place = upright((11.6, 35.35, PANEL_Z - 0.03 + bow(11.6)))
    vee = Polygon([(0, -0.95), (0.62, 0.45), (0.95, 0.95), (0.92, 0.98), (0.42, 0.42), (0.10, -0.12), (0, -0.2), (-0.10, -0.12), (-0.30, 0.05), (-0.58, 0.25), (-0.56, 0.20), (-0.3, -0.25)])
    car.add('interior:gold', car.raised(vee, 0.0, 0.10, place, step=9), car.raised(lettering('8', 0.42), 0.0, 0.14, place, step=9))
    for s in (1, -1):
        arrow = Polygon([(s * 0.16, 0.11), (s * 0.28, 0), (s * 0.16, -0.11), (s * 0.16, -0.035), (s * -0.02, -0.035), (s * -0.02, 0.035), (s * 0.16, 0.035)])
        car.add('interior:black', car.raised(shapely.affinity.translate(arrow, s * 1.0, 1.5), 0.0, 0.03, place, step=9))


def controls(car):
    # Under the panel: the heater's lever, and the parking brake's handle.
    at = np.array([16.55, 33.7, 19.6 + bow(16.55)])
    blade = Polygon([(-0.32, 0.1), (0.32, 0.1), (0.17, -1.75), (0.0, -1.85), (-0.17, -1.75)])
    place = upright(at, (0, 0.12, -1))
    car.add('interior:chrome', car.raised(blade, -0.06, 0.05, place, step=9))
    car.add('interior:black', car.raised(blade.buffer(-0.06), 0.05, 0.075, place, step=9))
    for i, ch in enumerate('HEAT'):
        car.add('interior:white', car.raised(shapely.affinity.translate(lettering(ch, 0.17), 0, -0.55 - 0.25 * i), 0.075, 0.09, place, step=9))
    path = shape.dense(np.array([(4.0, 33.9, 20.6), (3.9, 33.0, 20.0), (3.7, 31.8, 19.5), (3.5, 30.4, 19.4), (3.45, 29.8, 19.6)]), 20)
    car.add('interior:black', tube(path, 0.28, 12))
    car.add('interior:chrome', revolve([(0.12, 0.0), (0.14, 0.35), (0.22, 0.45), (0.2, 0.7), (0.0, 0.75)], ((5.0, 33.9, 19.4), (0, -1, 0), (1, 0, 0)), 14))
    # The pedals: clutch and brake hang from arms through the floor, the accelerator is hinged to it.
    tilt = np.array([[1, 0, 0], [0, 0.86, 0.51], [0, -0.51, 0.86]])
    for u in (15.9, 9.4):
        pad = np.array([u, 20.6, 26.2])
        ribs = lambda p: np.stack([p[..., 0], p[..., 1], p[..., 2] - 0.05 * (np.abs(np.sin(p[..., 0] * 7)) > 0.6) * (p[..., 2] < 0)], -1)
        car.add('interior:black', blob((1.75, 1.25, 0.3), pad, tilt.T, e=(0.3, 0.3), nu=64, nv=16, shape=ribs))
        car.add('interior:chrome', blob((1.8, 1.3, 0.12), pad + [0, -0.12, 0.25], tilt.T, e=(0.3, 0.3), nu=40, nv=8))
        car.add('interior:black', tube(shape.dense(np.array([pad + [0, -0.2, 0.4], (u, 18.0, 30.0), (u, 17.0, 34.0)]), 12), 0.33, 10))
    turn = np.array([[1, 0, 0], [0, 0.74, 0.67], [0, -0.67, 0.74]])
    car.add('interior:black', blob((1.0, 3.6, 0.22), (13.2 - 8.0, 17.4, 30.2), turn.T, e=(0.3, 0.3), nu=32, nv=24))


def column(car):
    """The steering column, its shift lever and its turn signal, which stay with the car."""
    frame = (WHEEL + AXIS * 3.0, AXIS, (1, 0, 0))
    car.add('interior:column', revolve([(0.0, 0.0), (2.35, 0.0), (2.5, 0.12), (2.55, 1.6), (2.5, 3.3), (2.3, 3.9), (1.75, 4.5), (1.62, 5.0), (1.6, 30.0)], frame, 48))
    car.add('interior:black', revolve([(2.57, 1.62), (2.57, 1.70)], frame, 48))
    # Where it goes under the dash, a clamp.
    car.add('interior:column', revolve([(1.62, 9.6), (2.15, 9.7), (2.2, 10.8), (1.62, 11.0)], frame, 40))
    # Three on the tree: the lever runs up to the right of the wheel, to a long tapered knob.
    base = WHEEL + AXIS * 5.6 + RIGHT * 2.35 + UP * 0.9
    knob = np.array([3.53, 40.46, 12.86])
    way = knob - base
    way = way / np.linalg.norm(way)
    car.add('interior:column', blob((0.75, 0.6, 0.6), base + way * 0.1, e=(0.8, 0.8), nu=24, nv=14))
    car.add('interior:column', tube([base, knob - way * 0.9], 0.2, 12))
    car.add('interior:pod', revolve([(0.22, -1.25), (0.30, -1.2), (0.36, -0.4), (0.56, 0.85), (0.60, 1.0)], (knob, way, (0, 1, 0)), 24))
    car.add('interior:column', revolve([(0.60, 1.0), (0.55, 1.1), (0.42, 1.12), (0.36, 1.04), (0.0, 1.03)], (knob, way, (0, 1, 0)), 24))
    # The turn signal's, on the left.
    base, tip = np.array([13.8, 36.75, 10.45]), np.array([19.4, 37.1, 10.42])
    way = (tip - base) / np.linalg.norm(tip - base)
    car.add('interior:chrome', tube([base - way * 0.3, tip - way * 0.8], 0.12, 10))
    car.add('interior:column', blob((0.2, 0.2, 0.85), tip - way * 0.4, np.stack([np.cross(UP, way), np.cross(way, np.cross(UP, way)), way], 1), e=(0.9, 0.9), nu=16, nv=12))


def wheel(car):
    """The wheel, dished, about its own hub: it turns with the steering."""
    key = 'driving_wheel:'
    a = np.linspace(0, 2 * math.pi, 288, endpoint=False)
    b = np.linspace(0, 2 * math.pi, 18, endpoint=False)
    ray = np.cos(a)[:, None] * RIGHT + np.sin(a)[:, None] * UP
    # Finger grips ripple its inner side, except by the spokes.
    away = np.minimum.reduce([np.abs((a - q + math.pi) % (2 * math.pi) - math.pi) for q in (0.06, math.pi - 0.06, 1.5 * math.pi)])
    wave = 0.075 * np.sin(a * 44) * np.clip((away - 0.12) / 0.08, 0, 1)
    rows = []
    for q in b:
        c, s = math.cos(q), math.sin(q)
        r = WHEEL_R + 0.42 * c + wave * max(0.0, -c) ** 1.5
        rows.append(WHEEL + r[:, None] * ray + 0.50 * s * AXIS)
    car.add(key + 'wheel_tan', tiles(np.array(rows + rows[:1]), True))
    hub = WHEEL + AXIS * 1.35
    # Three spokes, broad and ridged, down to the hub.
    for q, wide in ((0.06, 0.62), (math.pi - 0.06, 0.62), (1.5 * math.pi, 0.95)):
        out = math.cos(q) * RIGHT + math.sin(q) * UP
        across = np.cross(AXIS, out)
        rows = []
        for k in np.linspace(0, 1, 14):
            at = WHEEL + out * (1.9 + k * (WHEEL_R - 2.0)) + AXIS * (2.0 * (1 - k) ** 1.6 + 0.05)
            w, h = wide * (1 - 0.50 * k), 0.34 - 0.08 * k
            rows.append([at + across * (w * x) + AXIS * (h * y) for x, y in ((-1, 0.4), (-0.8, -0.35), (-0.25, -0.75), (0, -0.9), (0.25, -0.75), (0.8, -0.35), (1, 0.4), (0.5, 0.95), (-0.5, 0.95))])
        car.add(key + 'wheel_tan', tiles(rows, True))
    frame = (hub, -AXIS, (1, 0, 0))
    car.add(key + 'wheel_tan', revolve([(2.2, -1.75), (2.3, -1.6), (2.32, -1.15), (2.15, -1.0)], frame, 56))
    car.add(key + 'chrome', revolve([(2.12, -1.15), (2.2, -1.0), (2.2, -0.12), (2.1, 0.03), (1.98, 0.05), (1.93, 0.0)], frame, 64))
    car.add(key + 'gold', revolve([(1.96, 0.0), (1.93, 0.14), (1.84, 0.18), (1.76, 0.12)], frame, 64))
    # The medallion: rings rising to the middle, and a pair of wings.
    rings = []
    for r in np.linspace(1.78, 0.0, 40):
        rings.append((r, 0.10 + 0.22 * (1 - (r / 1.78) ** 2) + 0.018 * (int(r / 0.22) % 2)))
    car.add(key + 'medallion', revolve(rings, frame, 64))
    face = lambda u, v, h: hub + np.outer(u, RIGHT) + np.outer(v, UP) - h * AXIS
    for s in (1, -1):
        wing = Polygon([(0, -0.12), (s * 0.35, 0.10), (s * 0.85, 0.24), (s * 0.45, -0.02), (s * 0.12, -0.32), (s * 0.05, -0.75), (0, -0.85)])
        car.add(key + 'gold', car.raised(wing, 0.2, 0.40, face, step=9))
    # The horn's half ring, spoke to spoke round the lower side.
    q = np.linspace(math.pi - 0.02, 2 * math.pi + 0.02, 80)
    loop = np.array([WHEEL + 6.0 * (math.cos(k) * RIGHT + math.sin(k) * UP * 1.06) + AXIS * 0.35 for k in q])
    ends = [[WHEEL + s * RIGHT * r + UP * h + AXIS * d for r, h, d in ((2.0, 0.42, 1.05), (4.2, 0.42, 0.65), (5.6, 0.40, 0.4))] for s in (-1, 1)]
    path = shape.dense(np.vstack([ends[0], loop[3:-3], ends[1][::-1]]), 160)
    car.add(key + 'chrome', tube(path, 0.16, 10))
    car.add(key + 'chrome', tube([WHEEL - UP * 2.1 + AXIS * 0.75, WHEEL - UP * 6.3 + AXIS * 0.3], 0.13, 8))
    basis = np.stack([-RIGHT, np.cross(AXIS, -RIGHT), AXIS], 1)
    car.frames['driving_wheel'] = (WHEEL, basis)


# --------------------------------------------------------------------------- the gauges

def dial(kind):
    """A dial's face: cream figures on a dark brown ground."""
    s, k = 1024, 2
    im = Image.new('RGB', (s * k, s * k), (34, 20, 20))
    d = ImageDraw.Draw(im)
    m, r = s * k / 2, s * k / 2
    cream, dim = (238, 226, 186), (150, 138, 112)
    tall = lambda size: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf', int(size * k))
    wide = lambda size: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(size * k))
    polar = lambda q, deg, c=(m, m): (c[0] + q * r * math.sin(math.radians(deg)), c[1] - q * r * math.cos(math.radians(deg)))

    def figure(word, deg, q, size, squeeze, turn=True):
        font = tall(size)
        a, b, c, e = d.textbbox((0, 0), word, font=font)
        tile = Image.new('L', (c - a + 20, e - b + 20), 0)
        ImageDraw.Draw(tile).text((10 - a, 10 - b), word, font=font, fill=255, stroke_width=2 * k, stroke_fill=255)
        tile = tile.resize((int(tile.width * squeeze), tile.height), Image.LANCZOS)
        if turn:
            tile = tile.rotate(-(deg if abs(deg) <= 90 else deg - math.copysign(0, deg)), expand=True, resample=Image.BICUBIC)
        x, y = polar(q, deg)
        im.paste(cream, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)
    if kind == 'speedo':
        sweep, top = SPEEDO
        for mph in range(0, top + 1, 5):
            deg = sweep * (mph / top - 0.5)
            if mph % 10 == 0:
                figure(str(mph), deg, 0.79, 165, 0.62)
                d.line([polar(0.53, deg), polar(0.60, deg)], fill=cream, width=9 * k)
            else:
                d.line([polar(0.56, deg), polar(0.60, deg)], fill=cream, width=7 * k)
        w, h = 0.40 * r, 0.095 * r
        d.rectangle([m - w, m + 0.30 * r - h, m + w, m + 0.30 * r + h], fill=(14, 10, 10), outline=(80, 66, 56), width=3 * k)
        for i, digit in enumerate('001290'):
            x = m + (i - 2.5) * 2 * w / 6
            if i == 5:
                d.rectangle([x - w / 6.5, m + 0.30 * r - h * 0.85, x + w / 6.5, m + 0.30 * r + h * 0.85], fill=cream)
            d.text((x, m + 0.30 * r), digit, font=tall(74), fill=(20, 14, 12) if i == 5 else cream, anchor='mm', stroke_width=k, stroke_fill=(20, 14, 12) if i == 5 else cream)
    elif kind == 'clock':
        for h in range(12):
            deg = 30 * h
            a, b = polar(0.66, deg), polar(0.94, deg)
            q = np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
            d.line([tuple(np.array(a) - q * 4 * k), tuple(np.array(b) - q * 20 * k), tuple(np.array(b) + q * 20 * k), tuple(np.array(a) + q * 4 * k)], fill=cream, width=5 * k)
            if h % 3 == 0:
                figure(str(h or 12), deg, 0.46, 88, 0.8, False)
            else:
                d.ellipse([polar(0.46, deg)[0] - 7 * k, polar(0.46, deg)[1] - 7 * k, polar(0.46, deg)[0] + 7 * k, polar(0.46, deg)[1] + 7 * k], fill=cream)
        d.ellipse([m - 0.60 * r, m - 0.60 * r, m + 0.60 * r, m + 0.60 * r], outline=(70, 50, 46), width=3 * k)
    else:
        words = {'ammeter': ('AMMETER', 'GASOLINE', 'D', 'C', 'E', 'F'), 'oil': ('OIL PRESSURE', 'TEMPERATURE', '0', '80', 'C', 'H')}[kind]
        d.rectangle([0, m - 0.22 * r, 2 * m, m + 0.22 * r], fill=(28, 16, 16))
        for y in (-0.22, 0.22):
            d.line([(0, m + y * r), (2 * m, m + y * r)], fill=(74, 58, 52), width=3 * k)
        for word, y in ((words[0], -0.115), (words[1], 0.115)):
            font = wide(68 if len(word) < 9 else 56)
            d.text((m, m + y * r), word, font=font, fill=cream, anchor='mm')
        for word, x, y in ((words[2], -0.56, -0.44), (words[3], 0.56, -0.44), (words[4], -0.50, 0.46), (words[5], 0.50, 0.46)):
            d.text((m + x * r, m + y * r), word, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed.ttf', 190 * k), fill=cream, anchor='mm')
        for y0, y1 in ((-0.62, -0.30), (0.28, 0.60)):
            d.polygon([(m - 0.34 * r, m + y0 * r), (m + 0.34 * r, m + y0 * r), (m + 0.26 * r, m + y1 * r), (m - 0.26 * r, m + y1 * r)], fill=(18, 11, 11), outline=(84, 64, 58))
            for x in (-0.24, -0.12, 0.0, 0.12, 0.24):
                y = m + (y0 + 0.045) * r
                d.rectangle([m + x * r - (14 if x in (-0.24, 0, 0.24) else 5) * k, y - 4 * k, m + x * r + (14 if x in (-0.24, 0, 0.24) else 5) * k, y + 4 * k], fill=cream)
    out = io.BytesIO()
    im.resize((s, s), Image.LANCZOS).save(out, 'PNG', optimize=True)
    return out.getvalue()


def gauges(car):
    """The dials and their needles, for the file writer: (pod, center, face radius, picture or None,
    [(needle, degrees at rest, length, where it starts, half width)])."""
    at = {name: np.array([x, y, DIAL_Z + bow(x)]) for name, x, y in PODS}
    r = DIAL_R
    low, high = np.array([0, -0.72 * r, -0.03]), np.array([0, -0.12 * r, -0.03])
    car.pods = [
        (f'dash_speedo_arch_{SPEEDO[0]}_mph_{SPEEDO[1]}_pod', at['speedo'], r, dial('speedo'), [('speedo_needle', -SPEEDO[0] / 2, 0.62 * r, -0.22 * r, 0.035 * r)]),
        ('dash_clock_pod', at['clock'], r, dial('clock'), [('clock_hour', 275, 0.36 * r, -0.10 * r, 0.05 * r), ('clock_minute', 104, 0.60 * r, -0.10 * r, 0.035 * r)]),
        ('dash_ammeter_pod', at['ammeter'], r, dial('ammeter'), []),
        ('dash_oil_pod', at['oil'], r, dial('oil'), []),
        (f'dash_fuel_arch_{FUEL_SWEEP}_pod', at['ammeter'] + low, 0, None, [('fuel_needle', FUEL_SWEEP / 2, 0.36 * r, 0.12 * r, 0.018 * r)]),
        ('dash_amp_needle_pod', at['ammeter'] + high, 0, None, [('amp_needle', 0, 0.44 * r, 0.20 * r, 0.018 * r)]),
        ('dash_oil_needle_pod', at['oil'] + high, 0, None, [('oil_needle', 14, 0.44 * r, 0.20 * r, 0.018 * r)]),
        ('dash_temp_needle_pod', at['oil'] + low, 0, None, [('temp_needle', -16, 0.36 * r, 0.12 * r, 0.018 * r)]),
    ]
    for name in ('speedo', 'clock'):
        car.add('interior:gold', revolve([(0.13, 0.05), (0.12, 0.13), (0.07, 0.16), (0.0, 0.165)], (at[name], (0, 0, -1), (1, 0, 0)), 20))


def build(car, screen, window, back, glass_foot, sill):
    """Adds the interior to `car`. `screen` and `window` are the glass's outlines, back(points) is
    positive in the rear window, and glass_foot(x) and sill(x) are the feet of the two screens."""
    floor(car)
    doors(car)
    overhead(car, screen, back, window)
    seats(car)
    shelf(car, sill)
    dash(car, glass_foot)
    gauge_panel(car)
    controls(car)
    column(car)
    wheel(car)
    gauges(car)
