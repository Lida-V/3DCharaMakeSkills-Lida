# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Read-only Step 5 motion probes. Run in a separate Blender background process."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import numpy as np


SIDES = ("left", "right")
PARTS = ("UpperLeg", "LowerLeg", "Foot", "UpperArm", "LowerArm", "Hand")
KEYS = tuple(side + part for side in SIDES for part in PARTS)
SCHEMA = "lida.rig-motion.v1"


def paths():
    """World frame derived from the hips. Each row ends at its start."""
    result = {"spread": [
        ("leftUpperLeg", "front", 60, 35), ("rightUpperLeg", "front", -60, -35),
        ("leftUpperLeg", "across", 0, -45), ("rightUpperLeg", "across", 0, -45),
        ("leftLowerLeg", "across", 0, 80), ("rightLowerLeg", "across", 0, 80)]}
    for side, sign in zip(SIDES, (1, -1)):
        result[side + "_leg"] = [
            (side + "UpperLeg", "front", 65 * sign, 0),
            (side + "UpperLeg", "across", 0, -75),
            (side + "LowerLeg", "across", 0, 100)]
        result[side + "_ankle"] = [
            (side + "Foot", "across", 25, -30),
            (side + "Foot", "up", 18 * sign, -18 * sign)]
        result[side + "_arm"] = [
            (side + "UpperArm", "front", -65 * sign, 50 * sign),
            (side + "LowerArm", "up", -90 * sign, -45 * sign)]
        result[side + "_wrist"] = [
            (side + "LowerArm", "shaft", 70, -70),
            (side + "Hand", "up", 40 * sign, -40 * sign)]
    return result


def samples(steps):
    # Two excursions separated by a full return. Sample both directions.
    if not 4 <= steps <= 30:
        raise ValueError("Use 4 to 30 subdivisions per excursion")
    for i in range(4 * steps + 1):
        t = (i % (2 * steps)) / steps
        yield int(i >= 2 * steps), min(t, 2 - t)


def distal_indices(points, head, tail, *, middle=False):
    # Geometric anchors are independent of the weights under test.
    axis = tail - head
    length = np.linalg.norm(axis)
    if length < 1e-8:
        raise ValueError("Zero-length limb")
    offset = (points - head) / length
    projected = offset @ (axis / length)
    radial = np.linalg.norm(np.cross(offset, axis / length), axis=1)
    if middle:
        return np.flatnonzero((projected >= .32) & (projected <= .68) & (radial <= .3))
    return np.flatnonzero((projected >= .45) & (projected <= 1.2) & (radial <= .65))


def unambiguous(points, ids, world, bone, other):
    # Avoid counting the other leg when the two sampling cylinders overlap.
    def distance(b):
        head = np.array(world @ b.head)
        axis = np.array(world @ b.tail) - head
        offset = points[ids] - head
        t = np.clip(offset @ axis / (axis @ axis), 0, 1)
        return np.linalg.norm(offset - t[:, None] * axis, axis=1)
    return ids[distance(bone) < .9 * distance(other)]


def part_error(rest, actual, transform, ids):
    predicted = rest[ids] @ transform[:3, :3].T + transform[:3, 3]
    delta = np.linalg.norm(actual[ids] - predicted, axis=1)
    if not len(delta) or not np.isfinite(delta).all():
        raise ValueError("Missing or invalid limb probes")
    return float(np.median(delta)), float(delta.max()), int(ids[delta.argmax()])


def run(bpy, rig, objects, mapping, steps):
    from mathutils import Vector, Quaternion
    spec = importlib.util.spec_from_file_location("pose_helper", Path(__file__).with_name("lida_pose_stretch.py"))
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    names = {key: mapping[key] for key in KEYS}
    if len(set(names.values())) != len(KEYS) or any(n not in rig.pose.bones for n in names.values()):
        raise ValueError("Provide distinct left/right limb bones in the humanoid map")
    if not objects or len(set(objects)) != len(objects) or any(
            o.type != "MESH" or o.find_armature() != rig for o in objects):
        raise ValueError("Select distinct skinned meshes bound to the supplied rig")
    w = rig.matrix_world.copy()
    scale = w.to_scale()
    if min(scale) <= 0 or max(scale) / min(scale) > 1.001 or w.to_3x3().determinant() <= 0:
        raise ValueError("Use a non-reflected, uniform armature scale")
    bones = {key: rig.pose.bones[n] for key, n in names.items()}
    mm = bpy.context.scene.unit_settings.scale_length * 1000
    saved = rig.data.pose_position
    scene = helper.Scene(bpy, rig, objects)
    try:
        if any(p is None or not np.isfinite(p).all() for p in scene.rest.values()):
            raise ValueError("Use stable vertex order and finite positions")
        rest = np.concatenate(list(scene.rest.values()))
        lengths = {n: helper.edge_lengths(p, scene.edges[n]) * mm for n, p in scene.rest.items()}
        offsets = np.cumsum([0] + [len(scene.rest[o.name]) for o in objects])
        def vertex(i):
            j = int(np.searchsorted(offsets, i, side="right")) - 1
            return [objects[j].name, int(i - offsets[j])]
        initial = {k: w @ b.matrix for k, b in bones.items()}
        for side in SIDES:
            for chain in (("UpperArm", "LowerArm", "Hand"), ("UpperLeg", "LowerLeg", "Foot")):
                for parent, child in zip(chain, chain[1:]):
                    if bones[side + parent] not in bones[side + child].parent_recursive:
                        raise ValueError("Invalid limb hierarchy: " + side + child)
        up = Vector((0, 0, 1))
        across = w.to_3x3() @ (bones["leftUpperLeg"].head - bones["rightUpperLeg"].head)
        across.z = 0
        if across.length < 1e-6:
            raise ValueError("Cannot infer lateral axis from hip positions")
        across.normalize()
        axes = {"up": up, "across": across, "front": across.cross(up)}
        probes = {}
        for k, b in bones.items():
            probes[k] = distal_indices(rest, np.array(w @ b.head), np.array(w @ b.tail),
                                        middle=not k.endswith(("Foot", "Hand")))
            opposite = ("right" + k[4:] if k.startswith("left") else "left" + k[5:])
            probes[k] = unambiguous(rest, probes[k], w, b, bones[opposite])
            if len(probes[k]) < 3:
                raise ValueError("Insufficient skin samples for " + k + ". Check mesh coverage and bone mapping.")
        shafts = {k: (w.to_3x3() @ (b.tail - b.head)).normalized() for k, b in bones.items()}
        shafts_length = {k: (w.to_3x3() @ (b.tail - b.head)).length * mm for k, b in bones.items()}
        limits = {k: round(max(5., length * .20), 3) for k, length in shafts_length.items()}
        results, failures = {}, []
        for case, targets in paths().items():
            previous = {}
            rows = []
            for index, (phase, amount) in enumerate(samples(steps)):
                turns, expected = [], {k: Quaternion() for k in KEYS}
                for key, axis, a, b in targets:
                    v = expected[key] @ (shafts[key] if axis == "shaft" else axes[axis])
                    degrees = amount * (a if phase == 0 else b)
                    turns.append((names[key], v, degrees))
                    q = Quaternion(v, math.radians(degrees))
                    for child in KEYS:
                        if child == key or bones[key] in bones[child].parent_recursive:
                            expected[child] = q @ expected[child]
                scene.pose(turns)
                rotations = {}
                for k, bone in bones.items():
                    rel = (w @ bone.matrix) @ initial[k].inverted()
                    actual = rel.to_quaternion()
                    if not all(map(math.isfinite, actual)):
                        raise ValueError("Non-finite pose: " + k)
                    def angle(q):
                        return math.degrees(2 * math.acos(min(1., abs(actual.dot(q)))))
                    rotations[k] = [round(angle(expected[k]), 3), round(angle(previous.get(k, actual)), 3)]
                    previous[k] = actual
                evaluated, edges = [], {}
                for obj in objects:
                    p = scene.points(obj)
                    if p is None or not np.isfinite(p).all():
                        raise ValueError("Topology or coordinates changed unexpectedly: " + obj.name)
                    evaluated.append(p)
                    ids = scene.edges[obj.name]
                    ratio, out, long = helper.classify(lengths[obj.name], helper.edge_lengths(p, ids) * mm,
                                                      min_edge=.5, long=(10., .6, 1.5))
                    extreme = np.flatnonzero(out | long)
                    if len(extreme):
                        worst = extreme[np.argmax(np.abs(np.log(np.maximum(ratio[extreme], 1e-12))))]
                        edges[obj.name] = dict(count=len(extreme), vertices=ids[worst].tolist(),
                                               ratio=round(float(ratio[worst]), 4))
                current = np.concatenate(evaluated)
                drift = {}
                for k, ids in probes.items():
                    transform = np.array((w @ bones[k].matrix) @ initial[k].inverted())
                    med, peak, vid = part_error(rest, current, transform, ids)
                    drift[k] = dict(median_mm=round(med * mm, 4), peak_mm=round(peak * mm, 4),
                                    vertex=vertex(vid))
                reset = round(float(np.linalg.norm(current-rest, axis=1).max() * mm), 5) if amount == 0 else None
                bad = [k for k, (err, jump) in rotations.items() if err > 10 or jump > 60]
                if bad:
                    failures.append(dict(code="rotation_mismatch", case=case, sample=index, bones=bad))
                if reset is not None and reset > .1:
                    failures.append(dict(code="return_drift", case=case, sample=index))
                # Distal surfaces need not be rigid. Flag large coherent slip relative to bone length.
                for k, probe in drift.items():
                    limit = limits[k]
                    if probe["median_mm"] > limit or probe["peak_mm"] > 2 * limit:
                        failures.append(dict(code="skin_slip", case=case, sample=index, bone=k,
                                             vertex=probe["vertex"], limit_mm=round(limit, 3)))
                turns_deg = {k: round(math.degrees(2 * math.acos(min(1., abs(q.w)))), 3)
                             for k, q in previous.items()}
                rows.append(dict(phase=phase, amount=amount, turns_deg=turns_deg, rotations=rotations, tracking=drift,
                                 edges=edges, return_mm=reset))
            results[case] = rows
        review = {}
        for case, rows in results.items():
            count, frame = max((sum(e["count"] for e in row["edges"].values()), i)
                               for i, row in enumerate(rows))
            peak, index, part = max((probe["peak_mm"], i, k)
                                    for i, row in enumerate(rows) for k, probe in row["tracking"].items())
            review[case] = dict(max_edges=count, edge_sample=frame, peak_mm=peak,
                                peak_bone=part, peak_sample=index,
                                peak_vertex=rows[index]["tracking"][part]["vertex"])
        return dict(schema=SCHEMA, review_targets=review, command="rig-motion", rig=rig.name, steps=steps, cases=results,
                    objects=list(scene.rest), bones=names, limits_mm=limits, probe_count={k: len(v) for k,v in probes.items()},
                    disabled_modifiers=[m.name for m in scene.disabled], findings=failures,
                    status="findings" if failures else "inspected", finding_count=len(failures),
                    unverified=["contact and appearance", "animation playback", "exported rig"])
    finally:
        scene.restore()
        rig.data.pose_position = saved


def scan_clip(scene, rig, names, start, end):
    """Scan evaluated local rotations, including IK, without assigning an action."""
    if start >= end or end - start > 10000:
        raise ValueError("Choose 2 to 10001 consecutive frames")
    def local(matrix, parent):
        return (parent.inverted() @ matrix if parent is not None else matrix).to_quaternion()
    def angle(a, b):
        # q and -q describe the same orientation.
        dot = abs(a.dot(b))
        if not math.isfinite(dot):
            raise ValueError("Invalid rotation")
        return round(math.degrees(2 * math.acos(min(1., dot))), 3)
    original = scene.frame_current, scene.frame_subframe
    bones = {k: rig.pose.bones[names[k]] for k in KEYS}
    base = {k: local(b.bone.matrix_local, b.parent.bone.matrix_local if b.parent else None)
            for k, b in bones.items()}
    peak = {k: dict(jump_deg=0., frame=start) for k in bones}
    previous, alerts = {}, []
    try:
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            for k, b in bones.items():
                current = local(b.matrix, b.parent.matrix if b.parent else None)
                jump = angle(previous.get(k, current), current)
                turn = angle(base[k], current)
                if jump > peak[k]["jump_deg"]:
                    peak[k] = dict(jump_deg=jump, frame=frame)
                if jump > 60 or (k.endswith(("Foot", "Hand")) and turn > 110):
                    alerts.append(dict(bone=k, frame=frame, jump_deg=jump, from_rest_deg=turn))
                previous[k] = current
    finally:
        scene.frame_set(original[0], subframe=original[1])
    return dict(start=start, end=end, peaks=peak, review_frames=alerts,
                fps=scene.render.fps / scene.render.fps_base)


def main():
    import bpy
    parser = argparse.ArgumentParser()
    for option in ("input", "human-bones", "report"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--objects", nargs="+", required=True)
    parser.add_argument("--review-template", type=Path, help="New JSON for playback notes")
    parser.add_argument("--rig", required=True)
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--frames", nargs=2, type=int, metavar=("START", "END"),
                        help="Additionally inspect the saved timeline for joint flips")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.app.background or args.report.exists() or args.input.suffix.lower() != ".blend":
        raise ValueError("Use Blender background mode, a saved Blend and a new report path")
    if args.review_template and (args.review_template.exists() or
                                 args.review_template.resolve() == args.report.resolve()):
        raise ValueError("Choose a separate new review file")
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    before = digest(args.input)
    raw = args.human_bones.read_bytes()
    mapping = json.loads(raw)
    bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()), load_ui=False, use_scripts=False)
    report = run(bpy, bpy.data.objects[args.rig], [bpy.data.objects[n] for n in args.objects],
                 mapping.get("human_bones", mapping), args.steps)
    if args.frames:
        report["clip"] = scan_clip(bpy.context.scene, bpy.data.objects[args.rig],
                                   report["bones"], *args.frames)
        print("REVIEW_FRAMES", len(report["clip"]["review_frames"]))
    if before != digest(args.input):
        raise RuntimeError("Input changed")
    report["input"] = dict(name=args.input.name, sha256=before, unchanged_after_command=True)
    report["map_sha256"] = hashlib.sha256(raw).hexdigest()
    data = json.dumps(report, ensure_ascii=False, allow_nan=False)
    with args.report.open("x", encoding="utf8") as out:
        out.write(data + "\n")
    if args.review_template:
        review = dict(command="rig-motion-review", status="pending", model_sha256=before,
                      motion_sha256=digest(args.report), case_notes={key: "" for key in paths()}, playback="")
        with args.review_template.open("x", encoding="utf8") as out:
            json.dump(review, out, indent=2)
    print("RIG_MOTION", report["status"], report["finding_count"])
    return 2 if report["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

