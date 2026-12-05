# Generate parts one by one and assemble them

[日本語 / Japanese](../part-generation.md)

[Process index](process-index.md) · [Inputs](input-materials.md) · [Three-view and head/hair composition](multiangle-threeview.md) · [Fitting accessories](accessory-fit.md)

When the whole body is generated as one model, hair, clothing, and accessories fuse together, and hidden areas such as the back or the underside of sleeves become guesses. This chapter covers **generating the body, head, hair, clothing, and accessories part by part, then placing and assembling them on the same basis**. If a one-piece full-body model exists, keep it as a reference for proportions and positions.

This chapter sits between stage 2 (inputs) and stage 3 (rough 3D review). After assembly, continue with [shape correction](mesh-repair-completion.md), [retexturing](tripo-retexture.md), and [auto-rigging](tripo-autorig.md).

## Goal and inputs at the start

The goal of this stage is that **every part sits at the same scale, position, and orientation, and the inspection results and remaining corrections are listed**. Record it separately from finished shape correction, retexturing, or rigging.

- The accepted design (front, side, back) and a full-body three-view in T-pose.
- A split table: for each region, "generate / build by hand / keep as is", with the reason.
- The use and destination. Which unit counts as a part for retexturing, rigging, and outfit swaps.
- An estimate of the generation cost. Tell the user before generating and get approval.

## 1. Decide how to split

| Region | Guideline |
| --- | --- |
| Body (including legs or a tail) | A seam at the waist is hard to hide. Draw the upper and lower body (or the tail, for a legless character) as one continuous image |
| Head | Make both a with-hair and a without-hair head. Use [three-view and head/hair composition](multiangle-threeview.md) |
| Long or tied hair | Separate from the head. Decide first where it joins the head hair. Finish splitting hair into parts before [splitting it into strands with Kanzashi](hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi) (do not split or join after per-strand UVs are made) |
| Large clothing parts (sleeves, hems, outerwear) | Make them with the body first; generate separately only what does not fit. See also [base body, clothing, outerwear stages](input-materials.md#materials-to-prepare) |
| Accessories | Generate several on one sheet, then split them by cluster after receiving |
| Weapons and props | Manage in a folder and version separate from the character |

- When retexturing, rigging, or outfit swaps refer to a "part", they mean **an object**. Clothing generated as one with the body is not a part just because its material is separate. Show in a list whether it was split into its own object.
- Before generating, confirm with the user in a list what is rebuilt and what is kept. Do not plan to rebuild good generated parts.

## 2. Decide which three-views to make

Do not make "one full-body sheet" only; **decide the contents of a three-view for each region to be generated**. Before generating, choose from the table below what to make this time and confirm the list with the user. Do not put anything that belongs to another region (separately made accessories, the head, the body) into any three-view.

| Three-view | What it shows | What it leaves out | Use | Make it |
| --- | --- | --- | --- | --- |
| Full body (finished look) | Everything: head, hair, clothing, accessories | — | Source for part images; reference for position and scale. Can also be generated in 3D as a proportion reference | Always |
| Clothed body | Body below the neck with clothing and shoes; keep a short neck | Head, hair, accessories on the head or hair | 3D generation of the body | Always |
| Head with hair | Face, hair, short neck | Hair ornaments, shoulders, clothing | 3D generation of the head; source of the hair | Always |
| Head without hair | The same face, skull, and short neck as the with-hair head | Hair, hair ornaments | Reference for face and skull | Always |
| Base body | Unclothed body, or body in a fitted base outfit | Head | When clothing is removed or swapped, or the body shows during motion | When needed |
| Long or tied hair | The hair hanging away from the head | Face, body | When made as a part separate from the head hair | When needed |
| Large clothing parts | Sleeves, outerwear, skirts, etc. | Body | When those made with the body do not fit | When needed |
| Hands | Open hand from the back, side, and palm | — | As a shape reference in [hand production](hand-shape.md) | When needed |
| Accessory sheet | Accessories, one per cell | Body, head | 3D generation of accessories | When there are accessories |
| Weapons and props | The prop alone | Character | Parts managed in a separate folder | When there are any |

- Use three directions (front, side, back) as the base. For parts that distort in 3D generation or differ left and right, add the other side to make four directions.
- Put every view in the T-pose (palms down). Even head-only views keep the same face direction and expression as the full-body view.
- Do not make expression references as three-views; make them separately with [expression sheets and individual images](expression-sheets.md).
- Both the clothed body and the head with hair include a neck, so keep it short and decide which neck to keep before assembly.

## 3. Make part images from the full-body three-view

1. **Make three-views for 3D in a T-pose from the start** (palms down). Making a standing pose first and redrawing it into a T-pose after selection causes rework. Using the accepted image as a reference and redrawing only the pose keeps the design.
2. **Make one full-body three-view at the highest resolution.** If a 3D body already exists, dress a drawing of that body at the same scale as the underlay. Do not match the proportions of the original art.
3. **For each part, ask an edit to "keep only this part at the same position and scale".** With the full-body three-view as a reference, the part returns at the underlay position, and hidden areas (back, shoulder tops, sleeve undersides) are drawn too. This avoids mismatched part proportions at the input stage.
4. **Make the without-hair head from the with-hair image with "remove the hair at the same position".** Crop it with the same frame as the with-hair version.
5. **Crop every view with the same frame.** Do not crop tight to the object; cut at the middle of the gap between views. Count that no object pixels remain on the cut edges and the border before handing it over. Pale edges and thin tips easily fall outside the background-difference threshold and get cut.
6. **Specify a plain light background as a number** (in the example, `#E8EAEE`). Transparent backgrounds leave dark fringes from the colors of transparent pixels around the outline. If an image comes back with a black background and a glowing halo, apply an edit that "keeps the shape and fixes only the background". If the object contains the background color, do not key the background out by color.
7. **Prepare four views (Front, Left, Back, Right).** Left is the object's own left. With three views the shape can distort; in the example, adding the fourth view fixed it. For a missing view, use the mirrored opposite view as the underlay and redraw only the interior while keeping the outline. Mirror and overlay opposite views and close offsets down to a few pixels. For a flat ornament, use the mirrored front as the back.
8. **For small items and mechanisms where dimensions matter, paint over an orthographic render of a simple dimensioned block-out.** Disagreement between views shrinks. **Do not use a rough block-out as the underlay for things that drape naturally, such as cloth**; its corners and plates get copied. Describe cloth by how it hangs and by its side outline (for example: "one piece of cloth hangs over the arm by gravity; no separate tube, wrapped cloth, or horizontal seam").
9. **Make accessories on a sheet with one item per cell, spaced apart** (in the example, 2 rows × 4 columns). Cutting along empty rows and columns gives the per-part inputs directly. Close-up detail images can also produce well-shaped parts.
10. Compare each cropped image with the source image view by view. Dimensions disagree even within one generated image, so check the top and bottom heights and outline overlap before sending them to 3D generation.

```text
Keep only [part name] at the same position and scale as the attached full-body three-view.
Remove the other parts, the body, and background decorations, and fill in previously hidden areas (back, shoulder tops, sleeve undersides, etc.) with the same design.
Use a plain #E8EAEE background, with no glow, shadow, or vignetting.
Keep the T-pose (palms down), and do not change the shape, colors, or patterns.
```

## 4. Generate in 3D

- For new generation, follow the required conditions in [inputs](input-materials.md) (Smartmesh P2.0, T-pose → Smart UV → 2K texture).
- Before generating, tell the user the number of items and the cost estimate. The cost per item changes with settings, so base the estimate on actual values rather than a low guess. There is a limit on how many can be sent at once.
- Store received files as originals, and record which input images and settings produced them.

## 5. Inspect the received parts

- **Each part comes back normalized on its own.** In the example, parts returned with the center at the origin, the bottom at height 0, and the longest side at 1, and the front direction differed between parts. The size and position relations between parts are not kept.
- **Render each part alone at 1000 px or more**, from the front, side, back, top, and bottom. A reduced full-body image misses missing faces and small floating gaps.
- **Measure the horizontal orientation from the top.** Parts can come back skewed by tens of degrees within themselves. Compute the angle of the minimum-area rectangle on the outline for every part before aligning orientation. Front and side views alone do not reveal it.
- **Look for missing faces**: no floor or bottom, a single-sided thin membrane, missing ornaments that should be on the back, and plates generated from the input background.
- **Name parts after rendering them.** Names from the generation service can disagree with the content.
- **Split parts that come as one object for left and right (sleeves, footwear, hair ornaments) first.** Assign small clusters to the side of the nearer large cluster, not by the sign of x. After splitting, check that the left and right vertex counts are close. The two sides can also come back at different sizes.
- **Place an accessory set that comes back laid out like an exploded view cluster by cluster**, rotating each to the orientation of the region it attaches to.
- **A part with several materials can come back as separate parts per material.** It can be put back together by vertex positions.

## 6. Assemble

Decide placement in this order.

1. **Parts made from the same full-body three-view**: the pixel scale of the three-view (px/m) gives the scale and position directly.
2. **Parts made from separate inputs**: decide the scale and position from landmarks (eye spacing, crown, chin, shoulders, wrists, floor). When landmarks disagree, record which one took priority. In the example head, matching by eye spacing made it too large, so it was matched again by the crown-to-chin height.
3. **Overlay with the underlay outline**: render an orthographic view of the received model at the underlay scale and search for the scale and front-back position with the largest outline overlap (IoU).

- **Base sizes on the balance of the current model (base body).** Do not match the design-sheet dimensions. Use the same scale in all directions; do not stretch one direction only. Show in a table what each decision was based on. Size items relative to the region they attach to: footwear by foot length, shoulder pieces by shoulder width.
- **Decide head size and the neck joint with [joining head and body](head-neck-join.md).** Compare by both height and width, and scale only the head with the neck fixed.
- **When clothing floats off the body (too loose), pull it in per location on the body surface.** Compute the distance to the innermost cloth per location and move cloth at the same location by the same amount, which keeps gaps between overlapped layers. Pressing everything onto the skin copies the body's bumps onto the clothes, so leave a small gap. For sleeves around arms, deciding direction by the nearest body point swaps direction at the armpit and tears the cloth; fit them by scaling around the arm axis instead.
- **Do not align the head front-back by the center of its bounds including hair.** Measure on the side view of the head input where the neck sits as a percentage from the front, and match that to the body's neck.
- **Overlap seams rather than stitching them.** For example, overlapping the outside of the top of a tail a few millimeters outside the body hides the seam at the pattern edge. Where thicknesses differ, such as a neck, cut both at the same height, then bring one cut edge to the other ring ([repair and completion](mesh-repair-completion.md)).
- **Place accessories with [accessory fitting](accessory-fit.md).** Items on arms or legs are rotated with the limb without changing shape. Hanging parts are handled with secondary motion.
- **Do not keep deforming to fit.** When a few deformations have broken an accessory's shape, switch to building the same shape by hand along measurements. Build it in one color; color can be added with [retexturing](tripo-retexture.md).
- **Keep a list of parts added only to hide something**, and remove them in the version that fixes the cause.

## 7. Check before handing over

- Tabulate not only penetration but also **floating** (distance to the partner) for each part. Zero penetration does not mean the part is attached.
- Render close-ups from the front, side, top, bottom, and back, with views that hide foreground parts as well.
- List whether clothing and accessories are separate objects from the body, and which parts will be retextured.

## Troubleshooting

| Symptom | Check first | Direction |
| --- | --- | --- |
| Part proportions do not match | Per-part normalization; whether the input three-view is shared | Remake part images by editing from a shared full-body three-view; set the scale by landmarks |
| Placed parts look skewed or saw-toothed | Part orientation seen from the top | Align orientation by the minimum-area-rectangle angle before placing |
| Ornaments or faces on the back are missing | The back view of the input; top and bottom renders | Add the back view and regenerate, or build the missing area by hand |
| Parts float off or sink into the body | The per-part gap table | Bring the base in while keeping the shape; do not apply per-vertex pushing widely |
| Left and right parts differ in size or position | Vertex counts and bounds of both sides after splitting | Re-split by nearness to large clusters and place each side separately |

## Short instruction for the AI

> Generate the body, head (with and without hair), hair, clothing, and accessories part by part and assemble them. First list and confirm which three-views to make (full body, clothed body, head with hair, head without hair, and as needed base body, hair, clothing parts, hands, and an accessory sheet). Make one full-body three-view in T-pose, use it as a reference to make part images with "keep only this part at the same position and scale", and crop every view with the same frame. Specify a plain light background as a number. Render each received part alone, including from the top and bottom, and inspect orientation, missing faces, and left/right. Decide placement from the three-view scale or landmarks, and size parts to the balance of the current base body. Report the penetration and floating table, close-up images, the object list, and the number of generations and their cost.

## Scope

This chapter collects steps that proved reusable in part-by-part generation and assembly across several of Lida's productions. How the generation service normalizes and returns parts is an observation from those examples, not a guaranteed service specification.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
