# Creating and exporting secondary motion for hair and feathers

[Japanese original](../secondary-motion.md)

Secondary motion is the delayed movement of hair or feather tips after the body moves. Establish shape and basic following first. Before starting, briefly record required movements, fixed regions, moving regions, and acceptance criteria for settling.

If hair shape, roots, topology, or basic following are unresolved, start with [the hair workflow](hair-workflow.md). Identify the affected strand or chain and its collision partner when checking interference during movement.

If wing shape, feather rows, attachment, or basic movement are unresolved, use [the wing workflow](wing-workflow.md) first. Review opening/closing and flapping controls separately from delayed secondary motion.

For sleeve folding or inversion, see [pivot and current-parent-frame diagnostics](generation-feedback.md). Distinguish rest coordinates from the parent frame during motion.

## Full-body checks for secondary motion and layered clothes

1. Record the approved proportions. Compare crown without ornaments, chin and shoe soles in matched framing. Apply scale once. Recheck expression deltas, paired neck points, child bones, skin colors and line widths. Check knee flexion and recovery in order of hinge axis, front and rear edge paths and thickness, helpers and angle correctives. Measure sliding and penetration separately during stance.
2. Disable secondary motion. Check the lower chest fold and neckline from front, oblique, side, high and low views. Route edges along jagged material borders. Inspect fasteners and internal nonadjacent faces. Update vertex correspondence after edits.
3. Define moving and fixed regions on skin, close-fitting fabric, outerwear and ornaments. When the outer layer must ignore chest oscillation, transfer helper weights to the torso while retaining arm and spine motion. Toggle only secondary motion at identical poses. Separate shared vertices and record pointwise differences, median and maximum per region. Check leakage, skin movement, symmetry and settling.
4. Identify cloth, cords, trim and lining by object, material and connected component in [layered outfits](skirt-hidden-modeling.md). Separate rest intersections, arm lowering and twist contacts, intentional overlaps, gaps and self contacts. Fit waist cross sections and torso weights together. Correct moving sleeves and hems independently per side. Distinguish outline shells from actual surfaces and check for floating and displaced collisions.
5. Reload and compare deformed faces on every frame of walking, arm swing, crouch, twist and settling. Record component pairs, face-pair counts, affected frame counts, worst frame and neighbours, self-contact changes and untested cases. Retest influence limits, stretch, neck, ground, hair and trim. A clean pair test gives no guarantee on gaps or self contacts.
6. Use geometry measurements and the inspection viewer during edits. Deliver a rotating toon video of the saved model and inspect the decoded result. Separate the dressed view from cutaway checks. Report review-only keys, reusable correctives, destination playback and user acceptance separately.

## What to prepare

- Adopted meshes and rig, with images of the neutral shape, connections, and problem movements.
- A list of fixed roots, knots, and boundaries, and the tips that should move.
- Bone correspondence between working and export rigs, destination, required movements, and unacceptable failures.

## Work order

1. Make roots follow the body. With secondary motion disabled, inspect shape, connections, and weights.
2. Test tip-side bones and motion on a few strands or neighboring feathers.
3. Check root detachment, boundary splits, stretching, and contact at rest, intermediate positions, holds, and returns before expanding the scope.
4. If the output format requires rig integration, merge on a duplicate or in-memory export data. Compare shape, weights, parenting, and bone assignments. Do not overwrite the original.
5. Check save/reopen, exported contents, and destination playback separately.

## How to adjust it

Give fixed regions zero influence from secondary-motion bones and make them follow body-side parent bones. Blend only the moving regions toward tip-side bones while preserving total weights. Corresponding vertices at connection boundaries should follow together. Merely weakening the roots does not separate secondary motion into the free ends.

Hair and wings have different roles, as do long flight feathers and the smaller feathers covering them. Separate the moving extent, return strength, and damping; change one at a time and compare. Bone counts, angles, gravity, and radii have no universal correct values. Derive them from shape and movement.

When comparing values, put three things into numbers for each kind of chain.

- **Drift at rest.** Simulate a few dozen frames without moving and see how far the chain tip moves, to check that gravity or colliders do not collapse the shape (in Lida's example a twin tail's tip first dropped 25 mm; a stiffer setting with less gravity brought it to 6 mm).
- **Whether it sways.** The lag of the chain tip behind where it would be if fixed rigidly to the parent bone of the chain root. The raw distance moved includes the parent's motion, so it is not the amount of sway.
- **After stopping.** The per-frame motion in the last frame and the remaining lag. Read the remainder next to the drift at rest and how far colliders push the chain.

When a check rotates bones, confirm the direction (raised forward or backward) in a side view before writing the result. Do not decide "forward" from the sign of an angle alone.

`check` of `lida_spring_check.py` counts these three (it needs the VRM Add-on).

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_spring_check.py -- check --input model.blend --rig Armature --report springs.json --render-dir springs-views
```

- Test motion (30 fps, in memory only): frames 1-30 still; 30-60 both arms down 60° while the hips sway ±25° and the head ±30°; 60-75 the left leg raised 45° forward; 75-110 held. Humanoid bones come from the VRM humanoid assignment, and the model is assumed to face −Y. `leg_raise_direction` says whether the leg really went forward, and anything else is a warning.
- The report gives `drift_at_rest_mm`, `lag_max_mm`, `last_frame_motion_mm`, `lag_end_mm` and more per spring. Drift at rest above 10 mm, more than 1 mm of motion in the last frame, or a value that is not finite is a warning.
- `--values` with `{"kind": {"name prefix": [stiffness, gravity, drag, hit_radius]}}` replaces those springs' values in memory for a trial. The input is never saved. If the VRM Add-on module has another name, give it with `--vrm-addon`.

## Build the chains and weights, then the VRM springs: `lida_spring_build.py`

![Original schematic: a skirt split into columns and segments, weight 1 at a bone's middle and half at a joint, fading smoothly from the current weights at the top](../../assets/spring-chain-weights.png)

This tool makes spring bones and their weights without rewriting a script for each production. List the chains in a table (JSON). `build` writes a copy with the bones and weights added; `vrm` writes a copy with end bones, the humanoid assignment, colliders and spring values. Each result is a new blend, and the input is never saved.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_spring_build.py -- build --input rigged.blend --spec chains.json --out chains.blend --report chains.report.json
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_spring_build.py -- vrm --input chains.blend --spec springs.json --out springs.blend --report springs.report.json
```

There are four kinds of chain.

| Kind | Suits | How bones and weights are placed |
| --- | --- | --- |
| `radial` | hair, skirts, hems | `columns` columns around a vertical axis through `center_bone`, `bones` segments each. Joints sit at the centre of the vertices at each height. Nothing above `top_z` changes; over the `blend` metres below it the current weights fade into the chain |
| `linear` | sleeve bags | columns by position along the arm (`from` to `to`). `parents` can attach each column to the upper arm or forearm. `edge` fades the chain in across the inner edge |
| `axis` | tails, ears | one chain along the shape's principal axis; the end nearer the parent bone is the root. `root_hold` keeps part of the root on the parent and blends into the chain |
| `hanging` | dangling hairpin ornaments, bead strings | items hanging below `pivot_z`, split into segments by height. Pieces smaller than `rigid_size` (beads) get one weight per piece so they do not deform |

Weights are 1 at a bone's middle and half with the neighbour at a joint, and they blend with the next column by position, so the cloth does not tear at a bone or column boundary. `material` limits a chain to part of an object (only the sleeves of a top, for example). `select` (`x_min`, `x_max`, `abs_x_max`) separates left and right.

`vrm` needs the VRM Add-on. In the table, `kinds` sets stiffness, gravity, drag, hit radius and collider groups per chain-name prefix, and `colliders` places spheres and capsules at fractions of a bone's length. A non-deforming end bone (`_end`) is added to each chain, so the last segment moves too.

After building, check:

1. The warnings in the report (columns with few vertices, unweighted vertices, missing bones).
2. Pose the model and count stretched edges, as in the [bending mesh checks](mesh-weight.md).
3. Run `check` of `lida_spring_check.py` for drift at rest, lag and the settled state. A chain whose rest shape lies inside a collider is pushed while at rest.

Verified scope: on one other production, the hair, hem and sleeve chains (24) and the tail, hairpin and bead chains matched the result of the production script in bone positions and weights (largest difference 0.0001 in tail weights). The `vrm` result also matched: 40 springs, 14 colliders, 4 groups and the humanoid assignment. Ears use a different root rule from that production, so their joints sit about 2 cm nearer the root.

## When chains tilt back just from moving forward: use a Root bone as center

![Original schematic: without a center the chain tilts back just from moving forward; with Root as center the forward movement is excluded](../../assets/root-spring-center.png)

VRM spring chains tilt backward just from the body moving straight forward. The tilt is roughly "drag × speed ÷ stiffness". Lowering stiffness and drag to get more sway increases sway in place, but also increases the tilt during forward motion. Adding more joints to the chain does not remove this tilt.

1. **Add a `Root` bone at the base of the body and make it the center of the spring chains.** The VRM center removes from the spring calculation only the amount the center bone moved since the previous frame (rotation is not removed). It works only when the center bone is an ancestor of the chain.
2. **When animating, put the travel path and the heading seen from above on `Root`, and the body's tilt and undulation on the hip bone.** If the hip bone still carries the travel, the center has no effect, and the tilt grows by as much as the chains were softened.
3. After changing values, measure the lag of the chain tips in three cases, **in-place motion, forward motion, and the fastest section**, and compare. Deciding from the in-place test alone misses the tilt during forward motion. In the example, the chest tip lag while swimming away went from 61 mm to 12 mm, while the in-place sway roughly doubled.

When exported to VRM, `Root` becomes the topmost bone. After exporting, read it back and check the humanoid assignment and the spring chains' center.

## The last bone of a chain, and drift at rest

- **A VRM chain does not rotate the bone of its last joint.** Add an unweighted end bone (for example `_end`) at the end of the chain and put it last in the joint list. Without it, the last section of hair or fins stays stiff. After building springs, check that each chain ends in an end bone.
- **Check that the bones run through the center of the shape.** If chain bones are off the shape's center line, adding colliders pushes them out even at rest. Compare the bone positions with the center of the points in each height band, and move the bones' rest positions onto the center line (if the weights were distributed by position along the bones, the weights need not change).
- **Do not give a chain a collider whose volume already contains its rest shape.** Hair resting on the chest, for example, gets pushed out at rest. After making colliders, count the drift at rest per chain type.

## Cloth held by several chains (sleeves, floor-length hems)

- **Make one column the main spring and have the others follow it.** When cloth held by several chains, such as a sleeve, gets body colliders, only the columns near the body are pushed, the columns spread apart and the cloth stretches. Other columns under the same parent bone copy the main column through a rotation constraint (Copy Rotation, local to local, add). VRM Add-on exports this as a `VRMC_node_constraint` rotation constraint. Re-place the follower bones as parallel copies of the main column (matching the roll alone leaves them pointing elsewhere). Columns with a different parent bone (upper-arm and forearm columns) cannot copy it, so make them independent springs.
- **Do not bake the pose of constraint-driven bones after the simulation.** The rotation is applied twice. After a fix, measure the angle between columns and check directly that they are parallel.
- **Do not give body colliders to columns near the armpit.** They are pushed far out when the arm comes down. Put colliders only on columns whose roots sit away from the body.
- **A floor-length hem held by a few stiff chains lets the legs out between the columns when the knees bend deeply.** In the example, with 8 columns, this happened from 37°. When a pose is requested, render a deeply bent version once first and decide how far to bend after seeing whether the legs come out. Rotating the chains with a home-made solver to cover the legs made the hem flip up and break. Handle it with the spring settings and colliders, or in the pose.

## Difficulties and verification scope

“Bones exist,” “settings persist in the saved file,” “a script can rebuild the setup,” “a baked Action contains keyed motion,” and “it actually moves in the destination” are separate checks. Do not describe a temporary scripted setup as present in the saved original.

Custom angle limits, inertia, and one-sided restrictions preventing inward motion are not equivalent to standard spring settings. Exporting settings to VRM does not automatically transfer custom controls. Verify the corresponding implementation and actual movement.

Distinguish natural settling from forcibly reducing or zeroing motion at the video's end. Record collision-test targets, sampled times, actual video duration, and motion range. Passing representative poses does not establish all-time safety.

Use [visual handoff and saved-version checks](visual-handoff.md) to match review materials to saved versions, and [goal setting](quality-goals.md) for start and exit conditions.

## Separate a layered-cloth proxy from rendering issues

Concrete steps for moving sleeves, hakama, and skirts with Blender's cloth simulation are in the [cloth simulation chapter](cloth-simulation.md).

For heavy layered clothing, consider simulating a shared proxy mesh with fewer points and binding each visible layer to it. In Lida's example, skirt layers followed a common proxy, while preserved regions at the waist and front opening retained skinning and corrective deformation. Neither its proxy point count nor the paid asset used is mandatory for every production.

Review proxy-to-display correspondence, layer spacing and order, doubled deformation with correctives, normals/tangents, outlines, and routes for legs, shoes, and ornaments together. A common proxy alone does not resolve all self-intersections or inter-layer contact in every movement.

Alongside normal movement, compare required turns, crouches, leg raises, and settling after stopping. Measure load under the same runtime conditions. For gray stains or missing-looking areas, isolate [outline shells and corrective rendering](cross-engine-look.md) as well as physics. Do not include paid cloth assets or reference motions in this documentation's distribution.

## A short AI request

> Use [adopted shape], keep [roots, knots, boundaries] fixed, and distribute secondary motion only to [tips].
> Compare intermediate motion, holds, and returns for [required movements]. Record adjusted regions and values.
> Separate working/export correspondence, saved settings, custom controls, baking, and actual destination behavior. Report tested objects, times, and remaining work.
