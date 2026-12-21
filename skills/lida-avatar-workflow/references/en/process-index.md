# Process index for an avatar made from images

Step 5 · [Wide stance, individual leg lifts, wrist and ankle rotation, and return](rig-motion.md). Check the saved rig through all nine sequences and record playback observations.

8-1B / 8-1C　[Cheek motion and camera correction](camera-review.md)　Isolate puff in 8-1B. Compare the extra layer with the same eye correction in 8-1C.

4-4 / 9　[Cheek outline and under-chin accent](chin-ink.md)　·　8-1B / 8-1C　[Dental sections and the visible arc](dental-build.md)

4-2 / 5 / 6　[Knee retopology and bend test](knee-edge-placement.md) · [Weights and helpers](mesh-weight.md)　 ·　8-2　[Facial weights and the r4 example](expression-adjustment.md)

[Japanese source](../process-index.md) · Source baseline: 2026-10-21.

See [knee loops and paired sections](knee-edge-placement.md) for a rear groove or leg dents, and [face angles](face-form.md) for a stepped inner corner or iris dropout.


Start with required materials, execution order, common difficulties, and adjustment methods, then open the chapter for the part you are working on. The official finished distribution ZIP includes the methods and reference model r35, but not the original editable Blend or production environment.

[Use the included finished r35 model as a reference](model-reference.md): observe the VRM inside the skill to study face, hands/fingers, joints, sleeves, materials, secondary motion, and expressions, informing decisions in stages 3–7. Read the model-specific terms and distinguish VRM triangles from original editing topology. Load the relevant parts within the production request.

[Practical feedback from another new character](generation-feedback.md): diagnose hands, the mouth interior, FBX display, donor rigs, and long sleeves. Include these lessons in the initial plan when relevant.

[Recent production lessons](recent-production-lessons.md): diagnose mouth-corner opening, UV/material boundaries, bones and weights, secondary motion, and saved/exported results at the relevant stage.

## Head decisions in order

1. Keep the [head with hair](multiangle-threeview.md), fill missing scalp and retexture. Use a hairless sheet only if needed.
2. Review [eyes and silhouette](face-form.md), then choose [mouth motion](mouth-shapes.md). Adjust topology on a pre-rig copy. Inspect existing rigs and shape keys first.
3. Record basic poses, facial controls, hair motion, body integration and target playback separately. After head approval, test the neck, long hair and dialogue in context.

## Shortest path through the workflow

Begin with a [production plan](production-plan.md), aligning [target quality](quality-goals.md), input version, order/dependencies, change scope, and exit conditions. Diagnose mesh, intersections, materials, hand/finger motion, and eyes. Necessary corrections must not wait for another individual instruction. If a material change's scope is unresolved, show a concrete proposal and confirm only that change.

Before each stage, use the quality chapter's goal record to state and save what will be enough to close that stage. Separate overall completion from a local handoff, carrying forward established directions.

For regions difficult to describe in words, use the [diagram index](diagram-index.md). Map changing areas, directions, and fixed parts to images of the actual model.

Choose stages needed for the use. For still/display work, do not mandate unnecessary rig, expression, or engine tests; require reproduction of the finished specified view from the saved source. This does not waive essential stages or motions for moving use.

| Order | Work | Ready to proceed when… (adapt to the use at stage start) | References |
| --- | --- | --- | --- |
| 1 | Propose finished quality and make the plan | A short plan covers purpose/distance/motion/destination, five-area diagnosis/corrections, scope, dependencies, exit conditions, and deliverables. | [Plan](production-plan.md), [quality/goals](quality-goals.md), [inputs](input-materials.md) |
| 2 | Prepare body, clothing, outerwear, heads with/without hair, hands, and required expression sheets | Face/proportions/scale match; head/hair composition regions are chosen. The neutral expression, required pattern list, generated/compared sheets and individual images can lead to needed individual 3D references. | [Inputs](input-materials.md), [which three-views to make](part-generation.md#2-decide-which-three-views-to-make), [three-view/head-hair composition](multiangle-threeview.md), [expression sheets](expression-sheets.md), [hand references/landmarks](hand-shape.md) |
| 2b | Generate body, head, hair, clothing, and accessories in 3D part by part, then assemble them | Part images are made from one shared full-body three-view at the same position and scale. Received parts are inspected one by one and placed by the three-view scale or landmarks. Penetration, floating, and the object list are ready. | [Generating and assembling parts](part-generation.md), [accessory fitting](accessory-fit.md) |
| 2c | Decide the head size, join the neck and the neck-to-shoulder line, and fill missing head surfaces and colors | The head fits the body by both height and width. Neck front-back position, thickness, and tilt match, and no joints, gaps, cut edges, or color borders show from the front, back, or below | [Joining head and body](head-neck-join.md), [local texture touch-up](texture-touchup.md) |
| 3 | Inspect rough 3D neutral shape, chin, eyes, and pre-rig base retexture (optional Kanzashi) | Front/side/oblique views match proportions, chin-length ratio (H/W), facial volume, silhouette, and connections. Eye openings, spheres, images, and rotation centers are checked; optional pre-rig Kanzashi strand splitting and base retexturing (hair, face, eyes, upper body, lower body; or split into arms, clothes, legs/feet, shoes as needed) are finished. | [Repair/completion](mesh-repair-completion.md), [eyes](eye-modeling.md), [adjustment methods](adjustment-methods.md), [retexturing with Tripo](tripo-retexture.md), [Kanzashi](hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi), [AI instructions](ai-instructions.md) · [Three-quarter eye and jaw adjustments and full lens coverage](face-form.md) · [Optional mouth topology](mouth-topology.md) · [Build toon shading and tune normals before rigging](model-toon.md) |
| 4 | For a new humanoid, auto-rig an FBX with Tripo's VRM 1.0 skeleton, then adjust bones/topology/weights | Upload FBX is within 150 MB; received version and preservation against the source are checked. Bone reference pose, centers/axes, bending bands, faces, and weights correspond; required intermediate motion has no major collapse/stretch. | [Initial Tripo rig](tripo-autorig.md), [topology/weights](mesh-weight.md), [knees](knee-edge-placement.md), [hand topology/joints](hand-shape.md) |
| 5a | Adjust the finger rig and grip motion (optional nail modeling and nail design) | With `lida_hand_rig.py`, place palm-side `+Z` (`--z-toward palm`), joint axes, and weights; images of open → intermediate → grip → return show no crossing or backward bending. Only when needed, model/place nails with fingertip tracking (distal-phalanx nail-bed weights, no burial during bending, no mixed old nails) and add nail design (color, gloss, etc.). | [Hand joints, rolls, and weights](hand-rig.md), [hands & nails](hand-shape.md) |
| 5b | Adjust accessories, clothing, wings, and penetration | Accessory penetration/floating and hair/cloth penetration are listed; new penetration per part pair is accepted in both the neutral shape and required motion. | [Accessory fitting](accessory-fit.md), [penetration check](penetration-check.md), [clothes](skirt-hidden-modeling.md), [wings](wing-workflow.md) |
| 5c | Finish expressions, mouth, and eyelashes | In this stage, choose the expression level (default: standard expressions / VRM Perfect Sync with ARKit 52 / facial rig with full expressions / neutral face only), clear and snapshot the basic expressions first, then—only when selected—extend in small batches to ARKit 52 or the facial rig while accepting individual/combined/intermediate/return states. | [Expressions](expression-adjustment.md), [winks](wink-closure.md), [mouths](mouth-shapes.md), [eyes](eye-modeling.md) · [Compare clay, wire and custom toon](model-toon.md) |
| 6 | Repaint needed parts and finish final UVs, colors, and materials | If base retexturing finished in stage 3, repaint only parts modified by motion/expressions or needing extra polish (split into arms, clothes, legs/feet, shoes as needed); mesh/UV/image/material correspondence and colors/seams/stretching remain checkable after reopening. | [Retexturing with Tripo](tripo-retexture.md), [local texture touch-up](texture-touchup.md), [Accessory materials](accessory-materials.md), [UV/image/material handoff and adjustment](adjustment-methods.md) · [Refine the shader after expression review](model-toon.md) |
| 7 | Integrate and check saving/destination | Dependency versions and bone reference states agree; full body and reopened reproduction are checked. Submission images/video match the version. If the destination is untested, label it a handoff candidate only. | [Integration/saved versions/images](visual-handoff.md), [trial and error](trial-and-error.md) |

In stages 3–7, separate [mechanical checks, image comparison, motion review, and save/destination checks](mechanical-visual-review.md). Alongside relevant CLI results, assess front/side/oblique views from the same saved model, normal viewing distance, close-ups of the issue, and required intermediate/return motion. Reject candidates whose appearance worsens even if numbers improve.

Make small early export trials for mechanisms that may be lost. Blender appearance and reproduction in the destination need separate checks.
In stage 2b, do not generate the whole body as one model; place parts generated one by one on the same basis. For how to make part images, inspect received parts for orientation, missing faces, and left/right, and decide placement, see [generating and assembling parts](part-generation.md). To repaint color after the shape is settled, use [retexturing with Tripo](tripo-retexture.md) in stage 6, preparing one object and one material per group FBX with front and back reference images.
In stage 2c, settle the head size, the neck joint, shape, and tilt, the line from neck to shoulders, and missing head surfaces and the color of filled areas with [joining head and body](head-neck-join.md). Where something looks like a hole, dark square, or fragment, check [normals and face orientation](mesh-repair-completion.md#check-normals-and-face-orientation) before adding faces. For dirt, lines, or color differences in part of an image, go to [local texture touch-up](texture-touchup.md); for whether to recess the iris, see [choosing the iris shape](eye-modeling.md#choose-the-iris-shape-first-recessed-flat-or-bulging).
For missing surfaces, incorrect connections, or insufficient parts in stages 3–5, use [repair-method selection and construction](mesh-repair-completion.md). After changing faces, restore UV, material, normal, weight, expression, and dependent support-surface correspondence. Whenever Tripo part splitting, upper/lower retexture splitting, or head-to-neck swapping leaves open cut boundaries (waist, shoulder-to-arm-to-wrist, ankle/boots, or neck), always run [welding split-part seams and bend hollow audits](mesh-repair-completion.md#welding-split-part-seams-and-bend-hollow-audits-mandatory-pre--and-post-rig) before rigging (weld continuous seams while preserving UVs, or add overlap plus synced weights on intentional layer boundaries) and audit five bent-joint poses (waist, elbows, knees, ankles, and neck) after rigging for zero exposed cavities. For silver, gems, and fittings in stage 6, use [material diagnosis before repainting](accessory-materials.md).

Stages 5a–5c differ in review cameras, acceptance criteria, and dependent parts. Do not mix them in one pass; proceed as separate save and review units: **5a (fingers) → 5b (accessories, clothing, penetration) → 5c (expressions, mouth, eyelashes)**.

In stage 5b, when separately made crowns, armlets, wrist ornaments, or chokers must follow the head or body, use [fitting accessories](accessory-fit.md). A person decides the placement; gaps are measured against an outline enclosing the partner, and only the distance from the ring axis is corrected. Per-point projection and automatic placement solving broke shapes. Before looking by eye for hair, ribbons, or cloth passing through the body or accessories, list them with [find penetration by numbers and decide the repair](penetration-check.md). It counts only the crossing curves that can be seen from outside, suggests delete, cut, push out, or reroute per place, and compares before and after the repair. After fixing the hand shape in stage 5a, measure and place the finger joints, rolls, and weights with [hand joints, rolls, and weights from the shape](hand-rig.md) before re-fitting them by hand, and compare crossings, folds, and stretch in grips before and after.

In stage 4, after neutral shape and joint topology, follow [upload FBX → Tripo VRM 1.0 skeleton → preservation comparison → rig adjustment](tripo-autorig.md). Do not unconditionally regenerate a good rig. Receiving an initial skeleton differs from finishing a VRM.

Connect stage 2's [expression sheets/individual images](expression-sheets.md) to stage 5's local mouth, eyelid, and emotion keys. The sheet serves comparison; individual images and 3D models serve shape reference; one saved face mesh is the deformation target. For hair/feather motion, establish shape and basic deformation before [secondary motion and export](secondary-motion.md). When springs tilt back just from moving forward, use the section [use a Root bone as center](secondary-motion.md#when-chains-tilt-back-just-from-moving-forward-use-a-root-bone-as-center). After receiving the rig in stage 4, first decide whether [IK/FK switching](ik-fk-switch.md) is needed. For video rendered and finished in Blender where sleeves, hakama, or skirts must follow large movements, use [cloth simulation](cloth-simulation.md).

Use the [wing workflow from references through support body, feather rows, and movement](wing-workflow.md). Before placing many feathers, inspect support-body thickness/joints with feathers hidden, and the attachment surfaces and intermediate motion of a few feathers.

Use the [hand workflow from references through nails and motion](hand-shape.md). Inspect open-hand proportions/thickness, knuckle arrangement, and thumb/web connections from stage 3; do not postpone them until after shape is supposedly fixed.

Use the [hair workflow for references, strands, roots, materials, and secondary motion](hair-workflow.md). First test total length, width/thickness, roots/tips, and face/arm passages with a few strands, then expand. Do not hide structural deficits with color/gloss; add secondary motion after basic deformation is stable. When generated hair is one connected mesh, add the step [split it into strands with Kanzashi](hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi) after splitting head and hair and before retexturing.

If feather names and regions are unclear, map numbers from the [primary/secondary/tertiary and covert layout](wing-feather-terms.md) onto the art. General bird structure does not prescribe mandatory counts or row numbers for a fantasy wing.

For mottled stage-6 shading, use [AO diagnosis and UV separation for added hair](adjustment-methods.md). In stage 7, check [actual VRM re-import and specified motion](visual-handoff.md), then hand off the [provisional completion boundary](quality-goals.md) and remaining work.

If color, shading, gloss, outline, or transparency changes between destinations in stages 6–7, use [destination appearance adjustment](cross-engine-look.md). Separate common-source problems from rendering differences for dark mouth interiors or feather edges; manage cross-shot reference images and material presets there too.

Final cloth finishing branches by destination. For final Blender images, finish its physical appearance there. For an engine handoff, the local goal is shape assets, corresponding controls, and integration conditions; inspect completed tension, motion, and contact in the destination.

## Where to use the bundled tools

Use [model tools](model-tools.md) for upload-FBX format/size, stage-4 skeleton/humanoid mapping and named meshes, and topology/UV/weight/key checks in stages 3–5. Compare before/after changes or the stage-7 saved version item by item. Judge shapes, roots, and joints through images and motion. If only weight sums are wrong, use normalization limited to a copy. For eyes, follow the [sphere/iris/line-layer/gaze workflow](eye-modeling.md). Use [lida_accessory_fit.py](accessory-fit.md) to measure and fit accessory penetration and floating. Use [lida_penetration_check.py](penetration-check.md) to list hair or cloth penetration and get repair suggestions. Check exported VRM settings, split hard ornaments, shape keys between values and in combination, review media against the saved version, and references before clean-up with the five tools in [check by script what is easy to miss](automated-checks.md).

## What to give the AI at each stage

- Confirmed input version, target art, and neutral shape.
- Views, poses, and close-ups that expose the issue.
- Changing parts, fixed forms, connection boundaries, related clothes/ornaments.
- Motions under matching conditions and exit conditions.

Beyond “natural” or “round,” show which silhouette, thickness, or motion is required on the image. [Visual handoff](visual-handoff.md) and [AI instructions](ai-instructions.md) provide requests.

## Checks that reduce rework

1. Do not try to fix steps/indentations already present in neutral shape through weights alone.
2. Align bending regions and weight transitions rather than merely adding points/faces.
3. After topology changes, check keys, UVs, clothing, and ornament correspondence.
4. Integrate accepted deltas with dependencies; do not mix in old bones or nails.
5. Record local improvement, visual selection, full-body integration, and destination checks separately.

Identify diagrams as targets, problems, design proposals, or actual comparisons. Dashed placement proposals and unmet examples must not become supposedly finished structures.

## About Lida's examples

Dimensions, angles, and point counts were tried for this body and use. Re-establish them from landmarks and movement for another character rather than copying them as defaults.

Appearance choices for face, hair, and clothing are in [Lida's design/preferences](lida-design.md). Use the stage chapters for technical verification.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
