#!/usr/bin/env python3
"""The FSO Syrena Sport's interior, dash and gauges, for tools/syrena_to_glb.py.

Read off sheet 2 of Zdzislaw Grochowski's 1961 drawing (sections K-K, L-L, M-M and N-N, the
plan, the seats and the steering wheel) and a period photo of the dash. The points are in
sheet 1's side view, like the exterior's: (half, y, px). Sheet 2's K-K view sits 19 px left of
and 20.5 px above it, L-L 280 px left and 204.5 px above.

Its colors are the drawing's: dark brown carpet, black and light grey artificial suede, black
plastic, ivory knobs, silver dials on a matte white panel, the dash face, door tops and heater
controls in the body's color.

The car is a kit car, a rebuilt Syrena Sport, since the one prototype was scrapped, so it can take
some liberties. The gauges are where it does: the speedometer is on the right and reads to
140 km/h, as on the prototype, and where that had a clock, on the left, is a tachometer with a
small fuel gauge in it, a window with an upright pointer that slides from E to F. Their faces follow reference/cars/syrena/photos/11-cockpit-wanted.png.
"""
import math

import numpy as np

from challenger_interior import blob, grid_tris, prism, revolve, rounded_rect, tube

MATERIALS = {
    'carpet': ((0.055, 0.028, 0.016), 0.0, 0.95, 1.0),
    'suede_black': ((0.016, 0.016, 0.017), 0.0, 0.85, 1.0),
    'suede_grey': ((0.42, 0.42, 0.41), 0.0, 0.85, 1.0),
    'piping': ((0.75, 0.17, 0.02), 0.0, 0.6, 1.0),
    'plastic': ((0.012, 0.012, 0.013), 0.0, 0.28, 1.0),
    'ivory': ((0.78, 0.72, 0.56), 0.0, 0.35, 1.0),
    'panel_white': ((0.72, 0.72, 0.70), 0.0, 0.7, 1.0),
    'warning': ((0.30, 0.006, 0.012), 0.0, 0.15, 1.0),
}

FLOOR_Y = 466.0
WALL = 133.0            # the cabin's half width at the belt; it widens toward the floor
WHEEL_HALF = 61.0       # the steering wheel's and the gauge housing's line
WHEEL_AT = (329.5, 531.0)
WHEEL_R = 50.0          # px
COLUMN_LEAN = 0.10      # how steeply the column falls away forward
DIALS = ((86.0, 325.0), (36.0, 325.0))   # tachometer and fuel by the door, speedometer in the middle
DIAL_R = 13.2
PANEL_PX, PANEL_LEAN = 479.0, 0.10       # the dials' panel: its top edge, and how it leans back
SPEEDO = (260, 140)     # sweep in degrees, top speed in km/h
KMH_PER_MPH = 1.609344
TACH = (240, 7000)      # sweep in degrees, top rpm
## The fuel gauge, a window in the tachometer's face like the speedometer's odometer: how far
## below the middle, its half width and height, and how far the pointer goes either way, as
## shares of the face's radius.
FUEL_DROP, FUEL_WIDE, FUEL_TALL, FUEL_TRAVEL = 0.38, 0.33, 0.095, 0.28
SEAT_HALF, SEAT_WIDE = 75.0, 52.0
## The back wheel tubs (tools/syrena_bay.py): the wheel's center (px, y) and the tub's radius with
## a little air. The shelf, the panel behind it and the quarters stop short of them, behind the
## wheel housings' trim.
TUB_AT, TUB_REACH = (774.0, 425.1), 87.1
SHELF_Y, BACK_PX = 396.0, 733.0
## The back seat: its flat top, front, and half width between the wheel housings; its insert runs
## over 13 of the back panel's 17 pleats.
BENCH_TOP, BENCH_FRONT, BENCH_HALF = 374.0, 666.0, 109.0
PLEAT = 13.9


def wall(y):
    """The cabin wall's half width at a height: the doors lean out toward the floor."""
    return WALL + np.maximum(0, np.asarray(y, float) - 319.0) * 0.10


def housing(half):
    """How far the wheel housing's trim bulges at a half width: 1 at the wall, 0 at its flat side."""
    s = np.clip((134.0 - np.abs(np.asarray(half, float))) / 24.0, 0, 1) ** 1.25
    return np.sqrt(np.maximum(0, 1 - s ** 2)) ** 0.45


def hump(half):
    """How far the shelf rises over the transaxle, in under the back seat's cushion."""
    t = np.clip((41.0 - np.abs(np.asarray(half, float))) / 12.0, 0, 1)
    return 7.5 * t * t * (3 - 2 * t)


def ends(xs, ys, at):
    return np.interp(at, xs, ys)


class Cabin:
    def __init__(self, car, parts, scale):
        self.car, self.parts, self.M = car, parts, scale

    def add(self, name, tris, both=False):
        self.parts.setdefault(name, []).append(tris)
        if both:
            self.parts[name].append((tris * [-1, 1, 1])[:, ::-1])

    def across(self, name, line, half, n=2):
        """A sheet straight across the car along a side-view line [(px, y)]."""
        h = np.linspace(-1, 1, n)
        self.add(name, grid_tris(np.array([self.car(h * (half(y) if callable(half) else half), y, px) for px, y in line])))

    def panel(self, name, px, top, bottom, raise_px=0.0, pleat=0.0, rows=40, edge=2.5):
        """A panel on the left wall and its mirror image, between two curves of the side view;
        `pleat` px apart, its rolls run fore and aft."""
        t = np.linspace(0, 1, rows)
        y = top[None] + t[:, None] * (bottom - top)[None]
        x = np.broadcast_to(px, y.shape)
        u = np.minimum(np.minimum(x - px[0], px[-1] - x), np.minimum(y - top, bottom - y))
        up = raise_px * np.sqrt(np.clip(u / edge, 0, 1))
        if pleat:
            up = up + 1.0 * np.sqrt(np.abs(np.sin(math.pi * (y - y.min()) / pleat))) * np.clip(u / edge, 0, 1)
        self.add(name, grid_tris(self.car(wall(y) - 0.4 - up, y, x)), True)


def floor(c):
    """Carpet: floor, toe board, tunnel, sills, the step up behind the seats and the shelf."""
    c.across('carpet', [(319, 383), (352, FLOOR_Y), (650, FLOOR_Y)], 134.0)
    # The step and the shelf under the back seat, which ends just inside the wheel housings.
    h = np.unique(np.r_[np.linspace(-134, 134, 135), np.linspace(-134, -110, 40), np.linspace(110, 134, 40)])
    end = np.minimum(BACK_PX, 735.0 - 55.0 * housing(h))
    c.add('carpet', grid_tris(np.array([c.car(h, FLOOR_Y, np.full_like(h, px)) for px in (650.0, 650.5)]
                                       + [c.car(h, SHELF_Y - hump(h), 676 + t * (end - 676)) for t in (0, 0.33, 0.67, 1.0)])))
    # What closes the footwell above, up to the dash.
    c.across('suede_black', [(319, 383), (345, 368), (400, 356), (455, 342)], 133.0)
    # Tunnel, its rear end rounded over.
    rows = []
    for px in [322, 335, 360, 420, 484, 560, 640, 656, 663, 666]:
        drop = max(0.0, px - 648) / 18
        top = 427.5 + 9 * drop ** 2
        k = 1 - 0.25 * drop ** 2
        low = FLOOR_Y if px >= 352 else 383 + (px - 319) * (FLOOR_Y - 383) / 33
        top = min(top, low - 1)
        ring = [(-19 * k, low), (-16 * k, top + 6), (-15 * k, top + 2), (-12 * k, top), (12 * k, top), (15 * k, top + 2), (16 * k, top + 6), (19 * k, low)]
        # It runs into the step and no farther.
        rows.append(c.car([p[0] for p in ring], [p[1] for p in ring], [min(px, 651.0 + (FLOOR_Y - p[1]) * 25.5 / 70) for p in ring]))
    rows.append(c.car(np.array([-14.2, -14.2, -14, -9, 9, 14, 14.2, 14.2]), FLOOR_Y, 651.0))
    c.add('carpet', grid_tris(np.array(rows)))
    # Sill boxes, with their aluminum strips.
    line = [(134, FLOOR_Y), (134, 436), (135.5, 433), (152, 432)]
    c.add('carpet', grid_tris(np.array([c.car([p[0] for p in line], [p[1] for p in line], [a + (FLOOR_Y - p[1]) * b for p in line])
                                         for a, b in ((352.0, -33 / 83), (651.0, 25.5 / 70))])), True)
    c.add('aluminum', grid_tris(np.array([c.car([139, 139.5, 151, 151.5], [432.6, 431.4, 430.8, 432], px) for px in (452, 622)])), True)
    # The wall ahead of the doors, down in the footwell, its front along the toe board: the wheel is
    # right ahead of it.
    c.add('carpet', grid_tris(np.array([c.car(wall(y), y, [319 + max(0.0, y - 383) * 33 / (FLOOR_Y - 383), 452]) for y in (343.0, 383.0, 408.0, 433.0)])), True)


def doors(c):
    """Painted tops, light grey rolls, black below; the rear quarters the same."""
    def post(y):      # the door's rear edge
        return 657.0 - (np.asarray(y, float) - 320.0) * 0.345

    rows = []
    for y in np.linspace(320, 433, 12):
        rows.append(c.car(wall(y), y, np.linspace(448, post(y), 12)))
    c.add('paint', grid_tris(np.array(rows)), True)
    px = np.linspace(481, 626, 70)
    split = ends([447, 457, 469, 481, 489, 499, 612], [378, 371, 371, 376, 385, 389.5, 391.5], px)
    top = ends([481, 487, 499, 505, 509, 560, 619, 624, 626], [365, 361, 346, 338, 336.5, 338.5, 341.5, 345, 351], px)
    low = np.minimum(split, ends([481, 612, 619, 626], [392, 392, 376, 352], px))
    c.panel('suede_grey', px, top, np.maximum(low, top + 0.5), 1.2, 11.0)
    px = np.linspace(447, 612, 60)
    split = ends([447, 457, 469, 481, 489, 499, 612], [378, 371, 371, 376, 385, 389.5, 391.5], px)
    bottom = ends([447, 451, 458, 600, 608, 612], [385, 408, 411.5, 411.5, 407, 396], px)
    c.panel('suede_black', px, split, bottom, 1.6, rows=14)
    # A black seal down the door's edge.
    y = np.linspace(328, 432, 14)
    c.add('rubber', tube(c.car(wall(y) - 1.0, y, post(y) + 1.5), 0.011, 8), True)
    # Window crank and the door's pull.
    for pivot, tip, knob in (((513, 375), (519, 353), True), ((597, 366), (618, 368), False)):
        a = c.car(wall(pivot[1]) - 2.5, pivot[1], pivot[0])
        b = c.car(wall(tip[1]) - 6.5, tip[1], tip[0])
        c.add('chrome', revolve([(0.0, 0.020), (0.011, 0.018), (0.015, 0.008), (0.019, 0.0)], (a, (-1, 0, 0), (0, 1, 0)), 20), True)
        c.add('chrome', tube([a + [-0.014, 0, 0], (a + b) / 2 + [-0.014, 0, 0], b], 0.0052, 10), True)
        if knob:
            c.add('ivory', revolve([(0.0, 0.026), (0.007, 0.025), (0.010, 0.018), (0.008, 0.006), (0.006, 0.0)], (b, (-1, 0, 0), (0, 1, 0)), 18), True)

    # The quarters behind the doors, and the wheel housings that round into them.
    def quarter(name, y0, y1, pleat=0.0):
        rows = []
        for y in np.linspace(y0, y1, 34 if pleat else 4):
            roll = 1.0 * math.sqrt(abs(math.sin(math.pi * (y - y0) / pleat))) if pleat else 0.0
            back = 681 - (y - 396) * 0.37
            if y <= 396:
                back = min(733.0, TUB_AT[0] - math.sqrt(max(0.0, TUB_REACH ** 2 - (TUB_AT[1] - y) ** 2)))
            rows.append(c.car(wall(y) * 0 + 133.5 + max(0, y - 396) * 0.02 - roll, y, np.linspace(post(y) + 1, back, 14)))
        c.add(name, grid_tris(np.array(rows)), True)
    quarter('suede_black', 320, 345)
    quarter('suede_grey', 345, 396, 10.2)
    quarter('suede_black', 396, 433)
    rows = []
    for a in np.linspace(0, math.pi / 2, 18):       # around the arch, from the shelf up
        b = np.linspace(0, math.pi / 2, 12)         # from the wall in to the housing's flat side
        k = np.cos(b) ** 0.45
        rows.append(c.car(134.0 - 24.0 * np.sin(b) ** 0.8, 396.4 - 73 * math.sin(a) * k, 734 - 55 * math.cos(a) * k))
    c.add('suede_grey', grid_tris(np.array(rows)), True)


def back(c, cowl):
    """The pleated panel behind the shelf, the black deck under the rear window and the ledge
    from the body's edge in to the trim, all the way around the cabin."""
    # Down to the shelf, and behind the wheel housings only just past their edge.
    def foot(h):
        return np.minimum(SHELF_Y - hump(h), SHELF_Y - 71.0 * housing(h))
    half = np.unique(np.r_[np.linspace(-118, 118, 239), np.linspace(-114, -110, 17), np.linspace(110, 114, 17)])
    roll = 1.3 * np.sqrt(np.abs(np.sin(math.pi * (half + 118) / PLEAT)))
    c.add('suede_grey', grid_tris(np.array([c.car(half, y, BACK_PX - roll * k) for y, k in ((foot(half), 1), (foot(half) - 1, 1), (np.full_like(half, 322), 1), (np.full_like(half, 320.5), 0.3))])))
    half = np.linspace(112, 134, 12)
    c.add('suede_black', grid_tris(np.array([c.car(half, y, np.full_like(half, BACK_PX + 0.5)) for y in (foot(half), np.full_like(half, 320.0))])), True)
    M = c.M
    px, h, y = 534.0 - cowl[:, 2] / M, cowl[:, 0] / M, 499.5 - cowl[:, 1] / M
    rear = px > 733
    order = np.argsort(h[rear])
    hs = np.linspace(-132, 132, 61)
    edge = np.interp(hs, h[rear][order], px[rear][order]) - 1.0
    edge_y = np.interp(hs, h[rear][order], y[rear][order]) + 1.0
    c.add('suede_black', grid_tris(np.array([c.car(hs, 320.0 + t * (edge_y - 320.0), 732.0 + t * (edge - 732.0)) for t in (0, 0.5, 1)])))
    # The ledge along the doors and quarters.
    side = (h > 100) & (px > 478) & (px < 752)
    o = np.argsort(px[side])
    along = np.linspace(481, 748, 60)
    eh, ey = np.interp(along, px[side][o], h[side][o]), np.interp(along, px[side][o], y[side][o])
    for lo, hi, name in ((0, 40, 'paint'), (39, 60, 'suede_black')):
        s = slice(lo, hi)
        c.add(name, grid_tris(np.array([c.car(eh[s] - 0.3, ey[s] + 0.6, along[s]), c.car(eh[s] - 4, ey[s] + 0.6, along[s]),
                                        c.car(np.full_like(eh[s], WALL + 0.6), np.maximum(ey[s] + 2, 319.0), along[s]),
                                        c.car(np.full_like(eh[s], WALL), np.full_like(eh[s], 322.0), along[s])])), True)
    # The door's seal goes on up and over it, on the line between the two.
    h, y = eh[39], ey[39]
    c.add('rubber', tube(c.car(np.array([wall(330.0) - 1.0, WALL - 1.0, WALL - 0.4, h - 4.5, h - 1.5]), np.array([330.0, 323.0, max(y + 1.0, 318.0), y - 0.4, y - 0.4]),
                               np.array([653.5, 656.5, 657.5, 657.5, 657.5])), 0.007, 8), True)


def dash(c, cowl):
    M = c.M
    px, h, y = 534.0 - cowl[:, 2] / M, cowl[:, 0] / M, 499.5 - cowl[:, 1] / M
    front = px < 492
    o = np.argsort(h[front])
    hs = np.unique(np.r_[np.linspace(-136, 136, 69), WHEEL_HALF + np.array([-45, -44, -43, -42.5, 42.5, 43, 44, 45])])
    gx, gy = np.interp(hs, h[front][o], px[front][o]) + 1.0, np.interp(hs, h[front][o], y[front][o]) + 1.0
    lip = 489.0 + 4.0 * (np.abs(hs) / 136) ** 4
    # Inside the gauge housing it stops short, in front of the dials.
    t = np.clip((45.0 - np.abs(hs - WHEEL_HALF)) / 2.5, 0, 1)
    lip = lip - 24.0 * t * t * (3 - 2 * t)
    lip_y = 310.0 + 5.0 * (np.abs(hs) / 136) ** 2
    # The black pad, from the glass back to a rolled edge.
    rows = [c.car(hs, gy, gx), c.car(hs, gy + (lip_y - gy) * 0.5 - 0.8, gx + (lip - gx) * 0.5)]
    rows += [c.car(hs, lip_y + 5.0 - 5.0 * math.cos(a), lip - 4 + 4.0 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
    rows.append(c.car(hs, lip_y + 10.5, lip - 14))
    c.add('suede_black', grid_tris(np.array(rows)))
    # The painted face under it, and its turned-in lower edge.
    face = [(lip - 13, lip_y + 9), (lip - 13.5, lip_y + 11), (lip - 18, 333), (lip - 19.5, 339), (lip - 22, 341.5), (lip - 36, 342)]
    c.add('paint', grid_tris(np.array([c.car(np.clip(hs, -134, 134), b, a) for a, b in face])))
    # The parcel shelf under the dash, with its black padded edge.
    c.across('suede_black', [(326, 398.4), (439, 381.5)], 133.5)
    c.across('suede_black', [(326, 399.5), (439, 384)], 133.5)
    c.add('plastic', tube(c.car(np.array([-134.0, 0, 134]), 382.5, 439.0), 0.010, 12))

    # The gauge housing: a hooded box growing out of the pad.
    outline = rounded_rect(88, 47, 13, 7)
    def ring(px_top, lean, grow, y0=321.0):
        ry = y0 - outline[:, 1] * (47 + 2 * grow) / 47
        return c.car(WHEEL_HALF + outline[:, 0] * (88 + 2 * grow) / 88, ry, px_top - (ry - 297) * lean)
    shell = [ring(448, 0.1, -2.5, 324), ring(466, 0.2, -0.4, 321.5), ring(486, 0.3, -0.5), ring(509, 0.42, 0), ring(511.5, 0.42, -1.2), ring(509, 0.42, -2.4), ring(PANEL_PX, -PANEL_LEAN, -3.0)]
    c.add('suede_black', grid_tris(np.array(shell), closed_u=True))
    face_ring = ring(PANEL_PX, -PANEL_LEAN, -3.0)
    mid = face_ring.mean(0)
    c.add('panel_white', np.stack([np.broadcast_to(mid, face_ring.shape), face_ring, np.roll(face_ring, -1, 0)], 1))
    # The panel's plane: where things on it sit, and the way into the dash.
    into = np.array([0.0, -PANEL_LEAN, 1.0])
    into /= np.linalg.norm(into)

    def on_panel(half, yy, off=0.0):
        return c.car(half, yy, PANEL_PX + (yy - 297) * PANEL_LEAN) - into * off

    right = (1, 0, 0)
    for half, yy in DIALS:
        r = DIAL_R * M
        c.add('chrome', revolve([(r + 0.006, -0.002), (r + 0.005, 0.006), (r + 0.001, 0.010), (r - 0.003, 0.007), (r - 0.004, 0.0)], (on_panel(half, yy), -into, right), 40))
    for half in (50, 61, 72):
        at = (on_panel(half, 308.5), -into, right)
        c.add('chrome', revolve([(0.0105, 0.0), (0.010, 0.005), (0.007, 0.006)], at, 20))
        c.add('warning', revolve([(0.0075, 0.004), (0.005, 0.007), (0.0, 0.008)], at, 20))
    for half in (19.5 + 6, 96.5):
        at = (on_panel(half, 338.5), -into, right)
        c.add('chrome', revolve([(0.004, -0.004), (0.004, 0.016)], at, 12))
        c.add('ivory', revolve([(0.004, 0.014), (0.009, 0.016), (0.011, 0.023), (0.009, 0.031), (0.0, 0.034)], at, 18))

    # Heater and choke controls, hung in the middle under the dash.
    box = rounded_rect(22, 31, 4.5, 5)
    def pod(px_at, grow):
        return c.car(box[:, 0] * (22 + 2 * grow) / 22, 358 - box[:, 1] * (31 + 2 * grow) / 31, px_at)
    c.add('paint', grid_tris(np.array([pod(444, -1.5), pod(452, 0), pod(494, 0), pod(496, -1), pod(496, -2.6), pod(493, -3)]), closed_u=True))
    ring_in = pod(493.2, -2.8)
    c.add('plastic', np.stack([np.broadcast_to(ring_in.mean(0), ring_in.shape), ring_in, np.roll(ring_in, -1, 0)], 1))
    for yy, kind in ((349, 'lever'), (358.5, 'ivory'), (367.5, 'chrome')):
        at = (c.car(0, yy, 493), (0, 0, -1), right)
        c.add('chrome', revolve([(0.010, 0.0), (0.009, 0.004), (0.004, 0.005), (0.004, 0.020)], at, 18))
        if kind == 'lever':
            a = c.car(0, yy, 497)
            c.add('chrome', tube([a, a + [0.018, 0.0, -0.014], a + [0.050, 0.002, -0.020]], 0.0055, 10))
        else:
            c.add(kind, revolve([(0.004, 0.012), (0.009, 0.015), (0.011, 0.021), (0.008, 0.028), (0.0, 0.030)], at, 18))
    return on_panel, into


def controls(c):
    # Gear lever: a rubber boot on the tunnel, a chrome stick and a black knob.
    foot = c.car(0, 427.5, 486)
    axis = (0, 1, -0.02)
    c.add('rubber', revolve([(0.040, -0.004), (0.041, 0.006), (0.034, 0.012), (0.037, 0.019), (0.028, 0.026), (0.031, 0.033), (0.021, 0.041), (0.023, 0.048), (0.012, 0.058)], (foot, axis, (1, 0, 0)), 28))
    top = c.car(0, 383, 482)
    c.add('chrome', tube([foot + [0, 0.05, 0], foot + [0, 0.11, 0.002], top], 0.0058, 12))
    c.add('plastic', blob((0.017, 0.021, 0.017), top + [0, 0.012, 0], e=(0.85, 1.0), nu=20, nv=14))
    # Pedals: clutch and brake hang, the accelerator stands off the tunnel.
    for half in (98.0, 74.0):
        pad = c.car(half, 414, 372)
        tilt = np.array([[1, 0, 0], [0, 0.88, -0.47], [0, 0.47, 0.88]])
        c.add('rubber', blob((0.031, 0.040, 0.007), pad, rot=tilt, e=(0.2, 0.25), nu=20, nv=12))
        c.add('plastic', tube([pad + [0, 0, 0.006], c.car(half, 396, 357), c.car(half, 372, 350)], 0.0075, 10))
    pad = c.car(28, 424, 366)
    c.add('rubber', blob((0.022, 0.055, 0.006), pad, rot=np.array([[1, 0, 0], [0, 0.80, -0.60], [0, 0.60, 0.80]]), e=(0.2, 0.25), nu=20, nv=12))
    c.add('plastic', tube([pad + [0, 0.02, 0.012], c.car(22, 392, 344)], 0.006, 8))


def wheel(c):
    """The steering wheel, in the car's frame, and its hub and axis (down the column)."""
    hub = c.car(WHEEL_HALF, *WHEEL_AT)
    axis = np.array([0.0, -COLUMN_LEAN, 1.0])
    axis /= np.linalg.norm(axis)
    side = np.array([1.0, 0, 0])
    up = np.cross(axis, side)
    up = up if up[1] > 0 else -up
    r = WHEEL_R * c.M
    made = {}
    a = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    b = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    rows = []
    for t in b:
        rad = r + 0.0095 * math.cos(t)
        rows.append(hub + rad * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up) + 0.0115 * math.sin(t) * axis)
    rim = np.array(rows + rows[:1])
    made['plastic'] = [grid_tris(rim, closed_u=True)]
    made['chrome'] = []
    for s in (1, -1):   # the two spokes, a little below the middle, set back at the hub
        rows = []
        for t in np.linspace(0, 1, 9):
            at = hub + s * (0.030 + t * (r - 0.032)) * side + (-0.004 - 0.010 * (1 - t)) * up + 0.024 * (1 - t) ** 2 * axis
            tall, deep = 0.017 - 0.008 * t, 0.007 - 0.002 * t
            ang = np.linspace(0, 2 * math.pi, 14, endpoint=False)
            rows.append(at + tall * np.sin(ang)[:, None] * up + deep * np.cos(ang)[:, None] * axis)
        made['chrome'].append(grid_tris(np.array(rows), closed_u=True))
    frame = (hub, -axis, side)
    made['plastic'].append(revolve([(0.030, -0.050), (0.040, -0.030), (0.046, -0.006)], frame, 36))
    made['chrome'].append(revolve([(0.046, -0.008), (0.047, 0.004), (0.043, 0.010), (0.039, 0.009)], frame, 36))
    made['ivory'] = [revolve([(0.040, 0.008), (0.030, 0.013), (0.0, 0.016)], frame, 36)]
    made['chrome'].append(revolve([(0.017, 0.0135), (0.017, 0.0165), (0.014, 0.017), (0.014, 0.014)], frame, 24))
    for u, v in ((side, up), (up, side)):
        made['chrome'].append(prism([(-0.015, -0.0014), (0.015, -0.0014), (0.015, 0.0014), (-0.015, 0.0014)], 0.013, 0.0168, (hub, u, v, -axis)))
    # The column and its black shroud stay with the car.
    start = hub + axis * 0.048
    length = 46 * c.M
    c.add('plastic', revolve([(0.0, 0.0), (0.040, 0.0), (0.046, 0.006), (0.049, 0.03), (0.050, length)], (start, axis, side), 36))
    stalk = start + axis * 0.05
    c.add('chrome', tube([stalk + side * 0.045, stalk + side * 0.10 + up * 0.008, stalk + side * 0.15 + up * 0.012 - axis * 0.012], 0.0042, 10))
    c.add('ivory', blob((0.011, 0.007, 0.007), stalk + side * 0.156 + up * 0.012 - axis * 0.014, e=(0.9, 0.9), nu=14, nv=10))
    return made, hub, axis


def seats(c):
    """Two seats: black sides, a light grey insert in rolls, orange piping between."""
    cushion = [(592, 440), (590, 466), (530, 466), (474, 466), (463, 432), (459, 418), (461, 408), (469, 402.5), (482, 403), (510, 408), (545, 415), (580, 423), (590, 430)]
    rest = [(598, 440), (584, 428), (584.5, 400), (589, 370), (598, 342), (609, 322), (618, 310.5), (627, 305), (633, 307.5), (632, 318), (626, 345), (617, 380), (607, 415), (602, 432)]
    # The insert's run along each outline (by nearest point), and the rolls' direction.
    for outline, first, last in ((cushion, (494, 405), (584, 425)), (rest, (584, 420), (617, 311))):
        o = np.array(outline, float)
        o = np.concatenate([o, o[:1]])
        # Rounded by a closed curve through the points.
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]
        from scipy.interpolate import PchipInterpolator
        n = 72
        t = np.linspace(0, s[-1], n, endpoint=False)
        line = np.stack([PchipInterpolator(s, o[:, k])(t) for k in (0, 1)], 1)
        for _ in range(3):
            line = (np.roll(line, 1, 0) + 2 * line + np.roll(line, -1, 0)) / 4
        i0 = int(np.argmin(np.linalg.norm(line - first, axis=1)))
        i1 = int(np.argmin(np.linalg.norm(line - last, axis=1)))
        mid = line.mean(0)
        tangent = np.roll(line, -1, 0) - np.roll(line, 1, 0)
        outn = np.stack([tangent[:, 1], -tangent[:, 0]], 1)
        outn /= np.linalg.norm(outn, axis=1, keepdims=True)
        if ((line - mid) * outn).sum() < 0:
            outn = -outn
        cut = 0.55
        across = np.concatenate([np.linspace(-1, -cut, 9), np.linspace(-cut, cut, 29)[1:-1], np.linspace(cut, 1, 9)])
        grid = []
        inside = np.zeros(n, bool)
        inside[i0:i1 + 1] = True
        for u in across:
            shrink = (1 - abs(u) ** 7) ** (1 / 5) if abs(u) < 1 else 0.0
            k = 0.72 + 0.28 * shrink
            p = mid + (line - mid) * k
            if abs(u) < cut:
                roll = 0.9 * math.sqrt(abs(math.sin(math.pi * (u + cut) / (2 * cut) * 7)))
                p = p + outn * np.where(inside, roll - 0.9, 0)[:, None]
            else:
                p = p + outn * 1.2 * math.sin(math.pi * min(1, (abs(u) - cut) / (1 - cut)))
            grid.append((u, p))
        for sign in (1, -1):
            pts = np.array([c.car(sign * SEAT_HALF + SEAT_WIDE * u, p[:, 1], p[:, 0]) for u, p in grid])
            loop = np.concatenate([pts, pts[:, :1]], 1)
            tri = grid_tris(loop).reshape(len(across) - 1, n, 2, 3, 3)
            in_u = np.abs((across[1:] + across[:-1]) / 2) < cut
            in_v = np.array([i0 <= i < i1 for i in range(n)])
            grey = in_u[:, None] & in_v[None]
            c.add('suede_grey', tri[grey].reshape(-1, 3, 3))
            c.add('suede_black', tri[~grey].reshape(-1, 3, 3))
            for end in (0, -1):
                centre = pts[end].mean(0)
                c.add('suede_black', np.stack([np.broadcast_to(centre, pts[end].shape), pts[end], np.roll(pts[end], -1, 0)], 1))
            j0, j1 = int(np.argmin(np.abs(across + cut))), int(np.argmin(np.abs(across - cut)))
            seam = np.concatenate([pts[j0:j1 + 1, i0], pts[j1, i0 + 1:i1 + 1], pts[j1 - 1:j0 - 1:-1, i1], pts[j0, i1 - 1:i0 - 1:-1]])
            c.add('piping', tube(seam, 0.0032, 5, cap=False))


def bench(c):
    """The back seat between the wheel housings, trimmed like the front ones: a flat top in the
    back panel's pleats all the way back to it, piping down their sides and along the front, and
    black edges. Its underside is hollow over the
    transaxle, and its front hangs down over the step."""
    corners = [(732.5, 390, 2), (677, 390, 1), (676, 398, 2), (BENCH_FRONT + 1, 398, 4), (BENCH_FRONT, BENCH_TOP, 7), (732.5, BENCH_TOP, 2)]
    line = []
    for i, (x, y, r) in enumerate(corners):     # each corner a curve between points r away from it
        p = np.array([x, y], float)
        a, b = (np.array(corners[(i + d) % len(corners)][:2], float) - p for d in (-1, 1))
        a, b = p + a / np.linalg.norm(a) * r, p + b / np.linalg.norm(b) * r
        line += [(1 - t) ** 2 * a + 2 * t * (1 - t) * p + t * t * b for t in np.linspace(0, 1, 7)]
    top = np.linspace(line[34], line[35], 10)[1:-1]
    line = np.array(line[:35] + list(top) + line[35:])
    n = len(line)
    tangent = np.roll(line, -1, 0) - np.roll(line, 1, 0)
    outn = np.stack([tangent[:, 1], -tangent[:, 0]], 1)
    outn /= np.linalg.norm(outn, axis=1, keepdims=True)
    if ((line - line.mean(0)) * outn).sum() < 0:
        outn = -outn
    i0, i1 = 33, n - 1              # the insert: from the front's round edge to the backrest
    cut = 6.5 * PLEAT
    edge = BENCH_HALF - 7.0 * (1 - np.sin(np.linspace(0, math.pi / 2, 7)))
    across = np.r_[-edge[::-1], np.linspace(-cut, cut, 13 * 8 + 1), edge]
    pts = []
    for h in across:
        d = min(1.0, (BENCH_HALF - abs(h)) / 7.0)
        p = line - outn * 5.0 * (1 - math.sqrt(1 - (1 - d) ** 2))
        if abs(h) < cut:
            roll = 1.1 * math.sqrt(abs(math.sin(math.pi * (h + cut) / PLEAT))) - 1.1
            p = p + outn * np.where((np.arange(n) >= i0) & (np.arange(n) <= i1), roll, 0)[:, None]
        pts.append(c.car(h, p[:, 1], p[:, 0]))
    pts = np.array(pts)
    tri = grid_tris(np.concatenate([pts, pts[:, :1]], 1))[:, ::-1].reshape(len(across) - 1, n, 2, 3, 3)
    grey = (np.abs((across[1:] + across[:-1]) / 2) < cut)[:, None] & ((np.arange(n) >= i0) & (np.arange(n) < i1))[None]
    c.add('suede_grey', tri[grey].reshape(-1, 3, 3))
    c.add('suede_black', tri[~grey].reshape(-1, 3, 3))
    j0, j1 = int(np.argmin(np.abs(across + cut))), int(np.argmin(np.abs(across - cut)))
    seam = np.concatenate([pts[j0, i1:i0:-1], pts[j0:j1 + 1, i0], pts[j1, i0 + 1:i1 + 1]])
    c.add('piping', tube(seam, 0.0032, 5, cap=False))


# ------------------------------------------------------------------------------ gauges

def dial_png(kind):
    """A silver face: white figures around the outside, a finer scale on a paler disc within."""
    from PIL import Image, ImageDraw, ImageFilter
    from studebaker_dash import _font, _png, _polar, _text
    s = 768
    ink, white, grey = (26, 26, 28), (250, 250, 248), (142, 145, 149)
    im = Image.new('RGB', (s, s), grey)
    d = ImageDraw.Draw(im)
    mid, r = (s / 2, s / 2), s / 2
    inner = 0.63 * r

    def disc(c, rad, fill, line=None, width=1):
        d.ellipse([c[0] - rad, c[1] - rad, c[0] + rad, c[1] + rad], fill=fill, outline=line, width=width)

    def figure(text, deg, rad, size):
        """A white figure turned with the dial, over a soft shadow so it reads."""
        turn = deg if abs(deg) <= 100 else deg - math.copysign(180, deg)
        tile = Image.new('L', (220, 120), 0)
        _text(ImageDraw.Draw(tile), (110, 60), text, _font(size, True), 255)
        tile = tile.rotate(-turn, expand=True, resample=Image.BICUBIC)
        x, y = _polar(mid, rad, deg)
        at = (round(x - tile.width / 2), round(y - tile.height / 2))
        shade = tile.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.5))
        im.paste((40, 42, 46), (at[0] + 2, at[1] + 3), shade)
        im.paste(white, at, tile)

    disc(mid, inner, (172, 174, 177), (112, 114, 118), 4)
    if kind == 'speedo':
        sweep, top = SPEEDO
        for kmh in range(0, top + 1, 20):
            figure(str(kmh), sweep * (kmh / top - 0.5), 0.81 * r, 84)
        for kmh in range(0, top + 1, 5):
            deg = sweep * (kmh / top - 0.5)
            if kmh % 20 == 0:
                disc(_polar(mid, inner - 20, deg), 7, ink)
            else:
                d.line([_polar(mid, inner - 26, deg), _polar(mid, inner - 13, deg)], fill=ink, width=5)
        _text(d, (mid[0], mid[1] - 0.33 * r), 'km/h', _font(46, True), ink)
        d.rectangle([mid[0] - 88, mid[1] + 0.20 * r, mid[0] + 88, mid[1] + 0.20 * r + 40], fill=(14, 14, 14))
        for k, digit in enumerate('000000'):
            _text(d, (mid[0] - 73 + 29 * k, mid[1] + 0.20 * r + 20), digit, _font(34, True), (200, 40, 30) if k == 5 else (240, 238, 230))
        disc((mid[0], mid[1] + 0.78 * r), 15, (18, 34, 38), (90, 92, 96), 3)
    else:
        sweep, top = TACH
        for k in range(0, top // 1000 + 1):
            figure(str(k), sweep * (k * 1000 / top - 0.5), 0.81 * r, 92)
        for rpm in range(0, top + 1, 250):
            deg = sweep * (rpm / top - 0.5)
            if rpm % 1000 == 0:
                disc(_polar(mid, inner - 20, deg), 7, ink)
            else:
                d.line([_polar(mid, inner - (28 if rpm % 500 == 0 else 22), deg), _polar(mid, inner - 13, deg)], fill=ink, width=5)
        _text(d, (mid[0], mid[1] - 0.36 * r), 'RPM', _font(40, True), ink)
        _text(d, (mid[0], mid[1] - 0.25 * r), 'x1000', _font(28, True), ink)
        # The fuel gauge: a window in the outer ring's grey with its marks, E and F either side of it.
        y, w, h = mid[1] + FUEL_DROP * r, FUEL_WIDE * r, FUEL_TALL * r
        d.rectangle([mid[0] - w, y - h, mid[0] + w, y + h], fill=grey, outline=(78, 80, 84), width=4)
        for share in (0, 0.25, 0.5, 0.75, 1):
            x = mid[0] + FUEL_TRAVEL * r * (2 * share - 1)
            tall = 26 if share in (0, 0.5, 1) else 16
            for edge, way in ((y - h + 3, 1), (y + h - 3, -1)):
                d.line([(x, edge), (x, edge + way * tall)], fill=ink, width=6)
        _text(d, (mid[0] - w - 28, y), 'E', _font(46, True), (180, 22, 22))
        _text(d, (mid[0] + w + 28, y), 'F', _font(46, True), ink)
        _text(d, (mid[0], y + h + 21), 'FUEL', _font(28, True), ink)
    return _png(im)


def gauges(on_panel, into, scale):
    """The working dials: (pod name, center, axis, face radius, picture or None, needle name,
    rest angle, needle length); the fuel gauge, drawn on the tachometer's face, has its pointer's
    travel and half height in place of the last two."""
    r = (DIAL_R - 0.6) * scale
    tach, speedo = on_panel(*DIALS[0], 0.001), on_panel(*DIALS[1], 0.001)
    down = np.array([0.0, -1.0, 0.0]) - (-into[1]) * into
    down /= np.linalg.norm(down)
    mph = round(SPEEDO[1] / KMH_PER_MPH)
    return [(f'dash_speedo_arch_{SPEEDO[0]}_mph_{mph}_pod', speedo, into, r, dial_png('speedo'), 'speedo_needle', -SPEEDO[0] / 2, 0.60 * r),
            (f'dash_tach_arch_{TACH[0]}_rpm_0_{TACH[1]}_pod', tach, into, r, dial_png('tach'), 'tach_needle', -TACH[0] / 2, 0.60 * r),
            (f'dash_fuel_linear_{2 * FUEL_TRAVEL * r:.4f}_pod', tach + down * FUEL_DROP * r, into, 0, None, 'fuel_needle',
             2 * FUEL_TRAVEL * r, 0.92 * FUEL_TALL * r)]


def build(car, parts, scale, cowl):
    """Adds the interior to `parts`; returns the steering wheel (meshes by material, hub,
    axis) and the gauges."""
    c = Cabin(car, parts, scale)
    floor(c)
    doors(c)
    back(c, cowl)
    on_panel, into = dash(c, cowl)
    controls(c)
    seats(c)
    bench(c)
    return wheel(c), gauges(on_panel, into, scale)
