# Repaint textures with Tripo after correcting the shape

[日本語 / Japanese](../tripo-retexture.md)

[Process index](process-index.md) · [Generating and assembling parts](part-generation.md) · [Tripo auto-rigging](tripo-autorig.md)

Assembly, shape correction, and rebuilt UVs make the generated texture stop fitting. This chapter covers **repainting the texture with Tripo, group by group, while keeping the corrected shape**. Do it after the shape is settled: changing the shape after retexturing means sending it again.

## What to decide at the start

The goal of this stage is that **the new base color and UVs for each group come back onto the original model with the shape unchanged, and the color tones match**. Record finishing materials such as toon shading separately.

- **List the targets and confirm them with the user.** For each part, decide "repaint / keep the current texture". Parts with clean textures (base body, tail, accessories, etc.) are often excluded. Putting everything into groups without confirming leads to repeated regrouping and remade reference images.
- **Decide how to group.** In the example there were five groups: hair, head, upper body, lower body, and others. Show in an image where parts that cross the waist are cut, and confirm it.
- **Cost estimate.** Tell the user the cost of generating reference images and of Tripo retexturing up front.

## 1. Make the upload FBX

- **Make each group one object with one material.** With several materials, Tripo either refuses, treating each material as a separate part, or uses only the first image. After exporting, read it back and check the object, material, and vertex counts.
- **Do not put objects with different numbers of UV layers into the same group.** When the group is merged into one mesh, the layer of the object with only one layer becomes primary and the other layer breaks.
- **For hair that uses per-strand UVs, send only that layer.** Tell the user not to apply Smart UV on the Tripo side. Hair made with [Kanzashi](hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi) can be exported with only the `LW_StrandUV` layer. Before sending and after bringing it back, check with Kanzashi's mark check that it was not split and its UVs did not change.
- **Some tools limit the face count per group.** In the example, Smart UV preprocessing stopped above about 80,000 triangles. For groups over the limit, ask the user whether to split, reduce faces, or keep the current texture.
- Write parts with shape-deforming modifiers in their evaluated shape, and check that the vertex count and order match the original (same as in the [auto-rigging chapter](tripo-autorig.md#exporting-from-a-version-with-a-toon-shader-or-deforming-modifiers)).

## 2. Make front and back reference images

Give Tripo front and back reference images together with the FBX. Make the reference images with image generation.

1. **Render a guide.** Render the upload FBX itself from the front and back in the same frame and lay it over a light background. When only a transparent guide was given, sleeves and similar parts were drawn at the design's length. Render the back with backface culling (otherwise the back of the face shows through the guide).
2. **Use three inputs**: the guide, a render of the current colors in the same frame (only the objects in that group), and the design sheet. Instruct "paint to the guide's outline". Including the current-color render puts colors in the right places, but old dirt also carries over, so enlarge and check the result.
3. **Do not allow holes.** The front of hair can come back with the face area left empty. Describe in words what is visible there in the guide (such as the inside of the back hair), and instruct "paint everything inside the outline; leave no holes".
4. **Match the size to the guide.** The generated image can come out a few percent larger than the guide. Compute the outline overlap (IoU) and fit the image's bounds to the guide's bounds. Remove thin guide lines before taking the bounds.
5. Place the reference images as one set in the same folder as the upload FBX. When a large part is removed from a group, redraw that group's reference images.

```text
Paint the [front / back] of this part to the outline of the first image (the guide).
Match the colors and patterns to the second image (current colors) and the third image (design), and draw nothing outside the outline.
Paint everything inside the outline; leave no holes or see-through areas. Also draw [what is visible in the guide] in the same design.
Do not add lighting shadows, glow, or background decorations; use a plain light background.
```

## 3. Receive and bring back to the original model

1. **Undo the return framing.** In the example, each group returned with the center at the origin, the bottom at 0, and the longest side at 1. Fitting it back to the bounds of the uploaded FBX made the vertex positions agree. Compare vertices first, and check it was not made from a different FBX version.
2. **Check per part whether the UVs were kept as sent or rebuilt.** Parts given Smart UV come back with new UVs; parts without it come back painted on the UVs that were sent.
3. **Do not replace the shape; copy only UVs and images.** Match faces to the returned faces by vertex positions (face centers) and copy the returned UVs into a new UV layer. Keep the original UVs and materials. When one object spans two groups, assign each face its group's material and UVs. Give faces missing from the return the color of neighboring faces.
4. **Clean up old UV layers.** An old layer left first makes UV display and export use it, so the result looks broken. After checking dependencies of other materials and nodes, reduce to one layer (the [hair chapter](hair-workflow.md) has the same caution).
5. **Match the color tone with parts that were not repainted.** Place before and after side by side from the same camera and compare skin to skin and white to white. Measure skin color with the median rather than the mean (the mean is pulled by eye and margin colors). Check the skin difference between face and neckline in a frontal close-up.
6. When applying a toon or similar shader, first make a plain material per part that reads the returned base color, then reapply the shader.

## Troubleshooting

| Symptom | Check first | Direction |
| --- | --- | --- |
| Refused as "multiple parts" | Object and material counts in the uploaded FBX | Rewrite each group as one object with one material |
| Some faces get painted with another part's image | Material count per part and the first image | Send each material as a separate part |
| One of the UVs breaks | UV layer counts and the primary layer of objects in the group | Group only objects with matching layer counts |
| Reference images drift from the outline or have holes | Guide background and outline overlap | Redraw with a guide over a light background and fit the bounds |
| Vertices do not match when bringing back | Version and bounds of the uploaded FBX | Check by vertices which FBX the return was made from |
| Skin color differs between parts | Median of skin pixels | Match medians, and check that shade colors do not turn gray |

## Short instruction for the AI

> Repaint the textures of shape-corrected parts with Tripo. First present a per-part list of "repaint / keep as is" and confirm it. Write an FBX with one object and one material per group, then read it back and check objects, materials, vertices, and UV layers. Make the reference images from a guide that renders the upload FBX in the same frame, a current-color render, and the design sheet, and fit their bounds to the guide. Fit the return back to the uploaded FBX's bounds, compare by vertices, and copy UVs and images into a new layer without replacing the shape. Report the color difference from parts that were not repainted, and the cost.

## Scope

This chapter collects the retexturing steps, and the failures met along the way, from several of Lida's productions. Tripo's acceptance conditions and return format are observations from those examples, not a guaranteed service specification.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
