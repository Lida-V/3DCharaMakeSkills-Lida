# Mouth poses and jaw motion

[Dental sections and the visible arc](dental-build.md)

For integrated keyed teeth, use the [r4 reference check](expression-adjustment.md) before attempting new construction. The jaw bone instructions apply when building new mouth motion. For lip profiles, call `lip_profile_audit` from [the facial builder](../../scripts/lida_facial_builder.py) with matching world coordinates in metres (Z up, front along −Y) and ordered outer, crest and inner indices for each section. Inspect intermediate shapes and rendered lip thickness.

[Optional mouth mesh simplification](mouth-topology.md)

[日本語 / Japanese](../mouth-shapes.md)

## Measure the aperture and visible dental curve separately in 8-1B and 8-1C

- Save neutral. Match yaw, pitch, roll, scale and expression phase before comparing. Do not transfer distortions from generated footage.
- Sweep both ways through 0/25/50/75/100% of a smile. Use the full inner lip boundary including teeth and tongue. Normalize its width and height by face width in that view. Measure tooth exposure and visible arc separately. Track lower lip to chin distance and the timing of jaw arrest.
- Trace the visible lower edge of upper teeth end to end. Check sections, depth and lip overlap for white blocks, gaps or kinks before shading. Keep upper teeth head-bound and lower teeth jaw-bound. Use part masks to distinguish brief lower incisor exposure from tongue or lip highlights.
- Match approved cheek-to-chin line weight. Toggle only the under-chin accent and check for gaps, doubled lines and neck leakage. Synchronize corrections off/on at both profiles, obliques, high and low angles. Reopen the saved model, check every frame for contacts and inversions, and play the full orbit before delivery.

## Verify the lip gradient

Keep both corners, mouth width and opening geometry unchanged during pigment edits. Reopen the file and compare neutral, smiling, open and rounded mouths from front and oblique views at matching scale. Include intermediate and full poses. The central tint must blend into the skin, spare the corners, cavity, teeth and tongue, and keep the closed seam readable.

## Drive opening with a jaw bone

Isolate the lower teeth, then check how the lower lip covers them in the normal render. Record unwanted exposure at rest and intended visibility when open separately. Align the arch and jaw rotation while preserving rigid attachment. Inspect the rear ends from oblique views.

### Chin correction and opening checks

1. Save the approved closed front view. At zero correction compare tip height and contour width on both sides in the same projection. Use a separate smooth camera pitch corrector for sharpness seen from above or below. Verify zero residual on return to front and independence from yaw. Record onset, full effect, camera and runtime.
2. Track width, aperture, vertical and depth travel of the chin and both lip sections through opening and return. Separate bone angle, skin weights and mouth shapes if the chin stops early, drops too far or bulges below the lip. Set travel per character. Retract a projecting lower lip as a section while preserving relief, profile, width and the soft central gradient. Check pointed lips from above and chin shape from below separately.
3. Include intermediate and near-maximum samples in oral floor to skin, teeth, lip and tongue checks. Identify both dental arches, then inspect oblique exposure of posterior teeth and arch ends in normal shading from above and below. Passing intersection tests alone is insufficient.
4. Record observed intervals in generated reference footage separately. Decode and inspect production video with matching front, both 90° profiles, high and low views (e.g. ±35°) and continuous rotation. Toggle chin correction alone through return to front for closed and open poses. Reopen and compare vertices with the inspection viewer. Supply a lightweight remote copy.

For every animated mouth, build a jaw bone under the head at the hinge in 8-1B. Keep upper teeth fixed to the head, lower teeth rigid on the jaw, lower lip and chin following, tongue supported. Subtract the skeletal motion from corrective shapes. Inspect isolated bone motion, isolated correctives, their combination and return, using [the mandatory report](eye-modeling.md). Bake only a copy for morph-only delivery. A fixed jaw is a control comparison. Rest-only and preserve-only inspections do not create new animation. Add individual lip controls in 8-2 after basic pose approval.

### Build and review an opening

1. Record the outer edge, crest and inner edge of both lips on the left, center and right in the rest pose. Carry motion across each section to keep thickness and corners. Keep fixed-jaw masks specific to that mode. Compare sections even when topology is locked.
2. When needed, separate a round opening (`wideOpen`) and a shout (`shout`). Keep the first pose. Widen the shout along the cheek by sampling lip and outer-face depth at matching heights. If the far corner folds, remove the local dent and smooth the arc from upper to lower lip. To restrain an excessive opening, retain lateral tension while easing the lower face, teeth and tongue toward a speech pose.
3. Give each dental arch thickness. Rest the tongue inside the lower arch. For `tongueOut`, inspect opening, clearance, passage over the teeth and descent of the tip. Measure projection from the upper lip. Tune width, roundness, color and material outline assignment separately.
4. Match time and camera across face and detail views. Exercise the motion both ways in quarter steps. Check both obliques, profiles, high and low views for cheek contour, far corner, teeth and tongue. Reject visual distortion even when intersection and flip checks pass. Discard artifacts in generated footage.
5. Check pauses, lip seals, vowel transitions and coordination with eyes, brows and cheeks in dialogue. Match timestamps to audio duration. Verify exported drivers and avoid repeating baked corrections. Report gaze rotation, face shapes, head and hair bones, and facial controls independently.

### Scope of the fixed-jaw procedure below

Apply the fixed-jaw constraints only when that mode is selected.

Use this procedure to preserve the face/jaw shape and create mouth shapes only around the mouth. If choosing jaw-driven motion, define its preservation conditions separately. See [expression meshes](expression-adjustment.md) for eyes/emotions and [adjustment methods](adjustment-methods.md) for displacement instructions.

When the Basis, tongue, or lower-teeth position needs diagnosis, read [mouth-interior and expression feedback](generation-feedback.md). Check the neutral form and key dependencies while preserving the agreed fixed-jaw conditions.

## Materials to prepare

If mouth images are missing, put [expression sheets and individual images](expression-sheets.md) into the initial plan and make required mouth shapes from the same closed-mouth neutral face. Reuse good existing images, reference models, and keys.

- Accepted closed-mouth neutral face and あ・い・う・え・お (a, i, u, e, o) images made from it.
- Front and oblique/side images that reveal lip projection.
- Tripo reference models for closed mouth and each vowel. These are shape references, not finished animation.
- Baseline mesh and a diagram marking jaw bone, jaw outline, and mouth edit region.
- Positions and visibility conditions for teeth, tongue, and mouth interior, if present.

## Procedure

![Original schematic: move only the mouth region on one baseline mesh while fixing the jaw and excluded areas](../../assets/face-key-locality.png)

Use each Tripo model as a shape reference; do not transfer its vertex indices or whole-face delta. In the shared Japanese diagram, **blue** is the moving mouth region, **orange** the band fading displacement to zero, and **gray** the fixed boundary/jaw. Row count and mouth shapes are illustrative, not a finished production mesh. Specify affected and fixed regions separately for [eye/emotion keys](expression-adjustment.md) too.

1. First check the neutral face's width, roundness, nose, and jaw.
2. Align reference models to the same orientation/scale and compare mouth width, opening, and projection.
3. Make mouth keys on one baseline face; do not replace the whole head with a reference.
4. Limit changes to lips, corners, opening, and necessary inner-mouth areas.
5. Smoothly weaken displacement outward, reaching zero at the boundary and beyond.
6. Verify zero jaw-bone rotation/translation and zero displacement of jaw-outline and outside-mouth vertices.
7. Compare individual keys, intermediate values, and combinations in **1:1 full-scale, uncropped macros** (front across all vowels, oblique, and 90° profile), then save/reopen.

## Concrete adjustments

- Parameterize width, vertical opening, and depth projection independently. A front view cannot establish depth.
- Move lip rims and neighboring faces continuously instead of pulling mouth corners as isolated points: include auxiliary crease/bevel vertices and painted second-row corner tips in the parametric target curve so uncontrolled bevel points do not form a sawtooth rim or leave pink horizontal marks beside narrowed mouths (see the [mouth-rim smoothing and two-stage pocket schematic](../../assets/mouth-rim-smoothing.png)).
- Avoid `sin(π/2·s)` width-narrowing profiles (whose zero slope at the corner locally compresses skin right outside the corner into vertical pinch creases) and $\sqrt{r}$ tip profiles (whose infinite slope creates sharp corner horns). Convolve a uniform linear width scale plus smooth outer decay with a Gaussian kernel, paired with $(1 - s^2)^p$ oval opening curves.
- When fairing surrounding cheek and upper-chin skin, first-order Laplacian smoothing ($\Delta u = 0$, membrane interpolation) kinks gradients across the boundary curve and leaves tent-like creases on coarse meshes. Solve a cotangent-Laplacian thin-plate spline / biharmonic system ($(L^T L + \varepsilon L) u = 0$) driven by the **exact final rim displacement** after all corner adjustments so displacement decays with $C^1$ continuity.
- **Smooth polygonal lip rims and verify separate upper/lower teeth meshes**: Applying binary lip shifts to a coarse mouth rim turns curved vowels into trapezoidal or polygonal mouths. Subdivide only the mouth-rim neighborhood (e.g., two edge-midpoint passes preserving UVs and skin weights) paired with local Taubin smoothing, and restrict strict upper/lower lip splitting toward the center while tapering toward the mouth corners along a smooth bell-shaped curve (converging slope and opening to zero at the corners) for rounded U-shaped curves without boxy or diamond steps. When building separate arched upper/lower teeth meshes inside the cavity, avoid shallow front-only strips, short stubs, or overly deep, pinched arcs; build the base upper and lower teeth meshes themselves at a **full-arch width (reaching near the mouth corners along a gentle elliptical arch matching lip curvature) and full enough vertical height** so both dental arches stay continuous and clearly visible during wide openings, shouts, and oblique angles without trimming the base mesh small, tapering thickness and base-height toward rear molars inside cavity depth (placing lower teeth safely behind the measured chin-hollow surface right under the lower lip rather than relative to the lip tip alone), and verify across front, left/right 45° oblique, profile, and low-angle views: (1) complete concealment behind closed lips and chin in `Basis` (zero protrusion), (2) continuous visible segments matching the intended exposure on `aa`/`ih`/`ee`/open smile/wide openings (never looking empty or cut short), while achieving subtler normal speech peeks or `ou`/`oh` concealment via shape keys or dedicated teeth bone offsets rather than shrinking the base mesh—with zero cheek poke-through, (3) non-scripted `AVERAGE` drivers (never `SCRIPTED`) linking head shape keys to separate teeth, eyelash, and eyeball shape keys so Blender viewport edits stay synchronized, and (4) dilated UV seam painting (`1–3 px`) on tongue and rear cavity walls to eliminate vertical blue/gray seam lines (see the [five-pillar audit schematic](../../assets/eyelid-closure-audit.png)).
- When unzipping painted corner grooves and building an inner pocket, follow actual UV seams and anatomical groove edges (removing orphaned `wire_edges` afterward) and build a **two-stage inner pocket**: a front lip-return band using the skin/lip material (inheriting loop UVs) plus a rear dark cavity wall. During openings, tuck the central first bevel behind the lip and retract the rear wall slightly wider than the open half-width at a shallow dome angle (sharing part of the lateral shift across the inner return row) to prevent both exposed corner crescents and two-tone toon vertical shade lines while maintaining clearance behind outer cheek skin.
- **Remove painted mouth lines and let closed-mouth shading form the line**: In the same version where you cut the mouth open, repaint any mouth-seam line or corner stroke baked into the face texture (including leftover reddish-brown crease smudges along the lower-lip roll and outer corners) with nearby skin/lip color (see [partial texture touch-up](texture-touchup.md#3-paint-with-local-colors)). Do not split inner oral cavity colors from outer lips with a flat front-back (`Y`) cutoff alone, as backward-curving mouth corners get stained with dark cavity color; conversely, because the rear cavity wall also faces forward toward the camera (`-Y`), filtering solely by face normal drops the blue back wall. Guard only front-side warm skin/lip faces so they are isolated from cavity masking, dilation, and cross-boundary blurring (temporarily replacing cavity pixels with lip skin color in the blur source buffer), recover all inner cavity faces via a width-curved depth cutoff plus cool-hue checks, and verify both zero face-centroid dark stains on forward-facing outer lip faces and zero leftover blue cavity faces. Once painted lines are removed, shape a subtle closed-mouth lip-seam groove (shallow `+Y` indentation), slight upper-lip overhang step, and lip-return fold in `Basis` so that **3D shading (lighting, toon shadow, and inner darkness)** forms the closed mouth line, and audit/compare base-color-only renders (zero brown/blue smudges) against shaded/toon renders from front, oblique, and side views to confirm sufficient closed-mouth seam shadow contrast.
- For a different face size, compare proportions to mouth half-width rather than copying millimeter values.
- Extend the outer fade band far enough onto the chin, keep tongue drop scaled to the lower-lip opening so it rests near the cavity floor instead of floating, and avoid excessive backward lower-lip pullback so chin transitions stay natural (without leaking into cheeks, nose, eyes, or neck).
- Inspect inner lips and boundaries with teeth/tongue. A correct opening outline can still contain intersecting inner faces.
- If the target cannot be reached with a fixed jaw, show the difficult area in comparisons instead of silently loosening preservation conditions.

## Dental placement by expression

Read the approved references from the front and both oblique views. Distinguish enamel from lip highlights using occlusion and the other views. Map the following anime examples to the actual keys and requested expressions. Respect toothless designs and intentional asymmetry.

| Goal | Example | Target |
|---|---|---|
| Lower | happy | Hide the upper incisors. Trace the lower lip with a narrow white arc turning gently up at the back without spikes. |
| Upper | aa | Show a wide continuous upper band under the lip, with tongue and cavity below. Tuck the lower arch away. |
| Both | smileOpen | Keep the lower band thinner and retain a visible cavity gap. Inspect the posterior turn from both sides. |
| Closed smile | grin | Overlap the projected edges slightly, with the lower arch behind the upper and no physical intersection. |
| Hidden | winkSmile, ou, oh | Expose the tongue and cavity while hiding both arches. Conceal teeth and tongue at rest. |

For a stylized character with sparse references, try upper on aa, both on ih/ee, hidden on ou/oh and a lower arc for an open smile. Start with an upper band about one fifth or a lower band one to two tenths of the central aperture height. Prefer measurements from matching reference angles and compare both lateral ends.

1. Record the approved lips, corners, jaw contour, face keys, UVs and weights. Measure sections at the center, both canines and both ends in each pose. Measure clearance to the inner lips, palate, chin hollow, cheeks and tongue in this character's units.
2. Build separate closed arches. Round each section from front through incisal edge to back and root. Sweep the sections inwards around the corners, taper and cap the ends. Adjust center and side heights, depth and root reach independently. If a gap opens above or below the roots, raycast towards the palate or cavity floor and extend within measured clearance.
3. Advance teeth without changing the approved lips. Check for tongue occlusion. Use temporary ID colors to distinguish both arches and tongue. Restore the materials and check enamel continuity, highlights and tongue contrast against the reference.
4. For fixed jaws, link matching dental and tongue keys with non-scripted AVERAGE drivers. For jaw rigs, bind upper to head and lower to jaw and correct only residual motion with keys. Normalize crossfades and test the intended combinations.
5. Compare full-face and mouth crops from the front, both oblique angles, side, above and below at rest, intermediate and full values. Check exposure, gaps, floating roots and closed-mouth leakage. Save new keys at zero. Reopen Blender and GLB/VRM files, check default weights, individual expressions, VRM binds, reset and the target toon view.

### Blender helper

Import [lida_dental_arch.py](../../scripts/lida_dental_arch.py) from a Blender working copy. Use edge_heights and sweep on existing arches, create_arch only for new ones. In a shared mouth frame use X across, +Y back, +Z up. Keep origin, units and section count constant. Measure dimensions on the subject.

~~~python
import lida_dental_arch as dental  # add the skill scripts directory to sys.path first

# rows maps Basis and existing face key names to measured values in the mouth frame.
profiles = {"upper": {}, "lower": {}}
for key, row in rows.items():
    z = dental.edge_heights(row["top"], row["bottom"], row["show"],
                            inset=row["inset"], **row.get("fractions", {}))
    for side, edge in zip(("upper", "lower"), z):
        profiles[side][key] = dict(row[side], edge_z=edge)
upper, lower = [dental.create_arch("Teeth_" + side, side, profiles[side],
                face, enamel, to_local=mouth_to_face) for side in profiles]
# Bind the head/jaw as appropriate. Evaluate the actual rig before publishing.
result = dental.sweep(face, upper, lower, [k for k in rows if k != "Basis"],
                      tongue=tongue, steps=10)
if result["hits"]:
    raise ValueError(result["hits"][:3])
~~~

Supply face, enamel, an optional tongue object (None if absent), and a mouth_to_face point transform in the working script. For each row provide top and bottom opening Z, show (hidden, upper, lower, both, grin), measured inset, and upper and lower profile dictionaries. Required profile lengths are half_width, rise (end minus center), front_y, sweep (rear depth), height and thickness. Optional rear_lift raises the return. fractions adjusts central exposure as a fraction of the opening. Treat these as starting positions and refine per pose. Keep Basis hidden.

The helper creates new meshes parented to the face. Set the actual rig binding before export and exclude superseded test pieces. sweep tests world-space surface intersections between separate meshes driven by the face, on pairwise linear transitions. For bone-driven motion, apply each pose and call intersections on the evaluated meshes instead. Check visibility, containment, rigging and exported appearance separately.

## Combinations and pitfalls

- Independently generated heads differ in vertex count/order, nose, jaw, etc.; do not transfer deltas by matching indices.
- Confirm key 0 returns to the neutral face. Do not mix different neutral faces among vowels.
- In addition to 25, 50, 75, and 100% opening, test vowel blends such as 50:50 and 70:30.
- This production limited total vowel input to 1. Sums above 1 folded corners, so output used the same rule.
- That rule is not universal; choose it for the actual keys and software's additive behavior.
- First test whether existing mouth/smile keys provide an open-mouth smile. Add references only where needed.
- When combining emotion presets with vowel lip-sync in VRM 1.0, set `overrideMouth = "blend"` on wide-open emotions (`happy`, `surprised`) to prevent double-opening, while keeping `overrideMouth = "none"` on closed-mouth emotions (`angry`, `sad`, `relaxed`). If closed frowns narrow mouth width, document lip-sync weight caps or override rules so stacking `100%` narrow vowels (`ou`, `oh`) does not over-compress width.
- A generated head may hold a coarse box inside the mouth (ceiling, floor, back wall) and lumps for teeth and tongue. A mouth pocket you build stays hidden behind the box's back wall. Render the open mouth color-coded by material, check that what you see is your own part, and remove the box and the tooth and tongue lumps. Generated teeth have chipped edges and stick forward, so do not show them; build the teeth you show (small fangs, for example) and move them with the upper lip (fixed to the head, their roots float when the lip rises).

## Variation: local edge subdivision preserving UVs/lip lines with expression bones

Use this optional procedure when you need wider openings or free-form performance beyond a fixed jaw while preserving existing mesh, UV, lip-line, and shape-key assets. Nearest-point projection from externally generated 3D vowel shapes tends to tear or shrink lip rims without fixing the side-view silhouette, and cutting out the mouth region for full concentric-quad retopology incurs high alignment cost against existing UVs, lip outlines, and shape keys. Instead, combine the following three non-destructive steps.

1. **Two-stage local edge-midpoint subdivision (no topology replacement)**
   - Symmetrically select spatial edges around the mouth (stage 1) and immediately adjacent to the lip rim (stage 2). To prevent T-junctions, triangulate quads bordering split edges along their shorter diagonal before inserting edge midpoints.
   - Linearly interpolate coordinates, all shape keys, UVs, custom split normals, vertex groups (head/neck weights, outline masks, etc.), and inner-lip attributes for every new vertex. After rebuilding, reconnect drivers on other meshes (oral cavity, eyelashes, etc.) that reference face shape keys.
   - Smoothly reclaim any neck-bone weight that leaked into the mouth area back onto the head bone to avoid asymmetric deformation.
2. **Expression-bone rig and non-interfering weights**
   - In the example setup, bones under the head bone were 1 jaw, 3 upper-lip (center/left/right), and 2 mouth-corner (left/right) bones (optionally 6 independent brow bones), and under the jaw bone were 3 lower-lip (center/left/right) and 1 tongue bone (adjust bone counts to fit the production).
   - **Non-adhesion separation of upper and lower lips**: classify upper-lip vs. lower-lip vertices strictly from vertical displacement signs of open-mouth keys (such as `a`/`o`) and topological adjacency, then apply Laplacian weight smoothing strictly within each side so moving the upper lip produces zero pull on the lower lip.
   - **UV-seam split prevention and sum preservation**: assign identical weights to colocated duplicate vertices (UV-seam clusters) and strictly preserve `head + sum(expression bones) == original head weight`. Fix expression weights to 0 along the neck seam and lower jaw boundary.
   - **Inner-mouth (teeth/tongue) weight separation**: assign upper teeth = 100% head, lower teeth = 100% jaw, and tongue = root (blended head/jaw) to tip (primarily tongue bone) so inner-mouth parts follow as cohesive units rather than poking through lips or cheeks (avoid per-vertex transfer to separate shapes).
3. **C² rim smoothing, rounded-mouth shaping, and opening role split**
   - Keeping `Basis` unchanged, apply left-right mirror symmetrization and 1D volume-preserving Taubin smoothing to mouth shape-key displacements on the lip rim only, then harmonically diffuse the delta into surrounding skin to avoid cheek creases or overshoot.
   - For rounded vowels (`u`, `o`, etc.), blend-project only the innermost boundary loop between face skin and oral-cavity material onto an ellipse and harmonically diffuse outward to remove D-shaped flattening or polygonal corners.
   - Avoid elongating the face through excessive jaw rotation; combine modest jaw rotation with lower-lip sliding along the jaw for vertical openings (`a`, `o`, open smile). In strict 90° profile, maintain upper-lip lead (upper lip forward of lower lip) except in intentional poses such as a pout. When opening the mouth via shape keys as well, deform from the lower-lip tip through the chin tip under a **single continuous C² curve** (retracting the lower-lip edge cleanly along with `35–40%` downward chin follow-through) rather than clipping the falloff above the chin—eliminating stepped chin bulges in 90° profile and high-contrast raking-light clay views (see [split-seam weld & chin-profile diagram](../../assets/part-seam-weld-audit.png)).

**Checks and cautions**

- Verify: zero coordinate delta outside the subdivided zone; preserved UVs, lip lines, and rest faces; zero new non-manifold edges or T-junctions; zero weight difference within UV-seam clusters; zero neck-boundary shift under jaw rotation; zero lower-lip pull when moving the upper lip; reduced 2D lip-rim corner angles; **smooth rounded vowel arches/ellipses (`aa`, `ih`, `ou`, `ee`, `oh`, `surprised`) in 1:1 full-scale, uncropped front macros (zero flat horizontal boxy/trapezoidal lips or sharp corners, verified alongside 90° side-profile upper-lip lead and zero chin step)**; zero oral penetration across front, oblique, and 90° side views (including gray background); and pure-bone free acting with all shape keys at 0.
- Forbid `SCRIPTED` drivers and use only safe built-in drivers. If view-correction keys exist, zero them during standard evaluation so raw 3D geometry defects are inspected first.
- For full 4-layer non-destructive facial and hair rigs (master controls, hair sway, nose, 3-segment tongue, independent teeth), C² cheek-to-jaw weight smoothing, and normalized facial animation avoiding double-stacked mouth keys, see [non-destructive facial rig and facial animation (the Elyse example)](expression-adjustment.md#advanced-non-destructive-facial-rig-dedicated-bones-and-facial-animation-the-elyse-example) and the [facial rig & animation diagram](../../assets/facial-rig-animation.png).

## Play the vowel transitions in the exported VRM

1. Frame the whole face first. Keep camera, lighting and scale fixed and place neutral beside **ou** and **oh** at half and full strength. From the front compare cheek width and the nose-to-chin distance. From both three-quarter views check the near cheek and any hollow beside the lip corner. In profile follow the line from the lips to the chin. If the cheek pulls inward, mark the moving lip edge and the cheek to hold on the neutral mesh, then taper the displacement beyond the corner. Next compare close-ups of all five vowels from the front. If **ih** and **ee** look alike, compare the central opening height. For **ou** and **oh**, compare width and height separately. If a rounded mouth has pointed tips, follow both lip edges through each corner into the cheek. Panel 1 shows example front silhouettes in burgundy against a dashed horizontal guide. Check the lips and chin again from the side and at three quarters. [Vowel contours and playback diagram](../../assets/vowel-playback.png)
2. Reopen the exported VRM. Drive its presets from neutral through **aa → ih → ou → ee → oh**, then back to neutral. Panel 2 shows the first transition with both vowels at 50%. Watch for floating teeth during the blend, folds at the corners and a gap after release. A Studio control marked “キー直読” drives the raw mesh targets directly. Check the VRM preset bindings when this label appears.
3. If the face and both dental arches use separate morphs, replace the node names below with their exact names in the exported file. The report checks for an in-range target with a positive weight on each requested node for each vowel. For bone-driven teeth, specify only the nodes driven by morphs. Play the result to judge the shapes.

```sh
python scripts/lida_vrm_check.py check --input avatar.vrm --report mouth-check.json --mouth-node Face UpperTeeth LowerTeeth
```

## First request

> Create mouth-only shape keys on the closed-mouth baseline from the vowel reference models. Do not rotate/translate the jaw bone. Preserve jaw outline, cheeks, nose, eyes, neck, and everything outside the mouth. Adjust lip rims, neighboring faces, and mouth interior continuously; state width, opening, depth, and fade range. Compare individual keys, intermediate values, vowel blends, and return after saving. State the input-sum rule. Repaint any baked mouth line with local skin/lip color in the same version, and compare base-color-only and shaded renders so the closed mouth line reads naturally through geometric shadow.

## Verified scope

The production demonstrated local mouth-key creation with jaw/outside-mouth fixation and checked the specified deformation conditions. This alone did not approve tooth roots, tongue, every expression combination, whole-body attachment, VRM, or in-game appearance. Fix the baseline-face version before making expressions. See [process dependencies](process-index.md) and [Lida-specific design](lida-design.md).

The local-subdivision and expression-bone variation was verified on one separate anime-style humanoid production (Blender 5.3, rigged authoring data in both toon and standard PBR variants) through automated audits (topology, UVs, weights, and driver health) and visual inspection of multi-angle comparison sheets and motion videos. Final rendering and expression behavior in external viewers after VRM 1.0 export, general reuse on other base bodies or topologies (extreme low-poly or non-anime), and simultaneous use with VRM SpringBone physics were not verified.
