# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Run only on a disposable background session of the bundled Elyse r4."""
import sys
from pathlib import Path
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_rig_motion import module

if not bpy.app.background or Path(bpy.data.filepath).name != "Elyse-Reference-r4.blend":
    raise RuntimeError("Requires a background copy of the bundled reference")
m = module()
mapping = {side + part: ("Forearm" if part == "LowerArm" else part) + "." + suffix
           for side, suffix in zip(m.SIDES, "LR") for part in m.PARTS}
rig = bpy.data.objects["Elyse_Rig"]
face = bpy.data.objects["Face.Head52"]
meshes = [face, bpy.data.objects["Body_Boots"]]
before = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
report = m.run(bpy, rig, meshes, mapping, 4)
assert not report["findings"], report["findings"][:2]
assert len(report["cases"]) == 9 and all(len(rows)==17 for rows in report["cases"].values())
assert all(b.matrix_basis == before[b.name] for b in rig.pose.bones)
# Deliberately misbind one hand vertex to the other side and immobilize the right foot.
samples = [v.index for v in face.data.vertices if face.vertex_groups["Hand.L"].index in
           [g.group for g in v.groups if g.weight > .99]]
bone = rig.pose.bones["Hand.L"]
mid = rig.matrix_world @ bone.head.lerp(bone.tail, .75)
index = min(samples, key=lambda i: (face.matrix_world @ face.data.vertices[i].co - mid).length)
face.vertex_groups["Hand.L"].remove([index])
face.vertex_groups["Hand.R"].add([index], 1., "REPLACE")
# Swap an inner limb sample on the left thigh as well.
thigh = rig.pose.bones["UpperLeg.L"]
world = rig.matrix_world
points = np.array([face.matrix_world @ v.co for v in face.data.vertices])
ids = m.distal_indices(points, np.array(world @ thigh.head), np.array(world @ thigh.tail), middle=True)
ids = m.unambiguous(points, ids, world, thigh, rig.pose.bones["UpperLeg.R"])
leg = int(ids[0])
for item in list(g.group for g in face.data.vertices[leg].groups):
    face.vertex_groups[item].remove([leg])
face.vertex_groups["UpperLeg.R"].add([leg], 1., "REPLACE")
lock = rig.pose.bones["Foot.R"].constraints.new("LIMIT_ROTATION")
lock.owner_space = "LOCAL"
lock.use_limit_x = lock.use_limit_y = lock.use_limit_z = True
bad = m.run(bpy, rig, meshes, mapping, 4)
assert any(f["code"] == "rotation_mismatch" and "rightFoot" in f["bones"] for f in bad["findings"])
assert any(f["code"] == "skin_slip" and f["vertex"] == [face.name,index] for f in bad["findings"])
assert any(f["code"] == "skin_slip" and f["vertex"] == [face.name,leg] for f in bad["findings"])
scene = bpy.context.scene
saved = scene.frame_current
bone.rotation_mode = "QUATERNION"
for frame, q in [(1, (1,0,0,0)), (2, (-1,0,0,0)), (3, (0,0,1,0))]:
    bone.rotation_quaternion = q
    bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
clip = m.scan_clip(scene, rig, mapping, 1, 3)
assert scene.frame_current == saved
assert [r["frame"] for r in clip["review_frames"] if r["bone"] == "leftHand"] == [3]
print("RIG_MOTION_BLENDER_OK", index, leg, len(bad["findings"]), clip["peaks"]["leftHand"])
