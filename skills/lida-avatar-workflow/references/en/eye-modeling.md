# Build eyeballs, pupils, and gaze

8-1B / 8-1C　[Cheek motion and camera correction](camera-review.md)　Isolate puff in 8-1B. Compare the extra layer with the same eye correction in 8-1C.

## Separate eyelid, socket and lash defects

Before building expressions check the aperture for branching or overlapping edges. Restore a continuous rim before moving the eyeball. Preserve bangs and original lash references. Match the lining to the sclera and check sockets, depth and material contrast with [eye-audit](model-tools.md). Test gaze and blink independently and together, including intermediate values. Match the approved closed arcs for normal and smiling eyes without adding jaw motion.

Distinguish the tip of the lash stroke, the edge of the sclera and the fading lower line. Preserve the tear duct when shown. For a lump near the far corner, hide bangs, crease, upper lashes and lower lashes in sequence at fixed gaze. Inspect lash depth toward the temple and lid opening independently. Recheck normals at half blink, smiling closure and low angles on the exported model.

[日本語 / Japanese](../eye-modeling.md)

Use the [angle and iris diagram](face-form.md) to distinguish lid occlusion from iris dropout.


Build spherical geometry, image design, lids, and rotation centers together. Go beyond the neutral front view: prepare areas newly revealed by surprise, intermediate blinks, and gaze changes.

See [expression adjustment](expression-adjustment.md) for closure bands and fixed brows, [visual handoff](visual-handoff.md) for saved-file/export comparisons, and [Lida's design](lida-design.md) for appearance preferences.

## Check the neutral socket before view correction

First resolve eye-corner steps. Register [eye-base], a continuous orbit pairing clay with separate sclera, iris and socket-wall colors. Hide hair, accessories and lashes, disable view correction and use the neutral open pose. Check both profiles and obliques for a ledge into the lower lid, exposed walls and outer-corner continuity. Stop before view correction if a step remains. Apply regardless of convex-eye settings in 4-2 and recheck in 8-1A and 8-1C. Blend the opening, wall and globe while preserving the frontal design. In inspection or preservation mode report defects without editing. Recess metrics and matching colors cannot establish continuity. Record model_sha256, video_sha256, yaw (degrees per frame across both profiles through front, steps up to 6 degrees), L90 and R90 observations in face_review.eye_base. Set view_disabled, hair_off, clay, wall_id and step_free to true only when verified.

## Check eyelid contact and rendering

In 8-1A prepare review footage after [eye-base]. Configure optional external footage only here. Look for completed or pending jobs first. Generate one clip only after approval of the destination, images and cost. Reuse it from 8-1B onward. In 8-1C reopen the integrated model and repeat the local tests.

1. Register a separate [eye-lids] video synchronized with every corrected [eye-orbit] frame. Hide hair and ornaments. Pair normal lashes above with a lash-free ID pass below using distinct colors for upper lid, lower lid, socket wall, sclera and iris. Keep the master materials intact. Verify detection on an open eye. Include half closure, both eyes shut and each wink. Count leaks only in the closed eye.
2. Check evaluated nonadjacent triangles every frame for lid, wall, skin, lash and eye-layer intersections. Separate shared edges and normal contact from penetration using signed gaps, triangle interiors and visible leaks. Avoid changing closure based on rounding alone. Adjust the closing keys and walls only as needed. Do not transfer one example's clearance to other models.
3. Review both obliques, profiles and high and low views at full speed and frame by frame at native size. Check jagged edges, steps, overshoot, double lines, floating creases and clipped lash tips. Preserve the design's taper and thickness. Record side, time, angle and before/after evidence for defects.
4. Include the face, sockets, both eyes, upper lashes, highlights, shadows and corneas in eye-audit. Reopen the model. Verify the sclera image contributes to the output color and the highlight mask feeds alpha and affects its edge. Disconnected images and constant opacity are insufficient. Check colors and iris position against the artwork.
5. Separate downward lash tilt from inward or backward faces. Compare highlights and shadows at matching projected points. Cast rays from highlight samples toward the camera every frame. Record samples hidden by skin or eye separately. Check exposed points for a shadow in front. Do not flip lashes or float highlights merely to change the diagnostic count.

### Studio evidence

- Record stage, model_sha256, video_sha256 ([eye-lids]), sides.L and sides.R (character sides) in face_review.eye_detail. Set synced, hair_off, lashes_off_id, lid_wall_id, line_reviewed and colors_checked to true only after verifying synchronization, visibility, lid and wall colors, contours and reference colors.
- Each side needs eye, lash, glint (object names from the audit), sclera (material name), mask_verified, line_review, normal_review, depth_review, line_defects (remaining count), paired_rays (matched samples), min_shadow_gap_mm (positive when highlight is in front) and frames.
- Each row of frames is [zero-based frame, side closure from 0 to 1, actual crossings, leaked pixels, inward faces, backward faces, exposed highlight samples, exposed samples behind shadow, visible sclera/iris/wall pixels]. Match the video in order and length. The larger closure must match eye_orbit.samples. Include fully shut eyes and winks at 1 with the other eye at 0. In neutral or preserve mode document untested motion without creating new animation.
- Submit the unchanged eye-audit JSON and actual exit code in audit_evidence. Only in 8-1A and 8-1C may exit 2 solely from downward tilt (eyelash_inverted_normals) or global depth extrema (highlight_behind_shadow) be resolved by these measurements. Missing evidence, crossings, leaks, bad lines, reversed faces, occlusion or other warnings block completion. Repeat after corrections under matching conditions. User approval and target playback are separate checks.

## Inspect view-dependent eye deformation in a continuous orbit

In 8-1A and again after integration in 8-1C, reopen the same saved model and render both local videos. Present the moving comparison first. External references, frontal clips or five stills cannot replace it. Keep 8-1B focused on the jaw, mouth and chewing puff and retain 8-2.

- [eye-orbit] pairs correction off and on with all hair and accessories hidden. Sweep continuously between profiles through both 45° views and a level frontal crossing. Include low and high angles on the return. Never hold or reset to front on an expression change. Match scale, light and poses. Keep gaze head-relative. Show open, half and closed eyes at oblique angles and wink on both sides.
- [eye-orbit-hair] pairs the corrected hair-off and hair-on views in sync. Protect hair and, in 8-1A, the mouth and jaw. Preserve globe shape. Drive local lid and lash correction smoothly from head-relative camera direction and release it at level front. Camera motion alone cannot establish deformation.
- Play through and step frames to inspect the far eye, inner corners, lash lift, iris, lower lid clipping, double lines at closure and jumps. Hold findings for review with time and angle. In rest-only or preservation reviews, do not add movement. Document the existing state and any missing correction in the same sweep.
- Register distinct clips with the labels above. Include model_sha256, videos (label to SHA256), fps, matched and reviewed (true after synchronized playback review), review observations and samples in face_review.eye_orbit. Use one row per frame in order [yaw degrees, elevation degrees, closure 0–1, max eye-region vertex change in mm between matching off/on poses, max hair leakage in mm]. Measure evaluated vertices in head space. Verify frame count and fps with ffprobe. Use steps up to 6° per frame, within 3° of both profiles, both 45° views and front, and at least 10° above and below. Limit hair leakage and level frontal residual to 0.001 mm.

## Required eye and jaw review

At 4-2 protect the lashes and bangs while shaping the socket and eye. Rebuild separate lashes as needed in 8-1 and verify lid tracking. At 4-2, 8-1 and 8-2 reopen the same model and inspect eyebrows, eye corners, iris, opening angle and gaps without hair or accessories. Restore the hair and compare against approved art. Record scope for partial closure, full closure and gaze. Distinguish technical review from user approval.

Register the .blend as [face-source] and matched PNG pairs as [hair-off] L45 and [hair-on] L45 for front, L45, R45, L90, R90 with identical camera and lighting. Animated mouth work also needs [jaw] profile. Supply a face_review JSON in audit_evidence. Use lowercase SHA256 and head-relative measurements in mm and degrees. Reject visually poor results even if automated checks pass.

- 8-1A requires eyes only, 8-1B jaw only, 8-1C and 8-2 both. Include the saved source, artwork reference and image hashes in each phase.
- 8-1C — [combined] smile-blink PNG + `combined` {review, overlap_mm, residual_gap_mm, aa+blink, ih+blinkLeft, ou+blink, ee+blinkRight, oh+blink, happy+blink}. Each combination needs {samples, folds, collapsed}, at least 5 points, no folds or collapses. Check lid overlap and residual gap ≤0.05 mm.
- `tool=face_review`, `status=ok`, `finding_count=0`, `model_sha256`, `reference`, `eyes_checked=true`, `eyes` {front, L45, R45, L90, R90 → 所見 / observations}, `images` {label → PNG SHA256}.
- 8-1 / 8-2 動く口 / animated mouths — `jaw_bone`, `jaw_review`, `jaw` {bone, corrective, combined → [{pct, deg, upper_mm, lower_mm, chin_mm, gap_mm, follow_error_mm}]}. 0/25/50/75/100/75/50/25/0%. 非負の変位量 / unsigned displacement, gap change and rigid follow error. 上歯最大 / upper ≤0.05 mm, 下歯追従誤差 / lower error ≤0.1 mm, 復帰 / reset ≤0.05 mm.
- `poses` {aa, ih, ou, ee, oh, happy → {upper_mm, follow_error_mm, reset_mm, deg}}. 往復最大誤差と最大開口角 / peak errors and peak jaw angle.

## Finish the eyelashes

Match the reference framing to compare root thickness, the outer flick, tapered overlapping tips and the number and tone of lower lashes. Attach the tips to their respective lids. Inspect open, half-closed, shut and smiling eyes for floating tips, broken strokes and clipping into the eye.

### Preserve eyelash quality

1. Keep the artwork and accepted neutral face as the baseline. Save front and both oblique views that include the entire span of both eyes. Record framing, upper lash thickness, taper, outer flick, overlapping tips and the placement and tone of lower lashes. Keep this baseline even when intermediate meshes simplify the lashes.
2. Compare native-resolution stills and motion at viewing distance under matching cameras and lighting before and after changes to expressions, rigs, weights, materials, optimization or export. Include separate tips and lower lashes. Look for missing strands, solid strips, white fringes, dark clumps and doubled outlines.
3. Check blinks, both winks and smiles at 0, 25, 50, 75 and 100 percent and on reopening. Upper and lower tips must follow their own lids throughout without floating, clipping, breaking or flickering. Distinguish occlusion by bangs from missing geometry.
4. Reopen the saved model. When delivering an export, test its actual expression controls in the target viewer. Fix regressions on a copy and repeat the same comparisons. Record visual evidence, tested motions and unverified targets alongside automated checks.

## Iris disappears between gaze poses

- Lock the camera and keep eyes open. Compare flat part colors with normal materials. If both fail, inspect depth order of iris, sclera and cornea. If only materials fail, check transparency sorting, UVs and backfaces. Exclude natural occlusion by lids and hair.
- Linear interpolation between rotated poses cuts inside the arc. A moving iris can sink behind a stationary sclera. Per eye, use a common frame, pivot and gaze transform for separate sclera, iris, cornea and attached highlights. Avoid duplicating motion already supplied by bones.
- For a rigid iris rotation, pass rest iris positions, relative gaze offsets, rest surface positions and the shared center to `gaze_delta(iris, offsets, surface, pivot)` in `scripts/lida_arkit.py`. Convert the candidate offset vectors back to part-local space. Test on a copy. If fitting fails, check the center, parent transforms and non-rigid correctives.
- Use `gaze_sweep()` to inspect paired eyes at 0, 25, 50, 75 and 100% in four directions. Play horizontal and vertical reversals, diagonals and blinks from front, oblique, profile, low and high views. Check open frames for layer crossings and abrupt iris loss. Repeat after export.

## Inputs and the first goal

In the [initial production plan](production-plan.md), diagnose whether the existing eyes meet the use case. Include necessary modeling, image completion, and gaze corrections without waiting for a separate instruction for each. Preserve a sufficient existing setup; rebuilding all eyes is unnecessary. For a smiling one-eye closure, use [wink closure](wink-closure.md).

If the generated eyes are flat plates, start from the rebuild in section 7. Iris size by expression and trembling highlights are sections 8 and 9.

- Accepted neutral face and enlarged eyes; matching front, oblique, side, and, when needed, low views.
- Eye design images distinguishing iris, pupil, sclera, highlights, and lid lines; mark what must remain.
- Face mesh; inner/outer corner and upper/lower lid landmarks; current UVs, materials, expressions, and eye bones.
- Destination, viewing distance, required gaze range, wide-eye expressions such as surprise, and export format.

Use [quality proposals and stage goals](quality-goals.md) at the start of production. An example target is “a conversational face close-up that preserves neutral design, supports left/right/up/down gaze, blink, and surprise, and keeps the pupils visible in the destination.” An eyeball radius or adding a cornea is not itself a quality target.

At the start of work, briefly define input version, changed/fixed targets, comparisons, completion criteria, and candidate deliverables. Record neutral-face acceptance separately from gaze, expression, and export acceptance.

| Stage | Goal | Check before continuing |
| --- | --- | --- |
| Opening and spherical surface | Preserve the artwork's eye shape and place rotatable geometry inside | Front/side/oblique views, both corners, distance from sphere to lids |
| Eye images | Preserve accepted design and continue hidden areas | Neutral, surprise, all gaze directions, painted image coverage |
| Layers and materials | Separate moving iris from fixed lines and provide required translucency | Line following, with/without cornea, matched color/reflection comparisons |
| Gaze and expressions | Align centers, directions, and input ranges | Neutral gaze, intermediate blink, expression combinations |
| Save/export | Understand saved-file, reimport, and destination differences | Missing images, gaze axes, draw order, disappearing pupils |
| Eye performance (optional) | Iris size changes with expression and highlights tremble with emotion | Highlight visibility in each expression, intermediate values, how the destination animates it |

![Original front/section schematic separating iris, pupil, sclera, optional thin reflective surface, and lines fixed to head/lids](../../assets/eye-structure-flow.png)

The shared Japanese diagram explains structure, not an actual mesh or finished image. Dimensions, indentation, and layer spacing are illustrative. It does not require a complete sphere.

## 1. Align opening, spherical surface, and rotation center

Project both eye corners and upper/lower lids into front view and compare opening width, height, and tilt with the artwork. In side view, inspect projection of the sphere and eye depth. For a model with flat eye images, distinguish the image plane from lid skin before making the opening and inner walls.

Choose center and radius from more than the front-facing iris position: **clearance to the opening rim must not become narrow on only one side.** Do not hide profile problems or inner-corner holes by pushing everything forward or uniformly shrinking the sphere. Test locally while fixing good existing openings, brows, face contour, and other expressions.

Align eyeball origin, rotation center, and eye-bone center. A partial-sphere setup needs enough surface that its edge and the head interior remain hidden throughout the required gaze range. A complete sphere still needs separate checks for unnecessary rear faces and contact with other parts.

### Prevent holes from showing around large eyes

For characters with large anime-style eyes, simply placing a round sphere inside the head often leaves gaps around the inner corner, outer corner, or upper/lower lid edges so the interior of the skull or background shows through as a hole from oblique, side, or low angles. When eyes are large or show gaps anywhere in the gaze/expression range, include the following as standard measures:

1. **Wide eyeball surface / sclera shell beyond the opening**: do not trim the front sclera tightly to the neutral opening; extend coverage past maximum gaze (left/right/up/down) and surprise so the mesh boundary never enters the opening. For wide openings, wrap the sides and back with a sclera-colored shell rather than leaving a small uncovered sphere.
2. **Continuous inner socket wall from lid edge to eyeball**: build an inner wall from the lid opening rim back to the eyeball so there is no gap into the cranium at the corners or lids. Coloring the entire wall skin-toned reads as a thick skin wall from the side, so continue the sclera tone across the wall and use a soft lid shadow. Inspect the exported model from below on both sides for apparent cuts. With separate walls, run eye-audit with --face-object and --socket-objects. Check socket_material_contrast findings visually and inspect textures, vertex colors and alpha in the viewer.
3. **Nasal sclera partition when side views pass across the head**: if straight-side views can see through the head interior out the opposite eye's gap, place a sclera-colored partition on the nasal side of the eyeball (section 10).
4. **Verify under backface culling across all angles**: do not rely on double-sided viewport shading; test under destination single-sided (backface-culled) rendering in front, 45° oblique, 90° side, and low views combined with full gaze directions and surprise to confirm zero background/interior holes or sclera leakage.
5. **Never stretch eyeballs laterally to close outer-corner gaps**: pulling or scaling the eyeball mesh outward to hide an outer eye-corner gap **distorts the circular iris/pupil and pushes the lower sclera edge through the closed lower lid**. Keep the eyeball sphere, UVs, and neutral proportions intact, and instead bring only the facial outer eye-corner skin smoothly inward so it hugs the sclera contour.

## 2. Prepare iris, pupil, and sclera for the full moving range

- **Sclera:** the bright region following the sphere. Check image coverage, including inner-corner color and shadow.
- **Iris:** the colored pattern around the pupil. Compare reference aspect ratio, boundary, tones, and highlights on the actual UVs.
- **Pupil:** represented by an image in this production. A black appearance is not an instruction to cut a hole in the eyeball.

Surprise and gaze reveal areas normally under the lid. Preserve existing visible pixels, extend iris and sclera in separate regions, and check seams. The hidden upper iris is an estimate; do not present it as a verified change to the accepted artwork.

A good standalone image can still make the pupil look narrow or hide a highlight because of UV aspect ratio or the lid opening. Accept only after front/oblique and normal-distance checks. A top-lid line painted into the eyeball image moves with gaze, so separate it in the next stage.

## 3. Adjust iris indentation and optional cornea

### Choose the iris shape first: recessed, flat, or bulging

The iris shape depends on taste and destination, so show the user a comparison and let them choose before building it in. Do not make any one shape the rule for every character.

| Shape | Look | Suits | Watch out for |
| --- | --- | --- | --- |
| Recessed (iris pushed inward) | From an angle the pupil sits deeper, giving depth and clarity | Close-up video and stills; combining with a transparent dome for a glassy look | Too deep reads as a step or thin plate from the side. In toon shading, shadow can pool in the recess. Transparent domes can sort incorrectly in some destinations |
| Flat (sclera sphere as is) | The painted eye keeps its impression from every angle | Anime and toon looks, mid to far distance, light game/VRM use | Looks flat near profile; depth comes from the image and highlights |
| Bulging (cornea built over the iris) | More realistic; highlights sit in front | Realistic styles, strong reflections | Destinations that cannot render transparent volume can show a white disc |

- Compare from the front, 45 degrees, and the side, with the gaze moved up, down, left, and right, under the same lighting. For toon, render with the material in use.
- In every shape, keep the iris position and size seen from the front (the design position) and change only depth.
- Record the chosen shape and the reason, and check expressions (pupil size changes, highlight sway) and the destination with that shape.


This production started from a sphere, recessed only the iris center, and blended into the sclera. The recess moved in depth while preserving front-projected design positions. It is one way to make an anime-style translucent appearance, not a required shape for every character.

Separate **recess depth, width, and return width to the sclera**. If the profile looks like a sudden step or thin plate, check transition width and sectional curvature as well as depth. Compare while preserving front iris position, UVs, rotation center, and lid clearance.

When building the transparent lens (L2), cover the **entire globe including the sclera** with one continuous thin surface. Keep the rim hidden throughout the gaze range. Disable outlines and shadows and compare with L2 hidden. See [eye corners, jaw width and lens checks](face-form.md).

**The Elyse example (a setup taken through to VRM)**: the iris was recessed, and a transparent lens dome floating 0.35 mm off the sclera and +0.5 mm over the iris was layered wide enough to cover the sclera and iris. Generated eyeballs are not always spheres (18-22 mm from the center), so the dome was not built as a sphere but as the eyeball surface offset outward (a sphere cut into the face). A closed eyelid sits only 0-0.4 mm from the sclera, so the dome was built in the open-eye shape and collapsed by a flattening key (`Lens_Flat`) linked to the eye-closing keys. In VRM it was set to MToon transparent (opacity 0.07) and exported without becoming a white disk. As an alternative when the destination cannot reproduce the cornea's look, another production **excluded the cornea and let the eye image supply the visible iris/pupil** (it appeared as a white disk in VRM). In either setup, record how the working model and the export model differ.

## 4. Separate eyelid lines from eyeball rotation

Rotate iris and sclera with the eyeball. Where needed, place lid-rim lines, lash marks, and inner-corner color in layers/materials fixed to the head or lids. This production used a thin color-plus-alpha layer and, for surprise, a key corresponding to the lid rim.

For added layers, inspect both ends and intermediate points, front/back, floating above the face, and sinking into the eye. An edge short in front projection can be a long chord across the outer-corner curvature and penetrate the sphere. Choose subdivisions from actual 3D edge length and curvature, not image spacing alone.

A purely darkening multiply layer cannot reproduce bright colors or white dots in the original image. Compare the combined fixed-line/eyeball neutral view with the source appearance. See [expression adjustment](expression-adjustment.md) for lid closure and outward fading of deformation.

## 5. Distinguish neutral gaze from causes of a cross-eyed appearance

Even with forward-facing bones, pupils/irises placed toward the nose within the openings can look cross-eyed. In the same front projection, measure opening center, iris center, pupil center, and nasal/temporal sclera widths separately. Compare ratios to opening width against the artwork.

Separate **opening shape, eye-bone reference direction, eyeball placement, and image position** before correcting. Here, bones/openings were not the cause; the painted pupils were too far inward. Candidates rotated eye geometry, iris recess, and cornea outward together about the sphere center.

Moving only UVs misaligns image, recess, and cornea. Changing bone reference direction also changes gaze-control reference. Choose the smallest suitable change for the actual structure. Equal angles on both sides leave existing asymmetry, so check each side in front and oblique views.

After changing neutral direction, remeasure remaining inward/outward gaze. This production reflected that difference in export gaze settings. Do not copy example angles to other models or silently reduce range without checking appearance.

## 6. Check combinations, saved files, and destination

1. Compare neutral, intermediate/closed blink, left/right wink, surprise, and other used expressions in matched images.
2. With front/oblique/side/low views and gaze-expression combinations, inspect sclera leakage, unpainted regions, inner walls, and penetration.
3. State addition rules for blink plus smile, surprise plus blink, etc. Separate combinations suppressed by real inputs from unrestricted additive tests.
4. Record face intersections, ray-visible findings, and issues noticeable at normal distance separately. Excluding transparent cornea from visibility rays is separate from checking its physical contact.
5. Reset every key and gaze, then compare preservation of face contour, brows, mouth, excluded geometry, UVs, materials, and bones.
6. Save a separately named candidate, reopen it, and inspect image/layer/bone references. Reimport exports and compare gaze center/axes, expressions, draw order, and cornea treatment.
7. Reimport is not destination completion. Inspect close-ups and motion in the actual app and name unverified environments.

Keep exposed interiors at test-range limits and tiny gaps as open items. A finite set of poses/directions does not establish safety for every view/expression.

## 7. Rebuild a generated "flat plate" eye into four layers

A generated face may have eyes that are painted plates. The sclera is a flat floor several millimetres behind the skin and belongs to the face mesh; the iris is a separate plate floating in front of it. Because there is no sphere, gaze cannot move and the eye reads as a step from the side. In that case remove the plates and rebuild the eye as the four layers below. Sections 1–6 (center, image, fixed lines, checks) still apply.

![Cross-section of a generated flat-plate eye, the four layers and what each is attached to, an iris that shrinks with expression, and highlights that tremble with emotion](../../assets/eye-layer-stack.png)

The shared Japanese diagram is an original schematic, not a real mesh or finished image. Dimensions, layer spacing, scale factors, and tremble patterns are illustrative. E1 = section of the generated plate eye (skin, flat sclera floor in blue, floating iris plate in green, step depth in orange); E2 = the four layers around the eye-bone center (L1 blue, L2 orange dashed, L3 purple, L4 red); E3 = iris scaling, front and section (green dashed = original iris, blue = scaled iris, orange dashed = where it returns to the original, gray = fixed boundary); E4 = highlight clusters moved separately and example tremble per expression.

**Confirm that it is a plate eye**: cast rays from the front along a horizontal and a vertical line through the eye center and tabulate the hit depth. A step of several millimetres from skin to floor, plus an iris that is not connected to the face, means a plate eye.

**Select the faces to remove by step depth**: on a face whose sclera and skin are almost the same color, color cannot separate them. Flood-filling the region enclosed by dark lines, and walking faces by color, both leaked into the skin through a gap in the lower-lid line. Seed from the face behind the iris, walk only front-facing faces to fit the floor plane, then select by distance from that plane and connectivity. Remove only the floor and the iris plate; keep the surrounding step walls.

| Layer | Construction | Attached to |
| --- | --- | --- |
| L1 Eyeball | Closed globe including the sclera. Center on the eye bone and project the eye image from the front | Eye bone |
| L2 Transparent lens | Continuous shell over all of L1 with soft gloss and no outline | Eye bone |
| L3 Upper-lid shadow | A dark band fading downward from the lid line, placed at a radius between L2 and L4 | Head |
| L4 Highlights | The outermost white surface: a large ellipse and a small dot. Opacity falls toward the edge | Eye bone |

- **Eye image**: rendering the faces to be removed from the front, as they are, keeps the neutral look unchanged. When image generation repairs missing parts, write "keep it exactly as it is and repair only these points" and list the points. Asking to "redraw the same pattern cleanly" returned a different, hard-lined style.
- **What to measure when placing it**: match the original iris size and position, and also its orientation (tilt of the long axis). Placed upright, the iris looked tilted inward at the top against upturned eyes. Enter the sclera color as a chosen value; sampling the bright part of the old sclera picked up lid-shadow color.
- **Glass sphere**: keep the gloss weak. A strong gloss reflected the surroundings and hazed the whole eye white. This material is for the authoring software; in the destination, remove it or rebuild it with that engine's material.
- **Highlights**: as separate parts they can later be hidden, reshaped, or fixed to the head. Store the center-to-edge value in both UV and vertex-color alpha so other engines can build the same fade. Being plain white surfaces, they carry over to the destination as they are.
- **Upper-lid shadow**: once the shadow that used to sit under the lid was gone, an iris of the same size looked brighter overall and felt taller. Attach the shadow to the head so it stays under the lid when gaze moves (section 4).
- A clean white sclera can make an existing inward offset of the iris more noticeable. Check with the measurements in section 5.

- **On a toon face**: give the eyeball (L1) the eye setting of the face's toon material. Make L2–L4 flat colours that light does not shade (transparent and emission mixed by the vertex-colour alpha), blended as semi-transparent layers (BLENDED), with shadow casting off. L2 nearly transparent, L4 white, L3 toward the face's shadow colour.
- **When the upper-lid shadow does not show**: if the lash band hangs below the lid edge, the darkest part of the shadow hides behind it. Rendering the shadow material in opaque red for a moment shows the visible range at once. Extend the band further down from the edge so that the visible part carries the depth.
- **L1 coverage and gap sealing for large eyes**: when rebuilding L1 (Eyeball) on a face with large eyes, do not trim the L1 sphere or sclera too small; pair it with the wide sclera surface/shell, inner socket wall (continuous sclera tone with soft lid shadows), and nasal partition described in sections 1 and 10, then verify zero holes under backface culling in oblique, side, gaze, and surprise views.

## 8. Change iris size with expressions

Use this when the performance calls for the iris to shrink in surprise and widen slightly in joy or sorrow. Whether to add it depends on the character and use.

- **Keys**: add "smaller" and "larger" keys, with the same names, to the eyeball and the highlights.
- **Shape**: seen from the eye bone (sphere center), remap the angle from the iris-center direction. Inside the iris scale uniformly by s; outside it return smoothly to the original. Vertices keep their distance from the center and only slide along the surface. UVs stay unchanged, so the image shrinks or widens with the vertices.
- **Range**: take the iris extent from the outline of "non-sclera pixels" in the eye image. Do not move the boundary vertices of the surface; if the boundary does not move, the gap behind the lids does not change.
- **Left unchanged**: the glass sphere and the upper-lid shadow.
- **Driving it**: in the authoring software, drive the two keys with a simple expression that reads the facial expression keys. Such expressions are not exported, so bind these keys to each expression with the same weights.
- **Check**: no flipped faces, no boundary movement, intermediate expression values, and combinations with blink and gaze.

The example factors were surprise 0.74, anger 0.91, relaxed 1.05, joy 1.06, and sorrow 1.07. They are a proposal that had not yet been visually approved, not defaults. Decide them from the reference art and how expressions should read.

This construction scales the whole iris. Shrinking only the pupil requires the pupil to be a separate layer from the iris.

## 9. Make highlights tremble with emotion

This is separate from [secondary motion](secondary-motion.md) that lags behind body movement. It is a performance: for example, highlights in moist eyes trembling finely.

- **Keys**: for each highlight cluster (large ellipse, small dot), create keys that shift it up/down/left/right along the sphere and a key that enlarges it about its own center (moist look).
- **Driving it**: use expressions that read the facial expression keys and time. The example used: sorrow = fine tremble plus moist, surprise = small fast tremble, relaxed = slow drift, joy = slowly pulsing moistness, anger = no motion.
- **Offsets**: offset the wave phase per cluster and per eye. Everything moving in unison looks mechanical.
- **Export**: expressions are not exported. Export the keys as named expressions and let the application animate them over time.

Findings:

- Before adding tremble, confirm in an image that the highlight is visible in that expression. In sorrow the upper lid dropped and hid most of the large ellipse, so the motion of the visible small dot was increased. Joy closes the eye; once fully closed nothing is visible.
- A wave that advances too far per frame becomes flicker. At the example's 24 fps, waves advancing more than about 3 radians per frame were too fine.
- Do not tell clusters apart by vertex count. In the example both clusters had the same count and were separated by extent.
- Tremble amount and speed are a proposal that had not yet been visually approved. Application-side animation was not verified.

## 10. Variations: transparent dome, gap-closing surfaces, eyes that glow in dark scenes

Constructions used in another production. All optional. The indentation and transparent dome are the setup taken through to VRM in the Elyse example (section 3).

- **Recessed iris and lens**. Shape the dome as a smooth bulge in the full L2 shell. Keep the surface continuous across the iris boundary.
- **Gap-closing surfaces**: the inside of the head or background can show through the gap between lid edge and eyeball as a hole (especially on large-eyed models, where this is a standard safeguard in sections 1 and 7 rather than purely optional). Add an inner wall on the head side from the lid edge to the eyeball, and a sclera-colored shell around the sides and back of the eyeball. Seen from straight to the side, the view can cross the head and exit through the other eye's gap, so stand a sclera-colored partition on the nasal side of the eyeball. For the inner-wall color, see the "Eyeball looks set back when seen from the side" row in the failure table.
- **Eyes that glow in dark scenes**: inside the material, add emission to the iris only, according to scene darkness. Read darkness from the key-light strength and the background brightness. The eye sits in the shadow of bangs and the dome, so do not measure light arriving at the surface. Separate the iris by image saturation and leave the sclera unlit. Expose strength, the brightness where glow begins, and an overall multiplier as adjustable values. This is an authoring-software material; rebuild it in the destination.

## 11. Variation: separating, rebuilding, and compositing eyelashes

Old eyelashes merely split off from a face mesh tend to suffer from fragmented islands, left-right asymmetry, stray floating polygons left on the face, baked-in lash smudges, and dark closed-eye blobs or harsh outlines from Solidify modifiers. As an optional procedure verified in another production, rebuild and composite lashes in four stages: face cleanup, parametric 3D ribbon reconstruction, full-expression clearance guarantees, and a dedicated lash material.

1. **Face-side cleanup after separation (mesh, outline mask, texture)**
   - Tuck stray outer-corner floating polygon islands on the face mesh inside the cranium at identical coordinates across all shape keys while keeping vertex counts and UV-seam cluster structure intact (non-destructive topology preserves shape-key assets).
   - Smooth out any step where the lower outer corner drops in closed-eye or smile keys, and enforce exact coordinate equality across UV-seam clusters.
   - Fade the face outline mask (e.g., `OutlineMask`) smoothly to `0.0` along the lid opening rim and inner socket wall while keeping `1.0` on crease lines and brows. This removes closed-eye Solidify dark blobs and outer-corner spikes.
   - Locally inpaint only leftover baked lash marks on the outer corner and upper/lower lid edges of the face texture by rasterizing UVs to 3D positions and sampling nearby clean skin color in 3D space (Gaussian-weighted IDW), protecting brows, eyelid creases, and blush.
2. **Parametric 3D ribbon rebuild from lid opening curves**
   - Build Catmull-Rom splines from the face mesh's upper- and lower-lid opening-rim vertex sequences, and compute/smooth surface normals and tangent-plane upward vectors via skin BVH raycasts.
   - Join the outer-corner wing with $C^1$ tangent continuity to the upper-lid curve so it reads light and clean when open, while smoothing out any S-curve undulation into a continuous band bridging the closed seam when shut.
   - In the example build, upper lashes used a quad-based ribbon (3 rows: root, mid, tip) plus fine outer-shoulder feathers, and lower lashes used a light outer accent plus fine small spikes (adapt shapes to the artwork). Mirror `Basis` from one side for zero left-right asymmetry.
3. **Full-expression tracking and three-stage clearance guarantee**
   - Measure lid opening ratio for every face shape key and generate a matching lash shape key (optionally add standalone lash-up/lash-down control keys).
   - Run three checks/corrections on every key:
     1. **Prevent skin embedding**: use skin BVH raycasts to project upper-lash vertices and open-eye lower-lash tips a fixed clearance in front of the skin surface.
     2. **Intermediate-weight clearance**: test distance against eyeball and cornea/lens BVHs across all intermediate weights `w ∈ {0.25, 0.50, 0.75, 1.0}`, pushing outward wherever linear-interpolation chords clip into the sphere.
     3. **Closed-eye front-to-back order**: clamp tucked lower lashes on closed-eye keys so they never poke in front of the closed upper lashes.
   - Connect tracking via non-scripted `AVERAGE` drivers reading face shape-key values (forbid `SCRIPTED` drivers) and unify weights to 100% head bone.
4. **Dedicated material for clean shadows, outlines, and shading**
   - Remove outline modifiers (such as Solidify) from the lash object, leaving only the Armature modifier.
   - Disable shadow casting (`visible_shadow = False`) and shader shadow reception (`Receive Shadow = 0`) so lashes do not cast dark smudges onto the sclera or lids.
   - Align UVs to `u = inner-to-outer corner` and `v = root-to-tip`, applying a soft gradient texture matched to the artwork rather than flat black (compatible with both toon and standard PBR).

**Checks and cautions**

- Verify: exact `Basis` mirror symmetry; zero Solidify/outline modifiers; zero unpacked images; zero driver errors and zero `SCRIPTED` drivers; zero eyeball/lens penetration and zero embedded upper-lash or open-eye lower-lash tips across all eye keys at 25/50/75/100% weights; 0 px eyeball/lens leakage in closed-eye ID-color renders; minimal rig tracking error under compound head rotations; and visual inspection from front, oblique, and 90° side views (with and without hair) as well as non-toon shading.
- When pairing with a transparent lens dome (section 10), drive a flattening shape key on the lens dome during closed-eye keys so it does not collide with lids or lashes. Even with an exactly symmetric `Basis`, slight face-mesh asymmetry and skin BVH projection can introduce tiny left-right differences on non-Basis keys, so set separate tolerances for `Basis` and non-Basis checks.

## 12. Step 4-2 / Step 8 role split and automated audit (`lida_model_tools.py eye-audit`)

To prevent bangs-dragging and flat-skin-color paint-over accidents when parts are still unseparated, split eye-opening / four-layer eyeball construction (Step 4-2) from eyelash separation / rebuild (Step 8) and enforce the following at each stage:

- **Step 4-2 (focus on four-layer eyeballs, opening, and inner socket wall; lock original lashes and bangs)**: During the eye-opening cutout, **lock and protect the original eyelashes and adjacent bangs without touching them**, removing only the inner old eye geometry (sclera floor and leftover iris-plate strips) so face-mesh occlusion in front of the eyeballs is zero. Because separating lashes, deleting old lashes, or rebuilding 3D lash ribbons in Step 4-2 before parts are separated risks dragging bangs or causing flat-skin-color paint-over damage, **do not separate or rebuild eyelashes in Step 4-2—consolidate eyelash work into Step 8**. Confirm iris shape (flat / recessed / bulging) upfront via UI choice or comparison, and preserve the eye texture extracted/projected from the original face or accepted artwork (forbid procedural solid-color substitutes or tiny `< 32px` dummy images). When extracting L1 eye textures from reference art, **do not leave original painted white highlights on L1 under an overlapping L4 highlight layer** (clean/inpaint the original highlights on L1 or separate their roles so double highlights do not appear). Build wide sclera coverage (`>= 70°` horizontal angular span) so ±20° gaze shifts expose no edges or holes, paired with a continuous sclera-toned inner socket wall with soft lid shadows, outward-facing normals (inward ratio <= 5%), local front-biased eyelid-rim (p20) recess `<= 3.5 mm`, and front `-Y` concavity `<= 1.5 mm`. In Step 4-2, run `lida_model_tools.py eye-audit` without `--eyelash-objects` to audit eyeballs, front occlusion, L4 highlight black-plate risk, and L2 metallic.
- **Step 8 (8-1 basic expressions alongside blink/wink: eyelash separation, symmetric 3D ribbon rebuild, and full-expression tracking)**: Once bangs and the head bone are separated, perform **section 11 end-to-end alongside lid-bending expressions (blink, wink, smile)**: separate eyelashes, remove leftover face-side 3D lash protrusions, repair eye-area baked lash marks with local harmonic interpolation/IDW (forbid flat solid-skin-color fills), rebuild symmetric independent 3D lash ribbons spline-fitted to the actual opening-rim vertices, and verify full-expression tracking plus intermediate-weight clearance. Because `eye-audit` evaluates lid proximity on the root side (p40 `<= 3.0 mm`) so curled tips and outer-corner wings do not false-positive, **never clamp all lash vertices forcefully into the face surface just to satisfy a numeric audit**. Pass `lida_model_tools.py eye-audit --eyelash-objects` (outward/forward normals with 0 inverted faces and no disappearance under backface culling, root-side p40 `<= 3.0 mm`, zero degenerate faces, zero normal collapse) alongside 1:1 macro zero-bleed / zero-white-fringe checks.
- **Prevent L4 black highlights (`Principled BSDF` required, `Mix Shader` forbidden), enforce layer order, and keep L2 `Metallic = 0`**: **Forbid wiring `Mix Shader` (such as `Transparent + Emission`) directly to `Material Output`** on L4 highlights (and L2/L3 transparent layers), because glTF/GLB export drops unsupported mix chains and turns highlights black/opaque. Always use **`Principled BSDF`** (`Base Color = white`, linked `Alpha`, `BLENDED`/`BLEND` transparency [`OPAQUE` forbidden], and `Emission`), place L4 frontmost `-Y` strictly ahead of L3 upper-lid shadow, and keep L2 cornea/glass `Metallic <= 0.05` (`0.0` by default) to prevent blackouts in environment-less viewers.
- **Automated audit plus close-ups and GLB preview**: Run `lida_model_tools.py eye-audit` in the [bundled tools](model-tools.md) in Step 4-2 (without `--eyelash-objects`) and again in Step 8 (with `--eyelash-objects`) (exit code `0`), and visually confirm front, 45° oblique, and 90° side close-ups (including backface-culled views) alongside an actual GLB preview.
- **Clay-first geometry check, connected-component cleanup after socket removal, shared-field eyelash sync, and recessed closed-eye seal**: Because painted textures hide subtle dents and steps, **inspect geometry in shadeless/raking-light clay (untextured) shading first** before textured checks. Immediately after removing old eye-socket inner walls, run a connected-component cleanup to strip leftover floating scraps while explicitly protecting intentional parts (such as lower lashes and double-eyelid creases). When syncing separate eyelash objects to blink keys, evaluate the **same displacement field** as the face mesh (e.g., `lida_facial_builder.py blink-key --sync-eyelash-objects`) rather than fixed-coordinate offsets so double lashes and thickness collapse do not occur; if a closed-eye seal strip is used, tuck it cleanly behind the eyelid skin (`+Y`) in `Basis`.

## Put repeated failures into the next first request

| Failure | Initial condition for next time |
| --- | --- |
| Upper iris cuts off in surprise | Prepare normally hidden iris/sclera for required expression/gaze ranges |
| Lines rotate with eyeball and leave the lids | Color-code moving eye patterns and head/lid-fixed lines first |
| Reflection turns gray eyes blue or adds light dots | Separate reflection strength/roughness and compare without cornea under identical light |
| Iris looks like a plate or step from the side | Check return-section shape and width as well as indentation depth |
| Changing bone direction leaves cross-eyed appearance | Measure opening/iris/pupil positions and sclera ratios to isolate the cause |
| Exported cornea turns white and hides the pupil | Test output early on one representative eye, including a no-cornea setup |
| Eyeball looks set back when seen from the side | Check the color of the band from the lid edge to the eyeball. Skin color all around reads as a skin wall from the side; continue the sclera tone across the wall and soften the lid shadow. Whether the eyeball can move forward depends on its clearance from the closed lid |
| Selecting the sclera by color or enclosing lines also selected skin | For a plate eye, select by distance from the floor plane and connectivity. Some faces have sclera and skin of nearly the same color |
| Image generation meant to repair gaps changed the eye's drawing style | Write "keep it exactly as it is and repair only these points." Measure size, position, and orientation from the original part when placing it |
| The glass sphere hazes the whole eye white | Weaken the gloss and compare with no glass under identical light |
| After repairing the eye image the mood changed and the iris looks taller | Restore the upper-lid shadow the original eye had, as a head-fixed layer |
| Highlight tremble is invisible or flickers | First confirm the highlight is visible in that expression. Limit how far the wave advances per frame |
| Leftover separated-lash fragments or Solidify cause dark blobs or corner spikes when eyes close | Tuck face-side floating polygons inside the cranium, fade the lid-rim outline mask to 0, and locally inpaint old baked lash marks |
| Lashes clip into eyeballs/lenses mid-blink or cast dark shadows on the sclera | Guarantee skin/eyeball/lens clearance at 25/50/75/100% weights and turn off lash outlines, shadow casting, and shadow reception |
| Eyes are large and a hole (head interior or background) shows through the eyeball gap at corners or oblique angles | Per sections 1, 7, and 10, close gaps with a sclera surface/shell wider than the opening, an inner socket wall from the lid rim to the eyeball (continuous sclera tone with soft lid shadows), and a nasal partition when needed; verify 0 holes under backface culling across front/oblique/side/low views, gaze, and surprise |

## First integrated request

> Build eyeballs, pupils, and gaze from the attached neutral face and eye design. First state the intended result from destination, distance, gaze range, and required expressions. Separate opening, sphere/rotation center, iris/pupil/sclera, and head/lid-fixed lines; preserve existing visible design, face contour, brows, and mouth. Treat pupils as images unless specified otherwise. Offer cornea as optional and compare it in the destination early. For large eyes, ensure no interior or background hole is visible through gaps at the corners or in oblique/side/low views by adding a sclera surface/shell wider than the opening, an inner socket wall from the lid rim (continuous sclera tone with soft lid shadows), and a nasal partition if needed. Complete hidden iris/sclera and inspect under backface culling across front/oblique/side/low views, intermediate blink, surprise, and gaze combinations. Diagnose bones, opening, and image position before adjusting neutral gaze; do not automatically apply fixed angles. Preserve the original and deliver candidates, matched comparisons, preservation results, save/reload, destination verification scope, and open items.

When rebuilding a generated flat-plate eye, add the following.

> Check with a front-depth cross-section whether the eye is a painted plate. If it is, select only the sclera floor and the iris plate by step depth and remove them, then rebuild the eye as layers: eyeball (closed globe with sufficient sclera for maximum gaze, centered on the eye bone), a continuous lens over the whole globe, upper-lid shadow (fixed to the head), and highlights (separate parts with faded edges). For large eyes, also build the inner socket wall, sclera-colored shell, and nasal partition if needed so no hole appears in oblique, side, gaze, or surprise views under backface culling. Keep the eye image exactly as it looks now and repair only the missing parts. If iris size should change with expressions or highlights should tremble with emotion, show the proposed factors and tremble patterns in a table and confirm in images that the highlight is visible in each expression. Report separately what works only in the authoring software (glass material, driver expressions) and what carries to the destination (keys, expression bindings).

## Production history and tool limits

The [bundled helper](model-tools.md) supports itemized comparisons of mesh, UVs, weights, key values, and saved versions. It does not automatically judge eyeball centers, artwork fidelity, lid contact, or natural gaze; use the comparisons above.

The production made a new face opening, eyeballs, and lids, then added iris indentation, image completion, optional cornea, and fixed-line layers after expressions. Neutral gaze comparison later led to output gaze settings and cornea exclusion. Do not inherit old-face checks or cornea-prototype acceptance as validation of the new face/export.

This chapter organizes verified methods for reuse. Existing production scripts depend on specific meshes, images, and mappings. The bundled tool neither generates eyeballs automatically nor automatically approves artwork fidelity. The AI and creator must build the required shape and judge its appearance.

Sections 7–10 were added from another production that rebuilt generated flat-plate eyes. Verified scope: still images and per-expression images in the authoring software, key values driven by expressions, and presence of the expressions and morphs after export and reimport. Application-side animation over time, and rebuilding the glass and glow in other engines, were not verified. Scale factors and tremble patterns are proposals that had not yet been visually approved.

Section 11 was verified on one separate anime-style humanoid production (Blender 5.3, rigged authoring data in both toon and standard PBR variants) through automated audits (topology, UVs, weights, clearance, ID-color renders, and driver health) and visual inspection of multi-angle comparison sheets and motion videos. Final rendering and expression behavior in external viewers after VRM 1.0 export, general reuse on other base bodies or topologies (extreme low-poly or non-anime), and simultaneous use with VRM SpringBone physics were not verified.
