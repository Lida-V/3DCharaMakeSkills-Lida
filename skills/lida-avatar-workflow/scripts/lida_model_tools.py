# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Small Blender helpers for explicit meshes; no registration or import side effects.

Run in Blender with ``--background --factory-startup --python THIS.py -- COMMAND``.
audit/snapshot: --input MODEL.blend --objects MeshA MeshB [--rig Rig] --report NEW.json
neck-audit: --input MODEL.blend --objects MeshA MeshB [--rig Rig] [--z-min Z] [--z-max Z]
            --report NEW.json
eye-audit: --input MODEL.blend --eye-objects EyeL EyeR [--eyelash-objects Lash]
           [--highlight-objects HL] [--shadow-objects Shadow]
           [--cornea-objects Cornea] [--face-object Face] [--socket-objects SocketL SocketR] --report NEW.json
poly-optimize: --input MODEL.blend --objects MeshA MeshB [--platform vrchat-pc|vrchat-quest|vrm-standard|custom]
               [--target-tris N] [--max-materials M] [--min-ratio 0.35] [--protect-objects ...]
               [--output-blend NEW.blend] --report NEW.json
rig-audit: --input MODEL.blend --rig Rig [--objects MeshA MeshB]
           [--human-bones MAP.json] --report NEW.json
normalize-copy: same, with --rig Rig and --output-blend NEW.blend (both required).
compare: --left OLD.json --right NEW.json --report DIFF.json; ordinary Python works.

Python API functions return reports without writing files. Only normalization
creates in-memory candidate objects. main() alone opens an explicitly named blend
and writes reports/candidate files. It never saves the input or user preferences.
Exit codes: 0 completed; 2 snapshot differences, unresolved normalization or rig findings;
1 invalid input, I/O or execution error. Audit findings are observations, not an
appearance grade. Boundary edges, UV repeats and empty keys can be intentional.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile


SNAPSHOT_SCHEMA = "lida.model-tools.snapshot.v1"
REPORT_SCHEMA = "lida.model-tools.report.v1"
HUMANOID_MAP_SCHEMA = "lida.model-tools.humanoid-map.v1"
# VRMC_vrm 1.0 humanoid vocabulary and relationships, not a bone-name heuristic.
# https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/humanoid.md
HUMANOID_SPEC_VERSION = "1.0"
HUMANOID_PARENTS = {
    "hips": None, "spine": "hips", "chest": "spine", "upperChest": "chest",
    "neck": "upperChest", "head": "neck", "leftEye": "head", "rightEye": "head", "jaw": "head",
}
HUMANOID_REQUIRED = {"hips", "spine", "head"}
HUMANOID_NEEDS_PARENT = {"upperChest"}
HUMANOID_CENTER_BONES = ("hips", "spine", "chest", "upperChest", "neck", "head")
HUMANOID_LR_PAIRS = (
    ("leftShoulder", "rightShoulder"),
    ("leftUpperArm", "rightUpperArm"),
    ("leftLowerArm", "rightLowerArm"),
    ("leftHand", "rightHand"),
    ("leftUpperLeg", "rightUpperLeg"),
    ("leftLowerLeg", "rightLowerLeg"),
    ("leftFoot", "rightFoot"),
    ("leftToes", "rightToes"),
)
for _side in ("left", "right"):
    HUMANOID_PARENTS.update({
        _side + "UpperLeg": "hips", _side + "LowerLeg": _side + "UpperLeg",
        _side + "Foot": _side + "LowerLeg", _side + "Toes": _side + "Foot",
        _side + "Shoulder": "upperChest", _side + "UpperArm": _side + "Shoulder",
        _side + "LowerArm": _side + "UpperArm", _side + "Hand": _side + "LowerArm",
    })
    HUMANOID_REQUIRED.update(_side + _part for _part in ("UpperLeg", "LowerLeg", "Foot", "UpperArm", "LowerArm", "Hand"))
    for _finger in ("Thumb", "Index", "Middle", "Ring", "Little"):
        _segments = ("Metacarpal", "Proximal", "Distal") if _finger == "Thumb" else ("Proximal", "Intermediate", "Distal")
        _parent = _side + "Hand"
        for _index, _segment in enumerate(_segments):
            _name = _side + _finger + _segment
            HUMANOID_PARENTS[_name] = _parent
            if _index:
                HUMANOID_NEEDS_PARENT.add(_name)
            _parent = _name
UNVERIFIED = [
    "armature rest/pose matrices and parent transforms",
    "drivers, constraints, Geometry Nodes and modifier configuration",
    "material nodes, texture image content and external dependencies",
    "non-deform/mask groups, vertex-group locks and shape playback settings in snapshots",
    "evaluated geometry, animation, contacts and appearance",
    "exported files and behavior in the target application",
]


def _bpy():
    try:
        import bpy
    except ImportError as error:
        raise RuntimeError("This command needs Blender Python; compare also works in ordinary Python") from error
    return bpy


def _finite_positive(value, name, allow_zero=False):
    if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 or (not allow_zero and value == 0):
        raise ValueError(name + " must be finite and " + ("nonnegative" if allow_zero else "positive"))


def _meshes(objects):
    objects = list(objects)
    if not objects:
        raise ValueError("Choose at least one explicit mesh")
    names = set()
    for obj in objects:
        if obj is None or obj.type != "MESH":
            raise ValueError("Every target must be a mesh")
        if obj.mode != "OBJECT":
            raise ValueError("Targets must be in Object Mode")
        if obj.name in names:
            raise ValueError("Duplicate target: " + obj.name)
        names.add(obj.name)
    return sorted(objects, key=lambda obj: obj.name)


def _deform_names(armature):
    if armature is None:
        return None
    if armature.type != "ARMATURE":
        raise ValueError("The explicit rig must be an armature")
    return {bone.name for bone in armature.data.bones if bone.use_deform}


def _coordinates(items):
    return [tuple(float(value) for value in item.co) for item in items]


def _is_finite(values):
    return all(math.isfinite(value) for value in values)


def _stable(value):
    """Keep non-finite values explicit while producing strict, deterministic JSON."""
    if isinstance(value, float) and not math.isfinite(value):
        return {"nonfinite": "NaN" if math.isnan(value) else "+Infinity" if value > 0 else "-Infinity"}
    if isinstance(value, dict):
        return {str(key): _stable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_stable(item) for item in value]
    return value


def _hash(value):
    encoded = json.dumps(_stable(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _component(value, count):
    return {"count": count, "sha256": _hash(value)}


def _triangle_area(a, b, c):
    ab = [b[index] - a[index] for index in range(3)]
    ac = [c[index] - a[index] for index in range(3)]
    cross = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
    return math.sqrt(sum(value * value for value in cross)) * 0.5


def _weight_rows(obj, names):
    groups = {group.index: group.name for group in obj.vertex_groups}
    return [sorted((groups[item.group], float(item.weight)) for item in vertex.groups
                   if groups.get(item.group) in names) for vertex in obj.data.vertices]


def _audit_weights(obj, names, tolerance, max_influences):
    if names is None:
        return {"status": "not_verified", "reason": "No explicit rig was supplied"}
    problems = {key: [] for key in ("unweighted", "invalid_values", "not_normalized", "over_limit")}
    maximum_error = 0.0
    maximum_influences = 0
    for index, row in enumerate(_weight_rows(obj, names)):
        values = [value for _, value in row]
        if any(not math.isfinite(value) or value < 0 or value > 1 for value in values):
            problems["invalid_values"].append(index)
            continue
        positive = [value for value in values if value > 0]
        count = len(positive)
        maximum_influences = max(maximum_influences, count)
        error = abs(sum(positive) - 1.0)
        maximum_error = max(maximum_error, error)
        if not positive:
            problems["unweighted"].append(index)
        elif error > tolerance:
            problems["not_normalized"].append(index)
        if count > max_influences:
            problems["over_limit"].append(index)
    return {"status": "inspected", "deform_bones_only": True,
            "counts": {key: len(value) for key, value in problems.items()}, "indices": problems,
            "max_sum_error": maximum_error, "max_influences_observed": maximum_influences,
            "requested_influence_limit": max_influences, "sum_tolerance": tolerance}


def audit_meshes(objects, armature=None, *, area_epsilon=1e-12, uv_epsilon=1e-12,
                 weight_tolerance=1e-4, max_influences=4):
    """Inspect base mesh data. Return observations, never an artistic pass/fail."""
    objects = _meshes(objects)
    names = _deform_names(armature)
    for value, label in ((area_epsilon, "area_epsilon"), (uv_epsilon, "uv_epsilon"), (weight_tolerance, "weight_tolerance")):
        _finite_positive(value, label, allow_zero=True)
    if not isinstance(max_influences, int) or isinstance(max_influences, bool) or max_influences < 1:
        raise ValueError("max_influences must be a positive integer")
    results = {}
    for obj in objects:
        mesh = obj.data
        coordinates = _coordinates(mesh.vertices)
        bad_positions = [index for index, point in enumerate(coordinates) if not _is_finite(point)]
        edge_uses = {}
        duplicate_faces = []
        seen_faces = set()
        for polygon in mesh.polygons:
            face = tuple(polygon.vertices)
            key = tuple(sorted(face))
            if key in seen_faces:
                duplicate_faces.append(polygon.index)
            seen_faces.add(key)
            for a, b in zip(face, face[1:] + face[:1]):
                edge = tuple(sorted((a, b)))
                edge_uses[edge] = edge_uses.get(edge, 0) + 1
        mesh.calc_loop_triangles()
        degenerate = []
        for triangle in mesh.loop_triangles:
            points = [coordinates[index] for index in triangle.vertices]
            if all(_is_finite(point) for point in points) and _triangle_area(*points) <= area_epsilon:
                degenerate.append(triangle.index)
        uv_results = {}
        for layer in mesh.uv_layers:
            uv = [tuple(float(value) for value in item.uv) for item in layer.data]
            bad = [index for index, point in enumerate(uv) if not _is_finite(point)]
            outside = [index for index, point in enumerate(uv) if _is_finite(point) and any(value < 0 or value > 1 for value in point)]
            collapsed = []
            for triangle in mesh.loop_triangles:
                a, b, c = [uv[index] for index in triangle.loops]
                if all(_is_finite(point) for point in (a, b, c)):
                    area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * 0.5
                    if area <= uv_epsilon:
                        collapsed.append(triangle.index)
            uv_results[layer.name] = {"loops": len(uv), "nonfinite_loops": bad,
                                      "outside_0_1_loops": outside, "degenerate_triangles": collapsed}
        shape_results = []
        keys = mesh.shape_keys
        if keys:
            key_blocks = list(keys.key_blocks)
            for key in key_blocks:
                points = _coordinates(key.data)
                invalid = [index for index, point in enumerate(points) if not _is_finite(point)]
                reference = key.relative_key
                valid_reference = reference is not None and any(reference == item for item in key_blocks)
                reference_points = _coordinates(reference.data) if valid_reference else []
                valid_lengths = len(points) == len(coordinates) and len(reference_points) == len(points)
                changes = None
                maximum = None
                if valid_lengths and not invalid and all(_is_finite(point) for point in reference_points):
                    deltas = [math.dist(point, base) for point, base in zip(points, reference_points)]
                    changes = sum(value > 1e-7 for value in deltas)
                    maximum = max(deltas, default=0.0)
                shape_results.append({"name": key.name, "is_basis": key == key_blocks[0],
                                      "vertices": len(points), "vertex_count_matches": len(points) == len(coordinates),
                                      "relative_key": reference.name if valid_reference else None,
                                      "relative_key_valid": valid_reference, "nonfinite_vertices": invalid,
                                      "changed_vertices": changes, "max_relative_delta": maximum,
                                      "empty_relative_key": changes == 0 if changes is not None and key != key_blocks[0] and keys.use_relative else None})
        boundary = sum(value == 1 for value in edge_uses.values())
        branch = sum(value > 2 for value in edge_uses.values())
        wire = sum(tuple(sorted(edge.vertices)) not in edge_uses for edge in mesh.edges)
        results[obj.name] = {
            "geometry": {"vertices": len(coordinates), "edges": len(mesh.edges), "faces": len(mesh.polygons),
                         "triangles": len(mesh.loop_triangles), "nonfinite_vertices": bad_positions,
                         "degenerate_triangles": degenerate, "duplicate_index_faces": duplicate_faces,
                         "boundary_edges": boundary, "branch_edges": branch, "wire_edges": wire},
            "uv_missing": not bool(mesh.uv_layers), "uv_layers": uv_results,
            "weights": _audit_weights(obj, names, weight_tolerance, max_influences),
            "shape_keys": shape_results, "shape_key_mode": "RELATIVE" if keys and keys.use_relative else "ABSOLUTE" if keys else None,
        }
    return {"schema": REPORT_SCHEMA, "command": "audit", "status": "inspected", "meshes": results,
            "rig": armature.name if armature else None,
            "tolerances": {"triangle_area_local_units_squared": area_epsilon, "uv_triangle_area": uv_epsilon},
            "notes": ["Base meshes only; no automatic appearance grade.",
                      "Boundary edges, UV ranges/repeats and empty keys can be intentional.",
                      "Degenerate areas use local object coordinates; object scale is not applied.",
                      "Duplicate faces mean the same vertex IDs, not spatially coincident separate vertices."],
            "unverified": list(UNVERIFIED)}


def _matrix_rows(matrix):
    return [[float(value) for value in row] for row in matrix]


def _validate_humanoid_map(mapping):
    if (not isinstance(mapping, dict) or set(mapping) != {"schema", "spec_version", "human_bones"}
            or mapping.get("schema") != HUMANOID_MAP_SCHEMA
            or mapping.get("spec_version") != HUMANOID_SPEC_VERSION):
        raise ValueError("Expected explicit " + HUMANOID_MAP_SCHEMA + " with spec_version 1.0")
    names = mapping["human_bones"]
    if (not isinstance(names, dict) or any(not isinstance(key, str) or key not in HUMANOID_PARENTS
                                           or not isinstance(value, str) or not value.strip()
                                           for key, value in names.items())):
        raise ValueError("human_bones must map VRM 1.0 canonical identifiers to nonempty exact Blender bone names")
    return dict(names)


def _unit3(vector):
    length = math.sqrt(sum(component * component for component in vector))
    if not math.isfinite(length) or length <= 1e-12:
        return None
    return tuple(component / length for component in vector)


def infer_standard_human_bones(rest_bones):
    """Infer VRM 1.0 human_bones mapping from standard J_Bip_* or mixamorig:* bone names."""
    if not rest_bones:
        return None, None
    names = set(rest_bones.keys())

    j_bip_map = {
        "hips": "J_Bip_C_Hips",
        "spine": "J_Bip_C_Spine",
        "chest": "J_Bip_C_Chest",
        "upperChest": "J_Bip_C_UpperChest",
        "neck": "J_Bip_C_Neck",
        "head": "J_Bip_C_Head",
        "jaw": "J_Bip_C_Jaw",
    }
    for side_tag, side_prefix in (("L", "left"), ("R", "right")):
        for suffix, canon in (
            ("Shoulder", "Shoulder"),
            ("UpperArm", "UpperArm"),
            ("LowerArm", "LowerArm"),
            ("Hand", "Hand"),
            ("UpperLeg", "UpperLeg"),
            ("LowerLeg", "LowerLeg"),
            ("Foot", "Foot"),
            ("ToeBase", "Toes"),
            ("Eye", "Eye"),
            ("Thumb1", "ThumbMetacarpal"),
            ("Thumb2", "ThumbProximal"),
            ("Thumb3", "ThumbDistal"),
            ("Index1", "IndexProximal"),
            ("Index2", "IndexIntermediate"),
            ("Index3", "IndexDistal"),
            ("Middle1", "MiddleProximal"),
            ("Middle2", "MiddleIntermediate"),
            ("Middle3", "MiddleDistal"),
            ("Ring1", "RingProximal"),
            ("Ring2", "RingIntermediate"),
            ("Ring3", "RingDistal"),
            ("Little1", "LittleProximal"),
            ("Little2", "LittleIntermediate"),
            ("Little3", "LittleDistal"),
        ):
            j_bip_map[side_prefix + canon] = f"J_Bip_{side_tag}_{suffix}"

    found_jbip = {canon: bname for canon, bname in j_bip_map.items() if bname in names}
    if found_jbip:
        return found_jbip, "vrm_j_bip"

    mixamo_map = {
        "hips": "mixamorig:Hips",
        "spine": "mixamorig:Spine",
        "chest": "mixamorig:Spine1",
        "upperChest": "mixamorig:Spine2",
        "neck": "mixamorig:Neck",
        "head": "mixamorig:Head",
    }
    for side_cap, side_prefix in (("Left", "left"), ("Right", "right")):
        for suffix, canon in (
            ("Shoulder", "Shoulder"),
            ("Arm", "UpperArm"),
            ("ForeArm", "LowerArm"),
            ("Hand", "Hand"),
            ("UpLeg", "UpperLeg"),
            ("Leg", "LowerLeg"),
            ("Foot", "Foot"),
            ("ToeBase", "Toes"),
            ("HandThumb1", "ThumbMetacarpal"),
            ("HandThumb2", "ThumbProximal"),
            ("HandThumb3", "ThumbDistal"),
            ("HandIndex1", "IndexProximal"),
            ("HandIndex2", "IndexIntermediate"),
            ("HandIndex3", "IndexDistal"),
            ("HandMiddle1", "MiddleProximal"),
            ("HandMiddle2", "MiddleIntermediate"),
            ("HandMiddle3", "MiddleDistal"),
            ("HandRing1", "RingProximal"),
            ("HandRing2", "RingIntermediate"),
            ("HandRing3", "RingDistal"),
            ("HandPinky1", "LittleProximal"),
            ("HandPinky2", "LittleIntermediate"),
            ("HandPinky3", "LittleDistal"),
        ):
            mixamo_map[side_prefix + canon] = f"mixamorig:{side_cap}{suffix}"

    found_mixamo = {canon: bname for canon, bname in mixamo_map.items() if bname in names}
    if found_mixamo:
        return found_mixamo, "mixamo"
    return None, None


def audit_bone_axes(rest_bones, human_bones, *, symmetry_axis="X",
                    max_center_roll_skew_deg=10.0, max_pair_roll_asymmetry_deg=10.0):
    """Check center-chain roll skew, L/R bone-roll symmetry (signed Z), knee hinge direction, and toe roll."""
    if symmetry_axis not in ("X", "Y"):
        raise ValueError("symmetry_axis must be 'X' or 'Y'")
    _finite_positive(max_center_roll_skew_deg, "max_center_roll_skew_deg", allow_zero=True)
    _finite_positive(max_pair_roll_asymmetry_deg, "max_pair_roll_asymmetry_deg", allow_zero=True)
    sym_idx = 0 if symmetry_axis == "X" else 1
    center_report = {}
    pair_report = {}
    knee_hinges = {}
    toe_rolls = {}
    axis_findings = []

    def axes_of(bone_name):
        info = rest_bones.get(bone_name)
        if not info:
            return None
        mat = info.get("matrix_local")
        if not mat or len(mat) < 3:
            return None
        x_ax = _unit3((float(mat[0][0]), float(mat[1][0]), float(mat[2][0])))
        z_ax = _unit3((float(mat[0][2]), float(mat[1][2]), float(mat[2][2])))
        if x_ax is None or z_ax is None:
            return None
        return x_ax, z_ax

    for canonical in HUMANOID_CENTER_BONES:
        bone_name = human_bones.get(canonical)
        if not bone_name:
            continue
        axes = axes_of(bone_name)
        if axes is None:
            continue
        x_ax, z_ax = axes
        in_plane = min(abs(x_ax[sym_idx]), abs(z_ax[sym_idx]))
        skew_deg = math.degrees(math.asin(min(1.0, max(0.0, in_plane))))
        center_report[canonical] = {"bone": bone_name, "skew_deg": round(skew_deg, 2)}
        if skew_deg > max_center_roll_skew_deg:
            axis_findings.append({
                "code": "center_bone_roll_skew",
                "human_bone": canonical,
                "bone": bone_name,
                "skew_deg": round(skew_deg, 2),
                "threshold_deg": max_center_roll_skew_deg,
            })

    def mirror_vec(vec):
        return tuple(-val if idx == sym_idx else val for idx, val in enumerate(vec))

    for left_key, right_key in HUMANOID_LR_PAIRS:
        left_name = human_bones.get(left_key)
        right_name = human_bones.get(right_key)
        if not left_name or not right_name:
            continue
        left_axes = axes_of(left_name)
        right_axes = axes_of(right_name)
        if left_axes is None or right_axes is None:
            continue
        lx_m = mirror_vec(left_axes[0])
        lz_m = mirror_vec(left_axes[1])
        rx, rz = right_axes
        x_dot = min(1.0, max(0.0, abs(sum(a * b for a, b in zip(lx_m, rx)))))
        z_dot = min(1.0, max(-1.0, sum(a * b for a, b in zip(lz_m, rz))))
        x_asym = math.degrees(math.acos(x_dot))
        z_asym = math.degrees(math.acos(z_dot))
        asym_deg = max(x_asym, z_asym)
        pair_key = f"{left_key}/{right_key}"
        pair_report[pair_key] = {"bones": [left_name, right_name], "asymmetry_deg": round(asym_deg, 2)}
        if asym_deg > max_pair_roll_asymmetry_deg:
            axis_findings.append({
                "code": "lr_bone_roll_asymmetry",
                "pair": [left_key, right_key],
                "bones": [left_name, right_name],
                "asymmetry_deg": round(asym_deg, 2),
                "threshold_deg": max_pair_roll_asymmetry_deg,
            })

    # Knee hinge direction check (Blender/VRM standard: front=-Y, down=-Z; +X bend backward requires local +Z -> +Y).
    if symmetry_axis == "X":
        for key in ("leftLowerLeg", "rightLowerLeg"):
            bone_name = human_bones.get(key)
            if not bone_name:
                continue
            axes = axes_of(bone_name)
            if axes is None:
                continue
            _, z_ax = axes
            inverted = bool(z_ax[1] < -0.5)
            knee_hinges[key] = {
                "bone": bone_name,
                "z_axis_y": round(z_ax[1], 4),
                "inverted": inverted,
            }
            if inverted:
                axis_findings.append({
                    "code": "knee_hinge_inverted",
                    "human_bone": key,
                    "bone": bone_name,
                    "z_axis_y": round(z_ax[1], 4),
                    "threshold": -0.5,
                })

    # Toe sideways-roll check: horizontal forward toe bone local +Z should point up/down, not sideways.
    for key in ("leftToes", "rightToes"):
        bone_name = human_bones.get(key)
        if not bone_name:
            continue
        axes = axes_of(bone_name)
        if axes is None:
            continue
        _, z_ax = axes
        sideways = bool(abs(z_ax[2]) < 0.5)
        toe_rolls[key] = {
            "bone": bone_name,
            "z_axis_z": round(z_ax[2], 4),
            "sideways": sideways,
        }
        if sideways:
            axis_findings.append({
                "code": "toe_roll_sideways",
                "human_bone": key,
                "bone": bone_name,
                "z_axis_z": round(z_ax[2], 4),
                "threshold": 0.5,
            })

    return {
        "status": "inspected",
        "symmetry_axis": symmetry_axis,
        "max_center_roll_skew_deg": max_center_roll_skew_deg,
        "max_pair_roll_asymmetry_deg": max_pair_roll_asymmetry_deg,
        "center_bones": center_report,
        "lr_pairs": pair_report,
        "knee_hinges": knee_hinges,
        "toe_rolls": toe_rolls,
        "findings": axis_findings,
    }


def audit_grounding(rest_bones, human_bones=None, *, mesh_sole_z=None, floor_z=0.0,
                    max_sole_offset=0.0015, max_sole_lr_diff=0.001, max_toe_pitch_deg=15.0):
    """Check rest-pose toe bone pitch/floor-piercing and left/right sole Z grounding."""
    if not isinstance(floor_z, (int, float)) or isinstance(floor_z, bool) or not math.isfinite(floor_z):
        raise ValueError("floor_z must be finite")
    _finite_positive(max_sole_offset, "max_sole_offset", allow_zero=True)
    _finite_positive(max_sole_lr_diff, "max_sole_lr_diff", allow_zero=True)
    _finite_positive(max_toe_pitch_deg, "max_toe_pitch_deg", allow_zero=True)

    toe_report = {}
    sole_report = {}
    ground_findings = []

    if human_bones is not None:
        for key in ("leftToes", "rightToes"):
            bone_name = human_bones.get(key)
            if not bone_name:
                continue
            info = rest_bones.get(bone_name)
            if not info:
                continue
            head = info.get("head_local")
            tail = info.get("tail_local")
            if not head or not tail or not _is_finite(list(head) + list(tail)):
                continue
            horiz = math.hypot(float(tail[0]) - float(head[0]), float(tail[1]) - float(head[1]))
            dz = float(tail[2]) - float(head[2])
            pitch_deg = 90.0 if horiz <= 1e-9 else math.degrees(math.atan2(abs(dz), horiz))
            tail_z = float(tail[2])
            toe_report[key] = {
                "bone": bone_name,
                "head_z": round(float(head[2]), 5),
                "tail_z": round(tail_z, 5),
                "pitch_deg": round(pitch_deg, 2),
            }
            if tail_z < floor_z - 1e-6:
                ground_findings.append({
                    "code": "toe_bone_below_floor",
                    "human_bone": key,
                    "bone": bone_name,
                    "tail_z": round(tail_z, 5),
                    "floor_z": floor_z,
                })
            if pitch_deg > max_toe_pitch_deg:
                ground_findings.append({
                    "code": "toe_bone_steep_pitch",
                    "human_bone": key,
                    "bone": bone_name,
                    "pitch_deg": round(pitch_deg, 2),
                    "threshold_deg": max_toe_pitch_deg,
                })

    if mesh_sole_z is not None:
        l_min = mesh_sole_z.get("left_min_z")
        r_min = mesh_sole_z.get("right_min_z")
        for side, min_z in (("left", l_min), ("right", r_min)):
            if min_z is None:
                continue
            val = float(min_z)
            sole_report[f"{side}_min_z"] = round(val, 5)
            if abs(val - floor_z) > max_sole_offset:
                ground_findings.append({
                    "code": "sole_grounding_offset",
                    "side": side,
                    "min_z": round(val, 5),
                    "floor_z": floor_z,
                    "threshold": max_sole_offset,
                })
        if l_min is not None and r_min is not None:
            diff = abs(float(l_min) - float(r_min))
            sole_report["lr_diff"] = round(diff, 5)
            if diff > max_sole_lr_diff:
                ground_findings.append({
                    "code": "sole_lr_height_mismatch",
                    "left_min_z": round(float(l_min), 5),
                    "right_min_z": round(float(r_min), 5),
                    "diff": round(diff, 5),
                    "threshold": max_sole_lr_diff,
                })

    status = "inspected" if (toe_report or sole_report) else "not_verified"
    return {
        "status": status,
        "floor_z": floor_z,
        "max_sole_offset": max_sole_offset,
        "max_sole_lr_diff": max_sole_lr_diff,
        "max_toe_pitch_deg": max_toe_pitch_deg,
        "toes": toe_report,
        "soles": sole_report,
        "findings": ground_findings,
    }


def audit_rig(armature, objects=(), human_bones=None, *, length_epsilon=1e-8,
              weight_tolerance=1e-4, max_influences=4, symmetry_axis="X",
              max_center_roll_skew_deg=10.0, max_pair_roll_asymmetry_deg=10.0,
              floor_z=0.0, max_sole_offset=0.0015, max_sole_lr_diff=0.001,
              max_toe_pitch_deg=15.0):
    """Read explicit rest/pose data and references; never modify or grade appearance.

    An optional versioned mapping is authored/reviewed against the actual model.
    Names, bone counts and apparent left/right coordinates are never inferred.
    Unmapped mask groups, unused deform bones and posed frames are observations.
    """
    if armature is None:
        raise ValueError("Rig audit requires an explicit armature")
    deform_names = _deform_names(armature)
    if armature.mode != "OBJECT":
        raise ValueError("Rig must be in Object Mode")
    _finite_positive(length_epsilon, "length_epsilon", allow_zero=True)
    _finite_positive(weight_tolerance, "weight_tolerance", allow_zero=True)
    if not isinstance(max_influences, int) or isinstance(max_influences, bool) or max_influences < 1:
        raise ValueError("max_influences must be a positive integer")
    objects = _meshes(objects) if objects else []
    bones = {bone.name: bone for bone in armature.data.bones}
    findings = []

    def finding(code, **details):
        findings.append({"code": code, **details})

    transforms = {}
    for obj in [armature] + objects:
        matrix = _matrix_rows(obj.matrix_world)
        scale = [float(value) for value in obj.scale]
        transforms[obj.name] = {"matrix_world": matrix, "local_scale": scale,
                                "parent": obj.parent.name if obj.parent else None}
        if not _is_finite([value for row in matrix for value in row] + scale):
            finding("nonfinite_object_transform", object=obj.name)
        elif any(value <= 0 for value in scale):
            finding("nonpositive_object_scale", object=obj.name,
                    note="Inspect reflection/collapse and export baking; this is not full VRM node validation")
    if not bones:
        finding("empty_armature")
    rest_bones = {}
    ancestor_names = {}
    for name in sorted(bones):
        bone = bones[name]
        head = [float(value) for value in bone.head_local]
        tail = [float(value) for value in bone.tail_local]
        matrix = _matrix_rows(bone.matrix_local)
        finite = _is_finite(head + tail + [value for row in matrix for value in row])
        length = math.dist(head, tail) if finite else None
        rest_bones[name] = {"parent": bone.parent.name if bone.parent else None,
                            "use_deform": bool(bone.use_deform), "head_local": head,
                            "tail_local": tail, "matrix_local": matrix, "length_local": length}
        if not finite:
            finding("nonfinite_rest_bone", bone=name)
        elif length <= length_epsilon:
            finding("short_or_zero_rest_bone", bone=name, length_local=length)
        ancestors = []
        visited = {name}
        parent = bone.parent
        while parent is not None:
            if parent.name in visited or parent.name not in bones:
                finding("invalid_bone_parent_chain", bone=name, parent=parent.name)
                break
            visited.add(parent.name)
            ancestors.append(parent.name)
            parent = parent.parent
        ancestor_names[name] = ancestors
    mapping_report = {"status": "not_verified", "reason": "No explicit humanoid mapping supplied"}
    bone_axes_report = {"status": "not_verified", "reason": "No explicit humanoid mapping supplied"}
    active_human_bones = None
    if human_bones is not None:
        mapped = _validate_humanoid_map(human_bones)
        active_human_bones = mapped
        missing_required = sorted(HUMANOID_REQUIRED - mapped.keys())
        for name in missing_required:
            finding("missing_required_humanoid_mapping", human_bone=name)
        reverse = {}
        for canonical, name in sorted(mapped.items()):
            reverse.setdefault(name, []).append(canonical)
            if name not in bones:
                finding("mapped_bone_not_found", human_bone=canonical, bone=name)
            if canonical in HUMANOID_NEEDS_PARENT and HUMANOID_PARENTS[canonical] not in mapped:
                finding("missing_optional_bone_dependency", human_bone=canonical,
                        required_parent=HUMANOID_PARENTS[canonical])
        for name, canonical_names in sorted(reverse.items()):
            if len(canonical_names) > 1:
                finding("duplicate_humanoid_assignment", bone=name, human_bones=canonical_names)
        hierarchy = []
        for canonical, name in sorted(mapped.items()):
            if name not in bones:
                continue
            expected = HUMANOID_PARENTS[canonical]
            while expected is not None and expected not in mapped:
                expected = HUMANOID_PARENTS[expected]
            nearest = next((reverse[ancestor][0] for ancestor in ancestor_names[name] if ancestor in reverse), None)
            hierarchy.append({"human_bone": canonical, "expected_mapped_parent": expected,
                              "nearest_mapped_ancestor": nearest})
            if nearest != expected:
                finding("humanoid_hierarchy_mismatch", human_bone=canonical,
                        expected_mapped_parent=expected, nearest_mapped_ancestor=nearest)
        mapping_report = {"status": "inspected", "schema": HUMANOID_MAP_SCHEMA,
                          "spec_version": HUMANOID_SPEC_VERSION, "human_bones": dict(sorted(mapped.items())),
                          "required": sorted(HUMANOID_REQUIRED), "missing_required": missing_required,
                          "optional_not_mapped": sorted(set(HUMANOID_PARENTS) - HUMANOID_REQUIRED - mapped.keys()),
                          "hierarchy": hierarchy,
                          "scope": "Blender rest-bone mapping only; not exported VRM/glTF validation"}
        bone_axes_report = audit_bone_axes(
            rest_bones, mapped, symmetry_axis=symmetry_axis,
            max_center_roll_skew_deg=max_center_roll_skew_deg,
            max_pair_roll_asymmetry_deg=max_pair_roll_asymmetry_deg,
        )
        findings.extend(bone_axes_report["findings"])
    else:
        inferred, convention = infer_standard_human_bones(rest_bones)
        if inferred:
            active_human_bones = inferred
            missing_required = sorted(HUMANOID_REQUIRED - inferred.keys())
            mapping_report = {
                "status": "inferred",
                "convention": convention,
                "human_bones": dict(sorted(inferred.items())),
                "required": sorted(HUMANOID_REQUIRED),
                "missing_required": missing_required,
                "scope": "Auto-inferred from standard bone names for bone-axis and grounding audits; pass --human-bones for full explicit humanoid verification",
            }
            bone_axes_report = audit_bone_axes(
                rest_bones, inferred, symmetry_axis=symmetry_axis,
                max_center_roll_skew_deg=max_center_roll_skew_deg,
                max_pair_roll_asymmetry_deg=max_pair_roll_asymmetry_deg,
            )
            findings.extend(bone_axes_report["findings"])
    pose = {"pose_position": armature.data.pose_position, "nonidentity_basis_bones": [],
            "active_action": bool(armature.animation_data and armature.animation_data.action),
            "constraints_per_bone": {}}
    for bone in sorted(armature.pose.bones, key=lambda item: item.name):
        basis = _matrix_rows(bone.matrix_basis)
        evaluated = _matrix_rows(bone.matrix)
        if not _is_finite([value for matrix in (basis, evaluated) for row in matrix for value in row]):
            finding("nonfinite_pose_bone", bone=bone.name)
        if any(abs(value - (1.0 if row == col else 0.0)) > 1e-7
               for row, values in enumerate(basis) for col, value in enumerate(values)):
            pose["nonidentity_basis_bones"].append(bone.name)
        if bone.constraints:
            pose["constraints_per_bone"][bone.name] = len(bone.constraints)
    sym_idx = 0 if symmetry_axis == "X" else 1
    l_min_z = None
    r_min_z = None
    mesh_reports = {}
    for obj in objects:
        mw = obj.matrix_world
        for v in obj.data.vertices:
            pw = mw @ v.co
            if pw.z < floor_z + 0.25:
                if pw[sym_idx] > 0.01 and (l_min_z is None or pw.z < l_min_z):
                    l_min_z = float(pw.z)
                elif pw[sym_idx] < -0.01 and (r_min_z is None or pw.z < r_min_z):
                    r_min_z = float(pw.z)
        modifiers = [modifier for modifier in obj.modifiers if modifier.type == "ARMATURE"]
        references = [{"modifier": modifier.name, "rig": modifier.object.name if modifier.object else None,
                       "show_viewport": bool(modifier.show_viewport), "show_render": bool(modifier.show_render),
                       "use_vertex_groups": bool(modifier.use_vertex_groups),
                       "use_bone_envelopes": bool(modifier.use_bone_envelopes)} for modifier in modifiers]
        if len(modifiers) != 1 or modifiers[0].object != armature:
            finding("armature_modifier_reference_mismatch", object=obj.name,
                    references=references, expected_rig=armature.name)
        if any(modifier.object == armature and not modifier.use_vertex_groups for modifier in modifiers):
            finding("vertex_group_deformation_disabled", object=obj.name,
                    note="Envelope-based deformation needs its own declared review")
        if obj.parent and obj.parent.type == "ARMATURE" and obj.parent != armature:
            finding("armature_parent_reference_mismatch", object=obj.name, parent=obj.parent.name)
        groups = {group.name for group in obj.vertex_groups}
        weights = _audit_weights(obj, deform_names, weight_tolerance, max_influences)
        for key, count in weights["counts"].items():
            if count:
                finding("deform_weights_" + key, object=obj.name, count=count)
        mesh_reports[obj.name] = {"armature_modifiers": references, "weights": weights,
                                 "groups_matching_deform_bones": sorted(groups & deform_names),
                                 "deform_bones_without_group": sorted(deform_names - groups),
                                 "groups_matching_nondeform_bones": sorted((groups & bones.keys()) - deform_names),
                                 "groups_without_bone": sorted(groups - bones.keys()),
                                 "notes": ["Groups without a bone may be intentional masks; unused bones need not have groups on every mesh."]}
    mesh_sole_z = {"left_min_z": l_min_z, "right_min_z": r_min_z} if objects else None
    grounding_report = audit_grounding(
        rest_bones,
        active_human_bones,
        mesh_sole_z=mesh_sole_z,
        floor_z=floor_z,
        max_sole_offset=max_sole_offset,
        max_sole_lr_diff=max_sole_lr_diff,
        max_toe_pitch_deg=max_toe_pitch_deg,
    )
    findings.extend(grounding_report["findings"])
    return {"schema": REPORT_SCHEMA, "command": "rig-audit", "status": "findings" if findings else "inspected",
            "rig": armature.name, "mechanical": {"finding_count": len(findings), "findings": findings},
            "rest_bones": rest_bones, "bone_axes": bone_axes_report, "grounding": grounding_report,
            "humanoid_mapping": mapping_report,
            "object_transforms": transforms, "current_pose": pose, "meshes": mesh_reports,
            "tolerances": {"bone_length_local_units": length_epsilon, "weight_sum": weight_tolerance,
                           "requested_influence_limit": max_influences,
                           "symmetry_axis": symmetry_axis,
                           "max_center_roll_skew_deg": max_center_roll_skew_deg,
                           "max_pair_roll_asymmetry_deg": max_pair_roll_asymmetry_deg,
                           "floor_z": floor_z,
                           "max_sole_offset": max_sole_offset,
                           "max_sole_lr_diff": max_sole_lr_diff,
                           "max_toe_pitch_deg": max_toe_pitch_deg},
            "review": {"appearance": {"status": "not_verified", "required": "Reference-matched front/side/oblique images, proportions, silhouette and joint placement"},
                       "motion": {"status": "not_verified", "required": "Neutral/intermediate/maximum/return and combined motions; inspect collapse, stretch and penetration"},
                       "target_application": {"status": "not_verified", "required": "Export/reimport and playback in each intended application"}},
            "notes": ["No bone count, naming convention, symmetry or left/right location is accepted as visual proof.",
                      "Absent optional humanoid bones are not missing-required findings; extra helper bones are allowed.",
                      "A nonidentity current pose is an observation, not proof of a bad rest pose. Nothing is reset or applied.",
                      "Finding-free inspected fields are not completion, appearance, motion or full VRM conformance approval."],
            "unverified": [
                ("anatomical/visual rest pose and model-side left/right visual sign "
                 "(center roll skew, L/R axis symmetry, knee hinge and toe roll checked mechanically against symmetry_axis)")
                if active_human_bones is not None
                else "anatomical/visual rest pose, bone roll and model-side left/right assignment",
                "constraint/driver/animation correctness, evaluated deformation and mesh contacts",
                "mapped humanoid transform scale after export, VRM metadata and target limits",
                "mesh deformation when no explicit meshes were supplied" if not objects else "mesh objects outside the explicit scope",
            ]}


def _face_areas_and_centroids(verts, faces):
    import numpy as np
    areas = np.zeros(len(faces), dtype=np.float64)
    centroids = np.zeros((len(faces), 3), dtype=np.float64)
    for idx, poly in enumerate(faces):
        if len(poly) < 3:
            continue
        pts = verts[list(poly)]
        centroids[idx] = pts.mean(axis=0)
        v0 = pts[0]
        total = 0.0
        for k in range(1, len(poly) - 1):
            cross = np.cross(pts[k] - v0, pts[k + 1] - v0)
            total += 0.5 * float(np.linalg.norm(cross))
        areas[idx] = total
    return areas, centroids


def _connected_face_components(faces):
    """Group polygon indices into connected components sharing at least one vertex."""
    vert_to_faces = {}
    for fi, poly in enumerate(faces):
        for vi in poly:
            vert_to_faces.setdefault(int(vi), []).append(fi)
    visited = [False] * len(faces)
    components = []
    for start in range(len(faces)):
        if visited[start]:
            continue
        stack = [start]
        visited[start] = True
        comp = []
        while stack:
            fi = stack.pop()
            comp.append(fi)
            for vi in faces[fi]:
                for nb in vert_to_faces.get(int(vi), ()):
                    if not visited[nb]:
                        visited[nb] = True
                        stack.append(nb)
        components.append(comp)
    return components


def _extract_boundary_loops(faces):
    """Return list of (vertex_sequence, is_closed) for edges used by exactly 1 face."""
    edge_counts = {}
    for poly in faces:
        n = len(poly)
        if n < 2:
            continue
        for i in range(n):
            a = int(poly[i])
            b = int(poly[(i + 1) % n])
            if a == b:
                continue
            key = (a, b) if a < b else (b, a)
            edge_counts[key] = edge_counts.get(key, 0) + 1
    boundary_edges = [edge for edge, count in edge_counts.items() if count == 1]
    if not boundary_edges:
        return []
    adj = {}
    for a, b in boundary_edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    for k in adj:
        adj[k].sort()
    used_edges = set()
    loops = []

    def mark(u, v):
        used_edges.add((u, v) if u < v else (v, u))

    def is_used(u, v):
        return ((u, v) if u < v else (v, u)) in used_edges

    # Start open chains from degree != 2 vertices first, then closed loops.
    starts = sorted(v for v, nbs in adj.items() if len(nbs) != 2)
    starts.extend(sorted(v for v, nbs in adj.items() if len(nbs) == 2))
    for start in starts:
        for nb in adj[start]:
            if is_used(start, nb):
                continue
            seq = [start, nb]
            mark(start, nb)
            prev, curr = start, nb
            while True:
                next_candidates = [w for w in adj[curr] if w != prev and not is_used(curr, w)]
                if not next_candidates:
                    break
                nxt = next_candidates[0]
                mark(curr, nxt)
                if nxt == start:
                    loops.append((seq, True))
                    seq = None
                    break
                seq.append(nxt)
                prev, curr = curr, nxt
                if len(adj[curr]) != 2:
                    break
            if seq is not None:
                is_closed = len(seq) >= 3 and start in adj[seq[-1]] and not is_used(seq[-1], start)
                if is_closed:
                    mark(seq[-1], start)
                loops.append((seq, is_closed))
    return loops


def audit_neck_meshes_data(
    mesh_specs,
    *,
    z_min=None,
    z_max=None,
    band_source=None,
    max_island_faces=80,
    max_island_area=0.0005,
    min_loop_perimeter=0.015,
    partner_contact_tol=0.003,
    jagged_min_reversals=3,
    jagged_min_z_amp=0.0025,
):
    """Pure-numpy neck-join audit for floating islands, exposed neck open loops, and jagged collar rims."""
    import numpy as np

    if not isinstance(mesh_specs, dict) or not mesh_specs:
        raise ValueError("mesh_specs must be a non-empty dict of {name: {vertices, faces}}")
    if not isinstance(max_island_faces, int) or isinstance(max_island_faces, bool) or max_island_faces < 1:
        raise ValueError("max_island_faces must be a positive integer")
    _finite_positive(max_island_area, "max_island_area", allow_zero=True)
    _finite_positive(min_loop_perimeter, "min_loop_perimeter", allow_zero=True)
    _finite_positive(partner_contact_tol, "partner_contact_tol", allow_zero=True)
    if not isinstance(jagged_min_reversals, int) or isinstance(jagged_min_reversals, bool) or jagged_min_reversals < 1:
        raise ValueError("jagged_min_reversals must be a positive integer")
    _finite_positive(jagged_min_z_amp, "jagged_min_z_amp", allow_zero=True)

    normalized = {}
    all_z_min = None
    all_z_max = None
    for name in sorted(mesh_specs):
        spec = mesh_specs[name]
        verts = np.asarray(spec["vertices"], dtype=np.float64)
        if verts.ndim != 2 or verts.shape[1] != 3:
            raise ValueError(f"vertices for {name} must have shape (N, 3)")
        faces = [tuple(int(i) for i in f) for f in spec["faces"]]
        normalized[name] = (verts, faces)
        if len(verts):
            vmin = float(verts[:, 2].min())
            vmax = float(verts[:, 2].max())
            all_z_min = vmin if all_z_min is None else min(all_z_min, vmin)
            all_z_max = vmax if all_z_max is None else max(all_z_max, vmax)

    if z_min is not None and z_max is not None:
        z_min = float(z_min)
        z_max = float(z_max)
        if not (math.isfinite(z_min) and math.isfinite(z_max)) or z_min >= z_max:
            raise ValueError("z_min must be strictly less than z_max")
        source_label = band_source or "explicit"
    elif z_min is not None or z_max is not None:
        raise ValueError("Specify both z_min and z_max together, or omit both")
    else:
        if all_z_min is None or all_z_max is None or all_z_max <= all_z_min:
            z_min, z_max = 0.0, 1.0
        else:
            span = all_z_max - all_z_min
            z_min = all_z_min + 0.72 * span
            z_max = all_z_min + 0.88 * span
        source_label = band_source or "auto_height_ratio"

    floating_islands = []
    non_neck_islands = []
    neck_open_loops = []
    jagged_rims = []
    findings = []
    object_summaries = {}

    # Pre-filter partner vertices near the neck band for fast distance checks.
    band_pad = max(partner_contact_tol * 4.0, 0.05)
    partner_band_verts = {}
    for name, (verts, _) in normalized.items():
        if len(verts):
            mask = (verts[:, 2] >= z_min - band_pad) & (verts[:, 2] <= z_max + band_pad)
            partner_band_verts[name] = verts[mask]
        else:
            partner_band_verts[name] = verts

    for name, (verts, faces) in normalized.items():
        areas, centroids = _face_areas_and_centroids(verts, faces)
        components = _connected_face_components(faces)
        comp_stats = []
        for ci, comp in enumerate(components):
            comp_faces = len(comp)
            comp_area = float(areas[comp].sum()) if comp else 0.0
            comp_vids = sorted({vi for fi in comp for vi in faces[fi]})
            comp_pts = verts[comp_vids] if comp_vids else np.zeros((0, 3), dtype=np.float64)
            if len(comp_pts):
                if comp_area > 0.0:
                    w = areas[comp]
                    centroid = (centroids[comp] * w[:, None]).sum(axis=0) / comp_area
                else:
                    centroid = comp_pts.mean(axis=0)
                cz_min = float(comp_pts[:, 2].min())
                cz_max = float(comp_pts[:, 2].max())
            else:
                centroid = np.zeros(3, dtype=np.float64)
                cz_min = cz_max = 0.0
            comp_stats.append({
                "component_index": ci,
                "face_count": comp_faces,
                "vertex_count": len(comp_vids),
                "area": round(comp_area, 6),
                "centroid": [round(float(v), 5) for v in centroid],
                "z_range": [round(cz_min, 5), round(cz_max, 5)],
                "in_neck_band": bool(cz_max >= z_min and cz_min <= z_max),
            })
        main_idx = None
        if comp_stats:
            main_stat = max(comp_stats, key=lambda s: (s["face_count"], s["area"]))
            main_idx = main_stat["component_index"]
        obj_floating = 0
        for st in comp_stats:
            if st["component_index"] == main_idx:
                continue
            if st["face_count"] <= max_island_faces or st["area"] <= max_island_area:
                entry = {"object": name, **st}
                if st["in_neck_band"]:
                    floating_islands.append(entry)
                    findings.append({"code": "floating_island", **entry})
                    obj_floating += 1
                else:
                    non_neck_islands.append(entry)

        # Combine other objects' vertices near neck band for partner distance.
        other_chunks = [v for oname, v in partner_band_verts.items() if oname != name and len(v)]
        other_pts = np.vstack(other_chunks) if other_chunks else None

        loops = _extract_boundary_loops(faces)
        obj_open = 0
        obj_jagged = 0
        for li, (seq, is_closed) in enumerate(loops):
            pts = verts[seq]
            if len(pts) < 2:
                continue
            diffs = np.diff(pts, axis=0)
            if is_closed:
                diffs = np.vstack([diffs, pts[0:1] - pts[-1:]])
            seg_lens = np.linalg.norm(diffs, axis=1)
            perimeter = float(seg_lens.sum())
            lz_min = float(pts[:, 2].min())
            lz_max = float(pts[:, 2].max())
            lz_span = lz_max - lz_min
            l_centroid = pts.mean(axis=0)
            in_band_frac = float(((pts[:, 2] >= z_min) & (pts[:, 2] <= z_max)).mean())
            in_band = bool((z_min <= float(l_centroid[2]) <= z_max) or in_band_frac >= 0.5)
            if not in_band:
                continue

            nearest_med = None
            nearest_min = None
            if other_pts is not None and len(other_pts):
                # Compute distance from each loop vertex to nearest partner vertex in neck band.
                dists = []
                for pt in pts:
                    d2 = np.sum((other_pts - pt) ** 2, axis=1)
                    dists.append(math.sqrt(float(d2.min())))
                nearest_med = round(float(np.median(dists)), 5)
                nearest_min = round(float(min(dists)), 5)

            exposed = (nearest_med is None) or (nearest_med > partner_contact_tol)
            if perimeter >= min_loop_perimeter and exposed:
                loop_entry = {
                    "object": name,
                    "loop_index": li,
                    "vertex_count": len(seq),
                    "is_closed": bool(is_closed),
                    "perimeter": round(perimeter, 5),
                    "z_range": [round(lz_min, 5), round(lz_max, 5)],
                    "z_span": round(lz_span, 5),
                    "centroid": [round(float(v), 5) for v in l_centroid],
                    "nearest_partner_median_dist": nearest_med,
                    "nearest_partner_min_dist": nearest_min,
                }
                neck_open_loops.append(loop_entry)
                findings.append({"code": "neck_open_loop", **loop_entry})
                obj_open += 1

            # Jagged rim check via Z-direction sign reversals and step amplitude.
            if len(pts) >= 6:
                dz = diffs[:, 2]
                signs = [1 if d > 1e-5 else (-1 if d < -1e-5 else 0) for d in dz]
                nonzero = [s for s in signs if s != 0]
                reversals = 0
                for k in range(1, len(nonzero)):
                    if nonzero[k] != nonzero[k - 1]:
                        reversals += 1
                if is_closed and len(nonzero) >= 2 and nonzero[0] != nonzero[-1]:
                    reversals += 1
                max_step_dz = float(np.max(np.abs(dz))) if len(dz) else 0.0
                if reversals >= jagged_min_reversals and max_step_dz >= jagged_min_z_amp:
                    jagged_entry = {
                        "object": name,
                        "loop_index": li,
                        "vertex_count": len(seq),
                        "is_closed": bool(is_closed),
                        "perimeter": round(perimeter, 5),
                        "z_reversals": int(reversals),
                        "max_step_dz": round(max_step_dz, 5),
                        "z_span": round(lz_span, 5),
                        "centroid": [round(float(v), 5) for v in l_centroid],
                    }
                    jagged_rims.append(jagged_entry)
                    findings.append({"code": "jagged_collar_rim", **jagged_entry})
                    obj_jagged += 1

        object_summaries[name] = {
            "vertex_count": int(len(verts)),
            "face_count": int(len(faces)),
            "component_count": len(comp_stats),
            "boundary_loop_count": len(loops),
            "floating_island_count": obj_floating,
            "neck_open_loop_count": obj_open,
            "jagged_rim_count": obj_jagged,
        }

    return {
        "schema": REPORT_SCHEMA,
        "command": "neck-audit",
        "status": "findings" if findings else "ok",
        "neck_band_z": {
            "z_min": round(z_min, 5),
            "z_max": round(z_max, 5),
            "source": source_label,
        },
        "thresholds": {
            "max_island_faces": max_island_faces,
            "max_island_area": max_island_area,
            "min_loop_perimeter": min_loop_perimeter,
            "partner_contact_tol": partner_contact_tol,
            "jagged_min_reversals": jagged_min_reversals,
            "jagged_min_z_amp": jagged_min_z_amp,
        },
        "objects": object_summaries,
        "floating_islands": floating_islands,
        "non_neck_islands": non_neck_islands,
        "neck_open_loops": neck_open_loops,
        "jagged_rims": jagged_rims,
        "findings": findings,
        "mechanical": {
            "finding_count": len(findings),
            "floating_island_count": len(floating_islands),
            "non_neck_island_count": len(non_neck_islands),
            "neck_open_loop_count": len(neck_open_loops),
            "jagged_rim_count": len(jagged_rims),
        },
        "unverified": [
            "visual appearance, shading, textures and whether a small island is an intentional accessory",
            "occlusion by excluded or hidden chokers, collars, ribbons and hair",
            "rigged neck rotation, bowing and looking-up deformation",
            "exported VRM/GLB appearance in target applications",
        ],
    }


def audit_neck_meshes(
    objects,
    armature=None,
    *,
    z_min=None,
    z_max=None,
    max_island_faces=80,
    max_island_area=0.0005,
    min_loop_perimeter=0.015,
    partner_contact_tol=0.003,
    jagged_min_reversals=3,
    jagged_min_z_amp=0.0025,
):
    """Inspect explicit Blender meshes in world space for neck-band scraps, open cuts, and jagged rims."""
    objects = _meshes(objects)
    band_source = None
    if z_min is None and z_max is None and armature is not None:
        if armature.type != "ARMATURE":
            raise ValueError("The explicit rig must be an armature")
        mw = armature.matrix_world
        neck_zs = []
        for bone in armature.data.bones:
            low = bone.name.lower()
            if "neck" in low or "head" in low:
                neck_zs.append(float((mw @ bone.head_local).z))
                if "neck" in low:
                    neck_zs.append(float((mw @ bone.tail_local).z))
        if neck_zs:
            z_min = min(neck_zs) - 0.08
            z_max = max(neck_zs) + 0.04
            band_source = "rig_neck_head_bones"
    mesh_specs = {}
    for obj in objects:
        mw = obj.matrix_world
        verts = [tuple(float(c) for c in (mw @ v.co)) for v in obj.data.vertices]
        faces = [tuple(int(i) for i in p.vertices) for p in obj.data.polygons]
        mesh_specs[obj.name] = {"vertices": verts, "faces": faces}
    return audit_neck_meshes_data(
        mesh_specs,
        z_min=z_min,
        z_max=z_max,
        band_source=band_source,
        max_island_faces=max_island_faces,
        max_island_area=max_island_area,
        min_loop_perimeter=min_loop_perimeter,
        partner_contact_tol=partner_contact_tol,
        jagged_min_reversals=jagged_min_reversals,
        jagged_min_z_amp=jagged_min_z_amp,
    )


def _face_normals_and_areas(verts, faces):
    import numpy as np
    normals = np.zeros((len(faces), 3), dtype=np.float64)
    areas = np.zeros(len(faces), dtype=np.float64)
    centroids = np.zeros((len(faces), 3), dtype=np.float64)
    for idx, poly in enumerate(faces):
        if len(poly) < 3:
            continue
        pts = verts[list(poly)]
        centroids[idx] = pts.mean(axis=0)
        v0 = pts[0]
        acc = np.zeros(3, dtype=np.float64)
        area = 0.0
        for k in range(1, len(poly) - 1):
            c = np.cross(pts[k] - v0, pts[k + 1] - v0)
            acc += c
            area += 0.5 * float(np.linalg.norm(c))
        areas[idx] = area
        nlen = float(np.linalg.norm(acc))
        if nlen > 1e-15:
            normals[idx] = acc / nlen
    return normals, areas, centroids


def _estimate_eye_center(verts):
    import numpy as np
    vmin = verts.min(axis=0)
    vmax = verts.max(axis=0)
    span = vmax - vmin
    center = 0.5 * (vmin + vmax)
    r_xz = 0.5 * max(float(span[0]), float(span[2]))
    y_span = float(span[1])
    # For a front-facing (-Y) spherical cap or hemisphere, recover sphere radius R = (a^2 + h^2) / (2h).
    if r_xz > 1e-6 and y_span < 1.5 * r_xz:
        if y_span > 1e-6:
            r_fit = (r_xz * r_xz + y_span * y_span) / (2.0 * y_span)
            r_fit = min(max(r_fit, r_xz), 20.0 * r_xz)
        else:
            r_fit = r_xz
        center[1] = float(vmin[1]) + r_fit
        return center, r_fit
    return center, max(r_xz, 0.5 * y_span, 1e-6)


def _face_front_occlusion_ratio(face_verts, face_faces, eye_center, r_est, eye_front_y):
    """Estimate fraction of central eye-opening rays (-Y) blocked by face mesh triangles in front of eyeball."""
    import numpy as np
    if face_verts is None or not len(face_verts) or not face_faces:
        return 0.0
    cx, _, cz = float(eye_center[0]), float(eye_center[1]), float(eye_center[2])
    sample_r = 0.50 * r_est
    if sample_r <= 1e-6:
        return 0.0
    # Build 2D grid points inside circle of radius sample_r in XZ plane.
    offs = np.linspace(-sample_r, sample_r, 5)
    samples = []
    for dx in offs:
        for dz in offs:
            if dx * dx + dz * dz <= sample_r * sample_r + 1e-12:
                samples.append((cx + float(dx), cz + float(dz)))
    if not samples:
        return 0.0

    # Filter face triangles whose XZ bbox overlaps the eye sample region and sit in front of eye center.
    x0, x1 = cx - sample_r, cx + sample_r
    z0, z1 = cz - sample_r, cz + sample_r
    tris = []
    for poly in face_faces:
        if len(poly) < 3:
            continue
        pts = face_verts[list(poly)]
        if pts[:, 0].max() < x0 or pts[:, 0].min() > x1 or pts[:, 2].max() < z0 or pts[:, 2].min() > z1:
            continue
        if pts[:, 1].min() > eye_front_y + 0.002:
            continue
        p0 = pts[0]
        for k in range(1, len(poly) - 1):
            tris.append((p0, pts[k], pts[k + 1]))
    if not tris:
        return 0.0

    blocked = 0
    for sx, sz in samples:
        hit_y = None
        for a, b, c in tris:
            # 2D barycentric test in XZ plane.
            v0x, v0z = float(c[0] - a[0]), float(c[2] - a[2])
            v1x, v1z = float(b[0] - a[0]), float(b[2] - a[2])
            v2x, v2z = sx - float(a[0]), sz - float(a[2])
            dot00 = v0x * v0x + v0z * v0z
            dot01 = v0x * v1x + v0z * v1z
            dot02 = v0x * v2x + v0z * v2z
            dot11 = v1x * v1x + v1z * v1z
            dot12 = v1x * v2x + v1z * v2z
            denom = dot00 * dot11 - dot01 * dot01
            if abs(denom) < 1e-18:
                continue
            inv = 1.0 / denom
            u = (dot11 * dot02 - dot01 * dot12) * inv
            v = (dot00 * dot12 - dot01 * dot02) * inv
            if u >= -1e-6 and v >= -1e-6 and (u + v) <= 1.0 + 1e-6:
                y_val = float(a[1]) + u * float(c[1] - a[1]) + v * float(b[1] - a[1])
                if hit_y is None or y_val < hit_y:
                    hit_y = y_val
        if hit_y is not None and hit_y < eye_front_y + 0.0005:
            blocked += 1
    return float(blocked) / float(len(samples))


def _socket_rim(socket, face_verts, face_faces):
    """Trace the socket's skin-side boundary, independent of vertex order."""
    from collections import Counter, defaultdict
    import numpy as np

    def boundary(polys):
        uses = Counter()
        for poly in polys:
            for i, a in enumerate(poly):
                uses[tuple(sorted((int(a), int(poly[i - 1]))))] += 1
        return [edge for edge, count in uses.items() if count == 1]

    verts = np.asarray(socket["vertices"], dtype=float)
    if verts.ndim != 2 or verts.shape[1] != 3 or not np.isfinite(verts).all():
        raise ValueError("Invalid socket vertices")
    skin = {i for edge in boundary(face_faces) for i in edge}
    graph = defaultdict(set)
    for i, j in boundary(socket["faces"]):
        if i < 0 or j >= len(verts):
            raise ValueError("Invalid socket index")
        graph[i].add(j)
        graph[j].add(i)
    if any(len(neighbors) != 2 for neighbors in graph.values()):
        raise ValueError("Socket has a branched or open rim")
    remaining = set(graph)
    matches = []
    while remaining:
        loop = [min(remaining)]
        remaining.remove(loop[0])
        while graph[loop[-1]] & remaining:
            nxt = min(graph[loop[-1]] & remaining)
            remaining.remove(nxt)
            loop.append(nxt)
        rim = verts[loop]
        # All rim points must actually be on the face. Some canthi are non-manifold.
        nearest = []
        for p in rim:
            dist = np.linalg.norm(face_verts - p, axis=1)
            if dist.min() > 1e-5:
                break
            nearest.append(int(dist.argmin()))
        if (len(nearest) == len(loop) and len(loop) >= 6 and
                sum(i in skin for i in nearest) >= 0.75 * len(loop)):
            matches.append(rim)
    if len(matches) != 1:
        raise ValueError("Expected exactly one socket rim coincident with the open face boundary")
    return matches[0]


def _front_depth_grid(vertices, faces, xs, zs):
    """Nearest -Y-facing depth per orthographic ray. Count both face windings."""
    import numpy as np
    depth = np.full((len(zs), len(xs)), np.inf)
    for poly in faces:
        pts = vertices[list(poly)]
        if (pts[:, 0].max() < xs[0] or pts[:, 0].min() > xs[-1] or
                pts[:, 2].max() < zs[0] or pts[:, 2].min() > zs[-1]):
            continue
        a = pts[0]
        for i in range(1, len(pts) - 1):
            b, c = pts[i:i + 2]
            u, v = b - a, c - a
            det = u[0] * v[2] - u[2] * v[0]
            if abs(det) < 1e-16:
                continue
            def span(axis, k):
                return slice(axis.searchsorted(min(a[k], b[k], c[k])),
                             axis.searchsorted(max(a[k], b[k], c[k]), side="right"))
            ix, iz = span(xs, 0), span(zs, 2)
            if ix.start == ix.stop or iz.start == iz.stop:
                continue
            x = xs[None, ix] - a[0]
            z = zs[iz, None] - a[2]
            s = (x * v[2] - z * v[0]) / det
            t = (z * u[0] - x * u[2]) / det
            inside = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
            dst = depth[iz, ix]
            np.minimum(dst, a[1] + s * u[1] + t * v[1], out=dst, where=inside)
    return depth


def _aperture_metrics(socket, face_verts, face_faces, verts, faces, center, radius):
    """Sample the whole projected opening and report the central half separately."""
    import numpy as np
    rim = _socket_rim(socket, face_verts, face_faces)
    path = np.vstack((rim, rim[0]))
    lengths = np.linalg.norm(np.diff(path, axis=0), axis=1)
    if (lengths < 1e-9).any():
        raise ValueError("Degenerate socket edge")
    # Uniform arc length prevents a dense canthus from dominating p20.
    dist = np.r_[0., np.cumsum(lengths)]
    rim_y = np.interp((np.arange(4096) + .5) * dist[-1] / 4096, dist, path[:, 1])
    front = float(np.percentile(rim_y, 20))
    lo, hi = rim.min(axis=0), rim.max(axis=0)
    middle = (lo + hi) / 2
    if (not (lo[0] < center[0] < hi[0] and lo[2] < center[2] < hi[2])
            or hi[0] - lo[0] < .5 * radius or hi[2] - lo[2] < .1 * radius):
        raise ValueError("Socket does not correspond to this eye or opening is too small")
    def axis(k):
        n = max(64, min(512, math.ceil((hi[k] - lo[k]) / .00025)))
        return lo[k] + (np.arange(n) + .5) * (hi[k] - lo[k]) / n
    xs, zs = axis(0), axis(2)
    x, z = xs[None, :], zs[:, None]
    aperture = np.zeros((len(zs), len(xs)), dtype=bool)
    for a, b in zip(path, path[1:]):
        if a[2] != b[2]:
            cross = ((a[2] > z) != (b[2] > z))
            aperture ^= cross & (x < a[0] + (z - a[2]) * (b[0] - a[0]) / (b[2] - a[2]))
    central = (aperture & (abs(x - middle[0]) <= .25 * (hi[0] - lo[0]))
               & (abs(z - middle[2]) <= .25 * (hi[2] - lo[2])))
    if central.sum() < 64 or aperture.sum() < .25 * aperture.size:
        raise ValueError("Insufficient aperture samples")
    eye = _front_depth_grid(verts, faces, xs, zs)
    face = _front_depth_grid(face_verts, face_faces, xs, zs)
    missing = aperture & ~np.isfinite(eye)
    blocked = aperture & ~missing & (face < eye + .0005)
    # Small floating remnants must not pass the area threshold at the periphery.
    # Flood from the aperture edge; only skin continuous with the lid can be a margin.
    from collections import deque
    outside = np.pad(~aperture, 1, constant_values=True)
    rows, cols = aperture.shape
    edge = np.zeros_like(aperture)
    for dr in range(3):
        for dc in range(3):
            edge |= outside[dr:dr + rows, dc:dc + cols]
    isolated = blocked.copy()
    queue = deque(zip(*np.nonzero(edge & blocked)))
    while queue:
        i, j = queue.popleft()
        if not isolated[i, j]:
            continue
        isolated[i, j] = False
        for ii in range(max(0, i - 1), min(rows, i + 2)):
            for jj in range(max(0, j - 1), min(cols, j + 2)):
                if isolated[ii, jj]:
                    queue.append((ii, jj))
    return {
        "isolated_blocked": int(isolated.sum()),
        "method": "socket_boundary", "rim_vertices": len(rim),
        "rim_p20_y_mm": round(front * 1000, 5),
        "recess_mm": (float(verts[:, 1].min()) - front) * 1000,
        "rays": int(aperture.sum()), "blocked": int(blocked.sum()),
        "central_rays": int(central.sum()), "central_blocked": int((blocked & central).sum()),
        "missing_eye": int(missing.sum()),
    }


def _socket_contrast_edges(socket):
    """Flag high-contrast flat colors across shared edges, independent of slot names."""
    colors = socket.get("face_rgb")
    if colors is None:
        return 0
    if len(colors) != len(socket["faces"]):
        raise ValueError("Expected one color or None per socket polygon")
    seen = {}
    jumps = set()
    for face, rgb in zip(socket["faces"], colors):
        if rgb is None:
            continue
        y = sum(float(v) * w for v, w in zip(rgb, (.2126, .7152, .0722)))
        for a, b in zip(face, (*face[1:], face[0])):
            edge = tuple(sorted((int(a), int(b))))
            prev = seen.setdefault(edge, y)
            # Review threshold for an abrupt light/dark transition in linear RGB.
            if max(y, prev) + .05 >= 3 * (min(y, prev) + .05):
                jumps.add(edge)
    return len(jumps)


def _socket_flat_rgb(material):
    if material is None:
        return None
    if not material.node_tree:
        return tuple(material.diffuse_color[:3])
    shaders = [n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if len(shaders) != 1:
        return None
    color = shaders[0].inputs['Base Color']
    return None if color.is_linked else tuple(color.default_value[:3])


def audit_eye_meshes_data(
    eye_meshes,
    *,
    eyelash_meshes=None,
    highlight_meshes=None,
    shadow_meshes=None,
    cornea_meshes=None,
    face_mesh=None,
    socket_meshes=None,
    eye_materials=None,
    highlight_materials=None,
    shadow_materials=None,
    cornea_materials=None,
    max_recess_mm=3.5,
    max_concavity_mm=1.5,
    max_inward_normal_ratio=0.05,
    max_eyelash_inverted_ratio=0.20,
    max_eye_front_occlusion=0.10,
    min_sclera_span_deg=70.0,
    max_lash_lid_gap_mm=3.0,
    min_face_area=1e-10,
    max_cornea_metallic=0.05,
):
    """Pure-numpy audit for eyeball normals/recess/occlusion/coverage, independent eyelashes, L4 highlights, and L1/L2/L3 shaders."""
    import numpy as np

    if not isinstance(eye_meshes, dict) or not eye_meshes:
        raise ValueError("eye_meshes must be a non-empty dict of {name: {vertices, faces}}")
    _finite_positive(max_recess_mm, "max_recess_mm", allow_zero=True)
    _finite_positive(max_concavity_mm, "max_concavity_mm", allow_zero=True)
    _finite_positive(max_inward_normal_ratio, "max_inward_normal_ratio", allow_zero=True)
    _finite_positive(max_eyelash_inverted_ratio, "max_eyelash_inverted_ratio", allow_zero=True)
    _finite_positive(max_eye_front_occlusion, "max_eye_front_occlusion", allow_zero=True)
    _finite_positive(min_sclera_span_deg, "min_sclera_span_deg", allow_zero=True)
    _finite_positive(max_lash_lid_gap_mm, "max_lash_lid_gap_mm", allow_zero=True)
    _finite_positive(min_face_area, "min_face_area", allow_zero=True)
    _finite_positive(max_cornea_metallic, "max_cornea_metallic", allow_zero=True)

    eye_issues = []
    eyelash_issues = []
    material_and_layer_issues = []
    findings = []

    def add_issue(bucket, code, **details):
        item = {"code": code, **details}
        bucket.append(item)
        findings.append(item)

    face_verts = None
    face_faces = None
    face_name = None
    if face_mesh is not None:
        face_name = face_mesh.get("name")
        face_verts = np.asarray(face_mesh["vertices"], dtype=np.float64)
        face_faces = [tuple(int(i) for i in f) for f in face_mesh.get("faces", [])]
        if face_verts.ndim != 2 or face_verts.shape[1] != 3:
            raise ValueError("face_mesh vertices must have shape (N, 3)")

    if socket_meshes is not None:
        if face_verts is None or not face_faces or set(socket_meshes) != set(eye_meshes):
            raise ValueError("Socket audit requires a face and exactly one socket per eye")
    eye_summaries = {}
    eye_centers = []
    for name in sorted(eye_meshes):
        spec = eye_meshes[name]
        verts = np.asarray(spec["vertices"], dtype=np.float64)
        faces = [tuple(int(i) for i in f) for f in spec["faces"]]
        if verts.ndim != 2 or verts.shape[1] != 3 or not len(verts) or not faces:
            add_issue(eye_issues, "eye_empty_mesh", object=name)
            eye_summaries[name] = {"vertex_count": int(len(verts)), "face_count": len(faces)}
            continue
        normals, areas, centroids = _face_normals_and_areas(verts, faces)
        center, r_est = _estimate_eye_center(verts)
        eye_centers.append(center)
        valid_mask = areas > min_face_area
        valid_count = int(valid_mask.sum())
        inward_count = 0
        if valid_count:
            out_vecs = centroids[valid_mask] - center
            out_lens = np.linalg.norm(out_vecs, axis=1)
            nz = out_lens > 1e-12
            if nz.any():
                dots = np.sum(normals[valid_mask][nz] * (out_vecs[nz] / out_lens[nz, None]), axis=1)
                inward_count = int((dots < 0.0).sum())
        inward_ratio = float(inward_count) / float(valid_count) if valid_count else 0.0
        if inward_ratio > max_inward_normal_ratio:
            add_issue(
                eye_issues, "eye_inverted_normals", object=name,
                inward_faces=inward_count, valid_faces=valid_count,
                inward_ratio=round(inward_ratio, 5), threshold=max_inward_normal_ratio,
            )

        # Front (-Y) concavity check: compare central front Y against surrounding front ring Y.
        y_min = float(verts[:, 1].min())
        y_max = float(verts[:, 1].max())
        front_mask = verts[:, 1] <= (y_min + 0.55 * max(y_max - y_min, 1e-6))
        front_pts = verts[front_mask]
        concavity_mm = 0.0
        if len(front_pts) >= 6:
            dx = front_pts[:, 0] - center[0]
            dz = front_pts[:, 2] - center[2]
            r_xz = np.sqrt(dx * dx + dz * dz)
            max_r = float(r_xz.max())
            if max_r > 1e-6:
                core = front_pts[r_xz <= 0.35 * max_r]
                ring = front_pts[(r_xz >= 0.45 * max_r) & (r_xz <= 0.85 * max_r)]
                if len(core) and len(ring):
                    # Positive concavity means center is recessed deeper (+Y) than surrounding ring.
                    concavity_mm = (float(core[:, 1].mean()) - float(ring[:, 1].min())) * 1000.0
                    if concavity_mm > max_concavity_mm:
                        add_issue(
                            eye_issues, "eye_excessive_concavity", object=name,
                            concavity_mm=round(concavity_mm, 4), threshold_mm=max_concavity_mm,
                        )

        # Recess behind local eyelid opening rim (-Y front), ignoring distant nose tip / cheeks.
        recess_mm = None
        aperture = None
        if socket_meshes is not None:
            aperture = _aperture_metrics(socket_meshes[name], face_verts, face_faces,
                                         verts, faces, center, r_est)
            recess_mm = aperture.pop("recess_mm")
            jumps = _socket_contrast_edges(socket_meshes[name])
            if jumps:
                add_issue(eye_issues, "socket_material_contrast", object=name,
                          shared_edges=jumps, min_luminance_ratio=3.0)
        elif face_verts is not None and len(face_verts):
            rx = max(1.15 * r_est, 0.012)
            rz = max(1.15 * r_est, 0.012)
            fmask = (
                (np.abs(face_verts[:, 0] - center[0]) <= rx) &
                (np.abs(face_verts[:, 2] - center[2]) <= rz) &
                (face_verts[:, 1] <= center[1] + 0.25 * r_est)
            )
            f_local = face_verts[fmask]
            if len(f_local):
                # Use front-biased p20 so inner eye-socket wall vertices (+Y) do not mask excessive recess.
                lid_rim_y = float(np.percentile(f_local[:, 1], 20))
                recess_mm = (y_min - lid_rim_y) * 1000.0
        if recess_mm is not None and recess_mm > max_recess_mm:
            add_issue(eye_issues, "eye_excessive_recess", object=name,
                      recess_mm=round(recess_mm, 4), threshold_mm=max_recess_mm)

        # Horizontal angular coverage (sclera span) seen from eyeball center around -Y front.
        az = np.arctan2(verts[:, 0] - center[0], -(verts[:, 1] - center[1]))
        sclera_span_deg = float(np.degrees(float(az.max()) - float(az.min()))) if len(az) else 0.0
        if sclera_span_deg < min_sclera_span_deg:
            add_issue(
                eye_issues, "eye_narrow_sclera_coverage", object=name,
                sclera_span_deg=round(sclera_span_deg, 2), threshold_deg=min_sclera_span_deg,
            )

        # Front occlusion check (leftover eye-floor faces on face mesh blocking eyeball front).
        front_occlusion_ratio = None
        if face_verts is not None and face_faces:
            if aperture is None:
                front_occlusion_ratio = _face_front_occlusion_ratio(face_verts, face_faces, center, r_est, y_min)
            else:
                front_occlusion_ratio = aperture["blocked"] / aperture["rays"]
                if aperture["missing_eye"]:
                    add_issue(eye_issues, "eye_aperture_uncovered", object=name,
                              rays=aperture["missing_eye"])
                if aperture["isolated_blocked"]:
                    add_issue(eye_issues, "eye_isolated_occluder", object=name,
                              rays=aperture["isolated_blocked"])
                if aperture["central_blocked"]:
                    add_issue(eye_issues, "eye_center_occluded", object=name,
                              rays=aperture["central_blocked"])
            if front_occlusion_ratio > max_eye_front_occlusion:
                add_issue(
                    eye_issues, "eye_front_occluded_by_face", object=name,
                    occlusion_ratio=round(front_occlusion_ratio, 5),
                    threshold=max_eye_front_occlusion,
                )

        eye_summaries[name] = {
            "vertex_count": int(len(verts)),
            "face_count": len(faces),
            "inward_normal_ratio": round(inward_ratio, 5),
            "concavity_mm": round(concavity_mm, 4),
            "recess_mm": round(recess_mm, 4) if recess_mm is not None else None,
            "sclera_span_deg": round(sclera_span_deg, 2),
            "front_occlusion_ratio": round(front_occlusion_ratio, 5) if front_occlusion_ratio is not None else None,
        }

        if aperture is not None:
            eye_summaries[name]["aperture"] = aperture

    eyelash_summaries = {}
    if eyelash_meshes is not None:
        if not eyelash_meshes:
            add_issue(eyelash_issues, "missing_eyelash_object", message="No independent eyelash mesh supplied")
        for name in sorted(eyelash_meshes):
            if face_name and name == face_name:
                add_issue(eyelash_issues, "eyelash_not_independent", object=name)
            spec = eyelash_meshes[name]
            verts = np.asarray(spec["vertices"], dtype=np.float64)
            faces = [tuple(int(i) for i in f) for f in spec["faces"]]
            if verts.ndim != 2 or verts.shape[1] != 3 or not len(verts) or not faces:
                add_issue(eyelash_issues, "eyelash_empty_mesh", object=name)
                eyelash_summaries[name] = {"vertex_count": int(len(verts)), "face_count": len(faces)}
                continue
            normals, areas, lash_centroids = _face_normals_and_areas(verts, faces)
            degen_count = int((areas < min_face_area).sum())
            if degen_count > 0:
                add_issue(
                    eyelash_issues, "eyelash_degenerate_faces", object=name,
                    degenerate_faces=degen_count, total_faces=len(faces),
                )
            # Check outward/forward (-Y / away from nearest eyeball center) normal orientation.
            valid_lash = areas >= min_face_area
            valid_lash_count = int(valid_lash.sum())
            inverted_lash = 0
            inward_count_lash = backward_count_lash = downward_count_lash = 0
            if valid_lash_count:
                v_normals = normals[valid_lash]
                v_centroids = lash_centroids[valid_lash]
                if eye_centers:
                    ec_arr = np.asarray(eye_centers, dtype=np.float64)
                    for ln, lc in zip(v_normals, v_centroids):
                        dists2 = np.sum((ec_arr - lc) ** 2, axis=1)
                        nearest_c = ec_arr[int(np.argmin(dists2))]
                        out_vec = lc - nearest_c
                        olen = float(np.linalg.norm(out_vec))
                        ref_dir = (out_vec / olen) if olen > 1e-12 else np.array([0.0, -1.0, 0.0])
                        inward_vs_eye = float(np.dot(ln, ref_dir)) < -0.05
                        upper_downward = (float(lc[2]) > float(nearest_c[2])) and (float(ln[2]) < -0.45)
                        backward = float(ln[1]) > 0.1
                        inward_count_lash += int(inward_vs_eye)
                        backward_count_lash += int(backward)
                        downward_count_lash += int(upper_downward)
                        if inward_vs_eye or upper_downward or backward:
                            inverted_lash += 1
                else:
                    inverted_lash = backward_count_lash = int((v_normals[:, 1] > 0.1).sum())
            inverted_lash_ratio = float(inverted_lash) / float(valid_lash_count) if valid_lash_count else 0.0
            if valid_lash_count and inverted_lash_ratio > max_eyelash_inverted_ratio:
                add_issue(
                    eyelash_issues, "eyelash_inverted_normals", object=name,
                    inverted_faces=inverted_lash, valid_faces=valid_lash_count,
                    inverted_ratio=round(inverted_lash_ratio, 5),
                    threshold=max_eyelash_inverted_ratio,
                )
            # Check extreme adjacent face normal flips (>120 deg) as a sign of melted/folded ribbon.
            edge_faces = {}
            for fi, poly in enumerate(faces):
                n = len(poly)
                for k in range(n):
                    a, b = int(poly[k]), int(poly[(k + 1) % n])
                    if a != b:
                        key = (a, b) if a < b else (b, a)
                        edge_faces.setdefault(key, []).append(fi)
            shared_pairs = 0
            flipped_pairs = 0
            for flist in edge_faces.values():
                if len(flist) == 2:
                    f0, f1 = flist
                    if areas[f0] >= min_face_area and areas[f1] >= min_face_area:
                        shared_pairs += 1
                        if float(np.dot(normals[f0], normals[f1])) < -0.5:
                            flipped_pairs += 1
            flip_ratio = float(flipped_pairs) / float(shared_pairs) if shared_pairs else 0.0
            if shared_pairs and flip_ratio > 0.2:
                add_issue(
                    eyelash_issues, "eyelash_normal_collapse", object=name,
                    flipped_edges=flipped_pairs, shared_edges=shared_pairs,
                    flip_ratio=round(flip_ratio, 5),
                )
            # Eyelash-to-lid-rim proximity check: evaluate root-side p40 so curled/winged tips do not false-positive.
            lid_gap_root_p40_mm = None
            lid_gap_p90_mm = None
            if face_verts is not None and len(face_verts):
                lpad = 0.03
                lx0, lx1 = float(verts[:, 0].min()) - lpad, float(verts[:, 0].max()) + lpad
                ly0, ly1 = float(verts[:, 1].min()) - lpad, float(verts[:, 1].max()) + lpad
                lz0, lz1 = float(verts[:, 2].min()) - lpad, float(verts[:, 2].max()) + lpad
                fnear = face_verts[
                    (face_verts[:, 0] >= lx0) & (face_verts[:, 0] <= lx1) &
                    (face_verts[:, 1] >= ly0) & (face_verts[:, 1] <= ly1) &
                    (face_verts[:, 2] >= lz0) & (face_verts[:, 2] <= lz1)
                ]
                ref_face = fnear if len(fnear) else face_verts
                dists = [math.sqrt(float(np.sum((ref_face - pt) ** 2, axis=1).min())) for pt in verts]
                lid_gap_root_p40_mm = float(np.percentile(dists, 40)) * 1000.0
                lid_gap_p90_mm = float(np.percentile(dists, 90)) * 1000.0
                if lid_gap_root_p40_mm > max_lash_lid_gap_mm:
                    add_issue(
                        eyelash_issues, "eyelash_lid_gap", object=name,
                        lid_gap_root_p40_mm=round(lid_gap_root_p40_mm, 4),
                        lid_gap_p90_mm=round(lid_gap_p90_mm, 4),
                        threshold_mm=max_lash_lid_gap_mm,
                    )

            eyelash_summaries[name] = {
                "vertex_count": int(len(verts)),
                "face_count": len(faces),
                "degenerate_faces": degen_count,
                "inward_faces": inward_count_lash,
                "backward_faces": backward_count_lash,
                "downward_faces": downward_count_lash,
                "inverted_normal_ratio": round(inverted_lash_ratio, 5),
                "normal_flip_ratio": round(flip_ratio, 5),
                "lid_gap_root_p40_mm": round(lid_gap_root_p40_mm, 4) if lid_gap_root_p40_mm is not None else None,
                "lid_gap_p90_mm": round(lid_gap_p90_mm, 4) if lid_gap_p90_mm is not None else None,
            }

    # L1 eyeball material image-texture check (catch procedural solid-color or tiny dummy substitutes).
    for mat in (eye_materials or []):
        obj_name = mat.get("object", "")
        mat_name = mat.get("material", "")
        img_size = mat.get("image_size")
        tiny_img = (
            isinstance(img_size, (list, tuple))
            and len(img_size) >= 2
            and (int(img_size[0]) < 32 or int(img_size[1]) < 32)
        )
        if not mat.get("has_image_texture") or tiny_img:
            extra = {"image_size": [int(img_size[0]), int(img_size[1])]} if isinstance(img_size, (list, tuple)) and len(img_size) >= 2 else {}
            if tiny_img:
                extra["reason"] = "tiny_image_texture"
            add_issue(
                material_and_layer_issues, "eye_missing_image_texture",
                layer="eye", object=obj_name, material=mat_name, **extra,
            )

    # L4 highlight material checks (including glTF/GLB Principled BSDF compatibility).
    for mat in (highlight_materials or []):
        obj_name = mat.get("object", "")
        mat_name = mat.get("material", "")
        out_type = str(mat.get("output_shader_type", "")).upper()
        if mat.get("uses_principled_bsdf") is False or out_type == "MIX_SHADER":
            add_issue(
                material_and_layer_issues, "gltf_incompatible_shader",
                layer="highlight", object=obj_name, material=mat_name,
                output_shader_type=out_type or "NON_PRINCIPLED",
            )
        if not mat.get("alpha_linked"):
            add_issue(material_and_layer_issues, "highlight_alpha_unlinked", object=obj_name, material=mat_name)
        blend = str(mat.get("blend_method", "")).upper()
        if blend not in {"BLENDED", "BLEND"}:
            add_issue(
                material_and_layer_issues, "highlight_not_blended",
                object=obj_name, material=mat_name, blend_method=blend or "UNKNOWN",
            )
        if not mat.get("has_emission_or_unlit"):
            add_issue(
                material_and_layer_issues, "highlight_missing_emission_or_unlit",
                object=obj_name, material=mat_name,
            )

    # L3 shadow material glTF compatibility check (optional).
    for mat in (shadow_materials or []):
        obj_name = mat.get("object", "")
        mat_name = mat.get("material", "")
        out_type = str(mat.get("output_shader_type", "")).upper()
        if mat.get("uses_principled_bsdf") is False or out_type == "MIX_SHADER":
            add_issue(
                material_and_layer_issues, "gltf_incompatible_shader",
                layer="shadow", object=obj_name, material=mat_name,
                output_shader_type=out_type or "NON_PRINCIPLED",
            )

    # Layer order check: L4 highlight frontmost (-Y) must be in front of L3 shadow frontmost (-Y).
    if highlight_meshes and shadow_meshes:
        sh_pts_list = [np.asarray(s["vertices"], dtype=np.float64) for s in shadow_meshes.values() if len(s["vertices"])]
        if sh_pts_list:
            sh_all = np.vstack(sh_pts_list)
            for hname in sorted(highlight_meshes):
                hpts = np.asarray(highlight_meshes[hname]["vertices"], dtype=np.float64)
                if not len(hpts):
                    continue
                hx_mean = float(hpts[:, 0].mean())
                same_side = sh_all[sh_all[:, 0] >= 0.0] if hx_mean >= 0.0 else sh_all[sh_all[:, 0] <= 0.0]
                ref_sh = same_side if len(same_side) else sh_all
                hl_front_y = float(hpts[:, 1].min())
                sh_front_y = float(ref_sh[:, 1].min())
                if hl_front_y > sh_front_y:
                    add_issue(
                        material_and_layer_issues, "highlight_behind_shadow",
                        object=hname,
                        highlight_front_y=round(hl_front_y, 5),
                        shadow_front_y=round(sh_front_y, 5),
                        recess_behind_shadow_mm=round((hl_front_y - sh_front_y) * 1000.0, 4),
                    )

    # L2 cornea / glass metallic and glTF shader check.
    for mat in (cornea_materials or []):
        obj_name = mat.get("object", "")
        mat_name = mat.get("material", "")
        out_type = str(mat.get("output_shader_type", "")).upper()
        if mat.get("uses_principled_bsdf") is False or out_type == "MIX_SHADER":
            add_issue(
                material_and_layer_issues, "gltf_incompatible_shader",
                layer="cornea", object=obj_name, material=mat_name,
                output_shader_type=out_type or "NON_PRINCIPLED",
            )
        metallic = float(mat.get("metallic", 0.0))
        if metallic > max_cornea_metallic:
            add_issue(
                material_and_layer_issues, "cornea_high_metallic",
                object=obj_name, material=mat_name,
                metallic=round(metallic, 5), threshold=max_cornea_metallic,
            )

    return {
        "schema": REPORT_SCHEMA,
        "command": "eye-audit",
        "status": "findings" if findings else "ok",
        "thresholds": {
            "max_recess_mm": max_recess_mm,
            "max_concavity_mm": max_concavity_mm,
            "max_inward_normal_ratio": max_inward_normal_ratio,
            "max_eyelash_inverted_ratio": max_eyelash_inverted_ratio,
            "max_eye_front_occlusion": max_eye_front_occlusion,
            "min_sclera_span_deg": min_sclera_span_deg,
            "max_lash_lid_gap_mm": max_lash_lid_gap_mm,
            "min_face_area": min_face_area,
            "max_cornea_metallic": max_cornea_metallic,
        },
        "eyes": eye_summaries,
        "eyelashes": eyelash_summaries,
        "eye_materials": list(eye_materials or []),
        "highlight_materials": list(highlight_materials or []),
        "eye_issues": eye_issues,
        "eyelash_issues": eyelash_issues,
        "material_and_layer_issues": material_and_layer_issues,
        "findings": findings,
        "mechanical": {
            "finding_count": len(findings),
            "eye_issue_count": len(eye_issues),
            "eyelash_issue_count": len(eyelash_issues),
            "material_and_layer_issue_count": len(material_and_layer_issues),
        },
        "unverified": [
            "visual artwork fidelity, iris color/gradient and highlight aesthetics",
            "blink, wink, smile and gaze-tracking animation in intermediate weights",
            "occlusion or shadow casting from bangs, brows and external lighting rigs",
            "exported VRM/GLB material reproduction in target viewers and engines",
        ],
    }


def _material_output_shader_type(mat):
    if not getattr(mat, "use_nodes", False) or not mat.node_tree:
        return "NONE", False
    nodes = mat.node_tree.nodes
    has_principled = any(n.type == "BSDF_PRINCIPLED" for n in nodes)
    out_type = "NONE"
    for node in nodes:
        if node.type == "OUTPUT_MATERIAL":
            surf = node.inputs.get("Surface")
            if surf is not None and surf.is_linked and surf.links:
                out_type = str(surf.links[0].from_node.type)
                break
    uses_principled = (out_type == "BSDF_PRINCIPLED") or (has_principled and out_type != "MIX_SHADER")
    return out_type, bool(uses_principled)


def _surface_nodes(mat):
    """Walk connected Surface inputs, following the selected socket through groups."""
    tree = getattr(mat, "node_tree", None)
    if not tree:
        return
    todo = [(n.inputs.get("Surface"), ()) for n in tree.nodes
            if n.type == "OUTPUT_MATERIAL" and getattr(n, "is_active_output", True)]
    seen = set()
    while todo:
        sock, parents = todo.pop()
        if sock is None or not sock.is_linked:
            continue
        for link in sock.links:
            node, output = link.from_node, link.from_socket
            key = (tuple(g.as_pointer() for g in parents), output.as_pointer())
            if key in seen or not getattr(link, "is_valid", True) or getattr(link, "is_muted", False):
                continue
            seen.add(key)
            if getattr(node, "mute", False):
                todo.extend((q.from_socket, parents) for q in node.internal_links if q.to_socket == output)
                continue
            yield node
            if node.type == "GROUP" and node.node_tree:
                for sub in node.node_tree.nodes:
                    if sub.type == "GROUP_OUTPUT" and getattr(sub, "is_active_output", True):
                        todo.extend((p, parents+(node,)) for p in sub.inputs if p.identifier == output.identifier)
            elif node.type == "GROUP_INPUT" and parents:
                todo.extend((p, parents[:-1]) for p in parents[-1].inputs if p.identifier == output.identifier)
            else:
                todo.extend((p, parents) for p in node.inputs if p.is_linked and getattr(p, "enabled", True))


def _inspect_blender_highlight_material(obj, mat):
    blend = getattr(mat, "surface_render_method", None) or getattr(mat, "blend_method", "OPAQUE")
    out_type, uses_principled = _material_output_shader_type(mat)
    alpha_linked = False
    has_emission_or_unlit = False
    if getattr(mat, "use_nodes", False) and mat.node_tree:
        nodes = list(_surface_nodes(mat))
        has_transparent = any(n.type == "BSDF_TRANSPARENT" for n in nodes)
        for node in nodes:
            if node.type == "BSDF_PRINCIPLED":
                alpha_sock = node.inputs.get("Alpha")
                if alpha_sock is not None and alpha_sock.is_linked:
                    alpha_linked = True
                em_str = node.inputs.get("Emission Strength")
                if em_str is not None and (em_str.is_linked or float(em_str.default_value) > 0.0):
                    has_emission_or_unlit = True
            elif node.type == "EMISSION":
                has_emission_or_unlit = True
            elif node.type == "MIX_SHADER" and has_transparent:
                fac = node.inputs.get("Fac")
                if fac is not None and fac.is_linked:
                    alpha_linked = True
            elif node.type == "GROUP" and node.node_tree:
                gname = node.node_tree.name.lower()
                if "mtoon" in gname or "unlit" in gname or "toon" in gname:
                    has_emission_or_unlit = True
                    uses_principled = True
    return {
        "object": obj.name,
        "material": mat.name,
        "alpha_linked": bool(alpha_linked),
        "blend_method": str(blend),
        "has_emission_or_unlit": bool(has_emission_or_unlit),
        "output_shader_type": out_type,
        "uses_principled_bsdf": bool(uses_principled),
    }


def _inspect_blender_eye_material(obj, mat):
    has_image = False
    image_size = None
    if getattr(mat, "use_nodes", False) and mat.node_tree:
        for node in _surface_nodes(mat):
            if node.type != "TEX_IMAGE" or getattr(node, "image", None) is None:
                continue
            size = node.image.size
            image_size = [int(size[0]), int(size[1])]
            if min(image_size) >= 32:
                has_image = True
                break
    result = {"object": obj.name, "material": mat.name, "has_image_texture": bool(has_image)}
    if image_size is not None:
        result["image_size"] = image_size
    return result


def _inspect_blender_cornea_material(obj, mat):
    out_type, uses_principled = _material_output_shader_type(mat)
    metallic = 0.0
    if getattr(mat, "use_nodes", False) and mat.node_tree:
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                sock = node.inputs.get("Metallic")
                if sock is not None:
                    metallic = max(metallic, float(sock.default_value))
    return {
        "object": obj.name,
        "material": mat.name,
        "metallic": metallic,
        "output_shader_type": out_type,
        "uses_principled_bsdf": bool(uses_principled),
    }


def audit_eye_meshes(
    eye_objects,
    *,
    eyelash_objects=None,
    highlight_objects=None,
    shadow_objects=None,
    cornea_objects=None,
    face_object=None,
    socket_objects=None,
    max_recess_mm=3.5,
    max_concavity_mm=1.5,
    max_inward_normal_ratio=0.05,
    max_eyelash_inverted_ratio=0.20,
    max_eye_front_occlusion=0.10,
    min_sclera_span_deg=70.0,
    max_lash_lid_gap_mm=3.0,
    max_cornea_metallic=0.05,
):
    """Inspect explicit Blender eye, eyelash, highlight, shadow, and cornea meshes in world space."""
    def extract(objs):
        result = {}
        for obj in _meshes(objs):
            mw = obj.matrix_world
            verts = [tuple(float(c) for c in (mw @ v.co)) for v in obj.data.vertices]
            faces = [tuple(int(i) for i in p.vertices) for p in obj.data.polygons]
            result[obj.name] = {"vertices": verts, "faces": faces}
        return result

    eye_meshes = extract(eye_objects)
    socket_meshes = None
    if socket_objects is not None:
        sockets = extract(socket_objects)
        for sock in _meshes(socket_objects):
            colors = {i: _socket_flat_rgb(slot.material) for i, slot in enumerate(sock.material_slots)}
            sockets[sock.name]["face_rgb"] = [colors.get(p.material_index) for p in sock.data.polygons]
        if (len(sockets) != len(eye_meshes) or len(sockets) != len(socket_objects)
                or len(eye_meshes) != len(eye_objects)):
            raise ValueError("Provide one unique socket per eye, in eye order")
        socket_meshes = {eye.name: sockets[sock.name] for eye, sock in zip(eye_objects, socket_objects)}
    eyelash_meshes = extract(eyelash_objects) if eyelash_objects else ([] if eyelash_objects is not None else None)
    if isinstance(eyelash_meshes, list):
        eyelash_meshes = {}
    highlight_meshes = extract(highlight_objects) if highlight_objects else None
    shadow_meshes = extract(shadow_objects) if shadow_objects else None
    cornea_meshes = extract(cornea_objects) if cornea_objects else None
    face_mesh = None
    if face_object is not None:
        fobj = _meshes([face_object])[0]
        mw = fobj.matrix_world
        face_mesh = {
            "name": fobj.name,
            "vertices": [tuple(float(c) for c in (mw @ v.co)) for v in fobj.data.vertices],
            "faces": [tuple(int(i) for i in p.vertices) for p in fobj.data.polygons],
        }
    eye_materials = []
    for obj in (eye_objects or []):
        if not obj.material_slots:
            eye_materials.append({"object": obj.name, "material": "<none>", "has_image_texture": False})
        for slot in obj.material_slots:
            if slot.material is not None:
                eye_materials.append(_inspect_blender_eye_material(obj, slot.material))
            else:
                eye_materials.append({"object": obj.name, "material": "<empty>", "has_image_texture": False})
    highlight_materials = []
    for obj in (highlight_objects or []):
        for slot in obj.material_slots:
            if slot.material is not None:
                highlight_materials.append(_inspect_blender_highlight_material(obj, slot.material))
    shadow_materials = []
    for obj in (shadow_objects or []):
        for slot in obj.material_slots:
            if slot.material is not None:
                out_type, uses_principled = _material_output_shader_type(slot.material)
                shadow_materials.append({
                    "object": obj.name,
                    "material": slot.material.name,
                    "output_shader_type": out_type,
                    "uses_principled_bsdf": bool(uses_principled),
                })
    cornea_materials = []
    for obj in (cornea_objects or []):
        for slot in obj.material_slots:
            if slot.material is not None:
                cornea_materials.append(_inspect_blender_cornea_material(obj, slot.material))
    return audit_eye_meshes_data(
        eye_meshes,
        eyelash_meshes=eyelash_meshes,
        highlight_meshes=highlight_meshes,
        shadow_meshes=shadow_meshes,
        cornea_meshes=cornea_meshes,
        face_mesh=face_mesh,
        socket_meshes=socket_meshes,
        eye_materials=eye_materials,
        highlight_materials=highlight_materials,
        shadow_materials=shadow_materials,
        cornea_materials=cornea_materials,
        max_recess_mm=max_recess_mm,
        max_concavity_mm=max_concavity_mm,
        max_inward_normal_ratio=max_inward_normal_ratio,
        max_eyelash_inverted_ratio=max_eyelash_inverted_ratio,
        max_eye_front_occlusion=max_eye_front_occlusion,
        min_sclera_span_deg=min_sclera_span_deg,
        max_lash_lid_gap_mm=max_lash_lid_gap_mm,
        max_cornea_metallic=max_cornea_metallic,
    )


def snapshot_meshes(objects, armature=None, *, source_path=None):
    """Hash explicitly scoped base data. Importing this module never opens files."""
    objects = _meshes(objects)
    names = _deform_names(armature)
    if source_path is None:
        source_path = _bpy().data.filepath
    if not source_path or not Path(source_path).is_file():
        raise ValueError("Snapshot needs an existing source blend for its input SHA")
    results = {}
    for obj in objects:
        mesh = obj.data
        fields = {
            "coordinates": _component(_coordinates(mesh.vertices), len(mesh.vertices)),
            "topology": _component({"vertices": len(mesh.vertices),
                                    "edges": [tuple(edge.vertices) for edge in mesh.edges],
                                    "faces": [tuple(polygon.vertices) for polygon in mesh.polygons]}, len(mesh.polygons)),
            "uv": {layer.name: _component([tuple(float(value) for value in item.uv) for item in layer.data], len(layer.data))
                   for layer in mesh.uv_layers},
            "weights": {"status": "not_verified", "reason": "No explicit rig was supplied"},
            "shape_keys": {},
            "material_slots": _component({"slots": [(slot.material.name if slot.material else None, slot.link) for slot in obj.material_slots],
                                          "polygon_material_indices": [polygon.material_index for polygon in mesh.polygons]}, len(obj.material_slots)),
        }
        if names is not None:
            fields["weights"] = {"status": "captured", "deform_bones": sorted(names),
                                 **_component(_weight_rows(obj, names), len(mesh.vertices))}
        if mesh.shape_keys:
            if not mesh.shape_keys.use_relative:
                raise ValueError("Absolute shape key playback is not supported by this snapshot: " + obj.name)
            keys = list(mesh.shape_keys.key_blocks)
            for key in keys:
                points = _coordinates(key.data)
                reference = key.relative_key
                valid_reference = reference is not None and any(reference == item for item in keys)
                base = _coordinates(reference.data) if valid_reference else []
                if len(points) != len(mesh.vertices) or len(base) != len(points):
                    raise ValueError("Shape key count/reference mismatch: " + obj.name + "/" + key.name)
                deltas = [tuple(value - start for value, start in zip(point, initial)) for point, initial in zip(points, base)]
                fields["shape_keys"][key.name] = {"relative_key": reference.name, "is_basis": key == keys[0],
                                                   **_component({"coordinates": points, "relative_deltas": deltas}, len(points))}
        results[obj.name] = fields
    return {"schema": SNAPSHOT_SCHEMA, "source": {"name": Path(source_path).name, "sha256": _file_hash(source_path)},
            "rig": armature.name if armature else None, "meshes": results,
            "comparison": "Exact captured content, local coordinates and indexed connectivity; no rounding or name normalization.",
            "notes": ["Source SHA identifies the input file, not proof that current in-memory data was saved to it.",
                      "Material slots capture names/order/link mode and polygon assignments, not nodes or image content.",
                      "Shape hashes include key coordinates and deltas against their declared relative key, including Basis coordinates.",
                      "Shape values, mute flags and playback settings are not captured; absolute keys are refused.",
                      "Mesh names, vertex order, face order and group names remain significant."],
            "unverified": list(UNVERIFIED)}


def _validate_snapshot(snapshot):
    if not isinstance(snapshot, dict) or snapshot.get("schema") != SNAPSHOT_SCHEMA:
        raise ValueError("Expected " + SNAPSHOT_SCHEMA)
    if not isinstance(snapshot.get("meshes"), dict) or not snapshot["meshes"]:
        raise ValueError("Snapshot needs explicitly scoped meshes")
    source = snapshot.get("source", {})
    def is_sha(value):
        return isinstance(value, str) and len(value) == 64 and all(character in "0123456789abcdefABCDEF" for character in value)

    def component(value, extra=()):
        return (isinstance(value, dict) and set(value) == {"count", "sha256"} | set(extra)
                and isinstance(value.get("count"), int) and not isinstance(value["count"], bool)
                and value["count"] >= 0 and is_sha(value.get("sha256")))

    if not isinstance(source, dict) or not isinstance(source.get("name"), str) or not is_sha(source.get("sha256")):
        raise ValueError("Snapshot source SHA is missing")
    required = {"coordinates", "topology", "uv", "weights", "shape_keys", "material_slots"}
    for name, fields in snapshot["meshes"].items():
        if not isinstance(name, str) or not isinstance(fields, dict) or set(fields) != required:
            raise ValueError("Unexpected or missing snapshot fields")
        for field in ("coordinates", "topology", "material_slots"):
            value = fields[field]
            if not component(value):
                raise ValueError("Invalid snapshot component: " + field)
        if not isinstance(fields["uv"], dict) or not isinstance(fields["shape_keys"], dict) or not isinstance(fields["weights"], dict):
            raise ValueError("Invalid snapshot collection")
        if any(not isinstance(key, str) or not component(value) for key, value in fields["uv"].items()):
            raise ValueError("Invalid UV snapshot component")
        for key, value in fields["shape_keys"].items():
            if (not isinstance(key, str) or not component(value, ("relative_key", "is_basis"))
                    or not isinstance(value["relative_key"], str) or not isinstance(value["is_basis"], bool)
                    or value["count"] != fields["coordinates"]["count"]):
                raise ValueError("Invalid shape key snapshot component")
        weights = fields["weights"]
        if weights.get("status") == "captured":
            bones = weights.get("deform_bones")
            if (not component(weights, ("status", "deform_bones")) or not isinstance(bones, list)
                    or not all(isinstance(bone, str) for bone in bones) or bones != sorted(set(bones))
                    or weights["count"] != fields["coordinates"]["count"]):
                raise ValueError("Invalid deform weight snapshot component")
        elif weights.get("status") == "not_verified":
            if set(weights) != {"status", "reason"} or not isinstance(weights["reason"], str):
                raise ValueError("Invalid unverified weight snapshot component")
        else:
            raise ValueError("Unknown deform weight snapshot status")


def compare_snapshots(left, right):
    """Pure Python exact field comparison. Source-file hashes are provenance only."""
    _validate_snapshot(left)
    _validate_snapshot(right)
    before, after = left["meshes"], right["meshes"]
    differences = []
    for name in sorted(set(before) | set(after)):
        if name not in before or name not in after:
            differences.append({"mesh": name, "field": "target", "change": "added" if name in after else "removed"})
            continue
        for field in sorted(before[name]):
            if before[name][field] != after[name][field]:
                differences.append({"mesh": name, "field": field, "before": before[name][field], "after": after[name][field]})
    if left.get("rig") != right.get("rig"):
        differences.append({"mesh": None, "field": "explicit_rig", "before": left.get("rig"), "after": right.get("rig")})
    unverified = list(UNVERIFIED)
    if any(fields["weights"].get("status") != "captured" for snapshot in (left, right) for fields in snapshot["meshes"].values()):
        unverified.append("deform weights on meshes without an explicit rig")
    return {"schema": REPORT_SCHEMA, "command": "compare", "status": "different" if differences else "equal_captured_fields",
            "equal": not differences, "differences": differences,
            "sources": [left["source"], right["source"]], "unverified": unverified,
            "notes": ["Equal means only captured fields; not all Blender data or visual equivalence.",
                      "Different input file SHA alone is not a mesh content difference."]}


def normalize_weights_copy(objects, armature, *, weight_tolerance=1e-4):
    """Return (candidate_objects, report); unresolved preflight creates no copies.

    Preserve all non-deform groups and locked entries. Scale only already positive
    unlocked deform entries into the remaining budget. Never invent a bone,
    transfer weights, reduce influences or save a file.
    """
    objects = _meshes(objects)
    if armature is None:
        raise ValueError("Normalization requires an explicit rig")
    names = _deform_names(armature)
    _finite_positive(weight_tolerance, "weight_tolerance")
    bpy = _bpy()
    plans = []
    unresolved = []
    for obj in objects:
        if not obj.is_editable or obj.library or obj.data.library:
            raise ValueError("Normalization requires a local editable mesh: " + obj.name)
        rigs = {modifier.object for modifier in obj.modifiers if modifier.type == "ARMATURE" and modifier.object}
        if rigs != {armature}:
            raise ValueError("Target must use exactly the explicit armature: " + obj.name)
        groups = {group.index: group for group in obj.vertex_groups if group.name in names}
        object_plan = []
        for vertex in obj.data.vertices:
            entries = [(entry.group, float(entry.weight)) for entry in vertex.groups if entry.group in groups]
            reason = None
            if any(not math.isfinite(value) or value < 0 or value > 1 for _, value in entries):
                reason = "invalid_deform_weight"
            elif sum(value for _, value in entries) <= 0:
                reason = "unweighted"
            locked = [(index, value) for index, value in entries if groups[index].lock_weight]
            unlocked = [(index, value) for index, value in entries if not groups[index].lock_weight and value > 0]
            locked_sum = sum(value for _, value in locked)
            total = sum(value for _, value in unlocked)
            if reason is None and locked_sum > 1.0 + 1e-7:
                reason = "locked_sum_exceeds_one"
            budget = max(0.0, 1.0 - locked_sum) if math.isfinite(locked_sum) else 0.0
            if reason is None and total == 0 and budget > 1e-7:
                reason = "locked_weights_leave_unfillable_budget"
            if reason:
                unresolved.append({"object": obj.name, "vertex": vertex.index, "reason": reason})
            object_plan.append([(index, budget * value / total) for index, value in unlocked] if total > 0 else [])
        plans.append((obj, object_plan))
    report = {"schema": REPORT_SCHEMA, "command": "normalize-copy", "status": "unresolved" if unresolved else "candidate",
              "unresolved": unresolved, "copies": [], "sum_tolerance": weight_tolerance,
              "notes": ["Only unlocked deform weights are normalized; masks and locked entries are retained.",
                        "No influence reduction, nearest-surface transfer or fallback assignment.",
                        "Source objects and candidates both remain at their original positions/visibility; isolate the named candidate for comparison.",
                        "Normalization is structural; motion and appearance need separate review."],
              "unverified": list(UNVERIFIED)}
    if unresolved:
        return [], report
    copies = []
    try:
        for source, plan in plans:
            result = source.copy()
            result.data = source.data.copy()
            result.name = source.name + "_NormalizedCandidate"
            (source.users_collection[0] if source.users_collection else bpy.context.collection).objects.link(result)
            copies.append(result)
            for vertex, entries in zip(result.data.vertices, plan):
                for index, value in entries:
                    result.vertex_groups[index].add([vertex.index], value, "REPLACE")
            inspected = _audit_weights(result, names, weight_tolerance, 2**31 - 1)
            if any(inspected["counts"][key] for key in ("unweighted", "invalid_values", "not_normalized")):
                raise RuntimeError("Normalized candidate failed weight verification")
            report["copies"].append({"source": source.name, "candidate": result.name, "weights": inspected})
    except Exception:
        for result in copies:
            data = result.data
            bpy.data.objects.remove(result, do_unlink=True)
            if data.users == 0:
                bpy.data.meshes.remove(data)
        raise
    return copies, report


PROTECTED_NAME_TOKENS = (
    "face", "head", "eye", "iris", "cornea", "highlight",
    "eyelash", "lash", "brow", "teeth", "tongue", "mouth",
    "hand", "finger", "nail",
    "\u9854", "\u982d", "\u76ee", "\u77b3", "\u307e\u3064", "\u776b",
    "\u7709", "\u53e3", "\u6b6f", "\u820c", "\u624b", "\u6307", "\u722a",
)
PLATFORM_BUDGETS = {
    "vrchat-pc": {"label": "VRChat PC (Good)", "max_tris": 70000, "max_materials": 8},
    "vrchat-quest": {"label": "VRChat Quest", "max_tris": 20000, "max_materials": 4},
    "vrm-standard": {"label": "VRM Standard", "max_tris": 70000, "max_materials": 8},
}


def plan_polygon_optimization(
    mesh_infos,
    *,
    target_tris=None,
    max_materials=None,
    platform="custom",
    min_ratio=0.35,
    protect_objects=(),
    protect_strand_uv=True,
):
    """Pure Python/numpy planner for protected polygon and unused-material optimization.

    Protected meshes (shape keys, face/eye/lash/brow/mouth/hand/finger/nail names,
    Kanzashi LW_StrandUV, or explicit --protect-objects) are NEVER reduced.
    """
    if not isinstance(mesh_infos, dict) or not mesh_infos:
        raise ValueError("mesh_infos must be a non-empty dict of {name: info}")
    platform_key = str(platform or "custom").lower()
    if platform_key != "custom" and platform_key not in PLATFORM_BUDGETS:
        raise ValueError("Unknown platform: " + platform_key)
    preset = PLATFORM_BUDGETS.get(platform_key)
    if target_tris is None and preset is not None:
        target_tris = preset["max_tris"]
    if max_materials is None and preset is not None:
        max_materials = preset["max_materials"]
    if not isinstance(target_tris, int) or isinstance(target_tris, bool) or target_tris < 1:
        raise ValueError("target_tris must be a positive integer (or select a platform preset)")
    if max_materials is not None and (
        not isinstance(max_materials, int) or isinstance(max_materials, bool) or max_materials < 1
    ):
        raise ValueError("max_materials must be a positive integer")
    _finite_positive(min_ratio, "min_ratio", allow_zero=False)
    if min_ratio > 1.0:
        raise ValueError("min_ratio must be <= 1.0")
    platform_label = preset["label"] if preset is not None else "Custom"

    explicit_protect = set(protect_objects or ())
    mesh_plans = {}
    total_tris = 0
    protected_tris = 0
    reducible_tris = 0
    all_used_materials = set()
    unused_material_cleanup = []

    for name in sorted(mesh_infos):
        info = mesh_infos[name]
        tris = int(info.get("triangles", 0))
        if tris < 0:
            raise ValueError("triangles must be nonnegative for " + name)
        has_keys = bool(info.get("has_shape_keys", False))
        uv_layers = list(info.get("uv_layers", ()))
        mat_slots = list(info.get("material_slots", ()))
        unused_slots = list(info.get("unused_material_slots", ()))

        reasons = []
        if has_keys:
            reasons.append("has_shape_keys")
        if name in explicit_protect:
            reasons.append("explicit_protect")
        low = name.lower()
        for tok in PROTECTED_NAME_TOKENS:
            if tok in low:
                reasons.append("protected_part_name:" + tok)
                break
        if protect_strand_uv and "LW_StrandUV" in uv_layers:
            reasons.append("kanzashi_strand_uv")

        is_protected = bool(reasons)
        total_tris += tris
        if is_protected:
            protected_tris += tris
        else:
            reducible_tris += tris

        unused_set = set(unused_slots)
        for mname in mat_slots:
            if mname and mname not in unused_set:
                all_used_materials.add(mname)
        if unused_slots:
            unused_material_cleanup.append({
                "object": name,
                "protected": is_protected,
                "unused_slots": unused_slots,
                "will_remove": not is_protected,
            })

        mesh_plans[name] = {
            "before_triangles": tris,
            "protected": is_protected,
            "protection_reasons": reasons,
            "ratio": 1.0,
            "estimated_after_triangles": tris,
            "unused_material_slots": unused_slots,
        }

    min_achievable_tris = protected_tris + int(math.ceil(reducible_tris * float(min_ratio)))
    if total_tris <= target_tris:
        status = "already_within_budget"
        achievable = True
        uniform_ratio = 1.0
        shortfall_tris = 0
    elif protected_tris >= target_tris or min_achievable_tris > target_tris:
        status = "budget_unachievable_with_protection"
        achievable = False
        uniform_ratio = float(min_ratio)
        shortfall_tris = max(0, min_achievable_tris - target_tris)
    else:
        status = "plan_ready"
        achievable = True
        needed_reducible = target_tris - protected_tris
        uniform_ratio = max(float(min_ratio), min(1.0, float(needed_reducible) / float(reducible_tris)))
        shortfall_tris = 0
        for name, item in mesh_plans.items():
            if not item["protected"] and item["before_triangles"] > 0:
                item["ratio"] = round(uniform_ratio, 6)
                item["estimated_after_triangles"] = max(1, int(round(item["before_triangles"] * uniform_ratio)))

    estimated_total = sum(item["estimated_after_triangles"] for item in mesh_plans.values())
    mat_budget = {
        "max_materials": max_materials,
        "unique_used_materials": len(all_used_materials),
        "unused_slot_objects": unused_material_cleanup,
        "within_material_budget": (max_materials is None) or (len(all_used_materials) <= max_materials),
    }

    platform_warnings = []
    if not achievable:
        platform_warnings.append({
            "code": "platform_triangle_budget_unachievable",
            "platform": platform_key,
            "platform_label": platform_label,
            "limit_tris": target_tris,
            "min_achievable_tris": min_achievable_tris,
            "over_by_tris": shortfall_tris,
            "message": (
                f"[{platform_label}] Triangle budget unachievable while keeping protected parts intact "
                f"(min achievable {min_achievable_tris} > limit {target_tris}, over by {shortfall_tris} tris)."
            ),
        })
    if max_materials is not None and len(all_used_materials) > max_materials:
        over_mats = len(all_used_materials) - max_materials
        platform_warnings.append({
            "code": "platform_material_budget_exceeded",
            "platform": platform_key,
            "platform_label": platform_label,
            "limit_materials": max_materials,
            "unique_used_materials": len(all_used_materials),
            "over_by_materials": over_mats,
            "message": (
                f"[{platform_label}] Active materials ({len(all_used_materials)}) exceed platform limit "
                f"({max_materials}) by {over_mats}."
            ),
        })

    return {
        "schema": REPORT_SCHEMA,
        "command": "poly-optimize",
        "status": status,
        "achievable": achievable,
        "platform": {"id": platform_key, "label": platform_label},
        "platform_warnings": platform_warnings,
        "budget": {
            "target_tris": target_tris,
            "min_ratio": float(min_ratio),
            "before_total_tris": total_tris,
            "protected_tris": protected_tris,
            "reducible_tris": reducible_tris,
            "min_achievable_tris": min_achievable_tris,
            "shortfall_tris": shortfall_tris,
            "assigned_reducible_ratio": round(uniform_ratio, 6),
            "estimated_after_total_tris": estimated_total,
        },
        "material_budget": mat_budget,
        "meshes": mesh_plans,
        "unverified": [
            "silhouette, joint bending and shading appearance after decimation",
            "UV distortion, texture bleeding and seam continuity on decimated garments",
            "VRM/VRChat runtime performance rank, shader cost and target viewer display",
        ],
    }


def optimize_polygons_copy(
    objects,
    *,
    target_tris=None,
    max_materials=None,
    platform="custom",
    min_ratio=0.35,
    protect_objects=(),
    apply_changes=False,
):
    """Plan or apply non-destructive decimation on unprotected meshes only (never saves input)."""
    bpy = _bpy()
    objects = _meshes(objects)

    mesh_infos = {}
    for obj in objects:
        mesh = obj.data
        tris = sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
        has_keys = bool(mesh.shape_keys and len(mesh.shape_keys.key_blocks) > 0)
        uv_layers = [layer.name for layer in mesh.uv_layers]
        used_slot_indices = {int(p.material_index) for p in mesh.polygons}
        mat_slots = []
        unused_slots = []
        for idx, slot in enumerate(obj.material_slots):
            mname = slot.material.name if slot.material is not None else f"<empty:{idx}>"
            mat_slots.append(mname)
            if idx not in used_slot_indices:
                unused_slots.append(mname)
        mesh_infos[obj.name] = {
            "triangles": tris,
            "has_shape_keys": has_keys,
            "uv_layers": uv_layers,
            "material_slots": mat_slots,
            "unused_material_slots": unused_slots,
        }

    report = plan_polygon_optimization(
        mesh_infos,
        target_tris=target_tris,
        max_materials=max_materials,
        platform=platform,
        min_ratio=min_ratio,
        protect_objects=protect_objects,
    )
    report["mode"] = "apply" if apply_changes else "dry_run"

    if not apply_changes or not report["achievable"]:
        return report

    # Snapshot protected meshes before any modification.
    protected_before = {}
    for obj in objects:
        if report["meshes"][obj.name]["protected"]:
            protected_before[obj.name] = (
                len(obj.data.vertices),
                _component(_coordinates(obj.data.vertices), len(obj.data.vertices))["sha256"],
            )

    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        plan_item = report["meshes"][obj.name]
        if plan_item["protected"]:
            continue
        ratio = float(plan_item["ratio"])
        if ratio < 0.9999 and plan_item["before_triangles"] > 0:
            mod = obj.modifiers.new(name="LidaPolyOptimizeDecimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = ratio
            mod.delimit = {"UV", "SEAM"}
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(False)
        # Remove unused material slots (assigned face count == 0) from unprotected mesh only.
        used_idx = {int(p.material_index) for p in obj.data.polygons}
        removed_slots = []
        for idx in range(len(obj.material_slots) - 1, -1, -1):
            if idx not in used_idx:
                slot = obj.material_slots[idx]
                removed_slots.append(slot.material.name if slot.material is not None else f"<empty:{idx}>")
                obj.active_material_index = idx
                bpy.context.view_layer.objects.active = obj
                bpy.ops.object.material_slot_remove()
        plan_item["after_triangles"] = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
        plan_item["removed_unused_material_slots"] = list(reversed(removed_slots))

    # Verify protected meshes are 100% unchanged in vertex count and coordinates.
    for obj in objects:
        if obj.name in protected_before:
            after_sig = (
                len(obj.data.vertices),
                _component(_coordinates(obj.data.vertices), len(obj.data.vertices))["sha256"],
            )
            if after_sig != protected_before[obj.name]:
                raise RuntimeError("Protected mesh changed unexpectedly: " + obj.name)
            report["meshes"][obj.name]["after_triangles"] = report["meshes"][obj.name]["before_triangles"]

    report["protection_verified"] = True
    report["after_total_tris"] = sum(item.get("after_triangles", item["before_triangles"]) for item in report["meshes"].values())
    if report["status"] == "plan_ready":
        report["status"] = "optimized"
    return report


def _new_output(path):
    path = Path(path).expanduser()
    if path.exists() or path.is_symlink():
        raise ValueError("Refusing to overwrite an existing output: " + path.name)
    path = path.resolve()
    if not path.parent.is_dir():
        raise ValueError("Output parent directory must already exist")
    return path


def _write_report(path, report):
    with Path(path).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(_stable(report), output, indent=2, ensure_ascii=False, allow_nan=False)
        output.write("\n")


def _unique_json_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def _save_candidate(path):
    """Blender writes an owned temporary copy; final publication is exclusive."""
    bpy = _bpy()
    descriptor, temporary = tempfile.mkstemp(prefix=".lida-model-tools-", suffix=".blend", dir=path.parent)
    os.close(descriptor)
    temporary = Path(temporary)
    temporary.unlink()
    try:
        result = bpy.ops.wm.save_as_mainfile(filepath=str(temporary), check_existing=False, copy=True)
        if result != {"FINISHED"} or not temporary.is_file():
            raise RuntimeError("Blender did not save a candidate")
        with temporary.open("rb") as source, path.open("xb") as output:
            shutil.copyfileobj(source, output)
    finally:
        if temporary.exists():
            temporary.unlink()


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("audit", "snapshot", "normalize-copy"):
        sub = commands.add_parser(command)
        sub.add_argument("--input", required=True, type=Path)
        sub.add_argument("--objects", nargs="+", required=True)
        sub.add_argument("--rig", required=command == "normalize-copy")
        sub.add_argument("--report", required=True, type=Path)
        if command == "normalize-copy":
            sub.add_argument("--output-blend", required=True, type=Path)
        if command == "audit":
            sub.add_argument("--max-influences", type=int, default=4)
    sub = commands.add_parser("neck-audit")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--objects", nargs="+", required=True)
    sub.add_argument("--rig")
    sub.add_argument("--z-min", type=float)
    sub.add_argument("--z-max", type=float)
    sub.add_argument("--max-island-faces", type=int, default=80)
    sub.add_argument("--max-island-area", type=float, default=0.0005)
    sub.add_argument("--min-loop-perimeter", type=float, default=0.015)
    sub.add_argument("--partner-contact-tol", type=float, default=0.003)
    sub.add_argument("--jagged-min-reversals", type=int, default=3)
    sub.add_argument("--jagged-min-z-amp", type=float, default=0.0025)
    sub.add_argument("--report", required=True, type=Path)
    sub = commands.add_parser("eye-audit")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--eye-objects", nargs="+", required=True)
    sub.add_argument("--eyelash-objects", nargs="+")
    sub.add_argument("--highlight-objects", nargs="+")
    sub.add_argument("--shadow-objects", nargs="+")
    sub.add_argument("--cornea-objects", nargs="+")
    sub.add_argument("--face-object")
    sub.add_argument("--socket-objects", nargs="+",
                     help="Socket lining meshes in eye order. Requires --face-object and matched rims.")
    sub.add_argument("--max-recess-mm", type=float, default=3.5)
    sub.add_argument("--max-concavity-mm", type=float, default=1.5)
    sub.add_argument("--max-inward-normal-ratio", type=float, default=0.05)
    sub.add_argument("--max-eyelash-inverted-ratio", type=float, default=0.20)
    sub.add_argument("--max-eye-front-occlusion", type=float, default=0.10)
    sub.add_argument("--min-sclera-span-deg", type=float, default=70.0)
    sub.add_argument("--max-lash-lid-gap-mm", type=float, default=3.0)
    sub.add_argument("--max-cornea-metallic", type=float, default=0.05)
    sub.add_argument("--report", required=True, type=Path)
    sub = commands.add_parser("poly-optimize")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--objects", nargs="+", required=True)
    sub.add_argument("--platform", choices=("vrchat-pc", "vrchat-quest", "vrm-standard", "custom"), default="custom")
    sub.add_argument("--target-tris", type=int)
    sub.add_argument("--max-materials", type=int)
    sub.add_argument("--min-ratio", type=float, default=0.35)
    sub.add_argument("--protect-objects", nargs="+", default=[])
    sub.add_argument("--output-blend", type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub = commands.add_parser("rig-audit")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--rig", required=True)
    sub.add_argument("--objects", nargs="+", default=[])
    sub.add_argument("--human-bones", type=Path)
    sub.add_argument("--length-epsilon", type=float, default=1e-8)
    sub.add_argument("--weight-tolerance", type=float, default=1e-4)
    sub.add_argument("--max-influences", type=int, default=4)
    sub.add_argument("--symmetry-axis", choices=("X", "Y"), default="X")
    sub.add_argument("--max-center-roll-skew-deg", type=float, default=10.0)
    sub.add_argument("--max-pair-roll-asymmetry-deg", type=float, default=10.0)
    sub.add_argument("--floor-z", type=float, default=0.0)
    sub.add_argument("--max-sole-offset", type=float, default=0.0015)
    sub.add_argument("--max-sole-lr-diff", type=float, default=0.001)
    sub.add_argument("--max-toe-pitch-deg", type=float, default=15.0)
    sub.add_argument("--report", required=True, type=Path)
    sub = commands.add_parser("compare")
    sub.add_argument("--left", required=True, type=Path)
    sub.add_argument("--right", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    return parser


def _safe_console():
    """Names the console cannot encode are escaped instead of failing after the report is written."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None):
    _safe_console()
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = _parser().parse_args(argv)
    report_path = None
    try:
        report_path = _new_output(args.report)
        if args.command == "compare":
            for path in (args.left, args.right):
                if report_path == path.resolve():
                    raise ValueError("Report must differ from input snapshots")
            left = json.loads(args.left.read_text(encoding="utf-8"))
            right = json.loads(args.right.read_text(encoding="utf-8"))
            report = compare_snapshots(left, right)
            code = 0 if report["equal"] else 2
        else:
            source = args.input.expanduser().resolve()
            if not source.is_file() or source.suffix.lower() != ".blend":
                raise ValueError("Input must be an existing .blend file")
            if source == report_path:
                raise ValueError("Report must differ from input")
            human_bones = None
            mapping_source = None
            if args.command == "rig-audit" and args.human_bones is not None:
                mapping_path = args.human_bones.expanduser().resolve()
                human_bones = json.loads(mapping_path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_json_pairs)
                _validate_humanoid_map(human_bones)
                mapping_source = {"name": mapping_path.name, "sha256": _file_hash(mapping_path)}
            output = None
            if args.command == "normalize-copy" or (args.command == "poly-optimize" and args.output_blend is not None):
                output = _new_output(args.output_blend)
                if output in (source, report_path) or output.suffix.lower() != ".blend":
                    raise ValueError("Candidate must be a distinct new .blend path")
            before_sha = _file_hash(source)
            bpy = _bpy()
            if not bpy.app.background:
                raise ValueError("Run the CLI in a separate Blender background process; use API functions in an interactive session")
            bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
            objects = []
            for name in getattr(args, "objects", []) or []:
                obj = bpy.context.scene.objects.get(name)
                if obj is None:
                    raise ValueError("Target mesh not found: " + name)
                objects.append(obj)
            armature_name = getattr(args, "rig", None)
            armature = bpy.context.scene.objects.get(armature_name) if armature_name else None
            if armature_name and armature is None:
                raise ValueError("Explicit rig not found: " + armature_name)
            if args.command == "audit":
                report = audit_meshes(objects, armature, max_influences=args.max_influences)
                code = 0
            elif args.command == "eye-audit":
                def resolve_objs(names):
                    if names is None:
                        return None
                    found = []
                    for oname in names:
                        o = bpy.context.scene.objects.get(oname)
                        if o is None:
                            raise ValueError("Target mesh not found: " + oname)
                        found.append(o)
                    return found

                face_obj = None
                if args.face_object:
                    face_obj = bpy.context.scene.objects.get(args.face_object)
                    if face_obj is None:
                        raise ValueError("Face mesh not found: " + args.face_object)
                report = audit_eye_meshes(
                    resolve_objs(args.eye_objects),
                    eyelash_objects=resolve_objs(args.eyelash_objects),
                    highlight_objects=resolve_objs(args.highlight_objects),
                    shadow_objects=resolve_objs(args.shadow_objects),
                    cornea_objects=resolve_objs(args.cornea_objects),
                    face_object=face_obj,
                    socket_objects=resolve_objs(args.socket_objects),
                    max_recess_mm=args.max_recess_mm,
                    max_concavity_mm=args.max_concavity_mm,
                    max_inward_normal_ratio=args.max_inward_normal_ratio,
                    max_eyelash_inverted_ratio=args.max_eyelash_inverted_ratio,
                    max_eye_front_occlusion=args.max_eye_front_occlusion,
                    min_sclera_span_deg=args.min_sclera_span_deg,
                    max_lash_lid_gap_mm=args.max_lash_lid_gap_mm,
                    max_cornea_metallic=args.max_cornea_metallic,
                )
                code = 2 if report["mechanical"]["finding_count"] else 0
            elif args.command == "neck-audit":
                report = audit_neck_meshes(
                    objects, armature,
                    z_min=args.z_min, z_max=args.z_max,
                    max_island_faces=args.max_island_faces,
                    max_island_area=args.max_island_area,
                    min_loop_perimeter=args.min_loop_perimeter,
                    partner_contact_tol=args.partner_contact_tol,
                    jagged_min_reversals=args.jagged_min_reversals,
                    jagged_min_z_amp=args.jagged_min_z_amp,
                )
                code = 2 if report["mechanical"]["finding_count"] else 0
            elif args.command == "rig-audit":
                report = audit_rig(
                    armature, objects, human_bones, length_epsilon=args.length_epsilon,
                    weight_tolerance=args.weight_tolerance, max_influences=args.max_influences,
                    symmetry_axis=args.symmetry_axis,
                    max_center_roll_skew_deg=args.max_center_roll_skew_deg,
                    max_pair_roll_asymmetry_deg=args.max_pair_roll_asymmetry_deg,
                    floor_z=args.floor_z,
                    max_sole_offset=args.max_sole_offset,
                    max_sole_lr_diff=args.max_sole_lr_diff,
                    max_toe_pitch_deg=args.max_toe_pitch_deg,
                )
                code = 2 if report["mechanical"]["finding_count"] else 0
                if mapping_source is not None:
                    report["humanoid_mapping"]["source"] = mapping_source
            elif args.command == "poly-optimize":
                report = optimize_polygons_copy(
                    objects,
                    target_tris=args.target_tris,
                    max_materials=args.max_materials,
                    platform=args.platform,
                    min_ratio=args.min_ratio,
                    protect_objects=args.protect_objects,
                    apply_changes=output is not None,
                )
                if report["achievable"] and output is not None:
                    _save_candidate(output)
                    report["output"] = {"name": output.name, "sha256": _file_hash(output)}
                code = 2 if (not report["achievable"] or report["platform_warnings"]) else 0
            elif args.command == "snapshot":
                report = snapshot_meshes(objects, armature, source_path=source)
                code = 0
            else:
                _, report = normalize_weights_copy(objects, armature)
                code = 2 if report["unresolved"] else 0
                if code == 0:
                    _save_candidate(output)
                    report["output"] = {"name": output.name, "sha256": _file_hash(output)}
            after_sha = _file_hash(source)
            if before_sha != after_sha:
                raise RuntimeError("Input SHA changed during command")
            report["input"] = {"name": source.name, "sha256": before_sha, "unchanged_after_command": True}
        _write_report(report_path, report)
        print(json.dumps({"command": args.command, "status": report["status"] if "status" in report else "captured",
                          "report": report_path.name, "exit_code": code}, ensure_ascii=False))
        return code
    except Exception as error:
        report = {"schema": REPORT_SCHEMA, "command": args.command, "status": "error",
                  "error_type": type(error).__name__, "message": str(error)}
        if report_path is not None and not report_path.exists():
            try:
                _write_report(report_path, report)
            except OSError:
                pass
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
