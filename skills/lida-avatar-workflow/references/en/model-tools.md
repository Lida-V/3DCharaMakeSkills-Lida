# Use the bundled model-production tools

[Japanese source](../model-tools.md) · Source baseline: 2026-10-20.

**The Skills package guides decisions and order; tools perform repeated checks and processing.** These helpers avoid rewriting identical inspection code and make before/after comparisons under the same conditions possible.

[lida_model_tools.py](../../scripts/lida_model_tools.py) is a distribution-focused reworking of general operations from the Lida Avatar Toolkit used in production. Run it only when needed from a separate Blender session, without registering the whole resident add-on. It does not replace existing add-on settings or production panels.

## Included functions

| Function | When to use | Output |
| --- | --- | --- |
| `rig-audit` | After auto-rig receipt; before/after bone correction; before motion authoring | Mechanical checks of an explicit rig's structure, humanoid mapping (auto-infers standard `J_Bip_*` / `mixamorig:*` names when `--human-bones` is omitted), center/signed-Z L/R bone-roll symmetry (catching 180° flips), knee hinge direction (`knee_hinge_inverted`), sideways toe roll (`toe_roll_sideways`) (`bone_axes`), sole grounding & toe pitch (`grounding`), and meshes; explicitly identifies image/continuous-motion checks still needed |
| `neck-audit` | Before/after head-neck joining (4-1) and when checking around occluding collars/chokers | JSON automatically flagging isolated floating scrap islands (`floating_islands`), exposed neck-band open cut loops (`neck_open_loops`), and jagged collar/neck rims (`jagged_rims`) with explicit `unverified` scope |
| `eye-audit` | After building four-layer eyeballs (Step 4-2, without `--eyelash-objects`) and after separating/rebuilding eyelashes (Step 8, with `--eyelash-objects`) | JSON automatically flagging eyeball inverted normals / excessive recess or concavity / front occlusion (`eye_issues`), eyelash independence / degenerate faces / normal collapse / root-side lid gap (`eyelash_issues`), and L4 highlight Alpha/blend/emission, L3 layer order, and L2 metallic (`material_and_layer_issues`) with explicit `unverified` scope |
| `poly-optimize` | Before final export (Step 10) when fitting triangle/material budgets such as VRChat PC (70,000) or Quest (20,000) | Dry-run plan JSON or new `.blend` applying UV/seam-preserving decimation and unused material-slot cleanup to unprotected parts only while fully protecting face, hands, shape keys, and `LW_StrandUV` (`unverified` included) |
| `audit` | After receiving rough 3D; before/after topology, UV, weight, or key adjustments | JSON of named meshes' structure and values |
| `snapshot` | Before correction, after saving/reopening, around part integration | Itemized hashes of base coordinates, connectivity, UVs, deformation weights, key coordinates/deltas, material slots/face assignments, and source-file SHA |
| `compare` | When before/after snapshots exist | Per-target, per-item equality/differences; also runs in ordinary Python |
| `normalize-copy` | Only weight sums need correction and targets/preservation are established | Candidate copies, separate blend file, and inspection JSON |
| `measure` / `fit` of [accessory fitting](accessory-fit.md) (separate file `lida_accessory_fit.py`) | After placing separately made accessories, to measure penetration and floating and follow the partner without changing the placement | Per-azimuth gap JSON; a separate blend with the fitted copy added |
| `check` / `advise` / `compare` of the [penetration check](penetration-check.md) (separate file `lida_penetration_check.py`) | After placing hair, ribbons, or cloth on the body, to list every crossing and choose a repair per place; to compare before and after a repair | JSON of spots and suggestions; marked close views in a new folder. The input is never saved |
| The [five checks](automated-checks.md): `lida_vrm_check.py`, `lida_rigid_group_check.py`, `lida_shape_key_sweep.py`, `lida_evidence_manifest.py`, `lida_reference_check.py` | After a VRM export (including highlight OPAQUE black-plate, high-metallic cornea, and per-emotion `overrideMouth` checks), after weighting hard ornaments, after making shape keys, when review media are made and before showing them, and before deleting or moving work files | JSON with warnings. Inputs are not changed. The VRM check, media verification, and clean-up impact run in ordinary Python |
| `measure` / `place` / `check` / `compare` / `bones` / `run` of the [hand rig](hand-rig.md) (separate file `lida_hand_rig.py`) | After fixing the hand shape, to re-place joints, rolls, and weights to match it, check them in grips, and compare before and after by numbers. `bones` writes the humanoid map from the rig; `run` does everything at once (no image by default) | JSON with how each joint was found and its offset from the current bone, and crossings, folds, and stretch per pose. `place` writes a new blend; the input is not saved |
| `check` / `helpers` of the [elbow and knee helper bones](mesh-weight.md#take-deep-elbow-and-knee-bends-with-a-helper-bone-that-turns-halfway) (separate file `lida_joint_check.py`) | To count the collapse and stretched edges when elbows, knees, and other joints bend; to write a copy with half-turn helper bones at joints that still collapse | JSON with distance ratios per joint and angle, stretched edges with their places and weights, side and inner views in a new folder. `helpers` writes a new blend; the input is not saved |
| `inspect` / `apply` / `rigid-follow` / `bands` of [bringing in an auto-rig return](tripo-autorig.md#bring-the-return-in-lida_rig_returnpy) (separate file `lida_rig_return.py`) | When an auto-rig return arrives: fit it back onto the sent FBX, check vertex order and weight outside each branch, and copy only bones and weights onto your model; count head-only deviation and weights per height | JSON with the fit, per-part mapping, and warnings. `apply` writes a new blend; the input is not saved |
| `check` of [secondary motion](secondary-motion.md) (separate file `lida_spring_check.py`) | When setting or changing VRM spring values: drift at rest, lag behind the parent, and the state after stopping, per chain (needs the VRM Add-on) | JSON with values per chain, the direction the leg was raised, and images at a few frames. Value trials stay in memory; the input is not saved |
| `build` / `vrm` of [secondary motion](secondary-motion.md#build-the-chains-and-weights-then-the-vrm-springs-lida_spring_buildpy) (separate file `lida_spring_build.py`) | When making spring bones and weights (hair, hems, sleeves, tails, dangling ornaments) and when adding VRM spring values, colliders and end bones (needs the VRM Add-on) | JSON with bones, vertices and warnings per chain. Writes a new blend; the input is not saved |
| `check` / `smooth` of [whole-body pose stretching](mesh-weight.md#count-stretched-edges-in-whole-body-poses-and-smooth-weights-only-around-them-lida_pose_stretchpy) (separate file `lida_pose_stretch.py`) | After receiving a rig, adding spring chains or fixing weights: count stretched edges per object in whole-body poses, and smooth weights only around them | JSON with counts per pose and object, where they gather and the bones at both ends, and front/side/back images (new folder). `smooth` writes a new blend and counts every pose again; the input is not saved |
| `export` / `fit-refs` / `import` of [the retexture tool](tripo-retexture.md#with-the-tool-lida_retexture_kitpy) (separate file `lida_retexture_kit.py`) | When a service repaints parts whose shape was fixed: one-object, one-material files with guides per group, fitting reference images, and bringing the returned UVs and images back | JSON with counts, read-back and images per group, fitted scales and overlaps, and the return frame, point distance, whether UVs were kept and matched-face ratio. The input is not saved |
| `inspect` / `push-out` / `conform` of [the cloth-fitting tool](part-generation.md#with-the-tool-lida_cloth_fitpy) (separate file `lida_cloth_fit.py`) | Inspecting cloth-to-body clearance, protected-smoothing BVH outward push (synced across shape keys), and grid-raycast depth conforming for flat accessories | JSON with before/after clearance stats, displaced vertex counts, shape-key sync summary, `unverified`, and a new `.blend`. The input is not saved |
| Non-destructive facial, eyelash & texture touch-up builder `eyelash-ribbon` / `blink-key` / `mouth-vowels` / `inpaint-skin` / `bleed-alpha` / `smooth-eyelid-depth` (separate file [lida_facial_builder.py](../../scripts/lida_facial_builder.py)) | Step 8 symmetric 3D eyelash ribbon build, strictly masked blink/wink keys (with shared-field separate eyelash sync), topology-preserving 5-vowel keys moving both lips, outward-only eyelid depth smoothing, plus gradient-preserving multiscale skin inpainting and transparent-edge white-fringe removal | JSON with symmetry error, outward normals, zero outside-mask displacement, `WL+WR=1`, upper/lower lip motion, zero jaw-fixed motion, exact X/Z & zero inward sink, inpaint/bleed stats, `unverified`, and a new `.blend`/image. The input is not saved |
| Non-destructive 2D illustration hard-cel toon builder `apply` (separate file [lida_cel_toon.py](../../scripts/lida_cel_toon.py)) | Step 9 batch application of crisp 2-band warm-shifted cel shading, stepped ribbon hair/prop specular highlights, sharp rim light, AO crease darkening, and color-tinted inverted-hull ink outlines (including the jaw and excluding eyes, lashes, oral details and transparent materials) | JSON with applied materials, role classification, outline summary, `unverified`, and a new `.blend`. The input is not saved |

Weight checks include groups belonging to deforming bones, not ordinary masks. Normalization preserves locks/masks and adjusts the sum of unlocked deform weights. Unassigned, negative, nonfinite, or contradictory locked weights remain unresolved; the tool does not invent a fallback bone assignment.

The tool does not automatically score resemblance to the art, suitability of edge layout, or natural bending. Boundary edges, out-of-range UVs, and unchanged keys may be intentional; use [visual judgment](visual-handoff.md) rather than deleting/repairing from counts alone. Normalization does not correct bone placement, shape, face flow, or wrong target assignments.

## Requirements

- Blender and a saved blend to inspect. See verified versions below.
- Target mesh names; corresponding armature name when handling weights.
- New JSON output paths; a new blend path different from the input for a repair candidate.
- [Stage goal](quality-goals.md), items allowed to change, and preservation requirements.

No API keys, external services, additional Python packages, or network connection are used. The tool neither installs Blender nor obtains source models/reference motion. Reading the skill does not require installing a runtime.

## AI execution order

1. Check available Blender, input version, mesh names, rig, and output paths. Inspect current data/correspondence rather than guessing names.
2. Run `audit` first and read its JSON targets, inspection scope, and untested items. Do not save the source blend for diagnosis alone.
3. Take a pre-change `snapshot` and define fixed items. Repeat after correction and after reopening, then use `compare`.
4. Only when needed, run `normalize-copy` on explicit targets. Check the new candidate and preservation; do not automatically adopt it into the source.
5. Compare images/motion in matching views/poses and report mechanical, visual, saving, and destination acceptance separately.

If Blender is unavailable, do not claim the tools ran. Record the reason and what was checked manually. Do not change an accepted model or art merely to pass a check.

An exit code alone does not close a stage. Follow [mechanical/image/motion roles and assessment](mechanical-visual-review.md) to compare the same saved version with the art, inspect needed intermediate motion, and record outstanding destination work.

## First execution examples

Replace paths/names with actual files. Arguments after `--` belong to this tool. Disable automatic script execution from inputs and launch a separate session from ordinary production.

```sh
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- audit --input source.blend --objects Body --rig Rig --report audit-before.json
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- snapshot --input source.blend --objects Body --rig Rig --report before.json
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- snapshot --input candidate.blend --objects Body --rig Rig --report after.json
python lida_model_tools.py compare --left before.json --right after.json --report difference.json
```

Do not point JSON outputs at existing files. Check `--help` for actual usage. This is not a procedure for repeatedly registering the same script in a UI with an open model.

All bundled CLIs (this tool and the hand, accessory-fit, penetration, rigid-group, and shape-key CLIs) refuse existing outputs. Points that trip people up:

- **A failed run still leaves an error JSON at the report path.** For example, starting snapshot with plain Python writes a "needs Blender" error report there, and the next run in Blender is refused as an existing output. Before running again, delete the previous report (error reports included) or use a new name. Read `status` before using a report so that an old result or an error report is not mistaken for the new one.
- **Started from Blender, the exit code can look like 0.** Add `--python-exit-code 1` and also read the JSON printed on standard error.
- Point the image output (`--render-dir`) at a new folder too; it stops if the folder already exists.
- `lida_rigid_group_check.py` strips a trailing line end (CR/LF) from its arguments. Names read from a Windows program's output into a shell array kept the CR after `--group`, which stopped the tool with "--group is missing". When passing such names to other CLIs, convert the line ends to LF first.

Use `audit --max-influences N` to match the destination's influence-count conditions. Default 4 is a reporting/comparison baseline, not a universal quality requirement. Exit code 0 means processing completed; 1 means input/execution error; 2 means snapshot differences or unresolved normalization. Read JSON to decide whether differences were intended; do not automatically repeat repairs from the exit code alone.

Usage errors such as missing/unknown arguments also return 2 and stop before generating JSON. Distinguish them using newly generated JSON and its `status`; do not read an older JSON as this run's result.

### Inspect neck floating scraps, exposed cut loops, and jagged collar rims

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- neck-audit --input source.blend --objects Body Head --rig Rig --report neck-audit.json
```

Directly inspects raw meshes—even when occluded by chokers, collars, ribbons, or hair—to detect isolated floating scrap islands inside the neck band (`floating_islands`: small non-main connected components with `in_neck_band == true`, default `face_count <= 80` or `area <= 0.0005` m²; small parts outside the neck band such as buttons or earrings are separated into informational `non_neck_islands` to avoid false positives), exposed open cut loops in the neck-to-collarbone band (`neck_open_loops`: evaluated by perimeter and nearest distance to partner meshes), and Z-oscillating jagged collar/neck rims (`jagged_rims`). When `--z-min` / `--z-max` are omitted, the neck band is derived from `neck`/`head` bones on `--rig` or from overall target height ratios. Exit codes: `0` = no findings, `2` = findings detected or usage error, `1` = input/runtime error. The input `.blend` is read-only and existing output paths are refused. Because mechanical checks alone cannot judge visual appearance or whether a small island is an intentional accessory, review `unverified` and pair this with [two-mode 4-view close-ups (bare neck vs. clothed)](head-neck-join.md#7-check-before-handing-over).

### Inspect eyeball recess/normals, independent eyelashes, and highlight shading

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- eye-audit --input source.blend --eye-objects Eye.L Eye.R --eyelash-objects Eyelash --highlight-objects Highlight --shadow-objects LidShadow --cornea-objects Cornea --face-object Face --report eye-audit.json
```

For separate socket linings whose outer vertices coincide with the face opening, pass `--socket-objects Socket.L Socket.R` in eye order together with `--face-object Face`. Each socket must have exactly one matching closed rim. Depth uses the 20th percentile of positions sampled uniformly along its arc length. Rays compare local face and eye depth across the entire opening. The default occlusion limit remains 10%. Any blocked central sample (middle half of both width and height), isolated obstruction, or ray missing the eyeball is a finding. See `aperture` under each eye for counts. A mismatched rim is an error. Omitting this option retains the circular test.

Use in two stages: Step 4-2 (omit `--eyelash-objects` to focus on four-layer eyeballs, front occlusion, L4 highlights, and L2 metallic) and Step 8 (pass `--eyelash-objects` after bangs/head-bone separation and eyelash rebuild to audit eyelash normals and root-side lid fit). Audits: (1) eyeball inward-normal ratio (`> 5%`), front `-Y` concavity (`--max-concavity-mm`, default `1.5`), recess measured against the front-biased (p20) local eyelid opening rim (`--max-recess-mm`, default `3.5`, avoiding both nose-tip false positives and inner-socket-wall false negatives), narrow sclera horizontal angular coverage (`< --min-sclera-span-deg`, default `70.0` deg, flagged as `eye_narrow_sclera_coverage`), and front occlusion by leftover face-mesh eye-floor polygons (`eye_front_occluded_by_face`) (`eye_issues`); (2) when `--eyelash-objects` is supplied, eyelash object independence, degenerate faces (`area < 1e-10`), adjacent-face normal collapse, inverted eyelash normals (`> 20%` flagged as `eyelash_inverted_normals`), and eyelash root-side p40 gap to the eyelid rim (`lid_gap_root_p40_mm > --max-lash-lid-gap-mm`, default `3.0` mm, flagged as `eyelash_lid_gap` without false-positiving on curled tips; `lid_gap_p90_mm` is also recorded for reference) (`eyelash_issues`); and (3) missing or tiny (`< 32px`) dummy image textures on L1 eyeball materials (`eye_missing_image_texture`, catching procedural solid-color substitutes), glTF/GLB-incompatible shaders using `Mix Shader` instead of `Principled BSDF` on L4 highlights or L2/L3 transparent layers (`gltf_incompatible_shader`), L4 highlight strict `Alpha` socket link, `BLENDED`/`BLEND` transparency (`OPAQUE` forbidden), `Emission`/Unlit output, L4 frontmost `-Y` strictly ahead of L3 upper-lid shadow, and L2 cornea `Metallic <= 0.05` (`material_and_layer_issues`). Exit codes: `0` = no findings, `2` = findings detected or usage error, `1` = input/runtime error. The input `.blend` is read-only and existing output paths are refused. Review `unverified` and pair with close-up visual inspection and GLB preview per [eye modeling section 12](eye-modeling.md).

### Optimize polygons and unused materials with strict protection for face, hands, and shape keys

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- poly-optimize --input source.blend --objects Face Body Dress Boots --platform vrchat-pc --min-ratio 0.35 --output-blend optimized.blend --report poly-opt.json
```

Non-destructively optimizes triangle counts and unused material slots (0 assigned faces) to fit `--platform` presets (`vrchat-pc` [70,000 tris / 8 materials], `vrchat-quest` [20,000 tris / 4 materials], `vrm-standard` [70,000 tris / 8 materials], or `custom`) or explicit `--target-tris` / `--max-materials`. Under **strict protection rules**, the tool never modifies: (1) any mesh with shape keys, (2) meshes matching face/head/eye/iris/eyelash/brow/teeth/tongue/mouth/hand/finger/nail names (both English and Japanese name tokens), (3) meshes with Kanzashi strand UVs (`LW_StrandUV`), or (4) meshes listed in `--protect-objects`—and verifies 100% vertex-count and coordinate-hash invariance on all protected meshes before and after execution. Only unprotected meshes (body, clothing, boots, accessories, etc.) receive `DECIMATE` (`delimit={'UV', 'SEAM'}`) and unused material-slot removal; omitting `--output-blend` writes a dry-run plan JSON only. Whenever triangles or active materials exceed the target platform budget (including when protected parts alone exceed it), `platform_warnings` reports the exact platform name and excess counts with exit code `2` (`0` = within budget or optimized without warnings, `1` = input/runtime error). The input `.blend` is read-only and existing outputs are refused. Review `unverified` and always pair with Before/After visual comparisons and `lida_vrm_check.py`.

### Build symmetric eyelash ribbons, masked blink keys, and 5 vowel keys non-destructively (Step 8)

The separate file [lida_facial_builder.py](../../scripts/lida_facial_builder.py) provides safe Step 8 builders that prevent bang dragging, melted eyelids, deleted lip polygons, immobile upper lips, and inverted eyelash normals (its numeric core runs in plain Python with numpy only; input `.blend` files are read-only and outputs go only to new paths).

- **`eyelash-ribbon`**: Samples a Catmull-Rom spline from the face mesh's actual eyelid-opening rim vertices to build a 3-row quad ribbon with a C¹ outer-corner wing, mirrors it across X for zero left-right asymmetry (`Eyelash_L` / `Eyelash_R`), enforces outward/forward normals and `u = inner-to-outer, v = root-to-tip` UVs, sets `visible_shadow = False` with no Solidify modifier, and assigns a dedicated Principled material.
- **`blink-key`**: Generates `blink`, `blinkLeft`, and `blinkRight` non-destructively with strictly zero displacement outside the specified face mask (keeping bangs untouched), C² quintic smoothstep falloff, eyeball spherical clearance, and an exact `WL + WR = 1` central transition band. Pass `--sync-eyelash-objects` to evaluate the exact same displacement field on separate eyelash meshes, preventing double lashes and thickness collapse.
- **`mouth-vowels`**: Generates the 5 vowel keys (`aa`, `ih`, `ou`, `ee`, `oh`) without deleting any lip polygons, coordinating both upper (~30–35%) and lower (~65–70%) lips with bell-curve corner tapering, C² quintic falloff, and strictly zero displacement in the jaw-fixed region.
- **`smooth-eyelid-depth`**: Applies pure Laplacian smoothing to a target eyelid vertex group strictly along depth (Y-axis only, keeping X/Z exact) and strictly outward (`-Y` forward), flattening dents without ever sinking inward toward the eyeball (`+Y`).
- **`inpaint-skin`**: Pure-numpy separable multiscale normalized Gaussian convolution excluding dark strokes (`luma < 0.72`) to remove baked eyelash/mouth lines while preserving cheek and skin gradients (writes only to a new PNG).
- **`bleed-alpha`**: Iteratively bleeds RGB from opaque pixels (`alpha >= 0.05`) into transparent neighbors while keeping the alpha channel strictly unchanged, eliminating white fringes on transparent lashes, hair, and highlights (writes only to a new PNG).

Always follow with `lida_shape_key_sweep.py`, `lida_model_tools.py eye-audit --eyelash-objects`, and 1:1 macro / 90° side visual inspection.

### Inspect skeleton structure and humanoid mapping

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_model_tools.py -- rig-audit --input source.blend --rig Rig --objects Body --human-bones human-bones.json --symmetry-axis X --report rig-before.json
```

Inspect and specify actual rig/mesh names. Omitting `--objects` leaves mesh/weight correspondence and sole-height grounding checks untested. When `--human-bones` is omitted, if standard VRM (`J_Bip_*`) or Mixamo (`mixamorig:*`) bone names are present, the tool auto-infers a mapping (`humanoid_mapping.status = "inferred"`) and still runs bone-axis (`bone_axes`) and toe-grounding (`grounding`) audits (custom/generic rigs without standard names remain `not_verified`). Alongside `--symmetry-axis` (`X` or `Y`, perpendicular to the sagittal plane), `--max-center-roll-skew-deg` (default `10.0`), and `--max-pair-roll-asymmetry-deg` (default `10.0`), pass `--floor-z` (default `0.0`), `--max-sole-offset` (default `0.0015`), `--max-sole-lr-diff` (default `0.001`), and `--max-toe-pitch-deg` (default `15.0`) to mechanically audit torso/neck/head roll skew (`center_bone_roll_skew`), L/R mirrored limb roll asymmetry including one-sided 180° flips via signed Z dot product (`lr_bone_roll_asymmetry`), inverted knee hinge rolls where local `+Z` points forward `-Y` (`knee_hinge_inverted`), sideways-rolled toes (`toe_roll_sideways`), underground/steep toe bones (`toe_bone_below_floor`, `toe_bone_steep_pitch`), and L/R sole grounding gaps/mismatches (`sole_grounding_offset`, `sole_lr_height_mismatch`), returning exit code `2` when exceeded. The tool does not infer full humanoid conformance approval from bone names (pass `--human-bones` for explicit hierarchy validation). For `rig-audit`, 0 means no issues detected in the specified mechanical items; 2 means mechanical findings; 1 means input/execution error. Read reasons and observations rather than applying uniform corrections without viewing the model.

`human-bones.json` is this tool's own mapping format. Left entries are VRM 1.0 roles; right entries are **actual bone names**. This example covers required roles. Inspect actual data and add eyes, jaw, fingers, shoulders, or other roles needed for the destination.

```json
{
  "schema": "lida.model-tools.humanoid-map.v1",
  "spec_version": "1.0",
  "human_bones": {
    "hips": "Hips", "spine": "Spine", "head": "Head",
    "leftUpperArm": "UpperArm.L", "leftLowerArm": "LowerArm.L", "leftHand": "Hand.L",
    "rightUpperArm": "UpperArm.R", "rightLowerArm": "LowerArm.R", "rightHand": "Hand.R",
    "leftUpperLeg": "UpperLeg.L", "leftLowerLeg": "LowerLeg.L", "leftFoot": "Foot.L",
    "rightUpperLeg": "UpperLeg.R", "rightLowerLeg": "LowerLeg.R", "rightFoot": "Foot.R"
  }
}
```

It checks required/optional roles in the [official VRM 1.0 specification](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/humanoid.md), duplicate assignments, bone existence, and ancestor relationships allowing intermediate auxiliary bones. Some optional roles need a mapped parent: `upperChest` needs `chest`, and thumb `Proximal` needs `Metacarpal`, for example. Fifteen is the number of required roles, not a model's total bone count or a high-quality requirement. This JSON is neither a VRM file's `humanBones` nor glTF node indices; the tool does not write exporter mapping.

It also checks bone values/lengths, reference/current poses, named meshes' Armature references, and deform weights. `--length-epsilon` is a length threshold in rig-local units; `--weight-tolerance` is sum tolerance; `--max-influences` is the reporting limit chosen for the destination. Default 4 is not a fixed VRM-spec requirement. Verify semantic correctness of left/right mappings, art-matching shoulder/knee placement, and natural bending with images/motion.

### Inspect upload-FBX size and identification format

The separate helper [lida_file_check.py](../../scripts/lida_file_check.py) runs in ordinary Python without Blender or extra packages.

```sh
python lida_file_check.py --input upload.fbx --report upload-check.json
```

It checks actual size, extension, FBX identification header, and SHA. The default cap is a conservative 150,000,000 bytes. Also check the current Tripo display during [upload preparation](tripo-autorig.md). Change `--max-bytes` only when a required limit is explicitly established.

0 means the listed file conditions pass; 2 means noncompliance; 1 means input/I/O error. Identification-header checks do not guarantee complete FBX syntax, bone/image preservation, importability, or service acceptance. The source is unchanged and output goes to new JSON; same-as-model/input paths and existing reports are rejected.

### Correct only weight sums on candidate copies

```sh
blender --background --factory-startup --disable-autoexec --python lida_model_tools.py -- normalize-copy --input source.blend --objects Body --rig Rig --report normalize.json --output-blend weight-candidate.blend
```

The input path and existing output files are rejected. If unresolved weights remain, the tool reports them rather than saving a supposedly repaired candidate. The initial feature set does not include influence-count reduction, nearest-surface transfer, fully automatic rigging, or shape regeneration.

The candidate blend retains both original meshes and new copies. Use source/candidate names in the report to show one at a time. A render with both occupying the same position is not valid correction evidence; decide selection after comparing.

## What the reports establish

Matching `snapshot` contents establishes equality only for the listed base data. It does not establish matching bone reference pose, parenting/constraints, drivers, Geometry Nodes, material-node internals, evaluated shapes, external-image contents, animation, or destination behavior. Check unsupported items separately.

Nondeform groups such as masks, group locks, key values/mutes/playback settings are outside snapshot comparisons. Relative keys record coordinates/deltas/reference keys; absolute-key snapshots are unsupported and rejected. Materials record slot names/order/links and face assignments, not node internals. Lock/mask preservation during normalization is checked separately by that operation.

`compare` checks exact hash equality. It does not report maximum distances or tolerance-based acceptance for differing data. An authorized shape correction is expected to change that item. Compare allowed/fixed items; judge semantic vertex correspondence and appearance on the actual mesh.

Audits inspect base meshes and current saved data. They do not inspect self-intersection, body/clothing contact, or all animation frames. Dedicated eye/wing generation, all production panels, the old Toolkit's secondary-motion handler, gem generation, and shaders are not bundled into this script.

## Verified scope

It is checked in **Blender 5.2.1 LTS background execution** with API and CLI checks on synthetic models (`audit`, `snapshot`, `compare`, `normalize-copy`, `rig-audit`) and with ordinary-Python regression tests. Old Toolkit successes do not substitute for testing this implementation.

Tests cover valid models, degenerate faces, nonfinite coordinates, out-of-range UVs, unchanged keys, unassigned/nonfinite weights, lock contradictions, and changed connectivity with equal vertex counts. They also cover lock/mask preservation on copies, source-file SHA preservation, separate candidate saving/reopening, and existing-output rejection.

The FBX-condition CLI has 19 tests for synthetic headers, size boundaries, existing-output preservation, and related behavior. The two link-creation tests are skipped where links cannot be created. Same-path and ordinary alias output rejection were checked. One Blender-generated synthetic FBX also passed header/size checks with unchanged source SHA. This does not verify complete FBX syntax or service acceptance.

These are tests of the listed operations on synthetic models, not verification of other Blender versions, GUI add-on installation, all real-model poses, modeling/art fidelity, or destination quality.

## License and installation scope

This Blender script is **GPL-3.0-or-later**. Check its file header and the [bundled GPL text](../../scripts/LICENSE-GPL-3.0-or-later.txt). Keep this separate from document/diagram terms; do not impose this package's custom attribution conditions on GPL code. Retain original copyright notices and applicable license.

`lida_accessory_fit.py` and the optional panel `lida_accessory_fit_panel.py` for [accessory fitting](accessory-fit.md) are also GPL-3.0-or-later. The panel registers for the current session only; it installs nothing and saves no settings. `lida_penetration_check.py` for the [penetration check](penetration-check.md) is also GPL-3.0-or-later. So are `lida_vrm_check.py`, `lida_rigid_group_check.py`, `lida_shape_key_sweep.py`, `lida_evidence_manifest.py`, `lida_reference_check.py` of the [five checks](automated-checks.md). `lida_hand_rig.py` for the [hand rig](hand-rig.md) is also GPL-3.0-or-later. So are `lida_joint_check.py` for [elbow and knee helper bones](mesh-weight.md) and `lida_spring_check.py` for [secondary motion](secondary-motion.md). `lida_rig_return.py` for [bringing in an auto-rig return](tripo-autorig.md) is also GPL-3.0-or-later. `lida_spring_build.py` for [secondary motion](secondary-motion.md) is also GPL-3.0-or-later. `lida_pose_stretch.py` for [bending meshes](mesh-weight.md) is also GPL-3.0-or-later. `lida_retexture_kit.py` for [Tripo retexturing](tripo-retexture.md) is also GPL-3.0-or-later. `lida_facial_builder.py` for Step 8 facial building is also GPL-3.0-or-later.

Creating models/images/video alone does not require credits on the resulting work. For public apps or new Skills incorporating these documents/instructions, follow [usage and attribution](usage-and-attribution.md).

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
