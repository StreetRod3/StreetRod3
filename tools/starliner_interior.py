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
import json
import math
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from shapely.geometry import LineString, MultiPolygon, Polygon, box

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
    'dash_low': ((0.255, 0.205, 0.17), 0.0, 0.28, 1.0),
    'pod': ((0.125, 0.108, 0.11), 0.0, 0.25, 1.0),
    'ribbed': ((0.60, 0.60, 0.57), 0.45, 0.42, 1.0),
    'amber': ((0.36, 0.215, 0.03), 0.45, 0.33, 1.0),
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
SPEEDO = (320, 110)             # the needle's sweep and the top speed on the dial
FUEL_SWEEP = 50
# The figures of the dials, the radio and the switches' plates, each an outline traced from the photos
# (measuring/glyphs.py): its size and its loops, centered, in radii of the dial, or inches for the radio.
FIGURES = json.loads((Path(__file__).parent / 'starliner_dials.json').read_text())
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


def eased_step(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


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


def traced(name):
    """One traced figure, as an outline centered on 0."""
    return shapely.unary_union([Polygon(loops[0], loops[1:]).buffer(0) for loops in FIGURES[name]['loops']])


def figure(ch, tall, width=1.0):
    """A letter of the dash's own wide capitals, `tall` high, where the photos have one."""
    if 'wide ' + ch not in FIGURES:
        return lettering(ch, tall, width)
    k = tall / FIGURES['wide ' + ch]['size'][1]
    return shapely.affinity.scale(traced('wide ' + ch), k * width, k, origin=(0, 0))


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
    # The driver's rubber mat, ribbed.
    for s in (1,):
        run = np.linspace(4, 23.7, 208)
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
    # Each has a flap over its air vent: a plate creased from corner to corner, and the knob that opens it.
    plate = np.array(rounded_rect(4.9, 8.8, 0.9, 8))
    for h, grow in ((0.0, 0.1), (0.25, 0.0)):
        ring = plate * (1 + grow / 4)
        fold = lambda q: h + ((0.22 if h else 0.0) * np.clip(1 - np.abs(q[:, 0] * 0.87 + q[:, 1] * 0.5) / 2.6, 0, 1))
        net = np.array([np.c_[26.4 - fold(ring * k), 24.5 + ring[:, 1] * k, 28.5 + ring[:, 0] * k] for k in np.linspace(0, 1, 12)])
        car.add('interior:dash_low', tiles(net, True), both=True)
        edge = net[-1]
    car.add('interior:dash_low', tiles([edge, edge * [0, 1, 1] + [26.4, 0, 0]], True), both=True)
    car.add('interior:black', revolve([(0.14, 0.0), (0.14, 0.45), (0.34, 0.5), (0.36, 0.85), (0.3, 0.95), (0.0, 0.97)], ((26.3, 24.0, 26.5), (-1, 0, 0), (0, 1, 0)), 20), both=True)
    # The sill plates, punched with dots and the maker's name, which reads from outside on both sides. A
    # raised lip along their inner edge has the screws.
    sill = [(27.4, FLOOR), (27.5, 12.95), (27.62, 13.05), (28.55, 13.05), (28.7, 12.95), (28.75, 12.68), (28.9, 12.62), (33.4, 12.62), (33.6, 12.5), (33.6, 12.2)]
    car.add('interior:silver', tiles([np.array([(a, b, q) for a, b in sill]) for q in (-21.6, 23.6)]), both=True)
    around = np.linspace(0, 2 * math.pi, 10, endpoint=False)
    spots = np.array([(33.0 - 0.33 * i, -20.9 + 0.55 * j + 0.275 * (i % 2)) for i in range(9) for j in range(80)])
    disc = np.stack([0.14 * np.cos(around), np.zeros(10), 0.14 * np.sin(around)], 1)
    fan = np.array([[disc[0], disc[i], disc[i + 1]] for i in range(1, 9)])
    dots = (fan[None] + np.c_[spots[:, 0], np.full(len(spots), 12.632), spots[:, 1]][:, None, None]).reshape(-1, 3, 3)
    car.add('interior:mat', dots, both=True)
    for side in (1, -1):
        for i, ch in enumerate('STUDEBAKER'):
            at = np.array([side * 29.72, 12.625, 1.0 + side * 2.2 * (4.5 - i)])
            place = lambda u, v, h, at=at, side=side: at + np.outer(u, [0, 0, -side]) + np.outer(v, [-side, 0, 0]) + [0, h, 0]
            car.add('interior:mat', car.raised(figure(ch, 0.42, 1.25), 0.0, 0.01, place, step=9))
    for q in (-20.0, -11.0, -1.0, 9.0, 21.0):
        car.add('interior:chrome', blob((0.17, 0.07, 0.17), (28.1, 13.06, q), e=(1, 1), nu=12, nv=6), both=True)
    # The seam between the toe board's carpet and the floor's, piped.
    u = np.linspace(-26.2, 26.2, 120)
    run = 24.6 + 1.9 * np.clip(1 - (u / 11) ** 2, 0, 1)
    top, k = tunnel(u, run)
    low = np.interp(run, [-44, 24, 27, 38], [FLOOR, FLOOR, 12.6, 22.5])
    car.add('interior:carpet', tube(np.c_[u, low + np.maximum(top - low, 0) * k + 0.06, run], 0.15, 8))
    # Where the steering column goes through: a ribbed plate, and a rubber boot round the column.
    path = np.array([(33.0, 18.25), (37.3, 22.2), (37.72, 23.2), (37.8, 31.5)])
    grid = lambda u, h: np.c_[np.full(4, u), path[:, 1] + h * 0.6, path[:, 0] - h]
    u = np.linspace(6.6, 15.8, 130)
    car.add('interior:mat', tiles([grid(a, 0.12 + 0.07 * (i % 4 < 2) * (8 < i < 121)) for i, a in enumerate(u)]))
    foot = WHEEL + AXIS * 31.0
    car.add('interior:black', revolve([(2.6, 1.2), (2.55, 0.4), (2.2, -0.1), (2.0, -0.2), (1.62, -0.9)], (foot, AXIS, (1, 0, 0)), 40))


## The light panel in the door, and what follows it behind the door: (z, y).
DOOR_LIGHT = [(1.9, 39.5), (4.6, 32.0), (5.9, 28.5), (1.6, 27.1), (-8.4, 26.0), (-21.9, 24.6), (-21.9, 39.5)]
QUARTER_LIGHT = [(-22.6, 39.5), (-22.6, 24.5), (-52.0, 21.4), (-52.0, 39.5)]


def on_wall(z, y, off=0.0):
    z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
    return np.stack([wall(y) - off, y, z], -1)


def tuck(points, deep=0.12):
    """Points that would come through the body's skin, drawn back inside it."""
    p = np.array(points, float)
    q = p.reshape(-1, 3)
    for _ in range(6):
        out = shape.field(np.abs(q[:, 0]), q[:, 1], q[:, 2]) + deep
        k = np.flatnonzero(out > 0)
        if not len(k):
            break
        side = np.where(q[k, 0] < 0, -1.0, 1.0)
        way, rate = gradient(np.c_[np.maximum(np.abs(q[k, 0]), 0.06), q[k, 1:]])
        q[k] -= way * np.c_[side, np.ones((len(k), 2))] * (out[k] / np.maximum(rate, 0.3))[:, None]
    return q.reshape(p.shape)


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
        car.add(f'{node}:trim_main', tuck(a)[b], both=True)
        # The plain strip along the foot, with a seam over it.
        foot = [on_wall([z0, z1], q, o) for q, o in ((17.25, 0.25), (17.15, 0.55), (15, 0.6), (13.3, 0.45), (13.0, 0.0))]
        car.add(f'{node}:trim_main', tiles(foot), both=True)
        car.add(f'{node}:trim_main', *(tiles(tuck([on_wall(q, np.minimum(y, belt(q) - 0.4), k) for k in (-2.5, 0.0, 0.4)])) for q in (z0, z1)), both=True)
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
        car.add(f'{node}:chrome', tiles(tuck(rows) if node == 'door' else rows), both=True)
    # Armrests: a leaf, drawn down to a point at its front, on a light welt.
    for dz, dy, node in ((0.0, 0.0, 'door'), (-37.0, -1.95, 'interior')):
        z = 3.0 - 8.6 * (1 - np.cos(np.linspace(0, math.pi, 44))) / 2
        top = np.interp(z, [-5.6, -5.3, -4.4, -2.0, 0.5, 1.7, 2.6, 3.0], [29.45, 29.85, 30.0, 30.0, 29.8, 29.35, 28.75, 28.3])
        low = np.interp(z, [-5.6, -5.3, 3.0], [29.25, 28.9, 28.15])
        top, low = top + 0.13 * (z + 1.3), low + 0.13 * (z + 1.3)        # a little higher at its front
        reach = 2.75 * np.clip(1 - np.abs((z + 1.3) / 4.32) ** 3.2, 0, 1) ** 0.5
        t = np.linspace(-math.pi / 2, math.pi / 2, 25)
        bulge = lambda q, p: np.sign(q) * np.abs(q) ** p
        for key, a, b, more in (('trim_main', top, low + 0.16, 0.0), ('windlace', low + 0.2, low, 0.07)):
            mid, half = (a + b) / 2, np.maximum(a - b, 0.02) / 2
            rows = [np.c_[wall(mid) - 0.4 - (reach + more) * bulge(math.cos(q), 0.55), mid + dy + half * bulge(math.sin(q), 0.75), z + dz] for q in t]
            car.add(f'{node}:{key}', tiles(rows), both=True)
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
    car.add('interior:dash_low', tiles(tuck([[(q, FLOOR, 23.5), (q, 38.6, 23.5)] for q in (26.3, 30.0)])), both=True)
    y = np.linspace(12.6, 38.6, 30)
    car.add('interior:windlace', tube(np.c_[wall(y) + 0.1, y, np.full(30, 23.75)], 0.32, 8), both=True)


def shape_round(outline, r):
    p = Polygon(outline).buffer(-r, 24).buffer(r, 24)
    q = p.exterior
    return np.array([q.interpolate(k).coords[0] for k in np.arange(0, q.length, 0.3)])


def outward(outline):
    """Which way is out, at each point of a closed outline."""
    p = np.asarray(outline, float)
    along = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.stack([along[:, 1], -along[:, 0]], 1) / np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9)
    return n if shapely.geometry.polygon.LinearRing(p).is_ccw else -n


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


def cushion(car, x0, x1, profile, first, last, welt, sweep=0.0, r=2.4, pad=0.40, corners=((4.2, 4.2), (4.2, 4.2)), tuck=0.0, cut_up=None):
    """A seat's cushion: a closed side outline (z, y), pleated between the points nearest `first` and
    `last`. Its top rolls over to the ends. A welt runs along the front and, at the ends that show,
    dips along `welt`, (z, y). Its front is `sweep` farther back at the car's sides. Seen from above its
    front corners are round, as far across and as far back as `corners` has for each, and low down
    the ends that show draw in by `tuck`. `cut_up`, by distance from the car's middle, is how much
    higher the front's lower edge is there."""
    ring = Polygon(profile).buffer(-r - 1.5, 24).buffer(r + 1.5, 24).exterior         # rounder than its ends roll, or they would pinch
    ring = np.array([ring.interpolate(k, True).coords[0] for k in np.linspace(0, 1, 150)[:-1]])
    for _ in range(14):
        ring = (np.roll(ring, 1, 0) + 2 * ring + np.roll(ring, -1, 0)) / 4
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
    fore = np.clip(out[:, 0], 0, 1)
    high = np.clip((ring[:, 1] - ring[:, 1].min() - 0.8) / 3.0, 0, 1) * np.array(out[:, 1] > -0.5) * (1 - 0.6 * fore * fore * (3 - 2 * fore))
    low, deep = ring[:, 0].min(), np.ptp(ring[:, 0])
    def back(x, z):
        q = np.clip((z - low) / deep, 0, 1)
        round_off = 0.0
        for off, (across, along) in ((x - x0, corners[0]), (x1 - x, corners[1])):
            round_off = round_off + along * (1 - math.sqrt(max(0.0, 1 - max(0.0, 1 - off / across) ** 2)))
        return sweep * (np.abs(x) / 25.0) ** 3 * q + round_off * q * q
    turn = 1 - np.cos(np.linspace(0, math.pi / 2, 18))
    xs = np.unique(np.round(np.r_[columns(x0, x1, PITCH, r), x0 + corners[0][0] * turn, x1 - corners[1][0] * turn], 3))
    drawn = lambda x, y: -np.sign(x) * tuck * np.clip((np.abs(x) - 20.0) / 5.2, 0, 1) * np.clip((18.5 - y) / 5.0, 0, 1) ** 1.4
    rows = []
    for x in xs:
        end = min(x - x0, x1 - x)
        p = ring - out * (edge_round(end, r) * high)[:, None]
        # The last seam is well in from the end, and the leather is plain from there on.
        plain = (math.ceil((x0 + 1.4) / PITCH) - 0.5) * PITCH > x or x > (math.floor((x1 - 1.4) / PITCH) + 0.5) * PITCH
        p = p + out * ((0.0 if plain else pleats(x, PITCH, pad)) * fade)[:, None]
        up = 0 if cut_up is None else cut_up(abs(x)) * np.clip((19.5 - p[:, 1]) / 6.4, 0, 1) ** 1.3 * eased_step(p[:, 0] / 5.0)
        rows.append(np.c_[x + drawn(x, p[:, 1]), p[:, 1] + up, p[:, 0] - back(x, p[:, 0])])
    rows = np.array(rows)
    car.add('interior:trim_main', tiles(rows, True))
    nets = []
    for g, way in ((rows[0], -1), (rows[-1], 1)):
        x = x0 if way < 0 else x1
        face = Polygon(g[:, [2, 1]]).buffer(0)          # without the folds a tight corner leaves in it
        face = max(getattr(face, 'geoms', [face]), key=lambda q: q.area)
        edge, mid = np.array(face.exterior.coords)[:-1], np.array(face.centroid.coords[0])
        way = np.sort(np.arctan2(*(edge - mid).T))      # its points in turn round the middle, no two on nearly the same ray
        edge = edge[np.argsort(np.arctan2(*(edge - mid).T))][np.diff(way, append=way[0] + 2 * math.pi) > 0.004]
        net = np.array([np.c_[np.zeros(len(edge)), (mid + (edge - mid) * k)[:, ::-1]] for k in np.linspace(1, 0, 16)])
        net[..., 0] = x + drawn(x, net[..., 1])
        if np.cross(net[5, 1] - net[5, 0], net[6, 0] - net[5, 0])[0] * x < 0:
            net = net[:, ::-1]          # facing outward
        car.add('interior:trim_main', tiles(net, True))
        nets.append(np.concatenate([net, net[:, :1]], 1))
    # The welt, along the front and down round the ends at the doors.
    front = min((i0, i1), key=lambda i: -ring[i, 0])
    lip = rows[:, front] + [0, 0, 0.05]
    line_z, line_y = np.array(sorted(welt)).T
    for i, x in enumerate(xs):          # round a corner at a door it follows the same line down
        if abs(x) < 20 or min(x - x0, x1 - x) > corners[0][0]:
            continue
        g = rows[i][np.arange(front - 45, front + 45) % n]
        over = g[:, 1] - np.interp(g[:, 2], line_z, line_y)
        cross = [q for q in range(len(g) - 1) if over[q] * over[q + 1] <= 0 and g[q, 2] > rows[i][:, 2].mean()]
        if cross:
            j = max(cross, key=lambda q: g[q, 2])
            t = over[j] / (over[j] - over[j + 1])
            lip[i] = g[j] * (1 - t) + g[j + 1] * t + [0.05 * np.sign(x), 0, 0.03]
    for x, way in ((x0, -1), (x1, 1)):
        if abs(x) < 20:
            continue
        end = lip[0 if way < 0 else -1]
        rest = [q for q in welt if q[0] < end[2] - 0.5]
        dip = shape.dense(np.vstack([[(end[2], end[1])], rest]), 40)
        dip = np.c_[np.full(40, x + 0.04 * way), dip[:, 1], dip[:, 0]]
        lip = np.vstack([dip[:0:-1], lip]) if way < 0 else np.vstack([lip, dip[1:]])
    lip = shape.dense(lip, 400)
    for _ in range(60):
        lip[1:-1] = (lip[:-2] + 2 * lip[1:-1] + lip[2:]) / 4
    turn = np.abs(lip[:, 0]) > 19           # smoothing drew it into the leather round the corners
    lip[turn] += (skin([np.concatenate([rows, rows[:, :1]], 1), *nets])(lip[turn], 0.05) - lip[turn]) * eased_step((np.abs(lip[turn, :1]) - 19) / 2)
    car.add('interior:trim_main', tube(lip, 0.13, 8))


def swelled(x, y, x0, x1, front, side, full=2.6):
    """A seat back's face: full in the middle, falling away to the stitching at its sides."""
    u = np.clip(np.abs((x - (x0 + x1) / 2) / ((x1 - x0) / 2)), 0, 1)
    return front(y) + (side(y) - front(y)) * u ** full


def rolled(x, y, top, lip, x0, x1, front, side, roll):
    """A seat back's face that goes round into its sides without an edge, the stitching sitting part
    way round the curve, and rolls back over the top. side(y) is the z of the stitching; `top` is the
    top's y at each x and `lip` the z its roll reaches there. `roll`: how tight the swell is, how far in the sides' roll reaches and how
    deep it is, and how far down the top's reaches in the middle and at the ends."""
    full, wide, deep, middle, ends = roll
    w = np.clip((x - (x0 + x1) / 2) / ((x1 - x0) / 2), -1, 1)
    k = 1 - 0.18                    # the roll stops short of square, and the side goes on with it
    q = 1 - np.clip(np.minimum(x - x0, x1 - x) / wide, 0, 1)
    turn = 1 - (1 - np.sqrt(1 - (k * q) ** 2)) / (1 - math.sqrt(1 - k * k))

    def plain(y):
        s = side(y)
        more = front(y) - s - deep
        up, down = 0.5 * (more + np.sqrt(more ** 2 + 0.2)), 0.5 * (more - np.sqrt(more ** 2 + 0.2))
        return s + deep * turn + up * (1 - np.abs(w) ** full) + down * (1 - np.abs(w) ** 2.4) ** 2
    reach = middle + (ends - middle) * w ** 4
    return plain(y) - (plain(top) - lip) * eased(np.maximum(top - y, 0) / reach)


CORNER = 2.6                    # how square the seat backs' upper corners are, as in eased()


def plump(xs, k, x0, x1, top, front, side, rear, corner, roll, foot=17.2):
    """A front seat back as grids: x, y, the z of its face and of its back, and how far below the
    top each point is, and x for the back, which is a little wider. Face and back meet in one round
    over the top. `roll` is as in rolled(), then
    how far ahead of the back the top's highest line is, how far down the back's round reaches, how much
    of the way to the back that line goes by the ends, and how much farther down the round reaches there."""
    ends = np.minimum(xs - x0, x1 - xs)
    high = np.full_like(xs, top)
    for off, c in ((xs - x0, corner[0]), (x1 - xs, corner[1])):
        high = np.minimum(high, top - c * eased(off / c, CORNER))
    # Its foot is rounded too.
    low = foot + 1.3 * (1 - np.sqrt(np.clip(1 - np.clip(1 - ends / 1.3, 0, 1) ** 2, 0, 1)))
    y = low[None] + (high - low)[None] * k[:, None]
    x = np.broadcast_to(xs, y.shape)
    crown = np.maximum(top - y, 0)
    *roll, ahead, down, sweep, gentle = roll
    far = np.clip(np.abs(x - (x0 + x1) / 2) / ((x1 - x0) / 2), 0, 1)        # the ends come down more gently
    lip = rear(top) + ahead * (1 - sweep * far ** 4)
    at = rolled(x, y, np.full_like(y, top), lip, x0, x1, front, side, roll)
    over = eased(crown / (down + gentle * far ** 4))
    behind = rear(y) + (lip - rear(y)) * over + edge_round(np.minimum(np.broadcast_to(ends, y.shape), np.broadcast_to(high, y.shape) - y), 0.9) * (1 - over)
    return x, y, at, behind, crown, x + 0.3 * girth(x, y, at - behind, x0, x1)


def hollowed(at, e, depth, reach=5.4):
    """A seat back's face with a panel let into it: `e` is how far inside the panel a point is. The
    leather round it comes down to `depth` over `reach`."""
    t = -e / reach
    return depth + (at - depth) * eased_step(t)


def skin(grids):
    """A surface made of grids, as a function that puts points onto it, so far above it. Each grid's normals point
    the way its tiles() do."""
    v = np.concatenate([g.reshape(-1, 3) for g in grids])
    sizes = np.cumsum([0] + [g.shape[0] * g.shape[1] for g in grids])
    t = np.concatenate([mesh_of(g)[1] + n for g, n in zip(grids, sizes)])
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    _, at = np.unique(np.round(v * 2e3).astype(np.int64), axis=0, return_inverse=True)
    at = at.reshape(-1)
    n = np.stack([sum(np.bincount(at[t[:, i]], face[:, k], at.max() + 1) for i in range(3)) for k in range(3)], 1)[at]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    tree = cKDTree(v)

    def lay(points, off=0.0):
        d, k = tree.query(points, 6)
        w = 1 / (d + 0.01) ** 2
        w = (w / w.sum(-1, keepdims=True))[..., None]
        normal = (n[k] * w).sum(-2)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        gap = (((points[..., None, :] - v[k]) * n[k]).sum(-1, keepdims=True) * w).sum(-2)
        return points + (off - gap) * normal
    return lay


def softened(grids, amount, much):
    """Grids that meet at their edges, rounded off together: about `amount` (in square inches) where much(points) is 1
    and not at all where it is 0. Also a function that moves points lying on them along."""
    sizes = np.cumsum([0] + [g.shape[0] * g.shape[1] for g in grids])
    _, first, at = np.unique(np.round(np.concatenate([g.reshape(-1, 3) for g in grids]) * 2e3).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v = np.concatenate([g.reshape(-1, 3) for g in grids])[first]
    at = at.reshape(-1)
    t = at[np.concatenate([mesh_of(g)[1] + n for g, n in zip(grids, sizes)])]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    area = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
    n = len(v)
    mass = sum(np.bincount(t[:, i], area / 3, n) for i in range(3)) + 1e-7
    stiff = coo_matrix((n, n))
    for i in range(3):
        a, b, c = t[:, i], t[:, (i + 1) % 3], t[:, (i + 2) % 3]
        pull = np.clip(((v[b] - v[a]) * (v[c] - v[a])).sum(1) / (2 * area + 1e-9), 0.02, 40) / 2
        stiff = stiff + coo_matrix((np.r_[-pull, -pull, pull, pull], (np.r_[b, c, b, c], np.r_[c, b, b, c])), (n, n))
    new = splu((diags(mass) + diags(amount * much(v)) @ stiff).tocsc()).solve(mass[:, None] * v)
    tree, moved = cKDTree(v), new - v

    def along(p):
        d, k = tree.query(p, 4)
        w = 1 / (d + 1e-3)
        return p + (moved[k] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
    return [new[at[i:j]].reshape(g.shape) for g, i, j in zip(grids, sizes[:-1], sizes[1:])], along


def girth(x, y, thick, x0, x1):
    """How much of its full bulge a seat back's side has: all of it at the door, less by the frame at
    the foot and where the two backs all but touch, and none in the middle or where it is thin."""
    way = np.clip(1 - (x1 - x) / 3, 0, 1) ** 2 - np.clip(1 - (x - x0) / 3, 0, 1) ** 2
    thick = np.clip(thick / 4.5, 0, 1)
    return way * np.where(np.abs(x) < 6, 0.25, 1.0) * (0.5 + 0.5 * eased_step((y - 25) / 9)) * thick * thick * (3 - 2 * thick)


def puffed(a, b, groove, x0, x1, high=1.0):
    """The seat back's side between its face's rim `a` and its back's rim `b`: a pillow as far as the
    `groove`, that much of the way back, and then a plain band that goes on round into the back. A
    function of how far back, 0 to 1."""
    full = girth(a[:, 0], a[:, 1], a[:, 2] - b[:, 2], x0, x1)

    def at(q):
        q = np.broadcast_to(np.asarray(q, float), (len(a),))
        pillow = np.sin(math.pi * np.clip(q / groove, 0, 1)) ** 0.8
        nick = np.exp(-np.abs(q - groove) * np.maximum(a[:, 2] - b[:, 2], 0.3) / 0.07) * np.clip(np.minimum(q, 1 - q) / 0.06, 0, 1)        # none at the edges, or they would tear
        out = full * (0.3 * (np.sin(math.pi / 2 * q) - q) + 0.65 * high * pillow) - 0.16 * np.sign(full) * np.minimum(np.abs(full) * 3, 1) * nick
        return a + (b - a) * q[:, None] + out[:, None] * [1.0, 0, 0]
    return at


def backrest(car, x0, x1, top, front, side, rear, corner, insert=None, plain=0.4, foot=17.2, r=0.5, welt=None, over=2.2, full=2.6, roll=None, high=1.0, seams=(0.0, PITCH), depth=None):
    """A seat back, boxed: front(y), side(y) and rear(y) are the z of its face's middle, of the
    stitching down its sides and of its back; `corner` the radii of its upper corners. The pleats
    fill `insert`, an outline in (x, y), or run over the top but for a `plain` border inboard. With `roll`, as in plump(), the face goes round into
    the sides and over the top without an edge, and the sides puff out `high` either side of the welt. `seams` are where a pleat's seam
    is and how far apart they are, and `depth` the z of the insert, if it is let in."""
    first, pitch = seams
    xs = columns(x0 - first, x1 - first, pitch, 1.4) + first
    if roll is not None:
        turn = 4.0 * (1 - np.cos(np.linspace(0, math.pi / 2, 26)))
        climb = 1 - (1 - np.linspace(0.02, 1, 34) ** CORNER) ** (1 / CORNER)        # evenly up the round of a corner
        xs = np.unique(np.round(np.r_[xs, x0 + turn, x1 - turn, x0 + corner[0] * climb, x1 - corner[1] * climb], 5))
    if insert is not None:
        xs = np.unique(np.round(np.r_[xs, np.arange(x0 + 1.5, x1 - 1.5, 0.11)], 4))

    def skyline(x):
        y = np.full_like(x, top)
        for a, sign, c in ((x0, 1, corner[0]), (x1, -1, corner[1])):
            d = np.clip(sign * (x - a), 0, c)
            y = np.minimum(y, top - (c - np.sqrt(np.clip(c * c - (c - d) ** 2, 0, None))))
        return y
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
    crown = np.maximum(top - y, 0)
    if roll is not None:
        k = np.r_[np.linspace(0, 0.85, 200 if insert is not None else 60), 0.85 + 0.15 * np.sin(np.linspace(0, math.pi / 2, 26))[1:]]
        x, y, at, behind, crown, wider = plump(xs, k, x0, x1, top, front, side, rear, corner, roll, foot)
    soft = pleats(x - first, pitch, 0.40)
    if insert is None:
        clear = d if roll is None else (x - x0 if abs(x0) < abs(x1) else x1 - x) - plain
        soft = soft * np.clip(np.minimum(x - x0, x1 - x) / 0.7, 0, 1) * np.clip(clear / 0.8, 0, 1)
    else:
        e = inside(x, y, insert)
        if depth is not None:
            at = hollowed(at, e, depth(y))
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
    rim = lambda g: np.concatenate([g[:, 0], g[-1, 1:], g[::-1, -1][1:]])
    a, b = rim(face), rim(tail)
    if roll is None:
        car.add('interior:trim_main', tiles(face), tiles(tail[:, ::-1]))
        bulge = np.zeros_like(a)
        bulge[:, 0] = np.clip(1 - (x1 - a[:, 0]) / 3, 0, 1) ** 2 - np.clip(1 - (a[:, 0] - x0) / 3, 0, 1) ** 2
        strip = lambda q: a * (1 - q) + b * q + 0.18 * np.sin(math.pi * q) * bulge
        car.add('interior:trim_main', tiles([strip(q) for q in np.linspace(0, 1, 7)]))
        return
    q = welt(a[:, 1])
    strip = puffed(a, b, q, x0, x1, high)
    grids = [face, tail[:, ::-1], np.array([strip(q * t) for t in 1 - np.linspace(1, 0, 23) ** 1.7] + [strip(q + (1 - q) * t) for t in np.linspace(0, 1, 16)[1:] ** 1.7])]
    # Round off where the face turns into the sides, but not its pleats over the top, nor the groove.
    edge, nick = cKDTree(a), cKDTree(strip(q))

    def much(p):
        d, k = edge.query(p)
        in_from = np.minimum(a[k, 0] - x0 - corner[0], x1 - corner[1] - a[k, 0])
        return eased_step(1.3 - d / 1.5) * eased_step(1 - in_from / 1.5) * eased_step(nick.query(p)[0] / 0.5)
    grids, carried = softened(grids, 0.2, much)
    car.add('interior:trim_main', *(tiles(g) for g in grids))
    lay = skin(grids)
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
        near = sign * (a[:, 0] - x) < min(c - 0.3, 3.0 if insert is None else 3.6)
        for gap, key, size, dash in ((0.0, 'interior:trim_main', 0.03, 0.2), (0.035, 'interior:thread', 0.018, 0.11)):
            over_top = np.clip(1 - (a[:, 2] - b[:, 2]) / 2.2, 0, 1)
            run = strip(np.clip(gap + (q - gap) * over_top ** 2, 0, 1))[near]
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))]
            put = lambda k: lay(carried(np.stack([np.interp(k, s, run[:, i]) for i in range(3)], -1)), 0.008)
            for t in np.arange(0.2, s[-1] - 0.3, 0.2):
                car.add(key, tube(put(np.linspace(t, t + dash, 3)), size, 5))


# The driver's pleated panel: half its outline, out from its middle. It lies nearly flat, at PANEL_DEPTH,
# down in a hollow in the leather round it.
def bend(*points):
    """line(), but with no sudden change in how it curves, which would show as a band on shiny leather."""
    y, v = np.array(points).T
    f = CubicSpline(y, v, bc_type='natural')
    return lambda t: f(np.clip(t, y[0], y[-1]))


PANEL_X = 14.5
ARCH = [(0, 35.85), (2.07, 35.7), (3.3, 35.4), (4.3, 34.8), (5.0, 33.8), (5.35, 32.5), (5.5, 30.5), (5.55, 28), (5.65, 25), (5.9, 22), (6.2, 18), (6.5, 8)]
PANEL_DEPTH = bend((17, -8.0), (20, -8.5), (22.6, -8.85), (25, -9.4), (28.7, -10.4), (31.5, -11.25), (34.1, -12.2), (35.4, -12.8), (40, -15))
ROLL = (3.26, 3.40, 0.87, 1.80, 3.58, 2.24, 1.87, 1.12, 1.56)
DRIVER_SEAMS = (PANEL_X, 2.07)
BACK_TOP, BACK_CORNERS = 39.85, (4.0, 4.5)
BACK_FRONT = bend((17, -4.88), (22, -5.71), (26, -6.73), (30, -8.07), (34, -9.72), (37, -11.60), (40.3, -13.60))
DRIVER_FRONT = bend((17, -5.90), (22, -5.95), (26, -6.45), (30, -8.05), (34, -10.25), (37, -11.80), (40.3, -12.48))
BACK_SIDE = bend((17, -8.67), (22, -9.04), (26, -9.64), (30, -10.63), (34, -11.71), (37, -12.93), (40.3, -14.31))
BACK_REAR = bend((17, -14.20), (22, -15.05), (26, -15.85), (30, -16.57), (34, -17.17), (37, -17.60), (40.3, -18.39))
BACK_WELT = bend((20, 0.55), (30, 0.82), (40, 0.85))


def seats(car):
    # The front seat: one cushion, two backs that fold.
    cushion(car, -25.2, 25.2, [(-10, 13.7), (0, 13.2), (4.4, 13.1), (7.2, 14.1), (9.2, 16.2), (10.5, 18.6), (11.1, 21), (11.4, 23.6), (11.0, 25.3), (9.4, 26.35), (6.5, 26.6), (2, 25.9), (-3, 24.3), (-8, 22.4), (-10, 21)],
            (11.3, 24.2), (-9, 22), [(11.3, 24.2), (9.6, 23.2), (8.0, 21.0), (5.7, 19.3), (0.4, 17.9), (-6.0, 17.1), (-9.9, 17.1)], sweep=0.4, tuck=0.9, cut_up=line((0, 3.4), (4, 3.2), (7, 2.5), (13, 2.3), (19.5, 0), (26, 0)))
    # The driver's is pleated under an arch, with plain leather round it; the passenger's right over the top.
    arch = np.array([(PANEL_X + u, y) for u, y in ARCH] + [(PANEL_X - u, y) for u, y in ARCH[:0:-1]])
    arch = shape_round(arch, 1.0)
    for _ in range(6):
        arch = (np.roll(arch, 1, 0) + 2 * arch + np.roll(arch, -1, 0)) / 4
    backrest(car, 4.25, 24.7, BACK_TOP, DRIVER_FRONT, BACK_SIDE, BACK_REAR, BACK_CORNERS, arch, welt=BACK_WELT, roll=ROLL, seams=DRIVER_SEAMS, depth=PANEL_DEPTH)
    backrest(car, -24.7, 2.7, BACK_TOP, BACK_FRONT, BACK_SIDE, BACK_REAR, BACK_CORNERS[::-1], plain=0.9, welt=BACK_WELT, roll=ROLL)
    # The frame is a painted plate that runs under the cushion, clear of its side, and comes up flat against the
    # back's, its top edge curled over, with a screw in its face and two in its rear edge.
    plate = [(-10.6, 18.7), (-12.2, 21.3), (-13.5, 24.75), (-14.2, 27.1), (-14.65, 28.1), (-15.25, 28.9), (-15.9, 29.3), (-16.05, 29.0), (-15.95, 27.8), (-15.7, 26.7), (-15.3, 24.35), (-14.85, 21.8), (-14.2, 19.1), (-13.55, 17.0), (-12.5, 15.6),
             (-8.9, 13.2), (-4.4, 11.8), (-1.1, 12.2), (-0.3, 14.2), (-0.9, 15.6), (-4.0, 16.4), (-7.6, 17.0), (-9.3, 17.6)]
    plate = shape_round(Polygon(plate).buffer(0.5, 24).buffer(-0.5, 24).exterior.coords, 0.5)
    stand = lambda y: 24.96 + 0.76 * (1 - eased_step((np.asarray(y) - 16.5) / 5.0))
    place = lambda u, v, h: np.stack([stand(v) + 0.06 + h, v, u], 1)
    levels = np.r_[11, np.arange(16.4, 21.8, 0.35), 30]         # in bands, so that it can bend
    bands = [Polygon(plate).intersection(box(-20, lo, 2, hi)) for lo, hi in zip(levels[:-1], levels[1:])]
    bands = MultiPolygon([q for b in bands for q in getattr(b, 'geoms', [b]) if q.area > 1e-6])
    for s in (1, -1):
        car.add('interior:trim_main', car.raised(bands, 0.0, s * 0.06, place, step=0.6), both=True)
    curl = plate[(plate[:, 1] > np.interp(plate[:, 0], [-12, -0.9], [17.5, 15.0])) & (plate[:, 0] > np.interp(plate[:, 1], [17, 22, 29], [-12.5, -13.4, -15.8]))]
    curl = curl[np.argsort(-curl[:, 0])]
    car.add('interior:trim_main', tube(shape.dense(np.c_[stand(curl[:, 1]) + 0.06, curl[:, 1], curl[:, 0]], 90), 0.1, 8), both=True)
    for y, z, off, way in ((14.3, -5.1, 0.12, (1, 0, 0)), (27.1, -15.72, 0.06, (0, 0.2, -1)), (20.9, -14.6, 0.06, (0, 0.2, -1))):
        car.add('interior:trim_main', revolve([(0.24, 0.0), (0.22, 0.08), (0.12, 0.13), (0.0, 0.14)], ((float(stand(y)) + off, y, z), way, (0, 1, 0)), 16), both=True)
    # What it stands on: two tracks, with the floor showing between.
    for u in (21.0, 6.5):
        car.add('interior:black', prism([(3.5, 11.3), (3.5, 12.3), (1.5, 13.4), (-13.5, 13.9), (-13.5, 11.3)], u - 0.7, u + 0.7, ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0))), both=True)
    car.add('interior:trim_main', prism([(-9.5, 13.6), (-13.4, 13.6), (-13.4, 18), (-9.5, 18)], -24.3, 24.3, ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0))))
    # The back seat: two cushions, one back, and the armrest between with its ashtray.
    side = [(-43, 13), (-30, 12.6), (-25.6, 12.6), (-24.4, 13.6), (-23.8, 17), (-23.6, 20.6), (-24.0, 22.2), (-25.6, 23.2), (-28.5, 23.5), (-33, 22.9), (-38, 21.8), (-43, 20.6)]
    for a, b in ((4.0, 26.3), (-26.3, -4.0)):
        cushion(car, a, b, side, (-23.7, 21.2), (-42, 20.8), [(-23.6, 21.2), (-24.6, 20.6), (-25.7, 19.6), (-26.9, 18.5), (-31, 16.8), (-38, 16.0)], sweep=0.8, r=1.7, corners=((2.6, 2.8), (2.6, 2.8)))
    front = line((14, -40.5), (20, -40.6), (24, -41.2), (28, -42.4), (32, -44.0), (36, -46.6), (38.8, -49.6))
    rear = line((14, -46), (24, -48), (34, -52), (38.8, -53.4))
    backrest(car, -26.4, 26.4, 38.8, front, lambda y: front(y) - 0.9, rear, (3.2, 3.2), foot=16.5, r=1.4)
    # A pedestal rises from a step, which has the ashtray in it, in one curve to the pad on top.
    body = [(-43, 13), (-25.0, 13), (-24.5, 14), (-24.5, 18.4), (-25.2, 19.2), (-28.6, 19.7), (-30.2, 20.3), (-31.4, 21.5), (-32.0, 23.0), (-32.2, 25.0), (-43, 25.0)]
    body = shape_round(body, 0.5)
    place = lambda u, v, h: np.stack([np.full(len(u), h), v, u], 1)
    for s in (1, -1):
        car.add('interior:trim_main', car.raised(Polygon(body).buffer(-0.35), 0.0, 3.85 * s, place, step=2.0))
    ring = lambda inset, x: np.c_[np.full(len(body), x), (np.array(body) - inset * outward(body))[:, ::-1]]
    car.add('interior:trim_main', tiles([ring(0.35 * (1 - math.cos(q)), side * (3.5 + 0.35 * math.sin(q))) for side, run in ((-1, np.linspace(math.pi / 2, 0, 7)), (1, np.linspace(0, math.pi / 2, 7))) for q in run], True))
    for side in (1, -1):        # stitched down the edges of the front
        seam = np.array([q for q in body if -33 < q[0] < -24.6 and q[1] > 14.5])
        car.add('interior:trim_main', tube(np.c_[np.full(len(seam), 3.55 * side), seam[:, 1] + 0.01, seam[:, 0] + 0.01], 0.055, 6))
    # The pad: flat on top, its front edge rolled under, overhanging all round.
    pad = [(-44, 24.5), (-32.5, 24.3), (-30.6, 24.5), (-29.7, 25.3), (-29.6, 26.2), (-30.2, 27.1), (-31.4, 27.55), (-36, 27.85), (-44, 28.3)]
    pad = shape_round(pad, 0.5)
    ring = lambda inset, x: np.c_[np.full(len(pad), x), (np.array(pad) - inset * outward(pad))[:, ::-1]]
    bend = np.linspace(0, math.pi / 2, 9)
    ends = [(0.75 * (1 - math.cos(q)), 3.75 + 0.75 * math.sin(q)) for q in bend]
    plan = lambda x, g: np.c_[g[:, 0], g[:, 1], g[:, 2] - 0.9 * np.clip((abs(x) - 2.2) / 2.3, 0, 1) ** 2 * np.clip((g[:, 2] + 34) / 4, 0, 1)]
    stops = [(a, -x) for a, x in ends[::-1]] + [(0.0, x) for x in np.linspace(-3.4, 3.4, 12)] + ends
    net = np.array([plan(x, ring(a, x)) for a, x in stops])
    net[..., 1] += 0.16 * (1 - (net[..., 0] / 4.5) ** 2) * (net[..., 1] > 26)
    car.add('interior:trim_main', tiles(net, True))
    for g, s in ((net[0], -1), (net[-1], 1)):
        mid = np.array([g[0, 0], 26.1, -37.0])
        car.add('interior:trim_main', tiles([mid + (g - mid) * k for k in np.linspace(1, 0, 8)], True))
        top = net[3 if s < 0 else -4]
        top = top[(top[:, 1] > 26.2) & (top[:, 2] > -43)]
        top = top[np.argsort(top[:, 2])]
        car.add('interior:trim_main', tube(top + [0, 0.01, 0], 0.05, 6))
    lie = np.array([0, 0.145, -0.989])          # up the step, toward the pedestal
    tray, frame = (0, 19.47, -26.85), ((1, 0, 0), tuple(lie), (0, 0.989, 0.145))
    car.add('interior:chrome', prism(rounded_rect(4.6, 2.9, 0.35), -0.2, 0.16, (tray, *frame)))
    car.add('interior:groove', prism(rounded_rect(4.1, 2.4, 0.25), 0.1, 0.165, (tray, *frame)))
    car.add('interior:chrome', prism(rounded_rect(3.8, 2.1, 0.2), 0.1, 0.22, (tray, *frame)))
    place = lambda u, v, h: np.array(tray) + np.outer(u, [1, 0, 0]) + np.outer(v, lie) + h * np.array(frame[2])
    vee = Polygon([(0, -0.5), (0.3, 0.0), (1.05, 0.5), (0.25, 0.22), (0, 0.0), (-0.25, 0.22), (-1.05, 0.5), (-0.3, 0.0)])
    car.add('interior:groove', car.raised(vee.buffer(0.05), 0.22, 0.225, place, step=9))
    car.add('interior:chrome', car.raised(vee, 0.22, 0.30, place, step=9))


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
    car.add('interior:garnish', tiles(tuck([g + [0, a, b] for a, b in ((0.05, -1.75), (0.26, -1.7), (0.36, -1.5), (0.52, -0.2), (0.85, 0.25), (0.8, 0.6))])))
    for u in np.linspace(-22, 22, 9):
        q = np.array([np.interp(u, x, g[:, i]) for i in range(3)])
        car.add('interior:chrome', blob((0.15, 0.06, 0.15), q + [0, 0.46, -0.95], e=(1, 1), nu=10, nv=6))
    # Below the strip: the lower panel, which turns under along its foot.
    slope = lambda v: 20.65 + 0.85 * (37.5 - v)         # it leans back toward the firewall
    lower = [(37.7, 20.7), (37.5, 20.66), *((v, slope(v)) for v in (36.8, 36, 35, 34, 33.4)), (33.15, 24.45), (33.05, 24.75), (33.2, 25.2), (34.0, 26.0)]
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
    name = car.script('Studebaker', 0.40, 4.8, 0.03)
    name = shapely.affinity.scale(name, 4.8 / (name.bounds[2] - name.bounds[0]), 1.0, origin=(0, 0))
    car.add('interior:gold', car.raised(shapely.affinity.translate(name, 0, -0.18), 0.0, 0.02, follow(11.75)))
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
    # Its figures, where the photo has them along the dial.
    for word, u, v in (('5', 168, 112), ('4', 205, 137), ('6', 281, 112), ('7', 357, 110), ('8', 445, 109), ('10', 526, 109), ('12', 610, 109), ('14', 693, 110), ('16', 772, 108)):
        k = 5.1 / 920
        car.add('interior:white', car.raised(shapely.affinity.translate(shapely.affinity.scale(traced('radio ' + word), 182 * k, 182 * k, origin=(0, 0)), (u - 460) * k, (122 - v) * k), 0.02, 0.03, place, step=9))
    for u, v in ((189, 189), (302, 187), (401, 185), (465, 183), (552, 181), (613, 180), (667, 179), (759, 177)):
        car.add('interior:white', revolve([(0.03, 0.03), (0.0, 0.03)], (face(-2.74 - (u - 460) * 5.1 / 920, mid + (122 - v) * 5.1 / 920), out, (1, 0, 0)), 10))
    for i, ch in enumerate('TUNING'):
        car.add('interior:white', car.raised(shapely.affinity.translate(figure(ch, 0.1, 0.8), 2.08, 0.32 - 0.137 * i), 0.02, 0.03, place, step=9))
    for i, word in enumerate(('HI', 'M', 'LO')):
        car.add('interior:white', car.raised(shapely.affinity.translate(lettering(word, 0.12), -1.95, 0.32 - 0.32 * i), 0.02, 0.03, place, step=9))
    for y in (-0.455, -0.505, -0.55):
        car.add('interior:white', car.raised(Polygon([(-1.62, y), (1.86, y), (1.86, y + 0.018), (-1.62, y + 0.018)]), 0.02, 0.03, place, step=9))
    car.add('interior:lit_red', car.raised(Polygon([(-0.73, -0.36), (-0.69, -0.36), (-0.69, -0.16), (-0.73, -0.16)]).union(shapely.Point(-0.71, -0.37).buffer(0.07)), 0.03, 0.045, place, step=9))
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
    # The speaker's grille: fine bright beads in rows, dark between them.
    spot = lambda u, v: np.array([u, v, slope(v) + bow(u)])
    down = np.array([0.0, -0.85, -1.0]) / math.hypot(0.85, 1)
    corners = [(0.85, 35.75), (-6.8, 35.75), (-6.8, 33.25), (0.85, 33.25)]
    edge = np.array([spot(*c) for c in corners])
    car.add('interior:black', np.array([[edge[0], edge[1], edge[2]], [edge[0], edge[2], edge[3]]]) + 0.02 * down)
    car.add('interior:dash_low', tube(np.vstack([edge, edge[:1]]), 0.06, 6))
    beads = []
    for i in range(27):
        for j in range(63):
            c = spot(0.85 - 7.65 * (j + 0.5) / 63, 35.75 - 2.5 * (i + 0.5) / 27) + 0.02 * down
            a = [c + 0.036 * np.array([p, 0, 0]) + 0.036 * q * np.array([0, 1, -0.85]) / 1.312 for p, q in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            beads += [[a[k], a[(k + 1) % 4], c + 0.04 * down] for k in range(4)]
    car.add('interior:ribbed', np.array(beads))
    # The ashtray beside it, sunk in a rounded recess, and the glove box's door with its lock.
    place = upright(spot(-9.68, 34.72), down)
    well = Polygon(rounded_rect(3.5, 2.55, 0.35, 6))
    car.add('interior:black', car.raised(well.difference(well.buffer(-0.1)), 0.0, 0.015, place))
    car.add('interior:dash_low', car.raised(well.buffer(-0.1), 0.0, 0.03, place), car.raised(Polygon(rounded_rect(2.9, 1.75, 0.18, 5)).buffer(0), 0.0, 0.16, place))
    car.add('interior:black', car.raised(Polygon(rounded_rect(3.0, 1.85, 0.2, 5)), 0.0, 0.04, place))
    for u in (-12.45, -24.3):
        v = np.linspace(STRIP[0], 33.15, 8)
        car.add('interior:black', tiles([np.array([spot(u + d, q) + 0.03 * down for q in v]) for d in (0.035, -0.035)]))
    # A cable's knob, on a bent rod under the dash.
    car.add('interior:chrome', tube(shape.dense(np.array([(-8.6, 33.5, 25.6), (-9.8, 33.15, 24.9), (-10.5, 33.05, 24.6), (-10.55, 32.5, 24.5)]), 16), 0.08, 8))
    car.add('interior:pod', revolve([(0.0, -0.1), (0.2, -0.08), (0.24, 0.1), (0.34, 0.95), (0.3, 1.15), (0.0, 1.22)], ((-10.55, 32.6, 24.5), (0, -1, 0), (1, 0, 0)), 18))
    at = (face(-17.9, mid), out, (1, 0, 0))
    car.add('interior:chrome', revolve([(0.62, 0.0), (0.60, 0.16), (0.52, 0.2), (0.46, 0.08)], at, 32), revolve([(0.27, 0.05), (0.26, 0.24), (0.0, 0.25)], at, 24))
    car.add('interior:amber', revolve([(0.47, 0.09), (0.25, 0.06)], at, 32))
    car.add('interior:black', prism(rounded_rect(0.07, 0.3, 0.03, 3), 0.2, 0.26, (face(-17.9, mid), (1, 0, 0), (0, 1, 0), out)))
    # The defroster's knob on top.
    at = np.array([2.5, 42.0, 19.2])
    car.add('interior:chrome', revolve([(0.32, 0.0), (0.3, 0.12), (0.16, 0.2), (0.13, 0.55)], (at, (0, 0.75, -0.66), (1, 0, 0)), 18))
    car.add('interior:pod', blob((0.22, 0.62, 0.3), at + [0, 0.35, -0.62], np.array([[1, 0, 0], [0, 0.9, 0.44], [0, -0.44, 0.9]]), e=(0.7, 0.7), nu=20, nv=14))


def gauge_panel(car):
    """The lined panel ahead of the driver, with its four hooded gauges."""
    x0, x1, y0, y1 = 3.35, 20.0, 33.75, 37.62
    x = np.linspace(x0, x1, 15)
    car.add('interior:ribbed', tiles([np.c_[x, np.full(15, v), PANEL_Z + bow(x)] for v in (y0, y1)]))
    # Thin black lines across it, in threes.
    for v in np.arange(y1 - 0.14, y0 + 0.05, -0.14):
        for q in (0.0, 0.031, 0.062):
            car.add('interior:black', tiles([np.c_[x, np.full(15, v + q + e), np.full(15, PANEL_Z - 0.012) + bow(x)] for e in (0.0, 0.012)]))
    box = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    deep = [np.array([(a, b, q + bow(a)) for a, b in box + box[:1]]) for q in (PANEL_Z, 23.0)]
    car.add('interior:pod', tiles(deep))
    a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    for name, cx, cy in PODS:
        z0 = bow(cx)
        # The upper part is a hood that stands out over the glass; it steps down to a low rim.
        k = np.clip((np.sin(a) + 0.28) / 0.24, 0, 1)
        k = k * k * (3 - 2 * k)
        lip = 17.75 - 0.55 * k - 0.45 * np.sin(a)
        ring = lambda r, z: np.c_[cx + r * np.cos(a), cy + r * np.sin(a), z + z0]
        flare = POD_R - 0.12
        rows = [ring(flare, np.full(96, PANEL_Z + 0.4)), ring(flare, lip + 0.35), ring(POD_R - 0.02, lip + 0.12), ring(POD_R, lip), ring(POD_R - 0.09, lip - 0.09), ring(POD_R - 0.20, lip - 0.04),
                ring(POD_R - 0.24, lip + 0.12), ring(DIAL_R + 0.02, np.full(96, DIAL_Z - 0.05))]
        car.add('interior:pod', tiles(np.array(rows), True))
        # The hood is lined in gold from its step on one side over to the other.
        b = np.linspace(math.radians(-1.5), math.radians(181.5), 60)
        s = np.clip((np.sin(b) + 0.28) / 0.24, 0, 1)
        front = 17.75 - 0.55 * s * s * (3 - 2 * s) - 0.45 * np.sin(b) + 0.16
        rows = [np.c_[cx + r * np.cos(b), cy + r * np.sin(b), z + z0] for r, z in ((POD_R - 0.255, front), (DIAL_R - 0.01, np.full(60, DIAL_Z - 0.08)))]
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
    # The accelerator, long and ribbed along its length, hinged at the floor.
    up, face_way = np.array([0.0, 0.72, 0.69]), np.array([0.0, 0.69, -0.72])
    u = np.linspace(-0.85, 0.85, 43)
    high = 0.55 + 0.07 * (np.arange(43) % 6 < 3)
    high[[0, -1]] = 0.0
    foot = np.array([5.4, 12.6, 25.6])
    rows = [foot + np.outer(u * w, [1, 0, 0]) + up * k + np.outer(high * f, face_way) for k, w, f in ((0.0, 0.94, 0.0), (0.0, 0.96, 0.9), (0.15, 1.0, 1.0), (7.6, 1.0, 1.0), (7.8, 0.96, 0.9), (7.8, 0.94, 0.0))]
    car.add('interior:mat', tiles(rows))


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
    # A bright strip lies along each spoke, from the hub out to the ring.
    for way, side, k in ((-UP, RIGHT, 0.95), (RIGHT, UP, 0.62), (-RIGHT, UP, 0.62)):
        rows = []
        for t in np.linspace(0, 1, 14) * (4.35 / (WHEEL_R - 2.0)):
            at = WHEEL + way * (1.9 + t * (WHEEL_R - 2.0)) + AXIS * (2.0 * (1 - t) ** 1.6 + 0.05 - 0.9 * (0.34 - 0.08 * t))
            if k < 0.9:
                at = at + UP * 0.06 * (1.9 + t * (WHEEL_R - 2.0))
            rows.append([at + side * u - AXIS * h for u, h in ((-0.2, -0.12), (-0.17, 0.05), (0.0, 0.09), (0.17, 0.05), (0.2, -0.12))])
        car.add(key + 'chrome', tiles(rows))
    basis = np.stack([-RIGHT, np.cross(AXIS, -RIGHT), AXIS], 1)
    car.frames['driving_wheel'] = (WHEEL, basis)


# --------------------------------------------------------------------------- the gauges

def dial(kind):
    """A dial's face: cream figures, traced from the photos, on a blue-black ground."""
    s, k = 1024, 2
    im = Image.new('RGB', (s * k, s * k), (21, 22, 27))
    d = ImageDraw.Draw(im)
    m = s * k / 2
    cream, edge, deep = (236, 231, 208), (74, 76, 82), (11, 11, 14)
    place = lambda p: [(m + x * m, m - y * m) for x, y in p]
    polar = lambda q, deg: np.array([q * math.sin(math.radians(deg)), q * math.cos(math.radians(deg))])

    def draw(name, at, tall, width=1.0, deg=0.0):
        """One figure, `tall` high, its top turned `deg` clockwise."""
        g = FIGURES[name]
        f = tall / g['size'][1]
        c, e = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        mask = Image.new('L', im.size, 0)
        pen = ImageDraw.Draw(mask)
        for loops in g['loops']:
            for i, q in enumerate(loops):
                q = np.array(q) * [f * width, f]
                pen.polygon(place(np.c_[q[:, 0] * c + q[:, 1] * e, q[:, 1] * c - q[:, 0] * e] + np.asarray(at)), fill=0 if i else 255)
        im.paste(cream, (0, 0), mask)
        return g['size'][0] * f * width

    def word(text, y, tall, width):
        """A word in the wide capitals, `width` from end to end."""
        sizes = [0.055 if ch == ' ' else FIGURES['wide ' + ch]['size'][0] * tall / FIGURES['wide ' + ch]['size'][1] for ch in text]
        gap = (width - sum(sizes)) / (len(text) - 1)
        x = -width / 2
        for ch, size in zip(text, sizes):
            if ch != ' ':
                draw('wide ' + ch, (x + size / 2, y), tall)
            x += size + gap

    def block(at, deg, wide, tall):
        a, b = polar(1, deg), polar(1, deg + 90)
        at = np.asarray(at)
        d.polygon(place([at + a * p * tall / 2 + b * q * wide / 2 for p, q in ((1, 1), (1, -1), (-1, -1), (-1, 1))]), fill=cream)

    def circle(r, **how):
        d.ellipse([m - r * m, m - r * m, m + r * m, m + r * m], **how)
    if kind == 'speedo':
        sweep, top = SPEEDO
        circle(0.60, fill=(16, 16, 20), outline=edge, width=4 * k)
        for mph in range(0, top + 1, 5):
            deg = sweep * (mph / top - 0.5)
            if mph % 10:
                block(polar(0.565, deg), deg, 0.012, 0.062)
                continue
            block(polar(0.56, deg), deg, 0.05, 0.055)
            # The number, its digits side by side, the row of them square to the ray.
            tall, gap = 0.325, 0.018
            sizes = [FIGURES['mph ' + ch]['size'][0] * tall / FIGURES['mph ' + ch]['size'][1] for ch in str(mph)]
            x = -(sum(sizes) + gap * (len(sizes) - 1)) / 2
            for ch, size in zip(str(mph), sizes):
                flip = mph in (0, 10, 20, 90, 100, 110)     # these have their tops toward the middle
                off = (x + size / 2) * (-1 if flip else 1)
                draw('mph ' + ch, polar(0.785, deg) + polar(off, deg + 90), tall, deg=deg + 180 * flip)
                x += size + gap
        w, h, x0, y0 = 0.36, 0.07, 0.02, -0.29
        d.rectangle([*place([(x0 - w, y0 + h)])[0], *place([(x0 + w, y0 - h)])[0]], fill=deep, outline=(52, 48, 44), width=2 * k)
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 56 * k)
        for i, digit in enumerate('001290'):
            x = x0 + (i - 2.5) * 2 * w / 6
            if i == 5:
                d.rectangle([*place([(x - w / 6.4, y0 + h * 0.9)])[0], *place([(x + w / 6.4, y0 - h * 0.9)])[0]], fill=cream)
            elif i:
                d.line(place([(x - w / 6, y0 - h), (x - w / 6, y0 + h)]), fill=(52, 48, 44), width=2 * k)
            d.text(place([(x, y0)])[0], digit, font=font, fill=deep if i == 5 else cream, anchor='mm', stroke_width=k, stroke_fill=deep if i == 5 else cream)
    elif kind == 'clock':
        circle(0.62, outline=edge, width=3 * k)
        for h in range(12):
            a, b = polar(1, 30 * h), polar(1, 30 * h + 90)
            ring = place([a * 0.645 + b * 0.012, a * 0.95 + b * 0.034, a * 0.95 - b * 0.034, a * 0.645 - b * 0.012])
            d.line([*ring, ring[0], ring[1]], fill=cream, width=6 * k, joint='curve')
            if h % 3:
                block(polar(0.545, 30 * h), 30 * h, 0.04, 0.04)
            else:
                draw(f'clock {h or 12}', polar(0.47 if h % 6 == 0 else 0.455, 30 * h), 0.185)
    else:
        words = {'ammeter': ('AMMETER', 'GASOLINE', 'D', 'C', 'E', 'F'), 'oil': ('OIL PRESSURE', 'TEMPERATURE', '0', '80', 'C', 'H')}[kind]
        d.rectangle([*place([(-1, 0.235)])[0], *place([(1, -0.235)])[0]], fill=(26, 27, 33))
        for y in (-0.235, 0.235):
            d.line(place([(-1, y), (1, y)]), fill=edge, width=3 * k)
        # The windows widen toward the band across the middle.
        for a, b in ((0.675, 0.36), (-0.60, -0.29)):
            wide, narrow = (b, a) if a > 0 else (b, a)
            pane = Polygon([(-0.39, wide), (0.39, wide), (0.32, narrow), (-0.32, narrow)]).buffer(-0.03).buffer(0.03, 8)
            ring = place(pane.exterior.coords)
            d.polygon(ring, fill=deep)
            d.line(ring, fill=edge, width=3 * k)
        for x in (-0.27, 0.0, 0.27):
            block((x, 0.415), 0, 0.042, 0.034)
        if kind == 'ammeter':
            for x, wide in ((-0.2, 0.045), (-0.1, 0.012), (0.0, 0.04), (0.1, 0.012), (0.2, 0.045)):
                block((x, -0.335), 0, wide, 0.032)
        else:
            for x, wide in ((-0.21, 0.045), (0.0, 0.19), (0.21, 0.045)):
                block((x, -0.335), 0, wide, 0.032)
        word(words[0], 0.145, 0.076, 0.96 if kind == 'ammeter' else 1.05)
        word(words[1], -0.13, 0.076, 0.95 if kind == 'ammeter' else 1.03)
        for ch, at in zip(words[2:], ((-0.56, 0.52), (0.58, 0.52), (-0.56, -0.48), (0.50, -0.48))):
            draw('tall ' + ch, at, 0.285)
    out = io.BytesIO()
    im.resize((s, s), Image.LANCZOS).save(out, 'PNG', optimize=True)
    return out.getvalue()


def gauges(car):
    """The dials and their needles, for the file writer: (pod, center, face radius, picture or None,
    [(needle, degrees at rest, length, where it starts, half width)])."""
    at = {name: np.array([x, y, DIAL_Z + bow(x)]) for name, x, y in PODS}
    r = DIAL_R
    # The small needles turn about points at the dial's foot and, hanging down, at its top.
    low, high = np.array([0, -0.95 * r, -0.03]), np.array([0, 0.97 * r, -0.03])
    car.pods = [
        (f'dash_speedo_arch_{SPEEDO[0]}_mph_{SPEEDO[1]}_pod', at['speedo'], r, dial('speedo'), [('speedo_needle', -SPEEDO[0] / 2, 0.62 * r, -0.22 * r, 0.035 * r)]),
        ('dash_clock_pod', at['clock'], r, dial('clock'), [('clock_hour', 275, 0.36 * r, -0.10 * r, 0.05 * r), ('clock_minute', 104, 0.60 * r, -0.10 * r, 0.035 * r)]),
        ('dash_ammeter_pod', at['ammeter'], r, dial('ammeter'), []),
        ('dash_oil_pod', at['oil'], r, dial('oil'), []),
        (f'dash_fuel_arch_{FUEL_SWEEP}_pod', at['ammeter'] + low, 0, None, [('fuel_needle', FUEL_SWEEP / 2, 0.655 * r, 0.385 * r, 0.014 * r)]),
        ('dash_amp_needle_pod', at['ammeter'] + high, 0, None, [('amp_needle', 180, 0.60 * r, 0.30 * r, 0.014 * r)]),
        ('dash_oil_needle_pod', at['oil'] + high, 0, None, [('oil_needle', 176, 0.60 * r, 0.30 * r, 0.014 * r)]),
        ('dash_temp_needle_pod', at['oil'] + low, 0, None, [('temp_needle', -4, 0.655 * r, 0.36 * r, 0.014 * r)]),
    ]
    for name in ('speedo', 'clock'):
        car.add('interior:gold', revolve([(0.13, 0.05), (0.12, 0.13), (0.07, 0.16), (0.0, 0.165)], (at[name], (0, 0, -1), (1, 0, 0)), 20))
    for name in ('ammeter', 'oil'):
        car.add('interior:black', revolve([(0.13, 0.0), (0.12, 0.10), (0.08, 0.13), (0.0, 0.14)], (at[name], (0, 0, -1), (1, 0, 0)), 20))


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
