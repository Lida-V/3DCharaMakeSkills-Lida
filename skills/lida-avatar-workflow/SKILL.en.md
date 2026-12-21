# Lida Avatar Workflow

Step 5 · [Wide stance, individual leg lifts, wrist and ankle rotation, and return](references/en/rig-motion.md). Check the saved rig through all nine sequences and record playback observations.

8-1B / 8-1C　[Cheek motion and camera correction](references/en/camera-review.md)　Isolate puff in 8-1B. Compare the extra layer with the same eye correction in 8-1C.

4-4 / 9　[Cheek outline and under-chin accent](references/en/chin-ink.md)　·　8-1B / 8-1C　[Dental sections and the visible arc](references/en/dental-build.md)

4-2 / 5 / 6　[Knee retopology and bend test](references/en/knee-edge-placement.md) · [Weights and helpers](references/en/mesh-weight.md)　 ·　8-2　[Facial weights and the r4 example](references/en/expression-adjustment.md)

[Japanese / 日本語](SKILL.md) · [English](SKILL.en.md)

Use the language requested by the user. For English, use this guide and only the needed [English references](references/en/README.md). For Japanese, use [SKILL.md](SKILL.md) and the relevant Japanese chapters. Do not load both language trees in full. Switching language does not change the production scope or permissions. English source baseline: 2026-10-21.

In 8-1A check the [performance timeline](references/en/expression-adjustment.md) against actual footage for anger, sadness, confusion and concern separately. In 8-1B/C inspect the [visible dental arc and opening](references/en/mouth-shapes.md) through intermediate smiles. Separate the cheek-to-chin silhouette from the under-chin accent.

## References for the current stage

Use only the entries in `library.references` for the exact `library.stage`, including the substage. Outside Studio, use the creator's current selections for this task. Never fill an empty selection by scanning older work. Keep candidates, superseded and rejected material out of production. Automatic imports are candidates. Use the approved design for identity, form guides only for shape, and color guides only for color. A motion clip supplies timing. Inspection and issue examples do not define the target. Registration grants no permission to upload.

Separate assembly, form, retexturing and shading in 4-1 through 4-4. Keep joints, hands and clothing in 5, 6 and 7. Use eye and lid guides in 8-1A, lips, jaw and dental guides in 8-1B, performance timing in 8-1C and extended expression checks in 8-2. For 9 compare shading and for 10 check final integration. Match camera, scale, pose and expression time before comparing C++ segmentation and contour paths. Record the source, version, measured differences, visual findings and unchecked views. Never infer approval from a measurement alone.

Select reusable decisions and concrete instructions from the lessons of Lida's production. For beginners, briefly explain materials, execution order, adjustment methods, and common difficulties. Separate Lida-specific appearance choices from technical problems.

This skill packages knowledge, request methods, production helper scripts, and a production reference model. New production from images assumes a service such as Tripo generates base models or part-specific references, followed by correction and finishing in software such as Blender. When generating a new 3D model via TripoMCP (or Tripo InfHeartOS), always generate in the order **Smartmesh P2.0 (T-pose) → Smart UV → 2K texture** (every texture at the rough-3D stage is unified at 2K). Three-view generation (GPT-Image 2.6 in InfHeartOS or similar) → splitting into individual views → 3D generation may be run together as one batch pipeline. Existing-model corrections or re-texturing alone do not require new generation. The official finished distribution ZIP includes reference model r35. Modeling software, 3D generation services, image-generation APIs, connectors, credentials, and the original editable Blend are not bundled. Before actual work, check available methods in the current environment and prioritize the user's instructions.

For Perfect Sync, [check the 52 channels](references/en/expression-adjustment.md) and [inspect iris visibility during gaze changes](references/en/eye-modeling.md) with `scripts/lida_arkit.py`.

## Carry forward usage terms and attribution

Commercial and noncommercial use of this Skills material is permitted, including sales of models made using the methods, commissioned work, and incorporation into commercial apps or Skills. Check generation-service and third-party-material conditions separately. The included reference model has model-specific terms.

Creating models, images, or video alone does not require credits on those outputs. When creating an app or new Skills package for publication, actually record the source name, Lida, original URL, and used/modified portions in README, About, or NOTICE, and report the location. This does not claim ownership of general methods or require changing the entire destination project's license.

Use [usage categories, examples, and helper](references/en/usage-and-attribution.md), the bundled [LICENSE](LICENSE), and [NOTICE](NOTICE.md). [English license](LICENSE.en.md) and [English notice](NOTICE.en.md) are companion translations. Reading alone must not write automatically to another project; retain attribution within the request to create the published work. Do not distribute reference dance FBX or converted reference motion.

The Blender helpers `lida_model_tools.py`, `lida_accessory_fit.py`, `lida_accessory_fit_panel.py` `lida_penetration_check.py`, `lida_vrm_check.py`, `lida_rigid_group_check.py`, `lida_shape_key_sweep.py`, `lida_evidence_manifest.py`, `lida_reference_check.py`, `lida_hand_rig.py`, `lida_joint_check.py`, `lida_spring_check.py`, `lida_rig_return.py`, `lida_spring_build.py`, `lida_pose_stretch.py` and `lida_retexture_kit.py` separately use **GPL-3.0-or-later**. Retain its notices and [GPL text](scripts/LICENSE-GPL-3.0-or-later.txt); do not apply this documentation's additional attribution conditions to GPL code. See [tool scope and terms](references/en/model-tools.md).

After base retexturing and before rigging, [build a toon shader for the model](references/en/model-toon.md) from its art, UVs and intended target. Create visible outlines on the saved model, including the cheeks, chin and hair. Compare with Standard Toon and verify matched renders with outlines on and off after reopening. Use a localized lip gradient that fades to bare skin before the corners. Preserve the mouth width, seam and cavity. For facial videos, [separate the camera arc from character-specific acting](references/en/expression-adjustment.md). Never reset to front for each expression. Check for inner-corner steps first in 4-2, 8-1A and 8-1C with [eye-base]. Set up optional external footage in 8-1A only. Require [eye-lids] and eye_detail at 8-1A and again after integration in 8-1C. In 8-1A and 8-1C require a continuous orbit showing actual view deformation. See [video checks](references/en/eye-modeling.md). 8-1A eyes → 8-1B jaw → 8-1C combined → 8-2 extension. Require hair-off eye review and jaw-bone motion in basic animated faces. [Preserve eyelash detail](references/en/eye-modeling.md) through rigging, expression edits, optimization and export. Keep a baseline and compare both eyes in motion after reopening. Preserve the requested style. Consult [the separate shader package](references/en/shader-setup.md) only if requested. Run [style-specific mouth topology adjustment](references/en/mouth-topology.md) on a pre-rig copy when enabled. Studio enables it in new projects. Respect a saved opt-out. Use the shader during expression checks and refine it afterward.

Follow the [finished-model reference guide](references/en/model-reference.md) to use the included China/Wafuku character r35 as a component for studying shape, bones, weights, materials, expressions, and secondary motion. Its location is `assets/model-reference/china-wafuku/ChinaWafuku-Reference-r35.vrm`. Inspect the relevant structure within a production request; reading alone must not start model processing or environment changes. Redistribution of the model and sale of modified versions are prohibited, so do not redistribute the complete ZIP containing it. Documents and code separated from the model retain their existing respective terms. Read the [model-specific terms](assets/model-reference/china-wafuku/MODEL-TERMS.en.md). To inspect the 52 ARKit channels, mouth and tongue coupling, knee helpers and correctives, use the included Elyse Blend (`assets/model-reference/elyse/Elyse-Reference-r4.blend`) under its [model-specific terms](assets/model-reference/elyse/MODEL-TERMS.en.md), which have the same content.

## Read only what is needed

When production is requested, start with a [production plan](references/en/production-plan.md). Briefly align purpose, quality, input version, order/dependencies, changing/fixed regions, exit conditions, and deliverables. Always include **mesh correction, penetration correction, material correction, hand/finger motion correction, and eye modeling/adjustment** in the diagnostic plan. Track unchecked / needed / unnecessary (reason) / deferred (reason) / done. Needed corrections must not wait for separate instructions. Do not force every area to be rebuilt; keep part-only requests local.

For expressive work, include [expression-sheet and individual-image generation](references/en/expression-sheets.md) in initial reference preparation. From the accepted neutral face, list required mouth shapes, ordinary blink, left/right winks, and emotions; plan missing-image generation and comparison. Settle the expression level in the expression stage (stage 5c of the [process index](references/en/process-index.md), [expression adjustment](references/en/expression-adjustment.md)) to suit the use (default: **standard expressions**; high-precision VRM streaming: **Perfect Sync with ARKit 52**; video and UE/Unity: **facial rig with full expressions**; stills: **neutral face only**). Reuse good references/keys. Send only necessary individual images to 3D reference generation, not the entire sheet as input for one head. Finger rigging, accessory/penetration correction, and expression finishing use different review cameras and acceptance criteria, so do not mix them in one pass; proceed as separate save and review units.

For a new moving humanoid, after neutral-shape/joint-topology checks, include [Tripo auto-rigging](references/en/tripo-autorig.md). Introduce a VRM 1.0 skeleton with an upload FBX within 150 MB, compare preservation against the source, then adjust bones, weights, and dependencies. A usable existing rig needs no regeneration.

For materials, establish allowed changes to parts, faces, actual material data, shared users, images/UVs, nodes, and values. Existing instructions that settle the scope need no repeated approval. If unresolved design, palette, image, or shared-user changes are necessary, show a concrete proposal and impact; confirm only that change and continue independent work.

For every user review of 3D form or motion, render a rotating video from the corresponding saved version. Check playback and provide a direct link. Use interactive inspection during iteration. Include an unobstructed outlined toon pass for toon characters and synchronize any part masks or measurement overlays with it. Keep the camera orbit independent of expression changes. Reopen the saved production model and render with its own materials, textures, outlines, hair and accessories. Simplified previews and ID passes are supplementary only. Preserve the approved front chin width and height. Isolate pitch correction. Measure lip relief, lower lip projection and chin travel against mouth opening. Identify inspection copies and simplified materials. A still, metrics or an external reference video alone cannot establish approval.

Read [quality targets and stage goals](references/en/quality-goals.md) at production start and before each stage. Initially propose concrete quality and reasons from purpose, viewing distance, required motions, and destination. For each stage, briefly present and record target state, comparison/exit conditions, changing/fixed regions, deliverables, and later-stage work.

Carry forward established quality, purpose, and art without approval at every routine start. Separate final quality from local handoff goals. Do not reduce quality or required movement to conceal an unmet goal.

For broad work, choose from the [process index](references/en/process-index.md). Do not load all references at once.

For directions, change regions, or connections, select only needed figures from the [diagram index](references/en/diagram-index.md). Map figure numbers to actual images; distinguish schematics from earlier actual-mesh diagnosis. PNGs serve display/attachment, SVGs enlargement. Shared diagrams retain Japanese labels; use their English captions and legends.

| Current work | Read |
| --- | --- |
| Initial plan, preventing omitted corrections, stage order | [Production plan/five-area diagnosis](references/en/production-plan.md), [quality proposals/goals](references/en/quality-goals.md) |
| Inspect a finished example's face, hands/fingers, joints, sleeves, materials, secondary motion, and expressions | [Included r35 model: reference procedure and terms](references/en/model-reference.md) |
| Finger, mouth-interior, FBX-round-trip, or sleeve issues in new production | [Feedback from another new production](references/en/generation-feedback.md) |
| Mouth corners, UV/material boundaries, rigging, secondary motion, or save/export issues in recent production | [Recent production lessons](references/en/recent-production-lessons.md) |
| Art, base body, clothing, part references | [Input materials](references/en/input-materials.md), [multiple angles to three-view sheets](references/en/multiangle-threeview.md) |
| Generating body, head, hair, clothing, and accessories in 3D part by part; inspecting and assembling received parts | [Generating and assembling parts](references/en/part-generation.md) |
| Repainting textures with Tripo on parts whose shape was corrected (upload FBX, reference images, bringing results back) | [Retexturing with Tripo](references/en/tripo-retexture.md) |
| Head size balance, neck joint/shape/tilt, neck-to-shoulder line, filling head surfaces and the color of filled areas | [Joining head and body](references/en/head-neck-join.md) |
| Fixing dirt, lines, or color differences in part of an image without changing the shape | [Local texture touch-up](references/en/texture-touchup.md) |
| Adding arm/leg IK and switching with FK, pole angles, baking before VRM export | [IK/FK switching](references/en/ik-fk-switch.md) |
| Moving sleeves, hakama, and skirts with Blender's cloth simulation (proxy cloth, values, display breakage) | [Cloth simulation](references/en/cloth-simulation.md) |
| Springs tilt back just from moving forward; the last bone of a chain does not sway | [Root bone and chain ends](references/en/secondary-motion.md#when-chains-tilt-back-just-from-moving-forward-use-a-root-bone-as-center) |
| Holes, dark squares, faces vanishing from behind (normals and face orientation) | [Check normals and face orientation](references/en/mesh-repair-completion.md#check-normals-and-face-orientation) |
| Initial rig from FBX, 150 MB size preparation | [Tripo auto-rigging/VRM 1.0 skeleton](references/en/tripo-autorig.md) |
| Topology, joints, skin weights | [Topology/weights](references/en/mesh-weight.md), [kneecap loops, rear fold and paired sections](references/en/knee-edge-placement.md) |
| Diagnosing shape, shading, or following | [Adjustment methods](references/en/adjustment-methods.md) |
| Accessory reflections, gems, decorative lines; image versus material cause | [Accessory material correction](references/en/accessory-materials.md) |
| Fitting crowns, armlets, chokers and similar to the head or body; measuring penetration and floating | [Fitting accessories](references/en/accessory-fit.md) |
| Listing where hair, ribbons, or cloth pass through the body or accessories; choosing delete, cut, push out, or reroute | [Find penetration by numbers and decide the repair](references/en/penetration-check.md) |
| Re-placing finger joints, rolls, and weights after the hand shape changed; checking grips for crossing and folding fingers; comparing before and after by numbers; writing the bone map | [Hand joints, rolls, and weights from the shape](references/en/hand-rig.md) |
| Settings of an exported VRM, split hard ornaments, shape keys between values and in combination, review media matched to the saved version, references before clean-up | [Check by script what is easy to miss](references/en/automated-checks.md) |
| Missing/incorrect faces, filling, boundary connection, missing-part completion | [Mesh repair/completion](references/en/mesh-repair-completion.md) |
| Appearance between engines/shots, dark mouth interior, dark feather edges | [Destination appearance adjustment](references/en/cross-engine-look.md) |
| Unnatural appearance/movement despite mechanical success; scope and selection | [Mechanical/image/motion assessment](references/en/mechanical-visual-review.md) |
| Executable topology/UV/weight/key checks; saved-version comparison | [Model tools](references/en/model-tools.md) |
| Eyeballs, iris, sclera, gaze; rebuilding generated flat-plate eyes; iris size by expression and trembling highlights | [Eye modeling](references/en/eye-modeling.md) |
| Dental arch placement, teeth visibility by expression, jaw clearance | [Dental placement and transition tests](references/en/mouth-shapes.md#dental-placement-by-expression) |
| Eyes, mouth, expressions | [Expression adjustment](references/en/expression-adjustment.md), [mouth shapes](references/en/mouth-shapes.md) |
| Missing expression references; required patterns from neutral face | [Expression sheets/individual images](references/en/expression-sheets.md) |
| Ordinary blink versus smiling closed eyes, left/right winks | [Wink closure](references/en/wink-closure.md) |
| Initial hands, finger topology/bones/weights, nails, steps after shortening | [Hand production/adjustment](references/en/hand-shape.md) |
| Hair references, strand structure, hairline, material, secondary motion | [Hair workflow](references/en/hair-workflow.md) |
| Splitting generated one-piece hair into strands, bending it, making per-strand UVs (separately distributed add-on Kanzashi) | [Split into strands with Kanzashi](references/en/hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi) |
| Layered clothing, hidden body, penetration | [Skirt/hidden-body completion](references/en/skirt-hidden-modeling.md) |
| Wing design, support body, feather rows/roots, weights, opening/closing | [Wing workflow](references/en/wing-workflow.md) |
| Whole-wing feather regions, terminology, upper/lower faces, overlap | [Feather layout/terms](references/en/wing-feather-terms.md) |
| Head proportions, knee recovery, chest and clothing isolation, every-frame contact tests | [Body and garment checks](references/en/secondary-motion.md) |
| View-dependent nose shadow on the standard toon face | [Tip and silhouette](references/en/model-toon.md) |
| Hair/feather secondary motion, export rig, destination checks | [Secondary motion/export](references/en/secondary-motion.md) |
| Image-based requests, selection, failure records | [Visual handoff](references/en/visual-handoff.md), [trial and error](references/en/trial-and-error.md), [AI instructions](references/en/ai-instructions.md) |

## Establish inputs and change scope

- Align accepted neutral shape, current candidate, art version, purpose, required motions, and reference pose. The newest number alone does not identify the accepted shape.
- Separate base body → clothing → outerwear stages while retaining one character's proportions, scale, and pose. Check facial volume across multiple angles before organizing three-view sheets.
- Start with [one head with hair](references/en/multiangle-threeview.md). Preserve its face after separation, fill the missing scalp and retexture. A hairless sheet is optional. Combine another head only on explicit request.
- For [mouth motion](references/en/mouth-shapes.md), respect rest-only and preservation modes, then manual choices. Auto fixes the jaw for doll style and includes jaw motion in basic cel, 3D anime and semi-realistic poses. Extend to jaw and lip controls for full facial rigging after basic approval.
- Label references by role: target/approved shape, problem, candidate, design explanation. A failure image is not a finished target.
- Supply matching front/side/oblique views and needed close-ups; inspect neutral form first. Do not try to fix neutral-form steps/indentations with bones/weights alone.
- Specify target, fixed areas, allowed changes, connection boundaries, and exit conditions. Keep recoverable deltas back to good approved shapes; do not overwrite protected sources.

## Use production tools at the relevant stages

Where Blender is available, inspect the [bundled tools](references/en/model-tools.md). Use `audit` after receiving rough 3D and around topology/UV/weight/key corrections; use `snapshot` and `compare` for fixed-item checks. Select bundled functions before generating the same inspection code again.

Specify meshes, rig, input version, and output paths. Start diagnosis in a separate session. Use `normalize-copy` only when weight sums need correction, preserving the source. After receiving/changing bones, use `rig-audit` on explicit rig, humanoid map, and meshes. Before FBX upload, inspect format/actual size with `lida_file_check.py`. Read untested scope in JSON, then [inspect images/movement from the same saved version](references/en/mechanical-visual-review.md). CLI 0 or better numbers alone do not pass modeling, deformation, or destination behavior. Re-diagnose unnatural appearance as unmet. Record unavailable execution as not performed. Reading the skill alone must not start model processing or environment changes. After placing separately made accessories, use `measure` of the [accessory-fit tool](references/en/accessory-fit.md) for penetration and floating, then `fit` for a candidate that keeps the placement. When the placement does not match, do not force a fit; a person re-places it. After placing hair or cloth on the body, list visible crossings with `check` of the [penetration check](references/en/penetration-check.md) before looking by eye, get a repair suggestion per place with `advise`, and compare before and after the repair with `compare`. Suggestions depend on sizes only; the user decides reroutes and featured locks. At export, weighting, shape keys, review media, and clean-up, use the [five checks](references/en/automated-checks.md): `lida_vrm_check.py` after every VRM export, `lida_rigid_group_check.py` after weighting hard ornaments, `lida_shape_key_sweep.py` after making keys (with an approved report as baseline), `lida_evidence_manifest.py` when review media are made and before showing them, and `lida_reference_check.py` before deleting or moving work files. None of them changes or deletes inputs. After fixing the hand shape, measure the joints with `measure` of the [hand-rig tool](references/en/hand-rig.md), write joints, rolls, and weights into a copy with `place`, and compare crossings, folds, and stretch in grips before and after with `check`. Look at estimated joints and the grip shape in images. To see how elbows and knees collapse, use `check` of `lida_joint_check.py` ([bending meshes](references/en/mesh-weight.md)); where they still collapse, write a copy with half-turn helper bones with `helpers`. After setting VRM spring values, run `check` of `lida_spring_check.py` ([secondary motion](references/en/secondary-motion.md)) for drift at rest, lag behind the parent, and the state after stopping. When an auto-rig return arrives, use `inspect` of [`lida_rig_return.py`](references/en/tripo-autorig.md#bring-the-return-in-lida_rig_returnpy) to check the fit and weight outside each branch, `apply` to copy only bones and weights into a copy, and `rigid-follow` to count head-only deviation. Build spring bones and weights from a table with `build` of [`lida_spring_build.py`](references/en/secondary-motion.md#build-the-chains-and-weights-then-the-vrm-springs-lida_spring_buildpy), and add VRM spring values, colliders and end bones to a copy with `vrm`. After changing the rig, spring chains or weights, count stretched edges in whole-body poses with `check` of [`lida_pose_stretch.py`](references/en/mesh-weight.md#count-stretched-edges-in-whole-body-poses-and-smooth-weights-only-around-them-lida_pose_stretchpy), smooth only where a sharp weight switch is the cause with `smooth`, and count every pose again. For retexturing, make one-object, one-material files and guides per group with `export` of [`lida_retexture_kit.py`](references/en/tripo-retexture.md#with-the-tool-lida_retexture_kitpy), fit reference images with `fit-refs`, and bring the returned UVs and images back with `import`.

## Align mesh and movement

- Verify units, character left/right and front/back, bone center/long axis/rotation axis, and destination reference pose. Do not specify directions solely by screen up/down.
- Identify actual bending bands in neutral/intermediate/maximum poses. Map compression, extension, face flow, and weight transitions on images.
- For knees, elbows, and fingers, design closed loops across the long axis with connecting longitudinal edges. Do not concentrate bending on one central line.
- Select/move existing loops to establish spacing; add only where needed. Counts, horizontal loops, and example millimeter values are not universal answers.
- For shoulders/hips, design multidirectional flow and branching. Do not directly apply a one-direction cylinder diagram. Judge poles, density changes, and long thin faces relative to strong deformation bands.
- Do not pass/fail solely by quads versus triangles. Inspect holes, duplicate/interior faces, disconnected boundaries, reversals, and steps while preserving good outlines/connections.
- For new humanoids, use [FBX → Tripo auto-rig → VRM 1.0 skeleton](references/en/tripo-autorig.md) as the initial setup, then move/adjust bones and weights early. Retain good existing rigs. Record row layout separately from weight transitions; check intermediate bending/twisting, left/right/combined motion, volume, and penetration.
- Make expression deltas for target regions on one reference face. For mouth-only changes, fix jaw, face outline, and outside-mouth regions; inspect individual keys, intermediate values, and combinations.

## Choose corrections for the cause

- Diagnose shape, topology, bone placement, weights, normals, and images/materials separately. Better numbers with unnatural matching-condition images remain unmet.
- Blend local changes gradually into surroundings without new steps at fixed boundaries. When shortening hands, also inspect thickness and thumb → web → finger continuity.
- Correct large visible penetrations, tears, and collapse first. Small outline improvements do not resolve major problems. Assess hidden overlap by actual appearance/use.
- If repeated coefficient changes for the same cause do not improve appearance, stop repeating the failing approach and re-diagnose connections, cloth allowance, support, and reference shape.
- Treat partial success, contact in finitely sampled poses, persistence, physics, and destination reproduction separately. Do not extend success beyond checked scope.

## Integrate parts and check again

- Verify input versions, joints/weights, normals, and control dependencies together. Use [integration/saved-version verification](references/en/visual-handoff.md).
- Treat accepted deltas, input version, joint table, weight rules, and nails/clothes/ornament versions as a set. Do not combine changed hands with old finger bones or nails.
- Determine shape delta → necessary bone generation/weight updates → dependency following → part cleanup/renaming order from actual dependencies. Avoid applying a delta twice.
- After topology changes, recheck vertex-index-dependent keys, UVs, support surfaces, ornaments, and inspection data. Do not reuse old correspondence on changed shape without verification.
- A full-body candidate image does not prove the latest versions of every part are present. Compare actual integrated meshes, bones, and parts with inputs.
- Final UVs/materials follow stable shape and basic deformation in changed parts. Test export dependencies before finishing; inspect lines/seams at final resolution and viewing distance.

## Handoff images and production notes

- Accompany images with figure numbers, panel meanings, character direction/pose, inspection region, fixed parts, and exit conditions. Numbers/schematics alone do not establish actual results.
- Distinguish actual edges, trial guides, schematics, and acceptance images rendered from saved models. Do not redraw verification images with generation.
- Separate states: proposal, implementation, local check, user selection, full-body integration, save/reopen, export/destination verification. Record unfinished work and selection.
- Distinguish exact equality from within tolerance; verify the saved model version used for images/video. An older video after a same-name resave is not current acceptance evidence.
- Merge later-added conditions into the next initial request. Record actual inputs, cause, changing region, preservation, comparison, and remaining work. Example numbers are not universal defaults.
- Prioritize user assignment instructions. Astra/Opus assessments are observations from individual production, not universal rankings or evidence of an unconfirmed assignee's work.
- A 54-bone humanoid, no auxiliary bones, maximum 2K, and similar conditions belong to Lida's production use. Do not apply them automatically elsewhere; check that destination's requirements.
- Distribution/article images are restricted to your own production models/original diagrams. Do not reproduce external-model images, names, or mixed comparisons. Separate appearance preferences into a short note.
- Record reusable improvements in the project's designated authoritative documents and knowledge log. Do not copy private absolute paths, credentials, or unorganized production logs into distributed material.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
