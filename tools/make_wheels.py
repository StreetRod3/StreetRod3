#!/usr/bin/env python3
"""Build a parametric wheel in SolidCraft and export it as a game GLB.

    python3 tools/make_wheels.py mag                   # 15x7, the stock size
    python3 tools/make_wheels.py mag --size 14x6
    python3 tools/make_wheels.py mag --size 15x8 --backspace 4.5 --set spokes=6 --set lugs=6
    python3 tools/make_wheels.py syrena                # 15x4, the Syrena Sport's own
    python3 tools/make_wheels.py starliner             # 15x5, the 1953 Studebaker's
    python3 tools/make_wheels.py moon                  # a smooth racing disc

Six designs share one rim (the Torq Thrust is drawn on its own, by tools/torq_wheel.py):

  mag    five windows in a dished disc round a flat hub pad (American Racing's
         magnesium drag wheel)
  steel  a stamped steel center with round vents, painted black, under a chrome
         dog-dish hubcap
  c1     the same steel wheel under a full chrome wheel cover, as on the C1 Corvette
  moon   the same steel wheel under a plain spun aluminum disc that snaps on: a shallow
         dome with a rolled edge, brushed in circles (reference/parts/wheel-moon)
  syrena a narrow steel wheel under the Syrena Sport's cover (tools/syrena_cover.py)
  starliner a body-color steel wheel under the 1953 Studebaker Commander's chrome disc
         (AC-2314 in the parts catalog): a dished ring round a tall cone with a gold
         center

The game's tire (make_tires.py) is drawn for a 7 inch rim, so the game's wheels are all
15x7, but for the Syrena's, which has a 145 mm tire of its own (make_tires.py 145/93R15
--rim-width 4), and the Studebaker's, which has a whitewall (make_tires.py 7.10-15).

Writes resources/wheels/wheel-DESIGN-SIZE.sc, the SolidCraft design (open it in
SolidCraft, change a parameter and it rebuilds), and the full mesh, wheel-DESIGN-SIZE.glb, in
reference/parts/wheels/full/ (the Starliner's in reference/cars/53-Studebaker/full/). The game's
lighter ones, in assets/parts, are made from those by tools/wheel_light.py and
tools/starliner_wheel_light.py.
Both are LFS files (.gitattributes). Needs SolidCraft's command line: `solidcraft-cli`
on PATH (running the SolidCraft AppImage once puts it there), or --solidcraft with the
path to it or to the AppImage. A wheel takes a minute or two; SolidCraft's kernel is
slow on some sizes (14x6 takes several).

The design: the wheel axis is SolidCraft's Z, outboard toward +Z, the hub mounting face
on Z = 0. Rim and face are one outline on the YZ plane revolved as a single body
(joining a separate face onto the rim takes SolidCraft minutes), then the lug holes and
the windows are cut along the axis. The windows stop inside the drop well's radius so
the cuts never reach the barrel. Every coordinate is an expression over the design's
parameters, all in inches.

The hubcap or cover of a steel wheel is a second body, "Cap", revolved on its own; the
cuts reach only the wheel. The moon disc's brushed finish is drawn here too (brush_marks()).
The Syrena's cover is drawn in Python and goes into the design
as exact meshes.

The GLB: the rim alone (no tire), real size in meters, Y up, the axle along X with the
outboard face toward -X (the cars' wheel mounts turn that side out on both sides of the
car), the origin on the axle midway between the flange tips, which is
where make_tires.py puts the middle of the tire. One mesh per body: the wheel in its
finish (aluminum, or black paint for steel) and a steel wheel's cap in chrome.
"""
import argparse
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RIM_PARAMS = [
    # name, expression, comment
    ("rim_dia", "15 in", "bead seat diameter (the tire size)"),
    ("rim_width", "7 in", "width between the flanges (the rim size)"),
    ("backspace", "4 in", "inboard edge to the hub mounting face"),
    ("flange_h", "0.7 in", "flange height above the bead seat"),
    ("flange_t", "0.25 in", "flange thickness"),
    ("flange_curl", "0.3 in", "how far the flange tip leans out past its root"),
    ("wall", "0.22 in", "barrel wall thickness"),
    ("seat_w", "1.0 in", "outboard bead seat width"),
    ("well_d", "0.6 in", "drop well depth"),
    ("well_w", "2.0 in", "drop well floor width"),
    ("center_bore", "3.0 in", "center bore diameter"),
    ("hub_t", "0.9 in", "hub thickness, mounting face to lug seats"),
    ("spokes", "5", "number of spokes"),
    ("lugs", "5", "number of lug holes"),
    ("bolt_circle", "4.5 in", "lug bolt circle diameter"),
    ("lug_hole", "0.6 in", "lug hole diameter"),
    ("lug_angle", "36 deg", "lug pattern rotation from the first spoke"),
]

FACE_PARAMS = {
    "mag": [
        ("hub_dia", "6.2 in", "flat hub pad diameter"),
        ("face_lip", "0.45 in", "outboard edge back to the disc front at the barrel"),
        ("spoke_t", "0.75 in", "disc thickness along the axis at the barrel"),
        ("dish", "0.35 in", "how far the disc bows in between hub and barrel"),
        ("spoke_w_in", "2.0 in", "spoke width at the hub end"),
        ("spoke_w_out", "1.5 in", "spoke width at the rim end"),
        ("win_in", "3.3 in", "radius where the windows start"),
        ("win_gap", "0.15 in", "band left between the windows and the drop well radius"),
        ("win_r_in", "0.3 in", "window corner radius at the hub end"),
        ("win_r_out", "0.6 in", "window corner radius at the rim end"),
    ],
}
STEEL_PARAMS = [
    ("disc_t", "0.2 in", "steel thickness of the center disc"),
    ("hub_dia", "6.0 in", "flat hub pad diameter"),
    ("seat_in_dia", "7.2 in", "inner diameter of the flat ring the hubcap sits on"),
    ("seat_dia", "9.6 in", "outer diameter of that ring"),
    ("seat_z", "1.6 in", "how far the ring stands out from the mounting face"),
    ("face_lip", "0.7 in", "outboard edge back to the disc front at the barrel"),
    ("dish", "0.25 in", "how far the disc bows in between the ring and the barrel"),
    ("vents", "6", "number of round vents"),
    ("vent_dia", "1.3 in", "vent diameter"),
    ("vent_circle", "11.2 in", "diameter of the circle the vents sit on"),
    ("vent_angle", "0 deg", "vent pattern rotation"),
    ("cap_t", "0.08 in", "hubcap or cover thickness"),
]
FACE_PARAMS["steel"] = STEEL_PARAMS + [
    ("cap_dia", "9.2 in", "dog-dish hubcap diameter"),
    ("cap_h", "1.0 in", "how far the hubcap's middle stands out from its rim"),
]
FACE_PARAMS["c1"] = STEEL_PARAMS + [
    ("cover_in", "0.1 in", "how far the wheel cover's edge sits inside the bead seat"),
    ("cover_back", "0.15 in", "how far the cover's edge sits back from the flange root"),
    ("cover_ridge", "0.35 in", "height of the cover's outer ridge"),
    ("cover_dome", "0.7 in", "height of the cover's middle over its edge"),
]
# The dome's height and the bead's width are scaled off a photo of a 15 inch snap-on one.
FACE_PARAMS["moon"] = STEEL_PARAMS + [
    ("disc_dia", "15.4 in", "disc diameter, just inside the rim's lip"),
    ("disc_back", "0.06 in", "outboard edge back to the top of the disc's rolled bead"),
    ("dome_h", "1.1 in", "how far the disc's middle stands out past the bead"),
    ("bead_w", "0.35 in", "width of the rolled bead round the edge"),
    ("bead_h", "0.05 in", "how far the bead stands out from the dome's foot"),
    ("bead_d", "0.16 in", "depth of the disc's turned-back edge"),
]
FACE_PARAMS["syrena"] = STEEL_PARAMS
# Measured off square-on and angled photos, from the flanges' outboard edge, zo.
FACE_PARAMS["starliner"] = STEEL_PARAMS + [
    ("disc_dia", "14.76 in", "chrome disc diameter"),
    ("disc_back", "0.08 in", "outboard edge back to the disc's rolled lip"),
    ("foot_dia", "12.56 in", "diameter of the cone's foot, the bottom of the dished ring"),
    ("foot_back", "0.74 in", "outboard edge back to the cone's foot"),
    ("foot_round", "0.7 in", "radius rolling the ring into the cone"),
    ("gold_dia", "3.8 in", "gold center diameter"),
    ("gold_out", "1.95 in", "how far the gold center stands out past the outboard edge"),
    ("gold_dish", "0.16 in", "how far the gold center is dished"),
    ("valve_angle", "142 deg", "valve stem, round from the top's right"),
]
# Narrow rims' own drop wells, which have less room.
SIZES = {"syrena": "15x4", "starliner": "15x5"}
DEFAULTS = {"syrena": {"well_w": "1.2 in", "seat_w": "0.8 in"},
            "starliner": {"well_w": "1.4 in", "seat_w": "0.9 in", "flange_h": "0.6 in"}}
CHORDS = {"syrena": 0.6, "starliner": 0.2}       # a cover hides nearly all of the wheel
UNITLESS = ("spokes", "lugs", "vents")

# Derived values the sketches use, kept as parameters so they show in the
# design's parameter table.
DERIVED = [
    ("R", "rim_dia / 2", "bead seat radius"),
    ("R_tip", "R + flange_h", "flange tip radius"),
    ("zi", "-backspace", "inboard edge"),
    ("zo", "rim_width + 2 * (flange_t + flange_curl) - backspace", "outboard edge"),
    ("z_seat", "zo - flange_t - flange_curl - seat_w", "outboard bead seat, inboard end"),
    ("z_well_out", "z_seat - well_d", "drop well floor, outboard end"),
    ("z_well_in", "z_well_out - well_w", "drop well floor, inboard end"),
    ("R_in", "R - wall", "barrel inside radius"),
    ("spoke_ang", "360 deg / spokes", "angle between spokes"),
]

# The windows' outer radius, always inside the drop well (mag only).
WIN_OUT = {
    "mag": "R_in - well_d - win_gap",
}


def cmd(_command, **params):
    return {"command": _command, "params": params}


def export_obj(path, chord=None):
    """The OBJ export, no closer to the true surface than chord (mm) if there is one."""
    return cmd("file.export_obj", path=path, **(
        {"chord": chord, "flat_faces": "compact", "curved_faces": "chord"} if chord else {}))


def mid(a, b):
    return f"(({a}) + ({b})) / 2"


class Profile:
    """A closed outline of lines, three-point arcs and splines, chained by reference.

    line(point), arc(through, point) and spline([through...], point) add a segment
    from the point reached so far; a label names the point a segment reaches so a
    corner can be filleted later. close_arc() ends on the start point. After
    commands(), labels maps each label to a curve end.
    """

    def __init__(self, start):
        self.start = start
        self.segs = []
        self.labels = {}

    def line(self, pt, label=None):
        self.segs.append(("line", pt, None, label))

    def arc(self, through, pt, label=None):
        self.segs.append(("arc", pt, through, label))

    def spline(self, through, pt, label=None):
        self.segs.append(("spline", pt, through, label))

    def close_arc(self, through):
        self.segs.append(("arc", None, through, None))

    def close_line(self):
        self.segs.append(("line", None, None, None))

    def commands(self):
        out = []
        nl = na = ns = 0
        first = None
        last = self.start
        chain, chain_labels = [], []

        def flush():
            nonlocal nl, last, first
            if not chain:
                return
            if chain[-1] is None:
                chain[-1] = first
            out.append(cmd("sketch.line", infer=False, points=[last] + chain))
            if first is None:
                first = f"l{nl + 1}.start"
            for i, lab in enumerate(chain_labels):
                if lab:
                    self.labels[lab] = f"l{nl + i + 1}.end"
            nl += len(chain)
            last = f"l{nl}.end"
            chain.clear()
            chain_labels.clear()

        for kind, pt, through, label in self.segs:
            if kind == "line":
                chain.append(pt)
                chain_labels.append(label)
                continue
            flush()
            end = pt if pt is not None else first
            if kind == "spline":
                out.append(cmd("sketch.spline.fit_point", points=[last] + through + [end]))
                ns += 1
                curve = f"s{ns}"
            else:
                out.append(cmd("sketch.arc.three_point", start=last, end=end, through=through))
                na += 1
                curve = f"a{na}"
            if first is None:
                first = f"{curve}.start"
            last = f"{curve}.end"
            if label:
                self.labels[label] = last
        flush()
        return out


def tire_side_and_inside(p):
    """From the outboard flange tip's inner corner round to (R_in, z_seat).

    The flanges are J-shaped: from the bead seat the inner face curls out to a
    rounded tip.
    """
    p.arc([mid("R", "R_tip"), "zo - flange_t - 0.75 * flange_curl"],
          ["R", "zo - flange_t - flange_curl"], label="root_o")
    p.line(["R", "z_seat"])
    p.line(["R - well_d", "z_well_out"])
    p.line(["R - well_d", "z_well_in"])
    p.line(["R", "z_well_in - well_d"])
    p.line(["R", "zi + flange_t + flange_curl"], label="root_i")
    p.arc([mid("R", "R_tip"), "zi + flange_t + 0.75 * flange_curl"], ["R_tip", "zi + flange_t"])
    p.arc(["R_tip + flange_t * 0.45", "zi + flange_t / 2"], ["R_tip", "zi"])
    p.arc([mid("R_in", "R_tip"), "zi + 0.75 * flange_curl"], ["R_in", "zi + flange_curl"])
    p.line(["R_in", "z_well_in - well_d"])
    p.line(["R_in - well_d", "z_well_in"])
    p.line(["R_in - well_d", "z_well_out"])
    p.line(["R_in", "z_seat"])


def mag_profile():
    hub_r = "(hub_dia / 2)"
    mid_r = "((hub_dia / 2 + R_in) / 2)"
    front_out = "(zo - face_lip)"
    back_out = "(zo - face_lip - spoke_t)"

    p = Profile(["R_in", front_out])
    p.line(["R_in", "zo - flange_curl"])
    p.arc([mid("R_in", "R_tip"), "zo - 0.75 * flange_curl"], ["R_tip", "zo"])
    p.arc(["R_tip + flange_t * 0.45", "zo - flange_t / 2"], ["R_tip", "zo - flange_t"])
    tire_side_and_inside(p)
    p.line(["R_in", back_out])
    p.arc([mid_r, f"{back_out} / 2 - dish"], [hub_r, "0"])
    p.line(["center_bore / 2", "0"])
    p.line(["center_bore / 2", "hub_t"])
    p.line([hub_r, "hub_t"])
    p.close_arc([mid_r, f"(hub_t + {front_out}) / 2 - dish"])
    return p, [(["root_o", "root_i"], "0.15 in")]


def steel_profile():
    """A pressed steel center: a thin disc from the outboard bead seat down to a flat
    ring the hubcap sits on, then a cone down to the hub pad on the mounting face."""
    hub_r = "(hub_dia / 2)"
    seat_r = "(seat_dia / 2)"
    seat_in = "(seat_in_dia / 2)"
    front_out = "(zo - face_lip)"
    back_out = "(zo - face_lip - disc_t)"

    p = Profile(["R_in", front_out])
    p.line(["R_in", "zo - flange_curl"])
    p.arc([mid("R_in", "R_tip"), "zo - 0.75 * flange_curl"], ["R_tip", "zo"])
    p.arc(["R_tip + flange_t * 0.45", "zo - flange_t / 2"], ["R_tip", "zo - flange_t"])
    tire_side_and_inside(p)
    p.line(["R_in", back_out])
    # Back of the disc, the ring and the cone, to the mounting face.
    p.arc([mid("R_in", seat_r), f"({back_out} + seat_z - disc_t) / 2 - dish"],
          [seat_r, "seat_z - disc_t"])
    p.line([f"{seat_in} + disc_t", "seat_z - disc_t"])
    p.line([hub_r, "0"])
    p.line(["center_bore / 2", "0"])
    p.line(["center_bore / 2", "disc_t"])
    # Front: hub pad, cone, ring, disc out to the barrel.
    p.line([f"{hub_r} - disc_t", "disc_t"])
    p.line([seat_in, "seat_z"])
    p.line([seat_r, "seat_z"])
    p.close_arc([mid("R_in", seat_r), f"({front_out} + seat_z) / 2 - dish"])
    return p, [(["root_o", "root_i"], "0.15 in")]


def dog_dish_profile():
    """A shallow chrome dome sitting on the ring, its edge turned down."""
    r = "(cap_dia / 2)"
    top = "(seat_z + cap_h)"
    p = Profile(["0", top])
    p.arc([f"{r} * 0.6", f"seat_z + cap_h * 0.72"], [r, "seat_z + 0.15 in"])
    p.line([r, "seat_z + 0.02 in"])
    p.line([f"{r} - cap_t", "seat_z + 0.02 in"])
    p.arc([f"{r} * 0.6 - cap_t", f"seat_z + cap_h * 0.72 - cap_t"], ["0", f"{top} - cap_t"])
    p.close_line()
    return p


def wheel_cover_profile():
    """A full wheel cover: its edge clipped in at the outboard bead seat, an outer
    ridge, a dished band and a domed middle."""
    r = "(R - cover_in)"
    edge = "(zo - flange_t - flange_curl - cover_back)"

    def front(dz):
        t = f" - {dz}" if dz else ""
        return [
            ["0", f"{edge} + cover_dome{t}"],
            [f"{r} * 0.22", f"{edge} + cover_dome * 0.75{t}"],
            [f"{r} * 0.55", f"{edge} - 0.2 in{t}"],
            [f"{r} - 0.7 in", f"{edge} + cover_ridge{t}"],
            [r, f"{edge}{t}"],
        ]
    f, b = front(None), front("cap_t")
    p = Profile(f[0])
    p.spline(f[1:-1], f[-1])
    p.line(b[-1])
    p.spline(b[-2:0:-1], b[0])
    p.close_line()
    return p


def moon_disc_profile():
    """A plain disc: one shallow arc from the middle to a rolled bead at the edge."""
    r, foot = "(disc_dia / 2)", "(disc_dia / 2 - bead_w)"
    bead = "(zo - disc_back)"
    low, rise = f"({bead} - bead_h)", "(dome_h + bead_h)"
    p = Profile(["0", f"{low} + {rise}"])
    p.arc([f"{foot} / 2", f"{low} + {rise} * 0.75"], [foot, low])
    p.arc([f"{r} - bead_w * 0.45", bead], [r, f"{bead} - bead_w * 0.3"])
    p.line([r, f"{bead} - bead_d"])
    p.line([f"{r} - cap_t", f"{bead} - bead_d"])
    p.line([foot, f"{low} - cap_t"])
    p.arc([f"{foot} / 2", f"{low} + {rise} * 0.75 - cap_t"], ["0", f"{low} + {rise} - cap_t"])
    p.close_line()
    return p


def studebaker_disc_profile():
    """The disc: a rolled lip inside the rim's flange, a ring dished back to the cone's foot, and
    the cone out to a lip round the gold center."""
    r, foot, gold = "(disc_dia / 2)", "(foot_dia / 2)", "(gold_dia / 2)"
    lip, low, top = "(zo - disc_back)", "(zo - foot_back)", "(zo + gold_out)"
    p = Profile([gold, f"{top} - 0.05 in"])
    p.line([f"{gold} + 0.02 in", f"{top} + 0.02 in"])           # a fine lip round the gold
    p.line([f"{gold} + 0.07 in", f"{top} - 0.01 in"])
    p.line([foot, low], label="foot")
    p.arc([f"{foot} + ({r} - {foot}) * 0.62", f"{low} + ({lip} - {low}) * 0.50"], [f"{r} - 0.10 in", lip])
    p.arc([f"{r} - 0.02 in", f"{lip} - 0.04 in"], [r, f"{lip} - 0.13 in"])
    p.line([f"{r} - 0.02 in", f"{lip} - 0.30 in"])
    p.line([f"{r} - 0.02 in - cap_t", f"{lip} - 0.30 in"])
    p.line([f"{r} - 0.10 in", f"{lip} - 0.20 in"])
    p.arc([f"{foot} + ({r} - {foot}) * 0.62", f"{low} + ({lip} - {low}) * 0.50 - cap_t * 1.6"], [foot, f"{low} - cap_t"], label="foot_in")
    p.line([gold, f"{top} - 0.05 in - cap_t"])
    p.close_line()
    return p


def studebaker_extras():
    """The gold center and the valve stem that comes out through the ring."""
    gold, top = "(gold_dia / 2)", "(zo + gold_out)"
    p = Profile(["0", f"{top} - gold_dish"])
    p.arc([f"{gold} * 0.6", f"{top} - 0.02 in - gold_dish * 0.64"], [gold, f"{top} - 0.02 in"])
    p.line([gold, f"{top} - 0.10 in"])
    p.line(["0", f"{top} - 0.10 in - gold_dish"])
    p.close_line()
    c = [cmd("sketch.create", plane="YZ", name="Center profile"), *p.commands(), cmd("sketch.finish"),
         cmd("solid.revolve", sketch="Center profile", axis="y", name="Center", body_name="Center", operation="new")]
    at = "(foot_dia / 2 + 0.22 in)"
    for name, size, low, high in (("Valve", "0.33 in", "zo - foot_back - 0.5 in", "zo - foot_back + 0.62 in"),):
        c.append(cmd("solid.cylinder", base=[f"{at} * cos(valve_angle)", f"{at} * sin(valve_angle)", low],
                     diameter=size, height=f"({high}) - ({low})", name=name, body_name=name, operation="new"))
    return c


def build(design, values):
    """The command script for the design; values overrides parameter expressions by name."""
    c = [cmd("document.units", units="in")]
    derived = DERIVED + ([("win_out", WIN_OUT[design], "radius where the windows end")]
                         if design in WIN_OUT else [])
    for name, expr, comment in RIM_PARAMS + FACE_PARAMS[design] + derived:
        extra = {"unit": ""} if name in UNITLESS else {}
        c.append(cmd("parameters.add", name=name, expression=values.get(name, expr),
                     comment=comment, **extra))

    p, fillets = {"mag": mag_profile,
                  "steel": steel_profile, "c1": steel_profile, "moon": steel_profile,
                  "syrena": steel_profile, "starliner": steel_profile}[design]()
    c.append(cmd("sketch.create", plane="YZ", name="Wheel profile"))
    c += p.commands()
    for labels, radius in fillets:
        c.append(cmd("sketch.fillet", points=[p.labels[l] for l in labels], radius=radius))
    c.append(cmd("sketch.finish"))
    c.append(cmd("solid.revolve", sketch="Wheel profile", axis="y", name="Revolve",
                 body_name="Wheel"))

    # Lug holes, cut before the windows while the body is still simple.
    c.append(cmd("sketch.create", plane="XY", name="Lug holes"))
    c.append(cmd("sketch.circle.center",
                 center=["bolt_circle / 2 * cos(lug_angle)", "bolt_circle / 2 * sin(lug_angle)"],
                 diameter="lug_hole"))
    c.append(cmd("sketch.pattern.circular", entities=["c1"], center=[0, 0], count="lugs"))
    c.append(cmd("sketch.finish"))
    c.append(cmd("solid.extrude", sketch="Lug holes", through_all=True, direction="symmetric",
                 operation="cut", targets=["Wheel"], name="Lug cuts"))
    if design not in WIN_OUT:
        return c + steel_extras(design)

    # Windows: one between the first spoke (on +X) and the next, patterned round by
    # the spoke count. Each side runs parallel to its spoke's center line, half the
    # spoke's width off it.
    def side(r, w, rotated):
        x = f"sqrt({r} * {r} - {w} * {w} / 4)"
        if not rotated:
            return [x, f"{w} / 2"]
        return [f"{x} * cos(spoke_ang) + {w} / 2 * sin(spoke_ang)",
                f"{x} * sin(spoke_ang) - {w} / 2 * cos(spoke_ang)"]
    c.append(cmd("sketch.create", plane="XY", name="Windows"))
    c.append(cmd("sketch.line", infer=False, points=[
        side("win_in", "spoke_w_in", False), side("win_out", "spoke_w_out", False)]))
    c.append(cmd("sketch.arc.center_point", center=[0, 0], start="l1.end",
                 end=side("win_out", "spoke_w_out", True)))
    c.append(cmd("sketch.line", infer=False, points=["a1.end", side("win_in", "spoke_w_in", True)]))
    c.append(cmd("sketch.arc.center_point", center=[0, 0], start="l1.start", end="l2.end"))
    c.append(cmd("sketch.fillet", points=["l1.start", "l2.end"], radius="win_r_in"))
    c.append(cmd("sketch.fillet", points=["l1.end", "l2.start"], radius="win_r_out"))
    c.append(cmd("sketch.pattern.circular",
                 entities=["l1", "a1", "l2", "a2", "a3", "a4", "a5", "a6"],
                 center=[0, 0], count="spokes"))
    c.append(cmd("sketch.finish"))
    c.append(cmd("solid.extrude", sketch="Windows", through_all=True, direction="symmetric",
                 operation="cut", targets=["Wheel"], name="Window cuts"))
    return c


def steel_extras(design):
    """A steel wheel's vents and its hubcap or cover."""
    c = [cmd("sketch.create", plane="XY", name="Vents")]
    c.append(cmd("sketch.circle.center",
                 center=["vent_circle / 2 * cos(vent_angle)", "vent_circle / 2 * sin(vent_angle)"],
                 diameter="vent_dia"))
    c.append(cmd("sketch.pattern.circular", entities=["c1"], center=[0, 0], count="vents"))
    c.append(cmd("sketch.finish"))
    c.append(cmd("solid.extrude", sketch="Vents", through_all=True, direction="symmetric",
                 operation="cut", targets=["Wheel"], name="Vent cuts"))
    if design == "syrena":
        return c
    cap = {"steel": dog_dish_profile, "c1": wheel_cover_profile, "moon": moon_disc_profile,
           "starliner": studebaker_disc_profile}[design]()
    c.append(cmd("sketch.create", plane="YZ", name="Cap profile"))
    c += cap.commands()
    if design == "starliner":
        c.append(cmd("sketch.fillet", point=cap.labels["foot"], radius="foot_round"))
        c.append(cmd("sketch.fillet", point=cap.labels["foot_in"], radius="foot_round + cap_t"))
    c.append(cmd("sketch.finish"))
    c.append(cmd("solid.revolve", sketch="Cap profile", axis="y", name="Cap", body_name="Cap",
                 operation="new"))
    return c + (studebaker_extras() if design == "starliner" else [])


class SolidCraft:
    def __init__(self, path):
        self.path = path
        self.env = dict(os.environ)
        if path.endswith(".AppImage"):
            # The AppImage runs its command line with this set; the other keeps it
            # from installing a desktop entry.
            self.env["SOLIDCRAFT_APPIMAGE_CLI"] = "1"
            self.env["SOLIDCRAFT_NO_DESKTOP_INTEGRATION"] = "1"

    def run(self, script, *args):
        r = subprocess.run([self.path, "run", script, *args], env=self.env,
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"solidcraft-cli run {os.path.basename(script)}: {r.stderr.strip()}")


def read_obj(path):
    """The bodies of an OBJ whose faces are triangles v//vn: {name: (positions, normals,
    indices)}, in the order they come."""
    v, vn, groups = [], [], {}
    corners = None
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                v.append([float(t) for t in line.split()[1:4]])
            elif line.startswith("vn "):
                vn.append([float(t) for t in line.split()[1:4]])
            elif line.startswith("o "):
                corners = groups.setdefault(line[2:].strip(), [])
            elif line.startswith("f "):
                if corners is None:
                    corners = groups.setdefault("mesh", [])
                for t in line.split()[1:4]:
                    a, _, b = t.split("/")
                    corners.append((int(a) - 1, int(b) - 1))
    v, vn = np.array(v), np.array(vn)
    bodies = {}
    for name, cs in groups.items():
        unique, index = {}, []
        for c in cs:
            index.append(unique.setdefault(c, len(unique)))
        pairs = np.array(list(unique), dtype=np.int64)
        bodies[name] = (v[pairs[:, 0]], vn[pairs[:, 1]], np.array(index, dtype=np.uint32))
    return bodies


# SolidCraft (x, y, z) in mm, axle along z, outboard +z  ->  glTF (-z, y, x) in m, axle
# along x, outboard -x.
TO_GAME = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], dtype=float)


def to_game(bodies):
    return {n: (p @ TO_GAME * 0.001, nr @ TO_GAME, i) for n, (p, nr, i) in bodies.items()}


ALUMINUM = {"name": "aluminum", "pbrMetallicRoughness": {
    "baseColorFactor": [0.8, 0.8, 0.8, 1], "metallicFactor": 1.0, "roughnessFactor": 0.3}}
BLACK_PAINT = {"name": "black paint", "pbrMetallicRoughness": {
    "baseColorFactor": [0.03, 0.03, 0.03, 1], "metallicFactor": 0.2, "roughnessFactor": 0.4}}
CHROME = {"name": "chrome", "pbrMetallicRoughness": {
    "baseColorFactor": [0.9, 0.9, 0.9, 1], "metallicFactor": 1.0, "roughnessFactor": 0.08}}
SILVER_PAINT = {"name": "silver paint", "pbrMetallicRoughness": {
    "baseColorFactor": [0.7, 0.7, 0.7, 1], "metallicFactor": 0.0, "roughnessFactor": 0.35}}
GOLD = {"name": "gold", "pbrMetallicRoughness": {
    "baseColorFactor": [0.83, 0.60, 0.22, 1], "metallicFactor": 1.0, "roughnessFactor": 0.12}}
RUBBER = {"name": "rubber", "pbrMetallicRoughness": {
    "baseColorFactor": [0.03, 0.03, 0.03, 1], "metallicFactor": 0.0, "roughnessFactor": 0.7}}
BODY_PAINT = {"name": "body paint", "pbrMetallicRoughness": {
    "baseColorFactor": [0.30, 0.03, 0.02, 1], "metallicFactor": 0.0, "roughnessFactor": 0.3}}
# Brushed in circles round the axle. brush_marks() draws the marks. The tangents from brushed() run
# along them, for a material that stretches the shine across them; a GLB can't ask Godot for that.
BRUSHED = {"name": "brushed aluminum", "pbrMetallicRoughness": {
    "baseColorFactor": [1, 1, 1, 1], "metallicFactor": 1.0, "roughnessFactor": 1.0}}
FINISH = {"mag": ALUMINUM, "steel": BLACK_PAINT, "c1": BLACK_PAINT, "moon": BLACK_PAINT, "moon Cap": BRUSHED,
          "syrena": BLACK_PAINT, "Center": BLACK_PAINT, "Badge": SILVER_PAINT,
          "starliner": BODY_PAINT, "starliner Center": GOLD, "Valve": RUBBER}


def brush_marks(around=128, across=1024):
    """The brushed finish as two pictures, turns round the axle by middle to edge: the color, and
    the roughness in green with metal in blue."""
    rng = np.random.default_rng(15)
    turn = np.arange(around) * 2 * math.pi / around
    marks = np.zeros((across, around))
    for wide, much in ((1, 0.6), (3, 0.5), (9, 0.35)):      # scratches, in rows, and how strong
        rows = rng.normal(size=(across // wide + 1, 1))
        fade = sum(rng.normal(size=(len(rows), 1)) * np.cos(k * turn + rng.uniform(0, 7, (len(rows), 1))) for k in (1, 2, 3, 5)) / 2
        marks += much * np.repeat(rows * 0.6 + fade * 0.6, wide, axis=0)[:across]
    marks = np.clip(marks / marks.std(), -2.5, 2.5)
    level = lambda v: np.clip(np.round(v * 255), 0, 255).astype(np.uint8)
    color = level(0.80 + 0.035 * marks)
    rough = level(0.36 + 0.05 * marks)
    return np.dstack([color] * 3), np.dstack([np.full_like(rough, 255), rough, np.full_like(rough, 255)])


def brushed(pos, nrm, index):
    """A turned body (glTF, meters, axle along x) laid out for brush_marks(): (positions, normals,
    indices, {attribute: values}). Each corner's tangent runs round the axle."""
    p, n = pos[index].reshape(-1, 3, 3), nrm[index].reshape(-1, 3, 3)
    r = np.hypot(p[..., 1], p[..., 2])
    a = np.arctan2(p[..., 2], p[..., 1])
    first = np.take_along_axis(a, r.argmax(1)[:, None], 1)  # a corner clear of the axle
    a = first + (a - first + math.pi) % (2 * math.pi) - math.pi     # no triangle crosses the seam
    axle = r < 1e-6
    off = np.where(axle, 0, a).sum(1, keepdims=True) / np.maximum((~axle).sum(1, keepdims=True), 1)
    a = np.where(axle, off, a)
    uv = np.dstack([a / (2 * math.pi), r / r.max()])
    t = np.dstack([np.zeros_like(a), -np.sin(a), np.cos(a), np.ones_like(a)])
    rows = np.concatenate([p, n, uv, t], axis=2).reshape(-1, 12)
    _, at, back = np.unique(np.round(rows, 6), axis=0, return_index=True, return_inverse=True)
    rows = rows[at]
    return rows[:, :3], rows[:, 3:6], back.reshape(-1).astype(np.uint32), {"TEXCOORD_0": rows[:, 6:8], "TANGENT": rows[:, 8:]}


def write_glb(path, parts):
    """parts: [(name, positions, normals, indices, material)], one node and mesh each."""
    import io
    images = []
    blobs, accessors, views, nodes, meshes, materials = [], [], [], [], [], []
    offset = 0

    def add(data, target, acc):
        nonlocal offset
        b = data.tobytes()
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(b), "target": target})
        blobs.append(b)
        offset += len(b)
        acc["bufferView"] = len(views) - 1
        accessors.append(acc)
        return len(accessors) - 1

    for name, pos, nrm, index, material in parts:
        more = {}
        if material["name"] == BRUSHED["name"]:
            pos, nrm, index, more = brushed(pos, nrm, index)
        pos = pos.astype(np.float32)
        nrm = (nrm / np.linalg.norm(nrm, axis=1, keepdims=True)).astype(np.float32)
        a_pos = add(pos, 34962, {"componentType": 5126, "count": len(pos), "type": "VEC3",
                                 "min": pos.min(axis=0).tolist(), "max": pos.max(axis=0).tolist()})
        a_nrm = add(nrm, 34962, {"componentType": 5126, "count": len(nrm), "type": "VEC3"})
        a_idx = add(index.astype(np.uint32), 34963,
                    {"componentType": 5125, "count": len(index), "type": "SCALAR"})
        attributes = {"POSITION": a_pos, "NORMAL": a_nrm}
        for k, v in more.items():
            attributes[k] = add(v.astype(np.float32), 34962, {"componentType": 5126, "count": len(v), "type": f"VEC{v.shape[1]}"})
        if material not in materials:
            materials.append(material)
        meshes.append({"name": name, "primitives": [{
            "attributes": attributes, "indices": a_idx,
            "material": materials.index(material)}]})
        nodes.append({"mesh": len(meshes) - 1, "name": name})
    for i, m in enumerate(materials):
        if m["name"] != BRUSHED["name"]:
            continue
        from PIL import Image
        for picture in brush_marks():
            png = io.BytesIO()
            Image.fromarray(picture).save(png, "PNG", optimize=True)
            data = png.getvalue() + b"\0" * (-len(png.getvalue()) % 4)
            views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(png.getvalue())})
            blobs.append(data)
            offset += len(data)
            images.append({"bufferView": len(views) - 1, "mimeType": "image/png", "name": ("color", "roughness")[len(images) % 2]})
        materials[i] = {**m, "pbrMetallicRoughness": {**m["pbrMetallicRoughness"],
                        "baseColorTexture": {"index": len(images) - 2}, "metallicRoughnessTexture": {"index": len(images) - 1}}}
    gltf = {
        "asset": {"version": "2.0", "generator": "tools/" + os.path.basename(sys.argv[0])},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "materials": materials,
        "meshes": meshes,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": offset}],
    }
    if images:
        gltf.update(images=images, textures=[{"source": k} for k in range(len(images))])
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    bin_ = b"".join(blobs)
    bin_ += b"\0" * (-len(bin_) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(bin_), 0x004E4942) + bin_)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("design", choices=sorted(FACE_PARAMS))
    ap.add_argument("--size", help="diameter x width in inches (default 15x7; syrena 15x4)")
    ap.add_argument("--backspace", type=float,
                    help="inches (default: half the width plus half an inch, 4 for a 7)")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=EXPR",
                    help="any other parameter, e.g. spokes=6 or lip_w='1.2 in'")
    ap.add_argument("--sc", help="design file (default resources/wheels/wheel-DESIGN-SIZE.sc)")
    ap.add_argument("--glb", help="mesh (default reference/parts/wheels/full/wheel-DESIGN-SIZE.glb)")
    ap.add_argument("--chord", type=float, metavar="MM",
                    help="coarser mesh: how far it may stand off the true surface "
                         "(default: SolidCraft's own fineness)")
    ap.add_argument("--solidcraft", default="solidcraft-cli",
                    help="solidcraft-cli, or the SolidCraft AppImage")
    args = ap.parse_args()

    args.size = args.size or SIZES.get(args.design, "15x7")
    dia, width = (float(t) for t in args.size.lower().split("x"))
    backspace = args.backspace if args.backspace is not None else width / 2 + 0.5
    values = {"rim_dia": f"{dia:g} in", "rim_width": f"{width:g} in",
              "backspace": f"{backspace:g} in", **DEFAULTS.get(args.design, {})}
    known = {n for n, _, _ in RIM_PARAMS + FACE_PARAMS[args.design]}
    for s in args.set:
        name, _, expr = s.partition("=")
        if name not in known:
            sys.exit(f"{args.design} has no parameter {name}")
        values[name] = expr
    stem = f"wheel-{args.design}-{args.size.lower()}"
    sc = os.path.abspath(args.sc or os.path.join(ROOT, "resources", "wheels", stem + ".sc"))
    # The full mesh: tools/wheel_light.py and tools/starliner_wheel_light.py make the game's.
    place = ("reference", "cars", "53-Studebaker", "full") if args.design == "starliner" else ("reference", "parts", "wheels", "full")
    glb = os.path.abspath(args.glb or os.path.join(ROOT, *place, stem + ".glb"))
    tool = shutil.which(args.solidcraft) or args.solidcraft
    if not os.path.exists(tool):
        sys.exit(f"no SolidCraft command line at {args.solidcraft}")
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    scraft = SolidCraft(tool)

    with tempfile.TemporaryDirectory() as tmp:
        commands = build(args.design, values)
        obj = os.path.join(tmp, "wheel.obj")
        commands.append(export_obj(obj, args.chord or CHORDS.get(args.design)))
        script = os.path.join(tmp, "wheel.json")
        json.dump({"commands": commands}, open(script, "w"))
        os.makedirs(os.path.dirname(sc), exist_ok=True)
        print(f"building {stem}")
        scraft.run(script, "--save", sc)
        bodies = read_obj(obj)
        if args.design == "syrena":
            import engine_meshes
            import syrena_cover
            # zo, with the flanges as they stand.
            cover = syrena_cover.build(width + 2 * (0.25 + 0.3) - backspace)
            engine_meshes.insert_meshes(scraft.run, sc, cover, tmp)
            bodies.update(engine_meshes.to_mm(cover))
        bodies = to_game(bodies)
    # Center on the rim: midway between the flange tips, the wheel's axial extremes.
    wheel = bodies["Wheel"][0]
    shift = np.array([(wheel[:, 0].min() + wheel[:, 0].max()) / 2, 0.0, 0.0])
    parts = [(f"{stem}-{n.lower()}", p - shift, nr, i,
              FINISH[args.design] if n == "Wheel" else FINISH.get(f"{args.design} {n}", FINISH.get(n, CHROME))) for n, (p, nr, i) in bodies.items()]
    write_glb(glb, parts)
    print(f"{os.path.relpath(sc, ROOT)}\n{os.path.relpath(glb, ROOT)}: "
          f"{sum(len(i) for *_, i, _ in parts) // 3} triangles, "
          f"{(wheel[:, 1].max() - wheel[:, 1].min()) / 0.0254:.2f} in across, "
          f"{(wheel[:, 0].max() - wheel[:, 0].min()) / 0.0254:.2f} in wide")


if __name__ == "__main__":
    main()
