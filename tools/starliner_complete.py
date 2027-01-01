#!/usr/bin/env python3
"""The 1953 Starliner whole, at full detail: the car on its wheels with the 232 and the three-speed in it.

    python3 tools/starliner_complete.py
    python3 tools/starliner_design.py reference/cars/53-Studebaker/full/studebaker-starliner-1953-complete.glb

Joins the full car, wheel, and tire (reference/cars/53-Studebaker/full/) with the 232, its
Stromberg, the car's low air cleaner, and the three-speed gearbox (assets/parts/), and writes the
-complete.glb beside them.
The second command puts it all in the SolidCraft design. The game uses none of this: it has its
light copies, and puts in whichever engine the car has.
"""
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import starliner_under as under  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = os.path.join(ROOT, "reference", "cars", "53-Studebaker", "full")
PARTS = os.path.join(ROOT, "assets", "parts")
INCH = 0.0254
UNIT = 4.5 / 0.5193                     # inches to one of the game's engine units
# The crank at the block's middle, and how far the engine leans back, from the engine bay photos.
CRANK, LEAN = (0.0, 20.448, 56.603), 8.846
CARB = (-0.046, 0.0, 1.152)             # the carburetor's foot, in engine units


def read(path):
    raw = open(path, "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    return json.loads(raw[20:20 + size]), raw[28 + size:]


class Joined:
    def __init__(self, path):
        self.head, data = read(path)
        self.data = bytearray(data)

    def add(self, path, skip=(), at=None):
        """Another file's nodes, without those whose names start with skip: {name: index}. at
        (turn, scale, move) goes into the points themselves."""
        head, data = read(path)
        views = len(self.head["bufferViews"])
        self.data += b"\0" * (-len(self.data) % 4)
        base = len(self.data)
        data = bytearray(data)
        if at:
            turn, scale, move = at
            for mesh in head["meshes"]:
                for p in mesh["primitives"]:
                    for key in ("POSITION", "NORMAL"):
                        a = head["accessors"][p["attributes"][key]]
                        v = head["bufferViews"][a["bufferView"]]
                        if v.get("byteStride", 12) != 12 or a["componentType"] != 5126:
                            sys.exit(f"{path}: cannot move {mesh.get('name')}")
                        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
                        q = np.frombuffer(bytes(data[o:o + a["count"] * 12]), "<f4").reshape(-1, 3).astype(float) @ turn.T
                        q = (q * scale + move if key == "POSITION" else q).astype("<f4")
                        data[o:o + a["count"] * 12] = q.tobytes()
                        if key == "POSITION":
                            a["min"], a["max"] = q.min(0).tolist(), q.max(0).tolist()
        self.data += data
        for v in head["bufferViews"]:
            self.head["bufferViews"].append({**v, "buffer": 0, "byteOffset": v.get("byteOffset", 0) + base})
        offset = {k: len(self.head.get(k, [])) for k in ("accessors", "materials", "meshes")}
        self.head["accessors"] += [{**a, "bufferView": a["bufferView"] + views} for a in head["accessors"]]
        self.head["materials"] += head.get("materials", [])
        for mesh in head["meshes"]:
            self.head["meshes"].append({**mesh, "primitives": [{**p, "attributes": {k: i + offset["accessors"] for k, i in p["attributes"].items()},
                                                               "indices": p["indices"] + offset["accessors"], "material": p["material"] + offset["materials"]} for p in mesh["primitives"]]})
        meshes = {}
        for node in head["nodes"]:
            if "mesh" not in node or node["name"].startswith(tuple(skip) or ("\0",)):
                continue
            if node.keys() & {"translation", "rotation", "scale", "matrix", "children"}:
                sys.exit(f"{path}: {node['name']} is not where its points are")
            meshes[node["name"]] = node["mesh"] + offset["meshes"]
        return meshes

    def node(self, **node):
        self.head["nodes"].append(node)
        return len(self.head["nodes"]) - 1

    def write(self, path):
        self.head["buffers"] = [{"byteLength": len(self.data)}]
        js = json.dumps(self.head, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        self.data += b"\0" * (-len(self.data) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(self.data)))
            f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            f.write(struct.pack("<II", len(self.data), 0x004E4942) + self.data)


def main():
    car = Joined(os.path.join(FULL, "studebaker-starliner-1953.glb"))
    top = car.head["scenes"][0]["nodes"]
    corner = {**car.add(os.path.join(FULL, "wheel-starliner-15x5.glb")), **car.add(os.path.join(FULL, "tire-710-15.glb"))}
    for end, z, half in (("front", under.AXLE, under.TRACK[0]), ("rear", -under.AXLE, under.TRACK[1])):
        for side, s in (("left", 1), ("right", -1)):        # the driver's side is +X; a wheel's file faces -X
            name = f"wheel_{end}_{side}"
            kids = [car.node(name=f"{name}_{k.split('-')[-1]}", mesh=m) for k, m in corner.items()]
            top.append(car.node(name=name, children=kids, translation=[s * half * INCH, under.WHEEL_Y * INCH, z * INCH],
                                rotation=[0, 1, 0, 0] if s > 0 else [0, 0, 0, 1]))
    c, s = np.cos(np.radians(LEAN)), np.sin(np.radians(LEAN))
    # The engine's file has x back, y to the right, and z up.
    turn = np.array([[0, -1, 0], [-s, 0, c], [-c, 0, -s]])
    place = lambda at: (turn, UNIT * INCH, (np.array(CRANK) + turn @ np.array(at) * UNIT) * INCH)
    engine = {**car.add(os.path.join(PARTS, "engine-studebaker-232.glb"), ("air_cleaner",), place((0, 0, 0))),
              **car.add(os.path.join(PARTS, "carb-stromberg-ww.glb"), (), place(CARB)),
              **car.add(os.path.join(PARTS, "air-cleaner-starliner.glb"), (), place((0, 0, 0)))}
    top.append(car.node(name="engine", children=[car.node(name=f"engine_{k}", mesh=m) for k, m in engine.items()]))
    gearbox = car.add(os.path.join(PARTS, "transmission-studebaker-3speed.glb"), (), place((0, 0, 0)))
    top.append(car.node(name="transmission", children=[car.node(name=f"transmission_{k}", mesh=m) for k, m in gearbox.items()]))
    out = os.path.join(FULL, "studebaker-starliner-1953-complete.glb")
    car.write(out)
    count = lambda i: sum(car.head["accessors"][p["indices"]]["count"] // 3 for p in car.head["meshes"][i]["primitives"])
    total = sum(count(n["mesh"]) for n in car.head["nodes"] if "mesh" in n)
    print(os.path.relpath(out, ROOT), total, "triangles, the engine", sum(count(m) for m in engine.values()), "the gearbox", sum(count(m) for m in gearbox.values()), "and each corner", sum(count(m) for m in corner.values()))


if __name__ == "__main__":
    main()
