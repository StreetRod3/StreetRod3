"""The 1950 Chevrolet Styleline's dash, instrument cluster and steering wheel. Used by
tools/styleline_to_glb.py.

References: reference/cars/50-Chevy/dash-interior.png, dash-center.png, cluster-in-car.png
and cluster-out-of-car.png (a 1950 Styleline Deluxe with the grey and green interior).

The model's own dash is a flat wall under the windshield, so the whole dash is built here
and set against that wall. From the driver's left:

  * the upper dash, dark green: a shelf from the windshield back to a rounded brow, with a
    chrome strip along the brow's foot the full width of the car;
  * the lower dash, light grey, set back a little under the strip;
  * the instrument cluster in front of the driver: one round dial in a wide chrome bezel,
    set in a rounded collar that swells out of the dash (out of the brow on top, an
    eyebrow over the bezel, and out of the grey under the strip), a chrome bezel round a navy band with four small windows in it
    (GASOLINE upper left, BATTERY upper right, TEMP on the left, OIL on the right) and in
    the middle the speedometer, 0 to 100 mph round 300 degrees with 50 at the top, a red
    needle and the odometer under the pivot; three knobs to its left and two to its right;
  * the radio, one chrome unit: five cream push buttons in a column, the tuning dial's
    window beside them and two cream knobs at its foot;
  * the speaker grille, chrome ribs bulging out of the dash like a barrel lying across it
    and rolling back under below the dash;
  * the clock, square, on a small grey panel with a knob under it;
  * a chrome divider, then the glovebox door with its lock button at the top right;

The steering wheel is 17 in across, a thin light grey rim with one dark bar straight across
through the hub (three chrome bands near each end), a dark dome hub with a chrome horn
button, and a chrome half horn ring under the bar. The column is black, with the gear lever
for the column shift and its cream knob.

Frames, as the other cars' dashes (tools/c10_dash.py): in a pod's frame the face lies in
the X-Z plane facing -Y, +X to the driver's right and +Z up; the game turns a needle about
the pod's +Y from where it rests, clockwise as the driver sees it. The steering wheel is
built in its own frame, +Z down the column into the dash, +X across to the driver's left,
+Y up the wheel; the game turns it about +Z. The dash itself is built straight in the
car's frame (Y up, nose +Z, driver's side +X).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studebaker_dash import (_cap, _circle, _join, _needle, _png, _polar, _ring,  # noqa: E402
                             _rounded_prism, _rounded_rect, _wall)
from c10_dash import _dome, _frustum, _torus  # noqa: E402

IN = 0.0254
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'

## The dash across the car (meters, the car's frame). The brow's front edge runs at FACE_Z,
## bowed BOW further forward in the middle; the dash reaches out to HALF either side.
HALF = 0.70
FACE_Z = 0.855
BOW = 0.035
## Heights: where the shelf tucks under the windshield's frame, the top of the brow's
## round, the chrome strip under it, the foot of the lower dash.
SHELF_Y = 0.972
BROW_TOP = 0.930
BROW_R = 0.045
STRIP_Y = 0.840
STRIP_R = 0.0055
## The lower dash swells out under the strip like a barrel lying across the car and rolls
## back under at its foot (as the glovebox door and the grille show): at the strip it
## stands LOWER_BACK behind the brow's front, leaning out from there (LOWER_LEAN degrees
## round an ellipse) to LOWER_OUT in front of that at LOWER_FULL, then round under to
## LOWER_FOOT, where it runs back to the wall. On the driver's side, round the cluster, it
## is flatter: LOWER_FLAT of the swell from LOWER_EASE[0] on, the full swell from
## LOWER_EASE[1] across.
LOWER_BACK = 0.022
LOWER_FULL = 0.690
LOWER_FOOT = 0.635
LOWER_OUT = 0.049
LOWER_LEAN = 40.0
LOWER_FLAT = 0.25
LOWER_EASE = (0.30, 0.20)
## How far into the model's wall the dash's back edges reach, so no gap shows.
INTO_WALL = 0.012
SLICES = 56
LOWER_STEPS = 16

## The driver's eye, which the cluster leans toward a little (the car's frame).
EYE = np.array([0.37, 1.13, 0.08])
DRIVER_X = 0.37

## The cluster (meters): the chrome bezel's outside, the navy band's outside (the face's
## edge), the speedometer's chrome ring and its dial. Its middle sits at CLUSTER_Y.
CLUSTER_Y = 0.815
BEZEL_R = 0.106
FACE_R = 0.0925
RING_OUT = 0.0560
DIAL_R = 0.0515
## The housing round the bezel: how far its front stands out of the lower dash (far enough
## that the face is in front of the brow) and how far out from the bezel its rounded
## collar runs down into the dash all round (into the brow on top, rising out of it like
## an eyebrow, and the grey under the strip); the face is set FACE_IN behind the bezel's
## front.
HOUSING_OUT = 0.050
COLLAR_W = 0.026
## On top the collar runs further out, COLLAR_TOP_W more, so the eyebrow rises gently
## out of the dash's top.
COLLAR_TOP_W = 0.040
FACE_IN = 0.014
## The speedometer: 0 to 100 mph round SPEEDO_SWEEP degrees, 50 at the top.
SPEEDO_SWEEP = 300.0
SPEEDO_MAX = 100
SPEEDO_NEEDLE = 0.046
## The small windows in the band: where each sits (degrees clockwise from up, as the
## driver sees it), its marks from the counterclockwise end, its label, and where its
## pointer rests (0 at the counterclockwise end, 1 at the other).
WINDOW_R = (0.0585, 0.0725)
WINDOW_W = 0.024
WINDOWS = [('gas', -45.0, ('E', 'F'), 'GASOLINE', 1.0),
           ('battery', 45.0, ('D', 'C'), 'BATTERY', 0.5),
           ('oil', 90.0, ('0', '30'), 'OIL', 0.55),
           ('temp', -90.0, ('100', '220'), 'TEMP', 0.4)]
## A window's pointer pivots at the middle of its inner edge and swings this far either side.
WINDOW_SWING = 38.0
WINDOW_NEEDLE = 0.0125
GAS_SWEEP = 2 * WINDOW_SWING

## Knobs round the cluster: (across from the cluster's middle toward the driver's left,
## height from the cluster's middle, cap radius, cap color).
KNOBS = [(0.168, -0.055, 0.0125, 'knob'), (0.145, 0.010, 0.0085, 'chrome'), (0.105, -0.100, 0.0115, 'knob'),
         (-0.140, 0.035, 0.0110, 'knob'), (-0.140, -0.045, 0.0110, 'knob')]

## The radio, the grille, the clock and the glovebox, across the car (x of their edges or
## middles) and their heights, all on the lower dash's curve. The radio is one chrome unit
## standing RADIO_OUT off the dash: the push buttons in a column on its left, the dial's
## window on its right, the two knobs under it.
RADIO_UNIT = (0.207, 0.110, 0.834, 0.714)
RADIO_OUT = 0.010
RADIO_X = 0.186
RADIO_BUTTON = (0.028, 0.0165, 0.016)
RADIO_TOP = 0.826
RADIO_KNOBS = [(0.192, 0.694), (0.150, 0.694)]
DIAL_WINDOW = (0.148, 0.120, 0.826, 0.722)
## The grille: chrome ribs GRILLE_PROUD off the lower dash, following its curve from
## under the strip round under the dash, GRILLE_UNDER back from its foot.
GRILLE_X = (0.105, -0.207)
GRILLE_TOP = 0.830
GRILLE_PROUD = 0.0055
GRILLE_UNDER = 0.035
GRILLE_RIBS = 27
CLOCK_X = (-0.222, -0.300)
## The clock (reference clock.png): a chrome frame CLOCK_SIZE across and tall round a
## glass face CLOCK_FACE across and tall, its middle at CLOCK_Y.
CLOCK_SIZE = (0.070, 0.052)
CLOCK_FACE = (0.061, 0.043)
CLOCK_Y = 0.790
DIVIDER_X = -0.308
GLOVEBOX_X = (-0.318, -0.665)
GLOVEBOX_Y = (0.828, 0.655)

## The steering wheel (meters): its hub (the car's frame), the column's tilt down from
## level (degrees), 17 in across. The hub sits where the column, at that tilt, passes
## just under the lower dash's foot (column_meets_dash). Measured off photos of the wheel (reference/cars/50-Chevy
## steering-wheel-*.png). In the wheel's frame: +X to the driver's left, +Y up, +Z down
## the column, the rim's middle at z 0.
WHEEL_AT = (DRIVER_X, 0.869, 0.540)
COLUMN_TILT = 36.0
WHEEL_R = 8.5 * IN
RIM_R = 0.0095
## The bar straight across: its middle this far over the hub's middle; dark out to the
## end of the chrome bands, the rim's color beyond, flaring into the rim.
BAR_Y = 0.009
BAR_DEEP = 0.011
BANDS = ((0.098, 0.116), (0.119, 0.129), (0.132, 0.142))
BAND_OUT = 0.0015
## The hub: a deep cup under a domed cap with the bowtie, (radius, z) round the axis.
HUB_CAP = [(0.0185, -0.0222), (0.024, -0.0205), (0.029, -0.0170), (0.031, -0.0125)]
HUB_CUP = [(0.0335, -0.0125), (0.0345, -0.0080), (0.0347, 0.0040), (0.0338, 0.0180), (0.0312, 0.0295),
           (0.0296, 0.0310), (0.0302, 0.0330), (0.0272, 0.0440), (0.0232, 0.0500), (0.0215, 0.0520)]
EMBLEM_R = 0.0185
HUB_BACK = 0.062
## The horn ring: a flat chrome strip, half a circle under the bar from under one band's
## end to the other's, sagging back toward the column at the bottom, where the
## CHEVROLET plate rides on it.
HORN_R = 0.133
HORN_Y = -0.010
HORN_Z = (0.010, 0.026)
HORN_W = 0.0038
HORN_T = 0.0013
PLATE = (0.054, 0.0110, 0.0022)
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
COLUMN_R = 0.022
COLUMN_LEN = 0.66
LEVER_FROM = 0.13
LEVER = np.array([-0.70, 0.52, -0.48])
LEVER_LEN = 0.26
LEVER_R = 0.0055
LEVER_KNOB = 0.016

## The dash's colors: (color, roughness, metallic).
SWATCHES = {
    'green': ((50, 66, 63), 0.28, 0.15),
    'knob': ((46, 60, 58), 0.25, 0.1),
    'grey': ((186, 186, 176), 0.42, 0.0),
    'chrome': ((232, 234, 238), 0.10, 1.0),
    'cream': ((214, 204, 178), 0.35, 0.0),
    'dark': ((20, 20, 22), 0.7, 0.0),
    'black': ((14, 14, 15), 0.30, 0.1),
    'rim': ((198, 199, 190), 0.32, 0.0),
    'spoke': ((38, 48, 47), 0.30, 0.1),
    'navy': ((40, 45, 70), 0.4, 0.0),
}

## The swatches in the car's paint: the body's (the primary, below the belt line) and the
## accent's (the secondary, the roof's). The lower dash and the wheel's rim and outer
## spokes are the primary, the upper dash and the wheel's middle the secondary.
PAINTED = {'grey': 'body', 'rim': 'body', 'green': 'accent', 'spoke': 'accent'}
## Paint texels in the palettes: alpha 1, the body's grey, the accent's with no blue (the
## game's car_paint_mask.gdshader).
PAINT_TEXEL = {'body': (255, 255, 255, 255), 'accent': (255, 255, 0, 255)}

NAVY = (44, 50, 78)
INK = (232, 226, 206)
DIAL = (198, 194, 178)
DIAL_INK = (58, 58, 62)
HUB_SILVER = (176, 178, 176)
CLUSTER_TEX = 2048
NEEDLE_MATERIAL = {'name': 'dash_styleline_needle_mat', 'doubleSided': True,
                   'emissiveFactor': [0.40, 0.03, 0.02],
                   'pbrMetallicRoughness': {'baseColorFactor': [0.72, 0.05, 0.04, 1.0],
                                            'metallicFactor': 0.0, 'roughnessFactor': 0.35}}


# --- Shapes -----------------------------------------------------------------------------

def face_z(x):
    """The brow's front edge at x: FACE_Z, bowed forward in the middle."""
    return FACE_Z + BOW * (1.0 - (np.asarray(x) / HALF) ** 2)


def sweep(points, creases=(), toward=None):
    """A surface through a grid of points (slices across the car by points along a
    profile), smooth along both except at the profile indices in `creases`, where it
    keeps a hard edge, facing the way of `toward` (a direction) where that is given.
    Returns (tris, normals)."""
    P = np.asarray(points, float)
    n_i, n_j = P.shape[:2]
    cuts = sorted({0, n_j - 1, *creases})
    tris, nrm = [], []
    for a, b in zip(cuts, cuts[1:]):
        Q = P[:, a:b + 1]
        # Each quad's normal, then each corner's as the mean of the quads round it.
        f = np.cross(Q[1:, :-1] - Q[:-1, :-1], Q[:-1, 1:] - Q[:-1, :-1]) \
            + np.cross(Q[1:, 1:] - Q[:-1, 1:], Q[1:, 1:] - Q[1:, :-1])
        f /= np.maximum(np.linalg.norm(f, axis=-1, keepdims=True), 1e-12)
        V = np.zeros(Q.shape)
        V[:-1, :-1] += f
        V[1:, :-1] += f
        V[:-1, 1:] += f
        V[1:, 1:] += f
        V /= np.maximum(np.linalg.norm(V, axis=-1, keepdims=True), 1e-12)
        for i in range(n_i - 1):
            for j in range(Q.shape[1] - 1):
                p = [Q[i, j], Q[i + 1, j], Q[i + 1, j + 1], Q[i, j + 1]]
                n = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
                tris += [[p[0], p[1], p[2]], [p[0], p[2], p[3]]]
                nrm += [[n[0], n[1], n[2]], [n[0], n[2], n[3]]]
    tris, nrm = np.array(tris), np.array(nrm)
    if toward is not None and np.einsum('ijk,k->', nrm, np.asarray(toward, float)) < 0:
        tris, nrm = tris[:, ::-1], -nrm[:, ::-1]
    return tris, nrm


def end_cap(points, normal):
    """A flat cap over a closed loop of points, facing `normal`."""
    P = np.asarray(points, float)
    c = P.mean(0)
    tris = [[c, P[k], P[(k + 1) % len(P)]] for k in range(len(P))]
    return np.array(tris), np.zeros((len(tris), 3, 3)) + np.asarray(normal, float)


def tube(points, r, segments=10):
    """A round tube of radius r along a polyline, with flat ends."""
    P = np.asarray(points, float)
    tris, nrm = [], []
    rings = []
    for k in range(len(P)):
        t = P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, [0.0, 1.0, 0.0] if abs(t[1]) < 0.9 else [1.0, 0.0, 0.0])
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
        rings.append([(math.cos(2 * math.pi * s / segments) * a + math.sin(2 * math.pi * s / segments) * b)
                      for s in range(segments)])
    for k in range(len(P) - 1):
        for s in range(segments):
            s2 = (s + 1) % segments
            na, nb, nc, nd = rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]
            q = [P[k] + r * na, P[k] + r * nb, P[k + 1] + r * nc, P[k + 1] + r * nd]
            tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            nrm += [[na, nb, nc], [na, nc, nd]]
    for k, sign in ((0, -1.0), (len(P) - 1, 1.0)):
        t = P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]
        t = sign * t / np.linalg.norm(t)
        for s in range(segments):
            tris.append([P[k], P[k] + r * rings[k][s], P[k] + r * rings[k][(s + 1) % segments]])
            nrm.append([t, t, t])
    return np.array(tris), np.array(nrm)


def ball(center, r, n=14, m=8):
    tris, nrm = [], []
    c = np.asarray(center, float)
    for i in range(n):
        for j in range(m):
            q, nn = [], []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                a = 2 * math.pi * (i + di) / n
                b = math.pi * (j + dj) / m - math.pi / 2
                v = np.array([math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a)])
                q.append(c + r * v)
                nn.append(v)
            tris += [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]
            nrm += [[nn[0], nn[2], nn[1]], [nn[0], nn[3], nn[2]]]
    return np.array(tris), np.array(nrm)


def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    faces = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
             ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]
    tris, nrm = [], []
    for (a, b, cc, d), n in faces:
        tris += [[c[a], c[b], c[cc]], [c[a], c[cc], c[d]]]
        nrm += [[n] * 3, [n] * 3]
    return np.array(tris, float), np.array(nrm, float)


def placed(part, origin, basis):
    """A part built in a pod-like frame moved into the car's frame."""
    tris, nrm = part
    return tris @ np.asarray(basis).T + origin, nrm @ np.asarray(basis).T


# --- The dash ---------------------------------------------------------------------------

def _swell(x):
    """How much of the lower dash's swell it has at x: flatter on the driver's side."""
    t = min(max((LOWER_EASE[0] - x) / (LOWER_EASE[0] - LOWER_EASE[1]), 0.0), 1.0)
    t = t * t * (3 - 2 * t)
    return LOWER_FLAT + (1.0 - LOWER_FLAT) * t


def column_meets_dash():
    """How far down the column, from the wheel's hub, it passes under the dash's foot:
    (distance, the gap between the column's top and the foot there)."""
    z = float(face_z(DRIVER_X)) + LOWER_BACK
    tilt = math.radians(COLUMN_TILT)
    top = WHEEL_AT[1] - (z - WHEEL_AT[2]) * math.tan(tilt) + COLUMN_R / math.cos(tilt)
    return (z - WHEEL_AT[2]) / math.cos(tilt), LOWER_FOOT - top


def _lower_yo(psi):
    """The lower dash's profile at `psi` degrees (LOWER_LEAN at the strip, 0 where it is
    fullest, -90 at its foot): (height, how far out in front of the strip's line)."""
    r = math.radians(psi)
    if psi >= 0:
        a = (STRIP_Y - LOWER_FULL) / math.sin(math.radians(LOWER_LEAN))
        b = LOWER_OUT / (1.0 - math.cos(math.radians(LOWER_LEAN)))
        return LOWER_FULL + a * math.sin(r), LOWER_OUT - b + b * math.cos(r)
    return LOWER_FULL + (LOWER_FULL - LOWER_FOOT) * math.sin(r), LOWER_OUT * math.cos(r)


def _psi_at(y):
    """The profile's angle at height y (between the strip and the foot)."""
    if y >= LOWER_FULL:
        a = (STRIP_Y - LOWER_FULL) / math.sin(math.radians(LOWER_LEAN))
        return math.degrees(math.asin(min((y - LOWER_FULL) / a, math.sin(math.radians(LOWER_LEAN)))))
    return math.degrees(math.asin(max((y - LOWER_FULL) / (LOWER_FULL - LOWER_FOOT), -1.0)))


def lower_point(x, psi):
    """The point on the lower dash at x and profile angle `psi`, and its outward normal."""
    def at(xx, pp):
        y, o = _lower_yo(pp)
        return np.array([xx, y, float(face_z(xx)) + LOWER_BACK - o * _swell(xx)])
    p = at(x, psi)
    e = 1e-3
    dx = at(x + e, psi) - at(x - e, psi)
    dp = at(x, psi + 0.05) - at(x, psi - 0.05)
    n = np.cross(dx, dp)
    n /= np.linalg.norm(n)
    inside = np.array([x, LOWER_FULL, float(face_z(x)) + LOWER_BACK + 0.08])
    if np.dot(n, p - inside) < 0:
        n = -n
    return p, n


def _profiles(wall):
    """Per slice across the car: the upper dash's profile (wall to strip), the lower
    dash's (strip to foot to wall) and the strip's middle. `wall(x, y)` is the model's
    wall's z there."""
    xs = np.linspace(-HALF, HALF, SLICES)
    upper, lower, strip = [], [], []
    for x in xs:
        zf = float(face_z(x))
        zw_top = wall(x, SHELF_Y - 0.04) + INTO_WALL
        # The shelf: from the wall, falling a little toward the brow.
        u = []
        for t in np.linspace(0.0, 1.0, 6):
            z = zw_top + (zf + BROW_R - zw_top) * t
            u.append((x, SHELF_Y + (BROW_TOP - SHELF_Y) * t ** 1.6, z))
        # The brow's round, over its front and curling back under toward the strip.
        for a in np.linspace(90.0, 230.0, 9)[1:]:
            u.append(brow_point(x, a))
        u.append((x, STRIP_Y + STRIP_R, zf + LOWER_BACK - 0.004))
        upper.append(u)
        # The lower dash: round its swell from the strip to its foot, then back under to
        # the wall.
        lo = [tuple(lower_point(x, psi)[0]) for psi in np.linspace(LOWER_LEAN, -90.0, LOWER_STEPS)]
        foot = lo[-1]
        lo.append((x, foot[1] - 0.004, max(foot[2] + 0.03, wall(x, foot[1]) + INTO_WALL)))
        lower.append(lo)
        strip.append((x, STRIP_Y, zf + LOWER_BACK - 0.002))
    return xs, np.array(upper), np.array(lower), np.array(strip)


def brow_point(x, deg):
    """A point on the brow's round at `deg`: 90 is its top, 180 its front."""
    r = math.radians(deg)
    return (x, BROW_TOP - BROW_R + BROW_R * math.sin(r), float(face_z(x)) + BROW_R * (1.0 + math.cos(r)))


def lower_surface(x, y):
    """A point on the lower dash's face at height y and its outward normal (toward the
    driver, down under its swell)."""
    return lower_point(x, _psi_at(min(max(y, LOWER_FOOT), STRIP_Y)))


def dash_front_z(wall, x, y):
    """How far forward the dash's front surface is at (x, y): the lower dash under the
    strip, the brow's round over it, the shelf over that, the model's wall over the shelf."""
    zf = float(face_z(x))
    cy = BROW_TOP - BROW_R
    curl = cy + BROW_R * math.sin(math.radians(230.0))
    if y <= curl:
        return lower_surface(x, min(max(y, LOWER_FOOT), STRIP_Y))[0][2] if y <= STRIP_Y else zf + LOWER_BACK
    if y <= BROW_TOP:
        return zf + BROW_R - math.sqrt(max(BROW_R ** 2 - (y - cy) ** 2, 0.0))
    zw_top = wall(x, SHELF_Y - 0.04) + INTO_WALL
    if y >= SHELF_Y:
        return zw_top
    t = ((SHELF_Y - y) / (SHELF_Y - BROW_TOP)) ** (1 / 1.6)
    return zw_top + (zf + BROW_R - zw_top) * t


def revolve(profile, segments=64):
    """A grid of points round the pod's axis (+Y) from a profile of (radius, depth): its
    rows go round, its columns along the profile."""
    rows = []
    for k in range(segments + 1):
        a = 2 * math.pi * k / segments
        rows.append([(r * math.sin(a), y, r * math.cos(a)) for r, y in profile])
    return np.array(rows)


def clip(part, height):
    """Split triangles (the car's frame) at y = height: (over, under), cut exactly on
    the line, corners there with normals blended. `height` may be a function giving the
    line's height at points (an array of them)."""
    tris, nrm = part
    out = {True: ([], []), False: ([], [])}
    for t, n in zip(tris, nrm):
        d = t[:, 1] - (height(t) if callable(height) else height)
        if (d >= 0).all() or (d <= 0).all():
            side = bool(d.mean() > 0) if not (d == 0).all() else True
            out[side][0].append(t)
            out[side][1].append(n)
            continue
        for side in (True, False):
            poly_p, poly_n = [], []
            for i in range(3):
                j = (i + 1) % 3
                if (d[i] >= 0) == side:
                    poly_p.append(t[i])
                    poly_n.append(n[i])
                if (d[i] >= 0) != (d[j] >= 0):
                    f = d[i] / (d[i] - d[j])
                    poly_p.append(t[i] + (t[j] - t[i]) * f)
                    m = n[i] + (n[j] - n[i]) * f
                    poly_n.append(m / np.linalg.norm(m))
            for k in range(1, len(poly_p) - 1):
                out[side][0].append([poly_p[0], poly_p[k], poly_p[k + 1]])
                out[side][1].append([poly_n[0], poly_n[k], poly_n[k + 1]])
    return tuple((np.array(out[s][0]).reshape(-1, 3, 3), np.array(out[s][1]).reshape(-1, 3, 3)) for s in (True, False))


def surface_basis(x, y):
    """A pod frame lying on the lower dash at (x, y): face (-Y) out of the dash, +Z up."""
    from studebaker_dash import facing_basis
    p, n = lower_surface(x, y)
    return p, facing_basis(n)


def shell(wall):
    """The dash's body: {swatch: (tris, normals)} in the car's frame."""
    xs, upper, lower, strip = _profiles(wall)
    parts = {'green': [], 'grey': [], 'chrome': [], 'dark': []}
    parts['green'].append(sweep(upper, toward=(0.0, 0.6, -0.8)))
    parts['grey'].append(sweep(lower[:, :LOWER_STEPS], toward=(0.0, 0.0, -1.0)))
    parts['dark'].append(sweep(lower[:, LOWER_STEPS - 1:], toward=(0.0, -1.0, 0.0)))
    for k, sx in ((0, -1.0), (-1, 1.0)):
        x = upper[k][0][0]
        back = (x, STRIP_Y, upper[k][0][2])
        parts['green'].append(end_cap(list(upper[k]) + [back], (sx, 0.0, 0.0)))
        parts['grey'].append(end_cap(list(lower[k]) + [(x, STRIP_Y, lower[k][-1][2])], (sx, 0.0, 0.0)))
    # The chrome strip: a half-round along the brow's foot, the full width.
    s_tris, s_nrm = [], []
    seg = 8
    ring = [(math.cos(a), math.sin(a)) for a in np.linspace(math.pi / 2, 3 * math.pi / 2, seg + 1)]
    grid = np.array([[(x, sy + STRIP_R * s, sz + STRIP_R * c) for c, s in ring] for (x, sy, sz) in strip])
    parts['chrome'].append(sweep(grid, toward=(0.0, 0.0, -1.0)))
    return {k: _join(*v) for k, v in parts.items() if v}


def cluster_frame(wall):
    """The cluster's pod origin (the speedometer's pivot, on the face) and basis."""
    from studebaker_dash import facing_basis
    p, n = lower_surface(DRIVER_X, CLUSTER_Y)
    eye = EYE - p
    eye /= np.linalg.norm(eye)
    toward = n * 0.6 + eye * 0.4
    toward /= np.linalg.norm(toward)
    basis = facing_basis(toward)
    front = p + toward * HOUSING_OUT
    origin = front + basis[:, 1] * FACE_IN
    return origin, basis, front


def cluster_parts(wall):
    """The cluster's meshes: (fixed {swatch or material: [(tris, normals, uv)]} in the pod's
    frame, the speedometer's needle, the gas pointer's pivot in the pod's frame and its
    needle), and the housing in the car's frame."""
    origin, basis, front = cluster_frame(wall)
    # The collar: from just behind the bezel's rim, out and back in a smooth S down into
    # the dash all round, wider on top. Each row of it ends just under the dash's surface
    # where it lands (the caller colors it green over the strip and grey under it).
    segments = 72
    rows = []
    for k in range(segments + 1):
        a = 2 * math.pi * k / segments
        width = COLLAR_W + COLLAR_TOP_W * max(math.cos(a), 0.0) ** 2
        foot_r = BEZEL_R + width
        foot = origin + basis @ np.array([foot_r * math.sin(a), 0.0, foot_r * math.cos(a)])
        back = (dash_front_z(wall, foot[0], foot[1]) - origin[2]) / basis[2, 1] + 0.006
        y0 = -FACE_IN + 0.003
        row = []
        for u in np.linspace(0.0, 1.0, 12):
            r = BEZEL_R - 0.002 + (width + 0.002) * u
            y = y0 + (back - y0) * (1.0 - math.cos(math.pi * u)) / 2
            row.append((r * math.sin(a), y, r * math.cos(a)))
        rows.append(row)
    housing = sweep(np.array(rows), toward=(0.0, -1.0, 0.0))
    # The bezel: a wide chrome ring, rounded over at its rim and sloping in to the face.
    face_y = 0.0
    lip = -FACE_IN - 0.002
    bezel_profile = [(FACE_R, face_y), (FACE_R + 0.003, lip + 0.006), (FACE_R + 0.006, lip + 0.001)]
    for a in np.linspace(180.0, 0.0, 7):
        rr = math.radians(a)
        bezel_profile.append((BEZEL_R - 0.004 + 0.004 * math.cos(rr), lip + 0.004 - 0.004 * math.sin(rr)))
    bezel_profile.append((BEZEL_R, 0.006))
    bezel = sweep(revolve(bezel_profile), toward=(0.0, -1.0, 0.0))
    ring = _join(_rounded_prism(_circle(RING_OUT, 48), -0.006, face_y, 0.0025, steps=3, inner=_circle(DIAL_R, 48)),
                 _wall(_circle(DIAL_R, 48), -0.006, face_y, outward=False))
    ftris, fnrm = _cap(_circle(FACE_R, 72), face_y - 0.0005, -1.0)
    u = 0.5 + ftris[..., 0] / (2 * FACE_R)
    v = 0.5 - ftris[..., 2] / (2 * FACE_R)
    fixed = {'chrome': [bezel, ring], 'face': [(ftris, fnrm, np.stack([u, v], -1))]}
    hub = _cap(_circle(0.0055, 20), -0.0058, -1.0)
    speedo = [_needle(SPEEDO_NEEDLE, 0.010, 0.0019, -SPEEDO_SWEEP / 2, -0.004), hub]
    gas_at = None
    statics = []
    for kind, deg, _, _, rest in WINDOWS:
        a = math.radians(deg)
        radial = np.array([math.sin(a), math.cos(a)])
        pivot = radial * WINDOW_R[0]
        at = deg - WINDOW_SWING + 2 * WINDOW_SWING * rest
        needle = _needle(WINDOW_NEEDLE, 0.0, 0.0011, at, -0.0015)
        if kind == 'gas':
            gas_at = (pivot[0], pivot[1])
            gas = [needle]
        else:
            statics.append((needle[0] + np.array([pivot[0], 0.0, pivot[1]]), needle[1]))
    fixed['needle'] = statics
    return {'fixed': fixed, 'speedo': speedo, 'gas': gas, 'gas_at': gas_at, 'origin': origin, 'basis': basis,
            'housing': placed(housing, origin, basis)}


def _knob(cap_r, shaft=0.010, cap_t=0.008):
    """A knob in a pod frame: a chrome shaft out of the dash and a cap on it."""
    stem = _join(_wall(_circle(0.0028, 12), -shaft, 0.004), _cap(_circle(0.0028, 12), -shaft, -1.0))
    collar = _rounded_prism(_circle(0.0065, 16), -0.003, 0.003, 0.002, steps=2)
    cap = _rounded_prism(_circle(cap_r, 20), -shaft - cap_t, -shaft, min(0.003, cap_t / 2), steps=3)
    return stem, collar, cap


def _surface_grid(x0, x1, y0, y1, out, nx=8, ny=10):
    """Points on the lower dash `out` off it, over x0..x1 and y0..y1 (top to bottom)."""
    return np.array([[(lambda pn: pn[0] + pn[1] * out)(lower_surface(x, y)) for y in np.linspace(y0, y1, ny)]
                     for x in np.linspace(x0, x1, nx)])


def _proud_panel(x0, x1, y0, y1, out, round_=0.003):
    """A panel standing `out` off the lower dash, following its curve, its edges rounded
    back to the dash: {'face': ..., 'edges': ...} as (tris, normals)."""
    face = _surface_grid(x0 + math.copysign(round_, x1 - x0), x1 - math.copysign(round_, x1 - x0),
                         y0 - round_, y1 + round_, out, 10, 14)
    # The edges: from the face's outline out to the panel's full size and down onto the
    # dash (its outline is the grid's border, round_ in from the full size).
    n_x, n_y = face.shape[:2]
    ring = [(i, 0) for i in range(n_x)] + [(n_x - 1, j) for j in range(1, n_y)] + \
           [(i, n_y - 1) for i in range(n_x - 2, -1, -1)] + [(0, j) for j in range(n_y - 2, 0, -1)]
    xs, ys = np.linspace(x0, x1, n_x), np.linspace(y0, y1, n_y)
    rows = []
    for i, j in ring + ring[:1]:
        pt = face[i, j]
        ex = x0 if i == 0 else x1 if i == n_x - 1 else pt[0]
        ey = y0 if j == 0 else y1 if j == n_y - 1 else pt[1]
        p_, n_ = lower_surface(ex, ey)
        rows.append([pt, p_ + n_ * out * 0.6, p_])
    rim = sweep(np.array(rows).transpose(1, 0, 2))
    c = face.reshape(-1, 3).mean(0)
    if np.einsum('ij,ij->', rim[1].mean(1), rim[0].mean(1) - c) < 0:
        rim = (rim[0][:, ::-1], -rim[1][:, ::-1])
    return {'face': sweep(face, toward=(0.0, 0.0, -1.0)), 'edges': rim}


def details(wall):
    """Knobs, radio, grille, clock, glovebox and divider: {swatch: (tris, normals)}, and the
    faces with textures: [(name, tris, normals, uv)], in the car's frame."""
    parts = {k: [] for k in SWATCHES}
    faces = []
    ox, oy = DRIVER_X, CLUSTER_Y
    for dx, dy, r, color in KNOBS:
        p, b = surface_basis(ox + dx, oy + dy)
        stem, collar, cap = _knob(r)
        parts['chrome'] += [placed(stem, p, b), placed(collar, p, b)]
        parts[color].append(placed(cap, p, b))
    # The radio: one chrome unit standing off the dash on its curve, the push buttons in a
    # column on its left, the dial's window on its right, the two knobs under it.
    ux0, ux1, uy0, uy1 = RADIO_UNIT
    parts['chrome'] += list(_proud_panel(ux0, ux1, uy0, uy1, RADIO_OUT).values())

    def on_unit(x, y):
        pp, bb = surface_basis(x, y)
        return pp - bb[:, 1] * RADIO_OUT, bb
    bw, bh, bd = RADIO_BUTTON
    for k in range(5):
        y = RADIO_TOP - k * (bh + 0.0035)
        pp, bb = on_unit(RADIO_X, y - bh / 2)
        key = _rounded_prism(_rounded_rect(bw, bh, 0.003, 3, -bh / 2), -bd, 0.002, 0.003, steps=2)
        parts['cream'].append(placed(key, pp, bb))
    for kx, ky in RADIO_KNOBS:
        pp, bb = surface_basis(kx, ky)
        stem, collar, cap = _knob(0.0105, shaft=0.010, cap_t=0.014)
        parts['chrome'].append(placed(stem, pp, bb))
        parts['cream'].append(placed(cap, pp, bb))
    # The dial's window: a cream scale on the unit's face, on the curve, in a chrome lip.
    x0, x1, y0, y1 = DIAL_WINDOW
    grid = _surface_grid(x0, x1, y0, y1, RADIO_OUT + 0.0006, 6, 10)
    ft, fn = sweep(grid, toward=(0.0, 0.0, -1.0))
    fu = np.stack([(x0 - ft[..., 0]) / (x0 - x1), (y0 - ft[..., 1]) / (y0 - y1)], -1)
    faces.append(('radio_face', ft, fn, fu))
    edge = [g for g in grid[0]] + [g for g in grid[1:, -1]] + [g for g in grid[-1, ::-1]] + [g for g in grid[::-1, 0]]
    parts['chrome'].append(tube(edge, 0.0018, 6))
    # The grille: chrome ribs on the dash's curve from under the strip round under it,
    # over dark, with chrome ends.
    gx0, gx1 = GRILLE_X
    top_psi = _psi_at(GRILLE_TOP)
    psis = np.linspace(top_psi, -90.0, 20)

    def g_point(x, psi, out=GRILLE_PROUD):
        pp, n = lower_point(x, psi)
        return pp + n * out

    def g_path(x, out=GRILLE_PROUD):
        pts = [g_point(x, psi, out) for psi in psis]
        foot = pts[-1]
        pts.append(foot + np.array([0.0, 0.0, GRILLE_UNDER]))
        return pts
    xs = np.linspace(gx0 + 0.004, gx1 - 0.004, 16)
    parts['dark'].append(sweep(np.array([g_path(x, 0.0012) for x in xs]), toward=(0.0, 0.0, -1.0)))
    for x in np.linspace(gx0 - 0.006, gx1 + 0.006, GRILLE_RIBS):
        parts['chrome'].append(tube(g_path(x), 0.0046, 8))
    for x in (gx0, gx1):
        parts['chrome'].append(tube(g_path(x + (0.004 if x == gx0 else -0.004), 0.004), 0.0035, 8))
    # Over the grille's top, a chrome rod.
    top = [g_point(x, top_psi, 0.006) for x in np.linspace(gx0, gx1, 16)]
    parts['chrome'].append(tube(top, 0.0035, 8))
    # The clock on its little grey panel, with a knob under it and the lighter under that.
    c0, c1 = CLOCK_X
    ccx = (c0 + c1) / 2
    for v in _proud_panel(c0, c1, GLOVEBOX_Y[0], GLOVEBOX_Y[1], 0.006, 0.003).values():
        parts['grey'].append(v)
    p, b = surface_basis(ccx, CLOCK_Y)
    p = p - b[:, 1] * 0.006
    fw, fh = CLOCK_FACE
    cw, ch = CLOCK_SIZE
    glass = _rounded_rect(fw, fh, 0.004, 4, -fh / 2)
    parts['chrome'].append(placed(_rounded_prism(_rounded_rect(cw, ch, 0.007, 4, -ch / 2), -0.006, 0.003, 0.003,
                                                 inner=glass), p, b))
    ft, fn = _cap(glass, -0.002, -1.0)
    fu = np.stack([(ft[..., 0] + fw / 2) / fw, (fh / 2 - ft[..., 2]) / fh], -1)
    faces.append(('clock_face', *placed((ft, fn), p, b), fu))
    # Its setting stem, out of the frame's foot.
    stem = tube([np.array([0.0, -0.003, -ch / 2 - 0.001]), np.array([0.0, -0.011, -ch / 2 - 0.003])], 0.0013, 6)
    parts['chrome'].append(placed(stem, p, b))
    for ky, r in ((CLOCK_Y - 0.060, 0.0085), (CLOCK_Y - 0.105, 0.0110)):
        p, b = surface_basis(ccx, ky)
        p = p - b[:, 1] * 0.006
        stem, collar, cap = _knob(r, shaft=0.008, cap_t=0.007)
        parts['chrome'] += [placed(stem, p, b), placed(collar, p, b), placed(cap, p, b)]
    # The divider: a chrome rod down between the clock's panel and the glovebox.
    pts = []
    for y in np.linspace(GLOVEBOX_Y[0] + 0.004, GLOVEBOX_Y[1] - 0.002, 8):
        pp, n = lower_surface(DIVIDER_X, y)
        pts.append(pp + n * 0.005)
    parts['chrome'].append(tube(pts, 0.0045, 8))
    # The glovebox door, a little proud in a dark seam, and its lock button.
    g0, g1 = GLOVEBOX_X
    seam = []
    for x in np.linspace(g0 + 0.003, g1 - 0.003, 14):
        col = []
        for y in np.linspace(GLOVEBOX_Y[0] + 0.003, GLOVEBOX_Y[1] - 0.003, 5):
            pp, n = lower_surface(x, y)
            col.append(pp + n * 0.0015)
        seam.append(col)
    parts['dark'].append(sweep(np.array(seam), toward=(0.0, 0.0, -1.0)))
    door = []
    for x in np.linspace(g0, g1, 14):
        col = []
        for y in np.linspace(GLOVEBOX_Y[0], GLOVEBOX_Y[1], 5):
            pp, n = lower_surface(x, y)
            col.append(pp + n * 0.005)
        door.append(col)
    door = np.array(door)
    parts['grey'].append(sweep(door, toward=(0.0, 0.0, -1.0)))
    # Its edges, back to the dash.
    for k, nx in ((0, 1.0), (-1, -1.0)):
        loop = [door[k][j] for j in range(door.shape[1])]
        base = [lower_surface(door[k][j][0], door[k][j][1])[0] for j in range(door.shape[1])][::-1]
        parts['grey'].append(end_cap(loop + base, (nx, 0.0, 0.0)))
    for j, ny in ((0, 1.0), (-1, -1.0)):
        edge = [door[i][j] for i in range(door.shape[0])]
        base = [lower_surface(door[i][j][0], door[i][j][1])[0] for i in range(door.shape[0])][::-1]
        parts['grey'].append(end_cap(edge + base, (0.0, ny, 0.0)))
    # The lock button, in the middle of the door near its top.
    p, b = surface_basis((g0 + g1) / 2, GLOVEBOX_Y[0] - 0.030)
    p = p - b[:, 1] * 0.004
    stem, collar, cap = _knob(0.0085, shaft=0.006, cap_t=0.006)
    parts['chrome'] += [placed(collar, p, b), placed(cap, p, b)]
    return {k: _join(*v) for k, v in parts.items() if v}, faces


# --- Textures ---------------------------------------------------------------------------

def _font(size, path=FONT):
    return ImageFont.truetype(path, max(int(size), 6))


def _arc_text(im, center, radius, deg, text, size, fill, outward=True):
    """Text along a circle, centered at `deg` (clockwise from up), reading clockwise; on
    the lower half (outward False) it reads the other way round so it stands upright."""
    font = _font(size)
    widths = [font.getlength(ch) for ch in text]
    total = sum(widths)
    a = -total / 2
    for ch, wch in zip(text, widths):
        mid = a + wch / 2
        a += wch
        if ch == ' ':
            continue
        ang = deg + math.degrees(mid / radius) * (1 if outward else -1)
        tile = Image.new('RGBA', (int(size * 2), int(size * 2)), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((size, size), ch, font=font, fill=fill, anchor='mm')
        rot = tile.rotate(-ang if outward else 180 - ang, resample=Image.BICUBIC)
        px, py = _polar(center, radius, ang)
        im.alpha_composite(rot, (int(px - size), int(py - size)))


def cluster_texture():
    s = CLUSTER_TEX
    px = s / (2 * FACE_R)
    c = (s / 2, s / 2)
    im = Image.new('RGBA', (s, s), NAVY + (255,))
    d = ImageDraw.Draw(im)
    # The speedometer's dial, its dots and numbers, the silver middle and the odometer.
    r = DIAL_R * px
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=DIAL)
    half = SPEEDO_SWEEP / 2
    for mph in range(0, SPEEDO_MAX + 1, 2):
        deg = -half + SPEEDO_SWEEP * mph / SPEEDO_MAX
        if mph % 10 == 0:
            p = _polar(c, 0.0405 * px, deg)
            d.text(p, str(mph), font=_font(0.0105 * px), fill=DIAL_INK, anchor='mm')
            q = _polar(c, 0.0325 * px, deg)
            d.rectangle([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], fill=DIAL_INK)
        else:
            q = _polar(c, 0.0325 * px, deg)
            d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=DIAL_INK)
    r = 0.0285 * px
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=HUB_SILVER, outline=(150, 152, 150), width=4)
    ow, oh = 0.0230 * px, 0.0058 * px
    oy = c[1] + 0.0135 * px
    d.rectangle([c[0] - ow / 2, oy - oh / 2, c[0] + ow / 2, oy + oh / 2], fill=(18, 18, 18), outline=(120, 120, 120), width=3)
    for k, ch in enumerate('72400'):
        cx = c[0] - ow / 2 + ow * (k + 0.5) / 6
        d.text((cx, oy), ch, font=_font(oh * 0.9), fill=(230, 230, 222), anchor='mm')
    cx = c[0] - ow / 2 + ow * 5.5 / 6
    d.rectangle([cx - ow / 14, oy - oh / 2 + 3, cx + ow / 14, oy + oh / 2 - 3], fill=(230, 230, 222))
    d.text((cx, oy), '0', font=_font(oh * 0.9), fill=(18, 18, 18), anchor='mm')
    # The windows in the band, with their marks and labels outside them.
    for kind, deg, (lo_mark, hi_mark), label, _ in WINDOWS:
        a = math.radians(deg)
        radial = np.array([math.sin(a), -math.cos(a)])
        across = np.array([math.cos(a), math.sin(a)])
        r0, r1 = WINDOW_R[0] * px, WINDOW_R[1] * px
        hw = WINDOW_W / 2 * px
        quad = [tuple(np.array(c) + radial * rr + across * ww) for rr, ww in ((r0, -hw), (r0, hw), (r1, hw), (r1, -hw))]
        d.polygon(quad, fill=(226, 222, 206), outline=(150, 146, 132))
        piv = np.array(c) + radial * r0
        for k in range(5):
            ang = -WINDOW_SWING + 2 * WINDOW_SWING * k / 4
            aa = math.radians(deg + ang)
            dirv = np.array([math.sin(aa), -math.cos(aa)])
            p0 = piv + dirv * (WINDOW_NEEDLE * px * (0.80 if k % 2 else 0.72))
            p1 = piv + dirv * (WINDOW_NEEDLE * px * 0.98)
            d.line([tuple(p0), tuple(p1)], fill=(60, 60, 60), width=5)
        text = f'{lo_mark} {label} {hi_mark}'
        _arc_text(im, c, 0.0815 * px, deg, text, 0.0066 * px, INK, outward=True)
    return im.convert('RGB')


def clock_texture():
    """The clock's face, after clock.png: numerals round a silver field, 10 to 2 across
    the top, 9 and 3 at the sides, 8 to 4 along the bottom; a cream dial in the middle
    with the hour marks, the F-S regulator's scale on its left, the red hands."""
    w, h = 640, 452
    im = Image.new('RGB', (w, h), (196, 198, 194))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(150, 152, 150), width=8)
    dial = (0.14 * w, 0.20 * h, 0.83 * w, 0.80 * h)
    d.rectangle(dial, fill=(226, 223, 212), outline=(120, 120, 116), width=5)
    c = np.array([0.49 * w, 0.50 * h])
    numerals = {10: (0.08, 0.15), 11: (0.33, 0.13), 12: (0.49, 0.13), 1: (0.65, 0.13), 2: (0.89, 0.15),
                9: (0.08, 0.50), 3: (0.89, 0.50), 8: (0.08, 0.86), 7: (0.33, 0.87), 6: (0.48, 0.87),
                5: (0.63, 0.87), 4: (0.88, 0.85)}
    font = _font(h * 0.13, SERIF)
    for n, (u, v) in numerals.items():
        at = (u * w, v * h)
        d.text((at[0] + 3, at[1] + 3), str(n), font=font, fill=(110, 112, 110), anchor='mm')
        d.text(at, str(n), font=font, fill=(246, 244, 236), anchor='mm')
    # The hour marks, round an oval inside the dial.
    for hour in range(12):
        a = math.radians(hour * 30)
        v = np.array([math.sin(a) * 0.24 * w, -math.cos(a) * 0.27 * h])
        d.line([tuple(c + v * 0.80), tuple(c + v)], fill=(40, 40, 42), width=7)
    # The regulator's scale, F over S.
    sx = 0.17 * w
    d.rectangle([sx - 6, 0.33 * h, sx + 6, 0.66 * h], outline=(90, 90, 90), width=2)
    for k in range(9):
        y = 0.35 * h + k * 0.29 * h / 8
        d.line([(sx + 6, y), (sx + 16, y)], fill=(70, 70, 70), width=2)
    small = _font(h * 0.06)
    d.text((sx, 0.27 * h), 'F', font=small, fill=(50, 50, 52), anchor='mm')
    d.text((sx, 0.72 * h), 'S', font=small, fill=(50, 50, 52), anchor='mm')
    # The hands at ten past ten, red, and the silver pin.
    for deg, length, width in ((10 * 30 + 5, 0.20, 12), (10 * 6, 0.30, 8)):
        a = math.radians(deg)
        v = np.array([math.sin(a), -math.cos(a)])
        d.line([tuple(c - v * h * 0.04), tuple(c + v * h * length)], fill=(196, 36, 30), width=width)
    d.ellipse([c[0] - 13, c[1] - 13, c[0] + 13, c[1] + 13], fill=(210, 212, 214), outline=(120, 120, 120), width=2)
    return im


def radio_texture():
    w, h = 128, 512
    im = Image.new('RGB', (w, h), (222, 212, 186))
    d = ImageDraw.Draw(im)
    for k, n in enumerate(['55', '6', '7', '8', '10', '12', '14', '16']):
        y = 40 + k * (h - 80) / 7
        d.line([(10, y), (34, y)], fill=(50, 50, 54), width=4)
        d.text((w * 0.62, y), n, font=_font(38), fill=(50, 50, 54), anchor='mm')
    d.line([(6, 250), (w - 6, 250)], fill=(190, 30, 26), width=5)
    return im


def palette():
    """(albedo PNG, ORM PNG, {swatch: uv}) for the dash and the wheel: alpha 0 but for
    the PAINTED swatches."""
    n = len(SWATCHES)
    albedo = Image.new('RGBA', (16 * n, 16), (0, 0, 0, 0))
    orm = Image.new('RGB', (16 * n, 16))
    uv = {}
    for i, (key, (rgb, rough, metal)) in enumerate(SWATCHES.items()):
        texel = PAINT_TEXEL[PAINTED[key]] if key in PAINTED else (*rgb, 0)
        albedo.paste(texel, (16 * i, 0, 16 * i + 16, 16))
        orm.paste((255, round(rough * 255), round(metal * 255)), (16 * i, 0, 16 * i + 16, 16))
        uv[key] = ((i + 0.5) / n, 0.5)
    return _png(albedo), _png(orm), uv


def face_material(name, image_index, emissive=0.55, metallic=0.0, roughness=0.4):
    """A textured face: lit a little from inside (a gauge's face) when `emissive` is
    above 0."""
    m = {'name': name, 'doubleSided': True,
         'pbrMetallicRoughness': {'baseColorTexture': {'index': image_index},
                                  'metallicFactor': metallic, 'roughnessFactor': roughness}}
    if emissive > 0:
        m.update({'emissiveFactor': [emissive] * 3, 'emissiveTexture': {'index': image_index}})
    return m


# --- The steering wheel -----------------------------------------------------------------

def _loft(sections, centers):
    """A closed surface through rings of points (each a closed loop), facing away from
    each ring's center: (tris, normals)."""
    grid = np.array([list(sec) + [sec[0]] for sec in sections])
    tris, nrm = sweep(grid)
    c = np.asarray(centers, float)
    mid = tris.mean(1)
    near = c[np.argmin(((mid[:, None, :] - c[None, :, :]) ** 2).sum(-1), 1)]
    if np.einsum('ij,ij->', nrm.mean(1), mid - near) < 0:
        tris, nrm = tris[:, ::-1], -nrm[:, ::-1]
    return tris, nrm


def _round_loop(cy, cz, top, bottom, deep, n=16, power=3.0):
    """A rounded-square loop in the Y-Z plane: `top` above (cy, cz), `bottom` below it,
    `deep` toward the driver and away."""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s_ = math.cos(a), math.sin(a)
        y = abs(s_) ** (2 / power) * math.copysign(1.0, s_)
        z = abs(c) ** (2 / power) * math.copysign(1.0, c)
        pts.append((cy + y * (top if y > 0 else bottom), cz + z * deep))
    return pts


def _bar_size(s):
    """The bar's (top, bottom, deep) half-sizes at s out from the hub: tallest at the hub,
    its lower edge sweeping down into the cup, slimmer outside the bands, flaring into the
    rim at the end."""
    t = min(max((s - 0.04) / 0.06, 0.0), 1.0)
    top = 0.021 - 0.005 * t
    bottom = 0.016 + 0.005 * (1 - t) + 0.016 * math.exp(-((s - 0.025) / 0.025) ** 2)
    deep = BAR_DEEP
    if s > BANDS[-1][1]:
        u = min((s - BANDS[-1][1]) / 0.033, 1.0)
        top = bottom = 0.015 - 0.004 * u
        deep = BAR_DEEP - 0.0025 * u
        inner = WHEEL_R - 2 * RIM_R
        if s > 0.175:
            f = 0.012 * (min(s, inner) - 0.175) ** 2 / (inner - 0.175) ** 2
            top, bottom = top + f, bottom + f
    return top, bottom, deep


def _bar_piece(xs, grow=0.0):
    sections, centers = [], []
    for x in xs:
        top, bottom, deep = _bar_size(abs(x))
        loop = _round_loop(BAR_Y, 0.0, top + grow, bottom + grow, deep + grow)
        sections.append([np.array([x, y, z]) for y, z in loop])
        centers.append((x, BAR_Y, 0.0))
    return _loft(sections, centers)


def _revolve_z(profile, segments=40):
    """A surface round the wheel's axis from (radius, z) pairs, facing out."""
    grid = np.array([[(r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), z)
                      for r, z in profile] for k in range(segments + 1)])
    tris, nrm = sweep(grid)
    mid = tris.mean(1)
    zc = np.mean([z for _, z in profile])
    if np.einsum('ij,ij->', nrm.mean(1), mid - np.array([0.0, 0.0, zc])) < 0:
        tris, nrm = tris[:, ::-1], -nrm[:, ::-1]
    return tris, nrm


def _disk(r, z, n=40):
    """A flat disk facing the driver, with UVs: the image's left on the driver's left."""
    ring = [np.array([r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z]) for k in range(n)]
    c = np.array([0.0, 0.0, z])
    tris = np.array([[c, ring[(k + 1) % n], ring[k]] for k in range(n)])
    nrm = np.zeros_like(tris) + np.array([0.0, 0.0, -1.0])
    uv = np.stack([0.5 - tris[..., 0] / (2 * r), 0.5 - tris[..., 1] / (2 * r)], -1)
    return tris, nrm, uv


def _horn_path(steps=48):
    """The horn ring's middle line: up under one band, round the bottom, up the other."""
    pts = []
    x_end = HORN_R
    pts.append(np.array([x_end, HORN_Y + 0.008, HORN_Z[0]]))
    for k in range(steps + 1):
        a = math.radians(180.0 - 180.0 * k / steps)
        # From the driver's left (+X) round the bottom to the right.
        x, y = HORN_R * math.cos(a), HORN_Y - HORN_R * math.sin(a)
        z = HORN_Z[0] + (HORN_Z[1] - HORN_Z[0]) * math.sin(a)
        pts.append(np.array([-x, y, z]))
    pts.append(np.array([-x_end, HORN_Y + 0.008, HORN_Z[0]]))
    return pts


def _horn_ring():
    path = _horn_path()
    sections = []
    for k, p in enumerate(path):
        t = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        t /= np.linalg.norm(t)
        side = np.cross(t, [0.0, 0.0, 1.0])
        side /= np.linalg.norm(side)
        face = np.cross(side, t)
        loop = _round_loop(0.0, 0.0, HORN_W, HORN_W, HORN_T, n=12, power=4.0)
        sections.append([p + side * a + face * b for a, b in loop])
    return _loft(sections, path)


def _plate():
    """The CHEVROLET plate on the ring's bottom: (chrome tris, normals), (face tris,
    normals, uv)."""
    w, h, t = PLATE
    slope = (HORN_Z[1] - HORN_Z[0]) / HORN_R
    up = np.array([0.0, 1.0, -slope])
    up /= np.linalg.norm(up)
    toward = np.cross(up, [1.0, 0.0, 0.0])
    toward = -toward if toward[2] > 0 else toward
    at = np.array([0.0, HORN_Y - HORN_R, HORN_Z[1]]) + toward * (HORN_T + 0.0004)
    outline = []
    for x, y in ((-w / 2, 0.0), (-w / 2 + h * 0.35, -h / 2), (w / 2 - h * 0.35, -h / 2), (w / 2, 0.0),
                 (w / 2 - h * 0.35, h / 2), (-w / 2 + h * 0.35, h / 2)):
        outline.append((x, y))
    front = [at + np.array([x, 0.0, 0.0]) + up * y + toward * t for x, y in outline]
    back = [at + np.array([x, 0.0, 0.0]) + up * y for x, y in outline]
    sides = sweep(np.array([front + [front[0]], back + [back[0]]]))
    mid = sides[0].mean(1)
    if np.einsum('ij,ij->', sides[1].mean(1), mid - (at + toward * t / 2)) < 0:
        sides = (sides[0][:, ::-1], -sides[1][:, ::-1])
    c = at + toward * t
    tris = np.array([[c, front[(k + 1) % 6], front[k]] for k in range(6)])
    if np.dot(np.cross(tris[0, 1] - tris[0, 0], tris[0, 2] - tris[0, 0]), toward) < 0:
        tris = tris[:, ::-1]
    nrm = np.zeros_like(tris) + toward
    local_x = tris[..., 0]
    local_y = np.einsum('ijk,k->ij', tris - at, up)
    uv = np.stack([0.5 - local_x / w, 0.5 - local_y / h], -1)
    return sides, (tris, nrm, uv)


def wheel_parts():
    """The steering wheel's meshes in its own frame: [(swatch, tris, normals)], and its
    textured faces: [(name, tris, normals, uv)]."""
    inner_end = BANDS[-1][1]
    rim_mid = WHEEL_R - RIM_R
    xs = np.linspace(-inner_end, inner_end, 41)
    parts = [('rim', *_torus(rim_mid, RIM_R, 96, 12)),
             ('spoke', *_bar_piece(xs))]
    for side in (1.0, -1.0):
        out_xs = side * np.linspace(inner_end - 0.002, rim_mid, 18)
        parts.append(('rim', *_bar_piece(out_xs)))
        for s0, s1 in BANDS:
            band_xs = side * np.array([s0, s0 + 0.0012, s1 - 0.0012, s1])
            sections, centers = [], []
            for x, grow in zip(band_xs, (0.0004, BAND_OUT, BAND_OUT, 0.0004)):
                top, bottom, deep = _bar_size(abs(x))
                loop = _round_loop(BAR_Y, 0.0, top + grow, bottom + grow, deep + grow)
                sections.append([np.array([x, y, z]) for y, z in loop])
                centers.append((x, BAR_Y, 0.0))
            parts.append(('chrome', *_loft(sections, centers)))
    parts.append(('spoke', *_revolve_z(HUB_CAP + HUB_CUP)))
    parts.append(('chrome', *_revolve_z([(EMBLEM_R - 0.0005, -0.0226), (EMBLEM_R + 0.0012, -0.0230),
                                         (EMBLEM_R + 0.0028, -0.0224), (EMBLEM_R + 0.0032, -0.0212)])))
    parts.append(('chrome', *_horn_ring()))
    sides, face = _plate()
    parts.append(('chrome', *sides))
    faces = [('emblem', *_disk(EMBLEM_R, -0.0232)), ('horn_plate', *face)]
    return parts, faces


def emblem_texture():
    """The hub's emblem: the blue bowtie, outlined white, on gold, in a chrome ring;
    alpha 0, so the game never paints it."""
    s = 512
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=(214, 216, 218, 0))
    d.ellipse([18, 18, s - 19, s - 19], fill=(150, 152, 156, 0))
    d.ellipse([30, 30, s - 31, s - 31], fill=(222, 224, 226, 0))
    d.ellipse([44, 44, s - 45, s - 45], fill=(196, 140, 78, 0))
    bow = [(-0.95, 0.13), (-0.25, 0.13), (-0.22, 0.32), (0.30, 0.32), (0.25, 0.13), (1.0, 0.13),
           (0.95, -0.13), (0.25, -0.13), (0.22, -0.32), (-0.30, -0.32), (-0.25, -0.13), (-1.0, -0.13)]
    k = s * 0.36
    pts = [(s / 2 + x * k, s / 2 - y * k) for x, y in bow]
    d.polygon(pts, fill=(238, 238, 232, 0))
    inset = [(s / 2 + x * k * 0.92, s / 2 - y * k * 0.80) for x, y in bow]
    d.polygon(inset, fill=(28, 58, 150, 0))
    return im


def plate_texture():
    """The horn ring's plate: CHEVROLET in dark letters on chrome; alpha 0."""
    w, h = 1024, 210
    im = Image.new('RGBA', (w, h), (205, 208, 212, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(150, 152, 158, 0), width=8)
    text = 'CHEVROLET'
    font = _font(h * 0.62, SERIF)
    widths = [d.textlength(ch, font=font) for ch in text]
    gap = (w * 0.74 - sum(widths)) / (len(text) - 1)
    x = (w - (sum(widths) + gap * (len(text) - 1))) / 2
    for ch, cw in zip(text, widths):
        d.text((x + cw / 2, h / 2), ch, font=font, fill=(52, 62, 84, 0), anchor='mm')
        x += cw + gap
    return im


def column_parts():
    """The column and the gear lever in the wheel's frame: [(swatch, tris, normals)]."""
    col = tube([np.array([0.0, 0.0, HUB_BACK - 0.01]), np.array([0.0, 0.0, COLUMN_LEN])], COLUMN_R, 16)
    collar = tube([np.array([0.0, 0.0, LEVER_FROM - 0.02]), np.array([0.0, 0.0, LEVER_FROM + 0.03])], COLUMN_R + 0.006, 16)
    d = LEVER / np.linalg.norm(LEVER)
    start = np.array([0.0, 0.0, LEVER_FROM]) + d * COLUMN_R
    bend = start + d * 0.05
    end = bend + (d + np.array([0.0, 0.25, 0.0])) / np.linalg.norm(d + np.array([0.0, 0.25, 0.0])) * (LEVER_LEN - 0.05)
    lever = tube([start, bend, end], LEVER_R, 8)
    knob = ball(end, LEVER_KNOB)
    # The clamp holding the column up under the dash.
    at = column_meets_dash()[0]
    clamp = tube([np.array([0.0, 0.0, at - 0.03]), np.array([0.0, 0.0, at + 0.02])], COLUMN_R + 0.005, 16)
    return [('black', *col), ('black', *collar), ('black', *lever), ('cream', *knob), ('black', *clamp)]
