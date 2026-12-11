#!/usr/bin/env python3
"""
mark_turn_indicators.py

Loads a 3D car model in .glb format (or all .glb files in a given directory),
finds the 3D position of all four turn indicators (front-left, front-right,
rear-left, rear-right), separates the indicator geometry from the main car
body into dedicated meshes named:
  - "indicator_front_left"
  - "indicator_front_right"
  - "indicator_rear_left"
  - "indicator_rear_right"
and adds corresponding nodes with dedicated indicator materials into the scene.

Features:
  - Supports single file, multiple files, or directory input.
  - Automatically handles any vehicle coordinate scale (meters, feet, cm, inches).
  - Uses both existing light-named submesh detection and geometric surface corner analysis.
  - Snaps indicator positions directly to the exterior body mesh surface.
  - Creates dedicated glTF Meshes and Nodes:
      * 'indicator_front_left'  (Mesh & Node with 'indicator_fl_mat' - Amber / Orange)
      * 'indicator_front_right' (Mesh & Node with 'indicator_fr_mat' - Amber / Orange)
      * 'indicator_rear_left'   (Mesh & Node with 'indicator_rl_mat' - Amber / Red)
      * 'indicator_rear_right'  (Mesh & Node with 'indicator_rr_mat' - Amber / Red)
  - Records full indicator specs in glTF top-level 'extras' and optional sidecar .indicators.json.
  - Pure Python 3 (no third-party dependencies required).
"""

import argparse
import json
import math
import os
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

# ==============================================================================
# glTF 2.0 Binary (GLB) Parser & Serializer
# ==============================================================================

GLTF_MAGIC = b"glTF"
CHUNK_TYPE_JSON = b"JSON"
CHUNK_TYPE_BIN = b"BIN\x00"

COMPONENT_TYPES = {
    5120: ("b", 1),  # BYTE
    5121: ("B", 1),  # UNSIGNED_BYTE
    5122: ("h", 2),  # SHORT
    5123: ("H", 2),  # UNSIGNED_SHORT
    5125: ("I", 4),  # UNSIGNED_INT
    5126: ("f", 4),  # FLOAT
}

TYPE_NUM_ELEMENTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}


class GLBModel:
    """In-memory representation and manipulator for glTF 2.0 Binary files."""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.gltf: Dict[str, Any] = {}
        self.bin_data: bytearray = bytearray()
        self._load()

    def _load(self):
        with open(self.filepath, "rb") as f:
            magic, version, length = struct.unpack("<4sII", f.read(12))
            if magic != GLTF_MAGIC:
                raise ValueError(f"Invalid GLB magic: {magic} in {self.filepath}")
            if version != 2:
                raise ValueError(f"Unsupported glTF version: {version}")

            # Read JSON chunk
            json_len, json_type = struct.unpack("<I4s", f.read(8))
            if json_type != CHUNK_TYPE_JSON:
                raise ValueError(f"Expected JSON chunk, got {json_type}")
            json_bytes = f.read(json_len)
            self.gltf = json.loads(json_bytes.decode("utf-8"))

            # Read optional BIN chunk
            if f.tell() < length:
                bin_len, bin_type = struct.unpack("<I4s", f.read(8))
                if bin_type == CHUNK_TYPE_BIN:
                    self.bin_data = bytearray(f.read(bin_len))

    def read_accessor_data(self, accessor_idx: int) -> List[Any]:
        """Reads and unpacks data from an accessor index."""
        acc = self.gltf["accessors"][accessor_idx]
        bv = self.gltf["bufferViews"][acc["bufferView"]]
        offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        ctype = acc["componentType"]
        ttype = acc["type"]

        fmt_char, elem_size = COMPONENT_TYPES[ctype]
        num_elem = TYPE_NUM_ELEMENTS[ttype]
        stride = bv.get("byteStride", elem_size * num_elem)

        result = []
        for i in range(count):
            item_offset = offset + i * stride
            item_raw = self.bin_data[item_offset : item_offset + elem_size * num_elem]
            vals = struct.unpack(f"<{num_elem}{fmt_char}", item_raw)
            if num_elem == 1:
                result.append(vals[0])
            else:
                result.append(list(vals))
        return result

    def append_buffer_data(self, data: bytes, target: Optional[int] = None) -> int:
        """Appends raw data to the BIN buffer aligned to 4 bytes and creates a bufferView."""
        while len(self.bin_data) % 4 != 0:
            self.bin_data.append(0)

        bv_offset = len(self.bin_data)
        self.bin_data.extend(data)

        bv_idx = len(self.gltf["bufferViews"])
        bv = {
            "buffer": 0,
            "byteOffset": bv_offset,
            "byteLength": len(data),
        }
        if target:
            bv["target"] = target
        self.gltf["bufferViews"].append(bv)
        return bv_idx

    def create_index_accessor(self, indices: List[int]) -> int:
        """Packs a list of triangle indices and returns the new accessor index."""
        if not indices:
            raise ValueError("Indices list is empty")
        max_idx = max(indices)
        min_idx = min(indices)

        if max_idx < 65536:
            ctype = 5123  # UNSIGNED_SHORT
            raw = struct.pack(f"<{len(indices)}H", *indices)
        else:
            ctype = 5125  # UNSIGNED_INT
            raw = struct.pack(f"<{len(indices)}I", *indices)

        bv_idx = self.append_buffer_data(raw, target=34963)  # ELEMENT_ARRAY_BUFFER
        acc_idx = len(self.gltf["accessors"])
        self.gltf["accessors"].append(
            {
                "bufferView": bv_idx,
                "byteOffset": 0,
                "componentType": ctype,
                "count": len(indices),
                "type": "SCALAR",
                "min": [min_idx],
                "max": [max_idx],
            }
        )
        return acc_idx

    def add_material(
        self,
        name: str,
        base_color: List[float],
        emissive_color: List[float],
        metallic: float = 0.1,
        roughness: float = 0.2,
    ) -> int:
        """Adds a PBR material or returns existing material index if identical name."""
        materials = self.gltf.setdefault("materials", [])
        for i, m in enumerate(materials):
            if m.get("name") == name:
                return i

        mat_idx = len(materials)
        materials.append(
            {
                "name": name,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": base_color,
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
                "emissiveFactor": emissive_color,
            }
        )
        return mat_idx

    def save(self, output_path: str):
        """Serializes and writes the modified GLB file."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        if "buffers" not in self.gltf or not self.gltf["buffers"]:
            self.gltf["buffers"] = [{"byteLength": len(self.bin_data)}]
        else:
            self.gltf["buffers"][0]["byteLength"] = len(self.bin_data)

        json_bytes = json.dumps(self.gltf, separators=(",", ":")).encode("utf-8")
        while len(json_bytes) % 4 != 0:
            json_bytes += b" "

        while len(self.bin_data) % 4 != 0:
            self.bin_data.append(0)

        total_length = 12 + 8 + len(json_bytes) + 8 + len(self.bin_data)

        with open(output_path, "wb") as f:
            f.write(struct.pack("<4sII", GLTF_MAGIC, 2, total_length))
            f.write(struct.pack("<I4s", len(json_bytes), CHUNK_TYPE_JSON))
            f.write(json_bytes)
            f.write(struct.pack("<I4s", len(self.bin_data), CHUNK_TYPE_BIN))
            f.write(self.bin_data)


# ==============================================================================
# Turn Indicator Detection & Mesh Extraction Engine
# ==============================================================================


class IndicatorDetector:
    """Analyzes a car model to find indicator positions and separate them into dedicated meshes."""

    EXCLUDED_KEYWORDS = [
        "wheel",
        "needle",
        "speedo",
        "tach",
        "fuel",
        "oil",
        "temp",
        "dash",
        "interior",
        "carpet",
        "gear",
        "leather",
        "seat",
        "steering",
        "gauge",
        "decal",
        "pedal",
    ]

    LIGHT_KEYWORDS = [
        "light",
        "lens",
        "headlight",
        "taillight",
        "indicator",
        "signal",
        "lamp",
        "reverselight",
        "front light",
    ]

    def __init__(
        self,
        model: GLBModel,
        radius_ratio: float = 0.08,
        min_triangles: int = 8,
        emissive_on: bool = True,
        verbose: bool = False,
    ):
        self.model = model
        self.radius_ratio = radius_ratio
        self.min_triangles = min_triangles
        self.emissive_on = emissive_on
        self.verbose = verbose

    def find_exterior_meshes(self) -> List[Tuple[int, Dict[str, Any]]]:
        """Finds meshes that belong to the exterior car body."""
        candidates = []
        for i, mesh in enumerate(self.model.gltf.get("meshes", [])):
            name = mesh.get("name", "").lower()
            if any(k in name for k in self.EXCLUDED_KEYWORDS):
                continue
            candidates.append((i, mesh))

        # If everything was excluded, return all meshes
        if not candidates:
            return list(enumerate(self.model.gltf.get("meshes", [])))
        return candidates

    def compute_bounding_box(
        self, exterior_meshes: List[Tuple[int, Dict[str, Any]]]
    ) -> Tuple[List[float], List[float]]:
        """Computes the 3D bounding box for the exterior meshes."""
        min_p = [float("inf")] * 3
        max_p = [float("-inf")] * 3

        for _, mesh in exterior_meshes:
            for prim in mesh.get("primitives", []):
                pos_acc_idx = prim["attributes"].get("POSITION")
                if pos_acc_idx is None:
                    continue
                acc = self.model.gltf["accessors"][pos_acc_idx]
                if "min" in acc and "max" in acc:
                    for c in range(3):
                        min_p[c] = min(min_p[c], acc["min"][c])
                        max_p[c] = max(max_p[c], acc["max"][c])
                else:
                    verts = self.model.read_accessor_data(pos_acc_idx)
                    for v in verts:
                        for c in range(3):
                            min_p[c] = min(min_p[c], v[c])
                            max_p[c] = max(max_p[c], v[c])

        return min_p, max_p

    def detect_indicator_positions(
        self,
        exterior_meshes: List[Tuple[int, Dict[str, Any]]],
        bbox_min: List[float],
        bbox_max: List[float],
    ) -> Dict[str, List[float]]:
        """
        Detects the 4 turn indicator 3D positions (front_left, front_right, rear_left, rear_right).
        Uses both existing light material/mesh detection and vehicle corner geometric analysis,
        and snaps each detected indicator directly to the nearest exterior surface vertex.
        """
        w = bbox_max[0] - bbox_min[0]
        h = bbox_max[1] - bbox_min[1]
        l = bbox_max[2] - bbox_min[2]

        cx = (bbox_min[0] + bbox_max[0]) / 2.0
        cy = (bbox_min[1] + bbox_max[1]) / 2.0
        cz = (bbox_min[2] + bbox_max[2]) / 2.0

        # Method 1: Check for explicit light primitives
        mats = self.model.gltf.get("materials", [])
        explicit_fl, explicit_fr, explicit_rl, explicit_rr = [], [], [], []

        for _, mesh in exterior_meshes:
            for prim in mesh.get("primitives", []):
                mat_idx = prim.get("material")
                mat_name = (
                    mats[mat_idx].get("name", "").lower() if mat_idx is not None else ""
                )
                if any(k in mat_name for k in self.LIGHT_KEYWORDS):
                    verts = self.model.read_accessor_data(prim["attributes"]["POSITION"])
                    for v in verts:
                        if v[2] > cz:  # Front
                            if v[0] > cx:
                                explicit_fl.append(v)
                            else:
                                explicit_fr.append(v)
                        else:  # Rear
                            if v[0] > cx:
                                explicit_rl.append(v)
                            else:
                                explicit_rr.append(v)

        def avg_pos(pts: List[List[float]]) -> Optional[List[float]]:
            if not pts:
                return None
            return [sum(p[c] for p in pts) / len(pts) for c in range(3)]

        # Collect exterior surface vertices
        all_body_verts = []
        for _, mesh in exterior_meshes:
            for prim in mesh.get("primitives", []):
                pos_idx = prim["attributes"].get("POSITION")
                if pos_idx is not None:
                    all_body_verts.extend(self.model.read_accessor_data(pos_idx))

        # Define 4 quadrant corner filters:
        # Turn indicators are located at outer lateral corners (X > cx + 0.24*w or X < cx - 0.24*w),
        # front/back extremities (Z > cz + 0.32*l or Z < cz - 0.32*l),
        # and vertical band between bumper level and hood/fender top (Y between min_y + 0.20*h and min_y + 0.68*h).
        fl_pts = [
            v
            for v in all_body_verts
            if v[0] > cx + 0.24 * w
            and v[2] > cz + 0.32 * l
            and bbox_min[1] + 0.20 * h < v[1] < bbox_min[1] + 0.68 * h
        ]
        fr_pts = [
            v
            for v in all_body_verts
            if v[0] < cx - 0.24 * w
            and v[2] > cz + 0.32 * l
            and bbox_min[1] + 0.20 * h < v[1] < bbox_min[1] + 0.68 * h
        ]
        rl_pts = [
            v
            for v in all_body_verts
            if v[0] > cx + 0.24 * w
            and v[2] < cz - 0.32 * l
            and bbox_min[1] + 0.20 * h < v[1] < bbox_min[1] + 0.68 * h
        ]
        rr_pts = [
            v
            for v in all_body_verts
            if v[0] < cx - 0.24 * w
            and v[2] < cz - 0.32 * l
            and bbox_min[1] + 0.20 * h < v[1] < bbox_min[1] + 0.68 * h
        ]

        pos_fl = avg_pos(explicit_fl) or avg_pos(fl_pts)
        pos_fr = avg_pos(explicit_fr) or avg_pos(fr_pts)
        pos_rl = avg_pos(explicit_rl) or avg_pos(rl_pts)
        pos_rr = avg_pos(explicit_rr) or avg_pos(rr_pts)

        # Fallbacks if any corner has sparse vertices
        if not pos_fl:
            pos_fl = [cx + 0.40 * w, bbox_min[1] + 0.45 * h, cz + 0.45 * l]
        if not pos_fr:
            pos_fr = [cx - 0.40 * w, bbox_min[1] + 0.45 * h, cz + 0.45 * l]
        if not pos_rl:
            pos_rl = [cx + 0.40 * w, bbox_min[1] + 0.48 * h, cz - 0.45 * l]
        if not pos_rr:
            pos_rr = [cx - 0.40 * w, bbox_min[1] + 0.48 * h, cz - 0.45 * l]

        # Enforce lateral symmetry if one side is cleaner than the other
        if abs(abs(pos_fl[0] - cx) - abs(pos_fr[0] - cx)) > 0.05 * w:
            avg_x_f = (abs(pos_fl[0] - cx) + abs(pos_fr[0] - cx)) / 2.0
            pos_fl[0] = cx + avg_x_f
            pos_fr[0] = cx - avg_x_f
            pos_fr[1] = (pos_fl[1] + pos_fr[1]) / 2.0
            pos_fl[1] = pos_fr[1]
            pos_fr[2] = (pos_fl[2] + pos_fr[2]) / 2.0
            pos_fl[2] = pos_fr[2]

        if abs(abs(pos_rl[0] - cx) - abs(pos_rr[0] - cx)) > 0.05 * w:
            avg_x_r = (abs(pos_rl[0] - cx) + abs(pos_rr[0] - cx)) / 2.0
            pos_rl[0] = cx + avg_x_r
            pos_rr[0] = cx - avg_x_r
            pos_rr[1] = (pos_rl[1] + pos_rr[1]) / 2.0
            pos_rl[1] = pos_rr[1]
            pos_rl[2] = (pos_rl[2] + pos_rr[2]) / 2.0
            pos_rl[2] = pos_rr[2]

        # Snap each indicator position to the nearest actual exterior surface vertex
        def snap_to_surface(target_pos: List[float], quad_pts: List[List[float]]) -> List[float]:
            search_pool = quad_pts if quad_pts else all_body_verts
            if not search_pool:
                return target_pos
            best_p = min(search_pool, key=lambda p: math.dist(p, target_pos))
            return list(best_p)

        pos_fl = snap_to_surface(pos_fl, fl_pts)
        pos_fr = snap_to_surface(pos_fr, fr_pts)
        pos_rl = snap_to_surface(pos_rl, rl_pts)
        pos_rr = snap_to_surface(pos_rr, rr_pts)

        return {
            "front_left": pos_fl,
            "front_right": pos_fr,
            "rear_left": pos_rl,
            "rear_right": pos_rr,
        }

    def process(self) -> Dict[str, Any]:
        """
        Executes indicator detection, separates indicator geometry from the car body
        into dedicated meshes named:
          - "indicator_front_left"
          - "indicator_front_right"
          - "indicator_rear_left"
          - "indicator_rear_right"
        creates dedicated nodes in the scene, and records metadata in glTF extras.
        """
        exterior_meshes = self.find_exterior_meshes()
        bbox_min, bbox_max = self.compute_bounding_box(exterior_meshes)

        w = bbox_max[0] - bbox_min[0]
        h = bbox_max[1] - bbox_min[1]
        l = bbox_max[2] - bbox_min[2]

        positions = self.detect_indicator_positions(
            exterior_meshes, bbox_min, bbox_max
        )

        indicator_radius = self.radius_ratio * min(w, h)

        if self.verbose:
            print(f"Vehicle Dimensions: Width={w:.3f}, Height={h:.3f}, Length={l:.3f}")
            print(f"Indicator Marking Radius: {indicator_radius:.3f}")
            for k, pos in positions.items():
                print(
                    f"  Indicator [{k.upper()}]: [{pos[0]:.3f}, {pos[1]:.3f}, {pos[2]:.3f}]"
                )

        # Create or fetch dedicated indicator materials
        # Amber / Orange for Front
        front_base = [1.0, 0.6, 0.0, 1.0]
        front_emiss = [1.0, 0.45, 0.0] if self.emissive_on else [0.0, 0.0, 0.0]
        # Amber / Red for Rear
        rear_base = [1.0, 0.2, 0.0, 1.0]
        rear_emiss = [1.0, 0.15, 0.0] if self.emissive_on else [0.0, 0.0, 0.0]

        mat_fl = self.model.add_material(
            "indicator_fl_mat", front_base, front_emiss
        )
        mat_fr = self.model.add_material(
            "indicator_fr_mat", front_base, front_emiss
        )
        mat_rl = self.model.add_material(
            "indicator_rl_mat", rear_base, rear_emiss
        )
        mat_rr = self.model.add_material(
            "indicator_rr_mat", rear_base, rear_emiss
        )

        indicator_materials = {
            "front_left": mat_fl,
            "front_right": mat_fr,
            "rear_left": mat_rl,
            "rear_right": mat_rr,
        }

        indicator_counts = {
            "front_left": 0,
            "front_right": 0,
            "rear_left": 0,
            "rear_right": 0,
        }

        # Collect indicator primitives to be put into dedicated meshes
        indicator_mesh_primitives = {
            "front_left": [],
            "front_right": [],
            "rear_left": [],
            "rear_right": [],
        }

        # Mark mesh triangles: separate indicator triangles out of the body mesh
        for _, mesh in exterior_meshes:
            orig_primitives = list(mesh.get("primitives", []))
            remaining_body_primitives = []

            for prim in orig_primitives:
                if "POSITION" not in prim.get("attributes", {}):
                    remaining_body_primitives.append(prim)
                    continue

                pos_data = self.model.read_accessor_data(prim["attributes"]["POSITION"])

                # Handle indexed and non-indexed primitives
                if "indices" in prim:
                    indices_data = self.model.read_accessor_data(prim["indices"])
                else:
                    indices_data = list(range(len(pos_data)))

                num_tris = len(indices_data) // 3
                base_indices = []
                ind_indices = {k: [] for k in positions}

                # Compute center and distance to each indicator for each triangle
                tri_info = []
                for t in range(num_tris):
                    i0 = indices_data[t * 3]
                    i1 = indices_data[t * 3 + 1]
                    i2 = indices_data[t * 3 + 2]

                    p0 = pos_data[i0]
                    p1 = pos_data[i1]
                    p2 = pos_data[i2]

                    tc = [
                        (p0[0] + p1[0] + p2[0]) / 3.0,
                        (p0[1] + p1[1] + p2[1]) / 3.0,
                        (p0[2] + p1[2] + p2[2]) / 3.0,
                    ]

                    dists = {
                        ind_k: math.dist(tc, positions[ind_k])
                        for ind_k in positions
                    }
                    tri_info.append((t, i0, i1, i2, dists))

                assigned_tris = set()

                # Step A: Distance threshold matching
                for t, i0, i1, i2, dists in tri_info:
                    closest_k = min(dists, key=dists.get)
                    if dists[closest_k] <= indicator_radius:
                        ind_indices[closest_k].extend([i0, i1, i2])
                        indicator_counts[closest_k] += 1
                        assigned_tris.add(t)

                # Step B: Fallback guarantee - ensure at least min_triangles are marked per indicator
                for ind_k in positions:
                    current_count = indicator_counts[ind_k]
                    if current_count < self.min_triangles:
                        needed = self.min_triangles - current_count
                        candidates = [
                            item for item in tri_info if item[0] not in assigned_tris
                        ]
                        candidates.sort(key=lambda item: item[4][ind_k])
                        for item in candidates[:needed]:
                            t, i0, i1, i2, _ = item
                            ind_indices[ind_k].extend([i0, i1, i2])
                            indicator_counts[ind_k] += 1
                            assigned_tris.add(t)

                # Collect unassigned triangles for the base car body primitive
                for t, i0, i1, i2, _ in tri_info:
                    if t not in assigned_tris:
                        base_indices.extend([i0, i1, i2])

                # Reconstruct base primitive with remaining body triangles
                if base_indices:
                    base_prim = dict(prim)
                    base_prim["indices"] = self.model.create_index_accessor(
                        base_indices
                    )
                    remaining_body_primitives.append(base_prim)

                # Save separated indicator primitives
                for ind_name, ind_tris in ind_indices.items():
                    if ind_tris:
                        ind_prim = dict(prim)
                        ind_prim["indices"] = self.model.create_index_accessor(
                            ind_tris
                        )
                        ind_prim["material"] = indicator_materials[ind_name]
                        ind_prim["extras"] = {
                            "indicator": ind_name,
                            "type": "turn_indicator",
                        }
                        indicator_mesh_primitives[ind_name].append(ind_prim)

            mesh["primitives"] = remaining_body_primitives

        # Create 4 dedicated Meshes and Nodes for each turn indicator:
        # "indicator_front_left", "indicator_front_right", "indicator_rear_left", "indicator_rear_right"
        meshes = self.model.gltf.setdefault("meshes", [])
        nodes = self.model.gltf.setdefault("nodes", [])

        scene_idx = self.model.gltf.get("scene", 0)
        scene = self.model.gltf.setdefault("scenes", [{}])[scene_idx]
        scene_nodes = scene.setdefault("nodes", [])

        indicator_mesh_names = {}
        for ind_name in ["front_left", "front_right", "rear_left", "rear_right"]:
            full_name = f"indicator_{ind_name}"
            prims = indicator_mesh_primitives[ind_name]

            # Create dedicated Mesh named e.g. "indicator_rear_left"
            mesh_idx = len(meshes)
            meshes.append(
                {
                    "name": full_name,
                    "primitives": prims,
                    "extras": {
                        "type": "turn_indicator",
                        "indicator": ind_name,
                        "position": positions[ind_name],
                    },
                }
            )

            # Create dedicated Node pointing to this Mesh
            node_idx = len(nodes)
            nodes.append(
                {
                    "name": full_name,
                    "mesh": mesh_idx,
                    "extras": {
                        "type": "turn_indicator",
                        "indicator": ind_name,
                        "position": positions[ind_name],
                        "material": (
                            "indicator_fl_mat"
                            if ind_name == "front_left"
                            else "indicator_fr_mat"
                            if ind_name == "front_right"
                            else "indicator_rl_mat"
                            if ind_name == "rear_left"
                            else "indicator_rr_mat"
                        ),
                    },
                }
            )
            scene_nodes.append(node_idx)
            indicator_mesh_names[ind_name] = full_name

        # Store comprehensive turn indicator metadata in glTF extras
        root_extras = self.model.gltf.setdefault("extras", {})
        root_extras["turn_indicators"] = {
            k: {
                "position": positions[k],
                "mesh": indicator_mesh_names[k],
                "node": indicator_mesh_names[k],
                "material": (
                    "indicator_fl_mat"
                    if k == "front_left"
                    else "indicator_fr_mat"
                    if k == "front_right"
                    else "indicator_rl_mat"
                    if k == "rear_left"
                    else "indicator_rr_mat"
                ),
                "triangles_marked": indicator_counts[k],
            }
            for k in positions
        }

        return {
            "positions": positions,
            "indicator_counts": indicator_counts,
            "indicator_mesh_names": indicator_mesh_names,
            "bounding_box": {"min": bbox_min, "max": bbox_max},
            "radius": indicator_radius,
        }


# ==============================================================================
# CLI Entrypoint & Batch Processing
# ==============================================================================


def process_file(
    input_file: str,
    output_dir: str,
    suffix: str = "",
    in_place: bool = False,
    radius_ratio: float = 0.08,
    min_triangles: int = 8,
    emissive_on: bool = True,
    export_json: bool = True,
    verbose: bool = False,
) -> Dict[str, Any]:
    """Processes a single .glb car model file."""
    p_in = Path(input_file)
    if not p_in.exists() or p_in.suffix.lower() != ".glb":
        raise ValueError(f"File not found or not .glb: {input_file}")

    if in_place:
        p_out = p_in
    else:
        out_filename = f"{p_in.stem}{suffix}{p_in.suffix}"
        p_out = Path(output_dir) / out_filename

    model = GLBModel(str(p_in))
    detector = IndicatorDetector(
        model,
        radius_ratio=radius_ratio,
        min_triangles=min_triangles,
        emissive_on=emissive_on,
        verbose=verbose,
    )
    results = detector.process()
    model.save(str(p_out))

    # Export sidecar JSON metadata if requested
    if export_json:
        json_out_path = p_out.with_suffix(".indicators.json")
        meta = {
            "model_file": p_out.name,
            "source_file": p_in.name,
            "bounding_box": results["bounding_box"],
            "radius": results["radius"],
            "turn_indicators": {
                k: {
                    "position": results["positions"][k],
                    "triangles_marked": results["indicator_counts"][k],
                    "mesh": results["indicator_mesh_names"][k],
                    "node": results["indicator_mesh_names"][k],
                    "material": (
                        "indicator_fl_mat"
                        if k == "front_left"
                        else "indicator_fr_mat"
                        if k == "front_right"
                        else "indicator_rl_mat"
                        if k == "rear_left"
                        else "indicator_rr_mat"
                    ),
                }
                for k in results["positions"]
            },
        }
        with open(json_out_path, "w", encoding="utf-8") as jf:
            json.dump(meta, jf, indent=2)

    return {
        "input_file": str(p_in),
        "output_file": str(p_out),
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Detect turn indicator positions on GLB car models and separate into dedicated meshes.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="One or more .glb car model files OR directories containing .glb files.",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default="output",
        help="Directory to save the processed .glb files.",
    )
    parser.add_argument(
        "--suffix",
        default="",
        help="Optional suffix to append to output filename (e.g. '_marked').",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite original files directly in place.",
    )
    parser.add_argument(
        "--radius-ratio",
        type=float,
        default=0.08,
        help="Proportional radius around indicator centroid for mesh marking.",
    )
    parser.add_argument(
        "--min-triangles",
        type=int,
        default=8,
        help="Minimum number of triangles to guarantee marked per indicator.",
    )
    parser.add_argument(
        "--emissive-off",
        action="store_true",
        help="Initialize indicator materials with emissive factor 0.0 (default is glowing ON).",
    )
    parser.add_argument(
        "--no-json",
        action="store_true",
        help="Do not export sidecar .indicators.json metadata files.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose debug logging.",
    )

    args = parser.parse_args()

    files_to_process: List[Path] = []
    for inp in args.inputs:
        p = Path(inp)
        if not p.exists():
            print(f"Warning: Input path does not exist: {p}", file=sys.stderr)
            continue
        if p.is_file() and p.suffix.lower() == ".glb":
            if p not in files_to_process:
                files_to_process.append(p)
        elif p.is_dir():
            for f in sorted(p.glob("*.glb")):
                if f not in files_to_process:
                    files_to_process.append(f)

    if not files_to_process:
        print("No valid .glb files found to process.", file=sys.stderr)
        sys.exit(1)

    print(
        f"Processing {len(files_to_process)} model(s)... Output directory: {args.output_dir}"
    )
    print("=" * 80)

    success_count = 0
    total_triangles_marked = 0

    for idx, f in enumerate(files_to_process, 1):
        print(f"[{idx}/{len(files_to_process)}] Processing: {f.name}")
        try:
            res = process_file(
                input_file=str(f),
                output_dir=args.output_dir,
                suffix=args.suffix,
                in_place=args.in_place,
                radius_ratio=args.radius_ratio,
                min_triangles=args.min_triangles,
                emissive_on=not args.emissive_off,
                export_json=not args.no_json,
                verbose=args.verbose,
            )
            r = res["results"]
            pos = r["positions"]
            counts = r["indicator_counts"]
            fl_c = counts["front_left"]
            fr_c = counts["front_right"]
            rl_c = counts["rear_left"]
            rr_c = counts["rear_right"]
            total_triangles_marked += fl_c + fr_c + rl_c + rr_c

            print(
                f"   ✓ Mesh 'indicator_front_left':  pos=[{pos['front_left'][0]:.2f}, {pos['front_left'][1]:.2f}, {pos['front_left'][2]:.2f}] ({fl_c} tris)"
            )
            print(
                f"   ✓ Mesh 'indicator_front_right': pos=[{pos['front_right'][0]:.2f}, {pos['front_right'][1]:.2f}, {pos['front_right'][2]:.2f}] ({fr_c} tris)"
            )
            print(
                f"   ✓ Mesh 'indicator_rear_left':   pos=[{pos['rear_left'][0]:.2f}, {pos['rear_left'][1]:.2f}, {pos['rear_left'][2]:.2f}] ({rl_c} tris)"
            )
            print(
                f"   ✓ Mesh 'indicator_rear_right':  pos=[{pos['rear_right'][0]:.2f}, {pos['rear_right'][1]:.2f}, {pos['rear_right'][2]:.2f}] ({rr_c} tris)"
            )
            print(f"   -> Saved to: {res['output_file']}")
            success_count += 1
        except Exception as e:
            print(f"   ✗ Error processing {f.name}: {e}", file=sys.stderr)
            if args.verbose:
                import traceback

                traceback.print_exc()

    print("=" * 80)
    print(
        f"Completed: {success_count}/{len(files_to_process)} file(s) successfully processed."
    )
    print(f"Total indicator triangles marked across models: {total_triangles_marked}")


if __name__ == "__main__":
    main()
