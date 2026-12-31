"""Exhaust headers, drawn alike for every engine: a flange over a head's ports, its primaries (four
on a V8's bank, three on half a six) and the collector they end in.

An engine's script says where its ports are and gives a set's sizes as a dict: "mouth" and "axis",
where the collector starts and which way it runs; "dia", the primaries'; "out" and "run", how far
each goes straight out of its port and straight into the collector; "radius", its bends'; "neck", how
soon each is round, where the bends start close in; "merge",
how long the collector is to its pipe, the pipe's length and radius; "fluted", how deep the skin
sinks between the tubes. "mouths" are where in the collector each primary ends, in tubes' radii (across,
over); "tubes" how many there are, if not four. Everything is in inches in the engine scripts' design frame.

The primaries are a mesh skin each, from the port's shape at the flange to round, and go into the
design as meshes; the flange and collector are SolidCraft bodies.
"""
import math

import numpy as np

from engine_meshes import unit
from make_flathead import crease_normals, hull_outline, outline_commands

MOUTHS = [(1, -1), (-1, -1), (1, 1), (-1, 1)]      # each primary's place in the collector, front to back: outboard, over
SPREAD = 1.02               # between the mouths, of the tubes' diameter
FLANGE_T = 0.375
NECK = 0.5                  # out of the flange, from the port's shape to round
OUTLET = (0.375, 2.05, 0.42)        # its flange: thick; the three bolts, out from its bore's middle; round each

# About how many triangles each body is thinned to, for a script's reduce_obj().
REDUCE = [("exhaust_flange", "n700"), ("exhaust_collector_1 (", "n160"), ("exhaust_collector_-1 (", "n160"), ("exhaust_collector_flange", "n300"),
          ("exhaust_collector", "n700"), ("exhaust_bore", "n40"), ("exhaust_bolts", "n48")]


def wrap(circles):
    """The circles [(center, r)] that lie on the outline round them all, in order round it,
    counterclockwise, for hull_outline(). One between two ears is on it once each side of them."""
    pts = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t), k) for k, (c, r) in enumerate(circles)
           for t in np.linspace(0, 2 * math.pi, 180, endpoint=False)]
    pts.sort()
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    chains = []
    for run in (pts, pts[::-1]):
        chain = []
        for q in run:
            while len(chain) > 1 and turn(chain[-2], chain[-1], q) <= 1e-9:
                chain.pop()
            chain.append(q)
        chains += chain[:-1]
    order = [q[2] for q in chains]
    return [circles[k] for i, k in enumerate(order) if k != order[i - 1]]


def wrapped(circles, first=1):
    """Sketch commands for the outline round circles, whichever of them lie on it."""
    return outline_commands(*hull_outline(wrap(circles)), first=first)


def level(s, axis):
    """The way across a collector, out from bank s, square to its axis."""
    y = np.array([0.0, s, 0.0])
    return unit(y - (y @ axis) * axis)


def routes(h, s, mouth, ports):
    """The way bank s's primaries run, front to back: each one's corners in 3D, from its port's
    middle on the head's face to inside the collector, and the collector's axis. ports are (middle,
    way out) each. A set's "via" has corners between, by the primary's number."""
    axis = unit(h["axis"])
    across = level(s, axis)
    over = unit(np.cross(axis, across)) * s
    over = over if over[0] > 0 else -over       # the mouths' back pair
    out = []
    for k, (i, j) in enumerate(h.get("mouths", MOUTHS)):
        p0, n = ports[k]
        end = mouth + SPREAD * h["dia"] / 2 * (i * across + j * over)
        via = [np.array([mouth[0] + x, s * y, z]) for x, y, z in h.get("via", {}).get(k, ())]
        out.append([p0, p0 + h["out"][k] * n, *via, end - h["run"][k] * axis, end + 0.4 * axis])
    return out, axis


def bent(points, radius):
    """A tube's path through its corners, each turned at a radius: for each corner the piece from
    halfway along the leg before it to halfway along the one after, as (start, bend's start, its
    middle, its end, end), all in one plane. The first and last pieces run to the path's ends."""
    pts = [np.asarray(p, float) for p in points]
    out = []
    for k in range(1, len(pts) - 1):
        a, b, c = pts[k - 1:k + 2]
        u, v = unit(b - a), unit(c - b)
        t = radius * math.tan(math.acos(np.clip(u @ v, -1, 1)) / 2)
        q0, q1 = b - t * u, b + t * v
        out.append((a if k == 1 else (a + b) / 2, q0, q0 + radius * unit(v - (v @ u) * u), q1, c if k == len(pts) - 2 else (b + c) / 2))
        for leg, room in ((q0, (out[-1][0] - b) @ -u), (q1, (out[-1][-1] - b) @ v)):
            if t > room + 1e-6:
                raise ValueError(f"no room for the bend at corner {k}: {t:.2f} in {room:.2f}")
    return out


def primary(h, route, n, bore, square=6, sides=20):
    """A primary's mesh: one skin from its port's shape at the flange, bore across and tall with
    corners as square as a power of that says, round before its first bend, to inside the collector."""
    bw, bh = bore
    ra, start, neck = h["dia"] / 2, FLANGE_T - 0.01, h.get("neck", NECK)
    turn = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    port = (np.abs(np.cos(turn) / (bw / 2 + 0.08)) ** square + np.abs(np.sin(turn) / (bh / 2 + 0.08)) ** square) ** (-1 / square)
    # Down its middle: (point, way, how round it is), the neck first, then a ring each 14 degrees of a bend.
    line = [(route[0] + (start + neck * t) * n, n, t * t * (3 - 2 * t)) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    for a, q0, c, q1, b in bent([line[-1][0], *route[1:]], h["radius"]):
        v0, v1 = (q0 - c) / h["radius"], (q1 - c) / h["radius"]
        w = math.acos(np.clip(v0 @ v1, -1, 1))
        steps = max(2, math.ceil(math.degrees(w) / 14))
        for t in np.linspace(0, 1, steps + 1):
            v = (math.sin((1 - t) * w) * v0 + math.sin(t * w) * v1) / math.sin(w)
            line.append((c + h["radius"] * v, unit(np.cross(np.cross(v0, v1), v)), 1.0))
    line.append((route[-1], line[-1][1], 1.0))
    e1, rings = np.array([1.0, 0.0, 0.0]), []
    for p, way, t in line:
        e1 = unit(e1 - (e1 @ way) * way)
        e2 = np.cross(way, e1)
        r = (port + (ra - port) * t)[:, None]
        rings.append(p + r * (np.cos(turn)[:, None] * e1 + np.sin(turn)[:, None] * e2))
    tris = []
    for i in range(len(rings) - 1):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            tris += [[a, b, b + sides], [a, b + sides, a + sides]]
    p, nr, i = crease_normals(np.vstack(rings), np.array(tris), 45.0)
    return p, nr, np.asarray(i, dtype=np.uint32).ravel()


def section(a, r, t, fluted, n=48, tubes=4):
    """The collector's outline a share t of the way down from the primaries' mouths, as (across,
    over): round tubes of radius a, two by two (or three round the middle, one of them straight
    across), in a skin that sinks between them as much as fluted says, turning into a pipe of
    radius r."""
    half, first = math.pi / tubes, math.pi / 4 if tubes == 4 else 0.0
    far = a / math.sin(half)                                # the tubes' middles from the collector's
    skin = far * math.cos(half) + a                         # and the flat across two of them
    pts = []
    for q in np.linspace(0, 2 * math.pi, n, endpoint=False):
        p = abs((q - first + half) % (2 * half) - half)     # from the nearest tube's middle
        lobe = far * math.cos(p) + math.sqrt(max(a * a - (far * math.sin(p)) ** 2, 0.0))
        side = half - p                                     # from the seam between two
        flat = skin / math.cos(side)
        if side <= math.atan(a / skin):
            sunk = max(min(lobe, flat), 0.75 * skin)
            lobe = flat + (sunk - flat) * fluted * (1 - t) ** 0.5
        k = t * t * (3 - 2 * t) if fluted else t * t     # without flutes, full width longer
        out = lobe + 0.05 + (r - lobe - 0.05) * k
        pts.append((out * math.cos(q), out * math.sin(q)))
    return pts


def flange(d, s, origin, up, n, outline, ports, bore, bolts, hole=0.2):
    """Bank s's flange on its head's face: outline, ports and bolts are (x, v) from origin along the
    bank and up the face, bore (across, tall, corner)."""
    bw, bh, bc = bore
    at = lambda x, v=0.0, out=0.0: origin + np.array([x, 0.0, 0.0]) + v * up + out * n
    pts = lambda to2d, ring: [to2d(at(x, v)) for x, v in ring]

    def ccw(ring):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
        return ring if area > 0 else ring[::-1]
    sk, to2d = d.plane(at(0.0), (1, 0, 0), n, f"Header flange {s}")
    d.poly(ccw(pts(to2d, outline)))
    for x, v in bolts:
        d.circle(to2d(at(x, v)), hole)
    for x, v in ports:
        d.rounded(to2d(at(x - bw / 2, v - bh / 2)), to2d(at(x + bw / 2, v + bh / 2)), bc)
    d.finish()
    d.extrude(sk, f"exhaust_flange_{s}", FLANGE_T)
    sk, to2d = d.plane(at(0.0, 0.0, FLANGE_T - 0.03), (1, 0, 0), n, f"Header bores {s}")
    for x, v in ports:
        d.rounded(to2d(at(x - bw / 2, v - bh / 2, 0.0)), to2d(at(x + bw / 2, v + bh / 2, 0.0)), bc)
    d.finish()
    d.extrude(sk, f"exhaust_bore_{s}", 0.02)


def bolts(d, s, origin, up, n, spots, size=0.44, high=0.25):
    """The bolts through bank s's flange: spots are (x, v), as flange()'s."""
    for k, (x, v) in enumerate(spots):
        at = origin + np.array([x, 0.0, 0.0]) + v * up + FLANGE_T * n
        sk, to2d = d.plane(at, (1, 0, 0), n, f"Header bolt {s} {k}")
        d.circle(to2d(at), 0.27)
        d.finish()
        d.extrude(sk, f"exhaust_bolts_{s} ({10 + 20 * k})", 0.05)
        sk, to2d = d.plane(at, (1, 0, 0), n, f"Header bolt head {s} {k}")
        d.hexagon(to2d(at), size)
        d.finish()
        d.extrude(sk, f"exhaust_bolts_{s} ({20 + 20 * k})", 0.05 + high)


def collector(d, s, h, mouth, axis):
    """Bank s's collector over its primaries' ends, its pipe and the three-bolt flange."""
    ra = h["dia"] / 2
    length, pipe, r = h["merge"]
    across = level(1, axis)
    sks = []
    for j, t in enumerate(np.linspace(0, 1, 6)):
        sk, _ = d.plane(mouth + length * t * axis, across, axis, f"Collector {s} {j}")
        d.poly(section(SPREAD * ra, r, float(t), h["fluted"], tubes=h.get("tubes", 4)))
        d.finish()
        sks.append(sk)
    d.loft(f"exhaust_collector_{s}", sks)
    end = mouth + (length + pipe) * axis
    d.cylinder(f"exhaust_collector_{s} (10)", mouth + (length - 0.01) * axis, axis, 2 * r, pipe + 0.02)
    thick, bolt, ear = OUTLET
    out = bolt + r - 1.5
    spots = [(out * math.cos(q), out * math.sin(q)) for q in (math.pi / 2 + 2 * math.pi * k / 3 for k in range(3))]
    sk, _ = d.plane(end, across, axis, f"Collector flange {s}")
    d.c += wrapped([((0.0, 0.0), r + 0.22), *[(q, ear) for q in spots]])
    for q in spots:
        d.circle(q, 0.2)
    d.circle((0.0, 0.0), r - 0.07)
    d.finish()
    d.extrude(sk, f"exhaust_collector_flange_{s}", thick)
    d.cylinder(f"exhaust_bore_{s} (10)", end + 0.01 * axis, axis, 2 * r - 0.16, 0.02)
