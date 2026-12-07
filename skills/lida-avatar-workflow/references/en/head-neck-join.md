# Joining head and body: head size, neck, neck-to-shoulder line, head completion

[日本語 / Japanese](../head-neck-join.md)

[Process index](process-index.md) · [Generating and assembling parts](part-generation.md) · [Mesh repair and completion](mesh-repair-completion.md) · [Local texture touch-up](texture-touchup.md)

When the head and body are generated separately, the head size, the neck's thickness, front-back position, and tilt, and the line from neck to shoulders do not match. A generated head is often open from under the chin through behind the ears to the nape, or keeps coarse faces on the back of the head. This chapter goes in the order **decide the head size → join the neck → shape the neck-to-shoulder line → fill missing head surfaces → match the color of filled areas**.

## Goal and inputs at the start

The goal of this stage is that **the head size fits the current body, the neck runs unbroken between head and body, and no steps, gaps, cut edges, or color borders show from the front, side, back, or below**. Record it separately from expression and rig adjustment.

- The accepted art (front, side, back) and the full-body three-view in T-pose.
- The assembled head and body ([parts chapter](part-generation.md)). Which head (with or without hair) is used.
- Parts around the neck, such as collars and chokers.
- The use: whether the head turns or bows, and whether hair motion reveals the neck or back of the head.

## 1. Decide the head size

1. **Compare with the art by both height and width.** Read the head against full-body height (crown to chin) and against shoulder and arm-span width (eye spacing, face width), overlaying the same grid on the art and the model. A head can match in height and still be small for the width, because generated models can be wider than the art. State which one you match before changing it. In the Elyse example, "heads tall" and "shoulder width ÷ head width" were computed from the T-pose front view of the art (art: 7.1 heads, 3.1x; model: 6.3 heads, 2.7x), and the head was scaled by 0.886 around the top of the neck so both matched.
2. **Compare depth from the side too.** Overlay the profiles with chin-to-crown height matched and compare the length from nose tip to back of the head. Generated heads can be long front to back (in the example, about 1.2 times the art, with the back of the head and ears sticking out backward). Shrink only front to back, reduce the shrink smoothly from under the chin to the neck, and leave the neck base unmoved. Move tied hair and earrings by the displacement at their attachment point, without changing their shape.
3. **Match the left-right center line.** Measure whether the head's face center line is off the body's center line (2.35 cm sideways in the example). Move everything attached to the head by the same amount.
4. **Do not set the scale from eye spacing alone.** Separately generated faces differ in construction; matching by eye spacing can make the head too large. Compare crown-to-chin height too.
5. **When the art's proportions are off, decide from the current body.** Do not chase the art's head-to-body ratio; use proportions based on the current body, and record the basis.
6. **Scale only the head while the neck stays fixed.** Put the center at the top of the neck (under the chin) and change the factor smoothly from 0 to 1 over a few centimeters under the chin, so the chin tip, lower neck, collar, and hair ends hanging onto the shoulders do not move. In a version with a rig or secondary motion, scale the head, eye, and hair bones, the head collider, and the collision radii of hair and accessory chains by the same ratio.
7. **When the art does not settle it, show candidates for the user to choose.** This is a matter of taste: render, for example, 1.05, 1.10, and 1.15 with the same camera side by side.

## 2. Compare by numbers before joining the neck

Before building joining faces, compare the head-side neck edge and the body-side neck cut by numbers. Skipping this leads to fixing only the joining faces over and over.

| What to compare | How to measure |
| --- | --- |
| Front-back position | Centers of both rings, and the neck front relative to the chin tip (lowest point of the face midline) |
| Height | Cut height per direction. The top of the body's neck can vary by a few centimeters by direction |
| Thickness | Radius per direction. Cast rays outward from the neck axis and take the first skin hit (rays from outside toward the axis catch hair) |
| Tilt | Front-back tilt of the neck axis. From the side, whether the neck juts forward |
| Open edges | Whether the head's neck edge, under the chin, behind the ears, or at the nape is an open ring (render from back and below with backface culling and count background pixels) |

- **If the neck shows in front of the chin, the head's front-back position is wrong.** On the side view of the head input, measure where the neck sits as a percentage from the front, and re-align to the body's neck. Aligning by the center of the bounds including hair pushes the head forward.
- **Head inputs can draw the neck thin.** When neck thickness does not match, do not enlarge the head to fit the neck. Decide head size in section 1; thin the body's neck from its base and thicken the head side so they meet in the middle. Tabulate widths per height by rays, before and after.

## 3. Join the neck and fix its shape and tilt

![Original schematic: lengthen the neck, swap which neck is inside at the collar height, and match the seam ring](../../assets/neck-collar-swap.png)

1. **Cut both even, then bring them together.** Cut both necks with a plane at the same height, blend a few centimeters from one cut toward the other cut's shape (radius per angle), and finally place the cut's vertices on the other ring's polyline so no gap remains.
2. **When the neck juts forward, pull back more toward the top.** Cut the neck even with a plane and pull it back progressively upward until it sits right under the head's neck edge. Line and tilt are fixed at once.
3. **Remove the flare at the top of the neck.** A generated body's neck can flare forward or outward in its top 1–2 cm; left in place, it reads as a throat bump in the side outline. Rays from the front give a table of the neck front position per height, showing where and by how many millimeters it protrudes.
4. **Do not float joining faces slightly over the partner surface.** Even a tenth of a millimeter alternates with a coarse partner and shows as fragments or lines. Cut the partner even and place the joining faces' edge exactly on the cut's vertices and edges. Where a vertex lands mid-edge, split the partner's edge at the same place.
5. **Start joining faces along the continuation of the partner surface.** Extend the direction of the faces attached to the edge vertices, and remove the outward-opening component (if the partner flares, the extension becomes a bump). Give edge vertices the same custom normal on both objects.
6. **Keep target order monotonic between rings that fold.** Where one ring turns sharply, as under an earlobe, targets on the other ring go back and forth and faces overlap. Make target directions follow the ring order before smoothing.
7. **Decide face orientation in one place.** For a band whose rings share the same ordering, check orientation once and apply it to all. Deciding per face by "center to outside" flips faces behind the center.

**Decide the neck length by comparing with the art.** Compute the length from chin to neck base (shoulder line) as a ratio to head height on both the art and the model. In the Elyse example, the art was about 0.19 of head height and the model less than half of that; everything below the shoulders stayed put, the head and everything attached to it was raised 2.5 cm, and the neck skin and collar were stretched smoothly within a height band. Clothing near the neck (within a few centimeters of the neck center) is stretched by the same amount, and the neck, head, eye, and hair bones move with it. When the neck length already matches the art, keeping it and matching the height at the head's neck edge preserves the neck-to-shoulder line better than stretching the neck cut up to the head.

**With a collared garment, swap which neck is inside at the collar height.** In the example, below the collar height the head's neck went 2 mm inside the collar, and above it the body's neck went 2 mm inside the head's neck; the body's neck was cut with a horizontal plane at the collar height and the faces above removed. The boundary came out level, and penetrations counted by rays dropped to 0. The front-back offset between the head's neck and the body's neck (2.8 cm in the example) was fixed by moving the neck base forward, reducing the amount toward the top, without moving the chin or face.

**Make the seam ring identical in position, normal, and color on both parts.** In the example, the ring where the head's neck meets the body skin (48 vertices) was given a position difference of 0.0002 mm or less, the same custom normals, and the same skin color. Count the ring's differences in poses with the neck turned and with expressions too (the weights are made identical as well).

### From the side: fix the neck tilt and the nape and back-of-head line

![Original schematic: seen from the side, a neck tilted forward as a straight tube becomes a slightly forward neck with an S-shaped back line (rounded back of the head, nape hollow, rounded upper back)](../../assets/neck-tilt-nape.png)

A generated body's neck usually starts out as a straight tube tilted forward (about 11° in the Elyse example), so the center of its top sits in front of the head's neck edge. The back line is straight: the back of the head is flat, the nape has no hollow, and the upper back slips forward. None of this shows in a front view.

**The goal is not a vertical neck.** A human neck leans slightly forward (about 5° in the example after the fix). Seen from the side, the back line is an S: the rounded back of the head, the nape hollow, the back of the neck, and the rounded upper back. The front line runs down in one gentle curve from under the chin past the throat to the notch between the collarbones. Standing a tube upright only gives an upright tube. This section changes neither the head size (section 1) nor the neck length (the art's ratio).

1. **Measure from the side.** At each height, cast rays forward and backward from the neck center to get the front and back positions and the tilt of the neck axis through their midpoints. From the back line, take the depth of the nape hollow (front-back difference from the rearmost point of the head) and the front-back difference between the rearmost point of the upper back and the neck base. Overlay the art's side view (the hairless design sheet if there is one) at the same scale and tabulate the same values next to it.
2. **If the head is too deep front to back or the neck juts in front of the chin, fix the head first** (item 2 of section 1, and section 2). In the example, scaling the head to 0.82 front to back alone also reduced part of the forward neck.
3. **Do not move the neck alone as a tube.** Build one smooth backward displacement from the neck base to the upper back (a table of amounts by height, joined smoothly) and apply the same amount to every layer: skin, neck, hair and clothing. Make it act only on the back side, fading to 0 toward the arms. Do not move the head, face or chest front. Add the same amount to shape keys, if any.
4. **The tilt is set by the front-back difference between the top of the neck and its base.** Moving only the base overshoots (in the example, moving only the base 2.8 cm forward to fix a penetration turned 11° forward into 8° backward). Measure the angle again after every pass.
5. **Shape the rounded back of the head and the nape hollow.** If the back of the head is flat, push it back over the band of its height with a bell-shaped (sin²) amount (the hair by the same amount; 1 cm in the example). The hollow's depth comes from the difference between the back of the head and the back of the neck. If the upper back slips in front of the neck base, push the shoulder-blade area back to round the upper back (up to 4 cm in the example).
6. **Remove the forward flare at the top of the neck** (step 3 of the list above).
7. **Bridge the open nape edge with a curve that has directions.** Start the band at the head's edge vertices along the continuation of the head surface (inward and slightly down) and arrive at the neck along the neck surface (down). A straight band leaves a corner at the nape. Do not float it; place it exactly on the cut's vertices and edges, and give the edge vertices the same custom normal on both parts (steps 4 and 5 above).
8. **Check.** Overlay the side outline on the art at the same scale and compare the S shape, the tilt and the hollow depth. Count clothing-body overlaps and penetrations against the counts before the fix and confirm they did not increase. Render from behind and below with backfaces hidden and count whether background pixels remain at the nape and under the chin.

## 4. Shape the line from neck to shoulders

![Original front/back schematic for auditing neck-to-head width ratio, shoulder slope angle, smooth trapezius curve, two-layer bare-body vs clothed checks, and symmetry](../../assets/neck-shoulder-line.png)

The shared Japanese diagram illustrates front/back audit checkpoints; it is a schematic, not an actual mesh or fixed angle/ratio setting.

- **Audit front/back ratios and shoulder slope angles overlaid on the artwork.** At matched scale, compare (1) **`neck width ÷ face width` and `shoulder width ÷ head width`** (overly thick/thin necks), (2) **shoulder slope angles** (square "hanger" shoulders common in T-pose generation, or excessive sloping/raised shoulders), and (3) a **smooth curve from neck → trapezius → shoulder tip** (no L-shaped corners or sunken necks).
- **Compare two layers: bare body (clothing hidden) and clothed.** Collars, puff sleeves, or shoulder ornaments can hide shelves or steps at the neck-shoulder junction. Inspect front, 45° oblique, and rear views in both bare-body (plain + wireframe) and clothed states, verifying left-right symmetry and continuous flow around the collarbones.
- **Build the neck base as a surface that spreads to the chest and shoulders.** A generated body's neck base can be several stacked funnel layers or a cap. Remove those layers and build rings from the head's lower neck ring outward to the chest and shoulders. Set each ring's radius by rays outward from the neck axis, stopping slightly inside the clothing where it meets collars or garments.
- **If the head part's neck already widens toward the shoulders, use it.** Instead of stretching the body side, tuck the head's lower neck edge into the collar and join it to the shoulder line.
- **Check the skin inside the collar.** Body skin visible in a collar's V can be a different color or a different surface from the neck skin. Color the head and body parts separately in a render to see whose skin it is, and check that the neck cut is not visible inside the collar.
- **Check that clothing does not float off the neck and shoulders.** When pulling clothes to the body, compute "distance to the innermost cloth" per location on the body surface and move cloth at the same location by the same amount (gaps between overlapped collars are kept). Pressing everything onto the skin copies the body's bumps onto the clothes.
- **Review alongside the side S-curve**: sloping or square shoulders, neck length, and neck tilt, overlaid at the same scale.

## 5. Fill missing head surfaces

1. **Ask how much to fill first.** Filling everything is not always needed. In the example, the user said "only where skin shows when the hair sways", after everything had been filled. Show the extent in an image and confirm before filling.
2. **When the with-hair head was split with part segmentation, keep the scalp under the hair inside the hair.** In the Elyse example, the scalp, back of the head, backs of the ears, and nape that the hair had hidden were filled by local rebuilding, keeping the scalp curve within 4 mm of the inside of the hair. Match the back-of-head curve to the profile in the art (or to a without-hair design sheet, if there is one).
3. **Do not make a scalp just by following the inside of the hair.** It turns into a helmet. Fit an ellipsoid to the forehead skin and the edges, take the inner of it and the hair's inner surface, and near the hair pull the missing amount in gradually rather than clipping per vertex.
4. **When projecting a hole to fill it, put the center in the middle of the hole.** Averaging edge directions pulls the center toward the forehead and fills the face side.
5. **Limit rounding of coarse faces to the area being fixed.** When subdividing and smoothing large back-of-head faces, including the chin edge or the ear makes the jaw line jagged and the back of the ear lumpy. Faces at the border of the subdivision inherit normals from the original vertices.
6. **When the far side shows through an eye gap, block it with shells.** The view can pass through the head and out of the other eye's gap. Block it with a sclera-colored shell sharing the eyeball center (its shape does not change when rotated) and a partition on the nose side (fixed to the head) ([eye chapter](eye-modeling.md)).

## 6. Match the color of filled areas

- **Do not give added faces one flat color.** Picking a neighbor's color can pick the shadow of a groove; use the lighter side of the neighbors.
- **Point added faces' UVs at one small area.** Copying UVs from the nearest original vertex per added vertex makes neighbors point at different image fragments and shows a pattern. Use one plain area, such as neck skin.
- **Do not reduce a seam spanning two images to one color.** Paint a gradient into an unused region of one image and point the added faces' UVs there. Find unused regions by marking image cells covered by UV triangles.
- **Do not decide "skin or not" by brightness.** Generated head images have dark shadows painted under the chin and ears; cutting by brightness marks them as non-skin. Record how many were rejected.
- **When matching body skin to face skin, replace the hue and keep the brightness ratio.** Shifting colors additively turns mixed-in white or gray faces yellow. Measure skin by the median. Surfaces that look brighter because they face the light can be darkened slightly only near the border.
- See [local texture touch-up](texture-touchup.md) for color repair details.

## 7. Check before handing over

Because chokers, collars, ribbons, and hair easily hide cut scraps and neck cavities, complete the following **three-layer audit** within stage 4-1 (do not defer fixes to stage 4-2 retexturing or finishing):

1. **Automated raw-mesh check (`lida_model_tools.py neck-audit`)**: Run `neck-audit` in the [bundled tools](model-tools.md) directly on the raw meshes—regardless of occluding accessories—to verify zero floating scrap islands, zero exposed open cut loops in the neck band, and zero jagged collar/neck rims (exit code `0` = clear, `2` = findings).
2. **Two-mode 4-view close-up comparison (bare neck vs. clothed)**: Compare **bare neck** (chokers, collars, ribbons, and hair temporarily hidden) against **clothed/accessorized** across four close-up views (left/right 90° profile, 45° back-oblique, and 30° top-down peek) to visually confirm zero neck hollows, steps, or leftover scraps.
3. **Stage 4-1 completion gate**: Do not advance to stage 4-2 until both layers above pass with zero unresolved findings.

- Show only the head and body; render close-ups with plain shading and wireframe from the front, back-oblique, back, and below. From the front alone, steps on the back of the head, folds under the chin, coarse faces behind the ears, and nape gaps are not visible.
- Compare the throat, back of the neck, and under-chin lines with the art in the side outline. Fix even small bumps that show in the side outline before handing over.
- After rigging, also check the joint and the neck-shoulder line with the head turned, bowed, and raised.
- Do not hand over with "very small" or "a few mm remain"; fix what is visible on the spot, or ask the user with a reason.

## Troubleshooting

| Symptom | Check first | Direction |
| --- | --- | --- |
| Head too small or too large | Whether it was compared by height or width | Measure both, decide the basis, scale only the head with the neck fixed |
| Neck juts forward or in front of the chin | Head front-back position, neck axis tilt | Re-place the head by the neck position in the side view; cut the neck even and pull back more toward the top |
| Lines or fragments at the neck joint | Overlap of joining faces with the partner | Do not float them; cut even and place them on the cut |
| Bump on the throat or top of the neck | Side outline, flare at the top of the neck | Tabulate the front position by rays from the front and remove the flare |
| Background shows behind the head or under the chin | Back/below renders with backface culling | Span the open ring from the head's edge vertices toward the neck surface |
| Square "hanger" shoulders, L-bend at neck/shoulder, wrong neck-width ratio, or steps under clothing | Front/back/45° oblique views with clothing hidden vs shown; matched artwork comparison of neck-width ratio and shoulder slope | Remove stacked funnel layers; match neck-width ratio and shoulder slope to create a smooth, symmetric neck → trapezius → shoulder curve and continuous collarbone flow |
| Only filled areas differ in color | Pixels the added faces' UVs point at; the skin test | Point UVs at one plain area or a gradient region |

## Short instruction for the AI

> Join the head and body. First compare the head size with the art by both full-body height and shoulder width, decide the basis, then present candidates that scale only the head with the neck fixed. For the neck, compare front-back position, height, thickness, tilt, and open edges by numbers, then cut both even and bring them together; place joining faces on the cut without floating them. Compare front/back neck-width ratio, shoulder slope angle, smooth neck → trapezius → shoulder curves, and symmetry against the art, and inspect both bare-body (clothing hidden) and clothed layers so no hanger shoulders or collarbone/under-collar steps remain. Shape the side S-curve (section 3) as well, and confirm the extent of head surfaces to fill with an image first. Match the color of filled areas using one plain area or a gradient region, and report close-ups of only the head and body from the front, oblique, back-oblique, back, side, and below.

## Scope

This chapter collects steps and failures from joining heads and bodies in several of Lida's productions. Numbers (scale candidates, floating amounts) are from those examples, not defaults for other models.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
