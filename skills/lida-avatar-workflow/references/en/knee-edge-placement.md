# Where to place knee edge rows

Step 5 · [Wide stance, individual leg lifts, wrist and ankle rotation, and return](rig-motion.md). Check the saved rig through all nine sequences and record playback observations.

[日本語 / Japanese](../knee-edge-placement.md)

[Process index](process-index.md) · [Mesh and weights](mesh-weight.md)

Align rows around the knee and longitudinal thigh-to-shin edges with the actual bending region. Increasing overall density or concentrating edges at a point is not the goal.


## Diagnose a rear groove and dents on both sides of the joint

![Kneecap loops, contact and paired cross-sections](../../assets/knee-contact.png)

1. On a copy check hip, knee and ankle centers, bend axis, roll, twist and foot contact. If toes drift sideways, resolve the axes first. Compare the same cameras with and without clothing.
2. Compare original skin weights, helper deformation and angle-driven shapes separately. Disabling a weighted helper cannot recover original weights. Inspect constraints and drivers before adding anything. Support the cap and ease back into the original blend around the sides.
3. **01, front.** If edges converge, faces flip or the cap flattens, try a local rebuild. Green closed rings support the cap. Run quads down both sides toward the shin. Avoid stacking rows in the rear fold. Fix the boundary, transfer and verify UV seams, normals, materials, weights and existing shapes. Test both quad diagonals and the exported triangles.
4. **02, side.** Shorten the red U-shaped groove toward the green fold by moving both facing surfaces together and tapering the ends. Avoid carving clearance out of one side. Add correctives only where needed. Transform posed deltas back through the inverse skin deformation before storing shapes.
5. **03, sections.** Sample several equal distances above and below the knee, perpendicular to each bone. Compare area, depth and width against each section’s own standing outline in gray. Red shows a thigh dent, green distributes compression. Width can hide lost depth. Measure surface triangle area ratios separately. Check dents, thin calves, a sharp cap and doubled lines.

Flex each leg separately and return. One example used 0, 45, 75, 95, 110, 125 and 135 degrees with intermediate poses and 0 or ±10 degrees of twist. Adapt the range. Check for no activation from pure twist, smooth transitions and full release. Compare front, oblique, side and rear views in wireframe, clay and toon with outlines on and off. Inspect appearance even when intersections are zero. Reopen the export and verify playback at the destination.

## Decide whether to retopologize the knee

1. **Reproduce the crease first.** Lock the camera, bone roll, bend axis, subdivision level and pose. Compare the unclothed limb and the clothed one. Check side and back views with the wire overlay. If the seam separates, repair connectivity. If the shin swings forward, fix the hinge. If the defect follows the weights, correct the blend first.
2. **Keep three copies.** A retains the baseline. On B pin the upper and lower boundaries, preserve the silhouette, redirect quads around the cap and run the side edges into the shin. Keep poles away from the compressed fold. Transfer weights from the same side and surface, with the same rules as A. On C adjust just the weight bands or a single corrective. Compare A/B for topology and B/C for deformation.
3. **Retest on the same rig.** After changing connectivity, remap UV seams, split normals, material assignments, weights and each relative shape. Use surface correspondence, never raw indices across different meshes. Inspect the inner knee for transfer from the opposite leg. Check openings, doubled faces, flipped normals, stretches and skin showing through clothes. Reopen the exported triangles and repeat the bend and return.
4. **Record the difference.** For each side, pose and copy log changes in front-to-back depth, width and area at matched sections above and below the joint. Compare each section against its own rest pose. Keep wire, clay and final shaded captures. Reject a flatter kneecap, a deeper crease or a new bulge even if fewer edges triggered warnings.

### Reproduce a bend on Elyse r4

Run from `skills/lida-avatar-workflow` with a fresh report path. In this example the limbs and head share one mesh. Adapt the axis and angles for other rigs.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/lida_joint_check.py -- check --input assets/model-reference/elyse/Elyse-Reference-r4.blend --rig Elyse_Rig --mesh Face.Head52 --joint LowerLeg.L LowerLeg.R --axis local-x --angles 0 -45 -90 -120 -90 -45 0 --report knee-r4.json
```

[Joint check](mesh-weight.md) samples poses and reports radial collapse and edge length ratios. Review the tail direction and warnings in the JSON. Exit 2 can indicate findings or usage errors. A sampled pose does not test temporal interpolation, cross-section volume or every collision. Measure sections separately and play the motion. For a new helper, check for existing constraints and use `--knee-front` once per shin with its own signed front axis. Do not stack helpers on the r4 rig. Full-body quad remeshing and UV baking are separate optional steps.

## Read actual edges separately from proposed placement

![Lida's historical knee mesh: gray lines are actual edges; colored dashed lines are unimplemented, unverified placement guides](../../assets/actual-knee-layout.png)

**Gray lines are actual saved-model edges; thick colored dashed lines are provisional guides. At the time of this image, no topology change to those guides had been implemented.** The green solid line is the new bone center; the thin red dashed line marks the old center height.

A/B/C identify upper, near-center, and lower positions. They mean neither reducing to three rows nor adding exactly three; retain necessary existing rows between them. Heights, counts, and spacing are Lida-example values. Horizontal sections are an initial proposal, not universal placement or proven successful values.

| View | Flow to arrange | Inspect under bending |
| --- | --- | --- |
| Front | Continue transverse rows side to side and longitudinal edges from thigh to shin | Kneecap roundness, side steps/pulling, concentration at a central point |
| Side | Overlay bone center/deformation band; distribute front stretch and rear compression across rows | Agreement between bone and bend location, flat front, rear fold-in |
| Rear | Maintain row continuity and adjust spacing without crowding the compression band | V-shaped valleys, overlapping rows, inversion; density transition concentrated at a sharp fold |

## Beginner operation sequence

1. On a duplicate, establish neutral shape, bone position, and upper/lower fixed boundaries.
2. Overlay joint center and bending axis in front/side/rear views; mark compressing/stretching sides and target band.
3. Select existing closed loops and read spacing/connections. Consider repositioning before adding rows.
4. Use edge slide to adjust positions; add local rows only where insufficient.
5. Inspect neutral surface/fixed boundaries and reevaluate weight rules for the new placement.
6. Compare intermediate motion under identical conditions; tune inside/outside spacing and weights. Verify after save/reload.

In Blender's standard keymap, edge slide is `G` twice and loop cut is `Ctrl+R`. If branches/triangles stop a full-loop operation, first design and rebuild connectivity in the target band. Sliding may change the original surface, so compare silhouettes. Moving rows is not merging points into one point.

## Read the actual bending diagram

![Neutral and deep bends of the same saved mesh: colored lines trace the same actual edge rows rather than guides](../../assets/actual-knee-bend.png)

Here, **colored lines are actual edges of the included model**, unlike the placement diagram's dashed guides. They track the same vertices/edges rather than selecting different points by deformed height.

Neutral, 90°, and 120° are historical Lida examples. Select the required maximum from the use case and inspect intermediates/return too. Hidden lines and clothing are omitted; the diagram does not measure all internal contact or volume.

**In the earlier comparison, finer topology did not resolve rear-knee folding.** Moving bones can leave branches/weight correspondence designed for the old position. Judge bone improvement separately from topology/weight improvement.

Do not simply translate the entire old patch upward. Preserve the neutral surface and redesign rows, branches, and connections around the new axis. Placement at the provisional guides is not a guaranteed fix.

## Short AI instruction

```text
Preserve the input neutral shape, established bones, and upper/lower fixed boundaries.
Isolate existing helpers, constraints and corrective shapes. Avoid stacking duplicates.
Only in the historical diagnostic views, gray lines show actual edges, dashed lines show proposals and colored bend lines show actual rows.
First illustrate joint center, bend axis, compression/stretch sides, and the actual bending band.
Distinguish existing-row repositioning, connectivity rebuilding, and necessary additions. Explain placement rather than count.
A/B/C are position markers, not exactly three rows, mandatory additions, or concentration at one point.
Compare new topology + the same weight rule, then new topology + adjusted rule, on the same bones.
Check neutral, intermediate, required maximum, return, and both sides in plain/wireframe, with/without clothing.
Report paired area, depth and width ratios to rest. Check for a narrow U or a dent transferred to the opposite surface.
Show cap roundness, rear fold, inversion, penetration, fixed regions and the reopened result.
```

Words or symbols such as “diagonal,” “diamond,” or “<” do not explain connectivity. Draw actual edge branching and compare using the [visual-handoff format](visual-handoff.md).
