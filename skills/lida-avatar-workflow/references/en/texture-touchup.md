# Local texture touch-up: fix part of an image without changing the shape

[日本語 / Japanese](../texture-touchup.md)

[Process index](process-index.md) · [Retexturing with Tripo](tripo-retexture.md) · [Accessory materials](accessory-materials.md) · [Joining head and body](head-neck-join.md)

This stage fixes dirt, lines, or color differences in part of an image when repainting the whole part is not warranted. Generated images have shadows of other parts, mouth lines, and seam bleeding painted in, and these remain on the skin once the shape moves. Proceed as **confirm the cause is the image → choose the pixels to fix → paint with local colors → compare before and after under the same conditions**. For wide areas or whole-part colors, go to [retexturing](tripo-retexture.md).

## 1. Confirm the cause is the image

Dark lines and blotches can come from shape (grooves, steps), normals, outlines, materials, or AO as well as the image. Separate them before painting.

- **Cast a ray from the visible pixel and report the object, face, material, and UV position it hits.** This prevents mistaking a self-added part for image dirt.
- **Place a base-color-only render without lighting next to a shaded render.** If it appears in the base-color render, it is the image; if only in the shaded render, it is shape or normals ([normals and face orientation](mesh-repair-completion.md#check-normals-and-face-orientation)).
- **Check what is in the render.** A backup object you meant to hide can look like image dirt.

## 2. Choose the pixels to fix

- **Select by position range and pixel color.** Set the range by 3D position (rest position), and within it use pixel color conditions (keep dark cores, fix only mid tones, etc.).
- **Do not select pixels by face category (skin faces, eyelash faces, etc.).** Generated meshes have tangled layers, and face categories are unreliable. In the example, every selection by face left square notches in the eyelashes. Parts that are separate clusters by edge connectivity (such as eyebrows) are an exception; their face categories are reliable.
- **Protect pixels shared with other faces.** With overlapping UV islands, other places use pixels you intended to fix. Rewrite only pixels used solely by the faces being fixed. In the example, not doing so put a skin-colored triangle on a sleeve cuff.
- **Do not paint masks over rectangular UV bounding boxes.** Filling a face's rectangular UV bounding box with padding leaves sharp square patch seams on skin and overwrites adjacent UV islands; rasterize and paint strictly inside the target triangles.
- **To separate thin strokes from thick shapes, use the share of dark pixels around them.** A high box-blurred dark share means a thick shape (an eyelash wing); a low share means a thin stroke.

## 3. Paint with local colors

- **Take colors from nearby real skin.** Use the lighter pixels in each cell of a few millimeters as the sample. Never flat-fill a region with a single fixed median sampled from afar (which leaves square or banded patches where skin shading varies); blend smoothly from surrounding continuous skin/fabric colors via 3D-position harmonic interpolation. Sampling with a global linear fit or a fixed color condition mismatches in shadows or reddish areas, and the painted border shows.
- **Correct every deviation, not only the darker part.** When blending in, return lighter and hue deviations to skin color too; fixing only the dark side leaves faint blotches.
- **When shadows or lines of other parts are painted in, remove them in the same version as the step that moves the part.** Shadows under eyebrows and eyelashes, and a line painted along the mouth seam, look shifted once parts or skin move with expressions. Repaint the mouth line when cutting the mouth open, and eyelash-root bleeding when moving the eyelashes, in the same version. After removing the painted mouth line, let the closed-mouth line read naturally through the shadow cast by the upper/lower lip seam groove and lip-return fold rather than painted pigment (see [mouth shapes](mouth-shapes.md#concrete-adjustments)), and confirm both base-color-only (no leftover line) and shaded views (clean closed-mouth shadow line).
- **Smooth band-like dirt on a grid of 3D positions.** Map the band's pixels through the UV triangles to 3D positions (distance along an axis and angle around it), take the median on that grid to remove thin lines, blur the border, and keep a little fine texture.
- **Repaint bleeding at island edges with the inner color.** A thin line along a seam can be a few dark pixels just inside the UV island edge. Repaint them with the inner color, and if needed move the edge corners' UVs a few pixels into the island.
- **After UVs are rebuilt, transfer from the earlier clean image (the Elyse example).** Re-unwrapping with Smart UV and repainting can cut patterns at island borders, make the face look patchy, or split the color between sleeve and torso. For parts whose mesh is the same as the earlier version (0 mm vertex difference), find the earlier UV position for each pixel of the current UVs by triangle and barycentric coordinates, and the earlier image's colors transfer exactly. For parts with a different mesh, map pixels back to 3D positions, copy the color of the nearest face in the earlier version, and smooth by 3D proximity. When the earlier image's color differs from the current skin, adjust it to the current skin color before transferring.
- **When padding island edges, paint by slightly expanding the island's own triangles, not from neighboring pixels.** Padding from the nearest pixel lets a neighboring island's color leak in.
- **Keep shadow colors from turning gray.** When matching skin medians, shift the shadow side toward warm colors, or it looks dull.
- **Automated touch-up via bundled CLI (`lida_facial_builder.py`)**: To avoid flat solid fills and leftover white fringes, use `inpaint-skin` (multiscale normalized Gaussian convolution excluding dark strokes to remove baked eyelash/mouth lines while preserving cheek and skin gradients) and `bleed-alpha` (iterative RGB bleeding from opaque pixels into transparent neighbors while keeping alpha unchanged to eliminate white fringes on transparent lashes, hair, and highlights) in [lida_facial_builder.py](../../scripts/lida_facial_builder.py); inputs remain read-only and outputs go only to new paths.
- **Separate lower-eyelash materials before UV inpainting and feather-neutralize lower-lid blue-gray smudges**: Before UV-inpainting eye-area skin on the facial texture, isolate intentional dark details sharing the face mesh (such as lower eyelashes) onto their own material slot so skin inpainting never erases them. Where blue-gray shadow smudges remain along the lower lid, neutralize them into surrounding clean skin with soft feathered blending rather than flat paint.

## 4. Notes on handling images (Blender)

- **Keep the original image and make the fixed one under a new name**, so it can be reverted. Check that export names (such as glTF image names) do not change. glTF image names come from file names, so giving the replacement image the same `filepath_raw` name as the earlier image keeps the export name unchanged (the Elyse example).
- **Set the color space of a new image before writing pixels.** Changing it later can discard and rebuild the pixels. Write pixels to an sRGB image as the sRGB values you see; writing values converted to linear double-converts and washes them out. Material color fields (Base Color, etc.) take linear values.
- **`image.pixels` runs from the bottom row.** If you chose the row from the UV v (0 at the bottom), do not flip it.
- **Render-saving functions can apply display color transforms.** To write image pixels as they are, save the image itself.
- **Repainting a JPEG original as PNG increases size.** Check size limits such as for VRM.
- **Prevent stale-buffer reversion from `copy()` on packed images.** Duplicating a packed image with `image.copy()` or editing only `image.pixels` can leave the old `packed_file` bytes intact so the image reverts on save, reload, or export. Save the edited image to a new file, reload or load it fresh, explicitly re-pack (`pack()`), and verify the actual pixels after saving and reopening.
- **Inspect tiny UV triangles for color bleed and white fringes.** Triangles with extremely small UV area (around eye corners, mouth corners, etc.) magnify tiny border bleeds, interpolation artifacts, or white background fringes across the entire 3D face. Inspect shadeless base-color close-ups for zero bleed/fringing, and use strict in-triangle rasterization plus inward-color edge padding where needed.
- Generated images can have overlapping UV islands. Baking per vertex makes the same pixel serve different places and produces blotches. Count overlaps before baking.

## 5. Compare before and after under the same conditions

- Place base-color-only, shaded, and viewing-distance renders before and after with the same camera. Look both enlarged and reduced close to a mip level. **Never approve from lit renders alone; always inspect shadeless base-color-only renders to rule out square seams, color steps, or leftover spots.**
- Check not only the fixed area but also other parts using the same image, and states that move with expressions or motion (open mouth, closed eyes, etc.).
- Do not hand over with "faintly remains"; tighten what is still visible.

## Short instruction for the AI

> Fix the dirt or lines in [part, location] in the image only, without changing the shape. First cast rays from the visible pixels to report the object, face, material, and UV hit, and confirm with a base-color-only render and a shaded render that the cause is the image. Choose pixels by 3D position and pixel color, not by face category. Protect pixels shared with other faces and take paint colors from nearby real skin. Keep the original image, and report before/after comparisons with the same camera, enlarged and reduced, and in moved states.

## Scope

This chapter collects partial image fixes, and the failures met, from several of Lida's productions. Blender image handling is as observed in Blender 5.3.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
