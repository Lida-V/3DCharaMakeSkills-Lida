# Repaint textures with Tripo after correcting the shape

[日本語 / Japanese](../tripo-retexture.md)

[Process index](process-index.md) · [Generating and assembling parts](part-generation.md) · [Tripo auto-rigging](tripo-autorig.md)

Assembly, shape correction, and rebuilt UVs make the generated texture stop fitting. This chapter covers **repainting the texture with Tripo, group by group, while keeping the corrected shape**. It also supports a two-pass workflow: **do the base retexturing of hair, face (head), eyes, upper body, and lower body before rigging (at the end of stage 3)** once base shape, head swap, chin correction, and optional Kanzashi strand splitting settle, then **repaint only parts modified by bones/penetration/expressions or needing extra polish in stage 6 as needed**. Settle the base shape before repainting so you do not have to re-upload after geometry changes.

## What to decide at the start

The goal of this stage is that **the new base color and UVs for each group come back onto the original model with the shape unchanged, and the color tones match**. Record finishing materials such as toon shading separately.

- **List the targets and confirm them with the user.** For each part, decide "repaint / keep the current texture". Parts with clean textures (base body, tail, accessories, etc.) are often excluded. Putting everything into groups without confirming leads to repeated regrouping and remade reference images.
- **Decide how to group.** Start with hair, face (head), eyes, upper body, lower body, and others (in the Elyse example there were five groups: hair, head, upper body, lower body, and others). **When extra resolution is needed, or to prevent skin/cloth bleeding or preserve shoe detail, split into separate groups for arms, clothing, legs/feet, and shoes as needed so each can be repainted individually.** Show in an image where parts that cross the waist are cut, and confirm it.
- **Cost estimate.** Tell the user the cost of generating reference images and of Tripo retexturing up front.

## Basic: send each group to Tripo with its current UVs and repaint (the Elyse example)

![Original schematic: import with current UVs, repaint from the original art, and transfer the UVs back](../../assets/retexture-flow.png)

In the Elyse example, the full body, head, hair, and small items were repainted and finished with the flow below. Steps 1-3 after this section are for when details do not match in this flow, or when sending from the web interface without MCP.

1. **Decide the UVs.** Use the generated UVs as they are for parts where they suffice. Unwrap parts whose shape was changed a lot with Smart UV Project per part before sending. The hair was also repainted with Smart UV and finished that way (only hair that uses [Kanzashi](hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi) per-strand UVs gets no Smart UV).
2. **Import with the current UVs.** In the Tripo MCP import (`tripo_import_model`), enable `use_original_uv` (do not rebuild UVs) and `skip_normalization` (do not re-normalize size and position).
3. **Repaint with the original art as reference.** Pass the front, left, and back of the design as reference images to `tripo_texture_model`. The example settings were 4K, `delight` (remove baked lighting) enabled, and `texture_alignment` set to `original_image` (align to the original art). For a small item, use that item's design sheet as reference.
4. **Copy the returned UVs per loop.** Match the returned faces to the original mesh faces by vertex position (tolerance 0.6 mm in the example) and face direction, and copy UVs per loop (face corner). Delete the old UV layers and settle on one new layer. Report the matched fraction per part (in the example, 99.99% for the body and 100% for the hair).
5. **Fix image breakage.** Fix patterns cut at Smart UV island borders and stray colors left in the returned image with [local texture touch-up](texture-touchup.md). For parts whose mesh is the same as before Smart UV, the earlier clean image can be transferred to the current UVs by triangle and barycentric coordinates. For other parts, copy the color nearest in 3D position.

- With `delight` enabled, hair and similar parts can come back slightly brighter than the original art. Compare the returned colors side by side with the art.
- Returned image resolution can differ per part (in the example, small items came back at 256 px). Inspect parts with small images in close-up and repaint them if insufficient.

## 1. Make the upload FBX

- **Make each group one object with one material.** With several materials, Tripo either refuses, treating each material as a separate part, or uses only the first image. After exporting, read it back and check the object, material, and vertex counts.
- **Do not put objects with different numbers of UV layers into the same group.** When the group is merged into one mesh, the layer of the object with only one layer becomes primary and the other layer breaks.
- **For hair that uses per-strand UVs, send only that layer.** Tell the user not to apply Smart UV on the Tripo side. Hair made with [Kanzashi](hair-workflow.md#split-generated-one-piece-hair-into-strands-with-kanzashi) can be exported with only the `LW_StrandUV` layer. Before sending and after bringing it back, check with Kanzashi's mark check that it was not split and its UVs did not change.
- **Some tools limit the face count per group.** In the example, Smart UV preprocessing stopped above about 80,000 triangles. For groups over the limit, ask the user whether to split, reduce faces, or keep the current texture.
- Write parts with shape-deforming modifiers in their evaluated shape, and check that the vertex count and order match the original (same as in the [auto-rigging chapter](tripo-autorig.md#exporting-from-a-version-with-a-toon-shader-or-deforming-modifiers)).

## 2. Make front and back reference images

When the three views of the original art can be used as they are, pass the art as in the basic flow above. When the corrected shape differs greatly from the art (parts removed, lengths changed), or the group contains only parts not drawn in the art, make front and back reference images that match the shape being sent, using image generation.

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

## With the tool: `lida_retexture_kit.py`

![Original schematic: export each group as one object with one material and draw guides, fit the reference images' bounding boxes, and match the return by points and face direction to copy UVs per corner](../../assets/retexture-kit-flow.png)

This tool does steps 1 to 3 above without rewriting a script for each production. No command saves its input; results go to new paths.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_retexture_kit.py -- export --input model.blend --groups groups.json --out-dir kit --report kit-report.json
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_retexture_kit.py -- fit-refs --kit kit/kit.json --refs generated --out-dir refs-fitted --report fit-report.json
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python lida_retexture_kit.py -- import --input model.blend --kit kit/kit.json --return head=returned/head --return body=returned/body.glb --out model-retex.blend --report import-report.json
```

- **Group table:** `{"groups": {"head": {"objects": ["Head"]}, "lower_body": {"objects": ["Dress#SkirtMat", "Sash"], "cull_back": false}}}`. `Object#Material` puts only that material's faces in the group.
- **export:** for each group, the current shape (with modifiers that change the vertex count, such as an outline, switched off) becomes one object with one material in world coordinates, keeping only the render UV layer (named `UVMap`), and is written as FBX by default or GLB with `--format glb`. The material is a Principled reading the first base-colour image found; two or more base-colour images in a group are a warning. The file is read back and objects, materials, vertices, faces and UV layers are counted. If faces are lost on read-back, look for overlapping or zero-area faces. Front and back are drawn with the same orthographic frame: `guide_<view>.png` (grey shading with the wireframe, transparent), `guide_<view>_bg.png` (on a light background, for the image generator) and `current_<view>.png` (current colours), with the group list `kit.json`. For a head open at the back, `cull_back` skips back faces.
- **fit-refs:** fits `<group>_front.png` and `<group>_back.png` in the `--refs` folder to the guide's bounding box, separately in x and y (lines thinner than 9 pixels are removed first). The picture is not redrawn; only its placement changes. A change beyond `--max-change` (12% by default) is refused. The silhouette overlap (IoU) before and after is recorded. A picture without transparency is outlined by its difference from the corner colour, with a warning.
- **import:** if a return (FBX or GLB) is in a different frame from the sent file, it is fitted back by bounding box. How far the returned points lie from the sent points is reported, with a warning that the return may come from another version. For a group whose UVs came back as sent (hair with Kanzashi strand UVs, for example), UV layers are left alone and only the image is replaced. For a group whose UVs were rebuilt, each face of the model is matched to a returned face whose corners all lie within `--tol-mm` (0.6 mm by default), facing the same way and with the same corner count, and the UVs are copied per corner into a new layer. Faces without a match take the centre UV of the nearest returned face, and their number is a warning. By default the old UV layers are removed and the new layer takes the old render layer's name, so material references keep working; layers that other materials name are kept with a warning. `--keep-old-uv` keeps all old layers and names the new one `UVMap_retex`. Materials are copied with the returned image. When two groups share one material slot, a slot is appended with a warning (check outline material offsets). Points are never moved, and this is checked.
- Exit codes: 0 no warnings, 2 warnings, 1 input or execution errors.

Verified scope: on one other production, `export` matched the FBX sent in production for the head and ears, per corner in position and UV; `fit-refs` matched the production scales and overlaps within 0.002 (a difference of resampling); and `import` matched the production result in UVs and per-face group for five groups and five objects. How a service treats the file (whether it re-unwraps, how it splits parts) must be checked against its documentation and the return.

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

> Repaint the textures of shape-corrected parts with Tripo. First present a per-part list of "repaint / keep as is" and confirm it. As the basic route, import with the current UVs (per-part Smart UV for parts whose shape changed a lot) through the Tripo MCP (do not rebuild UVs, do not re-normalize size), repaint at 4K with the front, left, and back of the original art as reference, copy the returned UVs per loop by vertex position and face direction, and delete the old layers. When not using MCP or when the original art cannot be used, follow these steps instead. Write an FBX with one object and one material per group, then read it back and check objects, materials, vertices, and UV layers. Make the reference images from a guide that renders the upload FBX in the same frame, a current-color render, and the design sheet, and fit their bounds to the guide. Fit the return back to the uploaded FBX's bounds, compare by vertices, and copy UVs and images into a new layer without replacing the shape. Report the color difference from parts that were not repainted, and the cost.

## Scope

This chapter collects the retexturing steps, and the failures met along the way, from several of Lida's productions. The basic flow is the method used to finish the full body, head, hair, and small items in the Elyse example. Tripo's acceptance conditions and return format are observations from those examples, not a guaranteed service specification.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
