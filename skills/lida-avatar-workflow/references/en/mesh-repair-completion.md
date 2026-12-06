# Repair broken meshes and complete missing faces or volume

[日本語 / Japanese](../mesh-repair-completion.md)

**Identify the cause and openings to retain, then repair only the necessary region from a healthy boundary.** Closing every hole, welding everything, or subdividing cannot distinguish missing faces, wrong connections, and motion-induced collapse. When source topology is already healthy, do not run full retopology; use the [three-stage audit gate in deforming topology and weights](mesh-weight.md#retopology-is-off-by-default-three-stage-audit-gate-reject-regressions) to judge need and reject regressions.

[Process index](process-index.md) · [Displacement and fixed regions](adjustment-methods.md) · [Skirts and hidden body](skirt-hidden-modeling.md) · [Deforming topology and weights](mesh-weight.md)

## Define goals and inputs first

Carry over intended use, viewing distance, required motions, and destination from [quality goals](quality-goals.md). Routine work does not need repeated approval.

> Starting example: repair [region] of the input while preserving accepted contours and required openings. Fix [connection loops, excluded shape, materials] and show the changed region and fade width. Compare matched front/side/rear/section views through neutral → intermediate → required maximum → return for steps, inversion, splits, and visible penetration. Finish this stage with attribute remapping and save/reload; record destination verification separately.

- **Original and working copy:** record input version, units, left/right/front/back, reference pose, and dependencies such as bones, keys, and modifiers. Do not fill holes directly in the protected original.
- **Shape references:** accepted front/side/rear and connection close-ups; same pose with clothing visible and hidden.
- **Problem scope:** parts, faces, times, visible directions, fixed boundary, edit range, and smooth return band.
- **Motion/output conditions:** required bends, twists, expressions, onset/return, destination, and export format.

Label undocumented areas as estimates. Deliver repaired model, change-region diagram, matched comparisons, attribute mapping, saved-file/export results, and open items.

## 1. Classify what looks like a hole

![Original repair selection schematic: K1 orientation/display; K2 local missing faces; K3 two-boundary connection; K4 local rebuilding/missing volume; retain intentional openings](../../assets/mesh-repair-selection.png)

The shared Japanese diagram explains repair choice. It is not a successful actual-model repair, recommended counts/layout, or an automatic repair feature. **K1** checks orientation/display, **K2** fills a local gap, **K3** connects matching boundaries, and **K4** rebuilds local topology/volume.

| Observation | First check and repair choice |
| --- | --- |
| Invisible only from behind, or only a dark line (K1) | Inspect plain/wireframe/front-back face displays. If geometry exists and is healthy, fix normals, one-sided display, outline, or image; do not overlay new faces |
| Connected faces have a neutral-shape step/dent | Locally correct coordinates/section and fade displacement toward the fixed boundary. Do not rebuild if existing topology suffices |
| Small missing area enclosed by healthy faces (K2/P1) | Check boundary and surrounding curvature; add a local patch |
| Two boundaries intended to connect are separated (K3/P2) | Establish partners, point correspondence, and loop order; bridge with a face band. For a coincident seam, also compare merging corresponding points |
| Widespread wrong connections, collapse, or slender faces (K4/P3) | Keep a healthy outer boundary and locally rebuild face flow |
| Missing volume such as torso, arm, or scalp base (K4/P3) | Design volume from connection sections and multiple angles. A planar small-hole cap is insufficient |
| Neutral is good but motion tears/collapses | Diagnose bones, weights, face flow, keys, and controls. Do not patch the deformed pose; repair baseline and deformation together if needed |

Waist openings, hems, cuffs, slits, designed mouth/eye openings, thin-cloth edges, and hair-card edges are not defects merely because they are boundaries. Do not weld intentional overlaps between separate parts or locks of hair.

When one part is assembled from many small pieces, finish welding (merging coincident vertices) per piece, and do not weld the whole part after combining. Vertices of touching pieces get merged too, leaving edges shared by three or more faces (they appear as branch edges in `audit`). Also, a quad containing three collinear vertices becomes a zero-area triangle when split, and shows as a degenerate face. If the destination triangulates the mesh, split into triangles first and remove the zero-area faces.

UV seams, material boundaries, and hard-normal boundaries differ from geometric holes. Export may split vertices: if positions/deformation agree and the seam stays shut, point count alone does not establish a hole.

## 2. Establish a healthy boundary in neutral

1. On a duplicate, match reference pose/all-key state and switch plain, wireframe, and face-side displays. If only shading is faulty, use [material diagnosis](accessory-materials.md).
2. Identify backfaces, duplicates, unnecessary internal faces, and connections to wrong layers separately. Do not patch over retained overlapping faces.
3. Select a healthy surrounding boundary with sound position/flow. Preserve its vertices and neighboring faces; mark the rebuild extent with numbers/colors.
4. Inspect front, side, rear, and sections together to decide thickness, curvature, orientation, and layer order. Looking closed in one view is insufficient.
5. Separate coordinate correction on existing topology from adding/removing vertices/faces. The latter includes remapping UVs, weights, keys, etc.

Repair does not require preserving total vertex count. Separate excluded regions to retain from regions to change/remap. If destination or existing-key constraints make rebuilding difficult, explain why and show alternatives first.

## 3. Construct faces from the boundary

![Original boundary-repair schematic: P1 local small-hole patch; P2 connecting matching boundaries; P3 rebuilding inside a healthy perimeter](../../assets/mesh-boundary-repair.png)

In the shared Japanese diagram, **P1** patches a small gap, **P2** bridges matched boundaries, and **P3** locally reconstructs inside preserved healthy edges. Numbers are example corresponding points. Choose actual vertex/loop counts from spacing needed for curvature and deformation.

### Repair without rebuilding faces

- For reversed orientation as in K1, orient toward the intended front side. Do not uniformly make every object outward-facing without understanding inner surfaces or single-sided cloth.
- For coordinate corrections, move the symptom center and smoothly return displacement to 0 at the fixed boundary. A front-view push must not destroy side thickness.
- Even with unchanged topology, identify where to preserve baseline/key-relative deltas and which corrections to rebuild. Smoothing must not conceal wrong connections or missing geometry.

### K2/P1: patch a small hole

1. Trace the surrounding edges: confirm one full boundary with no edges from another layer. Exclude openings that must remain.
2. From boundary relief and neighboring tangents, define the patch bulge in section. Do not cut round body volume off with a flat cap.
3. A small nearly planar gap may permit simple filling. On curved/deforming regions, divide faces and join neighboring flow; do not settle for one large polygon.
4. With grid filling, inspect vertex order/start position and repair diagonal twisting or slender faces converging at the center.
5. Check orientation, tiny-area faces, duplicates, and triangulation diagonals; compare for boundary steps/sharp shadows.

Blender example: on a scoped copy, select only the hole boundary and try **Grid Fill**.

- Use it for roughly quadrilateral enclosures or matching opposite sides that can become a face grid; do not directly apply it to arbitrary large holes or missing volume.
- Adjust `Span` for grid arrangement and `Offset` for the starting correspondence; inspect flow into surrounding P1 rows.
- Set curvature/density separately. An automatically produced grid is not automatically completed joint topology.

See [Blender: Grid Fill](https://docs.blender.org/manual/en/latest/modeling/meshes/editing/face/grid_fill.html) for selection/operation details.

### K3/P2: bridge two boundaries

1. Name the loops A/B and corresponding landmarks such as front A0/B0. Match points on the same side, layer, and front/back position.
2. Align traversal order; check that A0→B0, A1→B1, etc. do not cross. Correct twisting caused by an offset start.
3. If counts differ, locally subdivide/clean the needed side or design a gradual density transition. Do not force correspondence by bulk nearest-point merging.
4. For separated loops, build a band with enough rows for curvature/thickness. For a coincident continuous seam, merge only corresponding points while preserving UVs/hard edges.
5. Inspect orientation, section steps, winding, slender faces, and duplicates. Retain intended separation such as seams, separate parts, or overlapping hair locks.

Inspect face-flow direction and inward folding as well as point distance. If loops only visually overlap, verify they do not separate during motion.

Blender example: remove unnecessary faces, select only the two intended edge rows, and use **Bridge Edge Loops**.

- It can connect edge chains as well as closed loops. Do not include another layer or openings to retain.
- Use `Twist` to adjust starting correspondence. Equal counts still twist if A0/B0 landmarks are misaligned.
- `Merge` combines corresponding rows rather than adding a band. Select it according to whether that is the intended construction.

Forcing equal counts is not a prerequisite. See [Blender: Bridge Edge Loops](https://docs.blender.org/manual/ja/5.2/modeling/meshes/editing/edge/bridge_edge_loops.html) for connectivity/operations.

### K4/P3: rebuild locally or complete volume

1. Remove the faulty area back to a healthy perimeter and preserve excluded regions. Global remeshing is not the default.
2. Block out missing body/base volume from connection sections, artwork, the other side, and other references. Do not blindly mirror asymmetric design.
3. Match front/side/rear contours and sections. Diagram verified shape separately from hidden estimated shape.
4. On bending regions, align rows with [deformation-band face flow](mesh-weight.md), blending density/curvature gradually into the healthy perimeter.
5. When fitting body under clothing, retain joint volume and removal/replacement requirements. A scalp base must avoid visible skin/moving eyelids and fill only missing regions.

Uniform cylinders for hidden body or skin-colored paint for missing hair volume leave problems in motion/other views. Check geometric continuity with neck/head/torso and required thickness.

## 4. Remap new faces to deformation and images

After adding/removing vertices/faces, do not copy keys/weights using old indices. Align source/target reference pose and coordinates; identify unchanged points versus points needing correspondence. Choose transfer based on same-side corresponding faces, surface positions, or another explicit mapping.

| Item | Concrete action |
| --- | --- |
| Connectivity/normals | Inspect duplicates, wrong joins, inverted faces, custom normals, and sharp edges. Rebuild needed smoothing/normals and inspect triangulated results |
| UVs/materials | Assign new-face UVs and per-face materials. Inspect checker stretch, inversion, seams, and actual pattern direction; preserve intentional overlap |
| Weights | Interpolate from same-side/same-region/same-layer faces and blend into existing connection-loop proportions. Do not pick the opposite side or a nearby different layer; normalize deform bones only |
| Expression/corrective keys | Check each key's influence scope and give new vertices required displacement. Verify 0 delta for excluded keys. Neither leave all new points at baseline nor force motion into every key. Record transferred, rebuilt, retired, and tested keys |
| Other attributes | Set vertex colors, AO, masks, normal groups, and other shader/control attributes on new points/faces |
| Support/constraints | Update hidden support surfaces and Surface/Mesh Deform correspondence; rebind in the reference state if needed. Check double transforms |
| Baking/export | Rebuild shape-dependent AO etc. where needed. Preserve source images and verify new parts are included in export selection, material assignment, bones, and keys |

When body completion uses clothing weights as a guide, do not transfer clothing secondary-motion bones directly into the body. Likewise, scalp base and neck skin need not follow identically merely because they are close: establish head/neck roles.

Even coordinate-only changes do not automatically preserve correct relative keys, dependent parts, or old AO. Use [UV/image correspondence](adjustment-methods.md) and [saved-version matching](visual-handoff.md).

A whole-mesh snapshot hash normally changes when vertices/faces change. Keep correspondence from original healthy points/faces to repaired geometry and compare allowed-change and preserved regions separately. Equal old indices do not prove correspondence. Report evidence for excluded-region preservation and validation of new faces.

## Welding split-part seams and bend hollow audits (mandatory pre- and post-rig)

![Original schematic showing exposed cavities under bent poses from unwelded split seams, UV-preserving welding vs overlapped layer boundaries, the five-joint bent-pose audit, and continuous chin curve checks](../../assets/part-seam-weld-audit.png)

After Tripo split-part generation, upper/lower or limb retexture splits, or head-to-neck swaps, open cut edges can look closed in the T-pose yet gape open into hollow interiors the moment joints bend. Always insert this step before rigging (stage 4) and re-audit after rigging (stages 5, 7–8, and pre-export):

1. **Detect open boundary edges and disconnected shells**: list single-face `boundary_edges` and closely facing disconnected seams (e.g., `<= 3.5 mm` apart at the waist, shoulder-to-arm-to-wrist, thigh-to-knee-to-ankle/boots, and lower neck). Never run global blind vertex welding across the whole mesh, which fuses separate cloth layers or hair cards into non-manifold branches.
2. **Weld continuous seams while preserving UVs; overlap intentional layer borders with synced weights**:
   - **Split cuts that belong to one continuous surface** (waist/torso, upper-arm/forearm, leg/tights cuts): weld or bridge matching boundary vertices while keeping UV loops and material slots intact, and synchronize/average bone weights across the seam.
   - **Intentional layered boundaries and openings** (collar vs. neck, cuffs, boot tops, hems, mouth/eye openings): preserve the boundary separation, give the outer garment an inward return cuff plus overlap (e.g., `1.5–2.5 cm`), and blend bone weights on the inserted neck/limb end to track neighboring collar/limb bones cleanly.
3. **Require a five-joint bent-pose hollow audit after rigging**: never pass rigging on T-pose stills alone. Actually bend the armature into **(1) waist forward bend (~35° + twist), (2) raised shoulders + 90° L/R elbows, (3) 90° L/R knees, (4) ~30° ankle flex, and (5) ~25° neck tilt/nod**, inspect front/back/side close-ups for zero exposed cavities or tears, and confirm clean return to Rest `0`.

## Check normals and face orientation

Generated meshes mix faces with reversed winding, vertices whose custom normals point inward, and single-sided thin membranes. What looks like a hole, dirt, or a dark square can be orientation rather than shape. Check before adding faces or moving vertices.

**How to tell**

1. **Render the same camera with and without backface culling and count differing pixels.** What disappears only with culling is a reversed face or a single-sided membrane.
2. **Cast a ray from the visible pixel and report the order of faces hit, their orientation, and corner normals.** One pass tells whether a gap, dark square, or fragment is a flip, alternating overlap, or a poke-through. Build the ray from the pixel using the camera matrix (converting to world positions by hand confuses left and right).
3. **Place an unlit render next to a plain shaded render.** Flat lighting does not show normal errors; a dark square only in the shaded render points to corner normals.

**Three kinds and fixes**

| Kind | Appearance | Fix |
| --- | --- | --- |
| Reversed winding | Disappears with backface culling | Orient the face toward the side visible from outside, decided by casting rays in many directions from the face center and summing the open directions |
| Custom normal pointing inward | Dark squares or blotches in shaded renders | Fix only corners that are visible from outside and point inward. Do not apply globally |
| Single-sided thin membrane (fins, cloth edges) | Vanishes from behind | Add a flipped copy very slightly behind. Not needed if the destination renders back faces |

- **How the Elyse example decided**: for closed parts such as the jacket, sleeves, hair, and boots, the orientation of each face was decided by whether its front or back is visible from outside. The skirt and hem were oriented toward the outside of the body per connected piece, and the tied hair per piece toward the more visible side. Single-layer cloth is visible from both sides, so its material was kept double-sided (double-sided in the VRM material as well).
- **Do not fix every normal that disagrees with the face normal.** Generated hair has many faces with reversed winding where the custom normal is the correct one; applying it globally changed shading along strand edges.
- **Exclude faces visible from both sides (single-sheet strands, single-layer hems) from automatic tests.** The "visible from outside but facing backward" test is only for closed thin plates; on a single sheet of cloth it flipped correct faces into a checkerboard of holes.
- **When front and back faces share vertices, those vertex normals face one side and darken the other.** Mark the edges between front and back sharp to split the normals.
- **After moving vertices, rebuild the corner normals there.** Generated models can carry imported custom normals; moving vertices alone leaves old normals and shifts shading.
- **For a band whose rings share ordering, decide orientation once and apply it to all.**
- After fixing, compare before and after not only in the fixed direction but also from the opposite side, to confirm nothing else changed.

## 5. Acceptance, stopping a method, and open items

- **Shape/preservation:** retain required openings and accepted silhouette, thickness, and joining curvature. Compare excluded geometry/UVs/weights/keys with tolerances established beforehand.
- **Neutral/motion:** use matched plain, wireframe, and actual-material views through neutral → onset → intermediate → required maximum → return. Inspect unclothed interiors and ordinary clothed distance.
- **Contact/stretch:** inspect new penetrations by counterpart, self-intersections, excessive stretch, and local inversion/tearing/collapse. Reduced total intersections may transfer the issue to another layer.
- **Saving:** save separately/reopen and reproduce geometry, keys, weights, images, and dependencies. Distinguish this from in-memory success.
- **Export/destination:** reimport exports to compare connections, bones, keys, materials. Separately inspect destination triangulation, deformation, and rendering; list unverified work.

If references are inadequate, correspondence crosses layers, or dependencies/keys cannot be remapped, record the impact, stop that construction, and return to a healthy copy. If two consecutive same-cause candidates fail to improve practical appearance, re-diagnose boundaries, sections, and deformation structure rather than repeating parameter tweaks.

The [bundled helper](model-tools.md) audits structure/values, snapshots/compares, and performs scoped weight normalization. It does not fill holes, regenerate shape, or test surface self-intersection/collision over all motion. Audit success is not visual/motion completion.

## Turn production failures into the next first request

| What happened | Decision to include next time |
| --- | --- |
| Body fitted inside clothes in neutral but emerged in motion | Fix connection ends, interpolate from same-side corresponding faces, and inspect intermediate neck/arm motion |
| Inflation/weight edits did not repair crotch fold-in | Rebuild lower topology against actual body faces; do not reuse old corrective keys without validation |
| Rounding hem tips left fold-in immediately above | Extend the transition through the cloth surface and update hidden support/binding |
| Hair dent remained without normals | Repair flat/valley sections geometrically, add only necessary inner base, and align new-face UVs/weights/AO |

These are local production improvements. Do not extend their checks to whole-body, every time, or destination acceptance. Record remaining issues and adoption separately.

## Short AI requests

**Diagnosis and local repair:**

> Inspect [input version, region, symptom, required motion]. Start with the goal and fixed/changed ranges. Distinguish intentional openings, display/normals, coordinate steps, small holes, separated boundaries, wrong connections, missing volume, and motion-only failure. Use plain/wireframe/face-side displays and front/rear/side sections; explain the chosen construction and reason. Retain healthy boundaries and repair only the necessary region without bulk welding, closing every opening, or global remeshing. Compare matched neutral/intermediate/maximum/return states for deterioration in excluded regions and other parts too.

**Rebuilding/completion and handoff:**

> Complete [missing region, references, destination], diagramming verified versus estimated shape and matching connection sections, curvature, thickness, and face flow. Do not reuse old indices for new-point keys/weights. Remap UVs, materials, normals, weights, every key, AO/other attributes, and support dependencies through same-side correspondence. Do not leave new-point key deltas unresolved; record rebuild/retirement decisions for nontransferable keys/controls. Deliver a change-region diagram, mappings, matched shape/motion comparisons, saved-file/destination results, and open issues. Distinguish local improvement from final adoption.

© 2026 Lida · [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
