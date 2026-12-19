# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Read-only Blender facial weight audit. See references/expression-adjustment.md."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def points(obj, data, mm):
    return np.array([tuple(obj.matrix_world @ v.co) for v in data]) * mm


def weights(obj, name):
    group = obj.vertex_groups.get(name)
    if group is None:
        return np.zeros(len(obj.data.vertices))
    idx = group.index
    return np.array([next((w.weight for w in v.groups if w.group == idx), 0.)
                     for v in obj.data.vertices])


def material_vertices(obj, token):
    slots = {i for i, m in enumerate(obj.data.materials) if m and token.lower() in m.name.lower()}
    return {i for p in obj.data.polygons if p.material_index in slots for i in p.vertices}


def blink_probe(obj, lashes, keys, xyz, lateral, mm, side, names):
    # Estimate a bone-only vertical stroke from the lash's blink targets.
    # This does not evaluate constraints, corrective shapes or a final animation.
    def dz(mesh):
        blocks = mesh.data.shape_keys.key_blocks
        return (points(mesh, blocks[keys].data, mm) - points(mesh, blocks[0].data, mm))[:, 2]
    target = dz(obj)
    shift = np.zeros(len(xyz))
    samples = {}
    for part, direction in (("U", -1), ("D", 1)):
        lash = lashes[part]
        lash_target = dz(lash)
        bone = names("J_Face_Eyelid_" + part + "_" + side)
        skin_w, lash_w = weights(obj, bone), weights(lash, bone)
        mask = (lash_w >= 0.5) & (direction * lash_target > 0.05)
        if not mask.any():
            raise ValueError("no moving lash samples: " + bone)
        stroke = np.median(lash_target[mask] / lash_w[mask])
        shift += stroke * skin_w
        candidates = np.flatnonzero((direction * target > 0.05) & (lateral > 0))
        if not len(candidates):
            raise ValueError("no moving skin samples: " + bone)
        # Use the strongest blink displacement per lateral bin as a rim proxy.
        offsets = lateral[candidates]
        edges = np.linspace(*np.percentile(offsets, [10, 90]), 10)
        rim = []
        for a, b in zip(edges, edges[1:]):
            ids = candidates[(offsets >= a) & (offsets < b)]
            if len(ids):
                rim.append(int(ids[np.argmax(direction * target[ids])]))
        if len(rim) < 3:
            raise ValueError("insufficient rim coverage: " + bone)
        samples[part] = {"rim": rim, "stroke_mm": round(float(stroke), 3),
                         "skin_median": round(float(np.median(skin_w[rim])), 3),
                         "lash_median": round(float(np.median(lash_w[mask])), 3)}
    ids = samples["U"]["rim"] + samples["D"]["rim"]
    obj.data.calc_loop_triangles()
    tri = np.array([tuple(t.vertices) for t in obj.data.loop_triangles])
    tri = tri[np.max(np.abs(shift[tri]), axis=1) > 0.01]
    if not len(tri):
        raise ValueError("no weighted lid triangles")
    def edges_at(f):
        pts = xyz[tri].copy()
        pts[:, :, 2] += shift[tri] * f
        return np.roll(pts, -1, axis=1) - pts
    base = edges_at(0)
    normals = np.cross(base[:, 0], base[:, 1])
    lengths = np.linalg.norm(base, axis=2)
    probes = []
    for f in (0.25, 0.5, 0.75, 1.0):
        e = edges_at(f)
        dot = np.sum(normals * np.cross(e[:, 0], e[:, 1]), axis=1)
        probes.append({"amount": f, "normal_reversals": int(np.sum(dot < -1e-10)),
                       "peak_stretch": round(float(np.max(np.linalg.norm(e, axis=2) /
                                                           np.maximum(lengths, 1e-6))), 3)})
    return {"bands": samples, "strokes": probes,
            "rim_target_error_mm": round(float(np.max(np.abs(shift[ids] - target[ids]))), 3)}


def elyse_r4_names():
    names = {"Head_Face": "Face.Head52", "Oral_Cavity": "Oral.Inner",
             "J_Bip_C_Head": "Head", "J_Adj_C_Jaw": "Jaw",
             "J_Face_Lip_U_C": "LipUpper", "J_Face_Lip_D_C": "LipLower"}
    for side, suffix in (("L", "Left"), ("R", "Right")):
        names["J_Adj_" + side + "_FaceEye"] = "Eye." + side
        names["blink_" + side] = "eyeBlink" + suffix
        for part, prefix in (("U", "Upper"), ("D", "Lower")):
            names["Head_Eyelashes_" + part + "_" + side] = "Lash." + prefix + "." + side
        for label, prefix in {"Eyelid_U": "LidUpper", "Eyelid_D": "LidLower",
                              "Brow_In": "BrowIn", "Brow_Mid": "BrowMid", "Brow_Out": "BrowOut",
                              "MouthCorner": "MouthCorner", "Cheek": "Cheek",
                              "Lip_U": "LipUpper", "Lip_D": "LipLower"}.items():
            names["J_Face_" + label + "_" + side] = prefix + "." + side
    return names


def key_delta(obj, key, mm):
    sk = obj.data.shape_keys
    if not sk or not sk.use_relative or key not in sk.key_blocks:
        raise ValueError("Expected a relative key: " + obj.name + "/" + key)
    block = sk.key_blocks[key]
    if block.relative_key != sk.key_blocks[0] or block.mute or block.vertex_group:
        raise ValueError("Expected an active unmasked Basis-relative key: " + key)
    return points(obj, block.data, mm) - points(obj, sk.key_blocks[0].data, mm)


def reference_shapes(face, mm, name):
    """A keyed example is not a bone-only weight audit. No pose changes."""
    import bpy
    issues = []
    def flag(code, part):
        issues.append(dict(code=code, part=part))

    jaw = key_delta(face, name("jawOpen"), mm)
    head = weights(face, name("J_Bip_C_Head"))
    arches = {}
    masks = []
    for group in ("UpperTeeth", "LowerTeeth"):
        mask = weights(face, name(group)) > .5
        if not mask.any():
            raise ValueError("Missing dental vertices: " + name(group))
        masks.append(mask)
        delta = jaw[mask]
        peak = float(np.max(np.linalg.norm(delta, axis=1)))
        low = float(np.min(head[mask]))
        if low < .9999:
            flag("head_weight_changed", group)
        if group == "UpperTeeth" and peak > .001:
            flag("upper_teeth_move", group)
        if group == "LowerTeeth" and float(np.median(delta[:, 2])) >= -.001:
            flag("lower_teeth_do_not_descend", group)
        arches[group] = dict(vertices=int(mask.sum()), min_head_weight=low,
                              max_delta_mm=peak, median_dz_mm=float(np.median(delta[:, 2])))
    if np.any(masks[0] & masks[1]):
        flag("shared_vertices", "teeth")
    cavity = material_vertices(face, name("Oral_Cavity"))
    if not cavity:
        flag("cavity_not_identified", face.name)
    elif float(np.min(head[list(cavity)])) < .9999:
        flag("head_weight_changed", "cavity")
    blink = {}
    for side in "LR":
        key = name("blink_" + side)
        dz = key_delta(face, key, mm)[:, 2]
        blink[side] = dict(face_min_z_mm=float(dz.min()), face_max_z_mm=float(dz.max()))
        if dz.min() >= -.001 or dz.max() <= .001:
            flag("missing_lid_stroke", key)
        for part, sign in (("U", -1), ("D", 1)):
            lash = bpy.data.objects[name("Head_Eyelashes_" + part + "_" + side)]
            stroke = float(np.median(key_delta(lash, key, mm)[:, 2]))
            blink[side][part + "_median_z_mm"] = stroke
            if sign * stroke <= .001:
                flag("check_lash_direction", lash.name)
    return dict(tool="lida_face_weights", mode="elyse-r4-shape-keys", face=face.name,
                jaw_open=arches, oral_vertices=len(cavity), blink=blink, findings=issues,
                status="findings" if issues else "ok", finding_count=len(issues),
                unverified=["facial bone weights", "evaluated motion and closure",
                            "contacts and visibility", "exported playback"])


def audit(args):
    import bpy
    mapping = elyse_r4_names() if getattr(args, "preset", None) == "elyse-r4" else {}
    if args.map:
        custom = json.loads(Path(args.map).read_text(encoding="utf-8"))
        if not isinstance(custom, dict) or not all(isinstance(v, str) and v.strip() for v in custom.values()):
            raise ValueError("Expected a dictionary of nonempty rig names")
        mapping.update(custom)
    def name(key):
        return mapping.get(key, key)
    face = bpy.data.objects[name("Head_Face")]
    mm = bpy.context.scene.unit_settings.scale_length * 1000
    if getattr(args, "preset", None) == "elyse-r4":
        return reference_shapes(face, mm, name)
    arm = face.find_armature()
    if arm is None:
        raise ValueError("The bone audit requires a skinned face")
    bones = arm.data.bones
    xyz = points(face, face.data.vertices, mm)
    def anchor(key):
        return np.array(arm.matrix_world @ bones[name(key)].head_local) * mm
    left, right = (anchor("J_Adj_" + s + "_FaceEye") for s in "LR")
    axis = left - right
    axis[2] = 0
    if np.linalg.norm(axis) < 1e-6:
        raise ValueError("eye axis is undefined")
    x = (xyz - (left + right) / 2) @ (axis / np.linalg.norm(axis))
    findings, groups, lids = [], {}, {}
    def flag(code, part):
        findings.append({"code": code, "part": part})
    # Exclude vertices shared with the lip surface from the cavity interior.
    cavity = material_vertices(face, name("Oral_Cavity"))
    if not cavity:
        flag("cavity_not_identified", face.name)
    surface = {i for p in face.data.polygons if not all(j in cavity for j in p.vertices) for i in p.vertices}
    interior = sorted(cavity - surface)
    if cavity and not interior:
        flag("cavity_interior_empty", face.name)
    allowed = {name("J_Bip_C_Head"), name("J_Adj_C_Jaw")}
    invalid = [i for i in interior if abs(sum(w.weight for w in face.data.vertices[i].groups
                                              if face.vertex_groups[w.group].name in allowed) - 1) > 1e-4
               or any(w.weight > 1e-5 and face.vertex_groups[w.group].name not in allowed
                      and face.vertex_groups[w.group].name in bones for w in face.data.vertices[i].groups)]
    if invalid:
        flag("cavity_outside_head_jaw", face.name)
    for part in ("U", "D"):
        key = "J_Face_Lip_" + part + "_C"
        groups[key] = measure(face, name(key), x, xyz, args.threshold)
        if not groups[key]["count"] or name(key) not in bones:
            flag("missing_or_unweighted", key)
    for side, sign in (("L", 1), ("R", -1)):
        try:
            lashes = {part: bpy.data.objects[mapping.get("Head_Eyelashes_" + part + "_" + side,
                                                        name("Head_Eyelashes_" + side))]
                      for part in ("U", "D")}
            probe = blink_probe(face, lashes, mapping.get("blink_" + side, name("blink")), xyz, sign*x, mm, side, name)
            lids[side] = probe
            if any(abs(b["skin_median"] - b["lash_median"]) > 0.1 for b in probe["bands"].values()):
                flag("lid_lash_weight_mismatch", side)
            if any(row["normal_reversals"] or row["peak_stretch"] > 2 for row in probe["strokes"]):
                flag("lid_deformation_review", side)
        except (KeyError, ValueError, AttributeError) as exc:
            flag("lid_probe_unavailable", str(exc))
        for region in ("Brow_In", "Brow_Mid", "Brow_Out", "MouthCorner", "Lip_U", "Lip_D", "Cheek"):
            key = "J_Face_" + region + "_" + side
            if region == "Cheek" and name(key) not in bones:
                continue
            groups[key] = measure(face, name(key), x, xyz, args.threshold)
            g = groups[key]
            if name(key) not in bones or not g["count"]:
                flag("missing_or_unweighted", key)
            elif region == "MouthCorner" and g["width_mm"] > args.corner_mm:
                flag("corner_too_broad", key)
            elif region == "Cheek" and g["count"] <= 6 and g["max_weight"] < 0.5:
                flag("sparse_cheek", key)
        span = abs(float((anchor("J_Face_Brow_Out_" + side) - anchor("J_Face_Brow_In_" + side)) @
                         (axis / np.linalg.norm(axis))))
        for segment in ("In", "Mid", "Out"):
            key = "J_Face_Brow_" + segment + "_" + side
            if groups[key]["width_mm"] > span:
                flag("brow_covers_multiple_segments", key)
    for segment in ("In", "Mid", "Out"):
        a, b = (groups["J_Face_Brow_" + segment + "_" + side] for side in "LR")
        if abs(a["count"] - b["count"]) > 0.15 * max(a["count"], b["count"]):
            flag("check_mirrored_brow_weights", segment)
    mouth = abs(float((anchor("J_Face_MouthCorner_L") - anchor("J_Face_MouthCorner_R")) @
                      (axis / np.linalg.norm(axis))))
    for key, group in groups.items():
        if "Lip_" in key and (group["width_mm"] > mouth or group["height_mm"] > mouth / 2):
            flag("lip_outside_band_review", key)
    controls = [b.name for b in bones if b.name.startswith(("CTRL_Eye_Target", "CTRL_Jaw_Master"))
                and not b.children and
                not any(np.any(weights(o, b.name)) for o in bpy.context.scene.objects
                        if o.type == "MESH" and o.find_armature() == arm and b.name in o.vertex_groups)]
    return {"tool": "lida_face_weights", "mode": "bone-weights", "unverified": ["posed closure", "dental contacts", "exported playback"], "threshold": args.threshold, "groups": groups,
            "corner_limit_mm": args.corner_mm, "face": face.name,
            "probe_method": "Vertical translation estimate from blink targets, not measured pose closure",
            "lid_bones": [b.name for b in bones if "Eyelid" in b.name or "EyeCorner" in b.name or b.name.startswith(("LidUpper.", "LidLower."))],
            "cavity_interior": len(interior), "invalid_cavity_vertices": len(invalid),
            "bone_only_vertical_probe": lids, "leaf_controls_review_for_ue": controls,
            "findings": findings, "finding_count": len(findings), "status": "findings" if findings else "ok"}


def measure(obj, key, x, xyz, threshold):
    w = weights(obj, key)
    mask = w > threshold
    return {"count": int(mask.sum()), "max_weight": round(float(w.max()), 4),
            "width_mm": round(float(np.ptp(x[mask])), 2) if mask.any() else 0,
            "height_mm": round(float(np.ptp(xyz[mask, 2])), 2) if mask.any() else 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--preset", choices=["elyse-r4"], help="Check keyed teeth and blink deltas on the bundled reference, skip the bone audit")
    parser.add_argument("--map", help="JSON mapping canonical to actual object, material, bone and key names")
    parser.add_argument("--threshold", type=float, default=0.02)
    parser.add_argument("--corner-mm", type=float, default=20)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not 0 <= args.threshold < 1 or not 0 < args.corner_mm < float("inf"):
        parser.error("invalid threshold or mouth corner width")
    if Path(args.report).exists():
        raise FileExistsError("Report already exists")
    report = audit(args)
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    with Path(args.report).open("x", encoding="utf-8") as out:
        out.write(payload + "\n")
    print("FACE_AUDIT", report["status"], report["finding_count"])
    if report["finding_count"]:
        raise SystemExit(2)
