# Step 5 — Inspect wide poses and limb rotation through the return

[Auto-rig](tripo-autorig.md) · [Local knee retopology](knee-edge-placement.md) · [Weights](mesh-weight.md) · [Motion audit](../../scripts/lida_rig_motion.py)

Walking and squatting can hide cross-leg drag and twisting of the palms or toes. After auto-rigging or editing an existing rig, inspect the resting pose, isolate each side and then watch continuous playback. Test a copy.

## 1. Inspect the same saved model

Use an upright Z-up humanoid FK copy. If IK or animation overrides the test, switch the copy to FK and record active constraints. Include skinned body, hands, footwear and close-fitting clothes with stable vertex order. Review hair, skirts, rigid attachments and contacts in playback separately.

Run from the skill folder. Adapt the names and supply the [rig-audit humanoid mapping](model-tools.md) as `human.json`. Both sides need UpperLeg, LowerLeg, Foot, UpperArm, LowerArm and Hand. Give each report a fresh path.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/lida_model_tools.py -- rig-audit --input check.blend --rig Rig --human-bones human.json --objects Body Boots --report static.json
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/lida_rig_motion.py -- --input check.blend --rig Rig --human-bones human.json --objects Body Boots --report motion.json --review-template review.json
```

## 2. Inspect nine sequences at intermediate, peak and return poses

| Sequence | Motion | Front, oblique, side and rear checks |
| --- | --- | --- |
| `spread` | Open both legs 60° each and return. Open 35° each with 45° hip and 80° knee flexion. | Cross-thigh pull, groin, seat, hem and belt drift |
| `left_leg` / `right_leg` | Abduct one leg 65°, then lift it forward 75° with 100° knee flexion | Drag on the supporting leg, reversed hinge, deep creases and boot slip |
| `left_arm` / `right_arm` | Raise and lower each shoulder with elbow flexion and extension | Axilla, shoulder collapse, sleeve drag, elbow direction and opposite-hand motion |
| `left_wrist` / `right_wrist` | Roll each forearm ±70° with a 40° hand turn in each direction | Palm, thumb, back of hand, candy-wrapper twist, glove and cuff alignment |
| `left_ankle` / `right_ankle` | Flex 25° and 30° in opposite directions with 18° toe turns | Heel, sole, roll, toe direction and open boot seams |

Default sampling uses 17 poses per case, 153 total. Increase to `--steps 8` for finer inspection. These angles are probes. Document limits incompatible with the intended range before making an acceptance decision.

## 3. Diagnose failures

- Open `edge_sample` and `peak_sample` in `review_targets`. Use the zero-based index in `cases` to locate the worst edge endpoints under `edges` and the largest residual vertex under `tracking`. Geometry near the middle of limb segments and around hands and feet supplies independent probes. Ambiguous points between sides are excluded.
- `rotations` stores orientation error and change since the preceding sample in degrees. Flag errors over 10°, jumps over 60° and reset drift over 0.1 mm. `tracking` compares skin with rigid motion of the corresponding bone. Flag median drift above the larger of 5 mm and 20% of bone length or any peak over twice that limit. Intended corrective deformation can also move these points.
- When bones miss their targets, inspect mapping, hierarchy, roll, constraints and doubled rotations. For skin-only drift check opposite-side influences, normalization and split seams. Compare flagged edges, including length ratios below 0.5 or above 1.6, in wire and final shading before changing topology. Check `disabled_modifiers` and omitted parts on the production model.
- Watch a walk, deep squat, change of direction, return from a wide stance and arm swing at normal and slow speed. Check sliding during planted intervals only. Inspect hands, knees and toes through IK/FK changes and on export. Sampled poses cannot establish interpolation, contacts or final appearance.

### Check the saved animation

When the copy contains motion, add `--frames 1 120` to the motion command and adjust the inclusive range to the clip. Start on a neutral FK frame for the pose probes. For a different IK or export copy, repeat the checks on that file. The scanner reads the active timeline at integer frames. Compare `clip.peaks` and `clip.review_frames` with playback. It flags parent-relative changes above 60° per frame or hands and feet over 110° from rest. Check both adjacent frames, the frame rate, constraint switches and intentional fast movement. Record the result in `playback`. These are review cues. Gradual twists, subframe motion and contact still need visual review.

## 4. Retest and record observations

Exit 2 means findings or an argument error. After a fix, repeat both audits on the new saved copy. Fill all nine `case_notes` in `review.json` with the region, sample number and observation. In `playback` give the clip name, time, view, contact and limb behavior. Keep unresolved reviews `pending`. Only mark `status` as `ok` after verification. Preserve the generated hashes.

In Studio submit `rig-audit`, `rig-motion` and `rig-motion-review` through `complete_request` in `audit_evidence`. Set each entry's `tool`, `exit_code` (0 for success) and `report_path`. For standalone use retain the same three files with the project.

