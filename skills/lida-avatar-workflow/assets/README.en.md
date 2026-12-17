# Included figures and reference model

[Japanese source](README.md)

The [English diagram index](../references/en/diagram-index.md) links all 42 PNG/SVG pairs to their chapters. PNG is for display; SVG is for enlargement. Shared figures retain Japanese labels; English chapter captions and legends explain their numbers, colors, directions, fixed areas, and line meanings.

## Production reference model

The official finished Skills ZIP includes `model-reference/china-wafuku/ChinaWafuku-Reference-r35.vrm` as a Skills component. Copy it with the skill folder, then follow the [observation guide](../references/en/model-reference.md) to inspect structure at relevant stages. Normal installation does not require a separate model download.

Redistribution of the model and sale of modified versions are prohibited. Its [model-specific terms](model-reference/china-wafuku/MODEL-TERMS.en.md) are separate from the terms for the original figures below and GPL code. Users must not redistribute the complete ZIP containing the model.

The Elyse reference model `model-reference/elyse/Elyse-Reference-r4.blend` (a Blend with facial rig) is also included. See the [observation guide](../references/en/model-reference.md#elyse-blend-with-facial-rig); its [model-specific terms](model-reference/elyse/MODEL-TERMS.en.md) apply.

GitHub Code / Source code ZIP contains maintenance source. Use the [official finished distribution ZIP](https://github.com/Lida-V/3DCharaMakeSkills-Lida/releases/download/v1.21.1-preview/3DCharaMakeSkills-Lida-1.21.1-preview.zip) to install the model together with the skill.

## Origin and role

All figures are original instructional schematics except the two historical knee diagnostics explicitly identified below.

| File stem | What it explains |
| --- | --- |
| `material-repair-selection` | Separate assignment, image/UV settings, material values and sharing, shape and normals; preserve source images |
| `mesh-repair-selection` | Preserve intended openings; choose orientation repair, patching, boundary joining, or local reconstruction |
| `mesh-boundary-repair` | Fixed boundary, new faces, corresponding points, observed versus inferred surfaces; not a successful-repair result |
| `wink-eye-isolation` | Ordinary blink versus smiling closure, eye-only deltas, character-left/right masks, intermediate values, adjacent rows and separate layers |
| `input-alignment-flow` | Stage-specific references and three-view sheets from one baseline; staged generation is a next-time preventive proposal |
| `local-mask-transition` | Displacement versus return width; an edit mask is separate from skin weights |
| `part-generation-flow` | Segment the full body, generate the with-hair head and small items separately, then assemble; only parts segmentation cannot separate get their own images. The Elyse example's flow; piece counts and group names are illustrative |
| `neck-collar-swap` | Lengthen the neck to the art's ratio, swap which neck is inside at the collar height, and match the seam ring; the 2 mm and ratio values are illustrative |
| `neck-tilt-nape` | Seen from the side: turn a neck tilted forward as a straight tube into a slightly forward neck with an S-shaped back line (rounded back of the head, nape hollow, rounded upper back), applying one smooth displacement to every layer; angles and amounts are from the Elyse example |
| `retexture-flow` | Import with current UVs, repaint from the original three views, transfer UVs back per loop and fix breaks, with the numbers to check and the exceptions; not a guarantee of service behavior |
| `root-spring-center` | Without a center, a spring chain tilts back just from moving forward; with Root as the spring center the travel is excluded. Travel goes on Root, body sway on the hips |
| `spring-chain-weights` | A spring chain split into columns and segments: weight 1 at a bone's middle and half at a joint, blended with the next column by position, fading from the current weights at the top; the four kinds of `lida_spring_build.py` |
| `pose-stretch-smoothing` | The ends of edges stretched in a pose become seeds, grow by three rings, mix with the neighbour average while coincident points stay equal, and every pose is counted again; the flow of `lida_pose_stretch.py`, with example numbers |
| `retexture-kit-flow` | Export a group as one object with one material and draw guides, fit the reference image box separately in x and y, fit the return frame back, copy UVs only from faces whose corners, direction and distance agree, and how UV layers are handled; the flow of `lida_retexture_kit.py` |
| `accessory-ring-fit` | Measure against the enclosing shape, move only the radius in ring coordinates, and bring bands to the target gap; placement is decided by a person |
| `eye-structure-flow` | Eye surface, iris/pupil, sclera, optional reflection layer, and lines that must not rotate with the eyeball |
| `eye-layer-stack` | Section of a generated plate eye and how to select the faces to remove; the four layers (eyeball, glass sphere, upper-lid shadow, highlights) and what each is attached to; iris shrinking with expression; highlights trembling with emotion. Dimensions, factors, and tremble patterns are illustrative |
| `face-key-locality` | Local expression keys with jaw, outline, and unrelated regions fixed |
| `mouth-seam-opening` | Painted neutral mouth line, actual upper/lower opening edges, corner pivots, and front/interior fold; original schematic, not proof of a completed repair |
| `mouth-rim-smoothing` | Full-rim plus auxiliary-bevel Gaussian-convolved curves and thin-plate spline skin fairing versus sawtooth rims, corner-pinch compression, and membrane tent creases, plus a shallow-angle two-stage inner mouth pocket; original schematic, not an actual-model plot |
| `eyelid-band-follow` | Local eyelid-edge and adjacent-row transforms, with an outward fade |
| `hand-shortening-flow` | Adjust palm height separately from the U-shaped thumb/index outline |
| `hand-opposition-weights` | Outer-contour proportional compression plus frozen-surface tangential redistribution, and circumferential thumb-tube weights plus centered palm anchor and radial index protection during opposition; original schematic, not an actual-model plot |
| `finger-wrist-convergence` | Four-finger length-normalized convergence toward the wrist center versus parallel 0° rolls, and three-segment progressive phalangeal rolls (`|Proximal| < |Intermediate| < |Distal|`) plus deep-flexion spread decay versus constant-roll 180° return; original schematic, not an actual-model plot |
| `hand-structure-map` | Hand orientation, landmarks, joint loops, bones, thumb mound, and web-to-palm continuity; no universal topology or proportions |
| `hand-deformation-check` | Spatial distance versus surface paths; shape, bone and weight diagnosis; intermediate finger/thumb/grip poses and nail following |
| `skirt-layer-route` | Layer order, support regions, free hems, and leg routes |
| `hair-strand-structure` | Hair-only layout, centerline, width/thickness/section, roots/tips, scalp foundation, fixed/free ends; guides are distinct from mesh and bones |
| `hair-cause-isolation` | Isolate hair base color, connections, and surface order |
| `wing-build-sequence` | Check outline, support body, a few feathers, complete rows, and intermediate motion in order |
| `wing-feather-terms` | General bird feather groups, upper/lower surfaces, and root covering; not a fixed fantasy-wing specification |
| `wing-feather-layout` | Fantasy-wing feather types, shafts, overlap order, and attachment surfaces |
| `wing-root-fit` | Fantasy-wing sections, attachment width, direction, and weights |
| `integration-dependencies` | Integrate the chosen part versions with their dependencies; version letters are illustrative |
| `bend-support` | Continuous support bands around a joint |
| `flow-continuity` | Face and edge flow across the maximum-deformation band |
| `knee-contact` | Kneecap loops, rear fold and paired sections. |
| `face-angle-check` | Eye depth, nose line and iris inspection. |
| `actual-knee-layout` | Historical actual-mesh diagnosis; distinguish the observed mesh from an unimplemented layout proposal |
| `actual-knee-bend` | Historical bending diagnosis of an actual mesh; not a finished successful example |
| `cloth-skin-modeling` | Original schematic comparing skin-surface cutout offset, 360° axis-raycast collar/band mesh creation with hidden-face trimming, and protected BVH outward cloth push plus grid-raycast surface conforming |
| `neck-shoulder-line` | Original front/back schematic for auditing neck-to-face width ratio, shoulder-to-head width ratio, shoulder slope angle, smooth neck → trapezius → shoulder curves, bare-body vs clothed two-layer checks, and symmetry |
| `eyelid-closure-audit` | Original schematic showing character-adaptive `u ∈ [0, 1]` eyelid closure curves versus naive X-rotation slant, 3D crease retraction and socket/lid stain removal, mouth-rim subdivision plus teeth, and the five-pillar facial expression audit including Color-ID + raycast zero-leak checks |
| `facial-rig-animation` | Original schematic (the Elyse example) showing the non-destructive 4-layer rig (`Body` / `Face_Master` / `Hair_Face` / `Face_Detail` with nose, 3-segment tongue, independent teeth, and face-hair sway), C² cheek-to-jaw smoothing plus wide shout alignment, and normalized facial animation blending avoiding double-stacked mouth keys |
| `part-seam-weld-audit` | Original schematic illustrating bent-pose cavities from unwelded split boundaries (waist, arms, ankles, neck), UV-preserving welding vs overlapped layer boundaries with synchronized weights, the five-joint bent-pose hollow audit, and continuous lower-lip-to-chin C² falloff verified in 90° profile |
| `vowel-playback` | Original schematic of five front openings and a blended VRM preset driving the face and both dental arches |

Schematics organize production methods. They are not new before/after evidence or proof of adoption. Distinguish real edges, dashed proposals, and schematic geometry. See [reading the knee diagrams](../references/en/knee-edge-placement.md).

Shapes, dimensions, row counts, and version symbols are not common settings. Match the figure's colors, numbers, solid/dashed lines, and directions to images of the actual target model. Visually inspect the PNG before updating it.

## Attribution visible on standalone figures

All 46 SVG/PNG pairs have a margin below the explanation displaying “© 2026 Lida · 3DCharaMakeSkills-Lida” and `github.com/Lida-V/3DCharaMakeSkills-Lida`. This identifies the origin when an image is shared alone without covering text, lines, or arrows.

The original SVG shapes and text are preserved; PNG is rendered from SVG. Check that the attribution band is readable in both. Adding the band did not change the usage terms.
