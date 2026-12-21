# Adjust expressions without breaking the facial mesh

8-1B / 8-1C　[Cheek motion and camera correction](camera-review.md)　Isolate puff in 8-1B. Compare the extra layer with the same eye correction in 8-1C.

[日本語 / Japanese](../expression-adjustment.md)

Before posing, restore the [model shader and edited normals](model-toon.md) and match the neutral reference after rigging. Compare clay, wireframe and toon for both basic and extended expressions. Keep connectivity and vertex order fixed.

Check for inner-corner steps first in 4-2, 8-1A and 8-1C with [eye-base]. In 8-1A and 8-1C require a continuous orbit showing actual view deformation. See [video checks](eye-modeling.md).

## Review facial stages separately

1. **8-1A Eyes and blinking**. After the base eye check, configure optional external footage here only. Check for existing jobs and obtain approval of destination, images and cost before sending. Generate the local [eye-lids] orbit. Inspect five matching views with and without hair against the artwork. Review brows, corners, irises, lashes, closure and both winks. Submit eye-audit and eye observations in face_review. Keep the mouth unchanged.
2. **8-1B Mouth and jaw**. Keep the eyes unchanged. Test jaw bone, corrections and combined opening. Inspect teeth and tongue for five vowels and a smile. Submit shape_key_sweep and the jaw section of face_review.
3. **8-1C Combined expressions**. Repeat both checks on the same saved model. Play vowel and blink combinations and closed-eye smiles. Save separately. Reuse the 8-1A reference and repeat the local [eye-lids] check on the integrated version.
4. **8-2 Extension**. Extend the approved integrated poses. Reuse the basic jaw bone without doubling motion.

Keep old 8-1 records. Work through A, B and C in order. Recheck downstream work after a revision. Rest-only or preservation reviews inspect existing data without creating new movement.

## Check the performance timeline against footage

Use this for approved optional footage in 8-1A. Adapt to the approved neutral design and scope. Include the timed beats in the provider prompt and keep each peak visible during the orbit.

| Seconds at 30 s | Readable action |
| --- | --- |
| 0–2, 2–8 | Neutral, then A I U E O with coordinated jaw and lips |
| 8–13 | Smile, pause halfway, then round open laughter with curved lids and lifted cheeks |
| 13–15 | Surprise. Both brows lead a vertical opening |
| 15–18 | Confusion. Raise one brow, part lips and hesitate |
| 18–21 | Anger. Lower inner brows, narrow eyes and press lips together |
| 21–24 | Sadness. Raise inner brows, lower upper lids and corners slowly |
| 24–26 | Concern. Bring brows together and draw lips sideways |
| 26–30 | Blink and requested winks at a shallow angle, then relax in place |

Scale times proportionally at 20 seconds and above. For 8 to under 20 seconds use opening, smile, blink and confusion. Under 8 seconds use closed mouth to smile only.

1. Check each cue against the final outgoing prompt. Save the exact prompt, settings, model and clip path locally. Mark missing records as unknown.
2. Play the complete clip. Log each emotion, requested interval, actual onset/peak/release, yaw, pitch, evidence and result (seen, omitted, missing or ambiguous). Pass mouth observations to B without edits in A.
3. In 8-1C [acting], identify any missing beats performed locally within scope. Compare only angle- and time-matched footage in [acting-compare]. Flag unmatched beats. Never regenerate or charge automatically. Rest and preservation requests are inspection only.

## Plan the camera and facial performance separately

**Repeated 180° turntable.** For a 30 s reference use four continuous traversals. Left profile at 0 s → right at 7 s → left at 14 s → right at 20 s → left at 30 s. Scale proportionally for 20 s or longer. If a frontal start is mandatory, reach the left profile first, then run both round trips. Keep the head and gaze fixed in world space. Pass through front on each leg without stopping, reframing or restarting an expression. Reverse only at profiles. Alternate gentle high and low angles. Keep acting on its own clock. Verify five alternating profile arrivals and four front crossings, recording actual times and any head tracking. Grade emotion and camera coverage separately. Exclude failed camera passes from view correction and use the saved local model for missing angles. Never charge for an automatic retry.

- Apply this to generated reference prompts and real model playback. Keep fixed-view inspection sheets separate.
- Identify at least two visible traits in approved art, expression sheets and the neutral model, such as lid aperture, brow spacing or mouth width. Respect explicit direction and character notes. Describe what leads each emotion, how far it moves, its hold and release. Avoid assigning personality by appearance.
- For example, a cel design with narrow eyes and a small mouth might smile by lifting the lower lids slightly before the corners rise. For surprise, lift the brows before a small vertical opening. For concern, draw the inner brows together and relax the corners. Recalibrate for other designs using their own expression references.
- Prompt example “Keep the head orientation fixed in world space. Only the camera moves along one continuous arc. The eyes do not track the lens. Blend into the next expression while still in three-quarter view. Never reset to front when expressions change. Pass through front only in transit. Relax the face at the current angle.” On the actual model use separate camera and facial curves. Avoid front keys or gaze resets at emotion boundaries.
- Inspect frames before, during and after each change for recentering, gaze snaps and loss of characteristic eye, lash or mouth proportions. Record deviations in generated footage. Do not copy them or order an unapproved retry.

## Compare lashes before and after expression changes

Follow the [lash checks](eye-modeling.md) on the saved basic poses and the same motions after expansion. If new bones or corrective shapes drive upper or lower tips twice, fix weights and links and retest the original poses.

## Step 8-2 facial bone weights

Work on a copy. Match upper and lower lid skin rim weights to the corresponding lash roots, blend through adjacent rows and fade toward brows and cheeks. With corrective morphs off, measure paired skin gaps at the inner, middle and outer eye at rest and 25/50/75/100% closure. Record residual gaps in mm, inverted triangles and peak edge stretch. Check both eyes separately. Keep existing bones and use morphs for curvature. Only create inner/middle/outer upper and lower segments plus an inner corner on a separate bone-only variant, with pose, driver and VRM regression checks.

Limit each mouth corner to a 15–20 mm span at Elyse scale. Keep lip weights in narrow bands. Bind the cavity interior only to head/jaw, preserving the shared rim, head-parented upper teeth, jaw-parented lower teeth, tongue and lower lip. Recheck a 12° jaw opening and rigid eyeballs. Divide each brow into thirds with half overlap, mirror the weights and compare motion. Spread cheek influence over the bulge or omit unused bones after dependency checks. Preserve brow and mouth master parents. On a baked UE copy, omit unused jaw and eye target controls or retain explicit CTRL_ names.

Run `blender -b --factory-startup --disable-autoexec model.blend --python-exit-code 1 -P scripts/lida_face_weights.py -- --report new_face_weights.json` for an upright bone-driven rig using the expected J_Face naming scheme. Supply a canonical-to-actual name dictionary with `--map`. The default weight cutoff is 0.02. The vertical stroke probe estimates deformation from blink targets. Verify flagged samples against actual poses. For facial rigs submit both shape_key_sweep and face_weights evidence. For alternative rigs or false positives attach equivalent measured JSON with tool face_weights, status ok and finding_count zero. Keep original findings intact.

Adjust contour lines, neighboring faces, and the motion between expression values together. A natural endpoint is unfinished if intermediate values fold or open holes. See the [process index](process-index.md) for the full workflow and [adjustment methods](adjustment-methods.md) for displacement and fade instructions.

Protect original lashes at 4-2. Rebuild them after hair separation in 8-1. Follow [the eye and jaw review](eye-modeling.md) before completion. Include the basic jaw bone in 8-1 and extend only after approval.

### Check the keyed Elyse r4 reference

The upper and lower teeth are vertex groups inside `Face.Head52`. Both follow the head. The `jawOpen` shape key moves the lower teeth. Do not add a second jaw rotation or build duplicate arches. From `skills/lida-avatar-workflow` run the following with a new report path.

```sh
blender -b --factory-startup --disable-autoexec assets/model-reference/elyse/Elyse-Reference-r4.blend --python-exit-code 1 -P scripts/lida_face_weights.py -- --preset elyse-r4 --report face-r4.json
```

The preset checks head weights on teeth and the oral surface, tooth displacement in `jawOpen` and the directions of the blink key deltas on skin and separate lashes. It does not certify bone-driven closure, lip coverage, collisions or exported motion. Use the normal bone audit for a rig built around facial bones. See [dental exposure](dental-build.md).

## Choosing the expression level (settled in the expression stage)

When building a new rig under the built-in-driver policy below, check that the new drivers meet its `SCRIPTED = 0` target. When inspecting an existing model, inventory its driver types and test what they control before editing. The Elyse r4 reference contains 102 drivers of type `SCRIPTED`. Preserve those drivers and verify the expressions they drive when reopening the model.

Choose how far to build expressions in this stage to match the use and destination. The default is **standard expressions**; do not apply a heavier setup than needed automatically.

| Expression level | Use | Setup and approach |
| --- | --- | --- |
| **Standard expressions (basic vowels, blink, emotions) [default]** | General VRM / games / avatars | Shape keys for the 5 basic vowels (a, i, u, e, o), ordinary blink, left/right winks, and basic emotions (joy, anger, sorrow, fun, surprise) |
| **Perfect Sync (VRM / ARKit 52)** | VRM streaming, high-precision face tracking | The 52 ARKit BlendShapes plus VRM standard expressions. During production, shapes may be formed with auxiliary expression bones and baked to shape keys for VRM export |
| **Facial rig with full expressions (video, UE/Unity)** | Blender video, UE / high-end Unity | Non-destructive 4-layer bones (`Body` / `Face_Master` / `Hair_Face` / `Face_Detail`) uniting brow, lid, nose, jaw, lip, corner, 3-segment tongue, independent upper/lower teeth, and face-hair sway bones, paired with C² cheek-to-jaw smoothing, normalized acting blends, and `AVERAGE` drivers (`SCRIPTED` drivers are forbidden) |
| **Neutral face only** | Stills, display | Make no expression keys; concentrate on the close-up appeal of the neutral contour, eyes, and eyelashes |

### Two-stage gate rule (clear basic expressions first → staged batch extension)

Even when building Perfect Sync (ARKit 52) or a facial rig with full expressions, never build all 52 keys or all bones in one pass. Proceed in two stages (skip stage 2 for standard expressions or neutral-face-only builds):

1. **Stage 1 (fully clear basic expressions)**: Build only the 5 basic vowels (a, i, u, e, o), ordinary blink, left/right winks, and basic emotions (joy, anger, sorrow, fun, surprise), pass all five-pillar checks, 1:1 full-scale uncropped macros, 90° side profiles, and [`lida_shape_key_sweep.py`](model-tools.md), and lock a non-destructive snapshot. Do not mix ARKit 52 keys or 4-layer facial bones into stage 1.
2. **Stage 2 (small-batch staged extension)**: Keeping stage-1 basic keys intact from the locked snapshot, build in small batches in order—**(1) inspect the existing rig (4-layer bones only for a requested facial rig) → (2) eye/brow set → (3) cheek/nose/jaw set → (4) mouth/lip/tongue set**—passing intermediate-value and penetration audits, 1:1 full-scale macros, 90° profiles, and `lida_shape_key_sweep.py` after each batch.

## Add 52 Perfect Sync channels

1. Duplicate the approved basic poses. Preserve vertex order, base keys, vowels and custom expressions. Use the wearer's left and right. Build eyes and brows, then cheeks, nose and jaw, then lips, teeth and tongue. Keep the existing rig. Add a full facial skeleton only on request.
2. Use `CHANNELS` in `scripts/lida_arkit.py`. Call `audit_channels({part: {key: vertex_offsets_from_rest}})` across all meshes. Shared keys count once. Missing and static keys are listed separately. Helpers are excluded. For bones or shaders, document input mappings and motion separately.
3. Clamp inputs to 0–1. Limit gaze weights to a combined 1 per eye and fade wide and squint during blinks. Test `jawOpen` and `mouthClose` independently so lips can meet with the jaw lowered. Their product can drive a dedicated seal corrective. Avoid driving the jaw twice. Watch the tongue clear the teeth and limit overlapping vowels and funnel poses.
4. [Check gaze between poses](eye-modeling.md), each side alone, smile plus blink, open jaw plus lip seal and a return to zero. If export drops drivers, reproduce mixing at runtime or bake the result. Record reload, device input and destination playback separately.

## Materials to prepare

If images are missing, start with [expression sheets and individual images](expression-sheets.md). Include generation and comparison in the initial plan instead of assuming references exist. Good existing references need not be regenerated.

- Accepted neutral-face mesh and eye, mouth, and expression images made from that same face.
- Matching-camera, matching-scale front, left/right oblique, side, and low-angle comparisons.
- Enlargements marking inner/outer eye corners, upper/lower lids, mouth corners, and lip rims.
- Baseline file, target range, fixed regions, and existing key list.
- Plain and actual-material displays. State each image's role in the [visual handoff](visual-handoff.md).

## Separate problems before editing

Before locking the basic expressions, match the neutral model and approved face reference in angle and scale. Compare the nose, mouth and chin spacing from the front, then the cheek contour from each mouth corner to the jaw in three-quarter view. If the neutral shape needs correction, check it again before building the vowels and smile.

1. If the neutral face lacks the intended roundness, diagnose the baseline instead of hiding it with expressions. Fix it first when it falls within the full-production scope. For a local request such as a wink with a fixed baseline, preserve the neutral face and show local options and their limits.
2. Distinguish folded faces, painted lines, normal artifacts, and exposed cavity interiors using plain color, part colors, and backface views.
3. Build keys on one baseline mesh. Do not transfer vertex indices or whole-face deltas from independently generated faces.
4. Specify the changing region and the band where displacement fades to zero. Revalidate old keys transferred to a new baseline face.

## Eye closure

For rigs with eyelid bones, test the bones alone first, then the finished blink through its normal control. At half and full closure, inspect the skin rims, lash roots and visible eyeball separately from the front, 45° and 90°. Hide the lashes briefly and measure any gap between the upper and lower skin rims at the inner, middle and outer lid. Record which control and side produced a gap, a fold or exposed eyeball.

Ordinary blinking and a smiling one-eye closure serve different purposes. The [wink workflow](wink-closure.md) splits only the eye region of a smiling closure from the same baseline into left/right keys, preserving the mouth, brows, opposite eye, and ordinary blink. Repair the source smiling closure line and intermediate motion before splitting if needed.

1. Define the closed-lid line in front view, including heights at inner corner, center, and outer corner.
2. Show eye-local up, depth, and circumferential directions around the eyeball center. Do not confuse them with global facial up/down.
3. Treat eyelashes and painted lid creases as bands; move them while preserving their band shape.
4. Couple the rim with adjacent face rows, gradually returning to the baseline across unmarked skin. Fix the brows within the specified range.
5. Even with a common formula, inspect inner-corner face orientation and gaps on each side independently.

One production example used six upper rows and two lower rows as bands. Choose row counts for the actual mesh; these are not universal requirements. A smiling arc can be specified as a line between endpoints plus a central rise, for example `h(u)=H×(4u(1-u))^1.25`, where `u=0` is the inner corner, `u=1` the outer corner, and `H` the rise at center. Keep height and closure amount as independent parameters. Merely pushing the lower lid upward often creates a straight line crossing the iris midway. Map upper/lower lids and both corners to the same closure curve.

### Adapting to each character's eye shape: avoid naive global X-rotation and map real rim curves across `u ∈ [0, 1]`

Because eye slant, curvature, and facial wrap vary by character (droopy, upturned, or large stylized eyes), do not close eyelids purely via a global X-axis rotation around the eyeball center. Because the outer eye corner wraps further back along the temple (`+Y` depth) with a shorter forward radius component than the inner corner, the same rotation angle drops the inner side strongly while **stalling the outer corner upward into an unintended upturned slant**.

- **Measure real rim curves from skin and eyelashes separately**: Sample the character's actual upper/lower facial skin rim across `u ∈ [0, 1]` (inner to outer corner), and map both lids to a target closure curve `Z_target(u)` preserving the character's natural `Basis` corner tilt (`ΔZ_basis`). For separate 3D eyelashes, anchor local thickness relative to **the eyelash mesh's own lower curve `Z_lash(u)`** rather than the skin rim—sharing the skin height offset causes inner-corner lash tips to spike upward into a hooked notch.
- **Socket-bounded width and post-blend spherical shell clamping**: Bound horizontal fade inside the real socket skin so temple/hair-edge cheek skin outside the outer corner is never pulled backward into side hair strands. After blending displacements, clamp lid vertices (`w > 0.1`) forward (`-Y`) to a minimum eyeball-sphere shell radius so polygon chords never clip the eyeball surface (never push cheek skin backward past its rest `-Y` depth). Optionally pair final closure (`0.70 → 1.00`) with a few millimeters of `+Y` retraction on eyeball/highlight/eye-shadow meshes to prevent bulging and guarantee zero leaks.

## White inner-corner lines, holes, and folds

![Original schematic: the eyelid rim and first neighboring row share a local transform, which fades across outer rows](../../assets/eyelid-band-follow.png)

The shared Japanese diagram illustrates a possible white-band cause: mismatched motion between the rim and adjacent faces. It is not a successful production mesh or a universal required row count. The rim and first row share local axis position, rotation angle, and radius change; this does not mean translating every vertex by the same vector. For fixed regions, fade bands, and intermediate checks also applicable to mouths, see the [local mouth-key diagram](mouth-shapes.md#procedure).

- If the rim moves while the next row moves in another direction, intervening faces twist and expose a white band.
- Give the first neighboring row the rim's local rotation, axis position, and radius change, then weaken the transform from subsequent rows outward.
- One production example gave the second row about 50% follow and returned to baseline over roughly 10–20% of eye width.
- Aligning the lower rim to the upper rim moves along eye-local up; do not confuse it with moving into depth.
- To repair a folded face, fix the rim, upper lid, inner wall, and brow while moving only the faulty lower faces in small increments.
- Applying one side's successful upper/lower limits directly to the other can create a different hole or line.
- A “no holes” finding depends on sampling detail. Reinspect suspicious intervals with close-ups and finer intermediate values.

## Sad and gentle eyes

For each emotion, compare the neutral face with the expression at 50% and 100% using the same full-face framing. Record which emotion you read at each strength, then inspect the eyes close up. For sadness, check how far the outer corners drop, how much iris the lower lids cover and whether the gaze shifts as intended.

- Specify inner corner, center, outer corner, and a smooth curve between them instead of deriving height only from a fixed fraction of available closure.
- Lowering only the outer corner often makes the contour unnatural. Preserve the original curvature and adjust its height relative to the inner region.
- If raising the inner corner reveals previously hidden eyeball, reconsider surrounding downward motion as well as the rise amount.
- A correction made with fixed brows is not completion of the entire brow-inclusive expression.

## Mouth profile and visible teeth

- A mouth can be round in front yet angular in profile if its corners pinch into depth. Preserve front-view width/height and adjust lip-rim depth separately.
- In one example, a particular vowel's rim depth changed by up to about 0.35 mm, with the same displacement applied to two adjacent lip rows.
- That amount is an example. Establish mouth size, units, and face spacing before choosing a value.
- Check painted mouth lines and inner-wall color too. Rolling the entire lip inward to hide a line easily creates new intersections; instead, in the same version where the mouth is cut open, repaint the baked mouth line with local skin/lip color via [partial texture touch-up](texture-touchup.md#3-paint-with-local-colors) and let the lip-seam groove and lip-return fold form a natural closed-mouth line through shading (verify both zero leftover line in base-color-only renders and a readable shadow line in shaded renders).
- If an inner mouth-pocket wall stays narrower than the open rim, oblique and plain-shaded views expose crescent blocks at the corners; conversely, pinning the front edge while pulling only the rear wall sharply outward tilts face normals across two-tone toon thresholds and draws vertical shade lines inside the dark cavity. Retract a two-stage pocket (skin-colored lip return plus dark rear wall) at a shallow dome angle (see the [mouth-rim smoothing schematic](../../assets/mouth-rim-smoothing.png)).
- Choose a [dental target per expression](mouth-shapes.md#dental-placement-by-expression) before comparing mouth poses. Preserve approved lips. Test clearance and visible exposure separately.
- Inspect teeth at closed, intermediate, and open values. Hiding teeth for every vowel changes vowels that need them visible. When adding a 3D tongue inside the mouth, build a closed-manifold dome mesh coordinated with clean upper-incisor visibility, inward-tucked rear teeth, and downward/backward lower-teeth retraction.
- See [mouth shapes](mouth-shapes.md) for mouth-only keys and a fixed jaw.

## Shadows, painted lines, and separate parts

- After changing skin, inspect overlying shadow and line parts. Measure sinking below skin separately from floating above it.
- Change only the required expression deltas; do not move the neutral face and other expressions together.
- When forehead skin textures contain baked eyebrow shadows, moving only 3D brow parts leaves a double-eyebrow ghost behind; couple 3D brows and forehead skin in one harmonic/biharmonic field.
- Rotate separate 3D eyelash cards around the corresponding eyelid closure axis rather than translating them straight down, which protrudes as black spikes in side/oblique closed-eye views. Because unconditionally rotating an open root can expose its interior, tune upper/lower rim overlap and eyeball-sphere clearance together.
- **Retract 3D double-eyelid creases and remove baked eyelid/socket stains**: Leaving a separate 3D double-eyelid strip visible over closed lids draws an unintended extra line, and leftover baked lash shadows, crease strokes, or remnant sclera/iris pixels on the facial mesh's eye socket stretch into muddy smudges or false eye-leak spots when the lids close. Retract 3D creases cleanly behind the eyelid skin (`+Y`) on closed-eye keys (`blink`, `happy`, etc.), and locally inpaint dark smudges plus white-sclera/yellow-iris remnants on facial skin UVs from clean neighboring skin (preserving 3D brows and separate eyeball meshes).
- **Depth-only (Y-axis) outward-only pure Laplacian smoothing for eyelid dents and crease re-projection**: Three-axis smoothing on eyelid skin easily introduces `fold`/`ripple` artifacts, while Taubin's inflation pass tends to rebound dents back inward. Keep X/Z coordinates locked and apply **depth-only (Y-axis), outward-only (`-Y`) pure Laplacian smoothing** (e.g., `lida_facial_builder.py smooth-eyelid-depth`) so dents flatten forward without ever sinking toward the eyeball (`+Y`). After smoothing, re-project 3D double-eyelid creases forward onto the smoothed skin via BVH in `Basis`, and tuck them upward and behind the skin (`+Y`) on closed-eye keys.
- Confirm from the expression sheet whether left/right one-eye closures (`blinkLeft`, `blinkRight`) should be smiling winks or gentle closures matching ordinary `blink` (`blinkLeft + blinkRight = blink` with zero shared moving vertices across a central fixed band).
- If painted lid lines move with gaze, separate lines fixed to the face from patterns belonging to the eyeball.

## Inspection order

### Five-pillar expression audit adaptive to eye shapes

![Original schematic summarizing the five-pillar facial expression audit for adaptive eyelid closure, clean creases/sockets, smoothed mouth rims, teeth, and zero leaks](../../assets/eyelid-closure-audit.png)

Rather than fixed coordinate or angle cutoffs, measure relative to each character's own `Basis` baseline across the five pillars below:

1. **Pillar 1 (Closure tilt, undeformed iris, corner skin fit & smooth lash arch)**: Compare `blink` inner-to-outer corner height tilt (`ΔZ_blink`) against `Basis` tilt (`ΔZ_basis`) to catch outward corner stall immediately; verify `blinkLeft + blinkRight = blink` with zero shared vertices and positive front-facing eyelid normals. If an outer eye-corner gap is visible, do not stretch the eyeball mesh (sclera/iris) laterally to fill it—because iris patterns often extend across the outer hemisphere, deforming the eyeball distorts the iris and causes lower-lid or closed-lid poke-through. Keep eyeballs undeformed and instead bring the facial outer eye-corner skin smoothly inward to hug the sclera margin, verifying undeformed round irises, seamless corner closure, and zero lower-outer protrusion via raycast and front eye close-up; smooth the baseline lash curve polynomially and map across the full eyelash width rather than clamping at skin ends so smiling (`happy`) lash arches stay distortion-free.
2. **Pillar 2 (Crease retraction & zero closed-lid texture stretch bleed)**: Verify in **1:1 full-scale, uncropped front macros of closed-eye keys (`blink`, `blinkLeft`, `blinkRight`, `happy`) framing both eyes edge-to-edge without clipping** that 3D double-eyelid creases retract behind lid skin (`+Y`) at full closure, zero leftover white-sclera, yellow/orange-iris, dark eyeliner/blue-gray shadow smudges, or white lash fringes stretch across the elongated upper-lid UV skin region (cleaning any remaining baked 2D traces via harmonic inpainting from clean neighboring under-brow/cheek skin rather than flat paint), and closed upper-lid rendered color/brightness matches adjacent cheek skin seamlessly.
3. **Pillar 3 (Mouth-rim density, corner rounding, clean lips/cavity, closed-mouth 3D shadow, full-arch teeth, drivers & raycast poke-out)**: Check mouth-rim edge-length density (`p90` threshold), mouth-corner opening convergence ratio (smooth bell-shaped rounding with zero boxy or diamond steps), and zero non-manifold edges; verify zero face-centroid dark stains on forward-facing outer lip faces and zero leftover blue cavity faces; verify **closed-mouth `Basis` 3D lip-seam groove + slight upper-lip overhang produces measurable shadow contrast against surrounding skin** in front close-ups even after painted mouth lines are removed; verify presence, armature binding, and rest-state lip/chin clearance of gentle elliptical-arch upper/lower base teeth meshes built at **full arch width (reaching near mouth corners) and full enough vertical height** (with lower teeth set behind measured chin-hollow skin, and zero raycast protrusion against face/cheek/chin across `Basis`, `aa`, `ih`, `ou`, `ee`, `oh`, `happy`, and `surprised`), verify in wide-open front and 45° oblique close-ups that upper and lower dental arches are not overly short or cut off (handling subtler normal speech visibility or `ou`/`oh` concealment via shape keys/teeth bones rather than shrinking the base mesh), verify non-scripted `AVERAGE` driver synchronization (`SCRIPTED = 0`, invalid `= 0`) across teeth/eyelash/eyeball shape keys, and upper-lip lead in 90° profile.
4. **Pillar 4 (Intermediate sweeps & Color-ID + raycast zero leaks)**: Verify positive eyeball clearance across `0 / 10 / 25 / 50 / 75 / 100%` and `happy`, plus **zero eyeball leaks** in both flat-emission Color-ID renders (`Strength = 1.0` to avoid highlight clipping) and dense `scene.ray_cast` grids (distinguishing texture-stain false leaks from actual mesh-gap eyeball leaks).
5. **Pillar 5 (Multi-angle, 90° profile, high-contrast raking-light clay, numeric sweep & reload)**: Never approve from distant full-face renders alone. Inspect **1:1 full-scale, uncropped macros** of eye close-ups (front framing both eyes edge-to-edge without clipping, 45° oblique, 90° side), mouth close-ups (front across all vowels for rounded arches, left/right 45° oblique, 90° profile, low angle), and **exact 90° side profiles for primary expressions (`neutral`, `blink`, `happy`, `aa`, `oh`, `ou`)** (verifying upper-lip lead and horizontal closed-eyelash alignment) in both actual materials and **high-contrast raking-light clay shading** (low ambient fill with strong directional side/top key lighting so lid rippling or cheek melting is never washed out by flat misty gray clay) to spot angular rims, tent creases, brown/blue lip smudges, tooth arch cutoffs or chin poke-through, and eyelash spikes. Re-run [`lida_shape_key_sweep.py`](model-tools.md) on rechecks to gate folds, surface `ripples`, and crossings, then verify key-0 reset and preservation after save/reload and in the target runtime.

1. Explicitly document key combination rules (vowel sum ≤1, same-eye blink plus wink ≤1, or `e` / `1-e` transitions) and sample any suspicious intermediate interval more finely.

## Advanced: Non-destructive facial rig, dedicated bones, and facial animation (the Elyse example)

![Original schematic showing the non-destructive 4-layer facial and hair rig, C² cheek-to-jaw weight smoothing, and mutually exclusive normalized facial animation blending](../../assets/facial-rig-animation.png)

When extending a character for video production, UE/Unity, or manual keyframe animation inside Blender without damaging existing shape keys or detailed face bones, combine the following architecture, acting, and audit practices established in the Elyse example (treat bone counts and layer names as production-specific choices rather than universal defaults):

1. **Non-destructive 4-layer bone architecture**
   - **`Body` (always visible)**: handles full-body skeleton, hands/fingers, and outfit physics, remaining unaffected by facial posing or face-only resets.
   - **`Face_Master` (always visible, non-deforming `CTRL_*` + cheeks)**: places `CTRL_Eye_Target` (eye tracking) and master controls for brows, mouth, and jaw as non-deforming bones (`use_deform = false`) that additively drive detailed bones via built-in constraints, alongside optional cheek-puff deform bones.
   - **`Hair_Face` (toggleable front/side hair & ahoge sway)**: separates sway deform bones for front, side, and cowlick hair under the head bone. Crown and rear hair stay fixed to the head bone at `1.0` so hair never detaches from the scalp, and colocated UV-seam vertices share identical weights for zero seam tearing during sway.
   - **`Face_Detail` (hidden by default, toggled via UI)**: groups deform bones for brows, lids, outer corners, lash tips, upper/lower lips, mouth corners, and jaw, plus dedicated extensions for a **nose bone**, a **3-segment tongue chain (root/mid/tip)**, and **independent upper/lower teeth bones** that layer onto jaw rotation.
2. **Gaze tracking, automatic eyelid follow, optional UI controls & non-scripted rule**
   - Provide an influence control (`EyeTrack_Influence`) on `CTRL_Eye_Target` and `Auto_Eyelid_Follow` so upper lids, 3D creases, and eyelashes subtly track vertical gaze shifts without exposing upper sclera.
   - Any optional helper panel should keep Blender registration user-driven and provide detail/hair visibility toggles, sagittal-plane mirror symmetry, automated blink keyframing, shading presets, and a **face-only reset that preserves body poses** across all facial bones, shape keys, and custom properties—strictly using built-in drivers/constraints (`SCRIPTED = 0`).
3. **C² cheek-to-jaw weight smoothing and dedicated wide-shout shape keys**
   - Abrupt jaw-weight falloff across the mid-cheek causes dimple dents and horizontal shadow streaks during wide openings or open smiles. Redistribute jaw weights across the upper cheek and oral margin with C² continuity while keeping UV-seam duplicate vertex weight deltas at `0` and neck/eye/ear boundary leakage at `0`.
   - When adding dedicated battle-shout / wide-opening keys, synchronize shape-key counts across both the face mesh and oral-interior mesh, combining modest jaw rotation with lower-lip sliding, strict upper-lip lead (`+`) in 90° profile, clean containment of upper/lower teeth and tongue, and zero white-eye bleed when paired with blinks or eye tracking.
4. **Mutually exclusive / normalized blending for facial animation (no double-stacking) & review**
   - **Exclusive / normalized transitions**: never add closed-mouth emotion keys (`angry`, `pout`, `smug`, `happy`, etc.) on top of active lip-sync vowels or bone mouth openings (double-adding displacements twists lip rims, floats teeth/tongue inside the cavity, and creates cheek streaks). Interpolate phoneme and expression states with normalized blends `A * (1 - w) + B * w` so total weight never exceeds `1.0`.
   - **Layer emotions through the upper face rather than stacked mouth keys**: convey angry dialogue by driving brow/lid bones plus `browDown`/`eyeSquint` and subtle nose-bone tilt while letting the pure lip-sync track drive the mouth. For surprise, avoid over-driving legacy puckering surprise shape keys that fold outlines; combine clean open-vowel/bone mouth shapes with `eyeWide` and `browInnerUp`.
   - **Layered acting & frame-level verification**: layer `CTRL_Eye_Target` saccades, natural blinks/winks, slight head/chest anticipation, and `Hair_Face` sway above the normalized facial track. Review full runs with contact sheets AND close-up stills at failure-prone transition frames (dialogue cutovers, shout/anger peaks, immediately after wink-to-smile transitions) alongside teeth/tongue/cheek/hair-seam checks.
5. **Non-destructive extension audit gate**
   - Confirm untouched baseline protection via SHA256 hashes from pre-extension backups, zero delta on base-mesh vertices and existing shape keys, negligible rest-pose evaluation delta, zero UV-seam splitting, `0 px` Color-ID closed-eye leaks across all angles, and body-preserving face resets.

## First request

> Use this neutral face as the baseline and modify only the specified eye/mouth region. Design its contour, neighboring face rows, and intermediate motion together. Use the diagram's local coordinates to specify displacement and the return-to-baseline band. Preserve fixed regions and excluded keys. Compare each side in close-up, intermediate values of individual keys and combinations, and return after saving. Report candidates, verified improvements, and remaining issues separately.

## Scope of the results

Production examples locally improved closure lines and mouth profiles, but fine inner-corner gaps, points at mouth corners, and intermediate tooth exposure required separate checks. A local face pass does not establish whole-body attachment, gaze, export-format, or in-game acceptance. Design preferences are collected in [Lida's design notes](lida-design.md).

## 8-1C Integrated performance from reference footage

Optional external generation belongs to 8-1A. Inspect dental arches alone and in the face in 8-1B. Combine the latest eye and mouth versions in a separate scene. Mark onset, peak and release in the existing video. Offset brows, lids, corners and jaw without copying distortions or camera resets. Default new channels to zero. Reopen and check neutral, isolated and mixed poses, reset and contact throughout playback. Report bone-only findings separately. Review the exported outlined toon orbit [acting] and a synchronized [acting-compare] when footage exists. Leave controls untouched for inspection-only tasks. Keep extensions in 8-2.
