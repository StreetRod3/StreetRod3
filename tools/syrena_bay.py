"""The Syrena Sport's engine bay: the lid cut free of the shell, the firewall, the inner fenders,
the wheel tubs behind them and the tin beside the engine; and the front wheels' wells. For tools/syrena_to_glb.py.

The engine is a VW 1600 with the flat cooling, on the Beetle's transaxle (tools/vw_pancake.py), so
the bay is behind the back axle. None of this is on the 1961 drawing: the real car's engine was in
front and this was its trunk. The lid's line is the shell's own.

Meters, in the car's frame: +X the driver's side, +Y up from the ground, +Z the nose.
"""
import math

import numpy as np
from challenger_interior import grid_tris

AXLE_PX = 774.0                 # the back axle in the drawing's side view
FRONT_PX = 247.3                # the front axle
WHEEL_Y = 0.3255                # and how high it is, on the game's tire; the drawing has 0.335
CRANK_Y = WHEEL_Y + 0.055       # the crank over it, as on the transaxle
SIDE = 0.485                    # the inner fenders, either side of the middle
WALL_BACK = 0.112               # the firewall, this far behind the axle; the engine's flange is at 0.150
TIN_Y = CRANK_Y + 0.0315        # level with the engine's own tin
ENGINE_TIN = 0.336              # out to here
TIN_BACK = 0.480                # its rear end, ahead of the heater's hoses
BELL_R = 0.190                  # the arch over the transaxle's bell
STARTER, STARTER_R = (-0.137, CRANK_Y + 0.098), 0.082     # and round the starter, which sits high on the right
SHOULDER_Y = 0.66               # above this the firewall leans forward to the lid's edge
TUB_R = 0.375
CABIN_HALF = 0.592              # the cabin's wall ends here; in from it the tub is round
WELL_R, WELL_TOP, WELL_IN = 0.352, 0.398, 0.340     # the front wells: radius behind and over the tire, inner wall
# The shock absorbers' pockets in the back tubs' walls: how deep, and from where to where (ahead of the axle, up).
SHOCK_DEEP, SHOCK_LO, SHOCK_HI = 0.085, (-0.080, 0.410), (0.066, 0.640)
AXLE_HOLE = 0.105               # room for the wheel bearing's housing to swing 5 cm up
LID_THICK = 0.010               # thin: the air cleaners are close under it
GAP = 0.004


def cut_lid(shell):
    """Which of the shell's triangles are the lid: all that can be reached from its middle
    without crossing the groove round it."""
    f, n = shell.faces, shell.nrm
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    t = np.tile(np.arange(len(f)), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, t = e[o], t[o]
    same = (e[1:] == e[:-1]).all(1)
    a, b = t[:-1][same], t[1:][same]
    smooth = (n[a] * n[b]).sum(1) > math.cos(math.radians(14))
    beside = [[] for _ in f]
    for i, j in zip(a[smooth], b[smooth]):
        beside[i].append(j)
        beside[j].append(i)
    mid = shell.tris.mean(1)
    top = np.nonzero(n[:, 1] * np.sign(n[:, 1]) > 0.5)[0]
    start = top[np.argmin(np.linalg.norm(mid[top] - shell.hit(1, 1, np.array([0.02, 0, shell.lid_z]))[0], axis=1))]
    seen, stack = {start}, [start]
    while stack:
        for j in beside[stack.pop()]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
    on = np.zeros(len(f), bool)
    on[list(seen)] = True
    return on


def rim(shell, on):
    """The lid's edge as one closed loop of vertex numbers."""
    f = shell.faces[on]
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    have = {tuple(q) for q in e}
    after = {a: b for a, b in have if (b, a) not in have}
    start = max(after, key=lambda v: shell.pos[v, 2])
    loop = [start]
    while after[loop[-1]] != start:
        loop.append(after[loop[-1]])
    assert len(loop) == len(after), 'the lid has more than one edge'
    return np.array(loop)


def lid(shell, parts, on):
    """Its skin, an edge turned down all round, the inner sheet and two channels along it."""
    f, used = shell.faces[on], np.unique(shell.faces[on])
    parts['lid:paint'].append(shell.tris[on])
    nrm = np.zeros_like(shell.pos)
    for k in range(3):
        np.add.at(nrm, f[:, k], shell.nrm[on])
    size = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, size, out=np.zeros_like(nrm), where=size > 0)
    if nrm[used, 1].mean() < 0:
        nrm = -nrm
    loop = rim(shell, on)
    under = shell.pos - nrm * LID_THICK
    edge = shell.pos[loop]
    parts['lid:paint'].append(grid_tris(np.array([edge, under[loop]]), closed_u=True))
    parts['lid:paint'].append(under[f][:, ::-1])
    z0, z1 = edge[:, 2].max(), edge[:, 2].min()
    for x in (-0.22, 0.22):
        rows = []
        along = np.linspace(z0 - 0.06, z1 + 0.05, 26)
        for z, tall in zip(along, np.interp(np.arange(26), [0, 1, 24, 25], [0, 1, 1, 0])):
            where = shell.hit(1, 1, np.array([x, 0, z]))[0]
            y = where[1] - LID_THICK
            rows.append([[x + d, y - h * tall, z] for d, h in ((-0.034, 0.0), (-0.024, 0.003), (-0.019, 0.009), (0.019, 0.009), (0.024, 0.003), (0.034, 0.0))])
        parts['lid:paint'].append(grid_tris(np.array(rows)))
    return z0


def skin_y(shell, x, z):
    """The underside of the body's top over a point."""
    got = shell.hit(1, 1, np.array([x, 0, z]))
    return None if got is None else got[0][1] - GAP


def pressing(u, v, lo, hi, r=0.03, soft=0.012):
    """1 inside a round-cornered field, falling to 0 over its edge: for relief pressed in a panel."""
    c, h = (np.array(lo) + hi) / 2, (np.array(hi) - lo) / 2 - r
    a, b = np.maximum(np.abs(u - c[0]) - h[0], 0), np.maximum(np.abs(v - c[1]) - h[1], 0)
    return np.clip((r - np.hypot(a, b)) / soft, 0, 1)


def firewall(shell, parts, axle, front):
    z = axle - WALL_BACK
    xs = np.unique(np.concatenate([np.linspace(-SIDE, SIDE, 79), BELL_R * np.sin(np.linspace(-1.45, 1.45, 41)),
                                   STARTER[0] + STARTER_R * np.sin(np.linspace(-1.55, 1.55, 31))]))
    low = np.full(len(xs), TIN_Y)
    over = np.abs(xs) < BELL_R
    low[over] = np.maximum(TIN_Y, CRANK_Y + np.sqrt(BELL_R ** 2 - xs[over] ** 2))
    over = np.abs(xs - STARTER[0]) < STARTER_R
    low[over] = np.maximum(low[over], STARTER[1] + np.sqrt(STARTER_R ** 2 - (xs[over] - STARTER[0]) ** 2))
    top = np.array([skin_y(shell, x, front + 0.012) for x in xs])
    rows = []
    for t in np.r_[np.linspace(0, 1, 27), np.linspace(1.06, 2, 13)]:
        y = low + np.minimum(t, 1) * (SHOULDER_Y - low) + np.maximum(t - 1, 0) * (top - SHOULDER_Y)
        lean = np.maximum(t - 1, 0)
        press = sum(pressing(xs, y, (c - 0.055, 0.565), (c + 0.055, 0.645), 0.022) for c in (-0.41, 0.41))
        press = press + sum(pressing(xs, y, (min(a, b), CRANK_Y + 0.060), (max(a, b), 0.548), 0.03) for a, b in ((0.225, 0.455), (-0.225, -0.455)))
        rows.append(np.stack([xs, y, np.full(len(xs), z) + lean * (front + 0.012 - z) + 0.007 * press], -1))
    parts['paint'].append(grid_tris(np.array(rows)))
    # A flange turned forward along the bottom and over the bell, which the seals sit on.
    parts['paint'].append(grid_tris(np.array([rows[0], rows[0] + [0, 0, 0.014]])))
    # The insulation: a board over the middle, held by round clips.
    bx = np.unique(np.r_[np.linspace(-0.335, 0.335, 41), xs[np.abs(xs) < 0.33]])
    foot = np.interp(bx, xs, low) + 0.018
    foot = np.maximum(foot, CRANK_Y + 0.070)
    face = [np.stack([bx, foot + t * (SHOULDER_Y - 0.012 - foot), np.full(len(bx), z - 0.009)], -1) for t in np.linspace(0, 1, 5)]
    ring = np.concatenate([face[0], [r[-1] for r in face[1:]], face[-1][-2::-1], [r[0] for r in face[-2:0:-1]]])
    parts['board'] += [grid_tris(np.array(face)), grid_tris(np.array([ring, ring + [0, 0, 0.009]]), closed_u=True)]
    for x, y in ((-0.29, 0.485), (0.29, 0.485), (-0.29, 0.625), (0.29, 0.625), (-0.1, 0.625), (0.1, 0.625), (-0.25, 0.560), (0.25, 0.560)):
        t = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        parts['dark'].append(grid_tris(np.array([np.stack([x + r * np.cos(t), y + r * np.sin(t), np.full(14, z - 0.009 - h)], -1)
                                                 for r, h in ((0.013, 0.0), (0.012, 0.003), (0.001, 0.004))]), closed_u=True))


def inner_fenders(shell, parts, axle, front):
    """A panel down each side of the bay, from under the body's skin to the tin, and on down to
    the tail panel's edge behind it. Pressed fields stiffen it, proud on the bay's side."""
    z0 = max(front + 0.012, axle - WALL_BACK + 0.001)
    back = shell.hit(2, -1, np.array([SIDE, 0.45, 0]))[0][2] + 0.004
    zs = np.linspace(z0, back, 58)
    wall = axle - WALL_BACK
    rows = []
    tops = np.array([skin_y(shell, SIDE, z) or np.nan for z in zs])
    tops = np.interp(zs, zs[np.isfinite(tops)][::-1] if zs[0] > zs[-1] else zs[np.isfinite(tops)],
                     tops[np.isfinite(tops)][::-1] if zs[0] > zs[-1] else tops[np.isfinite(tops)]) if np.isnan(tops).any() else tops
    # Behind the tin the panel goes on down; ahead of the firewall it only backs its lean.
    low = np.interp(axle - zs, [0, WALL_BACK - 0.001, WALL_BACK, TIN_BACK, TIN_BACK + 0.03], [SHOULDER_Y - 0.02, SHOULDER_Y - 0.02, TIN_Y, TIN_Y, 0.30])
    tail_y = np.linspace(0.29, 0.75, 24)
    tail_z = np.array([(shell.hit(2, -1, np.array([SIDE, q, 0])) or [np.array([0, 0, back])])[0][2] + 0.003 for q in tail_y])
    for t in np.linspace(0, 1, 34):
        y = low + t * (tops - low)
        u = axle - zs
        press = pressing(u, y, (0.150, 0.450), (0.300, 0.655)) + pressing(u, y, (0.325, 0.450), (0.460, 0.620)) + pressing(u, y, (0.505, 0.345), (0.640, 0.555))
        tail = np.interp(y, tail_y, tail_z)
        rows.append(np.stack([np.full(len(zs), SIDE) - 0.007 * press, y, np.maximum(zs, tail)], -1))
    m = grid_tris(np.array(rows))
    parts['paint'] += [m, (m * [-1, 1, 1])[:, ::-1]]
    # Its foot turned in, for the tin to screw to.
    keep = (axle - zs >= WALL_BACK) & (axle - zs <= TIN_BACK)
    foot = rows[0][keep]
    m = grid_tris(np.array([foot, foot - [0.016, 0, 0]]))
    parts['paint'] += [m, (m * [-1, 1, 1])[:, ::-1]]
    return wall


def arch_line(shell, axle):
    """The edge of a wheel's arch, as distance from the axle by angle from straight back,
    over the top, to straight ahead."""
    e = np.concatenate(shell.runs[:1])
    e = e[(e[:, 0] > 0.5) & (np.abs(e[:, 2] - axle) < 0.52)]
    d = np.stack([axle - e[:, 2], e[:, 1] - WHEEL_Y], 1)
    a, r = (np.arctan2(d[:, 1], d[:, 0]) + math.pi / 2) % (2 * math.pi) - math.pi / 2, np.hypot(*d.T)
    ok = (d[:, 1] > -0.06) & (r < 0.52)
    o = np.argsort(a[ok])
    return a[ok][o], r[ok][o], e[ok][o][:, 0]


def front_wells(shell, parts, axle):
    """Round each front wheel, from the arch's edge in to a wall that a tire turned 32 degrees
    clears. The footwell is close behind, so there is more room over the tire than behind it."""
    a, r, half = arch_line(shell, axle)
    t = np.linspace(a[0], a[-1], 61)
    edge, edge_x = np.interp(t, a, r), np.interp(t, a, half)
    c, s = np.cos(t), np.sin(t)
    round_ = WELL_R + (WELL_TOP - WELL_R) * np.maximum(0, s) ** 3
    rows = []
    for x, rad in ([(edge_x - 0.002, edge + 0.002), (edge_x - 0.005, edge + 0.002)]
                   # Over the tire it opens out right behind the lip; behind it, by the footwell.
                   + [(edge_x - 0.005 - k * 0.012, np.where(s > 0.7, edge + 0.002 + k * (round_ - edge - 0.002), edge + 0.002)) for k in (0.5, 1.0)]
                   + [(0.62, np.where(s > 0.7, round_, (edge + round_) / 2)), (0.59, round_), (0.50, round_), (0.42, round_), (WELL_IN + 0.024, round_), (WELL_IN + 0.012, round_ - 0.003), (WELL_IN + 0.004, round_ - 0.013)]
                   + [(WELL_IN, (round_ - 0.035) * k) for k in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0)]):
        q = np.stack(np.broadcast_arrays(x, WHEEL_Y + rad * s, axle - rad * c), -1).copy()
        for p in q:         # under the skin all the way
            y = skin_y(shell, p[0], p[2])
            if y is not None:
                p[1] = min(p[1], y - 0.004)
        rows.append(q)
    m = grid_tris(np.array(rows))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]


def tubs(shell, parts, axle):
    """Round each back wheel: from the arch's edge in to the inner fender's line, closed there
    but for a hole the axle swings in. The cabin's shelf is cut away for it (TUB_AT in
    tools/syrena_interior.py), behind the trim of the wheel housings."""
    a, r, half = arch_line(shell, axle)
    t = np.linspace(a[0], a[-1], 61)
    edge, edge_x = np.interp(t, a, r), np.interp(t, a, half)
    c, s = np.cos(t), np.sin(t)

    def row(x, rad):
        return np.stack(np.broadcast_arrays(x, WHEEL_Y + rad * s, axle - rad * c), -1).copy()

    # It opens out from the arch to clear the tire, then runs straight in.
    big = np.maximum(edge + 0.012, TUB_R)
    inside = SIDE + 0.003
    rows = [row(edge_x - 0.002, edge + 0.004), row(edge_x - 0.012, edge + 0.008), row(edge_x - 0.040, (edge + big) / 2 + 0.006), row(edge_x - 0.070, big)]
    # Under the fender's skin all the way.
    for q in rows:
        for p in q:
            y = skin_y(shell, p[0], p[2])
            if y is not None:
                p[1] = min(p[1], y - 0.004)
    deep = rows[-1][:, 0]
    for k in np.linspace(0, 1, 4)[1:]:
        rows.append(row(deep + k * (CABIN_HALF - deep), big + k * (TUB_R - big)))
    for x, rad in ((0.55, TUB_R), (inside + 0.024, TUB_R), (inside + 0.012, TUB_R - 0.003), (inside + 0.004, TUB_R - 0.013), (inside, TUB_R - 0.035)):
        rows.append(row(np.full(len(t), x), np.full(len(t), rad)))
    for k in np.linspace(0, 1, 16)[1:]:
        q = row(np.full(len(t), inside), np.full(len(t), (TUB_R - 0.035) * (1 - k) + AXLE_HOLE * k))
        # The pocket the shock absorber stands in, up from the axle.
        q[:, 0] -= SHOCK_DEEP * pressing(q[:, 2] - axle, q[:, 1], SHOCK_LO, SHOCK_HI, 0.02, 0.012)
        rows.append(q)
    m = grid_tris(np.array(rows))
    parts['undercoat'] += [m, (m * [-1, 1, 1])[:, ::-1]]


def tin(parts, axle):
    """The shelf from the engine's own tin out to the inner fenders and forward to the firewall,
    in a node of its own: it comes off with the engine."""
    out = []
    for s in (1, -1):
        z0, z1 = axle - WALL_BACK - 0.002, axle - TIN_BACK
        # The right bank sits 37 mm farther back.
        ends = axle - 0.318 + (0.172 if s > 0 else 0.135)
        xs = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
        # The strip along the firewall stands a little higher, over the exhaust's front flanges.
        for za, zb, inner, up in ((z0, ends + 0.008, BELL_R + 0.004, 0.012), (ends + 0.014, z1, ENGINE_TIN, 0.0)):
            x = inner + xs * (SIDE - 0.002 - inner)
            rows = [np.stack([s * x, np.full(5, TIN_Y + 0.001 + up), np.full(5, z)], -1) for z in np.linspace(za, zb, 9)]
            out.append(grid_tris(np.array(rows)))
        # A bead along it, and its rear edge turned down.
        th = np.linspace(0, math.pi, 7)
        xm = (ENGINE_TIN + SIDE) / 2
        out.append(grid_tris(np.array([np.stack([s * (xm + 0.006 * np.cos(th)), TIN_Y + 0.001 + 0.005 * np.sin(th) * e, np.full(7, z)], -1)
                                       for z, e in zip(np.linspace(ends - 0.02, z1 + 0.02, 6), (0, 1, 1, 1, 1, 0))])))
        out.append(grid_tris(np.array([[[s * x, TIN_Y + 0.001 - h, z1] for x in (ENGINE_TIN, SIDE - 0.002)] for h in (0, 0.018)])))
        # The rubber between it and the engine's tin.
        th = np.linspace(0, 2 * math.pi, 9)[:-1]
        parts['tin:rubber'].append(grid_tris(np.array([np.stack([s * (ENGINE_TIN + 0.005 * np.cos(th)), TIN_Y + 0.002 + 0.005 * np.sin(th), np.full(8, z)], -1)
                                                       for z in np.linspace(ends, z1, 12)]), closed_u=True))
        for z in np.linspace(z0 - 0.05, z1 + 0.04, 4):
            t = np.linspace(0, 2 * math.pi, 12, endpoint=False)
            parts['tin:aluminum'].append(grid_tris(np.array([np.stack([s * (SIDE - 0.012) + r * np.cos(t), np.full(12, TIN_Y + h), z + r * np.sin(t)], -1)
                                                             for r, h in ((0.007, 0.001), (0.007, 0.004), (0.0005, 0.005))]), closed_u=True))
    parts['tin:tin'] += out


def build(shell, parts, scale, axle):
    """Everything but the lid's hinges and badge. Returns the lid's front edge, where it turns."""
    shell.scale = scale
    front = lid(shell, parts, shell.lid)
    firewall(shell, parts, axle, front)
    inner_fenders(shell, parts, axle, front)
    tubs(shell, parts, axle)
    front_wells(shell, parts, axle + (AXLE_PX - FRONT_PX) * scale)
    tin(parts, axle)
    return front
