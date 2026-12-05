# Mouth shape keys with a fixed jaw

[日本語 / Japanese](../mouth-shapes.md)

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
7. Compare individual keys, intermediate values, and combinations, then save/reopen.

## Concrete adjustments

- Parameterize width, vertical opening, and depth projection independently. A front view cannot establish depth.
- Move lip rims and neighboring faces continuously instead of pulling mouth corners as isolated points: include auxiliary crease/bevel vertices and painted second-row corner tips in the parametric target curve so uncontrolled bevel points do not form a sawtooth rim or leave pink horizontal marks beside narrowed mouths (see the [mouth-rim smoothing and two-stage pocket schematic](../../assets/mouth-rim-smoothing.png)).
- Avoid `sin(π/2·s)` width-narrowing profiles (whose zero slope at the corner locally compresses skin right outside the corner into vertical pinch creases) and $\sqrt{r}$ tip profiles (whose infinite slope creates sharp corner horns). Convolve a uniform linear width scale plus smooth outer decay with a Gaussian kernel, paired with $(1 - s^2)^p$ oval opening curves.
- When fairing surrounding cheek and upper-chin skin, first-order Laplacian smoothing ($\Delta u = 0$, membrane interpolation) kinks gradients across the boundary curve and leaves tent-like creases on coarse meshes. Solve a cotangent-Laplacian thin-plate spline / biharmonic system ($(L^T L + \varepsilon L) u = 0$) driven by the **exact final rim displacement** after all corner adjustments so displacement decays with $C^1$ continuity.
- When unzipping painted corner grooves and building an inner pocket, follow actual UV seams and anatomical groove edges (removing orphaned `wire_edges` afterward) and build a **two-stage inner pocket**: a front lip-return band using the skin/lip material (inheriting loop UVs) plus a rear dark cavity wall. During openings, tuck the central first bevel behind the lip and retract the rear wall slightly wider than the open half-width at a shallow dome angle (sharing part of the lateral shift across the inner return row) to prevent both exposed corner crescents and two-tone toon vertical shade lines while maintaining clearance behind outer cheek skin.
- For a different face size, compare proportions to mouth half-width rather than copying millimeter values.
- Add an outer fade band so displacement does not leak into cheeks, nose, eyes, jaw outline, or neck.
- Inspect inner lips and boundaries with teeth/tongue. A correct opening outline can still contain intersecting inner faces.
- If the target cannot be reached with a fixed jaw, show the difficult area in comparisons instead of silently loosening preservation conditions.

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
   - Avoid elongating the face through excessive jaw rotation; combine modest jaw rotation with lower-lip sliding along the jaw for vertical openings (`a`, `o`, open smile). In strict 90° profile, maintain upper-lip lead (upper lip forward of lower lip) except in intentional poses such as a pout.

**Checks and cautions**

- Verify: zero coordinate delta outside the subdivided zone; preserved UVs, lip lines, and rest faces; zero new non-manifold edges or T-junctions; zero weight difference within UV-seam clusters; zero neck-boundary shift under jaw rotation; zero lower-lip pull when moving the upper lip; reduced 2D lip-rim corner angles; upper-lip lead and zero oral penetration across front, oblique, and 90° side views (including gray background); and pure-bone free acting with all shape keys at 0.
- Forbid `SCRIPTED` drivers and use only safe built-in drivers. If view-correction keys exist, zero them during standard evaluation so raw 3D geometry defects are inspected first.

## First request

> Create mouth-only shape keys on the closed-mouth baseline from the vowel reference models. Do not rotate/translate the jaw bone. Preserve jaw outline, cheeks, nose, eyes, neck, and everything outside the mouth. Adjust lip rims, neighboring faces, and mouth interior continuously; state width, opening, depth, and fade range. Compare individual keys, intermediate values, vowel blends, and return after saving. State the input-sum rule.

## Verified scope

The production demonstrated local mouth-key creation with jaw/outside-mouth fixation and checked the specified deformation conditions. This alone did not approve tooth roots, tongue, every expression combination, whole-body attachment, VRM, or in-game appearance. Fix the baseline-face version before making expressions. See [process dependencies](process-index.md) and [Lida-specific design](lida-design.md).

The local-subdivision and expression-bone variation was verified on one separate anime-style humanoid production (Blender 5.3, rigged authoring data in both toon and standard PBR variants) through automated audits (topology, UVs, weights, and driver health) and visual inspection of multi-angle comparison sheets and motion videos. Final rendering and expression behavior in external viewers after VRM 1.0 export, general reuse on other base bodies or topologies (extreme low-poly or non-anime), and simultaneous use with VRM SpringBone physics were not verified.
